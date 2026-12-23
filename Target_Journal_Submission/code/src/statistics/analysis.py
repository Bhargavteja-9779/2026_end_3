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
* Because every rule is compared with current practice, the family of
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
# Every rule is compared against what analysts do now, so that the question
# answered is "does anything beat current practice?" rather than "is our
# favourite rule best?".
REFERENCE = "cv_argmin"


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


def cluster_boot_ci(x, clusters, n_boot: int = 20000, alpha: float = ALPHA,
                    seed: int = 7):
    """Percentile bootstrap that resamples whole clusters, not observations.

    Needed where several prediction problems share the same spectra: treating
    their deployment groups as independent replicates would understate the
    uncertainty, so entire spectral libraries are resampled instead.
    """
    x = np.asarray(x, dtype=float)
    cl = np.asarray(clusters)
    ok = np.isfinite(x)
    x, cl = x[ok], cl[ok]
    uniq = np.unique(cl)
    if len(uniq) < 2 or x.size < 2:
        return (float("nan"), float("nan"))
    groups = [x[cl == u] for u in uniq]
    rng = np.random.default_rng(seed)
    bs = np.empty(n_boot)
    for i in range(n_boot):
        pick = rng.integers(0, len(groups), len(groups))
        bs[i] = np.mean(np.concatenate([groups[j] for j in pick]))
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

    # A non-significant p-value is not evidence of equivalence.  Report the
    # bound instead: the largest advantage either rule could plausibly have,
    # expressed both in loss units and relative to the reference rule's level.
    if d.size:
        lo, hi = res["mean_diff_ci95"]
        res["equivalence_bound_abs"] = float(max(abs(lo), abs(hi)))
        base = float(np.mean(b[ok]))
        res["equivalence_bound_pct_of_reference"] = (
            float(100.0 * res["equivalence_bound_abs"] / base)
            if base > 0 else float("nan"))
        res["n_changed_selection"] = int(np.sum(d != 0))
        res["frac_changed_selection"] = float(np.mean(d != 0))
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

    # Omnibus across the rules, on deployment loss.
    #
    # Rules that correct the reported number without re-ranking candidates
    # select exactly what the argmin selects, so their deployment-loss column is
    # identical to it.  Including such duplicates in a Friedman test adds
    # perfectly tied columns, which distorts the statistic and tests nothing:
    # the omnibus is therefore run over the rules that can differ, and which
    # columns were dropped as identical is recorded.
    # The reference rule is always kept, whatever the column order, so that the
    # omnibus is a test among rules that includes current practice rather than
    # an arbitrary one of its duplicates.
    ordered = ([REFERENCE] if REFERENCE in piv_true.columns else []) + [
        c for c in piv_true.columns if c not in (REFERENCE, "oracle")]
    main, duplicates = [], []
    for c in ordered:
        same = [m for m in main
                if np.allclose(piv_true[c].to_numpy(dtype=float),
                               piv_true[m].to_numpy(dtype=float),
                               rtol=0, atol=0, equal_nan=True)]
        (duplicates if same else main).append(c)
    out["omnibus_duplicate_rules"] = duplicates
    sub = piv_true[main].dropna()
    if sub.shape[0] >= 5 and len(main) >= 3:
        fr = stats.friedmanchisquare(*[sub[c].to_numpy() for c in main])
        out["friedman_true_loss"] = {
            "rules": main, "n": int(sub.shape[0]),
            "statistic": float(fr.statistic), "p_value": float(fr.pvalue),
            "mean_ranks": {c: float(v) for c, v in
                           zip(main, stats.rankdata(sub[main].to_numpy(), axis=1).mean(axis=0))},
        }

    # pairwise against current practice
    for key, piv in (("true_loss", piv_true), ("optimism", piv_opt)):
        comps, pv = {}, {}
        if REFERENCE in piv.columns:
            for c in piv.columns:
                if c == REFERENCE:
                    continue
                t = paired_test(piv[c], piv[REFERENCE], c, REFERENCE)
                comps[c] = t
                pv[c] = t.get("p_value", float("nan"))
            adj = holm(pv)
            for c in comps:
                comps[c]["p_holm"] = adj[c]
        out[f"pairwise_vs_reference_{key}"] = comps

    # per-dataset breakdown
    out["per_dataset"] = {}
    for dsk, g in df.groupby("dataset"):
        out["per_dataset"][dsk] = {
            r: {"mean_true_loss": float(np.nanmean(gg["true_new_group_loss"])),
                "mean_optimism": float(np.nanmean(gg["optimism"])),
                "n": int(len(gg))}
            for r, gg in g.groupby("rule")}
    return out


