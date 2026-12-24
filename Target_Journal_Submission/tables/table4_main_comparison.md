**Deployment loss, optimism and interval coverage per selection rule, paired over 38 held-out deployment groups. p-values compare each rule with the cross-validated minimum, which is current practice. An em dash in the test columns means the rule selected the identical pipeline on every unit, so every paired difference is exactly zero and no paired test exists.**

| Selection rule | Mean deployment loss [95% CI] | Mean optimism [95% CI] | Runs reporting optimistically | Interval coverage [95% CI] | p (Wilcoxon) | p (Holm) | Effect size (rank-biserial r) |
|---|---|---|---|---|---|---|---|
| CV argmin (current practice) | 0.1830 [0.1388, 0.2295] | +0.0285 [-0.0081, +0.0706] | 39% | — | — | — | — |
| 1-SE rule | 0.1839 [0.1425, 0.2280] | +0.0088 [-0.0252, +0.0479] | 45% | — | 0.3669 | 1.0000 | +0.18 |
| TT correction | 0.1830 [0.1388, 0.2295] | -0.0064 [-0.0458, +0.0370] | 32% | — | — | — | — |
| BBC-CV (sample) | 0.1830 [0.1388, 0.2295] | +0.0281 [-0.0095, +0.0715] | 42% | 0.11 [0.04, 0.24] | — | — | — |
| BBC-CV (group) | 0.1830 [0.1388, 0.2295] | +0.0013 [-0.0370, +0.0443] | 32% | 0.61 [0.45, 0.74] | — | — | — |
| Nested LOGO-CV | 0.1830 [0.1388, 0.2295] | +0.0026 [-0.0370, +0.0470] | 32% | 0.42 [0.28, 0.58] | — | — | — |
| GEB-Select (this work) | 0.1820 [0.1379, 0.2285] | +0.0213 [-0.0153, +0.0632] | 39% | 0.68 [0.53, 0.81] | 0.4990 | 1.0000 | -0.29 |
