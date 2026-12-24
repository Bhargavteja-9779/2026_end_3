# Reproducing this study

Everything reported in the manuscript — every figure, table and number — is produced by
the pipeline in this directory from five public datasets. No results are hand-entered:
the manuscript text substitutes its numbers from the machine-generated files under
`results/`, and the build fails rather than printing a stale or missing value.

## 1. Environment

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

Python 3.13 was used; 3.10 or later should work. The study runs on CPU alone — no GPU is
required or used. `joblib` parallelism is the only concurrency, controlled by `--n-jobs`.

## 2. Data

The five libraries are public and openly licensed. **None of them is redistributed
here.** `scripts/download_data.py` fetches each from its original archive and prepares
the Austrian library into a compact array:

```
python scripts/download_data.py --root ../../data_cache
```

| Key | Dataset | Licence | DOI |
|---|---|---|---|
| `gas_drift` | UCI Gas Sensor Array Drift | CC BY 4.0 | 10.24432/C5MK6M |
| `austrian_soil` | Austrian NIR soil spectral library | CC BY 4.0 | 10.5281/zenodo.17941270 |
| `quebec_soil` | SLiQ, Québec VNIR soil library | CC BY-SA 4.0 | 10.5281/zenodo.24120738 |
| `sers_devices` | Multi-instrument SERS | CC BY 4.0 | 10.5281/zenodo.23372983 |
| `neospectra` | NeoSpectra handheld NIR soil library (Woodwell/KSSL) | CC BY 4.0 | 10.5281/zenodo.7600137 |

The NeoSpectra library needs one thing said about it here, because it is the only one whose
groups are not given by the data. Most of its 2,104 soils were scanned on several of the
nine handheld units, so the published records would place the same soil in a training group
and in a held-out group. `load_neospectra` assigns each sample to exactly one unit first,
deterministically and without a seed; `tests/test_group_disjointness.py` asserts that no
sample reaches two groups. Passing `assignment="alternate"` gives a second, equally
admissible assignment, which the robustness stage runs.

To confirm you obtained the same bytes:

```
python scripts/download_data.py --root ../../data_cache --checksums-only
```

and compare with `../supplementary/data_checksums.json`. Entries marked
`derived_by_this_repository` are produced by the preparation step rather than downloaded,
so they match only for a reader who runs that step.

## 3. Run

```
python run_all.py --mode quick                       # ~9 minutes on 4 cores, end-to-end smoke test
python run_all.py --mode full --n-jobs 4 --secondary  # the reported study
```

`--mode quick` uses reduced grids and sample caps; it exercises every stage and is the
right first command, but its numbers are **not** the reported ones. `--mode full` is what
the manuscript reports. On four CPU cores the full run takes roughly three hours for the
main stage plus about an hour for the remaining stages.

Stages can be run selectively with `--stages`, in this order:

| Stage | What it does | Output |
|---|---|---|
| `data` | loads each library, writes the inventory and the pre-training leakage audit | `dataset_inventory.json`, `problem_meta.json` |
| `main` | the ground-truth protocol: for every held-out group, the loss of **every** candidate | `raw_results.csv`, `decomposition.csv`, `experiment_logs/` |
| `sim` | the controlled simulation sweep | `simulation.csv` |
| `seeds` | seed sensitivity on two problems | `seed_replicates.csv` |
| `robust` | the robustness variants (block nesting, alternative groupings, grid size, spatial-block count, full spectral resolution) | `robustness.csv` |
| `cost` | timing of the matrix and of each rule | `computational_cost.json` |
| `posthoc` | analyses that re-use the stored matrices and refit nothing | `alpha_sweep.csv`, `group_count_sweep.csv`, `instability_rank.csv`, `headroom.csv`, `separation.csv`, `analytical_context.csv` |
| `stats` | all inference | `statistics.json` |
| `recheck` | recomputes the headline numbers from the stored matrices with independent code and fails if they disagree | console only |
| `figures` | every figure and table | `figures/`, `tables/` |

