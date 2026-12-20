"""Bet accounting: singles and combos, settlement, void, open, summary, model view, validation, migration of the first table layout."""
import sqlite3

import numpy as np
import pandas as pd
import pytest

from src import bets as B
from src import db


@pytest.fixture()
def con(tmp_path):
    c = db.connect(tmp_path / "t.db")
    yield c
    c.close()


def mrow(mid, fin, res=None, hg=np.nan, ag=np.nan, ko="2026-12-20T15:00:00Z", date="2026-12-20"):
    return dict(match_id=mid, season=2026, gameweek=1, home=mid.split("|")[1], away=mid.split("|")[2], date=pd.Timestamp(date), kickoff_utc=pd.Timestamp(ko), finished=fin,
                home_goals=hg, away_goals=ag, result=res, result_verified=True)


def setup(con, now="2026-12-20T20:00:00Z"):
    ms = pd.DataFrame([mrow("2026|A|B", True, "H", 2, 0), mrow("2026|C|D", True, "A", 0, 1), mrow("2026|E|F", True, "D", 1, 1),
                       mrow("2026|G|H", False, ko="2026-12-26T15:00:00Z", date="2026-12-26")])
    db.sync_matches(con, ms, now=now)


def leg(mid, outcome, odds):
    return dict(match_id=mid, outcome=outcome, odds=odds)


def settled(con):
    b, l = B.load(con)
    return B.settle(b, l, db.read(con, "SELECT * FROM matches"))


def test_single_won_lost_profit(con):
    setup(con)
    B.add_bet(con, legs=[leg("2026|A|B", "H", 2.5)], stake=100)               # won: returns 250, profit 150
    B.add_bet(con, legs=[leg("2026|C|D", "H", 1.8)], stake=200)               # lost: -200
    d = settled(con)
    a, b = d.iloc[0], d.iloc[1]
    assert (a.status, a.returned, a.profit, a.kind) == ("won", 250.0, 150.0, "Single")
    assert (b.status, b.returned, b.profit) == ("lost", 0.0, -200.0)
    s = B.summary(d)
    assert s["staked"] == 300 and s["returned"] == 250 and s["profit"] == -50 and s["won"] == 1 and s["lost"] == 1
    assert s["roi"] == pytest.approx(-50 / 300) and s["hit_rate"] == 0.5


def test_combo_odds_multiply_and_all_legs_must_win(con):
    setup(con)
    B.add_bet(con, legs=[leg("2026|A|B", "H", 2.0), leg("2026|C|D", "A", 1.5)], stake=100)    # both win: 2.0 x 1.5 = 3.0
    B.add_bet(con, legs=[leg("2026|A|B", "H", 2.0), leg("2026|C|D", "H", 1.5)], stake=100)    # second leg loses
    d = settled(con)
    w, l = d.iloc[0], d.iloc[1]
    assert w.kind == "Combo (2)" and w.odds == 3.0 and w.status == "won" and w.returned == 300 and w.profit == 200
    assert l.status == "lost" and l.profit == -100 and l.returned == 0


def test_combo_is_lost_as_soon_as_one_leg_loses_even_if_others_unplayed(con):
    setup(con)
    B.add_bet(con, legs=[leg("2026|C|D", "H", 2.0), leg("2026|G|H", "H", 2.0)], stake=50)     # C v D already lost, G v H not played
    r = settled(con).iloc[0]
    assert r.status == "lost" and r.profit == -50
    assert r.decided_date == "2026-12-20"                                     # decided the day the leg lost, not on the later match date


def test_combo_open_while_a_leg_is_pending_has_no_profit(con):
    setup(con)
    B.add_bet(con, legs=[leg("2026|A|B", "H", 2.0), leg("2026|G|H", "A", 3.0)], stake=50)
    r = settled(con).iloc[0]
    assert r.status == "open" and np.isnan(r.profit) and np.isnan(r.returned) and r.legs_done == "1/2" and r.odds == 6.0
    s = B.summary(settled(con))
    assert s["settled"] == 0 and s["open"] == 1 and s["open_stake"] == 50 and s["roi"] is None


