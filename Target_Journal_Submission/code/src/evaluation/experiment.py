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
MAIN_RULES = ["cv_argmin", "one_se", "tt_correct", "bbc_sample", "bbc_group",
              "nested_logo", "geb_select"]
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

    stem = f"{ds.key}{('_' + tag) if tag else ''}_seed{seed}"
    with open(os.path.join(out_dir, f"raw_{stem}.json"), "w") as fh:
        json.dump({"dataset_summary": ds.summary(),
                   "candidate_labels": [c.label for c in candidates],
                   "seed": seed, "outer": raw}, fh)
    return {"rows": rows, "decomp": decomps, "stem": stem}
