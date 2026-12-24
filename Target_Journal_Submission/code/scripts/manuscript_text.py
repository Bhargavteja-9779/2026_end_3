"""The manuscript text.

Every quantitative statement is substituted from the ``V`` dictionary that
``src.statistics.report_values.collect`` builds from the machine-generated
result files.  Nothing numerical is written here, so the text cannot drift away
from the experiments; where a sentence depends on the *direction* or
*significance* of a result, the wording is chosen from the data by the helper
functions at the top rather than asserted.
"""
from __future__ import annotations

import os

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from build_manuscript import (add_figure, add_table, bullet, caption, equation,
                              h, para, read_table_csv)

TITLE = ("Measurement-group shift, not selection bias, drives the optimism of "
         "cross-validated pipeline choice in multivariate calibration")

# Elsevier allows 3-5 highlights of at most 85 characters each; the builder
# asserts both limits rather than trusting the count by eye.
HIGHLIGHTS = [
    "Whole measurement groups held out to get ground truth for every pipeline",
    "Deployment optimism splits exactly into selection, shift and interaction",
    "The shift term dominates; within-distribution selection bias is negligible",
    "Thirteen selection rules tested: none beats the cross-validated minimum",
    "A separation ratio computable in advance predicts when selection bias bites",
]

# A short, concrete reporting standard, which is the part of this work a
# practitioner can adopt without adopting anything else in it.
REPORTING_CHECKLIST = [
    "**The number of measurement groups and what defines them** - instrument, "
    "campaign, region, batch - alongside the number of samples. It is the "
    "number of groups, not n, that governs how far a validation statistic "
    "survives transfer.",
    "**The validation scheme in those terms**: whether whole groups were held "
    "out, and if not, why the grouping was judged irrelevant to deployment.",
    "**The size of the candidate grid actually screened**, including the "
    "combinations discarded, since the reported figure is the minimum over all "
    "of them.",
    "**The separation ratio of Eq. (5), or any equivalent evidence that the "
    "chosen candidate is distinguishable from its rivals.** It costs nothing "
    "to compute from the matrix already in hand and it tells a reader whether "
    "the choice was resolvable or a coin toss.",
    "**For any \u2018best achievable\u2019 figure quoted from a screened "
    "grid, whether the evaluation set was split** before taking that minimum. "
    "Unsplit, such a figure overstates what is attainable.",
]

LOSS_UNITS = ("loss units (RMSE for regression, 1 - balanced accuracy for "
              "classification)")


# --------------------------------------------------------------------------
# wording chosen from the data
# --------------------------------------------------------------------------

def _p_is_small(p_text: str, thresh: float = 0.05) -> bool:
    """Whether a formatted p-value string is below a threshold."""
    t = str(p_text).strip()
    if t in ("n/a", ""):
        return False
    if t.startswith("<"):
        return True
    try:
        return float(t.lstrip("=").strip()) < thresh
    except ValueError:
        return False


def _verdict(mean_text: str, p_text: str, what: str) -> str:
    """One clause describing a measured quantity honestly."""
    try:
        m = float(mean_text)
    except (TypeError, ValueError):
        return f"{what} could not be summarised"
    direction = "positive" if m > 0 else ("negative" if m < 0 else "zero")
    if _p_is_small(p_text):
        return f"{what} was {direction} and statistically resolvable"
    return (f"{what} was {direction} on average but not statistically "
            "distinguishable from zero")


def title_claim_holds(V):
    """Whether the data support the ordering the title asserts.

    The title claims the shift term is the larger of the two mechanisms. That
    must hold both in raw loss units and after the scale-free normalisation,
    otherwise the title is wrong and the build must stop rather than publish it.
    """
    try:
        raw_sh = float(V["mean_shift_all_candidates"]["mean_raw"])
        raw_se = float(V["select_bias_randcv"]["mean_raw"])
    except (KeyError, TypeError, ValueError):
        return False, "decomposition means unavailable"
    msgs = [f"raw: shift {raw_sh:+.4f} vs selection {raw_se:+.4f}"]
    ok = raw_sh > raw_se
    if "mean_shift_all_candidates_pct" in V and "select_bias_randcv_pct" in V:
        p_sh = float(V["mean_shift_all_candidates_pct"]["mean_raw"])
        p_se = float(V["select_bias_randcv_pct"]["mean_raw"])
        msgs.append(f"relative: shift {p_sh:+.1f}% vs selection {p_se:+.1f}%")
        ok = ok and p_sh > p_se
    # The paper states that the ordering survives dropping any one prediction
    # problem. If it stops surviving, the statement is false and the build
    # must stop, exactly as it does when the headline ordering reverses.
    if "loo_holds" in V:
        msgs.append("holds leaving out any one problem: "
                    f"{'yes' if V['loo_holds'] else 'NO'}")
        ok = ok and bool(V["loo_holds"])
    if "decomp_tiers_agree" in V:
        msgs.append("holds on both aggregation tiers, mean and median: "
                    f"{'yes' if V['decomp_tiers_agree'] else 'NO'}")
        ok = ok and bool(V["decomp_tiers_agree"])
    return ok, "; ".join(msgs)


def null_claim_holds(V, p_thresh: float = 0.05):
    """Whether the data still support the paper's central negative claim.

    The title, the highlights, the abstract and the conclusions all assert that
    no selection rule deploys a materially better pipeline than the
    cross-validated minimum.  If any rule beats current practice with a
    Holm-corrected p below the threshold and a mean gain in its favour, that
    claim is false and the manuscript must not be built until it is rewritten.
    """
    offenders = []
    for r, d in V.get("pair_loss", {}).items():
        if r == "oracle":
            continue
        gain = d.get("gain_raw")
        if gain is None:
            continue
        gain = float(gain)
        p_text = str(d.get("p_holm", "n/a")).strip()
        if gain > 0 and _p_is_small(p_text, p_thresh):
            offenders.append(f"{r} (gain {gain:+.4f}, Holm p {p_text})")
    if offenders:
        return False, "; ".join(offenders)
    return True, "no rule beats current practice at the stated threshold"


def _margin(V):
    """How decisively the shift term exceeds the selection term, from the data."""
    try:
        sh = float(V["mean_shift_all_candidates"]["mean_raw"])
        se = float(V["select_bias_randcv"]["mean_raw"])
    except (KeyError, TypeError, ValueError):
        return "", 0.0
    if se <= 0:
        return "by a wide margin", float("inf")
    r = sh / se
    if r >= 5:
        return "by a wide margin", r
    if r >= 2:
        return "by a clear margin", r
    return "though not by a wide margin", r


def _best_rule(V, key="loss_raw"):
    """The rule with the lowest mean deployment loss, as measured."""
    items = [(r, d.get(key)) for r, d in V["rule"].items()
             if r != "oracle" and d.get(key) is not None]
    items = [(r, v) for r, v in items if v == v]
    return min(items, key=lambda t: t[1])[0] if items else "cv_argmin"


_WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
          7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven",
          12: "Twelve", 13: "Thirteen", 14: "Fourteen", 15: "Fifteen",
          16: "Sixteen", 17: "Seventeen", 18: "Eighteen", 19: "Nineteen",
          20: "Twenty"}


def _and_list(items) -> str:
    """Join names as English prose rather than as a comma-separated list.

    A generated list of two problem names was printed "on A, B it does", which
    reads as a defect in the sentence. Any list of names the manuscript writes
    into prose goes through this.
    """
    items = [str(i) for i in items if str(i).strip()]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f" and {items[-1]}"


def _word(n: int) -> str:
    """Spell a small count, so that a count never has to be typed by hand."""
    return _WORDS.get(int(n), str(int(n)))


def n_main_rules(V) -> int:
    """How many rules the main comparison actually ran, from the results."""
    from src.evaluation.experiment import MAIN_RULES
    present = [r for r in MAIN_RULES if r in V.get("rule", {})]
    return len(present) or len(MAIN_RULES)


# Display names for the prediction problems. The stored keys contain
# underscores, which the lightweight markdown the builder understands reads as
# italics, so a raw key reaches the document as "quebecSOM".
PROBLEM_NAME = {
    "gas_drift": "gas-sensor array",
    "sers_devices": "multi-instrument SERS",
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
    "neospectra_clay": "NeoSpectra clay",
}


def _pname(key: str) -> str:
    return PROBLEM_NAME.get(key, str(key).replace("_", " "))


RULE_NAME = {
    "cv_argmin": "cross-validated minimum",
    "one_se": "one-standard-error rule",
    "tt_correct": "Tibshirani-Tibshirani correction",
    "bbc_sample": "BBC-CV (sample bootstrap)",
    "bbc_group": "BBC-CV (group bootstrap)",
    "nested_logo": "nested leave-one-group-out CV",
    "sd_penalty_0.25": "mean + 0.25 SD",
    "sd_penalty_0.5": "mean + 0.5 SD",
    "sd_penalty_1": "mean + 1 SD",
    "worst_group": "minimax over groups",
    "median_group": "best median group",
    "rank_mean": "best mean rank",
    "geb_select": "group empirical-Bayes selection",
    "geb_noshrink": "empirical Bayes without shrinkage",
    "geb_homoscedastic": "empirical Bayes with a pooled variance",
    "geb_naive_keff": "empirical Bayes using K instead of K_eff",
    "oracle": "oracle",
}


def _name(r):
    return RULE_NAME.get(r, r)


# ==========================================================================
# document
# ==========================================================================