def test_void_ticket_and_void_leg(con):
    setup(con)
    i = B.add_bet(con, legs=[leg("2026|A|B", "D", 3.0)], stake=100)
    j = B.add_bet(con, legs=[leg("2026|A|B", "H", 2.0), leg("2026|C|D", "H", 4.0)], stake=100)     # second leg would lose
    b, l = B.load(con)
    B.update_bet(con, i, stake=100, bookmaker=None, note=None, void=True, legs=[dict(id=int(x.id), outcome=x.outcome, odds=x.odds, void=False) for x in l[l.bet_id == i].itertuples()])
    d = settled(con)
    assert d.iloc[0].status == "void" and d.iloc[0].profit == 0 and d.iloc[0].returned == 100
    # voiding the losing leg of the combo leaves a single bet on the winning leg at its own odds
    legs_j = [dict(id=int(x.id), outcome=x.outcome, odds=x.odds, void=x.match_id == "2026|C|D") for x in l[l.bet_id == j].itertuples()]
    B.update_bet(con, j, stake=100, bookmaker=None, note=None, void=False, legs=legs_j)
    r = settled(con).iloc[1]
    assert r.status == "won" and r.odds == 2.0 and r.profit == 100
    assert B.summary(settled(con))["void"] == 1


def test_validation(con):
    setup(con)
    for legs, stake in (([leg("2026|A|B", "H", 1.0)], 10), ([leg("2026|A|B", "H", 2.0)], 0), ([leg("2026|A|B", "H", 2.0)], -5), ([leg("2026|A|B", "X", 2.0)], 10),
                        ([leg("nope", "H", 2.0)], 10), ([], 10), ([leg("2026|A|B", "H", 2.0), leg("2026|A|B", "D", 3.0)], 10),
                        ([leg("2026|A|B", "H", 2.0), leg("2026|C|D", "H", 0.5)], 10)):
        with pytest.raises(B.BetRejected):
            B.add_bet(con, legs=legs, stake=stake)
    assert len(B.load(con)[0]) == 0 and len(B.load(con)[1]) == 0                 # a rejected combo leaves nothing half-saved


def test_edit_and_delete_cascades(con):
    setup(con)
    i = B.add_bet(con, legs=[leg("2026|A|B", "H", 2.0), leg("2026|C|D", "A", 1.5)], stake=10, bookmaker=" Bet365 ", note="")
    b, l = B.load(con)
    assert b.iloc[0].bookmaker == "Bet365" and b.iloc[0].note is None and len(l) == 2
    B.update_bet(con, i, stake=20, bookmaker="X", note="n", void=False, legs=[dict(id=int(x.id), outcome="D", odds=3.1, void=False) for x in l.itertuples()])
    b, l = B.load(con)
    assert b.iloc[0].stake == 20 and set(l.outcome) == {"D"} and set(l.odds) == {3.1}
    B.delete_bet(con, i)
    b, l = B.load(con)
    assert b.empty and l.empty


def test_model_view_single_and_combo(con):
    setup(con)
    ko = "2026-12-26T15:00:00Z"
    db.add_prediction(con, match_id="2026|G|H", created_utc="2026-12-20T10:00:00Z", kickoff_utc=ko, mode="early", probs=(0.5, 0.3, 0.2), model_version="t", source="live")
    db.add_prediction(con, match_id="2026|G|H", created_utc="2026-12-26T14:00:00Z", kickoff_utc=ko, mode="lineup", probs=(0.2, 0.3, 0.5), model_version="t", source="live")
    db.add_prediction(con, match_id="2026|C|D", created_utc="2026-12-20T09:00:00Z", kickoff_utc="2026-12-20T15:00:00Z", mode="early", probs=(0.4, 0.2, 0.4), model_version="t", source="live")
    B.add_bet(con, legs=[leg("2026|G|H", "H", 2.4)], stake=100, placed_utc="2026-12-21T12:00:00Z")
    B.add_bet(con, legs=[leg("2026|G|H", "H", 2.4)], stake=100, placed_utc="2026-12-19T12:00:00Z")                      # before any prediction
    B.add_bet(con, legs=[leg("2026|G|H", "H", 2.0), leg("2026|C|D", "A", 2.0)], stake=100, placed_utc="2026-12-21T12:00:00Z")   # combo: 0.5 x 0.4
    B.add_bet(con, legs=[leg("2026|G|H", "H", 2.0), leg("2026|E|F", "D", 3.0)], stake=100, placed_utc="2026-12-21T12:00:00Z")   # E v F has no prediction
    b, l = B.load(con)
    d = B.add_model_view(B.settle(b, l, db.read(con, "SELECT * FROM matches")), db.read(con, "SELECT * FROM predictions"))
    assert d.iloc[1].model_p == pytest.approx(0.5)                              # (rows are in placed-time order) the 14:00 lineup prediction is later than the bet
    assert np.isnan(d.iloc[0].model_p) and np.isnan(d.iloc[0].expected_profit)
    assert d.iloc[2].model_p == pytest.approx(0.2) and d.iloc[2].expected_profit == pytest.approx(100 * (0.2 * 4.0 - 1))
    assert np.isnan(d.iloc[3].model_p)                                          # one leg without a prediction: nothing is made up


