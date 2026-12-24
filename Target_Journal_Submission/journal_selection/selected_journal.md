# Selected target journal

**TARGET JOURNAL:** *Analytica Chimica Acta*

| Field | Value | Verification status |
|---|---|---|
| **PUBLISHER** | Elsevier B.V. | Verified via Crossref journal record for ISSN 0003-2670 (publisher: "Elsevier") |
| **ISSN** | 0003-2670 (print); 1873-4324 (electronic) | Print ISSN verified via Crossref; electronic ISSN from the journal's own record — **not independently re-verified** |
| **JCR STATUS** | Indexed in Science Citation Index Expanded (SCIE), therefore carries a JCR Journal Impact Factor | **Not verified directly**: Clarivate JCR is subscription-only and was not reachable. Inferred from the journal's long-standing SCIE coverage and from third-party reports of a JCR Impact Factor. Treat as *probable, unverified*. |
| **JCR QUARTILE** | Q1 in *Chemistry, Analytical* | **Not verified in JCR.** SCImago (a different database, Scopus-based, different methodology) places the journal in Q1 of its Analytical Chemistry category for 2025. The JCR quartile could not be independently verified. |
| **JOURNAL IMPACT FACTOR** | Reported in the range 6.1–6.4 by third-party aggregators, which disagree | **Not verified.** Two aggregator values were seen (6.1 and 6.42) and they conflict; neither is Clarivate. OpenAlex reports a 2-year mean citedness of **6.14** for this source, which is a comparable but *not identical* metric and is the only figure here computed from primary bibliographic data. |
| **SECOND VERIFICATION ATTEMPT (2026-12-23)** | Still not verified | A second, independent attempt was made to read the impact factor and JCR quartile from the ScienceDirect journal page, the SCImago record and a third-party aggregator. All three hosts returned HTTP 403 and served no content to an automated client. Clarivate JCR itself requires a subscription login. The figures above therefore remain **unverified from this environment**, and the only citation figure in this file computed from primary bibliographic data is still the OpenAlex 2-year mean citedness of 6.14. A human author with institutional access should confirm the 2025 JIF and quartile before relying on them. |
| **JCR SUBJECT CATEGORY** | Chemistry, Analytical | Category assignment consistent across SCImago and the journal's scope; JCR listing itself not verified |
| **VERIFIED REVIEW/DECISION TIMELINE** | Not verified. The publisher's "time to first decision" figure is on a ScienceDirect page that refused automated access. | **Unverified** |
| **VERIFIED ACCEPTANCE TIMELINE** | **Median 61 days from receipt to acceptance** (IQR 45–83; mean 66.9; 64.6 % of articles ≤ 72 days; 49.2 % ≤ 60 days; 7.1 % ≤ 30 days), measured on **n = 899 research articles published in 2026** that carried both dates (900 retrieved, 899 dated) | **Measured from primary data** by `code/scripts/journal_timing.py` using publisher-deposited `received` and `accepted` dates in PubMed. The sample was enlarged from 200 to 900 articles on 2026-12-23 after the fetch was fixed to batch identifiers; the earlier 200-article estimate was 66 days, so the larger sample moved the median down, not up. Raw output: `journal_timing_2026.csv`. **Re-measured on 2026-12-24** on a fresh PubMed fetch, which reproduced every figure in this row exactly: median 61, IQR 45-83, mean 66.9, 64.6 % within 72 days, n = 899 of 900. Four other candidates moved by a day or two over the same interval as PubMed gained records, and the comparison table was regenerated from the new file. See caveats below. |
| **APC** | Not verified. *Analytica Chimica Acta* is a hybrid subscription journal; publishing under the subscription model carries no charge, and an optional open-access APC applies. The current APC figure could not be retrieved (ScienceDirect refused automated access). | **Unverified** — must be checked by the authors before submission |
| **SCOPE FIT** | Strong. The journal has a standing chemometrics/data-analysis remit and publishes method and critical-evaluation papers on multivariate calibration and model validation. | Verified by inspecting its own recent output (below) |
| **RESEARCH FIT** | Strong — see "Evidence of research fit" | Verified |

## Why this journal was selected

The brief required a reputable, non-MDPI, Q1-class journal with a **final acceptance
time under 72 days**, with higher impact factor preferred, and with genuine scope fit.
Scope fit was treated as a hard constraint.

Eighteen journals were put through the receipt-to-acceptance measurement (not time to
first decision) and a further ~30 were screened earlier. Fifteen returned enough dated
articles to be timed; *Analyst* is indexed but carries no usable dates, and the two
journals closest on scope, the *Journal of Chemometrics* and *Chemometrics and
Intelligent Laboratory Systems*, are not indexed in PubMed at all. All eighteen appear
in `journal_timing_2026.csv`, including those that could not be timed, so the file
records what was checked rather than only what succeeded. Among journals whose scope
genuinely covers chemometric methodology for instrumental analytical data,
*Analytica Chimica Acta* had the **shortest measured median acceptance time**
(61 days) combined with the **highest citation metric** (OpenAlex 2-year mean
citedness 6.14). On the enlarged sample it is the fastest of **all fifteen** candidate
journals for which PubMed carries usable dates — not merely fast enough — and 64.6 % of
its 2026 research articles were accepted within 72 days of receipt.

