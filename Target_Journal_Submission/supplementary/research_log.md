# Research log — what was tried, what failed, and why the paper changed

This log exists so that a reader can reconstruct how the reported study came to be the
study it is. It records the directions that were abandoned, the hypothesis that the data
refuted, and the code defects that were found and fixed, including the one that cost a
complete experimental run. Nothing in it is reconstructed after the fact: each entry is
the state of the work at the time the decision was taken.

## 1. Directions considered and abandoned before any experiment

| Direction | Why abandoned |
|---|---|
| Conformal prediction under molecular-scaffold shift | Prior art. The conformal-under-covariate-shift literature already covers the construction, and scaffold splits are standard practice in QSAR; nothing was left to establish. |
| Selection-aware bootstrap over the per-sample cross-validation matrix | This *is* bootstrap bias-corrected cross-validation (Tsamardinos et al. 2018). Rather than re-propose it, it was implemented as a **baseline** (`bbc_sample`) and a group-level analogue was added (`bbc_group`). |

Fifteen candidate directions were generated and screened; the two above are recorded
because they survived screening far enough to be worth the warning.

## 1b. Benchmarks considered and rejected

Two further public libraries were examined while widening the evidence base and were
rejected on inspection, before any model was fitted. Both are recorded here because a
reader is entitled to know that the benchmark set was selected on structure rather than
on results.

- **A handheld LIBS library of lithium-bearing pegmatites** (810 spectra, 52 museum
  specimens, five mineral phases, CC BY 4.0, Zenodo 10.5281/zenodo.21805551). Attractive
  on its face: it is a fourth measurement modality and its own central result is that
  spectrum-level cross-validation overstates deployment performance relative to
  specimen-level validation, which is the phenomenon this paper measures. It was rejected
  because no grouping in it meets the protocol. Grouping by specimen gives held-out
  groups of a single class, so a balanced-accuracy loss is undefined on them; grouping by
  geographic locality gives thirteen groups of which seven contain a single class and one
  contains 415 of the 810 spectra. Either choice would have produced numbers, and neither
  would have measured deployment to a new measurement group. The spectra were downloaded,
  inspected and deleted; nothing from this library enters the results.
- **A larger-scale national soil library** was considered and set aside on compute
  grounds alone, not on structure: the sample cap needed to make it affordable here would
  have been so aggressive that the library would no longer be the library.

The five libraries that were kept each carry a grouping that is a deployment boundary in
the ordinary sense - an instrument, an instrument unit, a campaign year, a geographic
block - documented by the data provider rather than constructed here, with the single
exception of the NeoSpectra one-unit-per-sample assignment, which is declared in the
manuscript's limitations and tested by a robustness variant.

## 2. The hypothesis the data refuted

**Hypothesis as designed.** Cross-validation produces a group-by-candidate loss matrix
whose sampling error `σ_k/√G` differs between candidates, because preprocessing and
model families differ in how stably they transfer between measurement groups. Taking the
minimum should therefore preferentially return candidates with large `σ_k` — a
*group-level winner's curse* — and shrinking each candidate's mean towards the grand mean
in proportion to its own sampling variance should deploy better pipelines.

**What the pilot measured** (24 held-out deployment groups, full grids, random-CV
selection):

| Quantity | Result |
|---|---|
| Total deployment optimism | +0.0991 (median +0.0562, 19/24 positive, p = 0.0004) |
| Within-distribution selection bias | +0.0031 (15/24, **p = 0.29**) |
| Shift penalty of a typical candidate | +0.0708 (16/24, p = 0.019) |
| Selection × shift interaction | +0.0252 (14/24, **p = 0.169**) |
| Decomposition identity, max abs error | 5.55e-17 |

**The rule comparison was null.** `geb_select` 0.1715 against `cv_argmin` 0.1729 — mean
difference +0.0014, p = 0.72, better on 2 of 24 units. `bbc_group`, `tt_correct`,
`nested_logo`, `bbc_sample`, `geb_noshrink` and `geb_homoscedastic` were *identical* to
`cv_argmin`, because none of them re-ranks candidates. Oracle 0.0827.

**The hypothesis was then tested harder rather than dropped quietly.** Nine further
criteria were evaluated from the stored matrices, so that a null result for one rule
could not be mistaken for a null result for the family: means were oracle 0.0827,
median_group 0.1533 (11 better / 10 worse, p = 0.61), cv_argmin 0.1729, mean+0.25sd
0.1730, mean+0.5sd 0.1731, rank_mean 0.1756, worst_group 0.1779, trimmed mean 0.1789,
mean+2sd 0.1810, mean+1sd 0.1823. None beat the argmin.

