# Review round 11 — post-revision adversarial read

Written after the work done in response to "improvise more / remove all rejection issues".
The revision added a fifth library, a minimum-detectable-effect analysis and a test of the
separation ratio as a predictor. Each addition is a new opportunity to get something wrong,
so this round attacks the additions themselves rather than re-reading the original paper.

Every finding below was fixed before this file was written. Nothing here is a plan.

---

## F1 — The post-hoc tables pooled the main run with the robustness variants (serious)

**The finding.** Every post-hoc analysis (`separation`, `instability_rank`, `headroom`,
`alpha_sweep`, `group_count_sweep`) is built by reading every `raw_*.json` in the results
folder. The robustness stage and the seed-replicate stage write their runs into that same
folder. So those tables contained the main run *plus* nine robustness variants *plus* six
seed replicates: `separation.csv` held 143 rows for 82 deployment groups, with 43 duplicate
(problem, group) keys, and two dataset keys (`austrian_soil`, `quebec_soil`) that are not
prediction problems at all but variant artefacts. The headline coverage figures, the
instability ranks, the headroom estimate and the separation ratio were therefore computed
over duplicated units and over designs the paper does not claim to be analysing.

This was found by checking the new diagnostic's merge: it reported n = 50 where only 38
primary units exist, which is impossible, and the cause was the duplicate keys.

**Severity.** Serious. It does not change the direction of any conclusion — re-running
everything moved the separation ratio and the coverage figures only slightly — but a
reviewer who recomputed any of those numbers from the shipped files would have found a
different n, and would have been right to ask what else was pooled.

**The fix.** `_load` now takes `main_only=True` and keeps only the runs whose tag is a key
of `problem_meta.json`, which names the main run exactly. Every post-hoc table was
regenerated: `separation.csv` 143 → 82 rows, `headroom.csv` 145 → 81, `alpha_sweep.csv`
4040 → 2296, `instability_rank.csv` 2482 → 1394, `group_count_sweep.csv` 62022 → 36924, and
no table now contains a non-problem key. The diagnostic additionally collapses the
separation table to one row per (problem, group) before merging and raises if the merge is
not one-to-one. `tests/test_group_disjointness.py` pins the filter with a synthetic results
folder containing a main run, a robustness variant and a seed replicate.

## F2 — The first power analysis invented effects that cannot occur

**The finding.** The minimum-detectable-effect calculation added a hypothetical improvement
to every deployment group, including the groups where a rule selects the same pipeline as
the cross-validated minimum. On those groups the paired difference is exactly zero under
*any* alternative hypothesis, because the two rules deployed the same model; adding an
effect there is not a hypothesis about the world. It made the study look far more powerful
than it is: `geb_select`, which changes the selection on 7 of 38 groups, was credited with
detecting a mean advantage of 0.0004 loss units.

**The fix.** The hypothetical improvement is applied only to the groups where the rule
changes the selection, and the result is reported both per changed group and as the mean
over all groups. Where a rule changes the selection on fewer than three groups the analysis
reports "not detectable" instead of a number. One rule now falls in that class, and the
manuscript names it rather than claiming equivalence.

## F3 — A ratio was printed whose denominator is not distinguishable from zero

**The finding.** Section 4.14 quoted "a ratio of 90.5 between the two means" for shift
against selection. The denominator is 0.0006 with an interval spanning zero, so the
quotient is an artefact of how close to zero the estimate happens to land; with the fifth
library added it had moved from about 22 to about 90 while the underlying claim had not
changed at all. The claims audit caught it because no result file contains 90.5.

**The fix.** No ratio is quoted. The sentence now says why, and points at the two intervals
and the relative magnitudes, which are the comparison that carries the claim.

## F4 — The NeoSpectra library would have leaked without an explicit construction

**The finding.** Most of the 2,104 soils in the new library were scanned on several of the
nine handheld units. Taking the published records as they stand would have put the same
soil in a training group and in a held-out group — the exact failure this paper exists to
measure, introduced by the paper itself.

**The fix.** Each sample is assigned to exactly one unit before anything else, by a
deterministic rule that reads only the sample-by-unit incidence. A unit test asserts that
no sample appears in two groups, for all three targets. Because the assignment is a
decision rather than a property of the data, a robustness variant repeats the analysis
under a second, equally admissible assignment that moves about half the samples; the
conclusion is unchanged. The manuscript states the decision and the rejected alternative in
the limitations rather than burying it in code.

## F5 — The alternative assignment first tried was degenerate

**The finding.** The first "alternative assignment" sent each sample to the unit holding the
most so far. It piles the library onto two devices (G = 2 after the minimum-group filter),
which tests nothing.

**The fix.** The alternative visits the samples in the reverse order and still balances;
it reassigns 1,084 of 2,104 samples and keeps all nine units. The rejected variant is
documented in the loader's docstring, so the next reader does not repeat it.

## F6 — Hard-coded dataset counts in the prose

**The finding.** "Four public libraries", "two soil spectral libraries", the binning factors
and the sample cap were written as words in the manuscript text and would have silently
contradicted the data once a fifth library was added.

**The fix.** The library count is derived from `problem_meta.json` and rendered as a word;
the benchmark enumeration, the binning factors and the cap were corrected and the cap
sentence now states what is actually true (1600 for two libraries, the others used whole,
with the reason).

---

## F7 — Two sentences that no longer matched the numbers they described

**The finding.** The power section said "an effect twice the size of the one observed
would have been detected four times in five". That was true when the minimum detectable
effect was about twice the observed selection term; with the fifth library added it is
about thirteen times, and the sentence had become a quiet understatement of the paper's
own result while reading like a measurement. The same section named only the loosest of
the rule bounds and described a single rule with plural grammar.

**The fix.** The sentence no longer asserts a ratio it does not compute. The rule bounds
are reported as a range with both ends named and the rule that attains each, with the
reason a rarely-acting rule gets a tight bound. The singular case is written in the
singular. Table S5 now gives each robustness variant a readable label instead of its
internal key, which was the last place in either document where a key leaked into the text.

## F8 — A reference for the new library that could not be tied to the deposit

**The finding.** A new library invites a citation to the paper describing it. Crossref
returned no publication that can be tied to this Zenodo deposit, and inventing one is the
failure mode this project exists to avoid.

**The fix.** The deposit itself is cited by DOI in the data-availability statement, as the
other datasets are. One verified paper (Crossref match score 1.00) is cited for the narrow
claim its title supports — that handheld near-infrared instruments are being applied to
farm-scale soil carbon monitoring — and nothing more is attributed to it. The reference
audit now covers 35 of 35 entries, all verified cleanly.

## What this round did not find

No error in the decomposition identity (it still telescopes to 1.4e-14 over 38 units), no
number in either document that fails to trace to a result file, no unresolved
cross-reference, and no overclaiming language. The title's ordering claim still holds on
the raw axis, on the scale-free axis, and after dropping any one of the five prediction
problems.
