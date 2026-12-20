"""Shared interface: one small module per hypothesis exposes a SPEC."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Spec:
    id: str
    title: str
    window: str                                   # "long" (2010/11-2025/26 folds) or "short"
    base_cols: list[str]                          # columns of the baseline model
    cand_cols: list[str]                          # columns of the candidate model
    extend: Callable                              # (ctx, S, F) -> F with the extra columns added (past-only information!)
    key_dirs: dict = field(default_factory=dict)  # candidate column -> expected sign of its effect on home-win odds
    baseline_text: str = ""
    feature_text: str = ""
    xgb: bool = True
    subsets: dict = field(default_factory=dict)   # label -> column name (bool) for descriptive subset results
    retest_note: str = ""
    weight_half_life: float | None = None        # candidate only: train with sample weights 0.5**(age in seasons / half-life)
    desc_only: bool = False                      # descriptive variant: shown, never part of the multiple-testing correction
