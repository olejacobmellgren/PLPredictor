"""H14: streaks matter beyond strength. Sum over the last 5 matches of (actual - Elo-expected) score, home minus away."""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .base import Spec
from .util import date_groups
from .. import config as C


def extend(ctx, S, F):
    hist = defaultdict(list)
    h, a, r = F.home.values, F.away.values, F.res_h.values
    out = np.zeros(len(F))
    for idx in date_groups(F):
        for i in idx:
            out[i] = sum(hist[h[i]][-C.HYP_STREAK_N:]) - sum(hist[a[i]][-C.HYP_STREAK_N:])
        for i in idx:
            hist[h[i]].append(r[i]); hist[a[i]].append(-r[i])
    F["streak_diff"] = out
    return F


SPEC = Spec(id="14", title="Streaks matter beyond strength", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "streak_diff"], extend=extend, key_dirs={"streak_diff": +1},
            baseline_text="tuned Elo difference + home advantage", feature_text="actual minus Elo-expected score over the last 5 matches, home minus away")
