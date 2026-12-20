"""Load raw files into clean tables with canonical team names.

Outputs (written by build_all):
  data/processed/matches.csv          one row per Premier League match (finished or scheduled)
  data/processed/fpl_match_stats.csv  FPL Core Insights detail stats (possession, xG, ...) 2024/25 onward
  data/processed/odds.csv             bookmaker odds + margin-free probabilities (BENCHMARK ONLY)
  data/processed/load_log.json        loading diagnostics used by the data report
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C
from .teams import to_canonical

CORE_MAP = {  # source (football-data style) -> our names
    "FTHG": "home_goals", "FTAG": "away_goals", "FTR": "result",
    "HTHG": "ht_home_goals", "HTAG": "ht_away_goals", "HTR": "ht_result", "Referee": "referee",
    "HS": "home_shots", "AS": "away_shots", "HST": "home_sot", "AST": "away_sot",
    "HF": "home_fouls", "AF": "away_fouls", "HC": "home_corners", "AC": "away_corners",
    "HY": "home_yellow", "AY": "away_yellow", "HR": "home_red", "AR": "away_red",
}
NUMERIC_CORE = [v for k, v in CORE_MAP.items() if k not in ("FTR", "HTR", "Referee")]
FPL_TO_CORE = {  # FPL Core Insights column -> our core column (used only for 2026/27 results)
    "home_score": "home_goals", "away_score": "away_goals",
    "home_total_shots": "home_shots", "away_total_shots": "away_shots",
    "home_shots_on_target": "home_sot", "away_shots_on_target": "away_sot",
    "home_fouls_committed": "home_fouls", "away_fouls_committed": "away_fouls",
    "home_corners": "home_corners", "away_corners": "away_corners",
    "home_yellow_cards": "home_yellow", "away_yellow_cards": "away_yellow",
    "home_red_cards": "home_red", "away_red_cards": "away_red",
}
KEY = ["season", "home", "away"]


@dataclass
class LoadLog:
    notes: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def note(self, msg: str) -> None:
        self.notes.append(msg)


def read_csv_tolerant(path) -> pd.DataFrame:
    """Read a football-data style CSV. Some old files have rows wider than the header; extra
    trailing fields are dropped (they are spurious). Fully blank rows are dropped."""
    txt = path.read_text(encoding="latin-1").lstrip("\ufeff").lstrip("ï»¿")
    rows = list(csv.reader(io.StringIO(txt)))
    header = [h.strip() for h in rows[0]]
    body = [r[: len(header)] + [""] * (len(header) - len(r)) for r in rows[1:] if any(x.strip() for x in r)]
    wide = sum(1 for r in rows[1:] if len(r) > len(header))
    df = pd.DataFrame(body, columns=header)
    df = df.loc[:, ~df.columns.duplicated()]          # keep first of any duplicated column name
    df = df.mask(df.apply(lambda c: c.str.strip() == ""))
    df.attrs["wide_rows"] = wide
    return df


def _season_from_code(code: str) -> int:
    yy = int(code[:2])
    return 2000 + yy if yy < 90 else 1900 + yy


def _parse_dates(s: pd.Series) -> pd.Series:
    """ISO dates (YYYY-MM-DD) are parsed as ISO; everything else is day-first (dd/mm/yy or dd/mm/yyyy).
    Never let pandas guess: dayfirst=True on '2000-10-01' silently means 10 January in some pandas versions."""
    s = s.astype(str).str.strip()
    iso = s.str.match(r"^\d{4}-\d{2}-\d{2}")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    if iso.any():
        out[iso] = pd.to_datetime(s[iso].str[:10], format="%Y-%m-%d")
    if (~iso).any():
        rest = s[~iso]
        four = rest.str.match(r"^\d{1,2}/\d{1,2}/\d{4}$")
        if four.any():
            out[rest.index[four]] = pd.to_datetime(rest[four], format="%d/%m/%Y")
        if (~four).any():
            out[rest.index[~four]] = pd.to_datetime(rest[~four], format="%d/%m/%y")
    if out.isna().any():
        raise ValueError(f"unparseable dates: {s[out.isna()].unique()[:5]}")
    return out


def _clean_fd_frame(df: pd.DataFrame, season: int, source: str, log: LoadLog) -> pd.DataFrame:
    df = df.dropna(subset=["HomeTeam", "AwayTeam"]).copy()
    out = pd.DataFrame({"season": season, "date": _parse_dates(df["Date"])})
    out["home"] = to_canonical(df["HomeTeam"], source)
    out["away"] = to_canonical(df["AwayTeam"], source)
    for src, dst in CORE_MAP.items():
        out[dst] = df[src].values if src in df else np.nan
    for c in NUMERIC_CORE:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


def load_datahub(log: LoadLog) -> pd.DataFrame:
    frames = []
    for y in range(C.FIRST_SEASON_START, C.LAST_DATAHUB_SEASON_START + 1):
        p = C.DATA_RAW / "datahub" / f"season-{C.season_code(y)}.csv"
        frames.append(_clean_fd_frame(read_csv_tolerant(p), y, f"datahub {C.season_code(y)}", log))
    return pd.concat(frames, ignore_index=True)


def load_footballdata(log: LoadLog) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (basic stats frame, raw odds columns frame). Used for cross-checks and odds only."""
    basics, odds = [], []
    for p in sorted((C.DATA_RAW / "footballdata").glob("E0_*.csv")):
        code = p.stem.split("_")[1]
        y = _season_from_code(code)
        raw = read_csv_tolerant(p)
        if raw.attrs.get("wide_rows"):
            log.note(f"football-data {code}: {raw.attrs['wide_rows']} rows had more fields than the header; "
                     f"extra trailing fields dropped (core columns unaffected)")
        b = _clean_fd_frame(raw, y, f"footballdata {code}", log)
        basics.append(b)
        keep = raw.loc[raw["HomeTeam"].notna()]
        extra = {c: pd.to_numeric(keep[c].values, errors="coerce") for c in raw.columns
                 if c not in ("Div", "Date", "Time", "HomeTeam", "AwayTeam", "Referee") and c not in CORE_MAP}
        odds.append(pd.concat([b[KEY + ["date"]].reset_index(drop=True), pd.DataFrame(extra)], axis=1))
    return pd.concat(basics, ignore_index=True), pd.concat(odds, ignore_index=True)