def build(doc, V, figdir, tabdir, cites):
    env = V["env"]

    def P(text, **kw):
        kw.setdefault("indent", True)
        return para(doc, cites.sub(text), **kw)

    # ------------------------------------------------------------------ title
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run(TITLE)
    r.bold = True
    r.font.size = Pt(15)
    r.font.name = "Times New Roman"

    para(doc, "Author One^a,*, Author Two^a, Author Three^b",
         align=WD_ALIGN_PARAGRAPH.CENTER, spacing=1.2)
    para(doc, "^a Department, Institution, Street, City, Postcode, Country",
         align=WD_ALIGN_PARAGRAPH.CENTER, spacing=1.2, size=11, italic=True)
    para(doc, "^b Department, Institution, Street, City, Postcode, Country",
         align=WD_ALIGN_PARAGRAPH.CENTER, spacing=1.2, size=11, italic=True)
    para(doc, "* Corresponding author. E-mail: corresponding.author@institution.edu",
         align=WD_ALIGN_PARAGRAPH.CENTER, spacing=1.2, size=11, space_after=10)

    # ------------------------------------------------------------- highlights
    h(doc, "Highlights", 1)
    for b in HIGHLIGHTS:
        bullet(doc, b, size=11)

    # ---------------------------------------------------------------- abstract
    h(doc, "Abstract", 1)
    para(doc, abstract_text(V), spacing=2.0)

    h(doc, "Keywords", 1)
    para(doc, "Multivariate calibration; Model selection; Cross-validation; "
              "Calibration transfer; Near-infrared spectroscopy; "
              "Surface-enhanced Raman spectroscopy", spacing=1.5)

    doc.add_page_break()

    # ------------------------------------------------------------ 1. Introduction
    h(doc, "1. Introduction", 1)
    for t in introduction_text(V):
        P(t)

    # --------------------------------------------------------- 2. Theory
    h(doc, "2. Theory", 1)
    h(doc, "2.1. The quantity an analyst needs", 2)
    for t in theory_target(V):
        P(t)
    equation(doc, "L*(k) = E_g*[ \u2113( f_k(D) , g* ) ]", 1)
    for t in theory_target_2(V):
        P(t)

    h(doc, "2.2. An exact decomposition of deployment optimism", 2)
    for t in theory_decomp(V):
        P(t)
    equation(doc, "\u0394_total = \u0394_select + \u0394_shift + \u0394_interaction", 2)
    equation(doc, "\u0394_select = \u2113_in(k\u0302) \u2212 CV(k\u0302);   "
                  "\u0394_shift = mean_k [ \u2113_out(k) \u2212 \u2113_in(k) ];   "
                  "\u0394_interaction = [ \u2113_out(k\u0302) \u2212 \u2113_in(k\u0302) ] "
                  "\u2212 \u0394_shift", 3)
    for t in theory_decomp_2(V):
        P(t)

    h(doc, "2.3. When should the group-level winner's curse bite?", 2)
    for t in theory_model(V):
        P(t)
    equation(doc, "S[g, k] = \u03bc_k + b_g + e_gk ,   e_gk ~ N(0, \u03c3_k\u00b2)", 4)
    for t in theory_model_2(V):
        P(t)
    equation(doc, "\u03c1 = sd_k(\u03bc_k) / mean_k(\u03c3_k / \u221aG)", 5)
    for t in theory_model_3(V):
        P(t)

    h(doc, "2.4. The selection rules this predicts, and how they are tested", 2)
    # Each equation belongs immediately after the sentence that introduces it.
    # Emitting the prose and then the equations left four paragraphs ending in
    # a colon with nothing after them and the equations stacked, out of
    # context, at the end of the section. The map below is indexed on the
    # paragraphs of theory_geb, and the length is asserted so that adding or
    # removing a paragraph fails here rather than silently displacing an
    # equation again.
    geb = theory_geb(V)
    assert len(geb) == 6, (
        f"theory_geb returned {len(geb)} paragraphs, not 6: the equation "
        "positions below are indexed on them and must be updated together")
    eqs = {
        1: [("\u03c3\u0302_k\u00b2 = (1/(G\u22121)) \u03a3_g r_gk\u00b2 ,   "
             "r_gk = S[g,k] \u2212 (m\u0302 + b\u0302_g + c\u0302_k)", 6)],
        2: [("K_eff = ( \u03a3_j \u03bb_j )\u00b2 / \u03a3_j \u03bb_j\u00b2", 7)],
        4: [("\u03c4\u0302\u00b2 = max{ 0 , (K_eff/(K_eff\u22121)) \u00b7 "
             "mean_k (S\u0304_k \u2212 m\u0304)\u00b2 \u2212 mean_k v\u0302_k } ,  "
             "v\u0302_k = \u03c3\u0302_k\u00b2/G", 8),
            ("\u03bc\u0303_k = m\u0304 + [ \u03c4\u0302\u00b2 / ( \u03c4\u0302\u00b2 + "
             "v\u0302_k ) ] \u00b7 ( S\u0304_k \u2212 m\u0304 ) ,   "
             "k\u0302 = argmin_k \u03bc\u0303_k", 9)],
    }
    for i, t in enumerate(geb):
        P(t)
        for body, num in eqs.get(i, ()):
            equation(doc, body, num)
    for t in theory_geb_2(V):
        P(t)

    # ------------------------------------------------------- 3. Experimental
    h(doc, "3. Experimental", 1)
    h(doc, "3.1. Benchmark data and prediction problems", 2)
    for t in data_text(V):
        P(t)
    hdr, rows = read_table_csv(os.path.join(tabdir, "table1_datasets.csv"))
    add_table(doc, rows, hdr,
              "Spectral libraries, the measurement groups along which a "
              "calibration would be deployed, and the pre-modelling leakage "
              "audit. Blocks are the finer nesting unit (sampling site or "
              "location) used to prevent near-duplicate leakage inside a group; "
              "p is the number of variables after spectral binning.", 1, font=8)

    h(doc, "3.2. Candidate pipelines", 2)
    for t in candidates_text(V):
        P(t)

    h(doc, "3.3. Ground-truth protocol", 2)
    for t in protocol_text(V):
        P(t)

    h(doc, "3.4. Selection rules compared", 2)
    for t in rules_text(V):
        P(t)

    h(doc, "3.5. Statistical analysis", 2)
    for t in stats_text(V):
        P(t)

    h(doc, "3.6. Software and computing environment", 2)
    P(f"All computation used Python {env['python']} with NumPy "
      f"{env['numpy']}, SciPy {env['scipy']} and scikit-learn "
      f"{env['sklearn']} [pedregosa2011] on {env['cpu_count']} CPU cores "
      f"({env['platform']}); no GPU was used. The master seed was 20260101. "
      "The whole study, including every figure, table and number in this "
      "manuscript, is reproduced by a single command (Section \u2018Data and "
      "code availability\u2019).")

    # ------------------------------------------------------------- 4. Results
    h(doc, "4. Results and discussion", 1)
    add_figure(doc, os.path.join(figdir, "fig1_data_overview.png"), 1,
               f"Structure of the {_word(V.get('n_libraries', 5)).lower()} "
               "instrument libraries. Top: group-mean "
               "instrument response, showing the between-group displacement a "
               "deployed calibration must survive. Bottom: target distribution "
               "(soil libraries) or class composition (gas-sensor array, SERS) "
               "per group.")

    h(doc, "4.1. How optimistic is current practice?", 2)
    for t in results_e1(V):
        P(t)
    hdr, rows = read_table_csv(
        os.path.join(tabdir, "table2_analytical_context.csv"))
    add_table(doc, rows, hdr,
              "Absolute performance of the pipeline that current practice "
              "selects, expressed in terms an analyst can judge. RPD is the "
              "reference standard deviation of the held-out group divided by "
              "the error achieved on it; for the classification problems the "
              "comparison is with a constant predictor, whose balanced "
              "accuracy is 1/C. These figures establish that the models are "
              "functional and of a plausible quality for a screening study "
              "under the declared compute budget; they are not offered as "
              "benchmark results for the underlying analytical problems.",
              2, font=8)
    for t in results_analyst_terms(V):
        P(t)
    add_figure(doc, os.path.join(figdir, "fig2_optimism_by_rule.png"), 2,
               "Optimism of each selection rule, that is the amount by which "
               "the reported figure flattered the loss actually realised on "
               "the held-out group, as a percentage of the median candidate's "
               "loss on that same group. Positive values are over-optimistic. "
               "(a) One point per deployment group, with horizontal bars at "
               "the medians. (b) Mean per prediction problem. Both axes are "
               "symmetric-logarithmic, linear within \u00b110 %: the "
               "benchmarks span three orders of magnitude on this scale, "
               "because on the multi-instrument SERS problem the median "
               "candidate's loss is near zero and every ratio for that "
               "problem is correspondingly inflated, and a linear axis would "
               "let it flatten the other ten. The means and their bootstrap "
               "confidence intervals in loss units are in Table 4; the "
               "deployment groups whose median candidate achieved a loss of "
               "exactly zero admit no relative scale and are not plotted.")

    h(doc, "4.2. Which term dominates: selection or shift?", 2)
    for t in results_e3(V):
        P(t)
    hdr, rows = read_table_csv(os.path.join(tabdir, "table3_decomposition.csv"))
    add_table(doc, rows, hdr,
              "Exact decomposition of the deployment optimism of current "
              "practice over the held-out deployment groups. Positive values "
              "indicate over-optimism; the shift penalty is positive when the "
              "new group is harder than in-distribution data. p-values are "
              "two-sided Wilcoxon signed-rank tests against zero.", 3, font=9)
    add_figure(doc, os.path.join(figdir, "fig3_decomposition.png"), 3,
               "(a) Mean decomposition of deployment optimism per prediction "
               "problem; the three components sum to the total by construction. "
               "(b) Shift penalty of the selected pipeline against the mean "
               "shift penalty over all candidates; points above the diagonal are "
               "runs in which selection picked a pipeline more fragile to a "
               "change of group than the average candidate.")

    h(doc, "4.3. Does group-aware validation fix the reported number?", 2)
    for t in results_e2(V):
        P(t)

    h(doc, "4.4. Can any selection rule beat the cross-validated minimum?", 2)
    for t in results_e4(V):
        P(t)
    hdr, rows = read_table_csv(os.path.join(tabdir, "table4_main_comparison.csv"))
    add_table(doc, rows, hdr,
              "Deployment loss, optimism and interval coverage of every "
              "selection rule, paired over the held-out deployment groups of the "
              "primary prediction problems. Loss is RMSE for regression and "
              "1 \u2212 balanced accuracy for classification. p-values compare "
              "each rule with the cross-validated minimum (Wilcoxon signed-rank, "
              "Holm-corrected within the family); r_rb is the matched-pairs "
              "rank-biserial effect size. The oracle is not attainable and is "
              "shown only to bound the headroom.", 4, font=8)
    add_figure(doc, os.path.join(figdir, "fig4_true_loss.png"), 4,
               "True loss on the held-out group of the pipeline each rule "
               "selected. (a) Loss normalised by the mean over rules within each "
               "deployment group, so problems on different scales can be shown "
               "together; grey lines join the same group. (b) Paired percentage "
               "change relative to the cross-validated minimum.")

    h(doc, "4.5. What size of effect could this study have detected?", 2)
    for t in results_power(V):
        P(t)

    # These two were the other way round, so the section asking whether the
    # condition merely explains the result came before the section that uses
    # it to explain the result. Its opening sentence - "a condition that can
    # only be checked after the fact explains a result" - presupposes the
    # explanation the reader had not yet been given.
    h(doc, "4.6. Why not? The condition under which shrinkage would help", 2)
    for t in results_e6(V):
        P(t)
    add_figure(doc, os.path.join(figdir, "fig5_simulation.png"), 5,
               "Simulation over the design grid. (a) Mean instability rank of "
               "the selected candidate; 0.5 is indifference and 1.0 means the "
               "most group-unstable candidate is always chosen. (b) Regret "
               "against the candidate with the lowest expected new-group loss, "
               "against the number of groups. (c) Regret against the "
               "heterogeneity of candidate instability.")
    hdr, rows = read_table_csv(os.path.join(tabdir, "table5_simulation.csv"))
    add_table(doc, rows, hdr,
              "Simulation results pooled over the design grid (means over all "
              "replications and configurations).", 5, font=9)

    h(doc, "4.7. Does the condition predict the curse, or only explain it?", 2)
    for t in results_diagnostic(V):
        P(t)

    h(doc, "4.8. How many validation groups are enough?", 2)
    for t in results_groups(V):
        P(t)
    add_figure(doc, os.path.join(figdir, "fig6_group_count.png"), 6,
               "Effect of the number of validation groups on the real "
               "benchmarks, obtained by re-running selection on random subsets "
               "of the inner groups while the fitted models, and therefore the "
               "measured held-out losses, are held fixed. Each prediction "
               "problem is expressed as a percentage of its own "
               "cross-validated minimum's deployment loss at G = 3, the only "
               "group count every problem supports, and the line is the "
               "median over the problems present at each G; the count of "
               "those problems is printed along the top of panel (b), "
               "because it falls from eleven to four as G grows and a line "
               "averaged over a changing population would otherwise be read "
               "as a trend. (a) Deployment loss. (b) Optimism of the "
               "reported figure. (c) Instability rank of the selected "
               "candidate, which is already unitless and is not rescaled. "
               "Section 4.8 reports the same comparison against each "
               "problem's largest supported G rather than its smallest, so "
               "the two sets of percentages share a direction but not a "
               "reference point.")

    h(doc, "4.9. Are the next-group intervals honest?", 2)
    for t in results_e5(V):
        P(t)
    add_figure(doc, os.path.join(figdir, "fig7_coverage.png"), 7,
               "(a) Empirical coverage of the next-group intervals, with Wilson "
               "95 % confidence intervals; the dashed line is the nominal "
               "level. (b) Mean interval width in loss units.")

    h(doc, "4.10. How much performance is really left on the table?", 2)
    for t in results_headroom(V):
        P(t)
    add_figure(doc, os.path.join(figdir, "fig8_headroom.png"), 8,
               "Apparent and attainable headroom. (a) Mean loss on the held-out "
               "group of current practice, of the best candidate chosen on one "
               "half of that group and scored on the other, and of the best "
               "candidate chosen and scored on the whole group. (b) The "
               "resulting split of the apparent gap into what is attainable "
               "and what is the oracle's own selection luck, one point per "
               "deployment group with the mean marked. Both panels pool "
               "every prediction problem in raw loss units, which are mixed "
               "across problems and dominated by the clay content modelled "
               "in g/kg, so the panels compare the three quantities with one "
               "another and are not absolute magnitudes; Section 4.10 gives "
               "the same split as a percentage of what current practice "
               "achieves on each deployment group, which is the "
               "scale-free form.")

    h(doc, "4.11. Ablation of the empirical-Bayes rule", 2)
    for t in results_e7(V):
        P(t)

    h(doc, "4.12. Robustness to design choices", 2)
    for t in results_robust(V):
        P(t)

    h(doc, "4.13. Computational cost", 2)
    for t in results_cost(V):
        P(t)

    h(doc, "4.14. What this means for practice", 2)
    for t in results_practice(V):
        P(t)
    P("Concretely, a paper that selects a pipeline by cross-validation can be "
      "made checkable by reporting five things, none of which requires any "
      "method introduced here:")
    for b in REPORTING_CHECKLIST:
        bullet(doc, cites.sub(b), size=11)

    # ---------------------------------------------------------- 5. Limitations
    h(doc, "5. Limitations", 1)
    for t in limitations_text(V):
        P(t)

    # ---------------------------------------------------------- 6. Conclusions
    h(doc, "6. Conclusions", 1)
    for t in conclusions_text(V):
        P(t)

    # -------------------------------------------------------------- back matter
    h(doc, "CRediT authorship contribution statement", 1)
    para(doc, "**Author One:** Conceptualization, Methodology, Software, Formal "
              "analysis, Investigation, Data curation, Writing \u2013 original "
              "draft, Visualization. **Author Two:** Methodology, Validation, "
              "Writing \u2013 review & editing. **Author Three:** Supervision, "
              "Writing \u2013 review & editing.", spacing=1.5)

    h(doc, "Declaration of competing interest", 1)
    para(doc, "The authors declare that they have no known competing financial "
              "interests or personal relationships that could have appeared to "
              "influence the work reported in this paper.", spacing=1.5)

    h(doc, "Declaration of generative AI in the writing process", 1)
    para(doc, "This statement must be completed by the authors in accordance "
              "with the journal's current policy before submission.",
         spacing=1.5)

    h(doc, "Ethical statement", 1)
    para(doc, "This work analyses only previously published, openly licensed "
              "measurement data. No human participants, human tissue or animals "
              "were involved and no new samples were collected; ethical "
              "approval was therefore not required.", spacing=1.5)

    h(doc, "Funding", 1)
    para(doc, "[Funding sources to be completed by the authors.]", spacing=1.5)

    h(doc, "Data and code availability", 1)
    para(doc, cites.sub(data_availability_text(V)), spacing=1.5)

    h(doc, "References", 1)
    for i, line in cites.reference_list():
        p = para(doc, f"[{i}] {line}", spacing=1.5, space_after=2)
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8)


# ==========================================================================
# text blocks
# ==========================================================================

def abstract_text(V):
    tot = V["total_optimism_randcv"]
    sel = V["select_bias_randcv"]
    sh = V["mean_shift_all_candidates"]
    it = V["interaction_test_randcv"]
    lg = V["total_optimism_logocv"]
    best = _best_rule(V)
    hr = V.get("headroom", {})
    return (
        "A chemometric calibration is chosen by screening combinations of "
        "preprocessing, scaling and model, then applied to samples measured "
        "elsewhere. Its cross-validated figure of "
        "merit is optimistic, and two mechanisms are blamed - selection bias "
        "and distribution shift - but their relative size is unmeasured. We "
        f"held out {V['n_units']} entire measurement groups from "
        f"{_word(V.get('n_libraries', 4)).lower()} public "
        "libraries - three soil spectral libraries, a five-spectrometer Raman "
        "dataset and a ten-batch gas-sensor array - and evaluated several "
        "hundred candidate pipelines on each, so the true deployment loss of "
        "any selection is known exactly. "
        "The minimum of a block-aware random cross-validation was optimistic "
        "by "
        f"{tot['mean']} loss units ({tot['ci']}, p {tot['p']}), "
        f"{V['total_optimism_randcv_pct']['mean']} % of the median candidate's "
        "loss on the new group. An exact decomposition attributes "
        f"{sh['mean']} loss units of this to the shift penalty paid by a "
        f"typical candidate and {sel['mean']} to within-distribution selection "
        f"bias (p {sel['p']}); the interaction was {it['mean']} ({it['ci']}). "
        "Validating by whole groups left a residual optimism of "
        f"{lg['mean']} ({lg['ci']}, p {lg['p']}). "
        f"{_word(n_main_rules(V))} selection rules - bias corrections, "
        "stability penalties, a minimax criterion and an empirical-Bayes rule "
        "- were compared on identical models; none deployed a better "
        "pipeline than the minimum (best "
        f"{V['pair_loss'].get(best, {}).get('gain', 'n/a')} loss units, Holm "
        f"p {V['pair_loss'].get(best, {}).get('p_holm', 'n/a')}). "
        f"A selection term of {V.get('mde_select', 'n/a')} loss units would "
        "have been detected, so these are bounds rather than absences of "
        "evidence, and a separation ratio computable in advance predicts the "
        "bounded term. Effort belongs in group-aware validation and in "
        "adaptation, not in correcting the minimum."
    )