**The mechanism was then checked directly.** Instability rank of the selected candidate
(0.5 = indifference): `cv_argmin` 0.356, `geb_select` 0.294, `oracle` 0.442. The argmin
does **not** prefer unstable candidates on real grids. Because μ_k and σ_k are positively
correlated in real grids, selecting on the mean already selects against instability. A
confound was considered — the ranking mixes mean quality with instability — so
`sigma_rank_within_tied` was written to rank instability only within the one-SE tied set
(mean tied-set size 29 candidates); it gave 0.378 and did not rescue the hypothesis.

**Decision.** The premise was wrong, and the honest paper is the one that reports which
of the two blamed mechanisms is actually large. The empirical-Bayes rule was kept and
reframed as the sharpest available test of the hypothesis, the separation ratio
ρ = sd_k(μ_k)/mean_k(σ_k/√G) was derived to explain *why* the mechanism cannot bite in
chemometric grids, and the simulation was kept because it delimits the regime in which
it does. The pivot is recorded in `experimental_design.md` and stated in the manuscript's
own limitations.

## 3. A second-order finding that came out of the refutation

If the argmin suffers only a small winner's curse, the *oracle* — the minimum of several
hundred losses measured on one held-out group — suffers a large one, because it selects
on the same small sample it is scored on. Splitting the held-out group (choose on half A,
score on half B) removes it. On quick-mode data the apparent headroom of 0.0370 loss
units (29.7 % of current practice's loss) was really 0.0131 (CI [−0.0008, 0.0280]), the
remaining 0.0239 being the oracle's own selection luck. This analysis did not exist in
the original design and is labelled post-hoc throughout.

## 4. Defects found and fixed

| Defect | Consequence | Fix |
|---|---|---|
| `bbc_sample`, `bbc_group`, `nested_logo` produced 95 % intervals while `geb_select` produced 90 % | The manuscript's "nominal 90 % intervals" claim was false and the coverage comparison was not like-for-like | All four made α-aware; regression tests added; **the in-flight full run was stopped and its output demoted to a pilot** |
| `austrian Phosphorus` was not log-transformed | `'phosphorus'.startswith('ph')` is true, so the no-log list caught it | `_NO_LOG_EXACT` / `_NO_LOG_PREFIX = ("ph_",)`; verified on all eight targets |
| Québec targets log-transformed unconditionally | pH and particle-size fractions should not be | Single `_LOG_TARGET` source of truth for both loaders |
| Optimism sign convention | Ambiguous direction | Fixed as `true − estimate`, so positive = over-optimistic |
| BBC-CV per-sample loss not class-balanced | BBC-CV estimated a different quantity from every other rule | Loss re-scaled so its mean equals 1 − balanced accuracy exactly |
| Stringified integer group labels | `All-NaN slice` at aggregation | Native dtype kept, plus a dtype-mismatch guard |
| `headroom` percentages printed `n/a` | Division by a zero reference loss | `_rel()` helper filtering non-finite values |
| `LogisticRegression(C=...)` deprecated in scikit-learn 1.10 | Future breakage | Version-aware constructor using `alpha = 1/C`; equivalence verified directly (coefficient max abs difference 0.0, identical predictions) |
| Citation-key regex matched prose subscripts such as `S[g, k]` | Spurious citation numbers in the manuscript | Key pattern now requires a four-digit year |
| Bib keys named after the wrong authors (`schmidinger2025leak/review`, `rodionova2025`) | Mis-attribution risk in prose | Renamed to `kiraly2025`, `ezenarro2025`, `lopez2026` across bib, audit and prose |

## 5. Verification that could not be completed

- **Publisher pages refused automated retrieval.** sciencedirect.com, elsevier.com and
  pubs.rsc.org returned HTTP 403. A spoofed User-Agent retry was refused by this
  session's own policy and was not attempted by any other means. Journal facts were
  therefore verified through Crossref, OpenAlex, SCImago and PubMed, and every field that
  could not be verified is flagged as unverified in `journal_selection/`. The target
  journal's guide-for-authors page is among the pages that could not be retrieved, so the
  authors must re-check the current limits (abstract length, highlight count and length,
  reference style) before submission.
- **Three references could not be verified** through either Crossref or OpenAlex
  (`holm1979`, `james1961`, `stenberg2010`) and were **removed** rather than cited
  unverified; Holm's procedure is cited through Demšar (2006). The remaining 34 of 34
  entries are verified (24 Crossref, 10 OpenAlex) and recorded in
  `references_audit.json`.
- **Guessed DOIs resolved to the wrong papers** during an early abstract-collection pass.
  All abstracts were re-fetched using verified DOIs only.
