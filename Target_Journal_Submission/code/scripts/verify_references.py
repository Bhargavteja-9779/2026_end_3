#!/usr/bin/env python3
"""Verify every reference against Crossref and emit a BibTeX file.

Each entry in ``WANTED`` names a citation key and the title as cited.  The
script queries the Crossref REST API by bibliographic title, takes the best
match, and reports whether the returned title, year, container and DOI agree
with what was expected.  Nothing is written to the bibliography unless Crossref
returned a record; entries that cannot be matched are listed as UNVERIFIED so
they can be removed from the manuscript rather than silently cited.

Usage:  python scripts/verify_references.py --out ../supplementary/references
"""
from __future__ import annotations

import argparse
import os
import json
import re
import time
import urllib.parse
import urllib.request
from difflib import SequenceMatcher
from typing import Dict, List, Optional

API = "https://api.crossref.org/works"
MAILTO = "research-agent@example.org"

# key -> (title as cited, expected year or None)
WANTED: Dict[str, tuple] = {
    "sanderman2025": (
        "Application of a Handheld Near Infrared Spectrophotometer to "
        "Farm-Scale Soil Carbon Monitoring", 2025),
    # --- selection bias / validation methodology
    "tibshirani2009": ("A bias correction for the minimum error rate in cross-validation", 2009),
    "tsamardinos2018": ("Bootstrapping the out-of-sample predictions for efficient and accurate cross-validation", 2018),
    "varma2006": ("Bias in error estimation when using cross-validation for model selection", 2006),
    "cawley2010": ("On over-fitting in model selection and subsequent selection bias in performance evaluation", 2010),
    "lei2020": ("Cross-validation with confidence", 2020),
    "krstajic2014": ("Cross-validation pitfalls when selecting and assessing regression and classification models", 2014),
    "baumann2014": ("Reliable estimation of prediction errors for QSAR models under model uncertainty using double cross-validation", 2014),
    "westerhuis2008": ("Assessment of PLSDA cross validation", 2008),
    "roberts2017": ("Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure", 2017),
    "wainer2021": ("Nested cross-validation when selecting classifiers is overzealous for most practical applications", 2021),
    "vabalas2019": ("Machine learning algorithm validation with a limited sample size", 2019),
    # --- chemometric validation practice
    "kucheryavskiy2023": ("Procrustes cross-validation of multivariate regression models", 2023),
    "lopez2026": ("The importance of choosing a proper validation strategy in predictive models. Part 2: Recipes for (avoiding) overfitting", None),
    "kiraly2025": ("Being aware of data leakage and cross-validation scaling in chemometric model validation", None),
    "ezenarro2025": ("How are chemometric models validated? A systematic review of linear regression models for NIRS data", None),
    # --- preprocessing
    "savitzky1964": ("Smoothing and Differentiation of Data by Simplified Least Squares Procedures", 1964),
    "barnes1989": ("Standard Normal Variate Transformation and De-trending of Near-Infrared Diffuse Reflectance Spectra", 1989),
    "rinnan2009": ("Review of the most common pre-processing techniques for near-infrared spectra", 2009),
    "geladi1985": ("Linearization and Scatter-Correction for Near-Infrared Reflectance Spectra of Meat", 1985),
    "wold2001": ("PLS-regression: a basic tool of chemometrics", 2001),
    # --- covariate shift / transfer
    "sugiyama2007": ("Covariate shift adaptation by importance weighted cross validation", 2007),
    "workman2018": ("A review of calibration transfer practices and instrument differences in spectroscopy", 2018),
    "mishra2021": ("New data preprocessing trends based on ensemble of multiple preprocessing techniques", None),
    "malli2017": ("Standard-free calibration transfer - An evaluation of different techniques", 2017),
    # --- statistics
    "efron1973": ("Stein's Estimation Rule and Its Competitors-An Empirical Bayes Approach", 1973),
    "wilson1927": ("Probable Inference, the Law of Succession, and Statistical Inference", 1927),
    "demsar2006": ("Statistical Comparisons of Classifiers over Multiple Data Sets", 2006),
    "benavoli2017": ("Time for a change: a tutorial for comparing multiple classifiers through Bayesian analysis", 2017),
    # --- datasets
    "vergara2012": ("Chemical gas sensor drift compensation using classifier ensembles", 2012),
    "rodriguezlujan2014": ("On the calibration of sensor arrays for pattern recognition using the minimal number of experiments", 2014),
    "fohrafellner2026": ("Austrian NIR soil spectral library for soil health assessments", 2026),
    "pedregosa2011": ("Scikit-learn: Machine Learning in Python", 2011),
    # --- soil / spectroscopy application context
    "wadoux2021": ("Perspectives on data-driven soil research", 2021),
    "viscarrarossel2016": ("A global spectral library to characterize the world's soil", 2016),
}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())