def _read_fpl_csv(path) -> pd.DataFrame:
    return pd.read_csv(path)


def load_fpl(log: LoadLog) -> pd.DataFrame:
    """All FPL Core Insights Premier League rows (finished and scheduled), deduped on match_id."""
    frames = []
    for season in C.FPL_SEASONS:
        start = int(season[:4])
        base = C.DATA_RAW / "fpl" / season
        teams = pd.read_csv(base / "teams.csv")
        code_to_name = dict(zip(teams["code"].astype(int), to_canonical(teams["name"], f"fpl teams {season}")))
        parts, mism = [], 0
        for gw in range(1, C.N_GAMEWEEKS + 1):
            m = _read_fpl_csv(base / f"GW{gw}" / "matches.csv")
            m["gw_file"] = gw
            fx = base / f"GW{gw}" / "fixtures.csv"
            if fx.exists():   # fixtures.csv should equal matches.csv; verify instead of assuming
                f = _read_fpl_csv(fx)
                cols = ["match_id", "home_score", "away_score", "finished", "kickoff_time"]
                j = m[cols].merge(f[cols], on="match_id", how="outer", suffixes=("", "_fx"), indicator=True)
                bad = (j["_merge"] != "both") | (j["home_score"].fillna(-1) != j["home_score_fx"].fillna(-1)) \
                    | (j["away_score"].fillna(-1) != j["away_score_fx"].fillna(-1)) | (j["finished"] != j["finished_fx"])
                mism += int(bad.sum())
            parts.append(m)
        df = pd.concat(parts, ignore_index=True)
        n_raw = len(df)
        if "tournament" in df.columns:
            non_pl = df["tournament"].fillna("prem") != "prem"
            log.stats[f"fpl_{season}_non_pl_rows_dropped"] = int(non_pl.sum())
            df = df[~non_pl]
        df = df[df["match_id"].astype(str).str.contains("-prem-")]
        n_dup = int(df["match_id"].duplicated().sum())
        df = df.drop_duplicates("match_id", keep="last")   # later GW file = most recent copy
        df["season"] = start
        df["home"] = [code_to_name[int(c)] if pd.notna(c) else None for c in df["home_team"]]
        df["away"] = [code_to_name[int(c)] if pd.notna(c) else None for c in df["away_team"]]
        if df[["home", "away"]].isna().any().any():
            raise ValueError(f"FPL {season}: team code(s) not found in that season's teams.csv `code` column")
        df["kickoff_utc"] = pd.to_datetime(df["kickoff_time"], utc=True, format="ISO8601")   # naive timestamps are UTC (verified)
        df["finished"] = df["finished"].astype(bool)
        df["gameweek"] = pd.to_numeric(df["gameweek"], errors="coerce")
        log.stats[f"fpl_{season}"] = {"rows_read": n_raw, "duplicates_dropped": n_dup, "rows_kept": len(df),
                                      "matches_vs_fixtures_mismatches": mism}
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def _result(h, a):
    return np.where(h > a, "H", np.where(h < a, "A", "D"))


