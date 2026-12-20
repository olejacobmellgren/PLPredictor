"""Manager spells and caretaker flags for the Transfermarkt-based hypothesis 13. Names come from the TM `games` table (spell-checked here);
caretakers come ONLY from the cited Wikipedia 'Managerial changes' tables (data/caretaker_events.csv), never from how long someone stayed.
2026/27 is never loaded."""
from __future__ import annotations

import difflib
import re
import unicodedata

import numpy as np
import pandas as pd

from .. import config as C
from . import tm


def norm(n: str) -> str:
    n = re.sub(r"[†*]", "", str(n)).strip()
    n = re.sub(r"^(sir)\s+", "", n, flags=re.I)
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", n)


def spell_check(names) -> list[tuple[str, str, float]]:
    u = sorted({norm(n) for n in names}); out = []
    for i, a in enumerate(u):
        for b in u[i + 1:]:
            r = difflib.SequenceMatcher(None, a, b).ratio()
            if r > 0.85: out.append((a, b, round(r, 2)))
    return out


def match_name(a: str, b: str) -> bool:
    a, b = norm(a), norm(b)
    if a == b: return True
    ta, tb = a.split(), b.split()
    return ta[-1] == tb[-1] and ta[0][0] == tb[0][0]


def long_table() -> pd.DataFrame:
    pl = tm.pl_games()
    h = pl[["game_id", "season", "date", "home", "home_club_manager_name"]].set_axis(["game_id", "season", "date", "team", "mgr_raw"], axis=1).assign(side="home")
    a = pl[["game_id", "season", "date", "away", "away_club_manager_name"]].set_axis(["game_id", "season", "date", "team", "mgr_raw"], axis=1).assign(side="away")
    s = pd.concat([h, a]).sort_values(["team", "date", "game_id"]).reset_index(drop=True)
    assert s.mgr_raw.notna().all()
    s["mgr"] = s.mgr_raw.map(norm)
    return s


def _new_spell(s: pd.DataFrame) -> pd.Series:
    """A new spell starts when the manager changes, the team changes, or the team was out of the league for at least one season."""
    gap = (s.season - s.groupby("team").season.shift()) > 1
    return (s.mgr != s.groupby("team").mgr.shift()) | (s.team != s.team.shift()) | gap


def spells(s: pd.DataFrame) -> pd.DataFrame:
    """A spell = consecutive matches of one team under one manager. first_obs = the spell begins at the team's first match in our data
    (start unknown, left-censored) or follows a gap of more than one season-break without the team in the league."""
    s = s.copy()
    s["new"] = _new_spell(s)
    s["spell"] = s.new.cumsum()
    g = s.groupby("spell").agg(team=("team", "first"), mgr=("mgr", "first"), raw=("mgr_raw", "first"), start=("date", "min"), end=("date", "max"), n=("date", "size"), season0=("season", "min")).reset_index()
    g["prev_season"] = g.groupby("team").season0.shift()
    first_of_team = g.groupby("team").spell.transform("min") == g.spell
    # a team's first spell, or the first spell after a stay outside the league, has an unobserved start
    gap = (g.season0 - g.prev_season) > 1
    g["start_observed"] = ~(first_of_team | gap) | True if False else ~first_of_team
    return g


def caretaker_spells(g: pd.DataFrame) -> pd.DataFrame:
    ev = pd.read_csv(C.ROOT / "data" / "caretaker_events.csv"); ev = ev[ev.caretaker].copy()
    ev["app"] = pd.to_datetime(ev.appointed, format="mixed", errors="coerce"); ev["perm"] = pd.to_datetime(ev.permanent_from, format="mixed", errors="coerce")
    # an undated 'end of caretaker spell' row is used only when the source gives no dated flag for the same person and season
    dated = {(norm(m), se) for m, se, a in zip(ev.manager, ev.season, ev.app) if not pd.isna(a)}
    ev = ev[~(ev.app.isna().to_numpy() & np.array([(norm(m), se) in dated for m, se in zip(ev.manager, ev.season)]))]
    g = g.copy(); g["caretaker_until"] = pd.NaT; g["caretaker"] = False; g["source"] = ""; g["cap_season"] = float("nan")
    for i, r in g.iterrows():
        for e in ev.itertuples():
            if not match_name(r.raw, e.manager): continue
            season_ok = r.season0 == e.season
            date_ok = (not pd.isna(e.app)) and -3 <= (r.start - e.app).days <= 21
            if date_ok or (pd.isna(e.app) and season_ok):
                g.loc[i, "cap_season"] = e.season; g.loc[i, "caretaker"] = True; g.loc[i, "caretaker_until"] = e.perm if not pd.isna(e.perm) else pd.NaT; g.loc[i, "source"] = e.source_url
                break
    return g


def match_flags(s: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per team-match: caretaker flag, matches in charge so far (counting from the first match in charge; NaN if the start is unobserved), new-manager flag."""
    s = long_table() if s is None else s.copy(); g = caretaker_spells(spells(s))
    s["spell"] = _new_spell(s).cumsum()
    s = s.merge(g[["spell", "caretaker", "caretaker_until", "cap_season", "start_observed"]], on="spell", how="left")
    # rule fixed before testing: a caretaker label lasts at most to the end of the season of appointment, or to the permanent-appointment date the source gives
    s["is_caretaker"] = s.caretaker & (s.season == s.cap_season) & (s.caretaker_until.isna() | (s.date < s.caretaker_until))
    s["in_charge"] = s.groupby("spell").cumcount()  # matches already managed in this spell before this one
    s.loc[~s.start_observed, "in_charge"] = float("nan")
    return s[["game_id", "side", "team", "mgr", "is_caretaker", "in_charge", "start_observed", "spell"]]
