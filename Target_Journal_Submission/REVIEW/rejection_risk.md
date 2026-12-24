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

**What was added after this report was first written.** The separation ratio is no longer
only an explanation. Section 4.7 tests it as a *predictor* of the selection term and it
works: Spearman −0.47 ([−0.73, −0.14], p = 0.0040) across the 36 real deployment groups
that have a relative scale, and −0.77 ([−0.92, −0.51], p = 5.2e-05) across the 21
simulation configurations, where the ratio is set by design rather than estimated. The
model-free proxy — how often the argmin survives leaving a group out — predicts nothing
(−0.07, p = 0.70), which is reported too, because stability of the choice and smallness of
the penalty for choosing wrongly are not the same quantity. The simulation spans ratios
from 0.23 to 1.36, the regime in which a correction pays for itself, and 91 % of the real
deployment groups lie above that whole range. So the paper now delivers
a diagnostic an analyst computes from the cross-validation table already in hand, before
any decision, to decide whether a correction is worth buying. That is a positive,
actionable contribution standing on its own, and it is the reason the headline null is
informative rather than merely recorded.

**Residual risk: moderate, reduced.** This remains the most likely reason for rejection,
but the paper is no longer purely negative: it now supplies a validated, cheap decision
rule alongside the measurement.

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

## 3. Five libraries, 38 held-out groups, and clustered units

**The risk.** A statistically minded reviewer may object that the evidence base is small,
and that groups within a library share training data, so the effective sample size is
closer to the number of libraries than to the number of groups.

**What was done.** The objection is correct and the paper states it as its main
limitation. The primary analysis uses one prediction problem per library so no sample
contributes to two units; library-clustered bootstrap intervals are reported alongside
the unit-level ones, with the caveat that four clusters give them very little resolution;
and a secondary tier adds further soil properties with clustered inference. The
simulation varies the number of groups, the number of candidates, the separation and the
heteroscedasticity over a grid, which is where the general claim about the mechanism's
behaviour comes from.

**What was added after this report was first written.** A fifth independent library was
added: the NeoSpectra handheld NIR soil spectral library (Woodwell/KSSL, CC BY 4.0), 2,104
soils scanned on nine nominally identical low-cost handheld spectrometers. It raises the
primary tier from 29 to **38 held-out deployment groups** and from four libraries to five,
and it brings a shift mechanism none of the others carried — unit-to-unit variation
between copies of the same instrument model, which is the case a laboratory faces when it
buys a second device. The conclusion held and sharpened: shift +0.0553 against selection
+0.0006 (p = 0.637), and the ordering still survives dropping any one prediction problem.
Because most soils in that library were scanned on several units, each sample was assigned
to exactly one unit before anything else; a robustness variant repeats the analysis under a
second, equally admissible assignment that moves about half the samples, and a unit test
enforces that the groups share no material.

**Residual risk: moderate, reduced.** Five libraries are not forty. A reviewer who holds
that nothing short of a dozen independent libraries can support the claim will not be
satisfied, and that position is defensible — but the claim now rests on 38 units from five
libraries spanning five shift mechanisms, and it has survived each addition.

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

**What was added after this report was first written.** The power question is now
answered with a number rather than an argument. Section 4.5 reports the minimum detectable
effect at 80 % power and the 5 % level, computed by bootstrap under the study's own
Wilcoxon tests with the dispersion the data actually show. For the selection term it is
0.0079 loss units, 3.9 % of the median candidate's loss — roughly thirteen times the
observed value of 0.0006, and about one seventh of the measured shift term of 0.0553. Had
selection bias been anywhere near the size of the mechanism this paper finds dominant, it
would have been detected. The same calculation is reported for every rule comparison, with
one correction a reviewer would otherwise be right to demand: where a rule selects the same
pipeline as the cross-validated minimum the paired difference is exactly zero under any
alternative, so the hypothetical improvement is applied only to the groups where the rule
changes the selection. For one rule (`sd_penalty_0.25`, which changes the selection on 7 of
38 groups) that turns the verdict from "no difference" into **"no effect is detectable at
all"**, and the paper says so rather than claiming an equivalence it cannot support.

