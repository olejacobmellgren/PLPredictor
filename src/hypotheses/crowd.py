"""Crowd level per match (hypothesis 4): 'none', 'reduced' or 'normal'. Fixed from the calendar and a cited list of 15 matches, never from results.
- none: 2020-06-17 (restart after the first lockdown) to 2021-05-16, except the 15 listed December-2020 matches
- reduced: those 15 matches (2,000 spectators) and every match from 2021-05-17 to the end of 2020/21 (2021-05-23)
- normal: everything else
Sources: premierleague.com/news/1682374 (periods); data/crowd_exceptions.csv (matches, with citations)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config as C

NONE_FROM, NONE_TO, REDUCED_TO = pd.Timestamp("2020-06-17"), pd.Timestamp("2021-05-16"), pd.Timestamp("2021-05-23")


def crowd_level(F: pd.DataFrame) -> np.ndarray:
    ex = pd.read_csv(C.ROOT / "data" / "crowd_exceptions.csv", parse_dates=["date"])
    exs = set(zip(ex.date, ex.home, ex.away))
    out = np.full(len(F), "normal", dtype=object)
    d = F.date.values
    out[(d >= NONE_FROM.to_datetime64()) & (d <= NONE_TO.to_datetime64())] = "none"
    out[(d > NONE_TO.to_datetime64()) & (d <= REDUCED_TO.to_datetime64())] = "reduced"
    for i, k in enumerate(zip(F.date, F.home, F.away)):
        if k in exs:
            out[i] = "reduced"
    return out
