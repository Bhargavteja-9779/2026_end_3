# Experimental design

## Status of this document — what was pre-specified and what was not

The protocol, the benchmarks, the candidate grid, the leakage controls and the
statistical tests in this document were fixed **before** the full experiment was run
and have not been changed since. Two things did change after a pilot run, and both are
recorded here rather than silently absorbed, because the second one changed the paper:

1. **Mechanical corrections** (no hypothesis affected): the sign convention for
   "optimism" was flipped so that positive means over-optimistic; the per-sample loss
   used by the sample-level bootstrap was re-scaled so that its mean reproduces the
   balanced-accuracy loss every other rule uses; and the nominal level of the intervals
   produced by `bbc_sample`, `bbc_group` and `nested_logo` was made configurable,
   because they had been hard-coded at 95 % while `geb_select` used 90 %, which made the
   coverage comparison not like-for-like. The pilot run was discarded and re-run after
   that last fix.

2. **A change of question after the pilot refuted the original hypothesis.** The study
   was designed around the hypothesis that a *group-level winner's curse* makes
   cross-validated selection prefer pipelines that transfer badly, and that an
   empirical-Bayes rule correcting for it would therefore deploy better pipelines. The
   pilot measured the opposite: the within-distribution selection term was small and not
   statistically resolvable, the shift term was large, and no selection rule — including
   the empirical-Bayes rule — deployed a materially better pipeline than the plain
   argmin. The paper was re-centred on the comparative question the data do answer
   (*which of the two blamed mechanisms is actually large?*), the empirical-Bayes rule
   was reframed from "our proposal" to "the sharpest available test of the hypothesis",
   and several analyses were **added** in order to establish why the result is a real
   property of chemometric grids rather than an artefact of one rule or one dataset.
   See `research_log.md` for the chronology and the measurements that forced the change.

Everything added at step 2 is listed as **post-hoc** in the RQ table below. Nothing was
removed: every rule, test and benchmark specified before the pilot is still reported,
including the ones whose result is null.

## Research questions and the experiment that answers each

| RQ | Status | Question | Experiment | Primary output |
|---|---|---|---|---|
| RQ1 | pre-specified | How large is deployment optimism when a realistic chemometric pipeline grid is selected by cross-validation and then deployed on a new measurement group? | **E1** Ground-truth protocol, all five benchmarks | `raw_results.csv`, Table 2, Fig. 2 |
| RQ2 | pre-specified | Does group-aware validation remove it, as the blocked-CV literature implies? | **E2** Random (block-aware) CV vs leave-one-group-out CV, paired on the same units | `decomposition.csv`, Table 2 |
| RQ3 | pre-specified | Does deployment optimism decompose into selection bias, shift penalty and a non-zero **interaction**, and is the interaction positive — i.e. does selection prefer shift-fragile pipelines? | **E3** Three-term decomposition with an exact identity check | Table 2, Fig. 3 |
| RQ4 | pre-specified, **family widened post-hoc** | Can any rule computable from the group-by-candidate loss matrix select pipelines that deploy better than the argmin? | **E4** Paired comparison of 13 rules + oracle | Table 3, Fig. 4 |
| RQ5 | pre-specified, **widened post-hoc** | Do the next-group intervals attain nominal coverage, and how wide are they? | **E5** Coverage at four nominal levels | Table 3, Fig. 7 |
| RQ6 | pre-specified | How do the effects depend on the number of groups G, the number of candidates K, candidate correlation ρ and instability heterogeneity? | **E6** Controlled simulation sweep | `simulation.csv`, Table 6, Fig. 5 |
| RQ7 | pre-specified | Which components of the empirical-Bayes rule matter? | **E7** Ablation of shrinkage, heteroscedastic variances, effective candidate count | Table 5 |
| RQ8 | pre-specified | What does it cost? | **E8** Runtime accounting | §4.11 |
| RQ9 | **post-hoc** | *Why* does no rule beat the argmin — is the mechanism absent, or present but too small to see? | **E9** Separation ratio ρ = sd_k(μ_k)/mean_k(σ_k/√G) measured on the real grids; instability rank of the selected candidate, both unconditionally and within the one-SE tied set | `instability_rank.csv`, §4.5 |
| RQ10 | **post-hoc** | How much of the gap between current practice and the best candidate in the grid is real, and how much is the oracle's own selection luck? | **E10** Split-half oracle: choose on one half of the held-out group, score on the other | `headroom.csv`, Fig. 8 |
| RQ11 | **post-hoc** | How does the number of *validation groups* affect the result, holding the fitted models fixed? | **E11** Re-run selection on random subsets of the inner groups of the stored loss matrices | `group_count_sweep.csv`, Fig. 6 |

