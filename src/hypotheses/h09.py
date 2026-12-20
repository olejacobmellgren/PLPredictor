"""H9: short rest hurts (medium design). Rest in days since the team's previous match in any competition, capped at 14."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from .. import config as C
from . import tm
from .base import Spec

CAP = 14


@lru_cache(maxsize=1)
def events() -> pd.DataFrame:
    """(team, date) of every match of a Premier League club 2012/13-2025/26 in the league and all other competitions."""
    g = tm.read("games", parse_dates=["date"]); g = g[(g.season >= 2012) & (g.season <= tm.LAST_SEASON) & (g.competition_id != "CGB")]
    cm = tm.club_map()
    a = pd.concat([g[["date", "home_club_id"]].rename(columns={"home_club_id": "c"}), g[["date", "away_club_id"]].rename(columns={"away_club_id": "c"})])
    a["team"] = a.c.map(cm); a = a.dropna(subset=["team"])[["team", "date"]]
    e = pd.read_csv(C.ROOT / "data" / "efl_cup.csv", parse_dates=["date"])
    b = pd.concat([e[e.pl_home][["home", "date"]].rename(columns={"home": "team"}), e[e.pl_away][["away", "date"]].rename(columns={"away": "team"})])
    return pd.concat([a, b]).drop_duplicates().sort_values(["team", "date"]).reset_index(drop=True)


def rest_features(F: pd.DataFrame, ev: pd.DataFrame) -> pd.DataFrame:
    by = {t: x.date.values for t, x in ev.groupby("team")}
    for side, col in (("h", "home"), ("a", "away")):
        r = np.full(len(F), float(CAP))
        for i, (t, d) in enumerate(zip(F[col].values, F.date.values)):
            dts = by.get(t)
            if dts is None: continue
            k = np.searchsorted(dts, d, side="left")      # events strictly before d
            if k: r[i] = min((d - dts[k - 1]) / np.timedelta64(1, "D"), CAP)
        F[f"rest_{side}"] = r
    F["rest_diff"] = F.rest_h - F.rest_a
    F["short_h"], F["short_a"] = (F.rest_h <= 3).astype(float), (F.rest_a <= 3).astype(float)
    return F


def extend(ctx, S, F):
    return rest_features(F, events())


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="9", title="Short rest hurts", window="medium", base_cols=LP, cand_cols=LP + ["rest_diff", "short_h", "short_a"], extend=extend, key_dirs={"short_h": -1, "short_a": +1, "rest_diff": +1},
            baseline_text="the long model's out-of-sample probabilities (log), recalibrated", feature_text="rest days since the previous match in any competition (cap 14), home minus away, and flags for 3 days or fewer; EFL Cup dates from Wikipedia")
