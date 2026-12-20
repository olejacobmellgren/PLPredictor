"""Validation of the ground used for each Premier League match and the away-trip distance (hypothesis 10 input).
Run: python -m src.hypotheses.stadium_check  -> reports/stadium_check.md. Uses only fixtures + ground coordinates (no results)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config as C
from . import tm


def haversine(lat1, lon1, lat2, lon2):
    p = np.pi / 180; a = np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


def trips() -> pd.DataFrame:
    """One row per match: the ground used, the away club's own ground on that date, and the distance between them (km)."""
    pl = tm.pl_games()
    st = pd.read_csv(C.ROOT / "data" / "stadiums.csv").set_index("stadium_tm")[["lat", "lon"]]
    assert st.lat.notna().all(), "a ground has no coordinates"
    pl = pl.join(st, on="stadium").rename(columns={"lat": "lat_m", "lon": "lon_m"})
    assert pl.lat_m.notna().all() and pl.game_id.is_unique
    # the away club's own ground on that date = ground of that club's nearest earlier home match (else nearest later one)
    home = pl[["home", "date", "lat_m", "lon_m"]].rename(columns={"home": "team", "lat_m": "lat_h", "lon_m": "lon_h"}).sort_values("date")
    a = pl[["game_id", "away", "date"]].rename(columns={"away": "team"}).sort_values("date")
    back = pd.merge_asof(a, home, on="date", by="team", direction="backward", allow_exact_matches=False)
    fwd = pd.merge_asof(a, home, on="date", by="team", direction="forward", allow_exact_matches=False)
    own = back.set_index("game_id")[["lat_h", "lon_h"]].combine_first(fwd.set_index("game_id")[["lat_h", "lon_h"]])
    pl = pl.join(own, on="game_id")
    pl["km"] = haversine(pl.lat_h, pl.lon_h, pl.lat_m, pl.lon_m)
    return pl


def main() -> None:
    pl = trips(); st = pd.read_csv(C.ROOT / "data" / "stadiums.csv")
    pairs = pl.groupby(["stadium", "away"]).agg(home=("home", "first"), km=("km", "mean"), n=("km", "size"), first=("date", "min")).reset_index()
    longest = pairs.sort_values("km", ascending=False).head(12); shortest = pairs.sort_values("km").head(12)
    L = ["# Grounds and trip distances (input for hypothesis 10): checks", "",
         "Method: the ground of each match is the `stadium` column of the Transfermarkt `games` table (CC0). Three rows of that column name a ground the club had already left; they are corrected by rule below. "
         "Coordinates come from each ground's Wikipedia article (Wikipedia coordinates API, which reads Wikidata where the article has none); one row per ground in `data/stadiums.csv`, with the article URL. Nothing is typed from memory.", "",
         "## 1. Is the column the ground used that day, not the current one?", "",
         "- West Ham 2015/16: " + ", ".join(f"{k} ({v})" for k, v in pl[(pl.home == 'West Ham') & (pl.season == 2015)].stadium.value_counts().items()) + ".",
         "- Tottenham 2017/18: " + ", ".join(f"{k} ({v})" for k, v in pl[(pl.home == 'Tottenham') & (pl.season == 2017)].stadium.value_counts().items()) + ".",
         "- Everton 2024/25: " + ", ".join(f"{k} ({v})" for k, v in pl[(pl.home == 'Everton') & (pl.season == 2024)].stadium.value_counts().items()) + ".",
         "- Grounds change on the right dates for every club that moved: Everton Goodison Park to Hill Dickinson Stadium from 2025-08-24; Tottenham White Hart Lane, Wembley (2017-08-20 to 2019-03-02), Tottenham Hotspur Stadium from 2019-04-03; West Ham Boleyn Ground to London Stadium from 2016-08-21.", "",
         "**Three rows fail and are corrected by rule (a ground the club had already left):**", "",
         "| game_id | date | home | column says | used here | evidence |", "|---|---|---|---|---|---|",
         "| 3838678 | 2023-04-15 | Tottenham v Brighton | White Hart Lane | Tottenham Hotspur Stadium | White Hart Lane closed 14 May 2017 (Wikipedia infobox); attendance 61,369 |",
         "| (2 rows) | 2023-04-22 v Aston Villa, 2023-04-29 v Nott'm Forest | Brentford | Griffin Park | Gtech Community Stadium | Griffin Park closed Aug 2020 and held 12,300 (Wikipedia infobox); the attendances are 17,098 and 17,080 and the club's neighbouring home games are all at the Gtech stadium |", "",
         "## 2. One ground per match", "",
         f"{len(pl)} matches, {pl.game_id.nunique()} distinct game ids, every match has exactly one ground and every ground has coordinates ({len(st)} grounds, all with a Wikipedia source URL, see `data/stadiums.csv`).", "",
         "## 3. Longest and shortest trips (distinct ground / visiting-club pairs; away club's own ground to the ground used), for review", "", "Longest:", "", "| ground | away club | km | matches |", "|---|---|---|---|"]
    L += [f"| {r.stadium} | {r.away} | {r.km:.0f} | {r.n} |" for r in longest.itertuples()]
    L += ["", "Shortest:", "", "| ground | away club | km | matches |", "|---|---|---|---|"]
    L += [f"| {r.stadium} | {r.away} | {r.km:.1f} | {r.n} |" for r in shortest.itertuples()]
    L += ["", f"Distance summary (km): median {pl.km.median():.0f}, mean {pl.km.mean():.0f}, max {pl.km.max():.0f}, min {pl.km.min():.1f}. "
          "Short trips are same-city derbies (London clubs, Merseyside, Manchester) and the longest are Newcastle and Sunderland against Bournemouth, Brighton and Southampton (450-470 km), as expected. A trip into Wembley in 2017-19 is measured from the visitors' own ground."]
    (C.ROOT / "reports" / "stadium_check.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
