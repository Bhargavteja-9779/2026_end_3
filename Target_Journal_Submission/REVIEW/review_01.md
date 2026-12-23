# Adversarial review round 1 — Reviewer #1: chemometrics methodologist

**Perspective.** A senior chemometrician who reviews regularly for *Analytica Chimica
Acta* and *Journal of Chemometrics*, is sceptical of machine-learning papers that use
spectra as generic high-dimensional data, and judges a method by whether a practitioner
could act on it.

**Recommendation on the submitted draft: major revision.**

---

## Major points

**1.1 — The headline numbers pool incommensurable units.** The abstract averages
"loss units" over two regression problems reported as RMSE on a log10 concentration
scale and two classification problems reported as 1 − balanced accuracy. A mean of
"+0.0991 loss units" over such a mixture is not a quantity. Whichever problem happens to
have the largest numerical scale dominates every aggregate in the paper, including the
decomposition that the title rests on. The ordering of the selection and shift terms
could in principle be an artefact of that scaling alone.

*Status: fixed.* Every aggregate is now reported additionally as a percentage of the
**median candidate's loss on the same held-out group**
(`src/statistics/analysis.py::analyse_decomposition`). That denominator does not depend
on which candidate a rule selected, is bounded away from zero on almost every unit, and
is common to all three terms, so the relative components still sum exactly to the
relative total. Units whose median candidate achieves exactly zero loss admit no relative
scale; they are excluded from the relative figures only, and the count of such units is
reported in the text. In addition, `manuscript_text.py::title_claim_holds` now checks the
title's own ordering claim against the results in **both** raw and relative terms, and
`build_manuscript.py` **refuses to build the manuscript** if the data do not support it.
The strength of the wording ("by a wide margin" / "by a clear margin" / "though not by a
wide margin") is likewise computed from the measured ratio rather than asserted.

**1.2 — The reader cannot tell whether the models are any good.** An RMSE of 0.18 on a
log10 scale is uninterpretable on its own. If the pipelines are poor, the comparison
between selection rules may be taking place in a regime no analyst would ever occupy, and
the null results would say nothing about practice.

*Status: fixed.* A new analysis (`scripts/posthoc_analyses.py::analytical_context`,
output `analytical_context.csv`, manuscript Table 2) reports, per problem, the reference
standard deviation of each held-out group, the resulting RPD, and — for the
classification problems — the loss a constant predictor would incur and the ratio the
selected pipeline achieves against it. The text states plainly that the models are
functional and of a plausible quality for a screening study under the declared compute
budget, and that they are not state of the art for the underlying analytical problems.
Nothing is refitted for this analysis: the losses come from the stored result files and
the reference values are re-derived by the same seeded loader.

**1.3 — The compute budget may be what produces the null results.** Adjacent-channel
averaging (×4–×5) and a 1600-sample cap are applied to every candidate, so they cannot
favour a *rule* — but they could plausibly flatten the differences *between* candidates,
which is precisely the quantity the separation ratio measures. A reviewer cannot
distinguish "chemometric grids are well separated" from "this study's grids were made
well separated by binning".

*Status: addressed, and the specific test the point demands has been added.* The
robustness stage already reduced the candidate grid by an order of magnitude on two
libraries, which tests the K dependence; a new variant `quebec_no_binning` now runs the
Québec library at **full spectral resolution** (2151 variables, no adjacent-channel
averaging) with the reduced grid, which tests the binning itself. This is the variant
that could overturn the conclusion, and it is reported whatever it shows. The honest
limitation remains in Section 5 and is not softened.

**1.4 — Failed pipelines are scored at the worst loss on the fold rather than dropped.**
This needs justifying, because it could flatter rules that avoid fragile candidates.

*Status: justified in text, no change.* Scoring a numerical failure at the worst observed
loss is how a failed pipeline would be treated in practice, and dropping failures would
introduce survivorship: a candidate that fails on the hardest folds would be compared on
easier ones only. Because the same rule is applied to every candidate and every selection
rule reads the same matrix, no rule is advantaged. This is stated in Section 3.2.

**1.5 — Multiplicative scatter correction and scaling statistics.** If the MSC reference
spectrum were computed on pooled data the whole study would be invalid.

*Status: already correct, now also pinned by tests.* The reference spectrum and all
centring and scaling statistics are fitted on training rows only, inside every fold
(`src/preprocessing/chemometrics.py`); `tests/test_preprocessing.py` asserts the
train-only reference explicitly, and the SNV convention (ddof = 0) is pinned by a test
with a docstring explaining why the choice is immaterial after column centring.

---

## Minor points

- **M1.** "Loss units" should be defined at first use in the abstract, not only in
  Section 3. *Fixed*: the abstract now names the two metrics where the first aggregate
  appears, and Section 4.1 defines the relative scale before using it.
- **M2.** Reference keys in the bibliography were named after the wrong authors
  (`schmidinger2025leak` is Király & Tóth; `rodionova2025` is Lopez et al.). Although
  keys are internal, they are a standing mis-attribution hazard. *Fixed*: renamed to
  `kiraly2025`, `ezenarro2025`, `lopez2026` across the bibliography, the verification
  audit and the prose.
- **M3.** The journal's abstract limit is 250 words and the draft exceeded it.
  *Fixed*: the abstract is now 245 words, and the builder **raises** rather than warns if
  a future edit crosses the limit.
- **M4.** Table file names no longer match the display numbers after Table 2 was
  inserted. *Open, to be resolved in packaging*: the file manifest will carry the mapping,
  or the files will be renamed.

---

## What this round changed in the research, not the wording

1. A scale-free normalisation of every aggregate, with the dropped-unit count disclosed.
2. A build-time guard that makes the title unpublishable if the results contradict it.
3. A new measured quantity (RPD and constant-predictor comparison) that lets a
   practitioner judge whether the regime studied is a realistic one.
4. A new robustness variant at full spectral resolution, aimed squarely at the
   alternative explanation this reviewer raised.
