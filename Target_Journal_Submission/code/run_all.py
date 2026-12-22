#!/usr/bin/env python3
"""Reproduce the whole study.

    python run_all.py --mode quick     # reduced grid / subsample, ~minutes
    python run_all.py --mode full      # the experiment reported in the paper

Stages (select with --stages, default all):
    data        dataset inventory and leakage audit
    main        ground-truth protocol on the real benchmarks (E1,E2,E3,E4,E5)
    sim         controlled simulation study (E6)
    seeds       seed-replication subset (E7)
    stats       statistical analysis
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
from src.evaluation.experiment import (ABLATION_RULES, MAIN_RULES, run_dataset)
from src.models.pipeline_space import build_candidates

HERE = os.path.dirname(os.path.abspath(__file__))

# Spectral binning factor per dataset (see src.data.datasets.bin_spectra).
BIN_FACTOR = {"austrian_soil": 5, "quebec_soil": 5, "sers_devices": 4,
              "gas_drift": 1}
# Sample caps (compute budget); applied at block level, identical for all rules.
N_CAP = {"quick": {"austrian_soil": 600, "quebec_soil": 793,
                   "sers_devices": 600, "gas_drift": 600},
         "full": {"austrian_soil": 1600, "quebec_soil": 793,
                  "sers_devices": 1600, "gas_drift": 1600}}
DATASETS = ["gas_drift", "austrian_soil", "quebec_soil", "sers_devices"]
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


def get_dataset(key: str, root: str, mode: str, seed: int):
    ds = load_dataset(key, root)
    ds = bin_spectra(ds, BIN_FACTOR.get(key, 1))
    ds = subsample_grouped(ds, N_CAP[mode][key], seed)
    return ds


def stage_data(args, out):
    inv = {}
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
    for key in DATASETS:
        ds = get_dataset(key, args.data_root, args.mode, MASTER_SEED)
        cands = build_candidates(ds.task, "full" if args.mode == "full" else "quick")
        print(f"[main] {key}: {len(cands)} candidates, {ds.n_groups} groups, "
              f"n={ds.X.shape[0]}, p={ds.X.shape[1]}")
        t0 = time.time()
        pack = run_dataset(ds, cands, MASTER_SEED, logdir,
                           rules=MAIN_RULES + ABLATION_RULES,
                           n_jobs=args.n_jobs)
        print(f"[main] {key} done in {time.time()-t0:.0f}s")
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
    keys = ["quebec_soil", "sers_devices"] if args.mode == "full" else ["quebec_soil"]
    for key in keys:
        for sd in SEED_REPLICATES:
            ds = get_dataset(key, args.data_root, args.mode, sd)
            cands = build_candidates(ds.task, "full" if args.mode == "full" else "quick")
            pack = run_dataset(ds, cands, sd, logdir, rules=MAIN_RULES,
                               n_jobs=args.n_jobs, tag="seedrep")
            for r in pack["rows"]:
                r["seed"] = sd
            rows.extend(pack["rows"])
            print(f"[seeds] {key} seed={sd} done")
    pd.DataFrame(rows).to_csv(os.path.join(out, "seed_replicates.csv"), index=False)


def stage_stats(args, out):
    from src.statistics.analysis import run_all_statistics
    run_all_statistics(out)


def stage_figures(args, out):
    from src.visualization.make_figures import make_all
    make_all(out, os.path.join(HERE, "..", "figures"),
             os.path.join(HERE, "..", "tables"))


STAGES = {"data": stage_data, "main": stage_main, "sim": stage_sim,
          "seeds": stage_seeds, "stats": stage_stats, "figures": stage_figures}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["quick", "full"], default="quick")
    ap.add_argument("--stages", nargs="*", default=list(STAGES))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "results"))
    ap.add_argument("--data-root", default=os.path.join(HERE, "..", "..", "data_cache"))
    ap.add_argument("--n-jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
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
