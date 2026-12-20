"""H5: squad value adds to Elo (medium design). Squads and values: src/hypotheses/squads.py (Transfermarkt, never the current club)."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from . import squads, tm
from .base import Spec

MIN_VALUED = 11


@lru_cache(maxsize=1)
def table():
    pl = tm.pl_games(); ev, lu = squads.events(); R = squads.squads(pl, ev, lu)
    R = R.merge(pl[["game_id", "season", "home", "away"]].rename(columns={"season": "s"}), on="game_id")
    R["match_id"] = R.s.astype(str) + "|" + R.home + "|" + R.away
    R["lv"] = np.where(R.valued >= MIN_VALUED, np.log(R.top_value.clip(lower=1.0)), np.nan)
    h = R[R.side == "home"].set_index("match_id").lv; a = R[R.side == "away"].set_index("match_id").lv
    return (h - a).rename("sv_diff").reset_index()


def extend(ctx, S, F):
    return F.merge(table(), on="match_id", how="left")


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="5", title="Squad value adds to Elo", window="medium", base_cols=LP, cand_cols=LP + ["sv_diff"], extend=extend, key_dirs={"sv_diff": +1},
            baseline_text="the long model's out-of-sample probabilities (log), recalibrated", feature_text="log summed market value of the 20 most valuable squad members (valuation dated before the match; squad from earlier lineups and transfers), home minus away; for testing only (data ends mid-2026)")
