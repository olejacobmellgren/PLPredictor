"""Pre-match features. LEAKAGE RULE: a match's features are computed from `state` BEFORE that match
(and every other match of the same date) is added to it. State is only ever updated from finished matches
of strictly earlier dates.

build_features(matches, fpl_stats) -> one row per match (finished or scheduled) with the features below.
The only columns that describe the match's own outcome are the targets (y, home_goals, away_goals), which are
never in FEATURE_COLS.
"""
from __future__ import annotations

import math
from collections import defaultdict, deque

import numpy as np
import pandas as pd

from . import config as C

KEY = ["season", "home", "away"]
TARGET_COLS = ["y", "home_goals", "away_goals"]
ID_COLS = ["match_id", "season", "date", "kickoff_utc", "gameweek", "home", "away", "finished"]

DETAIL_STATS = ["poss", "xg", "xga", "bc", "bca", "box", "defact"]   # FPL Core Insights, 2024/25 onward
BASE_STATS = ["pts5", "gf5", "ga5", "pts10", "gf10", "ga10", "ewm_pts", "ewm_gf", "ewm_ga",
              "sh10", "sot10", "conv10", "sha10", "sota10", "cs10",
              "vpts10", "vgf10", "vga10", "rest", "played", "season_ppg", "promoted", "hist_n", "elo"]


def _feature_names() -> list[str]:
    cols = [f"{s}_{x}" for s in ("h", "a") for x in BASE_STATS]
    cols += ["d_elo", "elo_diff_hfa", "elo_exp_home", "d_pts10", "d_gd10", "d_ewm_pts", "d_ewm_gd",
             "d_sot10", "d_sota10", "d_vpts10", "d_rest", "d_season_ppg"]
    cols += ["att_vs_def_h", "att_vs_def_a", "sot_att_vs_def_h", "sot_att_vs_def_a"]
    cols += ["h2h_n", "h2h_gd", "h2h_ptsdiff"]
    cols += ["league_home_adv", "league_home_win_rate"]
    return cols


def _detail_names() -> list[str]:
    cols = [f"{s}_{x}10" for s in ("h", "a") for x in DETAIL_STATS]
    cols += ["d_poss10", "d_xg10", "d_xga10", "d_bc10", "d_box10", "d_defact10", "d_xgd10"]
    return cols


CORE_FEATURE_COLS = _feature_names()
DETAIL_FEATURE_COLS = _detail_names()
FEATURE_COLS = CORE_FEATURE_COLS + DETAIL_FEATURE_COLS


# --------------------------------------------------------------------------------------- helpers
def _shrunk_mean(vals, prior: float, k: float) -> float:
    vals = [v for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))]
    return (sum(vals) + k * prior) / (len(vals) + k)


def _ewm_shrunk(vals_recent_first, prior: float, k: float, alpha: float) -> float:
    pairs = [(v, (1 - alpha) ** i) for i, v in enumerate(vals_recent_first) if v is not None and not np.isnan(v)]
    sw = sum(w for _, w in pairs)
    return (sum(v * w for v, w in pairs) + k * prior) / (sw + k)


