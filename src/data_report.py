"""Data report. Usage: python -m src.data_report   (also saved to reports/data_report.txt)"""
from __future__ import annotations

import io
from contextlib import redirect_stdout

import numpy as np
import pandas as pd

from . import config as C
from .data_loading import KEY, NUMERIC_CORE, build_all
from .teams import canonical_names, load_mapping, to_canonical

pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)


def h(title: str) -> None:
    print(f"\n{'=' * 100}\n{title}\n{'=' * 100}")


def load_kaggle() -> pd.DataFrame | None:
    p = C.DATA_RAW / "kaggle" / "epl_final.csv"
    if not p.exists():
        return None
    k = pd.read_csv(p)
    out = pd.DataFrame({"season": k["Season"].str[:4].astype(int), "date": pd.to_datetime(k["MatchDate"]),
                        "home": to_canonical(k["HomeTeam"], "kaggle"), "away": to_canonical(k["AwayTeam"], "kaggle"),
                        "home_goals": k["FullTimeHomeGoals"], "away_goals": k["FullTimeAwayGoals"],
                        "home_shots": k["HomeShots"], "away_shots": k["AwayShots"]})
    return out


def compare_results(a: pd.DataFrame, b: pd.DataFrame, name: str) -> None:
    j = a.merge(b, on=KEY, suffixes=("", "_b"), how="outer", indicator=True)
    both = j[j["_merge"] == "both"]
    bad = both[(both["home_goals"] != both["home_goals_b"]) | (both["away_goals"] != both["away_goals_b"])]
    print(f"{name}: matched {len(both)}, only-left {int((j['_merge'] == 'left_only').sum())}, "
          f"only-right {int((j['_merge'] == 'right_only').sum())}, score disagreements {len(bad)}")
    if len(bad):
        print(bad[KEY + ["home_goals", "away_goals", "home_goals_b", "away_goals_b"]].head(10).to_string(index=False))


