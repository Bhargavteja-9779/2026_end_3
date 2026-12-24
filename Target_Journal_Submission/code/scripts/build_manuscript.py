#!/usr/bin/env python3
"""Build the submission DOCX for Analytica Chimica Acta from the result files.

Every quantitative statement in the text is substituted from
``results/statistics.json`` via ``src.statistics.report_values.collect``; the
builder has no hard-coded experimental numbers, so the manuscript cannot drift
away from the experiments.

Usage:  python scripts/build_manuscript.py --results ../results --out ../manuscript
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
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from src.statistics.report_values import collect

SERIF = "Times New Roman"


# --------------------------------------------------------------------------
# docx helpers
# --------------------------------------------------------------------------

def _set_base_style(doc: Document):
    st = doc.styles["Normal"]
    st.font.name = SERIF
    st.font.size = Pt(12)
    st.paragraph_format.line_spacing = 2.0
    st.paragraph_format.space_after = Pt(0)
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), SERIF)


def _line_numbers(section):
    """Elsevier asks for continuous line numbering in submitted manuscripts."""
    sp = section._sectPr
    ln = OxmlElement("w:lnNumType")
    ln.set(qn("w:countBy"), "1")
    ln.set(qn("w:restart"), "continuous")
    ln.set(qn("w:distance"), "360")
    sp.append(ln)


def _page_numbers(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for instr in ("begin", "PAGE", "end"):
        el = OxmlElement("w:fldChar") if instr != "PAGE" else OxmlElement("w:instrText")
        if instr == "PAGE":
            el.set(qn("xml:space"), "preserve")
            el.text = " PAGE "
        else:
            el.set(qn("w:fldCharType"), instr)
        r._r.append(el)
    r.font.name = SERIF
    r.font.size = Pt(11)


def h(doc, text, level=1, space_before=12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 2.0
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = SERIF
    r.font.size = Pt(13 if level == 1 else 12)
    r.italic = level >= 3
    # Give the heading an outline level. The run formatting above is direct,
    # so the document had no outline at all: Word's navigation pane and the
    # converters a production editor runs saw one flat list of paragraphs.
    # Setting outlineLvl adds the structure without changing how it looks.
    _set_outline_level(p, level)
    return p


def _set_outline_level(p, level: int):
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    pr = p._p.get_or_add_pPr()
    for old_el in pr.findall(qn("w:outlineLvl")):
        pr.remove(old_el)
    el = OxmlElement("w:outlineLvl")
    el.set(qn("w:val"), str(max(0, min(8, int(level) - 1))))
    pr.append(el)


# Emphasis markup. A single asterisk opens italics only where Markdown would
# let it: at the start or after a space or opening bracket, and closing only
# before a space, punctuation or the end. Without that restriction an
# asterisk used as mathematical notation pairs with the next one anywhere in
# the paragraph, so "L*(k)" and "g*" render as "L(k)" and "g" with the prose
# between them silently italicised - the notation of Eq. (1) is then not the
# notation of the sentence that discusses it. The same holds for the
# underscore, which this paper uses for subscripts in prose: without the
# rule, the underscores of "mu_k" and "b_g" pair with each other, both
# vanish and the words between them are italicised.
_MD = re.compile(
    r"(\*\*[^*]+\*\*"
    r"|(?<![^\s(\[])\*[^\s*](?:[^*]*[^\s*])?\*(?![A-Za-z0-9(\[])"
    r"|(?<![^\s(\[])_[^\s_](?:[^_]*[^\s_])?_(?![A-Za-z0-9(\[]))")


def para(doc, text, indent=False, size=12, spacing=2.0, align=None,
         space_after=0, italic=False):
    """Paragraph with lightweight **bold** / *italic* markup."""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = spacing
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Cm(0.5)
    if align:
        p.alignment = align
    for tok in _MD.split(text):
        if not tok:
            continue
        r = p.add_run()
        if tok.startswith("**") and tok.endswith("**"):
            r.text, r.bold = tok[2:-2], True
        elif (tok.startswith("*") and tok.endswith("*")) or \
             (tok.startswith("_") and tok.endswith("_")):
            r.text, r.italic = tok[1:-1], True
        else:
            r.text = tok
        r.font.name = SERIF
        r.font.size = Pt(size)
        if italic:
            r.italic = True
    return p


def bullet(doc, text, size=12):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(2)
    for tok in _MD.split(text):
        if not tok:
            continue
        r = p.add_run()
        if tok.startswith("**") and tok.endswith("**"):
            r.text, r.bold = tok[2:-2], True
        elif tok.startswith("*") and tok.endswith("*"):
            r.text, r.italic = tok[1:-1], True
        else:
            r.text = tok
        r.font.name = SERIF
        r.font.size = Pt(size)
    return p


def equation(doc, text, number):
    """Centred display equation with a right-aligned number."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.font.name = "Cambria Math"
    r.font.size = Pt(12)
    r.italic = True
    t = p.add_run(f"\t({number})")
    t.font.name = SERIF
    t.font.size = Pt(12)
    tabs = p.paragraph_format.tab_stops
    tabs.add_tab_stop(Cm(16.0))
    return p