**Residual risk: low.** The nulls are now bounds with stated power, and the places where
the data cannot support a bound are named.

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
material (Tables S1-S10, Figure S1), with the finding and a cross-reference retained in
the main text. The builder reports the length breakdown on every run.

**Residual risk: low.** An editor may still ask for cuts; the structure makes them easy.

## 7. Author-side items that are not yet verified

These are not risks the analysis can retire; they need the authors.

- The journal's guide for authors could not be retrieved automatically (the page refuses
  automated access), so the abstract limit, highlight count and reference style were taken
  from the journal's published practice and must be re-checked before submission.
- The impact factor and JCR quartile could not be verified against Clarivate, and the
  aggregator values seen disagree. A second attempt on 2026-12-23 against ScienceDirect,
  SCImago and one aggregator returned HTTP 403 from all three. The measured acceptance
  timeline (median 61 days from receipt, IQR 45-83, 64.6 % within 72 days, n = 899
  research articles published in 2026) comes from publisher-deposited dates in PubMed and
  is the one timing figure derived from primary data. On that sample the journal is the
  fastest of the fifteen candidates PubMed can measure.
- The suggested referees are named without contact details and must be verified.
- Author names, affiliations, CRediT roles and funding statements are placeholders.

## 8. Scope of the candidate grids

**The risk.** A reviewer may object that the conclusions hold only for grids of classical
chemometric pipelines, and that a neural model - the direction much of the spectroscopy
literature has moved in - might behave differently, since the whole argument turns on how
candidates are separated and correlated.

**What was done.** A small feed-forward network was added to the candidate grid on two
libraries, one regression and one classification, taking those grids to 18 candidates, and
the whole protocol was re-run. The test is not vacuous: on the Québec library the
cross-validated minimum selected a network on 6 of 8 held-out groups and networks made up
69.2 % of all selections by all rules. The conclusion did not change - current practice
deployed a pipeline with loss 0.1394 against 0.1329 for the best of the thirteen rules,
and remained optimistic by 0.0040 loss units. On SERS the network was selected in 1.5 % of
cases and lost to the regularised linear classifier; that is reported too. The first run
of this variant stopped every fit on the iteration limit, so it was discarded and re-run
with a limit that lets the early-stopping criterion operate.

**Residual risk: moderate.** A small multilayer perceptron is not a convolutional network
trained on raw spectra, and the manuscript says so in those terms rather than claiming the
question is closed. A reviewer who wants that architecture tested is asking for something
this compute budget cannot deliver, and the honest answer is that the framework can answer
it and this study does not.

## 9. Pooled figures in mixed units

**The risk.** Several analyses run over every prediction problem, and those problems have
losses on different scales - a clay content in g/kg is of order 100 while the rest are of
order 0.1. A reviewer who notices a mean taken across them will distrust the analysis that
produced it, and would be right to.

**What was done.** Round 12 found three such places and corrected each. The group-count
sweep is now summarised within problems, because its pooled version compared eleven
problems at one end of the range with one problem at the other; the secondary rule
comparison is ranked on a scale-free bound rather than on a mean of raw losses; the
headroom analysis leads with fractions and marks its pooled means as mixed units; the
interval widths are marked as comparable between rules but not as absolute magnitudes.

**Residual risk: low.** The corrections strengthened the conclusions rather than weakening
them - the within-problem group-count trend is cleaner than the pooled one was - but a
reviewer may still want every pooled figure removed rather than qualified.

## What would change my assessment

If a reviewer produced a benchmark in which a selection rule did beat the cross-validated
minimum under group-aware validation, the paper's second claim would be wrong, and the
honest response would be to report that benchmark rather than to argue with it. The study
is set up so this can be checked: every candidate's loss on every held-out group is
stored, so a new rule can be evaluated against the same matrices without refitting
anything.
