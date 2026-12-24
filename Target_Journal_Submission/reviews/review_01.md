# Internal review 1 — Methodology and significance

**AI-assisted internal review. This is not peer review.** I am an AI reviewer agent run inside the
authors' own pre-submission programme. I am not a referee for *Analytica Chimica Acta*, I hold no
commission from the journal, and nothing below should be represented as a journal review report.
Journal expectations are taken from `reviews/journal_profile.md`, which records that the journal's
Guide for Authors could not be retrieved and that the journal publishes no review reports; no
reviewer comment or journal rule is quoted or invented here.

Material read: `manuscript_current.txt` in full (manuscript, supplement, cover letter);
`reviews/journal_profile.md`; spot checks of `code/src/evaluation/protocol.py` (lines 108–210) and
`results/statistics.json` (lines 355–520).

> **Note added when filing this report.** The reviewer agent had no write tool and returned this
> text to the orchestrating session, which saved it verbatim. The findings below are the reviewer's
> and have **not** been verified by the orchestrator; several make specific claims about the code
> and the result files that must be checked before any of them is acted on.

## Summary of the paper as I understood it

The paper asks which of two mechanisms — winner's-curse selection bias or measurement-group
distribution shift — accounts for the optimism of a cross-validated figure of merit when a screened
chemometric pipeline is deployed on material from a new instrument, campaign, region or batch. To
answer it the authors hold out one entire measurement group at a time from five public libraries
(38 primary held-out groups, 82 including secondary soil properties), run the whole selection
procedure on the remaining groups, and then evaluate *every* candidate pipeline on the held-out
group, so that the deployment loss of whatever any rule selects is observed rather than inferred.
Deployment optimism is written as Δ_total = Δ_select + Δ_shift + Δ_interaction and measured: 0.0006
loss units of within-distribution selection bias against 0.0553 of shift penalty, with an
interaction of 0.0203. Thirteen selection rules, including a purpose-built group empirical-Bayes
shrinkage rule, are then shown not to deploy a materially better pipeline than the cross-validated
minimum, and the null is explained by a separation ratio ρ that measures whether candidates are
near-tied relative to the noise in their estimates. The actionable claims are: validate by whole
groups (which removes most of the optimism of the *reported* number at no cost), do not pay for
nested CV or BBC-CV in a screen of this kind, and split the evaluation set before quoting a grid
minimum as achievable.

My overall judgement: the research question is well posed and the ground-truth protocol is the right
instrument for it — this is the best part of the paper and it is genuinely better than the designs in
the comparator set, because it measures the truth for every candidate rather than only for the
winner. The weaknesses are (i) the decomposition is sold as a result when it is an identity, and its
middle term rests on an unexamined reference choice, (ii) the three terms are computed from models
trained on three different fractions of the data and the resulting learning-curve component is never
stated, (iii) the paper's one positive headline claim is the one place where it accepts a null
without the bound it demands everywhere else, (iv) the realisable rule with the lowest deployment
loss in the entire study is presented only as an ablation, and (v) the contribution is four or five
papers' worth of material in one submission, which is not the shape this journal publishes.

## Findings

