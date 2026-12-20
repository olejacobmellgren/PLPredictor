"""Bookmaker odds for upcoming matches, from football-data.co.uk's fixtures file (python -m src.odds_fixtures).

BENCHMARK DISPLAY ONLY: the odds are shown next to the model's probabilities and never used as a feature.
Each fetch is stored as a new snapshot row; nothing is overwritten. Matches without odds simply have no row (nothing is guessed)."""
from __future__ import annotations

import io

import pandas as pd
import requests

from . import config as C
from . import db
from .teams import to_canonical

# (home, draw, away) column prefixes in order of preference; market average first, then Bet365
SOURCES = [("AvgH", "AvgD", "AvgA", "Market average"), ("B365H", "B365D", "B365A", "Bet365")]


def margin_free(h: float, d: float, a: float) -> tuple[float, float, float]:
    """Decimal odds -> probabilities that add to 100% (the bookmaker's margin is divided out proportionally)."""
    inv = [1 / h, 1 / d, 1 / a]; t = sum(inv)
    return tuple(x / t for x in inv)


def parse(csv_text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(csv_text.lstrip("\ufeff")), on_bad_lines="skip", index_col=False)
    df = df[df.Div == "E0"].copy()
    if df.empty:
        return df
    df["HomeTeam"] = to_canonical(df.HomeTeam, "football-data fixtures"); df["AwayTeam"] = to_canonical(df.AwayTeam, "football-data fixtures")
    rows = []
    for r in df.itertuples(index=False):
        rd = r._asdict()
        for hc, dc, ac, label in SOURCES:
            h, d, a = rd.get(hc), rd.get(dc), rd.get(ac)
            if all(pd.notna(x) and float(x) > 1 for x in (h, d, a)):
                ph, pd_, pa = margin_free(float(h), float(d), float(a))
                rows.append(dict(home=rd["HomeTeam"], away=rd["AwayTeam"], date=pd.to_datetime(rd["Date"], dayfirst=True), source=label, odds_h=float(h), odds_d=float(d), odds_a=float(a), prob_h=ph, prob_d=pd_, prob_a=pa))
                break
    return pd.DataFrame(rows)


def store(con, odds: pd.DataFrame, now: str | None = None) -> dict:
    """Attach odds to scheduled matches (same pairing, date within a day) and append a snapshot row each."""
    now = now or db.now_iso()
    m = db.read(con, "SELECT match_id, home, away, match_date FROM matches WHERE status <> 'finished'")
    added = skipped = 0
    for r in odds.itertuples():
        c = m[(m.home == r.home) & (m.away == r.away) & ((pd.to_datetime(m.match_date) - r.date).abs() <= pd.Timedelta(days=1))]
        if len(c) != 1:
            skipped += 1; continue                                           # already played / no such open fixture
        added += con.execute("INSERT INTO odds(match_id,fetched_utc,source,odds_h,odds_d,odds_a,prob_h,prob_d,prob_a) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                             (c.match_id.iloc[0], now, r.source, r.odds_h, r.odds_d, r.odds_a, r.prob_h, r.prob_d, r.prob_a)).rowcount
    return {"stored": added, "skipped": skipped}


def main() -> None:
    resp = requests.get(C.FOOTBALL_DATA_FIXTURES, headers={"User-Agent": C.USER_AGENT}, timeout=30)
    resp.raise_for_status()
    odds = parse(resp.content.decode("utf-8-sig", errors="replace"))
    with db.session() as con:
        print("odds:", {"fixtures_with_odds": len(odds), **store(con, odds)})
        db.set_meta(con, "last_odds_fetch", db.now_iso())


if __name__ == "__main__":
    main()
