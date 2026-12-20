"""Predictions. Usage:
  python -m src.predict --next-round [--mode auto|early|lineup] [--lineups file.csv]
  python -m src.predict --home Arsenal --away Chelsea
Probabilities always come from the frozen main model (team news did not clearly help, so it is NOT in the probabilities).
Team news is shown beside each prediction as key absences. Kickoffs are UTC internally, shown in Europe/Oslo."""
from __future__ import annotations

import argparse
import datetime as dt
import time
import json
import unicodedata

import joblib
import numpy as np
import pandas as pd
import requests

from . import config as C
from .features import build_features, load_inputs
from . import lineups as L
from . import playermatch as PM
from .check_api import read_key
from .teams import UnknownTeamError, to_canonical

OSLO = "Europe/Oslo"
CACHE = C.ROOT / "data" / "cache" / "fpl_availability"
LABEL = {"i": "injured", "s": "suspended", "d": "doubtful"}


# ------------------------------------------------------------------------------------ availability
def fetch_availability() -> tuple[pd.DataFrame, dict]:
    """Official FPL API; falls back to the latest repo snapshot. Saves a timestamped copy of every successful API call."""
    now = dt.datetime.now(dt.timezone.utc)
    try:
        r = requests.get(C.FPL_BOOTSTRAP_URL, timeout=C.HTTP_TIMEOUT, headers={"User-Agent": C.USER_AGENT}); r.raise_for_status()
        js = r.json()
        CACHE.mkdir(parents=True, exist_ok=True)
        (CACHE / f"bootstrap_{now:%Y%m%dT%H%M%SZ}.json").write_text(json.dumps({"fetched_utc": now.isoformat(), "elements": js["elements"], "teams": js["teams"]}))
        tn = {t["id"]: t["name"] for t in js["teams"]}
        el = pd.DataFrame(js["elements"])
        el["team"] = to_canonical([tn[t] for t in el["team"]], "FPL API teams")
        el = el.rename(columns={"element_type": "etype"})
        return el, {"source": "FPL API", "fetched_utc": now, "age_hours": 0.0}
    except (requests.RequestException, KeyError, ValueError, UnknownTeamError) as e:
        return _snapshot_fallback(f"FPL API unavailable ({type(e).__name__})")


def _snapshot_fallback(why: str) -> tuple[pd.DataFrame, dict]:
    s = str(max(C.FPL_SEASONS))
    ps = pd.read_csv(C.DATA_RAW / "fpl" / s / "playerstats.csv"); pl = pd.read_csv(C.DATA_RAW / "fpl" / s / "players.csv")
    g = int(ps.gw.max()); ps = ps[ps.gw == g].merge(pl, left_on="id", right_on="player_id")
    tc = pd.read_csv(C.DATA_RAW / "fpl" / s / "teams.csv"); m = dict(zip(tc.code, to_canonical(tc.name, "teams")))
    ps["team"] = ps.team_code.map(m); ps["etype"] = ps.position.map({"Goalkeeper": 1, "Defender": 2, "Midfielder": 3, "Forward": 4})
    return ps, {"source": f"repo snapshot (round {g}); {why}", "fetched_utc": None, "age_hours": None}


def key_absences(el: pd.DataFrame, team: str, meta: dict) -> str:
    """Approximation for display only: key = started >=70% of the team's matches and top-3 in the squad by FPL points, or the
    first-choice goalkeeper. (The model-side player value is not used here.)"""
    t = el[el.team == team]
    if t.empty:
        return "n/a"
    max_starts = max(t["starts"].max(), 1) if "starts" in t else 1
    top3 = set(t.nlargest(C.TN_KEY_TOP_N, "total_points").index)
    gk = t[t.etype == 1].nlargest(1, "minutes").index
    out = []
    for i, r in t[t.status.isin(LABEL)].iterrows():
        key = (r["starts"] / max_starts >= C.TN_KEY_START_RATE and i in top3) or i in gk
        if key:
            ch = r["chance_of_playing_next_round"]
            out.append(f"{r['web_name']} ({LABEL[r['status']]}{'' if pd.isna(ch) else f', {int(ch)}%'})")
    stale = "" if meta["age_hours"] is not None and meta["age_hours"] <= C.TN_MAX_SNAPSHOT_AGE_HOURS else " [team news age unknown/stale]"
    return ("; ".join(out) or "none") + stale