def analyse_decomposition(dec: pd.DataFrame, agg_tier: str = "primary") -> Dict:
    """E2/E3: optimism decomposition and the selection x shift interaction.

    Aggregates are taken over the primary tier only, for the same reason the
    rule comparison is: one prediction problem per spectral library, so no
    sample contributes to two units.  There is a second reason here.  Losses
    are in the units of their problem, and the secondary tier includes clay
    content in g/kg, whose RMSE is of order 100 while every other problem's is
    of order 0.1.  A mean taken in raw loss units over all problems is then
    simply a report about clay.  Per-problem figures, which are unit-safe, are
    computed over every problem; so are the scale-free percentages, but they
    are reported against the primary tier for consistency with everything else.
    """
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

    # Scale-free versions.  RMSE in log10 units and 1 - balanced accuracy are
    # not commensurable, so an average over problems taken in raw loss units is
    # dominated by whichever problem has the largest scale.  Each component is
    # therefore also expressed as a percentage of the MEDIAN candidate's loss on
    # the held-out group.  That denominator is chosen deliberately: it does not
    # depend on which candidate a rule selected, it is bounded away from zero on
    # every unit here (unlike the selected candidate's loss, which is exactly
    # zero wherever a classification group is solved perfectly), and because it
    # is the same denominator for every term the three percentage components
    # still sum exactly to the percentage total.
    # K_eff is the participation ratio of the eigenvalues of a candidate
    # correlation matrix estimated from G group-wise observations, so it is
    # bounded above by G - 1 whatever the number of candidates.  Reporting the
    # bound alongside the estimate keeps a reader from reading a small K_eff as
    # evidence of correlation alone when part of it is structural.
    if "n_inner_groups" in d.columns:
        d["k_eff_bound"] = d["n_inner_groups"].astype(float) - 1.0
        out["k_eff_bound_mean"] = float(np.nanmean(d["k_eff_bound"]))
        out["k_eff_below_bound_on_every_unit"] = bool(
            np.all(d["k_eff"].to_numpy(dtype=float)
                   <= d["k_eff_bound"].to_numpy(dtype=float) + 1e-9))
        with np.errstate(divide="ignore", invalid="ignore"):
            frac = (d["k_eff"].to_numpy(dtype=float)
                    / d["k_eff_bound"].to_numpy(dtype=float))
        frac = frac[np.isfinite(frac)]
        out["k_eff_fraction_of_bound_mean"] = (float(frac.mean())
                                               if frac.size else float("nan"))

    _REL = ["total_optimism_randcv", "select_bias_randcv",
            "mean_shift_all_candidates", "interaction_randcv",
            "total_optimism_logocv", "select_bias_logocv",
            "interaction_logocv"]
    den = d["median_out_all_candidates"].to_numpy(dtype=float)
    out["n_units_no_relative_scale"] = int(np.sum(~(np.abs(den) > 1e-9)))
    for col in _REL:
        num = d[col].to_numpy(dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            rel = 100.0 * num / den
        rel[~np.isfinite(rel)] = np.nan
        rel[np.abs(den) < 1e-9] = np.nan
        d[col + "_pct"] = rel

    if agg_tier and "tier" in d.columns and (d["tier"] == agg_tier).any():
        d_agg = d[d["tier"] == agg_tier]
    else:
        d_agg = d
    out["aggregate_tier"] = (agg_tier if d_agg is not d else "all")
    out["n_units_aggregated"] = int(len(d_agg))
    out["n_units_all_problems"] = int(len(d))
    # How many of the AGGREGATED units have no usable relative scale, which is
    # what the manuscript reports; the earlier count was over every problem.
    _den_agg = d_agg["median_out_all_candidates"].to_numpy(dtype=float)
    out["n_units_no_relative_scale"] = int(np.sum(~(np.abs(_den_agg) > 1e-9)))

    for col in ["total_optimism_randcv", "total_optimism_logocv",
                "select_bias_randcv", "select_bias_logocv",
                "mean_shift_all_candidates", "shift_rand_selected",
                "shift_logo_selected", "interaction_randcv",
                "interaction_logocv", "k_eff",
                "rand_selected_out_rank", "logo_selected_out_rank"] + [
                c + "_pct" for c in _REL]:
        v = d_agg[col].to_numpy(dtype=float)
        rec = {"mean": float(np.nanmean(v)), "median": float(np.nanmedian(v)),
               "ci95": boot_ci(v), "n": int(np.isfinite(v).sum())}
        vv = v[np.isfinite(v)]
        if vv.size >= 6 and np.any(vv != 0):
            rec["p_ne_0"] = float(stats.wilcoxon(vv, alternative="two-sided").pvalue)
        out[col] = rec

    # is the selected pipeline more shift-fragile than the average candidate?
    for tag in ("randcv", "logocv"):
        v = d_agg[f"interaction_{tag}"].to_numpy(dtype=float)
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
        d_agg["total_optimism_randcv"], d_agg["total_optimism_logocv"],
        "random_cv", "group_cv")

    # Leave-one-problem-out on the scale-free terms. A ratio to the median
    # candidate's loss is unstable where that loss is near zero, which happens
    # on the SERS problem because most spectrometers are classified almost
    # perfectly. Dropping each problem in turn shows whether the ordering of
    # the two mechanisms depends on any single one.
    out["relative_leave_one_problem_out"] = {}
    for drop in sorted(d_agg["dataset"].unique()):
        sub = d_agg[d_agg["dataset"] != drop]
        rec = {"n_units": int(len(sub))}
        for col in ("select_bias_randcv_pct", "mean_shift_all_candidates_pct",
                    "total_optimism_randcv_pct"):
            v = sub[col].to_numpy(dtype=float)
            v = v[np.isfinite(v)]
            rec[col] = {"mean": float(v.mean()) if v.size else float("nan"),
                        "median": float(np.median(v)) if v.size else float("nan")}
        rec["shift_exceeds_selection"] = bool(
            rec["mean_shift_all_candidates_pct"]["mean"]
            > rec["select_bias_randcv_pct"]["mean"])
        out["relative_leave_one_problem_out"][drop] = rec
    out["shift_exceeds_selection_without_any_one_problem"] = bool(all(
        r["shift_exceeds_selection"]
        for r in out["relative_leave_one_problem_out"].values()))

    out["per_dataset"] = {}
    for dsk, g in d.groupby("dataset"):
        out["per_dataset"][dsk] = {
            c: float(np.nanmean(g[c])) for c in
            ["total_optimism_randcv", "total_optimism_logocv",
             "select_bias_randcv", "mean_shift_all_candidates",
             "interaction_randcv", "interaction_logocv", "k_eff",
             "total_optimism_randcv_pct", "total_optimism_logocv_pct",
             "select_bias_randcv_pct", "mean_shift_all_candidates_pct"]}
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


