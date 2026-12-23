# Review round 12 — post-revision adversarial pass

**Date:** 2026-12-23
**Scope:** the manuscript, supplement and cover letter as rebuilt after round 11,
read as a hostile referee would read the rendered DOCX rather than the source.
**Standing rule:** every finding below was fixed, and every audit re-run, before
this file was written. Nothing here is a to-do list.

---

## F1 — Typesetting silently destroyed the paper's mathematical notation (serious)

Equation (1) defines the deployment loss `L*(k)` as an expectation over an unseen
measurement group `g*`. In the rendered document that sentence read:

> "where the expectation is over new measurement groups g. Published practice
> estimates L(k̂) by the cross-validated loss of the selected candidate."

Both asterisks had been deleted and the prose between them silently italicised.
The cause was the builders' inline-markup rule: a single asterisk opened italics
anywhere, so an asterisk used as notation paired with the next one in the
paragraph and both were consumed as delimiters. The symbol in the equation was
therefore not the symbol in the sentence that discusses it — `L*`, the quantity
the whole paper is about, printed as `L`, a different quantity in this paper's
own notation.

This is the kind of defect that survives every numerical audit, because no number
is wrong. It was found only by reading the rendered output.

**Fixed** by requiring Markdown's flanking rule: a single asterisk opens italics
only at the start of a span or after a space or opening bracket, and closes only
before a space, punctuation or the end. Rebuilding changed exactly two characters
in the whole document — the two lost asterisks — so no intended emphasis was
broken. Pinned by `tests/test_markup.py`, which checks the notation survives,
that no prose is italicised between two notation asterisks, and that genuine
bold lead-ins and genuine italics still render.

## F1b — The same defect for underscores had corrupted the whole theory section (serious)

Fixing F1 exposed a larger instance of it. This paper writes subscripts in prose
as `X_y`, matching its own display equations. The underscore had the same
permissive emphasis rule, so the underscore of one symbol paired with the
underscore of the next, both vanished, and the words between them were
italicised. Which symbols survived depended only on where the accidental pairing
happened to fall, so one paragraph of Section 2.2 printed:

> "A large Δselect calls for a bias correction. A large Δshift calls for
> group-aware validation ... A large Δ_interaction calls for a different
> selection criterion"

— three terms of one decomposition, two of them stripped and one intact, in
consecutive sentences. Across Sections 2.2 to 2.4 the affected symbols were
Δ_total, Δ_select, Δ_shift, ℓ_in, ℓ_out, μ_k, b_g, σ_k, σ̂_k, b̂_g, ĉ_k, λ_j,
w_k and K_eff. The display equations were unaffected, because they are written
through a different path, so the equations and the prose discussing them
disagreed about notation throughout the theory.

An italic phrase in the same paragraph — "the *group-interaction variance*" —
printed with its asterisks visible, because it had been swallowed inside one of
the accidental underscore spans.

**Fixed** by the same flanking rule, applied to the underscore. Prose and
equations now use one convention, `X_y` with a literal underscore, which is
also what the equation paragraphs contain, so the symbol in Eq. (4) is the
symbol in the sentence below it. A check across all three documents confirms
no symbol now appears in two forms. Three further tests pin the subscripts, the
consistency of the decomposition symbols, and that file names such as
`run_all.py` are neither subscripted nor italicised.

## F2 — A cross-reference pointed at the wrong section (serious)

The limitations said that recurring Austrian sampling sites are addressed by
"Section 4.10". Section 4.10 is the headroom analysis. The variant that forces
every site into a single campaign year is Section 4.12, which is what the
leakage-audit paragraph in Section 3.1 correctly cites. The consistency audit
checks that a referenced section exists and is numbered sequentially; it cannot
check that the reference is apt, so this passed every automated check.

**Fixed**: the reference now reads 4.12.

## F3 — Two stale library counts contradicted the conclusions (serious)

After the fifth library was added, two sentences still said four: the limitations
opened "on four public libraries and 38 held-out deployment groups", and the
practice section said the corrected term "was small on all four libraries". The
conclusions, abstract and Table 1 all said five. A referee comparing the
limitations with the conclusions would have found the paper contradicting itself
about its own evidence base.

**Fixed**: both counts are now derived from `problem_meta.json`, as the rest of
the document already was. The figure 1 caption, which said "the four spectral
libraries", was corrected the same way and now also says "instrument libraries",
since one of the five is a gas-sensor array and not a spectral library at all.

## F4 — A hard-coded count would have gone stale again (moderate)

The replication limitation stated that seed sensitivity "was checked on two
problems only". The seed sweep now covers three. Rather than edit the number,
the sentence now counts the problems present in the seed results, so it cannot
drift from them again.

