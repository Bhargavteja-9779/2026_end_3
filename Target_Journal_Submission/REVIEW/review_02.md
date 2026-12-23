# Adversarial review round 2 — Reviewer #2: statistician

**Perspective.** A statistician asked to referee the inferential content. Indifferent to
spectroscopy; concerned with what the tests license, what the intervals mean, and whether
the paper's negative claims are supported by anything stronger than non-significance.

**Recommendation on the draft after round 1: major revision.**

---

## Major points

**2.1 — The units are not independent, and the intervals treat them as if they were.**
Each unit is one (problem, held-out group) pair, and the paper pairs tests across all of
them. But the held-out groups of a single library share almost all of their training
data: with G groups, any two units differ in the training set by only two groups. The
bootstrap over units therefore treats heavily overlapping analyses as independent
replication, and every interval in the paper — including the equivalence bounds the
negative claims rest on — is narrower than it should be.

*Status: fixed.* Library-clustered bootstrap intervals, which resample whole spectral
libraries, were already computed for the secondary tier and are now computed for the
**primary** tier as well (`src/statistics/analysis.py::run_all_statistics`, reported
through `V["cluster_primary"]`). Section 4.4 now states the dependence explicitly,
reports the clustered interval for the most favourable rule, and notes that with four
clusters the interval has very little resolution — so it is presented as the conservative
bound it is, not as the primary analysis. The direction of every conclusion is unchanged
under it.

**2.2 — The omnibus test is meaningless as specified.** The Friedman test was run over a
set of rules several of which are, by construction, identical to the argmin in deployment
loss. Perfectly tied columns do not merely waste power; they distort the statistic. A
reader cannot tell whether a non-significant omnibus means "the rules agree" or "half the
columns were copies".

*Status: fixed.* The omnibus is now computed over the rules whose deployment-loss columns
can differ. Duplicates are detected numerically rather than assumed from the rule's
description, the reference rule (current practice) is always retained so the test is
among rules that includes it, and **which rules were excluded as duplicates is reported in
the manuscript text**, which is itself one of the paper's findings.

**2.3 — "Equivalence bounds" are not equivalence tests.** The paper reports the end of a
confidence interval and calls it a bound on any advantage. That is a legitimate and
informative summary, but it is not a TOST against a pre-specified margin, and the phrase
invites a reader to think a formal equivalence test was performed.

*Status: fixed in wording, declined as a test.* Section 3.5 now describes the quantity
precisely: the largest advantage either rule could plausibly have, taken from the
confidence interval of the paired mean difference, in loss units and as a percentage of
the reference loss. No pre-specified equivalence margin existed, and inventing one after
the fact would be worse than reporting the interval; a formal TOST is therefore not
claimed. The number of units on which a rule changed the selection at all is reported
alongside, because a rule that never changes the choice cannot change the outcome
whatever any test says.

**2.4 — Post-hoc analyses are presented alongside pre-specified ones.** The separation
ratio, the instability ranks, the group-count sweep and the split-half oracle were
evidently developed after the main result was known. Presenting them without that label
is a garden-of-forking-paths problem.

*Status: fixed.* Section 3.5 now states which three analyses are post-hoc, that they were
added after a pilot refuted the paper's original hypothesis, that they re-use the loss
matrices the pre-specified protocol had already produced and refit nothing, and that
nothing pre-specified was dropped — including the comparisons whose result is null. The
pre-specification status of every research question is tabulated in
`supplementary/experimental_design.md`, and the chronology, including the refuted
hypothesis and the harder tests it was put through before being abandoned, is in
`supplementary/research_log.md`.

**2.5 — Coverage at four nominal levels is a multiplicity problem too.** Recomputing
coverage at four levels from the same stored matrices gives four correlated looks at the
same data.

*Status: acknowledged, reported descriptively.* No inference is drawn from the sweep, no
test is performed on it, and the text presents it as a check that the comparison is not an
artefact of a single arbitrary level. The Wilson intervals reported at each level are
descriptive and are labelled as such.

---

## Minor points

- **M2.1.** The one-sided test of the interaction term should say where the direction came
  from. *Fixed*: Section 3.5 states that the direction was predicted a priori and that a
  sign test is reported alongside the signed-rank test.
- **M2.2.** With G − 1 degrees of freedom the normal random-effects model behind the
  predictive intervals cannot be checked. *Acknowledged in Section 5*, which is why
  coverage is reported empirically at four levels rather than asserted.
- **M2.3.** Bootstrap resample counts and the seed should be stated. *Already stated*:
  20 000 resamples for percentile intervals, 5 000 for the clustered bootstrap, master
  seed 20260101.
- **M2.4.** Dropped units in the relative-scale analysis must be counted in the text, not
  silently excluded. *Fixed in round 1*: the count is reported in Section 4.1.

---

## What this round changed in the research, not the wording

1. Library-clustered inference extended to the primary analysis, which is the stricter
   accounting and the one a statistician would insist on.
2. The omnibus test restricted to rules that can differ, with the duplicates detected
   numerically and disclosed.
3. Explicit pre-specification labelling of every research question, and an explicit
   statement of what the "bounds" are and are not.
