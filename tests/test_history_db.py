"""Track-record rules: hit/miss, official prediction, post-kickoff exclusion, live/backtest separation, postponed matches, timezones, rounding."""
import sqlite3

import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import db, history as H


@pytest.fixture()
def con(tmp_path):
    c = db.connect(tmp_path / "t.db")
    yield c
    c.close()


def match_row(mid="2026|A|B", ko="2026-12-20T15:00:00Z", fin=False, hg=np.nan, ag=np.nan, res=None, gw=10, ver=True, season=2026):
    return dict(match_id=mid, season=season, gameweek=gw, home=mid.split("|")[1], away=mid.split("|")[2], date=pd.Timestamp(ko[:10]), kickoff_utc=pd.Timestamp(ko) if ko else pd.NaT,
                finished=fin, home_goals=hg, away_goals=ag, result=res, result_verified=ver)


def add(con, mid="2026|A|B", created="2026-12-20T10:00:00Z", ko="2026-12-20T15:00:00Z", probs=(0.5, 0.3, 0.2), mode="early", source="live"):
    return db.add_prediction(con, match_id=mid, created_utc=created, kickoff_utc=ko, mode=mode, probs=probs, model_version="t", source=source)


def frames(con):
    return db.read(con, "SELECT * FROM predictions"), db.read(con, "SELECT * FROM matches")


# ------------------------------------------------------------------------------------------ hit / miss
def test_hit_is_highest_probability_outcome():
    assert H.is_hit(0.5, 0.3, 0.2, "H") and not H.is_hit(0.5, 0.3, 0.2, "D")
    assert H.is_hit(0.2, 0.3, 0.5, "A")
    assert H.is_hit(0.30, 0.40, 0.30, "D")                           # a draw can be the top pick


def test_ties_are_deterministic():
    assert H.top_outcome(1 / 3, 1 / 3, 1 / 3) == "H" and H.top_outcome(0.2, 0.4, 0.4) == "D"


def test_probability_of_actual_result_and_log_loss():
    assert H.prob_of(0.5, 0.3, 0.2, "A") == 0.2
    assert np.isclose(H.log_loss_one(0.5, 0.3, 0.2, "A"), -np.log(0.2))


def test_a_38_percent_miss_is_distinguishable_from_an_80_percent_miss(con):
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", fin=True, hg=0, ag=1, res="A"), match_row("2026|C|D", fin=True, hg=0, ag=1, res="A")]), "2026-12-21T00:00:00Z")
    add(con, "2026|A|B", probs=(0.38, 0.32, 0.30)); add(con, "2026|C|D", probs=(0.80, 0.12, 0.08))
    p, m = frames(con)
    s = H.score(H.official_predictions(p, m), m).set_index("match_id")
    assert not s.loc["2026|A|B", "hit"] and not s.loc["2026|C|D", "hit"]
    assert s.loc["2026|C|D", "log_loss"] > s.loc["2026|A|B", "log_loss"]


# ----------------------------------------------------------------------------- official prediction
def test_official_is_the_last_live_prediction_before_kickoff_and_earlier_ones_are_kept(con):
    db.sync_matches(con, pd.DataFrame([match_row()]), "2026-12-19T00:00:00Z")
    add(con, created="2026-12-19T09:00:00Z", probs=(0.5, 0.3, 0.2))
    add(con, created="2026-12-20T13:00:00Z", probs=(0.6, 0.25, 0.15), mode="lineup")
    p, m = frames(con)
    off = H.official_predictions(p, m)
    assert len(off) == 1 and off.iloc[0].p_home == 0.6 and off.iloc[0]["mode"] == "lineup"
    assert len(p) == 2                                                # history is kept
    ch = H.change_since_early(p)
    assert ch == {"home": 10, "draw": -5, "away": -5}


