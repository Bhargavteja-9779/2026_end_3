# Adversarial review round 6 — Reviewer #6: hostile referee, internal-consistency audit

**Perspective.** Recommends rejection by default and looks for the sentence that does not
match the number beside it. Reads the tables before the prose, checks every directional
claim against the definition of the quantity, and treats a sign error as evidence that
nothing else in the paper can be trusted either.

**Recommendation on the draft after round 5: major revision — one finding below is
disqualifying if left in.**

---

## Major points

**6.1 — The paper states the direction of its central comparison incorrectly.**
Section 4.4 says "A positive difference means the rule deployed a *better* pipeline than
the cross-validated minimum", and then lists values computed as
`loss(rule) − loss(reference)`. Since lower loss is better, a positive value means the
rule is **worse**. Every rule in the second family was therefore described with its sign
inverted, and the abstract reported the most favourable rule as "differing from the
minimum by" a value whose sign contradicted the sentence that introduced it. The
conclusions happen to be unaffected — the differences are small in both directions — but a
reader checking the paper's own table against its own prose would find them inconsistent,
which is fatal for a paper whose contribution is the careful measurement of small
quantities.

*Status: fixed at the source rather than in the wording.* The sign is now flipped exactly
once, in `src/statistics/report_values.py`, which exposes `gain`, `gain_raw` and
`gain_ci` — the advantage of a rule over current practice, so that positive means better —
and the manuscript uses only those keys. The flip was verified against an independent
computation of `loss(cv_argmin) − loss(rule)` from the per-rule means for every rule; the
two agree to the last reported digit. A rounding artefact that printed "−0.0000" was
removed at the same time.

**6.2 — The paper's central negative claim was asserted, not enforced.** The title, the
highlights, the abstract and the conclusions all state that no rule beats the
cross-validated minimum. That text was hard-coded. Had the definitive run produced a rule
that did beat it, the manuscript would have been built asserting the opposite of its own
results.

*Status: fixed.* `manuscript_text.py::null_claim_holds` checks every rule's advantage
over current practice against its Holm-corrected p-value, and `build_manuscript.py`
**refuses to produce a document** if any rule beats current practice at the stated
threshold. Together with the title guard added in round 1, the two central claims of the
paper are now unpublishable if the data contradict them. The build prints the verdict of
both checks on every run, so the check cannot pass silently through a missing key.

**6.3 — "Materially better" is not defined.** The paper rests its negative result on a
phrase with no operational meaning.

*Status: fixed.* The claim is now tied to a number wherever it appears: the equivalence
bound — the largest advantage the confidence interval of the paired difference admits —
in loss units and as a percentage of the loss current practice achieves, together with
the count of units on which the rule changed the selection at all. The guard in 6.2
enforces the statistical half of the same statement.

---

## Minor points

- **M6.1.** An overclaim sweep of the generated document was run for the phrases a hostile
  referee greps for ("state of the art", "novel", "proves", "guarantee", "optimal",
  "outperform", "first to"). Every occurrence is either an explicit disclaimer or an
  ordinary descriptive use; no claim of priority or of state of the art survives anywhere
  in the text.
- **M6.2.** The document is now about 11 200 words of body text, which is long. *Noted for
  the associate-editor round*, where length against the journal's norms is the right
  question.
- **M6.3.** Two edits in this review process were silently lost when an earlier scripted
  edit aborted part-way through a batch. Both were re-applied and verified in the built
  document rather than assumed. The lesson is recorded here because it is exactly the kind
  of failure that produces a manuscript inconsistent with its own code.

---

## What this round changed in the research, not the wording

1. A genuine sign error in the direction of the paper's central comparison, fixed once at
   the source and verified against an independent computation.
2. A build-time guard that makes the paper's central negative claim unpublishable if the
   results contradict it, matching the guard already protecting the title.
3. An operational definition for the phrase the negative result depends on.
