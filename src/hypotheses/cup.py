"""FA Cup ties and eliminations of Premier League clubs from the Transfermarkt `games` table (competition FAC, 2012/13-2025/26).
A tie = all matches between the same two clubs in the same round family (round, its replay, its 'deciders'). The match that decided the tie = the LAST of them by date.
Loser = fewer goals in that match (a shootout is stored as the shootout score in the goal columns, e.g. the 2022 final 5:6) and is cross-checked against the
winner appearing in a later round. 2026/27 never loaded."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import tm

FAMILY = {"First Round": 1, "Second Round": 2, "Third Round": 3, "Fourth Round": 4, "Fifth Round": 5, "Round of 16": 5, "Sixth Round": 6, "Quarter-Finals": 6, "Semi-Finals": 7, "Final": 8}


def family(r: str) -> int:
    m = re.match(r"(\d)(?:st|nd|rd|th) round deciders", r)
    if m: return int(m.group(1))
    return FAMILY[re.sub(r" Replay$", "", r)]


def ties() -> tuple[pd.DataFrame, pd.DataFrame]:
    g = tm.read("games", parse_dates=["date"]); f = g[(g.competition_id == "FAC") & (g.season >= 2012) & (g.season <= tm.LAST_SEASON)].copy()
    return decide_ties(f)


def decide_ties(f: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    f = f.copy()
    f["fam"] = f["round"].map(family)
    f["pair"] = [tuple(sorted((h, a))) for h, a in zip(f.home_club_id, f.away_club_id)]
    f = f.sort_values(["date", "game_id"])
    last = f.groupby(["season", "fam", "pair"]).tail(1).copy()
    n_matches = f.groupby(["season", "fam", "pair"]).size().rename("n_matches").reset_index()
    last = last.merge(n_matches, on=["season", "fam", "pair"])
    last["draw"] = last.home_club_goals == last.away_club_goals
    last["loser"] = np.where(last.home_club_goals < last.away_club_goals, last.home_club_id, last.away_club_id)
    last["winner"] = np.where(last.home_club_goals < last.away_club_goals, last.away_club_id, last.home_club_id)
    # cross-check: the winner of a tie decided before the final should appear in a later round of that season
    later = f.groupby("season").apply(lambda x: {(c, fm) for c, fm in zip(pd.concat([x.home_club_id, x.away_club_id]), pd.concat([x.fam, x.fam]))}, include_groups=False)
    last["winner_advances"] = [(fam < 8) and any((w, k) in later[s] for k in range(fam + 1, 9)) for w, fam, s in zip(last.winner, last.fam, last.season)]
    last["loser_advances"] = [(fam < 8) and any((w, k) in later[s] for k in range(fam + 1, 9)) for w, fam, s in zip(last.loser, last.fam, last.season)]
    return last, f


def eliminations() -> pd.DataFrame:
    """One row per Premier League club eliminated: club (our name), season, date of the deciding match, round family."""
    last, _ = ties(); cm = tm.club_map()
    e = last[["season", "fam", "date", "loser", "winner", "n_matches", "draw", "winner_advances", "loser_advances"]].copy()
    e["team"] = e.loser.map(cm)
    pl = tm.pl_games(); in_pl = {(s, t) for s, h, a in zip(pl.season, pl.home, pl.away) for t in (h, a)}
    e = e[[(s, t) in in_pl for s, t in zip(e.season, e.team)]]       # only clubs that are in the Premier League that season
    return e[["season", "fam", "date", "team", "n_matches", "draw", "winner_advances", "loser_advances"]].reset_index(drop=True)


def fa_features(F: pd.DataFrame, elim: pd.DataFrame, window_days: int = 14) -> pd.DataFrame:
    """Per league match: for each side, eliminated in the previous `window_days` days (recent) or earlier in the same season (past). Only events dated strictly before the match."""
    out = {k: np.zeros(len(F)) for k in ("fa_rec_h", "fa_rec_a", "fa_past_h", "fa_past_a")}
    ev = elim.sort_values("date")
    byteam = {t: (x.date.values, x.season.values) for t, x in ev.groupby("team")}
    for side, col in (("h", "home"), ("a", "away")):
        for i, (t, d, s) in enumerate(zip(F[col].values, F.date.values, F.season.values)):
            if t not in byteam: continue
            dts, ss = byteam[t]
            ok = (ss == s) & (dts < d)
            if ok.any():
                age = (d - dts[ok]) / np.timedelta64(1, "D")
                out[f"fa_rec_{side}"][i] = float((age <= window_days).any()); out[f"fa_past_{side}"][i] = float((age > window_days).any())
    for k, v in out.items(): F[k] = v
    return F
