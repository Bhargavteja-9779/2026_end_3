"""Generate every figure and table from the machine-readable result files.

No number is typed by hand anywhere: each figure and each table cell is read
from ``results/*.csv`` / ``results/statistics.json``.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.labelsize": 8,
    "axes.titlesize": 8.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "figure.dpi": 400, "savefig.dpi": 400,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.4,
    "lines.linewidth": 1.0, "savefig.bbox": "tight",
})

RULE_LABEL = {
    "cv_argmin": "CV argmin\n(current practice)", "one_se": "1-SE rule",
    "tt_correct": "TT correction", "bbc_sample": "BBC-CV (sample)",
    "bbc_group": "BBC-CV (group)", "nested_logo": "Nested LOGO-CV",
    "geb_select": "GEB-Select\n(proposed)", "geb_noshrink": "− EB shrinkage",
    "geb_homoscedastic": "− heteroscedastic $\\sigma_k$",
    "geb_naive_keff": "− effective $K$",
}
RULE_ORDER = ["cv_argmin", "one_se", "tt_correct", "bbc_sample", "bbc_group",
              "nested_logo", "geb_select"]
DS_LABEL = {"gas_drift": "Gas sensor array\n(10 batches)",
            "austrian_soil": "Austrian NIR soil\n(6 campaign years)",
            "quebec_soil": "Québec VNIR soil\n(8 spatial blocks)",
            "sers_devices": "Multi-instrument SERS\n(5 spectrometers)"}
CB = ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"]


def _save(fig, figdir: str, name: str):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(figdir, f"{name}.{ext}"))
    plt.close(fig)
    print(f"  [fig] {name}")


def _lab(r):
    return RULE_LABEL.get(r, r)


# --------------------------------------------------------------------------

def fig_data_overview(inv: Dict, figdir: str, data_root: str):
    """Spectra / response overview and group structure of each benchmark."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
    from src.data.datasets import bin_spectra, load_dataset, subsample_grouped

    keys = [k for k in ["gas_drift", "austrian_soil", "quebec_soil", "sers_devices"]
            if k in inv]
    fig, axes = plt.subplots(2, len(keys), figsize=(7.1, 3.6))
    if len(keys) == 1:
        axes = axes.reshape(2, 1)
    BINF = {"austrian_soil": 5, "quebec_soil": 5, "sers_devices": 4, "gas_drift": 1}
    for j, k in enumerate(keys):
        try:
            ds = subsample_grouped(bin_spectra(load_dataset(k, data_root), BINF[k]),
                                   800, 20260101)
        except Exception as exc:
            axes[0, j].text(0.5, 0.5, f"unavailable\n{exc}", ha="center",
                            fontsize=6, transform=axes[0, j].transAxes)
            continue
        ax = axes[0, j]
        gs = np.unique(ds.groups)
        xax = (ds.feature_axis if ds.feature_axis is not None
               else np.arange(ds.X.shape[1]))
        for i, g in enumerate(gs):
            m = ds.groups == g
            ax.plot(xax, ds.X[m].mean(axis=0), color=CB[i % len(CB)], lw=0.7,
                    label=str(g))
        ax.set_title(DS_LABEL.get(k, k), fontsize=7)
        ax.set_xlabel("wavelength (nm)" if ds.feature_axis is not None
                      else "feature index")
        ax.set_ylabel("group-mean response" if j == 0 else "")
        if len(gs) <= 10:
            ax.legend(fontsize=4.5, ncol=2, frameon=False)

        ax = axes[1, j]
        if ds.task == "regression":
            data = [ds.y[ds.groups == g] for g in gs]
            ax.boxplot(data, tick_labels=[str(g)[:6] for g in gs], widths=0.6,
                       flierprops=dict(ms=1))
            ax.set_ylabel("target (log$_{10}$)" if j == 0 else "")
            ax.tick_params(axis="x", rotation=90)
        else:
            cls = np.unique(ds.y)
            tab = np.array([[np.sum((ds.groups == g) & (ds.y == c)) for c in cls]
                            for g in gs], dtype=float)
            tab = tab / np.maximum(tab.sum(axis=1, keepdims=True), 1)
            im = ax.imshow(tab, aspect="auto", cmap="viridis", vmin=0)
            ax.set_yticks(range(len(gs)))
            ax.set_yticklabels([str(g)[:7] for g in gs], fontsize=5)
            ax.set_xlabel("class")
            ax.set_ylabel("group" if j == 0 else "")
            ax.grid(False)
            plt.colorbar(im, ax=ax, fraction=0.04, pad=0.02).ax.tick_params(labelsize=5)
    fig.suptitle("Benchmark structure: between-group response shift (top) and "
                 "target/label composition per group (bottom)", fontsize=7.5)
    _save(fig, figdir, "fig01_data_overview")