def test_prediction_after_kickoff_is_rejected_as_live_and_excluded(con):
    db.sync_matches(con, pd.DataFrame([match_row()]), "2026-12-19T00:00:00Z")
    add(con, created="2026-12-20T14:00:00Z")
    with pytest.raises(db.PredictionRejected):
        add(con, created="2026-12-20T15:00:00Z")                      # exactly at kickoff is not "before"
    with pytest.raises(db.PredictionRejected):
        add(con, created="2026-12-20T15:30:00Z", probs=(0.1, 0.1, 0.8))
    with pytest.raises(sqlite3.IntegrityError):                       # the database itself refuses a post-kickoff 'live' row
        con.execute("INSERT INTO predictions(match_id,created_utc,kickoff_utc,mode,p_home,p_draw,p_away,model_version,source) VALUES ('2026|A|B','2026-12-20T16:00:00Z','2026-12-20T15:00:00Z','early',.4,.3,.3,'t','live')")
    p, m = frames(con)
    assert len(p) == 1 and H.official_predictions(p, m).iloc[0].p_home == 0.5


def test_official_ignores_rows_not_before_the_current_kickoff(con):
    """A match moved EARLIER: a prediction made before the old time but after the new time is not official."""
    db.sync_matches(con, pd.DataFrame([match_row(ko="2026-12-20T15:00:00Z")]), "2026-12-19T00:00:00Z")
    add(con, created="2026-12-20T14:00:00Z")
    db.sync_matches(con, pd.DataFrame([match_row(ko="2026-12-20T13:00:00Z")]), "2026-12-20T14:30:00Z")
    p, m = frames(con)
    assert H.official_predictions(p, m).empty


def test_predictions_are_append_only(con):
    db.sync_matches(con, pd.DataFrame([match_row()]), "2026-12-19T00:00:00Z"); add(con)
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE predictions SET p_home = 0.9")
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("DELETE FROM predictions")
    assert add(con) is False                                          # re-importing the same row adds nothing
    assert len(frames(con)[0]) == 1


def test_probabilities_must_sum_to_one(con):
    db.sync_matches(con, pd.DataFrame([match_row()]), "2026-12-19T00:00:00Z")
    with pytest.raises(sqlite3.IntegrityError):
        add(con, probs=(0.5, 0.5, 0.5))


# --------------------------------------------------------------------------- live vs backtest
def test_live_and_backtest_are_never_combined(con):
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", fin=True, hg=1, ag=0, res="H")]), "2026-12-21T00:00:00Z")
    add(con, probs=(0.7, 0.2, 0.1))
    add(con, created="2026-12-22T00:00:00Z", probs=(0.1, 0.2, 0.7), source="backtest")      # created after kickoff is fine for a backtest
    p, m = frames(con)
    live = H.score(H.official_predictions(p, m, "live"), m); bt = H.score(H.official_predictions(p, m, "backtest"), m)
    assert H.headline(live)["hit_rate"] == 1.0 and H.headline(bt)["hit_rate"] == 0.0
    assert live.source.eq("live").all() and bt.source.eq("backtest").all()
    with pytest.raises(ValueError):
        H.assert_single_source(pd.concat([live, bt]))


def test_backtest_is_not_official_live_even_if_it_is_the_only_prediction(con):
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", fin=True, hg=1, ag=0, res="H")]), "2026-12-21T00:00:00Z")
    add(con, created="2026-12-22T00:00:00Z", source="backtest")
    p, m = frames(con)
    assert H.official_predictions(p, m, "live").empty


# ------------------------------------------------------------------------------ postponed matches
def test_postponed_match_is_not_scored_and_keeps_its_history(con):
    db.sync_matches(con, pd.DataFrame([match_row()]), "2026-12-19T00:00:00Z")
    add(con, created="2026-12-20T10:00:00Z")
    cnt = db.sync_matches(con, pd.DataFrame([match_row()]), "2026-12-21T09:00:00Z")           # kickoff long passed, no result
    assert cnt["postponed"] == 1
    p, m = frames(con)
    assert m.status.iloc[0] == "postponed" and H.score(H.official_predictions(p, m), m).empty and len(p) == 1
    # rescheduled for a later date: back to scheduled, kickoff change recorded, old prediction still there
    cnt = db.sync_matches(con, pd.DataFrame([match_row(ko="2027-01-15T15:00:00Z")]), "2026-12-22T09:00:00Z")
    assert cnt["kickoff_changed"] == 1
    p, m = frames(con)
    assert m.status.iloc[0] == "scheduled" and len(db.read(con, "SELECT * FROM kickoff_history")) == 2 and len(p) == 1
    # and once finally played it is scored using the last live prediction made before the NEW kickoff
    add(con, created="2027-01-14T12:00:00Z", ko="2027-01-15T15:00:00Z", probs=(0.2, 0.3, 0.5))
    db.sync_matches(con, pd.DataFrame([match_row(ko="2027-01-15T15:00:00Z", fin=True, hg=0, ag=2, res="A")]), "2027-01-16T00:00:00Z")
    p, m = frames(con)
    s = H.score(H.official_predictions(p, m), m)
    assert len(s) == 1 and bool(s.hit.iloc[0]) and len(p) == 2


