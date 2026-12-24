#!/usr/bin/env python3
"""Measure received-to-accepted intervals for candidate journals from PubMed.

PubMed stores publisher-supplied article history dates (``received``,
``revised``, ``accepted``).  The interval ``accepted - received`` is the
submission-to-acceptance time for that article, which is the quantity the
journal-selection brief asks for; it is **not** the time to first decision.

Caveats recorded with every output row:
* only articles whose publisher deposited both dates are counted;
* the sample is restricted to one publication year to reflect current practice;
* journals differ in whether "received" is reset on resubmission, so the
  measure can understate the true time from first submission.

Usage:  python scripts/journal_timing.py --out journal_timing.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import statistics as st
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import List, Optional

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"

CANDIDATES = [
    "Anal Chim Acta", "Talanta", "Chem Sci", "Arch Toxicol",
    "J Chem Inf Model", "Comput Struct Biotechnol J", "Int J Med Inform",
    "J Am Med Inform Assoc", "Brief Bioinform", "Bioinformatics",
    "Nucleic Acids Res", "J Chemometrics", "Comput Biol Med",
    "Artif Intell Med", "Anal Bioanal Chem", "Analyst", "Food Chem",
    # The two journals closest on scope. Neither is indexed in PubMed, so
    # neither can be timed by this method; they are listed so that the output
    # file records that they were checked rather than overlooked.
    "Chemometr Intell Lab Syst",
]


def _get(url: str, tries: int = 6) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-agent"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            if data.lstrip().startswith(b"<?xml"):
                return data
        except Exception:
            pass
        time.sleep(1.5 + i)
    raise RuntimeError(f"could not fetch {url}")


def measure(journal: str, year: int = 2026, retmax: int = 900) -> Optional[dict]:
    term = (f'"{journal}"[jour] AND {year}/01/01:{year}/12/31[dp] '
            f'AND journal article[pt] NOT review[pt]')
    q = urllib.parse.quote(term)
    ids = [e.text for e in
           ET.fromstring(_get(BASE + f"esearch.fcgi?db=pubmed&retmax={retmax}&term={q}")).iter("Id")]
    if not ids:
        # Record the attempt. Returning None dropped the journal from the
        # output file entirely, so a journal PubMed does not index - the
        # Journal of Chemometrics, the closest competitor on scope - left no
        # trace of having been checked, and the file held sixteen rows where
        # the dossier said seventeen journals were examined.
        return {"journal": journal, "year": year, "n_articles": 0,
                "n_dated": 0, "status": "not indexed in PubMed for this year"}
    # efetch takes the identifiers in the URL, which NCBI truncates past a few
    # hundred: asking for 800 at once returns an error rather than a short
    # answer, so the identifiers are fetched in batches. Without this the
    # sample size is silently capped at whatever fits in one URL.
    vals: List[int] = []
    batch = 150
    for start in range(0, len(ids), batch):
        chunk = ids[start:start + batch]
        root = ET.fromstring(_get(BASE + "efetch.fcgi?db=pubmed&retmode=xml&id="
                                  + ",".join(chunk)))
        for art in root.iter("PubmedArticle"):
            hist = {}
            for p in art.iter("PubMedPubDate"):
                try:
                    hist[p.get("PubStatus")] = dt.date(int(p.findtext("Year")),
                                                       int(p.findtext("Month")),
                                                       int(p.findtext("Day")))
                except (TypeError, ValueError):
                    continue
            if "received" in hist and "accepted" in hist:
                d = (hist["accepted"] - hist["received"]).days
                if 0 <= d < 2000:
                    vals.append(d)
        time.sleep(0.4)        # NCBI asks for no more than a few requests a second
    if len(vals) < 5:
        return {"journal": journal, "n_articles": len(ids), "n_dated": len(vals),
                "status": "insufficient date metadata"}
    qs = st.quantiles(vals, n=4)
    return {
        "journal": journal, "year": year, "n_articles": len(ids),
        "n_dated": len(vals), "median_days": round(st.median(vals), 1),
        "q1_days": round(qs[0], 1), "q3_days": round(qs[2], 1),
        "mean_days": round(st.mean(vals), 1),
        "pct_le_72d": round(100 * sum(v <= 72 for v in vals) / len(vals), 1),
        "pct_le_60d": round(100 * sum(v <= 60 for v in vals) / len(vals), 1),
        "pct_le_30d": round(100 * sum(v <= 30 for v in vals) / len(vals), 1),
        "status": "ok",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="journal_timing.csv")
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--retmax", type=int, default=900)
    ap.add_argument("--journals", nargs="*", default=CANDIDATES)
    a = ap.parse_args()
    rows = []
    for j in a.journals:
        try:
            r = measure(j, a.year, retmax=a.retmax)
        except Exception as exc:
            r = {"journal": j, "status": f"error: {exc}"}
        if r:
            rows.append(r)
            print(r)
        time.sleep(0.5)
    cols = ["journal", "year", "n_articles", "n_dated", "median_days", "q1_days",
            "q3_days", "mean_days", "pct_le_72d", "pct_le_60d", "pct_le_30d",
            "status"]
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
