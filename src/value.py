"""Value-bet check: model probability against decimal odds. DISPLAY ONLY: the model never sees odds, and nothing here changes a prediction.

Edge = p * odds - 1 (expected profit per 1 NOK staked if the model's probability were exactly right). Odds come from the `odds` table:
the football-data market average by default, or Norsk Tipping odds typed in by hand, which win whenever they exist (see dash_data.odds_latest).
The model is about as good as the bookmakers, so a flagged edge is an estimate with a lot of noise, not a sure thing."""
from __future__ import annotations

import pandas as pd

from . import config as C
from . import db
from .odds_fixtures import margin_free

NT = "Norsk Tipping"                       # source label of hand-entered odds
OUTCOMES = ("H", "D", "A")


class OddsRejected(ValueError):
    pass


def edges(probs, odds) -> list[float]:
    """Expected profit per 1 NOK staked for home, draw, away."""
    return [float(p) * float(o) - 1.0 for p, o in zip(probs, odds)]


def flagged(probs, odds, min_edge: float = C.VALUE_MIN_EDGE) -> list[str]:
    """Outcomes whose edge is at least min_edge, best first."""
    e = edges(probs, odds)
    return [OUTCOMES[i] for i in sorted(range(3), key=lambda i: -e[i]) if e[i] >= min_edge]


def add_manual_odds(con, match_id: str, odds_h: float, odds_d: float, odds_a: float, now: str | None = None) -> None:
    """Store hand-typed Norsk Tipping odds as a new snapshot (older ones are kept). Only for an open match that has not kicked off."""
    o = (odds_h, odds_d, odds_a)
    if not all(x is not None and pd.notna(x) and float(x) > 1.0 for x in o):
        raise OddsRejected("Enter decimal odds above 1.00 for home, draw and away.")
    now = now or db.now_iso()
    m = con.execute("SELECT status, kickoff_utc FROM matches WHERE match_id=?", (match_id,)).fetchone()
    if m is None:
        raise OddsRejected("Unknown match.")
    if m["status"] != "scheduled" or (m["kickoff_utc"] and m["kickoff_utc"] <= now):
        raise OddsRejected("That match has already started or finished.")
    ph, pd_, pa = margin_free(*map(float, o))
    con.execute("INSERT OR REPLACE INTO odds(match_id,fetched_utc,source,odds_h,odds_d,odds_a,prob_h,prob_d,prob_a) VALUES (?,?,?,?,?,?,?,?,?)",
                (match_id, now, NT, *(round(float(x), 2) for x in o), ph, pd_, pa))
