# Final audit

A check of the submission package against the rules the work was done under. Every item
below was verified by running something, not by recollection. The commands are in
`code/scripts/`; their output on the definitive results is quoted.

---

## 1. Nothing is fabricated

| Claim | How it was checked | Result |
|---|---|---|
| No number in the manuscript was typed by hand | `scripts/audit_claims.py` matches every numeric token in the built document against the values collected from the result files, the generated tables and a declared list of design constants | "every number in the manuscript traces to a result file or to a declared design constant" |
| That check is not vacuous | A sentence with an invented figure was inserted into a copy of the document | The audit reported the number and exited non-zero |
| No experiment is reported that was not run | Every figure in the text is substituted from `results/statistics.json`, which is written by the analysis stages; a missing input makes the build fail rather than fall back | Build succeeds only with the definitive results present |
| No citation is invented | `scripts/verify_references.py` resolves every entry against Crossref | 35/35 verified cleanly; 35/35 cited |
| No claimed statistical significance is invented | p-values come from the stored analysis; the two claims the paper rests on are enforced at build time | Title guard and negative-claim guard both pass (below) |
| No claim of state of the art | Swept the built document for "state of the art", "novel", "proves", "guarantee", "always", "optimal", "outperform", "first to" | Every hit is a disclaimer or an ordinary descriptive use |

## 2. The two central claims are enforced mechanically

The build refuses to produce a document if either fails.

```
[manuscript] title claim checked against results -> raw: shift +0.0628 vs selection
  +0.0028; relative: shift +28.8% vs selection +1.4%; holds leaving out any one
  problem: yes
[manuscript] negative claim checked against results -> no rule beats current practice
  at the stated threshold
```

## 3. The experiments that back the paper

| Stage | What ran | Evidence |
|---|---|---|
| Main | 11 prediction problems, 5 libraries, 320 (regression) / 240 (classification) candidates, 82 held-out groups of which 38 are primary | `results/raw_results.csv`, `results/decomposition.csv`, `results/experiment_logs/` |
| Simulation | Design grid over G, K, separation and heteroscedasticity | `results/simulation.csv` |
| Robustness | 9 variants: forced block nesting, zone groups, a different target, two reduced grids, 4 and 12 spatial blocks, full spectral resolution, a second admissible instrument-unit assignment for NeoSpectra | `results/robustness.csv`, 780 rows |
| Seed replicates | 2 problems x 3 seeds | `results/seed_replicates.csv` |
| Post-hoc | Coverage sweep at four nominal levels, group-count sweep, instability ranks, split-half headroom, separation ratios, analytical context, minimum detectable effect, separation ratio as a predictor | eight CSVs in `results/` |
| Cost | Per-rule wall-clock | `results/computational_cost.json` |

## 4. Headline results, as measured

Over 38 primary held-out deployment groups from five libraries:

- Total optimism of current practice **+0.0762** loss units ([0.0374, 0.1242], Wilcoxon
  p = 2.9e-04), **30.3 %** of the median candidate's loss.
- Within-distribution selection bias **+0.0006** ([-0.0040, 0.0050], p = 0.637),
  **0.6 %** — not distinguishable from zero.
- Measurement-group shift **+0.0553** ([0.0243, 0.0911], p = 0.004), **23.1 %**.
- Interaction **+0.0203** ([0.0024, 0.0402], p = 0.115).
- Decomposition identity error **1.4e-14**.
- The ordering survives dropping any one of the five primary prediction problems.
- Friedman omnibus over the rules that can differ: p = 0.870. No rule differs from the
  cross-validated minimum after Holm correction.
- Effective candidate count 4.08 ([3.72, 4.45]) against grids of 240-320, below its
  structural bound of G - 1 on every unit.
- Minimum detectable selection term at 80 % power: **0.0079** loss units, 3.9 % of the
  loss scale — seven times smaller than the measured shift term, so the null is a bound.
- The separation ratio predicts the selection term across the real groups (Spearman
  -0.47, p = 0.0040) and across the simulation grid (-0.77, p = 5.2e-05); 91 % of real
  groups sit above the whole regime the simulation shows a correction paying for.

## 5. Reproducibility

