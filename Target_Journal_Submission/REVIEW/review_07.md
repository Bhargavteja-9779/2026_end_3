# Adversarial review round 7 — Reviewer #7: theory and derivations

**Perspective.** Checks the algebra. Re-derives every identity in the paper, asks what
each estimator is unbiased for, and looks for a quantity whose value is constrained by the
design rather than measured from the data.

**Recommendation on the draft after round 6: minor revision.**

---

## Major points

**7.1 — The effective candidate count cannot be large, whatever the grid.** Equation (7)
estimates K_eff as the participation ratio of the eigenvalues of the candidate
correlation matrix of the group-centred losses. That matrix is estimated from G
group-wise observations, so after the group effect is removed its rank is at most G − 1,
and the participation ratio of a rank-r matrix cannot exceed r. With five to ten
measurement groups, K_eff is therefore bounded above by four to nine **by construction**.
Section 4.1 reported a small K_eff and attributed it entirely to candidates being
strongly correlated through shared folds and preprocessing. Part of it is structural, and
the paper did not say so.

*Status: fixed, and the two contributions are now separated empirically.* The bound is
stated where K_eff is defined (Section 2.4) and reported alongside the estimate in
Section 4.1: the measured values average a fraction of G − 1 and lie strictly below the
bound on every unit, so they do carry information about candidate correlation over and
above what the group count permits to be resolved — but no study with this many groups
could have produced a large value, and the quantity is not comparable across studies with
different G. That caveat is now also in Section 5. The mathematical property is pinned by
a test (`test_k_eff_cannot_exceed_the_number_of_groups_minus_one`) built on
near-independent candidates, so the bound is verified rather than argued.

**7.2 — Verify the decomposition identity rather than asserting it.** With
Δ_total = ℓ_out(k̂) − CV(k̂), Δ_select = ℓ_in(k̂) − CV(k̂),
Δ_shift = mean_k[ℓ_out(k) − ℓ_in(k)] and
Δ_interaction = [ℓ_out(k̂) − ℓ_in(k̂)] − Δ_shift, the sum telescopes:

```
Δ_select + Δ_shift + Δ_interaction
  = [ℓ_in(k̂) − CV(k̂)] + Δ_shift + [ℓ_out(k̂) − ℓ_in(k̂)] − Δ_shift
  = ℓ_out(k̂) − CV(k̂) = Δ_total
```

*Status: correct, and checked numerically on every run.* The identity holds for any
selection rule and any reference choice, which is what makes it an exact decomposition
rather than an approximation. The implementation verifies it on every unit and the
maximum absolute error is reported in the manuscript.

**7.3 — What is Eq. (8) unbiased for?** For K independent candidate means the expected
value of `mean_k (S̄_k − m̄)²` is `(1 − 1/K)(τ² + v̄)`, so the `K/(K − 1)` factor is the
unbiasedness correction and substituting K_eff for K is a heuristic for correlated
candidates, not a theorem.

*Status: stated as the heuristic it is.* Section 2.4 presents the substitution as the
method-of-moments estimate with the effective count in place of the nominal one, the
`geb_naive_keff` ablation quantifies what happens when the substitution is not made, and
no unbiasedness is claimed for the correlated case.

**7.4 — The predictive interval ignores the uncertainty in the shrinkage itself.** The
interval combines the posterior uncertainty in μ_k̂ with the group-to-group spread of
candidate k̂, giving the `sqrt(1 + 1/G)` inflation, but τ̂² and σ̂_k² are themselves
estimated from G − 1 degrees of freedom and are treated as known.

*Status: acknowledged, and the consequence is measured rather than modelled.* Section 5
states the limitation. Because the approximation cannot be checked analytically at this
G, coverage is reported empirically at four nominal levels (Section 4.7) instead of being
asserted from the model.

---

## Minor points

- **M7.1.** The `(G − 1)/(G + 1)` stabilisation of σ̂_k² should be identified as a
  shrinkage of variance estimates towards their pooled mean rather than left as a bare
  factor. *Fixed in Section 2.4 wording.*
- **M7.2.** The separation ratio's denominator should make clear whether it refers to one
  candidate's sampling error or to the error in a difference. *Fixed in round 3*: all
  three versions are reported and the relation between them is stated.
- **M7.3.** The equivalence bound takes `max(|lo|, |hi|)`, which is the largest advantage
  **either** rule could have. *Correct as intended and now stated that way in Section 3.5*,
  since the paper's claim is symmetric: neither direction shows a material difference.

---

## What this round changed in the research, not the wording

1. A design-imposed ceiling on one of the paper's explanatory quantities was identified,
   disclosed, separated empirically from the genuine correlation it was attributed to, and
   pinned by a test.
2. The status of Eq. (8) as a heuristic for correlated candidates, rather than an unbiased
   estimator, is now explicit.