| RQ12 | **post-hoc** | What size of effect would this study have detected, so that the null results can be read as bounds rather than as absences of evidence? | **E12** Minimum detectable effect at 80 % power by bootstrap under the study's own Wilcoxon tests, with the hypothetical improvement applied only where a rule changes the selection | `power_analysis.csv`, §4.5 |
| RQ13 | **post-hoc** | Does the separation ratio *predict* the size of the selection term, so that it can be used as a diagnostic before a decision rather than as an explanation afterwards? | **E13** Rank correlation of ρ with the measured selection term across held-out groups, and of the design ρ with the argmin's relative regret across simulation configurations | `diagnostic.csv`, §4.6 |

RQ9–RQ13 re-use the stored loss matrices and refit nothing, so they add no degrees of
freedom to the model fitting; they are nonetheless post-hoc analyses of the same data
and are labelled as such in the manuscript.

## Ground-truth protocol (identical for every rule)

For each prediction problem and each deployment group *g*:

1. Remove group *g* entirely. The remaining groups are the **inner** data.
2. On the inner data compute, for every candidate *k*:
   - `S[g', k]` — leave-one-group-out loss over inner groups *g'* (the matrix every rule sees);
   - `cv_rand[f, k]` — block-aware random 5-fold CV loss, which is what most published chemometric studies report;
   - `loss_in[k]` — loss on a block-disjoint 25 % in-distribution holdout of the inner data;
   - pooled per-sample out-of-fold losses, for the sample-level bootstrap.
3. Train every candidate on **all** inner data and evaluate it on group *g*: `loss_out[k]`.
   This is the ground truth. Per-sample losses on group *g* are retained as well, which is
   what makes the split-half oracle of RQ10 possible without refitting.
4. Apply each selection rule to step-2 information only. Record the rule's chosen
   candidate `k̂`, its estimate, its interval, and the truth `loss_out[k̂]`.

Because the truth is measured for *every* candidate, the true loss of whatever a rule
picks is known exactly, and no rule can be advantaged by the evaluation.

**Unit of analysis:** one (prediction problem, held-out group) pair.

- **Primary tier** — exactly one prediction problem per spectral library, so no sample
  contributes to two units: gas-sensor class, SERS class, Austrian SOC, Québec SOM,
  NeoSpectra SOC.
- **Secondary tier** (pre-specified, because several conclusions are null and therefore
  depend on precision) — further soil properties measured on the *same* spectra:
  Austrian pH and phosphorus, Québec clay and pH, NeoSpectra pH and clay. Confidence
  intervals for the secondary
  tier come from a bootstrap that resamples **whole spectral libraries**, so that spectra
  shared between problems are not mistaken for independent replication.

All rule comparisons are paired on these units.

## Candidate space

Preprocessing (8) × column scaling (2) × predictor with hyper-parameters
(20 regression / 16 classification) = **320 regression / 240 classification**
candidates.

- Preprocessing: raw, SNV, MSC, Savitzky–Golay 1st and 2nd derivative, SNV+SG-d1, 2nd-order detrend, SNV+detrend.
- Scaling: mean-centring, autoscaling.
- Regression: PLS (2–20 LVs), PCR (5/10/20 PCs), ridge (4 α), SVR-RBF (2 C), kNN (2 k), random forest (2 leaf sizes).
- Classification: PLS-DA (2–20 LVs), logistic regression (2 penalties), SVC-RBF (2 C), kNN (3 k), random forest (2 leaf sizes).

All preprocessing (including the MSC reference spectrum and all centring/scaling
statistics) is fitted on training rows only, inside every fold. A candidate that fails
numerically on a fold is scored at the worst loss observed on that fold rather than
dropped, so that failures cannot create silent survivorship effects.

## Selection rules compared

**Family A — corrects the reported number, selects the same candidate as the argmin.**

| Rule | Selection | Estimate | Reference |
|---|---|---|---|
| `cv_argmin` | argmin of mean group loss | that minimum | current practice |
| `tt_correct` | argmin | minimum + mean fold-wise gap | Tibshirani & Tibshirani 2009 |
| `bbc_sample` | argmin | bootstrap over samples of the out-of-fold prediction matrix | Tsamardinos et al. 2018 |
| `bbc_group` | argmin | bootstrap over whole groups | group-level analogue (fair extension) |
| `nested_logo` | argmin | mean of nested leave-one-group-out outer losses | Varma & Simon 2006 |

