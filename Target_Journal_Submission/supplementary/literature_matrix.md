# Literature matrix and gap analysis

Every row was built from the record retrieved for that DOI (title, venue, year from
Crossref or OpenAlex; problem and approach from the indexed abstract, reproduced in
`key_abstracts.txt`). Cells that the retrieved record does not establish are marked
*not assessed* rather than filled in from assumption.

## A. Selection bias in cross-validation (machine-learning / statistics line)

| Paper | Year | Venue | Problem addressed | Method | Resampling unit | Corrects point estimate? | Gives interval? | Handles group structure? | Changes which model is selected? | Gap it leaves |
|---|---|---|---|---|---|---|---|---|---|---|
| Varma & Simon, `10.1186/1471-2105-7-91` | 2006 | BMC Bioinformatics | CV error of a tuned classifier is a biased estimate of true error | Nested (double) CV | samples (i.i.d.) | yes | no | no | no | Needs refitting; assumes exchangeable samples; estimates the *procedure*, not the deployed model |
| Tibshirani & Tibshirani, `10.1214/08-aoas224` | 2009 | Ann. Appl. Statist. | Downward bias of the CV minimum | Fold-wise gap between global and per-fold best, added to the estimate | folds | yes | no | no | **no** | A single additive constant for all candidates; no interval; i.i.d. folds |
| Cawley & Talbot (JMLR, no DOI) | 2010 | JMLR | Over-fitting in model selection and the resulting selection bias in performance evaluation | Analysis + nested protocols | samples | partly | no | no | no | Diagnoses the problem; does not provide a group-aware estimator |
| Krstajić et al., `10.1186/1758-2946-6-10` | 2014 | J. Cheminformatics | High variance of CV-based selection and assessment in QSAR | Repeated grid-search CV; repeated nested CV | samples | yes | variance reported | no | no | Repetition reduces variance but not group-level bias |
| Baumann & Baumann, `10.1186/s13321-014-0047-1` | 2014 | J. Cheminformatics | Reliable prediction-error estimation under model uncertainty | Double (nested) CV with a studied parameterisation | samples | yes | no | no | no | Confirms nested CV is unbiased for i.i.d. data; outer-loop variability is the limitation |
| Tsamardinos et al., `10.1007/s10994-018-5714-4` | 2018 | Machine Learning | Optimistic bias of the best configuration's CV score | **BBC-CV**: bootstrap the selection on the pooled out-of-sample prediction matrix, no refitting | **samples** | yes | yes (bootstrap) | **no** | no | Explicitly built on resampling *samples*; group structure breaks the exchangeability it needs |
| Lei, `10.1080/01621459.2019.1672556` | 2019 | JASA | CV ignores uncertainty in the test sample and over-fits | **CVC**: returns a confidence *set* of candidate models | samples | n/a | set of models | no | yes (restricts the set) | Returns a set, not a deployment estimate for a new group |
| Vabalas et al., `10.1371/journal.pone.0224365` | 2019 | PLOS ONE | Validation bias at small sample size | Simulation comparison of protocols | samples | — | no | no | no | Small-n focus; no group shift |
| Wainer & Cawley, `10.1016/j.eswa.2021.115222` | 2021 | Expert Syst. Appl. | Whether nested CV is worth its cost | Empirical comparison | samples | — | no | no | no | Argues nested CV is often unnecessary **for i.i.d. data**; silent on grouped data |

## B. Structured / blocked cross-validation

| Paper | Year | Venue | Problem addressed | Method | Addresses selection bias at group level? | Gap |
|---|---|---|---|---|---|---|
| Roberts et al., `10.1111/ecog.02881` | 2017 | Ecography | Random CV underestimates predictive error for temporally / spatially / hierarchically structured data | Block cross-validation; recommends blocking whenever dependence exists | **no** — treats estimation of error, not the bias induced by *choosing* among many candidates on few blocks | Establishes that blocking is necessary; does not analyse what happens when hundreds of candidates compete over a handful of blocks |
| Schmidinger et al., `10.1002/cem.70026` | 2025 | J. Chemometrics | Data and *parameter* leakage in chemometric validation; LOO vs LMO scaling | Demonstration of leakage mechanisms; names "parameter leakage" when CV is used for hyper-parameter or variable selection | identifies the effect qualitatively | No estimator, no group-level treatment, no deployment-shift analysis |
| Schmidinger et al., `10.1002/cem.70036` | 2025 | J. Chemometrics | How NIRS regression models are actually validated | Systematic review | no | Documents that many studies rely on CV alone and are therefore over-optimistic; calls for rigour without supplying a correction |
| Rodionova et al., `10.1016/j.aca.2025.344838` | 2025 | **Analytica Chimica Acta** | Overfitting from inadequate validation, faulty preprocessing and **biased model selection** | Tutorial; practical guidelines | names it as a cause | **Explicitly identifies biased model selection as a problem and asks for robust protocols, but provides no quantitative estimator** |
| Kucheryavskiy et al., `10.1016/j.aca.2023.341096` | 2023 | **Analytica Chimica Acta** | Validation of chemometric models | Procrustes cross-validation (generates a validation set by Procrustean rules) | no | Improves the *validation set*; does not correct selection over many candidates, nor target a new group |
| Engstrøm et al., `10.1002/cem.70008` | 2025 | J. Chemometrics | Cost of partition-based CV with centring/scaling; avoiding preprocessing leakage | Fast exact algorithms for X'X, X'Y | no | Makes CV cheaper and leakage-free; orthogonal to the selection question |