# --------------------------------------------------------------------------------------- lineups
def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(s).lower()) if not unicodedata.combining(c)).replace("-", " ").strip()


def read_manual_lineups(path: str, el: pd.DataFrame) -> tuple[dict[str, list[str]], list[str]]:
    """CSV with columns team,player (starters only). Returns {team: [web_name,...]} and a list of unmatched names (never guessed)."""
    df = pd.read_csv(path); teams = to_canonical(df["team"], "lineup csv")
    out: dict[str, list[str]] = {}; unmatched = []
    for team, player in zip(teams, df["player"]):
        pool = el[el.team == team]
        keys = {_norm(r.web_name): r.web_name for r in pool.itertuples()} | {_norm(r.second_name): r.web_name for r in pool.itertuples() if hasattr(r, "second_name")}
        hit = keys.get(_norm(player)) or next((v for k, v in keys.items() if k and (k in _norm(player) or _norm(player) in k)), None)
        (out.setdefault(team, []).append(hit) if hit else unmatched.append(f"{team}: {player}"))
    return out, unmatched


# ----------------------------------------------------------------------------------------- model
def load_model():
    d = joblib.load(C.MODELS_DIR / "main_model.joblib")
    return d["model"], d["meta"]


def reason_items(model, row: pd.Series, k: int = 3) -> list[dict]:
    """Top feature contributions to the home-vs-away log-odds from the logistic-regression component (coef x standardised value).
    Positive = pushes towards a home win. Real feature values only."""
    from .features import CORE_FEATURE_COLS
    lr = model.members[0]; sc, clf = lr.m.steps[0][1], lr.m.steps[1][1]
    z = (row[CORE_FEATURE_COLS].astype(float).values - sc.mean_) / sc.scale_
    contrib = (clf.coef_[0] - clf.coef_[2]) * z
    return [{"feature": CORE_FEATURE_COLS[j], "text": label(CORE_FEATURE_COLS[j], row), "contribution": float(contrib[j])} for j in np.argsort(-np.abs(contrib))[:k]]


def reasons(model, row: pd.Series, k: int = 3) -> str:
    return "; ".join(f"{i['text']} ({'favours home' if i['contribution'] > 0 else 'favours away'})" for i in reason_items(model, row, k))


_STAT = {"pts5": "points/game last 5", "pts10": "points/game last 10", "gf5": "goals for last 5", "ga5": "goals against last 5", "gf10": "goals for last 10", "ga10": "goals against last 10",
         "ewm_pts": "weighted recent points", "ewm_gf": "weighted goals for", "ewm_ga": "weighted goals against", "sh10": "shots/game", "sot10": "shots on target/game",
         "sha10": "shots conceded/game", "sota10": "shots on target conceded/game", "conv10": "shot conversion", "cs10": "clean-sheet rate", "vpts10": "venue points/game",
         "vgf10": "venue goals for", "vga10": "venue goals against", "rest": "rest days", "played": "matches played", "season_ppg": "season points/game", "elo": "Elo",
         "promoted": "promoted", "hist_n": "matches of history"}
