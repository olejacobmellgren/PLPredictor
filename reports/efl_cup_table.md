# EFL (League) Cup dates for Premier League clubs, 2012/13-2025/26 (for hypothesis 9): table and checks

**Source:** raw wikitext of each season's Wikipedia article (`2012–13 Football League Cup` ... `2025–26 EFL Cup`); from 2016/17 the final is in its own article (`2017 EFL Cup final` ... `2026 EFL Cup final`). A row is kept when one side is a club in that season's Premier League. Full table with a source URL per row: `data/efl_cup.csv`. Parser: `src/hypotheses/eflcup.py`. No results are used, only dates and pairings.

## Checks

1. **Whole-article totals are the real ones.** Every box on every article was parsed (not only Premier League ones) and counted per round: third round 16, fourth round 8, quarter-finals 4, semi-finals 4 (two legs) and the final 1, in every season. Exceptions, each explained in the article: 2020/21 has 15 third-round ties because Leyton Orient v Tottenham was never played (Orient had COVID-19 cases; the article confirms Tottenham got a bye to the fourth round) and two single-leg semi-finals; 2025/26 shows 23 second-round matches plus 2 preliminary-round matches. (My first run missed one 2020/21 box, Luton v Man United, because the template wrote `|id=|date=` on one line; this count check is what caught it.)
2. **All 20 Premier League clubs appear in all 14 seasons** (280 club-seasons, none missing).
3. **Each club appears once per round until eliminated, with no gap** (semi-finals allow two legs). No club fails. Entry rounds: 11-14 clubs enter in the second round and 6-9 in the third; the one club entering later is Tottenham in 2020/21 (bye, above).
4. **Cross-check against the Transfermarkt `CGB` rows.** In the file `CGB` carries the 2023/24, 2024/25 and 2025/26 competitions (labelled with odd season ids). All 85 `CGB` rows involving that season's Premier League club match a row here on the same date (0 differ). `CGB` is complete for 2023/24 (36 of 36 rows here are in it) and 2025/26 (38 of 38) and partial for 2024/25 (11 of 42), so it cannot replace this table.
5. **FPL repository:** it holds league data only (per-gameweek fixtures, lineups, matches, player stats), no cup fixtures, so it cannot cross-check 2025/26 cup dates; the `CGB` match for 2025/26 above is the independent check for that season.
6. **Postponements/replays:** the EFL Cup has no replays and the articles give the date played. **No season needs the 4-day exclusion fallback**, so hypothesis 9 can use exact dates.

## Table (season, round, leg, date, home, away); source = the season article, anchored on the round (the final: its own article)

