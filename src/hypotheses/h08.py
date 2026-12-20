"""H8: teams with something to play for do better late in the season (rule fixed in the plan, section 2)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .base import Spec
from .util import date_groups

ZONES = [(1, 1), (1, 4), (18, 20)]
LATE_BLOCK = 31


def open_flags(pts: np.ndarray, left: np.ndarray) -> np.ndarray:
    """1 if any zone (title, top 4, relegation) is still open for the team. Ranks in [A+1, B+1]; ties stay open; goal difference ignored."""
    mx = pts + 3 * left
    n = len(pts); fl = np.zeros(n, int)
    for t in range(n):
        o = np.arange(n) != t
        A = int((pts[o] > mx[t]).sum()); B = int((mx[o] >= pts[t]).sum())
        lo_r, hi_r = A + 1, B + 1
        for zl, zh in ZONES:
            if lo_r <= zh and hi_r >= zl and not (lo_r >= zl and hi_r <= zh):
                fl[t] = 1
    return fl


def stakes(m: pd.DataFrame) -> pd.DataFrame:
    out = np.ones((len(m), 2))
    for s, g in m.groupby("season"):
        teams = sorted(set(g.home) | set(g.away)); ix = {t: i for i, t in enumerate(teams)}
        pts = np.zeros(len(teams)); played = np.zeros(len(teams))
        gg = g.reset_index()
        for idx in date_groups(gg.drop(columns="index")):
            rows = gg.loc[idx]
            late = rows[rows.block >= LATE_BLOCK]
            if len(late):
                fl = open_flags(pts, 38 - played)
                for r in late.itertuples():
                    out[r.index] = (fl[ix[r.home]], fl[ix[r.away]])
            for r in rows.itertuples():
                ph, pa = (3, 0) if r.hg > r.ag else (1, 1) if r.hg == r.ag else (0, 3)
                pts[ix[r.home]] += ph; pts[ix[r.away]] += pa; played[ix[r.home]] += 1; played[ix[r.away]] += 1
    return pd.DataFrame({"match_id": m.match_id.values, "stakes_h": out[:, 0], "stakes_a": out[:, 1]})


def extend(ctx, S, F):
    return F.merge(ctx.cached("h08", lambda: stakes(ctx.m)), on="match_id", how="left")


SPEC = Spec(id="8", title="Teams with something to play for do better late on", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "stakes_h", "stakes_a"], extend=extend,
            key_dirs={"stakes_h": +1, "stakes_a": -1}, baseline_text="tuned Elo difference + home advantage", feature_text="flag per team: any of title / top 4 / relegation still open (last 80 matches of the season)")