**Family B — re-ranks candidates, so can change what is deployed.**

| Rule | Selection | Estimate |
|---|---|---|
| `one_se` | most parsimonious within 1 SE of best | its mean |
| `sd_penalty_0.25/0.5/1` | argmin of mean + λ·SD over groups | that criterion value |
| `worst_group` | minimax over groups | its worst group loss |
| `median_group` | best median group loss | that median |
| `rank_mean` | best mean rank across groups | its mean loss |
| `geb_select` | argmin of the empirical-Bayes posterior mean | that posterior mean, with a t predictive interval |

**Bound.** `oracle` selects the candidate with the lowest true loss on the held-out
group. It is unattainable and is reported only to bound the headroom; RQ10 corrects it
for its own selection luck.

**Ablations** of `geb_select`: `geb_noshrink` (no shrinkage), `geb_homoscedastic`
(single pooled variance), `geb_naive_keff` (K instead of the effective candidate count).

Every rule that produces an interval is given the same nominal level, and coverage is
reported at four levels, so that no rule is compared at a level another rule was not
given. `nested_logo` is computed from the same matrix `S` without refitting, which is
exact — `S[g,k]` already holds the loss of candidate *k* trained without group *g* — and
removes refitting cost as a confounder; the cost a refitting implementation would incur
is reported separately.

## Statistical analysis (pre-specified)

- Omnibus Friedman test across the rules on deployment loss.
- Pairwise **Wilcoxon signed-rank** tests of each rule against **current practice**
  (`cv_argmin`) on the paired units, with **Holm–Bonferroni** correction over the
  family, matched-pairs **rank-biserial** effect sizes, and percentile bootstrap 95 %
  CIs (20 000 resamples).
  *Deviation from the pre-pilot design:* the reference was originally `geb_select`,
  because the paper was framed around that rule. Comparing every rule with current
  practice instead is the comparison a reader needs once the framing changed; it does not
  alter any test statistic, only which pairings are reported as the primary family.
- Every null comparison is additionally reported as an **equivalence bound**: the
  largest advantage either rule could plausibly have, taken from the CI of the paired
  mean difference, in loss units and as a percentage of the reference loss, together with
  the number of units on which the rule changed the selection at all.
- Interaction term tested one-sided (the direction is predicted a priori) with both a
  sign test and a Wilcoxon signed-rank test.
- Coverage reported as a binomial proportion with **Wilson** 95 % intervals.
- Secondary tier reported with **library-level cluster bootstrap** CIs.
- Simulation results aggregated per design cell; no significance testing is applied to
  simulation output, which is reported as means with bootstrap CIs.

Significance is reported only where the test was actually run on the actual data; where
the number of non-zero paired differences is too small for a signed-rank test, that is
stated instead of a p-value.

## Leakage controls

- Deployment groups are never split: a group is wholly in or wholly out.
- A finer **block** unit (sampling site for the Austrian library, location for Québec)
  nests inside groups and is never split across the in-distribution holdout or the
  random-CV folds, so repeated measurements of one site cannot straddle a split.
- Preprocessing and scaling are fitted inside folds, never on pooled data.
- A pre-training audit (`dataset_inventory.json`) reports exact duplicate rows, rows
  duplicated *across* groups, blocks straddling groups, nearest-neighbour distances
  within versus across groups, and label/target composition per group.
- Where blocks do straddle groups (Austrian sites revisited in several campaign years), a
  robustness variant forces every site into a single year, because straddling blocks
  would *understate* the shift.
- **NeoSpectra needs an explicit construction, and it is declared here as a decision
  rather than a given.** Most of the 2,106 soils in that library were scanned on several
  of the nine handheld units, so using the published records as they stand would place
  the same soil in a training group and in a held-out group — exactly the leakage this
  protocol exists to prevent. Each sample is therefore assigned to **exactly one** unit
  by a deterministic, balance-seeking rule that reads only the sample-by-unit incidence
  (no target values, no spectra, no random seed), giving groups of 129–493 samples that
  share no material. The assignment is a property of the loader and is enforced by a
  unit test (`tests/test_group_disjointness.py`), not merely asserted. The discarded
  duplicate scans are not used anywhere in the analysis.

## Compute budget (declared, applied identically to all methods)

- Spectral binning: Austrian ×5, Québec ×5, SERS ×4, NeoSpectra ×2, gas-sensor ×1
  (no binning).