def _nz(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else float(x)


class _League:
    """Running league-wide averages from earlier finished matches only."""

    def __init__(self):
        self.m = deque(maxlen=max(C.LEAGUE_WINDOW, C.HOME_ADV_WINDOW))

    def add(self, hg, ag, hs, as_, hst, ast):
        self.m.append((hg, ag, hs, as_, hst, ast))

    def priors(self) -> dict:
        d = dict(C.DEFAULT_PRIORS)
        if len(self.m) < 50:
            return d
        a = np.array(self.m, dtype=float)
        w = a[-C.LEAGUE_WINDOW:]
        d["goals"] = float(np.mean(np.r_[w[:, 0], w[:, 1]]))
        sh = np.r_[w[:, 2], w[:, 3]]; st = np.r_[w[:, 4], w[:, 5]]
        if np.isfinite(sh).any():
            d["shots"] = float(np.nanmean(sh))
        if np.isfinite(st).any():
            d["sot"] = float(np.nanmean(st))
        d["cs"] = float(np.mean(np.r_[w[:, 1] == 0, w[:, 0] == 0]))
        ph, pd_ = np.mean(w[:, 0] > w[:, 1]), np.mean(w[:, 0] == w[:, 1])
        pa = 1 - ph - pd_
        d["ppg"] = float((3 * (ph + pa) + 2 * pd_) / 2)
        r = a[-C.HOME_ADV_WINDOW:]
        d["home_adv"] = float(np.mean(r[:, 0] - r[:, 1]))
        d["home_win"] = float(np.mean(r[:, 0] > r[:, 1]))
        return d


def _elo_expected(r_home: float, r_away: float) -> float:
    return 1.0 / (1.0 + 10 ** (-(r_home + C.ELO_HFA - r_away) / 400.0))


def _elo_update(elo: dict, home: str, away: str, hg: int, ag: int) -> None:
    exp_h = _elo_expected(elo[home], elo[away])
    s_h = 1.0 if hg > ag else 0.5 if hg == ag else 0.0
    gd = abs(hg - ag)
    mult = 1.0 if gd <= 1 else 1.5 if gd == 2 else (11 + gd) / 8.0     # World Football Elo goal-difference scaling
    delta = C.ELO_K * mult * (s_h - exp_h)
    elo[home] += delta
    elo[away] -= delta


# ------------------------------------------------------------------------------------- main build
def build_features(matches: pd.DataFrame, fpl_stats: pd.DataFrame | None = None) -> pd.DataFrame:
    """matches: processed matches table (finished rows have results; unfinished rows have NaN results).
    Rows are processed by date; unfinished rows get features from the state of all earlier finished matches."""
    m = matches.copy()
    m["date"] = pd.to_datetime(m["date"])
    m = m.sort_values(["date", "home"]).reset_index(drop=True)

    det = {}
    if fpl_stats is not None and len(fpl_stats):
        cols = ["home_possession", "away_possession", "home_expected_goals_xg", "away_expected_goals_xg",
                "home_big_chances", "away_big_chances", "home_touches_in_opposition_box", "away_touches_in_opposition_box",
                "home_tackles_won", "away_tackles_won", "home_interceptions", "away_interceptions",
                "home_clearances", "away_clearances", "home_blocks", "away_blocks"]
        f = fpl_stats[fpl_stats["finished"].astype(bool)]
        for r in f[KEY + cols].itertuples(index=False):
            d = dict(zip(KEY + cols, r))
            if pd.isna(d["home_possession"]) or pd.isna(d["home_expected_goals_xg"]):
                continue
            det[(d["season"], d["home"], d["away"])] = d

    alpha = 1 - 0.5 ** (1 / C.EWM_HALFLIFE)
    hist: dict[str, list[dict]] = defaultdict(list)
    elo: dict[str, float] = {}
    league = _League()
    h2h: dict[frozenset, list[tuple]] = defaultdict(list)   # (date, home, away, hg, ag)
    season_teams = {int(s): set(g["home"]) | set(g["away"]) for s, g in m.groupby("season")}   # fixture lists are public pre-season
    last_season = None
    prev_teams: set[str] = set()
    promoted_now: set[str] = set()
    season_pts: dict[str, list[float]] = defaultdict(list)

    rows = []
    for date, day in m.groupby("date", sort=True):
        season = int(day["season"].iloc[0])
        if season != last_season:                         # ---- season rollover (uses only prior info)
            teams = season_teams[season]
            for t in list(elo):
                elo[t] = C.ELO_SEASON_KEEP * elo[t] + (1 - C.ELO_SEASON_KEEP) * C.ELO_INIT
            promoted_now = set() if last_season is None else (teams - prev_teams)
            for t in teams:
                if t not in elo:
                    elo[t] = C.ELO_INIT if last_season is None else C.ELO_PROMOTED
                elif t in promoted_now:                    # returning after absence: blend with the promoted prior
                    elo[t] = 0.5 * elo[t] + 0.5 * C.ELO_PROMOTED
            season_pts = defaultdict(list)
            prev_teams, last_season = teams, season
        pri = league.priors()

        # ---- 1. compute features for every match on this date from the CURRENT state -------------
        for r in day.itertuples(index=False):
            rows.append(_row(r, date, hist, elo, h2h, pri, alpha, promoted_now, season_pts))

        # ---- 2. only now fold this date's finished results into the state ------------------------
        for r in day.itertuples(index=False):
            if not bool(r.finished):
                continue
            hg, ag = int(r.home_goals), int(r.away_goals)
            _elo_update(elo, r.home, r.away, hg, ag)
            d = det.get((r.season, r.home, r.away))
            for team, opp, venue, gf, ga, sh, sot, shA, sotA in (
                    (r.home, r.away, "H", hg, ag, r.home_shots, r.home_sot, r.away_shots, r.away_sot),
                    (r.away, r.home, "A", ag, hg, r.away_shots, r.away_sot, r.home_shots, r.home_sot)):
                pts = 3.0 if gf > ga else 1.0 if gf == ga else 0.0
                rec = dict(date=date, venue=venue, opp=opp, gf=gf, ga=ga, pts=pts, sh=_nz(sh), sot=_nz(sot),
                           sha=_nz(shA), sota=_nz(sotA), cs=1.0 if ga == 0 else 0.0, det=None)
                if d is not None:
                    s, o = ("home", "away") if venue == "H" else ("away", "home")
                    rec["det"] = dict(
                        poss=d[f"{s}_possession"], xg=d[f"{s}_expected_goals_xg"], xga=d[f"{o}_expected_goals_xg"],
                        bc=d[f"{s}_big_chances"], bca=d[f"{o}_big_chances"], box=d[f"{s}_touches_in_opposition_box"],
                        defact=sum(d[f"{s}_{k}"] for k in ("tackles_won", "interceptions", "clearances", "blocks")))
                hist[team].append(rec)
                season_pts[team].append(pts)
            h2h[frozenset((r.home, r.away))].append((date, r.home, r.away, hg, ag))
            league.add(hg, ag, _nz(r.home_shots) or np.nan, _nz(r.away_shots) or np.nan,
                       _nz(r.home_sot) or np.nan, _nz(r.away_sot) or np.nan)

    out = pd.DataFrame(rows)
    out = out.reindex(columns=ID_COLS + TARGET_COLS + FEATURE_COLS)
    return out


def _team_stats(team, date, venue, hist, elo, pri, alpha, promoted_now, season_pts) -> dict:
    cutoff = date - pd.Timedelta(days=C.MAX_HISTORY_DAYS)
    recs = [r for r in reversed(hist[team]) if r["date"] >= cutoff]          # most recent first
    assert all(r["date"] < date for r in recs), "history contains a match not strictly before this date"
    s: dict = {}
    for n in C.FORM_WINDOWS:
        w = recs[:n]
        s[f"pts{n}"] = _shrunk_mean([r["pts"] for r in w], pri["ppg"], C.SHRINK_K)
        s[f"gf{n}"] = _shrunk_mean([r["gf"] for r in w], pri["goals"], C.SHRINK_K)
        s[f"ga{n}"] = _shrunk_mean([r["ga"] for r in w], pri["goals"], C.SHRINK_K)
    w20 = recs[:20]
    s["ewm_pts"] = _ewm_shrunk([r["pts"] for r in w20], pri["ppg"], C.SHRINK_K, alpha)
    s["ewm_gf"] = _ewm_shrunk([r["gf"] for r in w20], pri["goals"], C.SHRINK_K, alpha)
    s["ewm_ga"] = _ewm_shrunk([r["ga"] for r in w20], pri["goals"], C.SHRINK_K, alpha)
    w = recs[:10]
    s["sh10"] = _shrunk_mean([r["sh"] for r in w], pri["shots"], C.SHRINK_K)
    s["sot10"] = _shrunk_mean([r["sot"] for r in w], pri["sot"], C.SHRINK_K)
    s["sha10"] = _shrunk_mean([r["sha"] for r in w], pri["shots"], C.SHRINK_K)
    s["sota10"] = _shrunk_mean([r["sota"] for r in w], pri["sot"], C.SHRINK_K)
    s["cs10"] = _shrunk_mean([r["cs"] for r in w], pri["cs"], C.SHRINK_K)
    g = sum(r["gf"] for r in w if r["sh"] is not None); sh = sum(r["sh"] for r in w if r["sh"] is not None)
    conv_prior = pri["goals"] / pri["shots"]
    s["conv10"] = (g + C.SHRINK_K_CONV * conv_prior) / (sh + C.SHRINK_K_CONV)
    v = [r for r in recs if r["venue"] == venue][:10]                       # home team: at home; away team: away
    vp = pri["ppg"] + (0.25 if venue == "H" else -0.25)
    s["vpts10"] = _shrunk_mean([r["pts"] for r in v], vp, C.SHRINK_K)
    s["vgf10"] = _shrunk_mean([r["gf"] for r in v], pri["goals"] * (1.15 if venue == "H" else 0.87), C.SHRINK_K)
    s["vga10"] = _shrunk_mean([r["ga"] for r in v], pri["goals"] * (0.87 if venue == "H" else 1.15), C.SHRINK_K)
    s["rest"] = float(min((date - recs[0]["date"]).days, C.REST_CAP_DAYS)) if recs else float(C.REST_CAP_DAYS)
    sp = season_pts[team]
    s["played"] = float(len(sp))
    s["season_ppg"] = _shrunk_mean(sp, pri["ppg"], C.SHRINK_K)
    s["promoted"] = float(team in promoted_now)
    s["hist_n"] = float(len(recs))
    s["elo"] = elo[team]
    # detailed stats: mean of last 10 matches that have them; NaN until enough exist
    dw = [r["det"] for r in recs if r["det"] is not None][:10]
    for k in DETAIL_STATS:
        s[f"{k}10"] = float(np.mean([x[k] for x in dw])) if len(dw) >= C.MIN_DETAIL_MATCHES else np.nan
    return s


def _row(r, date, hist, elo, h2h, pri, alpha, promoted_now, season_pts) -> dict:
    hs = _team_stats(r.home, date, "H", hist, elo, pri, alpha, promoted_now, season_pts)
    as_ = _team_stats(r.away, date, "A", hist, elo, pri, alpha, promoted_now, season_pts)
    row = {"match_id": r.match_id, "season": r.season, "date": date, "kickoff_utc": r.kickoff_utc,
           "gameweek": r.gameweek, "home": r.home, "away": r.away, "finished": bool(r.finished)}
    if bool(r.finished):                       # targets only; never read by feature code above
        row["y"] = {"H": 0, "D": 1, "A": 2}[r.result]
        row["home_goals"], row["away_goals"] = r.home_goals, r.away_goals
    for k in BASE_STATS:
        row[f"h_{k}"], row[f"a_{k}"] = hs[k], as_[k]
    row["d_elo"] = hs["elo"] - as_["elo"]
    row["elo_diff_hfa"] = row["d_elo"] + C.ELO_HFA
    row["elo_exp_home"] = _elo_expected(hs["elo"], as_["elo"])
    row["d_pts10"] = hs["pts10"] - as_["pts10"]
    row["d_gd10"] = (hs["gf10"] - hs["ga10"]) - (as_["gf10"] - as_["ga10"])
    row["d_ewm_pts"] = hs["ewm_pts"] - as_["ewm_pts"]
    row["d_ewm_gd"] = (hs["ewm_gf"] - hs["ewm_ga"]) - (as_["ewm_gf"] - as_["ewm_ga"])
    row["d_sot10"] = hs["sot10"] - as_["sot10"]
    row["d_sota10"] = hs["sota10"] - as_["sota10"]
    row["d_vpts10"] = hs["vpts10"] - as_["vpts10"]
    row["d_rest"] = hs["rest"] - as_["rest"]
    row["d_season_ppg"] = hs["season_ppg"] - as_["season_ppg"]
    row["att_vs_def_h"] = hs["gf10"] - as_["ga10"]
    row["att_vs_def_a"] = as_["gf10"] - hs["ga10"]
    row["sot_att_vs_def_h"] = hs["sot10"] - as_["sota10"]
    row["sot_att_vs_def_a"] = as_["sot10"] - hs["sota10"]
    # head-to-head from the home team's perspective, heavily shrunk toward zero
    meets = [x for x in reversed(h2h[frozenset((r.home, r.away))]) if (date - x[0]).days <= C.H2H_MAX_DAYS][: C.H2H_MAX_MEETINGS]
    gds = [(x[3] - x[4]) if x[1] == r.home else (x[4] - x[3]) for x in meets]
    pds = [(np.sign(g) * 3 if g != 0 else 0) for g in gds]               # points difference for the home team's side
    row["h2h_n"] = float(len(meets))
    row["h2h_gd"] = sum(gds) / (len(gds) + C.SHRINK_K_H2H)
    row["h2h_ptsdiff"] = sum(1.5 * np.sign(g) for g in gds) / (len(gds) + C.SHRINK_K_H2H)
    row["league_home_adv"], row["league_home_win_rate"] = pri["home_adv"], pri["home_win"]
    for k in DETAIL_STATS:
        row[f"h_{k}10"], row[f"a_{k}10"] = hs[f"{k}10"], as_[f"{k}10"]
    row["d_poss10"] = hs["poss10"] - as_["poss10"]
    row["d_xg10"] = hs["xg10"] - as_["xg10"]
    row["d_xga10"] = hs["xga10"] - as_["xga10"]
    row["d_bc10"] = hs["bc10"] - as_["bc10"]
    row["d_box10"] = hs["box10"] - as_["box10"]
    row["d_defact10"] = hs["defact10"] - as_["defact10"]
    row["d_xgd10"] = (hs["xg10"] - hs["xga10"]) - (as_["xg10"] - as_["xga10"])
    return row


def load_inputs():
    m = pd.read_csv(C.DATA_PROCESSED / "matches.csv", parse_dates=["date"])
    f = pd.read_csv(C.DATA_PROCESSED / "fpl_match_stats.csv", parse_dates=["kickoff_utc"])
    return m, f


def main() -> None:
    m, f = load_inputs()
    feats = build_features(m, f)
    feats.to_csv(C.DATA_PROCESSED / "features.csv", index=False)
    fin = feats[feats.finished]
    print(f"features.csv: {len(feats)} rows ({len(fin)} finished, {len(feats) - len(fin)} scheduled), "
          f"{len(CORE_FEATURE_COLS)} core + {len(DETAIL_FEATURE_COLS)} detailed feature columns")
    core_nan = feats[CORE_FEATURE_COLS].isna().sum()
    print("core feature columns with NaN:", core_nan[core_nan > 0].to_dict() or "none")
    d = fin[fin.season >= 2024]
    print(f"detailed features available (all detailed columns non-NaN) for {int(d[DETAIL_FEATURE_COLS].notna().all(axis=1).sum())} of {len(d)} finished matches since 2024/25")


if __name__ == "__main__":
    main()
