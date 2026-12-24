"""Generate every figure and table from the machine-readable result files.

No number is typed by hand anywhere: each figure and each table cell is read
from ``results/*.csv`` / ``results/statistics.json``.
"""
from __future__ import annotations

import json
import textwrap
import datetime as _dt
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
    "geb_select": "GEB-Select\n(this work)", "geb_noshrink": "− EB shrinkage",
    "geb_homoscedastic": "− heteroscedastic $\\sigma_k$",
    "geb_naive_keff": "− effective $K$",
}
RULE_ORDER = ["cv_argmin", "one_se", "tt_correct", "bbc_sample", "bbc_group",
              "nested_logo", "geb_select"]
DS_LABEL = {"gas_drift": "Gas sensor array\n(10 batches)",
            "austrian_soil": "Austrian NIR soil\n(6 campaign years)",
            "quebec_soil": "Québec VNIR soil\n(8 spatial blocks)",
            "sers_devices": "Multi-instrument SERS\n(5 spectrometers)",
            "neospectra": "NeoSpectra handheld NIR\n(9 instrument units)"}
# Compact labels for the problem keys the secondary tier introduces. The
# library labels above carry group counts; these deliberately do not, because
# the number of groups differs between properties of the same library (a
# property is only kept where a group has enough measurements of it).
DS_SHORT = {"gas_drift": "Gas sensor array",
            "sers_devices": "Multi-instrument SERS",
            "austrian_soil": "Austrian NIR soil",
            "quebec_soil": "Qu\u00e9bec VNIR soil",
            "austrian_SOC": "Austrian SOC",
            "austrian_pH": "Austrian pH",
            "austrian_P": "Austrian phosphorus",
            "quebec_SOM": "Qu\u00e9bec SOM",
            "quebec_clay": "Qu\u00e9bec clay",
            "quebec_pH": "Qu\u00e9bec pH",
            "neospectra": "NeoSpectra handheld NIR",
            "neospectra_SOC": "NeoSpectra SOC",
            "neospectra_pH": "NeoSpectra pH",
            "neospectra_clay": "NeoSpectra clay"}


def _short(k: str) -> str:
    return DS_SHORT.get(k, DS_LABEL.get(k, k).split("\n")[0])


CB = ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"]

# Paul Tol's bright qualitative scheme has seven colours and this study has
# eleven prediction problems and thirteen selection rules, so indexing it
# modulo its length gave four pairs of series the same colour in a legend
# where colour was the only thing telling them apart. Adding more colours is
# not the answer: beyond about eight, qualitative colours stop being reliably
# distinguishable, and these have to survive a greyscale print. Each series
# therefore carries a second channel that advances when the colour wraps.
_MARKERS = ("o", "s", "^", "D")
_LINESTYLES = ("-", "--", ":", "-.")
_HATCHES = ("", "///", "...", "xxx")


def _c(i: int) -> str:
    """Colour for series i."""
    return CB[i % len(CB)]


