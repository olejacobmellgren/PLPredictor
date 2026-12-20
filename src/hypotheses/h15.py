"""H15 (re-test, not blind): possession predicts wins once strength is known. Short design. EWM possession (half-life 6 matches, 3 pseudo-matches), home minus away."""
from __future__ import annotations

from .base import Spec
from .short import ewm_generic


def extend(ctx, S, F):
    E = ewm_generic(F.assign(pos_h=F.home_possession, pos_a=F.away_possession), {"pos": ("pos_h", "pos_a")}, against=False)
    F = F.merge(E[["match_id", "posf_h", "posf_a"]], on="match_id", how="left")
    F["poss_diff"] = F.posf_h - F.posf_a
    return F


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="15", title="Possession predicts wins once strength is known", window="short", base_cols=LP, cand_cols=LP + ["poss_diff"], extend=extend, key_dirs={"poss_diff": +1},
            baseline_text="long model's probabilities (log), refitted", feature_text="EWM possession (half-life 6 matches), home minus away",
            retest_note="Re-test, not blind. Earlier, on 622 matches: stack + possession/xG/big chances/box/defensive actions (bundle) +0.0010 [-0.0143, +0.0155] (reports/xg_experiment.md). Different feature set, same matches.")