| ID | Location | Severity | Issue |
|---|---|---|---|
| M1 | §2.2; Highlight 2; Abstract | major | "Exact decomposition" is an algebraic identity with a residual term; verifying it to 1e-9 is a tautology, and it is presented as a result |
| M2 | §2.2 Eq. (3); §5 "The decomposition depends on two reference choices" | major | Δ_shift is referenced to the grid mean, an authors' choice that moves mass between shift and interaction; no sensitivity analysis is run, and the two compared terms are not commensurable quantities |
| M3 | §3.3; `protocol.py` 135–198 | major | The three terms come from models trained on 80 %, 75 % and 100 % of the inner data; the learning-curve component of Δ_select and Δ_shift is never stated or bounded |
| M4 | §4.3; Table 3 last-but-one row; §6 ¶2 | major | The paper's one positive claim rests on p = 0.920 with a mean of 0.0285 (37 % of the original optimism) and a CI reaching 0.0706, with no minimum-detectable-effect or bound, which is exactly what §3.5 forbids |
| M5 | §4.11; Table S2; Table S8; `statistics.json` 459–479 | major | "EB using K instead of K_eff" has the lowest deployment loss of any realisable rule (0.1794 vs 0.1830), an observed advantage above its own MDE, and is in the Friedman set — yet appears in the main text only as a failed ablation with no test |
| M6 | Whole manuscript; §4.1–4.14 | major | Five distinct contributions, 15,657 words and fourteen results subsections against a journal norm of one contribution carried end to end |
| M7 | §3.3 ¶2; §2.1 Eq. (1) | moderate | "True deployment loss … known exactly" conflates ℓ_out on one realised group with the expectation over new groups that Eq. (1) defines |
| M8 | §4.7 final ¶; Table S9 note | moderate | Simulation covers ρ ∈ [0.23, 1.36] and 91 % of real groups lie above it; the central explanatory claim is an extrapolation across non-overlapping support |
| M9 | §4.7; Highlight 5; Table S9 | moderate | "Predicts" overstates a post-hoc, in-sample rank correlation over 36 units nested in 11 problems and 5 libraries, with no clustered interval |
| M10 | §4.3; ref [19] | moderate | Procrustes cross-validation is cited as context but not implemented, although it is this journal's own method for precisely the question §4.3 answers |
| M11 | §5 Limitations | moderate | Reference-method uncertainty is never propagated or discussed, although the deployment losses are measured against reference values |
| M12 | §4.6 final ¶; §6; Table S7 | moderate | The global claim that chemometric grids "are simply not" in the lottery regime is contradicted by the paper's own Austrian pH grid (ρ = 0.58) and by the 9 % of groups inside the simulated range |
| M13 | Abstract; Highlight 4 | minor | "None beats the minimum" is asserted without the best-median-group interval that §4.4 spends a paragraph resolving |
| M14 | §1 ¶3; §4.4 ¶2; cover letter ¶"Four findings" | minor | That bias corrections cannot change the deployed pipeline is true by construction, not an empirical finding, and is repeatedly presented as one of the paper's results |

---

## Findings in detail

### M1 — The "exact decomposition" is an identity, and is presented as a result (major)

**Location.** §2.2, Eqs. (2)–(3); Highlight 2 ("Deployment optimism splits exactly into selection,
shift and interaction"); Abstract ("An exact decomposition attributes…").

**Evidence.** Eq. (3) defines Δ_interaction as `[ℓ_out(k̂) − ℓ_in(k̂)] − Δ_shift`. Substituting into
Eq. (2) gives `ℓ_out(k̂) − CV(k̂)` identically, for any definition of Δ_shift whatsoever, including
Δ_shift ≡ 0 or Δ_shift ≡ 17. The decomposition therefore carries no empirical content and imposes no
constraint that could fail. The manuscript nevertheless offers numerical verification as evidence:
"The identity is exact by construction, which the implementation verifies numerically to
0.000000000 loss units on every run" (§2.2). That check tests floating-point arithmetic, not the
decomposition. Highlight 2 and the abstract both advertise the splitting as a finding.

Note that this does not make the decomposition useless — partitioning a measured total into named
components with a residual is standard and informative. The objection is to the rhetorical weight
placed on "exact".

**Why it matters for significance.** A reader of this journal who takes Highlight 2 at face value
will expect a derived result and will find a rearrangement. The paper's real novelty is the
*protocol* that makes the three terms measurable at all (every candidate scored on a truly unseen
group), which is a genuine and non-trivial contribution and is currently under-sold relative to the
identity.

**Exact fix.** (a) Replace Highlight 2 with a highlight about the measurement, e.g. "True deployment
loss of every candidate measured on 38 unseen measurement groups". (b) In §2.2 replace "The identity
is exact by construction, which the implementation verifies numerically to 0.000000000 loss units on
every run" with: "Eq. (2) holds identically because Δ_interaction is defined as a residual; it is an
accounting device, not a testable claim, and its content lies entirely in the measurability of
Δ_select and Δ_shift under the protocol of §3.3. The implementation asserts the identity numerically
only as a guard against coding error." (c) In the abstract, change "An exact decomposition
attributes" to "Partitioning that total attributes".

### M2 — Δ_shift's reference is an arbitrary choice, and the two headline terms are not commensurable (major)

**Location.** §2.2, Eq. (3), `Δ_shift = mean_k [ℓ_out(k) − ℓ_in(k)]`; §5, "The decomposition depends
on two reference choices".

**Evidence.** Two separate problems sit in this one definition.

*First*, the reference is the arithmetic mean over the candidate grid. §5 concedes that "grid
composition influences how mass is divided between the shift and interaction terms", but no
sensitivity analysis is reported anywhere in the manuscript or supplement. The grid is the authors'
own construction (§3.2: 320/240 candidates including "deep random forests on raw intensities" whose
expected losses the paper itself says differ enormously from PLS). The mean over such a grid is
dominated by poor candidates, and poor candidates can plausibly carry atypical shift penalties in
either direction. Since the whole paper turns on the size of Δ_shift relative to Δ_select, the
reader needs to see that the ordering survives a different reference. The grid-reduction robustness
variants (Table S6) report only the EB rule's advantage, not the decomposition, so they do not cover
this.

*Second*, and more fundamental: Δ_select is a quantity that exists only because selection occurred,
whereas Δ_shift is the shift penalty a *typical* candidate pays and would be essentially unchanged
if the analyst screened a single pipeline (K = 1). The sentence "the term that the bias-correction
literature exists to remove is, in these grids, the smaller part of the problem by a wide margin"
(§4.2) therefore compares a selection-induced term with a term that is not about selection at all.
That comparison is legitimate for the paper's practical question (*where should an analyst spend
effort?*) but it is not the comparison the title implies (*which mechanism drives the optimism of
cross-validated pipeline choice?*), because only Δ_select and Δ_interaction are attributable to the
choice. On the paper's own numbers the choice-attributable part is 0.0006 + 0.0203 = 0.0209, which
is not negligible beside 0.0553, and the interaction's CI excludes zero.

