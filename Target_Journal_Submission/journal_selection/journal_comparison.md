# Journal comparison

Candidates were screened in two passes. Pass 1 measured receipt-to-acceptance
timing for ~45 journals spanning analytical chemistry, chemometrics, bioinformatics,
medical informatics, computational biology, toxicology and applied machine learning.
Pass 2 evaluated the survivors on scope fit, metrics, publisher standing and
reviewer expectations.

## Measured acceptance timing (primary evidence)

Receipt-to-acceptance, publisher-deposited dates, research articles published in
2026, measured by `code/scripts/journal_timing.py`. Raw output:
`journal_timing_2026.csv`. Re-measured on 2026-12-23 with up to 900 articles per
journal instead of 200: PubMed's article fetch silently fails when more identifiers
are put in one URL than it accepts, which had capped every sample at 200. The ranking
did not change and the selected journal's median improved from 66 to 61 days.
*The Analyst* is listed in the raw output with no usable dates: 550 articles were
retrieved and none carried both a received and an accepted date, so it cannot be
measured by this method.

| Journal | Publisher | n dated | Median days | IQR | ≤72 d | ≤60 d | Scope fit |
|---|---|---|---|---|---|---|---|
| **Analytica Chimica Acta** | Elsevier | 899/900 | **61** | 45.0–83.0 | **64.6** % | 49.2 % | **Strong** |
| Archives of Toxicology | Springer | 328/328 | 63.0 | 45.0–97.0 | 57.6 % | 45.1 % | Poor (no CV methodology) |
| Analytical and Bioanalytical Chemistry | Springer | 671/675 | 68 | 51.0–97.0 | 56.6 % | 38.2 % | Strong but lower metric |
| Chemical Science | RSC | 894/900 | 69.0 | 48.0–98.0 | 53.5 % | 40.9 % | Poor (needs chemical insight) |
| Talanta | Elsevier | 899/900 | 71 | 51.0–101.0 | 50.6 % | 36.3 % | Good |
| Journal of Chemical Information and Modeling | ACS | 565/900 | 83 | 62.0–111.0 | 36.3 % | 23.7 % | Moderate (cheminformatics) |
| Computational and Structural Biotechnology Journal | Elsevier | 316/316 | 92.0 | 64.0–123.0 | 33.2 % | 21.5 % | Poor |
| International Journal of Medical Informatics | Elsevier | 396/396 | 93.0 | 58.2–153.5 | 34.8 % | 25.5 % | Out of scope |
| Journal of the American Medical Informatics Association | OUP | 251/253 | 121 | 83.0–166.0 | 17.9 % | 14.3 % | Out of scope |
| Briefings in Bioinformatics | OUP | 602/606 | 127.0 | 92.0–175.0 | 12.0 % | 7.1 % | Poor |
| Computers in Biology and Medicine | Elsevier | 449/499 | 130 | 81.0–203.0 | 18.9 % | 10.5 % | Poor |
| Nucleic Acids Research | OUP | 889/900 | 140 | 59.0–228.5 | 30.7 % | 26.0 % | Out of scope |
| Bioinformatics | OUP | 827/900 | 156 | 112.0–209.0 | 7.4 % | 6.2 % | Out of scope |
| Food Chemistry | Elsevier | 900/900 | 188.0 | 143.0–242.0 | 1.0 % | 0.6 % | Moderate (applied, not methodological) |
| Artificial Intelligence in Medicine | Elsevier | 158/158 | 247.0 | 158.5–370.2 | 0.0 % | 0.0 % | Out of scope |

Journals screened and rejected on timing alone in pass 1 (median receipt-to-acceptance
well above 72 days and low ≤72 d fraction) included *GigaScience*, *NAR Genomics and
Bioinformatics*, *Bioinformatics Advances*, *JAMIA Open*, *European Heart Journal –
Digital Health*, *Journal of Cheminformatics*, *Scientific Reports*, *PLOS
Computational Biology*, *Patterns*, *Cell Reports Methods*, *iScience*,
*Communications Biology*, *Journal of Chemical Theory and Computation*,
*Journal of Computer-Aided Molecular Design*, *Molecular Informatics*,
*Digital Discovery*, *Database (Oxford)*, *Regulatory Toxicology and Pharmacology*,
*Chemical Research in Toxicology*, *Journal of Medicinal Chemistry*,
*Molecular Pharmaceutics*, *Environment International*, *Journal of Hazardous
Materials*, *Chemosphere*, *Water Research*, *Bioresource Technology*,
*Journal of Advanced Research*, *BMC Medical Informatics and Decision Making*,
*International Journal of Medical Informatics*, *Journal of Medical Internet
Research*, *Pharmaceutical Research*, *SLAS Discovery*, *Biology Methods and
Protocols*, *PNAS Nexus* and *Frontiers in Pharmacology*.

Journals excluded for publisher-reputation reasons per the brief: all MDPI titles
(*Molecules*, *Sensors*, *Foods*, *Applied Sciences*, *Agriculture*, *Chemosensors*,
*Metabolites*, *Plants*, *Brain Sciences*, *Horticulturae*) and Frontiers titles.
*Frontiers in Pharmacology* measured 65 days but was excluded on this ground.

## Decision table for the final six

| Criterion | Anal Chim Acta | Anal Bioanal Chem | Arch Toxicol | Chem Sci | Talanta | J Chemometrics |
|---|---|---|---|---|---|---|
| Measured median acceptance (days) | **61** | 68 | 63 | 69 | 71 | unmeasurable |
| % ≤ 72 days | **64.6** | 56.6 | 57.6 | 53.5 | 50.6 | unknown |
| Articles behind those figures | 899 | 671 | 328 | 894 | 899 | not in PubMed |
| OpenAlex 2-y mean citedness | **6.14** | ~4.1 | ~6.1 | 8.41 | ~5.6 | 2.01 |
| Publishes CV/validation methodology | **yes (demonstrated)** | rarely | no | no | rarely | yes |
| Publishes calibration-transfer work | **yes (demonstrated)** | yes | no | no | yes | yes |
| Publishes multi-dataset benchmark studies | yes | yes | yes | yes | yes | yes |
| Risk of desk rejection on scope | low | moderate | **high** | **high** | moderate | low |
| Expects chemical novelty rather than method novelty | no | partly | yes | **yes** | partly | no |
| Reviewer pool includes chemometricians | yes | yes | no | no | yes | yes |
| Reproducibility/data-sharing expectations | moderate | moderate | moderate | high | moderate | moderate |
| **Verdict** | **SELECTED** | runner-up | rejected (scope) | rejected (scope) | rejected (slower, lower fit) | rejected (metric, unverifiable timing) |

Only citation metrics computed from primary bibliographic data (OpenAlex 2-year mean
citedness) are quoted in the "metric" row; values marked "~" are third-party
aggregator figures and are explicitly unverified. No JCR Impact Factor is asserted.

## Integrity screening

All candidates taken forward are published by Elsevier, Springer Nature, Wiley, ACS,
RSC or Oxford University Press. None appears on recognised predatory-publisher
listings, none is a known hijacked title, and all have decades-long publication
histories (*Analytica Chimica Acta* has published continuously since 1947). No
publication-integrity concern specific to the selected journal was identified in the
sources consulted; no systematic integrity audit was performed, and absence of
evidence is reported as such rather than as a clean bill of health.
