# Final determination

## READY, with four author-side items that only the authors can complete

The research is finished, the manuscript and its supplement are built from the definitive
full run, and every claim in them is either enforced mechanically or disclosed as
unestablished. What remains is not research: it is the author's own information and one
verification that the journal's website refuses to automated clients.

### Why READY

- **The experiments are complete and were run, not described.** Eight prediction problems
  across four public libraries, 55 held-out measurement groups of which 29 are primary; a
  simulation over a design grid; eight robustness variants; two problems at three seeds;
  six post-hoc analyses; a cost record. All outputs are in `results/`.
- **The central finding is measured and robust.** Deployment optimism splits exactly
  (identity error 1.4e-14) into a selection term of +0.0028 loss units (1.4 % of the
  median candidate's loss, p = 0.212), a shift term of +0.0628 (28.8 %, p = 0.009) and an
  interaction of +0.0201 (7.1 %, p = 0.256). The ordering holds on medians and survives
  dropping any one prediction problem.
- **The negative finding is stated as a negative finding.** No selection rule, including
  the one built for the mechanism, deploys a better pipeline than the cross-validated
  minimum; the Friedman omnibus gives p = 0.890 and no pairwise comparison survives Holm
  correction. The paper does not dress this up, and the build fails if the data ever stop
  supporting it.
- **Nothing is fabricated, and that is checked rather than asserted.** Every number in
  the document traces to a machine-generated result file; the check was verified to catch
  an injected number. All 34 references resolve against Crossref and all are cited.
- **The paper's own limits are in the paper.** Four libraries; clustered units; a null
  result that is a statement about these grids and group counts, not about the mechanism
  in general; a relative scale that is unstable where a problem is nearly solved.
- **Ten adversarial rounds were run and each changed the research**, not only the prose:
  a sign error in the central comparison, an unmeasured quantity the argument rested on,
  raw-unit aggregation across incommensurable problems, a structural bound on the
  effective candidate count, clustered inference, and the length and placement decisions
  of the associate-editor round.

### What is NOT ready, and cannot be made ready here

1. Author names, affiliations, corresponding e-mail, CRediT roles, funding and competing
   interests are placeholders.
2. The journal's guide for authors could not be retrieved (the page refuses automated
   access). The abstract limit, highlight rules and reference style were taken from the
   journal's published practice and are enforced by the builder, but must be re-checked.
3. The five suggested referees are named without contact details, deliberately; they must
   be verified for conflicts and their e-mails supplied.
4. The impact factor and JCR quartile could not be verified against Clarivate, and
   third-party aggregators disagree. The measured acceptance timeline — median 66 days
   from receipt, n = 200 research articles published in 2026 — is derived from
   publisher-deposited dates in PubMed and is the one timing figure from primary data. It
   satisfies the 72-day ceiling that was set for this work, but a median is not a promise
   about any one manuscript.

### What I am not claiming

Not that the paper will be accepted, and not that the risk of rejection is low. The
contribution is a careful measurement whose headline conclusions are negative for a line
of work the field invests in, and that is harder to place than a method that wins.
`REVIEW/rejection_risk.md` sets out seven reasons it might be rejected, ranked, with what
was done about each and what remains.

See `SUBMISSION_CHECKLIST.md` for what to upload and in what order.
