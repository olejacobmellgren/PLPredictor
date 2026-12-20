# Final test 2026/27 (one shot)

```json
{
 "main_model": "Avg LogReg+Poisson",
 "logreg_C": 0.001,
 "poisson_alpha": 300.0,
 "logreg_features": "core (69)",
 "xgboost_used": false,
 "calibration_used": false,
 "possession_xg_in_model": false,
 "team_news_in_probabilities": false,
 "train_seasons": "2002-2025",
 "seed": 42,
 "data_cutoff": "2026-12-19",
 "frozen_at_utc": "2026-12-20T13:30:33+00:00",
 "n_test_matches": 155
}
```

## All finished matches
| model | log_loss | rps | brier | accuracy | macro_f1 | draw_pred_share | ll_95%_CI | ECE |
|---|---|---|---|---|---|---|---|---|
| Always home win | — | — | — | 0.4258 | 0.1991 | 0.0000 | — | — |
| Outcome rates | 1.0863 | 0.2231 | 0.6575 | 0.4258 | 0.1991 | 0.0000 | [1.0442, 1.1284] | 0.0334 |
| Elo only | 1.0330 | 0.2067 | 0.6221 | 0.4710 | 0.3466 | 0.0000 | [0.9702, 1.0976] | 0.0826 |
| Main model | 1.0330 | 0.2062 | 0.6209 | 0.4387 | 0.3240 | 0.0000 | [0.9739, 1.0925] | 0.0678 |

## Identical matches with odds
| model | log_loss | rps | brier | accuracy | macro_f1 | draw_pred_share | ll_95%_CI | ECE |
|---|---|---|---|---|---|---|---|---|
| Always home win | — | — | — | 0.4200 | 0.1972 | 0.0000 | — | — |
| Outcome rates | 1.0894 | 0.2234 | 0.6597 | 0.4200 | 0.1972 | 0.0000 | [1.0451, 1.1337] | 0.0356 |
| Elo only | 1.0361 | 0.2070 | 0.6241 | 0.4667 | 0.3461 | 0.0000 | [0.9729, 1.1018] | 0.0777 |
| Main model | 1.0368 | 0.2067 | 0.6230 | 0.4333 | 0.3227 | 0.0000 | [0.9776, 1.0972] | 0.0766 |
| Bookmaker (margin removed) | 1.0417 | 0.2081 | 0.6264 | 0.4667 | 0.3535 | 0.0000 | [0.9730, 1.1125] | 0.0673 |

## Verified results only
| model | log_loss | rps | brier | accuracy | macro_f1 | draw_pred_share | ll_95%_CI | ECE |
|---|---|---|---|---|---|---|---|---|
| Elo only | 1.0361 | 0.2070 | 0.6241 | 0.4667 | 0.3461 | 0.0000 | [0.9729, 1.1018] | 0.0777 |
| Main model | 1.0368 | 0.2067 | 0.6230 | 0.4333 | 0.3227 | 0.0000 | [0.9776, 1.0972] | 0.0766 |
| Bookmaker (margin removed) | 1.0417 | 0.2081 | 0.6264 | 0.4667 | 0.3535 | 0.0000 | [0.9730, 1.1125] | 0.0673 |

## Paired differences
| A − B | n | Δ log loss | 95% CI | verdict |
|---|---|---|---|---|
| Main model − Outcome rates | 155 | -0.0532 | [-0.0962, -0.0095] | A better |
| Main model − Elo only | 155 | 0.0001 | [-0.0187, +0.0184] | not distinguishable |
| Main model − Bookmaker (margin removed) | 150 | -0.0050 | [-0.0330, +0.0213] | not distinguishable |
| Elo only − Bookmaker (margin removed) | 150 | -0.0057 | [-0.0386, +0.0257] | not distinguishable |
