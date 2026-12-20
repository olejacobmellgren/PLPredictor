# Transfermarkt datasets: coverage report

Source: github.com/dcaribou/transfermarkt-datasets, published download (CC0). `games` ends 2026-07-06; the dataset README says updates are paused and 2026/27 squads are not covered.

## 1. Premier League games (`games`, competition GB1)

Seasons present (season = starting year): 2012: 380, 2013: 380, 2014: 380, 2015: 380, 2016: 380, 2017: 380, 2018: 380, 2019: 380, 2020: 380, 2021: 380, 2022: 380, 2023: 380, 2024: 380, 2025: 380

**Missing: every season before 2012/13 (2000/01 to 2011/12 = 12 seasons) and 2026/27.** Our own results cover 2000/01-2026/27, so any hypothesis that needs this table can only use **2012/13-2025/26 (14 seasons, 5,320 matches)**.

Fields per season (share of matches with a value):

| season | matches | referee | home manager | away manager | attendance | attendance = 0 |
|---|---|---|---|---|---|---|
| 2012 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2013 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2014 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2015 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2016 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2017 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2018 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2019 | 380 | 100% | 100% | 100% | 76% | 0 |
| 2020 | 380 | 100% | 100% | 100% | 8% | 0 |
| 2021 | 380 | 100% | 100% | 100% | 96% | 0 |
| 2022 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2023 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2024 | 380 | 100% | 100% | 100% | 100% | 0 |
| 2025 | 380 | 100% | 100% | 100% | 100% | 0 |

## 2. Games of Premier League clubs in other competitions (for rest days, hypothesis 9, and cup elimination, hypothesis 12)

Counts of games per season where at least one side was a Premier League club of that season. Competition ids in the file: `CGB` (?), `CL` (uefa-champions-league), `CLQ` (uefa-champions-league-qualifying), `ECLQ` (uefa-conference-league-qualifying), `EL` (uefa-europa-league), `ELQ` (uefa-europa-league-qualifying), `FAC` (fa-cup), `GBCS` (community-shield), `KLUB` (?), `UCOL` (uefa-conference-league), `USC` (uefa-super-cup).

| season | CGB | CL | CLQ | ECLQ | EL | ELQ | FAC | GBCS | KLUB | UCOL | USC |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2012 | 0 | 28 | 0 | 0 | 41 | 6 | 50 | 1 | 2 | 0 | 1 |
| 2013 | 0 | 38 | 2 | 0 | 18 | 6 | 43 | 1 | 0 | 0 | 1 |
| 2014 | 0 | 30 | 2 | 0 | 20 | 6 | 49 | 1 | 0 | 0 | 0 |
| 2015 | 0 | 34 | 2 | 0 | 27 | 10 | 49 | 1 | 0 | 0 | 0 |
| 2016 | 0 | 32 | 2 | 0 | 23 | 4 | 48 | 1 | 0 | 0 | 0 |
| 2017 | 0 | 45 | 2 | 0 | 20 | 4 | 53 | 1 | 0 | 0 | 1 |
| 2018 | 0 | 43 | 0 | 0 | 29 | 6 | 44 | 1 | 0 | 0 | 0 |
| 2019 | 0 | 33 | 0 | 0 | 31 | 6 | 51 | 1 | 2 | 0 | 1 |
| 2020 | 0 | 41 | 0 | 0 | 41 | 3 | 44 | 1 | 0 | 0 | 0 |
| 2021 | 0 | 43 | 0 | 2 | 18 | 0 | 42 | 1 | 2 | 14 | 1 |
| 2022 | 37 | 39 | 0 | 2 | 20 | 0 | 40 | 1 | 0 | 13 | 0 |
| 2023 | 11 | 32 | 0 | 2 | 28 | 0 | 47 | 1 | 2 | 12 | 1 |
| 2024 | 0 | 46 | 0 | 2 | 29 | 0 | 45 | 1 | 0 | 13 | 0 |
| 2025 | 38 | 68 | 0 | 2 | 28 | 0 | 42 | 1 | 11 | 14 | 1 |

No EFL Cup id is expected in this list; `CGB` should be checked (see below).

