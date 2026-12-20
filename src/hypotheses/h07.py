"""H7: promoted teams need their own, learned starting rating that fades over the season."""
from __future__ import annotations

import numpy as np

from .base import Spec
from .core import run_elo
from .. import config as C


def extend(ctx, S, F):
    r = run_elo(F, ctx.params(S), learned=True)
    F["elo_diff_h7"] = (r.elo_h - r.elo_a).values
    # descriptive subset: a promoted/returning team still inside its first FADE_N league matches of the season
    teams = {int(s): set(g.home) | set(g.away) for s, g in F.groupby("season")}
    flag = np.zeros(len(F), bool)
    for s, g in F.groupby("season"):
        if s - 1 not in teams:
            continue
        promoted = teams[s] - teams[s - 1]
        cnt: dict = {}
        for i in g.index:
            for t in (F.home[i], F.away[i]):
                if t in promoted and cnt.get(t, 0) < C.HYP_FADE_N:
                    flag[i] = True
            cnt[F.home[i]] = cnt.get(F.home[i], 0) + 1; cnt[F.away[i]] = cnt.get(F.away[i], 0) + 1
    F["promo_early"] = flag
    return F


SPEC = Spec(id="7", title="Promoted teams need their own starting rating", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff_h7"], extend=extend,
            key_dirs={"elo_diff_h7": +1}, baseline_text="tuned Elo with one constant promoted prior", feature_text="learned promoted prior (mean end-of-season rating of earlier promoted teams) fading over 19 matches",
            subsets={"promoted team in its first 19 matches": "promo_early"})