def test_breakdowns_and_cumulative(con):
    setup(con)
    B.add_bet(con, legs=[leg("2026|A|B", "H", 2.0)], stake=100)                                      # +100
    B.add_bet(con, legs=[leg("2026|E|F", "D", 3.0)], stake=50)                                       # +100
    B.add_bet(con, legs=[leg("2026|C|D", "H", 2.0)], stake=100)                                      # -100
    B.add_bet(con, legs=[leg("2026|A|B", "H", 2.0), leg("2026|E|F", "D", 3.0)], stake=10)            # combo won: 6.0 -> +50
    d = settled(con)
    bo = B.by_outcome(d).set_index("Picked")
    assert bo.loc["Home win", "bets"] == 2 and bo.loc["Home win", "profit"] == 0 and bo.loc["Draw", "profit"] == 100
    bt = B.by_type(d).set_index("Type")
    assert bt.loc["Single", "bets"] == 3 and bt.loc["Combo, 2 matches", "profit"] == 50
    assert B.by_month(d).iloc[0].profit == 150
    assert B.cumulative(d).cum_profit.iloc[-1] == 150


def test_nok_format():
    assert B.nok(1234.5) == "1 234,50 kr" and B.nok(-50, signed=True) == "−50,00 kr" and B.nok(10, signed=True) == "+10,00 kr" and B.nok(None) == "–"


def test_old_single_leg_table_is_migrated_without_losing_bets(tmp_path):
    p = tmp_path / "old.db"
    c = sqlite3.connect(p)
    c.executescript("""CREATE TABLE matches (match_id TEXT PRIMARY KEY, season INTEGER NOT NULL, gameweek INTEGER, home TEXT NOT NULL, away TEXT NOT NULL, match_date TEXT NOT NULL, kickoff_utc TEXT,
        status TEXT NOT NULL, home_goals INTEGER, away_goals INTEGER, result TEXT, result_verified INTEGER NOT NULL DEFAULT 1, updated_utc TEXT NOT NULL);
        CREATE TABLE bets (id INTEGER PRIMARY KEY AUTOINCREMENT, match_id TEXT NOT NULL, outcome TEXT NOT NULL, odds REAL NOT NULL, stake REAL NOT NULL, placed_utc TEXT NOT NULL,
        bookmaker TEXT, note TEXT, void INTEGER NOT NULL DEFAULT 0, created_utc TEXT NOT NULL);
        INSERT INTO matches VALUES ('2026|A|B',2026,1,'A','B','2026-12-20','2026-12-20T15:00:00Z','finished',2,0,'H',1,'x');
        INSERT INTO bets(match_id,outcome,odds,stake,placed_utc,bookmaker,note,void,created_utc) VALUES ('2026|A|B','H',2.5,100,'2026-12-20T10:00:00Z','Bet365','hi',0,'2026-12-20T10:00:00Z');""")
    c.commit(); c.close()
    con = db.connect(p)
    b, l = B.load(con)
    assert len(b) == 1 and len(l) == 1 and b.iloc[0].stake == 100 and b.iloc[0].bookmaker == "Bet365" and l.iloc[0].odds == 2.5 and l.iloc[0].outcome == "H"
    assert "bets_v1" not in [r[0] for r in con.execute("SELECT name FROM sqlite_master")]
    con.close()
    db.connect(p).close()                                                       # opening again must not migrate twice or fail
