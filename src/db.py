"""SQLite store for matches, predictions, lineups and results.

BETS are the user's own private records (typed in by hand, never fetched, never used by the model); they can be edited and deleted. A bet is a ticket (stake) with one or more legs (single = 1 leg, combo = 2+).
CHALLENGER_PREDICTIONS (a second, experimental model run side by side with the deployed one) follow the same rules but live in their own table, so they can never change the official predictions.
PREDICTIONS ARE APPEND-ONLY: triggers abort any UPDATE or DELETE. A prediction may only be labelled `live` if it was created strictly
before its kickoff (CHECK constraint). All timestamps are UTC strings 'YYYY-MM-DDTHH:MM:SSZ' so text comparison is time comparison."""
from __future__ import annotations

import datetime as dt
import sqlite3
from contextlib import contextmanager

import pandas as pd

from . import config as C

SCHEMA = """
CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY, season INTEGER NOT NULL, gameweek INTEGER, home TEXT NOT NULL, away TEXT NOT NULL,
    match_date TEXT NOT NULL, kickoff_utc TEXT,
    status TEXT NOT NULL CHECK (status IN ('scheduled','finished','postponed')),
    home_goals INTEGER, away_goals INTEGER, result TEXT CHECK (result IN ('H','D','A') OR result IS NULL),
    result_verified INTEGER NOT NULL DEFAULT 1, updated_utc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kickoff_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT, match_id TEXT NOT NULL REFERENCES matches(match_id), kickoff_utc TEXT, seen_utc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL REFERENCES matches(match_id),
    created_utc TEXT NOT NULL,
    kickoff_utc TEXT,
    mode TEXT NOT NULL CHECK (mode IN ('early','lineup')),
    p_home REAL NOT NULL, p_draw REAL NOT NULL, p_away REAL NOT NULL,
    model_version TEXT NOT NULL, data_cutoff TEXT, main_reasons TEXT, key_absences TEXT, lineup_confidence TEXT,
    source TEXT NOT NULL CHECK (source IN ('live','backtest')),
    CHECK (abs(p_home + p_draw + p_away - 1.0) < 1e-6),
    CHECK (source <> 'live' OR (kickoff_utc IS NOT NULL AND created_utc < kickoff_utc)),
    UNIQUE (match_id, created_utc, mode, source));
CREATE TRIGGER IF NOT EXISTS predictions_no_update BEFORE UPDATE ON predictions BEGIN SELECT RAISE(ABORT, 'predictions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS predictions_no_delete BEFORE DELETE ON predictions BEGIN SELECT RAISE(ABORT, 'predictions are append-only'); END;
CREATE TABLE IF NOT EXISTS lineups (
    id INTEGER PRIMARY KEY AUTOINCREMENT, match_id TEXT NOT NULL REFERENCES matches(match_id), fetched_utc TEXT NOT NULL,
    team TEXT NOT NULL, player TEXT NOT NULL, role TEXT NOT NULL CHECK (role IN ('start','sub')), UNIQUE (match_id, fetched_utc, team, player, role));
CREATE TABLE IF NOT EXISTS odds (
    id INTEGER PRIMARY KEY AUTOINCREMENT, match_id TEXT NOT NULL REFERENCES matches(match_id), fetched_utc TEXT NOT NULL, source TEXT NOT NULL,
    odds_h REAL NOT NULL, odds_d REAL NOT NULL, odds_a REAL NOT NULL, prob_h REAL NOT NULL, prob_d REAL NOT NULL, prob_a REAL NOT NULL,
    UNIQUE (match_id, fetched_utc, source));
CREATE TABLE IF NOT EXISTS bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT, stake REAL NOT NULL CHECK (stake > 0), placed_utc TEXT NOT NULL, bookmaker TEXT, note TEXT,
    void INTEGER NOT NULL DEFAULT 0 CHECK (void IN (0,1)), created_utc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bet_legs (
    id INTEGER PRIMARY KEY AUTOINCREMENT, bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE, match_id TEXT NOT NULL REFERENCES matches(match_id),
    outcome TEXT NOT NULL CHECK (outcome IN ('H','D','A')), odds REAL NOT NULL CHECK (odds > 1.0), void INTEGER NOT NULL DEFAULT 0 CHECK (void IN (0,1)),
    UNIQUE (bet_id, match_id));
CREATE INDEX IF NOT EXISTS ix_legs_bet ON bet_legs(bet_id);
CREATE INDEX IF NOT EXISTS ix_legs_match ON bet_legs(match_id);
CREATE TABLE IF NOT EXISTS challenger_predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, match_id TEXT NOT NULL REFERENCES matches(match_id), created_utc TEXT NOT NULL, kickoff_utc TEXT NOT NULL,
    p_home REAL NOT NULL, p_draw REAL NOT NULL, p_away REAL NOT NULL, model_version TEXT NOT NULL,
    CHECK (abs(p_home + p_draw + p_away - 1.0) < 1e-6), CHECK (created_utc < kickoff_utc), UNIQUE (match_id, created_utc, model_version));
CREATE TRIGGER IF NOT EXISTS challenger_no_update BEFORE UPDATE ON challenger_predictions BEGIN SELECT RAISE(ABORT, 'challenger predictions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS challenger_no_delete BEFORE DELETE ON challenger_predictions BEGIN SELECT RAISE(ABORT, 'challenger predictions are append-only'); END;
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_utc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_pred_match ON predictions(match_id, created_utc);
"""


