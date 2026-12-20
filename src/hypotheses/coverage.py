"""Coverage report for the Transfermarkt datasets (CC0, published download). Run: python -m src.hypotheses.coverage
Writes reports/data_coverage_transfermarkt.md. Read-only analysis: nothing here is used by a model."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config as C

D = C.ROOT / "data" / "raw" / "transfermarkt"


def rd(name, **kw):
    return pd.read_csv(D / f"{name}.csv.gz", low_memory=False, **kw)


def main() -> None:
    comp = rd("competitions"); g = rd("games"); g["date"] = pd.to_datetime(g.date)
    L = ["# Transfermarkt datasets: coverage report", "", "Source: github.com/dcaribou/transfermarkt-datasets, published download (CC0). `games` ends " + str(g.date.max().date()) + "; the dataset README says updates are paused and 2026/27 squads are not covered.", ""]
    pl = g[g.competition_id == "GB1"]
    L += ["## 1. Premier League games (`games`, competition GB1)", "", "Seasons present (season = starting year): " + ", ".join(f"{s}: {n}" for s, n in pl.groupby("season").size().items()),
          "", f"**Missing: every season before 2012/13 (2000/01 to 2011/12 = 12 seasons) and 2026/27.** Our own results cover 2000/01-2026/27, so any hypothesis that needs this table can only use **2012/13-2025/26 (14 seasons, 5,320 matches)**.", "",
          "Fields per season (share of matches with a value):", "", "| season | matches | referee | home manager | away manager | attendance | attendance = 0 |", "|---|---|---|---|---|---|---|"]
    for s, x in pl.groupby("season"):
        L.append(f"| {s} | {len(x)} | {x.referee.notna().mean():.0%} | {x.home_club_manager_name.notna().mean():.0%} | {x.away_club_manager_name.notna().mean():.0%} | {x.attendance.notna().mean():.0%} | {(x.attendance == 0).sum()} |")
    # ---- other competitions: games involving a club that played in GB1 that season
    pl_clubs = {s: set(x.home_club_id) | set(x.away_club_id) for s, x in pl.groupby("season")}
    oth = g[g.competition_id != "GB1"].copy()
    oth["pl_involved"] = [(h in pl_clubs.get(s, set())) or (a in pl_clubs.get(s, set())) for h, a, s in zip(oth.home_club_id, oth.away_club_id, oth.season)]
    o = oth[oth.pl_involved]
    name = dict(zip(comp.competition_id, comp.name))
    L += ["", "## 2. Games of Premier League clubs in other competitions (for rest days, hypothesis 9, and cup elimination, hypothesis 12)", "",
          "Counts of games per season where at least one side was a Premier League club of that season. Competition ids in the file: " + ", ".join(f"`{c}` ({name.get(c, '?')})" for c in sorted(o.competition_id.unique())) + ".", "",
          "| season | " + " | ".join(sorted(o.competition_id.unique())) + " |", "|---|" + "---|" * o.competition_id.nunique()]
    cids = sorted(o.competition_id.unique())
    for s in sorted(o.season.unique()):
        x = o[o.season == s]
        L.append(f"| {s} | " + " | ".join(str(int((x.competition_id == c).sum())) for c in cids) + " |")
    L += ["", "No EFL Cup id is expected in this list; `CGB` should be checked (see below)."]
    cgb = g[g.competition_id == "CGB"]
    L += ["", f"`CGB` rows in the whole file: {len(cgb)}; seasons {sorted(cgb.season.unique())[:6]}...; sample rounds: {cgb['round'].dropna().unique()[:5].tolist()}; sample clubs: {pd.concat([cgb.home_club_name, cgb.away_club_name]).dropna().unique()[:6].tolist()}"]
    # ---- squad valuation coverage
    L += ["", "## 3. Squad values (hypothesis 5): can each Premier League side in each match get dated player values?", "",
          "Method: for each PL match and side, the squad = players with an appearance for that club (`appearances.player_club_id`, never `current_club_id`) in the 60 days before the match, in any competition. "
          "A player's value = latest valuation dated strictly before the match, at most 730 days old. Reported: squads of at least 11 players; mean share of the squad with a value; share of sides where at least 80% of the squad has a value.", ""]
    ap = rd("appearances", usecols=["player_id", "player_club_id", "date"]); ap["date"] = pd.to_datetime(ap.date)
    allclubs = set().union(*pl_clubs.values())
    ap = ap[ap.player_club_id.isin(allclubs) & (ap.date >= "2011-06-01")]
    sides = pd.concat([pl[["game_id", "season", "date", "home_club_id"]].rename(columns={"home_club_id": "club"}), pl[["game_id", "season", "date", "away_club_id"]].rename(columns={"away_club_id": "club"})])
    j = sides.merge(ap.rename(columns={"player_club_id": "club", "date": "adate"}), on="club")
    j = j[(j.adate < j.date) & (j.adate >= j.date - pd.Timedelta(days=60))].drop_duplicates(["game_id", "club", "player_id"])
    val = rd("player_valuations", usecols=["player_id", "date", "market_value_in_eur"]); val["date"] = pd.to_datetime(val.date); val = val.sort_values("date")
    pairs = j[["player_id", "date"]].drop_duplicates().sort_values("date")
    pairs = pd.merge_asof(pairs, val.rename(columns={"date": "vdate"}), left_on="date", right_on="vdate", by="player_id", direction="backward", allow_exact_matches=False, tolerance=pd.Timedelta(days=730))
    j = j.merge(pairs[["player_id", "date", "market_value_in_eur"]], on=["player_id", "date"], how="left")
    side = j.groupby(["game_id", "club", "season"]).agg(squad=("player_id", "size"), valued=("market_value_in_eur", lambda s: s.notna().sum())).reset_index()
    side = side[side.squad >= 11]; side["share"] = side.valued / side.squad
    L += ["| season | sides with squad >= 11 (of " + str(2 * 380) + ") | mean squad size | mean share valued | sides with >= 80% valued |", "|---|---|---|---|---|"]
    for s, x in side.groupby("season"):
        L.append(f"| {s} | {len(x)} | {x.squad.mean():.1f} | {x.share.mean():.0%} | {(x.share >= 0.8).mean():.0%} |")
    L += ["", "Valuation table: " + f"{len(val):,} rows, {val.date.min().date()} to {val.date.max().date()}. Squads for 2026/27 are not covered, so squad value cannot enter the live model without a current source.", ""]
    (C.ROOT / "reports" / "data_coverage_transfermarkt.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
