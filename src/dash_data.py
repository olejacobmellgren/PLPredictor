"""Data access for the dashboard. Everything here READS the database and local files; nothing calls any web API."""
from __future__ import annotations

import html
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import config as C
from . import db, history as H


def frames(path=None):
    """(matches, predictions, lineups) as DataFrames."""
    with db.session(path) as con:
        return db.read(con, "SELECT * FROM matches"), db.read(con, "SELECT * FROM predictions"), db.read(con, "SELECT * FROM lineups")


# ------------------------------------------------------------------------------------- freshness
def _age_h(ts: str | None, now=None) -> float | None:
    if not ts:
        return None
    return ((now or pd.Timestamp.now(tz="UTC")) - pd.Timestamp(ts)).total_seconds() / 3600


def freshness(path=None, now=None) -> list[dict]:
    """When each kind of data was last refreshed, with a stale flag (thresholds in config.STALE_HOURS). None = never recorded."""
    with db.session(path) as con:
        res = db.get_meta(con, "last_results_sync")[1] or db.get_meta(con, "last_import")[1]
        pred = db.read(con, "SELECT MAX(created_utc) t FROM predictions WHERE source='live'").t.iloc[0]
        lu = db.read(con, "SELECT MAX(fetched_utc) t FROM lineups").t.iloc[0]
    tn = None
    cache = C.ROOT / "data" / "cache" / "fpl_availability"
    files = sorted(cache.glob("bootstrap_*.json")) if cache.exists() else []
    if files:
        tn = datetime.fromtimestamp(files[-1].stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for key, name, ts in (("results", "Results", res), ("team_news", "Team news", tn), ("lineups", "Lineups", lu), ("predictions", "Predictions", pred)):
        age = _age_h(ts, now)
        out.append({"key": key, "name": name, "ts": ts, "age_h": age, "stale": age is None or age > C.STALE_HOURS[key]})
    return out


# ------------------------------------------------------------------------------------ upcoming
def current_predictions(matches: pd.DataFrame, preds: pd.DataFrame, now=None) -> pd.DataFrame:
    """Latest LIVE prediction created before kickoff for every match that has one (the official one once the match is over)."""
    return H.official_predictions(preds, matches, "live")


def odds_latest(path=None) -> pd.DataFrame:
    """Latest odds snapshot per match (display only). Hand-entered Norsk Tipping odds win over the market average whenever they exist. Empty if none."""
    with db.session(path) as con:
        o = db.read(con, "SELECT o.* FROM odds o JOIN matches m USING(match_id) WHERE m.kickoff_utc IS NULL OR o.fetched_utc < m.kickoff_utc "
                         "ORDER BY o.match_id, (o.source = 'Norsk Tipping'), o.fetched_utc, o.id")
    return o.groupby("match_id", as_index=False).tail(1).reset_index(drop=True) if len(o) else o


def challenger_latest(path=None) -> dict:
    """match_id -> (p_home, p_draw, p_away) of the challenger's official (last before kickoff) prediction. Display only. Empty if it has not run."""
    from . import challenger
    with db.session(path) as con:
        c = challenger.official(con)
    return {r.match_id: (r.p_home, r.p_draw, r.p_away) for r in c.itertuples()} if len(c) else {}


def vs_bookmakers(p_model, p_book) -> dict:
    """Whole-number percentages (each set adds to 100) and the model-minus-bookmaker gap in percentage points, computed from those whole numbers."""
    m, b = H.round_percentages(p_model), H.round_percentages(p_book)
    return {"model": m, "book": b, "diff": [x - y for x, y in zip(m, b)]}


def upcoming(matches: pd.DataFrame, preds: pd.DataFrame, now=None, odds: pd.DataFrame | None = None) -> pd.DataFrame:
    """Scheduled and kicked-off-but-unfinished matches with their current live prediction (NaN probabilities = no prediction yet)."""
    now_s = db.iso_utc(now or pd.Timestamp.now(tz="UTC"))
    m = matches[(matches.status == "scheduled") & matches.kickoff_utc.notna()].copy()
    m["phase"] = np.where(m.kickoff_utc > now_s, "upcoming", "underway")
    off = current_predictions(matches, preds)[["match_id", "mode", "p_home", "p_draw", "p_away", "created_utc", "main_reasons", "key_absences", "lineup_confidence", "model_version"]]
    d = m.merge(off, on="match_id", how="left").sort_values(["kickoff_utc", "match_id"]).reset_index(drop=True)
    if odds is not None and len(odds):
        d = d.merge(odds[["match_id", "source", "odds_h", "odds_d", "odds_a", "prob_h", "prob_d", "prob_a", "fetched_utc"]].rename(columns={"source": "odds_source", "fetched_utc": "odds_fetched"}), on="match_id", how="left")
    else:
        d = d.assign(odds_source=None, odds_h=np.nan, odds_d=np.nan, odds_a=np.nan, prob_h=np.nan, prob_d=np.nan, prob_a=np.nan, odds_fetched=None)
    return d


def early_change(preds: pd.DataFrame, match_id: str) -> dict | None:
    """Percentage-point change from the first live early prediction to the latest live one (None if there is no earlier one)."""
    p = preds[(preds.match_id == match_id) & (preds.source == "live")]
    return H.change_since_early(p) if len(p) >= 2 else None


def prediction_history(matches: pd.DataFrame, preds: pd.DataFrame, match_id: str, source: str = "live") -> pd.DataFrame:
    """Every prediction of this source made for the match, oldest first. For 'live', only rows made before the (current) kickoff."""
    p = preds[(preds.match_id == match_id) & (preds.source == source)].sort_values(["created_utc", "id"])
    if source == "live":
        k = matches.loc[matches.match_id == match_id, "kickoff_utc"]
        if len(k) and pd.notna(k.iloc[0]):
            p = p[p.created_utc < k.iloc[0]]
    return p


# -------------------------------------------------------------------------------- match details
def team_recent(matches: pd.DataFrame, team: str, before_utc: str | None, n: int = 5) -> pd.DataFrame:
    """The team's last n finished matches before this date, newest first, from the team's point of view."""
    f = matches[(matches.status == "finished") & ((matches.home == team) | (matches.away == team))]
    if before_utc:
        f = f[f.match_date < before_utc[:10]]
    f = f.sort_values(["match_date", "match_id"], ascending=False).head(n)
    home = f.home == team
    gf = np.where(home, f.home_goals, f.away_goals); ga = np.where(home, f.away_goals, f.home_goals)
    return pd.DataFrame({"date": f.match_date.values, "venue": np.where(home, "H", "A"), "opponent": np.where(home, f.away, f.home), "gf": gf.astype(int), "ga": ga.astype(int),
                         "outcome": np.where(gf > ga, "W", np.where(gf == ga, "D", "L"))})


def head_to_head(matches: pd.DataFrame, home: str, away: str, before_utc: str | None, n: int = 5) -> pd.DataFrame:
    f = matches[(matches.status == "finished") & (((matches.home == home) & (matches.away == away)) | ((matches.home == away) & (matches.away == home)))]
    if before_utc:
        f = f[f.match_date < before_utc[:10]]
    return f.sort_values("match_date", ascending=False).head(n)[["match_date", "home", "away", "home_goals", "away_goals"]].reset_index(drop=True)


def raw_record(matches: pd.DataFrame, team: str, before_utc: str | None, n: int, venue: str | None = None) -> dict | None:
    """Plain (unsmoothed) record over the team's last n finished matches before the date, optionally only home ('H') or away ('A') matches."""
    f = matches[(matches.status == "finished") & ((matches.home == team) | (matches.away == team))]
    if venue == "H":
        f = f[f.home == team]
    elif venue == "A":
        f = f[f.away == team]
    if before_utc:
        f = f[f.match_date < before_utc[:10]]
    f = f.sort_values(["match_date", "match_id"], ascending=False).head(n)
    if f.empty:
        return None
    home = f.home == team
    gf = np.where(home, f.home_goals, f.away_goals).astype(float); ga = np.where(home, f.away_goals, f.home_goals).astype(float)
    pts = np.where(gf > ga, 3, np.where(gf == ga, 1, 0))
    return {"n": len(f), "ppg": float(pts.mean()), "gf": float(gf.mean()), "ga": float(ga.mean())}


def comparison(feat_row: pd.Series, matches: pd.DataFrame, home: str, away: str, before_utc: str | None) -> list[dict]:
    """Rows for the side-by-side table. Results-based rows are plain averages over recent matches; Elo, xG and possession come from the model's
    inputs (xG and possession are the model's smoothed averages). Anything missing for this fixture is left out, never filled in."""
    rows = []

    def add(name, h, a, better, tip=""):
        if h is not None and a is not None and pd.notna(h) and pd.notna(a):
            rows.append({"stat": name, "home": float(h), "away": float(a), "higher_better": better, "tip": tip})

    add("Elo rating", feat_row.get("h_elo"), feat_row.get("a_elo"), True, "Elo is a strength rating built only from past results: it goes up after wins and down after losses, more so against strong teams.")
    for n in (5, 10):
        h, a = raw_record(matches, home, before_utc, n), raw_record(matches, away, before_utc, n)
        add(f"Form: points per game, last {n}", h and h["ppg"], a and a["ppg"], True, "3 for a win, 1 for a draw, 0 for a loss. The maximum is 3.0.")
    h, a = raw_record(matches, home, before_utc, 10), raw_record(matches, away, before_utc, 10)
    add("Attack: goals scored per game, last 10", h and h["gf"], a and a["gf"], True)
    add("Defence: goals conceded per game, last 10", h and h["ga"], a and a["ga"], False, "Lower is better.")
    h, a = raw_record(matches, home, before_utc, 10, "H"), raw_record(matches, away, before_utc, 10, "A")
    add("Home team at home / away team away: points per game, last 10 there", h and h["ppg"], a and a["ppg"], True, "Only matches played in the same kind of venue as this one.")
    add("Home team at home / away team away: goals scored, last 10 there", h and h["gf"], a and a["gf"], True)
    add("Home team at home / away team away: goals conceded, last 10 there", h and h["ga"], a and a["ga"], False, "Lower is better.")
    add("Expected goals (xG) created, last 10", feat_row.get("h_xg10"), feat_row.get("a_xg10"), True, "xG estimates how many goals a team 'should' have scored from the quality of its chances. Smoothed towards the league average, as the model sees it.")
    add("Expected goals (xG) conceded, last 10", feat_row.get("h_xga10"), feat_row.get("a_xga10"), False, "Lower is better. Smoothed towards the league average, as the model sees it.")
    add("Possession, last 10 (%)", feat_row.get("h_poss10"), feat_row.get("a_poss10"), None, "Share of the ball. More possession is not always better. Smoothed, as the model sees it.")
    return rows


def scorelines(model, feat_row: pd.Series, top: int = 5):
    """Most likely exact scores from the Poisson/Dixon-Coles half of the model. Returns (list of (home_goals, away_goals, prob), xg_home, xg_away) or None."""
    from .models import score_matrices
    members = getattr(model, "members", [])
    pdc = next((m for m in members if hasattr(m, "expected_goals") and hasattr(m, "rho")), None)
    if pdc is None:
        return None
    X = feat_row.to_frame().T
    lh, la = pdc.expected_goals(X)
    P = score_matrices(np.atleast_1d(lh).astype(float), np.atleast_1d(la).astype(float), pdc.rho)[0]
    idx = np.dstack(np.unravel_index(np.argsort(-P, axis=None)[:top], P.shape))[0]
    return [(int(i), int(j), float(P[i, j])) for i, j in idx], float(np.atleast_1d(lh)[0]), float(np.atleast_1d(la)[0])


def clean(text) -> str | None:
    """Stored text may contain HTML entities from the lineup API (e.g. &apos;)."""
    return None if text is None or (isinstance(text, float) and np.isnan(text)) else html.unescape(str(text))


# ------------------------------------------------------------------------------------- teams / table
def team_games(matches: pd.DataFrame, team: str) -> pd.DataFrame:
    """All finished matches of a team, oldest first, from the team's point of view."""
    f = matches[(matches.status == "finished") & ((matches.home == team) | (matches.away == team))].sort_values(["match_date", "match_id"])
    home = (f.home == team).values
    gf = np.where(home, f.home_goals, f.away_goals).astype(int); ga = np.where(home, f.away_goals, f.home_goals).astype(int)
    return pd.DataFrame({"match_id": f.match_id.values, "season": f.season.values, "date": pd.to_datetime(f.match_date.values), "venue": np.where(home, "H", "A"),
                         "opponent": np.where(home, f.away, f.home), "gf": gf, "ga": ga, "pts": np.where(gf > ga, 3, np.where(gf == ga, 1, 0))})


def standings(matches: pd.DataFrame, season: int) -> pd.DataFrame:
    """League table from finished matches (3/1/0 points; ties broken by goal difference, then goals scored). Postponed matches are not counted."""
    f = matches[(matches.season == season) & (matches.status == "finished")]
    rows = {}
    for r in f.itertuples():
        for t, gf, ga in ((r.home, r.home_goals, r.away_goals), (r.away, r.away_goals, r.home_goals)):
            d = rows.setdefault(t, dict(P=0, W=0, D=0, L=0, GF=0, GA=0))
            d["P"] += 1; d["GF"] += int(gf); d["GA"] += int(ga)
            d["W" if gf > ga else "D" if gf == ga else "L"] += 1
    t = pd.DataFrame.from_dict(rows, orient="index")
    if t.empty:
        return t
    # clubs with no finished match yet still belong in the table
    for club in set(matches[matches.season == season].home) | set(matches[matches.season == season].away):
        if club not in t.index:
            t.loc[club] = [0] * 6
    t["GD"] = t.GF - t.GA; t["Pts"] = t.W * 3 + t.D
    t = t.sort_values(["Pts", "GD", "GF"], ascending=False)
    t.insert(0, "Pos", range(1, len(t) + 1)); t.index.name = "Team"
    return t


def simulate_season(table: pd.DataFrame, fixtures: pd.DataFrame, probs: np.ndarray, runs: int = 10_000, seed: int = C.SEED) -> pd.DataFrame:
    """Monte Carlo over the remaining fixtures. probs: (n,3) home/draw/away for each row of `fixtures` (columns home, away).
    Ties on points are broken by current goal difference then goals scored (future goals are not simulated). Returns % chances per team."""
    rng = np.random.default_rng(seed)
    teams = list(table.index); ix = {t: i for i, t in enumerate(teams)}
    pts = np.tile(table.Pts.values.astype(float), (runs, 1))
    h = np.array([ix[x] for x in fixtures.home]); a = np.array([ix[x] for x in fixtures.away])
    cum = np.cumsum(probs / probs.sum(1, keepdims=True), axis=1)
    u = rng.random((runs, len(fixtures)))
    out = (u[:, :, None] > cum[None, :, :2]).sum(2)                       # 0 home, 1 draw, 2 away
    for j in range(len(fixtures)):
        o = out[:, j]
        pts[:, h[j]] += np.where(o == 0, 3, np.where(o == 1, 1, 0)); pts[:, a[j]] += np.where(o == 2, 3, np.where(o == 1, 1, 0))
    key = pts * 1e6 + table.GD.values * 1e3 + table.GF.values + rng.random(pts.shape) * 0.5
    rank = (-key).argsort(1).argsort(1) + 1                                # 1 = champion
    n = len(teams)
    return pd.DataFrame({"Team": teams, "Title": (rank == 1).mean(0) * 100, "Top 4": (rank <= 4).mean(0) * 100, "Relegation": (rank > n - 3).mean(0) * 100,
                         "Expected points": pts.mean(0)}).sort_values("Expected points", ascending=False).reset_index(drop=True)
