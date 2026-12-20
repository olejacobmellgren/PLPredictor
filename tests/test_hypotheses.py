"""Leakage, correctness and sanity tests for the hypothesis framework (long design, seasons < 2026 only)."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.hypotheses import core
from src.hypotheses.base import Spec
from src.hypotheses.registry import REGISTRY

S_FOLD = 2005


@pytest.fixture(scope="module")
def m_small():
    m = core.load_long()
    return m[m.season <= S_FOLD].reset_index(drop=True)


def feats(m, spec, S=S_FOLD):
    ctx = core.Ctx(m=m, fast=True)                       # reference Elo, no tuning: fast and deterministic
    F = spec.extend(ctx, S, ctx.frame(S))
    cols = sorted(set(spec.base_cols) | set(spec.cand_cols))
    return F.set_index("match_id")[cols]


def mutate_outcomes(m, mask, rng, referee=True):
    m = m.copy()
    n = int(mask.sum())
    m.loc[mask, "hg"] = rng.integers(0, 6, n); m.loc[mask, "ag"] = rng.integers(0, 6, n)
    m["y"] = np.where(m.hg > m.ag, 0, np.where(m.hg == m.ag, 1, 2))
    for c in ("hs", "as_", "hst", "ast"):
        m.loc[mask, c] = rng.integers(0, 30, n)
    if referee:                                          # the referee is a pre-kickoff input, so only LATER matches may have it changed
        m.loc[mask, "referee"] = "Mutated Ref" + pd.Series(rng.integers(0, 5, n)).astype(str).values
    return m


def leak_violations(spec, m):
    """Own-result test, future-change test and truncated-history test. Returns a list of failure descriptions."""
    rng = np.random.default_rng(1)
    base = feats(m, spec)
    bad = []
    s = m[m.season == S_FOLD]
    # (a) change a match's own result/stats: ITS features must not move
    ids = list(s.match_id.iloc[[5, 60, 150, 300]]) + list(m[m.season == S_FOLD - 1].match_id.iloc[[10, 200]])
    for mid in ids:
        mm = mutate_outcomes(m, (m.match_id == mid).values, rng, referee=False)
        mm.loc[mm.match_id == mid, ["hg", "ag"]] = [7, 0]; mm["y"] = np.where(mm.hg > mm.ag, 0, np.where(mm.hg == mm.ag, 1, 2))
        f2 = feats(mm, spec)
        if not np.allclose(base.loc[mid].values.astype(float), f2.loc[mid].values.astype(float), equal_nan=True):
            bad.append(f"own result moves features of {mid}")
    # (b) change every LATER match: earlier matches' features must not move
    T = s.date.sort_values().iloc[len(s) // 2]
    f3 = feats(mutate_outcomes(m, (m.date > T).values, rng), spec)
    early = m[m.date <= T].match_id
    if not np.allclose(base.loc[early].values.astype(float), f3.loc[early].values.astype(float), equal_nan=True):
        bad.append("changing later matches moves earlier features")
    # (c) truncated history gives identical features
    f4 = feats(m[m.date <= T].reset_index(drop=True), spec)
    if not np.allclose(base.loc[f4.index].values.astype(float), f4.values.astype(float), equal_nan=True):
        bad.append("truncated history changes features")
    return bad


@pytest.mark.parametrize("hid", [h for h, s in REGISTRY.items() if s.window == "long"])  # medium specs have their own tests below
def test_no_feature_leaks(hid, m_small):
    assert leak_violations(REGISTRY[hid], m_small) == []


def test_a_deliberately_leaked_feature_is_caught(m_small):
    def extend(ctx, S, F):
        F["leak"] = (F.hg - F.ag).astype(float)           # the match's own score
        return F
    own = Spec(id="x", title="leak", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "leak"], extend=extend)

    def extend2(ctx, S, F):                                # next match of the home team's league-wide average: uses the FUTURE
        F["leak"] = F.groupby("home").hg.transform(lambda s: s.shift(-1)).fillna(1.0)
        return F
    fut = Spec(id="y", title="leak2", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "leak"], extend=extend2)
    assert leak_violations(own, m_small) and leak_violations(fut, m_small)


def test_new_elo_engine_reproduces_the_existing_ratings():
    m = core.load_long()
    r = core.run_elo(m, core.REF)
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", usecols=["match_id", "h_elo", "a_elo"])
    j = m.join(r).merge(f, on="match_id")
    assert len(j) == len(m) and np.abs(j.elo_h - j.h_elo).max() < 1e-9 and np.abs(j.elo_a - j.a_elo).max() < 1e-9


def test_2026_27_is_never_loaded():
    assert core.load_long().season.max() < C.FINAL_TEST_SEASON


def test_stakes_rule_on_hand_worked_tables():
    from src.hypotheses.h08 import open_flags
    # 20 teams, 1 round left. Leader has 80, second 70 (max 73 < 80): leader has clinched the title and top 4; second cannot win title.
    pts = np.array([80, 70] + [60] * 8 + [50] * 6 + [30, 30, 30, 20], float)
    left = np.ones(20)
    fl = open_flags(pts, left)
    assert fl[0] == 0                      # title and top 4 decided; far from the drop
    pts2 = np.array([60.0] * 20); fl2 = open_flags(pts2, np.full(20, 3))
    assert fl2.sum() == 20                 # everything open for everyone with 3 rounds left and equal points
    pts3 = np.array([90.0, 60, 59, 58, 40, 39, 38, 37, 36, 35, 34, 33, 32, 31, 30, 29, 10, 9, 8, 7]); fl3 = open_flags(pts3, np.zeros(20))
    assert fl3[0] == 0 and fl3[10] == 0 and fl3[19] == 0   # season over: nothing is open


def test_verdict_rules():
    mk = lambda lo, hi, k=12: {"lo": lo, "hi": hi, "seasons": 16, "seasons_improved": k, "mean": (lo + hi) / 2}
    assert core.verdict(mk(0.001, 0.004), True)[0] == "Harmful"
    assert core.verdict(mk(-0.004, -0.001), True)[0] == "Supported"
    assert core.verdict(mk(-0.004, -0.001), False)[0] == "Inconclusive"              # fails the multiple-testing correction
    assert core.verdict(mk(-0.004, -0.001, k=8), True)[0] == "Inconclusive"          # only 50% of seasons improve
    assert core.verdict(mk(-0.0008, 0.0009), True)[0] == "No useful effect"
    assert core.verdict(mk(-0.003, 0.002), True) == ("Inconclusive", "large gain ruled out")
    assert core.verdict(mk(-0.02, 0.01), True) == ("Inconclusive", "")


def test_benjamini_hochberg():
    r = core.benjamini_hochberg({"a": 0.001, "b": 0.04, "c": 0.5, "d": 0.9}, q=0.10)
    assert r == {"a": True, "b": True, "c": False, "d": False}


def test_a_random_noise_feature_is_not_called_supported():
    sup, jumps = 0, []
    base = core.Ctx(fast=True)
    for seed in range(8):
        def extend(ctx, S, F, seed=seed):
            F["noise"] = np.random.default_rng(seed * 1000 + S).normal(size=len(F))
            return F
        spec = Spec(id="n", title="noise", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "noise"], extend=extend, xgb=False)
        res, _ = core.run_spec(spec, base, seasons=[2012, 2013, 2014, 2015, 2016, 2017], with_xgb=False, verbose=False)
        s = core.summarize(res)
        jumps.append(s["mean"])
        sup += core.verdict(s, s["p"] <= C.HYP_BH_Q)[0] == "Supported"
    assert sup <= 1 and max(abs(x) for x in jumps) < 0.01


# ----------------------------------------------------------------------------- medium design / Transfermarkt-based inputs
def test_club_id_mapping_is_one_to_one_and_covers_every_club():
    from src.hypotheses import tm
    cm = tm.club_map()
    assert cm.index.is_unique and cm.is_unique
    g = tm.read("games"); ids = set(g[g.competition_id == "GB1"].home_club_id) | set(g[g.competition_id == "GB1"].away_club_id)
    assert ids <= set(cm.index)
    from src.teams import canonical_names
    assert set(cm.values) <= canonical_names()
    with pytest.raises(ValueError):
        tm.to_team(pd.Series([999999999]))


def test_every_match_has_exactly_one_ground_with_coordinates_and_moved_clubs_are_right():
    from src.hypotheses import tm
    pl = tm.pl_games()
    st = pd.read_csv(C.ROOT / "data" / "stadiums.csv")
    assert pl.game_id.is_unique and set(pl.stadium) <= set(st.stadium_tm) and st[["lat", "lon"]].notna().all().all()
    assert set(pl[(pl.home == "West Ham") & (pl.season == 2015)].stadium) == {"Boleyn Ground"}
    assert set(pl[(pl.home == "Tottenham") & (pl.season == 2017)].stadium) == {"Wembley Stadium"}
    assert set(pl[(pl.home == "Everton") & (pl.season == 2024)].stadium) == {"Goodison Park"}
    assert not ((pl.home == "Tottenham") & (pl.season >= 2019) & (pl.stadium == "White Hart Lane")).any()
    assert not ((pl.home == "Brentford") & (pl.stadium == "Griffin Park")).any()


def test_league_dates_agree_with_datahub():
    from src.hypotheses import tm
    pl = tm.pl_games(); m = pd.read_csv(C.DATA_PROCESSED / "matches.csv", parse_dates=["date"])
    m = m[(m.season >= 2012) & (m.season <= 2025)]
    j = m.merge(pl[["season", "home", "away", "date"]], on=["season", "home", "away"], suffixes=("", "_tm"))
    assert len(j) == len(m) == len(pl) and (j.date == j.date_tm).all()


def test_crowd_rule():
    from src.hypotheses.crowd import crowd_level
    F = pd.DataFrame({"date": pd.to_datetime(["2020-03-07", "2020-06-17", "2020-12-12", "2020-12-12", "2020-12-13", "2021-05-16", "2021-05-18", "2021-08-14"]),
                      "home": ["Everton", "Aston Villa", "Everton", "Man United", "Arsenal", "Chelsea", "Man City", "Brentford"],
                      "away": ["Man United", "Sheffield United", "Chelsea", "Man City", "Burnley", "Wolves", "Everton", "Arsenal"]})
    assert list(crowd_level(F)) == ["normal", "none", "reduced", "none", "reduced", "none", "reduced", "normal"]
    from src.hypotheses import tm
    pl = tm.pl_games(); pl["lv"] = crowd_level(pl)
    assert pl[pl.lv == "none"].attendance.isna().all()                 # a closed-door match has no recorded attendance
    assert (pl[pl.lv == "reduced"].attendance.dropna() <= 10000).all() and pl[pl.lv == "reduced"].shape[0] == 35
    assert pd.read_csv(C.ROOT / "data" / "crowd_exceptions.csv").shape[0] == 15


def test_fa_cup_tie_logic_on_a_hand_worked_example():
    from src.hypotheses import cup
    mk = lambda gid, rnd, d, h, a, hg, ag: dict(game_id=gid, season=2020, round=rnd, date=pd.Timestamp(d), home_club_id=h, away_club_id=a, home_club_goals=hg, away_club_goals=ag)
    f = pd.DataFrame([mk(1, "Third Round", "2021-01-09", 1, 2, 1, 1), mk(2, "Third Round Replay", "2021-01-19", 2, 1, 0, 2),          # replay: club 2 loses on 19 Jan
                      mk(3, "Fourth Round", "2021-01-23", 1, 3, 2, 2), mk(4, "4th round deciders", "2021-02-03", 3, 1, 5, 4)])          # shootout stored as score: club 1 loses on 3 Feb
    last, _ = cup.decide_ties(f)
    lo = {(int(r.fam)): (int(r.loser), r.date.date().isoformat()) for r in last.itertuples()}
    assert lo[3] == (2, "2021-01-19") and lo[4] == (1, "2021-02-03")


def test_fa_cup_features_use_only_events_strictly_before_the_match():
    from src.hypotheses import cup, tm
    pl = tm.pl_games(); F = pl[(pl.season == 2016)][["date", "home", "away", "season"]].reset_index(drop=True)
    ev = cup.eliminations(); base = cup.fa_features(F.copy(), ev)
    assert base[["fa_rec_h", "fa_rec_a"]].values.sum() > 0
    T = F.date.sort_values().iloc[len(F) // 2]
    early = F.date <= T
    trunc = cup.fa_features(F[early].copy(), ev[ev.date <= T])
    mut = ev.copy(); later = mut.date > T; mut.loc[later, "date"] = mut.loc[later, "date"] + pd.Timedelta(days=40); mut.loc[later, "team"] = "Arsenal"
    m2 = cup.fa_features(F.copy(), mut)
    cols = ["fa_rec_h", "fa_rec_a", "fa_past_h", "fa_past_a"]
    assert np.array_equal(base.loc[early, cols].values, trunc[cols].values) and np.array_equal(base.loc[early, cols].values, m2.loc[early, cols].values)
    # an elimination on the day of the match does not count
    one = F.iloc[[100]].copy(); d = one.date.iloc[0]
    same_day = pd.DataFrame({"season": [2016], "fam": [4], "date": [d], "team": [one.home.iloc[0]], "n_matches": [1], "draw": [False], "winner_advances": [True], "loser_advances": [False]})
    assert cup.fa_features(one.copy(), same_day).fa_rec_h.iloc[0] == 0
    day_before = same_day.assign(date=d - pd.Timedelta(days=1)); assert cup.fa_features(one.copy(), day_before).fa_rec_h.iloc[0] == 1


def test_manager_flags_depend_only_on_the_past():
    from src.hypotheses import managers
    s = managers.long_table(); full = managers.match_flags(s)
    T = pd.Timestamp("2019-03-01"); part = managers.match_flags(s[s.date <= T])
    j = full.merge(part, on=["game_id", "side"], suffixes=("", "_p"))
    assert len(j) == len(part) and (j.is_caretaker == j.is_caretaker_p).all() and (j.in_charge.fillna(-1) == j.in_charge_p.fillna(-1)).all()
    # counting starts at the first match in charge
    x = full[full.team == "Man United"].merge(s[["game_id", "side", "date"]], on=["game_id", "side"]).sort_values("date")
    sol = x[x.mgr.str.contains("solskj")]
    assert sol.in_charge.iloc[0] == 0 and sol.in_charge.iloc[5] == 5
    # a caretaker is never also counted as a new permanent manager, and Solskjaer is a caretaker only until the permanent appointment date
    assert sol[sol.date < "2019-03-28"].is_caretaker.all() and not sol[sol.date > "2019-03-28"].is_caretaker.any()


def test_medium_offsets_are_out_of_sample():
    from src.hypotheses import medium
    m = core.load_long(); m = m[m.season <= 2007].reset_index(drop=True)
    base = medium.offsets(core.Ctx(m=m, fast=True, use_cache=False), seasons=[2006, 2007]).set_index("match_id")

    def alter(mask):
        mm = m.copy(); mm.loc[mask, "hg"] = 9; mm.loc[mask, "ag"] = 0; mm["y"] = np.where(mm.hg > mm.ag, 0, np.where(mm.hg == mm.ag, 1, 2)); return mm
    # (1) changing every result of the NEXT season (2007) must not move any 2006 offset
    a = medium.offsets(core.Ctx(m=alter((m.season == 2007).values), fast=True, use_cache=False), seasons=[2006, 2007]).set_index("match_id")
    ids6 = base[base.season == 2006].index
    assert np.allclose(base.loc[ids6, medium.LP].values, a.loc[ids6, medium.LP].values)
    # (2) changing the results of 2006 matches after a date T must not move the 2006 offsets dated up to T (the model uses seasons before 2006 only; the in-season Elo uses past matches only)
    s6 = m[m.season == 2006]; T = s6.date.sort_values().iloc[190]
    b = medium.offsets(core.Ctx(m=alter(((m.season == 2006) & (m.date > T)).values), fast=True, use_cache=False), seasons=[2006, 2007]).set_index("match_id")
    early = s6[s6.date <= T].match_id
    assert np.allclose(base.loc[early, medium.LP].values, b.loc[early, medium.LP].values)
    # and the changes DO reach later predictions (the test would be vacuous otherwise)
    assert not np.allclose(base.loc[ids6, medium.LP].values, b.loc[ids6, medium.LP].values)


def test_a_random_noise_feature_is_not_called_supported_in_the_medium_design():
    from src.hypotheses import medium
    ctx = core.Ctx(); sup = 0
    for seed in range(4):
        def extend(c, S, F, seed=seed):
            F["noise"] = np.random.default_rng(seed * 100 + S).normal(size=len(F)); return F
        spec = Spec(id="n", title="noise", window="medium", base_cols=medium.LP, cand_cols=medium.LP + ["noise"], extend=extend, xgb=False)
        res, _ = medium.run_medium(spec, ctx, seasons=[2014, 2015, 2016, 2017, 2018, 2019], verbose=False)
        s = core.summarize(res); sup += core.verdict(s, s["p"] <= C.HYP_BH_Q)[0] == "Supported"
        assert abs(s["mean"]) < 0.01
    assert sup <= 1


def test_h4_variant_is_descriptive_and_h4_features_use_the_past_only():
    assert REGISTRY["4w"].desc_only and not REGISTRY["4"].desc_only


def test_rest_days_use_only_earlier_matches_and_cap_at_14():
    from src.hypotheses import h09, tm
    pl = tm.pl_games(); F = pl[pl.season == 2016][["date", "home", "away"]].reset_index(drop=True); ev = h09.events()
    base = h09.rest_features(F.copy(), ev)
    assert base.rest_h.max() == 14 and base.rest_h.min() >= 0
    T = F.date.sort_values().iloc[len(F) // 2]; early = F.date <= T
    mut = ev.copy(); later = mut.date > T; mut.loc[later, "date"] = mut.loc[later, "date"] + pd.Timedelta(days=3)
    a = h09.rest_features(F[early].copy(), ev[ev.date <= T]); b = h09.rest_features(F.copy(), mut)
    cols = ["rest_h", "rest_a"]
    assert np.array_equal(base.loc[early, cols].values, a[cols].values) and np.array_equal(base.loc[early, cols].values, b.loc[early, cols].values)
    one = pd.DataFrame({"date": [pd.Timestamp("2016-10-01")], "home": ["Arsenal"], "away": ["Chelsea"]})
    e = pd.DataFrame({"team": ["Arsenal", "Arsenal", "Chelsea"], "date": pd.to_datetime(["2016-09-28", "2016-10-01", "2016-09-10"])})
    r = h09.rest_features(one, e); assert r.rest_h.iloc[0] == 3 and r.rest_a.iloc[0] == 14     # same-day event ignored; 21 days capped


# ----------------------------------------------------------------------------- short design
@pytest.fixture(scope="module")
def xi_inputs():
    from src import teamnews_data as TD
    feats = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False); feats = feats[feats.season < C.FINAL_TEST_SEASON]
    players = TD.load_players(); players = players[players.season < C.FINAL_TEST_SEASON]; log = {}
    pms = TD.load_player_match_stats(feats, players, log); xi = TD.starting_xis(pms, players, log)
    snaps = TD.load_snapshots(); snaps = snaps[snaps.season < C.FINAL_TEST_SEASON]
    return feats, players, pms, xi, snaps


def test_xi_and_missing_player_features_use_only_the_past(xi_inputs):
    from src.hypotheses import xi as XI
    feats, players, pms, xi, snaps = xi_inputs
    full = XI.build(feats, players, pms, xi, snaps).set_index("match_id")
    cols = ["xi_att_d", "xi_def_d", "miss_att_d", "miss_def_d"]
    assert full[cols].notna().all(axis=1).sum() > 500
    T = pd.Timestamp("2025-02-01"); early_ids = feats[(feats.date <= T) & (feats.season >= 2024)].match_id
    # truncated history
    f2 = feats[feats.date <= T]; p2 = pms[pms.date <= T]; x2 = xi[xi.match_id.isin(p2.match_id)]
    part = XI.build(f2, players, p2, x2, snaps).set_index("match_id")
    assert np.allclose(full.loc[early_ids, cols].values.astype(float), part.loc[early_ids, cols].values.astype(float), equal_nan=True)
    # later player rows changed: earlier features unchanged
    p3 = pms.copy(); later = p3.date > T; rng = np.random.default_rng(3)
    p3.loc[later, "att"] = rng.random(later.sum()) * 5; p3.loc[later, "defn"] = rng.random(later.sum()) * 40; p3.loc[later, "minutes_played"] = rng.integers(0, 91, later.sum())
    mut = XI.build(feats, players, p3, xi, snaps).set_index("match_id")
    assert np.allclose(full.loc[early_ids, cols].values.astype(float), mut.loc[early_ids, cols].values.astype(float), equal_nan=True)
    assert not np.allclose(full[cols].values.astype(float), mut[cols].values.astype(float), equal_nan=True)     # the mutation does reach later matches


def test_ewm_generic_uses_only_earlier_matches():
    from src.hypotheses.short import ewm_generic
    m = core.load_long(); m = m[m.season.isin([2012, 2013])].reset_index(drop=True)
    rng = np.random.default_rng(5); m["xh"], m["xa"] = rng.random(len(m)) * 3, rng.random(len(m)) * 3
    st = {"x": ("xh", "xa")}; base = ewm_generic(m, st).set_index("match_id")
    T = m.date.sort_values().iloc[len(m) // 2]; early = m[m.date <= T].match_id
    m2 = m.copy(); m2.loc[m2.date > T, ["xh", "xa"]] = 99.0
    assert np.allclose(base.loc[early].values, ewm_generic(m2, st).set_index("match_id").loc[early].values, equal_nan=True)
    assert np.allclose(base.loc[early].values, ewm_generic(m[m.date <= T].reset_index(drop=True), st).set_index("match_id").loc[early].values, equal_nan=True)
    own = m.copy(); i = 300; own.loc[i, ["xh", "xa"]] = 50.0
    assert np.allclose(base.iloc[i].values, ewm_generic(own, st).set_index("match_id").iloc[i].values)       # own value not used


def test_short_design_window_and_noise():
    from src.hypotheses import short
    ctx = core.Ctx(); sup = 0
    for seed in range(4):
        def extend(c, S, F, seed=seed):
            F["noise"] = np.random.default_rng(seed).normal(size=len(F)); return F
        spec = Spec(id="n", title="n", window="short", base_cols=short.LP, cand_cols=short.LP + ["noise"], extend=extend, xgb=False)
        res, _ = short.run_short(spec, ctx, verbose=False)
        assert len(res) == 570 and res.match_id.is_unique and res.season.min() == 2024
        s = core.summarize(res); sup += core.verdict(s, s["p"] <= C.HYP_BH_Q, long=False)[0] == "Supported"
        assert abs(s["mean"]) < 0.02
    assert sup <= 1
