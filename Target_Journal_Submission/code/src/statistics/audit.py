"""Pre-training data-leakage audit (reported before any model is fitted)."""
from __future__ import annotations

import numpy as np

from ..data.datasets import GroupedDataset


def leakage_audit(ds: GroupedDataset, dup_tol: float = 1e-9,
                  near_dup_quantile: float = 1e-4) -> dict:
    """Check for the leakage modes that matter for group-structured data.

    * exact duplicate feature rows (overall and *across* groups),
    * blocks (sites/locations) that straddle more than one deployment group,
    * group/class confounding (label shift across groups),
    * near-duplicate pairs across groups, estimated on a random subsample.
    """
    X, g, b = ds.X, ds.groups, ds.blocks
    n = X.shape[0]
    rng = np.random.default_rng(12345)

    # exact duplicates via hashing of rounded rows
    keys = [hash(np.round(X[i], 10).tobytes()) for i in range(n)]
    _, inv, counts = np.unique(keys, return_inverse=True, return_counts=True)
    dup_groups = int((counts > 1).sum())
    n_dup_rows = int((counts[inv] > 1).sum())
    cross_group_dups = 0
    for ci in np.where(counts > 1)[0]:
        idx = np.where(inv == ci)[0]
        if len(np.unique(g[idx])) > 1:
            cross_group_dups += len(idx)

    # blocks straddling groups (the leakage unit must nest inside the group)
    straddle = 0
    for blk in np.unique(b):
        if len(np.unique(g[b == blk])) > 1:
            straddle += 1

    # near duplicates across groups: nearest cross-group neighbour distances
    m = min(n, 1500)
    sub = rng.choice(n, m, replace=False)
    Xs = X[sub]
    Xs = (Xs - Xs.mean(axis=0)) / np.maximum(Xs.std(axis=0), 1e-12)
    D = ((Xs ** 2).sum(1)[:, None] + (Xs ** 2).sum(1)[None, :] - 2 * Xs @ Xs.T)
    np.fill_diagonal(D, np.inf)
    same = g[sub][:, None] == g[sub][None, :]
    within = np.sqrt(np.clip(np.where(same, D, np.inf).min(axis=1), 0, None))
    cross = np.sqrt(np.clip(np.where(~same, D, np.inf).min(axis=1), 0, None))
    within = within[np.isfinite(within)]
    cross = cross[np.isfinite(cross)]

    # The two pools above are not the same size. With G groups of roughly equal
    # size, a sample's own group offers about n/G candidates while the rest of
    # the data offers about n(G-1)/G, and the nearest of many draws is closer
    # than the nearest of few. The raw comparison is therefore biased towards
    # smaller across-group distances whatever the real separation, which can
    # drive the ratio below one even when the groups differ systematically.
    # The size-matched version draws, for each sample, an out-of-group pool of
    # the same size as its own group, and is the figure the separation claim
    # should rest on.
    gs = g[sub]
    matched = []
    for gi in np.unique(gs):
        inside = np.flatnonzero(gs == gi)
        outside = np.flatnonzero(gs != gi)
        pool = len(inside) - 1
        if pool < 1 or len(outside) < 1:
            continue
        reps = []
        for _ in range(5):
            take = rng.choice(len(outside),
                              size=min(pool, len(outside)), replace=False)
            dsub = D[np.ix_(inside, outside[take])]
            dmin = np.sqrt(np.clip(dsub.min(axis=1), 0, None))
            dmin = dmin[np.isfinite(dmin)]
            if dmin.size:
                reps.append(float(np.median(dmin)))
        if reps:
            matched.append(float(np.mean(reps)))

    out = {
        "n_samples": int(n),
        "exact_duplicate_row_groups": dup_groups,
        "rows_in_duplicate_groups": n_dup_rows,
        "rows_in_cross_group_duplicate_groups": cross_group_dups,
        "blocks_straddling_groups": straddle,
        "n_blocks": int(len(np.unique(b))),
        "median_nn_distance_within_group": float(np.median(within)) if within.size else None,
        "median_nn_distance_across_groups": float(np.median(cross)) if cross.size else None,
        "median_nn_distance_across_groups_size_matched": (
            float(np.median(matched)) if matched else None),
        # stored rather than divided in the manuscript, so that every number
        # the text prints has a machine-generated source
        "nn_separation_ratio_size_matched": (
            float(np.median(matched) / np.median(within))
            if matched and within.size and np.median(within) > 0 else None),
    }
    if ds.task == "classification":
        cls = np.unique(ds.y)
        tab = np.zeros((len(np.unique(g)), len(cls)))
        for i, gg in enumerate(np.unique(g)):
            for j, cc in enumerate(cls):
                tab[i, j] = np.sum((g == gg) & (ds.y == cc))
        prop = tab / np.maximum(tab.sum(axis=1, keepdims=True), 1)
        out["label_shift_max_abs_dev_from_pooled"] = float(
            np.max(np.abs(prop - prop.mean(axis=0, keepdims=True))))
        out["groups_missing_at_least_one_class"] = int(np.sum((tab == 0).any(axis=1)))
    else:
        means = [float(np.mean(ds.y[g == gg])) for gg in np.unique(g)]
        out["target_group_mean_range"] = [float(np.min(means)), float(np.max(means))]
        out["target_between_group_sd"] = float(np.std(means, ddof=1))
        out["target_pooled_sd"] = float(np.std(ds.y, ddof=1))
    return out