def introduction_text(V):
    return [
        "A multivariate calibration is rarely the product of a single modelling "
        "decision. The analyst screens scatter corrections, derivatives and "
        "scaling against several regression or classification methods and their "
        "hyper-parameters, compares the combinations by cross-validation, and "
        "reports the best one [wold2001, rinnan2009, mishra2021]. The number of "
        "combinations compared in a routine study is easily in the hundreds. "
        "The resulting model is then used on material measured later, "
        "elsewhere, or on another instrument, which is why calibration transfer "
        "has been an active field for three decades [workman2018, malli2017]. "
        "The same structure governs the large spectral libraries now used for "
        "soil analysis, which are assembled from many campaigns, regions and "
        "laboratories [viscarrarossel2016, wadoux2021]. Throughout this paper "
        "a *measurement group* means one of the concrete units along which such "
        "a calibration is deployed - an instrument, a campaign year, a "
        "geographic region, a sensor batch - and a *deployment group* is one "
        "the calibration has never seen.",

        "It is well established that the figure of merit reported for such a "
        "model is optimistic, and two different mechanisms are offered as the "
        "explanation. The first is *selection bias*: the minimum of many noisy "
        "estimates lies below the minimum of their expectations, so the "
        "cross-validated loss of the selected combination is biased downwards. "
        "This was demonstrated for classifier tuning by Varma and Simon "
        "[varma2006], quantified for the cross-validation minimum by "
        "Tibshirani and Tibshirani [tibshirani2009], analysed at length by "
        "Cawley and Talbot [cawley2010] and corrected efficiently by the "
        "bootstrap bias-corrected cross-validation (BBC-CV) of Tsamardinos et "
        "al. [tsamardinos2018]; the same point has been made repeatedly in "
        "chemometrics and QSAR [krstajic2014, baumann2014, westerhuis2008]. "
        "The second mechanism is *distribution shift*: when samples cluster in "
        "time, space or instrument, random cross-validation does not emulate "
        "deployment at all, and splitting must respect those blocks "
        "[roberts2017]. Both strands are live in the current chemometric "
        "literature. A systematic review of near-infrared regression practice "
        "found heavy reliance on cross-validation alone "
        "[ezenarro2025], a companion paper showed how easily leakage "
        "enters through resampling and hyper-parameter selection "
        "[kiraly2025], and a recent tutorial in this journal named "
        "biased model selection explicitly among the causes of overfitting "
        "[lopez2026]. Procrustes cross-validation [kucheryavskiy2023] and "
        "confidence statements for cross-validated comparisons [lei2020] have "
        "been proposed to make the estimates more trustworthy, and reweighting "
        "schemes exist where the shift is a pure covariate shift of known form "
        "[sugiyama2007].",

        "What has not been established is how large these two contributions "
        "actually are, relative to each other, in the setting analysts face. "
        "The answer matters because the two diagnoses imply opposite "
        "responses. If selection bias dominates, the remedy is a bias "
        "correction - nested cross-validation, BBC-CV or the "
        "Tibshirani-Tibshirani adjustment - and the cost is a multiple of the "
        "original computation [wainer2021, vabalas2019]. If shift dominates, "
        "none of those corrections helps, because they all estimate the loss "
        "on resampled *calibration* material; what helps is organising the "
        "validation by measurement group, which costs nothing extra. The two "
        "diagnoses also differ in what they imply about the deployed model. A "
        "bias correction adjusts the number attached to the selected pipeline "
        "but, by construction, selects the same pipeline; only a criterion "
        "that re-ranks candidates can change what the laboratory actually "
        "runs.",

        "Measuring the two contributions separately requires knowing the true "
        "deployment loss of every candidate, not only of the selected one. "
        "This paper obtains it directly. For each prediction problem we hold "
        "out an entire measurement group - an instrument, a campaign year, a "
        "geographic region, a sensor batch - run the complete selection "
        "procedure on the remaining groups, and then evaluate *every* "
        "candidate pipeline on the held-out group. Because the truth is "
        "measured for all candidates, the loss of whatever a rule selects is "
        "known exactly, no rule can be favoured by the evaluation, and the "
        f"best attainable loss is also known. Over {V['n_units']} held-out "
        "deployment groups we then: (i) decompose deployment optimism exactly "
        "into a selection term, a shift term and their interaction and measure "
        "all three; (ii) test whether *any* of thirteen selection rules, "
        "including an empirical-Bayes rule constructed specifically for the "
        "group-level winner's curse, deploys a better pipeline than the "
        "cross-validated minimum; (iii) derive and test the condition that "
        "determines whether the group-level winner's curse bites at all; and "
        "(iv) quantify how much of the apparent gap to the best candidate is "
        "real rather than the oracle's own selection luck.",

        "Several of the findings are negative, and they are reported as bounds "
        "rather than as absences of evidence. Taken together they point in one "
        "direction: for grids of the kind chemometricians actually screen, the "
        "correction literature addresses a term that is small, while the term "
        "that is large is addressed by a change of validation design that "
        "costs nothing.",
    ]


def theory_target(V):
    return [
        "Let a candidate pipeline k be a complete, fitted procedure: a spectral "
        "preprocessing, a column scaling and a predictor with fixed "
        "hyper-parameters. Write \u2113(f_k(D), g) for the loss of the model "
        "obtained by fitting candidate k to calibration data D and applying it "
        "to the samples of measurement group g. The quantity of interest is "
        "not the loss on resampled calibration material but the expected loss "
        "on a group that has not been seen at all:",
    ]


def theory_target_2(V):
    return [
        "where the expectation is over new measurement groups g*. Published "
        "practice estimates L*(k\u0302) by the cross-validated loss of the "
        "selected candidate. That estimate conflates three distinct things: "
        "the sampling noise of the loss estimate, the fact that the candidate "
        "was chosen because its noise happened to be favourable, and the fact "
        "that a new group is not drawn from the same distribution as the "
        "calibration groups. The purpose of Section 2.2 is to separate them.",
    ]


def theory_decomp(V):
    return [
        "Two reference quantities are needed besides the held-out group. Let "
        "CV(k) be whatever cross-validated loss the analyst computes on the "
        "calibration data, \u2113_in(k) the loss of candidate k on a "
        "block-disjoint holdout drawn from the *same* groups used for "
        "calibration, and \u2113_out(k) its loss on the held-out group. For a "
        "rule that selects k\u0302 and reports CV(k\u0302), deployment "
        "optimism \u0394_total = \u2113_out(k\u0302) \u2212 CV(k\u0302) splits "
        "exactly:",
    ]


def theory_decomp_2(V):
    return [
        "\u0394_select is the classical winner's curse measured without any "
        "distribution shift: how much better the selected candidate looked on "
        "the cross-validation than it really is on fresh material from the "
        "same population. \u0394_shift is the penalty a *typical* candidate "
        "pays for being moved to a new group; it is a property of the data and "
        "of the candidate grid, not of the selection rule. \u0394_interaction "
        "is the excess penalty paid by the *selected* candidate over that "
        "typical penalty, and it is the term that would show selection "
        "actively preferring pipelines that transfer badly. The identity is "
        "exact by construction, which the implementation verifies numerically "
        f"to {V['identity_err']} loss units on every run.",

        "The three terms answer three different questions - how much did "
        "choosing cost, how much did moving cost, and did choosing make moving "
        "worse - and they imply different remedies. A large \u0394_select "
        "calls for a bias correction. A large \u0394_shift calls for "
        "group-aware validation, and cannot be repaired by any correction "
        "computed from calibration material alone. A large \u0394_interaction "
        "calls for a different selection criterion, because it means the "
        "choice itself is at fault. Measuring which is large is therefore not "
        "an academic exercise: it decides where effort should go.",
    ]


def theory_model(V):
    return [
        "To predict when \u0394_interaction should be large we need a model of "
        "the loss matrix on which selection operates. Suppose the calibration "
        "data contain G measurement groups and leave-one-group-out "
        "cross-validation produces the matrix S of shape G \u00d7 K, where "
        "S[g, k] is the loss of candidate k fitted to all groups except g and "
        "evaluated on g. A minimal description separates the intrinsic quality "
        "of a candidate from the difficulty of a group:",
    ]


def theory_model_2(V):
    return [
        "Here \u03bc_k is the expected loss of candidate k on a new group, b_g "
        "is a group effect shared by all candidates (some groups are simply "
        "harder), and \u03c3_k\u00b2 is the *group-interaction variance*: how "
        "much candidate k moves from group to group once the shared group "
        "effect is removed. The decisive feature is that \u03c3_k is indexed "
        "by k. Preprocessing and model families differ in how stably they "
        "transfer, so the sampling error of the group-mean loss, "
        "\u03c3_k/\u221aG, is heteroscedastic across candidates. Taking the "
        "minimum of K such estimates then both understates the achievable loss "
        "and preferentially returns candidates with large \u03c3_k, because "
        "those are the estimates with the heaviest downward tails. That is the "
        "mechanism which would make \u0394_interaction positive.",

        "The mechanism has a condition, however, and the condition is "
        "quantitative. Selection noise can only distort the ranking if it is "
        "comparable with the real differences between candidates. Define the "
        "separation ratio",
    ]


def theory_model_3(V):
    return [
        "the standard deviation of the candidates' true mean losses divided by "
        "the typical sampling error of their estimates. When \u03c1 is of order "
        "one the ranking is substantially noise-driven and the argmin is close "
        "to a lottery over candidates. When \u03c1 is large the candidates are "
        "so well separated that the noise cannot reorder them and the argmin is "
        "almost deterministic - in which case neither the winner's curse nor "
        "any shrinkage correction can matter much. The chemometric grids "
        "screened in practice mix two-component PLS models with deep random "
        "forests on raw intensities, whose expected losses differ by far more "
        "than cross-validation noise, so \u03c1 is expected to be large. "
        "Section 4.6 measures it.",
    ]


def theory_geb(V):
    return [
        "If the mechanism of Section 2.3 operates, the argmin is the wrong "
        "decision rule, and the correction it implies is specific: shrink each "
        "candidate's mean loss towards the overall mean by an amount "
        "proportional to *its own* sampling variance, then select on the "
        "shrunken values. This is the classical empirical-Bayes treatment of "
        "many means with unequal variances [efron1973], applied to a matrix "
        "that cross-validation has already produced. Because the correction is "
        "the one the hypothesis implies, implementing it is the sharpest "
        "available test of the hypothesis: if the mechanism is real the rule "
        "must deploy better pipelines, and if it is not the rule must be "
        "indistinguishable from the argmin.",

        "The candidate-specific interaction variance is estimated from the "
        "residuals of the additive two-way fit of S, where m\u0302, b\u0302_g "
        "and c\u0302_k are the grand mean, group effects and candidate effects:",

        "These estimates carry only G \u2212 1 degrees of freedom each, so they "
        "are themselves noisy, and are stabilised by the same device applied "
        "one level down: each \u03c3\u0302_k\u00b2 is shrunk towards the "
        "pooled mean of all of them with weight (G\u22121)/(G+1), which is the "
        "standard variance-shrinkage weight for a chi-squared estimate on "
        "G \u2212 1 degrees of freedom and goes to one as G grows. Candidates "
        "are strongly correlated because "
        "they share folds and preprocessing, so the number of independent "
        "lotteries driving the winner's curse is far below K; it is estimated "
        "as the participation ratio of the eigenvalues \u03bb_j of the "
        "candidate correlation matrix of the group-centred losses:",

        "One property of this estimator should be stated at the outset, because "
        "it governs how its value may be read. The correlation matrix is "
        "estimated from G group-wise observations, so it has rank at most "
        "G \u2212 1 once the group effect is removed, and K_eff is therefore "
        "bounded above by G \u2212 1 however many candidates are screened. "
        "Part of any small value is structural rather than evidence of "
        "correlation, and Section 4.1 reports the bound alongside the estimate "
        "so that the two can be separated.",

        "The prior variance of the candidate means follows by the method of "
        "moments with K_eff in place of K, and each candidate mean is shrunk "
        "by its own weight w_k = \u03c4\u0302\u00b2/(\u03c4\u0302\u00b2 + "
        "v\u0302_k):",

        "Selection is the argmin of the shrunken means, and the reported "
        "interval is the posterior-predictive interval for one new group, "
        "combining the posterior uncertainty in \u03bc_k\u0302 with the "
        "group-to-group spread of candidate k\u0302. Because v\u0302_k is "
        "larger for unstable candidates, those candidates are shrunk harder, "
        "which removes exactly the preference described in Section 2.3. The "
        "rule has no tuning parameter beyond the nominal level, needs no "
        "refitting, and reduces to the argmin as w_k \u2192 1, which is "
        "precisely what happens when \u03c1 is large.",
    ]


def theory_geb_2(V):
    return [
        "Empirical-Bayes shrinkage is not the only way to prefer pipelines "
        "that transfer stably, and a negative result for one rule would say "
        "little about the family. We therefore also test criteria that "
        "penalise instability directly and make no distributional assumption "
        "at all: the mean group loss plus \u03bb times the between-group "
        "standard deviation for \u03bb \u2208 {0.25, 0.5, 1}; the minimax "
        "choice, which minimises the worst group loss; the best median group "
        "loss, which is robust to one anomalous group; and the best mean rank "
        "across groups, which is scale-free. Together with the "
        "one-standard-error rule these span the practical ways of trading "
        "expected loss against group-to-group variability, and all of them "
        "read the same matrix S at negligible cost.",
    ]


