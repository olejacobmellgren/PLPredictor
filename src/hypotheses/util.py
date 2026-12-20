"""Helpers shared by the hypothesis modules. Every feature is computed from matches strictly BEFORE the match's date."""
from __future__ import annotations

import re
from collections import defaultdict

import numpy as np
import pandas as pd

from .. import config as C


def date_groups(F: pd.DataFrame):
    """Yield positional index arrays of the matches played on each date, in date order (F sorted by date, positions == index)."""
    for _, idx in F.groupby("date", sort=True).indices.items():
        yield np.sort(idx)


def norm_ref(x) -> str:
    return re.sub(r"[^a-z]", "", str(x).lower())


STATS = ["gf", "ga", "sh", "sha", "sot", "sota"]


def ewm_features(m: pd.DataFrame) -> pd.DataFrame:
    """Exponentially weighted (half-life HYP_EWM_HALFLIFE matches) goals, shots and shots on target, for and against, per team, shrunk towards the
    league average with HYP_SHRINK_K pseudo-matches. State is updated only after every match of a date has its features."""
    lam = 0.5 ** (1.0 / C.HYP_EWM_HALFLIFE)
    S = defaultdict(lambda: np.zeros(len(STATS))); W = defaultdict(lambda: np.zeros(len(STATS)))
    tot, cnt = np.zeros(len(STATS)), np.zeros(len(STATS))
    out = np.full((len(m), 2 * len(STATS)), np.nan)
    h, a = m.home.values, m.away.values
    vals_h = np.column_stack([m.hg, m.ag, m.hs, m.as_, m.hst, m.ast]).astype(float)
    vals_a = np.column_stack([m.ag, m.hg, m.as_, m.hs, m.ast, m.hst]).astype(float)
    for idx in date_groups(m):
        mu = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
        for i in idx:
            for k, t in enumerate((h[i], a[i])):
                out[i, k * len(STATS):(k + 1) * len(STATS)] = (S[t] + C.HYP_SHRINK_K * mu) / (W[t] + C.HYP_SHRINK_K)
        for i in idx:
            for t, v in ((h[i], vals_h[i]), (a[i], vals_a[i])):
                ok = ~np.isnan(v)
                S[t] = np.where(ok, lam * S[t] + np.nan_to_num(v), S[t]); W[t] = np.where(ok, lam * W[t] + 1.0, W[t])
                tot += np.nan_to_num(v); cnt += ok
    cols = [f"{s}_h" for s in STATS] + [f"{s}_a" for s in STATS]
    return pd.DataFrame(out, columns=cols, index=m.index).assign(match_id=m.match_id.values)
