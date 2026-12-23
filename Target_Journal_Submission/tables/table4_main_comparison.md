**Deployment loss, optimism and interval coverage per selection rule, paired over 29 held-out deployment groups. p-values compare each rule with GEB-Select.**

| Selection rule | Mean deployment loss [95% CI] | Mean optimism [95% CI] | Runs reporting optimistically | Interval coverage [95% CI] | p (Wilcoxon) | p (Holm) | Effect size $r_{rb}$ |
|---|---|---|---|---|---|---|---|
| CV argmin (current practice) | 0.2049 [0.1604, 0.2527] | +0.0168 [-0.0200, +0.0570] | 55% | — | — | — | — |
| 1-SE rule | 0.2136 [0.1687, 0.2615] | +0.0114 [-0.0267, +0.0526] | 45% | — | 0.2301 | 1.0000 | +0.26 |
| TT correction | 0.2049 [0.1604, 0.2527] | -0.0099 [-0.0494, +0.0318] | 39% | — | nan | nan | +nan |
| BBC-CV (sample) | 0.2049 [0.1604, 0.2527] | +0.0104 [-0.0251, +0.0511] | 50% | 0.42 [0.28, 0.58] | nan | nan | +nan |
| BBC-CV (group) | 0.2049 [0.1604, 0.2527] | -0.0084 [-0.0458, +0.0325] | 39% | 0.68 [0.53, 0.81] | nan | nan | +nan |
| Nested LOGO-CV | 0.2049 [0.1604, 0.2527] | -0.0075 [-0.0466, +0.0346] | 42% | 0.63 [0.47, 0.77] | nan | nan | +nan |
| GEB-Select (proposed) | 0.2061 [0.1613, 0.2543] | +0.0112 [-0.0257, +0.0518] | 47% | 0.71 [0.55, 0.83] | 0.2850 | 1.0000 | +0.67 |