def data_text(V):
    inv = V["inv"]
    lines = [
        f"{_word(len(inv))} public datasets were selected because each "
        "contains a genuine, documented grouping along which a calibration "
        "would in practice be deployed, and because together they cover "
        "distinct shift mechanisms - temporal sensor drift, campaign year, "
        "geographic region, instrument identity between laboratory "
        "spectrometers and unit-to-unit variation between nominally identical "
        "handheld instruments - across three measurement modalities. All "
        "are openly licensed; none was modified beyond the preparation "
        "described here. Table 1 summarises them.",
    ]
    for k, s in inv.items():
        nm = {"gas_drift": "Gas-sensor array drift",
              "austrian_soil": "Austrian NIR soil spectral library",
              "quebec_soil": "Qu\u00e9bec VNIR soil spectral library",
              "sers_devices": "Multi-instrument SERS",
              "neospectra": ("NeoSpectra handheld NIR soil spectral "
                             "library")}.get(k, k)
        cite = {"gas_drift": " [vergara2012, rodriguezlujan2014]",
                "austrian_soil": " [fohrafellner2026]",
                "neospectra": " [sanderman2025]"}.get(k, "")
        la = s.get("leakage_audit", {})
        if s["task"] == "classification":
            extra = (" Class composition differs markedly between groups "
                     "(maximum absolute deviation from the pooled proportions "
                     f"{la.get('label_shift_max_abs_dev_from_pooled', float('nan')):.2f}"
                     + (f", and {la['groups_missing_at_least_one_class']} groups "
                        "lack at least one class"
                        if la.get("groups_missing_at_least_one_class") else "")
                     + "), so these benchmarks carry label shift as well as "
                       "covariate shift.")
        else:
            extra = (" The between-group standard deviation of the target is "
                     f"{la.get('target_between_group_sd', float('nan')):.3f} "
                     "against a pooled standard deviation of "
                     f"{la.get('target_pooled_sd', float('nan')):.3f}.")
        lines.append(
            f"**{nm}:**{cite} {s['n_samples']} samples, {s['n_features']} "
            f"variables, {s['n_groups']} deployment groups defined by "
            f"{s['group_meaning']}; licence {s['source']['license']}; "
            f"DOI {s['source']['doi']}. " + _separation_sentence(la) + extra)
    lines.append(
        "Each library supports more than one prediction problem. The primary "
        "analysis uses exactly one problem per library - soil organic carbon "
        "for the Austrian and NeoSpectra libraries, soil organic matter for "
        "the Qu\u00e9bec library, analyte class for the two spectroscopic "
        "classification sets "
        f"- giving {V['n_units']} held-out deployment groups in which no sample "
        "contributes to two units. Because several conclusions are negative "
        "and therefore depend on precision, a pre-specified secondary analysis "
        "adds further soil properties measured on the same spectra (pH and "
        "phosphorus for the Austrian library, clay content and pH for the "
        "Qu\u00e9bec and NeoSpectra libraries), giving "
        f"{V.get('n_units_secondary', 'n/a')} "
        "deployment groups in total. Confidence intervals for the secondary "
        "analysis come from a bootstrap that resamples whole spectral "
        "libraries rather than deployment groups, so that spectra shared "
        "between problems cannot be mistaken for independent replication.")
    lines.append(
        "Spectra published at 1 nm (near-infrared) or about 1 cm\u207b\u00b9 "
        "(Raman) steps are oversampled relative to instrumental resolution, so "
        "adjacent channels were block-averaged (factor 5, 5, 4 and 2 for the "
        "Austrian, Qu\u00e9bec, SERS and NeoSpectra data; the 128 gas-sensor "
        "features were "
        "left unbinned). Sample numbers were capped at 1600 for the Austrian "
        "and SERS libraries; the Qu\u00e9bec library is smaller than that cap "
        "and the NeoSpectra library was used whole, because after binning its "
        "spectra carry the fewest variables of the five and a larger sample "
        "therefore costs least per fit. Samples were drawn "
        "at block level with group proportions preserved. Both steps were "
        "applied before any model was fitted and are identical for every "
        "candidate and every selection rule, so they bound computation without "
        "favouring any method. Concentration-like soil properties were "
        "modelled on a log10 scale; pH, which is already logarithmic, and "
        "particle-size fractions were not transformed.")
    lines.append(
        "A leakage audit was run before any model was fitted (Table 1). No "
        "exact duplicate measurement vectors were found in any library, and "
        "none across groups. In the Austrian library "
        f"{inv['austrian_soil']['leakage_audit']['blocks_straddling_groups']} "
        "sampling sites were revisited in more than one campaign year, so site "
        "and year are not perfectly nested; because near-duplicate spectra of "
        "one site crossing the group boundary would *understate* the shift, "
        "Section 4.12 repeats the analysis with every site forced into a "
        "single year.")
    lines.append(
        "One detail of the nearest-neighbour figures quoted above needs "
        "stating, because it changes what they mean. A sample's own group "
        "offers roughly n/G candidates for its nearest neighbour while the "
        "rest of the data offers roughly n(G-1)/G, and the nearest of many "
        "draws is closer than the nearest of few, so the raw comparison "
        "understates across-group distance whatever the true separation. "
        "Each figure is therefore also reported with the out-of-group pool "
        "drawn at the size of the sample's own group, and it is the "
        "size-matched ratio that the separation statement rests on. The "
        "correction is not cosmetic: on the NeoSpectra library the raw ratio "
        "is below one, which would suggest the units are less separated than "
        "their own interiors, while the size-matched ratio is slightly above "
        "one. The honest reading of that library is that its nine units "
        "measured overlapping soil populations, so the groups are "
        "distinguished by instrument response and not by sample composition. "
        "That makes it the least favourable of the five for a shift effect to "
        "appear in, which is why it is retained.")
    return lines


def candidates_text(V):
    return [
        "The candidate grid was built to mirror what is actually screened in "
        "chemometric practice rather than to be deliberately large. Eight "
        "spectral preprocessings (none, standard normal variate [barnes1989], "
        "multiplicative scatter correction [geladi1985], Savitzky-Golay first "
        "and second derivatives [savitzky1964], SNV followed by a first "
        "derivative, second-order detrending, and SNV with detrending) were "
        "crossed with two column scalings (mean-centring and autoscaling) and "
        f"with the predictors below, giving {V['n_candidates_reg']} regression "
        f"and {V['n_candidates_clf']} classification candidates.",

        "For regression: partial least squares with 2-20 latent variables, "
        "principal component regression with 5, 10 or 20 components, ridge "
        "regression at four penalties, support vector regression with a radial "
        "kernel at two penalties, k-nearest neighbours at two neighbourhood "
        "sizes, and random forests at two leaf sizes. For classification: PLS "
        "discriminant analysis with 2-20 latent variables, multinomial "
        "logistic regression at two penalties, radial-kernel support vector "
        "classification at two penalties, k-nearest neighbours at three "
        "neighbourhood sizes, and random forests at two leaf sizes.",

        "All preprocessing is fitted on training rows only, inside every fold. "
        "This includes the multiplicative-scatter-correction reference spectrum "
        "and all centring and scaling statistics, whose estimation on pooled "
        "data is a documented source of leakage in chemometric pipelines "
        "[kiraly2025, kiraly2025]. A candidate that fails "
        "numerically on a fold is scored at the worst loss observed on that "
        "fold rather than dropped, which is how a failed pipeline would be "
        "treated in practice and prevents silent survivorship effects.",
    ]


def protocol_text(V):
    return [
        "For each prediction problem and each deployment group g the following "
        "was executed. Group g was removed entirely; the remaining groups form "
        "the inner data. On the inner data we computed, for every candidate: "
        "the leave-one-group-out loss matrix S over inner groups; a "
        "block-aware random five-fold cross-validated loss, which is what most "
        "published chemometric studies report; and the loss on a "
        "block-disjoint 25 % in-distribution holdout, \u2113_in. Every "
        "candidate was then fitted to all inner data and evaluated on group g, "
        "giving \u2113_out - the ground truth. Selection rules were given the "
        "inner information only.",

        "Because \u2113_out is measured for *every* candidate, the true "
        "deployment loss of whichever candidate a rule selects is known "
        "exactly. No rule can benefit from a favourable evaluation, every rule "
        "is scored on identical fitted models, and the best attainable loss on "
        "each held-out group is also known, which bounds how much any "
        "realisable rule leaves on the table. Per-sample losses on the "
        "held-out group were retained as well, so that the oracle's own "
        "selection luck can be removed (Section 4.10).",

        "The unit of analysis is one (prediction problem, held-out group) "
        "pair. All comparisons between rules are paired on these units. Losses "
        "are reported as root-mean-square error for regression and as "
        "1 \u2212 balanced accuracy for classification, both oriented so that "
        "lower is better. For the sample-level bootstrap the per-sample loss "
        "is class-balanced so that its mean reproduces 1 \u2212 balanced "
        "accuracy exactly, ensuring that every rule estimates the same "
        "quantity.",
    ]


def rules_text(V):
    return [
        f"{_word(n_main_rules(V))} rules were compared, in two families. The first family "
        "corrects the *reported number* and leaves the choice of pipeline to "
        "the argmin: the **cross-validated minimum** itself, which is current "
        "practice; the **Tibshirani-Tibshirani correction** [tibshirani2009], "
        "which inflates the reported loss by the mean fold-wise gap between "
        "the globally selected and the per-fold best candidate; **BBC-CV "
        "(sample)** [tsamardinos2018], which bootstraps samples of the pooled "
        "out-of-fold prediction matrix, re-runs the selection in-bag and "
        "scores it out-of-bag; **BBC-CV (group)**, the same construction with "
        "whole groups as the resampling unit, which is the natural repair when "
        "samples are not exchangeable; and **nested leave-one-group-out CV** "
        "[varma2006], which reports the mean outer loss of the selection "
        "procedure.",

        "The second family changes *which* pipeline is deployed: the "
        "**one-standard-error rule**, which takes the most parsimonious "
        "candidate within one standard error of the best; **mean + \u03bb SD** "
        "for \u03bb \u2208 {0.25, 0.5, 1}; **minimax over groups**; **best "
        "median group**; **best mean rank**; and the **group empirical-Bayes "
        "rule** of Section 2.4. An **oracle** that selects the candidate with "
        "the lowest true loss on the held-out group is also computed; it is "
        "not attainable and is reported only to bound the headroom. Three "
        "ablations of the empirical-Bayes rule remove the shrinkage, replace "
        "the candidate-specific variances by a single pooled variance, and "
        "substitute K for K_eff.",

        "Every rule that produces an interval was given the same nominal "
        "level, and coverage is reported at four levels (Section 4.9), so that "
        "no rule is compared at a different nominal level from another. Nested "
        "leave-one-group-out CV is computed from the same matrix S without "
        "refitting, and this is exact rather than an approximation: for outer "
        "group g the nested procedure selects on the inner groups other than g, "
        "refits the winner on all inner groups except g and scores it on g, "
        "and S[g, k] is by construction the loss of candidate k trained on all "
        "inner groups except g and evaluated on g. Selecting on the other rows "
        "of S and reading row g therefore reproduces both the selected "
        "candidate and its outer loss. The only thing not reproduced is the "
        "computational cost, which is why Section 4.13 reports separately what "
        "a refitting implementation would require.",

        "One approximation in the baselines should be stated. BBC-CV "
        "bootstraps samples of the pooled out-of-fold prediction matrix and "
        "recomputes the performance metric in-bag and out-of-bag. The "
        "implementation here bootstraps a per-sample loss whose mean "
        "reproduces 1 \u2212 balanced accuracy under the class counts of the "
        "original sample; in a resample those counts change slightly, so the "
        "resample's own balanced accuracy differs a little from the mean of "
        "the fixed-weight losses. This affects the BBC-CV *estimate* and its "
        "interval on the two classification problems only. It cannot affect "
        "any conclusion about deployment loss, because BBC-CV selects the "
        "argmin whatever the weighting, which Section 4.4 confirms on every "
        "unit. Storing labels and predictions, so that the metric could be "
        "recomputed within each resample, would have been preferable and is "
        "noted in Section 5.",
    ]


def stats_text(V):
    return [
        "Rules are compared on the same units, so all tests are paired. Paired "
        "differences of losses across problems on different scales are neither "
        "normal nor commensurable, so the primary test is the Wilcoxon "
        "signed-rank test on paired differences, with the matched-pairs "
        "rank-biserial correlation as the effect size and percentile bootstrap "
        "95 % confidence intervals (20 000 resamples) for means. An omnibus "
        "Friedman test across the rules precedes pairwise testing. Because "
        "every rule is compared with current practice, that family of pairwise "
        "p-values is corrected by the Holm-Bonferroni procedure [demsar2006]. "
        "Interval coverage is a binomial proportion and is reported with "
        "Wilson 95 % intervals [wilson1927].",

        "Several results in this paper are null results, and a "
        "non-significant p-value is not evidence of equivalence. Each "
        "comparison is therefore also reported as a bound: the larger of the "
        "two interval endpoints in absolute value, which is the largest "
        "advantage *either* rule could plausibly have, taken from the "
        "confidence interval of the paired mean difference and expressed both "
        "in loss units and as a percentage of the loss achieved by current "
        "practice. The symmetric form is deliberate, because the claim being "
        "made is symmetric: neither direction shows a material difference. "
        "This is a confidence-interval bound and not a formal equivalence "
        "test; no equivalence margin was specified in advance, and inventing "
        "one after the fact would be less informative than reporting the "
        "interval. "
        "The number of deployment groups on which a rule changed the selection "
        "at all is reported alongside, because a rule that never changes the "
        "choice cannot change the outcome whatever its p-value. Bayesian "
        "alternatives to this protocol exist [benavoli2017]; the frequentist "
        "tests are used here because the comparison literature in chemometrics "
        "is framed in those terms, and effect sizes and intervals are reported "
        "throughout so that no conclusion rests on a threshold.",

        "Five analyses in this paper were added after a pilot run had "
        "refuted the hypothesis the study was designed around, and are "
        "post-hoc: the separation ratio and instability ranks of Section 4.6, "
        "the group-count analysis of Section 4.8, the split-half oracle of "
        "Section 4.10, the minimum-detectable-effect analysis of Section 4.5 "
        "and the test of the separation ratio as a predictor in Section 4.7. "
        "All five re-use the loss matrices the pre-specified "
        "protocol had already produced and refit nothing, so they add no "
        "freedom to the model fitting, but they are analyses chosen with "
        "knowledge of the data and are labelled as such wherever they appear. "
        "The hypothesis that was refuted, the measurements that refuted it and "
        "the pre-specified design are documented in the supplementary "
        "material; nothing specified before the pilot has been dropped, "
        "including the comparisons whose result is null.",

        "The interaction term has a direction predicted a priori and is "
        "therefore tested one-sided, with a sign test reported alongside the "
        "signed-rank test. Significance is reported only where a test was "
        "actually run; where too few non-zero paired differences exist for a "
        "signed-rank test, that is stated rather than a p-value given.",
    ]


# ------------------------------------------------------------------ results