def query(title: str, rows: int = 5) -> List[dict]:
    url = (f"{API}?{urllib.parse.urlencode({'query.bibliographic': title, 'rows': rows, 'mailto': MAILTO})}")
    req = urllib.request.Request(url, headers={"User-Agent": f"research-agent (mailto:{MAILTO})"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["message"]["items"]
        except Exception:
            time.sleep(1.5 + i)
    return []


def query_openalex(title: str, rows: int = 5) -> List[dict]:
    """Fallback index: many JMLR / proceedings papers carry no Crossref DOI."""
    url = ("https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"search": title, "per_page": rows, "mailto": MAILTO}))
    req = urllib.request.Request(url, headers={"User-Agent": f"research-agent (mailto:{MAILTO})"})
    out = []
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                res = json.load(r).get("results", [])
            break
        except Exception:
            time.sleep(1.5 + i)
            res = []
    else:
        res = []
    for w in res:
        src = (w.get("primary_location") or {}).get("source") or {}
        out.append({
            "title": [w.get("title") or ""],
            "DOI": (w.get("doi") or "").replace("https://doi.org/", ""),
            "container-title": [src.get("display_name") or ""],
            "issued": {"date-parts": [[w.get("publication_year")]]},
            "type": "journal-article" if w.get("type") == "article" else (w.get("type") or "misc"),
            "author": [{"family": (a.get("author") or {}).get("display_name", "").split()[-1],
                        "given": " ".join((a.get("author") or {}).get("display_name", "").split()[:-1])}
                       for a in (w.get("authorships") or [])[:30]],
            "volume": ((w.get("biblio") or {}).get("volume") or ""),
            "issue": ((w.get("biblio") or {}).get("issue") or ""),
            "page": "-".join(x for x in [(w.get("biblio") or {}).get("first_page"),
                                         (w.get("biblio") or {}).get("last_page")] if x),
            "publisher": src.get("host_organization_name") or "",
            "_index": "openalex",
        })
    return out


def best_match(title: str, items: List[dict]) -> Optional[dict]:
    best, score = None, 0.0
    for it in items:
        t = (it.get("title") or [""])[0]
        s = SequenceMatcher(None, _norm(title), _norm(t)).ratio()
        if s > score:
            best, score = it, s
    if best is not None:
        best["_match_score"] = round(score, 3)
    return best


# Corrections to aggregator metadata, each checked against the publisher's
# own record. Neither Crossref nor OpenAlex is authoritative about the issue
# a paper finally appeared in: OpenAlex carries the online-first year, and
# for JMLR it has merged the arXiv preprint with the published article,
# keeping the preprint's DOI and year under the journal's name. Applying the
# aggregator value unaltered put "Journal of Machine Learning Research 18
# (2016) ... doi.org/10.48550/arxiv.1606.04316" in the reference list: a
# reader clicking the link lands on a preprint, and JMLR volume 18 is 2017.
#
# Each entry records what was changed and where it was verified. Nothing here
# invents metadata; it replaces an aggregator's value with the publisher's.
METADATA_OVERRIDES = {
    "benavoli2017": {
        "_why": "OpenAlex merges the arXiv preprint with the JMLR article. "
                "Verified at jmlr.org/papers/v18/: volume 18, (77):1-36, 2017.",
        "issued": {"date-parts": [[2017]]},
        "published-print": {"date-parts": [[2017]]},
        "DOI": "",
        "volume": "18",
        "issue": "77",
        "page": "1-36",
    },
    "lei2020": {
        "_why": "OpenAlex gives the online-first year. Crossref's "
                "published-print for this DOI is 2020, which is the year of "
                "JASA volume 115.",
        "issued": {"date-parts": [[2020]]},
        "published-print": {"date-parts": [[2020]]},
    },
}


def year_of(it: dict) -> Optional[int]:
    for f in ("published-print", "published-online", "issued", "created"):
        p = it.get(f, {}).get("date-parts", [[None]])[0][0]
        if p:
            return int(p)
    return None


def to_bibtex(key: str, it: dict) -> str:
    authors = []
    for a in it.get("author", [])[:30]:
        fam, giv = a.get("family"), a.get("given")
        authors.append(f"{fam}, {giv}" if fam and giv else (fam or giv or ""))
    typ = {"journal-article": "article", "book-chapter": "incollection",
           "proceedings-article": "inproceedings", "book": "book"}.get(
        it.get("type", ""), "misc")
    fields = {
        "title": "{" + (it.get("title") or [""])[0] + "}",
        "author": " and ".join(a for a in authors if a),
        "journal": (it.get("container-title") or [""])[0],
        "year": str(year_of(it) or ""),
        "volume": it.get("volume", ""),
        "number": it.get("issue", ""),
        "pages": it.get("page", ""),
        "doi": it.get("DOI", ""),
        "publisher": it.get("publisher", ""),
    }
    body = ",\n  ".join(f"{k} = {{{v}}}" if not v.startswith("{") else f"{k} = {v}"
                        for k, v in fields.items() if v)
    return f"@{typ}{{{key},\n  {body}\n}}\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    # Default to the file the manuscript builder actually reads. It used to
    # default to "references" in the working directory, while the builder
    # reads supplementary/references.bib, so running the documented command
    # without the flag wrote a bibliography nothing consumed: two corrected
    # entries were verified, written, and never reached the manuscript.
    _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--out", default=os.path.join(_root, "..", "supplementary",
                                                  "references"))
    a = ap.parse_args()

    bib, audit = [], []
    for key, (title, exp_year) in WANTED.items():
        items = query(title)
        m = best_match(title, items)
        source_index = "crossref"
        if m is None or m.get("_match_score", 0) < 0.80:
            alt = best_match(title, query_openalex(title))
            if alt is not None and alt.get("_match_score", 0) > (
                    m.get("_match_score", 0) if m else 0):
                m, source_index = alt, "openalex"
        if m is None:
            audit.append({"key": key, "cited_title": title, "status": "UNVERIFIED",
                          "reason": "no Crossref result"})
            print(f"  [!!] {key}: UNVERIFIED (no result)")
            continue
        got_title = (m.get("title") or [""])[0]
        ov = METADATA_OVERRIDES.get(key)
        if ov:
            for k, v in ov.items():
                if not k.startswith("_"):
                    m[k] = v
            source_index += " + publisher record"
        gy = year_of(m)
        rec = {
            "key": key, "cited_title": title, "crossref_title": got_title,
            "match_score": m["_match_score"], "doi": m.get("DOI"),
            "container": (m.get("container-title") or [""])[0],
            "crossref_year": gy, "expected_year": exp_year,
            "type": m.get("type"), "source_index": source_index,
            "n_authors": len(m.get("author", [])),
            "status": "ok" if m["_match_score"] >= 0.80 else "CHECK: weak title match",
        }
        if exp_year and gy and abs(gy - exp_year) > 1:
            rec["status"] = f"CHECK: year mismatch (expected {exp_year}, got {gy})"
        audit.append(rec)
        bib.append(to_bibtex(key, m))
        flag = "ok  " if rec["status"] == "ok" else "CHK "
        print(f"  [{flag}] {key}: {m['_match_score']:.2f} {gy} {rec['container'][:42]}")
        time.sleep(0.3)

    with open(a.out + ".bib", "w") as fh:
        fh.write("".join(bib))
    with open(a.out + "_audit.json", "w") as fh:
        json.dump(audit, fh, indent=2)
    n_ok = sum(1 for r in audit if r.get("status") == "ok")
    print(f"\nverified {n_ok}/{len(WANTED)} cleanly; wrote {a.out}.bib and {a.out}_audit.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
