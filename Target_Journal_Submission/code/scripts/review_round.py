#!/usr/bin/env python3
"""Bookkeeping for one round of the internal review programme in reviews/.

`prepare` backs up the manuscript as it stands and exports it to text for the
round's reviewer. `finish` marks the round done in PROGRESS.md. Keeping this
in a script rather than doing it by hand each round is what stops a round from
silently reviewing a stale export, which is the mistake the provenance work in
REVIEW/review_13.md was about.
"""
from __future__ import annotations
import argparse, datetime as dt, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REVIEWS = os.path.join(ROOT, "reviews")
VERSIONS = os.path.join(REVIEWS, "manuscript_versions")
PROGRESS = os.path.join(ROOT, "PROGRESS.md")


def prepare(n: int, out: str) -> int:
    os.makedirs(VERSIONS, exist_ok=True)
    src = os.path.join(ROOT, "manuscript", "manuscript.docx")
    if not os.path.exists(src):
        print("[round] no manuscript to review", file=sys.stderr)
        return 1
    dst = os.path.join(VERSIONS, "manuscript_v%02d_before_round%02d.docx" % (n - 1, n))
    shutil.copy2(src, dst)
    r = subprocess.run([sys.executable, "-I", "-W", "ignore",
                        os.path.join(ROOT, "code", "scripts",
                                     "export_manuscript_text.py"),
                        "--with-supp", "--out", out])
    if r.returncode:
        return r.returncode
    print("[round] round %d ready; previous manuscript saved as %s"
          % (n, os.path.basename(dst)))
    return 0


def finish(n: int, recommendation: str, note: str) -> int:
    if not os.path.exists(PROGRESS):
        print("[round] no PROGRESS.md", file=sys.stderr)
        return 1
    lines = open(PROGRESS, encoding="utf-8").read().splitlines()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    hit = False
    for i, ln in enumerate(lines):
        if ln.startswith("| %d |" % n):
            cells = ln.split("|")
            cells[-2] = " done %s — %s " % (stamp, recommendation)
            lines[i] = "|".join(cells)
            hit = True
            break
    if not hit:
        print("[round] no row for round %d in PROGRESS.md" % n, file=sys.stderr)
        return 1
    if note:
        lines.append("")
        lines.append("- **Round %d (%s):** %s" % (n, recommendation, note))
    open(PROGRESS, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("[round] PROGRESS.md updated for round %d" % n)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["prepare", "finish"])
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--out", default="/tmp/claude-0/s/769820314624/scratchpad/manuscript_current.txt")
    ap.add_argument("--recommendation", default="")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    if a.action == "prepare":
        return prepare(a.round, a.out)
    return finish(a.round, a.recommendation, a.note)


if __name__ == "__main__":
    raise SystemExit(main())
