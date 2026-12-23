"""Experiment driver: apply every selection rule to the ground-truth protocol.

For each (dataset, held-out deployment group) the driver

1. runs :func:`src.evaluation.protocol.run_outer_group` to obtain the loss
   matrices and the true loss of every candidate on the held-out group,
2. applies every selection rule to the information available *before* the
   held-out group is seen, and
3. records, for each rule, the selected candidate, the rule's estimate, the
   true loss of the selected candidate on the held-out group, and the
   resulting optimism.

It also records the quantities needed for the optimism decomposition
(random-CV selection, in-distribution holdout loss, per-candidate shift).
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

import numpy as np

from ..data.datasets import GroupedDataset
from ..models.pipeline_space import Candidate
from ..selection.rules import RULES, SelectionResult, effective_n_candidates
from .protocol import OuterResult, run_outer_group

# Rules evaluated in the main comparison.  ``oracle`` is an upper bound, not a
# usable rule; ``geb_*`` ablations are reported in the ablation study.
#
# Two families are compared.  BIAS_RULES correct the *reported number* and
# leave the argmin's choice in place (this is what the existing literature
# offers).  ROBUST_RULES change *which* pipeline is deployed by penalising
# group-to-group instability, which is what the mechanism under study would
# require.  Keeping them separate is what lets the paper say which family, if
# either, actually helps.
BIAS_RULES = ["cv_argmin", "tt_correct", "bbc_sample", "bbc_group",
              "nested_logo"]
ROBUST_RULES = ["one_se", "sd_penalty_0.25", "sd_penalty_0.5", "sd_penalty_1",
                "worst_group", "median_group", "rank_mean", "geb_select"]
MAIN_RULES = BIAS_RULES + ROBUST_RULES
ABLATION_RULES = ["geb_noshrink", "geb_homoscedastic", "geb_naive_keff"]


def candidate_complexity(candidates: List[Candidate]) -> np.ndarray:
    """Heuristic parsimony ordering used by the one-standard-error rule."""
    fam_rank = {"pls": 0, "plsda": 0, "pcr": 1, "ridge": 1, "logreg": 1,
                "knn": 2, "svm": 3, "rf": 4}
    out = np.zeros(len(candidates))
    for c in candidates:
        base = fam_rank.get(c.model_family, 2) * 100.0
        if "n_components" in c.model_params:
            base += float(c.model_params["n_components"])
        if "alpha" in c.model_params:
            base += 1.0 / (1.0 + float(c.model_params["alpha"]))
        if "C" in c.model_params:
            base += np.log10(float(c.model_params["C"]) + 1.0)
        out[c.cid] = base
    return out


def _nested_outer_from_S(S: np.ndarray) -> np.ndarray:
    """Leave-one-group-out nested estimate derived from the LOGO matrix.

    For inner group ``g`` the candidate is selected on the remaining inner
    groups and scored on ``g`` - exactly the nested CV construction, obtained
    without refitting because ``S[g, k]`` already holds the loss of candidate
    ``k`` trained without group ``g``.
    """
    G = S.shape[0]
    out = np.full(G, np.nan)
    for g in range(G):
        rest = np.delete(S, g, axis=0)
        with np.errstate(invalid="ignore"):
            m = np.nanmean(rest, axis=0)
        if np.all(~np.isfinite(m)):
            continue
        k = int(np.nanargmin(m))
        out[g] = S[g, k]
    return out


def _clean(S: np.ndarray) -> np.ndarray:
    """Replace non-finite candidate losses by a conservative per-row maximum.

    A candidate that fails on a fold is not silently dropped: it is scored at
    the worst observed loss of that fold, which is how a failed pipeline would
    be treated in practice.
    """
    S = np.array(S, dtype=float, copy=True)
    for g in range(S.shape[0]):
        row = S[g]
        bad = ~np.isfinite(row)
        if bad.all():
            row[:] = 1.0
        elif bad.any():
            row[bad] = np.nanmax(row[~bad])
    return S


def evaluate_outer(res: OuterResult, candidates: List[Candidate], task: str,
                   seed: int, rules: Optional[List[str]] = None) -> List[Dict]:
    """Apply all selection rules to one held-out-group result."""
    rules = rules or (MAIN_RULES + ABLATION_RULES)
    S = _clean(res.S_logo)
    loss_out = np.array(res.loss_out, dtype=float)
    loss_in = np.array(res.loss_in, dtype=float)
    cv_rand = _clean(res.cv_rand)
    complexity = candidate_complexity(candidates)
    nested = _nested_outer_from_S(S)

    sl = res.sample_loss
    if sl is not None:
        ok = np.isfinite(sl).all(axis=1)
        sl = sl[ok] if ok.sum() > 10 else None

    worst = float(np.nanmax(loss_out)) if np.isfinite(loss_out).any() else np.nan
    rows: List[Dict] = []
    for name in rules:
        fn = RULES[name]
        r: SelectionResult = fn(
            S, complexity=complexity, sample_losses=sl, seed=seed, task=task,
            nested_outer=nested, oracle_losses=loss_out,
        )
        k = int(r.index)
        true_out = float(loss_out[k]) if np.isfinite(loss_out[k]) else worst
        true_in = float(loss_in[k]) if np.isfinite(loss_in[k]) else np.nan
        rows.append({
            "dataset": res.dataset, "held_out_group": res.held_out_group,
            "rule": name, "selected_cid": k,
            "selected_label": res.candidate_labels[k],
            "estimate": float(r.estimate),
            "true_new_group_loss": true_out,
            "true_in_dist_loss": true_in,
            # optimism > 0 means the reported figure was better (lower loss)
            # than the truth, i.e. the report was over-optimistic.
            "optimism": true_out - float(r.estimate),
            "interval_lo": r.lo, "interval_hi": r.hi,
            "interval_covers": (bool(r.lo <= true_out <= r.hi)
                                if (r.lo is not None and r.hi is not None) else None),
            "interval_width": (float(r.hi - r.lo)
                               if (r.lo is not None and r.hi is not None) else None),
            "n_inner": res.n_inner, "n_out": res.n_out,
            "n_inner_groups": int(S.shape[0]), "n_candidates": int(S.shape[1]),
            **{f"diag_{dk}": dv for dk, dv in r.diagnostics.items()},
        })

    # ---- quantities for the optimism decomposition (rule-independent)
    mean_logo = S.mean(axis=0)
    mean_rand = cv_rand.mean(axis=0)
    k_logo = int(np.argmin(mean_logo))
    k_rand = int(np.argmin(mean_rand))
    shift_all = loss_out - loss_in
    finite_shift = np.isfinite(shift_all)
    decomp = {
        "dataset": res.dataset, "held_out_group": res.held_out_group,
        "n_inner_groups": int(S.shape[0]), "n_candidates": int(S.shape[1]),
        "k_eff": float(effective_n_candidates(S)),
        # selection under group-aware CV
        "cv_logo_min": float(mean_logo[k_logo]),
        "logo_selected_cid": k_logo,
        "logo_selected_true_out": float(loss_out[k_logo]),
        "logo_selected_true_in": float(loss_in[k_logo]),
        # selection under block-aware random CV (common practice)
        "cv_rand_min": float(mean_rand[k_rand]),
        "rand_selected_cid": k_rand,
        "rand_selected_true_out": float(loss_out[k_rand]),
        "rand_selected_true_in": float(loss_in[k_rand]),
        # population summaries over all candidates
        "mean_shift_all_candidates": float(np.nanmean(shift_all[finite_shift])),
        "median_shift_all_candidates": float(np.nanmedian(shift_all[finite_shift])),
        "shift_rand_selected": float(shift_all[k_rand]),
        "shift_logo_selected": float(shift_all[k_logo]),
        "best_possible_out": float(np.nanmin(loss_out)),
        "median_out_all_candidates": float(np.nanmedian(loss_out)),
        "oracle_cid": int(np.nanargmin(loss_out)),
        # rank of the selected candidate among all candidates on the new group
        "rand_selected_out_rank": float(
            (np.nanmean(loss_out < loss_out[k_rand]))),
        "logo_selected_out_rank": float(
            (np.nanmean(loss_out < loss_out[k_logo]))),
        "fit_seconds": float(res.fit_seconds),
    }
    return rows, decomp


def rebuild_dataset(ds: GroupedDataset, candidates: List[Candidate], seed: int,
                    out_dir: str, rules: Optional[List[str]] = None,
                    tag: str = "") -> Optional[Dict]:
    """Re-derive one dataset's rows from stored matrices, fitting nothing.

    A full run takes hours, so a container restart in the middle of it should
    not mean repeating the part that finished.  Everything the selection rules
    read is already on disk: the group-by-candidate matrix, the random-CV
    matrix, the in-distribution and held-out losses, and the per-sample losses.
    This reapplies the rules to those stored matrices and returns what
    ``run_dataset`` would have returned, or ``None`` when no complete record
    exists for this dataset.  Selections, losses and the decomposition are
    reproduced exactly; the interval endpoints of the bootstrap rules agree to
    about 1e-10 in loss units, because the per-sample losses are stored as
    float32 while a fresh run resamples them in float64.  That difference is
    some eight orders of magnitude below the quantities being compared and
    cannot affect any reported figure, but it is recorded here rather than
    glossed as "identical".
    """
    stem = f"{ds.key}{('_' + tag) if tag else ''}_seed{seed}"
    jpath = os.path.join(out_dir, f"raw_{stem}.json")
    if not os.path.exists(jpath):
        return None
    with open(jpath) as fh:
        blob = json.load(fh)
    stored = [c for c in blob.get("candidate_labels", [])]
    if stored and stored != [c.label for c in candidates]:
        print(f"  [resume] {stem}: stored candidate grid differs, refitting")
        return None
    want = {str(g) for g in np.unique(ds.groups)}
    have = {str(r["held_out_group"]) for r in blob["outer"]}
    if not want.issubset(have):
        print(f"  [resume] {stem}: {len(have)}/{len(want)} groups stored, "
              "refitting")
        return None

    npz_path = os.path.join(out_dir, f"sampleloss_{stem}.npz")
    npz = np.load(npz_path) if os.path.exists(npz_path) else None
    rows, decomps = [], []
    for rec in blob["outer"]:
        g = rec["held_out_group"]
        sl = sl_out = None
        if npz is not None:
            if f"in::{g}" in npz.files:
                sl = np.asarray(npz[f"in::{g}"], dtype=float)
            if f"out::{g}" in npz.files:
                sl_out = np.asarray(npz[f"out::{g}"], dtype=float)
        # n_inner and n_out count samples, not groups, and are deterministic
        # given the dataset and the held-out group, so they are recomputed
        # rather than read from the record (older records do not carry them).
        n_out = int(np.sum(np.asarray(
            [str(x) for x in ds.groups]) == str(g)))
        res = OuterResult(
            dataset=rec["dataset"], held_out_group=g,
            n_inner=int(ds.X.shape[0] - n_out),
            n_out=n_out,
            candidate_labels=[c.label for c in candidates],
            S_logo=np.asarray(rec["S_logo"], dtype=float),
            inner_group_names=rec["inner_groups"],
            cv_rand=np.asarray(rec["cv_rand"], dtype=float),
            loss_in=np.asarray(rec["loss_in"], dtype=float),
            loss_out=np.asarray(rec["loss_out"], dtype=float),
            sample_loss=sl, sample_loss_out=sl_out,
            fit_seconds=float(rec.get("fit_seconds", 0.0)),
            notes=rec.get("notes", {}))
        rr, dd = evaluate_outer(res, candidates, ds.task, seed, rules)
        rows.extend(rr)
        decomps.append(dd)
    print(f"  [resume] {stem}: rebuilt {len(rows)} rows from stored matrices")
    return {"rows": rows, "decomp": decomps, "stem": stem}


def run_dataset(ds: GroupedDataset, candidates: List[Candidate], seed: int,
                out_dir: str, n_rand_folds: int = 5,
                rules: Optional[List[str]] = None,
                groups_subset: Optional[List[str]] = None,
                n_jobs: int = 1, tag: str = "") -> Dict:
    """Run the protocol over every held-out deployment group of one dataset."""
    os.makedirs(out_dir, exist_ok=True)
    # keep the native dtype of the group labels: stringifying them here would
    # silently break boolean masking for integer-labelled groups.
    groups = list(np.unique(ds.groups))
    if groups_subset:
        want = {str(g) for g in groups_subset}
        groups = [g for g in groups if str(g) in want]

    def one(g):
        res = run_outer_group(ds, candidates, g, seed=seed,
                              n_rand_folds=n_rand_folds)
        return evaluate_outer(res, candidates, ds.task, seed, rules), res

    if n_jobs != 1:
        from joblib import Parallel, delayed
        packed = Parallel(n_jobs=n_jobs, verbose=5)(delayed(one)(g) for g in groups)
    else:
        packed = [one(g) for g in groups]

    rows, decomps, raw = [], [], []
    arrays: Dict[str, np.ndarray] = {}
    for (rr, dd), res in packed:
        rows.extend(rr)
        decomps.append(dd)
        raw.append({
            "dataset": res.dataset, "held_out_group": res.held_out_group,
            "S_logo": _clean(res.S_logo).tolist(),
            "cv_rand": _clean(res.cv_rand).tolist(),
            "loss_in": np.asarray(res.loss_in).tolist(),
            "loss_out": np.asarray(res.loss_out).tolist(),
            "inner_groups": res.inner_group_names,
            "notes": res.notes, "fit_seconds": res.fit_seconds,
        })
        # The per-sample loss matrix is what BBC-CV resamples.  Storing it
        # (float32, compressed) lets any later re-analysis re-run every
        # selection rule without refitting a single model.
        if res.sample_loss is not None:
            arrays[f"in::{res.held_out_group}"] = np.asarray(
                res.sample_loss, dtype=np.float32)
        if res.sample_loss_out is not None:
            arrays[f"out::{res.held_out_group}"] = np.asarray(
                res.sample_loss_out, dtype=np.float32)

    stem = f"{ds.key}{('_' + tag) if tag else ''}_seed{seed}"
    with open(os.path.join(out_dir, f"raw_{stem}.json"), "w") as fh:
        json.dump({"dataset_summary": ds.summary(),
                   "candidate_labels": [c.label for c in candidates],
                   "seed": seed, "outer": raw}, fh)
    if arrays:
        np.savez_compressed(os.path.join(out_dir, f"sampleloss_{stem}.npz"),
                            **arrays)
    return {"rows": rows, "decomp": decomps, "stem": stem}