**Exact fix.** (a) Add a decomposition-reference sensitivity row set to §4.2 or the supplement:
recompute Δ_shift with the grid *median*, and with the in-distribution-best candidate (argmin of
ℓ_in) as reference, and report the resulting three-term split in each case. These require no
refitting — the stored loss matrices contain everything needed. (b) In §4.2, after the first
sentence, insert: "Δ_select and Δ_interaction are the parts attributable to the act of choosing;
Δ_shift is a property of the data and the grid that a single-candidate study would also pay. The
comparison drawn here is between what a bias correction can remove (Δ_select) and what it cannot
(Δ_shift + Δ_interaction), which is the comparison that bears on where effort should go." (c) Soften
the title's "not selection bias" to reflect that the choice-attributable total is 0.0209, not 0.0006
— e.g. "Measurement-group shift dominates the optimism of cross-validated pipeline choice in
multivariate calibration".

### M3 — The three terms rest on three different training-set sizes (major)

**Location.** §3.3 ¶1; `code/src/evaluation/protocol.py` lines 135–198.

**Evidence.** The code shows three distinct fits per candidate:

- `cv_rand`: `GroupKFold(n_splits=5)` over blocks of the inner data → each fold model is trained on
  ≈ 80 % of the inner data (lines 165–175).
- `loss_in`: models fitted on `Xin[tr_in]`, where `te_in` is `in_dist_frac = 0.25` of the inner
  blocks → trained on ≈ 75 % of the inner data (lines 138–143, 190–197).
- `loss_out`: `preds_full = _fit_predict_group(..., Xin, yin, [Xout])` → trained on **100 %** of the
  inner data (line 182).

So Δ_select = ℓ_in(k̂) − CV(k̂) differs by a 5-point training-size gap on top of the winner's curse,
and Δ_shift = mean_k[ℓ_out(k) − ℓ_in(k)] compares a 100 %-trained model with a 75 %-trained one. The
manuscript states the 25 % fraction (§3.3) and "fitted to all inner data" (§3.3) but never notes that
the three estimands sit at three points of the learning curve, and never quantifies the consequence.
§5 mentions only the *sampling error* of the holdout, not a systematic learning-curve component.

**Direction, stated fairly.** Both distortions happen to be conservative for the paper's conclusion:
less training data inflates ℓ_in, so Δ_select is biased *upward* (the paper's near-zero selection
term is if anything an over-estimate), and more training data deflates ℓ_out, so Δ_shift is biased
*downward*. I am not claiming the headline reverses. I am claiming that a reader cannot verify that
without the numbers, and that a methods paper whose entire claim is a comparison of two measured
magnitudes must close this.

**Exact fix.** (a) State the three training fractions explicitly in §3.3: "CV(k) is estimated from
models trained on four fifths of the inner data, ℓ_in(k) from models trained on three quarters, and
ℓ_out(k) from models trained on all of it." (b) Add a learning-curve check using the matrices already
stored: recompute Δ_shift with ℓ_out obtained from models trained on a 75 % subsample of the inner
data (one extra fit set per held-out group, or a subsample of the existing LOGO fits), and report
the change. (c) Add one sentence to §5 giving the sign of each distortion and stating that both are
conservative with respect to the reported ordering.

### M4 — The one positive claim accepts a null without the bound the paper demands elsewhere (major)

**Location.** §4.3; Table 3 row "Total optimism (group-aware CV)"; §6 ¶2; Abstract.

