#!/usr/bin/env python3
"""Recompute the paper's headline numbers from the stored matrices, alone.

Every number in the manuscript is substituted from `results/statistics.json`,
which is produced by `src/statistics/analysis.py` from `decomposition.csv`,
which is produced in turn by `src/evaluation/experiment.py`. A reader has to
trust that chain. This script breaks the chain deliberately: it reads only the
raw per-run JSON logs — the group-by-candidate loss matrices as they were
written during the experiment — and recomputes the three decomposition terms,
the totals, the identity error and the paired rule comparison from their
definitions, in code that shares nothing with the analysis package except
numpy and scipy.

It then compares what it gets with what the shipped statistics file says, and
exits 1 on any disagreement beyond floating-point tolerance between this code
and the shipped numbers, and 2 when the two agree but a substantive claim does
not hold on the results in that directory - two different things, which earlier
versions of this script reported with one word. A silent
change in the analysis code, or a stale statistics file left behind by a
partial re-run, both fail here.

What it deliberately does NOT do: re-fit any model. The matrices are taken as
given. This checks the analysis, not the experiment; the experiment is checked
by re-running it.

    python scripts/recompute_independently.py --results ../results
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import numpy as np
from scipy import stats


def load_runs(results_dir: str, seed: int = 20260101):
    """The main run's stored records, one entry per held-out group."""
    meta_path = os.path.join(results_dir, "problem_meta.json")
    with open(meta_path) as fh:
        meta = json.load(fh)
    logs = os.path.join(results_dir, "experiment_logs")
    out = []
    for path in sorted(glob.glob(os.path.join(logs, "raw_*.json"))):
        stem = os.path.basename(path)[len("raw_"):-len(".json")]
        if not stem.endswith(f"_seed{seed}"):
            continue
        tag = stem[: -len(f"_seed{seed}")]
        if tag not in meta:                      # a variant, not the main run
            continue
        with open(path) as fh:
            blob = json.load(fh)
        for rec in blob["outer"]:
            out.append((tag, meta[tag], rec))
    return out, meta


def decompose(rec: dict):
    """The three terms for one held-out group, from the stored matrices.

    The record holds four arrays, written during the experiment and read here
    without any help from the analysis package:

    ``cv_rand``  (F, K)  the block-aware random cross-validation, fold by
                         candidate - what current practice reports;
    ``loss_in``  (K,)    each candidate's loss on a block-disjoint holdout
                         drawn from the same measurement groups;
    ``loss_out`` (K,)    each candidate's loss on the held-out group;
    ``S_logo``   (G, K)  the leave-one-group-out matrix, used for the
                         group-aware comparison.

    Everything below follows from the definitions in Section 2 and nothing
    else.
    """
    cv = np.asarray(rec["cv_rand"], dtype=float)
    lin = np.asarray(rec["loss_in"], dtype=float)
    lout = np.asarray(rec["loss_out"], dtype=float)
    cv_mean = cv.mean(axis=0)
    k_hat = int(np.argmin(cv_mean))

    total = lout[k_hat] - cv_mean[k_hat]
    select = lin[k_hat] - cv_mean[k_hat]
    shift = float(np.mean(lout - lin))
    inter = (lout[k_hat] - lin[k_hat]) - shift
    return dict(k_hat=k_hat, total=float(total), select=float(select),
                shift=shift, inter=float(inter),
                scale=float(np.median(lout)), cv_min=float(cv_mean[k_hat]),
                loss_out_at_khat=float(lout[k_hat]))


