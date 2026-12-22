"""Statistical analysis of the experimental outputs.

Design-driven choices, stated once here and reported in the manuscript:

* The **unit of analysis** is one held-out deployment group of one dataset
  (n = 29 across the four benchmarks).  Rules are compared on the *same* units,
  so all comparisons are **paired**.
* Paired differences of losses across heterogeneous datasets are not normal and
  not on a common scale, so the primary test is the **Wilcoxon signed-rank**
  test on paired differences, with the **matched-pairs rank-biserial
  correlation** as effect size and a BCa-free percentile **bootstrap** over
  units for interval estimates.
* Because every rule is compared with the proposed one, the family of
  comparisons is corrected with **Holm-Bonferroni**.
* Interval coverage is a binomial proportion; **Wilson** intervals are used.
* An omnibus **Friedman** test across rules precedes pairwise testing.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from scipy import stats

ALPHA = 0.05
PROPOSED = "geb_select"


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------

def wilson(k: int, n: int, alpha: float = ALPHA):
    if n == 0:
        return (float("nan"), float("nan"))
    z = stats.norm.ppf(1 - alpha / 2)
    p = k / n
    d = 1 + z ** 2 / n
    c = p + z ** 2 / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2))
    return float((c - h) / d), float((c + h) / d)


def boot_ci(x, n_boot: int = 20000, alpha: float = ALPHA, seed: int = 7,
            stat=np.mean):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size < 2:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    bs = stat(rng.choice(x, (n_boot, x.size), replace=True), axis=1)
    lo, hi = np.quantile(bs, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def rank_biserial(diff) -> float:
    """Matched-pairs rank-biserial correlation (Wilcoxon effect size)."""
    d = np.asarray(diff, dtype=float)
    d = d[np.isfinite(d) & (d != 0)]
    if d.size == 0:
        return float("nan")
    r = stats.rankdata(np.abs(d))
    return float((r[d > 0].sum() - r[d < 0].sum()) / r.sum())


def holm(pvals: Dict[str, float]) -> Dict[str, float]:
    items = sorted(pvals.items(), key=lambda t: (np.inf if not np.isfinite(t[1])
                                                 else t[1]))
    m = len(items)
    out, prev = {}, 0.0
    for i, (k, p) in enumerate(items):
        adj = min(1.0, max(prev, (m - i) * p)) if np.isfinite(p) else float("nan")
        out[k] = adj
        if np.isfinite(adj):
            prev = adj
    return out


def paired_test(a, b, label_a: str, label_b: str) -> Dict:
    """Wilcoxon signed-rank on paired differences a - b."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    ok = np.isfinite(a) & np.isfinite(b)
    d = a[ok] - b[ok]
    res = {
        "a": label_a, "b": label_b, "n_pairs": int(ok.sum()),
        "mean_diff": float(np.mean(d)) if d.size else float("nan"),
        "median_diff": float(np.median(d)) if d.size else float("nan"),
        "n_a_better": int(np.sum(d < 0)), "n_b_better": int(np.sum(d > 0)),
        "n_ties": int(np.sum(d == 0)),
        "effect_size_rank_biserial": rank_biserial(d),
    }
    res["mean_diff_ci95"] = boot_ci(d)
    if d.size >= 6 and np.any(d != 0):
        try:
            w = stats.wilcoxon(d, zero_method="wilcox", alternative="two-sided",
                               mode="auto" if d.size < 26 else "approx")
            res["wilcoxon_stat"], res["p_value"] = float(w.statistic), float(w.pvalue)
        except Exception as exc:
            res["p_value"] = float("nan")
            res["error"] = repr(exc)[:120]
    else:
        res["p_value"] = float("nan")
        res["note"] = "too few non-zero paired differences for a signed-rank test"
    return res


# --------------------------------------------------------------------------
# experiment-specific analyses
# --------------------------------------------------------------------------

