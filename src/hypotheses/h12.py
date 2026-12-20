"""H12: FA Cup elimination affects league results. Medium design (Transfermarkt FA Cup data, 2012/13+).
Per side: fa_rec = knocked out of the FA Cup (date of the match that decided the tie) in the 14 days before this league match; fa_past = knocked out earlier in the same season.
Clubs count only from the round they entered (a club not yet in the cup, or not knocked out, has 0)."""
from __future__ import annotations

from functools import lru_cache

from .base import Spec
from . import cup


@lru_cache(maxsize=1)
def _elim():
    return cup.eliminations()


def extend(ctx, S, F):
    return cup.fa_features(F, _elim())


LP = ["lpH", "lpD", "lpA"]
SPEC = Spec(id="12", title="FA Cup elimination affects league results", window="medium", base_cols=LP, cand_cols=LP + ["fa_rec_h", "fa_rec_a", "fa_past_h", "fa_past_a"], extend=extend,
            baseline_text="the long model's out-of-sample probabilities (log), recalibrated", feature_text="home and away flags: knocked out of the FA Cup in the last 14 days; knocked out earlier this season. Date = the match that actually decided the tie")