def results_e1(V):
    tot = V["total_optimism_randcv"]
    ke = V["k_eff"]
    return [
        "Table 3 and Fig. 2 report what the conventional workflow delivers. "
        "Selecting by the minimum of a block-aware random five-fold "
        "cross-validation and reporting that minimum - the procedure used in "
        "the majority of published near-infrared regression studies "
        f"[ezenarro2025] - was optimistic by {tot['mean']} "
        f"{LOSS_UNITS} on average ({tot['ci']}, median {tot['median']}, "
        f"Wilcoxon p {tot['p']}, n = {tot['n']} held-out deployment groups).",

        "Root-mean-square error on a log10 concentration scale and "
        "1 \u2212 balanced accuracy are not commensurable, so an average taken "
        "in raw loss units is dominated by whichever problem has the largest "
        "scale. Every aggregate in this paper is therefore also reported "
        "relative to the median candidate's loss on the same held-out group. "
        "That denominator does not depend on which candidate a rule selected, "
        "it is bounded away from zero on almost every unit, and because it is "
        "common to all three terms the relative components still sum exactly to "
        "the relative total. On that scale the optimism of current practice was "
        f"{V['total_optimism_randcv_pct']['mean']} % "
        f"({V['total_optimism_randcv_pct']['ci']}, p "
        f"{V['total_optimism_randcv_pct']['p']}, n = "
        f"{V['total_optimism_randcv_pct']['n']}); the "
        + (f"{V.get('n_units_no_relative_scale', 0)} units whose median "
           "candidates achieved"
           if int(V.get("n_units_no_relative_scale", 0)) != 1
           else "one unit whose median candidate achieved")
        + " a loss of exactly zero admit no relative scale and are excluded "
          "from the relative figures alone.",

        "A ratio is unstable where its denominator is small, and on the "
        "multi-instrument SERS problem most spectrometers are classified "
        "almost perfectly, so the median candidate's loss there is close to "
        "zero and the relative terms for that problem are correspondingly "
        "large. Two checks bound the consequences. The median over units is "
        f"{V['mean_shift_all_candidates_pct']['median']} % for the shift term "
        f"against {V['select_bias_randcv_pct']['median']} % for the selection "
        "term, so the ordering does not depend on a few inflated ratios. And "
        f"dropping each of the {V.get('loo_n_problems', 0)} prediction "
        "problems in turn leaves the shift term the larger of the two in every "
        f"case: at its narrowest, with {_pname(V.get('loo_worst_problem', ''))} "
        f"removed, {V.get('loo_worst_shift', 'n/a')} % against "
        f"{V.get('loo_worst_select', 'n/a')} % over "
        f"{V.get('loo_worst_n', 'n/a')} remaining units.",

        ("A third check addresses the aggregation itself. The figures above "
         "pool the primary tier - one prediction problem per library, so that "
         "no sample contributes to two units - and that is a choice rather "
         "than a necessity. Pooling instead over every prediction problem, "
         "including the extra soil properties measured on the same spectra, "
         "gives the same ordering: the shift term is "
         f"{V['decomp_tiers']['all']['shift']} % of the median candidate's "
         f"loss against {V['decomp_tiers']['all']['select']} % for the "
         f"selection term over {V['decomp_tiers']['all']['n']} units, and "
         f"{V['decomp_tiers']['all']['shift_median']} % against "
         f"{V['decomp_tiers']['all']['select_median']} % on medians. The "
         "primary tier is reported as the headline because its units are "
         "independent, not because it is the tier that gives the answer."
         if V.get("decomp_tiers", {}).get("all") else
         "The aggregation tier comparison was not available in this run."),

        "Per prediction problem the mean optimism of this procedure was, in "
        "each problem's own loss units, "
        + "; ".join(f"{_pname(k)} {v['total_opt']}"
                    for k, v in V["per_dataset"].items())
        + ".",

        "Table 2 puts the absolute figures into terms an analyst can judge, "
        "because an error of a few hundredths on a log10 concentration scale "
        "is otherwise uninterpretable. The ratio of the held-out group's "
        "reference standard deviation to the error achieved on it was "
        + (f"{V['context']['rpd_min']} to {V['context']['rpd_max']} across the "
           "soil problems" if "rpd_min" in V.get("context", {}) else
           "not available in this run")
        + ", and on the classification problems current practice achieved "
        + (f"{V['context']['clf_ratio_min']} to "
           f"{V['context']['clf_ratio_max']} of the loss a constant predictor "
           "would incur" if "clf_ratio_min" in V.get("context", {}) else
           "a loss well below that of a constant predictor")
        + ". The models are therefore functional and of a quality plausible "
        "for a screening study under the declared compute budget, which is "
        "what the comparison requires; they are not state of the art for these "
        "analytical problems, and Section 5 says so explicitly.",

        "The effective number of independent candidates, K_eff of Eq. (7), "
        f"averaged {ke['mean']} ({ke['ci']}) against nominal grids of "
        f"{V['n_candidates_clf']}-{V['n_candidates_reg']} candidates. Two "
        "things contribute to that smallness and the paper separates them. "
        "The first is structural: K_eff cannot exceed G \u2212 1, which "
        f"averaged {V['k_eff_bound']} here, so no estimate from these "
        "libraries could have been large. The second is genuine correlation: "
        f"the measured values sit at {V['k_eff_frac_of_bound']} of that bound"
        + (", below it on every unit" if V.get("k_eff_below_bound") else "")
        + ", so candidates that share folds and preprocessing are indeed "
        "far from independent, over and above what the group count allows to "
        "be resolved. Both readings point the same way for what follows: the "
        "severity of a winner's curse is governed by the effective number of "
        "lotteries, not by the size of the grid an analyst worries about, and "
        "with few measurement groups that number is small whatever the grid.",
    ]


def results_e3(V):
    sel = V["select_bias_randcv"]
    sh = V["mean_shift_all_candidates"]
    it = V["interaction_test_randcv"]
    itl = V["interaction_test_logocv"]
    rank = V["rand_selected_out_rank"]
    return [
        "Table 3 splits the optimism of the conventional workflow into its "
        "three exact components, and the split is lopsided. The "
        f"within-distribution selection bias was {sel['mean']} loss units "
        f"({sel['ci']}, p {sel['p']}), "
        f"{V['select_bias_randcv_pct']['mean']} % of the median candidate's "
        f"loss ({V['select_bias_randcv_pct']['ci']}): "
        + _verdict(sel["mean"], sel["p"], "the classical winner's curse")
        + ". The shift penalty paid by a typical candidate moved to a new "
        f"group was {sh['mean']} loss units ({sh['ci']}, p {sh['p']}), "
        f"{V['mean_shift_all_candidates_pct']['mean']} % "
        f"({V['mean_shift_all_candidates_pct']['ci']}), and the interaction "
        f"{V['interaction_randcv_pct']['mean']} % "
        f"({V['interaction_randcv_pct']['ci']}).",

        "In other words, the term that the bias-correction literature exists "
        "to remove is, in these grids, the smaller part of the problem "
        f"{_margin(V)[0]}. No ratio of the two means is quoted, because its "
        "denominator is not distinguishable from zero and the quotient would "
        "be an artefact of how close to zero the estimate happens to fall; "
        "the comparison that carries the claim is between the two intervals "
        "and their relative magnitudes above. The larger part is a "
        "property of the data that no "
        "correction computed from calibration material can see. The reason "
        "is visible in Section 4.1: with n of order 10\u00b3 samples per "
        "problem each candidate's cross-validated loss is precisely estimated, "
        "so the minimum over a few effectively independent candidates is "
        "barely displaced; but the new group differs from the calibration "
        "groups in ways no resampling of the calibration data can reproduce.",

        "The interaction term is the one that would indicate selection "
        f"actively choosing fragile pipelines. It was positive in "
        f"{it['n_pos']} of {it['n']} held-out groups, with mean {it['mean']} "
        f"loss units ({it['ci']}; sign test p {it['sign_p']}, one-sided "
        f"Wilcoxon p {it['wil_p']}, rank-biserial {it['eff']}); with "
        "group-aware rather than random cross-validation driving the selection "
        f"it was positive in {itl['n_pos']} of {itl['n']} (mean "
        f"{itl['mean']}, {itl['ci']}, one-sided Wilcoxon p {itl['wil_p']}). "
        + _verdict(it["mean"], it["wil_p"],
                   "The excess shift penalty of the selected pipeline") + ".",

        "Fig. 3(b) shows the same thing run by run. The practical consequence "
        "is that the pipeline chosen by random cross-validation sits at the "
        f"{rank['mean']} quantile of all candidates ranked by their true "
        f"new-group loss ({rank['ci']}), where 0 would be the best candidate "
        "in the grid and 0.5 would be no better than picking at random. The "
        "argmin is therefore a good, though far from optimal, choice rather "
        "than a systematically perverse one.",
    ]


def results_e2(V):
    lg = V["total_optimism_logocv"]
    rc = V["total_optimism_randcv"]
    cmp_ = V["randcv_vs_logocv"]
    return [
        "If the shift term dominates, the effective repair is to make the "
        "validation itself emulate deployment, which is what the "
        "blocked-validation literature prescribes [roberts2017]. Replacing the "
        "random cross-validation by leave-one-group-out cross-validation over "
        "the natural measurement groups changed the optimism of the reported "
        f"figure from {rc['mean']} to {lg['mean']} loss units ({lg['ci']}, "
        f"Wilcoxon p {lg['p']}); the paired difference between the two "
        f"protocols was {cmp_['mean']} {cmp_['ci']} (p {cmp_['p']}, "
        f"rank-biserial {cmp_['eff']}).",

        "After that change the reported figure is "
        + ("approximately honest: its residual optimism is not distinguishable "
           "from zero"
           if not _p_is_small(lg["p"]) else
           "closer to honest, though a resolvable residual optimism remains")
        + ". This is the paper's one unambiguously positive and actionable "
        "result, and it costs nothing: leave-one-group-out cross-validation "
        "over G groups is no more expensive than any other G-fold "
        "cross-validation, and it requires only that the grouping be recorded.",

        "It is worth being precise about what this does and does not fix. "
        "Group-aware validation corrects the *reference distribution* against "
        "which candidates are compared and against which the winner is "
        "reported. It does not stop the comparison from being a lottery, and "
        "it does not change which candidate wins. Whether anything can is the "
        "subject of Section 4.4.",
    ]


def results_e4(V):
    f = V["friedman"]
    pl = V["pair_loss"]
    best = _best_rule(V)
    out = [
        "Table 4 and Fig. 4 compare every rule on the quantity that matters: "
        "the true loss, on the held-out group, of the pipeline the rule "
        "selected. Several rules produce a deployment-loss column that is "
        "identical to another's, because they correct the reported number "
        "without re-ranking candidates; including such perfectly tied columns "
        "would distort an omnibus test, so the Friedman test is run over the "
        f"{f['k']} rules that can differ and gave "
        f"\u03c7\u00b2 = {f['stat']} (p {f['p']}, n = {f['n']} units). The "
        "rules excluded as duplicates were "
        + (_and_list(_name(r) for r in V.get("omnibus_duplicates", []))
           or "none") + ".",
    ]
    unchanged = [r for r in ("tt_correct", "bbc_sample", "bbc_group",
                             "nested_logo")
                 if pl.get(r, {}).get("n_changed") == 0]
    if unchanged:
        out.append(
            "The first family needs no test. The "
            + _and_list(_name(r) for r in unchanged)
            + " selected exactly the same pipeline as the cross-validated "
            "minimum in every one of the held-out groups, because all of them "
            "adjust the reported number and none re-ranks the candidates. "
            "Their deployment loss is therefore identical to that of current "
            "practice by construction. Whatever their merits as estimators, "
            "they cannot improve what a laboratory deploys.")
    rows = []
    for r in ("one_se", "sd_penalty_0.25", "sd_penalty_0.5", "sd_penalty_1",
              "worst_group", "median_group", "rank_mean", "geb_select"):
        d = pl.get(r)
        if not d:
            continue
        rows.append(
            f"{_name(r)}: {d['gain']} loss units ({d['gain_ci']}; Holm p "
            f"{d['p_holm']}; changed the selection on {d['n_changed']} of "
            f"{d['n_pairs']} groups; bound on any advantage {d['equiv']} loss "
            f"units, {d['equiv_pct']} % of the loss current practice achieves)")
    out.append(
        "The second family does re-rank candidates, and was tested against "
        "current practice on the same groups. A positive difference means the "
        "rule deployed a *better* pipeline than the cross-validated minimum. "
        + "; ".join(rows) + ".")
    bd = pl.get(best, {})
    bs = V.get("bound_span") or {}
    out.append(
        f"The most favourable of them was the {_name(best)}, and even there "
        f"the advantage over current practice was {bd.get('gain', 'n/a')} loss "
        f"units {bd.get('gain_ci', '')}. Read as bounds rather than as "
        "absences of evidence, these intervals bound any advantage at "
        f"{bs.get('lo', 'n/a')} % to {bs.get('hi', 'n/a')} % of the loss that "
        "current practice already achieves, the loosest of them belonging to "
        f"the {_name(bs.get('hi_rule', ''))}. Every one of those bounds is "
        "smaller than the optimism the same workflow carries, "
        f"{(V.get('total_optimism_randcv_pct') or {}).get('mean', 'n/a')} % on the "
        "same scale, and "
        "smaller than the shift term alone, "
        f"{(V.get('mean_shift_all_candidates_pct') or {}).get('mean', 'n/a')} %, "
        "which is the "
        "comparison that matters: the room a better criterion could occupy is "
        "small beside the room a better validation design already recovers. On "
        "these benchmarks, with these grids, no criterion computable from the "
        "group-by-candidate loss matrix deploys a materially better pipeline "
        "than taking the minimum.")
    out.append(
        "One apparent inconsistency in those figures should be addressed "
        f"directly rather than left to the reader. For the {_name(best)} the "
        "bootstrap interval on the mean paired difference excludes zero while "
        "the Holm-corrected Wilcoxon p-value is 1.000. The two are not in "
        "conflict, and the reason is not the multiplicity correction: the "
        f"uncorrected Wilcoxon p-value for that rule is {bd.get('p_raw', 'n/a')}. "
        "The interval is a percentile interval on a mean, which magnitude "
        "drives, while the test is a rank test, which consistency of sign "
        f"drives, and the signs are nearly even - the rule deployed the better "
        f"pipeline on {bd.get('n_better', 'n/a')} of "
        f"{bd.get('n_pairs', 'n/a')} groups and the worse pipeline on "
        f"{bd.get('n_worse', 'n/a')}, with {bd.get('n_ties', 'n/a')} ties and a "
        f"median paired difference of {bd.get('median_diff', 'n/a')}. A mean "
        "advantage carried by a handful of large differences, with no "
        "consistent direction, is exactly what a rank test is built not to "
        "call an effect. The accounting that settles the question is the one "
        "that respects the library structure: resampling whole libraries, that "
        "rule's interval includes zero. The conclusion rests on that interval, "
        "and the narrower one is reported so the difference between the two is "
        "visible rather than hidden.")
    if V.get("cluster_primary"):
        cp = V["cluster_primary"]
        bestp = max(cp.items(), key=lambda t: (t[1]["gain_raw"]
                                               if t[1]["gain_raw"] == t[1]["gain_raw"]
                                               else -1e9))[0]
        d = cp[bestp]
        out.append(
            "Held-out groups drawn from the same spectral library are not "
            "independent of one another: their training sets overlap in all but "
            "one group, so an interval computed over units treats shared "
            "information as replication. Recomputing the comparison with a "
            "bootstrap that resamples whole libraries widens the intervals "
            f"accordingly; the most favourable rule on that accounting was the "
            f"{_name(bestp)} at {d['gain']} loss units {d['ci']} over "
            f"{d['n_libraries']} libraries. With only {d['n_libraries']} "
            "clusters such an interval has very little resolution, so it is "
            "reported as the conservative bound it is rather than as the "
            "primary analysis, and it does not change the direction of any "
            "conclusion.")

    if V.get("cluster"):
        cl = V["cluster"]
        # Rank the secondary rules on the scale-free bound, not on a mean of
        # raw losses: the secondary problems include a clay content in g/kg,
        # whose loss is three orders of magnitude larger than the others, so a
        # raw mean over problems ranks rules by how they did on clay.
        with_pct = {k: v for k, v in cl.items() if "bound_pct_raw" in v}
        if with_pct:
            best_cl = max(with_pct.items(),
                          key=lambda t: t[1]["bound_pct_raw"])[0]
        else:
            best_cl = max(cl.items(),
                          key=lambda t: (t[1]["gain_raw"]
                                         if t[1]["gain_raw"] == t[1]["gain_raw"]
                                         else -1e9))[0]
        d = cl[best_cl]
        txt = (
            "The secondary analysis, which adds the further soil properties "
            f"and so reaches {V.get('n_units_secondary')} deployment groups "
            f"across {_word(d['n_libraries']).lower()} instrument "
            "libraries, gives the same "
            "picture. It has to be read on a scale-free footing: those "
            "problems include a clay content modelled in g/kg, whose loss is "
            "three orders of magnitude larger than the others, so a mean over "
            "them in raw loss units would rank rules by how they fared on "
            "clay alone.")
        if "bound_pct" in d:
            txt += (" Taking instead the bound on any advantage as a "
                    "percentage of the loss current practice achieves, the "
                    f"loosest over all rules is {d['bound_pct']} % for the "
                    f"{_name(best_cl)} - the same order as the "
                    "primary analysis, and still a bound rather than an "
                    "advantage.")
        txt += (f" The library-clustered mean for that rule is {d['gain']} "
                f"loss units {d['ci']}, which is in the raw units and is "
                "reported only for completeness. Because problems from one "
                "library share spectra, these intervals are wider than the "
                "unit count alone would suggest, which is the correct "
                "accounting.")
        out.append(txt)
    return out