_DIFF = {"d_elo": "Elo gap", "elo_diff_hfa": "Elo gap incl. home edge", "elo_exp_home": "Elo win expectancy (home)", "d_pts10": "points/game gap, last 10", "d_gd10": "goal-difference gap, last 10",
         "d_ewm_pts": "recent points-form gap", "d_ewm_gd": "recent goal-difference-form gap", "d_sot10": "shots-on-target gap", "d_sota10": "shots-on-target-conceded gap",
         "d_vpts10": "home-at-home vs away-away points gap", "d_rest": "rest-days gap", "d_season_ppg": "season points/game gap", "att_vs_def_h": "home attack vs away defence",
         "att_vs_def_a": "away attack vs home defence", "sot_att_vs_def_h": "home shots-on-target vs away defence", "sot_att_vs_def_a": "away shots-on-target vs home defence",
         "h2h_n": "head-to-head meetings", "h2h_gd": "head-to-head goal difference (shrunk)", "h2h_ptsdiff": "head-to-head points (shrunk)",
         "league_home_adv": "league-wide home advantage", "league_home_win_rate": "league home-win rate"}


def label(c: str, row: pd.Series) -> str:
    v = float(row[c])
    if c in _DIFF:
        return f"{_DIFF[c]} {v:+.2f}"
    side, stat = ("Home", c[2:]) if c.startswith("h_") else ("Away", c[2:])
    return f"{side} {_STAT.get(stat, stat)} {v:.2f}"


def fixture_row(feats: pd.DataFrame, matches: pd.DataFrame, fpl: pd.DataFrame, home: str, away: str) -> pd.Series:
    up = feats[~feats.finished & (feats.home == home) & (feats.away == away)].sort_values("date")
    if len(up):
        return up.iloc[0]
    last = matches[matches.finished].date.max(); d = max(pd.Timestamp.now().normalize(), last + pd.Timedelta(days=1))
    syn = pd.DataFrame([{"match_id": f"adhoc|{home}|{away}", "season": int(matches.season.max()), "date": d, "kickoff_utc": pd.NaT, "gameweek": np.nan, "home": home,
                         "away": away, "finished": False, "result": np.nan}])
    f2 = build_features(pd.concat([matches, syn], ignore_index=True), fpl)
    return f2[f2.match_id == f"adhoc|{home}|{away}"].iloc[0]


def key_set(el: pd.DataFrame, team: str) -> set[str]:
    """Key players: started >=70% of the team's matches and top-3 by FPL points, or the first-choice goalkeeper."""
    t = el[el.team == team]
    if t.empty:
        return set()
    ms = max(t["starts"].max(), 1)
    top3 = set(t.nlargest(C.TN_KEY_TOP_N, "total_points").index)
    gk = set(t[t.etype == 1].nlargest(1, "minutes").index)
    return {r.web_name for i, r in t.iterrows() if (r["starts"] / ms >= C.TN_KEY_START_RATE and i in top3) or i in gk}


_LAST = {}


def last_starters(team: str) -> set[str]:
    """web names of the team's most recent starting XI (from finished-match player data)."""
    if not _LAST:
        from . import teamnews_data as TD
        feats = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
        pl = TD.load_players(); pms = TD.load_player_match_stats(feats, pl, {})
        names = pl.sort_values("season").drop_duplicates("player_code", keep="last").set_index("player_code")["web_name"]
        for t, g in pms[pms.started].sort_values("date").groupby("team"):
            _LAST[t] = set(g[g.date == g.date.max()].player_code.map(names))
    return _LAST.get(team, set())


def lineup_report(team: str, xi, subs, el: pd.DataFrame) -> dict:
    ov = PM.load_overrides()
    mx, ms = PM.match_team(team, xi, el, ov), PM.match_team(team, subs, el, ov)
    PM.save_mapping(team, mx + ms, list(xi) + list(subs))
    xi_n = {m.fpl_web_name for m in mx if m.fpl_web_name}; sub_n = {m.fpl_web_name for m in ms if m.fpl_web_name}
    status = {r.web_name: r.status for r in el[el.team == team].itertuples()}
    absent = []
    for k in sorted(key_set(el, team) - xi_n):
        why = "on the bench" if k in sub_n else f"out ({LABEL[status[k]]}, already known)" if status.get(k) in LABEL else "not in squad"
        absent.append(f"{k} ({why})")
    return dict(absent=absent, replacements=sorted(xi_n - last_starters(team)), unmatched=[m.hl_name for m in mx if not m.fpl_web_name], conf=sum(bool(m.fpl_web_name) for m in mx) / max(len(xi), 1))