`CGB` rows in the whole file: 246; seasons [np.int64(2022), np.int64(2023), np.int64(2025)]...; sample rounds: ['First Round', 'Second Round', 'Third Round', 'Fourth Round', 'Quarter-Finals']; sample clubs: ['AFC Wimbledon', 'Accrington Stanley', 'Barnsley FC', 'Blackburn Rovers', 'Bolton Wanderers', 'Bristol City']

## 3. Squad values (hypothesis 5): can each Premier League side in each match get dated player values?

Method: for each PL match and side, the squad = players with an appearance for that club (`appearances.player_club_id`, never `current_club_id`) in the 60 days before the match, in any competition. A player's value = latest valuation dated strictly before the match, at most 730 days old. Reported: squads of at least 11 players; mean share of the squad with a value; share of sides where at least 80% of the squad has a value.

| season | sides with squad >= 11 (of 760) | mean squad size | mean share valued | sides with >= 80% valued |
|---|---|---|---|---|
| 2012 | 743 | 21.0 | 98% | 100% |
| 2013 | 742 | 21.3 | 98% | 100% |
| 2014 | 706 | 21.2 | 98% | 100% |
| 2015 | 744 | 21.1 | 97% | 98% |
| 2016 | 743 | 20.8 | 98% | 100% |
| 2017 | 744 | 20.9 | 98% | 99% |
| 2018 | 743 | 20.7 | 98% | 100% |
| 2019 | 723 | 20.5 | 98% | 98% |
| 2020 | 757 | 22.2 | 97% | 98% |
| 2021 | 743 | 20.8 | 100% | 100% |
| 2022 | 742 | 21.5 | 99% | 100% |
| 2023 | 742 | 22.9 | 99% | 100% |
| 2024 | 742 | 22.6 | 98% | 100% |
| 2025 | 745 | 23.0 | 98% | 100% |

Valuation table: 656,301 rows, 2000-01-20 to 2026-06-12. Squads for 2026/27 are not covered, so squad value cannot enter the live model without a current source.


## 4. What this means for the designs (proposal, needs your OK before anything runs)
- **The long design does not fit hypotheses 5, 9, 12, 13.** Transfermarkt `games` covers 2012/13-2025/26 only (14 seasons), not 2000/01-2011/12. Using it would drop 12 of our 26 seasons.
- **Proposed "medium" design (12 folds, 2014/15-2025/26, 4,560 matches):** the baseline is the long-history tuned-Elo model's probabilities for that season (trained on earlier seasons from our own results, exactly as in the long tests), kept fixed as the starting point; the new feature enters a small, regularised logistic regression on top, fitted only on 2012/13 to the season before the fold (so at least 2 seasons of feature history), predicting the next season. Same bootstrap, same verdict rules (60% of the 12 seasons must improve), included in the same multiple-testing correction. The "smallest detectable effect" will be larger than for the long tests because of fewer matches and the smaller training window; reported per test.
- **5 squad value:** coverage is good in every season (mean 97-100% of the squad has a value dated before the match; 98-100% of sides have at least 80% valued). Squads are built from appearances in the 60 days before the match (`player_club_id`, never `current_club_id`). Test only; it cannot enter the live model (data ends 2026-06-12, no 2026/27 squads).
- **9 rest days:** FA Cup (40-53 games a season involving Premier League clubs), Champions League, Europa League, Conference League (from 2021/22) and qualifiers are present for every season. **EFL Cup is not usable:** the `CGB` id exists only for 2022, 2023 and 2025 and is partial. Fallback as you decided: a citable list of EFL Cup round dates, otherwise exclude league matches within 4 days of an EFL Cup round and say so. I have not fetched EFL Cup dates yet; I propose Wikipedia's season pages for the EFL Cup (one per season), shown to you as a table first.
- **12 FA Cup elimination:** `games` has FA Cup rows for every season; replays and penalty shootouts must be checked per tie before use (the `aggregate`/`round` fields). Not done yet.
- **13 managers:** `home_club_manager_name`/`away_club_manager_name` are present for 100% of Premier League matches in 2012/13-2025/26. Names still need a spell check and a caretaker rule. Not done yet.
- **Club names:** 28 Transfermarkt club names are not in `data/team_names.csv` (for example "Arsenal FC", "Brighton & Hove Albion"). I will add them as aliases (the one mapping file) when these tests are built.
