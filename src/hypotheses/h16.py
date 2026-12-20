"""H16: head-to-head matters beyond strength. Last 6 meetings: mean (actual - Elo-expected) score for today's home side, shrunk towards 0."""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .base import Spec
from .util import date_groups
from .. import config as C


def extend(ctx, S, F):
    hist = defaultdict(list)                       # frozenset pair -> list of (home team of that meeting, res_h)
    h, a, r = F.home.values, F.away.values, F.res_h.values
    out = np.zeros(len(F))
    for idx in date_groups(F):
        for i in idx:
            past = hist[frozenset((h[i], a[i]))][-C.HYP_H2H_N:]
            out[i] = sum(x if ht == h[i] else -x for ht, x in past) / (len(past) + C.HYP_H2H_SHRINK)
        for i in idx:
            hist[frozenset((h[i], a[i]))].append((h[i], r[i]))
    F["h2h_res"] = out
    return F


SPEC = Spec(id="16", title="Head-to-head matters beyond strength", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "h2h_res"], extend=extend, key_dirs={"h2h_res": +1},
            baseline_text="tuned Elo difference + home advantage", feature_text="last 6 meetings: actual minus Elo-expected score for the home side, shrunk with 6 pseudo-meetings")