def _marker(i: int) -> str:
    """Marker for series i; differs whenever the colour repeats."""
    return _MARKERS[(i // len(CB)) % len(_MARKERS)]


def _ls(i: int):
    """Line style for series i; differs whenever the colour repeats."""
    return _LINESTYLES[(i // len(CB)) % len(_LINESTYLES)]


def _hatch(i: int) -> str:
    """Bar hatching for series i; differs whenever the colour repeats."""
    return _HATCHES[(i // len(CB)) % len(_HATCHES)]


def _save(fig, figdir: str, name: str):
    # Lay out before saving. Several figures did not, so a long panel title
    # ran past its own axes and overlapped the next panel's title, and a
    # y-axis label landed on top of the neighbouring plot. Figures that have
    # already called tight_layout are unaffected: it is idempotent.
    try:
        fig.tight_layout()
    except Exception as exc:                      # pragma: no cover
        print(f"  [fig] {name}: tight_layout skipped ({exc})")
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

    # Every library in the inventory, in a fixed order so the figure does not
    # reorder itself between runs. This list used to be hard-coded to the four
    # libraries that existed before NeoSpectra was added, so the fifth was
    # absent from the figure while Table 1 listed it, with nothing saying why.
    order = ["gas_drift", "austrian_soil", "quebec_soil", "neospectra",
             "sers_devices"]
    keys = [k for k in order if k in inv] + [k for k in inv if k not in order]
    # Authored at the width the document places figures at (16 cm), so the
    # 4.5 pt legends are not shrunk further. Widening the canvas for the fifth
    # library instead would have cost a quarter of the type size.
    fig, axes = plt.subplots(2, len(keys), figsize=(7.1, 4.0))
    if len(keys) == 1:
        axes = axes.reshape(2, 1)
    BINF = {"austrian_soil": 5, "quebec_soil": 5, "sers_devices": 4,
            "gas_drift": 1, "neospectra": 1}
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
            ax.plot(xax, ds.X[m].mean(axis=0), color=_c(i), lw=0.7,
                    ls=_ls(i), label=str(g))
        ax.set_title(DS_LABEL.get(k, k), fontsize=6)
        ax.set_xlabel("wavelength (nm)" if ds.feature_axis is not None
                      else "feature index")
        ax.set_ylabel("group-mean response" if j == 0 else "")
        if len(gs) <= 10:
            ax.legend(fontsize=4, ncol=2, frameon=False,
                      handlelength=1.1, columnspacing=0.8,
                      labelspacing=0.25)

        ax = axes[1, j]
        if ds.task == "regression":
            data = [ds.y[ds.groups == g] for g in gs]
            ax.boxplot(data, tick_labels=[str(g) for g in gs], widths=0.6,
                       flierprops=dict(ms=1))
            ax.set_ylabel("target (log$_{10}$)" if j == 0 else "")
            # Nine group names in a panel this narrow collide; shrink the
            # tick text with the number of groups rather than truncating the
            # names, which cut "Fdefender" to "Fdefend" elsewhere.
            ax.tick_params(axis="x", rotation=90,
                           labelsize=5 if len(gs) <= 6 else 4)
        else:
            cls = np.unique(ds.y)
            tab = np.array([[np.sum((ds.groups == g) & (ds.y == c)) for c in cls]
                            for g in gs], dtype=float)
            tab = tab / np.maximum(tab.sum(axis=1, keepdims=True), 1)
            im = ax.imshow(tab, aspect="auto", cmap="viridis", vmin=0)
            ax.set_yticks(range(len(gs)))
            ax.set_yticklabels([str(g) for g in gs], fontsize=5)
            ax.set_xlabel("class")
            ax.set_ylabel("group" if j == 0 else "")
            ax.grid(False)
            plt.colorbar(im, ax=ax, fraction=0.04, pad=0.02).ax.tick_params(labelsize=5)
    fig.suptitle("Benchmark structure: between-group response shift (top) and "
                 "target/label composition per group (bottom)", fontsize=7.5)
    _save(fig, figdir, "fig1_data_overview")


def fig_optimism(df: pd.DataFrame, st: Dict, dec: pd.DataFrame, figdir: str):
    """Optimism per rule, on the scale that lets the benchmarks be compared.

    Both panels used to plot optimism in raw loss units pooled over prediction
    problems whose losses are on different scales. One of those problems is a
    clay content in g/kg, whose losses are three orders of magnitude larger
    than the others, so it set the axis and the remaining ten benchmarks were
    drawn as a flat line at zero. The figure said that optimism happens on one
    benchmark, which is the opposite of what the paper measures. Every
    aggregate in the text is expressed as a percentage of the median
    candidate's loss on the same held-out group, and these panels now use the
    same denominator.
    """
    rules = [r for r in RULE_ORDER if r in set(df["rule"])]
    scale = (dec[["dataset", "held_out_group", "median_out_all_candidates"]]
             .drop_duplicates(["dataset", "held_out_group"]))
    d = df.merge(scale, on=["dataset", "held_out_group"], how="left")
    den = pd.to_numeric(d["median_out_all_candidates"], errors="coerce")
    # A unit whose median candidate achieves exactly zero admits no relative
    # scale; Section 4.1 excludes those units from the relative figures and
    # states that it does, so they are dropped here too rather than plotted
    # as an infinity.
    d["rel"] = np.where(den.to_numpy() != 0,
                        100.0 * pd.to_numeric(d["optimism"],
                                              errors="coerce") / den, np.nan)
    n_drop = int(d["rel"].isna().sum() - pd.to_numeric(
        d["optimism"], errors="coerce").isna().sum())

    fig, axes = plt.subplots(1, 2, figsize=(7.1, 3.2),
                             gridspec_kw={"width_ratios": [1.3, 1]})
    ax = axes[0]
    for i, r in enumerate(rules):
        v = d.loc[d["rule"] == r, "rel"].to_numpy(dtype=float)
        v = v[np.isfinite(v)]
        if not v.size:
            continue
        ax.scatter(np.full(v.size, i)
                   + np.random.default_rng(i).normal(0, .06, v.size),
                   v, s=7, alpha=.55, color=_c(i), marker=_marker(i),
                   edgecolors="none")
        ax.hlines(np.median(v), i - .3, i + .3, color="k", lw=1.2)
    ax.axhline(0, color="0.3", lw=0.8, ls="--")
    ax.set_xticks(range(len(rules)))
    ax.set_xticklabels([_lab(r) for r in rules], rotation=35, ha="right",
                       fontsize=6)
    ax.set_ylabel("optimism (true \u2212 reported),\n% of median "
                  "candidate's loss")
    ax.set_yscale("symlog", linthresh=10)
    ax.set_title("(a) Per held-out group", loc="left", fontsize=8)

    ax = axes[1]
    dsk = sorted(d["dataset"].unique())
    w = 0.8 / max(len(rules), 1)
    for i, r in enumerate(rules):
        vals = [np.nanmean(d[(d["rule"] == r) & (d["dataset"] == k)]["rel"])
                for k in dsk]
        ax.bar(np.arange(len(dsk)) + i * w - 0.4, vals, width=w,
               color=_c(i), hatch=_hatch(i), edgecolor="white", linewidth=0.2,
               label=_lab(r).replace("\n", " "))
    ax.axhline(0, color="0.3", lw=0.8)
    ax.set_xticks(range(len(dsk)))
    ax.set_xticklabels([_short(k) for k in dsk], rotation=30, ha="right",
                       fontsize=6)
    ax.set_ylabel("mean optimism (true \u2212 reported),\n% of median "
                  "candidate's loss")
    # Three orders of magnitude separate the benchmarks on this axis, because
    # on the SERS problem most spectrometers are classified almost perfectly
    # and the median candidate's loss there is near zero, which inflates every
    # ratio for that problem. A linear axis lets that one benchmark set the
    # scale and flattens the other ten to nothing, which is the defect this
    # figure had in raw units. A symmetric log axis shows all eleven.
    ax.set_yscale("symlog", linthresh=10)
    ax.set_title("(b) By benchmark", loc="left", fontsize=8)
    # Outside the axes: inside, the legend covered the top y-axis tick label.
    ax.legend(fontsize=5, ncol=2, frameon=False,
              loc="upper center", bbox_to_anchor=(0.5, -0.42))
    fig.tight_layout()
    if n_drop:
        print(f"  [fig] fig2: {n_drop} unit(s) with a zero-loss median "
              "candidate are outside the relative scale")
    _save(fig, figdir, "fig2_optimism_by_rule")


def fig_decomposition(dec: pd.DataFrame, figdir: str):
    """The decomposition on the scale-free axis.

    Both panels are drawn as a percentage of the median candidate's loss on the
    same held-out group.  Drawn in raw loss units the figure is a picture of
    one problem: clay content is modelled in g/kg, so its RMSE is of order 100
    while every other problem's loss is of order 0.1, and a shared axis then
    shows nothing but clay.  The denominator does not depend on which candidate
    a rule selected and is common to all three terms, so the components still
    sum to the total after dividing by it.
    """
    d = dec.copy()
    # positive = over-optimistic; total = select + shift_avg + interaction
    d["select"] = d["rand_selected_true_in"] - d["cv_rand_min"]
    d["shift_avg"] = d["mean_shift_all_candidates"]
    d["interaction"] = d["shift_rand_selected"] - d["mean_shift_all_candidates"]
    d["total"] = d["rand_selected_true_out"] - d["cv_rand_min"]
    den = d["median_out_all_candidates"].to_numpy(dtype=float)
    ok = np.abs(den) > 1e-9
    for c in ("select", "shift_avg", "interaction", "total",
              "mean_shift_all_candidates", "shift_rand_selected"):
        v = d[c].to_numpy(dtype=float).copy()
        with np.errstate(divide="ignore", invalid="ignore"):
            v = 100.0 * v / den
        v[~ok] = np.nan
        d[c] = v
    d = d[ok]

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
    ax.set_xticklabels([_short(k) for k in dsk],
                       rotation=20, ha="right", fontsize=6)
    ax.set_ylabel("% of median candidate's loss")
    ax.set_title("(a) Decomposition of deployment optimism", loc="left")
    ax.legend(fontsize=5.5, frameon=False)

    ax = axes[1]
    for i, k in enumerate(dsk):
        g = d[d["dataset"] == k]
        ax.scatter(g["mean_shift_all_candidates"], g["shift_rand_selected"],
                   s=16, color=_c(i), marker=_marker(i), alpha=.8,
                   label=_short(k), edgecolors="none")
    lim = np.nanpercentile(np.r_[d["mean_shift_all_candidates"],
                                 d["shift_rand_selected"]], [1, 99])
    pad = 0.08 * (lim[1] - lim[0] + 1e-9)
    ax.plot([lim[0] - pad, lim[1] + pad], [lim[0] - pad, lim[1] + pad],
            color="0.4", lw=0.8, ls="--")
    ax.set_xlabel("shift penalty, average candidate (%)")
    ax.set_ylabel("shift penalty, selected candidate (%)")
    ax.set_title("(b) Selected pipelines are more shift-fragile", loc="left")
    ax.legend(fontsize=5.5, frameon=False, loc="upper left")
    _save(fig, figdir, "fig3_decomposition")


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
    ax.set_title("(a) True loss on the new group", loc="left", fontsize=8)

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
        ax.set_title("(b) Paired change vs current practice", loc="left", fontsize=8)
    _save(fig, figdir, "fig4_true_loss")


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
    # The long form of this title overran its panel and collided with (b).
    ax.set_title("(a) Coverage, with Wilson 95 % CI", loc="left", fontsize=8)

    ax = axes[1]
    w = [pr[r].get("mean_interval_width", np.nan) for r in rules]
    ax.bar(range(len(rules)), w, color=[CB[i % len(CB)] for i in range(len(rules))],
           width=.6)
    ax.set_xticks(range(len(rules)))
    ax.set_xticklabels([_lab(r) for r in rules], rotation=35, ha="right", fontsize=6)
    ax.set_ylabel("mean interval width (loss units)")
    ax.set_title("(b) Interval width", loc="left", fontsize=8)
    fig.tight_layout()
    _save(fig, figdir, "fig7_coverage")


def _merge_identical(series):
    """Collapse curves that coincide exactly, and label them as one.

    Rules that correct the reported number without re-ranking candidates
    select the same pipeline as the cross-validated minimum, so their curves
    lie exactly on top of one another. Drawn separately, the last one painted
    hides the rest and the figure shows two lines above a five-entry legend,
    which reads as a broken plot rather than as the finding it is. Identical
    curves are therefore drawn once, under a label naming all of them.

    ``series`` is a list of (label, x, y). Returns a list of
    (label, x, y, n_merged) in first-seen order.
    """
    out = []
    for lab, x, y in series:
        key = None
        for j, (_, xo, yo, _) in enumerate(out):
            if (len(xo) == len(x) and np.allclose(xo, x, equal_nan=True)
                    and np.allclose(yo, y, equal_nan=True)):
                key = j
                break
        if key is None:
            out.append([lab, x, y, 1])
        else:
            out[key][0] += f", {lab}"
            out[key][3] += 1
    return [tuple(o) for o in out]


def fig_simulation(sim: pd.DataFrame, figdir: str):
    base = sim[(sim["K"] == 240) & (sim["rho"] == 0.6) & (sim["het"] == 0.7)
               & (sim["tau"] == 0.30)]
    rules = [r for r in ["cv_argmin", "tt_correct", "bbc_group", "nested_logo",
                         "geb_select"] if r in set(base["rule"])]
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.6))

    def _draw(ax, frame, xcol, ycol, with_labels):
        series = []
        for r in rules:
            g = frame[frame["rule"] == r].groupby(xcol)[ycol].mean()
            series.append((_lab(r).replace("\n", " "),
                           g.index.to_numpy(dtype=float),
                           g.to_numpy(dtype=float)))
        for i, (lab, x, y, n) in enumerate(_merge_identical(series)):
            if n > 1:
                # The combined label names every rule on the curve and is too
                # long for one line in a three-panel figure.
                lab = textwrap.fill(lab + " (identical selection)", 58)
            ax.plot(x, y, "o-", ms=3, color=_c(i), ls=_ls(i),
                    label=lab if with_labels else None)

    ax = axes[0]
    _draw(ax, base, "G", "sigma_rank_selected", True)
    ax.axhline(0.5, color="0.3", lw=.8, ls="--")
    ax.set_xlabel("number of groups $G$")
    ax.set_ylabel("instability rank of selected\ncandidate (0.5 = neutral)")
    ax.set_title("(a) Who gets selected", loc="left", fontsize=7.5)
    handles, labels = ax.get_legend_handles_labels()

    ax = axes[1]
    _draw(ax, base, "G", "regret_vs_best", False)
    ax.set_xlabel("number of groups $G$")
    ax.set_ylabel("regret vs best candidate")
    ax.set_title("(b) Cost of selection", loc="left", fontsize=7.5)

    ax = axes[2]
    sub = sim[(sim["G"] == 6) & (sim["K"] == 240) & (sim["rho"] == 0.6)
              & (sim["tau"] == 0.30)]
    _draw(ax, sub, "het", "regret_vs_best", False)
    ax.set_xlabel("instability heterogeneity (log-range of $\\sigma_k$)")
    ax.set_ylabel("regret vs best candidate")
    ax.set_title("(c) Mechanism check", loc="left", fontsize=7.5)
    # Below the panels: in-axes, the combined label of the coincident curves
    # forced the whole figure wider than the page.
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    fig.legend(handles, labels, fontsize=5, frameon=False, ncol=2,
               loc="lower center", bbox_to_anchor=(0.5, 0.0))
    _save(fig, figdir, "fig5_simulation")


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
    _save(fig, figdir, "figS1_ablation")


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


def _num(v, fmt: str) -> str:
    """Format a statistic, or an em dash where the statistic does not exist.

    A paired test over differences that are all exactly zero has no p-value and
    no effect size, and four rules in the main table are of that kind by
    construction. Formatting the stored NaN printed the word "nan" in the
    shipped table.
    """
    if v is None:
        return "\u2014"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "\u2014"
    if f != f or f in (float("inf"), float("-inf")):
        return "\u2014"
    return fmt.format(f)


def tables(st: Dict, inv: Dict, df: pd.DataFrame, dec: pd.DataFrame,
           sim: Optional[pd.DataFrame], tabdir: str, results_dir: str):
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
    pw = st["rules"].get("pairwise_vs_reference_true_loss", {})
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
            _num(p.get("p_value"), "{:.4f}"),
            _num(p.get("p_holm"), "{:.4f}"),
            _num(p.get("effect_size_rank_biserial"), "{:+.2f}"),
        ])
    _write_table(rows, ["Selection rule", "Mean deployment loss [95% CI]",
                        "Mean optimism [95% CI]", "Runs reporting optimistically",
                        "Interval coverage [95% CI]", "p (Wilcoxon)", "p (Holm)",
                        "Effect size (rank-biserial r)"],
                 os.path.join(tabdir, "table4_main_comparison"),
                 "Deployment loss, optimism and interval coverage per "
                 "selection rule, paired over "
                 f"{st['rules'].get('n_units', len(df))} held-out deployment "
                 "groups. p-values compare each rule with the cross-validated "
                 "minimum, which is current practice. An em dash in the test "
                 "columns means the rule selected the identical pipeline on "
                 "every unit, so every paired difference is exactly zero and "
                 "no paired test exists.")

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
                 "Decomposition of deployment optimism over "
                 f"{st['rules'].get('n_units', len(df))} held-out groups.")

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
                 os.path.join(tabdir, "tableS2_ablation"),
                 "Ablation of the components of GEB-Select.")

    # T5 per-dataset
    rows = []
    for dsk, per in st["rules"]["per_dataset"].items():
        for r in RULE_ORDER:
            if r in per:
                rows.append([_short(dsk),
                             _lab(r).replace("\n", " "),
                             f"{per[r]['mean_true_loss']:.4f}",
                             f"{per[r]['mean_optimism']:+.4f}", per[r]["n"]])
    _write_table(rows, ["Benchmark", "Rule", "Mean deployment loss",
                        "Mean optimism", "n groups"],
                 os.path.join(tabdir, "tableS7_per_dataset"),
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
                     os.path.join(tabdir, "table5_simulation"),
                     "Simulation study pooled over the design grid.")

    # T7 analytical context: are the absolute losses sensible?
    # Read from the results directory the caller named. Deriving it from the
    # table directory silently produced no table when the two are siblings
    # rather than nested, which is the layout of the submission package.
    p = os.path.join(results_dir, "analytical_context.csv")
    if os.path.exists(p):
        ac = pd.read_csv(p)
        rows = []
        for pk, g in ac.groupby("problem"):
            reg = str(g["task"].iloc[0]) == "regression"
            rows.append([
                _short(pk),
                "regression" if reg else "classification",
                f"{g['loss_cv_argmin'].mean():.3f}",
                f"{g['reference_sd'].mean():.3f}" if reg else "\u2014",
                f"{g['rpd'].mean():.2f}" if reg else "\u2014",
                f"{g['constant_predictor_loss'].mean():.3f}" if not reg else "\u2014",
                f"{g['loss_vs_constant_predictor'].mean():.2f}" if not reg else "\u2014",
                int(len(g))])
        _write_table(rows, ["Problem", "Task", "Mean loss of current practice",
                            "Reference SD in the held-out group", "RPD",
                            "Loss of a constant predictor",
                            "Ratio to constant predictor", "Groups"],
                     os.path.join(tabdir, "table2_analytical_context"),
                     "Absolute performance of the pipeline current practice "
                     "selects, in terms an analyst can judge. RPD is the "
                     "reference standard deviation of the held-out group "
                     "divided by the error achieved on it. For the "
                     "classification problems the comparison is with a "
                     "constant predictor, whose balanced accuracy is 1/C.")


