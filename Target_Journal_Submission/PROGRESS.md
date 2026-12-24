# Internal review programme — progress

Eleven AI-assisted internal reviewer roles run one at a time against the built manuscript,
each without sight of earlier reviews, with a reviser acting between rounds. **This is not
peer review and these are not the journal's reviewers.**

Set up 2026-12-24. Journal profile: `reviews/journal_profile.md` (19 real papers from
*Analytica Chimica Acta*, 2 read in full, the rest by abstract; the Guide for Authors and
all ScienceDirect full text were unreachable, and the journal publishes no review reports).

Agent definitions are in `.claude/agents/`; they are now loaded and are being run as named
agent types, one reviewer per round, each without sight of earlier reviews.

**Interruption on 2026-12-24.** The first attempt at round 1 stopped partway when the
session hit its five-hour usage limit; it had written no report. It was relaunched after
the limit reset. No partial review was kept.

| Round | Reviewer | Report | Response | Status |
|---|---|---|---|---|
| 1 | Methodology and significance | `reviews/review_01.md` | `reviews/response_01.md` | pending |
| 2 | Novelty and prior work | `reviews/review_02.md` | `reviews/response_02.md` | pending |
| 3 | Statistics, splits, leakage, baselines | `reviews/review_03.md` | `reviews/response_03.md` | pending |
| 4 | Code correctness vs manuscript | `reviews/review_04.md` | `reviews/response_04.md` | pending |
| 5 | Datasets, generalization, robustness | `reviews/review_05.md` | `reviews/response_05.md` | pending |
| 6 | Computational cost and scalability | `reviews/review_06.md` | `reviews/response_06.md` | pending |
| 7 | Writing, structure, figures, tables | `reviews/review_07.md` | `reviews/response_07.md` | pending |
| 8 | Alternative explanations | `reviews/review_08.md` | `reviews/response_08.md` | pending |
| 9 | Citations, guidelines, AI-use policy | `reviews/review_09.md` | `reviews/response_09.md` | pending |
| 10 | Associate editor decision | `reviews/review_10.md` | `reviews/response_10.md` | pending |
| F | Final re-review by 3, 4 and 10 | `reviews/final_recheck.md` | — | pending |

Manuscript versions are backed up to `reviews/manuscript_versions/` before each round.

## State at setup

- Manuscript: 15,657 words, abstract 247/250, 8 figures, 5 main tables, 10 supplementary
  tables, 35 references, all resolving.
- All audits pass: claims, consistency, docs, journal dossier, references, 112 tests.
- `reviews/manuscript_versions/manuscript_v00_before_round01.docx` is the starting text.

## Note on the pre-existing `REVIEW/` directory

`REVIEW/` holds fourteen earlier adversarial rounds run during the paper's construction.
It is separate from this programme and is not overwritten.
