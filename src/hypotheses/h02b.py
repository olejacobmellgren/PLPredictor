"""H2b (re-test, not blind): xG adds more than shots. Short design. Baseline = offset + the H2a features (EWM goals, shots, shots on target);
candidate adds EWM xG and non-penalty xG for/against (same half-life and shrinkage)."""
from __future__ import annotations

from .base import Spec
from .h02a import GOALS, SHOTS
from .short import ewm_generic

XG = [f"{n}{k}_{s}" for s in ("h", "a") for n in ("xg", "npxg") for k in ("f", "a")]


def extend(ctx, S, F):
    E = ewm_generic(F.assign(xg_h=F.home_expected_goals_xg, xg_a=F.away_expected_goals_xg, npxg_h=F.home_non_penalty_xg, npxg_a=F.away_non_penalty_xg), {"xg": ("xg_h", "xg_a"), "npxg": ("npxg_h", "npxg_a")})
    from .util import ewm_features
    G = ctx.cached("ewm", lambda: ewm_features(ctx.m))
    return F.merge(E[["match_id"] + XG], on="match_id", how="left").merge(G[["match_id"] + GOALS + SHOTS], on="match_id", how="left")


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="2b", title="xG adds more than shots", window="short", base_cols=LP + GOALS + SHOTS, cand_cols=LP + GOALS + SHOTS + XG, extend=extend,
            baseline_text="long model's probabilities (log) + EWM goals, shots and shots on target (the H2a features)", feature_text="adds EWM xG and non-penalty xG for and against, both teams (half-life 6 matches, 3 pseudo-matches shrinkage)",
            key_dirs={"xgf_h": +1, "xga_h": -1, "xgf_a": -1, "xga_a": +1},
            retest_note="Re-test, not blind. Earlier, on 622 matches (2025/26 + part of 2024/25): stack + xG difference only -0.0028 [-0.0111, +0.0051] (reports/xg_experiment.md). Different feature set, same matches, so not independent.")
