# Novelty map and prior-art defence

## Ideas investigated and abandoned before implementation

The prior-art search was run *before* any code was written, and twice returned work
close enough that the candidate idea was dropped rather than pursued:

1. **Conformal prediction / uncertainty calibration for molecular property prediction
   under scaffold shift.** Abandoned: a 2026 paper in *Computational Biology and
   Chemistry* (“Scaffold-shift uncertainty calibration in molecular activity
   prediction: A multi-target benchmark of coverage …”) and a 2026 *JCIM* paper
   (“Uncertainty Quantification in Molecular Machine Learning for Property
   Predictions under Data Shifts”, 53 citations) already occupy this space.
2. **A selection-aware bootstrap over the per-sample cross-validated prediction
   matrix.** Abandoned on discovering **BBC-CV** (Tsamardinos et al., *Machine
   Learning*, 2018; `10.1007/s10994-018-5714-4`), whose abstract states precisely this
   mechanism: “bootstrap the whole process of selecting the best-performing
   configuration on the out-of-sample predictions of each configuration, without
   additional training of models.” This is the same idea, published, with 288
   citations. It is now implemented here as a **baseline**, not claimed as a
   contribution.
3. **“Random CV is optimistic for spectroscopy” as a headline finding.** Not abandoned
   but demoted to a confirmatory result, because it is established (Roberts et al.
   2017; Király & Tóth 2025; Ezenarro & Schorn-García 2025) and several
   2026 preprints quantify
   validation-induced optimism in spectroscopy. It appears here only as one term of
   the decomposition, with prior work credited.

## Contribution map

| Existing work | What it contributes | What it does **not** do |
|---|---|---|
| Varma & Simon 2006; Baumann & Baumann 2014 | Nested/double CV gives a nearly unbiased estimate of the **selection procedure's** error for i.i.d. data | Requires refitting; with few groups the outer folds are single groups, so the estimate is extremely noisy — and, as shown here, the same candidate often wins in every outer fold, in which case nested CV returns the naive estimate and corrects nothing |
| Tibshirani & Tibshirani 2009 | A nearly free bias correction for the CV minimum using fold-wise gaps | One additive constant applied to the selected candidate; no interval; does not change which candidate is chosen |
| Tsamardinos et al. 2018 (BBC-CV) | Efficient, metric-agnostic bias correction by bootstrapping the selection on out-of-sample predictions; smaller bias and variance than nested CV and TT | Resamples **samples**, which requires exchangeability that grouped data violates; a group-level bootstrap is possible but with G ≈ 5 the out-of-bag set is often empty or a single group; does not change the selected candidate; no next-group predictive interval |
| Lei 2020 (CVC) | A confidence **set** of candidate models that contains the optimal one with guaranteed probability | Returns a set, not an estimate of the loss on a new group; i.i.d. test sample |
| Roberts et al. 2017 | Establishes that blocked CV is required for structured data and that random CV underestimates error | Concerns error *estimation*; does not analyse selection among many candidates over few blocks, nor whose candidate wins |
| Lopez et al. 2026 (ACA tutorial) | Names biased model selection, preprocessing leakage and publication pressure as sources of overfitting; gives practical guidelines | Qualitative; no estimator, no decomposition, no quantification |
| Mishra et al. 2021 | Preprocessing ensembles avoid having to choose one preprocessing | Avoids rather than corrects selection; gives no deployment estimate |
| Sugiyama et al. 2007 (IWCV) | Model selection that is unbiased under covariate shift via importance weighting | Needs target inputs and density ratios, unreliable for p ≫ n spectra; addresses shift, not the few-groups winner's curse |
| **This work** | (i) An exact three-term decomposition of deployment optimism — selection bias, shift penalty, and their **interaction** — each separately measurable with a nested group design, and the first direct measurement of their relative size on analytical data; (ii) the finding that the shift term dominates while within-distribution selection bias is negligible, so that the bias-correction family addresses the small term and, re-ranking nothing, cannot change what is deployed; (iii) the **separation ratio** ρ = sd_k(μ_k)/mean_k(σ_k/√G), a computable criterion that says when a group-level winner's curse can distort the ranking at all, verified against a simulation in which it does; (iv) a thirteen-rule test of whether *anything* computable from the group-by-candidate loss matrix beats the argmin, reported as equivalence bounds rather than as absence of evidence; (v) the **split-half oracle**, which shows that most of the apparent gap to the best candidate in a screened grid is the oracle's own selection luck | — |

