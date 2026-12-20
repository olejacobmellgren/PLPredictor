"""Walk-forward evaluation. Usage: python -m src.evaluate

Stage 3 content: baselines, multinomial logistic regression, Poisson + Dixon-Coles, their average, and the
bookmaker benchmark, on walk-forward folds 2019/20 .. 2024/25. 2026/27 is never loaded here.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config as C
from .evaluation import (bootstrap_mean_ci, ece, load_modelling_data, paired_diff_ci, per_match_brier, per_match_log_loss,
                         per_match_rps, plot_calibration, plot_confusion, summarize, walk_forward)
from .features import CORE_FEATURE_COLS
from .models import COMPACT_COLS, AlwaysHome, Average, ClassRates, EloOnly, LogReg, PoissonDC

PCOLS = ["pH", "pD", "pA"]


def pooled_ll(make, df, seasons=C.TUNING_SEASONS) -> float:
    r = walk_forward(make, df, seasons)
    return float(per_match_log_loss(r[PCOLS].values, r.y.values).mean())


def tune(df) -> tuple[dict, pd.DataFrame]:
    rows = []
    for name, cols in (("all core features", CORE_FEATURE_COLS), ("compact features", COMPACT_COLS)):
        for c in C.LOGREG_C_GRID:
            rows.append(("LogReg", name, f"C={c}", c, pooled_ll(lambda: LogReg(cols, c), df)))
    for a in C.POISSON_ALPHA_GRID:
        rows.append(("Poisson+DC", "poisson design", f"alpha={a}", a, pooled_ll(lambda: PoissonDC(a), df)))
    t = pd.DataFrame(rows, columns=["model", "features", "setting", "value", "pooled_log_loss"])
    best = {}
    lr = t[t.model == "LogReg"].sort_values("pooled_log_loss").iloc[0]
    best["logreg_cols"] = "core" if lr.features == "all core features" else "compact"
    best["logreg_C"] = float(lr.value)
    best["poisson_alpha"] = float(t[t.model == "Poisson+DC"].sort_values("pooled_log_loss").iloc[0].value)
    return best, t


def md_table(df: pd.DataFrame, floatfmt="{:.4f}") -> str:
    d = df.copy()
    for c in d.columns:
        if d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda v: "—" if pd.isna(v) else floatfmt.format(v))
    return "| " + " | ".join(d.columns) + " |\n|" + "---|" * len(d.columns) + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in d.values)


def main() -> None:
    C.REPORTS_DIR.mkdir(exist_ok=True); C.MODELS_DIR.mkdir(exist_ok=True)
    df = load_modelling_data()
    assert df.season.max() < C.FINAL_TEST_SEASON
    folds = C.TUNING_SEASONS
    n_eval = int((df.season.isin(folds)).sum())
    print(f"walk-forward folds {[C.season_label(s) for s in folds]}: {n_eval} test matches; training starts {C.MIN_TRAIN_SEASON}/{(C.MIN_TRAIN_SEASON + 1) % 100:02d}")

    best, tune_tbl = tune(df)
    print("\nTUNING (pooled walk-forward log loss; lower is better)\n" + tune_tbl.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print("chosen:", best)
    lr_cols = CORE_FEATURE_COLS if best["logreg_cols"] == "core" else COMPACT_COLS
    makers = {
        "Always home win": AlwaysHome,
        "Outcome rates": ClassRates,
        "Elo only": EloOnly,
        "LogReg": lambda: LogReg(lr_cols, best["logreg_C"], "LogReg"),
        "Poisson+DC": lambda: PoissonDC(best["poisson_alpha"]),
        "Average (LogReg+Poisson)": lambda: Average([LogReg(lr_cols, best["logreg_C"]), PoissonDC(best["poisson_alpha"])], "Average"),
    }
    preds = {k: walk_forward(m, df, folds) for k, m in makers.items()}
    ref = preds["Elo only"].merge(df[["match_id", "bm_h", "bm_d", "bm_a"]], on="match_id")
    y = ref.y.values
    assert ref[["bm_h", "bm_d", "bm_a"]].notna().all().all(), "bookmaker odds missing in evaluation folds"
    preds["Bookmaker (margin removed)"] = ref[["match_id", "season", "y"]].assign(pH=ref.bm_h, pD=ref.bm_d, pA=ref.bm_a)
    P = {k: v[PCOLS].values for k, v in preds.items()}
    for k, v in preds.items():
        assert (v.match_id.values == preds["Elo only"].match_id.values).all()

    rows = []
    for k in P:
        s = summarize(P[k], y, degenerate=(k == "Always home win"))
        ll = per_match_log_loss(P[k], y)
        _, lo, hi = bootstrap_mean_ci(ll) if k != "Always home win" else (np.nan, np.nan, np.nan)
        rows.append({"model": k, **s, "ll_95%_CI": "—" if np.isnan(lo) else f"[{lo:.4f}, {hi:.4f}]", "ECE": np.nan if k == "Always home win" else ece(P[k], y)})
    res = pd.DataFrame(rows)
    ll_season = pd.DataFrame({k: [per_match_log_loss(P[k], y)[(preds[k].season == s).values].mean() for s in folds] for k in P if k != "Always home win"},
                             index=[C.season_label(s) for s in folds]).T
    print("\nPOOLED WALK-FORWARD RESULTS " + f"({n_eval} matches)\n" + res.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print("\nLOG LOSS BY SEASON\n" + ll_season.round(4).to_string())

    llm = {k: per_match_log_loss(P[k], y) for k in P if k != "Always home win"}
    diffs = []
    for a, b in [("LogReg", "Elo only"), ("Poisson+DC", "Elo only"), ("Average (LogReg+Poisson)", "Elo only"), ("Average (LogReg+Poisson)", "LogReg"),
                 ("Average (LogReg+Poisson)", "Poisson+DC"), ("Elo only", "Outcome rates"),
                 ("Average (LogReg+Poisson)", "Bookmaker (margin removed)"), ("Poisson+DC", "Bookmaker (margin removed)"),
                 ("LogReg", "Bookmaker (margin removed)"), ("Elo only", "Bookmaker (margin removed)")]:
        d, lo, hi = paired_diff_ci(llm[a], llm[b])
        diffs.append({"A − B": f"{a}  −  {b}", "Δ log loss": d, "95% CI": f"[{lo:+.4f}, {hi:+.4f}]", "verdict": "A better" if hi < 0 else "B better" if lo > 0 else "not distinguishable"})
    dt = pd.DataFrame(diffs)
    print("\nPAIRED DIFFERENCES IN LOG LOSS (negative = A better)\n" + dt.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))

    # plots + confusion matrices
    show = {k: P[k] for k in ("Outcome rates", "Elo only", "LogReg", "Poisson+DC", "Average (LogReg+Poisson)", "Bookmaker (margin removed)")}
    plot_calibration(show, y, C.REPORTS_DIR / "calibration_walkforward.png", f"Calibration, walk-forward {C.season_label(folds[0])}-{C.season_label(folds[-1])} ({n_eval} matches)")
    cms = {k: plot_confusion(P[k], y, C.REPORTS_DIR / f"confusion_{k.split(' ')[0].lower()}.png", k) for k in ("LogReg", "Poisson+DC", "Average (LogReg+Poisson)")}
    print("\nCONFUSION MATRIX, Average (rows=actual H/D/A, cols=predicted):\n", cms["Average (LogReg+Poisson)"])
    rho = PoissonDC(best["poisson_alpha"]).fit(df[(df.season >= C.MIN_TRAIN_SEASON) & (df.season < folds[-1])]).rho
    print(f"\nDixon-Coles rho fitted on training data before {C.season_label(folds[-1])}: {rho:+.4f}")

    out = pd.concat([v.assign(model=k) for k, v in preds.items()])
    out.to_csv(C.REPORTS_DIR / "walkforward_predictions.csv", index=False)
    (C.MODELS_DIR / "stage3_chosen_params.json").write_text(json.dumps(best, indent=2))
    md = ["# Stage 3 results: baselines and simple models", "",
          f"Walk-forward folds {C.season_label(folds[0])} to {C.season_label(folds[-1])}; each season is predicted by a model trained on all earlier seasons "
          f"(from {C.season_label(C.MIN_TRAIN_SEASON)}). {n_eval} test matches. 2025/26 and 2026/27 are not used here.", "",
          "## Tuning (pooled log loss)", md_table(tune_tbl), "", f"Chosen: `{best}`", "", "## Pooled results", md_table(res), "",
          "## Log loss by season", md_table(ll_season.reset_index().rename(columns={"index": "model"})), "", "## Paired differences", md_table(dt), "",
          "![calibration](calibration_walkforward.png)"]
    (C.REPORTS_DIR / "stage3_results.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