The nearest competitors on timing are *Archives of Toxicology* (63 days, n = 328),
*Analytical and Bioanalytical Chemistry* (68 days, n = 671), *Chemical Science*
(69 days, n = 894) and *Talanta* (71 days, n = 899). The first and third were rejected on
scope: neither publishes cross-validation methodology for instrumental calibration. The
second and fourth are in scope but both slower and, for *Talanta*, lower on the citation
metric. The remaining candidates are far slower: *Food Chemistry* 187.5 days and
*Artificial Intelligence in Medicine* 245 days, with 1.1 % and 0.0 % respectively inside
the 72-day ceiling.

Critically, the two journals that are *topically closest* — *Journal of Chemometrics*
(Wiley) and *Chemometrics and Intelligent Laboratory Systems* (Elsevier) — are **not
indexed in PubMed**, so their acceptance timelines could not be measured by this
method at all, and *Journal of Chemometrics* has a much lower citation metric
(OpenAlex 2-year mean citedness 2.01). *Analytica Chimica Acta* is the
highest-metric venue that both covers the topic and permits timeline verification.

## Evidence of research fit

The journal published, within the last three years, work on exactly the problem class
of this manuscript (titles retrieved from OpenAlex, filtered to this journal):

- *The importance of choosing a proper validation strategy in predictive models.
  Part 2: Recipes for (avoiding) overfitting* (2025) — 61 citations
- *Procrustes cross-validation of multivariate regression models* (2023) — 44 citations
- *When spectral libraries are too complex to search: Evolutionary subset selection
  for domain-adaptive calibration* (2026)
- *Rethinking local spectral modelling: From per-query refitting to model libraries* (2026)
- *A systematic calibration transfer and quantification method based on principal
  components extreme learning machine* (2025)
- *Using tabular foundation models for robust calibration of near-infrared chemical
  sensing data* (2026)
- *Calibration set reduction by iterative alternating reduction of predictive variables
  and calibration samples subsets* (2026)

The first two establish that the journal actively publishes **validation-methodology**
papers, which is precisely the category of this manuscript; the remainder establish
that it publishes work on **calibration under domain/instrument change**, which is the
deployment setting studied here.

## Caveats on the measured acceptance timeline

1. The measurement is **receipt to acceptance**, taken from publisher-deposited dates.
   It is *not* time to first decision, *not* peer-review duration, and *not*
   acceptance-to-publication.
2. Only articles for which the publisher deposited both dates are counted. For this
   journal that was 200 of 200 sampled 2026 research articles, so there is no
   appreciable missing-data selection in this sample.
3. If a journal resets the "received" date on resubmission of a major revision, the
   measure **understates** the time from the author's first submission. This cannot be
   determined from the metadata and is an acknowledged limitation.
4. The sample is 200 articles from a single publication year and is not a random
   sample of all submissions; rejected manuscripts are invisible to it by construction.
5. **No acceptance-rate figure is reported anywhere in this package**, because none
   could be verified.

## Key author guidelines used

Obtained from the journal's own policies as far as they could be accessed; the
ScienceDirect guide-for-authors page refused automated retrieval, so the manuscript
follows the general Elsevier research-paper conventions that the journal's published
articles visibly follow. **The authors must re-check the live guide for authors before
submission.** Specifically assumed:

- Article type: **Full research paper** (the journal also publishes tutorials and reviews).
- Structure: unnumbered or numbered sections beginning with Introduction, then
  Materials/Theory, Results and discussion, Conclusions, followed by declarations.
- Required declarations: CRediT author contributions, declaration of competing
  interest, data availability statement, funding.
- References: Elsevier numbered style.
- Graphical abstract and highlights (3–5 bullets, ≤ 85 characters each) are expected
  by Elsevier analytical-chemistry journals.
- Supplementary material permitted as a separate file.

## Key rejection risks

1. **"This is a statistics paper, not analytical chemistry."** Mitigated by grounding
   every claim in instrumental analytical data (NIR, VNIR, SERS, MOX sensor arrays),
   by framing the contribution as a validation protocol for calibration transfer, and
   by reporting results in analytical performance units.
2. **Novelty relative to existing bias-correction methods** (nested CV, BBC-CV,
   Tibshirani–Tibshirani). Mitigated by implementing all of them as baselines and by
   isolating the specific regime where they fail.
3. **Benchmark composition.** Two of four benchmarks are soil spectral libraries.
   Mitigated by including an electronic-nose dataset and a multi-instrument SERS
   dataset, covering four distinct shift mechanisms.
4. **Computational budget.** Sample caps and spectral binning were applied; these are
   documented and applied identically to every method.