def fig_optimism(df: pd.DataFrame, st: Dict, figdir: str):
    rules = [r for r in RULE_ORDER if r in set(df["rule"])]
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.9),
                             gridspec_kw={"width_ratios": [1.35, 1]})
    ax = axes[0]
    for i, r in enumerate(rules):
        v = df.loc[df["rule"] == r, "optimism"].to_numpy(dtype=float)
        v = v[np.isfinite(v)]
        ax.scatter(np.full(v.size, i) + np.random.default_rng(i).normal(0, .06, v.size),
                   v, s=7, alpha=.55, color=CB[i % len(CB)], edgecolors="none")
        ax.hlines(np.median(v), i - .3, i + .3, color="k", lw=1.2)
        rec = st["rules"]["per_rule"].get(r, {})
        ci = rec.get("mean_optimism_ci95", (np.nan, np.nan))
        ax.vlines(i, ci[0], ci[1], color="k", lw=0.8)
    ax.axhline(0, color="0.3", lw=0.8, ls="--")
    ax.set_xticks(range(len(rules)))
    ax.set_xticklabels([_lab(r) for r in rules], rotation=35, ha="right", fontsize=6)
    ax.set_ylabel("optimism  (reported − true new-group loss)")
    ax.set_title("(a) Reported performance minus truth, per held-out group", loc="left")

    ax = axes[1]
    dsk = sorted(df["dataset"].unique())
    w = 0.8 / max(len(rules), 1)
    for i, r in enumerate(rules):
        vals = [np.nanmean(df[(df["rule"] == r) & (df["dataset"] == d)]["optimism"])
                for d in dsk]
        ax.bar(np.arange(len(dsk)) + i * w - 0.4, vals, width=w,
               color=CB[i % len(CB)], label=_lab(r).replace("\n", " "))
    ax.axhline(0, color="0.3", lw=0.8)
    ax.set_xticks(range(len(dsk)))
    ax.set_xticklabels([DS_LABEL.get(d, d).split("\n")[0] for d in dsk],
                       rotation=20, ha="right", fontsize=6)
    ax.set_ylabel("mean optimism")
    ax.set_title("(b) By benchmark", loc="left")
    ax.legend(fontsize=5, ncol=2, frameon=False)
    _save(fig, figdir, "fig03_optimism_by_rule")


def fig_decomposition(dec: pd.DataFrame, figdir: str):
    d = dec.copy()
    # positive = over-optimistic; total = select + shift_avg + interaction
    d["select"] = d["rand_selected_true_in"] - d["cv_rand_min"]
    d["shift_avg"] = d["mean_shift_all_candidates"]
    d["interaction"] = d["shift_rand_selected"] - d["mean_shift_all_candidates"]
    d["total"] = d["rand_selected_true_out"] - d["cv_rand_min"]

    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.8),
                             gridspec_kw={"width_ratios": [1.1, 1]})
    ax = axes[0]
    dsk = sorted(d["dataset"].unique())
    comp = ["select", "shift_avg", "interaction"]
    names = ["selection bias\n(within distribution)", "shift penalty\n(average candidate)",
             "selection × shift\ninteraction"]
    bottom_pos = np.zeros(len(dsk))
    bottom_neg = np.zeros(len(dsk))
    for i, (c, nm) in enumerate(zip(comp, names)):
        v = np.array([np.nanmean(d[d["dataset"] == k][c]) for k in dsk])
        base = np.where(v >= 0, bottom_pos, bottom_neg)
        ax.bar(np.arange(len(dsk)), v, bottom=base, width=0.6,
               color=CB[i], label=nm, edgecolor="w", linewidth=0.3)
        bottom_pos = np.where(v >= 0, bottom_pos + v, bottom_pos)
        bottom_neg = np.where(v < 0, bottom_neg + v, bottom_neg)
    tot = np.array([np.nanmean(d[d["dataset"] == k]["total"]) for k in dsk])
    ax.plot(np.arange(len(dsk)), tot, "k_", ms=14, mew=1.4,
            label="total optimism")
    ax.axhline(0, color="0.3", lw=0.8)
    ax.set_xticks(range(len(dsk)))
    ax.set_xticklabels([DS_LABEL.get(k, k).split("\n")[0] for k in dsk],
                       rotation=20, ha="right", fontsize=6)
    ax.set_ylabel("loss units")
    ax.set_title("(a) Decomposition of deployment optimism", loc="left")
    ax.legend(fontsize=5.5, frameon=False)

    ax = axes[1]
    for i, k in enumerate(dsk):
        g = d[d["dataset"] == k]
        ax.scatter(g["mean_shift_all_candidates"], g["shift_rand_selected"],
                   s=16, color=CB[i % len(CB)], alpha=.8,
                   label=DS_LABEL.get(k, k).split("\n")[0], edgecolors="none")
    lim = np.nanpercentile(np.r_[d["mean_shift_all_candidates"],
                                 d["shift_rand_selected"]], [1, 99])
    pad = 0.08 * (lim[1] - lim[0] + 1e-9)
    ax.plot([lim[0] - pad, lim[1] + pad], [lim[0] - pad, lim[1] + pad],
            color="0.4", lw=0.8, ls="--")
    ax.set_xlabel("shift penalty, average candidate")
    ax.set_ylabel("shift penalty, selected candidate")
    ax.set_title("(b) Selected pipelines are more shift-fragile", loc="left")
    ax.legend(fontsize=5.5, frameon=False, loc="upper left")
    _save(fig, figdir, "fig04_decomposition")


