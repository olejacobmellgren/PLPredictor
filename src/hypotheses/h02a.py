"""H2a: shots and shots on target (for and against, exponentially weighted) add to Elo + rolling goals."""
from __future__ import annotations

from .base import Spec
from .util import ewm_features

GOALS = ["gf_h", "ga_h", "gf_a", "ga_a"]
SHOTS = ["sh_h", "sha_h", "sot_h", "sota_h", "sh_a", "sha_a", "sot_a", "sota_a"]


def extend(ctx, S, F):
    E = ctx.cached("ewm", lambda: ewm_features(ctx.m))
    return F.merge(E[["match_id"] + GOALS + SHOTS], on="match_id", how="left")


SPEC = Spec(id="2a", title="Shots predict better than past goals", window="long", base_cols=["elo_diff"] + GOALS, cand_cols=["elo_diff"] + GOALS + SHOTS, extend=extend,
            key_dirs={"sh_h": +1, "sot_h": +1, "sha_h": -1, "sota_h": -1, "sh_a": -1, "sot_a": -1, "sha_a": +1, "sota_a": +1},
            baseline_text="tuned Elo difference + EWM goals for/against (both teams) + home advantage",
            feature_text="adds EWM shots and shots on target, for and against, for both teams (half-life 6 matches, 3 pseudo-matches shrinkage)")