## The specific, defensible novel elements

1. **A measurable decomposition, and the measurement itself.** Deployment optimism is
   decomposed exactly as `total = selection bias + mean shift penalty + interaction`,
   where the interaction is the excess shift penalty of the *selected* pipeline over the
   average candidate. To the best of the search performed here the interaction term has
   not previously been defined or measured. The decomposition is the instrument; the
   contribution is the reading it gives — the two mechanisms the literature blames differ
   in size by roughly an order of magnitude, and in the direction opposite to where the
   corrective effort has gone.

2. **A quantitative condition for when the winner's curse matters.** Existing treatments
   establish that the minimum of many noisy estimates is biased. They do not say when the
   bias is large enough to change the *ranking*, which is what matters for a decision. The
   separation ratio ρ answers that from quantities already in the loss matrix, is
   verified against a simulation in which the mechanism demonstrably operates, and
   explains why it does not operate in chemometric grids. It is falsifiable: a study whose
   candidates genuinely are near-tied should see shrinkage help.

3. **A negative result established rather than asserted.** Thirteen rules spanning
   bias corrections, stability penalties, a minimax criterion, rank aggregation and
   empirical-Bayes shrinkage were implemented and compared on identical fitted models,
   with every comparison reported as the bound it implies. The bias-correcting family is
   shown to leave the deployed pipeline unchanged *by construction*, which is a stronger
   statement than a non-significant p-value and is checked empirically on every unit.

4. **Correlation-aware prior.** Candidates share folds and are strongly correlated, so
   the number of independent lotteries is far below K. The prior variance is estimated
   using an effective candidate count from the participation ratio of the candidate
   correlation matrix eigenvalues. An ablation (`geb_naive_keff`) tests whether this
   matters, and the measured K_eff explains why the winner's curse is mild.

5. **The split-half oracle.** Quoting the best model in a screened grid as an achievable
   figure is common. Because that minimum is taken over several hundred noisy
   measurements on the evaluation material itself, it overstates what is attainable by an
   amount of the same order as the headroom being claimed. Splitting the evaluation set
   removes it, and the correction is cheap enough to be adopted generally.

## What was hypothesised and refuted

The study was designed around the hypothesis that the group-level winner's curse is
**heteroscedastic across candidates** — that `σ_k/√G` varies by construction, so the
argmin over-selects group-fragile pipelines, and a per-candidate shrinkage correction
would deploy better pipelines. **The data refuted it.** The argmin does not prefer
unstable candidates on real chemometric grids, because μ_k and σ_k are positively
correlated there, so selecting on the mean already selects against instability; and no
rule in the family changed deployment performance materially. The hypothesis, the
measurements that refuted it and the harder tests it was put through before being
abandoned are recorded in `research_log.md`, and the pivot is stated in the manuscript's
own limitations rather than concealed. The empirical-Bayes rule is retained and reported
as the sharpest available test of the hypothesis, not as a proposal.

## Honest limits of the novelty claim

- The statistical machinery (empirical-Bayes shrinkage with unequal variances; two-way
  additive decomposition; random-effects predictive intervals; participation ratio) is
  classical and is **not** claimed as new. What is new is its specific adaptation to
  pipeline selection over few deployment groups, the separation-ratio criterion, and the
  empirical findings.
- The headline findings are negative or comparative. What is shown is that on four public
  libraries, with grids of classical chemometric pipelines, no criterion computable from
  the group-by-candidate loss matrix deploys a materially better pipeline than the
  cross-validated minimum. It is **not** shown that no such criterion exists; the
  equivalence bounds state the size of advantage the data exclude.
- That random CV is optimistic for structured data is established (Roberts et al. 2017;
  Király & Tóth 2025; Ezenarro & Schorn-García 2025) and is reported here as a
  confirmatory term of the decomposition with prior work credited, not as a finding.
- No claim of state of the art is made anywhere. The claim is restricted to the regime
  studied: few deployment groups, many correlated candidates, and a deployment target
  that is a new measurement group.
- The decomposition's interaction term is defined relative to the *average* candidate.
  That is a choice of reference, stated explicitly; a different reference would change the
  split between the shift and interaction terms while leaving the total unchanged.
- The split-half oracle halves the evaluation material, so it is noisier than the naive
  oracle; it is reported with its confidence interval and as a correction of direction
  and order of magnitude, not as a precise figure.