## F5 — The new analytical restatement contradicted an existing limitation (moderate)

Section 4.1 now restates the optimism as a multiplicative factor for the
log-transformed properties. The limitations said flatly that a log10
root-mean-square error "cannot be back-transformed into concentration units",
which a referee would read as contradicting the new paragraph.

Both statements are true and they are about different things, so the limitation
now says so explicitly: concentration units cannot be recovered without the
per-sample predictions, which are not retained, but a multiplicative factor can,
because an error of e on a log10 scale corresponds to a factor of 10^e. The text
adds that a factor is not a concentration and the two should not be confused.

## F6 — The first draft of that restatement printed a clay content to four decimals (moderate)

"an expectation of 87.6938 g kg-1" is not how an analyst writes a clay content,
and it implied a precision the measurement does not have. The paragraph now
rounds per quantity — one decimal for g/kg, two for pH, three for an error rate —
and the repeated fold-error clause was compressed into one.

## F7 — A fold-error was computed from the wrong transform flag (serious, caught before publication)

The first version of this restatement read the target transform from the
library-level inventory. Within one library some targets are log-transformed and
some are not, so Québec clay — which is modelled in g/kg — was treated as
logarithmic and reported as a fold-error of 10^87.7, a number with 88 digits. The
transform is now resolved by the loader's own predicate applied to that problem's
target column, which is what actually decided the transform when the data were
built. Three problems changed classification as a result.

## F8 — "Derive and verify" overstated what was done (minor)

The introduction's list of contributions promised to "derive and verify" the
condition for the group-level winner's curse. What Section 4.6 does is test it:
the separation ratio predicts the selection term across real groups and across
the simulation grid, with the correlations and intervals reported. "Verify"
implies something stronger than a correlational test on 36 groups.

**Fixed**: "derive and test".

## F9 — The cover letter mixed numerals and words (minor)

The editor's first page said "across 5 public libraries and five distinct shift
mechanisms" in one sentence. Small counts are now spelled throughout it.

---

## Checks re-run after the fixes

| Check | Result |
|---|---|
| `pytest tests -q` | 108 passed |
| `audit_claims.py` | every number traces to a result file or a declared design constant |
| `audit_consistency.py` | 54 cross-references resolve; every exhibit accounted for |
| Title-claim guard | holds on raw and relative scales, leaving out any one problem, and on both aggregation tiers |
| Negative-claim guard | no rule beats current practice at the stated threshold |
| Abstract length | 247 words against the journal's 250 limit |
| Full pipeline, `--mode quick` from scratch | every stage completed, no errors, about eleven minutes |
| Internal-key sweep, all three documents | none |
| Rendered-text diff after the asterisk fix | two characters, both restored asterisks |
| Rendered-text diff after the underscore fix | subscripts restored in 9 paragraphs of Sections 2.2-2.4; no intended emphasis lost |
| Symbol-form check, all three documents | no symbol appears in two forms |

## F10 — A claim about the data was contradicted by the numbers beside it (serious)

Section 3.1 described each library with the same sentence pattern, ending
"confirming that the grouping separates the data rather than partitioning it
arbitrarily". For the NeoSpectra library the figures quoted immediately before
that clause were 1.02 within a group and **0.68** across groups. The across-group
distance was the smaller of the two, so the numbers said the opposite of the
sentence that cited them. Four libraries supported the claim and the fifth
refuted it, and the template asserted it for all five alike.

The cause was diagnosed and then measured rather than assumed. A sample's own
group offers about n/G candidates for its nearest neighbour while the rest of the
data offers about n(G-1)/G, and the nearest of many draws is closer than the
nearest of few, so the raw comparison understates across-group distance whatever
the true separation. Drawing the out-of-group pool at the size of the sample's
own group, averaged over five draws, raises every library's ratio:

| Library | raw ratio | size-matched ratio |
|---|---|---|
| Gas-sensor array | 3.41 | 4.61 |
| Multi-instrument SERS | 2.36 | 2.69 |
| Austrian NIR | 1.21 | 1.71 |
| Québec VNIR | 1.15 | 1.90 |
| NeoSpectra handheld | **0.67** | **1.21** |

**Fixed** in three places. The leakage audit now computes the size-matched
distance and the ratio, and stores both, so the manuscript divides nothing. The
sentence is generated conditionally on the measured ratio: a clear separation is
claimed, a marginal one is described as marginal, and a ratio below one is
reported as giving no evidence of separation. One paragraph explains the
correction once, states that on NeoSpectra it changes the reading qualitatively,
and draws the honest conclusion - that library's nine units measured overlapping
soil populations and are distinguished by instrument response rather than by
sample composition, which makes it the least favourable of the five for a shift
effect to appear in and is why it is retained. `tests/test_separation_claim.py`
asserts that the wording agrees with the stored ratio for every shipped library,
so the claim cannot be reinstated where the numbers deny it.

