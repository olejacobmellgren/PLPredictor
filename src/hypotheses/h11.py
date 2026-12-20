"""H11: some referees increase home advantage. Referee's past (actual - Elo-expected) home score, shrunk by 30 pseudo-matches. Assumes the appointment is known before kickoff."""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .base import Spec
from .util import date_groups, norm_ref
from .. import config as C


def extend(ctx, S, F):
    ref = F.referee.map(norm_ref).values
    tot, cnt = defaultdict(float), defaultdict(int)
    eff = np.zeros(len(F))
    for idx in date_groups(F):
        for i in idx:
            eff[i] = tot[ref[i]] / (cnt[ref[i]] + C.HYP_REF_SHRINK)
        for i in idx:
            tot[ref[i]] += F.res_h.values[i]; cnt[ref[i]] += 1
    F["ref_eff"] = eff
    return F


SPEC = Spec(id="11", title="Some referees increase home advantage", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "ref_eff"], extend=extend, key_dirs={"ref_eff": +1},
            baseline_text="tuned Elo difference + home advantage", feature_text="referee's past mean (actual - Elo-expected) home score, shrunk by 30 pseudo-matches; caveat: assumes the referee is known before kickoff")