def fig_true_loss(df: pd.DataFrame, figdir: str):
    rules = [r for r in RULE_ORDER if r in set(df["rule"])]
    piv = df.pivot_table(index=["dataset", "held_out_group"], columns="rule",
                         values="true_new_group_loss")[rules]
    # normalise within unit so heterogeneous datasets are comparable
    norm = piv.div(piv.mean(axis=1), axis=0)
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.8))
    ax = axes[0]
    for idx, row in norm.iterrows():
        ax.plot(range(len(rules)), row.to_numpy(), color="0.75", lw=0.5, alpha=.8)
    ax.boxplot([norm[r].dropna().to_numpy() for r in rules], positions=range(len(rules)),
               widths=.5, showfliers=False,
               medianprops=dict(color="k", lw=1.2),
               boxprops=dict(lw=.7), whiskerprops=dict(lw=.7), capprops=dict(lw=.7))
    ax.axhline(1.0, color="0.3", lw=.8, ls="--")
    ax.set_xticks(range(len(rules)))
    ax.set_xticklabels([_lab(r) for r in rules], rotation=35, ha="right", fontsize=6)
    ax.set_ylabel("deployment loss / unit mean")
    ax.set_title("(a) True loss of the selected pipeline on the new group", loc="left")

    ax = axes[1]
    base = "cv_argmin"
    if base in piv.columns:
        for i, r in enumerate(rules):
            if r == base:
                continue
            rel = 100.0 * (piv[r] - piv[base]) / piv[base]
            rel = rel.dropna().to_numpy()
            ax.scatter(np.full(rel.size, i) +
                       np.random.default_rng(i).normal(0, .05, rel.size),
                       rel, s=8, alpha=.6, color=CB[i % len(CB)], edgecolors="none")
            ax.hlines(np.median(rel), i - .3, i + .3, color="k", lw=1.2)
        ax.axhline(0, color="0.3", lw=.8, ls="--")
        ax.set_xticks(range(len(rules)))
        ax.set_xticklabels([_lab(r) for r in rules], rotation=35, ha="right", fontsize=6)
        ax.set_ylabel("% change in deployment loss\nvs CV argmin")
        ax.set_title("(b) Paired change relative to current practice", loc="left")
    _save(fig, figdir, "fig05_true_loss")


