# Hypothesis results

Design, decisions and definitions: `reports/hypothesis_plan.md`. Log loss change = candidate minus baseline (negative = better). Interval = paired bootstrap over whole rounds (10,000 resamples). Benjamini-Hochberg at 10% across all tested hypotheses (descriptive variants excluded). 2026/27 is not used anywhere in this file. Design: long = 16 folds 2010/11-2025/26 (6,080 matches); short = 570 matches, walk-forward by gameweek 2024/25 GW20-2025/26 (2b, 3, 6, 15); medium = 12 folds 2014/15-2025/26 (4,560 matches) on top of the long model probabilities, for hypotheses that need Transfermarkt data (2012/13 onward).

| # | Hypothesis | Matches | Log loss change | 95% interval | Seasons improved | Direction as expected? | Smallest detectable effect | Verdict | Design |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Elo difference beats league position and points | 6,080 | -0.0062 | [-0.0099, -0.0025] | 13/16 | yes | 0.0054 | Supported | long |
| 2a | Shots predict better than past goals | 6,080 | -0.0056 | [-0.0090, -0.0020] | 14/16 | yes | 0.0050 | Supported | long |
| 2b | xG adds more than shots | 570 | +0.0010 | [-0.0097, +0.0113] | – | mixed (3/4 as expected) | 0.0151 | Inconclusive - re-test, not blind | short |
| 3 | Starting XI quality adds to Elo | 562 | -0.0003 | [-0.0074, +0.0072] | – | yes | 0.0104 | Inconclusive - re-test, not blind | short |
| 4 | Home advantage changes over time | 6,080 | -0.0001 | [-0.0017, +0.0015] | 9/16 | mixed (2/3 as expected) | 0.0023 | Inconclusive (large gain ruled out) | long |
| 4w |   variant of 4: recent seasons weighted more (descriptive, outside the correction) | 6,080 | +0.0027 | [+0.0008, +0.0045] | 7/16 | n/a | 0.0026 | Descriptive variant (no verdict) | long |
| 5 | Squad value adds to Elo | 4,560 | -0.0006 | [-0.0029, +0.0016] | 5/12 | yes | 0.0032 | Inconclusive (large gain ruled out) | medium |
| 6 | Newly missing key players hurt | 562 | +0.0047 | [-0.0050, +0.0150] | – | mixed (1/2 as expected) | 0.0141 | Inconclusive - re-test, not blind (large gain ruled out) | short |
| 7 | Promoted teams need their own starting rating | 6,080 | +0.0001 | [-0.0003, +0.0005] | 7/16 | yes | 0.0005 | No useful effect | long |
| 8 | Teams with something to play for do better late on | 6,080 | -0.0003 | [-0.0017, +0.0010] | 9/16 | yes | 0.0019 | Inconclusive (large gain ruled out) | long |
| 9 | Short rest hurts | 4,560 | +0.0011 | [-0.0007, +0.0029] | 5/12 | no | 0.0026 | No useful effect | medium |
| 10 | Distance helps home team; derbies reduce home advantage | 4,560 | +0.0002 | [-0.0004, +0.0007] | 5/12 | yes | 0.0008 | No useful effect | medium |
| 11 | Some referees increase home advantage | 6,080 | +0.0003 | [-0.0003, +0.0008] | 7/16 | no | 0.0008 | No useful effect | long |
| 12 | FA Cup elimination affects league results | 4,560 | +0.0014 | [-0.0003, +0.0030] | 4/12 | n/a | 0.0024 | No useful effect | medium |
| 13 | A new manager improves results | 4,560 | +0.0023 | [+0.0010, +0.0036] | 3/12 | yes | 0.0019 | Harmful | medium |
| 14 | Streaks matter beyond strength | 6,080 | +0.0000 | [-0.0006, +0.0006] | 7/16 | no | 0.0009 | No useful effect | long |
| 15 | Possession predicts wins once strength is known | 570 | +0.0015 | [-0.0063, +0.0098] | – | no | 0.0115 | Inconclusive - re-test, not blind | short |
| 16 | Head-to-head matters beyond strength | 6,080 | +0.0003 | [-0.0004, +0.0011] | 7/16 | no | 0.0010 | No useful effect | long |

## Details per tested hypothesis