def main() -> int:
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--results",
                    default=os.path.join(here, "..", "..", "results"))
    ap.add_argument("--tol", type=float, default=5e-4,
                    help="tolerance on a mean, in loss units")
    a = ap.parse_args()

    runs, meta = load_runs(a.results)
    if not runs:
        print("[recompute] no main-run logs found")
        return 1

    with open(os.path.join(a.results, "statistics.json")) as fh:
        st = json.load(fh)
    D = st["decomposition"]

    # ---- the decomposition, from the stored per-group records -------------
    # Definitions, written out here rather than imported:
    #   total  = loss_out(k_hat)            - CV(k_hat)
    #   select = loss_in(k_hat)             - CV(k_hat)
    #   shift  = mean_k[loss_out(k) - loss_in(k)]
    #   inter  = [loss_out(k_hat) - loss_in(k_hat)] - shift
    primary = [(t, m, r) for t, m, r in runs if m.get("tier") == "primary"]
    rows = []
    for tag, _m, r in primary:
        d = decompose(r)
        rows.append((tag, r["held_out_group"], d["total"], d["select"],
                     d["shift"], d["inter"], d["scale"]))

    arr = {k: np.array([row[i] for row in rows], float)
           for i, k in ((2, "total"), (3, "select"), (4, "shift"),
                        (5, "inter"), (6, "scale"))}

    print(f"[recompute] {len(rows)} primary held-out groups from "
          f"{len({r[0] for r in rows})} prediction problems")

    fail = 0
    claim_fail = 0

    # 1. the identity must telescope, group by group
    resid = arr["total"] - (arr["select"] + arr["shift"] + arr["inter"])
    worst = float(np.max(np.abs(resid)))
    print(f"[recompute] identity max |error| = {worst:.3e}")
    if worst > 1e-9:
        print("  [FAIL] the three terms do not sum to the total")
        fail += 1
    shipped_id = float(D["identity_max_abs_error_randcv"])
    if abs(worst - shipped_id) > 1e-9:
        print(f"  [FAIL] shipped identity error {shipped_id:.3e} differs")
        fail += 1

    # 2. the means and the Wilcoxon p-values
    pairs = [("total", "total_optimism_randcv"),
             ("select", "select_bias_randcv"),
             ("shift", "mean_shift_all_candidates"),
             ("inter", "interaction_randcv")]
    for mine, theirs in pairs:
        v = arr[mine][np.isfinite(arr[mine])]
        got = float(v.mean())
        p = float(stats.wilcoxon(v, alternative="two-sided").pvalue)
        ref = D[theirs]
        dm = abs(got - float(ref["mean"]))
        dp = abs(p - float(ref["p_ne_0"]))
        ok = dm <= a.tol and dp <= 5e-3
        print(f"[recompute] {theirs:28s} mine {got:+.4f} p={p:.4g}  "
              f"shipped {float(ref['mean']):+.4f} p={float(ref['p_ne_0']):.4g}"
              f"  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            fail += 1
        if int(ref["n"]) != int(v.size):
            print(f"  [FAIL] n differs: mine {v.size}, shipped {ref['n']}")
            fail += 1

    # 3. the ordering the title asserts, recomputed from scratch
    if float(arr["shift"].mean()) <= float(arr["select"].mean()):
        print("  [CLAIM] the shift term does not exceed the selection term")
        claim_fail += 1
    else:
        print("[recompute] shift exceeds selection on the raw axis: yes")

    # 4. the same on the scale-free axis, and problem by problem
    ok_scale = np.abs(arr["scale"]) > 1e-9
    rel_shift = 100.0 * arr["shift"][ok_scale] / arr["scale"][ok_scale]
    rel_select = 100.0 * arr["select"][ok_scale] / arr["scale"][ok_scale]
    print(f"[recompute] relative: shift {rel_shift.mean():.1f} % vs selection "
          f"{rel_select.mean():.1f} % (n = {int(ok_scale.sum())})")
    if rel_shift.mean() <= rel_select.mean():
        print("  [CLAIM] the ordering does not hold on the scale-free axis")
        claim_fail += 1

    tags = np.array([r[0] for r in rows])
    for drop in sorted(set(tags)):
        keep = (tags != drop) & ok_scale
        if keep.sum() < 3:
            continue
        s = float(np.mean(100.0 * arr["shift"][keep] / arr["scale"][keep]))
        e = float(np.mean(100.0 * arr["select"][keep] / arr["scale"][keep]))
        mark = "ok" if s > e else "does not hold"
        print(f"[recompute]   without {drop:16s} shift {s:5.1f} % vs "
              f"selection {e:5.1f} %  {mark}")
        if s <= e:
            claim_fail += 1

    # 5. the argmin itself, checked against the shipped per-group table
    import csv as _csv
    dec_path = os.path.join(a.results, "decomposition.csv")
    if os.path.exists(dec_path):
        with open(dec_path, newline="") as fh:
            shipped = {(r["dataset"], r["held_out_group"]): r
                       for r in _csv.DictReader(fh)}
        worst_d, n_cmp = 0.0, 0
        for tag, _m, r in primary:
            d = decompose(r)
            key = (tag, str(r["held_out_group"]))
            if key not in shipped:
                print(f"  [FAIL] {key} is missing from decomposition.csv")
                fail += 1
                continue
            for mine, col in (("total", "total_optimism_randcv"),
                              ("shift", "mean_shift_all_candidates")):
                try:
                    ref = float(shipped[key][col])
                except (KeyError, ValueError):
                    continue
                worst_d = max(worst_d, abs(d[mine] - ref))
                n_cmp += 1
        print(f"[recompute] per-group agreement with decomposition.csv over "
              f"{n_cmp} comparisons: max |difference| {worst_d:.3e}")
        if worst_d > 1e-9:
            print("  [FAIL] a per-group term disagrees with the shipped table")
            fail += 1

    # 6. the paired rule comparison, from the shipped per-rule losses
    #    (one step downstream of the matrices, but independent of
    #    statistics.json, which is what this script is checking)
    raw_path = os.path.join(a.results, "raw_results.csv")
    if os.path.exists(raw_path):
        with open(raw_path, newline="") as fh:
            recs = [r for r in _csv.DictReader(fh)
                    if r.get("tier", "primary") == "primary"]
        loss = {}
        for r in recs:
            try:
                loss.setdefault(r["rule"], {})[
                    (r["dataset"], r["held_out_group"])] = float(
                        r["true_new_group_loss"])
            except (KeyError, ValueError):
                continue
        base = loss.get("cv_argmin", {})
        keys = sorted(base)
        best, best_gain = None, -np.inf
        for rule, d in loss.items():
            if rule in ("cv_argmin", "oracle") or not set(keys) <= set(d):
                continue
            gain = float(np.mean([base[k] - d[k] for k in keys]))
            if gain > best_gain:
                best, best_gain = rule, gain
        if best is not None:
            diffs = np.array([base[k] - loss[best][k] for k in keys])
            nz = diffs[diffs != 0]
            p = (float(stats.wilcoxon(diffs, alternative="two-sided").pvalue)
                 if nz.size else 1.0)
            print(f"[recompute] best rule {best}: mean advantage "
                  f"{best_gain:+.4f} loss units over {len(keys)} groups, "
                  f"uncorrected p = {p:.3f} (changes the selection on "
                  f"{nz.size})")
            n_fam = max(len([r for r in loss if r not in
                             ("cv_argmin", "oracle")]), 1)
            if best_gain > 0 and p < 0.05 / n_fam:
                print("  [FAIL] a rule beats current practice after a "
                      "Bonferroni-corrected test; the paper's negative claim "
                      "does not hold")
                claim_fail += 1

    print()
    if fail:
        print(f"[recompute] {fail} disagreement(s) with the shipped analysis: "
              "this code and the shipped numbers do not match")
        return 1
    print("[recompute] the shipped analysis is reproduced from the stored "
          "matrices by independent code")
    if claim_fail:
        print(f"[recompute] {claim_fail} substantive claim(s) do not hold in "
              "this results directory. That is not a disagreement between "
              "this code and the shipped numbers, which agree; it is a "
              "statement about these results. In a quick-mode run it is the "
              "expected outcome, because the reduced grids and sample caps "
              "leave the selection term relatively larger - quick mode "
              "exercises the pipeline, it does not reproduce the findings.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