- Sample cap: 1600 for the Austrian and SERS libraries, drawn at block level with group
  proportions preserved. Québec (793 samples) is below that cap. NeoSpectra is used
  whole after the one-unit-per-sample assignment below, because after binning it carries
  the fewest variables of the five libraries and so costs least per fit.
- Seeds: master seed 20260101. The primary replication is the held-out groups; seed
  sensitivity is tested separately on two problems with seeds
  {20260101, 20260202, 20260303}.

These caps bound compute only; they are applied before any rule is run and are
identical for every candidate and every rule, so they cannot favour any method. They
also mean the absolute losses reported are not the best attainable on these datasets and
must not be read as benchmark results for the underlying analytical problems.

## Nearest-neighbour separation: the size-matched statistic

The leakage audit reports, for each library, the median distance from a sample
to its nearest neighbour inside its own measurement group and to its nearest
neighbour in any other group. The raw comparison is biased. A sample's own group
offers about n/G candidates while the rest of the data offers about n(G-1)/G,
and the nearest of many draws is closer than the nearest of few, so the
across-group figure is pulled down whatever the true separation.

The audit therefore also draws, for each sample, an out-of-group pool of the
same size as its own group, takes the nearest neighbour in that pool, and
averages over five draws. The separation statement in Section 3.1 rests on the
size-matched ratio, and both figures are printed so the correction is visible.

Measured effect of the correction (raw ratio, then size-matched):

| Library | within | across (raw) | raw ratio | across (matched) | matched ratio |
|---|---|---|---|---|---|
| Gas-sensor array | 0.73 | 2.49 | 3.41 | 3.37 | 4.61 |
| Multi-instrument SERS | 3.23 | 7.61 | 2.36 | 8.68 | 2.69 |
| Austrian NIR | 1.56 | 1.89 | 1.21 | 2.68 | 1.71 |
| Québec VNIR | 2.90 | 3.33 | 1.15 | 5.50 | 1.90 |
| NeoSpectra handheld | 1.02 | 0.68 | 0.67 | 1.24 | 1.21 |

The correction changes the reading of one library qualitatively. On NeoSpectra
the raw ratio of 0.67 would say that the nine instrument units are closer to each
other than to their own interiors, which cannot support a separation claim; the
size-matched ratio of 1.21 says instead that the units measured overlapping soil
populations and are distinguished by instrument response rather than by sample
composition. That is the least favourable of the five libraries for a shift
effect to appear in, and it is retained for exactly that reason.

The figures above are produced by `src/statistics/audit.py` and stored in
`results/dataset_inventory.json`; the ratio is stored rather than divided in the
manuscript, so that every number the text prints has a machine-generated source.
A test asserts that the wording in Section 3.1 agrees with the stored ratio for
every library, so no future change can reinstate a claim the numbers deny.

## The neural-grid variant

Every candidate grid in the main analysis is a grid of classical chemometric
pipelines. To test whether the conclusions depend on that restriction, a small
feed-forward network (`MLPRegressor`/`MLPClassifier`, one or two hidden layers,
early stopping on a slice held out inside the training fold) was added to the
grid on two libraries - Québec VNIR for regression and multi-instrument SERS for
classification - taking those grids from 9 to 18 candidates.

Two decisions about this variant are worth recording.

First, the iteration limit. At `max_iter=400` every fit stopped on the iteration
limit rather than on the early-stopping criterion, which would have made the
variant a test of an under-trained network rather than of the model family. The
limit was raised to 4000 and the variant re-run from scratch, with the cached
runs deleted so nothing was reused; the re-run produced no convergence warnings
and the networks stop when the internal held-out slice stops improving.

Second, whether the test bites. A model family that is never selected tests
nothing. On the Québec library the cross-validated minimum selected a network on
6 of 8 held-out groups and networks accounted for 69.2 % of all selections by all
rules, so the family was genuinely competitive. On SERS it was selected in 1.5 %
of cases, the regularised linear classifier remaining better. The result is
reported for both, including the one where the network lost.

The conclusion is unchanged in both: on Québec current practice deployed a
pipeline with loss 0.1394 against 0.1329 for the best of the thirteen rules, the
same negligible order as the main analysis, with current practice still
optimistic by 0.0040 loss units.

What this does **not** cover is the larger architectures now common in
spectroscopy, convolutional networks on raw spectra above all. Those were beyond
the compute budget, and the limitation in the manuscript says so in those terms
rather than claiming that no neural model was tried.
