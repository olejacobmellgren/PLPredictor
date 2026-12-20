"""Lineup providers, mode selection, player matching, watch loop. Everything uses canned responses: NO live calls."""
import datetime as dt

import pandas as pd
import pytest

from src import config as C
from src import lineups as L
from src import playermatch as PM
from src import predict as P

NOW = pd.Timestamp("2026-12-20 13:00", tz="UTC")


class Resp:
    def __init__(self, status=200, body=None, headers=None):
        self.status_code, self._b, self.headers = status, body or {}, headers or {}

    def json(self):
        return self._b


class FakeSession:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, params))
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]


def team(n, formation="4-4-2"):
    rows = [[{"id": i, "name": f"P{i}", "number": i, "position": "Goalkeeper" if i == 0 else "Defender"}] for i in range(n)]
    return {"name": "x", "formation": formation, "initialLineup": rows, "substitutes": [{"id": 90, "name": "Sub", "number": 12, "position": "Forward"}] if n else []}


def fx(state="Not started", id_=1, ko=NOW + pd.Timedelta(minutes=45)):
    return L.ApiFixture(id_, ko, "Arsenal", "Man United", state)


def prov(tmp_path, *resp, limit=95):
    s = FakeSession(*resp)
    return L.HighlightlyProvider("SECRET-KEY", session=s, cache_dir=tmp_path, quota=L.Quota(tmp_path / "usage.json", limit)), s


def test_lineups_not_out_yet(tmp_path):
    p, s = prov(tmp_path, Resp(200, {"homeTeam": team(0), "awayTeam": team(0)}))
    lu = p.lineup(fx())
    assert lu is None
    assert L.select_mode(fx().kickoff_utc, NOW, lu) == ("early", "lineups not published yet")


def test_only_one_team_published_uses_early_and_says_so(tmp_path):
    p, _ = prov(tmp_path, Resp(200, {"homeTeam": team(11), "awayTeam": team(0)}))
    lu = p.lineup(fx())
    mode, note = L.select_mode(fx().kickoff_utc, NOW, lu)
    assert mode == "early" and "only one team" in note and "not published" in note


def test_both_xis_give_lineup_mode(tmp_path):
    p, _ = prov(tmp_path, Resp(200, {"homeTeam": team(11), "awayTeam": team(11)}))
    assert L.select_mode(fx().kickoff_utc, NOW, p.lineup(fx()))[0] == "lineup"


def test_match_already_started_gets_no_prediction():
    assert L.select_mode(NOW - pd.Timedelta(minutes=1), NOW, None)[0] == "started"
    assert L.select_mode(NOW, NOW, L.Lineup([], []))[0] == "started"


def test_api_error_raises_provider_error_without_leaking_key(tmp_path):
    p, _ = prov(tmp_path, Resp(401, {"message": "Invalid request token."}))
    with pytest.raises(L.ProviderError) as e:
        p.lineup(fx())
    assert "SECRET-KEY" not in str(e.value) and "401" in str(e.value)


def test_network_error_is_a_provider_error(tmp_path):
    import requests

    class Boom:
        def get(self, *a, **k):
            raise requests.ConnectionError("down")
    p = L.HighlightlyProvider("k", session=Boom(), cache_dir=tmp_path, quota=L.Quota(tmp_path / "u.json"))
    with pytest.raises(L.ProviderError):
        p.lineup(fx())


def test_quota_reached_makes_no_request(tmp_path):
    p, s = prov(tmp_path, Resp(200, {}), limit=0)
    with pytest.raises(L.QuotaReached):
        p.lineup(fx())
    assert s.calls == []


def test_quota_counts_requests_and_persists(tmp_path):
    p, s = prov(tmp_path, Resp(200, {"homeTeam": team(0), "awayTeam": team(0)}), limit=2)
    p.lineup(fx()); p.lineup(fx())
    assert p.quota.used() == 2 and len(s.calls) == 2
    with pytest.raises(L.QuotaReached):
        p.lineup(fx())
    assert L.Quota(tmp_path / "usage.json", 2).used() == 2          # a new process sees the same budget


def test_http_429_is_quota(tmp_path):
    p, _ = prov(tmp_path, Resp(429, {"message": "too many"}))
    with pytest.raises(L.QuotaReached):
        p.lineup(fx())