| Item | Status |
|---|---|
| One command reproduces everything | `python run_all.py --mode full --secondary`; `--mode quick` for a smoke test |
| Pinned environment | `code/requirements.txt`; `results/environment.json` records the interpreter, library versions, platform and core count of the run |
| Data not redistributed | `scripts/download_data.py` fetches each library from its archive; `supplementary/data_checksums.json` records sha256 and byte count for 9 input files |
| Determinism | Master seed 20260101; two named sources of benign non-determinism documented in `code/README.md` |
| Tests | 85 pass |
| Resume | Every long stage rebuilds from stored loss matrices after an interruption; selections and the decomposition are reproduced exactly, bootstrap interval endpoints to ~1e-10 (float32 storage), documented rather than glossed |
| Package manifest | `MANIFEST.md`, generated with sha256 digests |

### Reproduction actually attempted

A clean run was made into a scratch directory with `--no-resume`, so nothing was reused:
`data`, `main`, `sim`, `cost`, `posthoc`, `stats` and `figures` all completed (35 s, 12 s,
11 s, 285 s, 2 s, 7 s after a 2 s data stage) and every expected output file was written.
That run used `--mode quick`, which cuts the candidate grid from 320 to 9, and the
document build then **refused**, because on those numbers the shift and selection terms
come out close together and the title's ordering claim is not supported. That refusal is
the guard behaving correctly on data that do not support the claim, and `code/README.md`
now says so, so that nobody reproducing in quick mode reads it as a defect. The paper's
numbers come from `--mode full`.

## 6. Internal consistency

`scripts/audit_consistency.py`: "54 cross-references resolve; 8 figures and 5 tables in
the manuscript, 1 and 9 in the supplement; numbering sequential; every exhibit accounted
for". Figure and table files are named for their display number; supplementary exhibits
carry an `S`.

## 7. The adversarial review programme

Thirteen rounds, `review_01.md` to `review_13.md`. Each "Status: fixed" was made true in code
before the file was written. The rounds that changed the research rather than the prose:

- **#1** scale-free normalisation and a build-time guard on the title's ordering claim.
- **#2** library-clustered inference extended to the primary tier.
- **#3** the separation ratio measured on the real grids, in three versions, plus a
  model-free argmin-agreement check.
- **#4** two further robustness variants aimed at modelling choices (block count, binning).
- **#5** README, pinned requirements, input checksums, resume path.
- **#6** a sign error in the direction of the central comparison, fixed at the source and
  verified against an independent computation.
- **#7** disclosure that the effective candidate count is bounded by G - 1, verified
  empirically and added as a test.
- **#8** journal fit and the framing of the negative result.
- **#9 (associate editor)** length: detailed material moved to supplementary Tables S1-S10
  and Figure S1.
- **#10** six corrections listed in that file, including the abstract's unqualified
  report of the best rule's gain and the raw-unit aggregation the full run exposed.

## 8. What is not established, stated plainly

- That selection bias is negligible in general. It was small **in these grids, with these
  group counts**, and the paper gives the condition under which it would not be.
- That the empirical-Bayes rule cannot help. It did not help here, on 38 units, and on
  7 of those it chose anything other than the cross-validated minimum at all.
- That the shift term would dominate on libraries with many more measurement groups.
- The journal's impact factor and JCR quartile (aggregator values disagree; Clarivate was
  not reachable) and its guide-for-authors requirements (the page refuses automated
  access).

## 9. Items the authors must complete before submission

1. Replace author names, affiliations, e-mail, CRediT roles and funding statements.
2. Re-check the guide for authors: abstract limit, highlights, reference style, graphical
   abstract, declaration of generative-AI use.
3. Verify the suggested referees and supply their contact details.
4. Confirm the data-availability statement matches the journal's required wording.

---

## Addendum after review rounds 11 and 12 (2026-12-23)

Two further adversarial rounds were run after the audit above. They are recorded in
`review_11.md` and `review_12.md`; what follows is only what changed in the audit's own
verdict.

**Three defects were of a class the automated checks cannot reach.** The document builder
was deleting the asterisks and underscores of mathematical notation, so `L*(k̂)` printed
as `L(k̂)` and the three terms of the paper's own decomposition printed two different ways
in consecutive sentences. A sentence asserted that the nearest-neighbour distances
"confirm the grouping separates the data" directly after quoting, for one library,
distances that say the opposite. A section attributed a sixty-fold change in loss to the
number of validation groups when it was a change of which problems were averaged. In all
three cases every number was correct and traceable, every cross-reference resolved, and
the claim was still wrong. The lesson recorded here is that number-level auditing is
necessary and not sufficient: the remaining class of error is a true number attached to a
false sentence, and only reading catches it.

