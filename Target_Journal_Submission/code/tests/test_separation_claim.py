"""A separation claim must follow the measurement, not precede it.

Section 3.1 quotes nearest-neighbour distances within and across measurement
groups for each library. The sentence used to assert, for every library alike,
that the distances confirm the grouping separates the data - including for the
one library whose across-group distance is *smaller* than its within-group
distance, where the quoted numbers contradict the claim made from them. These
tests pin the conditional wording that replaced it.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from manuscript_text import _separation_sentence       # noqa: E402


def _la(within, matched, raw=None):
    return {"median_nn_distance_within_group": within,
            "median_nn_distance_across_groups": raw if raw is not None
            else matched,
            "median_nn_distance_across_groups_size_matched": matched,
            "nn_separation_ratio_size_matched": matched / within}


def test_clear_separation_is_claimed():
    la = _la(0.73, 3.37, raw=2.49)
    txt = _separation_sentence(la)
    assert "separates the data rather than partitioning it arbitrarily" in txt
    assert f"{la['nn_separation_ratio_size_matched']:.2f}" in txt


def test_marginal_separation_is_not_overclaimed():
    txt = _separation_sentence(_la(1.02, 1.24, raw=0.68))
    assert "separates the data rather than partitioning it arbitrarily" not in txt
    assert "barely" in txt
    assert "instrument response" in txt
    # both figures must be visible, so the reader can see the correction
    assert "0.68" in txt and "1.24" in txt


def test_absence_of_separation_is_stated_plainly():
    txt = _separation_sentence(_la(1.00, 0.80, raw=0.70))
    assert "below one" in txt
    assert "no evidence of" in txt
    assert "separates the data rather than partitioning it arbitrarily" not in txt


def test_every_shipped_library_claim_matches_its_own_numbers():
    """The claim in the built manuscript must agree with the stored ratio."""
    import json
    here = os.path.dirname(__file__)
    path = os.path.join(here, "..", "..", "results", "dataset_inventory.json")
    if not os.path.exists(path):
        return
    with open(path) as fh:
        inv = json.load(fh)
    for key, rec in inv.items():
        la = rec.get("leakage_audit", rec)
        if la.get("nn_separation_ratio_size_matched") is None:
            continue
        txt = _separation_sentence(la)
        r = la["nn_separation_ratio_size_matched"]
        claims = "separates the data rather than partitioning it arbitrarily" in txt
        assert claims == (r >= 1.3), (
            f"{key}: ratio {r:.2f} but separation claimed={claims}")
        if r < 1.0:
            assert "no evidence of" in txt, key


def test_no_internal_keys_reach_the_documents():
    """Rule and variant keys are code identifiers, not prose for a reader.

    Internal keys have leaked into the shipped documents twice: variant keys
    into the robustness table, and rule keys into the minimum-detectable-effect
    table, both through columns built straight from a results file. This test
    reads the built documents if they are present and fails on any key.
    """
    import json
    import docx

    here = os.path.dirname(__file__)
    root = os.path.join(here, "..", "..")
    meta_path = os.path.join(root, "results", "problem_meta.json")
    if not os.path.exists(meta_path):
        return
    with open(meta_path) as fh:
        keys = set(json.load(fh))
    keys |= {"cv_argmin", "geb_select", "geb_noshrink", "geb_homoscedastic",
             "geb_naive_keff", "one_se", "sd_penalty", "worst_group",
             "rank_mean", "median_group", "bbc_group", "bbc_sample",
             "tt_correct", "nested_logo", "neural_grid", "small_grid",
             "alt_assignment", "no_binning", "nested_blocks", "zone_groups"}
    targets = [
        os.path.join(root, "manuscript", "manuscript.docx"),
        os.path.join(root, "supplementary", "supplementary_material.docx"),
        os.path.join(root, "manuscript", "cover_letter.docx"),
    ]
    for path in targets:
        if not os.path.exists(path):
            continue
        doc = docx.Document(path)
        text = "\n".join(p.text for p in doc.paragraphs)
        for tb in doc.tables:
            text += "\n" + " ".join(c.text for r in tb.rows for c in r.cells)
        found = sorted(k for k in keys if k in text)
        assert not found, f"{os.path.basename(path)} contains {found}"


def test_no_mathtext_reaches_the_documents():
    """Matplotlib markup must not be printed literally in a submitted file.

    Axis labels written for the figures were reused as table headers and row
    labels, so the manuscript printed "$\\sigma_k$" and "$r_{rb}$" verbatim.
    """
    import re
    import docx
    root = os.path.join(os.path.dirname(__file__), "..", "..")
    files = [os.path.join(root, "manuscript", "manuscript.docx"),
             os.path.join(root, "manuscript", "cover_letter.docx"),
             os.path.join(root, "supplementary", "supplementary_material.docx")]
    pat = re.compile(r"\$[^$]{1,40}\$")
    found = []
    for f in files:
        if not os.path.exists(f):
            continue
        d = docx.Document(f)
        chunks = [p.text for p in d.paragraphs]
        for tb in d.tables:
            for r in tb.rows:
                chunks += [c.text for c in r.cells]
        for t in chunks:
            if "\\" in t or pat.search(t or ""):
                found.append((os.path.basename(f), t.strip()[:70]))
    assert not found, f"mathtext or a stray backslash in a document: {found[:4]}"


def test_demath_renders_the_markup_the_figures_use():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    from build_manuscript import demath
    assert demath("$\\sigma_k$") == "\u03c3\u2096"
    assert demath("$\\mu_k$ vs $\\sigma_k^2$") == "\u03bc\u2096 vs \u03c3\u2096\u00b2"
    assert demath("$R^2$") == "R\u00b2"
    assert demath("plain 10$") == "plain 10$"
    assert demath("$\\rho$") == "\u03c1"


def test_author_names_render_correctly():
    """Crossref metadata needs repair before it can be printed.

    Its scikit-learn record concatenates given and family names, it files
    surname particles under the given name, and hyphenated given names lose
    their hyphen if dots are stripped before the hyphen is split.
    """
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    from build_manuscript import _format_authors
    cases = [
        ("Rinnan, \u00c5smund and Berg, Frans van den and Engelsen, S\u00f8ren Balling",
         "\u00c5. Rinnan, F. van den Berg, S.B. Engelsen"),
        ("PedregosaFabian and Duchesnay\u00c9douard",
         "F. Pedregosa, \u00c9. Duchesnay"),
        ("Wadoux, Alexandre M. J.\u2010C.", "A.M.J.-C. Wadoux"),
        ("Rossel, Raphael A. Viscarra", "R.A. Viscarra Rossel"),
        ("Golay, Marcel J. E.", "M.J.E. Golay"),
        ("Dem\u0161ar, Janez", "J. Dem\u0161ar"),
    ]
    for raw, want in cases:
        assert _format_authors(raw) == want, (raw, _format_authors(raw))


def test_no_malformed_author_names_in_the_reference_list():
    import re
    import docx
    root = os.path.join(os.path.dirname(__file__), "..", "..")
    f = os.path.join(root, "manuscript", "manuscript.docx")
    if not os.path.exists(f):
        return
    d = docx.Document(f)
    refs = [p.text for p in d.paragraphs if re.match(r"^\[\d+\]\s", p.text)]
    assert refs, "no reference list found"
    for t in refs:
        head = t.split(",")[0:12]
        joined = ", ".join(head)
        # A lowercase letter followed by an uppercase one inside one word is
        # Crossref's concatenated-name defect ("PedregosaFabian"). Scottish
        # and Irish patronymics have the same shape and are legitimate, so
        # they are exempt: this flagged MacDougall on its first run.
        for word in re.findall(r"\b[A-Z][a-z]{2,}[A-Z][a-z]\w*", joined):
            assert word.startswith(("Mac", "Mc", "Fitz", "O'", "De", "Di",
                                    "La", "Le", "Van", "Von")), t[:90]
        # An initial that lost its letter.
        assert "-." not in joined and " ." not in joined, t[:90]