class Ctx:
    def __init__(self, model, meta, el, am, provider, mode, early_only):
        self.model, self.meta, self.el, self.am, self.provider, self.mode, self.early_only = model, meta, el, am, provider, mode, early_only
        self.fx_cache: dict = {}


def get_lineup(ctx: Ctx, r, ko, now):
    """Returns (Lineup|None, note|None). Only asks the provider when a lineup can plausibly exist (saves quota)."""
    if ctx.provider is None or ctx.mode == "early":
        return None, None
    try:
        if isinstance(ctx.provider, L.ManualCsvProvider):
            return ctx.provider.lineup(L.ApiFixture(None, ko, r["home"], r["away"])), None
        if ctx.mode == "auto" and (ko - now) > pd.Timedelta(minutes=C.HL_LINEUP_LOOKAHEAD_MIN):
            return None, None
        day = ko.date()
        if day not in ctx.fx_cache:
            ctx.fx_cache[day] = ctx.provider.fixtures(day)
        fx = next((f for f in ctx.fx_cache[day] if f.home == r["home"] and f.away == r["away"]), None)
        if fx is None:
            return None, "fixture not found at lineup provider"
        return ctx.provider.lineup(fx), None
    except L.QuotaReached as e:
        return None, f"lineup request skipped: {e}"
    except L.ProviderError as e:
        return None, f"lineup provider error: {e}"


def evaluate_match(ctx: Ctx, r, now) -> dict:
    ko = pd.to_datetime(r["kickoff_utc"], utc=True) if pd.notna(r["kickoff_utc"]) else pd.NaT
    when = ko.tz_convert(OSLO).strftime("%a %d %b %H:%M") if pd.notna(ko) else str(pd.Timestamp(r["date"]).date())
    base = {"Kickoff (Oslo)": when, "Match": f"{r['home']} v {r['away']}"}
    lu, err = get_lineup(ctx, r, ko, now) if pd.notna(ko) else (None, None)
    mode, note = L.select_mode(ko, now, lu)
    if mode == "started":
        return {**base, "Mode": "-", "Note": note, "_mode": "started"}
    if ctx.mode == "lineup" and mode == "early":
        note = note + " (lineup mode requested but not possible)"
    if ctx.mode == "early":
        mode, note = "early", "early mode requested"
    p_early = ctx.model.predict_proba(pd.DataFrame([r]))[0]
    p = p_early.copy()                       # team news is not in the probabilities (it did not help), so lineup == early
    row = {**base, "Mode": mode, "Home win": p[0], "Draw": p[1], "Away win": p[2], "Change vs early (pp)": float(np.abs(p - p_early).max() * 100),
           "Most likely": {0: r["home"] + " win", 1: "Draw", 2: r["away"] + " win"}[int(p.argmax())], "Main reasons": reasons(ctx.model, r), "_mode": mode,
           "_p_early": p_early, "_p": p, "_match_id": r["match_id"], "_kickoff": ko, "Note": note + (f"; {err}" if err else "")}
    if mode == "lineup" and not ctx.el.empty:
        rep = {t: lineup_report(t, lu.home_xi if t == r["home"] else lu.away_xi, lu.home_subs if t == r["home"] else lu.away_subs, ctx.el) for t in (r["home"], r["away"])}
        row["Key absences"] = " | ".join(f"{t}: {', '.join(v['absent']) or 'none'}" for t, v in rep.items())
        row["Replacements"] = " | ".join(f"{t}: {', '.join(v['replacements']) or 'none'}" for t, v in rep.items())
        row["_lineup"] = lu
        un = [f"{t}: {', '.join(v['unmatched'])}" for t, v in rep.items() if v["unmatched"]]
        conf = min(v["conf"] for v in rep.values())
        row["Confidence"] = "full" if not un else f"reduced ({int(conf * 11)}/11 matched; unmatched {'; '.join(un)})"
    else:
        row["Key absences"] = "n/a" if ctx.el.empty else f"{r['home']}: {key_absences(ctx.el, r['home'], ctx.am)} | {r['away']}: {key_absences(ctx.el, r['away'], ctx.am)}"
        row["Replacements"] = "-"; row["Confidence"] = "full" if mode == "early" else "-"
    return row


