# Adversarial review round 3 — Reviewer #3: model-selection / machine-learning specialist

**Perspective.** Works on cross-validation and model selection itself; knows the
Varma–Simon, Tibshirani–Tibshirani and BBC-CV literature well enough to check whether the
baselines are implemented faithfully, and will not accept a mechanism stated as theory
and left unmeasured.

**Recommendation on the draft after round 2: major revision.**

---

## Major points

**3.1 — The paper's central explanation was never measured.** Section 2.3 derives a
separation ratio ρ = sd_k(μ_k) / mean_k(σ_k/√G) and the discussion repeatedly attributes
the null results to ρ being large on chemometric grids. Nowhere was ρ computed on the
actual grids. The paper's explanation for its own headline finding rested on an
unmeasured quantity, which is exactly the kind of claim the paper criticises elsewhere.
This alone would warrant rejection if left unaddressed.

*Status: fixed — this is the most consequential change of the review process.*
`scripts/posthoc_analyses.py::separation` now measures ρ on every candidate grid
(`separation.csv`), and Section 4.5 reports it. Three versions are given, because the
quantity has a defensible range rather than a single value: the naive ratio, which takes
the observed spread of candidate means at face value and therefore **overstates**
separation because that spread contains the very noise in the denominator; a
noise-corrected ratio using the method-of-moments estimate of the spread of the true
means, which is the honest point estimate; and a pairwise version that divides by the
typical noise in the *difference* between two candidates' means, which is what a ranking
actually contends with. The relation between the three depends on the inter-candidate
correlation and is stated rather than assumed, and the minimum corrected value over all
grids is reported, not only the mean.

A second, assumption-free check was added at the same time: the fraction of
leave-one-group-out resamples of the selection in which the argmin returns the same
candidate. This measures the claim "the ranking is not a lottery" directly, with no model
of the loss matrix at all.

**3.2 — Is the nested leave-one-group-out baseline really nested CV?** The paper computes
it from the stored matrix rather than by refitting, and claims this is exact. A referee
must check the claim, not accept it.

*Status: correct as claimed; the argument is now explicit in Section 3.4.* For outer group
g, true nested LOGO-CV selects on the inner groups other than g, refits the selected
candidate on all inner groups except g, and scores it on g. `S[g, k]` is by construction
the loss of candidate k trained on all inner groups except g and evaluated on g, so
selecting on the other rows of S and reading row g reproduces both the selected candidate
and its outer loss exactly. The only thing not reproduced is the computational cost, which
is why Section 4.11 reports separately what a refitting implementation would cost.

**3.3 — The BBC-CV implementation approximates the metric for classification.** BBC-CV
bootstraps samples of the pooled out-of-fold prediction matrix and recomputes the metric
in-bag and out-of-bag. This implementation bootstraps a per-sample loss whose mean equals
1 − balanced accuracy under the *original* class counts. In a bootstrap resample the class
counts change, so the resample-specific balanced accuracy differs slightly from the mean
of the fixed-weight losses.

*Status: real, disclosed, and bounded.* The approximation is now stated in Section 3.4.
It affects only the BBC-CV *estimate* and its interval on the two classification problems;
it cannot affect any deployment-loss conclusion, because BBC-CV's selection is the argmin
whatever the weighting, which the paper reports as an empirical fact on every unit. The
honest alternative — storing labels and predictions so the metric could be recomputed per
resample — would have been preferable, and this is noted as a limitation rather than
argued away.

**3.4 — Why the participation ratio for K_eff?** Several effective-number-of-tests
estimators exist; the choice needs a reason and a sensitivity check.

*Status: justified and ablated.* The participation ratio of the candidate correlation
matrix eigenvalues is the standard measure of how many directions carry the variance, and
it requires no threshold. The `geb_naive_keff` ablation substitutes K for K_eff and shows
the direction of the effect, and the measured K_eff is reported with a bootstrap interval
in Section 4.1 because it is itself one of the paper's explanatory quantities.

**3.5 — Candidate correlation also affects ρ's denominator.** ρ as defined divides by a
single candidate's sampling error, but ranking noise depends on the variance of
*differences*, which positive correlation reduces.

*Status: fixed.* This is precisely the `rho_pairwise` version added under 3.1, and
Section 4.5 now states that the three denominators differ in a direction that depends on
the inter-candidate correlation, so the assumption is visible instead of buried.

---

## Minor points

- **M3.1.** The grid contains no deep-learning pipelines, which are now common for
  spectra. *Acknowledged in Section 5*, with the explicit statement that whether they are
  more or less group-stable is an open question this framework can answer and this study
  does not.
- **M3.2.** Preprocessing ensembles are an alternative to choosing one preprocessing.
  *Cited* (Mishra et al.) in the contribution map; out of scope here because the paper is
  about selection among candidates, not about avoiding selection.
- **M3.3.** The resume path added for long runs must not change results. *Verified*: a
  resumed run reproduces selections, losses and the decomposition exactly; bootstrap
  interval endpoints agree to ~1e-10 loss units because per-sample losses are stored as
  float32. The magnitude is measured and recorded in the function's docstring rather than
  described as "identical".

---

## What this round changed in the research, not the wording

1. The separation ratio — the paper's own explanation — is now measured on every grid, in
   three versions whose assumptions are stated, with the per-grid minimum reported.
2. A model-free check of the same claim (argmin agreement under leave-one-group-out
   resampling) was added.
3. An approximation in the BBC-CV baseline was identified, disclosed, and bounded in its
   consequences rather than left for a reader to discover.