The episode is worth recording for what it says about the other checks: the
number was correct, its source was traceable, the cross-references resolved and
the claim was still false. Only reading the sentence against its own figures
caught it.

## F11 — A confidence interval excluded zero beside a p-value of 1.000, unexplained (serious)

Section 4.4 reported, for the best median group, an advantage of 0.0149 loss
units with a bootstrap interval of [0.0019, 0.0303] — which excludes zero — and
a Holm-corrected Wilcoxon p-value of 1.000, in the same sentence, with no
comment. A referee reads that pair as an arithmetic error or as selective
reporting.

The first explanation that suggested itself — that the multiplicity correction
was responsible — was checked and is wrong: the **uncorrected** Wilcoxon p-value
for that rule is 0.327, so the rule was never close to significance. The real
reason is the shape of the paired differences: the rule deployed the better
pipeline on 18 of 38 groups and the worse on 13, with 7 ties and a median paired
difference of exactly zero. The mean is carried by magnitude on a handful of
groups, with no consistent direction, which is precisely what a rank test is
built not to call an effect.

**Fixed**: a paragraph now states the disagreement, gives the uncorrected
p-value, the sign split, the tie count and the zero median, and says which
accounting the conclusion rests on — the library-clustered interval, which
includes zero. The narrower interval is kept so the difference between the two is
visible rather than hidden. The sign counts, tie count, median difference and
uncorrected p-value are now collected from the results rather than written.

## F12 — The secondary analysis was ranked on incommensurable units (serious)

Section 4.4 closed by reporting that in the secondary analysis "the largest
advantage over current practice was 0.3511 loss units". The secondary problems
include a clay content modelled in g/kg, whose loss is of order 100 while every
other problem's is of order 0.1. A mean over those problems in raw loss units is
therefore close to a clay statistic, and ranking rules by it ranks them by how
they fared on clay. The figure was also about twenty times the primary analysis's
largest advantage, with no explanation of why — the explanation being that the
unit had changed.

**Fixed**: the rules are now ranked on the bound as a percentage of the loss
current practice achieves, which is already computed per rule and is comparable
across problems. The paragraph states plainly why the raw mean will not do, gives
the scale-free bound (17.0 % for the minimax over groups, the same order as the
primary analysis), and reports the raw library-clustered mean afterwards, marked
as being in raw units and given for completeness.

## F13 — A count and a description, both wrong in one phrase (minor)

The same sentence said "across 5 spectral libraries": a numeral where the
document spells small counts, and "spectral" for a set that includes a
gas-sensor array. Now "across five instrument libraries", matching the figure 1
caption.

## F14 — A 60-fold change was attributed to group count when it was a change of population (serious)

Section 4.8 asked how many validation groups are enough and answered: "With the
smallest number of groups the method permits (G = 3) the cross-validated minimum
deployed a pipeline with mean loss 13.3040 ... at G = 9 the same rule gave
0.2109". A sixty-fold fall, presented as the effect of having more groups.

It is not. The prediction problems do not reach the same group counts. All eleven
support G = 3; only the ten-batch gas-sensor array supports G = 9. The G = 9
figure is therefore that one classification problem, whose loss is about 0.21,
while the G = 3 figure averages eleven problems including a clay content in g/kg
whose loss is of order 100. The sweep's own rows confirm it: 9,504 rows at
G = 3 across eleven problems, 60 rows at G = 9 across one. The change is almost
entirely a change of which problems are averaged, compounded by the same
mixed-units problem as F12.

The section's own caveat said the analysis "is read as a within-problem trend
rather than as additional replication" — which the pooled headline contradicted.

**Fixed** by computing the trend the caveat describes. A new post-hoc analysis
summarises the sweep within each problem, between the smallest and the largest
group count that problem itself supports, with loss and optimism as percentages
of that problem's own loss under current practice. The honest result is clearer
than the pooled one and supports the paper's claim rather than confusing it:

- deployment loss is flat — median 99.9 % against 100.0 %, within five per cent
  of the reference on 6 of 11 problems;
- optimism falls from 14.1 % to 7.1 %, and falls on 9 of 11 problems;
- the instability rank moves from 0.48 to 0.43, and the empirical-Bayes rule
  tracks the argmin at both ends.

The manuscript now explains, before quoting any figure, why a pooled mean cannot
answer the question. The per-problem figures are Table S5 in the supplement, and
the pooled Table S4 carries a caveat saying it should be read down within one
rule and not across group counts.

## F15 — Pooled magnitudes in mixed units elsewhere (moderate)

