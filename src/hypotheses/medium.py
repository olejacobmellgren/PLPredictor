"""Medium design (approved 2026-12-20) for hypotheses that need Transfermarkt data (2012/13-2025/26, 14 seasons).
Offset: the long model's own probabilities for every match 2012/13-2025/26, each produced by the fold of ITS season (tuned Elo + logistic regression fitted on earlier
seasons only), so they are out-of-sample for every row including the 2012/13 and 2013/14 training rows. Folds S = 2014/15 ... 2025/26 (12 folds, 4,560 matches).
Baseline = small regularised logistic regression on the three log-probabilities; candidate = the same plus the hypothesis' features. Fitted on 2012/13 .. S-1,
C chosen from the usual grid by training on 2012/13 .. S-2 and validating on S-1. Everything else (bootstrap over rounds, BH 10%, verdicts) as in the long tests."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config as C
from . import core

FIRST_TM, FOLDS = 2012, list(range(2014, 2026))
LP = ["lpH", "lpD", "lpA"]


def offsets(ctx: core.Ctx, refresh: bool = False, seasons=None) -> pd.DataFrame:
    f = core.OUT_DIR / "long_offsets.csv"
    if seasons is None and f.exists() and not refresh and ctx.use_cache:
        return pd.read_csv(f)
    rows = []
    for S in (seasons or range(FIRST_TM, 2026)):
        F = ctx.frame(S); tr = F[(F.season >= C.MIN_TRAIN_SEASON) & (F.season < S)]; te = F[F.season == S]
        P, _ = core.fit_lr(tr, te, ["elo_diff"], S)
        rows.append(pd.DataFrame({"match_id": te.match_id.values, "season": S, "lpH": np.log(P[:, 0]), "lpD": np.log(P[:, 1]), "lpA": np.log(P[:, 2])}))
    o = pd.concat(rows, ignore_index=True)
    if seasons is None and ctx.use_cache and not ctx.fast:
        core.OUT_DIR.mkdir(parents=True, exist_ok=True); o.to_csv(f, index=False)
    return o


def _choose_C(tr, cols, S):
    a, b = tr[tr.season < S - 1], tr[tr.season == S - 1]
    if len(a) == 0 or len(b) == 0:          # no inner split exists (only H5, fold 2014: 2012/13 has no valuations): fixed C = 0.01
        return 0.01
    best, bl = C.HYP_C_GRID[0], 9.0
    for c in C.HYP_C_GRID:
        ll = core._ll(core._pipe(c).fit(a[cols].values, a.y.values).predict_proba(b[cols].values), b.y.values)
        if ll < bl: best, bl = c, ll
    return best


def _fit(tr, te, cols, S):
    mdl = core._pipe(_choose_C(tr, cols, S)).fit(tr[cols].values, tr.y.values)
    coef = mdl.steps[1][1].coef_
    return mdl.predict_proba(te[cols].values), {c: float(coef[0, j] - coef[2, j]) for j, c in enumerate(cols)}


def run_medium(spec, ctx: core.Ctx, seasons=None, verbose: bool = True):
    seasons = seasons or FOLDS
    off = offsets(ctx); allcols = sorted(set(spec.base_cols) | set(spec.cand_cols))
    rows, diag = [], []
    for S in seasons:
        F = ctx.frame(S); F = F[F.season >= FIRST_TM].merge(off[["match_id", *LP]], on="match_id", how="left").reset_index(drop=True)
        assert F[LP].notna().all().all(), "offset missing for a match"
        F = spec.extend(ctx, S, F)
        n0 = int((F.season == S).sum()); F = F.dropna(subset=allcols)
        tr, te = F[F.season < S], F[F.season == S]
        Pb, _ = _fit(tr, te, spec.base_cols, S); Pc, coef = _fit(tr, te, spec.cand_cols, S)
        y = te.y.values
        r = pd.DataFrame({"match_id": te.match_id.values, "season": S, "round_id": te.round_id.values, "ll_b": -np.log(Pb[np.arange(len(y)), y]), "ll_c": -np.log(Pc[np.arange(len(y)), y]),
                          "rps_b": core.rps(Pb, y), "rps_c": core.rps(Pc, y)})
        for label, col in spec.subsets.items(): r[f"sub_{label}"] = te[col].values.astype(bool)
        rows.append(r); diag.append({"fold": S, "n": len(te), "n_dropped": n0 - len(te), "coef": coef, "elo": list(map(float, [ctx.params(S).K, ctx.params(S).hfa, ctx.params(S).keep, ctx.params(S).prior]))})
        if verbose: print(f"  fold {S}: n={len(te)} (dropped {n0 - len(te)})  d(logloss)={r.ll_c.mean() - r.ll_b.mean():+.4f}", flush=True)
    return pd.concat(rows, ignore_index=True), {"folds": diag}
