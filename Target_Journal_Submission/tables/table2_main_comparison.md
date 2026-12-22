**Deployment loss, optimism and interval coverage per selection rule, paired over 29 held-out deployment groups. p-values compare each rule with GEB-Select.**

| Selection rule | Mean deployment loss [95% CI] | Mean optimism [95% CI] | Runs reporting optimistically | Interval coverage [95% CI] | p (Wilcoxon) | p (Holm) | Effect size $r_{rb}$ |
|---|---|---|---|---|---|---|---|
| CV argmin (current practice) | 0.1588 [0.1191, 0.2026] | -0.0093 [-0.0513, +0.0309] | 59% | — | 0.6547 | 1.0000 | -0.33 |
| 1-SE rule | 0.1733 [0.1262, 0.2270] | -0.0102 [-0.0595, +0.0364] | 45% | — | 0.6274 | 1.0000 | +0.12 |
| TT correction | 0.1588 [0.1191, 0.2026] | +0.0190 [-0.0243, +0.0636] | 41% | — | 0.6547 | 1.0000 | -0.33 |
| BBC-CV (sample) | 0.1588 [0.1191, 0.2026] | -0.0198 [-0.0631, +0.0193] | 59% | 0.34 [0.20, 0.53] | 0.6547 | 1.0000 | -0.33 |
| BBC-CV (group) | 0.1588 [0.1191, 0.2026] | +0.0104 [-0.0318, +0.0525] | 45% | 0.69 [0.51, 0.83] | 0.6547 | 1.0000 | -0.33 |
| Nested LOGO-CV | 0.1588 [0.1191, 0.2026] | +0.0069 [-0.0368, +0.0513] | 48% | 0.66 [0.47, 0.80] | 0.6547 | 1.0000 | -0.33 |
| GEB-Select (proposed) | 0.1594 [0.1195, 0.2031] | -0.0049 [-0.0468, +0.0357] | 52% | 0.72 [0.54, 0.85] | — | — | — |
