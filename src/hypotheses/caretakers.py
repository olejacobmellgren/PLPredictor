"""Caretaker / interim managers 2012/13-2025/26 from the 'Managerial changes' table of each season's Wikipedia Premier League article
(data/raw/wikipedia/plseason). Every incoming-manager cell marked '(caretaker)' or '(interim)' there is a caretaker. Unmarked rows are permanent appointments.
Writes data/caretaker_events.csv: season, manager (Wikipedia spelling), appointment text, caretaker flag, source_url. Run: python -m src.hypotheses.caretakers"""
from __future__ import annotations

import re
import urllib.parse

import pandas as pd

from .. import config as C

DIR = C.ROOT / "data" / "raw" / "wikipedia" / "plseason"
NAME = [r"\{\{\s*sortname\s*\|([^|}]*)\|([^|}]*)", r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]"]


def section(year: int) -> str:
    t = (DIR / f"{year}.wiki").read_text()
    i = re.search(r"===\s*Managerial changes\s*===", t).end(); sec = t[i:]
    j = re.search(r"\n==[^=]", sec); sec = sec[:j.start()] if j else sec
    sec = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", sec, flags=re.S)
    return sec[sec.index("{|"): sec.index("|}")]


def manager_names(cell: str) -> list[str]:
    """Every manager named in the cell (a cell can list two caretakers); notes in {{efn|...}} are removed first."""
    cell = re.sub(r"\{\{efn\|.*?\}\}", "", cell, flags=re.S)
    names = [f"{a.strip()} {b.strip()}" for a, b in re.findall(NAME[0], cell)]
    names += [m.strip() for m in re.findall(NAME[1], cell)]
    out = []
    for n in names:
        if n and n not in out and not re.search(r"(?i)^(file|image)", n): out.append(n)
    return out


def events(year: int) -> list[dict]:
    out = []
    for row in re.split(r"\n\|-[^\n]*\n", section(year))[1:]:
        cells = [c.strip() for c in re.split(r"\n\|(?!\|)", "\n" + row)[1:]]
        mc = [c for c in cells if re.search(r"sortname|flagicon|invoke:flag|\{\{flag", c)]
        if not mc: continue
        c = mc[-1] if len(mc) > 1 else mc[0]   # a row that only repeats the incoming manager (rowspan) has one manager cell
        names = manager_names(c)
        if len(mc) > 1 and re.search(r"(?i)end of (caretaker|interim) spell", row):  # the outgoing manager of this row was a caretaker too
            for nm in manager_names(mc[0]):
                out.append(dict(season=year, manager=nm, appointed="", caretaker=True, permanent_from="", via="end-of-spell row",
                                source_url="https://en.wikipedia.org/wiki/" + urllib.parse.quote(f"{year}–{(year + 1) % 100:02d}_Premier_League") + "#Managerial_changes"))
        if not names: continue
        dts = re.findall(r"\{\{dts\|([^}|]*)", row) or re.findall(r"\d{1,2} [A-Z][a-z]+ \d{4}", row)
        note = " ".join(re.findall(r"\{\{efn\|(.*?)\}\}", c, flags=re.S))
        cap = bool(re.search(r"(?i)\((caretakers?|interim)[^)]*\)", re.sub(r"\{\{efn\|.*?\}\}", "", c, flags=re.S)))
        perm = re.search(r"(?i)initially appointed as (?:a )?(?:caretaker|interim)[^.]*?permanent on (\d{1,2} [A-Z][a-z]+ \d{4})", note)
        for nm in names:
            out.append(dict(season=year, manager=nm, appointed=dts[-1] if dts else "", caretaker=cap or bool(perm), permanent_from=perm.group(1) if perm else "", via="incoming cell",
                            source_url="https://en.wikipedia.org/wiki/" + urllib.parse.quote(f"{year}–{(year + 1) % 100:02d}_Premier_League") + "#Managerial_changes"))
    return out


def main() -> None:
    df = pd.DataFrame([e for y in range(2012, 2026) for e in events(y)])
    df.to_csv(C.ROOT / "data" / "caretaker_events.csv", index=False)
    print(len(df), int(df.caretaker.sum())); print(df[df.caretaker][["season", "manager", "appointed", "permanent_from"]].to_string())


if __name__ == "__main__":
    main()