def fig_coverage(st: Dict, figdir: str):
    pr = st["rules"]["per_rule"]
    rules = [r for r in ["bbc_sample", "bbc_group", "nested_logo", "geb_select",
                         "geb_noshrink", "geb_homoscedastic", "geb_naive_keff"]
             if r in pr and "coverage" in pr[r]]
    if not rules:
        return
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.5),
                             gridspec_kw={"width_ratios": [1, 1]})
    ax = axes[0]
    for i, r in enumerate(rules):
        c = pr[r]["coverage"]
        lo, hi = pr[r]["coverage_ci95"]
        ax.errorbar(i, c, yerr=[[max(c - lo, 0)], [max(hi - c, 0)]], fmt="o",
                    ms=4, color=CB[i % len(CB)], capsize=2, lw=1)
    ax.axhline(0.90, color="crimson", lw=.9, ls="--", label="nominal 90%")
    ax.set_xticks(range(len(rules)))
    ax.set_xticklabels([_lab(r) for r in rules], rotation=35, ha="right", fontsize=6)
    ax.set_ylabel("empirical coverage")
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=6, frameon=False)
    ax.set_title("(a) Coverage of next-group intervals (Wilson 95% CI)", loc="left")

    ax = axes[1]
    w = [pr[r].get("mean_interval_width", np.nan) for r in rules]
    ax.bar(range(len(rules)), w, color=[CB[i % len(CB)] for i in range(len(rules))],
           width=.6)
    ax.set_xticks(range(len(rules)))
    ax.set_xticklabels([_lab(r) for r in rules], rotation=35, ha="right", fontsize=6)
    ax.set_ylabel("mean interval width (loss units)")
    ax.set_title("(b) Interval width", loc="left")
    _save(fig, figdir, "fig06_coverage")


def fig_simulation(sim: pd.DataFrame, figdir: str):
    base = sim[(sim["K"] == 240) & (sim["rho"] == 0.6) & (sim["het"] == 0.7)
               & (sim["tau"] == 0.30)]
    rules = [r for r in ["cv_argmin", "tt_correct", "bbc_group", "nested_logo",
                         "geb_select"] if r in set(base["rule"])]
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.4))
    ax = axes[0]
    for i, r in enumerate(rules):
        g = base[base["rule"] == r].groupby("G")["sigma_rank_selected"].mean()
        ax.plot(g.index, g.to_numpy(), "o-", ms=3, color=CB[i % len(CB)],
                label=_lab(r).replace("\n", " "))
    ax.axhline(0.5, color="0.3", lw=.8, ls="--")
    ax.set_xlabel("number of groups $G$")
    ax.set_ylabel("instability rank of selected\ncandidate (0.5 = neutral)")
    ax.set_title("(a) Who gets selected", loc="left", fontsize=7.5)
    ax.legend(fontsize=5, frameon=False)

    ax = axes[1]
    for i, r in enumerate(rules):
        g = base[base["rule"] == r].groupby("G")["regret_vs_best"].mean()
        ax.plot(g.index, g.to_numpy(), "o-", ms=3, color=CB[i % len(CB)])
    ax.set_xlabel("number of groups $G$")
    ax.set_ylabel("regret vs best candidate")
    ax.set_title("(b) Cost of selection", loc="left", fontsize=7.5)

    ax = axes[2]
    sub = sim[(sim["G"] == 6) & (sim["K"] == 240) & (sim["rho"] == 0.6)
              & (sim["tau"] == 0.30)]
    for i, r in enumerate(rules):
        g = sub[sub["rule"] == r].groupby("het")["regret_vs_best"].mean()
        ax.plot(g.index, g.to_numpy(), "o-", ms=3, color=CB[i % len(CB)])
    ax.set_xlabel("instability heterogeneity (log-range of $\\sigma_k$)")
    ax.set_ylabel("regret vs best candidate")
    ax.set_title("(c) Mechanism check", loc="left", fontsize=7.5)
    _save(fig, figdir, "fig07_simulation")


def fig_ablation(df: pd.DataFrame, figdir: str):
    rules = [r for r in ["geb_select", "geb_noshrink", "geb_homoscedastic",
                         "geb_naive_keff", "cv_argmin"] if r in set(df["rule"])]
    if len(rules) < 2:
        return
    piv_t = df.pivot_table(index=["dataset", "held_out_group"], columns="rule",
                           values="true_new_group_loss")
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.6))
    ax = axes[0]
    rel = {}
    for r in rules:
        if r == "geb_select":
            continue
        rel[r] = (100.0 * (piv_t[r] - piv_t["geb_select"]) /
                  piv_t["geb_select"]).dropna().to_numpy()
    for i, (r, v) in enumerate(rel.items()):
        ax.scatter(np.full(v.size, i) + np.random.default_rng(i).normal(0, .05, v.size),
                   v, s=8, alpha=.6, color=CB[i % len(CB)], edgecolors="none")
        ax.hlines(np.median(v), i - .3, i + .3, color="k", lw=1.2)
    ax.axhline(0, color="0.3", lw=.8, ls="--")
    ax.set_xticks(range(len(rel)))
    ax.set_xticklabels([_lab(r) for r in rel], rotation=30, ha="right", fontsize=6)
    ax.set_ylabel("% change in deployment loss\nvs full method")
    ax.set_title("(a) Component ablation (deployment loss)", loc="left")

    ax = axes[1]
    cov, lab = [], []
    for r in rules:
        s = df[df["rule"] == r]["interval_covers"].dropna()
        if len(s):
            cov.append(float(s.astype(bool).mean())); lab.append(r)
    ax.bar(range(len(cov)), cov, width=.6,
           color=[CB[i % len(CB)] for i in range(len(cov))])
    ax.axhline(0.90, color="crimson", lw=.9, ls="--")
    ax.set_xticks(range(len(lab)))
    ax.set_xticklabels([_lab(r) for r in lab], rotation=30, ha="right", fontsize=6)
    ax.set_ylabel("interval coverage")
    ax.set_title("(b) Component ablation (coverage)", loc="left")
    _save(fig, figdir, "fig08_ablation")


