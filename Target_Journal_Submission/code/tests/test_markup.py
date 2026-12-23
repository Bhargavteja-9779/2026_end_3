"""Mathematical notation must survive the document builder's markup pass.

The builders accept a little Markdown for bold lead-ins and italics. An
asterisk is also notation in this paper: Eq. (1) defines L*(k) as the loss on
an unseen measurement group g*. A permissive italic rule pairs those two
asterisks with each other, deletes both and italicises the prose between them,
so the symbol in the equation stops matching the symbol in the sentence that
discusses it. These tests pin the flanking rule that prevents it.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from build_manuscript import _MD          # noqa: E402


def _render(text):
    """Reproduce what para() writes: the visible text and the italic spans."""
    visible, italics = [], []
    for tok in _MD.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            visible.append(tok[2:-2])
        elif ((tok.startswith("*") and tok.endswith("*") and len(tok) > 1)
              or (tok.startswith("_") and tok.endswith("_") and len(tok) > 1)):
            visible.append(tok[1:-1])
            italics.append(tok[1:-1])
        else:
            visible.append(tok)
    return "".join(visible), italics


def test_notation_asterisks_survive():
    src = ("the expectation is over new measurement groups g*. Published "
           "practice estimates L*(k) by the cross-validated loss.")
    out, italics = _render(src)
    assert out == src, "an asterisk used as notation was deleted"
    assert italics == [], "prose between two notation asterisks was italicised"


def test_superscript_star_in_several_symbols():
    src = "Write L*(k), g*, y* and p* for the deployment quantities."
    out, italics = _render(src)
    assert out == src
    assert italics == []


def test_subscript_underscores_survive():
    """The paper writes subscripts as X_y in prose, matching its equations.

    A permissive underscore rule pairs the underscore of one symbol with the
    underscore of the next, so a paragraph that defines mu_k, b_g and sigma_k
    loses those underscores and italicises the words between them - and which
    ones survive depends only on where the accidental pairing falls, so the
    same symbol can print two different ways in one paragraph.
    """
    src = ("Here \u03bc_k is the expected loss, b_g is a group effect, and "
           "\u03c3_k\u00b2 is the group-interaction variance; the sampling "
           "error \u03c3_k/\u221aG is heteroscedastic, and K_eff replaces K.")
    out, italics = _render(src)
    assert out == src, "a subscript underscore was deleted"
    assert italics == [], "prose between two subscripts was italicised"


def test_decomposition_symbols_render_consistently():
    src = ("\u0394_total = \u0394_select + \u0394_shift + "
           "\u0394_interaction, where \u2113_out and \u2113_in differ.")
    out, _ = _render(src)
    assert out == src
    for sym in ("_total", "_select", "_shift", "_interaction", "_out", "_in"):
        assert sym in out, f"{sym} was eaten by the markup pass"


def test_filenames_are_not_subscripted_or_italicised():
    src = "Run run_all.py and read problem_meta.json for the tiers."
    out, italics = _render(src)
    assert out == src
    assert italics == []


def test_bold_lead_in_still_works():
    out, italics = _render("**Scope.** The rest of the sentence.")
    assert out == "Scope. The rest of the sentence."
    assert italics == []


def test_real_italics_still_work():
    out, italics = _render("the journal *Analytica Chimica Acta* publishes it")
    assert out == "the journal Analytica Chimica Acta publishes it"
    assert italics == ["Analytica Chimica Acta"]
    out, italics = _render("an _emphasised_ word")
    assert out == "an emphasised word"
    assert italics == ["emphasised"]