def test_unfinished_matches_are_never_scored(con):
    db.sync_matches(con, pd.DataFrame([match_row()]), "2026-12-19T00:00:00Z"); add(con)
    p, m = frames(con)
    assert H.score(H.official_predictions(p, m), m).empty


# ----------------------------------------------------------------------------------- timezones
def test_oslo_time_handles_winter_and_summer():
    assert H.fmt_oslo("2026-12-20T14:00:00Z", "%H:%M") == "15:00"          # CET  (UTC+1)
    assert H.fmt_oslo("2026-08-21T19:00:00Z", "%H:%M") == "21:00"          # CEST (UTC+2)
    assert H.fmt_oslo("2026-03-28T23:30:00Z", "%d %H:%M") == "29 00:30"    # crosses midnight into the next Oslo day
    assert H.to_oslo(pd.Timestamp("2026-12-20 14:00")).hour == 15          # naive = UTC


def test_stored_timestamps_are_normalised_to_utc():
    assert db.iso_utc("2026-12-20T15:00:00+01:00") == "2026-12-20T14:00:00Z"
    assert db.iso_utc(pd.Timestamp("2026-12-20 14:00")) == "2026-12-20T14:00:00Z"
    assert db.iso_utc(pd.NaT) is None


def test_kickoff_survives_a_round_trip_through_the_database(con):
    db.sync_matches(con, pd.DataFrame([match_row(ko="2026-12-20T14:00:00Z")]), "2026-12-19T00:00:00Z")
    k = db.read(con, "SELECT kickoff_utc FROM matches").iloc[0, 0]
    assert H.fmt_oslo(k, "%a %d %b %H:%M") == "Sun 20 Dec 15:00"


# --------------------------------------------------------------------- rounding and labels
@pytest.mark.parametrize("p", [(0.333, 0.333, 0.334), (0.505, 0.495, 0.0), (0.4999, 0.2501, 0.25), (0.7692, 0.1535, 0.0773), (1 / 3, 1 / 3, 1 / 3), (0.995, 0.003, 0.002)])
def test_rounded_percentages_always_sum_to_100(p):
    r = H.round_percentages(p)
    assert sum(r) == 100 and all(isinstance(x, int) and 0 <= x <= 100 for x in r)


def test_rounding_keeps_the_order_of_probabilities():
    r = H.round_percentages((0.7692, 0.1535, 0.0773)); assert r == [77, 15, 8]


def test_label_thresholds_come_from_config():
    assert H.label_for(0.60) == "Clear favourite" and H.label_for(0.599) == "Leaning" and H.label_for(0.45) == "Leaning" and H.label_for(0.449) == "Too close to call"
    assert (C.LABEL_CLEAR, C.LABEL_LEANING) == (0.60, 0.45)