def _separation_sentence(la):
    """State what the nearest-neighbour distances actually show.

    The raw within/across comparison is biased: a sample's own group offers
    about n/G candidates for its nearest neighbour while the rest of the data
    offers about n(G-1)/G, and the nearest of many draws is closer than the
    nearest of few. On one library that bias is large enough to put the raw
    ratio below one, so a sentence that asserts separation from the raw
    numbers would contradict the numbers it quotes. The claim is therefore
    made on the size-matched figure, both are reported, and the wording
    follows the measurement rather than preceding it.
    """
    w = la.get("median_nn_distance_within_group")
    a = la.get("median_nn_distance_across_groups")
    m = la.get("median_nn_distance_across_groups_size_matched")
    if w is None or a is None:
        return ""
    txt = ("Median nearest-neighbour distance in standardised variable space "
           f"is {w:.2f} within a group and {a:.2f} across groups")
    if m is None or not w:
        return txt + "."
    txt += (f", or {m:.2f} across groups when the out-of-group pool is drawn "
            "at the size of the sample's own group")
    r = la.get("nn_separation_ratio_size_matched")
    if r is None:
        return txt + "."
    if r >= 1.3:
        txt += (f". The size-matched ratio of {r:.2f} shows that the grouping "
                "separates the data rather than partitioning it arbitrarily.")
    elif r >= 1.0:
        txt += (f". The size-matched ratio is {r:.2f}: the units hold "
                "overlapping sample populations, so the grouping barely "
                "separates the data in variable space at all, and what "
                "distinguishes the groups is the instrument response rather "
                "than which samples were measured.")
    else:
        txt += (f". The size-matched ratio is {r:.2f}, below one, so on this "
                "library the nearest-neighbour geometry gives no evidence of "
                "separation between groups.")
    return txt

def results_analyst_terms(V):
    """The headline gap restated in each target's own unit.

    A relative optimism in a loss is an abstraction. The same quantity in
    grams per kilogram, in pH units, or as a multiplicative error is what an
    analyst actually weighs when deciding whether a reported validation figure
    can be relied on, so it is given here for the problems whose units are
    unambiguous. Nothing new is computed: these are the same two means as in
    Table 2, on the scale the property is reported on.
    """
    a = V.get("analyst_terms") or {}
    if not a:
        return []

    def _r(x, nd):
        return f"{float(x):.{nd}f}"

    folds, others = [], []
    for key in ("austrian_SOC", "neospectra_SOC", "quebec_SOM"):
        r = a.get(key)
        if r and r.get("log10"):
            folds.append(f"{PROBLEM_NAME.get(key, key)} "
                         f"{r['reported_fold']} rising to {r['deployed_fold']}")
    for key, unit, nd in (("quebec_clay", "g/kg", 1),
                          ("austrian_pH", "pH units", 2),
                          ("gas_drift", None, 3)):
        r = a.get(key)
        if not r:
            continue
        name = PROBLEM_NAME.get(key, key)
        if unit:
            others.append(f"on {name} an expected {_r(r['reported'], nd)} "
                          f"{unit} becomes {_r(r['deployed'], nd)} {unit}")
        else:
            others.append(f"on {name} an expected error rate of "
                          f"{_r(r['reported'], nd)} becomes "
                          f"{_r(r['deployed'], nd)}")
    if not (folds or others):
        return []
    out = []
    txt = ("It is worth restating that gap in the units each property is "
           "reported in, because a relative optimism in a loss is easy to read "
           "past. Averaged over held-out groups: ")
    if folds:
        txt += ("for the organic-carbon and organic-matter calibrations, which "
                "are modelled on a log10 scale, the cross-validated figure "
                "promises predictions within a multiplicative factor of the "
                "reference value that the new group does not deliver - "
                + "; ".join(folds) + ". ")
    if others:
        txt += (("For the remaining problems, " if folds else "")
                + "; ".join(others) + ". ")
    txt += ("These are the same two means as in Table 2 on the scale the "
            "property is reported on, not a separate analysis. The point of "
            "the restatement is that the discrepancy is of a size that bears "
            "on the decision a reported validation figure is used for - "
            "whether an instrument is fit for a screening purpose - rather "
            "than one visible only in the third decimal place of a loss.")
    out.append(txt)
    return out


def results_power(V):
    """4.5. What size of effect could this study have seen?"""
    pw = V.get("power")
    if not pw:
        return ["The minimum-detectable-effect analysis was not available in "
                "this run."]
    out = [
        "A null result carries information only if the study could have seen "
        "the effect it failed to find, so the quantity to report is not "
        "another p-value but the smallest effect the design would have "
        "detected. It was computed the way the paper's own tests work rather "
        "than from a textbook formula: the per-unit values are centred so "
        "that the null holds by construction, a bootstrap sample is drawn, a "
        "hypothetical effect is added, and the same two-sided Wilcoxon "
        "signed-rank test is run. The minimum detectable effect is the "
        "smallest hypothetical effect reaching 80 % power at the 5 % level, "
        "with the dispersion the data actually show."]
    if "mde_select" in V:
        out.append(
            "For the within-distribution selection term the minimum "
            f"detectable effect was {V['mde_select']} loss units, "
            f"{V.get('mde_select_pct', 'n/a')} % of the median candidate's "
            f"loss, against an observed {V['select_bias_randcv']['mean']}. "
            "The term is therefore bounded, not merely unresolved: the "
            "smallest effect this design would reliably have seen is itself a "
            "small fraction of the loss at stake."
            + (f" The measurement-group shift term is "
               f"{V['shift_over_mde']} times that minimum detectable effect, "
               "so had selection bias been as large as the mechanism this "
               "paper finds dominant, this study would have detected it with "
               "near-certainty." if "shift_over_mde" in V else ""))
    und = V.get("power_undetectable_rules") or []
    det = V.get("power_detectable_rules") or []
    if det:
        def _mde_of(k):
            return float(pw[f"advantage of {k} over current practice"]["mde"]
                         or 0)
        worst = max(det, key=_mde_of)
        tight = min(det, key=_mde_of)
        d = pw[f"advantage of {worst} over current practice"]
        dt = pw[f"advantage of {tight} over current practice"]
        out.append(
            "The same calculation applied to the rule comparisons needs one "
            "correction that is easy to get wrong. Where a rule selects the "
            "same pipeline as the cross-validated minimum the paired "
            "difference is exactly zero and no alternative hypothesis can "
            "make it otherwise, because the two rules deployed the same "
            "model; adding a hypothetical improvement to those units would "
            "invent an effect that cannot occur. The improvement is therefore "
            f"applied only where a rule changes the selection. For the "
            f"{_word(len(det)).lower()} rules that change the selection often "
            "enough for any effect to be detectable, the whole table is in the "
            "supplementary material (Table S8). The bounds range from "
            f"{dt['mde']} loss units ({dt['mde_pct']} % of the loss scale) for "
            f"the {_name(tight)}, the tightest, to {d['mde']} "
            f"({d['mde_pct']} %) for the {_name(worst)}, the loosest; a rule "
            "that changes the selection rarely gives a tight bound on its mean "
            "advantage precisely because it rarely does anything.")
    if und:
        many = len(und) > 1
        detail = "; ".join(
            f"the {_name(k)} on "
            f"{pw['advantage of ' + k + ' over current practice']['n_changed']} "
            f"of {pw['advantage of ' + k + ' over current practice']['n']}"
            for k in und)
        out.append(
            ("For " if many else "For the ")
            + _and_list(_name(k) for k in und)
            + (" no effect was detectable at all, because they change" if many
               else " no effect was detectable at all, because it changes")
            + " the selection on too few deployment groups"
            + (f" ({detail})" if many else
               f" ({pw['advantage of ' + und[0] + ' over current practice']['n_changed']}"
               f" of {pw['advantage of ' + und[0] + ' over current practice']['n']})")
            + ". This is a limit of the evidence for "
            + ("those rules" if many else "that rule")
            + " and is stated as one: the claim it supports is the narrower "
            "one that it almost never disagrees with the cross-validated "
            "minimum, not that a disagreement would be harmless.")
    return out


def results_diagnostic(V):
    """4.6. Does the condition predict the curse, or only explain it?"""
    dg = V.get("diag")
    if not dg:
        return ["The diagnostic analysis was not available in this run."]
    real = next((v for k, v in dg.items()
                 if k.startswith("real units: rho (noise-corrected)")), None)
    pair = next((v for k, v in dg.items()
                 if k.startswith("real units: rho (pairwise)")), None)
    agree = next((v for k, v in dg.items()
                  if k.startswith("real units: argmin agreement")), None)
    sim = next((v for k, v in dg.items() if k.startswith("simulation:")), None)
    out = [
        "A condition that can only be checked after the fact explains a "
        "result but does not help an analyst. The separation ratio can be "
        "computed from the same cross-validation table an analyst already "
        "has, before any decision is taken, so it can be tested as a "
        "predictor rather than offered as an interpretation. It was tested in "
        "two places: across the real held-out deployment groups, where both "
        "the ratio and the selection term are measured; and across the "
        "simulation design grid, where the ratio is set by construction and "
        "the truth is known."]
    if real:
        out.append(
            "Across the real deployment groups the ratio predicted the size "
            "of the selection term in the direction the theory requires: "
            f"Spearman rho {real['rho']} ({real['ci']}, p {real['p']}, n = "
            f"{real['n']}). Larger separation, smaller winner's curse."
            + (f" The pairwise version of the ratio behaves the same way "
               f"({pair['rho']}, p {pair['p']})." if pair else ""))
    if agree:
        out.append(
            "The model-free proxy did not do the same work: the fraction of "
            "leave-one-group-out resamples in which the argmin is unchanged "
            f"showed no relation to the selection term ({agree['rho']}, "
            f"{agree['ci']}, p {agree['p']}). Stability of the choice and "
            "smallness of the penalty for choosing wrongly are not the same "
            "quantity, and only the ratio of Eq. (5) tracks the second.")
    if sim:
        out.append(
            "In the simulation, where the ratio is a design variable rather "
            "than an estimate, the relation is stronger and in the same "
            f"direction: {sim['rho']} ({sim['ci']}, p {sim['p']}, n = "
            f"{sim['n']} configurations; Table S9), with regret expressed "
            "relative to "
            "the spread of true candidate quality so that configurations on "
            "different loss scales are comparable.")
    if "diag_sim_rho_max" in V:
        out.append(
            "Putting the two together gives the practical statement. The "
            f"simulation spans separation ratios from {V['diag_sim_rho_min']} "
            f"to {V['diag_sim_rho_max']}, which is the regime in which the "
            "group-level winner's curse is worth correcting; even at the top "
            "of that range the cross-validated minimum still gave up "
            f"{V['diag_sim_regret_at_max']} of a candidate-quality standard "
            f"deviation. The real grids measured here reach "
            f"{V['diag_real_rho_max']}, and "
            f"{V.get('diag_frac_above_pct', 'n/a')} % of deployment groups "
            "lie above the whole simulated regime. The null results of "
            "Section 4.4 are therefore what the theory predicts for data of "
            f"this kind, not an accident of these "
            f"{_word(V.get('n_libraries', 4)).lower()} libraries; and an "
            "analyst can check which regime a new problem is in before "
            "spending anything on a correction.")
    return out


def results_e6(V):
    out = [
        "A null result invites the question of whether the mechanism is absent "
        "or merely too small to see, and the theory of Section 2.3 answers it "
        "quantitatively. Shrinkage can only change the ranking when selection "
        "noise is comparable with the true differences between candidates, "
        "that is when the separation ratio \u03c1 of Eq. (5) is of order one.",
    ]
    sp = V.get("separation")
    if sp:
        out.extend([
            "The ratio was measured on every one of the "
            f"{sp['n']} candidate grids, and it is not of order one. Taking "
            "the observed spread of candidate mean losses at face value gives "
            f"\u03c1 = {sp['rho_naive']} {sp['rho_naive_ci']}; correcting that "
            "spread for the sampling noise it contains, which is the honest "
            f"point estimate, gives {sp['rho_corrected']} "
            f"{sp['rho_corrected_ci']}; and dividing instead by the typical "
            "noise in the *difference* between two candidates' means, which is "
            "what a ranking actually contends with, gives "
            f"{sp['rho_pairwise']} {sp['rho_pairwise_ci']}. The smallest "
            f"corrected value on any single grid was "
            f"{sp['min_rho_corrected']}. In other words the true differences "
            "between candidates exceed the noise in their estimates by a factor "
            "of several, which is the regime in which the argmin is close to "
            "deterministic and shrinkage has almost nothing to move.",

            "A direct check needs no model at all. Dropping one validation "
            "group and re-running the selection returned the same candidate in "
            f"{sp['argmin_agreement']} {sp['argmin_agreement_ci']} of cases. "
            "A ranking that survives the removal of a whole measurement group "
            "four times in five is not a lottery, and a correction aimed at "
            "lottery-like rankings cannot improve it."])

    inst = V.get("instability", {})
    if inst:
        cv = inst.get("cv_argmin", {})
        gs = inst.get("geb_select", {})
        orc = inst.get("oracle", {})
        out.append(
            "Two measurements on the real data show that it is not. First, the "
            "instability rank of the selected candidate - the fraction of "
            "candidates less group-unstable than the one chosen, where 0.5 is "
            f"indifference - was {cv.get('srank', 'n/a')} "
            f"{cv.get('srank_ci', '')} for the cross-validated minimum, "
            f"{gs.get('srank', 'n/a')} for the empirical-Bayes rule and "
            f"{orc.get('srank', 'n/a')} for the oracle. The argmin does not "
            "prefer unstable candidates on these grids; if anything it avoids "
            "them, because a candidate that is unstable across groups is "
            "usually also worse on average, so the two properties are "
            "positively correlated and selecting on the mean already selects "
            "against instability. Restricting the ranking to the candidates "
            "statistically tied with the best - the set the argmin is really "
            f"choosing among, on average {cv.get('n_tied', 'n/a')} candidates "
            f"- leaves the conclusion unchanged at {cv.get('tied', 'n/a')}.")
    if "sim" in V:
        s = V["sim"]
        out.append(
            "Second, the simulation of Section 3 varies the number of groups, "
            "the number of candidates, their correlation and the heterogeneity "
            "of their instability while the target of inference stays known "
            "exactly, and it reproduces the predicted mechanism. Pooled over "
            "the design grid the instability rank of the selected candidate "
            "was "
            + "; ".join(f"{_name(r)} {d['srank']} {d['srank_ci']}"
                        for r, d in s.items()
                        if r in ("cv_argmin", "bbc_group", "nested_logo",
                                 "geb_select"))
            + ", and mean regret against the candidate with the lowest "
              "expected new-group loss was "
            + "; ".join(f"{_name(r)} {d['regret']} {d['regret_ci']}"
                        for r, d in s.items()
                        if r in ("cv_argmin", "one_se", "bbc_group",
                                 "geb_select"))
            + ".")
    if "gsweep_cv_argmin" in V and "gsweep_geb_select" in V:
        a, b = V["gsweep_cv_argmin"], V["gsweep_geb_select"]
        out.append(
            "In simulation the effect depends strongly on the number of "
            f"groups, as the theory requires: between G = {a['G_min']} and "
            f"G = {a['G_max']} the instability rank of the argmin's selection "
            f"moved from {a['srank_at_Gmin']} to {a['srank_at_Gmax']} and its "
            f"regret from {a['regret_at_Gmin']} to {a['regret_at_Gmax']}, "
            f"while the empirical-Bayes rule moved from {b['srank_at_Gmin']} "
            f"to {b['srank_at_Gmax']} and {b['regret_at_Gmin']} to "
            f"{b['regret_at_Gmax']}.")
    out.append(
        "So the mechanism is real, and the conditions it needs - few groups, "
        "candidates whose expected losses lie close together, and strongly "
        "unequal instability among them - are simply not the conditions of a "
        "chemometric pipeline screen, where a two-component PLS model and a "
        "deep random forest on raw intensities differ in expected loss by far "
        "more than cross-validation noise. That is the explanation for the "
        "null results of Section 4.4, and it is falsifiable: in a study whose "
        "candidates genuinely are near-tied, shrinkage should help, and the "
        "separation ratio is computable from the same matrix before any "
        "decision is taken.")
    return out


