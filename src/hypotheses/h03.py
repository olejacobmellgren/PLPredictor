"""H3 (re-test, not blind): starting-XI quality adds to Elo. Short design, lineup mode (only matches with a confirmed XI).
Per side: mean over the 11 starters of the player's value from the team-news value model (xG+xA per 90, and defensive actions per 90 relative to the position average,
goalkeepers 0; earlier matches only, 5 pseudo-90s shrinkage). Features: home minus away."""
from __future__ import annotations

from .base import Spec
from . import xi


def extend(ctx, S, F):
    return F.merge(xi.table()[["match_id", "xi_att_d", "xi_def_d"]], on="match_id", how="left")


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="3", title="Starting XI quality adds to Elo", window="short", base_cols=LP, cand_cols=LP + ["xi_att_d", "xi_def_d"], extend=extend, key_dirs={"xi_att_d": +1, "xi_def_d": +1},
            baseline_text="long model's probabilities (log), refitted", feature_text="home minus away mean value of the confirmed starting XI (attack: xG+xA per 90; defence: tackles, interceptions, clearances, blocks per 90 relative to position)",
            retest_note="Re-test, not blind. Earlier, on 607 matches: lineup-mode team news (expected-XI difference, injuries) +0.0359 [+0.0179, +0.0546] vs control, 'clearly hurts' (reports/teamnews_eval.md). Different feature construction, same matches.")