def iso_utc(ts) -> str | None:
    """Any timestamp-like -> 'YYYY-MM-DDTHH:MM:SSZ' (UTC). Naive values are treated as UTC."""
    if ts is None or (not isinstance(ts, str) and pd.isna(ts)):
        return None
    t = pd.Timestamp(ts)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(path=None) -> sqlite3.Connection:
    p = path or C.DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True) if hasattr(p, "parent") else None
    con = sqlite3.connect(p, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    old = _old_bets_table(con)
    con.executescript(SCHEMA)
    if old:
        _migrate_bets(con)
    return con


def _old_bets_table(con) -> bool:
    """First version of the bets table had one match per row (columns match_id/outcome/odds). Detect it so it can be converted to ticket + legs."""
    cols = [r[1] for r in con.execute("PRAGMA table_info(bets)")]
    if "match_id" in cols:
        con.execute("ALTER TABLE bets RENAME TO bets_v1")
        return True
    return False


def _migrate_bets(con) -> None:
    """Each old bet becomes a ticket with a single leg (same id, nothing lost)."""
    con.execute("INSERT INTO bets(id,stake,placed_utc,bookmaker,note,void,created_utc) SELECT id,stake,placed_utc,bookmaker,note,void,created_utc FROM bets_v1")
    con.execute("INSERT INTO bet_legs(bet_id,match_id,outcome,odds,void) SELECT id,match_id,outcome,odds,0 FROM bets_v1")
    con.execute("DROP TABLE bets_v1")
    con.commit()


@contextmanager
def session(path=None):
    con = connect(path)
    try:
        yield con
        con.commit()
    finally:
        con.close()


def set_meta(con, key: str, value: str) -> None:
    con.execute("INSERT INTO meta(key,value,updated_utc) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc", (key, value, now_iso()))


def get_meta(con, key: str):
    r = con.execute("SELECT value, updated_utc FROM meta WHERE key=?", (key,)).fetchone()
    return (r["value"], r["updated_utc"]) if r else (None, None)


# ----------------------------------------------------------------------------------------- matches
def sync_matches(con, matches: pd.DataFrame, now: str | None = None) -> dict:
    """Upsert match facts (results, status, kickoff) from the processed tables. Match rows are facts that change; predictions never do.
    A fixture whose kickoff passed (+3h) without a result becomes 'postponed' (kept, never scored). A changed kickoff is recorded."""
    now = now or now_iso()
    cnt = {"inserted": 0, "updated": 0, "kickoff_changed": 0, "postponed": 0}
    old = {r["match_id"]: r for r in con.execute("SELECT * FROM matches")}
    for r in matches.itertuples(index=False):
        ko = iso_utc(r.kickoff_utc) if pd.notna(r.kickoff_utc) else None
        fin = bool(r.finished)
        late = (not fin) and ko is not None and ko < iso_utc(pd.Timestamp(now) - pd.Timedelta(hours=3))
        status = "finished" if fin else "postponed" if late else "scheduled"
        cnt["postponed"] += status == "postponed"
        vals = (int(r.season), None if pd.isna(r.gameweek) else int(r.gameweek), r.home, r.away, pd.Timestamp(r.date).strftime("%Y-%m-%d"), ko, status,
                int(r.home_goals) if fin else None, int(r.away_goals) if fin else None, r.result if fin else None, int(bool(getattr(r, "result_verified", True))) if fin else 1)
        o = old.get(r.match_id)
        if o is None:
            con.execute("INSERT INTO matches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (r.match_id, *vals, now))
            cnt["inserted"] += 1
            if ko:
                con.execute("INSERT INTO kickoff_history(match_id,kickoff_utc,seen_utc) VALUES(?,?,?)", (r.match_id, ko, now))
        else:
            if ko and o["kickoff_utc"] and ko != o["kickoff_utc"]:
                con.execute("INSERT INTO kickoff_history(match_id,kickoff_utc,seen_utc) VALUES(?,?,?)", (r.match_id, ko, now)); cnt["kickoff_changed"] += 1
            elif ko and not o["kickoff_utc"]:
                con.execute("INSERT INTO kickoff_history(match_id,kickoff_utc,seen_utc) VALUES(?,?,?)", (r.match_id, ko, now))
            new = (o["season"], o["gameweek"] if vals[1] is None else vals[1], o["home"], o["away"], vals[4], ko or o["kickoff_utc"], status, *vals[7:])
            if tuple(new) != tuple(o[k] for k in ("season", "gameweek", "home", "away", "match_date", "kickoff_utc", "status", "home_goals", "away_goals", "result", "result_verified")):
                con.execute("UPDATE matches SET season=?,gameweek=?,home=?,away=?,match_date=?,kickoff_utc=?,status=?,home_goals=?,away_goals=?,result=?,result_verified=?,updated_utc=? WHERE match_id=?",
                            (*new, now, r.match_id)); cnt["updated"] += 1
    return cnt


# -------------------------------------------------------------------------------------- predictions
class PredictionRejected(ValueError):
    pass


def add_prediction(con, *, match_id, created_utc, kickoff_utc, mode, probs, model_version, source, data_cutoff=None, main_reasons=None,
                   key_absences=None, lineup_confidence=None) -> bool:
    """Append one prediction. Returns False if an identical (match, created, mode, source) row already exists (idempotent import).
    'live' rows created at/after kickoff are REJECTED (raise), never silently relabelled."""
    c, k = iso_utc(created_utc), iso_utc(kickoff_utc)
    if source == "live" and not (k and c < k):
        raise PredictionRejected(f"{match_id}: created {c} is not before kickoff {k}; not a live prediction")
    ph, pd_, pa = (float(x) for x in probs)
    # ON CONFLICT DO NOTHING skips only exact duplicates; CHECK violations (bad probabilities, live after kickoff) still raise.
    cur = con.execute("INSERT INTO predictions(match_id,created_utc,kickoff_utc,mode,p_home,p_draw,p_away,model_version,data_cutoff,main_reasons,key_absences,lineup_confidence,source) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING", (match_id, c, k, mode, ph, pd_, pa, model_version, data_cutoff, main_reasons, key_absences, lineup_confidence, source))
    return cur.rowcount == 1


def add_lineup(con, match_id: str, fetched_utc, team: str, starters: list[str], subs: list[str]) -> int:
    n = 0
    for role, names in (("start", starters), ("sub", subs)):
        for p in names:
            n += con.execute("INSERT INTO lineups(match_id,fetched_utc,team,player,role) VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING", (match_id, iso_utc(fetched_utc), team, p, role)).rowcount
    return n


def read(con, sql: str, params=()) -> pd.DataFrame:
    return pd.read_sql_query(sql, con, params=params)
