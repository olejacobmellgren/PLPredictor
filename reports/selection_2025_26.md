# Model selection on 2025/26

| model | log_loss | rps | brier | accuracy | macro_f1 | draw_pred_share | ll_95%_CI | ECE | ll_temp_scaled | T |
|---|---|---|---|---|---|---|---|---|---|---|
| Outcome rates | 1.0820 | 0.2278 | 0.6552 | 0.4263 | 0.1993 | 0.0000 | [1.0550, 1.1099] | 0.0210 | 1.0801 | 1.1490 |
| Elo only | 1.0267 | 0.2092 | 0.6176 | 0.4737 | 0.3460 | 0.0000 | [0.9811, 1.0719] | 0.0520 | 1.0251 | 1.0620 |
| LogReg | 1.0257 | 0.2080 | 0.6163 | 0.4763 | 0.3538 | 0.0000 | [0.9799, 1.0705] | 0.0593 | 1.0251 | 1.0237 |
| Poisson+DC | 1.0221 | 0.2072 | 0.6139 | 0.4868 | 0.3571 | 0.0000 | [0.9803, 1.0650] | 0.0447 | 1.0224 | 0.9828 |
| XGBoost | 1.0346 | 0.2102 | 0.6217 | 0.4737 | 0.3505 | 0.0000 | [0.9903, 1.0791] | 0.0630 | 1.0338 | 1.0253 |
| Avg LogReg+Poisson | 1.0231 | 0.2074 | 0.6146 | 0.4868 | 0.3607 | 0.0000 | [0.9797, 1.0668] | 0.0415 | 1.0232 | 0.9953 |
| Avg LogReg+Poisson+XGB | 1.0262 | 0.2081 | 0.6165 | 0.4842 | 0.3591 | 0.0000 | [0.9828, 1.0697] | 0.0530 | 1.0263 | 0.9939 |
| Bookmaker (margin removed) | 1.0139 | 0.2051 | 0.6092 | 0.4868 | 0.3653 | 0.0000 | [0.9700, 1.0582] | 0.0410 | — | — |

| A − B | Δ log loss | 95% CI | verdict |
|---|---|---|---|
| Avg LogReg+Poisson − LogReg | -0.0026 | [-0.0066, +0.0016] | not distinguishable |
| Avg LogReg+Poisson − Poisson+DC | 0.0010 | [-0.0032, +0.0049] | not distinguishable |
| Avg LogReg+Poisson − XGBoost | -0.0115 | [-0.0197, -0.0033] | A better |
| Avg LogReg+Poisson+XGB − Avg LogReg+Poisson | 0.0031 | [+0.0004, +0.0057] | B better |
| XGBoost − Poisson+DC | 0.0124 | [+0.0030, +0.0219] | B better |
| Avg LogReg+Poisson − Elo only | -0.0036 | [-0.0146, +0.0075] | not distinguishable |
| Avg LogReg+Poisson − Bookmaker (margin removed) | 0.0092 | [-0.0061, +0.0242] | not distinguishable |

Chosen main model: **Avg LogReg+Poisson**