def build_matches(log: LoadLog) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dh = load_datahub(log)
    fd, odds_raw = load_footballdata(log)
    fpl = load_fpl(log)

    dh["result_source"] = "datahub"
    dh["finished"] = True
    dh["result_verified"] = True

    # ---- seasons DataHub does not cover (2026/27): results from FPL, extras from football-data ----
    last_dh = C.LAST_DATAHUB_SEASON_START
    extra = fpl[fpl["season"] > last_dh].copy()
    rows = pd.DataFrame({"season": extra["season"], "home": extra["home"], "away": extra["away"],
                         "date": extra["kickoff_utc"].dt.tz_localize(None).dt.normalize(),
                         "finished": extra["finished"], "result_source": "fpl"})
    for src, dst in FPL_TO_CORE.items():
        rows[dst] = pd.to_numeric(extra[src], errors="coerce").where(extra["finished"]).values
    fin = rows["finished"]
    rows["result"] = np.where(fin, _result(rows["home_goals"], rows["away_goals"]), None)
    # football-data uses the same provider as DataHub, so its shots/cards definitions match the long
    # history; prefer it for the basic stats when it has the match, and keep FPL values otherwise.
    fd_new = fd[fd["season"] > last_dh].set_index(KEY)
    n_fd_used = 0
    rows["result_verified"] = False
    for i, r in rows[fin].iterrows():
        k = (r["season"], r["home"], r["away"])
        if k in fd_new.index:
            f = fd_new.loc[k]
            if f["home_goals"] == r["home_goals"] and f["away_goals"] == r["away_goals"]:
                for c in NUMERIC_CORE:
                    if pd.notna(f[c]):
                        rows.at[i, c] = f[c]
                rows.at[i, "referee"] = f["referee"]
                rows.at[i, "result_verified"] = True
                n_fd_used += 1
    log.stats["season_2026_27_rows_with_footballdata_basic_stats"] = n_fd_used
    log.stats["season_2026_27_footballdata_finished_rows"] = int(len(fd_new))
    rows["stats_source"] = np.where(fin, "footballdata/fpl", None)

    matches = pd.concat([dh, rows], ignore_index=True)
    matches["stats_source"] = matches["stats_source"].fillna("datahub")
    matches["result_verified"] = matches["result_verified"].astype(bool) & matches["finished"]

    # impossible rows: fewer shots than shots on target (source error). Blank that side's shot stats.
    for side in ("home", "away"):
        bad = matches["finished"] & (matches[f"{side}_shots"] < matches[f"{side}_sot"])
        log.stats.setdefault("impossible_shots_rows_blanked", [])
        for _, r in matches[bad].iterrows():
            log.stats["impossible_shots_rows_blanked"].append(f"{r['season']} {r['home']}-{r['away']} ({side})")
        matches.loc[bad, [f"{side}_shots", f"{side}_sot"]] = np.nan

    # kickoff time + gameweek from FPL where available
    k = fpl[KEY + ["kickoff_utc", "gameweek", "match_id"]].rename(columns={"match_id": "fpl_match_id"})
    matches = matches.merge(k, on=KEY, how="left")
    matches["match_id"] = matches["season"].astype(str) + "|" + matches["home"] + "|" + matches["away"]
    matches = matches.sort_values(["date", "home"]).reset_index(drop=True)

    fpl_cols = [c for c in fpl.columns if c.startswith(("home_", "away_")) and c not in ("home_team", "away_team")]
    fpl_stats = fpl[KEY + ["match_id", "kickoff_utc", "gameweek", "finished"] + fpl_cols].rename(
        columns={"match_id": "fpl_match_id"})
    # FPL scores are sometimes stale (captured mid-match). Compare with the authoritative score and
    # blank the detail stats of any disagreeing match: they may be partial-match numbers too.
    auth = matches[KEY + ["home_goals", "away_goals"]]
    chk = fpl_stats[KEY + ["home_score", "away_score", "finished"]].merge(auth, on=KEY, how="left")
    disagree = (chk["finished"] & chk["home_goals"].notna() &
                ((chk["home_score"] != chk["home_goals"]) | (chk["away_score"] != chk["away_goals"]))).values
    fpl_stats["score_consistent"] = ~disagree
    log.stats["fpl_stats_blanked_score_disagrees"] = [
        f"{r.season} {r.home}-{r.away}: FPL {int(r.home_score)}-{int(r.away_score)} vs {int(r.home_goals)}-{int(r.away_goals)}"
        for r in chk[disagree].itertuples()]
    fpl_stats.loc[disagree, fpl_cols] = np.nan
    # blank out stats of unplayed fixtures so nobody can mistake placeholder zeros for data
    fpl_stats.loc[~fpl_stats["finished"], fpl_cols] = np.nan

    # ---- odds (benchmark only) ----
    odds = build_odds(odds_raw)
    return matches, fpl_stats, odds, fd


