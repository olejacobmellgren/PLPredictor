# Hypothesis testing: plan and data check (Stage 1)

Status: **decisions from the user logged in section 7 (2026-12-20), before any hypothesis test was run.** Sections 0-6 are the original draft; where section 7 differs, section 7 wins. Written before any hypothesis result exists; it is the pre-registration. Changes after results are seen go in a separate "Exploratory" section of `hypotheses.md`, never here.

## 0. Decisions needed from you before Stage 2

1. **2026/27 is not untouched.** The one-shot final test already ran on 2026-12-20 (lock file `models/final_test_done.json`: 155 matches, data up to 2026-12-19), the dashboard has shown those results, and the main model's numbers on them are known. A Stage 5 on those same 155 matches would not be a clean test. Proposal: Stage 5 reports **only matches played after the lock (from 2026-12-20)** as the headline, and shows the 155 already-seen matches separately, labelled "previously seen, not evidence". This needs waiting for more matches before Stage 5; there are 225 left in the season. Alternative: run Stage 5 on all 2026/27 with that caveat. Which one?
2. **Elo constants.** K=20, home edge 65, 25% season regression and the promoted prior 1410 are fixed constants in `src/config.py` with no recorded tuning. To follow "tune only inside the training data", I propose re-estimating them per fold from a small grid on the training seasons for the baseline (and for Hypothesis 7, learning the promoted rating the same way). If you prefer to treat them as fixed priors, the 1410 prior must still be re-learned for Hypothesis 7. Approve per-fold tuning?
3. **Sources for the five "Not tested" hypotheses** (section 2). I won't scrape or type in values from memory. Say which sources you approve, or leave them Not tested.
4. **Hypothesis 4, crowd flag.** I can only build it from a date rule I'd have to take from public record (matches behind closed doors from the 2020-06-17 restart until some fans returned in spring 2021). I'd write the exact dates and the source into the config for you to check. Do you want me to propose the dates, or supply them?
5. **Hypothesis 11, referee.** The data has the referee for every match, but not when the appointment was announced. I can run it flagged "assumes the referee is known before kickoff (usually announced the week before)", or mark it Not tested. Which?
6. **"No useful effect" will be hard to reach.** It requires a 95% interval that rules out an improvement above 0.001 log loss, i.e. a half-width under about 0.001. With ~570 short-history matches the half-width is around 0.01, so **short tests can only come out Supported, Harmful or Inconclusive**. Even with 6,080 long-history matches it is reachable only for features with little noise. I'll report the width for every test. Keep 0.001 (my recommendation, it is what you specified) or set a different number **now**?
7. **Overlap with earlier work.** Hypotheses 2b, 3, 6 and 15 use the same 2024/25–2025/26 data I already examined in the earlier xG/possession and team-news experiments (earlier results: xG difference -0.003 [-0.011, +0.005]; possession/xG bundle +0.001; team news +0.022 early, +0.036 lineup, i.e. worse). These re-tests are pre-specified but not blind. I'll say so in the table. Fine?

## 1. What the data can test

Counts are finished matches usable as validation targets. Long validation = seasons 2010/11–2025/26 (16 × 380 = **6,080** matches), each predicted from all earlier seasons back to 2000/01. Short = 2024/25 from gameweek 20 plus 2025/26 = **570** matches (2024/25 GW1–19 is the warm-up). 2026/27 is excluded everywhere until Stage 5.

