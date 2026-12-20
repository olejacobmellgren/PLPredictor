# Squad-value coverage (hypothesis 5) - NOT run, shown first as agreed

Squad of a club on a date = players whose latest earlier event is at that club: a lineup appearance (any competition in the dataset, at most 730 days old) or a transfer arrival (a transfer elsewhere, to 'Without club' or 'Retired' removes the player). The current-club field is never used. Value = latest valuation dated before the match, at most 730 days old. **Validation of the squad itself:** for each side we take the 18-20 players who actually appeared in the match's lineup (starters + substitutes, from `game_lineups`) and ask how many were already in the pre-match squad ('in squad') and how many of those had a valuation ('valued'). Last column: the share of sides whose top-20 squad members all have a valuation.

| group | team-sides | matchday players in the squad | matchday players in the squad and valued | sides with at least 90% of the matchday players valued | sides with all top-20 valued |
|---|---|---|---|---|---|
| all | 10640 | 99.1% | 97.3% | 85.4% | 92.5% |
| rounds 1-5 | 1400 | 96.6% | 95.4% | 79.0% | 90.4% |
| promoted teams, whole first season | 1596 | 98.7% | 97.1% | 84.0% | 92.0% |
| promoted teams, rounds 1-5 | 210 | 94.4% | 92.5% | 69.5% | 86.7% |
| other teams, rounds 1-5 | 1190 | 97.0% | 95.9% | 80.7% | 91.0% |

By season, rounds 1-5 (share of matchday players in the squad and valued; 2012/13 has no valuation older than the season, so its early rounds cannot be valued):

| season | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rounds 1-5, all teams | nan% | 81% | 92% | 95% | 94% | 97% | 98% | 98% | 97% | 97% | 97% | 98% | 97% | 98% |
| rounds 1-5, promoted | nan% | 77% | 84% | 91% | 89% | 95% | 95% | 96% | 94% | 98% | 96% | 96% | 98% | 95% |

**Reading.** Measured as the average share of the real matchday players, coverage is 95% in rounds 1-5 and 92.5% for promoted teams in rounds 1-5. Measured as the share of team-sides where at least 90% of the matchday players are covered, it is 79% in rounds 1-5 and 69.5% for promoted teams in rounds 1-5. Almost all of the gap is in 2012/13-2014/15 (no valuation history before 2012; squads rebuilt from transfers alone). You asked to see this before running if either is below 90%; by the stricter measure both are, so 5 has not been run.
