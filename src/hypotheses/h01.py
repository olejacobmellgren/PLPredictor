"""H1: Elo difference beats league position and points per game. Baseline = position + ppg; candidate = tuned Elo difference."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .base import Spec
from .util import date_groups


def table_features(m: pd.DataFrame) -> pd.DataFrame:
    n = len(m); out = np.full((n, 4), np.nan)
    teams_by_season = {int(s): sorted(set(g.home) | set(g.away)) for s, g in m.groupby("season")}
    prev_teams, last_rank, last_ppg, promo_ppg = set(), {}, {}, []
    h, a, hg, ag = m.home.values, m.away.values, m.hg.values, m.ag.values
    for s in sorted(teams_by_season):
        teams = teams_by_season[s]
        promoted = set(teams) - prev_teams if prev_teams else set()
        prior_rank = {t: (last_rank[t] if t in prev_teams else 18.0) for t in teams} if prev_teams else {t: 10.5 for t in teams}   # first season (burn-in only)
        pr_new = float(np.mean(promo_ppg)) if promo_ppg else 1.0
        prior_ppg = {t: (last_ppg[t] if t in prev_teams else pr_new) for t in teams} if prev_teams else {t: 1.4 for t in teams}
        pts = dict.fromkeys(teams, 0); gf = dict.fromkeys(teams, 0); gd = dict.fromkeys(teams, 0); pl = dict.fromkeys(teams, 0)
        sub = m[m.season == s]
        for idx in date_groups(sub.reset_index(drop=True)):
            ids = sub.index.values[idx]
            order = sorted(teams, key=lambda t: (-pts[t], -gd[t], -gf[t], prior_rank[t], t))
            pos = {t: r + 1 for r, t in enumerate(order)}
            ppg = {t: (pts[t] + 5.0 * prior_ppg[t]) / (pl[t] + 5.0) for t in teams}
            for i in ids:
                out[i] = (pos[h[i]], pos[a[i]], ppg[h[i]], ppg[a[i]])
            for i in ids:
                ph, pa = (3, 0) if hg[i] > ag[i] else (1, 1) if hg[i] == ag[i] else (0, 3)
                for t, p, f, d in ((h[i], ph, hg[i], hg[i] - ag[i]), (a[i], pa, ag[i], ag[i] - hg[i])):
                    pts[t] += p; gf[t] += f; gd[t] += d; pl[t] += 1
        final = sorted(teams, key=lambda t: (-pts[t], -gd[t], -gf[t], t))
        last_rank = {t: r + 1 for r, t in enumerate(final)}; last_ppg = {t: pts[t] / max(pl[t], 1) for t in teams}
        promo_ppg += [last_ppg[t] for t in promoted]
        prev_teams = set(teams)
    return pd.DataFrame({"match_id": m.match_id.values, "pos_h": out[:, 0], "pos_a": out[:, 1], "ppg_h": out[:, 2], "ppg_a": out[:, 3]})


def extend(ctx, S, F):
    T = ctx.cached("h01", lambda: table_features(ctx.m))
    F = F.merge(T, on="match_id", how="left")
    F["pos_diff"] = F.pos_h - F.pos_a
    F["ppg_diff"] = F.ppg_h - F.ppg_a
    return F


SPEC = Spec(id="1", title="Elo difference beats league position and points", window="long", base_cols=["pos_diff", "ppg_diff"], cand_cols=["elo_diff"], extend=extend,
            key_dirs={"elo_diff": +1}, baseline_text="league position difference + shrunk points per game difference + home advantage (constant)",
            feature_text="tuned pre-match Elo difference + home advantage (constant); candidate replaces the baseline columns")
