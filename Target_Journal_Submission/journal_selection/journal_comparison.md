# Journal comparison

Candidates were screened in two passes. Pass 1 measured receipt-to-acceptance
timing for ~45 journals spanning analytical chemistry, chemometrics, bioinformatics,
medical informatics, computational biology, toxicology and applied machine learning.
Pass 2 evaluated the survivors on scope fit, metrics, publisher standing and
reviewer expectations.

## Measured acceptance timing (primary evidence)

Receipt-to-acceptance, publisher-deposited dates, research articles published in
2026, measured by `code/scripts/journal_timing.py`. Raw output:
`journal_timing_2026.csv`.

| Journal | Publisher | n dated | Median days | IQR | ≤72 d | ≤60 d | Scope fit |
|---|---|---|---|---|---|---|---|
| **Analytica Chimica Acta** | Elsevier | 200/200 | **66** | 47–89 | **57.5 %** | 41.0 % | **Strong** |
| Archives of Toxicology | Springer | 200/200 | 64 | 44–105 | 56.0 % | 44.5 % | Poor (no CV methodology) |
| Analytical and Bioanalytical Chemistry | Springer | 199/200 | 68 | 51–96 | 58.8 % | 35.7 % | Strong but lower metric |
| Chemical Science | RSC | 195/200 | 70 | 52–98 | 51.3 % | 37.4 % | Poor (needs chemical insight) |
| Talanta | Elsevier | 200/200 | 82 | 53–107 | 41.0 % | 35.5 % | Good |
| Journal of Chemical Information and Modeling | ACS | 199/200 | 84 | 64–113 | 35.2 % | 22.1 % | Moderate (cheminformatics) |
| Computational and Structural Biotechnology Journal | Elsevier | 200/200 | 88.5 | 61–123 | 37.0 % | 23.5 % | Poor |
| Computers in Biology and Medicine | Elsevier | 171/200 | 111 | 79–181 | 19.9 % | 9.9 % | Poor |
| Briefings in Bioinformatics | OUP | 200/200 | 127 | 87–176 | 13.0 % | 8.5 % | Poor |
| Nucleic Acids Research | OUP | 197/200 | 99 | 42–208 | 40.0 % | 34.0 % | Out of scope |
| Journal of the American Medical Informatics Association | OUP | 200/200 | 105 | 76–150 | 22.0 % | 18.0 % | Out of scope |
| Bioinformatics | OUP | 200/200 | 167 | 136–216 | 1.0 % | 0.0 % | Out of scope |
| Journal of Biomedical Informatics | Elsevier | 141/141 | 152 | 112–188 | 3.0 % | 2.0 % | Out of scope |
| Artificial Intelligence in Medicine | Elsevier | 158/158 | 247 | 158–370 | 0.0 % | 0.0 % | Out of scope |
| Computer Methods and Programs in Biomedicine | Elsevier | 200/200 | 204 | 154–265 | 0.0 % | 0.0 % | Out of scope |
| Neural Networks | Elsevier | 200/200 | 236 | 180–328 | 1.0 % | 0.0 % | Moderate but far too slow |
| Medical Image Analysis | Elsevier | 200/200 | 234 | 166–307 | 0.0 % | 0.0 % | Out of scope |
| npj Digital Medicine | Springer Nature | 200/200 | 196 | 140–268 | 2.0 % | 0.0 % | Out of scope |
| Analyst | RSC | 0/200 | — | — | — | — | Timing unmeasurable (no deposited dates) |
| Journal of Chemometrics | Wiley | not in PubMed | — | — | — | — | Ideal scope, cannot verify timing, low metric (2.01) |
| Chemometrics and Intelligent Laboratory Systems | Elsevier | not in PubMed | — | — | — | — | Ideal scope, cannot verify timing, metric 4.76 |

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
| Measured median acceptance (days) | **66** | 68 | 64 | 70 | 82 | unmeasurable |
| % ≤ 72 days | 57.5 | 58.8 | 56.0 | 51.3 | 41.0 | unknown |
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