# --------------------------------------------------------------------------
# tables
# --------------------------------------------------------------------------

def _write_table(rows: List[List[str]], header: List[str], path: str,
                 caption: str = ""):
    df = pd.DataFrame(rows, columns=header)
    df.to_csv(path + ".csv", index=False)
    with open(path + ".md", "w") as fh:
        if caption:
            fh.write(f"**{caption}**\n\n")
        fh.write("| " + " | ".join(header) + " |\n")
        fh.write("|" + "|".join(["---"] * len(header)) + "|\n")
        for r in rows:
            fh.write("| " + " | ".join(str(x) for x in r) + " |\n")
    print(f"  [tab] {os.path.basename(path)}")


def tables(st: Dict, inv: Dict, df: pd.DataFrame, dec: pd.DataFrame,
           sim: Optional[pd.DataFrame], tabdir: str):
    # T1 dataset inventory
    rows = []
    for k, s in inv.items():
        la = s.get("leakage_audit", {})
        rows.append([
            DS_LABEL.get(k, k).replace("\n", " "), s["task"],
            s["n_samples"], s["n_features"], s["n_groups"],
            s["group_meaning"], s["n_blocks"],
            la.get("blocks_straddling_groups", "-"),
            la.get("rows_in_cross_group_duplicate_groups", "-"),
            s["source"]["license"], s["source"]["doi"],
        ])
    _write_table(rows, ["Benchmark", "Task", "n", "p", "G", "Group definition",
                        "Blocks", "Blocks straddling groups",
                        "Cross-group duplicate rows", "Licence", "DOI"],
                 os.path.join(tabdir, "table1_datasets"),
                 "Benchmark datasets and pre-training leakage audit.")

    # T2 main comparison
    pr = st["rules"]["per_rule"]
    pw = st["rules"].get("pairwise_vs_proposed_true_loss", {})
    rows = []
    for r in RULE_ORDER:
        if r not in pr:
            continue
        d = pr[r]
        p = pw.get(r, {})
        rows.append([
            _lab(r).replace("\n", " "),
            f"{d['mean_true_loss']:.4f} [{d['mean_true_loss_ci95'][0]:.4f}, {d['mean_true_loss_ci95'][1]:.4f}]",
            f"{d['mean_optimism']:+.4f} [{d['mean_optimism_ci95'][0]:+.4f}, {d['mean_optimism_ci95'][1]:+.4f}]",
            f"{100*d['frac_optimistic']:.0f}%",
            (f"{d['coverage']:.2f} [{d['coverage_ci95'][0]:.2f}, {d['coverage_ci95'][1]:.2f}]"
             if "coverage" in d else "—"),
            (f"{p.get('p_value', float('nan')):.4f}" if p else "—"),
            (f"{p.get('p_holm', float('nan')):.4f}" if p else "—"),
            (f"{p.get('effect_size_rank_biserial', float('nan')):+.2f}" if p else "—"),
        ])
    _write_table(rows, ["Selection rule", "Mean deployment loss [95% CI]",
                        "Mean optimism [95% CI]", "Runs reporting optimistically",
                        "Interval coverage [95% CI]", "p (Wilcoxon)", "p (Holm)",
                        "Effect size $r_{rb}$"],
                 os.path.join(tabdir, "table2_main_comparison"),
                 "Deployment loss, optimism and interval coverage per selection "
                 "rule, paired over 29 held-out deployment groups. p-values "
                 "compare each rule with GEB-Select.")

    # T3 decomposition
    dd = st["decomposition"]
    rows = []
    for key, nm in [("select_bias_randcv", "Selection bias (within distribution)"),
                    ("mean_shift_all_candidates", "Shift penalty (average candidate)"),
                    ("interaction_randcv", "Selection × shift interaction"),
                    ("total_optimism_randcv", "Total optimism (random CV)"),
                    ("total_optimism_logocv", "Total optimism (group-aware CV)"),
                    ("k_eff", "Effective number of independent candidates")]:
        v = dd[key]
        rows.append([nm, f"{v['mean']:+.4f}", f"[{v['ci95'][0]:+.4f}, {v['ci95'][1]:+.4f}]",
                     f"{v['median']:+.4f}",
                     (f"{v['p_ne_0']:.4g}" if "p_ne_0" in v else "—"), v["n"]])
    _write_table(rows, ["Component", "Mean", "95% CI", "Median", "p (≠0)", "n"],
                 os.path.join(tabdir, "table3_decomposition"),
                 "Decomposition of deployment optimism over 29 held-out groups.")

    # T4 ablation
    rows = []
    for r in ["geb_select", "geb_noshrink", "geb_homoscedastic", "geb_naive_keff"]:
        if r not in pr:
            continue
        d = pr[r]
        rows.append([_lab(r).replace("\n", " "),
                     f"{d['mean_true_loss']:.4f}",
                     f"{d['mean_optimism']:+.4f}",
                     (f"{d['coverage']:.2f}" if "coverage" in d else "—"),
                     (f"{d.get('mean_interval_width', float('nan')):.4f}"
                      if "coverage" in d else "—")])
    _write_table(rows, ["Variant", "Mean deployment loss", "Mean optimism",
                        "Coverage", "Mean interval width"],
                 os.path.join(tabdir, "table4_ablation"),
                 "Ablation of the components of GEB-Select.")

    # T5 per-dataset
    rows = []
    for dsk, per in st["rules"]["per_dataset"].items():
        for r in RULE_ORDER:
            if r in per:
                rows.append([DS_LABEL.get(dsk, dsk).replace("\n", " "),
                             _lab(r).replace("\n", " "),
                             f"{per[r]['mean_true_loss']:.4f}",
                             f"{per[r]['mean_optimism']:+.4f}", per[r]["n"]])
    _write_table(rows, ["Benchmark", "Rule", "Mean deployment loss",
                        "Mean optimism", "n groups"],
                 os.path.join(tabdir, "table5_per_dataset"),
                 "Per-benchmark results.")

    if sim is not None and len(sim):
        head = st["simulation"]["headline"]
        rows = []
        for r, d in head.items():
            rows.append([_lab(r).replace("\n", " "),
                         f"{d['mean_sigma_rank_selected']:.3f}",
                         f"{d['mean_regret']:.4f}",
                         f"{d['mean_optimism']:+.4f}",
                         (f"{d['coverage']:.2f}" if d.get("coverage") is not None else "—"),
                         d["n"]])
        _write_table(rows, ["Rule", "Mean instability rank of selection",
                            "Mean regret", "Mean optimism", "Coverage", "n draws"],
                     os.path.join(tabdir, "table6_simulation"),
                     "Simulation study pooled over the design grid.")