**Evidence.** §4.3 states: "Replacing the random cross-validation by leave-one-group-out
cross-validation … changed the optimism of the reported figure from 0.0762 to 0.0285 loss units
([-0.0081, 0.0706], Wilcoxon p = 0.920). After that change the reported figure is approximately
honest: its residual optimism is not distinguishable from zero. This is the paper's one unambiguously
positive and actionable result."

Three problems. First, 0.0285 is 37 % of the original 0.0762 and 16 % of the 0.1830 loss current
practice achieves — it is not obviously small, and the upper CI endpoint 0.0706 is almost the whole
original optimism. Second, p = 0.920 is being read as evidence of honesty, which is exactly the
inference §3.5 rules out: "a non-significant p-value is not evidence of equivalence. Each comparison
is therefore also reported as a bound". No bound and no minimum detectable effect is reported for
this comparison — Table S8 covers the selection term, the shift term and eight rule comparisons, but
not this one, which is the paper's headline *positive* result. Third, the mean (+0.0285) and the
median (−0.0058, Table 3) disagree in sign, so the mean is carried by a few large positives and the
claim is sensitive to aggregation in precisely the way §4.4 analyses carefully for the best-median
rule.

**Why this is the most consequential finding in the review.** The journal profile records that the
accepted evaluation-type papers in this journal "lead with what the reader should do" (profile §3).
This paper's recommendation to the reader rests on this one result. If it is stated as "not
distinguishable from zero" on a p = 0.920 with a CI reaching 0.0706, a careful reader will discount
it, and the paper then has no positive headline at all.

**Exact fix.** (a) Add a row to Table S8 for "residual optimism under group-aware CV" using the same
bootstrap MDE machinery already implemented in §4.5. (b) Rewrite the §4.3 sentence as: "Group-aware
validation removed 0.0476 loss units of optimism [0.0261, 0.0706] (p < 0.0001), leaving a residual of
0.0285 whose interval [-0.0081, 0.0706] is consistent with zero but also with an optimism of up to
X % of the loss current practice achieves; the paired reduction, not the residual, is what the data
establish." (c) Replace "the reported figure is approximately honest" with the directional claim the
data support — group-aware validation removes most of the optimism — and say explicitly that the
residual is bounded, not shown to be zero. (d) Make the same correction in the abstract and in §6 ¶2.

### M5 — The best-performing realisable rule in the study is buried as an ablation (major)

**Location.** §3.4 (last sentence); §4.4; §4.11; Table S2; Table S8;
`results/statistics.json` lines 459–479 and 363–375.

**Evidence.** Table S2 gives deployment losses: GEB-Select 0.1820, EB without shrinkage 0.1830, EB
with pooled variance 0.1830, **EB using K instead of K_eff 0.1794**, cross-validated minimum 0.1830.
The K-variant is the lowest number in the table and the lowest of any realisable rule reported
anywhere in the paper. `statistics.json` records for it `mean_diff = -0.003539` (advantage +0.0035),
`n_changed_selection = 9`, uncorrected `p_value = 0.1386`, `mean_diff_ci95 = [-0.00825, +0.00016]`,
`p_holm = 1.0`. Table S8 gives its minimum detectable effect as 0.0021, i.e. the **observed
advantage (0.0035) exceeds its own MDE**, which is true of no other rule in the paper. And
`friedman_true_loss.rules` (lines 363–375) includes `geb_naive_keff` among the ten rules in the
omnibus test — so the analysis already treats it as a competing rule — while §3.4 lists it as one of
"three ablations" and §4.4's rule-by-rule comparison omits it entirely. §4.11 describes it only as
"inflates the prior variance and therefore weakens the shrinkage further", with no mention that it
deployed the best pipelines.

The CI does (barely) include zero and Holm p = 1.000, so I am not claiming the rule works. I am
claiming the paper's rule set is inconsistent across its own analyses, and that the one result most
awkward for the headline is the one the main text does not test. That is the kind of selective
emphasis a reader checks a negative-result paper for.

**Exact fix.** (a) Make the rule set consistent: either report `geb_naive_keff` in §4.4 and Table 4
alongside the other re-ranking rules, with its Wilcoxon p, Holm p, interval and library-clustered
interval, or remove it from the Friedman set and say why. (b) Add to §4.11: "The variant that
substitutes K for K_eff deployed the lowest mean loss of any realisable rule examined here (0.1794
against 0.1830 for the minimum, advantage 0.0035 [−0.0002, 0.0082], uncorrected Wilcoxon p = 0.139,
Holm p = 1.000, better on 6 of 38 groups and worse on 3). It is the only comparison in the paper
whose observed effect exceeds its own minimum detectable effect, and it is reported here rather than
omitted; the interval includes zero, the sign pattern is close to even, and the library-clustered
interval is wider still, so it does not overturn §4.4 — but it is the one place where a reader might
reasonably look for a surviving effect." (c) Reconcile the arithmetic: §3.4's "thirteen rules" plus
three ablations, versus an omnibus over ten including one of those ablations, needs a single
authoritative list.

