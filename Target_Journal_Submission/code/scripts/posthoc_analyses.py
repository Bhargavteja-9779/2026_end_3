#!/usr/bin/env python3
"""Analyses that re-use the stored loss matrices and refit nothing.

The expensive part of the study is building, for every held-out deployment
group, the group-by-candidate loss matrix ``S`` and the true loss of every
candidate on the held-out group.  Both are stored by ``run_all.py``, so the
following questions can be answered exactly, without fitting a single further
model:

``alpha``
    Does the interval comparison depend on the nominal level?  Coverage is
    recomputed for every interval-producing rule at several nominal levels.

``groups``
    What happens as the number of validation groups changes?  Selection is
    re-run on random subsets of the inner groups, holding the trained models
    (and therefore the true held-out losses) fixed.  This isolates the effect
    of having fewer groups *to choose on* from the effect of having less
    training data - which is the mechanism the paper is about.

``instability``
    Does each rule prefer group-unstable candidates on real data?  For every
    rule the selected candidate's group-interaction standard deviation is
    expressed as a rank among all candidates, the same diagnostic the
    simulation uses.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from itertools import combinations

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from src.evaluation.experiment import (_nested_outer_from_S, candidate_complexity)
from src.models.pipeline_space import build_candidates
from src.selection.rules import RULES, _two_way

ALPHAS = [0.20, 0.10, 0.05, 0.01]
INTERVAL_RULES = ["bbc_sample", "bbc_group", "nested_logo", "geb_select",
                  "geb_noshrink", "geb_homoscedastic", "geb_naive_keff"]
SWEEP_RULES = ["cv_argmin", "one_se", "tt_correct", "bbc_group", "nested_logo",
               "geb_select"]
MAX_SUBSETS = 24


def _interaction_sd(S: np.ndarray) -> np.ndarray:
    """Per-candidate group-interaction standard deviation."""
    _, _, _, resid = _two_way(S)
    return resid.std(axis=0, ddof=1)


def sigma_rank(S: np.ndarray, k: int) -> float:
    """Fraction of all candidates less group-unstable than candidate ``k``.

    0.5 means indifference, 1.0 means the most unstable candidate in the grid.
    This unconditional rank is confounded: in real grids a candidate's mean
    loss and its instability are positively correlated, so any rule that picks
    a low mean loss also tends to pick a low instability.  Use
    :func:`sigma_rank_within_tied` for the question the paper actually asks.
    """
    sd = _interaction_sd(S)
    return float(np.mean(sd < sd[k]))


def sigma_rank_within_tied(S: np.ndarray, k: int, n_se: float = 1.0):
    """Instability rank *within the set of candidates that are near-tied*.

    The argmin is not choosing among the whole grid; it is choosing among the
    candidates whose mean group loss is statistically indistinguishable from
    the best.  Restricting the ranking to that set removes the mean-instability
    confound and isolates the question of interest: given a set of candidates
    that look equally good, does the rule take the unstable one?

    The tied set is defined exactly as the one-standard-error rule defines it,
    from training information only.  Returns (rank, size of tied set).
    """
    G = S.shape[0]
    mean = S.mean(axis=0)
    se = S.std(axis=0, ddof=1) / np.sqrt(max(G, 1))
    best = int(np.argmin(mean))
    tied = np.where(mean <= mean[best] + n_se * se[best])[0]
    if k not in tied:
        tied = np.unique(np.concatenate([tied, [k]]))
    if len(tied) < 3:
        return float("nan"), int(len(tied))
    sd = _interaction_sd(S)[tied]
    return float(np.mean(sd < _interaction_sd(S)[k])), int(len(tied))


def _main_run_tags(results_dir: str) -> set:
    """The stems that belong to the main run, not to a variant.

    Every stored run writes ``raw_<tag>_seed<seed>.json`` into the same folder:
    the main run writes one file per prediction problem, and the robustness and
    seed-replicate stages write further files whose tag carries an extra
    segment (``quebec_soil_quebec_no_binning``, ``sers_devices_seedrep``).
    A post-hoc analysis that reads the folder indiscriminately therefore counts
    some deployment groups several times and mixes variants into a headline
    figure. The problem keys in ``problem_meta.json`` name the main run exactly,
    so they are the filter; with no metadata file the filter is empty and every
    run is read, which is the old behaviour and is correct for a bare pilot
    directory.
    """
    p = os.path.join(results_dir, "problem_meta.json")
    if not os.path.exists(p):
        return set()
    with open(p) as fh:
        return set(json.load(fh))


def _load(results_dir: str, seed_only: int | None = 20260101,
          main_only: bool = True):
    """Yield (meta, outer_record, sample_loss or None) for every stored run.

    ``main_only`` keeps only the main run's files, which is what every headline
    analysis wants; the robustness stage reads its own variants directly.
    """
    logs = os.path.join(results_dir, "experiment_logs")
    keep = _main_run_tags(results_dir) if main_only else set()
    for path in sorted(glob.glob(os.path.join(logs, "raw_*.json"))):
        with open(path) as fh:
            blob = json.load(fh)
        if seed_only is not None and int(blob["seed"]) != seed_only:
            continue
        stem = os.path.basename(path)[len("raw_"):-len(".json")]
        if keep:
            tag = stem
            if f"_seed{blob['seed']}" in tag:
                tag = tag[:tag.rindex(f"_seed{blob['seed']}")]
            if tag not in keep:
                continue
        npz_path = os.path.join(logs, f"sampleloss_{stem}.npz")
        npz = np.load(npz_path) if os.path.exists(npz_path) else None
        for rec in blob["outer"]:
            sl = sl_out = None
            if npz is not None:
                key_in = f"in::{rec['held_out_group']}"
                key_out = f"out::{rec['held_out_group']}"
                if key_in in npz.files:
                    sl = np.asarray(npz[key_in], dtype=float)
                elif str(rec["held_out_group"]) in npz.files:   # pilot layout
                    sl = np.asarray(npz[str(rec["held_out_group"])], dtype=float)
                if key_out in npz.files:
                    sl_out = np.asarray(npz[key_out], dtype=float)
            yield blob, rec, sl, sl_out


def _complexity(task: str, n_candidates: int):
    """Parsimony ordering, rebuilt from the grid that produced the matrix."""
    for grid in ("full", "quick"):
        cands = build_candidates(task, grid)
        if len(cands) == n_candidates:
            return candidate_complexity(cands)
    return np.arange(float(n_candidates))


def alpha_sweep(results_dir: str) -> pd.DataFrame:
    rows = []
    for blob, rec, sl, sl_out in _load(results_dir):
        S = np.asarray(rec["S_logo"], dtype=float)
        loss_out = np.asarray(rec["loss_out"], dtype=float)
        task = blob["dataset_summary"]["task"]
        nested = _nested_outer_from_S(S)
        kw = dict(sample_losses=sl, nested_outer=nested, task=task, seed=0,
                  complexity=_complexity(task, S.shape[1]),
                  oracle_losses=loss_out)
        for a in ALPHAS:
            for name in INTERVAL_RULES:
                if name == "bbc_sample" and sl is None:
                    continue
                r = RULES[name](S, alpha=a, **kw)
                if r.lo is None:
                    continue
                truth = float(loss_out[int(r.index)])
                rows.append({
                    "dataset": rec["dataset"],
                    "held_out_group": str(rec["held_out_group"]),
                    "rule": name, "alpha": a, "nominal": 1.0 - a,
                    "estimate": float(r.estimate), "true_new_group_loss": truth,
                    "interval_lo": float(r.lo), "interval_hi": float(r.hi),
                    "interval_width": float(r.hi - r.lo),
                    "interval_covers": bool(r.lo <= truth <= r.hi),
                })
    out = pd.DataFrame(rows)
    # Carry the tier, so that a reader of the sweep can tell which units it
    # covers. Without it the sweep silently pooled all 82 deployment groups
    # while Table 4 and Fig. 7, which the text cites in the same sentence,
    # report the 38 primary ones, and every number a reader cross-checked
    # differed.
    rp = os.path.join(results_dir, "raw_results.csv")
    if len(out) and os.path.exists(rp):
        raw = pd.read_csv(rp)
        if "tier" in raw.columns:
            tiers = (raw[["dataset", "held_out_group", "tier"]]
                     .astype({"held_out_group": str})
                     .drop_duplicates(["dataset", "held_out_group"]))
            out = out.merge(tiers, on=["dataset", "held_out_group"], how="left")
    return out


def group_count_sweep(results_dir: str, seed: int = 20260101) -> pd.DataFrame:
    """Re-run selection on subsets of the inner groups.

    The models behind ``S`` were trained on all inner groups but one, and the
    held-out losses were measured once; subsetting the rows of ``S`` therefore
    changes only how many groups the *selection* sees.  That is deliberate: it
    separates the statistical cost of choosing on few groups from the quite
    different question of how much training data a pipeline needs.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for blob, rec, sl, sl_out in _load(results_dir):
        S_full = np.asarray(rec["S_logo"], dtype=float)
        loss_out = np.asarray(rec["loss_out"], dtype=float)
        task = blob["dataset_summary"]["task"]
        comp = _complexity(task, S_full.shape[1])
        G = S_full.shape[0]
        for g in range(3, G + 1):
            subsets = list(combinations(range(G), g))
            if len(subsets) > MAX_SUBSETS:
                pick = rng.choice(len(subsets), MAX_SUBSETS, replace=False)
                subsets = [subsets[i] for i in pick]
            for rep, sub in enumerate(subsets):
                S = S_full[list(sub)]
                nested = _nested_outer_from_S(S)
                for name in SWEEP_RULES:
                    r = RULES[name](S, alpha=0.10, complexity=comp,
                                    nested_outer=nested, task=task, seed=0,
                                    oracle_losses=loss_out)
                    k = int(r.index)
                    truth = float(loss_out[k])
                    rows.append({
                        "dataset": rec["dataset"],
                        "held_out_group": str(rec["held_out_group"]),
                        "G_sub": g, "rep": rep, "rule": name,
                        "selected_cid": k,
                        "estimate": float(r.estimate),
                        "true_new_group_loss": truth,
                        "optimism": truth - float(r.estimate),
                        "regret": truth - float(np.nanmin(loss_out)),
                        "sigma_rank_selected": sigma_rank(S, k),
                        "sigma_rank_tied": sigma_rank_within_tied(S, k)[0],
                        "n_tied": sigma_rank_within_tied(S, k)[1],
                        "interval_covers": (bool(r.lo <= truth <= r.hi)
                                            if r.lo is not None else None),
                    })
    return pd.DataFrame(rows)


