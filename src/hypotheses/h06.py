"""H6 (re-test, not blind): newly missing key players hurt. Short design. Key players = anyone who started at least one of the team's last 5 matches, weighted by their average
share of minutes over those 5 matches. Absent = not in the confirmed XI when the XI is known (lineup mode), otherwise the availability weight from the FPL snapshot of the latest round
that ended before kickoff (row N-1; GW1 never used). Features: sum of weight x absence x attack value, and x defence value, home minus away."""
from __future__ import annotations

from .base import Spec
from . import xi


def extend(ctx, S, F):
    return F.merge(xi.table()[["match_id", "miss_att_d", "miss_def_d"]], on="match_id", how="left")


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="6", title="Newly missing key players hurt", window="short", base_cols=LP, cand_cols=LP + ["miss_att_d", "miss_def_d"], extend=extend, key_dirs={"miss_att_d": -1, "miss_def_d": -1},
            baseline_text="long model's probabilities (log), refitted", feature_text="attack and defence value of last-5-XI players who are absent (confirmed XI or availability snapshot), weighted by minutes share, home minus away",
            retest_note="Re-test, not blind. Earlier, on 607 matches: early-mode team news (injuries/suspensions) +0.0221 [+0.0102, +0.0349] vs control, 'clearly hurts' (reports/teamnews_eval.md). Different feature construction, same matches.")
