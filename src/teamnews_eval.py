"""Does team news help? Usage: python -m src.teamnews_eval

Walk-forward by gameweek inside 2024/25 and 2025/26 (expanding window, strictly earlier dates), on IDENTICAL matches (those with
confirmed lineups available). 2026/27 is not loaded. Modes are trained and reported separately:
  main          the long-history model (LogReg+Poisson average), out-of-sample probabilities
  control       tiny LR on the main model's log-odds only (separates 'refitting' from 'team news')
  early mode    control + injury/suspension/doubtful features  (days-ahead information only)
  lineup mode   early + confirmed-XI features                  (available shortly before kickoff only)
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from . import config as C
from .evaluate import PCOLS, md_table
from .evaluation import bootstrap_mean_ci, load_modelling_data, paired_diff_ci, per_match_log_loss, summarize, walk_forward
from .experiments import expanding, logodds
from .features import CORE_FEATURE_COLS
from .models import Average, LogReg, PoissonDC
from .teamnews import EARLY_COLS, LINEUP_COLS


def stack_fp(news_cols, c_news=None, clip=None):
    scale = np.sqrt((c_news or C.STACK_C_NEWS) / C.STACK_C_MAIN)         # L2 penalty on news features is stronger than on the main log-odds

    def fp(tr, te):
        def X(d):
            lo = logodds(d[["main_H", "main_D", "main_A"]].values)
            if not news_cols:
                return lo
            return np.hstack([lo, d[news_cols].values])
        Xtr = X(tr)
        mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
        def f(Z):
            z = (Z - mu) / sd
            if clip:
                z[:, 2:] = np.clip(z[:, 2:], -clip, clip)
            return np.hstack([z[:, :2], scale * z[:, 2:]])
        m = LogisticRegression(C=C.STACK_C_MAIN, max_iter=3000).fit(f(Xtr), tr.y.values)
        return m.predict_proba(f(X(te)))
    return fp


def load_eval_frame():
    P3 = json.loads((C.MODELS_DIR / "stage3_chosen_params.json").read_text())
    df = load_modelling_data()
    mk = lambda: Average([LogReg(CORE_FEATURE_COLS, P3["logreg_C"]), PoissonDC(P3["poisson_alpha"])])
    oos = walk_forward(mk, df, [2024, 2025]).set_index("match_id")
    d = df[df.season.isin([2024, 2025])].copy()
    d[["main_H", "main_D", "main_A"]] = oos.loc[d.match_id, PCOLS].values
    tn = pd.read_csv(C.DATA_PROCESSED / "teamnews.csv")
    d = d.merge(tn, on="match_id", how="left")
    return d


def main() -> None:
    d = load_eval_frame()
    n_all = len(d)
    d = d[d.tn_early_ok.fillna(False).astype(bool) & d.tn_lineup_ok.fillna(False).astype(bool) & d.gameweek.notna()]
    print(f"finished matches 2024/25-2025/26: {n_all}; with early AND lineup features: {len(d)}")
    variants = {
        "main model as is": lambda tr, te: te[["main_H", "main_D", "main_A"]].values,
        "control: refit on main log-odds only": stack_fp([]),
        "EARLY mode: + injuries/suspensions": stack_fp(EARLY_COLS),
        "LINEUP mode: + injuries + confirmed XI": stack_fp(EARLY_COLS + LINEUP_COLS),
        "(diagnostic) lineup features only, no injuries": stack_fp(LINEUP_COLS),
    }
    preds = {k: expanding(d, fp) for k, fp in variants.items()}
    ids = set.intersection(*[set(v.match_id) for v in preds.values()])
    ev = d[d.match_id.isin(ids)].sort_values(["date", "home"]); y = ev.y.values
    P = {k: v.set_index("match_id").loc[ev.match_id, PCOLS].values for k, v in preds.items()}
    ll = {k: per_match_log_loss(p, y) for k, p in P.items()}
    print(f"identical evaluation matches: {len(ev)} ({ev.date.min().date()} to {ev.date.max().date()})")
    rows = []
    for k, p in P.items():
        s = summarize(p, y); _, lo, hi = bootstrap_mean_ci(ll[k])
        rows.append({"variant": k, "log_loss": s["log_loss"], "ll_95%_CI": f"[{lo:.4f}, {hi:.4f}]", "rps": s["rps"], "brier": s["brier"], "accuracy": s["accuracy"]})
    res = pd.DataFrame(rows); print(res.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    E, L = "EARLY mode: + injuries/suspensions", "LINEUP mode: + injuries + confirmed XI"
    K, M = "control: refit on main log-odds only", "main model as is"
    comps = [(E, K, "early team news vs control"), (E, M, "early team news vs main model"), (L, K, "lineup mode vs control"),
             (L, E, "lineup mode vs early mode"), (K, M, "control vs main (refit effect)")]
    out = []
    for a, b, lab in comps:
        dd, lo, hi = paired_diff_ci(ll[a], ll[b])
        out.append({"comparison": lab, "Δ log loss": dd, "95% CI": f"[{lo:+.4f}, {hi:+.4f}]", "verdict": "clearly helps" if hi < 0 else "clearly hurts" if lo > 0 else "no clear difference"})
    dt = pd.DataFrame(out); print("\nPAIRED DIFFERENCES (negative = better)\n" + dt.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))
    # robustness: is the verdict an artefact of the regularisation strength or of outliers?
    sens = []
    for c_news in (0.001, 0.003, 0.01, 0.03, 0.1):
        for clip in (None, 3.0):
            for lab, cols in (("early", EARLY_COLS), ("lineup", EARLY_COLS + LINEUP_COLS)):
                p = expanding(d, stack_fp(cols, c_news, clip)).set_index("match_id").loc[ev.match_id, PCOLS].values
                dd, lo, hi = paired_diff_ci(per_match_log_loss(p, y), ll[K], n=1000)
                sens.append({"mode": lab, "C_news": c_news, "clip": clip or "none", "Δ vs control": dd, "95% CI": f"[{lo:+.4f}, {hi:+.4f}]"})
    st = pd.DataFrame(sens); print("\nSENSITIVITY (Δ log loss vs control; negative = news helps)\n" + st.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))
    # per-season consistency
    seas = pd.DataFrame({lab: [ (ll[a] - ll[b])[(ev.season == s).values].mean() for s in (2024, 2025)] for a, b, lab in comps[:4]}, index=["2024/25", "2025/26"])
    print("\nΔ log loss by season (negative = better):\n" + seas.round(4).to_string())
    # direction sanity: coefficients of the lineup-mode stacker fitted on all identical matches
    Xn = ev[EARLY_COLS + LINEUP_COLS]; Z = (Xn - Xn.mean()) / (Xn.std() + 1e-9)
    lo_ = logodds(ev[["main_H", "main_D", "main_A"]].values)
    m = LogisticRegression(C=C.STACK_C_NEWS, max_iter=3000).fit(np.hstack([(lo_ - lo_.mean(0)) / lo_.std(0), Z.values]), y)
    coefs = pd.DataFrame(m.coef_[:, 2:], index=["H", "D", "A"], columns=EARLY_COLS + LINEUP_COLS).round(3)
    print("\nstacker coefficients on standardised team-news features (rows = class; sign check: more home attack missing should push H down / A up):\n" + coefs.to_string())
    helps_early = bool(float(dt.iloc[0]["95% CI"].strip("[]").split(",")[1]) < 0)
    helps_lineup = bool(float(dt.iloc[2]["95% CI"].strip("[]").split(",")[1]) < 0)
    verdict = {"early_team_news_in_probabilities": helps_early, "lineup_team_news_in_probabilities": helps_lineup, "n_matches": int(len(ev))}
    (C.MODELS_DIR / "teamnews_decision.json").write_text(json.dumps(verdict, indent=1))
    (C.REPORTS_DIR / "teamnews_eval.md").write_text("# Team news evaluation\n\n" + f"{len(ev)} identical matches.\n\n" + md_table(res) + "\n\n" + md_table(dt) + "\n\n" + coefs.to_markdown() + f"\n\nDecision: `{verdict}`\n")
    print("\nDECISION:", verdict)


if __name__ == "__main__":
    main()