# ------------------------------------------------------------------------------ dashboard data layer
def test_upcoming_lists_scheduled_matches_with_official_prediction_and_no_invented_ones(con):
    from src import dash_data as D
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", ko="2026-12-20T15:00:00Z"), match_row("2026|C|D", ko="2026-12-21T15:00:00Z")]), "2026-12-19T00:00:00Z")
    add(con, "2026|A|B", created="2026-12-19T09:00:00Z"); add(con, "2026|A|B", created="2026-12-20T14:00:00Z", probs=(0.6, 0.25, 0.15), mode="lineup")
    p, m = frames(con)
    u = D.upcoming(m, p, now=pd.Timestamp("2026-12-20T12:00:00Z")).set_index("match_id")
    assert u.loc["2026|A|B", "p_home"] == 0.6 and u.loc["2026|A|B", "mode"] == "lineup"
    assert np.isnan(u.loc["2026|C|D", "p_home"])                    # no prediction -> left empty, not filled
    assert (u.phase == "upcoming").all()
    assert D.upcoming(m, p, now=pd.Timestamp("2026-12-20T16:00:00Z")).set_index("match_id").loc["2026|A|B", "phase"] == "underway"
    assert D.early_change(p, "2026|A|B") == {"home": 10, "draw": -5, "away": -5} and D.early_change(p, "2026|C|D") is None


def test_comparison_leaves_out_missing_statistics():
    from src import dash_data as D
    row = pd.Series({"h_elo": 1600.0, "a_elo": 1500.0, "h_xg10": np.nan, "a_xg10": np.nan, "h_poss10": 55.0, "a_poss10": 45.0})
    names = [c["stat"] for c in D.comparison(row, pd.DataFrame(columns=["status", "home", "away", "match_date", "match_id", "home_goals", "away_goals"]), "A", "B", None)]
    assert "Elo rating" in names and "Possession, last 10 (%)" in names and not any("xG" in n for n in names)


def test_update_lock_blocks_a_second_update(tmp_path, monkeypatch):
    from src import update_job as U
    monkeypatch.setattr(C, "UPDATE_LOCK", tmp_path / "u.lock")
    assert U.acquire() and U.running() and not U.acquire()          # second starter is refused while the first is alive
    C.UPDATE_LOCK.write_text('{"pid": 999999, "t": 0}')              # dead/stale lock is cleared
    assert not U.running() and U.acquire()


# ------------------------------------------------------------------ stages 3-4: performance, table, simulation
def _two_finished(con):
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", fin=True, hg=2, ag=0, res="H"), match_row("2026|B|A", ko="2026-12-27T15:00:00Z", fin=True, hg=0, ag=0, res="D"),
                                       match_row("2026|A|C", ko="2027-01-03T15:00:00Z"), match_row("2026|C|B", ko="2027-01-03T15:00:00Z")]), "2027-01-04T00:00:00Z")


def test_metrics_report_hit_rate_log_loss_and_n_together():
    from src import perf
    d = pd.DataFrame({"p_home": [0.6, 0.2], "p_draw": [0.2, 0.3], "p_away": [0.2, 0.5], "result": ["H", "H"]})
    m = perf.metrics(d)
    assert m["n"] == 2 and m["hit_rate"] == 0.5 and np.isclose(m["log_loss"], -(np.log(0.6) + np.log(0.2)) / 2)
    assert perf.metrics(d.iloc[0:0]) == {"n": 0, "hit_rate": None, "log_loss": None}


def test_early_vs_lineup_only_uses_matches_with_both(con):
    from src import perf
    _two_finished(con)
    add(con, "2026|A|B", created="2026-12-19T09:00:00Z"); add(con, "2026|A|B", created="2026-12-20T14:00:00Z", probs=(0.7, 0.2, 0.1), mode="lineup")
    add(con, "2026|B|A", created="2026-12-26T09:00:00Z", ko="2026-12-27T15:00:00Z")               # early only
    p, m = frames(con)
    ev = perf.early_vs_lineup(p, m)
    assert list(ev.index) == ["2026|A|B"] and ev["early"].p_home.iloc[0] == 0.5 and ev["lineup"].p_home.iloc[0] == 0.7


def test_standings_count_only_finished_matches_and_sort_by_points_then_gd(con):
    from src import dash_data as D
    _two_finished(con)
    _, m = frames(con)
    t = D.standings(m, 2026)
    assert list(t.index)[0] == "A" and t.loc["A", "Pts"] == 4 and t.loc["B", "Pts"] == 1 and t.loc["C", "P"] == 0   # C has not played but is listed
    assert t.loc["A", "GD"] == 2


