"""Match provider player names to FPL players within ONE club. Never guesses silently: anything not matched is returned as unmatched."""
from __future__ import annotations

import html
import unicodedata
from dataclasses import dataclass

import pandas as pd

from . import config as C

POS_ETYPE = {"Goalkeeper": 1, "Defender": 2, "Midfielder": 3, "Forward": 4}
NICK = {"alex": "alexander", "ben": "benjamin", "will": "william", "joe": "joseph", "dan": "daniel", "matt": "matthew", "mo": "mohamed", "mohammed": "mohamed", "muhammad": "mohamed"}


def normalize(s) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", html.unescape(str(s)).lower()) if not unicodedata.combining(c))
    s = s.replace("ø", "o").replace("æ", "ae").replace("ð", "d").replace("ß", "ss").replace("-", " ").replace("'", "").replace(".", " ")
    return " ".join(NICK.get(t, t) for t in s.split())


@dataclass
class PMatch:
    hl_name: str
    fpl_web_name: str | None
    method: str


def load_overrides() -> dict[tuple[str, str], str]:
    if not C.PLAYER_OVERRIDES_FILE.exists():
        return {}
    df = pd.read_csv(C.PLAYER_OVERRIDES_FILE)
    return {(r.team, normalize(r.hl_name)): r.fpl_web_name for r in df.itertuples()}


def match_team(team: str, hl_players, pool: pd.DataFrame, overrides: dict | None = None) -> list[PMatch]:
    overrides = overrides or {}
    pool = pool[pool.team == team]
    rows = [dict(web=r.web_name, first=normalize(getattr(r, "first_name", "") or ""), second=normalize(getattr(r, "second_name", "") or ""),
                 webn=normalize(r.web_name), et=getattr(r, "etype", None)) for r in pool.itertuples()]
    out = []
    for p in hl_players:
        n = normalize(p.name); et = POS_ETYPE.get(p.position)
        toks = n.split()
        if (team, n) in overrides:
            out.append(PMatch(p.name, overrides[(team, n)], "manual override")); continue
        def pick(cands, how):
            cands = [c for c in cands]
            if len(cands) > 1 and et:
                cands = [c for c in cands if c["et"] == et] or cands
            return PMatch(p.name, cands[0]["web"], how) if len(cands) == 1 else None
        m = (pick([r for r in rows if f"{r['first']} {r['second']}".strip() == n], "full name")
             or pick([r for r in rows if r["webn"] == n], "web name")
             or (pick([r for r in rows if len(toks) >= 2 and len(toks[0]) == 1 and r["first"][:1] == toks[0] and (r["second"].endswith(" ".join(toks[1:])) or r["webn"] == " ".join(toks[1:]))], "initial + surname"))
             or pick([r for r in rows if toks and (set(toks) <= set((r["first"] + " " + r["second"]).split()) or set((r["first"] + " " + r["second"]).split()) <= set(toks)) and len(toks) >= 2], "name tokens")
             or pick([r for r in rows if toks and (toks[-1] == r["second"].split(" ")[-1] if r["second"] else False or toks[-1] == r["webn"])], "unique surname"))
        out.append(m or PMatch(p.name, None, "unmatched"))
    return out


def save_mapping(team: str, matches: list[PMatch], hl_players) -> None:
    rows = [dict(team=team, hl_id=p.id, hl_name=p.name, fpl_web_name=m.fpl_web_name, method=m.method) for p, m in zip(hl_players, matches)]
    old = pd.read_csv(C.PLAYER_MAP_FILE) if C.PLAYER_MAP_FILE.exists() else pd.DataFrame(columns=list(rows[0]))
    new = pd.concat([old, pd.DataFrame(rows)]).drop_duplicates(["team", "hl_name"], keep="last")
    new.to_csv(C.PLAYER_MAP_FILE, index=False)