def fig_group_count(gs: pd.DataFrame, figdir: str):
    """Effect of the number of validation groups, within each problem.

    This figure used to average whatever problems existed at each G. Only the
    gas-sensor array reaches G = 9 and only four problems reach G = 8, while
    all eleven are present at G = 3, so the curve fell from about 17 loss
    units to 0.2 and looked like an effect of G. It was a change of which
    problems were averaged, in units that differ between them by three orders
    of magnitude - the same defect that Section 4.8 of the manuscript was
    rewritten to remove, left standing in the figure beside it.

    Each problem is now expressed as a percentage of its own cross-validated
    minimum's loss at G = 3, which every problem has, so the curves measure
    change within a problem. The line is the median over the problems present
    at each G, drawn only where at least three contribute, and the count is
    printed along the top so that the thinning population stays visible.
    """
    rules = [r for r in ["cv_argmin", "one_se", "median_group", "geb_select"]
             if r in set(gs["rule"])]
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.8))
    panels = [("true_new_group_loss", "deployment loss,\n% of own value at $G$=3", True),
              ("optimism", "optimism of the report,\n% of own loss at $G$=3", True),
              ("sigma_rank_selected", "instability rank of choice", False)]

    # Per problem, the cross-validated minimum's deployment loss at G = 3.
    ref = (gs[(gs["rule"] == "cv_argmin") & (gs["G_sub"] == 3)]
           .groupby("dataset")["true_new_group_loss"].mean())
    counts = gs[gs["rule"] == rules[0]].groupby("G_sub")["dataset"].nunique()
    keep = counts[counts >= 3].index

    for ax, (col, lab, relative) in zip(axes, panels):
        for i, r in enumerate(rules):
            sub = gs[gs["rule"] == r]
            per = sub.groupby(["dataset", "G_sub"])[col].mean().reset_index()
            if relative:
                den = per["dataset"].map(ref)
                per = per[den.notna() & (den != 0)]
                per["v"] = 100.0 * per[col] / per["dataset"].map(ref)
            else:
                per["v"] = per[col]
            m = per[per["G_sub"].isin(keep)].groupby("G_sub")["v"].median()
            ax.plot(m.index, m.to_numpy(), marker=_marker(i), ms=3, lw=1.1,
                    color=_c(i), ls=_ls(i),
                    label=_lab(r).replace("\n", " "))
        ax.set_xlabel("validation groups $G$")
        ax.set_ylabel(lab)
        ax.grid(alpha=0.25, lw=0.5)
    axes[2].axhline(0.5, color="0.3", lw=0.8, ls="--")
    axes[0].axhline(100, color="0.3", lw=0.8, ls="--")
    axes[1].axhline(0, color="0.3", lw=0.8, ls="--")
    axes[0].legend(fontsize=6, frameon=False)
    for ax, t in zip(axes, "abc"):
        ax.set_title(f"({t})", loc="left", fontsize=8)
    # How many problems stand behind each point.
    top = axes[1].get_ylim()[1]
    for g_ in keep:
        axes[1].annotate(f"{int(counts[g_])}", (g_, top), fontsize=5,
                         ha="center", va="bottom", color="0.4",
                         annotation_clip=False)
    axes[1].annotate("problems", (float(min(keep)) - 0.5, top), fontsize=5,
                     ha="right", va="bottom", color="0.4",
                     annotation_clip=False)
    fig.tight_layout()
    _save(fig, figdir, "fig6_group_count")