### M6 — Contribution shape and size against what this journal publishes (major)

**Location.** Whole manuscript; §4.1–§4.14 (fourteen results subsections); 15,657 words per the
journal profile.

**Evidence and comparison.** See the comparison section below for the DOI-by-DOI detail. In short,
the submission bundles: (1) a measurement of the decomposition; (2) a new selection rule
(GEB-Select) with ablations; (3) a theoretical condition (the separation ratio) with a simulation
study; (4) a group-count sweep; (5) a methodological correction to how grid oracles are quoted. Any
one of (1)+(3), or (5) alone, is the size of contribution the comparator papers carry. The profile
records this as "the single clearest structural difference between our submission and the accepted
work examined" and as "the most likely editorial request".

**Exact fix.** Cut to the two contributions the title asserts and move the rest. Concretely: (a)
GEB-Select's derivation (§2.4 Eqs. (6)–(9), ~1.5 pages) and its ablation (§4.11, Table S2, Fig. S1)
go to the supplement, with one paragraph in §4.4 saying a purpose-built shrinkage rule was derived
and tested and did not help, pointing to S§; this costs nothing because the rule's result is null.
(b) §4.8 (group-count sweep) reduces to three sentences with Tables S4–S5 as the record. (c) §4.10
(split-half oracle) is the paper's cleanest transferable methodological point and should stay, but
at half its present length. (d) Target ≤ 9,000 words of main text. The decomposition, the
group-aware-validation result, the rule comparison, the separation ratio and the oracle correction
all survive this cut intact.

### M7 — "Known exactly" conflates one realised group with the estimand of Eq. (1) (moderate)

