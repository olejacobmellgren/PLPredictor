"""Short design (2024/25 gameweek 20 .. 2025/26 gameweek 38; 2026/27 never loaded). Walk forward by gameweek.
Start: the long model's own out-of-sample log-probabilities (medium.offsets, from the fold of the match's season). Before each gameweek a small L2 logistic
regression is refitted on all matches dated strictly earlier (2024/25 gameweeks 1-19 are the warm-up). Regularisation is fixed in config (STACK_C_MAIN for the offset,
STACK_C_NEWS => features' standardised columns scaled by sqrt(C_news / C_main)), never tuned on the test window. Baseline and candidate are compared on identical matches."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from .. import config as C
from . import core, medium
from .util import date_groups

START = (2024, 20)
MIN_TRAIN = 100
LP = medium.LP


def ewm_generic(m: pd.DataFrame, stats: dict[str, tuple[str, str]], against: bool = True) -> pd.DataFrame:
    """Per match, per side, the exponentially weighted (half-life HYP_EWM_HALFLIFE matches), shrunk (HYP_SHRINK_K pseudo-matches) mean of each stat
    'for' (and 'against' when against=True), from strictly earlier dates. stats: name -> (home-team column, away-team column) of the match row. State is updated after the whole date."""
    lam = 0.5 ** (1.0 / C.HYP_EWM_HALFLIFE); names = list(stats)
    k = len(names)
    S = {}; W = {}
    tot, cnt = np.zeros(2 * k), np.zeros(2 * k)
    vh = np.column_stack([np.column_stack([m[stats[n][0]], m[stats[n][1]]]) for n in names]).astype(float)        # per stat: (for home team, against home team)
    va = np.column_stack([np.column_stack([m[stats[n][1]], m[stats[n][0]]]) for n in names]).astype(float)
    out = np.full((len(m), 4 * k), np.nan)
    h, a = m.home.values, m.away.values
    for idx in date_groups(m):
        mu = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
        for i in idx:
            for j, t in enumerate((h[i], a[i])):
                s_, w_ = S.get(t, np.zeros(2 * k)), W.get(t, np.zeros(2 * k))
                out[i, j * 2 * k:(j + 1) * 2 * k] = (s_ + C.HYP_SHRINK_K * mu) / (w_ + C.HYP_SHRINK_K)
        for i in idx:
            for t, v in ((h[i], vh[i]), (a[i], va[i])):
                ok = ~np.isnan(v)
                S[t] = np.where(ok, lam * S.get(t, np.zeros(2 * k)) + np.nan_to_num(v), S.get(t, np.zeros(2 * k)))
                W[t] = np.where(ok, lam * W.get(t, np.zeros(2 * k)) + 1.0, W.get(t, np.zeros(2 * k)))
                tot += np.nan_to_num(v); cnt += ok
    cols = []
    for side in ("h", "a"):
        for n in names:
            cols += [f"{n}f_{side}", f"{n}a_{side}"]
    df = pd.DataFrame(out, columns=cols, index=m.index)
    if not against:
        df = df[[c for c in df.columns if "f_" in c]]
    return df.assign(match_id=m.match_id.values)


@lru_cache(maxsize=1)
def fpl_stats() -> pd.DataFrame:
    f = pd.read_csv(C.DATA_PROCESSED / "fpl_match_stats.csv", low_memory=False)
    f = f[f.season < C.FINAL_TEST_SEASON]
    keep = ["season", "home", "away", "home_expected_goals_xg", "away_expected_goals_xg", "home_non_penalty_xg", "away_non_penalty_xg", "home_possession", "away_possession"]
    return f[keep]


def frame(ctx: core.Ctx) -> pd.DataFrame:
    """Matches 2024/25-2025/26 with the long model's offsets and the FPL xG/possession columns."""
    off = medium.offsets(ctx)
    F = ctx.m[ctx.m.season >= 2024].merge(off[["match_id"] + LP], on="match_id", how="left").merge(fpl_stats(), on=["season", "home", "away"], how="left")
    return F.sort_values(["date", "home"]).reset_index(drop=True)


def _fit_predict(tr, te, cols, news):
    scale = np.sqrt(C.STACK_C_NEWS / C.STACK_C_MAIN)
    Xtr, Xte = tr[cols].values.astype(float), te[cols].values.astype(float)
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    w = np.array([scale if c in news else 1.0 for c in cols])
    mdl = LogisticRegression(C=C.STACK_C_MAIN, max_iter=3000).fit((Xtr - mu) / sd * w, tr.y.values)
    return mdl.predict_proba((Xte - mu) / sd * w), {c: float(mdl.coef_[0, j] - mdl.coef_[2, j]) for j, c in enumerate(cols)}


def run_short(spec, ctx: core.Ctx, seasons=None, verbose: bool = True):
    F = frame(ctx); assert F[LP].notna().all().all() and F.season.max() < C.FINAL_TEST_SEASON
    F = spec.extend(ctx, None, F)
    allcols = sorted(set(spec.base_cols) | set(spec.cand_cols)); n0 = len(F)
    F = F.dropna(subset=allcols).reset_index(drop=True)
    news_b = [c for c in spec.base_cols if c not in LP]; news_c = [c for c in spec.cand_cols if c not in LP]
    rows, diag = [], []
    for (s, gw), te in F.groupby(["season", "gameweek"], sort=True):
        if (s, gw) < START: continue
        tr = F[F.date < te.date.min()]
        if len(tr) < MIN_TRAIN: continue
        Pb, _ = _fit_predict(tr, te, spec.base_cols, news_b); Pc, coef = _fit_predict(tr, te, spec.cand_cols, news_c)
        y = te.y.values
        rows.append(pd.DataFrame({"match_id": te.match_id.values, "season": s, "round_id": te.round_id.values, "ll_b": -np.log(Pb[np.arange(len(y)), y]), "ll_c": -np.log(Pc[np.arange(len(y)), y]),
                                  "rps_b": core.rps(Pb, y), "rps_c": core.rps(Pc, y)}))
        diag.append({"fold": f"{s}-{int(gw)}", "n": len(te), "coef": coef, "n_train": len(tr)})
    res = pd.concat(rows, ignore_index=True)
    if verbose: print(f"  {len(res)} matches in {len(diag)} gameweeks (rows with a missing feature dropped: {n0 - len(F)} of {n0}); d(logloss)={res.ll_c.mean() - res.ll_b.mean():+.4f}", flush=True)
    return res, {"folds": diag}
