**Absolute performance of the pipeline current practice selects, in terms an analyst can judge. RPD is the reference standard deviation of the held-out group divided by the error achieved on it. For the classification problems the comparison is with a constant predictor, whose balanced accuracy is 1/C.**

| Problem | Task | Mean loss of current practice | Reference SD in the held-out group | RPD | Loss of a constant predictor | Ratio to constant predictor | Groups |
|---|---|---|---|---|---|---|---|
| austrian_P | regression | 0.416 | 0.377 | 0.90 | — | — | 5 |
| austrian_SOC | regression | 0.163 | 0.256 | 1.65 | — | — | 6 |
| austrian_pH | regression | 0.720 | 0.672 | 0.92 | — | — | 5 |
| gas_drift | classification | 0.211 | — | — | 0.818 | 0.26 | 10 |
| quebec_SOM | regression | 0.133 | 0.241 | 1.94 | — | — | 8 |
| quebec_clay | regression | 104.131 | 150.029 | 1.50 | — | — | 8 |
| quebec_pH | regression | 0.462 | 0.582 | 1.27 | — | — | 8 |
| sers_devices | classification | 0.005 | — | — | 0.950 | 0.00 | 5 |