The same flaw, less severely, in two other places. Section 4.9 quoted mean
interval widths in loss units pooled across problems; since every rule is
averaged over the same groups the comparison between rules is sound, but the
absolute values are not interpretable, and the text now says so (coverage, being
a proportion, needs no such caveat). Section 4.10 led with pooled absolute losses
of 8.7503, 8.0233 and 11.5937 for the split-half oracle, the naive oracle and
current practice; it now leads with the scale-free fractions, which were already
computed, and gives the pooled means afterwards marked as mixed units.

## F18 — The verification tool reported the wrong kind of failure (serious, found by running it)

A full end-to-end run in quick mode - the pipeline's own smoke test - ended with:

> `[recheck] the independent recomputation disagrees with the shipped analysis; do not
> build documents from this results directory`

The recomputation did not disagree with anything. Every recomputed term matched the
shipped statistics exactly, the identity held to 1.1e-16 and the per-group maximum
difference was 0.000e+00. What had happened is that two of the substantive claims - that
the shift term still exceeds the selection term after dropping the gas-sensor array, and
after dropping the Québec library - do not hold at quick-mode grid sizes, which is
expected, because nine candidates per grid leave the selection term relatively larger by
construction.

The tool was counting two different things in one tally and reporting both with the word
"disagrees". A reader of that message would have concluded the analysis code was broken.

**Fixed** by separating them. A disagreement between this code and the shipped numbers
exits 1 and always stops the run. A substantive claim that does not hold exits 2, and the
message says in terms that the two agree and that this is a statement about the results
rather than about the code. The stage treats exit 2 as fatal in a full run, because a
document would otherwise assert the claim, and as expected-and-allowed in a quick run. The
README now explains the two kinds of failure and what a quick run prints. The full-mode
recheck still exits 0 on the shipped results.

A quick run then completed every stage with no errors in about eleven minutes.

## Two suspicions that were checked and dismissed

Reading flagged two further cross-references as probably stale: "Section 4.7
measures it", for the separation ratio, and "Section 4.1 reports the bound
alongside the estimate", for K_eff. Both were traced in the rendered document
and both are correct - the ratio is measured in Section 4.7 and the K_eff bound
is reported in Section 4.1. They are recorded here because a review round that
lists only confirmed defects gives no sense of how many suspicions were raised
and discarded, and because neither was changed.

## F16 — The scope variant was run and had to be re-run before it meant anything (serious)

The variant that adds a neural model family to the candidate grid - registered
after round 11 but not then executed - was run during this round. On its first
execution every network fit stopped on the iteration limit rather than on the
early-stopping criterion: `max_iter=400` produced a convergence warning on every
single fit. Reported as it stood, the variant would have been a test of an
under-trained network rather than of the model family, while still producing
numbers that looked like an answer to the scope objection.

The limit was raised to 4000, the cached runs deleted so that nothing was
reused, and the variant re-run from scratch. The re-run produced no convergence
warnings.

The second question was whether the test bites at all: a model family that is
never selected tests nothing. It does. On the Québec library the cross-validated
minimum selected a network on 6 of 8 held-out groups, and networks accounted for
69.2 % of all selections by all rules. On SERS the network was selected in 1.5 %
of cases and the regularised linear classifier remained better. Both are
reported, including the one where the network lost.

The conclusion is unchanged: on Québec current practice deployed a pipeline with
loss 0.1394 against 0.1329 for the best of the thirteen rules, the same
negligible order as the main analysis, with current practice still optimistic by
0.0040 loss units.

The manuscript's limitation was rewritten accordingly. It no longer says that
deep-learning pipelines "were not included in the grid", which is now false; it
says that the main grids are classical, that a small network was added on two
libraries as a variant and changed no conclusion, and that the larger
architectures - convolutional networks on raw spectra above all - were beyond this
compute budget.

## F17 — Numerals where the document spells counts (minor)

"with 3 seeds each" and "all 11 support G = 3" both printed numerals in prose
that spells small counts elsewhere. Both now go through the same word-spelling
helper as the rest.

## What this round did not resolve

Both items that were outstanding when this file was first written have since
landed: the neural-grid variant ran (F16) and the seed sweep over the third
problem completed, raising the largest across-seed standard deviation of mean
deployment loss from 0.0067 to 0.0176 loss units, which the manuscript now
reports.

What remains outside the study is unchanged and is stated in the limitations
rather than here: convolutional architectures on raw spectra, a seed-by-problem
factorial, and any claim that no better selection rule exists. The journal's
impact factor and JCR quartile remain unverifiable from this environment - a
second attempt against three sources on 2026-12-23 returned HTTP 403 from all
three - and the journal record says so plainly.
