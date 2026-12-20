"""Build data/stadiums.csv: one row per ground used for a Premier League match 2012/13-2025/26, with coordinates read from
the infobox of the ground's Wikipedia article (raw wikitext, cached in data/raw/wikipedia/stadiums). Run: python -m src.hypotheses.stadium_csv
Nothing is filled from memory: a ground whose article has no parsable coordinate is left blank and reported."""
from __future__ import annotations

import re
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

from .. import config as C

CACHE = C.ROOT / "data" / "raw" / "wikipedia" / "stadiums"
# Transfermarkt `stadium` text -> Wikipedia article title (a lookup of names only; coordinates come from the article)
ARTICLE = {
    "Emirates Stadium": "Emirates Stadium", "Villa Park": "Villa Park", "Vitality Stadium": "Vitality Stadium",
    "Gtech Community Stadium": "Brentford Community Stadium", "AMEX Stadium": "Falmer Stadium", "Turf Moor": "Turf Moor",
    "Cardiff City Stadium": "Cardiff City Stadium", "Stamford Bridge": "Stamford Bridge (stadium)", "Selhurst Park": "Selhurst Park",
    "Goodison Park": "Goodison Park", "Hill Dickinson Stadium": "Everton Stadium", "Craven Cottage": "Craven Cottage",
    "John Smith's Stadium": "Kirklees Stadium", "MKM Stadium": "MKM Stadium", "Portman Road": "Portman Road",
    "Elland Road": "Elland Road", "King Power Stadium": "King Power Stadium", "Anfield": "Anfield", "Kenilworth Road": "Kenilworth Road",
    "Etihad Stadium": "City of Manchester Stadium", "Old Trafford": "Old Trafford", "Riverside Stadium": "Riverside Stadium",
    "St James' Park": "St James' Park", "Carrow Road": "Carrow Road", "The City Ground": "City Ground", "Loftus Road Stadium": "Loftus Road",
    "Select Car Leasing Stadium": "Madejski Stadium", "Bramall Lane": "Bramall Lane", "St Mary's Stadium": "St Mary's Stadium",
    "bet365 Stadium": "Bet365 Stadium", "Stadium of Light": "Stadium of Light", "Swansea.com Stadium": "Swansea.com Stadium",
    "White Hart Lane": "White Hart Lane", "Wembley Stadium": "Wembley Stadium", "Tottenham Hotspur Stadium": "Tottenham Hotspur Stadium",
    "Vicarage Road": "Vicarage Road", "The Hawthorns": "The Hawthorns", "Boleyn Ground": "Boleyn Ground", "London Stadium": "London Stadium",
    "DW Stadium": "DW Stadium", "Molineux Stadium": "Molineux Stadium",
}
UA = "PLPredictor-research/1.0 (personal hobby project)"


def coords(title: str):
    """(resolved title, lat, lon) from Wikipedia's coordinates API (follows redirects; includes coordinates stored in Wikidata). Cached."""
    import json
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (re.sub(r"[^A-Za-z0-9]+", "_", title) + ".coord.json")
    if not f.exists():
        url = ("https://en.wikipedia.org/w/api.php?action=query&prop=coordinates&redirects=1&format=json&colimit=1&titles=" + urllib.parse.quote(title))
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        for wait in (0, 20, 60, 120):
            time.sleep(wait)
            try:
                f.write_text(urllib.request.urlopen(req, timeout=30).read().decode("utf-8")); break
            except urllib.error.HTTPError as e:
                if e.code != 429: raise
        time.sleep(3)
    q = json.loads(f.read_text())["query"]
    pg = next(iter(q["pages"].values()))
    c = (pg.get("coordinates") or [None])[0]
    return pg.get("title", title), (c["lat"] if c else None), (c["lon"] if c else None)


def main() -> None:
    from . import tm
    pl = tm.pl_games()
    used = pl.groupby("stadium").agg(first=("date", "min"), last=("date", "max"), n=("date", "size"), club=("home", lambda s: "/".join(sorted(set(s))))).reset_index()
    rows = []
    for _, r in used.iterrows():
        art, lat, lon = coords(ARTICLE[r.stadium])
        rows.append(dict(stadium_tm=r.stadium, club=r.club, wikipedia_article=art, lat=lat, lon=lon,
                         source_url="https://en.wikipedia.org/wiki/" + urllib.parse.quote(art.replace(" ", "_")), matches_in_data=r.n, first_match=r["first"].date(), last_match=r["last"].date()))
    df = pd.DataFrame(rows).sort_values(["club", "first_match"])
    df.to_csv(C.ROOT / "data" / "stadiums.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
