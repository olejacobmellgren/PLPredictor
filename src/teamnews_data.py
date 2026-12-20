"""Player-level data for the team-news stage: players, player-match stats, starting XIs, availability snapshots.

IDs: `player_id` is only valid inside one season; `player_code` follows a player across seasons. Everything here is
re-keyed to player_code immediately after loading."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from .teams import to_canonical

POS = {"Goalkeeper": "GK", "Defender": "DEF", "Midfielder": "MID", "Forward": "FWD"}
PMS_COLS = ["player_id", "match_id", "minutes_played", "xg", "xa", "tackles_won", "interceptions", "clearances", "blocks",
            "goals_prevented", "saves", "start_min"]


def _team_codes(season: str) -> dict[int, str]:
    t = pd.read_csv(C.DATA_RAW / "fpl" / season / "teams.csv")
    return dict(zip(t["code"].astype(int), to_canonical(t["name"], f"fpl teams {season}")))


def load_players() -> pd.DataFrame:
    out = []
    for s in C.FPL_SEASONS:
        p = pd.read_csv(C.DATA_RAW / "fpl" / s / "players.csv")
        codes = _team_codes(s)
        p["season"] = int(s[:4])
        p["team"] = p["team_code"].map(lambda c: codes.get(int(c)) if pd.notna(c) else None)
        p["pos"] = p["position"].map(POS).fillna("UNK")
        out.append(p[["season", "player_id", "player_code", "team", "pos", "web_name", "first_name", "second_name"]])
    return pd.concat(out, ignore_index=True)


def load_player_match_stats(feats: pd.DataFrame, players: pd.DataFrame, log: dict) -> pd.DataFrame:
    """One row per (match, player): minutes, att/def values, started flag, resolved team. Rows whose team cannot be
    resolved to one of the match's two clubs are dropped and counted in `log`."""
    mt = feats[["match_id", "season", "date", "kickoff_utc", "home", "away"]].copy()
    fm = pd.read_csv(C.DATA_PROCESSED / "fpl_match_stats.csv", usecols=["season", "home", "away", "fpl_match_id"])
    mt = mt.merge(fm, on=["season", "home", "away"], how="inner").rename(columns={"match_id": "mid"})
    out = []
    for s in C.FPL_SEASONS:
        season = int(s[:4])
        frames = []
        for gw in range(1, C.N_GAMEWEEKS + 1):
            f = C.DATA_RAW / "fpl" / s / f"GW{gw}" / "playermatchstats.csv"
            if f.exists():
                d = pd.read_csv(f)
                d = d[[c for c in PMS_COLS if c in d.columns]].copy()
                frames.append(d)
        d = pd.concat(frames, ignore_index=True)
        d = d.drop_duplicates(["player_id", "match_id"], keep="last")
        d["season"] = season
        d = d.merge(players[players.season == season][["player_id", "player_code", "team", "pos"]], on="player_id", how="left")
        d = d.merge(mt[mt.season == season], left_on=["match_id", "season"], right_on=["fpl_match_id", "season"], how="inner")
        # a "match_id" collision cannot happen: fpl_match_id includes the season prefix
        if s == "2025-2026":
            lu = load_lineups(s)
            d = d.merge(lu[["match_id", "player_id", "lu_team"]], on=["match_id", "player_id"], how="left")
            d["team"] = d["lu_team"].fillna(d["team"])
        ok = (d["team"] == d["home"]) | (d["team"] == d["away"])
        log[f"pms_{s}_rows"] = int(len(d)); log[f"pms_{s}_team_unresolved"] = int((~ok).sum())
        # recover mid-season transferees: an unresolved STARTER joins the side of that match that has only 10 resolved starters
        d["_st"] = (d["start_min"] == 0) & (d["minutes_played"] > 0)
        rec = 0
        for mid, g in d[~ok & d["_st"]].groupby("match_id"):
            r = d[ok & d["_st"] & (d.match_id == mid)]
            cnt = {"home": int((r.team == r.home).sum()), "away": int((r.team == r.away).sum())}
            short = [k for k, v in cnt.items() if v == 10]
            if len(g) == 1 and len(short) == 1:
                i = g.index[0]
                d.loc[i, "team"] = d.loc[i, "home"] if short[0] == "home" else d.loc[i, "away"]; rec += 1
        log[f"pms_{s}_unresolved_starters_recovered"] = rec
        ok = (d["team"] == d["home"]) | (d["team"] == d["away"])
        log[f"pms_{s}_no_player_code"] = int(d["player_code"].isna().sum())
        d = d[ok & d["player_code"].notna()].copy()
        d["player_code"] = d["player_code"].astype(int)
        for c in ["xg", "xa", "tackles_won", "interceptions", "clearances", "blocks", "goals_prevented", "minutes_played", "start_min"]:
            if c not in d:
                d[c] = np.nan
        d["att"] = d["xg"].fillna(0) + d["xa"].fillna(0)
        d["defn"] = d[["tackles_won", "interceptions", "clearances", "blocks"]].fillna(0).sum(axis=1)
        d["started"] = (d["start_min"] == 0) & (d["minutes_played"] > 0)
        d["side"] = np.where(d["team"] == d["home"], "home", "away")
        out.append(d[["mid", "season", "date", "kickoff_utc", "home", "away", "player_code", "team", "side", "pos", "minutes_played",
                      "att", "defn", "goals_prevented", "started"]].rename(columns={"mid": "match_id"}))
    return pd.concat(out, ignore_index=True)


