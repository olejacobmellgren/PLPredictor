"""Transfermarkt (CC0 published download) loaders for the 'medium design' hypotheses. 2026/27 is never loaded.
Club ids map to our team names through data/transfermarkt_clubs.csv (club_id <-> canonical, one-to-one); unknown ids raise."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config as C

D = C.ROOT / "data" / "raw" / "transfermarkt"
LAST_SEASON = C.FINAL_TEST_SEASON - 1


def read(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(D / f"{name}.csv.gz", low_memory=False, **kw)


def club_map() -> pd.Series:
    df = pd.read_csv(C.ROOT / "data" / "transfermarkt_clubs.csv")
    assert df.club_id.is_unique and df.canonical.is_unique, "club id <-> team must be one-to-one"
    return df.set_index("club_id").canonical


def to_team(ids: pd.Series) -> pd.Series:
    cm = club_map(); unk = sorted(set(ids.dropna().astype(int)) - set(cm.index))
    if unk: raise ValueError(f"Transfermarkt club ids without a team mapping: {unk}. Add them to data/transfermarkt_clubs.csv")
    return ids.map(cm)


# Three rows in the `stadium` column name a ground the club had left (checked against Wikipedia, see reports/stadium_check.md).
STADIUM_FIX = {3838678: "Tottenham Hotspur Stadium"}  # game_id -> ground; Brentford rows are fixed by rule in pl_games


def pl_games() -> pd.DataFrame:
    g = read("games", parse_dates=["date"])
    pl = g[(g.competition_id == "GB1") & (g.season <= LAST_SEASON)].copy()
    pl["home"], pl["away"] = to_team(pl.home_club_id), to_team(pl.away_club_id)
    pl["stadium"] = pl.stadium.astype(str)
    pl.loc[pl.game_id.isin(STADIUM_FIX), "stadium"] = pl.game_id.map(STADIUM_FIX)
    pl.loc[(pl.home == "Brentford") & (pl.stadium == "Griffin Park"), "stadium"] = "Gtech Community Stadium"
    return pl.reset_index(drop=True)