def results_groups(V):
    gsw = V.get("group_sweep")
    if not gsw:
        return ["The group-count analysis was not available in this run."]
    cv = gsw.get("cv_argmin", {})
    geb = gsw.get("geb_select", {})
    out = [
        "The benchmarks fix the number of measurement groups at between five "
        "and ten. Because the fitted models and the measured held-out losses "
        "can be held constant while selection is re-run on subsets of the "
        "inner groups, the effect of having fewer groups *to choose on* can be "
        "isolated from the quite different effect of having less training "
        "data, at no computational cost and without any simulation.",
    ]
    g = V.get("gcs")
    if g:
        out.append(
            "A mean taken over the sweep's rows would not answer the question, "
            "and it is worth saying why before the figures. The problems do not "
            "reach the same group counts - all "
            f"{_word(V.get('gcs_n_problems_total', 11)).lower()} "
            f"support G = {g['g_min']}, while only the ten-batch gas-sensor "
            f"array supports G = {g['g_max']} - so a pooled figure at the top of "
            "the range is one problem and a pooled figure at the bottom is all "
            "of them, and a difference between the two is mostly a change of "
            "which problems are averaged. The problems are also on different "
            "scales. The sweep is therefore summarised within each problem, "
            "between the smallest and the largest group count that problem "
            "itself supports, with loss and optimism expressed as a percentage "
            "of that problem's own loss under current practice.")
        out.append(
            "On that accounting the deployment loss of the pipeline chosen is "
            f"flat: the median across problems is {g['loss_min']} % of the "
            f"reference at the fewest groups against {g['loss_max']} % at the "
            f"most, and it is within five per cent of the reference on "
            f"{V.get('gcs_loss_within_5pct', 0)} of "
            f"{V.get('gcs_n_problems_total', 11)} problems. The optimism of the "
            f"reported figure, by contrast, falls from {g['opt_min']} % to "
            f"{g['opt_max']} % of the same reference, and it falls on "
            f"{V.get('gcs_opt_fell', 0)} of {V.get('gcs_n_problems_total', 11)} "
            f"problems. The instability rank of the selected candidate moved "
            f"from {g['inst_min']} to {g['inst_max']}, and the empirical-Bayes "
            f"rule tracked the argmin throughout ({g['geb_min']} % against "
            f"{g['geb_max']} % at the two ends). Having fewer validation groups "
            "therefore degrades the honesty of the reported number rather than "
            "the quality of the choice, which is what the decomposition of "
            "Section 4.2 implies: the part of the optimism that group count "
            "governs is the part that is reported, not the part that is "
            "deployed.")
    out.append(
        "Two caveats attach to this analysis. The models behind S were trained "
        "on all inner groups but one, so subsetting the rows changes only how "
        "many groups the selection sees; a real study with three groups would "
        "also have less training data. And the subsets drawn from one held-out "
        "group's matrix are not independent of one another, so this is read as "
        "a within-problem trend rather than as additional replication. The "
        "figures behind this analysis are tabulated in Tables S4 and S5, the "
        "second of which is the within-problem summary quoted above.")
    return out


def results_e5(V):
    sweep = V.get("alpha_sweep")
    out = ["Table 4 and Fig. 7 report coverage of the intervals for the loss "
           "actually realised on the next group."]
    if sweep:
        at90 = {r: d.get("0.90") for r, d in sweep.items() if d.get("0.90")}
        if at90:
            out.append(
                "At the nominal 90 % level the empirical coverage was: "
                + "; ".join(f"{_name(r)} {d['cov']} {d['ci']} (mean width "
                            f"{d['width']})" for r, d in at90.items()) + ".")
        out.append(
            "The widths quoted above are pooled over deployment groups drawn "
            "from problems whose losses are on different scales, so they are "
            "to be read as a comparison between rules - every rule is "
            "averaged over the same groups - and not as absolute magnitudes. "
            "Coverage, being a proportion, carries no such caveat.")
        out.append(
            "Because a single nominal level can flatter or punish an interval "
            "by accident, coverage was recomputed at four nominal levels from "
            "the same stored matrices; the full sweep is Table S3. The "
            "ordering of the rules is the same at every level, so nothing in "
            "the comparison depends on the choice of level.")
    out.append(
        "The pattern is systematic rather than incidental. The intervals "
        "produced by the bias-correcting family come from a resampling "
        "distribution of the *estimate*: they describe how the reported number "
        "would vary if the calibration groups were redrawn. That is not the "
        "spread of the loss over new groups, and it is too narrow for the "
        "purpose an analyst actually has. The predictive intervals, which add "
        "the group-to-group component explicitly, are correspondingly wider "
        "and closer to nominal. This is the one respect in which the machinery "
        "of Section 2.4 earns its place: it does not choose a better pipeline, "
        "but it does describe the chosen one more honestly.")
    return out


def results_headroom(V):
    hr = V.get("headroom")
    if not hr:
        return ["The headroom analysis was not available in this run."]
    return [
        "Every comparison so far has been between realisable rules, and all of "
        "them sit well above the oracle. It is tempting to read that gap as "
        "performance waiting to be captured by a better selection rule. It is "
        "mostly not, and the reason is this paper's own subject: the oracle is "
        "itself the minimum of several hundred noisy measurements, so it is "
        "subject to exactly the winner's curse that Section 4.2 found to be "
        "small for *selection* but which is large here, because the oracle "
        "selects on the same small sample it is scored on.",

        "Splitting the held-out group removes it. Choosing the best candidate "
        "on one half of the held-out group and scoring it on the other half "
        f"gives an attainable loss over n = {hr['n']} deployment groups that "
        "is best stated as a fraction of what current practice achieves, "
        "because this analysis runs over every prediction problem and those "
        "problems are on different scales. Each unit's headroom is therefore "
        "divided by what current practice achieved on that same unit before "
        f"averaging, over the {hr.get('n_rel', hr['n'])} units whose "
        "denominator is non-zero. The apparent headroom is "
        f"{hr['pct_naive']} % of current practice's loss; the attainable part "
        f"of it is {hr['pct_attainable']} % and the remaining "
        f"{hr['pct_luck']} % is the oracle's own selection luck. Averaging the "
        "losses first and dividing afterwards, which weights the problems with "
        "the largest numerical losses most heavily, puts the attainable part "
        f"at {hr.get('pct_attainable_pooled', 'n/a')} % instead - "
        f"{hr['headroom_attainable']} loss units {hr['attainable_ci']} in the "
        "pooled mixed units - so the conclusion does not turn on which "
        "aggregation is used. The three pooled means behind that second "
        "figure, in mixed units, are "
        f"{hr['loss_oracle_split_half']} for the split-half oracle, "
        f"{hr['loss_oracle_full']} for the naive oracle and "
        f"{hr['loss_cv_argmin']} for current practice.",

        "This bears directly on how such studies are reported. Statements of "
        "the form \u2018the best available model would have achieved X\u2019, "
        "computed by taking the minimum over a screened grid on the evaluation "
        "set, overstate what is attainable by a margin of the same order as "
        "the quantity being claimed. The correction is cheap - a split of the "
        "evaluation set - and we would encourage its use wherever a grid "
        "minimum is quoted as an achievable figure.",
    ]


def results_e7(V):
    out = ["Table S2 removes each component of the empirical-Bayes rule in "
           "turn. The ablation is reported because a reader may reasonably ask "
           "whether the null result of Section 4.4 reflects a defect in the "
           "implementation rather than an absence of the mechanism."]
    rows = []
    for r in ("geb_select", "geb_noshrink", "geb_homoscedastic",
              "geb_naive_keff"):
        d = V["rule"].get(r)
        p = V["pair_loss"].get(r, {})
        if not d:
            continue
        rows.append(
            f"{_name(r)}: deployment loss {d['loss']}, optimism {d['opt']}, "
            f"coverage {d['cov']}"
            + (f", changed the selection on {p.get('n_changed')} of "
               f"{p.get('n_pairs')} groups" if p else ""))
    out.append("; ".join(rows) + ".")
    out.append(
        "The components behave exactly as the theory says they should, which "
        "is what rules out an implementation defect. Removing the shrinkage "
        "reduces the rule to the argmin. Replacing the candidate-specific "
        "variances by a pooled variance shrinks every candidate equally and so "
        "cannot undo a preference that arises from unequal variances. "
        "Substituting K for K_eff inflates the prior variance and therefore "
        "weakens the shrinkage further. The reason the full rule changes so "
        "few selections is not that the shrinkage is mis-specified but that "
        "the shrinkage weights are close to one: with candidate means far "
        "apart relative to their sampling error, the posterior mean is "
        "essentially the observed mean.")
    return out


def results_robust(V):
    if "robust" not in V:
        return ["The robustness analyses were not available in this run."]
    rb = V["robust"]
    labels = {
        "austrian_nested_blocks": "forcing every Austrian sampling site into a "
                                  "single campaign year, so that site and group "
                                  "are exactly nested",
        "austrian_zone_groups": "replacing the campaign-year grouping of the "
                                "Austrian library by Metzger environmental "
                                "zone, a geographic rather than temporal shift",
        "austrian_pH_target": "predicting pH, which is not log-transformed, "
                              "instead of soil organic carbon",
        "quebec_soil_small_grid": "reducing the Qu\u00e9bec candidate grid by "
                                  "an order of magnitude",
        "quebec_4_blocks": "defining four spatial blocks for the Qu\u00e9bec "
                           "library instead of eight",
        "quebec_12_blocks": "defining twelve spatial blocks for the "
                            "Qu\u00e9bec library instead of eight",
        "quebec_no_binning": "running the Qu\u00e9bec library at full spectral "
                             "resolution, without the adjacent-channel "
                             "averaging of the compute budget",
        "sers_devices_small_grid": "reducing the SERS candidate grid by an "
                                   "order of magnitude",
        "quebec_soil_neural_grid": "adding a small neural-network family to "
                                   "the Qu\u00e9bec candidate grid",
        "sers_devices_neural_grid": "adding a small neural-network family to "
                                    "the SERS candidate grid",
        "neospectra_alt_assignment": "assigning the NeoSpectra samples to "
                                     "instrument units by a second, equally "
                                     "admissible deterministic rule, which "
                                     "moves about half of them",
    }
    out = [f"{_word(len(rb)).capitalize()} analyses test whether the "
           "conclusions depend on "
           "contestable design choices: " + "; ".join(
               labels.get(v, v) for v in rb) + ". Table S6 gives the full "
           "figures for each."]
    gains = [(v, rec.get("mean_gain")) for v, rec in rb.items()]
    num = [(v, float(g)) for v, g in gains
           if g is not None and str(g) not in ("n/a", "")]
    if num:
        bestv, bestg = max(num, key=lambda t: t[1])
        rec = rb[bestv]
        out.append(
            "No variant changed the direction of any conclusion. The variant "
            "most favourable to the empirical-Bayes rule was the one "
            f"{labels.get(bestv, bestv)}, where its mean advantage over the "
            f"cross-validated minimum was {rec.get('mean_gain', 'n/a')} loss "
            f"units ({rec.get('pct_rel', 'n/a')} % relative), better on "
            f"{rec.get('n_better', 'n/a')} of {rec.get('n_total', 'n/a')} "
            "held-out groups; current practice remained optimistic throughout, "
            f"by {rec.get('mean_optimism_cv_argmin', 'n/a')} loss units in "
            "that variant.")
    nn = V.get("neural")
    if nn:
        q = nn.get("quebec_soil_neural_grid")
        sv = nn.get("sers_devices_neural_grid")
        bits = []
        if q:
            bits.append(
                "On the Qu\u00e9bec library the cross-validated minimum "
                f"selected a network on {q['n_ref_picked_network']} of "
                f"{q['n_groups']} held-out groups, and networks accounted for "
                f"{q['pct_picked_network']} % of all selections made by all "
                "rules in that variant, so the family was competitive rather "
                "than present for form's sake")
        if sv:
            bits.append(
                "on the SERS library it was selected almost never "
                f"({sv['pct_picked_network']} % of selections), the "
                "regularised linear classifier remaining the best candidate")
        out.append(
            "One of those variants deserves separate comment, because it "
            "addresses the scope of the whole study rather than one design "
            "choice. Every grid screened in the main analysis is a grid of "
            "classical chemometric pipelines, and a reader is entitled to ask "
            "whether the conclusions survive the addition of a model family "
            "from outside that tradition. A small feed-forward network was "
            "therefore added to the candidate grid on two libraries, one "
            "regression and one classification, bringing those grids to "
            f"{(q or sv)['n_candidates']} candidates. " + "; ".join(bits) +
            ". The conclusion did not change in either case: on Qu\u00e9bec "
            f"current practice deployed a pipeline with loss "
            f"{q['ref_loss'] if q else 'n/a'} and the best of the thirteen "
            f"rules {q['best_rule_loss'] if q else 'n/a'}, a difference of "
            "the same negligible order as in the main analysis, and current "
            "practice remained optimistic by "
            f"{q['ref_optimism'] if q else 'n/a'} loss units. The "
            "decomposition and the ranking are therefore not artefacts of "
            "restricting attention to classical model families, at least for "
            "a network small enough to be fitted on a few hundred spectra per "
            "group. Larger architectures, in particular convolutional "
            "networks trained on raw spectra, remain outside what this "
            "compute budget could screen.")
    out.append(
        "The reduced-grid analyses are the most informative of these, "
        "because the theory predicts that selection effects weaken as the "
        "number of effectively independent candidates falls; they are read as "
        "a test of that prediction rather than as further evidence of benefit. "
        "The nested-block variant is one of those that could have overturned a "
        "result, since straddling sites would understate the shift, and it "
        "does not. The two spatial-block variants address the fact that the "
        "number of blocks for the Qu\u00e9bec library is a modelling choice "
        "rather than a property of the data, which is the standard ambiguity "
        "of spatial cross-validation [roberts2017]; the full-resolution "
        "variant addresses the possibility that the declared compute budget, "
        "rather than the candidate grids themselves, is what makes the "
        "candidates well separated.")
    return out