def load_lineups(season: str) -> pd.DataFrame:
    codes = _team_codes(season)
    frames = [pd.read_csv(C.DATA_RAW / "fpl" / season / f"GW{g}" / "lineups.csv") for g in range(1, C.N_GAMEWEEKS + 1)
              if (C.DATA_RAW / "fpl" / season / f"GW{g}" / "lineups.csv").exists()]
    lu = pd.concat(frames, ignore_index=True).drop_duplicates(["match_id", "player_id"], keep="last")
    lu["lu_team"] = lu["team_code"].map(lambda c: codes.get(int(c)) if pd.notna(c) else None)
    return lu


def starting_xis(pms: pd.DataFrame, players: pd.DataFrame, log: dict) -> pd.DataFrame:
    """(match_id, side) -> list of 11 player_codes. 2025/26 from lineups.csv; other seasons from start_min==0 & minutes>0
    (that method is NOT used for 2025/26, where it is unreliable). Matches without exactly 11 are reported."""
    rows = []
    # derived seasons
    d = pms[pms.season != 2025]
    for (mid, side), g in d[d.started].groupby(["match_id", "side"]):
        rows.append((mid, side, sorted(g.player_code), "playermatchstats"))
    # 2025/26 lineups
    lu = load_lineups("2025-2026")
    pl = players[players.season == 2025].set_index("player_id")["player_code"]
    lu["player_code"] = lu["player_id"].map(pl)
    fm = pd.read_csv(C.DATA_PROCESSED / "fpl_match_stats.csv", usecols=["season", "home", "away", "fpl_match_id"])
    slug_to_id = dict(zip(fm.fpl_match_id, fm.season.astype(str) + "|" + fm.home + "|" + fm.away))
    lu["match_id"] = lu["match_id"].map(slug_to_id)
    log["lineups_unmapped_match_ids"] = int(lu["match_id"].isna().sum())
    st = lu[lu["is_starting"].astype(str).str.lower().isin(["true", "1", "1.0"]) & lu["match_id"].notna()]
    for (mid, side), g in st.groupby(["match_id", "team_side"]):
        rows.append((mid, side if side in ("home", "away") else str(side).lower(), sorted(g.player_code.dropna().astype(int)), "lineups.csv"))
    xi = pd.DataFrame(rows, columns=["match_id", "side", "xi", "source"])
    xi["n"] = xi["xi"].map(len)
    all_ids = pd.concat([pms[["match_id", "season"]].drop_duplicates().assign(side="home"),
                         pms[["match_id", "season"]].drop_duplicates().assign(side="away")])
    chk = all_ids.merge(xi[["match_id", "side", "n"]], on=["match_id", "side"], how="left")
    chk["n"] = chk["n"].fillna(0).astype(int)
    log["xi_check"] = {C.season_label(int(s)): {"team_sides": int(len(g)), "not_11": int((g.n != 11).sum())} for s, g in chk.groupby("season")}
    log["xi_failures"] = chk[chk.n != 11].merge(pms[["match_id", "home", "away", "date"]].drop_duplicates("match_id"), on="match_id")[
        ["match_id", "side", "n"]].values.tolist()
    return xi[xi.n == 11].reset_index(drop=True)


def load_snapshots() -> pd.DataFrame:
    """Weekly availability snapshots. Row gw=N was recorded AFTER round N. 2025/26 gw=1 is a copy of gw=15 -> discarded.
    Status u/n (left the club / unavailable) is NOT an injury and is mapped to weight 0."""
    out = []
    for s in C.FPL_SEASONS:
        d = pd.read_csv(C.DATA_RAW / "fpl" / s / "playerstats.csv", usecols=lambda c: c in ("id", "gw", "status", "chance_of_playing_next_round", "news"))
        if "news" not in d:
            d["news"] = np.nan
        d["season"] = int(s[:4])
        if s == "2025-2026":
            d = d[d.gw != 1]
        out.append(d.rename(columns={"id": "player_id"}))
    d = pd.concat(out, ignore_index=True)
    ch = d["chance_of_playing_next_round"] / 100.0
    w = np.zeros(len(d))
    st = d["status"].values
    w = np.where((st == "i") | (st == "s"), np.where(ch.notna(), 1 - ch.fillna(0), 1.0), w)
    w = np.where(st == "d", np.where(ch.notna(), 1 - ch.fillna(0), 0.5), w)
    d["unavail"] = np.clip(w, 0, 1)
    return d[["season", "player_id", "gw", "status", "unavail", "news"]]
