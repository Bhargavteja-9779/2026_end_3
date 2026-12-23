# Adversarial review round 5 — Reviewer #5: reproducibility and open science

**Perspective.** Reviews for the data and code of a submission rather than its prose.
Tries to run what is provided, from a clean machine, and reports what breaks. Treats
"available on request" as a failure.

**Recommendation on the draft after round 4: minor revision.**

---

## Major points

**5.1 — A reader cannot confirm they obtained the same input data.** The paper correctly
refuses to redistribute the four libraries and points at their archives, but archives
change: a file can be revised in place under the same DOI. Without digests, a reader who
reproduces different numbers cannot tell whether the cause is their data or the code.

*Status: fixed.* `scripts/download_data.py` gained `--checksums-only` and
`--write-checksums`, and `supplementary/data_checksums.json` now records the sha256 and
byte count of every cached input file. Files produced by this repository's own
preparation step rather than downloaded directly are flagged
(`derived_by_this_repository`), because their digests will only match for a reader who
runs that step — stating this is more useful than presenting all nine digests as if they
were archive digests.

**5.2 — There was no way to run the thing.** No README, no pinned dependencies, and two
empty directories (`config/`, `experiments/`) suggesting an unfinished layout.

*Status: fixed.* `code/README.md` gives the environment setup, the data step with
licences and DOIs, the quick and full commands, a table of every stage with its outputs,
the document build, the test command, the repository layout, and an explicit determinism
section. `code/requirements.txt` pins the exact versions used, with a comment explaining
the one version-sensitive behaviour (the scikit-learn 1.10 `C` → `alpha` deprecation,
which the code handles for both parameterisations). The empty directories were removed.

**5.3 — A three-hour run that cannot be resumed is not reproducible in practice.** The
run was in fact interrupted by a container restart during this review process, losing
nothing but requiring a restart from the beginning.

*Status: fixed, and the fix is verified rather than asserted.*
`src/evaluation/experiment.py::rebuild_dataset` re-applies the selection rules to stored
matrices for any problem already completed, fitting nothing. It checks that the stored
candidate grid matches and that every group is present before trusting a record, and
falls back to refitting otherwise. The equivalence was tested directly: selections,
losses and the decomposition are identical, and bootstrap interval endpoints agree to
about 1e-10 loss units because per-sample losses are stored as float32. That magnitude is
measured and documented in the function's docstring and in the README rather than
described as "identical". `--no-resume` forces a refit.

**5.4 — Numbers in a manuscript drift from the code that produced them.** This is the
normal failure mode of computational papers.

*Status: structurally prevented.* The manuscript text contains no literal results: every
quantitative statement is substituted from `src/statistics/report_values.collect`, which
reads only the machine-generated result files. The builder additionally **refuses to
produce a document** when the abstract exceeds the journal's word limit, when a citation
key is absent from the verified bibliography, or when the results do not support the
ordering claim the title makes. The direction and significance wording in the results
sections is likewise computed from the data rather than written by hand.

---

## Minor points

- **M5.1.** Result table files are named `table1_datasets.csv` … `table7_...` but the
  display numbers in the manuscript differ, because a table was inserted during revision.
  *Open; to be resolved in packaging* — the file manifest will carry the mapping, or the
  files will be renamed so that the two agree.
- **M5.2.** `__pycache__` directories should not be shipped. *To be handled in packaging.*
- **M5.3.** The seed should be stated in the README as well as the code. *Fixed*:
  Section 7 of the README states the master seed and what it governs.
- **M5.4.** Benign non-determinism should be named rather than left for a reader to
  discover. *Fixed*: the README names both sources (float32 storage of per-sample losses;
  possible last-bit differences between BLAS builds).

---

## What this round changed in the research, not the wording

1. Input-data digests, with honest marking of which ones a reader can compare against the
   archive directly.
2. A verified resume path, which is what makes a multi-hour reproduction practical.
3. Build-time guards that make several classes of manuscript error impossible rather than
   merely unlikely.
