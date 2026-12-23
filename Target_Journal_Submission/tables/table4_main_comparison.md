**Deployment loss, optimism and interval coverage per selection rule, paired over 29 held-out deployment groups. p-values compare each rule with GEB-Select.**

| Selection rule | Mean deployment loss [95% CI] | Mean optimism [95% CI] | Runs reporting optimistically | Interval coverage [95% CI] | p (Wilcoxon) | p (Holm) | Effect size $r_{rb}$ |
|---|---|---|---|---|---|---|---|
| CV argmin (current practice) | 0.1439 [0.0975, 0.1960] | +0.0314 [-0.0131, +0.0829] | 38% | — | — | — | — |
| 1-SE rule | 0.1452 [0.1021, 0.1947] | +0.0115 [-0.0311, +0.0601] | 41% | — | 0.4073 | 1.0000 | +0.19 |
| TT correction | 0.1439 [0.0975, 0.1960] | -0.0087 [-0.0570, +0.0439] | 31% | — | nan | nan | +nan |
| BBC-CV (sample) | 0.1439 [0.0975, 0.1960] | +0.0290 [-0.0170, +0.0828] | 38% | 0.10 [0.04, 0.26] | nan | nan | +nan |
| BBC-CV (group) | 0.1439 [0.0975, 0.1960] | -0.0003 [-0.0470, +0.0521] | 31% | 0.62 [0.44, 0.77] | nan | nan | +nan |
| Nested LOGO-CV | 0.1439 [0.0975, 0.1960] | +0.0018 [-0.0466, +0.0561] | 31% | 0.41 [0.26, 0.59] | nan | nan | +nan |
| GEB-Select (proposed) | 0.1427 [0.0964, 0.1944] | +0.0230 [-0.0217, +0.0747] | 38% | 0.76 [0.58, 0.88] | 0.7150 | 1.0000 | -0.20 |