**Location.** §3.3 ¶2; §2.1 Eq. (1); Abstract ("so the true deployment loss of any selection is
known exactly").

**Evidence.** Eq. (1) defines the target as `L*(k) = E_g*[ℓ(f_k(D), g*)]`, an expectation over new
measurement groups. What the protocol measures is ℓ_out(k) on one realised group, which is an
unbiased but single-draw estimate of that expectation, additionally carrying finite-sample noise
from the n_out samples in the group. The paper is aware of this — §4.10 is built entirely on the
fact that ℓ_out is noisy enough for a grid minimum over it to be badly optimistic — so the strong
phrasing in §3.3 and the abstract contradicts §4.10.

**Exact fix.** In §3.3 and the abstract replace "the true deployment loss … is known exactly" with
"the realised deployment loss of whichever candidate a rule selects is observed rather than
estimated, for every candidate and on every held-out group". Add to §3.3: "ℓ_out(k) is an unbiased
single-draw estimate of L*(k) in Eq. (1), not L*(k) itself; §4.10 quantifies what that distinction
costs when a minimum is taken over it."

### M8 — Simulation and real data have almost disjoint ρ support (moderate)

**Location.** §4.7 final paragraph; §4.6 final paragraph; supplement S9 note.

**Evidence.** "The simulation spans separation ratios from 0.23 to 1.36 … The real grids measured
here reach 15.15, and 91 % of deployment groups lie above the whole simulated regime" (§4.7). So the
simulation, which is the paper's evidence that the mechanism is real, operates in a regime the data
almost never occupy, and the data occupy a regime the simulation never explores. The inference "The
null results of §4.4 are therefore what the theory predicts for data of this kind" requires
extrapolating a monotone ρ-to-regret relation across a gap with no overlapping support. The
simulation is cheap (no spectra, no refitting) and there is no reason not to close the gap.

**Exact fix.** Extend the simulation design grid to cover ρ up to ≈ 15 — i.e. add configurations
with larger `sd(μ_k)` or more groups — and report that regret of the argmin and the advantage of the
shrinkage rule both fall to negligible values across the observed real range. That converts the
central claim from an extrapolation into an interpolation and makes Fig. 5 and §4.7 mutually
consistent. Re-state the "91 %" sentence afterwards as a statement about where the real grids sit
within a simulated range that now contains them.

### M9 — "Predicts" overstates a post-hoc, nested, in-sample association (moderate)

**Location.** §4.7; Highlight 5 ("A separation ratio computable in advance predicts when selection
bias bites"); §6; Table S9.

**Evidence.** Three things weaken the word "predicts". (i) §3.5 declares the analysis post-hoc:
"the test of the separation ratio as a predictor in Section 4.7" is one of five analyses "added
after a pilot run had refuted the hypothesis the study was designed around". (ii) The correlation is
computed over n = 36 deployment units which are nested inside 11 prediction problems inside 5
libraries, and Table S7 reports only one ρ per problem, so most of the variation driving
Spearman −0.47 is between-problem; the bootstrap interval in Table S9 resamples units, not
libraries, while §4.4 argues at length that unit-level resampling overstates replication for exactly
these data. (iii) There is no out-of-sample element: ρ and the selection term are both computed on
the same 36 units.

**Exact fix.** (a) Recompute the §4.7 correlation with a library-clustered bootstrap, as §4.4
already does for the rule comparisons, and report both intervals. (b) Report the problem-level
correlation (n = 11) alongside the unit-level one. (c) Change Highlight 5 and §6 from "predicts" to
"is associated with", or add "post-hoc" to the sentence, consistent with §3.5.

### M10 — Procrustes cross-validation is cited but not tested (moderate)

**Location.** §4.3; reference [19] (Kucheryavskiy et al., 10.1016/j.aca.2023.341096).

**Evidence.** The paper's one positive claim concerns how a validation set should be constructed so
that the reported figure is honest (§4.3). Procrustes cross-validation is a method published in this
journal for generating validation sets that make cross-validated estimates more trustworthy, and
the manuscript cites it in the introduction ("Procrustes cross-validation [19] … have been proposed
to make the estimates more trustworthy") but never implements it. §4.3 compares exactly two
protocols: block-aware random 5-fold and leave-one-group-out. For the target journal this is the
most visible missing comparator, because it is the journal's own closest prior art on the paper's
one positive result, and the authors nominate its first and second authors as suggested referees.

**Exact fix.** Either (a) add Procrustes CV as a third protocol in §4.3 and in Table 3 — it produces
a validation set from calibration data and so yields a CV(k) that can be dropped into the same
decomposition without any new model fitting beyond the PCV-generated sets — or (b) state explicitly
in §4.3 why it is out of scope, i.e. that PCV, like the bias corrections, is computed from
calibration material only and therefore cannot by construction address the shift term, which is a
prediction the paper's framework makes and could test. Option (a) is much stronger for this journal.

### M11 — Reference-method uncertainty is not addressed (moderate)

**Location.** §5 Limitations (absent); §4.1 Table 2.

**Evidence.** Every deployment loss in the paper is an error against a reference value (soil organic
carbon, pH, clay, analyte class) whose own measurement uncertainty is not propagated and not
mentioned anywhere in the manuscript. §5 has a paragraph on the modelling scale and one on compute
budget, but none on the reference method. The journal profile (§4, item 5) records that the 2026
tutorial 10.1016/j.aca.2026.345155 names the uncertainty of the primary reference technique as a
neglected issue in the field. For a paper arguing about the honesty of reported figures of merit
this is a natural question from an analytical-chemistry readership.

**Exact fix.** Add a Limitations paragraph: "Reference-method uncertainty. The losses reported here
are errors against reference values whose own uncertainty is not propagated. Because every candidate
and every selection rule is scored against the same reference values on the same samples, that
uncertainty inflates all losses alike and cannot favour any rule, so it does not affect the
comparisons; it does mean the absolute magnitudes include a reference component, and that a shift in
reference practice between measurement groups would appear here as part of the shift term." If any
of the five libraries documents its reference-method precision, quote it.

### M12 — The global "not in that regime" claim is contradicted by the paper's own table (moderate)

**Location.** §4.6 final paragraph; §6; Table S7.

**Evidence.** §4.6 concludes that the conditions the mechanism needs "are simply not the conditions
of a chemometric pipeline screen, where a two-component PLS model and a deep random forest on raw
intensities differ in expected loss by far more than cross-validation noise." But Table S7 shows the
Austrian pH grid at ρ(noise-corrected) = 0.58 and ρ(pairwise) = 0.41, inside the simulated
lottery regime, with the lowest argmin agreement in the table (0.40); §4.6 also notes "The smallest
corrected value on any single grid was 0.00"; and §4.7 concedes 9 % of groups are not above the
simulated range. Austrian pH also carries one of the largest optimism values in §4.1 (0.2182). So
the paper contains a counter-example to its own general claim and does not discuss it.

**Exact fix.** Replace the global assertion with the quantified one, and use the counter-example as
support for the diagnostic rather than hiding it: "Nine of the eleven grids screened here sit well
above the regime in which a correction pays (Table S7); the Austrian pH grid, at ρ = 0.58, does not,
and it is also the grid on which the selection is least stable (argmin agreement 0.40) and the
optimism of current practice largest (0.2182 pH units). That is the pattern the separation ratio
predicts, and it is the reason the ratio is worth computing rather than assuming." Then check
whether the EB rule helps specifically on Austrian pH — Table S6 shows the Austrian pH variant with
an EB advantage of −0.0030, which, if it holds, is an honest negative to report in the same place.

### M13 — The abstract asserts a conclusion the results section has to work to defend (minor)

**Location.** Abstract ("none deployed a better pipeline than the minimum (best 0.0149 loss units,
Holm p = 1.000)"); Highlight 4.

**Evidence.** §4.4 devotes a full paragraph to the fact that the best-median-group rule's bootstrap
interval on the mean paired difference, [0.0019, 0.0303], excludes zero, and resolves it by
appealing to the rank test, the near-even sign pattern and the library-clustered interval
[−0.0025, 0.0323]. The abstract quotes the point estimate and the Holm p-value but not the interval
that required the discussion, which a reader comparing abstract with §4.4 will notice.

**Exact fix.** In the abstract, after "(best 0.0149 loss units, Holm p = 1.000)" add "; the one
interval that excluded zero over deployment groups included it once whole libraries were resampled".
Nine words, and it removes the appearance of selective quotation.

### M14 — A by-construction fact is repeatedly presented as a finding (minor)

**Location.** §1 ¶3; §4.4 ¶2 ("The first family needs no test"); §6 ¶2; cover letter, "Third, the
established bias corrections address the small term and, because they re-rank nothing, cannot change
which pipeline is deployed at all".

**Evidence.** §1 already establishes analytically that corrections which adjust the reported number
select the same pipeline by construction, and §4.4 says so: "The first family needs no test." The
empirical confirmation on 38 groups is a useful implementation check, not a result, yet it is listed
as the third of four findings in the cover letter and as a conclusion in §6.

**Exact fix.** Keep the empirical verification (it guards against implementation error) but label it
as such: in §4.4 add "This is a consequence of their construction rather than a finding; it is
verified on all 38 groups as a check on the implementation." In the cover letter, demote it from a
numbered finding to a clause inside the first finding.

---

## Comparison with the journal profile's papers (by DOI)

**10.1016/j.aca.2026.345655 — cross-study validation and guidance for resampling approaches for
PLS-DA (twelve datasets).** The profile identifies this as "the closest peer to our design"
(profile §3). Two differences matter for significance. *Shape*: that paper is self-described as "In
this tutorial study, we systematically evaluated how common resampling methods influence model
selection…" (profile §3), i.e. a single systematic evaluation framed as guidance, over twelve
datasets, with one statistical framework. Ours is a systematic evaluation plus a new rule plus a
theory plus a simulation plus an oracle correction (M6). *Statistics*: that paper reports "A
Bayesian Bradley-Terry analysis revealed that K-fold cross-validation with five folds consistently
produced the least biased estimates" (profile §3). Our paper's central results are nulls, and it
handles them with an ad hoc device — "the larger of the two interval endpoints in absolute value"
(§3.5) — while conceding "no equivalence margin was specified in advance". A Bayesian analysis with
a region of practical equivalence is the natural tool for exactly this and is cited ([34], Benavoli
et al.) but not used. **Recommended response:** add a short paragraph in §3.5 stating why the
frequentist framing was chosen *and* reporting, for the three headline nulls, a Bayesian posterior
probability that the paired difference lies within a stated ROPE. The paired differences are stored;
this is an analysis-only addition. The profile notes our answer currently appears in §4.5, "rather
than anywhere a reader looking for it would land".

**10.1016/j.aca.2026.345155 — "Old advice on multivariate calibration: still in force, but not
always followed. A tutorial".** Thirty-six references, explicitly a tutorial, and per the profile it
"names 'the proper statistical comparison of root mean square prediction errors for different
models' as one of three issues the field neglects" and flags reference-method uncertainty. Our paper
speaks directly to the first of those (it is an entire paper about comparing RMSEPs properly) and is
silent on the second (M11). It is also the comparator that most supports repositioning: a tutorial
whose headline is "old advice still in force" is a negative-result paper that this journal accepted,
and it leads with what to do. **Recommended response:** keep the measurement framing but add an
explicit guidance register — §4.14's five-item reporting checklist is already the right material and
should be promoted (a numbered box, and one sentence in the abstract), and the paper should cite
345155 where it makes the same recommendations.

**10.1016/j.aca.2025.344229 — XYOnion, a layer-based calibration/validation splitting method.** One
algorithm, "systematically compared against commonly used methods such as random splitting,
Kennard-Stone, SPXY, and Onion" (profile §3). This is the journal's standard method-paper shape, and
it is instructive for M6: a whole ACA paper is one splitting rule plus four baselines. Our §4.3 — two
validation protocols compared on 38 held-out groups, with the decomposition attached — is already
larger than that, and could stand as the paper. It is also a missing-baseline cue: XYOnion, like
Kennard-Stone and SPXY, constructs splits from calibration material only, which the paper's own
framework predicts cannot address Δ_shift. Testing one such splitter alongside random and
leave-one-group-out CV in §4.3 would make the paper's central claim constructive for this
readership rather than only comparative.

**10.1016/j.aca.2023.341096 — Procrustes cross-validation of multivariate regression models.**
Fifteen references, one resampling scheme, hybrid open access. This is the sharpest comparison in
two respects. First, size: 15 references and one idea against our 35 references and five ideas.
Second, substance: PCV is the journal's own prior art on the question §4.3 answers, it is cited as
context [19] and never tested (M10), and its authors are two of the five suggested referees. A
submission that nominates the PCV authors as referees and does not evaluate PCV invites the obvious
question.

**10.1016/j.aca.2025.344838 — validation strategy part 2 (recipes for avoiding overfitting).** Cited
in our manuscript as [18] for naming biased model selection among the causes of overfitting. Our
paper's result partially *qualifies* that journal's own recent guidance — it finds the selection
term small in the grids chemometricians screen — which is a real and publishable relation to prior
work in the same venue, and §1 should say so explicitly rather than only citing it in a list. That
positioning ("we supply the magnitude that the recent guidance in this journal asserted
qualitatively, and the magnitude is smaller than the guidance implies for screens of this kind") is
the strongest significance argument the paper has and is currently buried.

**On dataset count and baselines.** The profile's measurement stands: five libraries, eleven problems,
38 primary groups is above the median for the journal and second only to 345655; thirteen rules is at
or above the norm for baselines. Neither is a weakness, and neither should be padded. The problem is
contribution *shape*, not evidence *volume*.

**On whether the negative headline carries enough positive content for this journal's readers.** On
balance, yes — but only just, and only if M4 is fixed. The positive content is: the magnitude of the
shift term, measured for the first time against the selection term in this setting (genuinely new);
the reduction in reported optimism from group-aware validation (new as a magnitude, not as advice —
Roberts et al. [15] and the journal's own 341532/344838 already give the advice); the honest
coverage of predictive versus resampling intervals (§4.9, a clean positive that is currently the
tenth subsection and deserves more prominence); the separation ratio as a pre-computable diagnostic
(§4.7, subject to M9); and the split-half oracle correction (§4.10, the most portable result in the
paper and the one most likely to be reused by other authors). That is enough for a reader to act on.
What it is not, at present, is enough for a reader to *find*: the two most reusable positives (§4.9,
§4.10) sit behind seven subsections of null results, and the abstract reaches them only in its last
sentence. Reordering §4.9 and §4.10 earlier, or signposting them in the abstract, would do more for
the paper's reception in this journal than any additional experiment.

---

## What I checked and could not fault

- The ground-truth protocol does answer the question it is set. Holding out a whole group, running
  selection on the remainder, and scoring *every* candidate on the held-out group is the right
  instrument, and it is what makes Δ_select, Δ_shift and the rule comparison measurable on identical
  fitted models with no possibility of a rule being favoured by the evaluation. I could not find a
  way for a rule to gain an advantage from the evaluation as implemented.
- Pre-registration discipline: §3.5 declares five post-hoc analyses, names the refuted original
  hypothesis, and states that nothing specified before the pilot was dropped. This is unusually
  candid and is a significance asset, not a liability.
- The decision not to quote a ratio of the two means because the denominator is indistinguishable
  from zero (§4.2) is correct and well explained.
- The relative-scale handling (median candidate's loss as denominator, leave-one-problem-out checks,
  medians alongside means, exclusion of zero-denominator units) in §4.1–4.2 is thorough.
- §4.10's distinction between apparent and attainable headroom is sound and, as far as I can see,
  correctly reasoned.

RECOMMENDATION: major revision
