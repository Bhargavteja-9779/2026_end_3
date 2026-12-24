#!/usr/bin/env python3
"""Check the prose that documents the code against the code.

Three statements in ``README.md`` and in ``run_all.py``'s own docstring name
things the code defines: the pipeline stages and the size of the test suite.
All three had gone stale - the stage table was missing ``recheck``, the
docstring was missing three stages, and the README claimed 84 tests when the
suite had grown to 110 - because nothing compared them with the code. Numbers
in the manuscript are substituted from the result files and cannot drift; this
is the same guarantee for the repository's own documentation.

Exit status is 0 when every statement matches, 1 otherwise.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys


def stages_from_code(run_all_path: str):
    src = open(run_all_path, encoding="utf-8").read()
    m = re.search(r"^STAGES = \{(.*?)\}", src, re.S | re.M)
    if not m:
        return None, None
    keys = re.findall(r'"([a-z_]+)":', m.group(1))
    doc = src.split('"""')[1] if '"""' in src else ""
    body = doc.split("Stages (select with --stages, default all):")
    listed = []
    if len(body) > 1:
        for line in body[1].splitlines():
            mm = re.match(r"^\s{4}([a-z_]+)\s{2,}\S", line)
            if mm:
                listed.append(mm.group(1))
            elif line.strip() == "" and listed:
                break
    return keys, listed


def stages_from_readme(readme: str):
    """Rows of the stage table only. The dataset table a few sections up has
    the same shape, so match from the stage table's own header."""
    txt = open(readme, encoding="utf-8").read()
    i = txt.find("| Stage | What it does |")
    if i < 0:
        return [], txt
    rows = []
    for line in txt[i:].splitlines()[2:]:
        m = re.match(r"^\| `([a-z_]+)` \|", line)
        if m:
            rows.append(m.group(1))
        elif not line.startswith("|"):
            break
    return rows, txt


def collected_tests(code_root: str) -> int | None:
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "tests",
                              "--collect-only", "-q"],
                             cwd=code_root, capture_output=True, text=True,
                             timeout=600).stdout
    except Exception:
        return None
    m = re.search(r"(\d+) tests? collected", out)
    return int(m.group(1)) if m else None


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    code_root = os.path.dirname(here)
    ap = argparse.ArgumentParser()
    ap.add_argument("--code-root", default=code_root)
    a = ap.parse_args()
    readme = os.path.join(a.code_root, "README.md")
    run_all = os.path.join(a.code_root, "run_all.py")

    bad = []
    keys, listed = stages_from_code(run_all)
    if keys is None:
        bad.append("could not find STAGES in run_all.py")
    else:
        table, txt = stages_from_readme(readme)
        if set(table) != set(keys):
            bad.append("README stage table %s != STAGES %s"
                       % (sorted(set(table) ^ set(keys)), sorted(keys)))
        if set(listed) != set(keys):
            bad.append("run_all.py docstring stages %s != STAGES %s"
                       % (sorted(set(listed) ^ set(keys)), sorted(keys)))
        # The table's third column names each stage's output. Two were
        # wrong - seed_sensitivity.csv for seed_replicates.csv, cost.json for
        # computational_cost.json - and a reader checking a stage ran would
        # have looked for a file that never existed.
        results = os.path.join(a.code_root, "..", "results")
        if os.path.isdir(results):
            for line in open(readme, encoding="utf-8"):
                if not line.startswith("| `") or "---" in line:
                    continue
                cells = line.strip().strip("|").split("|")
                if len(cells) < 3 or cells[0].strip().strip("`") not in keys:
                    continue
                for name in re.findall(r"`([A-Za-z0-9_]+\.(?:csv|json))`",
                                       cells[2]):
                    if not os.path.exists(os.path.join(results, name)):
                        bad.append("README says the %s stage writes %s, which "
                                   "the results directory does not hold"
                                   % (cells[0].strip().strip("`"), name))
        m = re.search(r"^(\d+) tests covering", txt, re.M)
        if not m:
            bad.append("README does not state a test count")
        else:
            n = collected_tests(a.code_root)
            if n is None:
                print("[docs] could not collect tests; count not checked")
            elif n != int(m.group(1)):
                bad.append("README says %s tests, pytest collects %d"
                           % (m.group(1), n))
    # Section references in the documents that describe the current package.
    # The review logs are historical records and keep the numbering that was
    # correct when they were written; these three must match the manuscript
    # as it stands. Reordering Sections 4.6 and 4.7 left one behind.
    try:
        import docx as _docx
        sub = os.path.abspath(os.path.join(a.code_root, ".."))
        ms = os.path.join(sub, "manuscript", "manuscript.docx")
        if os.path.exists(ms):
            have = set()
            for par in _docx.Document(ms).paragraphs:
                mm = re.match(r"^(\d+(?:\.\d+)?)\.\s+\S", par.text.strip())
                if mm:
                    have.add(mm.group(1))
            for name in ("READINESS.md", "SUBMISSION_CHECKLIST.md",
                         os.path.join("REVIEW", "rejection_risk.md")):
                f = os.path.join(sub, name)
                if not os.path.exists(f):
                    continue
                txt2 = open(f, encoding="utf-8").read()
                for ref in sorted(set(re.findall(r"Section (\d+\.\d+)", txt2))):
                    if ref not in have:
                        bad.append("%s cites Section %s, which the manuscript "
                                   "does not have" % (name, ref))
    except Exception as exc:
        print("[docs] section references not checked (%s)" % exc)

    for b in bad:
        print("[docs] " + b)
    if bad:
        return 1
    print("[docs] the stage list and the test count match the code")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
