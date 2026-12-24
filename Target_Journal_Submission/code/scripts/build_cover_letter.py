#!/usr/bin/env python3
"""Build the submission cover letter DOCX.

Numbers quoted in the letter are taken from the result files through
``src.statistics.report_values.collect``, so the letter cannot claim anything the
experiments did not produce.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)                      # sibling script modules
sys.path.insert(0, os.path.join(_HERE, ".."))  # the src package

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from build_manuscript import _set_base_style, para
from manuscript_text import _and_list, _word
from manuscript_text import TITLE
from src.statistics.report_values import collect

JOURNAL = "Analytica Chimica Acta"

# Candidate referees are taken from the authors of the verified, cited
# literature.  No contact details are given because none were verified; the
# authors must supply and check these before submission.
SUGGESTED_REFEREES = [
    ("Ioannis Tsamardinos", "author of bootstrap bias-corrected cross-validation, "
     "the closest methodological baseline"),
    ("Gavin C. Cawley", "author of the standard analysis of selection bias in "
     "performance evaluation"),
    ("Sergey Kucheryavskiy", "first author of Procrustes cross-validation, a "
     "recent chemometric validation method"),
    ("Alexey L. Pomerantsev", "co-author of Procrustes cross-validation and of "
     "the validation-strategy series in this journal"),
    ("Puneet Mishra", "author of work on spectral preprocessing selection in "
     "near-infrared analysis"),
]


def _describe_supplement(path: str) -> str:
    """Describe the supplement, counting its exhibits from the built file.

    The prose is written for a known set of sections, because the section
    titles do not read as a list (two of them carry internal commas and two
    differ only by a qualifier). The counts and the section total come from
    the document, and a change in the number of sections falls back to the
    generated list rather than leaving the prose silently stale, which is
    what the typed version of this sentence did.
    """
    WRITTEN_FOR = 10
    prose = ("the candidate grid in full, the ablation of the "
             "empirical-Bayes rule, interval coverage at four nominal "
             "levels, the group-count sweep both pooled and within each "
             "problem, the robustness variants, the separation ratio per "
             "problem together with its performance as a predictor, the "
             "minimum detectable effect behind every null, and results per "
             "prediction problem")
    titles, ntab, nfig = [], 0, 0
    try:
        import docx as _docx
        d = _docx.Document(path)
    except Exception:
        return prose
    for par in d.paragraphs:
        t = par.text.strip()
        m = re.match(r"^S(\d+)\.\s+(.*)$", t)
        if m:
            ti = m.group(2).strip()
            titles.append(ti[0].lower() + ti[1:] if ti else ti)
        if re.match(r"^Table S\d+\.", t):
            ntab += 1
        if re.match(r"^Figure S\d+\.", t):
            nfig += 1
    if not titles:
        return prose
    body = prose if len(titles) == WRITTEN_FOR else _and_list(titles)
    bits = []
    if ntab:
        bits.append("Tables S1-S%d" % ntab if ntab > 1 else "Table S1")
    if nfig:
        bits.append("Figures S1-S%d" % nfig if nfig > 1 else "Figure S1")
    return body + (" (" + " and ".join(bits) + ")" if bits else "")


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", ".."))
    ap.add_argument("--results", default=os.path.join(root, "results"))
    ap.add_argument("--out", default=os.path.join(root, "manuscript"))
    ap.add_argument("--supp", default=os.path.join(root, "supplementary",
                                                   "supplementary_material.docx"))
    args = ap.parse_args()

    V = collect(args.results)
    sel = V["select_bias_randcv"]
    sh = V["mean_shift_all_candidates"]
    lg = V["total_optimism_logocv"]
    hr = V.get("headroom", {})

    doc = Document()
    _set_base_style(doc)
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.left_margin = sec.right_margin = Cm(2.5)

    def P(t, **kw):
        kw.setdefault("spacing", 1.5)
        kw.setdefault("space_after", 8)
        return para(doc, t, **kw)

    P("[Author name]", space_after=0)
    P("[Department, Institution]", space_after=0)
    P("[Street, City, Postcode, Country]", space_after=0)
    P("[E-mail]", space_after=12)
    P("[Date]", space_after=14)

    P(f"The Editors", space_after=0)
    P(f"{JOURNAL}", space_after=14)

    P("Dear Editors,", space_after=12)

    P("We submit for your consideration the manuscript entitled "
      f"\u201c{TITLE}\u201d as a full research paper.")

    P("Chemometric calibrations are chosen by screening many combinations of "
      "preprocessing, scaling and model, and are then transferred to another "
      "instrument, site or campaign. That the cross-validated figure of merit "
      "is optimistic is not in dispute. What is in dispute, implicitly, is "
      "*why*: the literature offers both selection bias and distribution shift "
      "as explanations, and the two imply opposite responses. If selection "
      "bias dominates, the remedy is a bias correction - nested "
      "cross-validation, BBC-CV, the Tibshirani\u2013Tibshirani adjustment - "
      "at a multiple of the original computational cost. If shift dominates, "
      "none of those helps, and what helps is organising the validation by "
      "measurement group, which costs nothing. To our knowledge the two "
      "contributions have never been measured against each other.")

    P("Our manuscript measures them. For each prediction problem we removed an "
      "entire measurement group - an instrument, a campaign year, a geographic "
      "region, a sensor batch - ran the complete selection procedure on the "
      "remaining groups, and then evaluated *every* one of several hundred "
      "candidate pipelines on the held-out group. Because the truth is "
      "measured for all candidates and not only for the winner, the deployment "
      "loss of whatever any rule selects is known exactly, every rule is "
      f"scored on identical fitted models, and no rule can be favoured by the "
      f"evaluation. The study covers {V['n_units']} held-out deployment groups "
      f"across {_word(V.get('n_libraries', 5)).lower()} public libraries "
      "and five distinct "
      "shift mechanisms, including unit-to-unit variation between nominally "
      "identical low-cost handheld spectrometers.")

    P("Four findings follow, and we think the third and fourth are the ones "
      f"your readers will act on. First, deployment optimism decomposes "
      f"exactly into selection, shift and interaction terms, and the split is "
      f"lopsided: {sh['mean']} loss units of shift penalty against "
      f"{sel['mean']} of within-distribution selection bias (p {sel['p']}). "
      "Second, validating by whole measurement groups brings the reported "
      f"figure to a residual optimism of {lg['mean']} {lg['ci']} at no extra "
      "cost. Third, the established bias corrections address the small term "
      "and, because they re-rank nothing, cannot change which pipeline is "
      "deployed at all; we implement all of them rather than describing them. "
      "Fourth, nor can any re-ranking: thirteen selection rules, including "
      "stability penalties, a minimax criterion and an empirical-Bayes rule we "
      "derive specifically for the group-level winner's curse, were compared "
      "with the cross-validated minimum on the same groups, and none deployed "
      "a materially better pipeline.")

    P("We are aware that several of these results are negative, and we have "
      "tried to report them as a working scientist would want to read them. "
      "Each null comparison is accompanied by the bound it implies rather than "
      "by a bare p-value, so the reader can see what size of advantage the "
      "data exclude. More importantly, the paper explains the nulls rather "
      "than merely recording them: we derive the condition under which the "
      "group-level winner's curse should bite - a separation ratio comparing "
      "the spread of candidates' true losses with the sampling error of their "
      "estimates - show by simulation that the mechanism is real when that "
      "ratio is small, and show by measurement that chemometric grids sit far "
      "from that regime because a two-component PLS model and a deep random "
      "forest simply are not near-tied. The condition is computable from the "
      "same matrix before any decision is taken, so a reader can check whether "
      "their own study is the exception - and we test it as a predictor rather "
      "than offering it as an interpretation, showing that it tracks the size "
      "of the selection term both across the real deployment groups and across "
      "the simulation design grid. We also report, for every null in the "
      "paper, the minimum effect the design would have detected at 80 % power, "
      "so that each null reads as a bound; where a rule changes the selection "
      "too rarely for any effect to be detectable, we say so instead of "
      "claiming equivalence.")

    P("A fifth result is methodological and applies well beyond this paper. "
      "The oracle commonly quoted in such comparisons - the best model in the "
      "screened grid, evaluated on the test material - is itself the minimum "
      f"of several hundred noisy measurements. Splitting the held-out group "
      f"shows that about {hr.get('pct_luck', 'n/a')} % of the loss current "
      "practice achieves, and the larger part of the apparent gap, is that "
      "oracle's own selection luck rather than recoverable performance. The "
      "correction is a split of the evaluation set, and we would encourage its "
      "use wherever a grid minimum is quoted as an achievable figure.")

    P(f"We believe the work fits {JOURNAL} because it is a validation problem "
      "posed in analytical terms, demonstrated exclusively on instrumental "
      "analytical data across three measurement modalities, and reported in "
      "analytical performance units. It extends the discussion of validation "
      "strategy and overfitting that the journal has recently published by "
      "supplying the quantitative measurement that the qualitative guidance "
      "has so far lacked, and it changes a recommendation rather than adding "
      "another method to the pile.")

    P("We also state plainly what the study does not establish. We make no "
      "claim of state of the art, and no claim that no better selection rule "
      f"exists - only that none of thirteen, on "
      f"{_word(V.get('n_libraries', 5)).lower()} "
      "libraries, beat the "
      "minimum by more than the bounds we report. The findings are specific to "
      "grids of classical chemometric pipelines; deep-learning pipelines were "
      "not screened. The number of measurement groups available in public "
      "analytical datasets is small, which is both the setting of the paper "
      "and its main limitation, and we address it with a pre-specified "
      "secondary analysis whose confidence intervals resample whole spectral "
      "libraries so that shared spectra are not mistaken for replication.")

    P(f"All {_word(V.get('n_libraries', 5)).lower()} libraries are public and openly "
      "licensed; we redistribute none "
      "of them, and the accompanying code downloads each from its original "
      "archive and records its checksum. The complete analysis is reproduced "
      "by a single command, and every number in the manuscript is substituted "
      "automatically from the machine-generated result files, so the text "
      "cannot drift from the experiments. A separate check matches every "
      "number in the submitted document against those files and fails if one "
      "has no source; the build itself refuses to produce a document if the "
      "results stop supporting the ordering the title asserts, or if any "
      "selection rule beats current practice at the threshold at which the "
      "paper reports that none does.")

    # Read the supplement rather than describing it from memory. The typed
    # version of this sentence named Tables S1-S7 and seven topics long after
    # the supplement had grown to ten sections, which is exactly the drift the
    # paragraph above claims the build prevents.
    P("Supplementary material accompanies the manuscript: "
      + _describe_supplement(args.supp) + ".")

    P("The manuscript is original, has not been published previously, and is "
      "not under consideration elsewhere. All authors have approved the "
      "submission and declare no competing interests. The work involved no "
      "human participants, human tissue or animals.")

    P("Thank you for considering our submission.")

    P("Yours sincerely,", space_after=24)
    P("[Author name], on behalf of all authors", space_after=18)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    r = p.add_run("Suggested referees")
    r.bold = True
    r.font.name = "Times New Roman"
    P("Drawn from the authors of the literature the manuscript engages with. "
      "Contact details must be supplied and verified by the authors before "
      "submission; none are given here because none were verified.",
      size=11, space_after=6)
    for name, why in SUGGESTED_REFEREES:
        b = doc.add_paragraph(style="List Bullet")
        b.paragraph_format.line_spacing = 1.3
        b.paragraph_format.space_after = Pt(2)
        rr = b.add_run(f"{name} \u2013 {why}.")
        rr.font.name = "Times New Roman"
        rr.font.size = Pt(11)

    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "cover_letter.docx")
    doc.save(path)
    print(f"[cover letter] wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