def analyse_rules(df: pd.DataFrame) -> Dict:
    """E1/E4/E5: optimism, deployment loss and interval coverage per rule."""
    out: Dict[str, object] = {}
    piv_true = df.pivot_table(index=["dataset", "held_out_group"],
                              columns="rule", values="true_new_group_loss")
    piv_opt = df.pivot_table(index=["dataset", "held_out_group"],
                             columns="rule", values="optimism")
    out["n_units"] = int(piv_true.shape[0])

    per_rule = {}
    for r in sorted(df["rule"].unique()):
        sub = df[df["rule"] == r]
        opt = sub["optimism"].to_numpy(dtype=float)
        tru = sub["true_new_group_loss"].to_numpy(dtype=float)
        cov = sub["interval_covers"].dropna()
        d = {
            "n": int(len(sub)),
            "mean_optimism": float(np.nanmean(opt)),
            "mean_optimism_ci95": boot_ci(opt),
            "median_optimism": float(np.nanmedian(opt)),
            "mean_true_loss": float(np.nanmean(tru)),
            "mean_true_loss_ci95": boot_ci(tru),
            "frac_optimistic": float(np.nanmean(opt > 0)),
        }
        # one-sample test that optimism is centred on zero
        o = opt[np.isfinite(opt)]
        if o.size >= 6 and np.any(o != 0):
            d["p_optimism_ne_0"] = float(
                stats.wilcoxon(o, alternative="two-sided").pvalue)
        if len(cov):
            k = int(cov.astype(bool).sum())
            d["coverage"] = float(k / len(cov))
            d["coverage_n"] = int(len(cov))
            d["coverage_ci95"] = wilson(k, len(cov))
            d["mean_interval_width"] = float(
                sub["interval_width"].dropna().mean())
        per_rule[r] = d
    out["per_rule"] = per_rule

    # omnibus across the main rules on deployment loss
    main = [c for c in piv_true.columns if c in
            ("cv_argmin", "one_se", "tt_correct", "bbc_sample", "bbc_group",
             "nested_logo", "geb_select")]
    sub = piv_true[main].dropna()
    if sub.shape[0] >= 5 and len(main) >= 3:
        fr = stats.friedmanchisquare(*[sub[c].to_numpy() for c in main])
        out["friedman_true_loss"] = {
            "rules": main, "n": int(sub.shape[0]),
            "statistic": float(fr.statistic), "p_value": float(fr.pvalue),
            "mean_ranks": {c: float(v) for c, v in
                           zip(main, stats.rankdata(sub[main].to_numpy(), axis=1).mean(axis=0))},
        }

    # pairwise against the proposed rule
    for key, piv in (("true_loss", piv_true), ("optimism", piv_opt)):
        comps, pv = {}, {}
        if PROPOSED in piv.columns:
            for c in piv.columns:
                if c == PROPOSED:
                    continue
                t = paired_test(piv[c], piv[PROPOSED], c, PROPOSED)
                comps[c] = t
                pv[c] = t.get("p_value", float("nan"))
            adj = holm(pv)
            for c in comps:
                comps[c]["p_holm"] = adj[c]
        out[f"pairwise_vs_proposed_{key}"] = comps

    # per-dataset breakdown
    out["per_dataset"] = {}
    for dsk, g in df.groupby("dataset"):
        out["per_dataset"][dsk] = {
            r: {"mean_true_loss": float(np.nanmean(gg["true_new_group_loss"])),
                "mean_optimism": float(np.nanmean(gg["optimism"])),
                "n": int(len(gg))}
            for r, gg in g.groupby("rule")}
    return out


def analyse_decomposition(dec: pd.DataFrame) -> Dict:
    """E2/E3: optimism decomposition and the selection x shift interaction."""
    out: Dict[str, object] = {}
    d = dec.copy()

    # Sign convention: positive = over-optimistic (truth is worse than the
    # reported figure).  The three components satisfy the exact identity
    #   total = selection bias + shift penalty (average) + interaction.
    d["total_optimism_randcv"] = d["rand_selected_true_out"] - d["cv_rand_min"]
    d["total_optimism_logocv"] = d["logo_selected_true_out"] - d["cv_logo_min"]
    # within-distribution selection bias
    d["select_bias_randcv"] = d["rand_selected_true_in"] - d["cv_rand_min"]
    d["select_bias_logocv"] = d["logo_selected_true_in"] - d["cv_logo_min"]
    # shift penalty of the selected pipeline vs the average candidate
    d["interaction_randcv"] = d["shift_rand_selected"] - d["mean_shift_all_candidates"]
    d["interaction_logocv"] = d["shift_logo_selected"] - d["mean_shift_all_candidates"]
    # numerical check of the decomposition identity
    for tag in ("randcv", "logocv"):
        recon = (d[f"select_bias_{tag}"] + d["mean_shift_all_candidates"]
                 + d[f"interaction_{tag}"])
        out[f"identity_max_abs_error_{tag}"] = float(
            np.nanmax(np.abs(recon - d[f"total_optimism_{tag}"])))

    for col in ["total_optimism_randcv", "total_optimism_logocv",
                "select_bias_randcv", "select_bias_logocv",
                "mean_shift_all_candidates", "shift_rand_selected",
                "shift_logo_selected", "interaction_randcv",
                "interaction_logocv", "k_eff",
                "rand_selected_out_rank", "logo_selected_out_rank"]:
        v = d[col].to_numpy(dtype=float)
        rec = {"mean": float(np.nanmean(v)), "median": float(np.nanmedian(v)),
               "ci95": boot_ci(v), "n": int(np.isfinite(v).sum())}
        vv = v[np.isfinite(v)]
        if vv.size >= 6 and np.any(vv != 0):
            rec["p_ne_0"] = float(stats.wilcoxon(vv, alternative="two-sided").pvalue)
        out[col] = rec

    # is the selected pipeline more shift-fragile than the average candidate?
    for tag in ("randcv", "logocv"):
        v = d[f"interaction_{tag}"].to_numpy(dtype=float)
        vv = v[np.isfinite(v)]
        out[f"interaction_test_{tag}"] = {
            "n": int(vv.size),
            "n_positive": int(np.sum(vv > 0)),
            "sign_test_p": float(stats.binomtest(int(np.sum(vv > 0)), vv.size,
                                                 0.5).pvalue) if vv.size else float("nan"),
            "wilcoxon_p": float(stats.wilcoxon(vv, alternative="greater").pvalue)
            if vv.size >= 6 and np.any(vv != 0) else float("nan"),
            "effect_size_rank_biserial": rank_biserial(vv),
            "mean": float(np.mean(vv)) if vv.size else float("nan"),
            "ci95": boot_ci(vv),
        }

    # random-CV vs group-CV estimates of deployment loss (paired)
    out["randcv_vs_logocv_optimism"] = paired_test(
        d["total_optimism_randcv"], d["total_optimism_logocv"],
        "random_cv", "group_cv")

    out["per_dataset"] = {}
    for dsk, g in d.groupby("dataset"):
        out["per_dataset"][dsk] = {
            c: float(np.nanmean(g[c])) for c in
            ["total_optimism_randcv", "total_optimism_logocv",
             "select_bias_randcv", "mean_shift_all_candidates",
             "interaction_randcv", "interaction_logocv", "k_eff"]}
    d.to_csv(os.path.join(os.environ.get("RESULTS_DIR", "."),
                          "decomposition_derived.csv"), index=False)
    return out


