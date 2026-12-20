"""Model selection on 2025/26. Usage: python -m src.selection

Candidates are tuned on walk-forward folds 2019/20-2024/25 (src.evaluate), then trained on seasons <= 2024/25 and judged on
2025/26. Calibration (temperature scaling) is fitted ONLY on the out-of-sample predictions of the earlier folds.
2026/27 is never loaded."""
from __future__ import annotations

import itertools
import json

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from . import config as C
from .evaluate import PCOLS, md_table
from .evaluation import (bootstrap_mean_ci, ece, load_modelling_data, paired_diff_ci, per_match_log_loss, plot_calibration, summarize, walk_forward)
from .features import CORE_FEATURE_COLS
from .models import Average, ClassRates, EloOnly, LogReg, PoissonDC, XGB


def temperature_fit(p: np.ndarray, y: np.ndarray) -> float:
    def nll(T):
        q = p ** (1 / T); q /= q.sum(1, keepdims=True)
        return per_match_log_loss(q, y).mean()
    return float(minimize_scalar(nll, bounds=(0.5, 2.0), method="bounded").x)


def apply_temperature(p: np.ndarray, T: float) -> np.ndarray:
    q = np.clip(p, 1e-12, 1) ** (1 / T)
    return q / q.sum(1, keepdims=True)


def tune_xgb(df) -> dict:
    best, best_ll = None, 9
    for d, mcw, lam in itertools.product([2, 3], [10, 40], [5, 30]):
        r = walk_forward(lambda: XGB(max_depth=d, min_child_weight=mcw, reg_lambda=lam), df, C.TUNING_SEASONS)
        ll = per_match_log_loss(r[PCOLS].values, r.y.values).mean()
        if ll < best_ll:
            best, best_ll = dict(max_depth=d, min_child_weight=mcw, reg_lambda=lam), ll
    return {**best, "pooled_log_loss": float(best_ll)}


def main() -> None:
    P3 = json.loads((C.MODELS_DIR / "stage3_chosen_params.json").read_text())
    df = load_modelling_data()
    assert df.season.max() == C.SELECTION_SEASON
    lr_cols = CORE_FEATURE_COLS
    xp = tune_xgb(df)
    print("XGBoost tuned on 2019/20-2024/25 folds:", xp)
    mk = {
        "Outcome rates": ClassRates,
        "Elo only": EloOnly,
        "LogReg": lambda: LogReg(lr_cols, P3["logreg_C"], "LogReg"),
        "Poisson+DC": lambda: PoissonDC(P3["poisson_alpha"]),
        "XGBoost": lambda: XGB(**{k: v for k, v in xp.items() if k != "pooled_log_loss"}),
        "Avg LogReg+Poisson": lambda: Average([LogReg(lr_cols, P3["logreg_C"]), PoissonDC(P3["poisson_alpha"])]),
        "Avg LogReg+Poisson+XGB": lambda: Average([LogReg(lr_cols, P3["logreg_C"]), PoissonDC(P3["poisson_alpha"]),
                                                    XGB(**{k: v for k, v in xp.items() if k != "pooled_log_loss"})]),
    }
    te = df[df.season == C.SELECTION_SEASON]
    y = te.y.values
    P, Pcal, temps = {}, {}, {}
    for k, make in mk.items():
        oos = walk_forward(make, df, C.TUNING_SEASONS)                     # earlier folds only -> fit calibration here
        T = temperature_fit(oos[PCOLS].values, oos.y.values)
        m = make().fit(df[(df.season >= C.MIN_TRAIN_SEASON) & (df.season < C.SELECTION_SEASON)])
        P[k] = m.predict_proba(te)
        Pcal[k] = apply_temperature(P[k], T); temps[k] = T
    P["Bookmaker (margin removed)"] = te[["bm_h", "bm_d", "bm_a"]].values
    assert not np.isnan(P["Bookmaker (margin removed)"]).any()

    rows = []
    for k, p in P.items():
        s = summarize(p, y); _, lo, hi = bootstrap_mean_ci(per_match_log_loss(p, y))
        row = {"model": k, **s, "ll_95%_CI": f"[{lo:.4f}, {hi:.4f}]", "ECE": ece(p, y)}
        if k in Pcal:
            row["ll_temp_scaled"] = per_match_log_loss(Pcal[k], y).mean(); row["T"] = temps[k]
        rows.append(row)
    res = pd.DataFrame(rows)
    print(f"\n2025/26 SELECTION RESULTS ({len(te)} matches; models trained on <= 2024/25)\n" + res.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    ll = {k: per_match_log_loss(p, y) for k, p in P.items()}
    pairs = [("Avg LogReg+Poisson", "LogReg"), ("Avg LogReg+Poisson", "Poisson+DC"), ("Avg LogReg+Poisson", "XGBoost"),
             ("Avg LogReg+Poisson+XGB", "Avg LogReg+Poisson"), ("XGBoost", "Poisson+DC"), ("Avg LogReg+Poisson", "Elo only"),
             ("Avg LogReg+Poisson", "Bookmaker (margin removed)")]
    dr = []
    for a, b in pairs:
        d, lo, hi = paired_diff_ci(ll[a], ll[b])
        dr.append({"A − B": f"{a} − {b}", "Δ log loss": d, "95% CI": f"[{lo:+.4f}, {hi:+.4f}]", "verdict": "A better" if hi < 0 else "B better" if lo > 0 else "not distinguishable"})
    dt = pd.DataFrame(dr)
    print("\nPAIRED DIFFERENCES (negative = A better)\n" + dt.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))
    cal_gain = {k: per_match_log_loss(Pcal[k], y).mean() - ll[k].mean() for k in Pcal}
    print("\nTemperature scaling effect on 2025/26 log loss (negative = helps):", {k: round(v, 4) for k, v in cal_gain.items()})

    # decision rule: best 2025/26 log loss among model families, but prefer the simpler model when not distinguishable
    cand = ["Avg LogReg+Poisson", "Avg LogReg+Poisson+XGB", "LogReg", "Poisson+DC", "XGBoost"]
    top = min(cand, key=lambda k: ll[k].mean())
    choice = "Avg LogReg+Poisson"
    d, lo, hi = paired_diff_ci(ll[top], ll[choice])
    if top != choice and hi < 0:
        choice = top
    use_cal = False    # decided below from the evidence
    print(f"\nlowest 2025/26 log loss: {top}; chosen main model: {choice}")
    plot_calibration({k: P[k] for k in ("Elo only", "LogReg", "Poisson+DC", "XGBoost", "Avg LogReg+Poisson", "Bookmaker (margin removed)")}, y,
                     C.REPORTS_DIR / "calibration_2025_26.png", f"Calibration on 2025/26 ({len(te)} matches)")
    out = {"main_model": choice, "logreg_C": P3["logreg_C"], "poisson_alpha": P3["poisson_alpha"], "xgb": xp,
           "temperature": temps, "calibration_used": use_cal, "selection_season": C.SELECTION_SEASON}
    (C.MODELS_DIR / "selection.json").write_text(json.dumps(out, indent=2))
    (C.REPORTS_DIR / "selection_2025_26.md").write_text("# Model selection on 2025/26\n\n" + md_table(res) + "\n\n" + md_table(dt) + f"\n\nChosen main model: **{choice}**\n")
    pd.DataFrame({k: v[:, 0] for k, v in P.items()}).assign(match_id=te.match_id.values).to_csv(C.REPORTS_DIR / "selection_predictions_pH.csv", index=False)
    np.save(C.REPORTS_DIR / "_p_main_2025.npy", P[choice]) if False else None


if __name__ == "__main__":
    main()
