"""Leakage tests. Every feature of a match may use only information from strictly earlier dates.

Strategy: build features on real data, then deliberately corrupt parts of the data and check that exactly the
features that are NOT allowed to see the corrupted part stay bit-for-bit identical.
"""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import features as F
from src.features import CORE_FEATURE_COLS, FEATURE_COLS, build_features

pytestmark = pytest.mark.skipif(not (C.DATA_PROCESSED / "matches.csv").exists(), reason="run src.data_report first")

RESULT_COLS = ["home_goals", "away_goals", "ht_home_goals", "ht_away_goals", "home_shots", "away_shots", "home_sot",
               "away_sot", "home_fouls", "away_fouls", "home_corners", "away_corners", "home_yellow", "away_yellow",
               "home_red", "away_red"]


@pytest.fixture(scope="module")
def data():
    m, f = F.load_inputs()
    m = m[m.season >= 2022].reset_index(drop=True)          # 3 seasons incl. 2024/25 detailed stats: fast
    f = f[f.season >= 2022]
    return m, f


@pytest.fixture(scope="module")
def base(data):
    return build_features(*data).set_index("match_id")


def _equal(a: pd.Series, b: pd.Series) -> bool:
    return bool(np.array_equal(a.to_numpy(dtype=float), b.to_numpy(dtype=float), equal_nan=True))


def _flip_result(m: pd.DataFrame, f: pd.DataFrame, match_id: str):
    """Change a match's result AND all its stats (basic and FPL detail), as drastically as possible."""
    m = m.copy(); f = f.copy()
    i = m.index[m.match_id == match_id][0]
    r = m.loc[i]
    m.loc[i, "home_goals"], m.loc[i, "away_goals"] = 7, 0
    m.loc[i, "result"] = "H"
    for c in RESULT_COLS[2:]:
        m.loc[i, c] = 99
    mask = (f.season == r.season) & (f.home == r.home) & (f.away == r.away)
    num = f.select_dtypes("number").columns.difference(["season", "gameweek"])
    f.loc[mask, num] = 123.0
    return m, f, i


