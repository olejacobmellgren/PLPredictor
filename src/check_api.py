"""Gate for automatic lineups (Highlightly). Usage: python -m src.check_api

Checks, with the plan in .env (HIGHLIGHTLY_API_KEY, never printed): (1) the key works; (2) the Premier League id; (3) 2026/27 matches are visible;
(4) a lineup comes back for a recent match. Per the Highlightly docs lineups exist only from 40 minutes before kickoff until 120 minutes after, so a
lineup can only be tested for a match inside that window; if none is inside it, step 4 is reported as UNTESTED, not passed."""
from __future__ import annotations

import datetime as dt
import os
import sys

import requests

from . import config as C

BASE = "https://soccer.highlightly.net"


def read_key() -> str | None:
    if os.environ.get("HIGHLIGHTLY_API_KEY"):
        return os.environ["HIGHLIGHTLY_API_KEY"].strip()
    env = C.ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith("HIGHLIGHTLY_API_KEY="):
                return line.split("=", 1)[1].strip().strip("'\"") or None
    return None


def get(key: str, path: str, **params):
    r = requests.get(BASE + path, params=params, headers={"x-rapidapi-key": key}, timeout=C.HTTP_TIMEOUT)
    try:
        body = r.json()
    except ValueError:
        body = {}
    return r.status_code, body, r.headers.get("x-ratelimit-requests-remaining"), r.headers.get("x-ratelimit-requests-limit")


def main() -> int:
    key = read_key()
    if not key:
        print("HIGHLIGHTLY_API_KEY not found in .env. Nothing requested."); return 2
    st, b, rem, lim = get(key, "/leagues", leagueName="Premier League", countryName="England")
    print(f"/leagues Premier League -> HTTP {st}; plan={b.get('plan')}; requests remaining={rem} of {lim}")
    if st != 200:
        print(f"FAIL: key rejected or request failed: {b.get('message') or b.get('error') or b}"); return 1
    cands = [x for x in b.get("data", []) if x.get("name") == "Premier League"]
    print("candidates:", [(x.get("id"), x.get("name"), (x.get("country") or {}).get("name") if isinstance(x.get("country"), dict) else x.get("country"), [s.get("season") for s in x.get("seasons", [])][-3:]) for x in cands])
    if not cands:
        print("FAIL: could not find the Premier League"); return 1
    lid = cands[0]["id"]
    now = dt.datetime.now(dt.timezone.utc)
    seen = []
    for d in (now.date() - dt.timedelta(days=i) for i in range(0, 4)):
        st, b, rem, _ = get(key, "/matches", leagueId=lid, season=2026, date=d.isoformat(), limit=20)
        if st != 200:
            print(f"/matches date={d} -> HTTP {st}: {b.get('message') or b}"); print("FAIL: cannot list 2026/27 matches"); return 1
        seen += b.get("data", [])
        if any(m["state"]["description"] == "Finished" for m in seen):
            break
    print(f"2026/27 matches visible: {len(seen)}; plan: {(b.get('plan') or {}).get('tier')} - {(b.get('plan') or {}).get('message')}")
    done = [m for m in seen if m["state"]["description"] == "Finished"]
    if not done:
        print("FAIL: no finished 2026/27 match visible"); return 1
    m = done[-1]
    st, b, rem, lim = get(key, f"/lineups/{m['id']}")
    n = [len(sum(b.get(t, {}).get("initialLineup", []), [])) for t in ("homeTeam", "awayTeam")] if st == 200 else None
    print(f"/lineups for finished {m['homeTeam']['name']} v {m['awayTeam']['name']} ({m['date'][:10]}) -> HTTP {st}; starters per team={n}; requests remaining={rem} of {lim}")
    if n == [11, 11]:
        print("PASS: plan sees 2026/27 and returns a full lineup for a finished match."); return 0
    print("FAIL:", b.get("message") or b); return 1


if __name__ == "__main__":
    sys.exit(main())
