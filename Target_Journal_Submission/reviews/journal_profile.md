# Journal profile — *Analytica Chimica Acta* (Elsevier, ISSN 0003-2670)

Compiled 2026-12-24 for the internal review programme in `reviews/`. Everything below is
either measured from primary bibliographic sources (Crossref, OpenAlex, PubMed/NCBI) or
read from a paper's full text where that text was reachable. **Nothing here is recalled
from memory, and no paper, reviewer comment or journal rule has been invented.**

## 1. What could and could not be retrieved

| Source | Result |
|---|---|
| Crossref REST API (journal metadata, per-article records) | **reachable**, used throughout |
| OpenAlex (open-access status, alternative locations) | **reachable**, used throughout |
| PubMed/NCBI E-utilities (abstracts, acceptance dates) | **reachable**, used throughout |
| ScienceDirect article pages and PDFs | **HTTP 403 for every attempt**, on 2026-12-23 and again on 2026-12-24 |
| The journal's Guide for Authors page | **not retrievable** — it is served from ScienceDirect, which refuses this client |
| Clarivate JCR (impact factor, quartile) | subscription-only, **not retrievable** |
| Published peer-review reports | **none exist to read.** A Crossref query for records of type `peer-review` in this journal returns **0**. The journal does not appear to publish review reports, so no real reviewer comments were available and none are quoted anywhere in this profile or in the reviews that follow. |

**Consequence for this programme.** The author-facing rules used below (abstract limit,
highlight count and length, declaration sections, reference style) are the ones already
encoded in this repository's manuscript builder, which took them from the journal's
published practice rather than from the Guide for Authors. They remain **unverified
against the journal's own current page** and a human author must re-check them before
submission. Everything else in this profile is measured from the papers themselves.

## 2. The comparison set

Twenty candidate articles were retrieved by searching the journal's Crossref record for
chemometrics, multivariate calibration, cross-validation and calibration-transfer work
published from 2023 onward; one DOI failed to resolve and was dropped, leaving **19**.
Twelve are open access (11 hybrid, 1 green); seven are closed. Abstracts were obtained
from PubMed for 18 of the 19.

**Full text was read for two.** Both were reached through repository copies, because
ScienceDirect refuses this client:

- *Locally-weighted-RoBoost-PLS* (ACA 2025, 1362, 344167) — read in full from HAL
  (https://hal.inrae.fr/hal-05085999), 12 pages.
- *Bin Latent Transformer (BiLT)* (ACA 2026, 346699) — read in full from the author's
  arXiv copy (https://arxiv.org/pdf/2605.11829), 28 pages in preprint format.

For the other 17 the evidence is the abstract and the bibliographic record, and the
profile says so wherever it matters.

| Paper | Year | Refs | Access | Evidence read | Link |
|---|---|---|---|---|---|
| Calibration set reduction by iterative alternating reduction of predictive variables and | 2027 | 30 | hybrid | abs | https://doi.org/10.1016/j.aca.2026.346468 |
| Cross-study validation and guidance for resampling approaches for partial least squares  | 2026 | 66 | closed | abs | https://doi.org/10.1016/j.aca.2026.345655 |
| Old advice on multivariate calibration: still in force, but not always followed. A tutor | 2026 | 36 | closed | abs | https://doi.org/10.1016/j.aca.2026.345155 |
| The importance of choosing a proper validation strategy in predictive models. Part 2: Re | 2026 | 63 | hybrid | abs | https://doi.org/10.1016/j.aca.2025.344838 |
| When spectral libraries are too complex to search: Evolutionary subset selection for dom | 2026 | 40 | hybrid | abs | https://doi.org/10.1016/j.aca.2026.345651 |
| UCT-LMIR: A standard-free unsupervised calibration transfer method without model recalib | 2026 | 38 | closed | abs | https://doi.org/10.1016/j.aca.2026.346104 |
| Transfer of multivariate calibrations for potentiometric multisensor systems to account  | 2026 | 38 | closed | abs | https://doi.org/10.1016/j.aca.2026.345387 |
| Bin Latent Transformer (BiLT): A shift-invariant autoencoder for calibration-free spectr | 2026 | 23 | green | none | https://doi.org/10.1016/j.aca.2026.346699 |
| Measurement uncertainty evaluation from analytical validation data: Asymmetric coverage  | 2026 | 27 | hybrid | abs | https://doi.org/10.1016/j.aca.2026.346327 |
| XYOnion: a layer-based method for splitting datasets into calibration and validation sub | 2025 | 23 | hybrid | abs | https://doi.org/10.1016/j.aca.2025.344229 |
| Collinear datasets augmentation using Procrustes validation sets | 2025 | 15 | hybrid | abs | https://doi.org/10.1016/j.aca.2025.343913 |
| Locally-weighted-RoBoost-PLS: a multivariate calibration approach to simultaneously cope | 2025 | 39 | hybrid | abs | https://doi.org/10.1016/j.aca.2025.344167 |
| Prediction of cross-linking properties in rubber-based materials by means of TD-NMR and  | 2025 | 66 | hybrid | abs | https://doi.org/10.1016/j.aca.2025.344155 |
| Calibration transfer via filter learning | 2024 | 35 | closed | abs | https://doi.org/10.1016/j.aca.2024.342404 |
| Enhanced data point importance: Layered significance of variables in multivariate calibr | 2024 | 37 | closed | abs | https://doi.org/10.1016/j.aca.2024.343357 |
| A linear validation method of analytical procedures based on the double logarithm functi | 2024 | 26 | closed | abs | https://doi.org/10.1016/j.aca.2024.342695 |
| Procrustes cross-validation of multivariate regression models | 2023 | 15 | hybrid | abs | https://doi.org/10.1016/j.aca.2023.341096 |
| The importance of choosing a proper validation strategy in predictive models. A tutorial | 2023 | 35 | hybrid | abs | https://doi.org/10.1016/j.aca.2023.341532 |
| The role of biospectroscopy and chemometrics as enabling technologies for upcycling of r | 2023 | 91 | hybrid | abs | https://doi.org/10.1016/j.aca.2023.342005 |

## 3. What the journal's chemometrics papers look like

**Contribution size.** The typical accepted contribution is *one* method, or one focused
evaluation, carried end to end. Examples from the set: XYOnion proposes a single dataset-
splitting algorithm (2025, 344229); Procrustes cross-validation proposes a single
resampling scheme (2023, 341096); LW-RoBoost-PLS combines local weighting with a robust
boosting PLS and nothing else (2025, 344167). Papers that are evaluations rather than
methods are explicitly framed as tutorials or guidance: *"In this tutorial study, we
systematically evaluated how common resampling methods influence model selection…"*
(2026, 345655) and *"Old advice on multivariate calibration: still in force, but not
always followed. A tutorial"* (2026, 345155).

**This matters for our manuscript.** Ours is an evaluation with a negative headline, and
the journal clearly accepts that shape — but the accepted examples label themselves
tutorials or guidance and lead with what the reader should do. Two of the four closest
comparators are explicitly tutorials.

**Number of datasets.** Highly variable, and lower than ours at the median.

- LW-RoBoost-PLS (full text): **two** — one simulated, one real industrial ABS dataset.
- BiLT (full text): **one** experimental benchmark (496 liquid-phantom samples) plus one
  simulated spectrometer condition.
- XYOnion (abstract): *"tested on both simulated and real datasets"* — simulated plus
  real, count not stated in the abstract.
- Cross-study validation of PLS-DA resampling (abstract): **twelve** independent
  spectroscopic datasets — the largest in the set, and the closest peer to our design.

Our manuscript uses five public libraries giving eleven prediction problems and 38 primary
deployment groups. That is above the median for this journal and second only to the
twelve-dataset resampling study among the papers examined. **Dataset count is not a
weakness of our submission relative to this journal.**

**Baselines.** Comparison against the established alternatives is routine and named
explicitly in abstracts: XYOnion is *"systematically compared against commonly used
methods such as random splitting, Kennard-Stone, SPXY, and Onion"*; the resampling study
compares bootstrap, jackknife, LOOCV, Venetian blinds and K-fold. Ours compares thirteen
selection rules including the 1-SE rule, the Tibshirani–Tibshirani correction, BBC-CV in
two forms and nested leave-one-group-out CV. **Baseline coverage is at or above the norm.**

**Statistics.** The journal's recent chemometrics papers do use formal inference, and the
closest comparator uses a Bayesian method: *"A Bayesian Bradley-Terry analysis revealed
that K-fold cross-validation with five folds consistently produced the least biased
estimates"* (2026, 345655). The 2026 tutorial names *"the proper statistical comparison of
root mean square prediction errors for different models"* as one of three issues the field
neglects. Our Wilcoxon/Friedman/Holm framework with bootstrap intervals is defensible, and
the paper already cites Benavoli et al. on Bayesian comparison; a reviewer familiar with
345655 may ask why a Bayesian analysis was not used. Our answer — that we report the
bound each null implies and the minimum detectable effect — is available but is currently
made in Section 4.5 rather than anywhere a reader looking for it would land.

**Ablations.** Present where a method has components. LW-RoBoost-PLS examines its
weighting and robustness parts separately. Ours has Table S2 and Figure S1.

**Structure.** Both full texts follow Introduction → Materials and methods (or Methods) →
Results and discussion → Conclusions, with numbered subsections, which is what our
manuscript already does.

**Length.** The journal version of LW-RoBoost-PLS is 12 pages including figures and
references. Journal typeset pages are not comparable with our 15,657-word manuscript
directly, but the comparison is worth stating plainly: **our manuscript is long for this
journal**, and the supplement already carries ten tables. This is the single clearest
structural difference between our submission and the accepted work examined.

**References.** Median 36, range 15–91 across the 19 papers. Ours has 35. **Normal.**

**Authors.** Median 3, range 1–12.

**Figures.** Figure counts could not be measured for the 17 papers whose full text is
unreachable, so no claim is made about the journal's typical figure count. Our manuscript
has 8 figures and 5 tables in the main text.

## 4. Likely reviewer concerns for *our* manuscript

Derived from what this journal's accepted papers emphasise, not from any real review:

1. **Length and density.** Fourteen results subsections and 15,657 words against a
   comparator typeset at 12 pages. The most likely editorial request.
2. **"What should I do on Monday?"** The accepted evaluations are framed as tutorials
   with explicit guidance. Ours states a practical consequence but is organised as a
   measurement.
3. **Why not a Bayesian comparison**, given 345655 and our own citation of Benavoli.
4. **Generality of the null.** Five libraries and classical pipelines only; no deep
   learning screened, which the 2026 tutorial (345155) treats as the live question in
   the field.
5. **Reference-method uncertainty.** 345155 names the uncertainty of the primary
   reference technique as a neglected issue. Our deployment losses are measured against
   reference values whose own uncertainty we do not propagate.
6. **Scope.** The work is methodological and must read as analytical chemistry rather than
   as machine learning. Our data are instrumental and our units are analytical, which
   helps; the framing has been checked against this before.

## 5. Honest limits of this profile

- The Guide for Authors was not readable; author-facing rules are unverified.
- Full text was read for 2 of 19 papers. Statements about the other 17 rest on abstracts
  and metadata, and are marked as such above.
- No real reviewer comments were available for any paper in this journal, because it
  publishes none. Every concern in Section 4 is inferred by me from accepted papers.
- The impact factor and JCR quartile remain unverified, as recorded in
  `journal_selection/selected_journal.md`.