def analyse_simulation(sim: pd.DataFrame) -> Dict:
    """E6: does the mechanism behave as the model predicts?"""
    out: Dict[str, object] = {}
    grp = sim.groupby(["config_id", "G", "K", "rho", "het", "tau", "rule"])
    agg = grp.agg(
        regret=("regret_vs_best", "mean"),
        sigma_rank=("sigma_rank_selected", "mean"),
        optimism=("optimism_vs_expected", "mean"),
        coverage=("interval_covers_one_group", "mean"),
        width=("interval_width", "mean"),
        n=("rep", "count"),
    ).reset_index()
    out["by_config"] = json.loads(agg.to_json(orient="records"))

    # headline: mean sigma-rank of the selected candidate (0.5 = no preference)
    head = {}
    for r, g in sim.groupby("rule"):
        sr = g["sigma_rank_selected"].to_numpy(dtype=float)
        head[r] = {
            "mean_sigma_rank_selected": float(np.nanmean(sr)),
            "ci95": boot_ci(sr, n_boot=5000),
            "mean_regret": float(np.nanmean(g["regret_vs_best"])),
            "regret_ci95": boot_ci(g["regret_vs_best"].to_numpy(dtype=float),
                                   n_boot=5000),
            "mean_optimism": float(np.nanmean(g["optimism_vs_expected"])),
            "coverage": (float(np.nanmean(g["interval_covers_one_group"].dropna()))
                         if g["interval_covers_one_group"].notna().any() else None),
            "n": int(len(g)),
        }
    out["headline"] = head

    # G-sweep at the default configuration
    base = sim[(sim["K"] == 240) & (sim["rho"] == 0.6) & (sim["het"] == 0.7)
               & (sim["tau"] == 0.30)]
    out["G_sweep"] = json.loads(
        base.groupby(["G", "rule"]).agg(
            regret=("regret_vs_best", "mean"),
            sigma_rank=("sigma_rank_selected", "mean"),
            coverage=("interval_covers_one_group", "mean"),
            optimism=("optimism_vs_expected", "mean"),
        ).reset_index().to_json(orient="records"))
    return out


def run_all_statistics(results_dir: str) -> Dict:
    os.environ["RESULTS_DIR"] = results_dir
    stats_out: Dict[str, object] = {"alpha": ALPHA, "proposed_rule": PROPOSED}

    p = os.path.join(results_dir, "raw_results.csv")
    if os.path.exists(p):
        df = pd.read_csv(p)
        stats_out["rules"] = analyse_rules(df)
    p = os.path.join(results_dir, "decomposition.csv")
    if os.path.exists(p):
        stats_out["decomposition"] = analyse_decomposition(pd.read_csv(p))
    p = os.path.join(results_dir, "simulation.csv")
    if os.path.exists(p):
        stats_out["simulation"] = analyse_simulation(pd.read_csv(p))
    p = os.path.join(results_dir, "seed_replicates.csv")
    if os.path.exists(p):
        sr = pd.read_csv(p)
        stats_out["seed_replicates"] = {
            "per_seed": json.loads(sr.groupby(["dataset", "seed", "rule"]).agg(
                mean_true=("true_new_group_loss", "mean"),
                mean_optimism=("optimism", "mean"),
            ).reset_index().to_json(orient="records")),
            "across_seed_sd": json.loads(
                sr.groupby(["dataset", "seed", "rule"])["true_new_group_loss"]
                .mean().reset_index().groupby(["dataset", "rule"])
                ["true_new_group_loss"].agg(["mean", "std", "count"])
                .reset_index().to_json(orient="records")),
        }

    with open(os.path.join(results_dir, "statistics.json"), "w") as fh:
        json.dump(stats_out, fh, indent=2, default=str)
    print(f"[stats] wrote {os.path.join(results_dir, 'statistics.json')}")
    return stats_out
