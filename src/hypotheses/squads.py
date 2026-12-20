"""Squads and squad values for hypothesis 5 (Transfermarkt CC0 download). A player belongs to club T on date d when T is the club of the player's
LATEST event strictly before d, where events are (a) appearances in any lineup in the dataset and (b) transfer arrivals dated before d (a transfer
to another club, or to 'Without club'/'Retired', therefore removes the player). The player's current club field is never used. A lineup event older
than 730 days no longer counts. Value = latest valuation dated strictly before d, at most 730 days old. 2026/27 is never loaded."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config as C
from . import tm

MAXAGE = pd.Timedelta(days=730)
TOPN = 20


def events() -> pd.DataFrame:
    lu = tm.read("game_lineups", usecols=["game_id", "club_id", "player_id", "type", "date"]); lu["date"] = pd.to_datetime(lu.date)
    lu = lu[lu.date < pd.Timestamp(f"{tm.LAST_SEASON + 1}-07-31")]
    a = lu[["player_id", "date", "club_id"]].assign(kind="lineup")
    tr = tm.read("transfers", usecols=["player_id", "transfer_date", "to_club_id"]).rename(columns={"transfer_date": "date", "to_club_id": "club_id"})
    tr["date"] = pd.to_datetime(tr.date, errors="coerce"); tr = tr.dropna(subset=["date"]); tr = tr[tr.date < pd.Timestamp(f"{tm.LAST_SEASON + 1}-07-31")].assign(kind="transfer")
    ev = pd.concat([a, tr[["player_id", "date", "club_id", "kind"]]]).sort_values("date").reset_index(drop=True)
    return ev, lu


def squads(pl: pd.DataFrame, ev: pd.DataFrame, lu: pd.DataFrame) -> pd.DataFrame:
    """One row per (game_id, side): squad size, number valued, summed value of the top-N, lineup recall (share of the real matchday players already in the squad)."""
    sides = pd.concat([pl[["game_id", "season", "date", "home_club_id", "round"]].rename(columns={"home_club_id": "club_id"}).assign(side="home"),
                       pl[["game_id", "season", "date", "away_club_id", "round"]].rename(columns={"away_club_id": "club_id"}).assign(side="away")])
    # candidate players: anyone with an event at the club before the date
    byclub = {c: x for c, x in ev.groupby("club_id")}
    val = tm.read("player_valuations", usecols=["player_id", "date", "market_value_in_eur"]); val["date"] = pd.to_datetime(val.date); val = val.sort_values("date")
    out = []
    evs = ev.sort_values("date")
    for club, s in sides.groupby("club_id"):
        ce = byclub[club]
        for season, ss in s.groupby("season"):
            first, last = ss.date.min(), ss.date.max()
            cand = ce[ce.date < last].player_id.unique()
            X = ss[["game_id", "date", "side"]].merge(pd.DataFrame({"player_id": cand}), how="cross").sort_values("date")
            e = evs[evs.player_id.isin(cand)][["player_id", "date", "club_id", "kind"]].rename(columns={"date": "edate", "club_id": "eclub"})
            X = pd.merge_asof(X, e.sort_values("edate"), left_on="date", right_on="edate", by="player_id", direction="backward", allow_exact_matches=False)
            X = X[(X.eclub == club) & ~((X.kind == "lineup") & (X.date - X.edate > MAXAGE))]
            X = pd.merge_asof(X.sort_values("date"), val.rename(columns={"date": "vdate"}), left_on="date", right_on="vdate", by="player_id", direction="backward", allow_exact_matches=False, tolerance=MAXAGE)
            X["club_id"] = club; X["season"] = season
            out.append(X[["game_id", "side", "club_id", "season", "player_id", "market_value_in_eur"]])
    Q = pd.concat(out)
    top = Q.sort_values("market_value_in_eur", ascending=False).groupby(["game_id", "side"]).head(TOPN)
    agg = Q.groupby(["game_id", "side"]).agg(squad=("player_id", "size"), valued=("market_value_in_eur", lambda x: x.notna().sum())).reset_index()
    tv = top.groupby(["game_id", "side"]).agg(top_value=("market_value_in_eur", "sum"), top_n=("market_value_in_eur", lambda x: x.notna().sum())).reset_index()
    # lineup recall: real matchday players (starters + substitutes) that were already in the pre-match squad, and valued
    md = lu[lu.game_id.isin(pl.game_id)][["game_id", "club_id", "player_id"]]
    md = md.merge(pl[["game_id", "home_club_id"]], on="game_id"); md["side"] = np.where(md.club_id == md.home_club_id, "home", "away")
    chk = md.merge(Q[["game_id", "side", "player_id", "market_value_in_eur"]], on=["game_id", "side", "player_id"], how="left", indicator=True)
    rec = chk.groupby(["game_id", "side"]).agg(md_n=("player_id", "size"), md_in_squad=("_merge", lambda x: (x == "both").sum()), md_valued=("market_value_in_eur", lambda x: x.notna().sum())).reset_index()
    R = sides.merge(agg, on=["game_id", "side"], how="left").merge(tv, on=["game_id", "side"], how="left").merge(rec, on=["game_id", "side"], how="left")
    return R.fillna({"squad": 0, "valued": 0, "top_value": 0, "top_n": 0})