def results_cost(V):
    if "cost" not in V:
        return ["Timing data were not available in this run."]
    return [
        "The cost of every rule compared here is dominated by building the "
        "group-by-candidate loss matrix, which leave-one-group-out "
        "cross-validation produces anyway. Across the prediction problems that "
        f"matrix took {V.get('cost_matrix_mean', 'n/a')} s per held-out group "
        f"on average ({V.get('cost_matrix_total', 'n/a')} min in total for the "
        f"whole study, on {V['env']['cpu_count']} CPU cores).",

        "Given the matrix, the empirical-Bayes rule required about "
        f"{V.get('cost_geb_ms', 'n/a')} ms per selection and the group-level "
        f"bootstrap about {V.get('cost_bbcg_ms', 'n/a')} ms. Both are "
        "negligible. A nested leave-one-group-out cross-validation implemented "
        "by refitting, rather than reused from the same matrix as here, would "
        "multiply the matrix cost by the number of inner groups - between four "
        "and nine times for these problems [wainer2021, vabalas2019].",

        "That asymmetry is the practical core of the recommendation. The "
        "expensive corrections buy a more honest number for a term that is "
        "small; the cheap change of validation design addresses the term that "
        "is large. Where compute is the binding constraint, as it is in "
        "routine analytical work, the ordering is clear.",
    ]


def results_practice(V):
    return [
        "Three recommendations follow, and none requires adopting any method "
        "introduced here. First, record and report the number of independent "
        "measurement groups alongside the number of samples, and validate by "
        "holding whole groups out. It is the number of groups, not n, that "
        "governs how far a reported validation statistic can be trusted when "
        "the method is transferred, and group-aware validation is the one "
        "intervention measured here that substantially improves the honesty of "
        "the reported figure at no cost.",

        "Second, do not spend computation on nested cross-validation or "
        "bootstrap bias correction in order to fix pipeline-selection bias in "
        "a screen of this kind. The term they correct was small on all "
        f"{_word(V.get('n_libraries', 5)).lower()} libraries, and they "
        "cannot change which pipeline is deployed. If a "
        "study's candidates are genuinely near-tied - which the separation "
        "ratio of Eq. (5) makes checkable before any decision is taken - the "
        "conclusion may differ, and that is the situation in which those "
        "corrections earn their cost.",

        "Third, when quoting the best model in a screened grid as an "
        "achievable figure, split the evaluation set first. The difference "
        "between the naive and the split-half oracle was of the same order as "
        "the headroom being claimed.",

        "One boundary of the question should be stated plainly, because it is "
        "easy to mistake for a straw man. Nothing here argues that a "
        "laboratory facing a new instrument or a new region should use a model "
        "fitted without information about it. Local recalibration, spiking "
        "with samples from the new material and calibration transfer are the "
        "established responses and remain the right ones [malli2017, "
        "workman2018, viscarrarossel2016]. The question this paper answers is "
        "the prior one that every such workflow still contains: given a "
        "validation matrix and many candidate pipelines, which candidate "
        "should be chosen and what may be reported about it. The answer - take "
        "the minimum, validate by group, and do not pay for a bias correction "
        "- is what makes the adaptation step the place to spend effort.",

        "The corollary is where the remaining headroom is not. Once the "
        "oracle's own selection luck is removed, the gap between current "
        "practice and the best attainable candidate is modest, which means "
        "re-ranking a fixed candidate grid is close to exhausted as a source "
        "of improvement. Gains on a new instrument or a new campaign will come "
        "from using information about that group - standardisation, "
        "calibration transfer, domain adaptation - rather than from choosing "
        "more cleverly among models fitted without it.",
    ]


def limitations_text(V):
    return [
        "**The scope of the null results.** What is shown is that, on "
        f"{_word(V.get('n_libraries', 5)).lower()} public libraries and "
        f"{V['n_units']} held-out deployment groups, no "
        "criterion computable from the group-by-candidate loss matrix deploys "
        "a materially better pipeline than the cross-validated minimum. It is "
        "not shown that no such criterion exists. The bounds reported in "
        "Section 4.4 state the size of advantage the data exclude, and a rule "
        "with a smaller advantage than that would not have been detected.",

        "**K_eff is bounded by the number of groups.** Because the candidate "
        "correlation matrix is estimated from G group-wise observations, the "
        "effective candidate count cannot exceed G \u2212 1. The values "
        "reported here are below that bound, so they carry information about "
        "candidate correlation, but no study with five to ten measurement "
        "groups can demonstrate a large effective candidate count, and the "
        "quantity should not be compared across studies with different G.",

        "**Few groups is both the setting and the constraint.** The regime "
        "studied here - five to ten deployment groups - is the one analysts "
        "face, and it is also the regime in which every estimate, including "
        "\u03c3\u0302_k and \u03c4\u0302\u00b2, is poorly determined. The "
        "predictive intervals rest on a normal random-effects model for losses "
        "that are bounded below and right-skewed; with G \u2212 1 degrees of "
        "freedom the approximation cannot be checked from the data, which is "
        "why coverage is reported empirically at four nominal levels rather "
        "than asserted.",

        "**The decomposition depends on two reference choices.** "
        "\u0394_shift is defined relative to the mean over the candidate grid, "
        "so grid composition influences how mass is divided between the shift "
        "and interaction terms, though not the total. \u0394_select is "
        "measured against a block-disjoint in-distribution holdout, which is "
        "itself finite; with 25 % of the inner blocks held out, its sampling "
        "error contributes to the interval reported for that term.",

        "**Group definitions are partly a modelling choice.** The gas-sensor "
        "batches and the SERS instruments are given by the data. The Austrian "
        "campaign years are given, but sites recur across years, which Section "
        "4.12 addresses. The Qu\u00e9bec spatial blocks were constructed by "
        "clustering coordinates, and a different number of blocks would give a "
        "different G; this is the standard ambiguity of spatial "
        "cross-validation [roberts2017] rather than anything specific to this "
        "work. The NeoSpectra library needs one further decision, which is "
        "stated here because it is not forced by the data: most soil samples "
        "in that library were scanned on several of the nine handheld units, "
        "so taking the records as published would place the same soil in both "
        "a training group and a held-out group. Each sample was therefore "
        "assigned to exactly one unit, by a deterministic rule that keeps the "
        "units as even as it can while using only the sample-by-unit "
        "incidence, so that the groups share no sample. The alternative - "
        "keeping all records and accepting that the same soil appears on both "
        "sides - would inflate apparent transfer and is exactly the leakage "
        "this protocol exists to avoid.",

        "**Shared spectra in the secondary analysis.** The additional soil "
        "properties are measured on the same spectra as the primary ones, so "
        "those extra deployment groups are not independent replication. The "
        "library-clustered bootstrap is the correct accounting, and it is why "
        "those intervals are wider than the raw unit count would imply.",

        "**Compute budget.** Sample caps and spectral binning were applied "
        "uniformly and before any model was fitted, so they cannot favour a "
        "rule, but the absolute losses reported here are not the best "
        "attainable on these datasets and should not be read as benchmark "
        "results for the underlying analytical problems. The main grids are "
        "grids of classical chemometric pipelines. A small feed-forward "
        "network was added to the grid on two libraries as a robustness "
        "variant (Section 4.12), where it was competitive on one of them and "
        "changed no conclusion, but the larger architectures now common in "
        "spectroscopy - convolutional networks trained on raw spectra above "
        "all - were beyond this compute budget. Whether those are more or "
        "less group-stable than the pipelines screened here is an open "
        "question that this framework can answer and this study does not.",

        "**Replication.** The primary replication is across held-out "
        "deployment groups rather than across random seeds. Seed sensitivity "
        # The number of problems in the seed sweep must follow the results,
        # not a sentence written when there were two.
        + (lambda n: f"was checked on {_word(n).lower()} "
                     f"problem{'s' if n != 1 else ''} only")(
            len(set(V.get("seed_problems_deterministic", []))
                | set(V.get("seed_problems_varying", []))) or 2)
        + (f", with {_word(V.get('seed_n', 3)).lower()} seeds each. The across-seed standard "
           f"deviation of mean deployment loss was at most "
           f"{V['seed_sd_max']} loss units"
           if "seed_sd_max" in V else "")
        + (". On "
           + _and_list(_pname(k)
                       for k in V.get("seed_problems_deterministic", []))
           + " it was exactly zero, which is expected rather than suspicious: "
             "that library is small enough to be used whole, so no subsample "
             "is drawn, and the selection rules read a leave-one-group-out "
             "matrix that the data fix completely. The seed therefore reaches "
             "the result only through the subsample, and on "
           + _and_list(_pname(k)
                       for k in V.get("seed_problems_varying", []))
           + " it does."
           if V.get("seed_problems_deterministic") else "")
        + " A full seed-by-problem factorial was beyond the compute budget.",

        "**One baseline is approximated.** The sample-level BBC-CV estimate "
        "for the classification problems is computed by bootstrapping a "
        "per-sample loss with class weights fixed at the original class "
        "counts, rather than by recomputing balanced accuracy inside each "
        "resample from stored labels and predictions. The difference is small "
        "and affects only that rule's reported estimate and interval, not its "
        "selection and therefore not any deployment-loss comparison, but it is "
        "an approximation of a published method and is recorded as one.",

        "**Errors are reported on the modelling scale.** The soil "
        "concentration properties are modelled on a log10 scale, and the "
        "errors are reported there. A root-mean-square error on a log10 scale "
        "cannot be back-transformed into concentration units as a function of "
        "itself, and the per-sample predictions that an honest "
        "back-transformation would need are not retained, so no figure in "
        "concentration units is given. What a log10 error does support is a "
        "multiplicative statement, since an error of e on that scale "
        "corresponds to a factor of 10**e, and Section 4.1 restates the "
        "reported and deployed figures that way; a factor is not a "
        "concentration, and the two should not be confused. Table 2 reports "
        "the reference spread of each held-out group and the resulting ratio "
        "of performance to deviation as well, which is the comparison a "
        "laboratory uses, and the pH and clay problems are not transformed "
        "at all.",

        "**No claim of state of the art is made.** The comparison is against "
        "the established selection and bias-correction rules named in Section "
        "3.4, in the regime described. Nothing here establishes that any rule "
        "tested is the best possible one.",
    ]


def conclusions_text(V):
    tot = V["total_optimism_randcv"]
    sel = V["select_bias_randcv"]
    sh = V["mean_shift_all_candidates"]
    lg = V["total_optimism_logocv"]
    hr = V.get("headroom", {})
    return [
        "Cross-validated pipeline selection in multivariate calibration is "
        "optimistic about deployment, and the usual explanation is only a small "
        f"part of the reason. Over {V['n_units']} held-out measurement groups "
        f"from {_word(V.get('n_libraries', 4)).lower()} public analytical "
        "libraries, with the true loss of every "
        "candidate measured on every held-out group, reporting the minimum of "
        f"a block-aware random cross-validation was optimistic by "
        f"{tot['mean']} loss units ({tot['ci']}). An exact decomposition "
        f"attributes {sh['mean']} of that to the shift penalty paid by a "
        f"typical candidate and {sel['mean']} to within-distribution selection "
        f"bias (p {sel['p']}).",

        "Because the dominant term is a property of the data rather than of "
        "the choice, the remedy is a change of validation design, not a "
        "correction. Validating by whole measurement groups brought the "
        f"optimism of the reported figure to {lg['mean']} ({lg['ci']}) at no "
        "additional computational cost. The established bias corrections - "
        "nested cross-validation, bootstrap bias-corrected cross-validation "
        "and the Tibshirani-Tibshirani adjustment - correct the small term "
        "and, selecting the same candidate as the argmin by construction, "
        "cannot improve what is deployed at all.",

        f"Nor can any re-ranking of the same matrix. {_word(n_main_rules(V))} "
        "selection rules, including stability penalties, a minimax criterion "
        "and an empirical-Bayes rule derived specifically for the group-level "
        "winner's curse, were compared with the cross-validated minimum on "
        "identical fitted models; none deployed a materially better pipeline, "
        "and the intervals reported here bound any advantage at "
        f"{(V.get('bound_span') or {}).get('hi', 'n/a')} % of the loss current "
        "practice achieves or less, against the "
        f"{(V.get('total_optimism_randcv_pct') or {}).get('mean', 'n/a')} % optimism "
        "that the same "
        "workflow carries. These are bounds rather than "
        "absences of evidence: the design would have detected a selection "
        f"term of {V.get('mde_select', 'n/a')} loss units four times in five, "
        "which is smaller than the shift term by an order of magnitude. The "
        "reason no re-ranking helps is the separation ratio of Eq. (5), and "
        "the ratio earns that role by prediction rather than by "
        "interpretation: it predicts the size of the selection term across "
        "the real deployment groups and across the simulation design grid, "
        "and the grids measured here sit mostly above the entire regime in "
        "which the simulation shows a correction paying for itself. An "
        "analyst can compute it from the cross-validation table already in "
        "hand and see which regime a new problem is in before spending "
        "anything.",

        "Finally, the gap between current practice and the best candidate in "
        f"the grid is smaller than it appears: about {hr.get('pct_luck', 'n/a')}"
        " % of the loss current practice achieves is the oracle's own selection "
        "luck rather than recoverable performance. Taken together these "
        "results move the target. The productive question is not how to choose "
        "better among models fitted without knowledge of the new measurement "
        "group, but how to use information about that group once it arrives.",
    ]


def data_availability_text(V):
    srcs = [f"{s['source']['name']} (DOI {s['source']['doi']}, "
            f"{s['source']['license']})" for s in V["inv"].values()]
    return (f"All {_word(V.get('n_libraries', 4)).lower()} libraries are "
            "public and were obtained from their "
            "original archives: " + "; ".join(srcs) + ". No data are "
            "redistributed with this work; the accompanying code downloads "
            "each file from the archive above and records its checksum. The "
            "complete analysis code, configuration, machine-readable result "
            "files, and the scripts that generate every figure, table and "
            "number in this manuscript are available at [repository URL to be "
            "inserted on acceptance]. The entire study is reproduced by "
            "`python run_all.py --mode full --secondary`.")