def test_completed_lineups_cached_permanently(tmp_path):
    p, s = prov(tmp_path, Resp(200, {"homeTeam": team(11), "awayTeam": team(11)}))
    f = fx(state="Finished")
    p.lineup(f); p.lineup(f)
    assert len(s.calls) == 1


def test_fixtures_cached_for_the_day_and_names_mapped(tmp_path):
    m = {"id": 7, "date": "2026-12-20T16:30:00.000Z", "homeTeam": {"name": "Arsenal"}, "awayTeam": {"name": "Manchester United"}, "state": {"description": "Not started"}}
    p, s = prov(tmp_path, Resp(200, {"data": [m]}))
    a = p.fixtures(dt.date(2026, 12, 20)); b = p.fixtures(dt.date(2026, 12, 20))
    assert len(s.calls) == 1 and a[0].away == "Man United" and a == b


def test_unknown_club_name_from_provider_fails_loudly(tmp_path):
    m = {"id": 7, "date": "2026-12-20T16:30:00.000Z", "homeTeam": {"name": "Atlantis FC"}, "awayTeam": {"name": "Arsenal"}, "state": {"description": "Not started"}}
    p, _ = prov(tmp_path, Resp(200, {"data": [m]}))
    with pytest.raises(Exception):
        p.fixtures(dt.date(2026, 12, 20))


# ----------------------------------------------------------------------------------- matching
POOL = pd.DataFrame([dict(team="Arsenal", web_name=w, first_name=f, second_name=s, etype=e) for w, f, s, e in
                     [("Saka", "Bukayo", "Saka", 3), ("Gabriel", "Gabriel", "Magalhães", 2), ("Raya", "David", "Raya Martin", 1), ("Ødegaard", "Martin", "Ødegaard", 3), ("Timber", "Jurriën", "Timber", 2)]])


def test_player_matching_methods_and_no_silent_guess():
    pl = [L.Player("Bukayo Saka", position="Midfielder"), L.Player("M. Odegaard", position="Midfielder"), L.Player("Jurrien Timber", position="Defender"),
          L.Player("Gabriel Magalhaes", position="Defender"), L.Player("Totally Unknown", position="Forward")]
    got = {m.hl_name: m.fpl_web_name for m in PM.match_team("Arsenal", pl, POOL)}
    assert got["Bukayo Saka"] == "Saka" and got["M. Odegaard"] == "Ødegaard" and got["Jurrien Timber"] == "Timber" and got["Gabriel Magalhaes"] == "Gabriel"
    assert got["Totally Unknown"] is None


def test_manual_override_wins():
    m = PM.match_team("Arsenal", [L.Player("Totally Unknown", position="Forward")], POOL, {("Arsenal", "totally unknown"): "Saka"})
    assert m[0].fpl_web_name == "Saka" and m[0].method == "manual override"


def test_unmatched_starter_lowers_confidence_and_is_listed(monkeypatch, tmp_path):
    monkeypatch.setattr(C, "PLAYER_MAP_FILE", tmp_path / "map.csv"); monkeypatch.setattr(C, "PLAYER_OVERRIDES_FILE", tmp_path / "none.csv")
    el = POOL.assign(status="a", total_points=10, starts=10, minutes=900)
    el.loc[0, "total_points"] = 99
    monkeypatch.setattr(P, "last_starters", lambda t: {"Saka"})
    xi = [L.Player("Bukayo Saka", position="Midfielder"), L.Player("Ghost Player", position="Defender")]
    rep = P.lineup_report("Arsenal", xi, [], el)
    assert rep["unmatched"] == ["Ghost Player"] and rep["conf"] == 0.5
    assert (tmp_path / "map.csv").exists()


def test_key_player_on_bench_vs_not_in_squad_vs_injured(monkeypatch, tmp_path):
    monkeypatch.setattr(C, "PLAYER_MAP_FILE", tmp_path / "map.csv"); monkeypatch.setattr(C, "PLAYER_OVERRIDES_FILE", tmp_path / "none.csv")
    monkeypatch.setattr(P, "last_starters", lambda t: set())
    el = POOL.assign(status="a", total_points=[100, 90, 80, 5, 4], starts=[20] * 5, minutes=[1800, 1700, 1800, 900, 800])
    el.loc[1, "status"] = "i"
    xi = [L.Player("Somebody Else", position="Defender")]
    subs = [L.Player("Bukayo Saka", position="Midfielder")]
    rep = P.lineup_report("Arsenal", xi, subs, el)
    txt = " ".join(rep["absent"])
    assert "Saka (on the bench)" in txt and "Gabriel (out (injured, already known))" in txt and "Raya (not in squad)" in txt


