"""Possession / xG experiment. Usage: python -m src.experiments

Question: do rolling possession, xG, big-chance, box-touch and defensive-action features help?
Only ~760 matches (2024/25-2025/26) have them, so the same model is compared WITH and WITHOUT them on IDENTICAL matches
(those where every detailed feature exists), by expanding-window walk-forward over gameweeks. Settings are fixed in
advance (not tuned on the test matches). 2026/27 is not used.
  View 1 (stacking): small multinomial LR on the main model's out-of-sample log-odds, optionally + detail features.
  View 2 (direct):   small-data multinomial LR on the core features, optionally + detail features, trained only in-window.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config as C
from .evaluate import PCOLS, md_table
from .evaluation import bootstrap_mean_ci, load_modelling_data, paired_diff_ci, per_match_log_loss, summarize, walk_forward
from .features import CORE_FEATURE_COLS, DETAIL_FEATURE_COLS
from .models import Average, LogReg, PoissonDC

DETAIL_SET = ["d_poss10", "d_xg10", "d_xga10", "d_bc10", "d_box10", "d_defact10"]
XG_ONLY = ["d_xgd10"]
MIN_TRAIN = 100
STACK_C, DETAIL_C, DIRECT_C = 1.0, 0.1, 0.01


def logodds(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1)
    return np.column_stack([np.log(p[:, 0] / p[:, 1]), np.log(p[:, 2] / p[:, 1])])


def expanding(df: pd.DataFrame, fit_predict) -> pd.DataFrame:
    """Predict each (season, gameweek) block from matches with strictly earlier dates."""
    out = []
    df = df.sort_values(["date", "home"]).reset_index(drop=True)
    for (s, gw), blk in df.groupby(["season", "gameweek"], sort=False):
        tr = df[df.date < blk.date.min()]
        if len(tr) < MIN_TRAIN:
            continue
        out.append(pd.DataFrame(fit_predict(tr, blk), index=blk.index, columns=PCOLS).assign(match_id=blk.match_id.values))
    return pd.concat(out)


def lr_fp(cols, C_, base_cols=None, use_logodds=False):
    def fp(tr, te):
        def X(d):
            parts = []
            if use_logodds:
                parts.append(logodds(d[["main_H", "main_D", "main_A"]].values))
            if cols:
                parts.append(d[cols].values)
            return np.hstack(parts)
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_, max_iter=3000)).fit(X(tr), tr.y.values)
        return m.predict_proba(X(te))
    return fp


def main() -> None:
    P3 = json.loads((C.MODELS_DIR / "stage3_chosen_params.json").read_text())
    df = load_modelling_data()
    assert df.season.max() == C.SELECTION_SEASON
    mk = lambda: Average([LogReg(CORE_FEATURE_COLS, P3["logreg_C"]), PoissonDC(P3["poisson_alpha"])])
    oos = walk_forward(mk, df, [2024, 2025]).set_index("match_id")                 # trained only on earlier seasons
    d = df[df.season.isin([2024, 2025])].copy()
    d[["main_H", "main_D", "main_A"]] = oos.loc[d.match_id, PCOLS].values
    n_all = len(d)
    d = d[d[DETAIL_FEATURE_COLS].notna().all(axis=1) & d.gameweek.notna()]
    print(f"matches 2024/25-2025/26: {n_all}; with all detailed features: {len(d)}")

    variants = {
        "Main model as is (no refit)": lambda tr, te: te[["main_H", "main_D", "main_A"]].values,
        "V1 stack: main log-odds only": lr_fp([], STACK_C, use_logodds=True),
        "V2 stack + possession/xG/big chances/box/def. actions": lr_fp(DETAIL_SET, DETAIL_C, use_logodds=True),
        "V3 stack + xG difference only": lr_fp(XG_ONLY, DETAIL_C, use_logodds=True),
        "D1 direct small-data LR, core features": lr_fp(CORE_FEATURE_COLS, DIRECT_C),
        "D2 direct small-data LR, core + detail features": lr_fp(CORE_FEATURE_COLS + DETAIL_SET, DIRECT_C),
    }
    preds = {k: expanding(d, fp) for k, fp in variants.items()}
    ids = set.intersection(*[set(v.match_id) for v in preds.values()])
    ev = d[d.match_id.isin(ids)].sort_values(["date", "home"])
    y = ev.y.values
    P = {k: v.set_index("match_id").loc[ev.match_id, PCOLS].values for k, v in preds.items()}
    ll = {k: per_match_log_loss(p, y) for k, p in P.items()}
    print(f"identical evaluation matches: {len(ev)} (from {ev.date.min().date()} to {ev.date.max().date()})")
    rows = []
    for k, p in P.items():
        s = summarize(p, y); _, lo, hi = bootstrap_mean_ci(ll[k])
        rows.append({"variant": k, "log_loss": s["log_loss"], "ll_95%_CI": f"[{lo:.4f}, {hi:.4f}]", "rps": s["rps"], "brier": s["brier"], "accuracy": s["accuracy"]})
    res = pd.DataFrame(rows)
    print(res.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    comps = [("V2 stack + possession/xG/big chances/box/def. actions", "V1 stack: main log-odds only"),
             ("V3 stack + xG difference only", "V1 stack: main log-odds only"),
             ("D2 direct small-data LR, core + detail features", "D1 direct small-data LR, core features"),
             ("V1 stack: main log-odds only", "Main model as is (no refit)")]
    out = []
    for a, b in comps:
        dd, lo, hi = paired_diff_ci(ll[a], ll[b])
        out.append({"with − without": f"{a} − {b}", "Δ log loss": dd, "95% CI": f"[{lo:+.4f}, {hi:+.4f}]",
                    "verdict": "clearly helps" if hi < 0 else "clearly hurts" if lo > 0 else "no clear difference"})
    dt = pd.DataFrame(out)
    print("\nPAIRED DIFFERENCES (negative = detail features help)\n" + dt.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))
    # robustness: sensitivity to the pre-declared regularisation strength
    sens = []
    for c in (0.03, 0.1, 0.3, 1.0):
        p = expanding(d, lr_fp(DETAIL_SET, c, use_logodds=True)).set_index("match_id").loc[ev.match_id, PCOLS].values
        dd, lo, hi = paired_diff_ci(per_match_log_loss(p, y), ll["V1 stack: main log-odds only"])
        sens.append({"C (detail stack)": c, "Δ log loss vs V1": dd, "95% CI": f"[{lo:+.4f}, {hi:+.4f}]"})
    st = pd.DataFrame(sens)
    print("\nSENSITIVITY of V2 to regularisation strength\n" + st.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))
    helps = bool(float(dt.iloc[0]["95% CI"].strip("[]").split(",")[1]) < 0)
    verdict = {"keep_possession_xg": helps, "n_matches": int(len(ev))}
    (C.MODELS_DIR / "xg_experiment.json").write_text(json.dumps(verdict))
    (C.REPORTS_DIR / "xg_experiment.md").write_text("# Possession / xG experiment\n\n" + f"{len(ev)} identical matches.\n\n" + md_table(res) + "\n\n" + md_table(dt) + "\n\n" + md_table(st) +
                                                   f"\n\nDecision: {'KEEP' if helps else 'DROP'} the detailed features in the main probabilities.\n")
    print("\nDECISION:", "KEEP" if helps else "DROP", "possession/xG features")


if __name__ == "__main__":
    main()