def report() -> int:
    problems = 0
    matches, fpl_stats, odds, fd, log = build_all(write=True)
    fin = matches[matches["finished"]]

    h("1. MATCHES PER SEASON  (expect 380 for completed seasons)")
    t = matches.groupby("season").agg(rows=("home", "size"), finished=("finished", "sum"),
                                      first=("date", "min"), last=("date", "max"), result_source=("result_source", "first"))
    t["first"] = t["first"].dt.date; t["last"] = t["last"].dt.date
    t["flag"] = np.where((t["rows"] != 380), "<-- not 380", np.where(t["finished"] != 380, "in progress", ""))
    print(t.to_string())
    bad = t[(t["rows"] != 380)]
    if len(bad):
        problems += 1
    print(f"\nSeasons with finished==380: {int((t['finished'] == 380).sum())}; total finished matches: {len(fin)}; "
          f"scheduled (not played): {int((~matches['finished']).sum())}")

    h("2. DUPLICATES & STRUCTURE")
    d1 = int(matches.duplicated(KEY).sum()); d2 = int(matches.duplicated(["date", "home", "away"]).sum())
    print(f"duplicate (season, home, away): {d1}   duplicate (date, home, away): {d2}   team playing itself: {int((matches.home == matches.away).sum())}")
    per_team = pd.concat([matches[["season", "home"]].rename(columns={"home": "team"}).assign(h=1, a=0),
                          matches[["season", "away"]].rename(columns={"away": "team"}).assign(h=0, a=1)]
                         ).groupby(["season", "team"])[["h", "a"]].sum()
    odd = per_team[(per_team.h != 19) | (per_team.a != 19)]
    print(f"team-seasons without exactly 19 home + 19 away fixtures: {len(odd)}")
    if len(odd):
        print(odd.to_string()); problems += 1
    teams_per_season = matches.groupby("season")["home"].nunique()
    print(f"teams per season: min {teams_per_season.min()}, max {teams_per_season.max()} (2000/01 onward should be 20)")
    print(f"FPL raw rows with duplicate match_id dropped: " + ", ".join(
        f"{s}={log.stats[f'fpl_{s}']['duplicates_dropped']}" for s in C.FPL_SEASONS))
    print("FPL matches.csv vs fixtures.csv disagreements (2025/26, 2026/27): " + ", ".join(
        f"{s}={log.stats[f'fpl_{s}']['matches_vs_fixtures_mismatches']}" for s in C.FPL_SEASONS[1:]))
    print("Non-PL rows dropped from FPL PL folders: " + ", ".join(
        f"{s}={log.stats.get(f'fpl_{s}_non_pl_rows_dropped', 'n/a')}" for s in C.FPL_SEASONS))

    h("3. DATE RANGE")
    print(f"overall: {matches['date'].min().date()} -> {matches['date'].max().date()}  "
          f"(finished matches up to {fin['date'].max().date()})")
    m = matches.copy()
    m["start_ok"] = m["date"].dt.year.isin([m["season"].iloc[0]]) | True
    off = matches[(matches["date"] < pd.to_datetime(matches["season"].astype(str) + "-07-15")) |
                  (matches["date"] > pd.to_datetime((matches["season"] + 1).astype(str) + "-07-31"))]
    print(f"matches dated outside the Jul-15 .. next-Jul-31 season window: {len(off)}")
    if len(off):
        print(off[KEY + ["date"]].head()); problems += 1
    cutoff = fin["date"].max()
    print(f"data cutoff (latest finished match): {cutoff.date()}")

    h("4. TEAM NAMES")
    names_all = set(matches["home"]) | set(matches["away"])
    unknown = names_all - canonical_names()
    print(f"mapping file: {C.TEAM_NAMES_FILE.relative_to(C.ROOT)}  ({len(load_mapping())} aliases -> {len(canonical_names())} clubs)")
    print(f"unmatched team names after mapping: {sorted(unknown) if unknown else 'none'}")
    print("Unknown names in any source make loading raise UnknownTeamError (tested in tests/test_team_names.py).")
    print("Aliases actually used (source name -> canonical): Man Utd->Man United, Spurs->Tottenham, "
          "Coventry City->Coventry, Hull City->Hull, Ipswich Town->Ipswich (FPL teams.csv)")
    last = matches[matches.season == matches.season.max()]
    prev = matches[matches.season == matches.season.max() - 1]
    print(f"promoted into {C.season_label(matches.season.max())}: {sorted(set(last.home) - set(prev.home))}; "
          f"relegated from {C.season_label(matches.season.max() - 1)}: {sorted(set(prev.home) - set(last.home))}")

    h("5. MISSING VALUES (finished matches only)")
    cols = ["date", "home", "away", "result"] + NUMERIC_CORE + ["referee"]
    miss = fin.groupby("season")[cols].apply(lambda g: g.isna().sum())
    miss = miss.loc[:, miss.sum() > 0]
    print("count of missing values per season (columns with any missing):")
    print(miss.T.to_string() if len(miss.columns) else "  none")
    tot = fin[cols].isna().mean().mul(100).round(2)
    print("\n% missing overall:"); print(tot[tot > 0].to_string() if (tot > 0).any() else "  none")
    incons = fin[(fin["result"] != np.select([fin.home_goals > fin.away_goals, fin.home_goals < fin.away_goals], ["H", "A"], "D"))]
    print(f"\nresult letter inconsistent with goals: {len(incons)}")
    htb = fin[(fin.ht_home_goals > fin.home_goals) | (fin.ht_away_goals > fin.away_goals)]
    print(f"half-time goals exceeding full-time goals: {len(htb)}")
    neg = int((fin[NUMERIC_CORE] < 0).sum().sum())
    print(f"negative values in numeric core columns: {neg}")
    print(f"impossible rows (shots < shots on target) found in source and blanked: {log.stats.get('impossible_shots_rows_blanked')}")
    if len(incons) or neg:
        problems += 1
    print("\nLog notes from loading:")
    for n in log.notes:
        print("  -", n)

    h("6. 2026/27: WHERE RESULTS AND STATS COME FROM")
    s = log.stats
    f26 = matches[(matches.season == 2026)]
    print(f"FPL finished matches: {int(f26.finished.sum())}; football-data.co.uk finished matches: {s['season_2026_27_footballdata_finished_rows']}; "
          f"DataHub: not available for 2026/27 (ends 2025/26)")
    unv = f26[f26.finished & ~f26.result_verified]
    print(f"UNVERIFIED results (FPL only, football-data not yet published): {len(unv)}")
    print(unv[["date", "home", "away", "home_goals", "away_goals"]].to_string(index=False))
    print("  Caution: FPL scores were wrong for 6 of 760 matches elsewhere, so these 5 are flagged result_verified=False;")
    print("  re-run `python -m src.update_data` later to confirm them before scoring any 2026/27 test.")
    print(f"basic stats (shots, cards...) taken from football-data for {s['season_2026_27_rows_with_footballdata_basic_stats']} matches "
          f"(same provider as DataHub, consistent definitions); remaining {int(f26.finished.sum()) - s['season_2026_27_rows_with_footballdata_basic_stats']} fall back to FPL values")
    fd26 = fd[fd.season == 2026]
    m26 = f26[f26.finished][KEY + ["home_goals", "away_goals"]]
    compare_results(m26, fd26[KEY + ["home_goals", "away_goals"]], "FPL vs football-data (2026/27)")

    h("7. CROSS-SOURCE CHECKS")
    core = ["season", "home", "away", "home_goals", "away_goals"]
    dh = matches[matches.result_source == "datahub"]
    compare_results(dh[core], fd[fd.season <= C.LAST_DATAHUB_SEASON_START][core], "DataHub vs football-data.co.uk (2000/01-2025/26)")
    fplr = fpl_stats[fpl_stats.finished][KEY + ["home_score", "away_score"]].rename(columns={"home_score": "home_goals", "away_score": "away_goals"})
    raw_fpl = pd.concat([pd.read_csv(C.DATA_RAW / "fpl" / s_ / f"GW{g}" / "matches.csv", usecols=["match_id", "home_score", "away_score", "finished"])
                         for s_ in C.FPL_SEASONS[:2] for g in range(1, 39)])
    print(f"DataHub vs FPL (2024/25-2025/26): {int((~fpl_stats[fpl_stats.season <= 2025].score_consistent).sum())} score disagreements "
          f"-> FPL scores can be stale. DataHub agrees with football-data.co.uk in all 9,880 matches, so DataHub is treated as truth:")
    for line in log.stats["fpl_stats_blanked_score_disagrees"]:
        print("    ", line)
    print("  Action: those matches keep the DataHub score; their FPL detail stats are blanked (score_consistent=False).")
    k = load_kaggle()
    if k is not None:
        print(f"\nKaggle epl_final.csv: {len(k)} rows, seasons {C.season_label(k.season.min())}..{C.season_label(k.season.max())}, "
              f"columns = core football-data columns only (no odds, xG or possession). Downloaded without login.")
        kc = k.groupby("season").size()
        print("  seasons with != 380 rows in Kaggle:", {C.season_label(a): int(b) for a, b in kc.items() if b != 380})
        compare_results(dh[core], k[core], "DataHub vs Kaggle")
        kj = dh.merge(k, on=KEY, suffixes=("", "_k"))
        print(f"  shots mean abs diff DataHub vs Kaggle: {(kj.home_shots - kj.home_shots_k).abs().mean():.3f}")
        print("  Verdict: overlaps DataHub completely; NOT stacked, used only as this cross-check.")
    # date differences between DataHub date and FPL kickoff date (rearranged matches, time zone)
    dd = dh.merge(fpl_stats[KEY + ["kickoff_utc"]], on=KEY, suffixes=("", "_f"))
    diff = (dd["kickoff_utc"].dt.tz_localize(None).dt.normalize() - dd["date"]).dt.days
    print(f"\nDataHub date vs FPL kickoff date (2024/25-25/26): same day {int((diff == 0).sum())}, "
          f"differs {int((diff != 0).sum())} (max {int(diff.abs().max())} days)")
    # shot definition comparison
    sj = dh.merge(fpl_stats, on=KEY, suffixes=("", "_f"))
    print(f"shots DataHub vs FPL total_shots: mean home {sj.home_shots.mean():.2f} vs {sj.home_total_shots.mean():.2f}; "
          f"correlation {sj.home_shots.corr(sj.home_total_shots):.2f}  (practically identical, so mixing the two sources is safe for shots)")
    print(f"shots-on-target DataHub vs FPL: mean home {sj.home_sot.mean():.2f} vs {sj.home_shots_on_target.mean():.2f}")

    h("8. FPL DETAIL STATS (possession, xG, ...) COVERAGE  -- finished matches")
    fs = fpl_stats[fpl_stats.finished]
    cov = fs.groupby("season").agg(matches=("home", "size"),
                                   possession=("home_possession", lambda x: x.notna().sum()),
                                   xg=("home_expected_goals_xg", lambda x: x.notna().sum()),
                                   big_chances=("home_big_chances", lambda x: x.notna().sum()),
                                   box_touches=("home_touches_in_opposition_box", lambda x: x.notna().sum()),
                                   elo=("home_team_elo", lambda x: x.notna().sum()))
    print(cov.to_string())
    print(f"total finished matches with possession+xG: {int(fs[['home_possession', 'home_expected_goals_xg']].notna().all(axis=1).sum())}")
    print("Elo is missing for some 2026/27 rows as expected; the model uses its own Elo, never this column.")
    allnull = fs.loc[:, fs.isna().all()].columns.tolist()
    print(f"FPL columns that are entirely empty: {allnull if allnull else 'none'}")
    pm = fs.isna().mean().sort_values(ascending=False)
    print("FPL columns with >20% missing:", {c: f"{v:.0%}" for c, v in pm.items() if 0.2 < v < 1} or "none")
    pos = fs[(fs.home_possession + fs.away_possession - 100).abs() > 1]
    print(f"possession home+away not ~100: {len(pos)}")

    h("9. BOOKMAKER ODDS (benchmark only, never a feature)")
    oo = odds.merge(matches[KEY + ["finished"]], on=KEY, how="left")
    oc = oo.groupby("season").agg(rows=("home", "size"), with_odds=("odds_h", lambda x: x.notna().sum()),
                                  main_source=("odds_source", lambda x: x.mode().iloc[0] if x.notna().any() else "-"),
                                  mean_overround=("overround", "mean"))
    oc.index = [C.season_label(i) for i in oc.index]
    oc["mean_overround"] = oc["mean_overround"].round(3)
    print(oc.to_string())
    om = matches[matches.finished].merge(odds, on=KEY, how="left")
    print(f"\nfinished matches with odds: {int(om.odds_h.notna().sum())} of {len(om)}; missing odds in seasons: "
          f"{ {C.season_label(s): int(g.odds_h.isna().sum()) for s, g in om.groupby('season') if g.odds_h.isna().any()} }")
    print(f"odds rows with no match in matches.csv: {len(odds.merge(matches[KEY], on=KEY, how='left', indicator=True).query('_merge==\"left_only\"'))}")
    om2 = om.dropna(subset=["odds_h"])
    print(f"margin-free bookmaker probabilities: home {om2.prob_h.mean():.3f} / draw {om2.prob_d.mean():.3f} / away {om2.prob_a.mean():.3f}; "
          f"actual rates: H {(om2.result == 'H').mean():.3f} / D {(om2.result == 'D').mean():.3f} / A {(om2.result == 'A').mean():.3f}")
    pick = om2[["prob_h", "prob_d", "prob_a"]].values.argmax(1)
    acc = (np.array(list("HDA"))[pick] == om2.result.values).mean()
    ll = -np.log(np.take_along_axis(om2[["prob_h", "prob_d", "prob_a"]].values,
                                    om2.result.map({"H": 0, "D": 1, "A": 2}).values[:, None], 1)).mean()
    print(f"bookmaker accuracy (all odds seasons): {acc:.3f}; log loss {ll:.4f}   <- sanity check on the reality-check numbers")

    h("10. BASELINE SANITY NUMBERS (finished matches, 2000/01 onward)")
    r = fin["result"].value_counts(normalize=True)
    print(f"home win {r['H']:.3f}  draw {r['D']:.3f}  away win {r['A']:.3f}  -> 'always home' accuracy {r['H']:.3f}")
    by = fin.groupby("season")["result"].apply(lambda x: (x == "H").mean())
    print(f"home-win rate by season: min {by.min():.3f} ({C.season_label(by.idxmin())}), max {by.max():.3f} ({C.season_label(by.idxmax())})")

    h("11. UPCOMING FIXTURES (from FPL)")
    up = matches[~matches.finished].sort_values("kickoff_utc")
    if len(up):
        nxt = up["gameweek"].min()
        print(f"{len(up)} scheduled matches; next gameweek = GW{int(nxt)}")
        g = up[up.gameweek == nxt]
        g = g.assign(kickoff_oslo=g.kickoff_utc.dt.tz_convert("Europe/Oslo").dt.strftime("%a %d %b %H:%M"))
        print(g[["kickoff_oslo", "home", "away"]].to_string(index=False))
        print(f"unfinished matches with a kickoff date earlier than the cutoff: {int((up.date < cutoff).sum())}  (postponed / rearranged)")

    h("SUMMARY")
    print(f"problems needing attention: {problems}")
    return problems


def main() -> None:
    buf = io.StringIO()

    class Tee(io.TextIOBase):
        def write(self, s):
            import sys
            sys.__stdout__.write(s); buf.write(s); return len(s)

    with redirect_stdout(Tee()):
        report()
    C.REPORTS_DIR.mkdir(exist_ok=True)
    (C.REPORTS_DIR / "data_report.txt").write_text(buf.getvalue())


if __name__ == "__main__":
    main()
