# Rejection-risk report

An honest assessment of why *Analytica Chimica Acta* might reject this manuscript, what
has been done about each risk, and what remains. There is no such thing as zero risk and
no acceptance is guaranteed; desk rejection is possible for reasons that have nothing to
do with the work's quality, such as the editor judging the topic out of scope for the
journal's current priorities.

Risks are ordered by my estimate of how likely they are to decide the outcome, not by how
easy they were to address.

---

## 1. The central result is negative, and negative results are harder to place

**The risk.** The paper's two main findings are that within-distribution selection bias is
small in this setting and that no selection rule, including one constructed specifically
for the mechanism, deploys a better pipeline than the cross-validated minimum. An editor
may read this as "nothing happened" and decline it as unsuitable for a journal that
mostly publishes methods that work.

**Why it may survive anyway.** The paper is not only negative. The decomposition is a
positive measurement: it says where the optimism comes from, with an identity that holds
exactly and components that are measured rather than assumed. The shift term is large and
statistically resolvable; the selection term is not. That is a finding about the field's
diagnosis, and it has a direct practical consequence — group-aware validation costs
nothing while bias corrections cost a multiple of the original computation.

**What was done.** The paper is framed around the measurement, not around the rule that
failed. The title states the positive finding. The empirical-Bayes rule is introduced as
the sharpest available test of the hypothesis rather than as a proposal, and its ablation
(Table S2) exists to show the null result is not an implementation defect.

**Residual risk: moderate.** This is the single most likely reason for rejection.

## 2. The journal is analytical chemistry, and the contribution is methodological

**The risk.** An associate editor may judge that a paper about model-selection statistics
belongs in a chemometrics journal, and that *Analytica Chimica Acta* readers will not use
it.

**What was done.** Every benchmark is a real analytical measurement problem with a real
deployment boundary — campaign years in a soil library, spectrometers in a SERS study,
batches in a gas-sensor array. Table 2 puts the absolute losses into analytical terms
(RPD, comparison with a constant predictor) so a practitioner can judge whether the
models are of usable quality. The journal's own recent output includes a tutorial on
overfitting in chemometric model building and a series on validation strategy, which the
manuscript cites and engages with directly.

**Residual risk: moderate-low.** The scope fit was treated as a hard constraint during
journal selection and is documented in `journal_selection/selected_journal.md`.

## 3. Four libraries, 29 held-out groups, and clustered units

**The risk.** A statistically minded reviewer may object that 29 units from four libraries
is a small evidence base, and that groups within a library share training data, so the
effective sample size is closer to four than to 29.

**What was done.** The objection is correct and the paper states it as its main
limitation. The primary analysis uses one prediction problem per library so no sample
contributes to two units; library-clustered bootstrap intervals are reported alongside
the unit-level ones, with the caveat that four clusters give them very little resolution;
and a secondary tier adds further soil properties with clustered inference. The
simulation varies the number of groups, the number of candidates, the separation and the
heteroscedasticity over a grid, which is where the general claim about the mechanism's
behaviour comes from.

**Residual risk: moderate.** No amount of analysis turns four libraries into forty. A
reviewer who holds that nothing short of a dozen independent libraries can support the
claim will not be satisfied, and that position is defensible.

## 4. The null result could be a power problem

**The risk.** A reviewer may argue that the selection term is small because the study
could not detect it, not because it is absent.

**What was done.** The paper does not claim the mechanism is absent. It reports the
confidence interval, the equivalence bound each comparison supports, and the fraction of
units where the rule changed the selection at all. The simulation shows the mechanism
operating when the separation ratio is small, and the separation ratio is then measured
on the real grids in three versions whose assumptions differ in a stated direction. The
conclusion is that the conditions the mechanism needs are not met in these data, which is
a narrower and better-supported claim than absence.

**Residual risk: low-moderate.**

## 5. The scale-free normalisation

**The risk.** A reviewer may object to aggregating a ratio whose denominator is small on
one problem, or may prefer a different denominator.

**What was done.** The denominator is the median candidate's loss on the same held-out
group: rule-independent, common to all three terms, so the relative components still sum
exactly to the relative total. The instability where that loss is near zero is stated
explicitly, the median over units is reported alongside the mean, and the ordering is
shown to survive dropping each prediction problem in turn. The raw figures are reported
per problem, where they are meaningful.

**Residual risk: low.**

## 6. Length

**The risk.** The main text is long for the journal even after the detailed material moved
to the supplement.

**What was done.** The candidate grid, ablation, coverage sweep, group-count sweep,
robustness variants, separation ratios and per-problem results are in the supplementary
material (Tables S1-S7, Figure S1), with the finding and a cross-reference retained in
the main text. The builder reports the length breakdown on every run.

**Residual risk: low.** An editor may still ask for cuts; the structure makes them easy.

## 7. Author-side items that are not yet verified

These are not risks the analysis can retire; they need the authors.

- The journal's guide for authors could not be retrieved automatically (the page refuses
  automated access), so the abstract limit, highlight count and reference style were taken
  from the journal's published practice and must be re-checked before submission.
- The impact factor and JCR quartile could not be verified against Clarivate, and the
  aggregator values seen disagree. The measured acceptance timeline (median 66 days from
  receipt, n = 200 articles published in 2026) comes from publisher-deposited dates in
  PubMed and is the one timing figure derived from primary data.
- The suggested referees are named without contact details and must be verified.
- Author names, affiliations, CRediT roles and funding statements are placeholders.

## What would change my assessment

If a reviewer produced a benchmark in which a selection rule did beat the cross-validated
minimum under group-aware validation, the paper's second claim would be wrong, and the
honest response would be to report that benchmark rather than to argue with it. The study
is set up so this can be checked: every candidate's loss on every held-out group is
stored, so a new rule can be evaluated against the same matrices without refitting
anything.