## C. Calibration transfer and distribution shift in analytical chemistry

| Paper | Year | Venue | Problem | Approach | Selection under shift? | Gap |
|---|---|---|---|---|---|---|
| Workman, `10.1177/0003702817736064` | 2018 | Appl. Spectroscopy | Instrument-to-instrument differences defeat a single calibration | Review of calibration-transfer techniques | no | Confirms deployment shift is the central practical problem; selection statistics not considered |
| Malli et al., `10.1016/j.chemolab.2016.12.008` | 2016 | Chemom. Intell. Lab. Syst. | Transfer without standards | Evaluation of standard-free techniques | no | Method comparison; no selection-bias treatment |
| Mishra et al., `10.1016/j.trac.2020.116045` | 2020 | TrAC | No single preprocessing is best; artefacts remain | Ensemble / fusion of multiple preprocessings | **partly** — sidesteps choosing one | Avoids the selection problem by averaging; does not quantify or correct the bias when a choice *is* made |
| Sugiyama et al. (JMLR, no DOI) | 2007 | JMLR | Model selection under covariate shift | **IWCV**: importance-weighted CV | yes, for covariate shift with density ratios | Needs target-domain inputs and reliable density ratios in high dimension; does not address the few-groups winner's curse |
| Viscarra Rossel et al., `10.1016/j.earscirev.2016.01.012` | 2016 | Earth-Sci. Rev. | A global soil spectral library | Library construction and modelling | no | Establishes the multi-site deployment setting |
| Wadoux et al., `10.1111/ejss.13071` | 2021 | Eur. J. Soil Sci. | Data-driven soil research practice | Perspective | no | Context for site-structured validation |

## What exists, what is missing

**WHAT EXISTS.** (i) The i.i.d. winner's curse is well understood and has three
established corrections — nested CV, the Tibshirani–Tibshirani fold-gap correction,
and BBC-CV — of which BBC-CV is the most efficient and most general. (ii) It is
established, in ecology and increasingly in chemometrics, that random cross-validation
underestimates predictive error for structured data and that blocked/grouped splitting
is the correct remedy. (iii) Calibration transfer is a mature field that documents how
badly models degrade across instruments and campaigns. (iv) A 2025 tutorial in the
target journal explicitly names biased model selection as a cause of overfitting.

**WHAT IT FAILS TO ADDRESS.** All three established corrections resample the unit they
assume to be exchangeable — the *sample* (BBC-CV, nested CV as usually applied) or the
*fold* (Tibshirani–Tibshirani). When the quantity of interest is performance on a new
instrument, site or campaign, the exchangeable unit is the **group**, and analytical
datasets contain very few of them: four benchmarks assembled here have G = 5, 6, 8 and
10. Nothing in the literature retrieved here (a) quantifies how large the winner's
curse becomes when a few hundred candidate pipelines compete over 5–10 groups,
(b) notes that this bias is **not constant across candidates** — candidates whose
performance varies more across groups are more likely to win the argmin and are
therefore systematically over-selected, (c) separates the resulting deployment
optimism into a selection component, a shift component and their interaction, or
(d) supplies an interval for the loss on the *next* group.

**WHY IT MATTERS.** If selection preferentially picks group-fragile pipelines, then
the standard workflow does not merely report an optimistic number — it *ships a worse
instrument*. That is a different and more consequential failure than an inflated
performance figure, and it predicts the widely reported experience that chemometric
calibrations degrade on transfer more than their validation statistics suggest.

**WHAT THIS WORK ADDS.** An exact three-term decomposition of deployment optimism
measurable with a nested group design; evidence on four analytical benchmarks and in
simulation for the sign and size of each term, including the interaction; and
GEB-Select, an empirical-Bayes selection rule that operates on the already-computed
group-by-candidate loss matrix, needs no extra model fitting, and returns both a
shrunken estimate and a predictive interval for the next group.

**HOW IT IS VERIFIED.** Every claim is measured against ground truth obtained by
holding out an entire group, running the complete selection procedure on the remaining
groups only, and then evaluating *every* candidate on the held-out group — so the true
loss of whatever a rule selects is known exactly and no rule can be favoured by the
evaluation.