def instability_table(results_dir: str) -> pd.DataFrame:
    """Instability rank of each rule's selection at the full number of groups."""
    rows = []
    for blob, rec, sl, sl_out in _load(results_dir):
        S = np.asarray(rec["S_logo"], dtype=float)
        loss_out = np.asarray(rec["loss_out"], dtype=float)
        task = blob["dataset_summary"]["task"]
        kw = dict(sample_losses=sl, nested_outer=_nested_outer_from_S(S),
                  task=task, seed=0, complexity=_complexity(task, S.shape[1]),
                  oracle_losses=loss_out)
        for name, fn in RULES.items():
            if name == "bbc_sample" and sl is None:
                continue
            r = fn(S, alpha=0.10, **kw)
            rows.append({
                "dataset": rec["dataset"],
                "held_out_group": str(rec["held_out_group"]),
                "rule": name, "selected_cid": int(r.index),
                "sigma_rank_selected": sigma_rank(S, int(r.index)),
                "sigma_rank_tied": sigma_rank_within_tied(S, int(r.index))[0],
                "n_tied": sigma_rank_within_tied(S, int(r.index))[1],
                "true_new_group_loss": float(loss_out[int(r.index)]),
            })
    return pd.DataFrame(rows)


def headroom(results_dir: str, n_split: int = 50, seed: int = 20260101
             ) -> pd.DataFrame:
    """How much performance is really left on the table?

    The oracle - the lowest measured loss over K candidates on the held-out
    group - is itself the minimum of K noisy measurements, so it overstates
    what any procedure could attain.  Here the held-out group is split in two
    halves: the best candidate is chosen on one half and scored on the other.
    The result is an *attainable* headroom, free of the oracle's own selection
    luck, and the gap between the two quantifies that luck.

    Requires the per-sample losses on the held-out group, which ``run_all.py``
    stores; runs that predate that are skipped.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for blob, rec, sl, sl_out in _load(results_dir):
        if sl_out is None:
            continue
        task = blob["dataset_summary"]["task"]
        loss_out = np.asarray(rec["loss_out"], dtype=float)
        S = np.asarray(rec["S_logo"], dtype=float)
        k_cv = int(np.argmin(S.mean(axis=0)))
        n = sl_out.shape[0]
        if n < 20:
            continue

        def agg(v):
            v = float(np.nanmean(v))
            return float(np.sqrt(max(v, 0.0))) if task == "regression" else v

        honest, lucky = [], []
        for _ in range(n_split):
            perm = rng.permutation(n)
            a, b = perm[: n // 2], perm[n // 2:]
            with np.errstate(invalid="ignore"):
                ma = np.nanmean(sl_out[a], axis=0)
            if not np.isfinite(ma).any():
                continue
            k_half = int(np.nanargmin(ma))
            honest.append(agg(sl_out[b][:, k_half]))
            lucky.append(agg(sl_out[b][:, int(np.nanargmin(loss_out))]))
        if not honest:
            continue
        rows.append({
            "dataset": rec["dataset"],
            "held_out_group": str(rec["held_out_group"]),
            "loss_cv_argmin": float(loss_out[k_cv]),
            "loss_oracle_full": float(np.nanmin(loss_out)),
            "loss_oracle_split_half": float(np.mean(honest)),
            "loss_oracle_full_on_half": float(np.mean(lucky)),
            "n_out": int(n), "n_splits": int(len(honest)),
        })
    df = pd.DataFrame(rows)
    if len(df):
        df["headroom_naive"] = df["loss_cv_argmin"] - df["loss_oracle_full"]
        df["headroom_attainable"] = (df["loss_cv_argmin"]
                                     - df["loss_oracle_split_half"])
        df["oracle_selection_luck"] = (df["loss_oracle_split_half"]
                                       - df["loss_oracle_full"])
    return df


def separation(results_dir: str, n_pairs: int = 20000,
               seed: int = 20260101) -> pd.DataFrame:
    """Measure the separation ratio of Eq. (5) on the real candidate grids.

    The paper's explanation for its null results is that selection noise is
    small relative to the true differences between candidates, so the ranking
    is not noise-driven and shrinking it cannot help.  That is a measurable
    claim and this measures it, from the stored group-by-candidate matrices
    alone.

    Three versions are reported, because the quantity has a defensible range
    rather than one value:

    ``rho_naive``
        ``sd_k(mean_g S[g,k]) / mean_k(sigma_k / sqrt(G))``, taken at face
        value.  The numerator is the *observed* spread of candidate means, which
        is inflated by the very sampling noise in the denominator, so this
        version overstates separation.
    ``rho_corrected``
        the same with the numerator replaced by the method-of-moments estimate
        of the spread of the *true* means, ``sqrt(max(0, var_k(mean) -
        mean_k(sigma_k^2/G)))``.  This is the honest point estimate.
    ``rho_pairwise``
        the same numerator divided by the typical standard deviation of the
        *difference* between two candidates' means, which is the noise a
        ranking actually contends with.  This is the version the mechanism
        depends on, and it is not bounded in any fixed relation to the other
        two: the difference of two candidate means carries variance
        ``(sigma_j^2 + sigma_k^2 - 2 cov_jk)/G``, so it exceeds a single
        candidate's sampling variance unless the candidates correlate above
        about 0.5.  Reporting all three makes the direction of the assumption
        visible instead of hiding it in a choice of denominator.

    ``argmin_agreement`` is a direct, assumption-free check on the same
    question: the fraction of leave-one-group-out resamples of the selection
    itself in which the argmin returns the same candidate.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for blob, rec, _sl, _slo in _load(results_dir):
        S = np.asarray(rec["S_logo"], dtype=float)
        G, K = S.shape
        if G < 3 or K < 3:
            continue
        means = S.mean(axis=0)
        sig = _interaction_sd(S)
        se = sig / np.sqrt(G)
        var_obs = float(np.var(means, ddof=1))
        noise = float(np.mean(se ** 2))
        sd_true = float(np.sqrt(max(var_obs - noise, 0.0)))

        # typical SD of the difference between two candidates' mean losses,
        # which is what the ranking actually depends on
        C = S - S.mean(axis=1, keepdims=True)          # remove the group effect
        idx_a = rng.integers(0, K, size=min(n_pairs, K * (K - 1) // 2))
        idx_b = rng.integers(0, K, size=idx_a.size)
        keep = idx_a != idx_b
        idx_a, idx_b = idx_a[keep], idx_b[keep]
        d = C[:, idx_a] - C[:, idx_b]
        sd_diff = float(np.mean(d.std(axis=0, ddof=1))) / np.sqrt(G)

        # how often does the argmin survive dropping one validation group?
        k_full = int(np.argmin(means))
        agree = np.mean([int(np.argmin(np.delete(S, g, axis=0).mean(axis=0))
                             == k_full) for g in range(G)])

        rows.append({
            "dataset": rec["dataset"],
            "held_out_group": str(rec["held_out_group"]),
            "G": int(G), "K": int(K),
            "sd_candidate_means_observed": float(np.sqrt(var_obs)),
            "sd_candidate_means_corrected": sd_true,
            "mean_se_of_candidate_mean": float(np.mean(se)),
            "mean_se_of_pairwise_difference": sd_diff,
            "rho_naive": float(np.sqrt(var_obs) / np.mean(se))
            if np.mean(se) > 0 else float("nan"),
            "rho_corrected": float(sd_true / np.mean(se))
            if np.mean(se) > 0 else float("nan"),
            "rho_pairwise": float(sd_true / sd_diff)
            if sd_diff > 0 else float("nan"),
            "argmin_agreement": float(agree),
        })
    return pd.DataFrame(rows)


def analytical_context(results_dir: str, data_root: str | None = None,
                       mode: str | None = None,
                       seed: int = 20260101) -> pd.DataFrame:
    """Put the abstract loss figures into units an analyst can judge.

    A root-mean-square error of 0.15 on a log10 concentration scale means
    nothing on its own, so for every held-out deployment group this reports the
    spread of the reference values in that group and the ratio of that spread to
    the error achieved - the ratio of performance to deviation (RPD) used
    throughout soil and feed spectroscopy - and, for the classification
    problems, the loss a constant predictor would achieve.  Nothing is refitted:
    the losses come from the stored result files and the reference values are
    re-derived from the published datasets by the same seeded loader.
    """
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
    import run_all as ra  # noqa: E402  (sibling script, not a package)

    # The sample cap and binning depend on the mode the run used, so the
    # reference values must be re-derived under the same settings.
    if mode is None:
        ep = os.path.join(results_dir, "environment.json")
        if os.path.exists(ep):
            with open(ep) as fh:
                mode = json.load(fh).get("mode", "full")
        else:
            mode = "full"
    if data_root is None:
        data_root = os.path.abspath(os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
            "data_cache"))

    meta = {}
    mp = os.path.join(results_dir, "problem_meta.json")
    if os.path.exists(mp):
        with open(mp) as fh:
            meta = json.load(fh)

    rows = []
    for blob, rec, _sl, _slo in _load(results_dir):
        pkey = blob["dataset_summary"]["key"]
        S = np.asarray(rec["S_logo"], dtype=float)
        loss_out = np.asarray(rec["loss_out"], dtype=float)
        k_cv = int(np.argmin(S.mean(axis=0)))
        rows.append({"problem": pkey,
                     "held_out_group": str(rec["held_out_group"]),
                     "task": blob["dataset_summary"]["task"],
                     "loss_cv_argmin": float(loss_out[k_cv])})
    df = pd.DataFrame(rows)
    if not len(df):
        return df

    # reference spread per held-out group, from the datasets themselves
    def _resolve(pkey, target):
        """The PROBLEMS key for a stored run, which may predate the key column."""
        keys = [r[0] for r in ra.PROBLEMS]
        if pkey in keys:
            return pkey
        for key, loader, tgt, _tier, _lib in ra.PROBLEMS:
            if loader == pkey and (tgt or None) == (target or None):
                return key
        for key, loader, _tgt, _tier, _lib in ra.PROBLEMS:
            if loader == pkey:
                return key
        return None

    ctx = {}
    for pkey in sorted(df["problem"].unique()):
        tgt = None
        for blob, rec, _a, _b in _load(results_dir):
            if blob["dataset_summary"]["key"] == pkey:
                tgt = blob["dataset_summary"].get("target")
                break
        resolved = _resolve(pkey, tgt)
        if resolved is None:
            print(f"  [posthoc] analytical context: no problem entry for {pkey}")
            continue
        entry = [r for r in ra.PROBLEMS if r[0] == resolved][0]
        try:
            ds = ra.get_problem(entry, data_root, mode, seed)
        except Exception as exc:                       # pragma: no cover
            print(f"  [posthoc] analytical context skipped for {pkey}: {exc}")
            continue
        groups = np.asarray(ds.groups)
        for g in np.unique(groups):
            m = groups == g
            if ds.task == "regression":
                y = np.asarray(ds.y, dtype=float)[m]
                y = y[np.isfinite(y)]
                ctx[(pkey, g)] = {
                    "n_out": int(m.sum()),
                    "reference_sd": float(np.std(y, ddof=1)) if y.size > 1
                    else float("nan"),
                    "reference_iqr": float(np.subtract(*np.percentile(y, [75, 25])))
                    if y.size > 1 else float("nan"),
                    "n_classes_present": float("nan"),
                    "constant_predictor_loss": float("nan"),
                }
            else:
                yc = np.asarray(ds.y)[m]
                c = int(len(np.unique(yc)))
                ctx[(pkey, g)] = {
                    "n_out": int(m.sum()),
                    "reference_sd": float("nan"),
                    "reference_iqr": float("nan"),
                    "n_classes_present": float(c),
                    # balanced accuracy of a constant predictor is 1/C, so the
                    # loss it achieves is 1 - 1/C whatever the class mix
                    "constant_predictor_loss": 1.0 - 1.0 / c if c else float("nan"),
                }

    extra = []
    for _, r in df.iterrows():
        key = (r["problem"], r["held_out_group"])
        if key not in ctx:
            # group labels survive the round trip to JSON as strings
            alt = [k for k in ctx
                   if k[0] == r["problem"] and str(k[1]) == str(r["held_out_group"])]
            key = alt[0] if alt else None
        extra.append(ctx.get(key, {}) if key else {})
    cols = ["n_out", "reference_sd", "reference_iqr", "n_classes_present",
            "constant_predictor_loss"]
    df = pd.concat([df.reset_index(drop=True),
                    pd.DataFrame(extra, columns=cols)], axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        df["rpd"] = df["reference_sd"] / df["loss_cv_argmin"]
        df["loss_vs_constant_predictor"] = (df["loss_cv_argmin"]
                                            / df["constant_predictor_loss"])
    df["unit"] = np.where(df["task"] == "regression",
                          "RMSE on the modelling scale",
                          "1 - balanced accuracy")
    for pkey, g in df.groupby("problem"):
        if pkey in meta:
            df.loc[g.index, "target"] = meta[pkey].get("target")
            df.loc[g.index, "log10_scale"] = meta[pkey].get("log10", "")
    return df


def power_analysis(results_dir: str, n_boot: int = 4000, alpha: float = 0.05,
                   target_power: float = 0.80, seed: int = 20260101
                   ) -> pd.DataFrame:
    """What size of effect would this study have detected?

    A null result is only informative if the study could have seen the effect
    it failed to find, so the quantity a reader needs is the minimum
    detectable effect, not another p-value.  This computes it the way the
    paper's own tests work rather than from a textbook formula: the test is a
    two-sided Wilcoxon signed-rank test over the held-out deployment groups,
    the dispersion is the dispersion actually observed, and the calculation is
    a resampling one.

    For each quantity of interest the observed per-unit values are centred, so
    that the null is true by construction; then for a grid of shifts a bootstrap
    sample of the centred values is drawn, the shift is added, and the test is
    run.  The proportion of rejections is the power at that shift, and the
    minimum detectable effect is the smallest shift on the grid reaching
    ``target_power``.  Reporting it next to the measured shift term tells a
    reader whether "not distinguishable from zero" means "small" or "we could
    not have seen it either way".

    Three quantities are covered: the within-distribution selection term, the
    same term on the scale-free axis, and the paired advantage of each
    selection rule over current practice.
    """
    from scipy import stats as _st

    rng = np.random.default_rng(seed)
    dec_path = os.path.join(results_dir, "decomposition.csv")
    raw_path = os.path.join(results_dir, "raw_results.csv")
    rows = []

    def _mde(v: np.ndarray, label: str, scale: float | None = None,
             structural_ties: bool = False):
        """Minimum detectable effect for one quantity.

        ``structural_ties`` matters for the rule comparisons. Where a rule
        selects the same pipeline as current practice the paired difference is
        exactly zero, and no alternative hypothesis can make it anything else:
        the two rules deployed the same model. Adding a constant to those
        units would invent an effect that cannot occur and would report a
        minimum detectable effect far smaller than the study can really see.
        With this flag the hypothetical improvement is applied only to the
        units where the rule actually changes the selection, and the effect is
        then reported both per changed unit and as the mean over all units,
        which is the quantity the paper compares.
        """
        v = np.asarray(v, dtype=float)
        v = v[np.isfinite(v)]
        n = v.size
        if n < 6:
            return
        c = v - np.median(v)
        spread = float(np.std(c, ddof=1))
        if spread <= 0:
            return
        act = (np.abs(v) > 0) if structural_ties else np.ones(n, bool)
        n_act = int(act.sum())
        if structural_ties and n_act < 3:
            rows.append({
                "quantity": label, "n_units": n, "n_units_rule_changes": n_act,
                "observed_mean": float(np.mean(v)),
                "observed_median": float(np.median(v)),
                "observed_sd": spread, "mde_80pct": float("nan"),
                "mde_on_changed_units": float("nan"),
                "mde_as_pct_of_scale": float("nan"),
                "note": "the rule changes the selection on too few units for "
                        "any effect to be detectable",
                "alpha": alpha, "target_power": target_power,
                "n_boot_per_grid_point": 0})
            return
        # a grid of candidate effects, from a twentieth to three standard
        # deviations of the observed per-unit values
        grid = np.linspace(spread / 20.0, 3.0 * spread, 60)
        idx = rng.integers(0, n, size=(n_boot, n))
        draws = c[idx]
        mask = act[idx]
        mde = float("nan")
        for d in grid:
            shifted = draws + d * mask
            # Wilcoxon on each row; the exact test is slow, so use the normal
            # approximation the same way scipy does for n > 25 and the exact
            # test below that, via scipy itself on a subsample of rows
            rej = 0
            take = min(n_boot, 1200)
            for r in range(take):
                x = shifted[r]
                if np.all(x == 0):
                    continue
                p = _st.wilcoxon(x, alternative="two-sided").pvalue
                rej += int(p < alpha)
            pw = rej / float(take)
            if pw >= target_power:
                mde = float(d)
                break
        mean_effect = mde * (n_act / float(n)) if np.isfinite(mde) else mde
        rows.append({
            "quantity": label, "n_units": n, "n_units_rule_changes": n_act,
            "observed_mean": float(np.mean(v)),
            "observed_median": float(np.median(v)),
            "observed_sd": spread,
            "mde_80pct": mean_effect,
            "mde_on_changed_units": mde,
            "mde_over_observed_abs_mean": (mean_effect / abs(float(np.mean(v)))
                                           if np.mean(v) != 0 else float("nan")),
            "mde_as_pct_of_scale": (100.0 * mean_effect / scale
                                    if scale and np.isfinite(mean_effect)
                                    else float("nan")),
            "note": "", "alpha": alpha, "target_power": target_power,
            "n_boot_per_grid_point": min(n_boot, 1200),
        })

    if os.path.exists(dec_path):
        dec = pd.read_csv(dec_path)
        if "tier" in dec.columns and (dec["tier"] == "primary").any():
            dec = dec[dec["tier"] == "primary"]
        sel = (dec["rand_selected_true_in"] - dec["cv_rand_min"]).to_numpy(float)
        den = dec["median_out_all_candidates"].to_numpy(float)
        scale = float(np.nanmedian(den[np.abs(den) > 1e-9]))
        _mde(sel, "within-distribution selection bias (loss units)", scale)
        rel = np.where(np.abs(den) > 1e-9, 100.0 * sel / den, np.nan)
        _mde(rel, "within-distribution selection bias (% of median candidate)")
        shift = dec["mean_shift_all_candidates"].to_numpy(float)
        _mde(shift, "measurement-group shift (loss units)", scale)

    if os.path.exists(raw_path):
        raw = pd.read_csv(raw_path)
        if "tier" in raw.columns and (raw["tier"] == "primary").any():
            raw = raw[raw["tier"] == "primary"]
        piv = raw.pivot_table(index=["dataset", "held_out_group"],
                              columns="rule", values="true_new_group_loss")
        if "cv_argmin" in piv.columns:
            ref = piv["cv_argmin"].to_numpy(float)
            scale = float(np.nanmedian(ref[np.abs(ref) > 1e-9]))
            for r in piv.columns:
                if r == "cv_argmin":
                    continue
                d = ref - piv[r].to_numpy(float)       # positive = rule better
                if np.allclose(np.nan_to_num(d), 0.0):
                    continue
                _mde(d, f"advantage of {r} over current practice", scale,
                     structural_ties=True)
    return pd.DataFrame(rows)


def diagnostic(results_dir: str, seed: int = 20260101) -> pd.DataFrame:
    """Is the separation ratio a usable diagnostic, or only an explanation?

    Section 2 derives a condition - the separation ratio of Eq. (5) - under
    which the group-level winner's curse is negligible, and the paper uses it
    to explain its null results.  An explanation that cannot be checked in
    advance is of no use to an analyst, so this tests whether the ratio
    actually predicts the size of the selection term, in two places where the
    answer can be checked:

    * across the real held-out deployment groups, where the ratio is measured
      from the stored matrices and the selection term is measured directly;
    * across the simulation design grid, where the ratio is set by design and
      the truth is known, so the relation can be seen without measurement
      error in the predictor.

    Rank correlations are reported with bootstrap intervals, together with the
    ratio above which the simulated selection term stays below one per cent of
    the loss, which is the number an analyst would use.
    """
    from scipy import stats as _st

    rng = np.random.default_rng(seed)
    rows = []
    sim_rho_lo = sim_rho_hi = regret_at_hi = float("nan")
    frac_real_above = float("nan")

    def _corr(x, y, label, n):
        x = np.asarray(x, float); y = np.asarray(y, float)
        ok = np.isfinite(x) & np.isfinite(y)
        x, y = x[ok], y[ok]
        if x.size < 6:
            return
        r = _st.spearmanr(x, y)
        boot = []
        for _ in range(4000):
            i = rng.integers(0, x.size, x.size)
            if np.all(x[i] == x[i][0]) or np.all(y[i] == y[i][0]):
                continue
            boot.append(_st.spearmanr(x[i], y[i]).statistic)
        lo, hi = (np.nanpercentile(boot, [2.5, 97.5]) if boot
                  else (np.nan, np.nan))
        rows.append({"source": label, "n": int(x.size),
                     "spearman_rho": float(r.statistic),
                     "p_value": float(r.pvalue),
                     "ci95_lo": float(lo), "ci95_hi": float(hi)})

    # --- real data: measured separation ratio against measured selection term
    sep_path = os.path.join(results_dir, "separation.csv")
    dec_path = os.path.join(results_dir, "decomposition.csv")
    if os.path.exists(sep_path) and os.path.exists(dec_path):
        sep = pd.read_csv(sep_path)
        dec = pd.read_csv(dec_path)
        if "tier" in dec.columns and (dec["tier"] == "primary").any():
            dec = dec[dec["tier"] == "primary"]
        dec = dec.copy()
        dec["select"] = dec["rand_selected_true_in"] - dec["cv_rand_min"]
        den = dec["median_out_all_candidates"].to_numpy(float)
        dec["select_pct"] = np.where(np.abs(den) > 1e-9,
                                     100.0 * dec["select"] / den, np.nan)
        key = ["dataset", "held_out_group"]
        # separation.csv is built from every stored run, so a (problem, group)
        # pair appears more than once: once for the main run and again for each
        # robustness variant and seed replicate that re-used the same problem.
        # Merging it as it stands would count the same deployment group several
        # times and overstate n. Collapse to one row per pair first; rows whose
        # key belongs to no primary problem (the robustness variants are stored
        # under library keys) then drop out of the inner join by themselves.
        sepu = (sep.groupby(key, as_index=False)
                   [["rho_corrected", "rho_pairwise", "argmin_agreement"]]
                   .mean())
        m = dec.merge(sepu, on=key, how="inner")
        if m.duplicated(key).any():                 # defensive: never silent
            raise SystemExit("the separation merge is not one-to-one")
        if len(m):
            _corr(m["rho_corrected"], m["select_pct"].abs(),
                  "real units: rho (noise-corrected) vs |selection term| (%)",
                  len(m))
            _corr(m["rho_pairwise"], m["select_pct"].abs(),
                  "real units: rho (pairwise) vs |selection term| (%)", len(m))
            _corr(m["argmin_agreement"], m["select_pct"].abs(),
                  "real units: argmin agreement vs |selection term| (%)",
                  len(m))

    # --- simulation: the ratio is a design variable, so the relation is clean
    sim_path = os.path.join(results_dir, "simulation.csv")
    if os.path.exists(sim_path):
        sim = pd.read_csv(sim_path)
        if "rule" in sim.columns:
            sim = sim[sim["rule"] == "cv_argmin"]
        need = {"G", "tau", "het", "regret_vs_best"}
        if need <= set(sim.columns) and len(sim):
            # The simulation's own separation ratio, from its design
            # parameters rather than from a column: the generator draws
            # mu_k ~ N(0, tau^2) and sigma_k = exp(U(-het, het)), so
            # sd_k(mu_k) = tau and mean_k(sigma_k) = sinh(het)/het, giving
            # rho = tau * sqrt(G) * het / sinh(het). The simulation's loss
            # scale is arbitrary, so regret is expressed relative to tau, the
            # spread of true candidate quality: a regret of 0.1 means the
            # argmin lands within a tenth of that spread of the best
            # candidate.
            het = sim["het"].to_numpy(float)
            mean_sigma = np.where(het > 0, np.sinh(het) / np.where(het > 0, het, 1.0), 1.0)
            sim = sim.assign(
                rho_sep=(sim["tau"].to_numpy(float)
                         * np.sqrt(sim["G"].to_numpy(float)) / mean_sigma),
                regret_rel=(sim["regret_vs_best"].to_numpy(float)
                            / sim["tau"].to_numpy(float)))
            g = (sim.groupby("config_id")
                    .agg(rho_sep=("rho_sep", "mean"),
                         regret_rel=("regret_rel", "mean")).reset_index())
            _corr(g["rho_sep"], g["regret_rel"],
                  "simulation: separation ratio vs regret of the argmin "
                  "(relative to the spread of candidate quality)", len(g))
            g = g[np.isfinite(g["rho_sep"])]
            if len(g):
                sim_rho_lo = float(g["rho_sep"].min())
                sim_rho_hi = float(g["rho_sep"].max())
                regret_at_hi = float(
                    g.loc[g["rho_sep"].idxmax(), "regret_rel"])
    real_lo = real_hi = float("nan")
    if os.path.exists(sep_path):
        sep = pd.read_csv(sep_path)
        sep = sep.groupby(["dataset", "held_out_group"], as_index=False)[
            ["rho_corrected"]].mean()
        v = sep["rho_corrected"].to_numpy(float)
        v = v[np.isfinite(v)]
        if v.size:
            real_lo, real_hi = float(v.min()), float(v.max())
            if np.isfinite(sim_rho_hi):
                frac_real_above = float(np.mean(v >= sim_rho_hi))

    # The comparison that matters is not a threshold but the two ranges. The
    # simulation was built to span the regime in which the group-level
    # winner's curse bites; if the measured ratios of real chemometric grids
    # sit above that regime, the null results are what the theory predicts
    # rather than an accident of these libraries.
    out = pd.DataFrame(rows)
    out["sim_rho_min"] = sim_rho_lo
    out["sim_rho_max"] = sim_rho_hi
    out["sim_relative_regret_at_max_rho"] = regret_at_hi
    out["real_rho_min"] = real_lo
    out["real_rho_max"] = real_hi
    out["fraction_of_real_units_above_sim_max"] = frac_real_above
    return out


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", ".."))
    ap.add_argument("--results", default=os.path.join(root, "results"))
    ap.add_argument("--analyses", nargs="+",
                    default=["alpha", "groups", "instability", "headroom",
                             "context", "separation", "power", "diagnostic"])
    args = ap.parse_args()

    if "alpha" in args.analyses:
        df = alpha_sweep(args.results)
        df.to_csv(os.path.join(args.results, "alpha_sweep.csv"), index=False)
        print(f"[posthoc] alpha_sweep.csv: {len(df)} rows")
        if len(df):
            print(df.groupby(["rule", "nominal"])["interval_covers"]
                    .mean().round(3).to_string())

    if "groups" in args.analyses:
        df = group_count_sweep(args.results)
        df.to_csv(os.path.join(args.results, "group_count_sweep.csv"),
                  index=False)
        print(f"[posthoc] group_count_sweep.csv: {len(df)} rows")
        if len(df):
            print(df.groupby(["rule", "G_sub"])[
                ["sigma_rank_selected", "regret"]].mean().round(3).to_string())

    if "instability" in args.analyses:
        df = instability_table(args.results)
        df.to_csv(os.path.join(args.results, "instability_rank.csv"),
                  index=False)
        print(f"[posthoc] instability_rank.csv: {len(df)} rows")
        if len(df):
            print(df.groupby("rule")[["sigma_rank_selected",
                                      "sigma_rank_tied", "n_tied"]]
                    .mean().round(3).to_string())
    if "headroom" in args.analyses:
        df = headroom(args.results)
        df.to_csv(os.path.join(args.results, "headroom.csv"), index=False)
        print(f"[posthoc] headroom.csv: {len(df)} rows")
        if len(df):
            cols = ["loss_cv_argmin", "loss_oracle_full",
                    "loss_oracle_split_half", "headroom_naive",
                    "headroom_attainable", "oracle_selection_luck"]
            print(df[cols].mean().round(4).to_string())
            print(df.groupby("dataset")[cols].mean().round(4).to_string())

    if "separation" in args.analyses:
        df = separation(args.results)
        df.to_csv(os.path.join(args.results, "separation.csv"), index=False)
        print(f"[posthoc] separation.csv: {len(df)} rows")
        if len(df):
            print(df[["rho_naive", "rho_corrected", "rho_pairwise",
                      "argmin_agreement"]].mean().round(3).to_string())

    if "context" in args.analyses:
        df = analytical_context(args.results)
        df.to_csv(os.path.join(args.results, "analytical_context.csv"),
                  index=False)
        print(f"[posthoc] analytical_context.csv: {len(df)} rows")
        if len(df):
            print(df.groupby("problem")[["loss_cv_argmin", "rpd",
                                         "loss_vs_constant_predictor"]]
                    .mean().round(3).to_string())

    if "power" in args.analyses:
        df = power_analysis(args.results)
        df.to_csv(os.path.join(args.results, "power_analysis.csv"), index=False)
        print(f"[posthoc] power_analysis.csv: {len(df)} rows")

    if "diagnostic" in args.analyses:
        df = diagnostic(args.results)
        df.to_csv(os.path.join(args.results, "diagnostic.csv"), index=False)
        print(f"[posthoc] diagnostic.csv: {len(df)} rows")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())



def group_count_summary(results_dir: str) -> pd.DataFrame:
    """Summarise the group-count sweep without pooling incommensurable units.

    The sweep itself is honest, but a mean taken over its rows is not. Two
    things make a pooled mean misleading. First, the problems do not reach the
    same group counts: every problem supports G = 3, while only the ten-batch
    gas-sensor array supports G = 9, so a pooled figure at G = 9 is one
    problem and a pooled figure at G = 3 is eleven. A difference between the
    two is then mostly a change of which problems are averaged. Second, the
    problems are on different scales - a clay content modelled in g/kg has a
    loss of order 100 while every other problem's is of order 0.1 - so even at
    one group count the mean is close to a clay statistic.

    This summary therefore works within each problem. For every problem it
    takes the smallest and the largest group count that problem supports, and
    expresses the deployment loss and the optimism at each as a percentage of
    that problem's own loss under current practice at its largest group count.
    The per-problem rows are what the manuscript reports; the median across
    problems is given as a row with dataset "median", computed only over
    problems that span at least three group counts.
    """
    path = os.path.join(results_dir, "group_count_sweep.csv")
    df = pd.read_csv(path)
    ref_rule = "cv_argmin"
    rows = []
    for ds, sub in df.groupby("dataset"):
        gs = sorted(sub["G_sub"].unique())
        if len(gs) < 2:
            continue
        lo, hi = gs[0], gs[-1]
        at_hi = sub[(sub["G_sub"] == hi) & (sub["rule"] == ref_rule)]
        scale = float(at_hi["true_new_group_loss"].mean())
        if not np.isfinite(scale) or scale <= 0:
            continue
        rec = {"dataset": ds, "n_group_counts": len(gs),
               "G_min": int(lo), "G_max": int(hi), "loss_scale_at_G_max": scale}
        for tag, g in (("min", lo), ("max", hi)):
            a = sub[(sub["G_sub"] == g) & (sub["rule"] == ref_rule)]
            rec[f"loss_pct_at_G_{tag}"] = 100.0 * float(
                a["true_new_group_loss"].mean()) / scale
            rec[f"optimism_pct_at_G_{tag}"] = 100.0 * float(
                a["optimism"].mean()) / scale
            rec[f"instability_at_G_{tag}"] = float(
                a["sigma_rank_selected"].mean())
            b = sub[(sub["G_sub"] == g) & (sub["rule"] == "geb_select")]
            rec[f"geb_loss_pct_at_G_{tag}"] = (
                100.0 * float(b["true_new_group_loss"].mean()) / scale
                if len(b) else float("nan"))
        rows.append(rec)
    out = pd.DataFrame(rows).sort_values("dataset")
    spanning = out[out["n_group_counts"] >= 3]
    if len(spanning):
        med = {"dataset": "median", "n_group_counts": len(spanning),
               "G_min": int(spanning["G_min"].min()),
               "G_max": int(spanning["G_max"].max()),
               "loss_scale_at_G_max": float("nan")}
        for c in out.columns:
            if c.endswith(("_at_G_min", "_at_G_max")):
                med[c] = float(spanning[c].median())
        out = pd.concat([out, pd.DataFrame([med])], ignore_index=True)
    return out
