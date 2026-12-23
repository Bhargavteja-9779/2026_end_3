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


def _load(results_dir: str, seed_only: int | None = 20260101):
    """Yield (meta, outer_record, sample_loss or None) for every stored run."""
    logs = os.path.join(results_dir, "experiment_logs")
    for path in sorted(glob.glob(os.path.join(logs, "raw_*.json"))):
        with open(path) as fh:
            blob = json.load(fh)
        if seed_only is not None and int(blob["seed"]) != seed_only:
            continue
        stem = os.path.basename(path)[len("raw_"):-len(".json")]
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
    return pd.DataFrame(rows)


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


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", ".."))
    ap.add_argument("--results", default=os.path.join(root, "results"))
    ap.add_argument("--analyses", nargs="+",
                    default=["alpha", "groups", "instability",
                             "headroom", "context", "separation"])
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

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