def log_predictions(rows: list[dict], meta: dict) -> None:
    """Every prediction, with its mode, is appended with a timestamp so lineup-vs-early accuracy can be measured later."""
    C.REPORTS_DIR.mkdir(exist_ok=True); (C.REPORTS_DIR / "predictions").mkdir(exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    recs = []
    for r in rows:
        if "_p" not in r:
            continue
        recs.append({"predicted_at_utc": ts, "match_id": r["_match_id"], "mode": r["Mode"], "p_home": r["_p"][0], "p_draw": r["_p"][1], "p_away": r["_p"][2],
                     "data_cutoff": meta["data_cutoff"], "model_trained_at": meta["trained_at_utc"], "confidence": r.get("Confidence")})
    _to_db(rows, meta, ts)
    if recs:
        f = C.REPORTS_DIR / "predictions" / "prediction_log.csv"
        pd.DataFrame(recs).to_csv(f, mode="a", header=not f.exists(), index=False)
        pd.DataFrame(recs).to_csv(C.REPORTS_DIR / "predictions" / f"predictions_{ts.replace(':', '')}.csv", index=False)


def _to_db(rows: list[dict], meta: dict, ts: str) -> None:
    """Also append to the dashboard database (append-only). Ad-hoc pairings that are not scheduled fixtures are not stored."""
    from . import db
    from .import_history import match_frame, model_version
    todo = [r for r in rows if "_p" in r and not str(r["_match_id"]).startswith("adhoc|")]
    if not todo:
        return
    with db.session() as con:
        known = {x[0] for x in con.execute("SELECT match_id FROM matches")}
        if any(r["_match_id"] not in known for r in todo):
            db.sync_matches(con, match_frame())
        for r in todo:
            try:
                db.add_prediction(con, match_id=r["_match_id"], created_utc=ts, kickoff_utc=r["_kickoff"], mode=r["Mode"], probs=r["_p"], model_version=model_version("live", meta["trained_at_utc"]),
                                  source="live", data_cutoff=meta["data_cutoff"], main_reasons=r.get("Main reasons"), key_absences=r.get("Key absences") if r.get("Key absences") != "n/a" else None,
                                  lineup_confidence=r.get("Confidence"))
            except db.PredictionRejected as e:
                print("not stored as live:", e)
            lu = r.get("_lineup")
            if lu is not None and r["Mode"] == "lineup":
                for team, xi, subs in ((r["Match"].split(" v ")[0], lu.home_xi, lu.home_subs), (r["Match"].split(" v ")[1], lu.away_xi, lu.away_subs)):
                    db.add_lineup(con, r["_match_id"], ts, team, [p.name for p in xi], [p.name for p in subs])
        db.set_meta(con, "last_prediction_run", ts)


def show(rows: list[dict]) -> None:
    cols = ["Kickoff (Oslo)", "Match", "Mode", "Home win", "Draw", "Away win", "Change vs early (pp)", "Key absences", "Replacements", "Most likely", "Main reasons", "Confidence", "Note"]
    df = pd.DataFrame(rows).reindex(columns=cols)
    for c in ("Home win", "Draw", "Away win"):
        df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.1%}")
    df["Change vs early (pp)"] = df["Change vs early (pp)"].map(lambda v: "" if pd.isna(v) else f"{v:+.1f}")
    pd.set_option("display.width", 300, "display.max_colwidth", 80, "display.max_columns", 30)
    print(df.fillna("").to_string(index=False))


