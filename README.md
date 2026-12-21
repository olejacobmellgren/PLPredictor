# Premier League match outcome predictor

Predicts home win / draw / away win with calibrated probabilities. Priority: honest probabilities over headline accuracy.

## Setup and commands
```
./setup_env.sh                       # venv + dependencies (+ XGBoost OpenMP workaround on arm64 macOS)
.venv/bin/python -m src.update_data  # download DataHub, football-data (odds), FPL Core Insights
.venv/bin/python -m src.data_report  # data report -> reports/data_report.txt
.venv/bin/python -m src.features     # leak-free features -> data/processed/features.csv
.venv/bin/python -m src.evaluate     # walk-forward 2019/20-2024/25: baselines, LogReg, Poisson+DC, average, bookmaker
.venv/bin/python -m src.selection    # 2025/26: XGBoost, calibration, final model choice
.venv/bin/python -m src.experiments  # possession/xG experiment
.venv/bin/python -m src.teamnews && .venv/bin/python -m src.teamnews_eval   # team-news stage
.venv/bin/python -m src.final_test   # ONE-SHOT test on finished 2026/27 matches (refuses a second run)
.venv/bin/python -m src.train        # retrain on all finished matches
.venv/bin/python -m src.predict --next-round
.venv/bin/python -m src.predict --home "Arsenal" --away "Chelsea"
.venv/bin/python -m src.predict --next-round --lineups xi.csv   # manual CSV (team,player): lineup mode
.venv/bin/python -m pytest
```
All settings live in `src/config.py`; the single team-name mapping is `data/team_names.csv` (unknown names raise).

## What was built and what was found
* **Data**: DataHub 2000/01-2025/26 (26 x 380 matches), FPL Core Insights for 2026/27 results and 2024/25+ detail stats, football-data.co.uk for odds (benchmark only, never a feature). Kaggle was a strict subset of DataHub and is only a cross-check.
* **Features** (69 core): own Elo (K=20, home edge 65, 25% regression between seasons, promoted-team prior), form (5/10/EWM), shots/SOT/conversion/clean sheets, venue form, matchups, shrunk head-to-head, rest, season PPG, promoted flag. Every feature uses strictly earlier dates only.
* **Leakage defence**: tests change a match's own result and stats and check its features do not move; alter all future matches and check the past does not move; truncated-history equivalence; mutation checks proved the tests fail when a leak is injected. 2026/27 is hidden from the loaders until the one-shot final test.
* **Models**: outcome rates, always-home, Elo-only, regularised multinomial LogReg, Poisson + Dixon-Coles, XGBoost (shallow, early-stopped on the latest season), simple average.
* **Chosen**: average of LogReg (C=0.001) and Poisson+DC (alpha=300). No XGBoost (worse), no calibration (no gain), no possession/xG (no clear gain), no team news in probabilities (it hurt).

## Results (log loss, lower is better)
| | walk-forward 2019/20-24/25 (2,280) | 2025/26 (380) | final test 2026/27 (150 with odds) |
|---|---|---|---|
| Outcome rates | 1.0714 | 1.0820 | 1.0894 |
| Elo only | 0.9812 | 1.0267 | 1.0361 |
| **Main model** | **0.9719** | **1.0231** | **1.0368** |
| Bookmaker (margin removed) | 0.9557 | 1.0139 | 1.0417 |

Accuracy: 53.9% walk-forward (bookmaker 55.6%); 2026/27 so far 43.9% (always-home 42.6%). Details, bootstrap intervals, calibration plots and confusion matrices are in `reports/`.

## Dashboard
A local Streamlit app (Plotly charts, SQLite storage). It reuses the existing prediction and feature code and never retrains the model.
```
.venv/bin/python -m src.import_history   # build/refresh data/predictions.db (safe to run any number of times)
.venv/bin/streamlit run app/Home.py      # open http://localhost:8501
```
Pages: **Upcoming** (home), **Match details**, **Results**, **Model performance**, **Teams**, **Table** (with an optional 10,000-run season simulation), **Bets**, **Value**.
- **Value** (`src/value.py`): edge = model probability x odds - 1, flagged at 5% (`VALUE_MIN_EDGE`). Uses the football-data market average by default; Norsk Tipping odds typed in on the page replace it per match (stored as `Norsk Tipping` snapshots in the `odds` table). Display only, never a model input.