ODDS_PREFS = [  # (H, D, A columns, label): closing odds first, then opening; Pinnacle, market average, Bet365
    ("PSCH", "PSCD", "PSCA", "Pinnacle closing"), ("AvgCH", "AvgCD", "AvgCA", "Market avg closing"),
    ("B365CH", "B365CD", "B365CA", "Bet365 closing"), ("PSH", "PSD", "PSA", "Pinnacle"),
    ("AvgH", "AvgD", "AvgA", "Market avg"), ("BbAvH", "BbAvD", "BbAvA", "Market avg (Betbrain)"),
    ("B365H", "B365D", "B365A", "Bet365"),
]


def build_odds(raw: pd.DataFrame) -> pd.DataFrame:
    out = raw[KEY].copy()
    out["odds_h"] = np.nan; out["odds_d"] = np.nan; out["odds_a"] = np.nan; out["odds_source"] = None
    for h, d, a, label in ODDS_PREFS:
        if h not in raw:
            continue
        ok = out["odds_h"].isna() & (raw[h] > 1) & (raw[d] > 1) & (raw[a] > 1)
        out.loc[ok, ["odds_h", "odds_d", "odds_a"]] = raw.loc[ok, [h, d, a]].values
        out.loc[ok, "odds_source"] = label
    inv = 1 / out[["odds_h", "odds_d", "odds_a"]]
    inv = inv.where(out["odds_h"].notna())
    out["overround"] = inv.sum(axis=1, min_count=3) - 1
    # proportional margin removal (simple; Shin/power methods can be compared later)
    for c, n in zip(["prob_h", "prob_d", "prob_a"], inv.columns):
        out[c] = inv[n] / inv.sum(axis=1, min_count=3)
    return out


def build_all(write: bool = True):
    log = LoadLog()
    matches, fpl_stats, odds, fd = build_matches(log)
    if write:
        C.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
        matches.to_csv(C.DATA_PROCESSED / "matches.csv", index=False)
        fpl_stats.to_csv(C.DATA_PROCESSED / "fpl_match_stats.csv", index=False)
        odds.to_csv(C.DATA_PROCESSED / "odds.csv", index=False)
        (C.DATA_PROCESSED / "load_log.json").write_text(json.dumps({"notes": log.notes, "stats": log.stats}, indent=2, default=str))
    return matches, fpl_stats, odds, fd, log