def fig_headroom(hr: pd.DataFrame, figdir: str):
    """Apparent versus attainable headroom over current practice."""
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.8))
    ax = axes[0]
    keys = ["loss_cv_argmin", "loss_oracle_split_half", "loss_oracle_full"]
    labs = ["CV argmin\n(current practice)", "oracle,\nsplit half",
            "oracle,\nsame data"]
    means = [float(hr[k].mean()) for k in keys]
    ax.bar(range(len(keys)), means, color=["0.45", "0.70", "0.88"],
           edgecolor="0.2", lw=0.6)
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels(labs, fontsize=7)
    ax.set_ylabel("mean loss on held-out group")
    ax.grid(axis="y", alpha=0.25, lw=0.5)
    ax.set_title("(a)", loc="left", fontsize=8)

    ax = axes[1]
    for i, (k, lab) in enumerate([("headroom_attainable", "attainable"),
                                  ("oracle_selection_luck",
                                   "oracle's selection luck")]):
        v = hr[k].to_numpy(dtype=float)
        ax.scatter(np.full(len(v), i) + np.random.default_rng(3)
                   .normal(0, 0.05, len(v)), v, s=12, alpha=0.65,
                   color="0.3" if i == 0 else "0.6", edgecolors="none")
        ax.hlines(float(np.nanmean(v)), i - 0.25, i + 0.25, color="k", lw=1.4)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["attainable\nheadroom", "oracle's\nselection luck"],
                       fontsize=7)
    ax.axhline(0, color="0.3", lw=0.8, ls="--")
    ax.set_ylabel("loss units")
    ax.grid(axis="y", alpha=0.25, lw=0.5)
    ax.set_title("(b)", loc="left", fontsize=8)
    fig.tight_layout()
    _save(fig, figdir, "fig8_headroom")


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

    # Record which run these tables and figures came from. The manuscript
    # builder reads the tables as result files and cannot otherwise tell a
    # quick-mode table from a full-mode one: every number in it is real, so
    # the claim audit passes either way. A quick-mode table did reach a built
    # manuscript this way, which is what this stamp exists to prevent.
    env = {}
    ep = os.path.join(results_dir, "environment.json")
    if os.path.exists(ep):
        with open(ep) as fh:
            env = json.load(fh)
    stamp = {
        "mode": env.get("mode", "unknown"),
        "results_dir": os.path.abspath(results_dir),
        "n_units": st.get("rules", {}).get("n_units"),
        "n_candidates_note": "see dataset_inventory.json for per-problem grids",
        "written_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(
            timespec="seconds"),
        "git_commit": env.get("git_commit"),
    }
    for d in (tabdir, figdir):
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "_provenance.json"), "w") as fh:
            json.dump(stamp, fh, indent=2)
            fh.write("\n")
    print(f"  [stamp] {stamp['mode']} run, {stamp['n_units']} primary units")

    if inv:
        try:
            fig_data_overview(inv, figdir, os.path.abspath(data_root))
        except Exception as exc:
            print(f"  [fig] data overview skipped: {exc}")
    fig_optimism(df, st, dec, figdir)
    fig_decomposition(dec, figdir)
    fig_true_loss(df, figdir)
    fig_coverage(st, figdir)
    fig_ablation(df, figdir)
    if sim is not None and len(sim):
        fig_simulation(sim, figdir)
    p = os.path.join(results_dir, "group_count_sweep.csv")
    if os.path.exists(p):
        gs = pd.read_csv(p)
        if len(gs):
            fig_group_count(gs, figdir)
    p = os.path.join(results_dir, "headroom.csv")
    if os.path.exists(p):
        hr = pd.read_csv(p)
        if len(hr):
            fig_headroom(hr, figdir)
    tables(st, inv, df, dec, sim, tabdir, results_dir)
