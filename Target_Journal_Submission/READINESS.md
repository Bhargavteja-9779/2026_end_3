# Final determination

## READY, with four author-side items that only the authors can complete

The research is finished, the manuscript and its supplement are built from the definitive
full run, and every claim in them is either enforced mechanically or disclosed as
unestablished. What remains is not research: it is the author's own information and one
verification that the journal's website refuses to automated clients.

### Why READY

- **The experiments are complete and were run, not described.** Eleven prediction problems
  across five public libraries, 82 held-out measurement groups of which 38 are primary; a
  simulation over a design grid; eleven robustness variants, two of which add a
  neural model family to the candidate grid; three problems at three seeds;
  eight post-hoc analyses; a cost record. All outputs are in `results/`.
- **The central finding is measured and robust.** Deployment optimism splits exactly
  (identity error 1.4e-14) into a selection term of +0.0006 loss units (0.6 % of the
  median candidate's loss, p = 0.637), a shift term of +0.0553 (23.1 %, p = 0.004) and an
  interaction of +0.0203 (p = 0.115). The ordering holds on medians and survives dropping
  any one of the five primary prediction problems, and it survived the addition of a
  fifth library whose shift mechanism none of the others carried.
- **The negative finding is stated as a negative finding, and it is now bounded.** No
  selection rule, including the one built for the mechanism, deploys a better pipeline
  than the cross-validated minimum; the Friedman omnibus gives p = 0.870 and no pairwise
  comparison survives Holm correction. The paper reports what size of effect it could
  have seen: a selection term of 0.0079 loss units at 80 % power, seven times smaller
  than the shift term it did measure. Where a rule changes the selection too rarely for
  any effect to be detectable, the paper says that instead of claiming equivalence. The
  build fails if the data ever stop supporting the headline ordering.
- **Nothing is fabricated, and that is checked rather than asserted.** Every number in
  the document traces to a machine-generated result file; the check was verified to catch
  an injected number. All 35 references resolve against Crossref and all are cited. The
  whole decomposition is additionally recomputed from the stored group-by-candidate
  matrices by code that shares nothing with the analysis package, and agrees to an
  identity error of 2.776e-17 with a per-group maximum difference of 0.000e+00.

- **Three defects found in round 12 were of a kind no number-level check can reach**, and
  they are the reason this determination is worth reading twice. The document builder was
  deleting the asterisks and underscores of mathematical notation, so the paper's own
  decomposition printed two different ways in consecutive sentences. A sentence asserted
  that nearest-neighbour distances confirm a grouping separates the data, directly after
  quoting distances that for one library say the opposite. A section attributed a sixtyfold
  change in loss to the number of validation groups when it was a change of which problems
  were averaged. In each case every number was correct and traceable and every
  cross-reference resolved. Three new tests close the specific instances; the general
  lesson - that the remaining class of error is a true number attached to a false sentence,
  which only reading catches - is recorded in the final audit.
- **There is a positive, usable contribution, not only a measurement.** The separation
  ratio is tested as a predictor and works: Spearman -0.47 across the real deployment
  groups (p = 0.0040) and -0.77 across the simulation design grid (p = 5.2e-05). An
  analyst computes it from the cross-validation table already in hand and sees whether a
  correction is worth buying. The model-free proxy does not predict, and that is reported
  too.
- **The paper's own limits are in the paper.** Five libraries; clustered units; a null
  result that is a statement about these grids and group counts, not about the mechanism
  in general; a relative scale that is unstable where a problem is nearly solved; one
  rule whose comparison the data cannot bound at all.
- **Thirteen adversarial rounds were run and each changed the research**, not only the
  prose: a sign error in the central comparison, an unmeasured quantity the argument
  rested on, raw-unit aggregation across incommensurable problems, a structural bound on
  the effective candidate count, clustered inference, the length and placement decisions
  of the associate-editor round, and a contamination of every post-hoc table by the
  robustness and seed runs stored beside the main one, which inflated the unit counts
  behind the coverage, instability, headroom and separation figures until it was found,
  fixed and pinned by a test.

- **Round 13 read the artefacts instead of the numbers, and that is the finding to weigh
  before trusting the rest.** Twenty-six defects, not one of them a wrong number. A
  smoke-test run in a redirected output directory had been silently overwriting the
  shipped tables and figures, so the manuscript quoted one figure for current practice in
  a table and another in the text. Figure 6 still plotted an artefact the text had been
  rewritten to remove. Figure 2 pooled mixed units so that ten of eleven benchmarks read
  as zero, and its axis label had the sign convention backwards. Figure 1 showed four of
  the five libraries. Section 4.9 quoted one tier of the analysis while citing two
  exhibits that report another. The manuscript printed raw plotting markup as table text.
  Two sections of the results were in the wrong order, so the section asking whether a
  condition merely explains the result came before the section that uses it to explain
  the result. Every one of these passed the number-level audits, the cross-reference
  audit and the independent recomputation, because each is a presentation of correct
  numbers. The repository now stamps its result directories with the mode that produced
  them and refuses to build from a smoke-test run, refuses mathtext in a document, and
  checks its own README and journal dossier against the code and the evidence; but the
  honest summary is that reading the rendered artefact is the only instrument that found
  this class, and only the artefacts listed in the manifest have been read.

### What is NOT ready, and cannot be made ready here

1. Author names, affiliations, corresponding e-mail, CRediT roles, funding and competing
   interests are placeholders.
2. The journal's guide for authors could not be retrieved (the page refuses automated
   access). The abstract limit, highlight rules and reference style were taken from the
   journal's published practice and are enforced by the builder, but must be re-checked.
3. The five suggested referees are named without contact details, deliberately; they must
   be verified for conflicts and their e-mails supplied.
4. The impact factor and JCR quartile could not be verified against Clarivate, and
   third-party aggregators disagree. A second attempt on 2026-12-23 against the
   ScienceDirect journal page, the SCImago record and an aggregator was refused by all
   three hosts (HTTP 403), so this remains unverified from here and needs institutional
   access. The measured acceptance timeline — median 61 days from receipt, IQR 45–83,
   64.6 % within 72 days, n = 899 research articles published in 2026 — is derived from
   publisher-deposited dates in PubMed and is the one timing figure from primary data. On
   that sample the journal is the fastest of the fifteen candidates PubMed can measure,
   not merely inside the ceiling. A median is still not a promise about any one
   manuscript.

### What I am not claiming

Not that the paper will be accepted, and not that the risk of rejection is low. The
contribution is a careful measurement whose headline conclusions are negative for a line
of work the field invests in, and that is harder to place than a method that wins.
`REVIEW/rejection_risk.md` sets out seven reasons it might be rejected, ranked, with what
was done about each and what remains.

See `SUBMISSION_CHECKLIST.md` for what to upload and in what order.