| # | Hypothesis | Status | Matches | Data and what's missing |
|---|---|---|---|---|
| 1 | Elo vs position/points | Testable | 6,080 | DataHub results, 2000/01+ |
| 2a | Shots vs goals | Testable | 6,080 | Shots, shots on target: 99–100% coverage every season (`matches.csv`) |
| 2b | xG vs shots | Testable | 570 | FPL Core Insights xG and non-penalty xG, 2024/25+ |
| 3 | Starting-XI quality | Testable | ~570 (lineup mode) | FPL player-match stats and lineups, 2024/25+; reuses the player-value model in `src/teamnews.py` |
| 4 | Home advantage over time | Testable after your decision 4 | 6,080 | Results; crowd flag needs the date rule |
| 5 | Squad value | **Not tested** | – | No dated squad values. Needed: market values with a date before each match, for each club and season. Exploratory proxy possible: FPL price (`now_cost`, per gameweek, 2024/25+) |
| 6 | Newly missing key players | Testable | ~570 | Same player data as 3 |
| 7 | Promoted-team starting rating | Testable | 6,080 | Results (promotion = not in the previous season's league) |
| 8 | Something to play for | Testable | 6,080 | Results → standings |
| 9 | Short rest | **Not tested** | – | The FPL data only contains league fixtures (`tournament` = `prem` for 100% of rows in 2025/26 and 2026/27, nothing for 2024/25). Needed: dates of FA Cup, League Cup, Europe for 2000/01+ |
| 10 | Distance and derbies | **Not tested** | – | No stadium coordinates. Needed: ground location for each club in each season (clubs have moved grounds) |
| 11 | Referee | Testable after your decision 5 | 6,080 | Referee is present for every match; appointment date unknown |
| 12 | FA Cup elimination | **Not tested** | – | No cup results |
| 13 | New manager | **Not tested** | – | No manager appointment dates |
| 14 | Streaks | Testable | 6,080 | Results |
| 15 | Possession | Testable | 570 | FPL possession, 2024/25+ |
| 16 | Head-to-head | Testable | 6,080 | Results |

Twelve are testable (two pending a decision), five are Not tested until a source is approved. Hypothesis 9 has no league-only fallback because you said league dates alone give wrong rest days; the model's current rest-days feature (league only) is left as is.

## 2. Exact feature definitions

All features for a match on date D use only matches dated **before** D (same-day matches excluded) and information published before kickoff. "Home minus away" differences unless stated. Every feature gets a leakage test (section 5) before it is used.

- **Baseline Elo (H1 and others):** pre-match Elo difference including the home edge, from `src/features.py`, constants as per decision 2. All baselines include a league-wide home-advantage term (a constant, except H4).
- **H1 position/points baseline:** league position and points per game before the match, within the current season. Before a team's first match: last season's final position/ppg for returning teams; the promoted-team average for promoted teams. Position difference, ppg difference, home advantage constant. Compared with Elo difference + the same constant, on identical matches.
- **H2a:** exponentially weighted (half-life 6 matches, set in config, not tuned on validation) shots for, shots against, shots on target for and against, per team, venue-agnostic, shrunk toward the league average with 3 pseudo-matches (the existing `SHRINK_K`). Baseline: Elo + home advantage + EWM goals for/against with the same half-life and shrinkage.
- **H2b:** same construction using xG for/against and non-penalty xG for/against; baseline is the H2a model.
- **H3:** for each side's starting XI, the mean over the 11 players of the player value from the existing team-news value model (per-90 attacking and defensive contribution from earlier matches only, shrunk toward the position average with 5 pseudo-90s `TN_VALUE_SHRINK_M`). Features: home minus away XI attack value, and defence value. Lineup mode only, so training and testing use only matches with a known XI.
- **H4:** league-wide home advantage = time-decayed average (half-life 3 seasons, config) of (home goals − away goals) and home points over past matches; plus a flag for matches played without crowds (rule per decision 4). Compared with the baseline's static home-advantage constant. The hypothesis also says recent seasons should count more: tested by the decay, and by a variant that trains with time-decayed sample weights.
- **H5:** not tested. (Exploratory proxy, only if you ask: log ratio of summed FPL prices of the squad from the previous gameweek; interaction with matches played.)
- **H6:** for each team, attack value and defence value of players in its last 5 starting XIs (average share of minutes) who are **absent** from the current availability (injured/suspended, using FPL row N−1, GW1 never used, 2025/26 GW1 discarded) or from the lineup in lineup mode. Features: newly-missing attack value and defence value, home minus away.
- **H7:** promoted team (not in the previous season's top flight) gets a starting Elo equal to the mean end-of-first-season Elo of earlier promoted teams, estimated only from seasons before the fold, with its weight fading over the first 19 matches (config). Compared old vs new Elo construction directly.
- **H8:** only in rounds 31-38 (last 8 of 38). From the points table before the match, for team T let max_T = points + 3 × matches left. A = number of other teams with points strictly above max_T (they finish above T even if T wins every remaining match); B = number of other teams whose max points are at least T's current points (they can finish above or level with T even if T loses every remaining match). T's final rank must lie in [A+1, B+1] (ties count as still open; goal difference ignored). A zone is **open** for T if that range overlaps the zone's ranks but does not lie entirely inside it. Zones: title = rank 1, top 4 = ranks 1-4, relegation = ranks 18-20. Flag = 1 if any zone is open for T, else 0 (rounds 1-30: flag = 1 for everyone, so the feature only varies late in the season). Features: home flag, away flag. The rule is fixed here, not tuned, and unit-tested against hand-worked tables.
- **H9:** not tested.
- **H10:** not tested.
- **H11:** referee's past home-win points per match minus Elo-expected, over the referee's previous matches in the training window, shrunk by 30 pseudo-matches toward 0 (config). Unknown/new referees get 0.
- **H12, H13:** not tested.
- **H14:** actual minus Elo-expected points over the last 5 matches (expected points = 3·pH + pD from the baseline Elo + home-advantage logistic model, fitted only on earlier seasons), home minus away.
- **H15:** EWM possession (same half-life and shrinkage as H2a), home minus away.
- **H16:** for the last 6 meetings (either venue, before D), mean of actual minus Elo-expected points for the home team's side, shrunk toward 0 with 6 pseudo-meetings.

## 3. Validation design

- **Long:** for each season S from 2010/11 to 2025/26, fit on all seasons before S (from 2000/01), predict S. Baseline and candidate model fitted on the same data. All hyperparameters (regularisation, Elo constants if decision 2 is yes) tuned only inside the training seasons using an inner time-ordered split. Primary model: multinomial logistic regression. The long tests are repeated with XGBoost (shallow, early-stopped on the last training season) and any disagreement is reported.
- **Short:** walk forward by gameweek from 2024/25 GW20 through the end of 2025/26. Starting point: the long-history model's probabilities (from the long fold for that season; its log-odds enter as a fixed offset). The new features enter a small L2-regularised logistic regression refitted before each gameweek using only earlier gameweeks. Regularisation fixed in config, not tuned on the test window.
- All comparisons are on identical matches (rows with a missing feature are dropped from both sides).

## 4. Measurement and verdicts

- Main metric: change in log loss, candidate minus baseline (negative = better). Also the ranked probability score.
- Paired bootstrap 95% interval (10,000 resamples, whole match rounds resampled together; seed in config).
- Reported per test: direction of the coefficient and whether it matches the hypothesis, n, number of seasons improved (long only), and the **smallest detectable effect** = 2.8 × the bootstrap standard error of the paired difference (80% power, two-sided 5%).
- Benjamini-Hochberg at 10% across all hypotheses that were actually tested (Not tested ones excluded); adjusted p-values from the bootstrap distribution of the paired difference.
- Verdicts exactly as you specified: **Supported** (interval entirely below 0 + passes the correction + long tests improve ≥ 60% of seasons), **Harmful** (entirely above 0), **No useful effect** (interval rules out an improvement larger than 0.001), **Inconclusive** (everything else, never called "no effect").
- A huge jump (> 0.02 log loss) triggers a leakage investigation before reporting.

## 5. Code layout and checks

- `src/hypotheses/` with one small module per hypothesis (`h01.py` … `h16.py`) sharing a base interface (`build_features(history, matches)`, `baseline_columns`, `candidate_columns`, `window` = long/short), plus `core.py` (walk-forward runner, bootstrap, verdicts). Thresholds and seeds in `src/config.py`.
- `python -m src.hypotheses --id 4`, `--all`, `--report`; outputs `reports/hypotheses.md`, `reports/hypotheses.csv` and a forest chart `reports/hypotheses.png`.
- **Leakage tests for every new feature,** extending `tests/test_leakage.py`: (a) change the match's own result and stats: its features must not move; (b) change all later matches: earlier features must not move; (c) truncated-history equivalence. Plus a mutation check that a deliberately leaked feature (e.g. the match's own result) makes the test fail.
- **Sanity checks in the test suite:** a random-noise feature must never come out Supported (run over many seeds, false-support rate near the corrected level), and a deliberately leaked feature must trigger the leakage test.
- 2026/27 stays hidden: the loaders keep excluding it, with a test that fails if any hypothesis code reads it before Stage 5.

## 6. Stages after your approval

2 long tests (1, 2a, 4, 7, 8, 11, 14, 16) → 3 short tests (2b, 3, 6, 15; plus any approved source) → 4 build and freeze the improved model (`reports/final_model.md`), stop → 5 final test (per decision 1), stop → 6 deployment as a new model version; the old version and all old predictions stay untouched.

Note: your Stage 2 list includes 10; it can only run if you approve a stadium source (decision 3).

## 7. Decisions and changes made before any test was run (logged 2026-12-20)

Nothing below was decided after seeing a hypothesis result. No hypothesis test existed at this point.

### 7.1 Decisions from the user
1. **Final test (replaces Stage 5 and Stage 6 wording).**
   - Headline = only 2026/27 matches whose `match_id` is **not** among the 155 in `reports/final_test_predictions.csv`. The 155 are shown separately as "previously seen", never combined.
   - Stage 5 runs **once, after the last 2026/27 match**, not early because results look good or bad.
   - Until then the old model and the frozen improved model both predict every match; both are saved before kickoff, the old model stays the official prediction, and the dashboard does not compare their scores.
   - Matches played after the improved model was frozen are reported separately (strictest evidence).
   - No switch to the improved model before Stage 5.
2. **Elo is re-estimated** (details 7.3). K=20, 65, 0.75, 1410 stay as the reference; the difference is reported. The tuned version is the baseline for every hypothesis.
3. **Sources.** Main: Transfermarkt datasets (github.com/dcaribou/transfermarkt-datasets, CC0, published download, no scraping). A coverage report per table and season comes first; the long design is not assumed. H5 squad value is for testing only (data ends mid-2026, so it cannot enter the live model or Stage 5 without a current source). H9: FA Cup and Europe from the dataset; EFL Cup dates from a citable source, else league matches within 4 days of an EFL Cup round are excluded and that is stated. H10: stadium coordinates and move dates from Wikidata/Wikipedia, table shown before use. H12: FA Cup elimination from `games`, with replays and shootouts checked. H13: manager names in `games`, names spell-checked, caretakers a separate group, count starts at first match in charge. A supported 9/12/13 feature enters the live model only if there is a reliable way to keep it updated in 2026/27.
4. **Crowd dates (H4)** proposed by me, checked by the user, with three levels none / reduced / normal (section 8 when produced). Not run until the user has confirmed.
5. **Referee (H11):** run with the caveat "assumes the appointment is known before kickoff"; for live use the appointment must be fetched before kickoff.
6. **Threshold stays 0.001.** One descriptive label is added: under Inconclusive, "**Inconclusive, large gain ruled out**" when the 95% interval's lower bound is above -0.005 (so an improvement bigger than 0.005 is excluded). It never counts as support and never changes which features are kept.
7. **Re-tests (2b, 3, 6, 15):** labelled "Re-test, not blind", with the earlier result shown next to the new one. They use the same matches, so a repeat is not independent confirmation. Every earlier variant tried on this data is listed in 7.5 and enters the multiple-testing correction where a p-value exists. If one is Supported it goes into the experimental model only until it holds on new matches. A feature identical to an earlier one is not re-run; the earlier result is carried over.

### 7.2 Definitions made precise (before testing)
- **Rounds for the bootstrap.** Gameweek numbers exist only from 2024/25. For 2000/01-2023/24, a "round" is each consecutive block of 10 matches in date order within a season (a 380-match season gives 38 blocks). From 2024/25 the real gameweek is used. Rounds are resampled whole, pooled across seasons.
- **p-values.** Two-sided bootstrap p = 2 × min(share of resampled mean differences ≥ 0, share ≤ 0), at least 1/10,000. Benjamini-Hochberg at 10% over all tested hypotheses (and over the earlier re-test variants that have a p-value) is applied at report time.
- **Verdict order:** Harmful (interval above 0) → Supported (interval below 0, BH-significant, and for long tests ≥ 60% of seasons improved) → No useful effect (lower bound > -0.001) → Inconclusive (with the "large gain ruled out" label when lower bound > -0.005).
- **Streak, referee and head-to-head residuals (H11, H14, H16) use Elo score units**, not points: residual = actual score (1 / 0.5 / 0) minus the Elo expectation E of that match. Reason: the earlier draft used expected points from a fitted logistic model, which would use later training matches to fit the model that scores earlier ones, a look-ahead within the training data that the strict leakage test would (rightly) flag. E depends only on past matches. This is a scale change only (points = 3/1/0 vs 1/0.5/0); recorded here before any test.
- **H7 exact rule.** Baseline: promoted/returning teams start at the tuned constant prior. Candidate: promoted teams start at P_learned = mean end-of-first-season rating of all earlier promoted teams (computed sequentially, only past seasons; before the first such observation the baseline prior is used). During a promoted team's first 19 league matches, n = matches played this season, the rating used for prediction is (1 - n/19) × P_learned + (n/19) × R, where R is the running Elo that starts at P_learned and updates normally. After 19 matches, R is used. Every other part of Elo is identical. All matches are in the test set; the subset with a promoted team in its first 19 matches is shown as a descriptive extra, not a verdict.
- **H8** unchanged from section 2. **H1** position/points baseline vs the tuned-Elo model on identical matches.

### 7.3 Elo re-estimation (applies to every hypothesis)
- For fold season S, parameters are chosen only from seasons before S, by grid search minimising the pooled log loss, over seasons 2002/03 to S-1, of a multinomial logistic regression on the pre-match Elo difference, with the Elo run from 2000/01 using those parameters.
- Grid: K in {10, 15, 20, 30}, home edge in {40, 55, 65, 80}, season carry-over in {0.6, 0.75, 0.9}, promoted prior in {1350, 1380, 1410, 1440}. The goal-difference multiplier is kept as in the existing code.
- The selected parameters per fold are saved to `reports/hypotheses/elo_params.csv` together with the log-loss difference to the reference (20, 65, 0.75, 1410) on season S.
- **Check that the new engine is right:** with the reference parameters it must reproduce the existing `h_elo`/`a_elo` in `features.csv` for every match (test).
- Baseline model for long tests: multinomial logistic regression on the tuned pre-match Elo difference plus the baseline columns named per hypothesis. A constant home edge and a constant promoted prior (H4 and H7 relax these, respectively). Regularisation C is chosen from {0.001, 0.003, 0.01, 0.03, 0.1, 1} by training on seasons before S-2 and validating on S-2 and S-1, then refitting on all seasons before S; baseline and candidate tune C independently.
- Training rows start at 2002/03 (Elo burn-in 2000/01-2001/02), as in the existing pipeline.

### 7.4 Order of work
Stage 2 starts with the hypotheses that need no new data: 1, 2a, 7, 8, 11, 14, 16. Hypotheses 4, 5, 9, 10, 12 and 13 wait for the coverage report, stadium table and crowd dates to be shown and confirmed.

### 7.5 Earlier variants tried on 2024/25-2026/27 data (for H2b, H3, H6, H15 and the correction)
All were evaluated with bootstrap intervals only, without p-values, so they cannot enter the BH correction; they are listed so the number of looks is visible.
- `reports/xg_experiment.md` (622 matches, 2025/26): V1 control stack, V2 stack + possession/xG/big chances/box/defensive actions, V3 stack + xG difference only, D1 and D2 direct small-data LR, and the C grid (0.03, 0.1, 0.3) for V2.
- `reports/teamnews_eval.md` (607 matches): early-mode team news, lineup-mode team news, lineup features only, control refit.
- `reports/selection_2025_26.md` (380 matches): XGBoost variants and calibration, used to pick the deployed model.
- The one-shot final test on the 155 2026/27 matches (already used).

### 7.6 Elo search widened (logged before any hypothesis test)
The first tuning run (fold 2010, grid of section 7.3) returned values on the edge of the grid for all four parameters (K=10, home edge 40, carry-over 0.9, prior 1440), meaning the grid, not the data, was limiting the baseline. Only Elo tuning had been run; no hypothesis test existed. The search is now a coordinate descent from the reference values (20, 65, 0.75, 1410) over wider ranges: K {3, 5, 7.5, 10, 15, 20, 30, 40}, home edge {20, 30, 40, 50, 60, 70, 80, 100}, carry-over {0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0}, prior {1300, 1350, 1400, 1440, 1480, 1500}, up to 5 passes, same objective (pooled log loss on seasons before the fold). Boundary values reached are reported in `elo_params.csv`.
Second widening, same day and still before any hypothesis test: the 2025 fold returned home edge 20 (the lower edge), so 0 and 10 were added to the home-edge list. The tuned parameters did not beat the reference out of sample in the two folds tried (+0.0014 and +0.0011 log loss on the validation season); that is reported per fold in `elo_params.csv` and the tuned version is used as the baseline regardless, as decided.

## 8. Decisions and definitions fixed before running hypotheses 4, 12 and 13 (logged 2026-12-20, second round; no result of these tests existed yet)

### 8.1 User decisions of the second round
1. **Crowd rule approved** once the December list was reconciled; three levels none / reduced / normal; date periods are the rule, attendance is only a check. The reconciled list has **15** matches, not my earlier 14: Arsenal v Burnley (13 Dec 2020) is the one my first list missed, because Transfermarkt has no attendance for it; Wikipedia's Burnley season article gives 2,000 and cites premierleague.com/match/59006. All 15 are in `data/crowd_exceptions.csv` with sources. A scan of all 20 clubs' 2020/21 Wikipedia season articles found no other league match with a crowd between 17 Jun 2020 and 16 May 2021 (the other non-zero attendances in that window are cup finals, European ties, one pre-season friendly).
2. **Stadiums:** use the Transfermarkt `stadium` column, after a check that it is the ground used that day; one CSV row per ground with a Wikipedia source; show the CSV before H10 is run. Result and the three corrected rows: `reports/stadium_check.md`.
3. **12-fold design approved** for 5, 9, 12 and 13 (section 8.2). Extra rules: **5:** squad = earlier lineups plus transfers dated before the match, departed players removed, never the current club, coverage reported separately for rounds 1-5 and promoted teams, shown before running if below 90%; **9:** Europe incl. qualifiers and the Community Shield, rest capped at 14 days, a team's first match of the season counts as fully rested; **12:** date of the match that decided the tie, clubs counted from the round they entered; **13:** number of manager changes reported, caretakers from a cited source, not from tenure.
4. **EFL Cup dates from Wikipedia, table first** (`reports/efl_cup_table.md`); H9 waits for it to be seen.
5. **Aliases:** all 28 added to `data/team_names.csv`; `data/transfermarkt_clubs.csv` maps each Transfermarkt `club_id` to one of our teams, one-to-one, and unknown ids raise.
6. **Date check done first:** all 5,320 league matches (2012/13-2025/26) have the same date and score as DataHub (0 differences, 0 swapped day/month). Cup dates fall in the right season window (the only exceptions are the COVID-delayed 2019/20 finals in August 2020) and on the expected weekdays.

### 8.2 The medium design as implemented (`src/hypotheses/medium.py`)
- **Offset.** For every match of 2012/13-2025/26, the long model's probabilities from the fold of its own season: tuned Elo (parameters chosen on seasons before that season) and a logistic regression fitted on earlier seasons only. So the offset is out-of-sample for every row, including the 2012/13 and 2013/14 training rows.
- **Folds** S = 2014/15 ... 2025/26 (12 folds, 4,560 matches). Baseline: regularised logistic regression on the three log-probabilities. Candidate: the same plus the hypothesis' features. Both fitted on 2012/13 .. S-1. C from {0.001 ... 1} chosen by training on 2012/13 .. S-2 and validating on S-1 (a single validation season, because only two seasons exist before the first fold). Rows with a missing feature are dropped for both models.
- **Verdicts:** the same rules and the same Benjamini-Hochberg correction as the long tests. 60% of seasons means 8 of 12. The XGBoost robustness check is **not** run in the medium design (too little data for a second model class).

### 8.3 Definitions
- **H4 (long design; needs no external data).** Candidate adds to the tuned Elo difference: `ha_goal` and `ha_pts` (league-wide mean home-minus-away goals / points of all earlier matches, decayed with a half-life of 3 seasons by date) and two flags `crowd_none`, `crowd_red` from the rule in `crowd.py`. Baseline: Elo difference with the constant home advantage. Descriptive variant **4w** (outside the correction): the baseline model trained with weights 0.5^(age in seasons / 3), compared with the unweighted baseline.
- **H12 (medium).** Per side: `fa_rec` = knocked out of the FA Cup in the 14 days before the league match, `fa_past` = knocked out earlier the same season. Date = the match that decided the tie (the last match between the two clubs in that round, replays included, a shootout is stored as the shootout score; cross-checked against the winner appearing in a later round: 3 disagreements, all non-Premier-League ties or the unfinished 2025/26 semi-final/final). Clubs count only from the round they entered. **Known gap:** the 2025/26 final is not in the dataset, so its loser has no elimination event (one club's last league matches carry fa_rec = 0).
- **H13 (medium).** Per side: `nm` = a permanent manager in his first 6 matches in charge (count starts at his first match, including a caretaker phase for managers made permanent), `ct` = caretaker or interim manager. Spells whose start lies outside our data (a club's first season in the data, return after relegation) are never "new". Names are spell-checked (one near-duplicate pair, Solskjaer/Solskjær, same person; a dagger and "Sir" are stripped). Caretakers come only from the cited "Managerial changes" tables of each season's Wikipedia Premier League article (incoming cell marked caretaker/interim, an "End of caretaker spell" row, or a note saying the person was first appointed as caretaker, with the permanent date), never from tenure; a label lasts at most to the end of the season of appointment or the permanent date the source gives. Unflagged short spells are listed, not reclassified.
- **H5 (medium), definition fixed, not run:** squad of a club on a date = players whose latest earlier event (lineup appearance within 730 days, or transfer arrival) is at that club; value = latest valuation dated before the match (at most 730 days old); feature = log of the summed value of the 20 most valuable players, home minus away. Coverage first (`reports/data_coverage_squads.md`).

### 8.4 Definitions fixed before running 9, 10 and 5 (logged 2026-12-20, after the user approved the EFL Cup table, the stadium CSV and "run 5 as defined"; no result of these tests existed)
- **H9 (medium).** Rest = days since the team's previous match in ANY competition: league, FA Cup, EFL Cup (dates from `data/efl_cup.csv`), Champions League / Europa League / Conference incl. qualifiers, Community Shield (Transfermarkt `games`), capped at 14; no earlier match in that season (or a gap over 14 days) = 14, fully rested. Features: `rest_diff` = home minus away rest, `short_h` / `short_a` = 1 if rest is 3 days or fewer. Only matches dated strictly before the league match count.
- **H10 (medium).** `dist100` = distance in 100 km from the away club's own ground to the ground used (`data/stadiums.csv`, `stadium_check.trips`); `derby` = 1 if that distance is 15 km or less. Both known from the fixture list.
- **H5 (medium), as defined in 8.3.** `sv_diff` = log of the summed latest valuation of the 20 most valuable squad members (home) minus the same (away); a side with fewer than 11 valued squad members makes the match missing (dropped for both models).
- **Execution detail logged before the H5 result existed:** 2012/13 has no valuation older than its matches, so for H5 fold 2014/15 the regularisation split (train before S-1, validate on S-1) is empty. In that case (and only then) C = 0.01 is used for both models. Hypotheses 9 and 10 are unaffected (their splits are never empty).

## 9. Short design: definitions fixed before running 2b, 3 and 6 (logged 2026-12-20)
**Honesty note:** hypothesis 15 was run once (result: +0.0015, no useful effect) *before* this section was written, because I started the code path with it as the smoke test. Its definition is the one in section 2 (EWM possession, half-life 6, 3 pseudo-matches, home minus away) and was not changed afterwards. 2b, 3 and 6 had not been run when this was written.
- **Design (`src/hypotheses/short.py`).** Matches 2024/25 gameweek 20 to 2025/26 gameweek 38 (570 matches; 2026/27 filtered out before anything is loaded). Starting point = the long model's out-of-sample log-probabilities for the match (same offsets as the medium design). Before each gameweek, a logistic regression is refitted on all matches dated strictly earlier (2024/25 gameweeks 1-19 are the warm-up; at least 100 training matches). Regularisation is fixed from `src/config.py` (`STACK_C_MAIN` = 1.0 for the offset, new features' standardised columns scaled by sqrt(`STACK_C_NEWS`/`STACK_C_MAIN`)); nothing is tuned on the test window. Baseline and candidate use identical matches (rows with a missing feature dropped from both). Rounds for the bootstrap = real gameweeks. Verdict rules as before except there is no season-share condition (two seasons). BH is applied over every tested hypothesis including these. XGBoost is not run.
- **2b.** Baseline = offset + the H2a features (EWM goals, shots, shots on target, for and against, both teams, from the long history). Candidate adds EWM xG and non-penalty xG for and against, both teams (FPL Core Insights, same half-life and shrinkage). xG exists from 2024/25 only, so early-2024/25 rows with no earlier xG are dropped.
- **3.** Lineup mode only. Per side, the mean over the 11 confirmed starters of the team-news player value (attack = xG+xA per 90; defence = tackles+interceptions+clearances+blocks per 90 minus the position average, goalkeepers 0; earlier matches only, 5 pseudo-90s shrinkage). Features: home minus away attack and defence. A match needs a confirmed XI for both sides and at least 3 earlier matches with player data per team.
- **6.** Key players = anyone who started at least one of the team's last 5 matches, weighted by his average share of minutes over those 5 (capped at 1). Absent = not in the confirmed XI when the XI is known, otherwise the availability weight from the FPL snapshot of the latest round that ended before kickoff (row N-1; GW1 never used; 2025/26 GW1 discarded). Features: sum of weight x absence x attack value and x defence value, home minus away. Mixed lineup/early basis is intentional (matches follow plan section 2); how many matches use each is reported.
- **Re-test labels.** All four are "Re-test, not blind"; the earlier result is printed next to the new one (`retest_note` in each module). Earlier variants have no p-values, so they do not enter the correction.

## 10. Stage 4 rules, fixed before any candidate model was scored (logged 2026-12-20)
- **What may enter the improved model:** only hypotheses with verdict Supported (1 and 2a at present). Everything else stays out. Hypothesis 1 says an Elo-based model beats position/points; the deployed model is already Elo-based, so it adds nothing to the old model. Hypothesis 2a adds EWM shots and shots on target (both teams, for and against) to goals. The re-estimated (tuned) Elo is the baseline of every test, not a hypothesis; it is evaluated as part of candidate A.
- **Candidates**, all evaluated on the same 16 walk-forward folds 2010/11-2025/26 (each fold fitted on seasons 2002/03 .. S-1; 2026/27 is not loaded):
  - **Old** = the deployed model: average of LogReg (C 0.001, 69 core features) and Poisson+Dixon-Coles (alpha 300), run unchanged.
  - **B** = Old with the 8 H2a shot features added to the LogReg part (Poisson+DC unchanged), averaged as before.
  - **A** = the hypothesis-framework model: tuned Elo difference + EWM goals + EWM shots and shots on target (hypothesis 2a's candidate), regularisation chosen per fold by the usual inner split.
  - **E** = tuned Elo difference only (reference for hypothesis 1's chain, not a candidate).
  - **Avg(Old, A)** = arithmetic mean of the Old and A probabilities.
- **Selection rule:** the candidate with the lowest pooled log loss over the 16 folds among {Old, B, A, Avg(Old, A)}. It replaces Old as the "improved model" only if its paired bootstrap interval for (candidate - Old) lies entirely below 0 over those folds and it improves at least 60% of the seasons; otherwise the answer is "no candidate beats the old model" and the Stage 5 comparison would be Old against itself, which I will say plainly instead of freezing a change that is not supported. The rule uses log loss only (RPS and accuracy are reported). 2025/26 alone is shown as a check because the old model's hyperparameters were chosen on that season.
- **Freeze:** the chosen specification is fitted on seasons 2002/03-2025/26 only (exactly the data of the old final test) with everything fixed (tuned Elo parameters from seasons before 2026, C, seed), saved to `models/improved_model.joblib`, and written to `reports/final_model.md`. No 2026/27 match is predicted or scored at this stage.

## 11. Decision (2026-12-20)
User accepted the Stage 4 outcome: the deployed model stays. Stage 5 and 6 are not run. Short-test re-runs after 2026/27 remain an optional future item.
