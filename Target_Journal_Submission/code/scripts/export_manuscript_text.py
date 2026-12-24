#!/usr/bin/env python3
"""Export the built manuscript (and optionally the supplement) to plain text.

The reviewers in reviews/ read text, not DOCX. Writing this as a script rather
than a one-off keeps every round reading the document exactly as built.
"""
from __future__ import annotations
import argparse, os, sys


def dump(path: str, out, label: str) -> None:
    import docx
    d = docx.Document(path)
    out.write(f"\n=================== {label} ===================\n")
    body = d.element.body
    tbl_i = 0
    for child in body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            import docx.text.paragraph as _p
            t = _p.Paragraph(child, d).text.rstrip()
            if t:
                out.write(t + "\n")
        elif tag == "tbl":
            t = d.tables[tbl_i]; tbl_i += 1
            out.write("\n[TABLE]\n")
            for r in t.rows:
                out.write("  " + " | ".join(c.text.strip() for c in r.cells) + "\n")
            out.write("[/TABLE]\n\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--manuscript", default=os.path.join(root, "manuscript", "manuscript.docx"))
    ap.add_argument("--supp", default=os.path.join(root, "supplementary", "supplementary_material.docx"))
    ap.add_argument("--cover", default=os.path.join(root, "manuscript", "cover_letter.docx"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--with-supp", action="store_true")
    a = ap.parse_args()
    with open(a.out, "w", encoding="utf-8") as fh:
        dump(a.manuscript, fh, "MANUSCRIPT")
        if a.with_supp:
            if os.path.exists(a.supp):
                dump(a.supp, fh, "SUPPLEMENTARY MATERIAL")
            if os.path.exists(a.cover):
                dump(a.cover, fh, "COVER LETTER")
    n = sum(1 for _ in open(a.out, encoding="utf-8"))
    w = len(open(a.out, encoding="utf-8").read().split())
    print(f"[export] {a.out}: {n} lines, {w} words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
