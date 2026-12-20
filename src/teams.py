"""Team-name mapping. ONE file (data/team_names.csv) serves every source. Unknown names raise."""
from __future__ import annotations

from functools import lru_cache
from typing import Iterable

import pandas as pd

from . import config as C


class UnknownTeamError(ValueError):
    pass


@lru_cache(maxsize=1)
def load_mapping() -> dict[str, str]:
    df = pd.read_csv(C.TEAM_NAMES_FILE, dtype=str)
    if df["alias"].duplicated().any():
        raise ValueError(f"duplicate aliases in {C.TEAM_NAMES_FILE}: {df.loc[df['alias'].duplicated(), 'alias'].tolist()}")
    return dict(zip(df["alias"].str.strip(), df["canonical"].str.strip()))


def canonical_names() -> set[str]:
    return set(load_mapping().values())


def to_canonical(names: Iterable[str], source: str) -> list[str]:
    """Map names to canonical form. Collects ALL unknown names and raises once, naming the source."""
    mapping = load_mapping()
    names = list(names)
    unknown = sorted({str(n) for n in names if str(n).strip() not in mapping})
    if unknown:
        raise UnknownTeamError(
            f"Unknown team name(s) from source '{source}': {unknown}. "
            f"Add them to {C.TEAM_NAMES_FILE} (alias,canonical) after checking which club they are.")
    return [mapping[str(n).strip()] for n in names]
