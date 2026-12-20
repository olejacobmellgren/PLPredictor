"""Lineup providers behind one small interface, so Highlightly / manual CSV / another vendor can be swapped without touching the model."""
from __future__ import annotations

import datetime as dt
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import pandas as pd
import requests

from . import config as C
from .teams import to_canonical


class ProviderError(Exception):
    pass


class QuotaReached(ProviderError):
    pass


@dataclass
class Player:
    name: str
    id: int | None = None
    number: int | None = None
    position: str | None = None


@dataclass
class Lineup:
    home_xi: list[Player]
    away_xi: list[Player]
    home_subs: list[Player] = field(default_factory=list)
    away_subs: list[Player] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return len(self.home_xi) == 11 and len(self.away_xi) == 11


@dataclass
class ApiFixture:
    id: int | None
    kickoff_utc: pd.Timestamp
    home: str
    away: str
    state: str = "Not started"


class LineupProvider(ABC):
    @abstractmethod
    def fixtures(self, day: dt.date) -> list[ApiFixture]: ...

    @abstractmethod
    def lineup(self, fx: ApiFixture) -> Lineup | None:
        """None when lineups are not published. May raise ProviderError / QuotaReached."""


# --------------------------------------------------------------------------------------- quota
class Quota:
    """Requests used per UTC day, persisted on disk so separate runs share one budget."""

    def __init__(self, path=None, limit: int = C.HL_DAILY_LIMIT):
        self.path, self.limit = path or (C.LINEUP_CACHE / "usage.json"), limit

    def _read(self) -> dict:
        return json.loads(self.path.read_text()) if self.path.exists() else {}

    def used(self) -> int:
        return int(self._read().get(dt.datetime.now(dt.timezone.utc).date().isoformat(), 0))

    def sync(self, limit_hdr, remaining_hdr) -> None:
        """Trust the API's own counters when it reports them (covers requests made by other tools, e.g. check_api)."""
        try:
            used = int(limit_hdr) - int(remaining_hdr)
        except (TypeError, ValueError):
            return
        if used > self.used():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({dt.datetime.now(dt.timezone.utc).date().isoformat(): used}))

    def spend(self) -> None:
        if self.used() >= self.limit:
            raise QuotaReached(f"daily request budget reached ({self.used()}/{self.limit}); no request made")
        d = {dt.datetime.now(dt.timezone.utc).date().isoformat(): self.used() + 1}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(d))        # older days are dropped


# ---------------------------------------------------------------------------------- Highlightly
def _flat(rows) -> list[dict]:
    return [p for row in (rows or []) for p in (row if isinstance(row, list) else [row])]


def _players(rows) -> list[Player]:
    return [Player(name=p["name"], id=p.get("id"), number=p.get("number"), position=p.get("position")) for p in _flat(rows)]


class HighlightlyProvider(LineupProvider):
    """Direct API (https://soccer.highlightly.net, header x-rapidapi-key). Fixtures are cached per UTC day; lineups of finished
    matches are cached permanently; every real request is counted against the daily budget. The key is never logged."""

    def __init__(self, key: str, session=None, cache_dir=None, quota: Quota | None = None):
        self._key, self.s = key, session or requests
        self.cache = cache_dir or C.LINEUP_CACHE
        self.quota = quota or Quota(self.cache / "usage.json")
        self.cache.mkdir(parents=True, exist_ok=True)

    def _get(self, path: str, **params):
        self.quota.spend()
        try:
            r = self.s.get(C.HL_BASE + path, params=params, headers={"x-rapidapi-key": self._key}, timeout=C.HTTP_TIMEOUT)
        except requests.RequestException as e:
            raise ProviderError(f"network error ({type(e).__name__})") from None
        try:
            body = r.json()
        except ValueError:
            body = {}
        self.quota.sync(r.headers.get("x-ratelimit-requests-limit"), r.headers.get("x-ratelimit-requests-remaining"))
        if r.status_code == 429 or r.headers.get("x-ratelimit-requests-remaining") == "0" and r.status_code != 200:
            raise QuotaReached("API says the request quota is used up")
        if r.status_code != 200:
            raise ProviderError(f"HTTP {r.status_code}: {body.get('message') or body.get('error') or 'no detail'}")
        return body

    def fixtures(self, day: dt.date) -> list[ApiFixture]:
        f = self.cache / f"fixtures_{day.isoformat()}.json"
        today = dt.datetime.now(dt.timezone.utc).date()
        if f.exists() and dt.datetime.fromtimestamp(f.stat().st_mtime, dt.timezone.utc).date() == today:
            data = json.loads(f.read_text())
        else:
            data = self._get("/matches", leagueId=C.HL_LEAGUE_ID, season=C.HL_SEASON, date=day.isoformat(), limit=50).get("data", [])
            f.write_text(json.dumps(data))
        out = []
        for m in data:
            h, a = to_canonical([m["homeTeam"]["name"], m["awayTeam"]["name"]], "Highlightly")
            out.append(ApiFixture(m["id"], pd.Timestamp(m["date"]).tz_convert("UTC"), h, a, m["state"]["description"]))
        return out

    def lineup(self, fx: ApiFixture) -> Lineup | None:
        f = self.cache / f"lineup_{fx.id}.json"
        if f.exists():
            body = json.loads(f.read_text())
        else:
            body = self._get(f"/lineups/{fx.id}")
        lu = Lineup(_players(body.get("homeTeam", {}).get("initialLineup")), _players(body.get("awayTeam", {}).get("initialLineup")),
                    _players(body.get("homeTeam", {}).get("substitutes")), _players(body.get("awayTeam", {}).get("substitutes")))
        if lu.complete and fx.state == "Finished" and not f.exists():
            f.write_text(json.dumps(body))                      # completed lineups are cached permanently
        return lu if (lu.home_xi or lu.away_xi) else None


class ManualCsvProvider(LineupProvider):
    """CSV columns: team,player[,role]. role = start (default) or sub."""

    def __init__(self, path: str):
        df = pd.read_csv(path)
        df["team"] = to_canonical(df["team"], "lineup csv")
        df["role"] = df["role"].fillna("start") if "role" in df else "start"
        self.df = df

    def fixtures(self, day):
        return []

    def lineup(self, fx: ApiFixture) -> Lineup | None:
        def side(team, role):
            return [Player(name=n) for n in self.df[(self.df.team == team) & (self.df.role == role)].player]
        lu = Lineup(side(fx.home, "start"), side(fx.away, "start"), side(fx.home, "sub"), side(fx.away, "sub"))
        return lu if (lu.home_xi or lu.away_xi) else None


# --------------------------------------------------------------------------------- mode selection
def select_mode(kickoff_utc, now_utc, lineup: Lineup | None) -> tuple[str, str]:
    """('started'|'lineup'|'early', note). Per match, independently."""
    if pd.notna(kickoff_utc) and now_utc >= kickoff_utc:
        return "started", "match already started: no new prediction"
    if lineup is not None and lineup.complete:
        return "lineup", "confirmed XI for both teams"
    if lineup is not None and (len(lineup.home_xi) == 11) != (len(lineup.away_xi) == 11):
        return "early", "lineups not published yet (only one team's XI available)"
    return "early", "lineups not published yet"
