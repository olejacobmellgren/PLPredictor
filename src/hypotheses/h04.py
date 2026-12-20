"""H4: home advantage changes over time (and was lost without crowds). Long design.
Features (past matches only): ha_goal = time-decayed (half-life 3 seasons, by date) league-wide mean of home goals minus away goals;
ha_pts = same for home points minus away points (3/1/0); crowd_none / crowd_reduced flags from src/hypotheses/crowd.py.
Baseline: tuned Elo difference with the model's constant home advantage."""
from __future__ import annotations

import numpy as np

from .base import Spec
from .crowd import crowd_level
from .util import date_groups

HALF_LIFE_DAYS = 3 * 365.25


def extend(ctx, S, F):
    g = np.zeros(len(F)); p = np.zeros(len(F))
    sg = sp = sw = 0.0; last = None
    hg, ag, y = F.hg.values.astype(float), F.ag.values.astype(float), F.y.values
    pts = np.where(y == 0, 3.0, np.where(y == 1, 1.0, 0.0)) - np.where(y == 2, 3.0, np.where(y == 1, 1.0, 0.0))
    dates = F.date.values
    for idx in date_groups(F):
        t = dates[idx[0]]
        if last is not None:
            f = 0.5 ** (((t - last) / np.timedelta64(1, "D")) / HALF_LIFE_DAYS); sg, sp, sw = sg * f, sp * f, sw * f
        if sw > 0:
            g[idx], p[idx] = sg / sw, sp / sw
        sg += (hg[idx] - ag[idx]).sum(); sp += pts[idx].sum(); sw += len(idx); last = t
    F["ha_goal"], F["ha_pts"] = g, p
    lv = crowd_level(F)
    F["crowd_none"], F["crowd_red"] = (lv == "none").astype(float), (lv == "reduced").astype(float)
    return F


SPEC = Spec(id="4", title="Home advantage changes over time", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff", "ha_goal", "ha_pts", "crowd_none", "crowd_red"], extend=extend,
            key_dirs={"ha_goal": +1, "ha_pts": +1, "crowd_none": -1},
            baseline_text="tuned Elo difference + a constant home advantage",
            feature_text="league-wide home advantage as a decayed average of past home-minus-away goals and points (half-life 3 seasons), plus flags for matches played without crowds and with reduced crowds (rule in `crowd.py`, 15 listed matches cited in `data/crowd_exceptions.csv`)")
