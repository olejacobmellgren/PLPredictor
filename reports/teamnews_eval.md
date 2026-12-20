# Team news evaluation

607 identical matches.

| variant | log_loss | ll_95%_CI | rps | brier | accuracy |
|---|---|---|---|---|---|
| main model as is | 1.0045 | [0.9679, 1.0417] | 0.2056 | 0.6028 | 0.5074 |
| control: refit on main log-odds only | 1.0056 | [0.9718, 1.0390] | 0.2056 | 0.6035 | 0.5041 |
| EARLY mode: + injuries/suspensions | 1.0277 | [0.9911, 1.0639] | 0.2101 | 0.6178 | 0.4909 |
| LINEUP mode: + injuries + confirmed XI | 1.0415 | [1.0027, 1.0810] | 0.2117 | 0.6248 | 0.4975 |
| (diagnostic) lineup features only, no injuries | 1.0171 | [0.9811, 1.0540] | 0.2070 | 0.6098 | 0.4992 |

| comparison | Δ log loss | 95% CI | verdict |
|---|---|---|---|
| early team news vs control | 0.0221 | [+0.0102, +0.0349] | clearly hurts |
| early team news vs main model | 0.0231 | [+0.0073, +0.0386] | clearly hurts |
| lineup mode vs control | 0.0359 | [+0.0179, +0.0546] | clearly hurts |
| lineup mode vs early mode | 0.0138 | [+0.0011, +0.0268] | clearly hurts |
| control vs main (refit effect) | 0.0010 | [-0.0090, +0.0108] | no clear difference |

|    |   tn_d_miss_share |   tn_d_miss_att |   tn_d_miss_def |   tn_h_gk_out |   tn_a_gk_out |   tn_d_xi_att |   tn_d_xi_def |   tn_h_changes |   tn_a_changes |
|:---|------------------:|----------------:|----------------:|--------------:|--------------:|--------------:|--------------:|---------------:|---------------:|
| H  |            -0.018 |           0.076 |           0.011 |         0.001 |        -0.01  |         0.149 |         0.032 |         -0.125 |          0.069 |
| D  |             0.004 |          -0.117 |           0.009 |        -0.008 |        -0.046 |        -0.03  |        -0.048 |          0.033 |         -0.02  |
| A  |             0.014 |           0.041 |          -0.02  |         0.007 |         0.056 |        -0.12  |         0.016 |          0.092 |         -0.049 |

Decision: `{'early_team_news_in_probabilities': False, 'lineup_team_news_in_probabilities': False, 'n_matches': 607}`
