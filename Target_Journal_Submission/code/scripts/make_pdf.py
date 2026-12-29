#!/usr/bin/env python3
"""Render the built DOCX files to PDF with LibreOffice.

There is no pdflatex in this environment, so the PDF a reviewer would open is
produced by converting the DOCX that `build_manuscript.py` writes. The point of
rendering it at all is to see the layout the way an editor will: a figure that
is legible in the DOCX can still break across a page, and a wide table can
overrun the margin, neither of which the builders can detect.
"""
from __future__ import annotations
import argparse, glob, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def pages(path: str) -> int:
    """Page count, from pdfinfo when it is available and the trailer otherwise."""
    exe = shutil.which("pdfinfo")
    if exe:
        out = subprocess.run([exe, path], capture_output=True, text=True).stdout
        m = re.search(r"^Pages:\s+(\d+)", out, re.M)
        if m:
            return int(m.group(1))
    data = open(path, "rb").read()
    return len(re.findall(rb"/Type\s*/Page[^s]", data))


def convert(src: str, outdir: str) -> str | None:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        print("[pdf] no LibreOffice on this machine", file=sys.stderr)
        return None
    if not os.path.exists(src):
        print("[pdf] missing %s" % src, file=sys.stderr)
        return None
    os.makedirs(outdir, exist_ok=True)
    r = subprocess.run([exe, "--headless", "--norestore", "--convert-to", "pdf",
                        "--outdir", outdir, src],
                       capture_output=True, text=True, timeout=900)
    got = os.path.join(outdir,
                       os.path.splitext(os.path.basename(src))[0] + ".pdf")
    if r.returncode or not os.path.exists(got):
        print("[pdf] conversion failed for %s: %s"
              % (os.path.basename(src), (r.stderr or r.stdout).strip()[:300]),
              file=sys.stderr)
        return None
    return got


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=os.path.join(ROOT, "manuscript"))
    ap.add_argument("--only", default="", help="convert just this one file")
    a = ap.parse_args()
    srcs = ([a.only] if a.only
            else sorted(glob.glob(os.path.join(ROOT, "manuscript", "*.docx"))))
    if not srcs:
        print("[pdf] nothing to convert", file=sys.stderr)
        return 1
    bad = 0
    for s in srcs:
        got = convert(s, a.outdir)
        if got is None:
            bad += 1
            continue
        print("[pdf] %-34s %3d pages  %6.1f kB"
              % (os.path.basename(got), pages(got),
                 os.path.getsize(got) / 1024.0))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