def test_simulation_probabilities_are_consistent():
    from src import dash_data as D
    tab = pd.DataFrame({"P": 0, "W": 0, "D": 0, "L": 0, "GF": 0, "GA": 0, "GD": 0, "Pts": [6, 3, 0, 0, 0]}, index=list("ABCDE"))
    fx = pd.DataFrame({"home": ["A", "C"], "away": ["B", "D"]})
    s = D.simulate_season(tab, fx, np.array([[0.5, 0.3, 0.2], [0.4, 0.3, 0.3]]), runs=4000).set_index("Team")
    assert np.isclose(s.Title.sum(), 100) and np.isclose(s.Relegation.sum(), 300)
    assert s.loc["A", "Title"] > 90 and s.loc["E", "Relegation"] > s.loc["A", "Relegation"]


# ------------------------------------------------------------------------------ bookmaker odds comparison
def test_margin_is_removed_from_odds():
    from src.odds_fixtures import margin_free
    p = margin_free(1.5, 4.5, 6.0)
    assert np.isclose(sum(p), 1) and p[0] > 0.6 and np.isclose(p[0], (1 / 1.5) / (1 / 1.5 + 1 / 4.5 + 1 / 6))


def test_odds_are_attached_only_to_open_fixtures_and_compared_in_whole_points(con):
    from src import dash_data as D, odds_fixtures as O
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", ko="2026-12-20T15:00:00Z"), match_row("2026|C|D", fin=True, hg=1, ag=0, res="H", ko="2026-12-19T15:00:00Z")]), "2026-12-19T00:00:00Z")
    o = pd.DataFrame([dict(home="A", away="B", date=pd.Timestamp("2026-12-20"), source="Market average", odds_h=2.0, odds_d=3.5, odds_a=4.0, prob_h=.5, prob_d=.3, prob_a=.2),
                      dict(home="C", away="D", date=pd.Timestamp("2026-12-19"), source="Market average", odds_h=2.0, odds_d=3.5, odds_a=4.0, prob_h=.5, prob_d=.3, prob_a=.2)])
    assert O.store(con, o, "2026-12-19T10:00:00Z") == {"stored": 1, "skipped": 1}          # the finished match gets no odds
    p, m = frames(con); add(con, "2026|A|B", probs=(0.6, 0.25, 0.15))
    p, m = frames(con)
    u = D.upcoming(m, p, now=pd.Timestamp("2026-12-20T12:00:00Z"), odds=D.odds_latest.__wrapped__(con) if hasattr(D.odds_latest, "__wrapped__") else db.read(con, "SELECT * FROM odds"))
    r = u.iloc[0]
    c = D.vs_bookmakers((r.p_home, r.p_draw, r.p_away), (r.prob_h, r.prob_d, r.prob_a))
    assert c["model"] == [60, 25, 15] and c["book"] == [50, 30, 20] and c["diff"] == [10, -5, -5]


def test_value_edges_and_norsk_tipping_odds_override_market(con):
    from src import dash_data as D, odds_fixtures as O, value as V
    assert np.allclose(V.edges((0.5, 0.3, 0.2), (2.2, 3.0, 5.5)), [0.1, -0.1, 0.1]) and V.flagged((0.5, 0.3, 0.2), (2.2, 3.0, 5.5), 0.05) == ["H", "A"]
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", ko="2099-01-01T15:00:00Z")]), "2026-12-19T00:00:00Z")
    o = pd.DataFrame([dict(home="A", away="B", date=pd.Timestamp("2099-01-01"), source="Market average", odds_h=2.0, odds_d=3.5, odds_a=4.0, prob_h=.5, prob_d=.3, prob_a=.2)])
    O.store(con, o, "2026-12-19T10:00:00Z")
    for bad in ((1.0, 3, 4), (2, None, 4), (2, 3, float("nan"))):
        with pytest.raises(V.OddsRejected):
            V.add_manual_odds(con, "2026|A|B", *bad, now="2026-12-19T11:00:00Z")
    with pytest.raises(V.OddsRejected):
        V.add_manual_odds(con, "2026|X|Y", 2, 3, 4)
    V.add_manual_odds(con, "2026|A|B", 1.9, 3.4, 4.2, now="2026-12-19T11:00:00Z")
    O.store(con, o, "2026-12-19T12:00:00Z")                                                       # a NEWER market snapshot must not replace the typed odds
    con.commit()
    path = con.execute("PRAGMA database_list").fetchone()[2]
    got = D.odds_latest(path)
    assert len(got) == 1 and got.source.iloc[0] == "Norsk Tipping" and got.odds_h.iloc[0] == 1.9