def caption(doc, text, size=11):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(10)
    for i, tok in enumerate(_MD.split(text)):
        if not tok:
            continue
        r = p.add_run()
        if tok.startswith("**") and tok.endswith("**"):
            r.text, r.bold = tok[2:-2], True
        elif tok.startswith("*") and tok.endswith("*"):
            r.text, r.italic = tok[1:-1], True
        else:
            r.text = tok
        r.font.name = SERIF
        r.font.size = Pt(size)
    return p


_GREEK = {
    "alpha": "\u03b1", "beta": "\u03b2", "gamma": "\u03b3", "delta": "\u03b4",
    "epsilon": "\u03b5", "kappa": "\u03ba", "lambda": "\u03bb", "mu": "\u03bc",
    "rho": "\u03c1", "sigma": "\u03c3", "tau": "\u03c4", "phi": "\u03c6",
    "chi": "\u03c7", "psi": "\u03c8", "omega": "\u03c9", "Delta": "\u0394",
    "Sigma": "\u03a3", "Omega": "\u03a9", "times": "\u00d7", "leq": "\u2264",
    "geq": "\u2265", "approx": "\u2248", "pm": "\u00b1", "sqrt": "\u221a",
    "infty": "\u221e", "cdot": "\u00b7",
}
_SUB = {"0": "\u2080", "1": "\u2081", "2": "\u2082", "3": "\u2083",
        "4": "\u2084", "5": "\u2085", "6": "\u2086", "7": "\u2087",
        "8": "\u2088", "9": "\u2089", "a": "\u2090", "e": "\u2091",
        "i": "\u1d62", "j": "\u2c7c", "k": "\u2096", "n": "\u2099",
        "g": "\u1d67", "r": "\u1d63", "t": "\u209c", "u": "\u1d64"}
_SUP = {"0": "\u2070", "1": "\u00b9", "2": "\u00b2", "3": "\u00b3"}


def demath(text) -> str:
    """Render matplotlib mathtext as plain Unicode.

    Axis labels written for the figures were reused as table headers and row
    labels, where nothing interprets them: the submitted document printed
    "$\\sigma_k$" and "$r_{rb}$" literally. Figures keep the mathtext; the
    documents get this.
    """
    s = str(text)
    if "$" not in s:
        return s
    def _one(m):
        body = m.group(1)
        for name, ch in _GREEK.items():
            body = re.sub(r"\\" + name + r"(?![A-Za-z])", ch, body)
        def _script(mm, table):
            inner = mm.group(1) or mm.group(2) or ""
            if inner and all(c in table for c in inner):
                return "".join(table[c] for c in inner)
            return ("_" if table is _SUB else "^") + inner
        body = re.sub(r"_\{([^{}]*)\}|_(\w)",
                      lambda mm: _script(mm, _SUB), body)
        body = re.sub(r"\^\{([^{}]*)\}|\^(\w)",
                      lambda mm: _script(mm, _SUP), body)
        return body.replace("\\,", " ").replace("{", "").replace("}", "")
    s = re.sub(r"\$([^$]*)\$", _one, s)
    return s.replace("\\", "")


