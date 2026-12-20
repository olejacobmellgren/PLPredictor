# Stage 4 result: the frozen model for Stage 5

**Outcome: no candidate qualifies under the rule fixed beforehand (plan section 10). The old model stays. Nothing new is frozen, and `models/main_model.joblib` and `models/frozen_choices.json` are untouched.**

## What was considered
Only hypotheses with verdict Supported may enter: **1** (Elo beats league position and points) and **2a** (shots and shots on target add to goals). The deployed model is already Elo-based, so hypothesis 1 adds nothing. Hypothesis 2a was tried in three ways (all on the same 6,080 walk-forward matches, 2010/11-2025/26, each season predicted from seasons 2002/03 .. S-1 only; 2026/27 not loaded):

| model | log loss | RPS | accuracy | 2025/26 only | change vs Old [95% interval] | seasons better |
|---|---|---|---|---|---|---|
| **Old** (deployed: LogReg C 0.001 on 69 core features + Poisson+DC alpha 300, averaged) | 0.9747 | 0.1989 | 53.3% | 1.0231 | reference | – |
| B = Old with the 8 shot features added to its LogReg part | 0.9738 | 0.1986 | 53.4% | 1.0233 | -0.0009 [-0.0013, -0.0005] | 14/16 |
| A = tuned Elo + EWM goals + EWM shots (the hypothesis 2a model) | 0.9757 | 0.1987 | 53.7% | 1.0254 | +0.0010 [-0.0018, +0.0038] | 6/16 |
| **Avg(Old, A)** | **0.9735** | 0.1984 | 53.4% | 1.0235 | -0.0012 [-0.0025, +0.0002] | 10/16 |
| E = tuned Elo only (reference) | 0.9820 | 0.2009 | 53.3% | 1.0277 | +0.0073 [+0.0038, +0.0109] | 2/16 |

Full table and per-season numbers: `reports/stage4_candidates.md`; per-match probabilities: `reports/stage4_predictions.csv`.

## Applying the rule
The rule picks the candidate with the lowest pooled log loss among {Old, B, A, Avg(Old, A)}: that is **Avg(Old, A)** (0.9735). It must then have an interval entirely below 0 against Old and improve at least 60% of seasons. Its interval is [-0.0025, +0.0002] and it improves 10 of 16 seasons (62.5%), so it **fails** on the interval. Result: the old model stays.

- **B is a near miss that I am reporting, not selecting.** Its interval is entirely below 0 and it improves 14 of 16 seasons, but it is not the lowest log loss (0.0003 behind Avg), so the rule does not pick it, and the gain of 0.0009 is smaller than the 0.001 margin used in the hypothesis tests ("no useful effect"). Choosing B now would be choosing after seeing the results.
- **2025/26 alone** (the season the old model's settings were chosen on): none of the candidates beats Old.
- **The tuned Elo is not an improvement on its own** (E is clearly worse than Old). It served as the baseline for the hypothesis tests, where it was needed to make the comparisons clean; it is not part of any frozen model.

## What this means for Stages 5 and 6
- The one-shot final test on 2026/27 has already been run for the old model (`models/final_test_done.json`), and your decision 1 says the headline for any new model uses only matches not in those 155. With no improved model, **there is nothing new to compare**, and "old model against itself" would be meaningless. Stage 5 and the side-by-side predictions are therefore not started.
- Hypothesis 13's "Harmful" and the other negative or inconclusive results mean no other feature enters. The short-design tests (2b, 3, 6, 15) had too little data (smallest detectable effects 0.010-0.015) to justify adding anything; the evidence neither supports nor rules out small effects there.

## Options for you (not started)
1. **Accept the outcome:** the deployed model stays as is. The hypothesis work is the deliverable (`reports/hypotheses.md`).
2. **Freeze B for a prospective test anyway**, as a clearly labelled secondary candidate chosen *after* seeing the results (so it would not be a clean confirmation), run side by side with Old on matches played after today, reported separately. It would be fitted on 2002/03-2025/26 only.
3. **Wait for more data:** the short-design tests have too little power; re-running 2b, 3, 6 and 15 on more matches after the 2026/27 season would be a fresh, non-overlapping test.
