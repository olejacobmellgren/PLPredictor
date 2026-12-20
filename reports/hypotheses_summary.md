# What helped and what didn't (plain English)

Seventeen ideas were tested for improving the Premier League predictor. Every test used only information known before kick-off, and the 2026/27 season was never touched. Numbers are changes in log loss (lower is better); the deployed model scores about 0.975 on 2010/11-2025/26. Details: `reports/hypotheses.md`.

## Result
**The deployed model stays as it is.** Only two ideas passed the bar, and neither improved the model that is already running.

## What helped (Supported)
- **Elo ratings beat league position and points per game** (-0.006). The deployed model already uses Elo, so there was nothing to add.
- **Shots and shots on target tell you more than goals alone** (-0.006 when replacing goals-only form in a simple model). Added to the deployed model, the gain shrank to -0.0009: real and consistent (14 of 16 seasons) but below the 0.001 size we call useful, and the rule fixed in advance did not select it.

## What didn't help
- **No useful effect:** promoted-team starting ratings, short rest, distance and derbies, referee, FA Cup elimination, streaks, head-to-head. Each was measured precisely enough to say any gain is under about 0.001.
- **Harmful:** a "new manager" bounce. Adding it made predictions worse in 9 of 12 seasons.

## What we couldn't tell
- **Inconclusive, large gain ruled out:** home advantage over time, teams with something to play for, squad value (Transfermarkt). Any real effect is small.
- **Too little data (short tests, 570 matches):** expected goals, starting-XI quality, missing key players, possession. These could only detect effects of 0.010-0.015, far larger than anything seen here, so they neither confirm nor rule out small effects. They can be re-run on fresh matches after 2026/27.

## Data caveats
- Caretaker managers come only from cited Wikipedia tables; about 41 very short spells are not flagged and were treated as permanent.
- Squad value data ends mid-2026, so it could never be used live.
- The final-test rules you set (headline only on matches outside the 155 already seen) are in `reports/hypothesis_plan.md` and apply if a new model is ever frozen.