| season | round | leg | date | home | away | source |
|---|---|---|---|---|---|---|
| 2012/13 | Second round |  | 2012-08-28 | Swansea | Barnsley | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Yeovil Town | West Brom | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | West Ham | Crewe Alexandra | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Reading | Peterborough United | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Sheffield Wednesday | Fulham | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | QPR | Walsall | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Stevenage | Southampton | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Nott'm Forest | Wigan | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Stoke | Swindon Town | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Aston Villa | Tranmere Rovers | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Sunderland | Morecambe | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-28 | Norwich | Scunthorpe United | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Second round |  | 2012-08-29 | Everton | Leyton Orient | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Second_round) |
| 2012/13 | Third round |  | 2012-09-25 | West Ham | Wigan | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-25 | Leeds | Everton | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-25 | Southampton | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-25 | Chelsea | Wolves | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-25 | Crawley Town | Swansea | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-25 | Man City | Aston Villa | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-25 | Milton Keynes Dons | Sunderland | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-26 | Man United | Newcastle | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-26 | QPR | Reading | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-26 | Norwich | Doncaster Rovers | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-26 | West Brom | Liverpool | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-26 | Arsenal | Coventry | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Third round |  | 2012-09-26 | Carlisle United | Tottenham | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Third_round) |
| 2012/13 | Fourth round |  | 2012-10-30 | Swindon Town | Aston Villa | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Fourth round |  | 2012-10-30 | Wigan | Bradford City | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Fourth round |  | 2012-10-30 | Leeds | Southampton | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Fourth round |  | 2012-10-30 | Reading | Arsenal | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Fourth round |  | 2012-10-30 | Sunderland | Middlesbrough | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Fourth round |  | 2012-10-31 | Chelsea | Man United | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Fourth round |  | 2012-10-31 | Norwich | Tottenham | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Fourth round |  | 2012-10-31 | Liverpool | Swansea | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Fourth_round) |
| 2012/13 | Quarter-finals |  | 2012-12-11 | Norwich | Aston Villa | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Quarter-finals) |
| 2012/13 | Quarter-finals |  | 2012-12-11 | Bradford City | Arsenal | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Quarter-finals) |
| 2012/13 | Quarter-finals |  | 2012-12-12 | Swansea | Middlesbrough | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Quarter-finals) |
| 2012/13 | Quarter-finals |  | 2012-12-19 | Leeds | Chelsea | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Quarter-finals) |
| 2012/13 | Semi-finals | First leg | 2013-01-08 | Bradford City | Aston Villa | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Semi-finals) |
| 2012/13 | Semi-finals | First leg | 2013-01-09 | Chelsea | Swansea | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Semi-finals) |
| 2012/13 | Semi-finals | Second leg | 2013-01-22 | Aston Villa | Bradford City | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Semi-finals) |
| 2012/13 | Semi-finals | Second leg | 2013-01-23 | Swansea | Chelsea | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Semi-finals) |
| 2012/13 | Final |  | 2013-02-24 | Bradford City | Swansea | [link](https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Cup#Final) |
| 2013/14 | Second round |  | 2013-08-27 | Sunderland | Milton Keynes Dons | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | West Brom | Newport County | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | Bristol City | Crystal Palace | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | Barnsley | Southampton | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | Burton Albion | Fulham | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | Liverpool | Notts County | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | Norwich | Bury | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | Leyton Orient | Hull | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-27 | West Ham | Cheltenham Town | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-28 | Everton | Stevenage | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-28 | Stoke | Walsall | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-28 | Aston Villa | Rotherham United | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-28 | Morecambe | Newcastle | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Second round |  | 2013-08-28 | Accrington Stanley | Cardiff | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Second_round) |
| 2013/14 | Third round |  | 2013-09-24 | Sunderland | Peterborough United | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | West Ham | Cardiff | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | Man City | Wigan | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | Southampton | Bristol City | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | Swindon Town | Chelsea | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | Watford | Norwich | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | Aston Villa | Tottenham | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | Hull | Huddersfield | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-24 | Fulham | Everton | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-25 | Man United | Liverpool | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-25 | Newcastle | Leeds | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-25 | West Brom | Arsenal | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-25 | Tranmere Rovers | Stoke | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Third round |  | 2013-09-25 | Birmingham City | Swansea | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Third_round) |
| 2013/14 | Fourth round |  | 2013-10-29 | Leicester | Fulham | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Fourth round |  | 2013-10-29 | Birmingham City | Stoke | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Fourth round |  | 2013-10-29 | Man United | Norwich | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Fourth round |  | 2013-10-29 | Burnley | West Ham | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Fourth round |  | 2013-10-29 | Arsenal | Chelsea | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Fourth round |  | 2013-10-30 | Tottenham | Hull | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Fourth round |  | 2013-10-30 | Newcastle | Man City | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Fourth round |  | 2013-11-06 | Sunderland | Southampton | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Fourth_round) |
| 2013/14 | Quarter-finals |  | 2013-12-17 | Leicester | Man City | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Quarter-finals) |
| 2013/14 | Quarter-finals |  | 2013-12-17 | Sunderland | Chelsea | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Quarter-finals) |
| 2013/14 | Quarter-finals |  | 2013-12-18 | Stoke | Man United | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Quarter-finals) |
| 2013/14 | Quarter-finals |  | 2013-12-18 | Tottenham | West Ham | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Quarter-finals) |
| 2013/14 | Semi-finals | First leg | 2014-01-07 | Sunderland | Man United | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Semi-finals) |
| 2013/14 | Semi-finals | First leg | 2014-01-08 | Man City | West Ham | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Semi-finals) |
| 2013/14 | Semi-finals | Second leg | 2014-01-21 | West Ham | Man City | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Semi-finals) |
| 2013/14 | Semi-finals | Second leg | 2014-01-22 | Man United | Sunderland | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Semi-finals) |
| 2013/14 | Final |  | 2014-03-02 | Man City | Sunderland | [link](https://en.wikipedia.org/wiki/2013%E2%80%9314_Football_League_Cup#Final) |
| 2014/15 | Second round |  | 2014-08-26 | Swansea | Rotherham United | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | Millwall | Southampton | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | West Ham | Sheffield United | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | Leicester | Shrewsbury Town | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | Gillingham | Newcastle | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | Burnley | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | Walsall | Crystal Palace | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | Milton Keynes Dons | Man United | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-26 | West Brom | Oxford United | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-27 | Aston Villa | Leyton Orient | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-27 | Burton Albion | QPR | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-27 | Stoke | Portsmouth | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Second round |  | 2014-08-27 | Birmingham City | Sunderland | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Second_round) |
| 2014/15 | Third round |  | 2014-09-23 | Arsenal | Southampton | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-23 | Sunderland | Stoke | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-23 | Liverpool | Middlesbrough | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-23 | Swansea | Everton | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-24 | Chelsea | Bolton Wanderers | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-24 | Crystal Palace | Newcastle | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-24 | Man City | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-24 | Tottenham | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Third round |  | 2014-09-24 | West Brom | Hull | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Third_round) |
| 2014/15 | Fourth round |  | 2014-10-28 | Bournemouth | West Brom | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Fourth_round) |
| 2014/15 | Fourth round |  | 2014-10-28 | Shrewsbury Town | Chelsea | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Fourth_round) |
| 2014/15 | Fourth round |  | 2014-10-28 | Liverpool | Swansea | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Fourth_round) |
| 2014/15 | Fourth round |  | 2014-10-29 | Tottenham | Brighton | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Fourth_round) |
| 2014/15 | Fourth round |  | 2014-10-29 | Stoke | Southampton | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Fourth_round) |
| 2014/15 | Fourth round |  | 2014-10-29 | Man City | Newcastle | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Fourth_round) |
| 2014/15 | Quarter-finals |  | 2014-12-16 | Derby County | Chelsea | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Quarter-finals) |
| 2014/15 | Quarter-finals |  | 2014-12-16 | Sheffield United | Southampton | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Quarter-finals) |
| 2014/15 | Quarter-finals |  | 2014-12-17 | Tottenham | Newcastle | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Quarter-finals) |
| 2014/15 | Quarter-finals |  | 2014-12-17 | Bournemouth | Liverpool | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Quarter-finals) |
| 2014/15 | Semi-finals | First leg | 2015-01-20 | Liverpool | Chelsea | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Semi-finals) |
| 2014/15 | Semi-finals | First leg | 2015-01-21 | Tottenham | Sheffield United | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Semi-finals) |
| 2014/15 | Semi-finals | Second leg | 2015-01-27 | Chelsea | Liverpool | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Semi-finals) |
| 2014/15 | Semi-finals | Second leg | 2015-01-28 | Sheffield United | Tottenham | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Semi-finals) |
| 2014/15 | Final |  | 2015-03-01 | Chelsea | Tottenham | [link](https://en.wikipedia.org/wiki/2014%E2%80%9315_Football_League_Cup#Final) |
| 2015/16 | Second round |  | 2015-08-25 | Aston Villa | Notts County | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Crystal Palace | Shrewsbury Town | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Hartlepool United | Bournemouth | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Sunderland | Exeter City | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Bury | Leicester | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Rotherham United | Norwich | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Swansea | York City | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Newcastle | Northampton Town | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Luton | Stoke | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | Preston North End | Watford | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-25 | West Brom | Port Vale | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Second round |  | 2015-08-26 | Barnsley | Everton | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Second_round) |
| 2015/16 | Third round |  | 2015-09-22 | Hull | Swansea | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-22 | Leicester | West Ham | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-22 | Aston Villa | Birmingham City | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-22 | Fulham | Stoke | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-22 | Sunderland | Man City | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-22 | Preston North End | Bournemouth | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-22 | Reading | Everton | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Norwich | West Brom | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Tottenham | Arsenal | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Crystal Palace | Charlton Athletic | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Newcastle | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Walsall | Chelsea | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Milton Keynes Dons | Southampton | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Man United | Ipswich | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Third round |  | 2015-09-23 | Liverpool | Carlisle United | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Third_round) |
| 2015/16 | Fourth round |  | 2015-10-27 | Everton | Norwich | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Fourth round |  | 2015-10-27 | Sheffield Wednesday | Arsenal | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Fourth round |  | 2015-10-27 | Hull | Leicester | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Fourth round |  | 2015-10-27 | Stoke | Chelsea | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Fourth round |  | 2015-10-28 | Man City | Crystal Palace | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Fourth round |  | 2015-10-28 | Liverpool | Bournemouth | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Fourth round |  | 2015-10-28 | Southampton | Aston Villa | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Fourth round |  | 2015-10-28 | Man United | Middlesbrough | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Fourth_round) |
| 2015/16 | Quarter-finals |  | 2015-12-01 | Middlesbrough | Everton | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Quarter-finals) |
| 2015/16 | Quarter-finals |  | 2015-12-01 | Stoke | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Quarter-finals) |
| 2015/16 | Quarter-finals |  | 2015-12-01 | Man City | Hull | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Quarter-finals) |
| 2015/16 | Quarter-finals |  | 2015-12-02 | Southampton | Liverpool | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Quarter-finals) |
| 2015/16 | Semi-finals | First leg | 2016-01-05 | Stoke | Liverpool | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Semi-finals) |
| 2015/16 | Semi-finals | First leg | 2016-01-06 | Everton | Man City | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Semi-finals) |
| 2015/16 | Semi-finals | Second leg | 2016-01-26 | Liverpool | Stoke | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Semi-finals) |
| 2015/16 | Semi-finals | Second leg | 2016-01-27 | Man City | Everton | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Semi-finals) |
| 2015/16 | Final |  | 2016-02-28 | Liverpool | Man City | [link](https://en.wikipedia.org/wiki/2015%E2%80%9316_Football_League_Cup#Final) |
| 2016/17 | Second round |  | 2016-08-23 | Crystal Palace | Blackpool | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Burton Albion | Liverpool | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Chelsea | Bristol Rovers | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Everton | Yeovil Town | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Exeter City | Hull | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Northampton Town | West Brom | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Peterborough United | Swansea | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Stevenage | Stoke | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-23 | Watford | Gillingham | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-24 | Accrington Stanley | Burnley | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-24 | Fulham | Middlesbrough | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-24 | Morecambe | Bournemouth | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Second round |  | 2016-08-24 | Sunderland | Shrewsbury Town | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Second_round) |
| 2016/17 | Third round |  | 2016-09-20 | Bournemouth | Preston North End | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-20 | Derby County | Liverpool | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-20 | Everton | Norwich | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-20 | Leicester | Chelsea | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-20 | Nott'm Forest | Arsenal | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-21 | Northampton Town | Man United | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-21 | QPR | Sunderland | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-21 | Southampton | Crystal Palace | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-21 | Swansea | Man City | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-21 | West Ham | Accrington Stanley | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-21 | Stoke | Hull | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Third round |  | 2016-09-21 | Tottenham | Gillingham | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Third_round) |
| 2016/17 | Fourth round |  | 2016-10-25 | Arsenal | Reading | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Fourth_round) |
| 2016/17 | Fourth round |  | 2016-10-25 | Bristol City | Hull | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Fourth_round) |
| 2016/17 | Fourth round |  | 2016-10-25 | Liverpool | Tottenham | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Fourth_round) |
| 2016/17 | Fourth round |  | 2016-10-26 | Southampton | Sunderland | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Fourth_round) |
| 2016/17 | Fourth round |  | 2016-10-26 | West Ham | Chelsea | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Fourth_round) |
| 2016/17 | Fourth round |  | 2016-10-26 | Man United | Man City | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Fourth_round) |
| 2016/17 | Quarter-finals |  | 2016-11-29 | Hull | Newcastle | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Quarter-finals) |
| 2016/17 | Quarter-finals |  | 2016-11-29 | Liverpool | Leeds | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Quarter-finals) |
| 2016/17 | Quarter-finals |  | 2016-11-30 | Arsenal | Southampton | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Quarter-finals) |
| 2016/17 | Quarter-finals |  | 2016-11-30 | Man United | West Ham | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Quarter-finals) |
| 2016/17 | Semi-finals | First leg | 2017-01-10 | Man United | Hull | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Semi-finals) |
| 2016/17 | Semi-finals | First leg | 2017-01-11 | Southampton | Liverpool | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Semi-finals) |
| 2016/17 | Semi-finals | Second leg | 2017-01-25 | Liverpool | Southampton | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Semi-finals) |
| 2016/17 | Semi-finals | Second leg | 2017-01-26 | Hull | Man United | [link](https://en.wikipedia.org/wiki/2016%E2%80%9317_EFL_Cup#Semi-finals) |
| 2016/17 | Final |  | 2017-02-26 | Man United | Southampton | [link](https://en.wikipedia.org/wiki/2017_EFL_Cup_final) |
| 2017/18 | Second round |  | 2017-08-22 | Accrington Stanley | West Brom | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-22 | Sheffield United | Leicester | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-23 | Blackburn Rovers | Burnley | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-23 | Huddersfield | Rotherham United | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-23 | Newcastle | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-23 | Stoke | Rochdale | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-22 | Birmingham | Bournemouth | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-22 | Brighton | Barnet | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-22 | Crystal Palace | Ipswich | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-22 | Milton Keynes Dons | Swansea | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-22 | Watford | Bristol City | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-23 | Cheltenham Town | West Ham | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Second round |  | 2017-08-23 | Southampton | Wolves | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Second_round) |
| 2017/18 | Third round |  | 2017-09-19 | Bournemouth | Brighton | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-19 | Bristol City | Stoke | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-19 | Burnley | Leeds | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-19 | Crystal Palace | Huddersfield | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-19 | Leicester | Liverpool | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-19 | Reading | Swansea | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-19 | Tottenham | Barnsley | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-19 | West Ham | Bolton Wanderers | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-20 | Arsenal | Doncaster Rovers | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-20 | Chelsea | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-20 | Everton | Sunderland | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-20 | Man United | Burton Albion | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Third round |  | 2017-09-20 | West Brom | Man City | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Third_round) |
| 2017/18 | Fourth round |  | 2017-10-24 | Arsenal | Norwich | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Fourth round |  | 2017-10-24 | Bournemouth | Middlesbrough | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Fourth round |  | 2017-10-24 | Bristol City | Crystal Palace | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Fourth round |  | 2017-10-24 | Leicester | Leeds | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Fourth round |  | 2017-10-24 | Man City | Wolves | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Fourth round |  | 2017-10-24 | Swansea | Man United | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Fourth round |  | 2017-10-25 | Chelsea | Everton | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Fourth round |  | 2017-10-25 | Tottenham | West Ham | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Fourth_round) |
| 2017/18 | Quarter-finals |  | 2017-12-19 | Arsenal | West Ham | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Quarter-finals) |
| 2017/18 | Quarter-finals |  | 2017-12-19 | Leicester | Man City | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Quarter-finals) |
| 2017/18 | Quarter-finals |  | 2017-12-20 | Bristol City | Man United | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Quarter-finals) |
| 2017/18 | Quarter-finals |  | 2017-12-20 | Chelsea | Bournemouth | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Quarter-finals) |
| 2017/18 | Semi-finals | First leg | 2018-01-09 | Man City | Bristol City | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Semi-finals) |
| 2017/18 | Semi-finals | First leg | 2018-01-10 | Chelsea | Arsenal | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Semi-finals) |
| 2017/18 | Semi-finals | Second leg | 2018-01-23 | Bristol City | Man City | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Semi-finals) |
| 2017/18 | Semi-finals | Second leg | 2018-01-24 | Arsenal | Chelsea | [link](https://en.wikipedia.org/wiki/2017%E2%80%9318_EFL_Cup#Semi-finals) |
| 2017/18 | Final |  | 2018-02-25 | Arsenal | Man City | [link](https://en.wikipedia.org/wiki/2018_EFL_Cup_final) |
| 2018/19 | Second round |  | 2018-08-28 | Leicester | Fleetwood Town | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | Sheffield Wednesday | Wolves | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | Stoke | Huddersfield | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-29 | Everton | Rotherham United | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-29 | Nott'm Forest | Newcastle | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | Brighton | Southampton | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | AFC Wimbledon | West Ham | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | Fulham | Exeter City | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | Cardiff | Norwich | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | Swansea | Crystal Palace | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-28 | Bournemouth | Milton Keynes Dons | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Second round |  | 2018-08-29 | Reading | Watford | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Second_round) |
| 2018/19 | Third round |  | 2018-09-25 | West Brom | Crystal Palace | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-25 | Burton Albion | Burnley | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-25 | Oxford United | Man City | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-25 | Millwall | Fulham | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-25 | Bournemouth | Blackburn Rovers | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-25 | Wolves | Leicester | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-25 | Man United | Derby County | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-26 | Arsenal | Brentford | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-26 | Liverpool | Chelsea | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-26 | Tottenham | Watford | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-09-26 | West Ham | Macclesfield Town | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Third round |  | 2018-10-02 | Everton | Southampton | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Third_round) |
| 2018/19 | Fourth round |  | 2018-10-30 | Bournemouth | Norwich | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Fourth_round) |
| 2018/19 | Fourth round |  | 2018-10-31 | Arsenal | Blackpool | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Fourth_round) |
| 2018/19 | Fourth round |  | 2018-10-31 | Chelsea | Derby County | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Fourth_round) |
| 2018/19 | Fourth round |  | 2018-10-31 | West Ham | Tottenham | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Fourth_round) |
| 2018/19 | Fourth round |  | 2018-10-31 | Middlesbrough | Crystal Palace | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Fourth_round) |
| 2018/19 | Fourth round |  | 2018-11-01 | Man City | Fulham | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Fourth_round) |
| 2018/19 | Fourth round |  | 2018-11-27 | Leicester | Southampton | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Fourth_round) |
| 2018/19 | Quarter-finals |  | 2018-12-18 | Leicester | Man City | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Quarter-finals) |
| 2018/19 | Quarter-finals |  | 2018-12-19 | Arsenal | Tottenham | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Quarter-finals) |
| 2018/19 | Quarter-finals |  | 2018-12-19 | Chelsea | Bournemouth | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Quarter-finals) |
| 2018/19 | Semi-finals | First leg | 2019-01-08 | Tottenham | Chelsea | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Semi-finals) |
| 2018/19 | Semi-finals | First leg | 2019-01-09 | Man City | Burton Albion | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Semi-finals) |
| 2018/19 | Semi-finals | Second leg | 2019-01-23 | Burton Albion | Man City | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Semi-finals) |
| 2018/19 | Semi-finals | Second leg | 2019-01-24 | Chelsea | Tottenham | [link](https://en.wikipedia.org/wiki/2018%E2%80%9319_EFL_Cup#Semi-finals) |
| 2018/19 | Final |  | 2019-02-24 | Chelsea | Man City | [link](https://en.wikipedia.org/wiki/2019_EFL_Cup_final) |
| 2019/20 | Second round |  | 2019-08-27 | Crewe Alexandra | Aston Villa | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-27 | Sheffield United | Blackburn Rovers | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-28 | Burnley | Sunderland | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-28 | Lincoln City | Everton | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-28 | Newcastle | Leicester | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-27 | Bristol Rovers | Brighton | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-27 | Crawley Town | Norwich | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-27 | Crystal Palace | Colchester United | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-27 | Fulham | Southampton | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-27 | Newport County | West Ham | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-27 | Watford | Coventry | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Second round |  | 2019-08-28 | Bournemouth | Forest Green Rovers | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Second_round) |
| 2019/20 | Third round |  | 2019-09-24 | Arsenal | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-24 | Colchester United | Tottenham | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-24 | Luton | Leicester | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-24 | Portsmouth | Southampton | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-24 | Preston North End | Man City | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-24 | Sheffield Wednesday | Everton | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-24 | Watford | Swansea | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Brighton | Aston Villa | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Burton Albion | Bournemouth | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Chelsea | Grimsby Town | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Milton Keynes Dons | Liverpool | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Oxford United | West Ham | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Sheffield United | Sunderland | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Wolves | Reading | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Third round |  | 2019-09-25 | Man United | Rochdale | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Third_round) |
| 2019/20 | Fourth round |  | 2019-10-29 | Burton Albion | Leicester | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Fourth_round) |
| 2019/20 | Fourth round |  | 2019-10-29 | Everton | Watford | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Fourth_round) |
| 2019/20 | Fourth round |  | 2019-10-29 | Man City | Southampton | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Fourth_round) |
| 2019/20 | Fourth round |  | 2019-10-30 | Liverpool | Arsenal | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Fourth_round) |
| 2019/20 | Fourth round |  | 2019-10-30 | Aston Villa | Wolves | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Fourth_round) |
| 2019/20 | Fourth round |  | 2019-10-30 | Chelsea | Man United | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Fourth_round) |
| 2019/20 | Quarter-finals |  | 2019-12-17 | Aston Villa | Liverpool | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Quarter-finals) |
| 2019/20 | Quarter-finals |  | 2019-12-18 | Everton | Leicester | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Quarter-finals) |
| 2019/20 | Quarter-finals |  | 2019-12-18 | Oxford United | Man City | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Quarter-finals) |
| 2019/20 | Quarter-finals |  | 2019-12-18 | Man United | Colchester United | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Quarter-finals) |
| 2019/20 | Semi-finals |  | 2020-01-07 | Man United | Man City | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Semi-finals) |
| 2019/20 | Semi-finals |  | 2020-01-29 | Man City | Man United | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Semi-finals) |
| 2019/20 | Semi-finals |  | 2020-01-08 | Leicester | Aston Villa | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Semi-finals) |
| 2019/20 | Semi-finals |  | 2020-01-28 | Aston Villa | Leicester | [link](https://en.wikipedia.org/wiki/2019%E2%80%9320_EFL_Cup#Semi-finals) |
| 2019/20 | Final |  | 2020-03-01 | Aston Villa | Man City | [link](https://en.wikipedia.org/wiki/2020_EFL_Cup_final) |
| 2020/21 | Second round |  | 2020-09-15 | Newcastle | Blackburn Rovers | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-15 | Burton Albion | Aston Villa | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-16 | West Brom | Harrogate Town | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-16 | Leeds | Hull | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-16 | Everton | Salford City | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-17 | Burnley | Sheffield United | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-17 | Wolves | Stoke | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-16 | Southampton | Brentford | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-15 | West Ham | Charlton Athletic | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-15 | Bournemouth | Crystal Palace | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-16 | Ipswich | Fulham | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Second round |  | 2020-09-17 | Brighton | Portsmouth | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Second_round) |
| 2020/21 | Third round |  | 2020-09-22 | West Brom | Brentford | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-22 | West Ham | Hull | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-22 | Luton | Man United | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-23 | Millwall | Burnley | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-23 | Preston North End | Brighton | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-23 | Fulham | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-23 | Chelsea | Barnsley | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-23 | Fleetwood Town | Everton | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-23 | Leicester | Arsenal | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-23 | Morecambe | Newcastle | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-24 | Bristol City | Aston Villa | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-24 | Lincoln City | Liverpool | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Third round |  | 2020-09-24 | Man City | Bournemouth | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Third_round) |
| 2020/21 | Fourth round |  | 2020-09-29 | Tottenham | Chelsea | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Fourth round |  | 2020-09-30 | Newport County | Newcastle | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Fourth round |  | 2020-09-30 | Burnley | Man City | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Fourth round |  | 2020-09-30 | Brighton | Man United | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Fourth round |  | 2020-09-30 | Everton | West Ham | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Fourth round |  | 2020-10-01 | Brentford | Fulham | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Fourth round |  | 2020-10-01 | Aston Villa | Stoke | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Fourth round |  | 2020-10-01 | Liverpool | Arsenal | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Fourth_round) |
| 2020/21 | Quarter-finals |  | 2020-12-22 | Brentford | Newcastle | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Quarter-finals) |
| 2020/21 | Quarter-finals |  | 2020-12-22 | Arsenal | Man City | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Quarter-finals) |
| 2020/21 | Quarter-finals |  | 2020-12-23 | Stoke | Tottenham | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Quarter-finals) |
| 2020/21 | Quarter-finals |  | 2020-12-23 | Everton | Man United | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Quarter-finals) |
| 2020/21 | Semi-finals |  | 2021-01-05 | Tottenham | Brentford | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Semi-finals) |
| 2020/21 | Semi-finals |  | 2021-01-06 | Man United | Man City | [link](https://en.wikipedia.org/wiki/2020%E2%80%9321_EFL_Cup#Semi-finals) |
| 2020/21 | Final |  | 2021-04-25 | Man City | Tottenham | [link](https://en.wikipedia.org/wiki/2021_EFL_Cup_final) |
| 2021/22 | Second round |  | 2021-08-24 | Huddersfield | Everton | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-24 | Nott'm Forest | Wolves | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-24 | Leeds | Crewe Alexandra | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-24 | Barrow | Aston Villa | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-25 | Newcastle | Burnley | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-24 | Brentford | Forest Green Rovers | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-24 | Norwich | Bournemouth | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-24 | Cardiff | Brighton | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-24 | Watford | Crystal Palace | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-25 | West Brom | Arsenal | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Second round |  | 2021-08-25 | Newport County | Southampton | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Second_round) |
| 2021/22 | Third round |  | 2021-09-21 | Burnley | Rochdale | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-21 | Fulham | Leeds | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-21 | Man City | Wycombe Wanderers | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-21 | Norwich | Liverpool | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-21 | QPR | Everton | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-21 | Sheffield United | Southampton | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-21 | Watford | Stoke | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-21 | Brentford | Oldham Athletic | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-22 | Brighton | Swansea | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-22 | Arsenal | AFC Wimbledon | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-22 | Chelsea | Aston Villa | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-22 | Man United | West Ham | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-22 | Millwall | Leicester | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Third round |  | 2021-09-22 | Wolves | Tottenham | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Third_round) |
| 2021/22 | Fourth round |  | 2021-10-26 | Chelsea | Southampton | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Fourth_round) |
| 2021/22 | Fourth round |  | 2021-10-26 | Arsenal | Leeds | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Fourth_round) |
| 2021/22 | Fourth round |  | 2021-10-27 | Stoke | Brentford | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Fourth_round) |
| 2021/22 | Fourth round |  | 2021-10-27 | West Ham | Man City | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Fourth_round) |
| 2021/22 | Fourth round |  | 2021-10-27 | Leicester | Brighton | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Fourth_round) |
| 2021/22 | Fourth round |  | 2021-10-27 | Burnley | Tottenham | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Fourth_round) |
| 2021/22 | Fourth round |  | 2021-10-27 | Preston North End | Liverpool | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Fourth_round) |
| 2021/22 | Quarter-finals |  | 2021-12-21 | Arsenal | Sunderland | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Quarter-finals) |
| 2021/22 | Quarter-finals |  | 2021-12-22 | Brentford | Chelsea | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Quarter-finals) |
| 2021/22 | Quarter-finals |  | 2021-12-22 | Liverpool | Leicester | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Quarter-finals) |
| 2021/22 | Quarter-finals |  | 2021-12-22 | Tottenham | West Ham | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Quarter-finals) |
| 2021/22 | Semi-finals |  | 2022-01-05 | Chelsea | Tottenham | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Semi-finals) |
| 2021/22 | Semi-finals |  | 2022-01-12 | Tottenham | Chelsea | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Semi-finals) |
| 2021/22 | Semi-finals |  | 2022-01-13 | Liverpool | Arsenal | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Semi-finals) |
| 2021/22 | Semi-finals |  | 2022-01-20 | Arsenal | Liverpool | [link](https://en.wikipedia.org/wiki/2021%E2%80%9322_EFL_Cup#Semi-finals) |
| 2021/22 | Final |  | 2022-02-27 | Chelsea | Liverpool | [link](https://en.wikipedia.org/wiki/2022_EFL_Cup_final) |
| 2022/23 | Second round |  | 2022-08-23 | Bolton Wanderers | Aston Villa | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Fleetwood Town | Everton | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Grimsby Town | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Stockport County | Leicester | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Wolves | Preston North End | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-24 | Leeds | Barnsley | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-24 | Tranmere Rovers | Newcastle | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Cambridge United | Southampton | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Colchester United | Brentford | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Crawley Town | Fulham | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Norwich | Bournemouth | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-23 | Oxford United | Crystal Palace | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Second round |  | 2022-08-24 | Forest Green Rovers | Brighton | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Second_round) |
| 2022/23 | Third round |  | 2022-11-08 | Leicester | Newport County | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-08 | Bournemouth | Everton | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-08 | Brentford | Gillingham | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | West Ham | Blackburn Rovers | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | Nott'm Forest | Tottenham | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | Newcastle | Crystal Palace | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | Southampton | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | Arsenal | Brighton | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | Wolves | Leeds | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | Liverpool | Derby County | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-09 | Man City | Chelsea | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Third round |  | 2022-11-10 | Man United | Aston Villa | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Third_round) |
| 2022/23 | Fourth round |  | 2022-12-20 | Milton Keynes Dons | Leicester | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Fourth round |  | 2022-12-20 | Wolves | Gillingham | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Fourth round |  | 2022-12-20 | Southampton | Lincoln City | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Fourth round |  | 2022-12-20 | Newcastle | Bournemouth | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Fourth round |  | 2022-12-21 | Blackburn Rovers | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Fourth round |  | 2022-12-21 | Charlton Athletic | Brighton | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Fourth round |  | 2022-12-21 | Man United | Burnley | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Fourth round |  | 2022-12-22 | Man City | Liverpool | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Fourth_round) |
| 2022/23 | Quarter-finals |  | 2023-01-10 | Man United | Charlton Athletic | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Quarter-finals) |
| 2022/23 | Quarter-finals |  | 2023-01-10 | Newcastle | Leicester | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Quarter-finals) |
| 2022/23 | Quarter-finals |  | 2023-01-11 | Nott'm Forest | Wolves | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Quarter-finals) |
| 2022/23 | Quarter-finals |  | 2023-01-11 | Southampton | Man City | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Quarter-finals) |
| 2022/23 | Semi-finals |  | 2023-01-25 | Nott'm Forest | Man United | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Semi-finals) |
| 2022/23 | Semi-finals |  | 2023-02-01 | Man United | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Semi-finals) |
| 2022/23 | Semi-finals |  | 2023-01-24 | Southampton | Newcastle | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Semi-finals) |
| 2022/23 | Semi-finals |  | 2023-01-31 | Newcastle | Southampton | [link](https://en.wikipedia.org/wiki/2022%E2%80%9323_EFL_Cup#Semi-finals) |
| 2022/23 | Final |  | 2023-02-26 | Man United | Newcastle | [link](https://en.wikipedia.org/wiki/2023_EFL_Cup_final) |
| 2023/24 | Second round |  | 2023-08-29 | Wolves | Blackpool | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-30 | Doncaster Rovers | Everton | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-30 | Nott'm Forest | Burnley | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-30 | Sheffield United | Lincoln City | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-29 | Fulham | Tottenham | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-29 | Luton | Gillingham | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-29 | Newport County | Brentford | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-29 | Plymouth Argyle | Crystal Palace | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-29 | Swansea | Bournemouth | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Second round |  | 2023-08-30 | Chelsea | AFC Wimbledon | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Second_round) |
| 2023/24 | Third round |  | 2023-09-26 | Exeter City | Luton | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-26 | Ipswich | Wolves | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-26 | Salford City | Burnley | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-26 | Man United | Crystal Palace | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Aston Villa | Everton | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Bournemouth | Stoke | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Brentford | Arsenal | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Chelsea | Brighton | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Fulham | Norwich | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Lincoln City | West Ham | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Liverpool | Leicester | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Third round |  | 2023-09-27 | Newcastle | Man City | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Third_round) |
| 2023/24 | Fourth round |  | 2023-11-01 | West Ham | Arsenal | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Fourth_round) |
| 2023/24 | Fourth round |  | 2023-11-01 | Everton | Burnley | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Fourth_round) |
| 2023/24 | Fourth round |  | 2023-11-01 | Chelsea | Blackburn Rovers | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Fourth_round) |
| 2023/24 | Fourth round |  | 2023-11-01 | Ipswich | Fulham | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Fourth_round) |
| 2023/24 | Fourth round |  | 2023-11-01 | Bournemouth | Liverpool | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Fourth_round) |
| 2023/24 | Fourth round |  | 2023-11-01 | Man United | Newcastle | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Fourth_round) |
| 2023/24 | Quarter-finals |  | 2023-12-19 | Everton | Fulham | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Quarter-finals) |
| 2023/24 | Quarter-finals |  | 2023-12-19 | Chelsea | Newcastle | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Quarter-finals) |
| 2023/24 | Quarter-finals |  | 2023-12-20 | Liverpool | West Ham | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Quarter-finals) |
| 2023/24 | Semi-finals |  | 2024-01-09 | Middlesbrough | Chelsea | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Semi-finals) |
| 2023/24 | Semi-finals |  | 2024-01-23 | Chelsea | Middlesbrough | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Semi-finals) |
| 2023/24 | Semi-finals |  | 2024-01-10 | Liverpool | Fulham | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Semi-finals) |
| 2023/24 | Semi-finals |  | 2024-01-24 | Fulham | Liverpool | [link](https://en.wikipedia.org/wiki/2023%E2%80%9324_EFL_Cup#Semi-finals) |
| 2023/24 | Final |  | 2024-02-25 | Chelsea | Liverpool | [link](https://en.wikipedia.org/wiki/2024_EFL_Cup_final) |
| 2024/25 | Second round |  | 2024-08-27 | Everton | Doncaster Rovers | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-27 | Leicester | Tranmere Rovers | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-28 | Wolves | Burnley | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-28 | Nott'm Forest | Newcastle | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-27 | Brighton | Crawley Town | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-27 | Birmingham City | Fulham | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-27 | Crystal Palace | Norwich | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-28 | AFC Wimbledon | Ipswich | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-28 | Cardiff | Southampton | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-28 | Colchester United | Brentford | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Second round |  | 2024-08-28 | West Ham | Bournemouth | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Second_round) |
| 2024/25 | Third round |  | 2024-09-17 | Brentford | Leyton Orient | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-17 | Everton | Southampton | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-17 | Preston North End | Fulham | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-17 | QPR | Crystal Palace | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-17 | Man United | Barnsley | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-18 | Brighton | Wolves | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-18 | Coventry | Tottenham | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-24 | Chelsea | Barrow | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-24 | Man City | Watford | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-24 | Walsall | Leicester | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-24 | Wycombe Wanderers | Aston Villa | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-25 | Arsenal | Bolton Wanderers | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-09-25 | Liverpool | West Ham | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Third round |  | 2024-10-01 | Newcastle | AFC Wimbledon | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Third_round) |
| 2024/25 | Fourth round |  | 2024-10-29 | Southampton | Stoke | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Fourth round |  | 2024-10-29 | Brentford | Sheffield Wednesday | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Fourth round |  | 2024-10-30 | Brighton | Liverpool | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Fourth round |  | 2024-10-30 | Aston Villa | Crystal Palace | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Fourth round |  | 2024-10-30 | Man United | Leicester | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Fourth round |  | 2024-10-30 | Newcastle | Chelsea | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Fourth round |  | 2024-10-30 | Preston North End | Arsenal | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Fourth round |  | 2024-10-30 | Tottenham | Man City | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Fourth_round) |
| 2024/25 | Quarter-finals |  | 2024-12-18 | Arsenal | Crystal Palace | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Quarter-finals) |
| 2024/25 | Quarter-finals |  | 2024-12-18 | Newcastle | Brentford | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Quarter-finals) |
| 2024/25 | Quarter-finals |  | 2024-12-18 | Southampton | Liverpool | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Quarter-finals) |
| 2024/25 | Quarter-finals |  | 2024-12-19 | Tottenham | Man United | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Quarter-finals) |
| 2024/25 | Semi-finals |  | 2025-01-07 | Arsenal | Newcastle | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Semi-finals) |
| 2024/25 | Semi-finals |  | 2025-02-05 | Newcastle | Arsenal | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Semi-finals) |
| 2024/25 | Semi-finals |  | 2025-01-08 | Tottenham | Liverpool | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Semi-finals) |
| 2024/25 | Semi-finals |  | 2025-02-06 | Liverpool | Tottenham | [link](https://en.wikipedia.org/wiki/2024%E2%80%9325_EFL_Cup#Semi-finals) |
| 2024/25 | Final |  | 2025-03-16 | Liverpool | Newcastle | [link](https://en.wikipedia.org/wiki/2025_EFL_Cup_final) |
| 2025/26 | Second round |  | 2025-08-26 | Burnley | Derby County | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-26 | Sunderland | Huddersfield | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-26 | Sheffield Wednesday | Leeds | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-27 | Everton | Mansfield Town | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-27 | Grimsby Town | Man United | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-26 | Wolves | West Ham | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-26 | Bournemouth | Brentford | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-27 | Fulham | Bristol City | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Second round |  | 2025-08-27 | Oxford United | Brighton | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Second_round) |
| 2025/26 | Third round |  | 2025-09-16 | Brentford | Aston Villa | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-16 | Crystal Palace | Millwall | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-17 | Swansea | Nott'm Forest | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-23 | Barnsley | Brighton | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-23 | Burnley | Cardiff | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-23 | Fulham | Cambridge United | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-23 | Lincoln City | Chelsea | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-23 | Wolves | Everton | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-23 | Liverpool | Southampton | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-24 | Huddersfield | Man City | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-24 | Newcastle | Bradford City | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-24 | Tottenham | Doncaster Rovers | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Third round |  | 2025-09-24 | Port Vale | Arsenal | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Third_round) |
| 2025/26 | Fourth round |  | 2025-10-28 | Grimsby Town | Brentford | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Fourth_round) |
| 2025/26 | Fourth round |  | 2025-10-28 | Wycombe Wanderers | Fulham | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Fourth_round) |
| 2025/26 | Fourth round |  | 2025-10-29 | Arsenal | Brighton | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Fourth_round) |
| 2025/26 | Fourth round |  | 2025-10-29 | Liverpool | Crystal Palace | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Fourth_round) |
| 2025/26 | Fourth round |  | 2025-10-29 | Swansea | Man City | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Fourth_round) |
| 2025/26 | Fourth round |  | 2025-10-29 | Wolves | Chelsea | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Fourth_round) |
| 2025/26 | Fourth round |  | 2025-10-29 | Newcastle | Tottenham | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Fourth_round) |
| 2025/26 | Quarter-finals |  | 2025-12-16 | Cardiff | Chelsea | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Quarter-finals) |
| 2025/26 | Quarter-finals |  | 2025-12-17 | Man City | Brentford | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Quarter-finals) |
| 2025/26 | Quarter-finals |  | 2025-12-17 | Newcastle | Fulham | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Quarter-finals) |
| 2025/26 | Quarter-finals |  | 2025-12-23 | Arsenal | Crystal Palace | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Quarter-finals) |
| 2025/26 | Semi-finals |  | 2026-01-13 | Newcastle | Man City | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Semi-finals) |
| 2025/26 | Semi-finals |  | 2026-02-04 | Man City | Newcastle | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Semi-finals) |
| 2025/26 | Semi-finals |  | 2026-01-14 | Chelsea | Arsenal | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Semi-finals) |
| 2025/26 | Semi-finals |  | 2026-02-03 | Arsenal | Chelsea | [link](https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Cup#Semi-finals) |
| 2025/26 | Final |  | 2026-03-22 | Arsenal | Man City | [link](https://en.wikipedia.org/wiki/2026_EFL_Cup_final) |
