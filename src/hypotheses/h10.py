"""H10: distance helps the home team; derbies reduce home advantage (medium design)."""
from __future__ import annotations

from functools import lru_cache

from .base import Spec
from .stadium_check import trips

DERBY_KM = 15.0


@lru_cache(maxsize=1)
def table():
    t = trips(); t["match_id"] = t.season.astype(str) + "|" + t.home + "|" + t.away
    t["dist100"] = t.km / 100.0; t["derby"] = (t.km <= DERBY_KM).astype(float)
    return t[["match_id", "dist100", "derby"]]


def extend(ctx, S, F):
    return F.merge(table(), on="match_id", how="left")


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="10", title="Distance helps home team; derbies reduce home advantage", window="medium", base_cols=LP, cand_cols=LP + ["dist100", "derby"], extend=extend, key_dirs={"dist100": +1, "derby": -1},
            baseline_text="the long model's out-of-sample probabilities (log), recalibrated", feature_text=f"distance (100 km) from the away club's own ground to the ground used, and a derby flag (15 km or less); grounds from data/stadiums.csv")
