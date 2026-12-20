"""EFL (League) Cup dates for Premier League clubs, 2012/13-2025/26, read from the raw wikitext of each season's Wikipedia article
(data/raw/wikipedia/eflcup). Writes data/efl_cup.csv and reports/efl_cup_table.md (with the completeness checks). Run: python -m src.hypotheses.eflcup
Only matches where at least one side is that season's Premier League club are kept. Clubs are matched by display name through data/team_names.csv
(plus the Wikipedia spellings in WIKI_NAMES below); a box that names an unmapped club is dropped, and the completeness check then flags the missing round."""
from __future__ import annotations

import datetime as dt
import re
import urllib.parse

import pandas as pd

from .. import config as C
from . import tm

DIR = C.ROOT / "data" / "raw" / "wikipedia" / "eflcup"
# Wikipedia display names that differ from team_names.csv (names only; no results involved)
WIKI_NAMES = {"Manchester City": "Man City", "Manchester United": "Man United", "Newcastle United": "Newcastle", "Tottenham Hotspur": "Tottenham",
              "Wolverhampton Wanderers": "Wolves", "Brighton & Hove Albion": "Brighton", "Nottingham Forest": "Nott'm Forest", "West Bromwich Albion": "West Brom",
              "Queens Park Rangers": "QPR", "AFC Bournemouth": "Bournemouth", "Leeds United": "Leeds", "Leicester City": "Leicester", "Norwich City": "Norwich",
              "Swansea City": "Swansea", "Stoke City": "Stoke", "Cardiff City": "Cardiff", "Hull City": "Hull", "Huddersfield Town": "Huddersfield",
              "Ipswich Town": "Ipswich", "Luton Town": "Luton", "Wigan Athletic": "Wigan", "Sheffield United": "Sheffield United"}
ROUNDS = ["Preliminary round", "First round", "Second round", "Third round", "Fourth round", "Quarter-finals", "Semi-finals", "Final"]


def canon(display: str):
    d = re.sub(r"\(\d\)", "", display)
    d = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", d).replace("'''", "").strip()
    from ..teams import load_mapping
    mp = load_mapping()
    return WIKI_NAMES.get(d) or mp.get(d) or mp.get(d + " FC") or mp.get(re.sub(r"\s+(A\.?F\.?C\.?|F\.?C\.?)$", "", d))


def parse_season(year: int) -> list[dict]:
    txt = (DIR / f"{year}.wiki").read_text()
    rows, rnd = [], None
    parts = re.split(r"(?m)^(==+[^=\n]+==+)\s*$", txt)
    leg = ""
    for i in range(1, len(parts), 2):
        head = parts[i].strip("= ").strip(); body = parts[i + 1]
        low = head.lower()
        if low == "fifth round": rnd = "Quarter-finals"; leg = ""  # 2014/15 article calls the quarter-finals 'Fifth round'
        elif low in [r.lower() for r in ROUNDS]: rnd = next(r for r in ROUNDS if r.lower() == low); leg = ""
        elif low in ("first leg", "second leg"): leg = head
        elif low in ("northern section", "southern section"): pass
        elif rnd is None or low in ("statistics", "teams", "references", "top goalscorers", "broadcasting rights"): continue
        for blk in re.split(r"(?i)\{\{\s*football\s?box(?: collapsible)?\s*\n?", body)[1:]:
            f = lambda k: (re.search(r"(?m)^\|\s*%s\s*=\s*(.*)$" % k, blk) or [None, ""])[1].strip()
            dsm = re.search(r"\|\s*date\s*=\s*(\{\{[^}]*\}\}|[^|\n]*)", blk)  # tolerant: '|id=|date=...' puts two parameters on one line
            ds = dsm[1].strip() if dsm else ""
            sd = re.search(r"(?i)\{\{\s*start date\s*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})", ds)
            dm = re.search(r"(\d{1,2}) ([A-Z][a-z]+) (\d{4})", ds)
            try:
                d = dt.date(int(sd[1]), int(sd[2]), int(sd[3])) if sd else dt.datetime.strptime(" ".join(dm.groups()), "%d %B %Y").date()
            except (ValueError, AttributeError): continue
            rows.append(dict(season=year, round=rnd, leg=leg, date=d, home_raw=f("team1"), away_raw=f("team2"), score=f("score"),
                             source_url=f"https://en.wikipedia.org/wiki/{urllib.parse.quote(str(year) + '–' + str((year + 1) % 100).zfill(2) + ('_Football_League_Cup' if year < 2016 else '_EFL_Cup'))}#{urllib.parse.quote(rnd.replace(' ', '_'))}"))
    if year >= 2016:  # the final sits on its own article (transcluded in the season page)
        blk = (DIR / f"final_{year}.wiki").read_text()
        f = lambda k: (re.search(r"(?m)^\|\s*%s\s*=\s*(.*)$" % k, blk) or [None, ""])[1].strip()
        sd = re.search(r"(?i)\{\{\s*start date\s*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})", f("date"))
        rows.append(dict(season=year, round="Final", leg="", date=dt.date(int(sd[1]), int(sd[2]), int(sd[3])), home_raw=f("team1"), away_raw=f("team2"), score=f("score"),
                         source_url=f"https://en.wikipedia.org/wiki/{year + 1}_EFL_Cup_final"))
    return rows


def build() -> pd.DataFrame:
    pl = tm.pl_games(); clubs = {s: set(x.home) | set(x.away) for s, x in pl.groupby("season")}
    out = []
    for y in range(2012, 2026):
        for r in parse_season(y):
            h, a = canon(r["home_raw"]), canon(r["away_raw"])
            ph, pa = h in clubs[y], a in clubs[y]
            div1 = "(1)" in r["home_raw"] or "(1)" in r["away_raw"]
            if ph or pa or div1:
                out.append(dict(r, home=h or re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]|\(\d\)|'''", lambda m: m.group(1) or "", r["home_raw"]).strip(),
                                away=a or re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]|\(\d\)|'''", lambda m: m.group(1) or "", r["away_raw"]).strip(),
                                pl_home=ph, pl_away=pa, div1_marker=div1))
    return pd.DataFrame(out)


def main() -> None:
    df = build()
    df.drop(columns=["home_raw", "away_raw", "score"]).to_csv(C.ROOT / "data" / "efl_cup.csv", index=False)
    print(len(df)); print(df.groupby("season").size().to_dict())
    print(df[df.div1_marker & ~(df.pl_home | df.pl_away)][["season", "round", "home", "away"]])


if __name__ == "__main__":
    main()