**Three checks were added so these cannot recur silently:** `tests/test_markup.py` pins
the notation and the emphasis rules; `tests/test_separation_claim.py` asserts that the
wording of the separation claim agrees with the stored ratio for every shipped library;
and the leakage audit now computes and stores a size-matched nearest-neighbour ratio, so
the claim rests on a statistic that is not biased by pool size.

**The evidence base grew and the verdict did not change.** A fifth library, a size-matched
separation statistic, a validated diagnostic, a minimum-detectable-effect bound, an
independent recomputation of the whole decomposition from the stored matrices, a
two-tier aggregation check, eleven robustness variants including two that add a neural
model family, and three problems at three seeds. The headline ordering - shift 23.1 %
against selection 0.6 % of the median candidate's loss - holds on both aggregation tiers,
leaving out any one problem, and under independent recomputation to an identity error of
2.776e-17.

**The journal record was strengthened on primary data.** The acceptance-timeline sample
went from 200 to 899 dated articles after a silent truncation in the PubMed fetch was
fixed; the median fell from 66 to 61 days and the share within 72 days rose to 64.6 %. On
the enlarged samples the selected journal is the fastest of the fifteen candidates PubMed
can measure. The impact factor and JCR quartile remain unverifiable from this environment,
and are recorded as such rather than quoted from an aggregator.

**Verdict unchanged: the package is internally consistent and its claims are supported by
the results it ships.** What it cannot establish from here is unchanged too - the
journal's bibliometric standing, the guide-for-authors details, and anything requiring the
authors themselves.


## Addendum after review round 13 (2026-12-24)

A third further round was run, recorded in `review_13.md`. It differed from every round
before it in method: instead of re-reading the prose and the numbers, it opened the
rendered figures, the rendered tables and the built documents and looked at them.

**Twenty-six defects, not one of them a wrong number.** The most serious:

- **The smoke test was overwriting the shipped results.** `--out` redirected the results
  directory but not the tables and figures, so a quick-mode run rewrote the project's
  tables in place. The manuscript gave current practice as 0.2049 in Table 4 and 0.1830
  in Section 4.4. Result directories are now stamped with the mode and the directory that
  produced them, the builders refuse a stamp that is missing, quick, or from elsewhere,
  and a redirected run has been verified to leave the project tables byte-identical.
- **Figure 6 still plotted the artefact round 12 removed from Section 4.8**, and
  **Figure 2** pooled mixed units so that ten of eleven benchmarks read as zero, with the
  sign convention backwards in its axis label.
- **Figure 1 showed four of the five spectral libraries**, its key list having been
  hard-coded before the fifth was added.
- **Section 4.9 reported the 82-unit secondary tier while citing Table 4 and Figure 7**,
  which report the 38 primary units: a mean width of 8.3238 beside a figure whose axis
  ends at 0.22.
- **The manuscript printed matplotlib markup as text** - `Effect size $r_{rb}$` as a
  column heading - because labels written for the figures were reused in the tables.
- **Sections 4.6 and 4.7 were in the wrong order**, so the section asking whether the
  separation ratio merely explains the null came before the section that uses it to
  explain the null. Its opening sentence presupposed an explanation the reader had not
  been given.
- **The repository's own documentation had drifted**: 84 tests claimed against 110
  collected, a stage table missing the `recheck` stage and naming two result files that
  do not exist, and a cover letter describing a seven-section supplement that has ten.

**What this says about the checks.** Every one of these passed `audit_claims.py`,
`audit_consistency.py`, `verify_references.py` and the independent recomputation,
because each is a presentation of numbers that are correct. The guards added since -
provenance stamps, the mathtext refusal, `audit_docs.py` and `audit_journal_dossier.py` -
close the specific classes found. They do not close the class. The only instrument that
found these was opening the artefact a referee will open, and the scope of that reading
is the eight figures, five tables, ten supplementary tables and three documents in the
manifest.

**The journal decision was re-tested, not merely re-asserted.** All eighteen candidates
were re-measured on a fresh PubMed fetch a day after the first. Analytica Chimica Acta
reproduced exactly: median 61 days, IQR 45-83, mean 66.9, 64.6 % within 72 days, n = 899
of 900. Four other candidates had moved by a day or two as PubMed gained records, and the
comparison table still carried their old values; it is now checked against the measured
file by `audit_journal_dossier.py`. The two journals closest on scope, which PubMed does
not index, are recorded in the evidence file rather than omitted from it.

**Verdict unchanged, with the qualification above**: the package is internally consistent
and its claims are supported by the results it ships. The class of defect that remains
most likely is a correct number presented in a way that misleads, in an artefact nobody
has yet read.
