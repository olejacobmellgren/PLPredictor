"""H13: a new manager improves results. Medium design (Transfermarkt manager of record per match, 2012/13+).
Per side: nm = a permanent (non-caretaker) manager in his first NM_N matches in charge (count starts at his first match, caretaker spell included for those who were
made permanent); ct = caretaker/interim manager (cited Wikipedia list, `caretakers.py`). A spell whose start is outside our data (first season of a club, return after relegation) is never 'new'."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .base import Spec
from . import managers

NM_N = 6


def team_flags() -> pd.DataFrame:
    f = managers.match_flags()
    f["nm"] = ((~f.is_caretaker) & f.start_observed & (f.in_charge < NM_N)).astype(float)
    f["ct"] = f.is_caretaker.astype(float)
    return f


def attach(F: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    """Join flags to our matches by (season, home, away). Rows are matched on the TM game id through the match key."""
    pl = __import__("src.hypotheses.tm", fromlist=["x"]).pl_games()[["game_id", "season", "home", "away"]]
    pl["match_id"] = pl.season.astype(str) + "|" + pl.home + "|" + pl.away
    h = f[f.side == "home"].merge(pl[["game_id", "match_id"]], on="game_id")[["match_id", "nm", "ct"]].rename(columns={"nm": "nm_h", "ct": "ct_h"})
    a = f[f.side == "away"].merge(pl[["game_id", "match_id"]], on="game_id")[["match_id", "nm", "ct"]].rename(columns={"nm": "nm_a", "ct": "ct_a"})
    return F.merge(h, on="match_id", how="left").merge(a, on="match_id", how="left")


def extend(ctx, S, F):
    return attach(F, team_flags())


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="13", title="A new manager improves results", window="medium", base_cols=LP, cand_cols=LP + ["nm_h", "nm_a", "ct_h", "ct_a"], extend=extend, key_dirs={"nm_h": +1, "nm_a": -1},
            baseline_text="the long model's out-of-sample probabilities (log), recalibrated",
            feature_text=f"flags for a new permanent manager in his first {NM_N} matches in charge and for caretaker managers (separate group; caretakers from the cited Wikipedia 'Managerial changes' tables), home and away")