| # | Baseline | Added | RPS change | XGBoost log loss change [95%] | Agrees with LogReg? | p (two-sided) | BH-significant |
|---|---|---|---|---|---|---|---|
| 1 | league position difference + shrunk points per game difference + home advantage (constant) | tuned pre-match Elo difference + home advantage (constant); candidate replaces the baseline columns | -0.00215 | -0.0160 [-0.0210, -0.0109] | yes | 0.0016 | yes |
| 2a | tuned Elo difference + EWM goals for/against (both teams) + home advantage | adds EWM shots and shots on target, for and against, for both teams (half-life 6 matches, 3 pseudo-matches shrinkage) | -0.00196 | -0.0033 [-0.0061, -0.0005] | yes | 0.0018 | yes |
| 2b | long model's probabilities (log) + EWM goals, shots and shots on target (the H2a features) | adds EWM xG and non-penalty xG for and against, both teams (half-life 6 matches, 3 pseudo-matches shrinkage) | -0.00024 | – | n/a | 0.8514 | no |
| 3 | long model's probabilities (log), refitted | home minus away mean value of the confirmed starting XI (attack: xG+xA per 90; defence: tackles, interceptions, clearances, blocks per 90 relative to position) | -0.00018 | – | n/a | 0.9004 | no |
| 4 | tuned Elo difference + a constant home advantage | league-wide home advantage as a decayed average of past home-minus-away goals and points (half-life 3 seasons), plus flags for matches played without crowds and with reduced crowds (rule in `crowd.py`, 15 listed matches cited in `data/crowd_exceptions.csv`) | +0.00005 | +0.0044 [+0.0021, +0.0066] | NO: differs | 0.8942 | no |
| 4w | tuned Elo difference, all training seasons weighted equally | same model trained with weights 0.5^(age in seasons / 3); descriptive variant of hypothesis 4, outside the correction | +0.00091 | – | n/a | 0.0066 | no |
| 5 | the long model's out-of-sample probabilities (log), recalibrated | log summed market value of the 20 most valuable squad members (valuation dated before the match; squad from earlier lineups and transfers), home minus away; for testing only (data ends mid-2026) | -0.00028 | – | n/a | 0.5720 | no |
| 6 | long model's probabilities (log), refitted | attack and defence value of last-5-XI players who are absent (confirmed XI or availability snapshot), weighted by minutes share, home minus away | +0.00039 | – | n/a | 0.3472 | no |
| 7 | tuned Elo with one constant promoted prior | learned promoted prior (mean end-of-season rating of earlier promoted teams) fading over 19 matches | +0.00002 | +0.0001 [-0.0010, +0.0012] | yes | 0.7286 | no |
| 8 | tuned Elo difference + home advantage | flag per team: any of title / top 4 / relegation still open (last 80 matches of the season) | -0.00009 | -0.0001 [-0.0015, +0.0014] | yes | 0.6078 | no |
| 9 | the long model's out-of-sample probabilities (log), recalibrated | rest days since the previous match in any competition (cap 14), home minus away, and flags for 3 days or fewer; EFL Cup dates from Wikipedia | +0.00036 | – | n/a | 0.2344 | no |
| 10 | the long model's out-of-sample probabilities (log), recalibrated | distance (100 km) from the away club's own ground to the ground used, and a derby flag (15 km or less); grounds from data/stadiums.csv | +0.00000 | – | n/a | 0.5874 | no |
| 11 | tuned Elo difference + home advantage | referee's past mean (actual - Elo-expected) home score, shrunk by 30 pseudo-matches; caveat: assumes the referee is known before kickoff | +0.00008 | +0.0022 [+0.0004, +0.0040] | NO: differs | 0.3552 | no |
| 12 | the long model's out-of-sample probabilities (log), recalibrated | home and away flags: knocked out of the FA Cup in the last 14 days; knocked out earlier this season. Date = the match that actually decided the tie | +0.00046 | – | n/a | 0.1118 | no |
| 13 | the long model's out-of-sample probabilities (log), recalibrated | flags for a new permanent manager in his first 6 matches in charge and for caretaker managers (separate group; caretakers from the cited Wikipedia 'Managerial changes' tables), home and away | +0.00067 | – | n/a | 0.0002 | yes |
| 14 | tuned Elo difference + home advantage | actual minus Elo-expected score over the last 5 matches, home minus away | -0.00002 | +0.0007 [-0.0009, +0.0023] | yes | 0.9744 | no |
| 15 | long model's probabilities (log), refitted | EWM possession (half-life 6 matches), home minus away | +0.00044 | – | n/a | 0.7096 | no |
| 16 | tuned Elo difference + home advantage | last 6 meetings: actual minus Elo-expected score for the home side, shrunk with 6 pseudo-meetings | +0.00008 | +0.0010 [-0.0006, +0.0027] | yes | 0.3520 | no |

