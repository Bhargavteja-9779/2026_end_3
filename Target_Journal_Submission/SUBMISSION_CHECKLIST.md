# Submission checklist

**Target journal:** *Analytica Chimica Acta* (Elsevier), ISSN 0003-2670.
See `journal_selection/selected_journal.md` for the assessment, including every field
that could not be verified.

## What to upload

| File | Purpose |
|---|---|
| `manuscript/manuscript.docx` | The manuscript: title page, highlights, abstract, keywords, body, declarations, numbered references, figures and tables placed in the text, line and page numbers on |
| `manuscript/cover_letter.docx` | Cover letter to the editor, with suggested referees |
| `supplementary/supplementary_material.docx` | Tables S1-S10 and Figure S1 |
| `figures/fig1_*.{png,pdf}` … `fig8_*.{png,pdf}` | Figures at submission resolution, named for their display number |
| `tables/table1_*.csv` … `table5_*.csv` | Table source data |
| `code/` with `README.md` | The complete analysis, for a data-availability statement or a repository deposit |
| `supplementary/references.bib`, `references_audit.json` | The bibliography and its verification record |
| `supplementary/data_checksums.json` | sha256 of every input file |

## Before you submit — items this package cannot complete

1. **Authors.** Replace the placeholder names, affiliations, corresponding e-mail and
   CRediT roles in `code/scripts/manuscript_text.py` (the title block and the author
   contributions section), then rebuild.
2. **Guide for authors.** The journal's page refuses automated access, so re-check:
   abstract word limit (250 assumed, enforced by the builder), highlights (3-5 bullets of
   at most 85 characters, enforced), reference style, whether a graphical abstract is
   wanted, and the current declaration on the use of generative AI.
3. **Suggested referees.** Five are named in the cover letter, deliberately without
   contact details. Verify that each is active, has no conflict with the authors, and
   supply their institutional e-mail.
4. **Funding and competing interests.** The declarations are written as "none"; correct
   them if that is wrong.
5. **Data availability.** The statement says the libraries are public and names their
   archives; confirm the wording matches what the journal requires, and decide whether to
   deposit `code/` in a repository with a DOI and cite it.
6. **APC.** The journal is hybrid; the subscription route carries no charge. The current
   open-access fee could not be retrieved and must be checked if that route is wanted.

## Rebuilding after an edit

```
cd code
python scripts/build_manuscript.py
python scripts/build_supplementary.py
python scripts/build_cover_letter.py
python scripts/audit_claims.py
python scripts/audit_consistency.py
python scripts/write_manifest.py
```

The manuscript builder refuses to produce a document whose abstract exceeds the word
limit, whose citations are not all in the verified bibliography, or whose results no
longer support either of the paper's two central claims.

## Reading the review record

`REVIEW/review_01.md` to `review_11.md` are the adversarial rounds; `review_09.md` is
the associate-editor round, `review_10.md` the final read of the original submission and
`review_11.md` the post-revision round that attacked the fifth library, the power analysis
and the diagnostic. `REVIEW/final_audit.md`
checks the package against the rules the work was done under, and
`REVIEW/rejection_risk.md` sets out why the paper might be rejected.
