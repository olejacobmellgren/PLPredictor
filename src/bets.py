"""The user's own bets: storage and accounting. Private, typed in by hand, kept only in the local database (git-ignored); the model never sees them.

A bet is a TICKET (one stake) with one or more LEGS (one match + pick + decimal odds each). One leg = a single bet, two or more = a combo (accumulator):
the combined odds are the product of the leg odds and EVERY leg must win. Money is in NOK; odds include the stake.
  - won  : all legs won                  -> returned = stake x combined odds, profit = returned - stake
  - lost : any leg lost (even if the other matches have not been played) -> returned 0, profit = -stake
  - void : the ticket is marked void, or every leg is void -> stake refunded, profit 0, left out of staked / ROI / hit rate
  - open : not decided yet -> no profit is ever estimated; the stake is shown as 'at risk'
A void leg (e.g. an abandoned match) is dropped from the combo: the bet continues on the remaining legs, as bookmakers do."""
from __future__ import annotations

import math

import pandas as pd

from . import db
from . import history as H

OUT_NAME = {"H": "Home win", "D": "Draw", "A": "Away win"}


class BetRejected(ValueError):
    pass


def _check_leg(outcome, odds):
    if outcome not in OUT_NAME:
        raise BetRejected("Pick Home win, Draw or Away win for every match.")
    if not (odds and odds > 1.0):
        raise BetRejected("Decimal odds must be greater than 1.00 for every match.")


def _check_stake(stake):
    if not (stake and stake > 0):
        raise BetRejected("The stake must be more than 0 NOK.")


def _clean(x):
    return (x or "").strip() or None


def add_bet(con, *, legs: list[dict], stake: float, placed_utc=None, bookmaker: str | None = None, note: str | None = None) -> int:
    """legs: [{'match_id', 'outcome', 'odds'}, ...] (one entry = single bet). Everything is validated before anything is written."""
    _check_stake(stake)
    if not legs:
        raise BetRejected("Add at least one match.")
    if len({l["match_id"] for l in legs}) != len(legs):
        raise BetRejected("Each match can only appear once in a bet.")
    for l in legs:
        _check_leg(l["outcome"], l["odds"])
        if con.execute("SELECT 1 FROM matches WHERE match_id=?", (l["match_id"],)).fetchone() is None:
            raise BetRejected("Unknown match.")
    cur = con.execute("INSERT INTO bets(stake,placed_utc,bookmaker,note,void,created_utc) VALUES (?,?,?,?,0,?)",
                      (round(float(stake), 2), db.iso_utc(placed_utc) or db.now_iso(), _clean(bookmaker), _clean(note), db.now_iso()))
    bid = int(cur.lastrowid)
    for l in legs:
        con.execute("INSERT INTO bet_legs(bet_id,match_id,outcome,odds,void) VALUES (?,?,?,?,0)", (bid, l["match_id"], l["outcome"], round(float(l["odds"]), 2)))
    return bid


def update_bet(con, bet_id: int, *, stake: float, bookmaker: str | None, note: str | None, void: bool, legs: list[dict]) -> None:
    """legs: [{'id', 'outcome', 'odds', 'void'}, ...] for the existing legs of this ticket."""
    _check_stake(stake)
    for l in legs:
        _check_leg(l["outcome"], l["odds"])
    con.execute("UPDATE bets SET stake=?, bookmaker=?, note=?, void=? WHERE id=?", (round(float(stake), 2), _clean(bookmaker), _clean(note), int(bool(void)), int(bet_id)))
    for l in legs:
        con.execute("UPDATE bet_legs SET outcome=?, odds=?, void=? WHERE id=? AND bet_id=?", (l["outcome"], round(float(l["odds"]), 2), int(bool(l.get("void"))), int(l["id"]), int(bet_id)))


def delete_bet(con, bet_id: int) -> None:
    con.execute("DELETE FROM bet_legs WHERE bet_id=?", (int(bet_id),))
    con.execute("DELETE FROM bets WHERE id=?", (int(bet_id),))


def load(con) -> tuple[pd.DataFrame, pd.DataFrame]:
    return db.read(con, "SELECT * FROM bets ORDER BY placed_utc, id"), db.read(con, "SELECT * FROM bet_legs ORDER BY bet_id, id")