def _cluster_cis(df: pd.DataFrame, reference: str) -> Dict:
    """Library-clustered intervals for each rule's advantage over practice."""
    piv = df.pivot_table(index=["library", "dataset", "held_out_group"],
                         columns="rule", values="true_new_group_loss")
    if reference not in piv.columns:
        return {}
    libs = piv.index.get_level_values("library").to_numpy()
    out = {}
    for c in piv.columns:
        if c == reference:
            continue
        d = (piv[reference] - piv[c]).to_numpy(dtype=float)
        lo, hi = cluster_boot_ci(d, libs, n_boot=5000)
        out[c] = {
            "mean_gain_over_reference": float(np.nanmean(d)),
            "cluster_ci95": [lo, hi],
            "n_units": int(np.isfinite(d).sum()),
            "n_libraries": int(len(np.unique(libs))),
            "n_changed_selection": int(np.nansum(d != 0)),
        }
    return out


def run_all_statistics(results_dir: str) -> Dict:
    os.environ["RESULTS_DIR"] = results_dir
    stats_out: Dict[str, object] = {"alpha": ALPHA, "reference_rule": REFERENCE}

    p = os.path.join(results_dir, "raw_results.csv")
    if os.path.exists(p):
        df = pd.read_csv(p)
        # Primary analysis: one prediction problem per spectral library, so no
        # sample contributes to two units.  Secondary analysis: every problem,
        # with library-level cluster bootstrap intervals.
        if "tier" in df.columns and (df["tier"] == "primary").any():
            prim = df[df["tier"] == "primary"]
            stats_out["rules"] = analyse_rules(prim)
            # Held-out groups from one spectral library are not independent:
            # their training sets overlap heavily, so unit-level intervals
            # understate the uncertainty.  Library-clustered intervals are
            # therefore reported for the primary tier as well, with the caveat
            # that four clusters give them very little resolution.
            if "library" in prim.columns:
                stats_out["rules"]["cluster_ci"] = _cluster_cis(prim, REFERENCE)
            if (df["tier"] != "primary").any():
                stats_out["rules_secondary"] = analyse_rules(df)
                stats_out["rules_secondary"]["cluster_ci"] = \
                    _cluster_cis(df, REFERENCE)
        else:
            stats_out["rules"] = analyse_rules(df)
    p = os.path.join(results_dir, "decomposition.csv")
    if os.path.exists(p):
        dec_all = pd.read_csv(p)
        stats_out["decomposition"] = analyse_decomposition(dec_all)
        if "tier" in dec_all.columns and (dec_all["tier"] != "primary").any():
            stats_out["decomposition_all_problems"] = analyse_decomposition(
                dec_all, agg_tier="")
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