def test_challenger_is_separate_append_only_and_compared_on_shared_matches(con):
    from src import challenger as CH
    rng = np.random.default_rng(1)
    teams = list("ABCDEF")
    rows, k = [], 0
    for d in range(30):                                                       # 30 finished matchdays so the model has something to fit
        for h, a in (("A", "B"), ("C", "D"), ("E", "F")) if d % 2 else (("B", "A"), ("D", "C"), ("F", "E")):
            hg, ag = int(rng.poisson(1.5)), int(rng.poisson(1.1)); k += 1
            rows.append(match_row(f"2026|{h}|{a}|{k}".replace("|" + str(k), ""), ko=f"2026-0{1 + d // 10}-{1 + d % 10:02d}T15:00:00Z", fin=True, hg=hg, ag=ag, res="H" if hg > ag else "D" if hg == ag else "A", gw=d + 1))
    ms = pd.DataFrame(rows).drop_duplicates("match_id")
    nxt = pd.DataFrame([match_row("2026|A|C", ko="2099-01-01T15:00:00Z", gw=99), match_row("2026|B|D", ko="2099-01-01T15:00:00Z", gw=99)])
    db.sync_matches(con, pd.concat([ms, nxt]), "2026-06-01T00:00:00Z")
    out = CH.run(con, now="2026-12-20T12:00:00Z")
    assert out["stored"] == 2 and CH.run(con, now="2026-12-20T12:00:00Z")["stored"] == 0       # idempotent
    p = CH.official(con); assert len(p) == 2 and np.allclose(p[["p_home", "p_draw", "p_away"]].sum(1), 1)
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE challenger_predictions SET p_home=0.9")
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("DELETE FROM challenger_predictions")
    with pytest.raises(sqlite3.IntegrityError):                                                # a prediction made at/after kickoff is refused
        con.execute("INSERT INTO challenger_predictions(match_id,created_utc,kickoff_utc,p_home,p_draw,p_away,model_version) VALUES ('2026|A|C','2099-01-02T00:00:00Z','2099-01-01T15:00:00Z',.4,.3,.3,'x')")
    assert len(db.read(con, "SELECT * FROM predictions")) == 0                                  # the deployed model's table is untouched
    assert CH.head_to_head(con) == {"n": 0}


def test_head_to_head_uses_only_matches_both_models_predicted_before_kickoff(con):
    from src import challenger as CH
    db.sync_matches(con, pd.DataFrame([match_row("2026|A|B", ko="2026-12-20T15:00:00Z", fin=True, hg=2, ag=0, res="H"),
                                       match_row("2026|C|D", ko="2026-12-20T15:00:00Z", fin=True, hg=0, ag=1, res="A")]), "2026-12-21T00:00:00Z")
    add(con, "2026|A|B", probs=(0.6, 0.25, 0.15)); add(con, "2026|C|D", probs=(0.5, 0.3, 0.2))                       # deployed has both
    ins = "INSERT INTO challenger_predictions(match_id,created_utc,kickoff_utc,p_home,p_draw,p_away,model_version) VALUES (?,?,?,?,?,?,'t')"
    con.execute(ins, ("2026|A|B", "2026-12-20T11:00:00Z", "2026-12-20T15:00:00Z", 0.8, 0.1, 0.1))                    # challenger has only A-B
    n = CH.head_to_head(con)
    assert n["n"] == 1 and abs(n["deployed_ll"] - (-np.log(0.6))) < 1e-9 and abs(n["challenger_ll"] - (-np.log(0.8))) < 1e-9 and n["diff"] > 0
