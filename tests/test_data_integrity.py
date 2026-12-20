"""Checks on the processed tables. Run `python -m src.data_report` first to build them."""
import numpy as np
import pandas as pd
import pytest

from src import config as C

KEY = ["season", "home", "away"]
pytestmark = pytest.mark.skipif(not (C.DATA_PROCESSED / "matches.csv").exists(), reason="run src.data_report first")


@pytest.fixture(scope="module")
def matches():
    return pd.read_csv(C.DATA_PROCESSED / "matches.csv", parse_dates=["date"])


def test_no_duplicate_matches(matches):
    assert not matches.duplicated(KEY).any()


def test_completed_seasons_have_380_matches(matches):
    per = matches.groupby("season").agg(n=("home", "size"), fin=("finished", "sum"))
    assert (per["n"] == 380).all()
    assert (per.loc[per.index < per.index.max(), "fin"] == 380).all()


def test_every_team_plays_19_home_and_19_away(matches):
    home = matches.groupby(["season", "home"]).size()
    away = matches.groupby(["season", "away"]).size()
    assert (home == 19).all() and (away == 19).all()


def test_result_matches_goals(matches):
    f = matches[matches.finished]
    expect = np.select([f.home_goals > f.away_goals, f.home_goals < f.away_goals], ["H", "A"], "D")
    assert (f["result"].values == expect).all()


def test_unfinished_matches_have_no_result_or_stats(matches):
    u = matches[~matches.finished]
    assert u[["home_goals", "away_goals", "result", "home_shots"]].isna().all().all()


def test_no_impossible_shot_counts(matches):
    f = matches[matches.finished]
    assert not (f.home_shots < f.home_sot).any() and not (f.away_shots < f.away_sot).any()


def test_fpl_stats_blanked_when_fpl_score_disagrees():
    s = pd.read_csv(C.DATA_PROCESSED / "fpl_match_stats.csv")
    bad = s[~s.score_consistent]
    assert len(bad) > 0 and bad["home_possession"].isna().all() and bad["home_expected_goals_xg"].isna().all()


def test_odds_never_in_match_table(matches):
    assert not any(c.startswith(("odds", "prob_")) for c in matches.columns)


def test_odds_probabilities_sum_to_one():
    o = pd.read_csv(C.DATA_PROCESSED / "odds.csv").dropna(subset=["odds_h"])
    assert np.allclose(o[["prob_h", "prob_d", "prob_a"]].sum(axis=1), 1.0)
    assert (o["overround"] > -0.01).all()


def test_dates_fall_inside_their_season_window(matches):
    """Regression: dayfirst parsing once turned 2000-10-01 into 10 January."""
    lo = pd.to_datetime(matches["season"].astype(str) + "-07-15")
    hi = pd.to_datetime((matches["season"] + 1).astype(str) + "-07-31")
    assert ((matches["date"] >= lo) & (matches["date"] <= hi)).all()


def test_date_parser_handles_iso_and_dayfirst():
    from src.data_loading import _parse_dates
    got = _parse_dates(pd.Series(["2000-10-01", "19/08/00", "05/02/2019", "2025-08-15"]))
    assert got.dt.strftime("%Y-%m-%d").tolist() == ["2000-10-01", "2000-08-19", "2019-02-05", "2025-08-15"]
