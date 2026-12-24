#!/usr/bin/env python3
"""Check the journal dossier's comparison table against its evidence file.

``journal_selection/journal_comparison.md`` tabulates the measured timing of
every candidate journal. The numbers come from ``journal_timing_2026.csv``,
which ``journal_timing.py`` writes from PubMed, but nothing compared the two,
so a re-measurement that moved a value left the table saying the old one.

Checks every row of the table against the matching CSV row: the dated and
retrieved counts, the median, the interquartile range, and the two percentage
columns. Exit status 0 when all agree, 1 otherwise.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys

# Display name in the table -> journal key in the CSV.
NAMES = {
    "Analytica Chimica Acta": "Anal Chim Acta",
    "Archives of Toxicology": "Arch Toxicol",
    "Analytical and Bioanalytical Chemistry": "Anal Bioanal Chem",
    "Chemical Science": "Chem Sci",
    "Talanta": "Talanta",
    "Journal of Chemical Information and Modeling": "J Chem Inf Model",
    "Computational and Structural Biotechnology Journal":
        "Comput Struct Biotechnol J",
    "International Journal of Medical Informatics": "Int J Med Inform",
    "Journal of the American Medical Informatics Association":
        "J Am Med Inform Assoc",
    "Briefings in Bioinformatics": "Brief Bioinform",
    "Computers in Biology and Medicine": "Comput Biol Med",
    "Nucleic Acids Research": "Nucleic Acids Res",
    "Bioinformatics": "Bioinformatics",
    "Food Chemistry": "Food Chem",
    "Artificial Intelligence in Medicine": "Artif Intell Med",
}


def _f(x):
    try:
        return float(str(x).replace("%", "").replace("*", "").strip())
    except ValueError:
        return None


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", "..", "journal_selection"))
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=root)
    a = ap.parse_args()
    csv_path = os.path.join(a.dir, "journal_timing_2026.csv")
    md_path = os.path.join(a.dir, "journal_comparison.md")
    rows = {r["journal"]: r for r in csv.DictReader(open(csv_path,
                                                        encoding="utf-8"))}
    bad, seen = [], 0
    for line in open(md_path, encoding="utf-8"):
        if not line.startswith("|") or "---" in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7:
            continue
        name = cells[0].replace("*", "").strip()
        key = NAMES.get(name)
        if key is None:
            continue
        seen += 1
        r = rows.get(key)
        if r is None:
            bad.append(f"{name}: no row in the CSV")
            continue
        m = re.match(r"(\d+)\s*/\s*(\d+)", cells[2])
        if m:
            if m.group(1) != r["n_dated"] or m.group(2) != r["n_articles"]:
                bad.append("%s: table says %s/%s dated/retrieved, CSV says %s/%s"
                           % (name, m.group(1), m.group(2), r["n_dated"],
                              r["n_articles"]))
        checks = [("median", _f(cells[3]), _f(r["median_days"])),
                  ("<=72d", _f(cells[5]), _f(r["pct_le_72d"])),
                  ("<=60d", _f(cells[6]), _f(r["pct_le_60d"]))]
        iqr = re.match(r"([\d.]+)\s*[-\u2013]\s*([\d.]+)", cells[4])
        if iqr:
            checks += [("IQR lo", _f(iqr.group(1)), _f(r["q1_days"])),
                       ("IQR hi", _f(iqr.group(2)), _f(r["q3_days"]))]
        for what, got, want in checks:
            if got is None or want is None:
                bad.append(f"{name}: {what} unreadable")
            elif abs(got - want) > 0.05:
                bad.append(f"{name}: table {what} {got}, CSV {want}")
    if seen < len(NAMES):
        missing = sorted(set(NAMES) - set())
        bad.append("only %d of %d known journals found in the table"
                   % (seen, len(NAMES)))
    for b in bad:
        print("[dossier] " + b)
    if bad:
        return 1
    print("[dossier] all %d rows of the comparison table match the measured "
          "timing file" % seen)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
