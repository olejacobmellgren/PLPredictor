"""Stadium table for hypothesis 10 from Wikidata (CC0): home venue (P115) with start/end qualifiers and coordinates (P625).
Run: python -m src.hypotheses.stadiums  -> data/raw/wikidata/stadiums_raw.json and reports/stadium_table.md (to be CHECKED by a human before any use)."""
from __future__ import annotations

import json

import pandas as pd
import requests

from .. import config as C

LABELS = {"Arsenal": "Arsenal F.C.", "Aston Villa": "Aston Villa F.C.", "Birmingham": "Birmingham City F.C.", "Blackburn": "Blackburn Rovers F.C.", "Blackpool": "Blackpool F.C.", "Bolton": "Bolton Wanderers F.C.",
          "Bournemouth": "AFC Bournemouth", "Bradford": "Bradford City A.F.C.", "Brentford": "Brentford F.C.", "Brighton": "Brighton & Hove Albion F.C.", "Burnley": "Burnley F.C.", "Cardiff": "Cardiff City F.C.",
          "Charlton": "Charlton Athletic F.C.", "Chelsea": "Chelsea F.C.", "Coventry": "Coventry City F.C.", "Crystal Palace": "Crystal Palace F.C.", "Derby": "Derby County F.C.", "Everton": "Everton F.C.",
          "Fulham": "Fulham F.C.", "Huddersfield": "Huddersfield Town A.F.C.", "Hull": "Hull City A.F.C.", "Ipswich": "Ipswich Town F.C.", "Leeds": "Leeds United F.C.", "Leicester": "Leicester City F.C.",
          "Liverpool": "Liverpool F.C.", "Luton": "Luton Town F.C.", "Man City": "Manchester City F.C.", "Man United": "Manchester United F.C.", "Middlesbrough": "Middlesbrough F.C.", "Newcastle": "Newcastle United F.C.",
          "Norwich": "Norwich City F.C.", "Nott'm Forest": "Nottingham Forest F.C.", "Portsmouth": "Portsmouth F.C.", "QPR": "Queens Park Rangers F.C.", "Reading": "Reading F.C.", "Sheffield United": "Sheffield United F.C.",
          "Southampton": "Southampton F.C.", "Stoke": "Stoke City F.C.", "Sunderland": "Sunderland A.F.C.", "Swansea": "Swansea City A.F.C.", "Tottenham": "Tottenham Hotspur F.C.", "Watford": "Watford F.C.",
          "West Brom": "West Bromwich Albion F.C.", "West Ham": "West Ham United F.C.", "Wigan": "Wigan Athletic F.C.", "Wolves": "Wolverhampton Wanderers F.C."}


def query() -> list[dict]:
    vals = " ".join(f'"{v}"@en' for v in LABELS.values())
    q = f"""SELECT ?clubLabel ?venueLabel ?coord ?start ?end ?venue WHERE {{
      VALUES ?clubLabel {{ {vals} }}
      ?club rdfs:label ?clubLabel . ?club wdt:P31/wdt:P279* wd:Q476028 .
      ?club p:P115 ?st . ?st ps:P115 ?venue .
      OPTIONAL {{ ?st pq:P580 ?start }} OPTIONAL {{ ?st pq:P582 ?end }}
      OPTIONAL {{ ?venue wdt:P625 ?coord }}
      ?venue rdfs:label ?venueLabel . FILTER(LANG(?venueLabel)="en") }}"""
    r = requests.get("https://query.wikidata.org/sparql", params={"query": q, "format": "json"}, headers={"User-Agent": C.USER_AGENT, "Accept": "application/sparql-results+json"}, timeout=90)
    r.raise_for_status()
    return r.json()["results"]["bindings"]


def main() -> None:
    rows = query()
    (C.ROOT / "data" / "raw" / "wikidata").mkdir(parents=True, exist_ok=True)
    (C.ROOT / "data" / "raw" / "wikidata" / "stadiums_raw.json").write_text(json.dumps(rows))
    inv = {v: k for k, v in LABELS.items()}
    out = []
    for r in rows:
        coord = r.get("coord", {}).get("value", "")
        lon, lat = (coord.replace("Point(", "").replace(")", "").split() + [None, None])[:2] if coord else (None, None)
        out.append({"club": inv[r["clubLabel"]["value"]], "venue": r["venueLabel"]["value"], "lat": float(lat) if lat else None, "lon": float(lon) if lon else None,
                    "from": r.get("start", {}).get("value", "")[:10], "to": r.get("end", {}).get("value", "")[:10], "venue_id": r["venue"]["value"].rsplit("/", 1)[-1]})
    df = pd.DataFrame(out).sort_values(["club", "from", "venue"]).reset_index(drop=True)
    df.to_csv(C.ROOT / "reports" / "stadium_table_raw.csv", index=False)
    missing = sorted(set(LABELS) - set(df.club))
    L = ["# Stadium table (proposal, from Wikidata P115 'home venue'; NOT yet used)", "", "Coordinates in degrees. `from`/`to` are the dates Wikidata records for the club using that venue (blank = no date recorded). **Needs your check** before hypothesis 10 is run.", "",
         f"Clubs with no Wikidata match or venue: {missing or 'none'}", f"Rows without coordinates: {int(df.lat.isna().sum())}", "", df.to_markdown(index=False)]
    (C.ROOT / "reports" / "stadium_table.md").write_text("\n".join(L) + "\n")
    print(f"{len(df)} rows; clubs without a match: {missing}; rows without coords: {int(df.lat.isna().sum())}")


if __name__ == "__main__":
    main()
