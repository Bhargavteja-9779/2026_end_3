# Review round 14 — journal compliance and the order of the argument

Round 13 read the figures and the tables. This round read the manuscript's **structure**:
the order the argument is made in, and what the journal formally requires a submission to
contain.

---

## F44 — Two results sections were in the wrong order (serious)

Section 4.6 was *"Does the condition predict the curse, or only explain it?"* and Section
4.7 was *"Why not? The condition under which shrinkage would help"*.

Read in order, 4.6 opens:

> A condition that can only be checked after the fact explains a result but does not help
> an analyst.

That sentence presupposes that the condition has just been used to explain the result —
which happens in 4.7, the section after it. And 4.7 opens:

> A null result invites the question of whether the mechanism is absent or merely too
> small to see…

which answers Sections 4.4 and 4.5, two sections earlier, across an intervening section
that assumes 4.7's work is already done. The argument ran: null → how big an effect could
we have seen → *does our explanation also predict?* → *here is the explanation*.

This is the kind of defect that a referee experiences as confusion rather than as an
error, and reports as "the results section is hard to follow" — which is harder to answer
than a wrong number.

**Fixed.** The sections are swapped: 4.6 now measures the separation ratio on the real
grids and explains the null, and 4.7 then asks whether the ratio also predicts. The four
cross-references that pointed at either section were repointed by content rather than by
number, including one in the supplement that was split across two string literals and did
not match a search for the whole phrase. The consistency audit reports 54 resolving
cross-references after the change, as before it.

## F45 — The live documents still cited the old numbering

`REVIEW/rejection_risk.md` argues that the paper is not merely negative because "Section
4.6 tests it as a predictor". After the swap that is Section 4.7. The risk report is one
of the three documents that describe the package as it stands, so a stale reference there
is a live error, not a historical record.

**Fixed**, and `audit_docs.py` now resolves every `Section N.M` reference in `READINESS.md`,
`SUBMISSION_CHECKLIST.md` and `REVIEW/rejection_risk.md` against the headings of the built
manuscript. The `review_01.md`–`review_14.md` logs are deliberately **not** checked: they
record what was true when each round ran, and rewriting them would falsify the history
they exist to preserve. Verified against a deliberately wrong reference, which it rejects.

## F46 — The self-assessment had not kept up with its own work

`READINESS.md` stated that eleven adversarial rounds had been run; thirteen had.
`final_audit.md` said "Eleven rounds, `review_01.md` to `review_11.md`" and quoted 51
resolving cross-references where the audit now reports 54. Both are documents whose whole
purpose is to state accurately what was done.

**Fixed**, and the round-13 findings are now summarised in the final audit, including the
part that reflects worst on the programme: that twenty-six defects survived every
automated check because each was a presentation of numbers that were correct.

## Journal compliance: checked, and compliant

Checked against *Analytica Chimica Acta*'s requirements, each read off the built document
rather than assumed:

| Requirement | Status |
|---|---|
| Abstract ≤ 250 words | 247 |
| 3–5 highlights, ≤ 85 characters each | 5, longest 75 |
| Keywords | 6, from the journal's own subject vocabulary |
| Structured sections (Introduction, Theory, Experimental, Results and discussion) | present, in the journal's order |
| CRediT authorship contribution statement | present (placeholder roles) |
| Declaration of competing interest | present |
| Declaration of generative AI in the writing process | present, flagged for the authors to complete |
| Ethical statement | present |
| Funding | present (placeholder) |
| Data and code availability | present, with DOI and licence for all five libraries |
| References | 35, all cited, all resolving against Crossref |

Nothing was found wanting here. Recording it because an earlier pass of this round
reported CRediT as missing: the heading scan used to find it excluded headings containing
capitalised acronyms, so it missed both "CRediT authorship contribution statement" and
"Declaration of generative AI in the writing process". Both are present and always were.
The lesson is the round-13 lesson again — a search that returns nothing is evidence about
the search until the artefact itself has been read.