def _bet_text(outcome, home, away):
    """Compact 'pick (match)' text: 'Brighton win (v Ipswich)', 'Sunderland win (at Palace)', 'Draw (A v B)'."""
    return f"{home} win (v {away})" if outcome == "H" else f"{away} win (at {home})" if outcome == "A" else f"Draw ({home} v {away})"


def _pick_text(outcome, home, away):
    return f"{home} win" if outcome == "H" else "Draw" if outcome == "D" else f"{away} win"


def settle(bets: pd.DataFrame, legs: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """One row per ticket: combined odds, status (won/lost/void/open), returned and profit (NaN while open), plus a `legs` column with the leg details."""
    cols = ["id", "stake", "placed_utc", "bookmaker", "note", "void", "kind", "n_legs", "odds", "match_label", "pick_label", "bet_label", "score_label", "match_date", "decided_date", "kickoff_utc",
            "legs_done", "status", "returned", "profit", "legs"]
    if bets.empty:
        return pd.DataFrame(columns=cols)
    m = matches.set_index("match_id")
    rows = []
    for b in bets.itertuples():
        L = []
        for l in legs[legs.bet_id == b.id].itertuples():
            mt = m.loc[l.match_id]
            fin = mt.status == "finished" and mt.result in OUT_NAME
            st = "void" if l.void else ("won" if mt.result == l.outcome else "lost") if fin else "open"
            L.append(dict(id=int(l.id), match_id=l.match_id, outcome=l.outcome, odds=float(l.odds), void=bool(l.void), status=st, home=mt.home, away=mt.away, match_date=mt.match_date,
                          kickoff_utc=mt.kickoff_utc, pick=_pick_text(l.outcome, mt.home, mt.away), bet_text=_bet_text(l.outcome, mt.home, mt.away), match_status=mt.status,
                          score=f"{int(mt.home_goals)}–{int(mt.away_goals)}" if mt.status == "finished" and pd.notna(mt.home_goals) else ""))
        active = [x for x in L if x["status"] != "void"]
        odds = math.prod(x["odds"] for x in active) if active else 1.0
        if b.void or not active:
            status, ret, prof = "void", b.stake, 0.0
        elif any(x["status"] == "lost" for x in active):
            status, ret, prof = "lost", 0.0, -b.stake
        elif all(x["status"] == "won" for x in active):
            status, ret = "won", round(b.stake * odds, 2); prof = round(ret - b.stake, 2)
        else:
            status, ret, prof = "open", float("nan"), float("nan")
        L.sort(key=lambda x: (x["match_date"], str(x["kickoff_utc"])))
        lost_dates = [x["match_date"] for x in active if x["status"] == "lost"]
        decided = min(lost_dates) if lost_dates else max((x["match_date"] for x in L), default="")           # a combo is lost the day its first leg loses
        rows.append(dict(id=int(b.id), stake=float(b.stake), placed_utc=b.placed_utc, bookmaker=b.bookmaker, note=b.note, void=bool(b.void), kind="Single" if len(L) == 1 else f"Combo ({len(L)})",
                         n_legs=len(L), odds=round(odds, 2), match_label=" + ".join(f"{x['home']} v {x['away']}" for x in L), pick_label=" + ".join(x["pick"] for x in L), bet_label=" + ".join(x["bet_text"] for x in L),
                         score_label=" · ".join(x["score"] or "–" for x in L) if any(x["score"] for x in L) else "", match_date=max(x["match_date"] for x in L) if L else "", decided_date=decided,
                         kickoff_utc=max(str(x["kickoff_utc"]) for x in L) if L else "", legs_done=f"{sum(x['status'] == 'won' for x in active)}/{len(active)}", status=status,
                         returned=ret, profit=prof, legs=L))
    return pd.DataFrame(rows)[cols]


def add_model_view(d: pd.DataFrame, preds: pd.DataFrame) -> pd.DataFrame:
    """Adds what the model said when the bet was placed: for every leg the latest LIVE prediction made at or before placed_utc. A combo's chance is the product of its
    legs' chances (this assumes the matches are independent, which is reasonable for different games). NaN if any leg had no prediction yet (never filled in)."""
    d = d.copy()
    live = preds[preds.source == "live"] if len(preds) else preds
    mp = []
    for r in d.itertuples():
        ps = []
        for l in r.legs:
            if l["void"] or live.empty:
                continue
            p = live[(live.match_id == l["match_id"]) & (live.created_utc <= r.placed_utc)].sort_values(["created_utc", "id"])
            ps.append(H.prob_of(*p.iloc[-1][["p_home", "p_draw", "p_away"]], l["outcome"]) if len(p) else float("nan"))
        mp.append(math.prod(ps) if ps and not any(pd.isna(x) for x in ps) else float("nan"))
    d["model_p"] = mp
    d["implied_p"] = (1 / d.odds).round(4)
    d["expected_profit"] = (d.stake * (d.model_p * d.odds - 1)).round(2)          # what the model expected this stake to earn on average
    return d


def summary(d: pd.DataFrame) -> dict:
    s = d[d.status.isin(["won", "lost"])]
    staked = float(s.stake.sum())
    profit = float(s.profit.sum()) if len(s) else 0.0
    openb = d[d.status == "open"]
    exp = s.dropna(subset=["expected_profit"]) if "expected_profit" in s else s.iloc[0:0]
    return {"bets": int(len(d)), "settled": int(len(s)), "won": int((s.status == "won").sum()), "lost": int((s.status == "lost").sum()), "void": int((d.status == "void").sum()),
            "open": int(len(openb)), "open_stake": float(openb.stake.sum()), "staked": staked, "returned": float(s.returned.sum()) if len(s) else 0.0, "profit": profit,
            "roi": profit / staked if staked else None, "hit_rate": float((s.status == "won").mean()) if len(s) else None, "avg_odds": float(s.odds.mean()) if len(s) else None,
            "best": float(s.profit.max()) if len(s) else None, "worst": float(s.profit.min()) if len(s) else None,
            "expected_profit": float(exp.expected_profit.sum()) if len(exp) else None, "expected_n": int(len(exp))}


def _agg(s: pd.DataFrame, by: str) -> pd.DataFrame:
    g = s.groupby(by).agg(bets=("id", "count"), won=("status", lambda x: int((x == "won").sum())), staked=("stake", "sum"), returned=("returned", "sum"), profit=("profit", "sum")).reset_index()
    g["roi"] = g.profit / g.staked
    return g


def by_type(d: pd.DataFrame) -> pd.DataFrame:
    """Singles against combos (2 legs, 3+ legs)."""
    s = d[d.status.isin(["won", "lost"])].copy()
    if s.empty:
        return s
    s["Type"] = s.n_legs.map(lambda n: "Single" if n == 1 else "Combo, 2 matches" if n == 2 else "Combo, 3+ matches")
    return _agg(s, "Type")


def by_outcome(d: pd.DataFrame) -> pd.DataFrame:
    """Singles only: what was picked (a combo has several picks, so it is not part of this table)."""
    s = d[d.status.isin(["won", "lost"]) & (d.n_legs == 1)].copy()
    if s.empty:
        return s
    s["Picked"] = [OUT_NAME[l[0]["outcome"]] for l in s.legs]
    return _agg(s, "Picked")


def by_month(d: pd.DataFrame) -> pd.DataFrame:
    s = d[d.status.isin(["won", "lost"])].copy()
    if s.empty:
        return s
    s["Month"] = s.decided_date.str[:7]                                # month the bet was decided
    return _agg(s, "Month").sort_values("Month")


def cumulative(d: pd.DataFrame) -> pd.DataFrame:
    """Running profit in the order the bets were decided (settled bets only)."""
    s = d[d.status.isin(["won", "lost"])].sort_values(["decided_date", "kickoff_utc", "id"]).copy()
    s["cum_profit"] = s.profit.cumsum().round(2)
    return s


def nok(x, signed: bool = False) -> str:
    if x is None or pd.isna(x):
        return "–"
    t = f"{abs(x):,.2f}".replace(",", " ").replace(".", ",")
    sign = "+" if (signed and x > 0) else "−" if x < 0 else ""
    return f"{sign}{t} kr"