def watch(ctx: Ctx, rows, sleep=time.sleep, clock=lambda: pd.Timestamp.now(tz="UTC")) -> list[dict]:
    """Every WATCH_INTERVAL_S, from WATCH_START_MIN before each kickoff until its lineups arrive; stops at kickoff or when the quota ends."""
    pending = {r["match_id"]: r for r in rows}; results = []
    while pending:
        now = clock()
        for mid, r in list(pending.items()):
            ko = pd.to_datetime(r["kickoff_utc"], utc=True)
            if now >= ko:
                print(f"[{now:%H:%M}Z] {r['home']} v {r['away']}: kickoff reached, stopped watching (no lineup prediction)"); del pending[mid]; continue
            if (ko - now) <= pd.Timedelta(minutes=C.WATCH_START_MIN):
                ctx.mode = "auto"; row = evaluate_match(ctx, r, now)
                if row["_mode"] == "lineup":
                    print(f"[{now:%H:%M}Z] lineups in for {r['home']} v {r['away']}"); show([row]); results.append(row); del pending[mid]
                elif "quota" in str(row.get("Note", "")) or "budget" in str(row.get("Note", "")):
                    print(row["Note"]); return results
        if pending:
            sleep(C.WATCH_INTERVAL_S)
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--next-round", action="store_true"); ap.add_argument("--today", action="store_true"); ap.add_argument("--watch", action="store_true")
    ap.add_argument("--home"); ap.add_argument("--away")
    ap.add_argument("--mode", choices=["auto", "early", "lineup"], default="auto"); ap.add_argument("--lineups", help="manual CSV: team,player[,role] (starters; role=sub for bench)")
    ap.add_argument("--no-team-news", action="store_true", help="skip FPL API / key absences")
    a = ap.parse_args()
    model, meta = load_model()
    matches, fpl = load_inputs()
    feats = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    now = pd.Timestamp.now(tz="UTC")
    up = feats[~feats.finished].copy(); up["kickoff_utc"] = pd.to_datetime(up["kickoff_utc"], utc=True)
    if a.next_round:
        fut = up[up.kickoff_utc > now].sort_values("kickoff_utc")
        rnd = fut[fut.gameweek == fut.gameweek.iloc[0]] if len(fut) else fut
        rows = [r for _, r in rnd.iterrows()]
    elif a.today:
        d = now.tz_convert(OSLO).date()
        rows = [r for _, r in up[up.kickoff_utc.dt.tz_convert(OSLO).dt.date == d].sort_values("kickoff_utc").iterrows()]
        if not rows:
            print("no scheduled matches today"); return
    elif a.home and a.away:
        h, aw = to_canonical([a.home, a.away], "command line")
        rows = [fixture_row(feats, matches, fpl, h, aw)]
    else:
        ap.error("give --next-round, --today or --home X --away Y")
    el, am = (pd.DataFrame(), {"source": "skipped", "age_hours": None}) if a.no_team_news else fetch_availability()
    provider = None
    if a.lineups:
        provider = L.ManualCsvProvider(a.lineups)
    elif a.mode != "early" and not (a.home and a.away) and read_key():
        provider = L.HighlightlyProvider(read_key())
    ctx = Ctx(model, meta, el, am, provider, a.mode, a.mode == "early")
    if a.watch:
        out = watch(ctx, rows)
    else:
        out = [evaluate_match(ctx, r, now) for r in rows]
        show(out)
    log_predictions(out, meta)
    used = f"; Highlightly requests used today: {provider.quota.used()}/{C.HL_DAILY_LIMIT}" if isinstance(provider, L.HighlightlyProvider) else ""
    print(f"\nmodel trained {meta['trained_at_utc']} on data up to {meta['data_cutoff']}; team news source: {am['source']}{used}.")
    print("Team news / lineups are NOT in the probabilities (they did not improve them in testing), so 'Change vs early' is 0.0 pp; they are shown as context.")


if __name__ == "__main__":
    main()