A long run **resumes**: if a problem's stored matrices are already complete, the rules are
re-applied to them instead of refitting. Selections, losses and the decomposition are
reproduced exactly; bootstrap interval endpoints agree to about 1e-10 loss units because
per-sample losses are stored as float32. Pass `--no-resume` to force refitting.

## 4. Build the manuscript

```
python scripts/build_manuscript.py    --results ../results --figures ../figures --tables ../tables --out ../manuscript
python scripts/build_supplementary.py --results ../results --figures ../figures --tables ../tables --out ../supplementary
python scripts/build_cover_letter.py  --results ../results --out ../manuscript
python scripts/write_manifest.py      --root ..
```

**Quick mode is a smoke test of the pipeline, not a reduced-fidelity replication.** It
cuts the candidate grid from 320 to 9 and subsamples the libraries, so the quantities the
paper reports are not reproduced: on quick-mode results the shift and selection terms come
out close together and the document builder refuses to run, because the title's ordering
claim is not supported by those numbers. That refusal is the guard working, not a defect.
Use `--mode full` to reproduce the paper.

The `recheck` stage behaves accordingly, and its two kinds of failure should not be
confused. A **disagreement** means the independent recomputation and the shipped numbers
differ, which is always a defect and always stops the run. A **claim that does not hold**
means the two agree but a substantive statement is not supported by that results
directory - typically that the shift term no longer exceeds the selection term after one
prediction problem is dropped. In a full run that stops the build, because a document
would otherwise assert it. In a quick run it is reported and allowed: at nine candidates
per grid the selection term is relatively larger by construction, so the claim is not
expected to hold and is not being tested. A quick run of this repository prints two such
lines, for the gas-sensor array and the Québec library, with the recomputation itself in
exact agreement (identity error 1.1e-16, per-group maximum difference 0.000e+00).

The manuscript builder refuses to produce a document if the abstract exceeds the
journal's word limit, if a citation key is absent from the verified bibliography, if the
results do not support the ordering claim the title makes, or if any selection rule beats
current practice at the threshold the paper's central negative claim asserts it does not.
It also prints the length breakdown — body prose, captions, reference list, table cells —
on every run.

`results/experiment_logs/` holds two kinds of record per run: `raw_*.json`, the
group-by-candidate loss matrices that the selection rules read, and `sampleloss_*.npz`,
the per-sample losses used for bootstrap intervals and for resuming an interrupted run.
The latter are about 100 MB and are not kept in version control; `run_all.py --stages
main` regenerates them.

Table files are named for their display number in the manuscript (`table1_datasets.csv` is
Table 1), and those that appear only in the supplementary material carry an `S`
(`tableS2_ablation.csv` is Table S2).

## 5. Tests

```
python -m pytest tests -q
```

110 tests covering the preprocessing identities (SNV, MSC, derivatives, and the
train-only MSC reference), the equality between per-sample and aggregate losses, the
balanced-loss invariance, the properties of the effective candidate count, the behaviour
of every selection rule at its limits, and the exactness of the oracle and of the
Tibshirani–Tibshirani correction.

## 6. Layout

```
run_all.py                  stage driver
src/data/                   dataset loaders, grouping, leakage audit
src/preprocessing/          SNV, MSC, Savitzky–Golay, detrend
src/models/                 the candidate pipeline space
src/selection/              every selection rule, including the baselines
src/evaluation/             the ground-truth protocol and the simulation
src/statistics/             inference, and the collector that feeds the manuscript
src/visualization/          figures and tables
scripts/                    data download, post-hoc analyses, document builders
tests/                      the test suite
```

## 7. Determinism

The master seed is 20260101 and is threaded through every resampling step: fold
assignment, subsampling, the bootstraps, and the simulation. Re-running a stage on the
same inputs reproduces its outputs. Two sources of benign variation are documented rather
than hidden: the float32 storage noted above, and the fact that some scikit-learn solvers
may differ in the last bits across BLAS builds.
