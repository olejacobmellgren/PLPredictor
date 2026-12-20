# Possession / xG experiment

622 identical matches.

| variant | log_loss | ll_95%_CI | rps | brier | accuracy |
|---|---|---|---|---|---|
| Main model as is (no refit) | 1.0064 | [0.9708, 1.0432] | 0.2057 | 0.6038 | 0.5064 |
| V1 stack: main log-odds only | 1.0081 | [0.9747, 1.0419] | 0.2059 | 0.6048 | 0.5000 |
| V2 stack + possession/xG/big chances/box/def. actions | 1.0091 | [0.9754, 1.0434] | 0.2054 | 0.6064 | 0.5016 |
| V3 stack + xG difference only | 1.0053 | [0.9731, 1.0369] | 0.2053 | 0.6036 | 0.5145 |
| D1 direct small-data LR, core features | 1.0251 | [0.9875, 1.0619] | 0.2096 | 0.6147 | 0.4984 |
| D2 direct small-data LR, core + detail features | 1.0219 | [0.9848, 1.0583] | 0.2084 | 0.6129 | 0.4952 |

| with − without | Δ log loss | 95% CI | verdict |
|---|---|---|---|
| V2 stack + possession/xG/big chances/box/def. actions − V1 stack: main log-odds only | 0.0010 | [-0.0143, +0.0155] | no clear difference |
| V3 stack + xG difference only − V1 stack: main log-odds only | -0.0028 | [-0.0111, +0.0051] | no clear difference |
| D2 direct small-data LR, core + detail features − D1 direct small-data LR, core features | -0.0032 | [-0.0085, +0.0019] | no clear difference |
| V1 stack: main log-odds only − Main model as is (no refit) | 0.0017 | [-0.0076, +0.0110] | no clear difference |

| C (detail stack) | Δ log loss vs V1 | 95% CI |
|---|---|---|
| 0.0300 | -0.0027 | [-0.0154, +0.0091] |
| 0.1000 | 0.0010 | [-0.0143, +0.0155] |
| 0.3000 | 0.0074 | [-0.0101, +0.0241] |
| 1.0000 | 0.0138 | [-0.0057, +0.0322] |

Decision: DROP the detailed features in the main probabilities.
