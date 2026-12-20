"""Download raw data. Usage: python -m src.update_data [--force] [--only datahub|footballdata|fpl]

Raw files are stored unchanged under data/raw/<source>/. Existing files are kept unless --force is
given, except the current season files, which are always refreshed because they change weekly.
Failures are collected and reported at the end; nothing is silently skipped.
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date

import requests

from . import config as C


@dataclass
class Job:
    source: str
    url: str
    dest: str          # relative to data/raw
    refresh: bool = False   # always re-download (live season files)


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = C.USER_AGENT
    return s


def _fetch(job: Job, force: bool) -> tuple[Job, str, str]:
    dest = C.DATA_RAW / job.dest
    if dest.exists() and dest.stat().st_size > 0 and not (force or job.refresh):
        return job, "cached", ""
    dest.parent.mkdir(parents=True, exist_ok=True)
    last = ""
    for attempt in range(3):
        try:
            r = _session().get(job.url, timeout=C.HTTP_TIMEOUT)
            if r.status_code == 200 and r.content:
                dest.write_bytes(r.content)
                return job, "ok", ""
            last = f"HTTP {r.status_code}"
            if r.status_code == 404:
                break
        except requests.RequestException as e:      # network error: retry
            last = type(e).__name__
        time.sleep(1.5 * (attempt + 1))
    return job, "FAILED", last


def current_season_start(today: date | None = None) -> int:
    today = today or date.today()
    return today.year if today.month >= 7 else today.year - 1


def datahub_jobs() -> list[Job]:
    cur = current_season_start()
    return [Job("datahub", C.DATAHUB_BASE.format(code=C.season_code(y)),
                f"datahub/season-{C.season_code(y)}.csv", refresh=(y >= cur - 1))
            for y in range(C.FIRST_SEASON_START, C.LAST_DATAHUB_SEASON_START + 1)]


def footballdata_jobs() -> list[Job]:
    cur = current_season_start()
    return [Job("footballdata", C.FOOTBALL_DATA_BASE.format(code=C.season_code(y)),
                f"footballdata/E0_{C.season_code(y)}.csv", refresh=(y >= cur))
            for y in range(C.FIRST_SEASON_START, cur + 1)]


def fpl_jobs() -> list[Job]:
    jobs: list[Job] = []
    for season in C.FPL_SEASONS:
        base = f"{C.FPL_RAW_BASE}/{season}"
        jobs.append(Job("fpl", f"{base}/{'teams/teams.csv' if season == '2024-2025' else 'teams.csv'}",
                        f"fpl/{season}/teams.csv", refresh=True))
        files = ["matches.csv"] if season == "2024-2025" else ["matches.csv", "fixtures.csv"]
        for gw in range(1, C.N_GAMEWEEKS + 1):
            for f in files:
                rel = C.fpl_gw_path(season, gw, f)
                url = f"{C.FPL_RAW_BASE}/" + urllib.parse.quote(rel)
                jobs.append(Job("fpl", url, f"fpl/{season}/GW{gw}/{f}", refresh=(season != "2024-2025")))
    return jobs + fpl_player_jobs()


def fpl_player_jobs() -> list[Job]:
    """Player-level files used by the team-news stage (injuries, suspensions, lineups, player value)."""
    jobs: list[Job] = []
    for season in C.FPL_SEASONS:
        live = season != "2024-2025"
        base = f"{C.FPL_RAW_BASE}/{season}"
        ps = "playerstats/playerstats.csv" if season == "2024-2025" else "playerstats.csv"
        pl = "players/players.csv" if season == "2024-2025" else "players.csv"
        jobs.append(Job("fpl", f"{base}/{ps}", f"fpl/{season}/playerstats.csv", refresh=live))
        jobs.append(Job("fpl", f"{base}/{pl}", f"fpl/{season}/players.csv", refresh=live))
        for gw in range(1, C.N_GAMEWEEKS + 1):
            if season == "2024-2025":
                rel = f"{season}/playermatchstats/GW{gw}/playermatchstats.csv"
                files = [("playermatchstats.csv", rel)]
            else:
                files = [(f, C.fpl_gw_path(season, gw, f)) for f in ("playermatchstats.csv",)]
                if season == "2025-2026":
                    files.append(("lineups.csv", C.fpl_gw_path(season, gw, "lineups.csv")))
            for fname, rel in files:
                jobs.append(Job("fpl", f"{C.FPL_RAW_BASE}/" + urllib.parse.quote(rel), f"fpl/{season}/GW{gw}/{fname}", refresh=live))
    return jobs


def run(only: str | None, force: bool) -> int:
    jobs: list[Job] = []
    if only in (None, "datahub"):
        jobs += datahub_jobs()
    if only in (None, "footballdata"):
        jobs += footballdata_jobs()
    if only in (None, "fpl"):
        jobs += fpl_jobs()
    print(f"{len(jobs)} files to check ...")
    results = []
    with ThreadPoolExecutor(C.HTTP_WORKERS) as ex:
        for res in ex.map(lambda j: _fetch(j, force), jobs):
            results.append(res)
    for src in sorted({j.source for j, _, _ in results}):
        sub = [r for r in results if r[0].source == src]
        n = {k: sum(1 for r in sub if r[1] == k) for k in ("ok", "cached", "FAILED")}
        print(f"  {src:13s} downloaded={n['ok']:3d} cached={n['cached']:3d} failed={n['FAILED']:3d}")
    failed = [(j, why) for j, st, why in results if st == "FAILED"]
    for j, why in failed:
        print(f"  FAILED {j.dest}: {why}  ({j.url})")
    return 1 if failed else 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="re-download everything")
    ap.add_argument("--only", choices=["datahub", "footballdata", "fpl"])
    a = ap.parse_args()
    sys.exit(run(a.only, a.force))


if __name__ == "__main__":
    main()
