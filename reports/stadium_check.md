# Grounds and trip distances (input for hypothesis 10): checks

Method: the ground of each match is the `stadium` column of the Transfermarkt `games` table (CC0). Three rows of that column name a ground the club had already left; they are corrected by rule below. Coordinates come from each ground's Wikipedia article (Wikipedia coordinates API, which reads Wikidata where the article has none); one row per ground in `data/stadiums.csv`, with the article URL. Nothing is typed from memory.

## 1. Is the column the ground used that day, not the current one?

- West Ham 2015/16: Boleyn Ground (19).
- Tottenham 2017/18: Wembley Stadium (19).
- Everton 2024/25: Goodison Park (19).
- Grounds change on the right dates for every club that moved: Everton Goodison Park to Hill Dickinson Stadium from 2025-08-24; Tottenham White Hart Lane, Wembley (2017-08-20 to 2019-03-02), Tottenham Hotspur Stadium from 2019-04-03; West Ham Boleyn Ground to London Stadium from 2016-08-21.

**Three rows fail and are corrected by rule (a ground the club had already left):**

| game_id | date | home | column says | used here | evidence |
|---|---|---|---|---|---|
| 3838678 | 2023-04-15 | Tottenham v Brighton | White Hart Lane | Tottenham Hotspur Stadium | White Hart Lane closed 14 May 2017 (Wikipedia infobox); attendance 61,369 |
| (2 rows) | 2023-04-22 v Aston Villa, 2023-04-29 v Nott'm Forest | Brentford | Griffin Park | Gtech Community Stadium | Griffin Park closed Aug 2020 and held 12,300 (Wikipedia infobox); the attendances are 17,098 and 17,080 and the club's neighbouring home games are all at the Gtech stadium |

## 2. One ground per match

5320 matches, 5320 distinct game ids, every match has exactly one ground and every ground has coordinates (41 grounds, all with a Wikipedia source URL, see `data/stadiums.csv`).

## 3. Longest and shortest trips (distinct ground / visiting-club pairs; away club's own ground to the ground used), for review

Longest:

| ground | away club | km | matches |
|---|---|---|---|
| Vitality Stadium | Newcastle | 472 | 8 |
| St James' Park | Bournemouth | 472 | 8 |
| AMEX Stadium | Newcastle | 469 | 9 |
| St James' Park | Brighton | 469 | 9 |
| Stadium of Light | Bournemouth | 466 | 3 |
| Vitality Stadium | Sunderland | 466 | 3 |
| AMEX Stadium | Sunderland | 459 | 1 |
| Stadium of Light | Brighton | 459 | 1 |
| St Mary's Stadium | Newcastle | 453 | 11 |
| St James' Park | Southampton | 453 | 11 |
| Stadium of Light | Southampton | 446 | 5 |
| St Mary's Stadium | Sunderland | 446 | 5 |

Shortest:

| ground | away club | km | matches |
|---|---|---|---|
| Goodison Park | Liverpool | 1.0 | 13 |
| Anfield | Everton | 1.1 | 14 |
| Stamford Bridge | Fulham | 2.2 | 8 |
| Craven Cottage | Chelsea | 2.2 | 8 |
| Hill Dickinson Stadium | Liverpool | 2.9 | 1 |
| Craven Cottage | QPR | 3.9 | 1 |
| Loftus Road Stadium | Fulham | 3.9 | 1 |
| Stamford Bridge | QPR | 4.2 | 2 |
| Loftus Road Stadium | Chelsea | 4.2 | 2 |
| Gtech Community Stadium | Fulham | 5.0 | 4 |
| Craven Cottage | Brentford | 5.0 | 4 |
| The Hawthorns | Aston Villa | 5.4 | 5 |

Distance summary (km): median 179, mean 187, max 472, min 1.0. Short trips are same-city derbies (London clubs, Merseyside, Manchester) and the longest are Newcastle and Sunderland against Bournemouth, Brighton and Southampton (450-470 km), as expected. A trip into Wembley in 2017-19 is measured from the visitors' own ground.