### Descriptive subsets (not used for verdicts)

| # | Subset | Matches | Log loss change | 95% interval |
|---|---|---|---|---|
| 7 | promoted team in its first 19 matches | 864 | +0.0010 | [-0.0015, +0.0035] |

## Re-tests (short design, 2024/25 gameweek 20 to 2025/26): not blind

These four use the same 2024/25-2025/26 matches I examined in earlier experiments, so a repeat is not independent confirmation. Earlier result next to the new one:

- **2b** (570 matches, new result +0.0010 [-0.0097, +0.0113]). Re-test, not blind. Earlier, on 622 matches (2025/26 + part of 2024/25): stack + xG difference only -0.0028 [-0.0111, +0.0051] (reports/xg_experiment.md). Different feature set, same matches, so not independent.
- **3** (562 matches, new result -0.0003 [-0.0074, +0.0072]). Re-test, not blind. Earlier, on 607 matches: lineup-mode team news (expected-XI difference, injuries) +0.0359 [+0.0179, +0.0546] vs control, 'clearly hurts' (reports/teamnews_eval.md). Different feature construction, same matches.
- **6** (562 matches, new result +0.0047 [-0.0050, +0.0150]). Re-test, not blind. Earlier, on 607 matches: early-mode team news (injuries/suspensions) +0.0221 [+0.0102, +0.0349] vs control, 'clearly hurts' (reports/teamnews_eval.md). Different feature construction, same matches.
- **15** (570 matches, new result +0.0015 [-0.0063, +0.0098]). Re-test, not blind. Earlier, on 622 matches: stack + possession/xG/big chances/box/defensive actions (bundle) +0.0010 [-0.0143, +0.0155] (reports/xg_experiment.md). Different feature set, same matches.

## Elo re-estimation (baseline for every long test)

Parameters per fold, chosen only from earlier seasons. `tuned_minus_reference` = validation log loss of the tuned Elo minus the reference (20, 65, 0.75, 1410) on that season; negative = tuned is better.

|   fold |   K |   hfa |   keep |   prior |   val_ll_tuned |   val_ll_reference |   tuned_minus_reference |
|-------:|----:|------:|-------:|--------:|---------------:|-------------------:|------------------------:|
|   2010 |  15 |    70 |   1    |    1400 |         1.0249 |             1.0235 |                  0.0014 |
|   2011 |  15 |    50 |   1    |    1400 |         0.9945 |             0.9957 |                 -0.0012 |
|   2012 |  15 |    10 |   1    |    1400 |         0.9735 |             0.9818 |                 -0.0083 |
|   2013 |  15 |     0 |   1    |    1440 |         0.9469 |             0.947  |                 -0.0001 |
|   2014 |  10 |     0 |   0.9  |    1440 |         0.9895 |             0.9952 |                 -0.0057 |
|   2015 |  10 |     0 |   0.9  |    1440 |         1.0472 |             1.0346 |                  0.0125 |
|   2016 |  15 |     0 |   0.95 |    1400 |         0.9294 |             0.9361 |                 -0.0067 |
|   2017 |  10 |     0 |   0.9  |    1440 |         0.9599 |             0.9615 |                 -0.0015 |
|   2018 |  10 |     0 |   0.9  |    1440 |         0.9105 |             0.9144 |                 -0.0038 |
|   2019 |  15 |     0 |   0.95 |    1440 |         0.9764 |             0.9785 |                 -0.0021 |
|   2020 |  10 |     0 |   0.9  |    1440 |         1.0479 |             1.0492 |                 -0.0014 |
|   2021 |  10 |     0 |   0.9  |    1440 |         0.9568 |             0.964  |                 -0.0072 |
|   2022 |  10 |     0 |   0.9  |    1440 |         0.9838 |             0.9702 |                  0.0136 |
|   2023 |  15 |     0 |   0.95 |    1440 |         0.9271 |             0.9328 |                 -0.0057 |
|   2024 |  15 |     0 |   0.95 |    1440 |         0.9982 |             0.9926 |                  0.0056 |
|   2025 |  15 |    10 |   0.95 |    1400 |         1.0277 |             1.0267 |                  0.001  |

Mean tuned minus reference over folds: -0.0006; folds where tuned was better: 11/16.