# ------------------------------------------------------------------------------------- end to end
@pytest.mark.skipif(not (C.MODELS_DIR / "main_model.joblib").exists(), reason="run src.train first")
def test_watch_stops_when_lineups_arrive_and_at_kickoff(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(C, "PLAYER_MAP_FILE", tmp_path / "map.csv")
    model, meta = P.load_model()
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    f = f[~f.finished].head(2).copy()
    f["kickoff_utc"] = [NOW + pd.Timedelta(minutes=40), NOW + pd.Timedelta(minutes=10)]
    rows = [r for _, r in f.iterrows()]
    a, b = rows
    day = NOW.date()
    mk = lambda r, i: {"id": i, "date": r["kickoff_utc"].isoformat(), "homeTeam": {"name": r["home"]}, "awayTeam": {"name": r["away"]}, "state": {"description": "Not started"}}
    empty, full = {"homeTeam": team(0), "awayTeam": team(0)}, {"homeTeam": team(11), "awayTeam": team(11)}
    s = FakeSession(Resp(200, {"data": [mk(a, 1), mk(b, 2)]}), Resp(200, empty), Resp(200, empty), Resp(200, full), Resp(200, empty))
    prov_ = L.HighlightlyProvider("k", session=s, cache_dir=tmp_path, quota=L.Quota(tmp_path / "u.json"))
    ctx = P.Ctx(model, meta, pd.DataFrame(), {"source": "test", "age_hours": None}, prov_, "auto", False)
    clock = {"t": NOW}

    def sleep(sec):
        clock["t"] += pd.Timedelta(seconds=sec)
    res = P.watch(ctx, rows, sleep=sleep, clock=lambda: clock["t"])
    out = capsys.readouterr().out
    assert "kickoff reached" in out                          # the match without lineups was dropped at kickoff
    assert len(res) == 1 and res[0]["_mode"] == "lineup"    # the other one produced a lineup-mode prediction
    assert abs(res[0]["_p"].sum() - 1) < 1e-9


@pytest.mark.skipif(not (C.MODELS_DIR / "main_model.joblib").exists(), reason="run src.train first")
def test_evaluate_match_started_and_provider_error_fallback(tmp_path):
    model, meta = P.load_model()
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    r = f[~f.finished].iloc[0].copy()
    ctx = P.Ctx(model, meta, pd.DataFrame(), {"source": "test", "age_hours": None}, None, "auto", False)
    r["kickoff_utc"] = NOW - pd.Timedelta(minutes=5)
    assert P.evaluate_match(ctx, r, NOW)["_mode"] == "started"
    r["kickoff_utc"] = NOW + pd.Timedelta(minutes=30)
    bad = L.HighlightlyProvider("k", session=FakeSession(Resp(500, {"message": "boom"})), cache_dir=tmp_path, quota=L.Quota(tmp_path / "u.json"))
    ctx.provider = bad
    row = P.evaluate_match(ctx, r, NOW)
    assert row["Mode"] == "early" and abs(row["Home win"] + row["Draw"] + row["Away win"] - 1) < 1e-9 and "boom" in row["Note"] or "provider" in row["Note"]


def test_quota_syncs_with_api_headers(tmp_path):
    p, _ = prov(tmp_path, Resp(200, {"homeTeam": team(0), "awayTeam": team(0)}, {"x-ratelimit-requests-limit": "100", "x-ratelimit-requests-remaining": "60"}))
    p.lineup(fx())
    assert p.quota.used() == 40            # the API says 40 were used today, including calls made by other tools


def test_html_entities_in_provider_names_are_handled():
    pool = POOL.assign(team="Ipswich", web_name="O'Shea", first_name="Dara", second_name="O'Shea").head(1)
    m = PM.match_team("Ipswich", [L.Player("D. O&apos;Shea", position="Defender")], pool)
    assert m[0].fpl_web_name == "O'Shea"