def test_own_result_and_stats_never_change_own_features(data, base):
    m, f = data
    # a busy mid-season date with detailed stats available, so detail features are exercised too
    busy = m[m.season == 2024].groupby("date").size()
    day = m[m.date == busy[busy >= 5].index[len(busy[busy >= 5]) // 2]]      # a mid-season date with >=5 matches
    mid = day.match_id.iloc[0]
    m2, f2, _ = _flip_result(m, f, mid)
    new = build_features(m2, f2).set_index("match_id")
    # (a) the changed match: all features identical
    assert _equal(new.loc[mid, FEATURE_COLS], base.loc[mid, FEATURE_COLS])
    # (b) every other match on the same date: identical (same-day matches cannot see each other)
    for other in day.match_id:
        assert _equal(new.loc[other, FEATURE_COLS], base.loc[other, FEATURE_COLS])
    # (c) sanity: the corruption is real, so LATER matches of the involved teams DO change
    r = m[m.match_id == mid].iloc[0]
    later = base[(base.date > r.date) & ((base.home.isin([r.home, r.away])) | (base.away.isin([r.home, r.away])))]
    changed = [mid2 for mid2 in later.index if not _equal(new.loc[mid2, FEATURE_COLS], base.loc[mid2, FEATURE_COLS])]
    assert len(changed) >= 5, "test is vacuous if later matches do not react to the changed result"
    # (d) matches strictly before are untouched
    earlier = base[base.date <= r.date].index
    assert all(_equal(new.loc[k, FEATURE_COLS], base.loc[k, FEATURE_COLS]) for k in earlier)


def test_future_matches_cannot_affect_past_features(data, base):
    m, f = data
    cutoff = pd.Timestamp("2025-01-10")
    rng = np.random.default_rng(0)
    m2, f2 = m.copy(), f.copy()
    fut = (m2.date > cutoff) & m2.finished
    m2.loc[fut, "home_goals"] = rng.integers(0, 6, fut.sum()); m2.loc[fut, "away_goals"] = rng.integers(0, 6, fut.sum())
    m2.loc[fut, "result"] = np.where(m2.loc[fut, "home_goals"] > m2.loc[fut, "away_goals"], "H",
                                     np.where(m2.loc[fut, "home_goals"] < m2.loc[fut, "away_goals"], "A", "D"))
    for c in RESULT_COLS[2:]:
        m2.loc[fut, c] = rng.integers(0, 30, fut.sum())
    num = f2.select_dtypes("number").columns.difference(["season", "gameweek"])
    f2.loc[f2.kickoff_utc > pd.Timestamp(cutoff, tz="UTC"), num] = rng.random((int((f2.kickoff_utc > pd.Timestamp(cutoff, tz="UTC")).sum()), len(num))) * 50
    new = build_features(m2, f2).set_index("match_id")
    past = base[base.date <= cutoff].index
    assert len(past) > 500
    bad = [k for k in past if not _equal(new.loc[k, FEATURE_COLS], base.loc[k, FEATURE_COLS])]
    assert not bad, f"{len(bad)} past matches changed when only the future was altered"


def test_truncated_history_gives_identical_features(data, base):
    """Features for the matches of date D must equal those built from data that never contained anything on or after D
    (those matches are kept only as scheduled fixtures with no result)."""
    m, f = data
    for D in ["2023-03-11", "2024-10-19", "2025-04-05"]:
        D = pd.Timestamp(D)
        m2 = m[m.date <= D].copy()
        on_d = m2.date == D
        m2.loc[on_d, RESULT_COLS + ["result"]] = np.nan
        m2.loc[on_d, "finished"] = False
        f2 = f[f.kickoff_utc < pd.Timestamp(D, tz="UTC")]
        new = build_features(m2, f2).set_index("match_id")
        ids = m.loc[m.date == D, "match_id"]
        assert len(ids) > 0
        for k in ids:
            assert _equal(new.loc[k, FEATURE_COLS], base.loc[k, FEATURE_COLS]), f"{k} differs without its own/future data"


def test_unplayed_fixtures_get_features_without_results():
    m, f = F.load_inputs()
    feats = build_features(m[m.season >= 2025], f)
    up = feats[~feats.finished]
    assert len(up) > 0
    assert up[CORE_FEATURE_COLS].notna().all().all()
    assert up[["y", "home_goals", "away_goals"]].isna().all().all()


def test_targets_and_outcome_columns_are_not_features():
    forbidden = {"y", "result", "home_goals", "away_goals", "ht_home_goals", "ht_away_goals", "ht_result", "finished"}
    assert not forbidden & set(FEATURE_COLS)
    assert not any(c.startswith(("odds", "prob_", "home_shots", "away_shots", "home_sot", "away_sot")) for c in FEATURE_COLS)
    assert len(FEATURE_COLS) == len(set(FEATURE_COLS))


def test_no_feature_is_suspiciously_predictive(base):
    fin = base[base.finished & (base.season >= 2022)]
    gd = fin.home_goals - fin.away_goals
    corr = fin[FEATURE_COLS].corrwith(gd).abs()
    assert corr.max() < 0.6, corr.sort_values(ascending=False).head(3).to_dict()


def test_features_do_not_use_odds_source():
    import inspect
    src = inspect.getsource(F)
    assert "odds" not in src.lower().replace("# ", "") or "odds.csv" not in src


# ---------------------------------------------------------------------------------- Elo unit tests
def test_elo_is_zero_sum_and_home_win_raises_home():
    elo = {"A": 1500.0, "B": 1500.0}
    F._elo_update(elo, "A", "B", 2, 0)
    assert elo["A"] > 1500 > elo["B"] and abs(elo["A"] + elo["B"] - 3000) < 1e-9


def test_elo_home_advantage_makes_expected_win_prob_above_half_for_equal_teams():
    assert F._elo_expected(1500, 1500) > 0.5


def test_elo_equal_teams_draw_moves_toward_away_team():
    elo = {"A": 1500.0, "B": 1500.0}
    F._elo_update(elo, "A", "B", 1, 1)       # home side only drew despite home advantage
    assert elo["A"] < 1500 < elo["B"]


def test_season_rollover_regresses_elo_and_promoted_teams_get_prior():
    rows = []
    def mk(i, season, date, h, a, hg, ag, fin=True):
        return dict(match_id=f"{i}", season=season, date=pd.Timestamp(date), kickoff_utc=pd.NaT, gameweek=np.nan, home=h, away=a,
                    finished=fin, result=("H" if hg > ag else "A" if hg < ag else "D") if fin else np.nan,
                    home_goals=hg if fin else np.nan, away_goals=ag if fin else np.nan,
                    **{c: (10.0 if fin else np.nan) for c in RESULT_COLS[2:]})
    # season 1: A,B,C ; season 2: A,B,D (D promoted, C relegated)
    rows += [mk(1, 2001, "2001-09-01", "A", "B", 5, 0), mk(2, 2001, "2001-09-08", "B", "C", 0, 0), mk(3, 2001, "2001-09-15", "C", "A", 0, 3)]
    rows += [mk(4, 2002, "2002-09-01", "A", "B", 1, 1, False), mk(5, 2002, "2002-09-08", "D", "A", 1, 1, False)]
    out = build_features(pd.DataFrame(rows)).set_index("match_id")
    a_end_s1 = out.loc["3", "a_elo"]                    # A's Elo before its last season-1 game
    assert out.loc["5", "h_promoted"] == 1.0 and out.loc["5", "h_elo"] == C.ELO_PROMOTED and out.loc["5", "h_hist_n"] == 0
    assert out.loc["4", "h_promoted"] == 0.0
    # A's season-2 Elo is a regressed version of its end-of-season-1 Elo (closer to 1500 than the unregressed one)
    assert abs(out.loc["4", "h_elo"] - 1500) < abs(a_end_s1 - 1500) + 60
