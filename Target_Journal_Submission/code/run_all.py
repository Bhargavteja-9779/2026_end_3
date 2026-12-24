#!/usr/bin/env python3
"""Reproduce the whole study.

    python run_all.py --mode quick     # reduced grid / subsample, ~minutes
    python run_all.py --mode full      # the experiment reported in the paper

Stages (select with --stages, default all):
    data        dataset inventory and leakage audit
    main        ground-truth protocol on the real benchmarks (E1,E2,E3,E4,E5)
    sim         controlled simulation study (E6)
    seeds       seed-replication subset (E7)
    robust      robustness variants (nesting, groupings, grid size, resolution)
    cost        timing of the loss matrix and of each selection rule
    posthoc     analyses that re-use the stored matrices and refit nothing
    stats       statistical analysis
    recheck     recompute the headline numbers from the stored matrices with
                independent code, and fail if they disagree with the analysis
    figures     figures and tables

Everything is written under ``--out`` (default ``../results``) and the figure
and table directories; no number in the manuscript is typed by hand.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

from src.data.datasets import (LOADERS, SOURCES, bin_spectra, load_dataset,
                               subsample_grouped)
from src.evaluation.experiment import (ABLATION_RULES, MAIN_RULES,
                                        rebuild_dataset, run_dataset)
from src.models.pipeline_space import build_candidates

HERE = os.path.dirname(os.path.abspath(__file__))

# Spectral binning factor per dataset (see src.data.datasets.bin_spectra).
BIN_FACTOR = {"austrian_soil": 5, "quebec_soil": 5, "sers_devices": 4,
              "gas_drift": 1, "neospectra": 2}
# Sample caps (compute budget); applied at block level, identical for all rules.
N_CAP = {"quick": {"austrian_soil": 600, "quebec_soil": 793,
                   "sers_devices": 600, "gas_drift": 600,
                   "neospectra": 600},
         "full": {"austrian_soil": 1600, "quebec_soil": 793,
                  "sers_devices": 1600, "gas_drift": 1600,
                  "neospectra": 2106}}
# One *prediction problem* per row: a spectral library plus a target.  The
# primary analysis uses one problem per library, so that no sample appears in
# more than one unit; the secondary analysis adds further soil properties
# measured on the same spectra, which raises the number of deployment groups
# at the cost of sharing spectra between problems.  Confidence intervals for
# the secondary analysis resample whole libraries, not units, so the shared
# spectra cannot be mistaken for independent replication.
#   key, loader, target, tier, library
PROBLEMS = [
    ("gas_drift",      "gas_drift",     None,         "primary",   "gas_drift"),
    ("sers_devices",   "sers_devices",  None,         "primary",   "sers_devices"),
    ("austrian_SOC",   "austrian_soil", "SOC",        "primary",   "austrian_soil"),
    ("quebec_SOM",     "quebec_soil",   "SOM",        "primary",   "quebec_soil"),
    ("neospectra_SOC", "neospectra",    "eoc_tot_c",  "primary",   "neospectra"),
    ("austrian_pH",    "austrian_soil", "pH_CaCl2",   "secondary", "austrian_soil"),
    ("austrian_P",     "austrian_soil", "Phosphorus", "secondary", "austrian_soil"),
    ("quebec_clay",    "quebec_soil",   "Clay",       "secondary", "quebec_soil"),
    ("quebec_pH",      "quebec_soil",   "pH_Water",   "secondary", "quebec_soil"),
    ("neospectra_pH",  "neospectra",    "ph_h2o",     "secondary", "neospectra"),
    ("neospectra_clay", "neospectra",   "clay_tot_psa", "secondary", "neospectra"),
]
PRIMARY_ONLY = [p for p in PROBLEMS if p[3] == "primary"]
DATASETS = [p[1] for p in PRIMARY_ONLY]          # kept for the data stage
MASTER_SEED = 20260101
SEED_REPLICATES = [20260101, 20260202, 20260303]


def env_report() -> dict:
    import sklearn
    import scipy
    try:
        rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE,
                             capture_output=True, text=True).stdout.strip()
    except Exception:
        rev = ""
    return {
        "python": sys.version.split()[0], "platform": platform.platform(),
        "numpy": np.__version__, "scipy": scipy.__version__,
        "sklearn": sklearn.__version__, "git_commit": rev,
        "cpu_count": os.cpu_count(), "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def get_dataset(key: str, root: str, mode: str, seed: int, target=None):
    ds = load_dataset(key, root, **({"target": target} if target else {}))
    ds = bin_spectra(ds, BIN_FACTOR.get(key, 1))
    ds = subsample_grouped(ds, N_CAP[mode][key], seed)
    return ds


def get_problem(problem, root: str, mode: str, seed: int):
    """Load one prediction problem and label it with its own key."""
    pkey, loader, target, tier, library = problem
    ds = get_dataset(loader, root, mode, seed, target=target)
    ds.key = pkey
    return ds


def stage_data(args, out):
    inv, meta = {}, {}
    for problem in PROBLEMS:
        pkey, loader, target, tier, library = problem
        meta[pkey] = {"loader": loader, "target": target, "tier": tier,
                      "library": library}
    with open(os.path.join(out, "problem_meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    for key in DATASETS:
        ds = get_dataset(key, args.data_root, args.mode, MASTER_SEED)
        s = ds.summary()
        s["source"] = SOURCES[key]
        s["notes"] = ds.notes
        s["fingerprint"] = ds.fingerprint()
        # leakage audit
        from src.statistics.audit import leakage_audit
        s["leakage_audit"] = leakage_audit(ds)
        inv[key] = s
        print(f"[data] {key}: n={s['n_samples']} p={s['n_features']} "
              f"G={s['n_groups']} blocks={s['n_blocks']}")
    with open(os.path.join(out, "dataset_inventory.json"), "w") as fh:
        json.dump(inv, fh, indent=2, default=str)
    return inv


def stage_main(args, out):
    import pandas as pd
    logdir = os.path.join(out, "experiment_logs")
    os.makedirs(logdir, exist_ok=True)
    all_rows, all_dec = [], []
    problems = PROBLEMS if args.secondary else PRIMARY_ONLY
    for problem in problems:
        pkey, loader, target, tier, library = problem
        ds = get_problem(problem, args.data_root, args.mode, MASTER_SEED)
        cands = build_candidates(ds.task, "full" if args.mode == "full" else "quick")
        print(f"[main] {pkey} ({tier}): {len(cands)} candidates, "
              f"{ds.n_groups} groups, n={ds.X.shape[0]}, p={ds.X.shape[1]}",
              flush=True)
        t0 = time.time()
        pack = None
        if not args.no_resume:
            pack = rebuild_dataset(ds, cands, MASTER_SEED, logdir,
                                   rules=MAIN_RULES + ABLATION_RULES)
        if pack is None:
            pack = run_dataset(ds, cands, MASTER_SEED, logdir,
                               rules=MAIN_RULES + ABLATION_RULES,
                               n_jobs=args.n_jobs)
            print(f"[main] {pkey} done in {time.time()-t0:.0f}s", flush=True)
        for r in pack["rows"]:
            r["tier"], r["library"] = tier, library
        for d in pack["decomp"]:
            d["tier"], d["library"] = tier, library
        all_rows.extend(pack["rows"])
        all_dec.extend(pack["decomp"])
    pd.DataFrame(all_rows).to_csv(os.path.join(out, "raw_results.csv"), index=False)
    pd.DataFrame(all_dec).to_csv(os.path.join(out, "decomposition.csv"), index=False)
    print(f"[main] wrote {len(all_rows)} rule-rows, {len(all_dec)} decomposition rows")


def stage_sim(args, out):
    from src.evaluation.simulation import run_simulation
    import pandas as pd
    n_rep = 200 if args.mode == "full" else 20
    df = run_simulation(n_rep=n_rep, seed=MASTER_SEED, n_jobs=args.n_jobs)
    df.to_csv(os.path.join(out, "simulation.csv"), index=False)
    print(f"[sim] {len(df)} rows")


def stage_seeds(args, out):
    import pandas as pd
    logdir = os.path.join(out, "experiment_logs")
    rows = []
    # austrian_SOC is included because it is the one primary problem whose
    # sample cap actually binds: the Quebec and NeoSpectra libraries are used
    # whole, so nothing the seed controls reaches the rules there and their
    # replicate spread is exactly zero by construction. A seed sweep that only
    # covered those would report a stability the design does not establish.
    picks = ([pr for pr in PROBLEMS
              if pr[0] in ("quebec_SOM", "sers_devices", "austrian_SOC")]
             if args.mode == "full"
             else [pr for pr in PROBLEMS if pr[0] == "quebec_SOM"])
    for problem in picks:
        key = problem[0]
        for sd in SEED_REPLICATES:
            ds = get_problem(problem, args.data_root, args.mode, sd)
            cands = build_candidates(ds.task, "full" if args.mode == "full" else "quick")
            pack = None
            if not args.no_resume:
                pack = rebuild_dataset(ds, cands, sd, logdir,
                                       rules=MAIN_RULES, tag="seedrep")
                if pack is not None:
                    print(f"[seeds] {key} seed={sd} rebuilt from stored "
                          "matrices", flush=True)
            if pack is None:
                pack = run_dataset(ds, cands, sd, logdir, rules=MAIN_RULES,
                                   n_jobs=args.n_jobs, tag="seedrep")
                print(f"[seeds] {key} seed={sd} done", flush=True)
            for r in pack["rows"]:
                r["seed"] = sd
            rows.extend(pack["rows"])
            pd.DataFrame(rows).to_csv(
                os.path.join(out, "seed_replicates.csv"), index=False)


def stage_robust(args, out):
    """E9: robustness of the conclusions to design choices that could be
    challenged - imperfect block nesting, an alternative group definition, a
    different regression target, and a coarser/finer candidate grid."""
    import pandas as pd
    from src.data.datasets import enforce_block_nesting
    logdir = os.path.join(out, "experiment_logs")
    rows, dec = [], []

    def go(ds, tag, grid="full"):
        cands = build_candidates(ds.task, grid if args.mode == "full" else "quick")
        print(f"[robust] {tag}: n={ds.X.shape[0]} G={ds.n_groups} K={len(cands)}",
              flush=True)
        pack = None
        if not args.no_resume:
            pack = rebuild_dataset(ds, cands, MASTER_SEED, logdir,
                                   rules=MAIN_RULES, tag=tag)
            if pack is not None:
                print(f"[robust] {tag} rebuilt from stored matrices",
                      flush=True)
        if pack is None:
            pack = run_dataset(ds, cands, MASTER_SEED, logdir, rules=MAIN_RULES,
                               n_jobs=args.n_jobs, tag=tag)
        for r in pack["rows"]:
            r["variant"] = tag
        for dd in pack["decomp"]:
            dd["variant"] = tag
        rows.extend(pack["rows"]); dec.extend(pack["decomp"])
        # Written after every variant, so that a restart loses at most the one
        # in progress rather than the whole stage.
        pd.DataFrame(rows).to_csv(os.path.join(out, "robustness.csv"),
                                  index=False)
        pd.DataFrame(dec).to_csv(
            os.path.join(out, "robustness_decomposition.csv"), index=False)

    from src.data.datasets import load_dataset as _ld

    # (a) Austrian library with every sampling site forced into one campaign year
    ds = bin_spectra(_ld("austrian_soil", args.data_root), BIN_FACTOR["austrian_soil"])
    ds = enforce_block_nesting(ds)
    ds = subsample_grouped(ds, N_CAP[args.mode]["austrian_soil"], MASTER_SEED)
    go(ds, "austrian_nested_blocks")

    # (b) Austrian library grouped by environmental zone instead of year
    ds = bin_spectra(_ld("austrian_soil", args.data_root, group_by="zone"),
                     BIN_FACTOR["austrian_soil"])
    ds = subsample_grouped(ds, N_CAP[args.mode]["austrian_soil"], MASTER_SEED)
    go(ds, "austrian_zone_groups")

    # (c) a different soil property (pH is not log-transformed)
    ds = bin_spectra(_ld("austrian_soil", args.data_root, target="pH_CaCl2"),
                     BIN_FACTOR["austrian_soil"])
    ds = subsample_grouped(ds, N_CAP[args.mode]["austrian_soil"], MASTER_SEED)
    go(ds, "austrian_pH_target")

    # (d) a deliberately small candidate grid, to test the K dependence on real data
    for key in ["quebec_soil", "sers_devices"]:
        ds = get_dataset(key, args.data_root, args.mode, MASTER_SEED)
        go(ds, f"{key}_small_grid", grid="quick")

    # (e) a different number of spatial blocks for the Quebec library, because
    #     the number of blocks is a modelling choice rather than a property of
    #     the data and a reviewer is entitled to ask whether it drives anything
    for nb in (4, 12):
        ds = bin_spectra(_ld("quebec_soil", args.data_root, n_blocks=nb),
                         BIN_FACTOR["quebec_soil"])
        ds = subsample_grouped(ds, N_CAP[args.mode]["quebec_soil"], MASTER_SEED)
        go(ds, f"quebec_{nb}_blocks", grid="quick")

    # (f) the NeoSpectra library under a second, equally admissible assignment
    #     of samples to instrument units. The assignment is a decision rather
    #     than a property of the data (most soils were scanned on several
    #     units), so a reviewer is entitled to ask whether the conclusion
    #     depends on which admissible assignment was taken. This one reassigns
    #     about half the samples and keeps the same nine units.
    ds = bin_spectra(_ld("neospectra", args.data_root, assignment="alternate"),
                     BIN_FACTOR["neospectra"])
    ds = subsample_grouped(ds, N_CAP[args.mode]["neospectra"], MASTER_SEED)
    go(ds, "neospectra_alt_assignment", grid="quick")

    # (g) a candidate grid that includes a neural model family, to test whether
    #     the conclusions are confined to classical chemometric model classes.
    #     A reviewer is entitled to ask; the honest answer is a measurement.
    for key in ["quebec_soil", "sers_devices"]:
        ds = get_dataset(key, args.data_root, args.mode, MASTER_SEED)
        go(ds, f"{key}_neural_grid", grid="quick_nn")

    # (h) full spectral resolution, to test whether the declared compute budget
    #     (adjacent-channel averaging) is what produces the null results.  The
    #     Quebec library is used because it is small enough to run unbinned, and
    #     the reduced grid keeps the cost of 2151 variables affordable.
    ds = _ld("quebec_soil", args.data_root)
    ds = subsample_grouped(ds, N_CAP[args.mode]["quebec_soil"], MASTER_SEED)
    go(ds, "quebec_no_binning", grid="quick")

    pd.DataFrame(rows).to_csv(os.path.join(out, "robustness.csv"), index=False)
    pd.DataFrame(dec).to_csv(os.path.join(out, "robustness_decomposition.csv"),
                             index=False)
    print(f"[robust] wrote {len(rows)} rows")


def stage_recheck(args, out):
    """Recompute the headline numbers from the stored matrices, independently.

    The manuscript's numbers come from statistics.json; this re-derives them
    from the group-by-candidate matrices with code that shares nothing with
    the analysis package, and fails if the two disagree. It is a stage rather
    than a loose script so that a partial re-run cannot leave a stale
    statistics file behind a freshly built document.
    """
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    script = os.path.join(here, "scripts", "recompute_independently.py")
    r = subprocess.run([sys.executable, "-I", "-W", "ignore", script,
                        "--results", out], check=False)
    if r.returncode == 1:
        raise SystemExit("[recheck] the independent recomputation disagrees "
                         "with the shipped analysis; do not build documents "
                         "from this results directory")
    if r.returncode == 2:
        # The recomputation agrees with the shipped numbers, but a substantive
        # claim does not hold in this results directory. In a full run that is
        # a finding and must stop the build; in a quick run it is expected,
        # because the reduced grids and sample caps leave the selection term
        # relatively larger. Quick mode exercises the pipeline and does not
        # reproduce the findings, which is stated in the module docstring and
        # in the README.
        if args.mode == "quick":
            print("[recheck] recomputation agrees with the shipped numbers; "
                  "the substantive claims are not expected to hold at "
                  "quick-mode grid sizes and are not checked here")
        else:
            raise SystemExit("[recheck] the recomputation agrees with the "
                             "shipped numbers, but a substantive claim does "
                             "not hold on these results; do not build "
                             "documents asserting it")
    if r.returncode not in (0, 1, 2):
        raise SystemExit(f"[recheck] unexpected exit status {r.returncode}")


def stage_cost(args, out):
    """E8: what each selection rule costs once the loss matrix exists, and what
    the matrix itself costs, so the overhead of the proposal can be judged."""
    import json as _json
    import time as _time

    import numpy as _np
    from src.selection.rules import RULES

    logdir = os.path.join(out, "experiment_logs")
    rec = {"per_rule_seconds": {}, "matrix_seconds": {}, "notes": {}}
    for key in [pr[0] for pr in PROBLEMS]:
        p = os.path.join(logdir, f"raw_{key}_seed{MASTER_SEED}.json")
        if not os.path.exists(p):
            continue
        with open(p) as fh:
            blob = _json.load(fh)
        fits = [o["fit_seconds"] for o in blob["outer"]]
        rec["matrix_seconds"][key] = {
            "mean_per_held_out_group": float(_np.mean(fits)),
            "total": float(_np.sum(fits)),
            "n_groups": len(fits),
            "n_candidates": len(blob["candidate_labels"]),
        }
        S = _np.array(blob["outer"][0]["S_logo"], dtype=float)
        nested = _np.array([S[g, int(_np.argmin(_np.delete(S, g, 0).mean(0)))]
                            for g in range(S.shape[0])])
        sl = None
        for name in MAIN_RULES + ABLATION_RULES:
            reps = 20 if name != "bbc_sample" else 3
            t0 = _time.time()
            for _ in range(reps):
                RULES[name](S, complexity=_np.arange(S.shape[1], dtype=float),
                            sample_losses=sl, seed=0, task=blob["dataset_summary"]["task"],
                            nested_outer=nested, oracle_losses=None)
            rec["per_rule_seconds"].setdefault(name, {})[key] = (
                (_time.time() - t0) / reps)
    rec["notes"]["interpretation"] = (
        "matrix_seconds is the cost of building the group-by-candidate loss "
        "matrix (shared by every rule). per_rule_seconds is the additional cost "
        "of a rule once that matrix exists. A nested leave-one-group-out CV "
        "implemented by refitting would instead multiply matrix_seconds by the "
        "number of inner groups.")
    with open(os.path.join(out, "computational_cost.json"), "w") as fh:
        _json.dump(rec, fh, indent=2)
    print("[cost] wrote computational_cost.json")


def stage_posthoc(args, out):
    """Analyses that re-use the stored loss matrices and refit nothing."""
    sys.path.insert(0, os.path.join(HERE, "scripts"))
    import posthoc_analyses as ph

    for name, fn, csv in (
            ("alpha", ph.alpha_sweep, "alpha_sweep.csv"),
            ("groups", ph.group_count_sweep, "group_count_sweep.csv"),
            ("groupsum", ph.group_count_summary,
             "group_count_summary.csv"),
            ("instability", ph.instability_table, "instability_rank.csv"),
            ("headroom", ph.headroom, "headroom.csv"),
            ("separation", ph.separation, "separation.csv"),
            ("context", ph.analytical_context, "analytical_context.csv"),
            ("power", ph.power_analysis, "power_analysis.csv"),
            ("diagnostic", ph.diagnostic, "diagnostic.csv")):
        path = os.path.join(out, csv)
        if not args.no_resume and os.path.exists(path):
            print(f"[posthoc] {csv}: already present, kept", flush=True)
            continue
        t0 = time.time()
        df = fn(out)
        df.to_csv(path, index=False)
        print(f"[posthoc] {csv}: {len(df)} rows in {time.time() - t0:.0f}s",
              flush=True)


def stage_stats(args, out):
    from src.statistics.analysis import run_all_statistics
    run_all_statistics(out)


def stage_figures(args, out):
    from src.visualization.make_figures import make_all
    # Tables and figures belong beside the results they were computed from.
    # These used to default to the project's own directories whatever --out
    # said, so a run redirected to a scratch directory wrote its tables and
    # figures over the shipped ones - which is how a quick-mode table reached
    # a built manuscript. They now follow --out, and the project layout is
    # unchanged because the default --out is the project's results directory.
    figdir = args.figures or os.path.join(out, "..", "figures")
    tabdir = args.tables or os.path.join(out, "..", "tables")
    os.makedirs(figdir, exist_ok=True)
    os.makedirs(tabdir, exist_ok=True)
    make_all(out, figdir, tabdir)


STAGES = {"data": stage_data, "main": stage_main, "sim": stage_sim,
          "seeds": stage_seeds, "robust": stage_robust, "cost": stage_cost,
          "posthoc": stage_posthoc, "stats": stage_stats,
          "recheck": stage_recheck, "figures": stage_figures}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["quick", "full"], default="quick")
    ap.add_argument("--stages", nargs="*", default=list(STAGES))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "results"))
    ap.add_argument("--data-root", default=os.path.join(HERE, "..", "..", "data_cache"))
    ap.add_argument("--n-jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--secondary", action="store_true",
                    help="also run the secondary prediction problems (extra "
                         "soil properties measured on the same spectra)")
    ap.add_argument("--figures", default=None,
                    help="where the figures stage writes (default: the "
                         "package's figures/ directory). Set it, with --tables, "
                         "to reproduce into a scratch location without "
                         "overwriting the submitted exhibits.")
    ap.add_argument("--tables", default=None,
                    help="where the figures stage writes tables (default: the "
                         "package's tables/ directory)")
    ap.add_argument("--no-resume", action="store_true",
                    help="refit every problem even if a complete stored result "
                         "already exists for it (by default a run resumes from "
                         "the stored loss matrices, which is exact)")
    a = ap.parse_args()

    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    np.random.seed(MASTER_SEED)
    with open(os.path.join(out, "environment.json"), "w") as fh:
        json.dump({"mode": a.mode, "n_jobs": a.n_jobs, **env_report()}, fh, indent=2)

    for st in a.stages:
        if st not in STAGES:
            raise SystemExit(f"unknown stage {st}; have {sorted(STAGES)}")
        print(f"\n===== stage: {st} ({a.mode}) =====")
        t0 = time.time()
        STAGES[st](a, out)
        print(f"===== {st} finished in {time.time()-t0:.0f}s =====")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
