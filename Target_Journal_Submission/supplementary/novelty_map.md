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
   2017; Schmidinger et al. 2025a,b) and several 2026 preprints quantify
   validation-induced optimism in spectroscopy. It appears here only as one term of
   the decomposition, with prior work credited.

## Contribution map

| Existing work | What it contributes | What it does **not** do |
|---|---|---|
| Varma & Simon 2006; Baumann & Baumann 2014 | Nested/double CV gives a nearly unbiased estimate of the **selection procedure's** error for i.i.d. data | Requires refitting; with few groups the outer folds are single groups, so the estimate is extremely noisy — and, as shown here, the same candidate often wins in every outer fold, in which case nested CV returns the naive estimate and corrects nothing |
| Tibshirani & Tibshirani 2009 | A nearly free bias correction for the CV minimum using fold-wise gaps | One additive constant applied to the selected candidate; no interval; does not change which candidate is chosen |
| Tsamardinos et al. 2018 (BBC-CV) | Efficient, metric-agnostic bias correction by bootstrapping the selection on out-of-sample predictions; smaller bias and variance than nested CV and TT | Resamples **samples**, which requires exchangeability that grouped data violates; a group-level bootstrap is possible but with G ≈ 5 the out-of-bag set is often empty or a single group; does not change the selected candidate; no next-group predictive interval |
| Lei 2019 (CVC) | A confidence **set** of candidate models that contains the optimal one with guaranteed probability | Returns a set, not an estimate of the loss on a new group; i.i.d. test sample |
| Roberts et al. 2017 | Establishes that blocked CV is required for structured data and that random CV underestimates error | Concerns error *estimation*; does not analyse selection among many candidates over few blocks, nor whose candidate wins |
| Rodionova et al. 2025 (ACA tutorial) | Names biased model selection, preprocessing leakage and publication pressure as sources of overfitting; gives practical guidelines | Qualitative; no estimator, no decomposition, no quantification |
| Mishra et al. 2020 | Preprocessing ensembles avoid having to choose one preprocessing | Avoids rather than corrects selection; gives no deployment estimate |
| Sugiyama et al. 2007 (IWCV) | Model selection that is unbiased under covariate shift via importance weighting | Needs target inputs and density ratios, unreliable for p ≫ n spectra; addresses shift, not the few-groups winner's curse |
| **This work** | (i) An exact three-term decomposition of deployment optimism — selection bias, shift penalty, and their **interaction** — each separately measurable with a nested group design; (ii) the finding that the group-level winner's curse is **heteroscedastic across candidates**, so argmin systematically over-selects group-fragile pipelines; (iii) **GEB-Select**, an empirical-Bayes rule on the group-by-candidate loss matrix that shrinks each candidate mean by its own noise level, uses the *effective* number of independent candidates to set the prior, changes **which** pipeline is deployed, and returns a predictive interval for the next group at no extra fitting cost | — |

## The specific, defensible novel elements

1. **A measurable interaction term.** Deployment optimism is decomposed exactly as
   `total = selection bias + mean shift penalty + interaction`, where the interaction
   is the excess shift penalty of the *selected* pipeline over the average candidate.
   This isolates a quantity that, to the best of the search performed here, has not
   previously been defined or measured, and it tests a falsifiable claim: that
   selection on in-distribution validation preferentially chooses shift-fragile
   pipelines.
2. **Heteroscedastic winner's curse.** Existing corrections apply one bias constant
   (TT) or a bootstrap that treats candidates symmetrically. Here the sampling error of
   each candidate's group-mean loss, `σ_k/√G`, varies across candidates by construction,
   so the probability of winning the argmin is tied to instability. The correction must
   therefore be *per candidate*, which is what empirical-Bayes shrinkage with
   candidate-specific variances delivers.
3. **Correlation-aware prior.** Candidates share folds and are strongly correlated; the
   number of independent lotteries is far below K. The prior variance is estimated using
   an effective candidate count taken from the participation ratio of the eigenvalues of
   the candidate correlation matrix. An ablation (`geb_naive_keff`) tests whether this
   matters.
4. **It changes the decision, not only the number.** Every established correction leaves
   the argmin selection untouched and only adjusts the reported figure. GEB-Select
   selects a different pipeline, which is why it can improve *actual* deployment
   performance rather than only the honesty of the report.

## Honest limits of the novelty claim

- The statistical machinery (James–Stein / empirical-Bayes shrinkage with unequal
  variances; two-way additive decomposition; random-effects predictive intervals) is
  classical and is **not** claimed as new. What is new is its specific adaptation to
  pipeline selection over few deployment groups, and the empirical findings.
- "Mean minus a multiple of the standard error" heuristics exist (the one-standard-error
  rule); GEB-Select differs in using a per-candidate noise estimate inside a posterior
  mean rather than a single threshold from the best candidate, and the one-SE rule is
  implemented as a baseline for exactly this reason.
- No claim of state of the art is made anywhere. The claim is restricted to the regime
  studied: few deployment groups, many correlated candidates, and a deployment target
  that is a new group.
- The decomposition's interaction term is defined relative to the *average* candidate.
  That is a choice of reference, stated explicitly; a different reference would change
  the split between the shift and interaction terms while leaving the total unchanged.
