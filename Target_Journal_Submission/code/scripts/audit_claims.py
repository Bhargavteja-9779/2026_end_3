#!/usr/bin/env python3
"""Check that every number in the manuscript comes from a result file.

The manuscript is generated, so in principle no result can be hand-typed. This
checks it rather than trusting it: every numeric token in the built document is
matched against the values collected from the machine-generated result files and
against the generated tables. Anything left over is either a declared design
constant (the sample cap, the number of preprocessings, the bootstrap resample
count) or a finding this tool reports for a human to resolve.

Exit status is non-zero when an unexplained number is found, so the check can
gate a release.
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import re
import sys

from docx import Document

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from src.statistics.report_values import collect

# Numbers that describe the study's design rather than its results. Each is a
# choice recorded in the manuscript and in the code, not a measurement, so it
# cannot come from a result file. Keeping the list explicit is the point: a
# number that is not here and not in the results is flagged.
DESIGN_CONSTANTS = {
    # candidate grid
    "8", "2", "20", "5", "10", "4", "3", "16",
    # preprocessing and model hyper-parameters named in Section 3.2
    "2-20", "5/10/20",
    # protocol
    "25", "1600", "2151", "0.5", "1.0", "0.25", "1",
    # statistics
    "20000", "20", "000", "5000", "95", "90", "99", "80", "0.05", "0.10",
    "0.90", "0.95", "0.99", "0.80", "0.01", "0.20",
    # seeds and years
    "20260101", "20260202", "20260303",
    # equation, section, figure and table numbers are handled separately
}

# Section, equation, figure and table references, and ordinary words that
# contain digits.
_STRUCTURAL = re.compile(
    r"(?:Section|Sections|Eq\.|Eqs\.|Fig\.|Figs\.|Figure|Table|Tables)\s+"
    r"S?\d+(?:\.\d+)*", re.I)
_DOI = re.compile(r"\b10\.\d{4,9}/\S+")
# numbered citation marks the bibliography generator inserts, e.g. [3] or [1,2]
_CITE = re.compile(r"\[\s*\d+(?:\s*[,\u2013-]\s*\d+)*\s*\]")
_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:e[-+]?\d+)?", re.I)
# A numbered heading, e.g. "4.11. Computational cost": the number is the
# section's label, not a measurement.
_HEADING = re.compile(r"^\d+(?:\.\d+)*\.\s")


def _tokens(text: str) -> set[str]:
    """Every numeric token in a string, normalised."""
    out = set()
    for m in _NUM.finditer(text):
        t = m.group(0)
        out.add(t)
        out.add(t.lstrip("-"))
        # also the value as the document might round it
        try:
            v = float(t)
        except ValueError:
            continue
        for nd in (0, 1, 2, 3, 4):
            out.add(f"{v:.{nd}f}")
            out.add(f"{v:.{nd}f}".lstrip("-"))
    return out


def _flatten(obj, acc: set[str]) -> None:
    if isinstance(obj, dict):
        for v in obj.values():
            _flatten(v, acc)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _flatten(v, acc)
    elif isinstance(obj, str):
        acc |= _tokens(obj)
    elif isinstance(obj, (int, float)):
        acc |= _tokens(repr(obj))


def allowed_from_results(results_dir: str, tabdir: str) -> set[str]:
    acc: set[str] = set()
    V = collect(results_dir)
    _flatten(V, acc)
    for path in sorted(glob.glob(os.path.join(tabdir, "*.csv"))):
        with open(path, newline="") as fh:
            for row in csv.reader(fh):
                for cell in row:
                    acc |= _tokens(cell)
    for path in sorted(glob.glob(os.path.join(results_dir, "*.json"))):
        with open(path) as fh:
            acc |= _tokens(fh.read())
    return acc


def audit(docx_path: str, results_dir: str, tabdir: str, verbose: bool = False):
    allowed = allowed_from_results(results_dir, tabdir) | DESIGN_CONSTANTS
    doc = Document(docx_path)

    findings = []
    in_refs = False
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        if text.lower() == "references":
            in_refs = True
            continue
        if in_refs:
            continue                      # citation years and page numbers
        if _HEADING.match(text) and p.runs and p.runs[0].bold:
            continue
        stripped = _CITE.sub(" ", _DOI.sub(" ", _STRUCTURAL.sub(" ", text)))
        for m in _NUM.finditer(stripped):
            tok = m.group(0)
            if tok in allowed or tok.lstrip("-") in allowed:
                continue
            # a bare year in prose
            if re.fullmatch(r"(19|20)\d{2}", tok):
                continue
            lo = max(0, m.start() - 60)
            findings.append((tok, stripped[lo:m.end() + 60].strip()))

    if verbose:
        print(f"[audit] {len(allowed)} numeric tokens available from results")
    return findings


def main() -> int:
    ap = argparse.ArgumentParser()
    root = os.path.abspath(os.path.join(_HERE, "..", ".."))
    ap.add_argument("--docx", default=os.path.join(root, "manuscript",
                                                   "manuscript.docx"))
    ap.add_argument("--results", default=os.path.join(root, "results"))
    ap.add_argument("--tables", default=os.path.join(root, "tables"))
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()

    findings = audit(a.docx, a.results, a.tables, a.verbose)
    if not findings:
        print("[audit] every number in the manuscript traces to a result file "
              "or to a declared design constant")
        return 0
    print(f"[audit] {len(findings)} number(s) with no source in the results:")
    for tok, ctx in findings:
        print(f"  {tok:>12}   ...{ctx}...")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
