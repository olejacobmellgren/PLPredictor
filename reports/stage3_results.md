# Stage 3 results: baselines and simple models

Walk-forward folds 2019/20 to 2024/25; each season is predicted by a model trained on all earlier seasons (from 2002/03). 2280 test matches. 2025/26 and 2026/27 are not used here.

## Tuning (pooled log loss)
| model | features | setting | value | pooled_log_loss |
|---|---|---|---|---|
| LogReg | all core features | C=0.0003 | 0.0003 | 0.9752 |
| LogReg | all core features | C=0.001 | 0.0010 | 0.9734 |
| LogReg | all core features | C=0.003 | 0.0030 | 0.9741 |
| LogReg | all core features | C=0.01 | 0.0100 | 0.9754 |
| LogReg | all core features | C=0.03 | 0.0300 | 0.9762 |
| LogReg | all core features | C=0.1 | 0.1000 | 0.9766 |
| LogReg | all core features | C=0.3 | 0.3000 | 0.9768 |
| LogReg | all core features | C=1.0 | 1.0000 | 0.9772 |
| LogReg | compact features | C=0.0003 | 0.0003 | 0.9834 |
| LogReg | compact features | C=0.001 | 0.0010 | 0.9784 |
| LogReg | compact features | C=0.003 | 0.0030 | 0.9766 |
| LogReg | compact features | C=0.01 | 0.0100 | 0.9760 |
| LogReg | compact features | C=0.03 | 0.0300 | 0.9764 |
| LogReg | compact features | C=0.1 | 0.1000 | 0.9769 |
| LogReg | compact features | C=0.3 | 0.3000 | 0.9771 |
| LogReg | compact features | C=1.0 | 1.0000 | 0.9772 |
| Poisson+DC | poisson design | alpha=1.0 | 1.0000 | 0.9728 |
| Poisson+DC | poisson design | alpha=10.0 | 10.0000 | 0.9728 |
| Poisson+DC | poisson design | alpha=100.0 | 100.0000 | 0.9725 |
| Poisson+DC | poisson design | alpha=300.0 | 300.0000 | 0.9722 |
| Poisson+DC | poisson design | alpha=1000.0 | 1000.0000 | 0.9724 |
| Poisson+DC | poisson design | alpha=3000.0 | 3000.0000 | 0.9739 |
| Poisson+DC | poisson design | alpha=10000.0 | 10000.0000 | 0.9788 |
| Poisson+DC | poisson design | alpha=30000.0 | 30000.0000 | 0.9909 |

Chosen: `{'logreg_cols': 'core', 'logreg_C': 0.001, 'poisson_alpha': 300.0}`

## Pooled results
| model | log_loss | rps | brier | accuracy | macro_f1 | draw_pred_share | ll_95%_CI | ECE |
|---|---|---|---|---|---|---|---|---|
| Always home win | — | — | — | 0.4355 | 0.2023 | 0.0000 | — | — |
| Outcome rates | 1.0714 | 0.2356 | 0.6488 | 0.4355 | 0.2023 | 0.0000 | [1.0606, 1.0827] | 0.0323 |
| Elo only | 0.9812 | 0.2034 | 0.5828 | 0.5364 | 0.3926 | 0.0000 | [0.9612, 1.0016] | 0.0310 |
| LogReg | 0.9734 | 0.2010 | 0.5777 | 0.5399 | 0.3987 | 0.0000 | [0.9531, 0.9935] | 0.0216 |
| Poisson+DC | 0.9722 | 0.2009 | 0.5773 | 0.5368 | 0.3940 | 0.0000 | [0.9531, 0.9916] | 0.0235 |
| Average (LogReg+Poisson) | 0.9719 | 0.2007 | 0.5769 | 0.5355 | 0.3939 | 0.0000 | [0.9523, 0.9914] | 0.0211 |
| Bookmaker (margin removed) | 0.9557 | 0.1954 | 0.5655 | 0.5557 | 0.4131 | 0.0000 | [0.9359, 0.9761] | 0.0198 |

## Log loss by season
| model | 2019/20 | 2020/21 | 2021/22 | 2022/23 | 2023/24 | 2024/25 |
|---|---|---|---|---|---|---|
| Outcome rates | 1.0656 | 1.0985 | 1.0741 | 1.0484 | 1.0567 | 1.0851 |
| Elo only | 0.9785 | 1.0493 | 0.9641 | 0.9702 | 0.9328 | 0.9927 |
| LogReg | 0.9799 | 1.0334 | 0.9555 | 0.9668 | 0.9221 | 0.9828 |
| Poisson+DC | 0.9759 | 1.0281 | 0.9592 | 0.9693 | 0.9191 | 0.9818 |
| Average (LogReg+Poisson) | 0.9770 | 1.0298 | 0.9559 | 0.9674 | 0.9200 | 0.9816 |
| Bookmaker (margin removed) | 0.9722 | 0.9971 | 0.9367 | 0.9622 | 0.8995 | 0.9664 |

## Paired differences
| A − B | Δ log loss | 95% CI | verdict |
|---|---|---|---|
| LogReg  −  Elo only | -0.0078 | [-0.0133, -0.0027] | A better |
| Poisson+DC  −  Elo only | -0.0090 | [-0.0135, -0.0043] | A better |
| Average (LogReg+Poisson)  −  Elo only | -0.0093 | [-0.0140, -0.0046] | A better |
| Average (LogReg+Poisson)  −  LogReg | -0.0015 | [-0.0032, +0.0003] | not distinguishable |
| Average (LogReg+Poisson)  −  Poisson+DC | -0.0003 | [-0.0020, +0.0014] | not distinguishable |
| Elo only  −  Outcome rates | -0.0902 | [-0.1068, -0.0735] | A better |
| Average (LogReg+Poisson)  −  Bookmaker (margin removed) | 0.0163 | [+0.0099, +0.0226] | B better |
| Poisson+DC  −  Bookmaker (margin removed) | 0.0166 | [+0.0100, +0.0230] | B better |
| LogReg  −  Bookmaker (margin removed) | 0.0177 | [+0.0109, +0.0246] | B better |
| Elo only  −  Bookmaker (margin removed) | 0.0256 | [+0.0174, +0.0335] | B better |

![calibration](calibration_walkforward.png)