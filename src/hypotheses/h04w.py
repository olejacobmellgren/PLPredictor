"""H4 variant (descriptive): recent seasons count more. Same Elo-difference model, trained with sample weights 0.5**(age in seasons / 3)."""
from __future__ import annotations

from .base import Spec

SPEC = Spec(id="4w", title="Home advantage over time: recent seasons weighted more (variant of 4)", window="long", base_cols=["elo_diff"], cand_cols=["elo_diff"], extend=lambda ctx, S, F: F,
            weight_half_life=3.0, desc_only=True, xgb=False,
            baseline_text="tuned Elo difference, all training seasons weighted equally", feature_text="same model trained with weights 0.5^(age in seasons / 3); descriptive variant of hypothesis 4, outside the correction")