def add_table(doc, rows, header, caption_text, number, font=9,
              col_widths=None, label=None):
    caption(doc, f"**{label or f'Table {number}'}.** {caption_text}")
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.autofit = True
    hdr = t.rows[0].cells
    for i, htext in enumerate(header):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(demath(htext))
        r.bold = True
        r.font.name = SERIF
        r.font.size = Pt(font)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(demath(val))
            r.font.name = SERIF
            r.font.size = Pt(font)
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    return t


def add_figure(doc, path, number, caption_text, width_cm=16.0, label=None):
    if not os.path.exists(path):
        para(doc, f"[figure file missing: {os.path.basename(path)}]")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(doc, f"**{label or f'Fig. {number}'}.** {caption_text}")


def read_table_csv(path):
    import csv
    with open(path, newline="") as fh:
        rr = list(csv.reader(fh))
    return rr[0], rr[1:]


# --------------------------------------------------------------------------
# bibliography: numbered Elsevier style, generated from the verified .bib
# --------------------------------------------------------------------------

_BIB_ENTRY = re.compile(r"@\w+\{([^,]+),(.*?)\n\}", re.S)
_BIB_FIELD = re.compile(r"(\w+)\s*=\s*\{(.*?)\}\s*,?\s*\n", re.S)


def parse_bib(path):
    """Parse the verified bibliography into {key: {field: value}}."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    out = {}
    for key, body in _BIB_ENTRY.findall(text):
        fields = {k.lower(): " ".join(v.split())
                  for k, v in _BIB_FIELD.findall(body + "\n")}
        out[key.strip()] = fields
    return out


# Surname particles. Crossref puts these in the given-name field, and
# initialising them produced "F.v.d. Berg" for Frans van den Berg.
_PARTICLES = {"van", "von", "der", "den", "de", "del", "della", "di", "da",
              "dos", "das", "du", "la", "le", "ten", "ter", "al", "bin",
              "ibn", "af", "zu"}

# Compound surnames whose second element Crossref files under the given name.
# No rule can separate these from a middle name - "Raphael A. Viscarra" and
# "Søren Balling" have the same shape - so the few that occur in this
# bibliography are listed explicitly. Each maps the family name Crossref
# gives to the trailing given-name words that belong with it.
_COMPOUND_SURNAMES = {"Rossel": ("Viscarra",)}


def _initials(first: str) -> str:
    """'Alexandre M. J.-C.' -> 'A.M.J.-C.'; keeps hyphenated initials.

    Dots are stripped inside each whitespace-separated token rather than
    across the whole string, because doing it first turned "J.-C." into two
    tokens, "J" and "-C", and the second initialised to a bare ".".
    """
    bits = []
    for token in first.split():
        groups = []
        for part in re.split(r"[-\u2010\u2011]", token):
            letters = [q[0] for q in part.split(".") if q.strip()]
            if letters:
                groups.append("".join(f"{c}." for c in letters))
        if groups:
            bits.append("-".join(groups))
    return "".join(bits)


def _split_concatenated(name: str):
    """Crossref's scikit-learn record stores 'PedregosaFabian' with no comma.

    Splits at the boundary between a lowercase letter and an uppercase one,
    which recovers family and given for that record and leaves ordinary
    single-word names alone.
    """
    if " " in name or "." in name or "-" in name or len(name) < 4:
        return None
    # Unicode case tests, not an ASCII character class: the first attempt
    # missed "DuchesnayEdouard" with an accented E.
    for i in range(1, len(name) - 1):
        if name[i].isupper() and name[i - 1].islower():
            fam, giv = name[:i], name[i:]
            if len(fam) >= 3 and len(giv) >= 2 and fam[0].isupper():
                return fam, giv
    return None


def _format_authors(raw):
    """'Last, First and Last, First' -> 'F. Last, F. Last'."""
    names = [a.strip() for a in re.split(r"\s+and\s+", raw) if a.strip()]
    out = []
    for n in names:
        if "," in n:
            last, first = n.split(",", 1)
        else:
            cat = _split_concatenated(n.strip())
            if cat:
                last, first = cat
            else:
                parts = n.split()
                last, first = parts[-1], " ".join(parts[:-1])
        last, first = last.strip(), first.strip()
        words = first.split()
        # A compound surname filed under the given name.
        tail = _COMPOUND_SURNAMES.get(last)
        while tail and words and words[-1] in tail:
            last = words.pop() + " " + last
        # Trailing particles belong with the surname, not initialised.
        while words and words[-1].lower() in _PARTICLES:
            last = words.pop() + " " + last
        initials = _initials(" ".join(words))
        last = last.replace("\u2010", "-").replace("\u2011", "-")
        out.append(f"{initials} {last}".strip())
    if len(out) > 8:
        return ", ".join(out[:8]) + ", et al."
    return ", ".join(out)


def format_reference(fields):
    """Elsevier numbered reference from verified metadata only."""
    bits = []
    auth = fields.get("author")
    if auth:
        bits.append(_format_authors(auth) + ",")
    title = fields.get("title", "").rstrip(".")
    if title:
        bits.append(title + ",")
    jr = fields.get("journal") or fields.get("booktitle")
    if jr:
        bits.append(jr)
    vol = fields.get("volume")
    if vol:
        bits.append(str(vol))
    yr = fields.get("year")
    if yr:
        bits.append(f"({yr})")
    pg = fields.get("pages")
    if pg:
        bits.append(pg.replace("--", "-") + ".")
    elif yr:
        bits[-1] = bits[-1] + "."
    doi = fields.get("doi")
    line = " ".join(b for b in bits if b)
    if doi:
        line += f" https://doi.org/{doi}"
    return line


class Cites:
    """Replaces [key] / [key1, key2] markers by Elsevier numbers, in order."""

    # A citation key is lowercase letters followed by a four-digit year and an
    # optional suffix.  Requiring the year keeps mathematical subscripts such as
    # "S[g, k]" in the prose from being mistaken for citations.
    _KEY = r"[a-z]+\d{4}[a-z]*"
    _MARK = re.compile(r"\[(" + _KEY + r"(?:\s*,\s*" + _KEY + r")*)\]")

    def __init__(self, bib):
        self.bib = bib
        self.order = []
        self.unknown = set()

    def _num(self, key):
        if key not in self.order:
            self.order.append(key)
        return self.order.index(key) + 1

    def sub(self, text):
        def repl(m):
            keys = [k.strip() for k in m.group(1).split(",")]
            if not all(k in self.bib for k in keys):
                for k in keys:
                    if k not in self.bib:
                        self.unknown.add(k)
                return m.group(0)
            nums = sorted(self._num(k) for k in keys)
            return "[" + ",".join(str(n) for n in nums) + "]"
        return self._MARK.sub(repl, text)

    def reference_list(self):
        return [(i + 1, format_reference(self.bib[k]))
                for i, k in enumerate(self.order)]


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------


def check_provenance(tabdir: str, results_dir: str, figdir: str = None):
    """Refuse to build from tables or figures produced by a different run.

    The tables are result files like any other, so every number in them traces
    and the claim audit passes whatever run produced them. That is how a
    quick-mode table reached a built manuscript: the quick run was redirected
    with --out, but tables and figures were written to fixed project paths.
    The stamp written by make_all is the only thing that distinguishes them.
    """
    import json as _json
    want = os.path.abspath(results_dir)
    for d, what in ((tabdir, "tables"), (figdir, "figures")):
        if not d:
            continue
        p = os.path.join(d, "_provenance.json")
        if not os.path.exists(p):
            raise SystemExit(
                f"[build] {what} carry no provenance stamp. Run the figures "
                "stage so the tables and figures record which run they came "
                f"from:\n  python run_all.py --mode full --secondary "
                f"--stages figures --out {results_dir}")
        with open(p) as fh:
            stamp = _json.load(fh)
        if stamp.get("mode") != "full":
            raise SystemExit(
                f"[build] the {what} were produced by a "
                f"{stamp.get('mode')!r} run, not a full one. Quick-mode "
                "numbers are real numbers from reduced grids, so no "
                "number-level check can catch them in a document. Rebuild "
                "them from the full results before building.")
        if stamp.get("results_dir") != want:
            raise SystemExit(
                f"[build] the {what} were produced from "
                f"{stamp.get('results_dir')!r} but this build reads "
                f"{want!r}. Rebuild them from the results you are building "
                "from.")


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", ".."))
    ap.add_argument("--results", default=os.path.join(root, "results"))
    ap.add_argument("--figures", default=os.path.join(root, "figures"))
    ap.add_argument("--tables", default=os.path.join(root, "tables"))
    ap.add_argument("--bib", default=os.path.join(root, "supplementary",
                                                  "references.bib"))
    ap.add_argument("--out", default=os.path.join(root, "manuscript"))
    args = ap.parse_args()

    V = collect(args.results)
    bib = parse_bib(args.bib)
    cites = Cites(bib)

    import manuscript_text as mt

    for i, b in enumerate(mt.HIGHLIGHTS, 1):
        if len(b) > 85:
            raise SystemExit(f"highlight {i} is {len(b)} characters (limit 85): {b}")
    if not 3 <= len(mt.HIGHLIGHTS) <= 5:
        raise SystemExit("Elsevier allows 3-5 highlights")

    check_provenance(args.tables, args.results, args.figures)
    doc = Document()
    _set_base_style(doc)
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.left_margin = sec.right_margin = Cm(2.5)
    _line_numbers(sec)
    _page_numbers(sec)

    mt.build(doc, V, args.figures, args.tables, cites)

    if cites.unknown:
        raise SystemExit("citation keys absent from the verified bibliography: "
                         + ", ".join(sorted(cites.unknown)))

    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "manuscript.docx")
    doc.save(path)

    # Report the length the way an editor reads it: body prose separately from
    # captions, the reference list and table cells, since a single total hides
    # which part is long.
    _body = _caps = _refs = 0
    _in_refs = False
    for _p in doc.paragraphs:
        _t = _p.text.strip()
        if not _t:
            continue
        if _t.lower() == "references":
            _in_refs = True
            continue
        if _in_refs:
            _refs += len(re.findall(r"[^\s]+", _t))
        elif re.match(r"^(Table|Fig\.)\s", _t):
            _caps += len(re.findall(r"[^\s]+", _t))
        else:
            _body += len(re.findall(r"[^\s]+", _t))
    _tbl = sum(len(re.findall(r"[^\s]+", c.text))
               for tb in doc.tables for r in tb.rows for c in r.cells)
    print(f"[manuscript] body prose {_body} words; captions {_caps}; "
          f"references {_refs}; table cells {_tbl}; "
          f"{len(doc.tables)} tables")

    # report on the parts an editor checks mechanically
    abstract = mt.abstract_text(V)
    n_abs = len(re.findall(r"[^\s]+", abstract))
    body = "\n".join(p.text for p in doc.paragraphs)
    n_words = len(re.findall(r"[^\s]+", body))
    unused = [k for k in bib if k not in cites.order]
    ok, detail = mt.title_claim_holds(V)
    if not ok:
        raise SystemExit(
            "the title asserts that the shift term is the larger mechanism, "
            f"and the results do not support it ({detail}). Revise the title, "
            "abstract and conclusions to match the data before rebuilding.")
    print(f"[manuscript] title claim checked against results -> {detail}")
    ok, detail = mt.null_claim_holds(V)
    if not ok:
        raise SystemExit(
            "the manuscript asserts that no selection rule deploys a better "
            f"pipeline than the cross-validated minimum, and the results "
            f"contradict it: {detail}. Rewrite the title, highlights, abstract "
            "and conclusions around what the data show before rebuilding.")
    print(f"[manuscript] negative claim checked against results -> {detail}")

    # A value looked up from the report dictionary is interpolated straight
    # into prose, so a lookup that returns a container, or a missing key,
    # prints as Python rather than as a number.  One such sentence reached a
    # built document: a relative figure is stored as a dict of mean, median,
    # interval and p-value, and reading it without its "mean" key printed the
    # whole dict mid-sentence.  Nothing downstream would have caught it: every
    # number in it is real and traceable, so the claim audit passes.
    doc_text = "\n".join(p.text for p in doc.paragraphs)
    for tb in doc.tables:
        doc_text += "\n" + " ".join(c.text for r in tb.rows for c in r.cells)
    # Elsevier style does not allow a sentence to begin with a numeral. The
    # abbreviations this paper uses end in a full stop ("Fig. 2 shows"), so the
    # test ignores a match whose preceding token is one of them.
    _ABBR = ("Fig.", "Figs.", "Eq.", "Eqs.", "Table", "Tables", "Section",
             "Sections", "Ref.", "Refs.", "No.", "vs.", "cf.", "approx.")
    digit_starts = []
    for m in re.finditer(r"(?:(?<=[.!?])\s+|^)([0-9][0-9.,]*\s+[a-z])",
                         doc_text, re.M):
        head = doc_text[max(0, m.start() - 24):m.start()].rstrip()
        if any(head.endswith(a) for a in _ABBR):
            continue
        digit_starts.append(doc_text[max(0, m.start() - 40):m.start() + 40])
    if digit_starts:
        raise SystemExit(
            "[manuscript] a sentence begins with a numeral, which the "
            "journal's style does not allow:\n  "
            + "\n  ".join("\u2026" + d + "\u2026" for d in digit_starts[:6]) +
            "\nSpell the number, or recast the sentence.")

    bad = []
    patterns = [re.escape("{'"), re.escape("': '"),
                r"\bn/a\b", r"\bNone\b", r"\bnan\b", r"\binf\b",
                r"\bdict_\w+", r"<[a-z]+ object at 0x",
                # Matplotlib mathtext. Labels written for the figures were
                # reused as table headers and row labels, where nothing
                # interprets them, and the document printed the markup.
                r"\$[^$]*\\[A-Za-z]+[^$]*\$", r"\$[^$\s]{1,30}\$"]
    for pat in patterns:
        m = re.search(pat, doc_text)
        if m:
            i = m.start()
            bad.append(f"{m.group(0)!r} in "
                       f"\u2026{doc_text[max(0, i - 60):i + 60]}\u2026")
    if bad:
        raise SystemExit(
            "[manuscript] the document contains a value that was not resolved "
            "to a number:\n  " + "\n  ".join(bad) +
            "\nFix the lookup in manuscript_text.py rather than publishing it.")

    print(f"[manuscript] wrote {path}")
    print(f"[manuscript] abstract {n_abs} words; whole document {n_words} words")
    print(f"[manuscript] {len(cites.order)} references cited, "
          f"{len(bib)} verified entries available")
    if unused:
        print(f"[manuscript] verified but not cited: {', '.join(unused)}")
    if n_abs > 250:
        raise SystemExit(
            f"[manuscript] abstract is {n_abs} words; the journal's limit is "
            "250. Shorten abstract_text() rather than publishing over the "
            "limit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