- **Database (`data/predictions.db`, git-ignored):** matches, predictions, lineups. Predictions are append-only (the database refuses edits and deletes); every update is a new row. A prediction counts as `live` only if it was created before kickoff. The official prediction for a match is the last live one before kickoff. Earlier ones are kept to show how it changed.
- **Live vs backtest:** old matches are filled with walk-forward backtests (a model trained only on earlier seasons), labelled `backtest`. Pages make you pick one; the two are never added together. "Too early to judge" shows below 50 live matches.
- **Hit** = the most likely outcome happened. Hit rate, log loss and n are always shown together.
- **Update now** (sidebar) runs `src.update_job`: results/odds/FPL download, data rebuild, features, sync, then `predict --next-round`. A lock file stops two runs at once; if a step fails the last good data stays. `python -m src.predict --watch` writes to the same database. Only the update and `predict` ever call the lineup API; opening a page reads the database only.
- **Thresholds** (labels, stale hours, minimum matches) are in `src/config.py`.
- Missing data is left out, not filled in: no lineups stored yet means the page says so; absences and reasons appear only if stored with the prediction (the early imported rows have none).
- Limits: the driver chart explains only the logistic-regression half of the model; the simulation uses today's ratings for every remaining match and ignores injuries, so treat it as rough.

## Hypothesis testing (model-improvement study)
Seventeen ideas were tested with leakage tests, a paired bootstrap over whole rounds and Benjamini-Hochberg correction. Outcome: no candidate beat the deployed model, which is unchanged. Start with `reports/hypotheses_summary.md`; full results in `reports/hypotheses.md`, the pre-registered plan and decision log in `reports/hypothesis_plan.md`, the Stage 4 comparison in `reports/final_model.md`.
- Run one hypothesis: `python -m src.hypotheses --id 5`; all: `--all`; rebuild the report: `--report`.
- Stage 4 comparison: `python -m src.stage4`.
- Code is in `src/hypotheses/`; 2026/27 data is hidden from all of it.

## My bets page
`app/pages/6_Bets.py` lets you log bets you placed, single or combo (one stake on several matches: odds multiply and every match must win), with pick, decimal odds and stake in NOK and shows won/lost/open, profit, ROI, hit rate, running profit, a breakdown by month and by pick, and what the model said when you bet. Accounting rules are in `src/bets.py` (win = stake x odds returned, loss = nothing, void = refund; open bets are never given a profit). Bets are typed in by hand and stored only in the git-ignored local database `data/predictions.db`; the model never uses them.

## Honest limitations
* The model clearly beats naive rates but is only marginally better than Elo alone, and 0.01-0.02 log loss behind the bookmaker over 2,280 matches (significant). On single seasons the gap is within noise.
* Draws are never the most likely outcome (normal; probabilities are not distorted to force it).
* The 2026/27 test set is small (155 matches, 5 of them FPL-only results not yet confirmed by football-data); do not over-read it.
* Team news (FPL weekly snapshots, lineups) did not improve probabilities and clearly hurt with ~600 training matches. Key absences are shown beside predictions as information only. Snapshots are weekly, so late injuries are missed.
* **Automatic lineups (Highlightly) are built**, with limits you should know about:
  * `python -m src.check_api` passes for your plan (BASIC, 100 requests/day): 2026/27 matches are visible and a finished match returns a full 11 v 11 lineup. API-Football's free plan could not see 2026/27, so it is not used.
  * Lineups for upcoming matches appear only shortly before kickoff (observed ~15-60 minutes). Before that the API returns an empty lineup and the prediction stays in `early` mode ("lineups not published yet").
  * Because lineups/team news did not improve the probabilities, **lineup mode changes the displayed context (key absences, replacements, bench vs not in squad), not the probabilities**: "Change vs early" is always 0.0 pp. Every prediction is logged with its mode and a timestamp in `reports/predictions/prediction_log.csv` so this can be re-tested as data accumulates.
  * Player names are matched to FPL names within the club (`data/player_map.csv`, overrides in `data/player_overrides.csv` with columns `team,hl_name,fpl_web_name`). Unmatched starters are listed and lower the shown confidence; nothing is guessed silently. On a real finished match 22/22 starters and 18/18 substitutes matched.
  * Quota: fixtures cached per day, finished lineups cached permanently, the counter is synced with the API's own headers, and nothing is requested beyond 95/day. `--mode auto` only asks for lineups of matches kicking off within 90 minutes.
  * `--today --watch` polls every 5 minutes from 75 minutes before each kickoff until the lineups arrive, then stops (and drops a match at kickoff).

## Challenger model (live comparison)
`src/challenger.py` runs a second model next to the deployed one: ridge Poisson attack/defence ratings fitted on the last four seasons plus this one, older matches counting less (half-life 1 year; see `src/season_blend.py`). Settings are frozen in `src/config.py` (`CHALLENGER_*`, frozen 2026-12-21; they were picked on 2026/27 matches seen so far, so only later live predictions count as evidence). It runs as the last step of **Update now** (or `python -m src.challenger`), writes to its own append-only table `challenger_predictions`, and never changes the deployed model's predictions. **Model performance** shows both on the finished matches they each predicted before kickoff, with a paired bootstrap interval of the log-loss difference; treat a winner as real only when the interval excludes zero (and not before 50 matches).