def make_all(results_dir: str, figdir: str, tabdir: str,
             data_root: Optional[str] = None):
    figdir, tabdir = os.path.abspath(figdir), os.path.abspath(tabdir)
    os.makedirs(figdir, exist_ok=True)
    os.makedirs(tabdir, exist_ok=True)
    if data_root is None:
        data_root = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..",
                                 "data_cache")
    with open(os.path.join(results_dir, "statistics.json")) as fh:
        st = json.load(fh)
    inv = {}
    p = os.path.join(results_dir, "dataset_inventory.json")
    if os.path.exists(p):
        with open(p) as fh:
            inv = json.load(fh)
    df = pd.read_csv(os.path.join(results_dir, "raw_results.csv"))
    dec = pd.read_csv(os.path.join(results_dir, "decomposition.csv"))
    sp = os.path.join(results_dir, "simulation.csv")
    sim = pd.read_csv(sp) if os.path.exists(sp) else None

    if inv:
        try:
            fig_data_overview(inv, figdir, os.path.abspath(data_root))
        except Exception as exc:
            print(f"  [fig] data overview skipped: {exc}")
    fig_optimism(df, st, figdir)
    fig_decomposition(dec, figdir)
    fig_true_loss(df, figdir)
    fig_coverage(st, figdir)
    fig_ablation(df, figdir)
    if sim is not None and len(sim):
        fig_simulation(sim, figdir)
    tables(st, inv, df, dec, sim, tabdir)
