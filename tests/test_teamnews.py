"""Leakage tests for the team-news stage (injury snapshots, player history, lineups)."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import teamnews as TN
from src import teamnews_data as TD

pytestmark = pytest.mark.skipif(not (C.DATA_PROCESSED / "teamnews.csv").exists(), reason="run src.teamnews first")
ALL = TN.EARLY_COLS + TN.LINEUP_COLS


@pytest.fixture(scope="module")
def world():
    feats = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    feats = feats[feats.season <= 2025]
    players = TD.load_players(); log = {}
    pms = TD.load_player_match_stats(feats, players, log)
    xi = TD.starting_xis(pms, players, log)
    snaps = TD.load_snapshots()
    snaps = snaps[snaps.season <= 2025]
    base = TN.build_team_news(feats, players, pms, xi, snaps).set_index("match_id")
    return feats, players, pms, xi, snaps, base


def eq(a, b):
    return np.array_equal(a.to_numpy(dtype=float), b.to_numpy(dtype=float), equal_nan=True)


def test_snapshot_is_previous_round_and_ended_before_kickoff(world):
    feats, *_, base = world
    f = feats.set_index("match_id").join(base[["tn_snapshot_gw"]])
    f = f[f.tn_snapshot_gw.notna() & f.gameweek.notna()]
    normal = f[(f.gameweek - f.tn_snapshot_gw) == 1]
    assert len(normal) / len(f) > 0.9, "most matches must use the snapshot of round N-1"
    k = feats.dropna(subset=["gameweek"]).assign(ko=lambda d: pd.to_datetime(d.kickoff_utc, utc=True))
    end = k.groupby(["season", "gameweek"]).ko.max() + pd.Timedelta(hours=C.TN_ROUND_BUFFER_HOURS)
    for mid, r in f.iterrows():       # the snapshot's round must have ended before this kickoff (never row N for a round-N match)
        assert end[(r.season, int(r.tn_snapshot_gw))] < pd.to_datetime(r.kickoff_utc, utc=True), mid
    assert not (f.gameweek <= f.tn_snapshot_gw)[f.index.isin(normal.index)].any()


def test_gw1_availability_is_never_used(world):
    *_, snaps, base = world
    assert base.tn_snapshot_gw.dropna().min() >= 2
    assert not ((snaps.season == 2025) & (snaps.gw == 1)).any(), "2025/26 GW1 statuses must be discarded at load time"


def test_unavailable_or_left_players_are_not_injuries():
    s = TD.load_snapshots()
    assert (s[s.status.isin(["u", "n", "a"])].unavail == 0).all()
    assert (s[s.status.isin(["i", "s"])].unavail > 0).all()
    d = s[s.status == "d"].unavail
    assert d.between(0, 1).all() and d.nunique() >= 3          # doubtful players are weighted by chance of playing


def test_changing_the_snapshot_of_the_match_round_changes_nothing_but_round_before_does(world):
    feats, players, pms, xi, snaps, base = world
    f = feats.set_index("match_id").join(base[["tn_snapshot_gw", "tn_early_ok"]])
    f = f[(f.season == 2025) & f.tn_early_ok.fillna(False) & ((f.gameweek - f.tn_snapshot_gw) == 1) & (f.gameweek == 20)]
    mid, r = f.index[0], f.iloc[0]
    g_after, g_before = int(r.gameweek), int(r.tn_snapshot_gw)
    s2 = snaps.copy(); sel = (s2.season == 2025) & (s2.gw == g_after)
    s2.loc[sel, "unavail"] = 1.0                                   # row N: recorded after the match round
    new = TN.build_team_news(feats, players, pms, xi, s2).set_index("match_id")
    assert eq(new.loc[mid, ALL], base.loc[mid, ALL]), "row gw=N leaked into a round-N prediction"
    s3 = snaps.copy(); sel = (s3.season == 2025) & (s3.gw == g_before)
    s3.loc[sel, "unavail"] = 1.0                                   # row N-1: legitimately used
    new = TN.build_team_news(feats, players, pms, xi, s3).set_index("match_id")
    assert not eq(new.loc[mid, TN.EARLY_COLS], base.loc[mid, TN.EARLY_COLS])


def test_early_features_never_see_the_matchs_own_lineup_or_stats(world):
    feats, players, pms, xi, snaps, base = world
    cand = base[base.tn_lineup_ok & base.index.str.startswith("2025|")]
    mid = cand.index[len(cand) // 2]
    pms2 = pms.copy(); m = pms2.match_id == mid
    pms2.loc[m, ["minutes_played", "att", "defn", "goals_prevented"]] = [0, 9.0, 99.0, 9.0]
    pms2.loc[m, "started"] = ~pms2.loc[m, "started"]
    xi2 = xi.copy(); i = xi2.index[(xi2.match_id == mid) & (xi2.side == "home")][0]
    xi2.at[i, "xi"] = list(range(900000, 900011))                  # a completely different XI
    new = TN.build_team_news(feats, players, pms2, xi2, snaps).set_index("match_id")
    assert eq(new.loc[mid, TN.EARLY_COLS], base.loc[mid, TN.EARLY_COLS]), "early mode saw the real lineup/stats"
    assert not eq(new.loc[mid, TN.LINEUP_COLS], base.loc[mid, TN.LINEUP_COLS]), "lineup mode ignored the confirmed XI"


def test_future_player_data_cannot_change_past_features(world):
    feats, players, pms, xi, snaps, base = world
    cutoff = pd.Timestamp("2025-03-01")
    rng = np.random.default_rng(3); pms2 = pms.copy(); fut = pms2.date > cutoff
    pms2.loc[fut, ["att", "defn", "minutes_played"]] = rng.random((int(fut.sum()), 3)) * 50
    pms2.loc[fut, "started"] = rng.random(int(fut.sum())) > 0.5
    new = TN.build_team_news(feats, players, pms2, xi, snaps).set_index("match_id")
    past = feats[(feats.date <= cutoff) & (feats.season >= 2024)].match_id
    assert len(past) > 200
    assert eq(new.loc[past, ALL + ["tn_snapshot_gw"]], base.loc[past, ALL + ["tn_snapshot_gw"]])


def test_expected_xi_has_one_keeper_and_skips_the_injured():
    st = TN.PlayerState({1: "GK", 2: "GK", **{i: "DEF" for i in range(3, 14)}})
    P = {1: dict(pos="GK", start_rate=1.0, u=1.0), 2: dict(pos="GK", start_rate=0.2, u=0.0)}
    P.update({i: dict(pos="DEF", start_rate=0.9, u=0.0) for i in range(3, 14)})
    xi = st.expected_xi({"players": P})
    assert len(xi) == 11 and xi.count(2) == 1 and 1 not in xi          # injured first-choice keeper replaced by the backup
