"""Extract every number quoted in the manuscript from the result files.

The manuscript builder may only use values returned by :func:`collect`.  If a
value is missing the builder raises instead of inventing one, which is what
keeps the text and the experiments in agreement.
"""
from __future__ import annotations

import json
import os
from typing import Dict

import numpy as np
import pandas as pd


def _fmt(x, nd=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    out = f"{x:.{nd}f}"
    # "-0.0000" is a rounding artefact, not a negative quantity
    if out.lstrip("-").strip("0.") == "":
        out = out.lstrip("-")
    return out


def _p(p):
    """Format a p-value for a manuscript."""
    if p is None or not np.isfinite(p):
        return "n/a"
    if p < 1e-4:
        return "< 0.0001"
    if p < 0.001:
        return f"= {p:.1e}"
    return f"= {p:.3f}"


def boot(x, n_boot: int = 10000, seed: int = 7):
    """Percentile bootstrap interval for a mean (presentation only)."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size < 2:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    bs = rng.choice(x, (n_boot, x.size), replace=True).mean(axis=1)
    return tuple(float(v) for v in np.quantile(bs, [0.025, 0.975]))


def wilson_ci(k: int, n: int, z: float = 1.959963985):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return float((c - h) / d), float((c + h) / d)


def _neg(v):
    """Negate a value that may be missing, keeping None as None."""
    try:
        return -float(v)
    except (TypeError, ValueError):
        return None


def collect(results_dir: str) -> Dict[str, object]:
    V: Dict[str, object] = {}
    with open(os.path.join(results_dir, "statistics.json")) as fh:
        st = json.load(fh)
    V["_stats"] = st
    with open(os.path.join(results_dir, "environment.json")) as fh:
        V["env"] = json.load(fh)
    with open(os.path.join(results_dir, "dataset_inventory.json")) as fh:
        V["inv"] = json.load(fh)

    df = pd.read_csv(os.path.join(results_dir, "raw_results.csv"))
    dec = pd.read_csv(os.path.join(results_dir, "decomposition.csv"))
    V["_df"], V["_dec"] = df, dec

    V["n_units"] = int(st["rules"]["n_units"])
    V["n_datasets"] = int(df["dataset"].nunique())
    # Grid sizes by task, not by a hard-coded dataset name: the stored keys are
    # problem keys (austrian_SOC, quebec_pH, ...) when the secondary tier runs
    # and library keys when it does not.
    meta_path = os.path.join(results_dir, "problem_meta.json")
    meta = {}
    if os.path.exists(meta_path):
        with open(meta_path) as fh:
            meta = json.load(fh)
    # the number of independent libraries behind the primary tier, from the
    # run's own metadata rather than a constant in the prose
    libs = {m.get("library") for k, m in meta.items()
            if m.get("tier") == "primary" and k in set(df["dataset"].unique())}
    libs.discard(None)
    if not libs:
        libs = set(df["dataset"].unique())
    V["n_libraries"] = len(libs)
    clf_libs = {"gas_drift", "sers_devices"}
    clf_keys = {k for k, m in meta.items() if m.get("library") in clf_libs}
    clf_keys |= {k for k in df["dataset"].unique() if k in clf_libs}
    reg = df[~df["dataset"].isin(clf_keys)]["n_candidates"]
    clf = df[df["dataset"].isin(clf_keys)]["n_candidates"]
    if not len(reg) or not len(clf):
        raise SystemExit("the results contain no regression or no "
                         "classification problem; the candidate-grid sizes "
                         "cannot be reported")
    V["n_candidates_reg"] = int(reg.max())
    V["n_candidates_clf"] = int(clf.max())

    # ---- per rule
    pr = st["rules"]["per_rule"]
    V["rule"] = {}
    for r, d in pr.items():
        V["rule"][r] = {
            "loss": _fmt(d["mean_true_loss"], 4),
            "loss_ci": f"[{_fmt(d['mean_true_loss_ci95'][0], 4)}, {_fmt(d['mean_true_loss_ci95'][1], 4)}]",
            "opt": _fmt(d["mean_optimism"], 4),
            "opt_ci": f"[{_fmt(d['mean_optimism_ci95'][0], 4)}, {_fmt(d['mean_optimism_ci95'][1], 4)}]",
            "opt_raw": d["mean_optimism"],
            "loss_raw": d["mean_true_loss"],
            "frac_opt_pct": f"{100 * d['frac_optimistic']:.0f}",
            "cov": (_fmt(d["coverage"], 2) if "coverage" in d else "n/a"),
            "cov_ci": (f"[{_fmt(d['coverage_ci95'][0], 2)}, {_fmt(d['coverage_ci95'][1], 2)}]"
                       if "coverage" in d else "n/a"),
            "cov_raw": d.get("coverage"),
            "width": (_fmt(d.get("mean_interval_width"), 4) if "coverage" in d else "n/a"),
            "p_opt": _p(d.get("p_optimism_ne_0")),
        }

    # ---- omnibus and pairwise
    fr = st["rules"].get("friedman_true_loss", {})
    V["friedman"] = {
        "stat": _fmt(fr.get("statistic"), 2), "p": _p(fr.get("p_value")),
        "n": fr.get("n"), "k": len(fr.get("rules", [])),
        "ranks": {k: _fmt(v, 2) for k, v in (fr.get("mean_ranks") or {}).items()},
    }
    V["omnibus_duplicates"] = list(st["rules"].get("omnibus_duplicate_rules", []))

    # library-clustered intervals for the primary tier: held-out groups within
    # one library share training data, so unit-level intervals are optimistic
    V["cluster_primary"] = {}
    for r, d in (st["rules"].get("cluster_ci") or {}).items():
        V["cluster_primary"][r] = {
            "gain": _fmt(d["mean_gain_over_reference"], 4),
            "gain_raw": d["mean_gain_over_reference"],
            "ci": f"[{_fmt(d['cluster_ci95'][0], 4)}, "
                  f"{_fmt(d['cluster_ci95'][1], 4)}]",
            "n_units": d["n_units"], "n_libraries": d["n_libraries"],
            "n_changed": d["n_changed_selection"],
        }

    V["pair_loss"] = {}
    for r, t in st["rules"].get("pairwise_vs_reference_true_loss", {}).items():
        V["pair_loss"][r] = {
            "p": _p(t.get("p_value")), "p_holm": _p(t.get("p_holm")),
            "p_holm_raw": t.get("p_holm"),
            "eff": _fmt(t.get("effect_size_rank_biserial"), 2),
            "md": _fmt(t.get("median_diff"), 4),
            "mean_diff": _fmt(t.get("mean_diff"), 4),
            "mean_diff_raw": t.get("mean_diff"),
            "ci": f"[{_fmt((t.get('mean_diff_ci95') or [None, None])[0], 4)}, "
                  f"{_fmt((t.get('mean_diff_ci95') or [None, None])[1], 4)}]",
            # The paired difference is loss(rule) - loss(reference), so a
            # negative value means the rule deployed a better pipeline.  Prose
            # reads more clearly in terms of an advantage, so the sign is
            # flipped once, here, and the manuscript uses only these keys.
            "gain": _fmt(_neg(t.get("mean_diff")), 4),
            "gain_raw": _neg(t.get("mean_diff")),
            "gain_ci": f"[{_fmt(_neg((t.get('mean_diff_ci95') or [None, None])[1]), 4)}, "
                       f"{_fmt(_neg((t.get('mean_diff_ci95') or [None, None])[0]), 4)}]",
            "n_better": t.get("n_a_better"), "n_worse": t.get("n_b_better"),
            "n_ties": t.get("n_ties"),
            "n_pairs": t.get("n_pairs"),
            "median_diff": _fmt(_neg(t.get("median_diff")), 4),
            "p_raw": _fmt(t.get("p_value"), 3),
            "equiv": _fmt(t.get("equivalence_bound_abs"), 4),
            "equiv_pct": _fmt(t.get("equivalence_bound_pct_of_reference"), 1),
            "n_changed": t.get("n_changed_selection"),
            "frac_changed_pct": (f"{100 * t['frac_changed_selection']:.0f}"
                                 if t.get("frac_changed_selection") is not None
                                 else "n/a"),
        }
    # The span of the bounds across the rules that actually re-rank candidates.
    # The manuscript summarised these as "a few per cent", which was true of
    # most of them and not of the loosest two; the summary is now generated
    # from the numbers it summarises, so it cannot drift from them again.
    # Rules whose bound is exactly zero are the ones that never change the
    # selection, so their bound is a tautology and is excluded.
    spans = [(t["equivalence_bound_pct_of_reference"], r)
             for r, t in st["rules"].get(
                 "pairwise_vs_reference_true_loss", {}).items()
             if t.get("equivalence_bound_pct_of_reference") not in (None, 0.0)]
    if spans:
        spans.sort()
        V["bound_span"] = {
            "lo": _fmt(spans[0][0], 1), "hi": _fmt(spans[-1][0], 1),
            "hi_raw": float(spans[-1][0]), "hi_rule": spans[-1][1],
            "lo_rule": spans[0][1], "n": len(spans),
        }

    V["pair_opt"] = {}
    for r, t in st["rules"].get("pairwise_vs_reference_optimism", {}).items():
        V["pair_opt"][r] = {"p": _p(t.get("p_value")), "p_holm": _p(t.get("p_holm")),
                            "eff": _fmt(t.get("effect_size_rank_biserial"), 2)}

    # ---- decomposition
    dd = st["decomposition"]
    for key in ["total_optimism_randcv", "total_optimism_logocv",
                "select_bias_randcv", "select_bias_logocv",
                "mean_shift_all_candidates", "shift_rand_selected",
                "shift_logo_selected", "interaction_randcv",
                "interaction_logocv", "k_eff", "rand_selected_out_rank",
                "logo_selected_out_rank",
                "total_optimism_randcv_pct", "total_optimism_logocv_pct",
                "select_bias_randcv_pct", "select_bias_logocv_pct",
                "mean_shift_all_candidates_pct", "interaction_randcv_pct",
                "interaction_logocv_pct"]:
        if key not in dd:
            continue
        v = dd[key]
        # A count of effective candidates to four decimals is false
        # precision; so is a quantile. Losses keep four.
        if key.endswith("_pct"):
            nd = 1
        elif key in ("k_eff", "rand_selected_out_rank",
                     "logo_selected_out_rank"):
            nd = 2
        else:
            nd = 4
        V[key] = {
            "mean": _fmt(v["mean"], nd), "mean_raw": v["mean"],
            "median": _fmt(v["median"], nd),
            "ci": f"[{_fmt(v['ci95'][0], nd)}, {_fmt(v['ci95'][1], nd)}]",
            "p": _p(v.get("p_ne_0")), "n": v["n"],
        }
    for tag in ("randcv", "logocv"):
        t = dd[f"interaction_test_{tag}"]
        V[f"interaction_test_{tag}"] = {
            "n": t["n"], "n_pos": t["n_positive"],
            "sign_p": _p(t["sign_test_p"]), "wil_p": _p(t["wilcoxon_p"]),
            "eff": _fmt(t["effect_size_rank_biserial"], 2),
            "mean": _fmt(t["mean"], 4),
            "ci": f"[{_fmt(t['ci95'][0], 4)}, {_fmt(t['ci95'][1], 4)}]",
        }
    # Leave-one-problem-out on the scale-free terms, which a ratio to a small
    # denominator could otherwise dominate.
    loo = dd.get("relative_leave_one_problem_out", {})
    if loo:
        V["loo_holds"] = bool(
            dd.get("shift_exceeds_selection_without_any_one_problem", False))
        V["loo_n_problems"] = len(loo)
        shifts = [r["mean_shift_all_candidates_pct"]["mean"] for r in loo.values()]
        sels = [r["select_bias_randcv_pct"]["mean"] for r in loo.values()]
        V["loo_min_shift"] = _fmt(min(shifts), 1)
        V["loo_max_select"] = _fmt(max(sels), 1)
        worst = min(loo.items(),
                    key=lambda kv: (kv[1]["mean_shift_all_candidates_pct"]["mean"]
                                    - kv[1]["select_bias_randcv_pct"]["mean"]))
        V["loo_worst_problem"] = worst[0]
        V["loo_worst_shift"] = _fmt(
            worst[1]["mean_shift_all_candidates_pct"]["mean"], 1)
        V["loo_worst_select"] = _fmt(
            worst[1]["select_bias_randcv_pct"]["mean"], 1)
        V["loo_worst_n"] = worst[1]["n_units"]
    V["n_units_no_relative_scale"] = int(dd.get("n_units_no_relative_scale", 0))
    V["k_eff_bound"] = _fmt(dd.get("k_eff_bound_mean"), 1)
    V["k_eff_frac_of_bound"] = _fmt(dd.get("k_eff_fraction_of_bound_mean"), 2)
    V["k_eff_below_bound"] = bool(dd.get("k_eff_below_bound_on_every_unit", False))
    V["identity_err"] = _fmt(max(dd.get("identity_max_abs_error_randcv", 0),
                                 dd.get("identity_max_abs_error_logocv", 0)), 9)
    t = dd["randcv_vs_logocv_optimism"]
    V["randcv_vs_logocv"] = {
        "p": _p(t.get("p_value")), "eff": _fmt(t.get("effect_size_rank_biserial"), 2),
        "md": _fmt(t.get("median_diff"), 4), "mean": _fmt(t.get("mean_diff"), 4),
        "ci": f"[{_fmt((t.get('mean_diff_ci95') or [None, None])[0], 4)}, "
              f"{_fmt((t.get('mean_diff_ci95') or [None, None])[1], 4)}]",
    }

    # ---- simulation
    if "simulation" in st:
        V["sim"] = {}
        for r, d in st["simulation"]["headline"].items():
            V["sim"][r] = {
                "srank": _fmt(d["mean_sigma_rank_selected"], 3),
                "srank_raw": d["mean_sigma_rank_selected"],
                "srank_ci": f"[{_fmt(d['ci95'][0], 3)}, {_fmt(d['ci95'][1], 3)}]",
                "regret": _fmt(d["mean_regret"], 4),
                "regret_raw": d["mean_regret"],
                "regret_ci": f"[{_fmt(d['regret_ci95'][0], 4)}, {_fmt(d['regret_ci95'][1], 4)}]",
                "cov": (_fmt(d["coverage"], 2) if d.get("coverage") is not None else "n/a"),
                "opt": _fmt(d["mean_optimism"], 4), "n": d["n"],
            }
        gs = pd.DataFrame(st["simulation"]["G_sweep"])
        V["_gsweep"] = gs
        if len(gs):
            for r in ("cv_argmin", "geb_select"):
                sub = gs[gs["rule"] == r].sort_values("G")
                if len(sub):
                    V[f"gsweep_{r}"] = {
                        "G_min": int(sub["G"].iloc[0]), "G_max": int(sub["G"].iloc[-1]),
                        "srank_at_Gmin": _fmt(sub["sigma_rank"].iloc[0], 3),
                        "srank_at_Gmax": _fmt(sub["sigma_rank"].iloc[-1], 3),
                        "regret_at_Gmin": _fmt(sub["regret"].iloc[0], 4),
                        "regret_at_Gmax": _fmt(sub["regret"].iloc[-1], 4),
                    }

    # ---- seed replicates
    if "seed_replicates" in st:
        sr = pd.DataFrame(st["seed_replicates"]["across_seed_sd"])
        if len(sr):
            V["seed_sd_max"] = _fmt(float(sr["std"].max()), 4)
            V["seed_n"] = int(sr["count"].max())
            V["seed_n_problems"] = int(sr["dataset"].nunique())
            # Where the library is small enough that no subsample is taken,
            # nothing the seed controls reaches the selection rules: they read
            # a leave-one-group-out matrix fixed by the data. Naming those
            # problems keeps a zero standard deviation from reading as a
            # suspiciously perfect result.
            per = sr.groupby("dataset")["std"].max()
            V["seed_problems_deterministic"] = sorted(
                str(k) for k, v in per.items() if float(v) == 0.0)
            V["seed_problems_varying"] = sorted(
                str(k) for k, v in per.items() if float(v) > 0.0)

    # ---- the neural-grid variant: was the test vacuous or not?
    # A variant that adds a model family outside classical chemometrics only
    # tests the paper's scope if that family is actually competitive. Whether
    # it was chosen is therefore collected alongside the loss.
    p = os.path.join(results_dir, "robustness.csv")
    if os.path.exists(p):
        rbd = pd.read_csv(p)
        neural = rbd[rbd["variant"].astype(str).str.contains("neural_grid")]
        if len(neural):
            V["neural"] = {}
            for var, sub in neural.groupby("variant"):
                ref = sub[sub["rule"] == "cv_argmin"]
                is_mlp = sub["selected_label"].astype(str).str.contains("mlp")
                ref_mlp = ref["selected_label"].astype(str).str.contains("mlp")
                V["neural"][str(var)] = {
                    "n_groups": int(len(ref)),
                    "n_candidates": (int(ref["n_candidates"].iloc[0])
                                     if len(ref) else None),
                    "ref_loss": _fmt(ref["true_new_group_loss"].mean(), 4),
                    "ref_optimism": _fmt(ref["optimism"].mean(), 4),
                    "n_ref_picked_network": int(ref_mlp.sum()),
                    "pct_picked_network": _fmt(100.0 * is_mlp.mean(), 1),
                    "best_rule_loss": _fmt(
                        sub.groupby("rule")["true_new_group_loss"]
                           .mean().min(), 4),
                    "best_rule": str(
                        sub.groupby("rule")["true_new_group_loss"]
                           .mean().idxmin()),
                }

    # ---- the group-count sweep, summarised within problems
    # A mean over the sweep's rows is not comparable: the problems reach
    # different maximum group counts (all eleven support G = 3, only the
    # ten-batch gas-sensor array supports G = 9) and sit on different scales,
    # so a pooled difference between two group counts is mostly a change of
    # which problems are averaged.
    p = os.path.join(results_dir, "group_count_summary.csv")
    if os.path.exists(p):
        gcs = pd.read_csv(p)
        med = gcs[gcs["dataset"] == "median"]
        if len(med):
            m = med.iloc[0]
            V["gcs"] = {
                "n_problems": int(m["n_group_counts"]),
                "g_min": int(m["G_min"]), "g_max": int(m["G_max"]),
                "loss_min": _fmt(m["loss_pct_at_G_min"], 1),
                "loss_max": _fmt(m["loss_pct_at_G_max"], 1),
                "opt_min": _fmt(m["optimism_pct_at_G_min"], 1),
                "opt_max": _fmt(m["optimism_pct_at_G_max"], 1),
                "inst_min": _fmt(m["instability_at_G_min"], 2),
                "inst_max": _fmt(m["instability_at_G_max"], 2),
                "geb_min": _fmt(m["geb_loss_pct_at_G_min"], 1),
                "geb_max": _fmt(m["geb_loss_pct_at_G_max"], 1),
            }
        per = gcs[gcs["dataset"] != "median"]
        if len(per):
            V["gcs_n_problems_total"] = int(len(per))
            V["gcs_opt_fell"] = int(
                (per["optimism_pct_at_G_max"]
                 < per["optimism_pct_at_G_min"]).sum())
            V["gcs_loss_within_5pct"] = int(
                ((per["loss_pct_at_G_min"] - 100.0).abs() <= 5.0).sum())

    # ---- the same result in terms an analyst judges
    # A relative optimism in RMSE is hard to feel, so the reported and the
    # deployed figure are also given in the target's own unit. Whether a soil
    # property was modelled on a log10 scale is decided by the loader, not by
    # the library-level inventory: within one library some targets are
    # log-transformed and some are not, and reading the library's flag turns
    # a clay content in g/kg into a nonsensical fold-error. The loader's own
    # predicate is therefore the authority here.
    try:
        from src.data.datasets import _LOG_TARGET
    except Exception:
        _LOG_TARGET = None
    cvrows = df[df["rule"] == "cv_argmin"] if "rule" in df.columns else None
    if cvrows is not None and len(cvrows):
        g = cvrows.groupby("dataset").agg(
            reported=("estimate", "mean"),
            deployed=("true_new_group_loss", "mean"),
            tier=("tier", "first"))
        V["analyst_terms"] = {}
        for key, row in g.iterrows():
            info = meta.get(key, {}) or {}
            tgt = info.get("target")
            logged = bool(_LOG_TARGET(tgt)) if (_LOG_TARGET and tgt) else False
            rec = {"tier": str(row["tier"]),
                   "target": str(tgt) if tgt else "",
                   "reported": _fmt(row["reported"], 4),
                   "deployed": _fmt(row["deployed"], 4),
                   "log10": logged}
            if logged:
                # RMSE e on a log10 scale is a typical multiplicative error of
                # 10**e, which an analyst reads as "within a factor of x".
                rec["reported_fold"] = _fmt(10.0 ** float(row["reported"]), 2)
                rec["deployed_fold"] = _fmt(10.0 ** float(row["deployed"]), 2)
                rec["reported_pct"] = _fmt(
                    100.0 * (10.0 ** float(row["reported"]) - 1.0), 0)
                rec["deployed_pct"] = _fmt(
                    100.0 * (10.0 ** float(row["deployed"]) - 1.0), 0)
            V["analyst_terms"][key] = rec

    # ---- the decomposition under both aggregation tiers
    # The headline figures aggregate over the primary tier, one problem per
    # library, so that no sample contributes to two units. That is a choice,
    # and a reviewer is entitled to ask whether it makes the result. This
    # recomputes the relative terms over every prediction problem as well, so
    # the answer is in the paper rather than in a reply to a referee.
    p = os.path.join(results_dir, "decomposition.csv")
    if os.path.exists(p):
        dd = pd.read_csv(p)
        den = dd["median_out_all_candidates"].to_numpy(dtype=float)
        has = np.abs(den) > 1e-9
        terms = {
            "total": (dd["rand_selected_true_out"]
                      - dd["cv_rand_min"]).to_numpy(dtype=float),
            "select": (dd["rand_selected_true_in"]
                       - dd["cv_rand_min"]).to_numpy(dtype=float),
            "shift": dd["mean_shift_all_candidates"].to_numpy(dtype=float),
        }
        terms["interaction"] = (
            (dd["rand_selected_true_out"]
             - dd["rand_selected_true_in"]).to_numpy(dtype=float)
            - terms["shift"])
        tiers = {"primary": has & (dd["tier"] == "primary").to_numpy(),
                 "all": has}
        V["decomp_tiers"] = {}
        for tname, mask in tiers.items():
            if mask.sum() < 3:
                continue
            rec = {"n": int(mask.sum())}
            for k, v in terms.items():
                r = 100.0 * v[mask] / den[mask]
                rec[k] = _fmt(float(np.mean(r)), 1)
                rec[k + "_median"] = _fmt(float(np.median(r)), 1)
            rec["holds"] = bool(float(np.mean(100.0 * terms["shift"][mask]
                                              / den[mask]))
                                > float(np.mean(100.0 * terms["select"][mask]
                                                / den[mask])))
            rec["holds_median"] = bool(
                float(np.median(100.0 * terms["shift"][mask] / den[mask]))
                > float(np.median(100.0 * terms["select"][mask] / den[mask])))
            V["decomp_tiers"][tname] = rec
        V["decomp_tiers_agree"] = all(
            r["holds"] and r["holds_median"]
            for r in V["decomp_tiers"].values())

    # ---- minimum detectable effect
    p = os.path.join(results_dir, "power_analysis.csv")
    if os.path.exists(p):
        pw = pd.read_csv(p)
        V["power"] = {}
        for _, r in pw.iterrows():
            V["power"][str(r["quantity"])] = {
                "n": int(r["n_units"]),
                "n_changed": (int(r["n_units_rule_changes"])
                              if "n_units_rule_changes" in pw.columns
                              and pd.notna(r["n_units_rule_changes"]) else None),
                "observed": _fmt(r["observed_mean"], 4),
                "mde": _fmt(r["mde_80pct"], 4),
                "mde_pct": _fmt(r.get("mde_as_pct_of_scale"), 1),
                "undetectable": bool(pd.isna(r["mde_80pct"])),
            }
        sel = V["power"].get(
            "within-distribution selection bias (loss units)")
        sh = V["power"].get("measurement-group shift (loss units)")
        if sel and not sel["undetectable"]:
            V["mde_select"] = sel["mde"]
            V["mde_select_pct"] = sel["mde_pct"]
            try:
                shift_obs = float(
                    V["mean_shift_all_candidates"]["mean_raw"])
                V["shift_over_mde"] = _fmt(
                    shift_obs / float(sel["mde"]), 1)
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                pass
        if sh and not sh["undetectable"]:
            V["mde_shift"] = sh["mde"]
        V["power_undetectable_rules"] = sorted(
            k.replace("advantage of ", "").replace(" over current practice", "")
            for k, d in V["power"].items()
            if k.startswith("advantage of") and d["undetectable"])
        V["power_detectable_rules"] = sorted(
            k.replace("advantage of ", "").replace(" over current practice", "")
            for k, d in V["power"].items()
            if k.startswith("advantage of") and not d["undetectable"])

    # ---- the separation ratio as a diagnostic
    p = os.path.join(results_dir, "diagnostic.csv")
    if os.path.exists(p):
        dg = pd.read_csv(p)
        V["diag"] = {}
        for _, r in dg.iterrows():
            V["diag"][str(r["source"])] = {
                "n": int(r["n"]), "rho": _fmt(r["spearman_rho"], 2),
                "p": _p(float(r["p_value"])),
                "ci": f"[{_fmt(r['ci95_lo'], 2)}, {_fmt(r['ci95_hi'], 2)}]",
            }
        if len(dg):
            r0 = dg.iloc[0]
            V["diag_sim_rho_min"] = _fmt(r0.get("sim_rho_min"), 2)
            V["diag_sim_rho_max"] = _fmt(r0.get("sim_rho_max"), 2)
            V["diag_sim_regret_at_max"] = _fmt(
                r0.get("sim_relative_regret_at_max_rho"), 2)
            V["diag_real_rho_min"] = _fmt(r0.get("real_rho_min"), 2)
            V["diag_real_rho_max"] = _fmt(r0.get("real_rho_max"), 2)
            frac = r0.get("fraction_of_real_units_above_sim_max")
            V["diag_frac_above_pct"] = (f"{100 * float(frac):.0f}"
                                        if pd.notna(frac) else "n/a")

    # ---- cost
    p = os.path.join(results_dir, "computational_cost.json")
    if os.path.exists(p):
        with open(p) as fh:
            c = json.load(fh)
        V["cost"] = c
        ms = c["matrix_seconds"]
        if ms:
            V["cost_matrix_total"] = _fmt(sum(v["total"] for v in ms.values()) / 60.0, 1)
            V["cost_matrix_mean"] = _fmt(float(np.mean(
                [v["mean_per_held_out_group"] for v in ms.values()])), 1)
        if c.get("per_rule_seconds", {}).get("geb_select"):
            vals = list(c["per_rule_seconds"]["geb_select"].values())
            V["cost_geb_ms"] = _fmt(1000 * float(np.mean(vals)), 1)
        if c.get("per_rule_seconds", {}).get("bbc_group"):
            vals = list(c["per_rule_seconds"]["bbc_group"].values())
            V["cost_bbcg_ms"] = _fmt(1000 * float(np.mean(vals)), 1)

    # ---- robustness
    p = os.path.join(results_dir, "robustness.csv")
    if os.path.exists(p):
        rb = pd.read_csv(p)
        V["_rb"] = rb
        V["robust"] = {}
        for var, g in rb.groupby("variant"):
            piv = g.pivot_table(index=["dataset", "held_out_group"], columns="rule",
                                values="true_new_group_loss")
            rec = {"n_groups": int(piv.shape[0])}
            if "geb_select" in piv and "cv_argmin" in piv:
                d = (piv["cv_argmin"] - piv["geb_select"]).dropna()
                rec["mean_gain"] = _fmt(float(d.mean()), 4)
                rec["n_better"] = int((d > 0).sum())
                rec["n_total"] = int(len(d))
                rec["pct_rel"] = _fmt(float(
                    100 * (d / piv["cv_argmin"].reindex(d.index)).mean()), 1)
            po = g.pivot_table(index=["dataset", "held_out_group"], columns="rule",
                               values="optimism")
            if "cv_argmin" in po:
                rec["mean_optimism_cv_argmin"] = _fmt(float(po["cv_argmin"].mean()), 4)
            V["robust"][var] = rec

    # ---- secondary tier (all prediction problems, library-clustered CIs)
    if "rules_secondary" in st:
        sec = st["rules_secondary"]
        V["n_units_secondary"] = int(sec["n_units"])
        V["cluster"] = {}
        for r, d in (sec.get("cluster_ci") or {}).items():
            V["cluster"][r] = {
                "gain": _fmt(d["mean_gain_over_reference"], 4),
                "gain_raw": d["mean_gain_over_reference"],
                "ci": f"[{_fmt(d['cluster_ci95'][0], 4)}, "
                      f"{_fmt(d['cluster_ci95'][1], 4)}]",
                "n_units": d["n_units"], "n_libraries": d["n_libraries"],
                "n_changed": d["n_changed_selection"],
            }
            # A mean over the secondary problems is in raw loss units, and
            # those units are not commensurable: clay content is modelled in
            # g/kg, so its loss is of order 100 while every other problem's is
            # of order 0.1 and the mean is essentially a clay statistic. The
            # scale-free bound, already computed per rule as a percentage of
            # the loss current practice achieves, is the comparable figure.
            tt = (sec.get("pairwise_vs_reference_true_loss") or {}).get(r)
            if tt and tt.get("equivalence_bound_pct_of_reference") is not None:
                V["cluster"][r]["bound_pct"] = _fmt(
                    tt["equivalence_bound_pct_of_reference"], 1)
                V["cluster"][r]["bound_pct_raw"] = float(
                    tt["equivalence_bound_pct_of_reference"])
        V["rule_secondary"] = {}
        for r, d in sec["per_rule"].items():
            V["rule_secondary"][r] = {
                "loss": _fmt(d["mean_true_loss"], 4),
                "opt": _fmt(d["mean_optimism"], 4),
                "cov": (_fmt(d["coverage"], 2) if "coverage" in d else "n/a"),
            }

    # ---- nominal-level sweep for the intervals
    p = os.path.join(results_dir, "alpha_sweep.csv")
    if os.path.exists(p):
        a = pd.read_csv(p)
        V["_alpha"] = a
        # The prose in Section 4.9 cites Table 4 and Fig. 7 in the same
        # sentence, and both report the primary tier, so the sweep behind that
        # prose is restricted to the same units.
        if "tier" in a.columns and (a["tier"] == "primary").any():
            a = a[a["tier"] == "primary"]
        V["alpha_sweep"] = {}
        for (rule, nom), g in a.groupby(["rule", "nominal"]):
            cov = float(g["interval_covers"].mean())
            lo, hi = wilson_ci(int(g["interval_covers"].sum()), int(len(g)))
            V["alpha_sweep"].setdefault(rule, {})[f"{nom:.2f}"] = {
                "cov": _fmt(cov, 2), "cov_raw": cov,
                "ci": f"[{_fmt(lo, 2)}, {_fmt(hi, 2)}]",
                "width": _fmt(float(g["interval_width"].mean()), 4),
                "n": int(len(g)),
            }

    # ---- number of validation groups, on real data
    p = os.path.join(results_dir, "group_count_sweep.csv")
    if os.path.exists(p):
        gs = pd.read_csv(p)
        V["_gs"] = gs
        V["group_sweep"] = {}
        for (rule, G), g in gs.groupby(["rule", "G_sub"]):
            V["group_sweep"].setdefault(rule, {})[int(G)] = {
                "loss": _fmt(float(g["true_new_group_loss"].mean()), 4),
                "loss_raw": float(g["true_new_group_loss"].mean()),
                "regret": _fmt(float(g["regret"].mean()), 4),
                "regret_raw": float(g["regret"].mean()),
                "opt": _fmt(float(g["optimism"].mean()), 4),
                "opt_raw": float(g["optimism"].mean()),
                "srank": _fmt(float(g["sigma_rank_selected"].mean()), 3),
                "n": int(len(g)),
            }
        V["group_sweep_G_range"] = (int(gs["G_sub"].min()), int(gs["G_sub"].max()))

    # ---- instability rank of each rule's choice, on real data
    p = os.path.join(results_dir, "instability_rank.csv")
    if os.path.exists(p):
        ir = pd.read_csv(p)
        V["_ir"] = ir
        V["instability"] = {}
        for r, g in ir.groupby("rule"):
            V["instability"][r] = {
                "srank": _fmt(float(g["sigma_rank_selected"].mean()), 3),
                "srank_raw": float(g["sigma_rank_selected"].mean()),
                "srank_ci": f"[{_fmt(boot(g['sigma_rank_selected'])[0], 3)}, "
                            f"{_fmt(boot(g['sigma_rank_selected'])[1], 3)}]",
                "tied": _fmt(float(g["sigma_rank_tied"].mean()), 3),
                "tied_raw": float(g["sigma_rank_tied"].mean()),
                "n_tied": _fmt(float(g["n_tied"].mean()), 0),
                "n": int(len(g)),
            }

    # ---- separation ratio: the paper's own explanation, measured
    p = os.path.join(results_dir, "separation.csv")
    if os.path.exists(p):
        sp = pd.read_csv(p)
        if len(sp):
            V["separation"] = {}
            for k in ["rho_naive", "rho_corrected", "rho_pairwise",
                      "argmin_agreement", "sd_candidate_means_corrected",
                      "mean_se_of_candidate_mean",
                      "mean_se_of_pairwise_difference"]:
                v = sp[k].to_numpy(dtype=float)
                v = v[np.isfinite(v)]
                if not v.size:
                    continue
                lo, hi = boot(sp[k].dropna())
                nd = 2 if k.startswith("rho") or k == "argmin_agreement" else 4
                V["separation"][k] = _fmt(float(v.mean()), nd)
                V["separation"][k + "_ci"] = f"[{_fmt(lo, nd)}, {_fmt(hi, nd)}]"
            V["separation"]["n"] = int(len(sp))
            V["separation"]["min_rho_corrected"] = _fmt(
                float(sp["rho_corrected"].min()), 2)

    # ---- absolute performance in analytical terms
    p = os.path.join(results_dir, "analytical_context.csv")
    if os.path.exists(p):
        ac = pd.read_csv(p)
        if len(ac):
            reg = ac[ac["task"] == "regression"]
            clf = ac[ac["task"] == "classification"]
            ctx = {}
            if len(reg):
                per = reg.groupby("problem")["rpd"].mean().dropna()
                if len(per):
                    ctx["rpd_min"] = _fmt(float(per.min()), 2)
                    ctx["rpd_max"] = _fmt(float(per.max()), 2)
            if len(clf):
                per = (clf.groupby("problem")["loss_vs_constant_predictor"]
                          .mean().dropna())
                if len(per):
                    ctx["clf_ratio_min"] = _fmt(float(per.min()), 2)
                    ctx["clf_ratio_max"] = _fmt(float(per.max()), 2)
            if ctx:
                V["context"] = ctx

    # ---- attainable headroom
    p = os.path.join(results_dir, "headroom.csv")
    if os.path.exists(p):
        hr = pd.read_csv(p)
        V["_hr"] = hr
        if len(hr):
            V["headroom"] = {
                k: _fmt(float(hr[k].mean()), 4) for k in
                ["loss_cv_argmin", "loss_oracle_full", "loss_oracle_split_half",
                 "headroom_naive", "headroom_attainable", "oracle_selection_luck"]
            }
            V["headroom"]["n"] = int(len(hr))
            # The relative figures are a mean of per-unit ratios, so units
            # whose denominator is zero drop out of them and the count differs
            # from the count behind the raw means. Section 4.1 states that
            # distinction for its own relative figures; this one did not, and
            # quoted the larger count beside the percentages.
            _den = hr["loss_cv_argmin"].to_numpy(dtype=float)
            V["headroom"]["n_rel"] = int(np.isfinite(
                np.where(_den != 0, _den, np.nan)).sum())
            def _rel(col):
                r = (hr[col] / hr["loss_cv_argmin"]).to_numpy(dtype=float)
                r = r[np.isfinite(r)]
                return _fmt(float(100 * r.mean()), 1) if r.size else "n/a"
            V["headroom"]["pct_attainable"] = _rel("headroom_attainable")
            _cp = float(hr["loss_cv_argmin"].mean())
            if _cp:
                V["headroom"]["pct_attainable_pooled"] = _fmt(
                    100 * float(hr["headroom_attainable"].mean()) / _cp, 1)
            V["headroom"]["pct_naive"] = _rel("headroom_naive")
            V["headroom"]["pct_luck"] = _rel("oracle_selection_luck")
            lo, hi = boot(hr["headroom_attainable"])
            V["headroom"]["attainable_ci"] = f"[{_fmt(lo, 4)}, {_fmt(hi, 4)}]"

    # ---- per-dataset optimism of current practice
    V["per_dataset"] = {}
    for k, g in dec.groupby("dataset"):
        tot = (g["rand_selected_true_out"] - g["cv_rand_min"]).to_numpy(float)
        V["per_dataset"][k] = {
            "total_opt": _fmt(float(np.nanmean(tot)), 4),
            "total_opt_raw": float(np.nanmean(tot)),
            "k_eff": _fmt(float(np.nanmean(g["k_eff"])), 1),
            "n": int(len(g)),
        }
    return V
