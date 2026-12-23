# Adversarial review round 10 — final adversarial read

**Role.** A reader with no stake in the paper, reading the submitted documents as they
stand, looking for anything that is wrong, unsupported, or would embarrass the authors
after publication. This round was run against the documents built from the definitive
full run, not from the quick-mode smoke test.

**Recommendation: accept with minor corrections**, all of which were made before this
file was written.

---

## F1 — The abstract reported the best rule's gain without saying it was not significant

The abstract read: "Thirteen selection rules ... were compared on identical fitted
models; the most favourable gained 0.0156 loss units on the minimum." A reader skimming
only the abstract would take that as a positive result, directly contradicting the
paper's central negative claim three sentences later.

*Status: fixed.* The sentence now reads "none deployed a better pipeline than the minimum
(best 0.0156 loss units, Holm p = 1.000)". The abstract is 247 words against the journal's
250-word limit, and the builder refuses to produce a document that exceeds it.

## F2 — Raw keys and false precision in the prose

The text printed internal dataset keys, which the builder's lightweight markdown read as
italic markers, so `quebec_SOM` reached the page as "quebecSOM". The effective candidate
count was printed to four decimals (`4.1495`), which is false precision for a count.

*Status: fixed.* A display-name map covers every problem in both documents and in the
generated tables; counts and quantiles are rounded to two decimals while losses keep four.
A check over both built documents now finds no internal key in either.

## F3 — The ratio between the two mechanisms has an unstable denominator

The text said the selection term is smaller "by a wide margin (a ratio of 22.7 between the
two means)". The denominator of that ratio is a quantity the same paragraph reports as not
distinguishable from zero, so the ratio is not a stable summary.

*Status: fixed.* The sentence now carries the caveat explicitly. The claim the title makes
does not rest on the ratio: it rests on the significance pattern (shift p = 0.009,
selection p = 0.212), on the medians, and on the leave-one-problem-out check.

## F4 — A seed-replicate standard deviation of exactly zero looked wrong

The replication check reported an across-seed standard deviation of exactly 0.0000 on one
problem. A reviewer is right to distrust an exact zero.

*Status: fixed, and the explanation verified.* The Québec library is small enough to be
used whole, so no subsample is drawn, and the selection rules read a leave-one-group-out
matrix that the data fix completely — nothing the seed controls reaches them. On the SERS
problem, where a subsample is drawn, the seed does move the result (standard deviation up
to 0.0067 loss units). The limitations section now says this rather than reporting a bare
zero, and the honest consequence is stated: the seed replication probes the subsample, not
the fold randomness, because the rules are deterministic given the sample.

## F5 — Aggregating raw losses across problems with different units

Running the secondary tier exposed this: clay content is modelled in g/kg, so its RMSE is
of order 100 while every other problem's loss is of order 0.1. The pooled raw mean of the
shift term read +2.57 loss units when the primary-tier figure is +0.063, and Figure 3 was
a picture of one bar.

*Status: fixed.* The decomposition aggregates over the primary tier, as the rule comparison
already did; the all-problems aggregate is kept separately; Figure 3 is drawn on the
scale-free axis; and the per-problem list says in terms that it is in each problem's own
units.

## F6 — The scale-free normalisation can be dominated by a near-zero denominator

On the SERS problem the median candidate is nearly perfect, so relative terms there are
very large. The headline relative figures could in principle be an artefact of five units.

*Status: fixed by measurement, not by argument.* The median over units (19.4 % shift
against 1.9 % selection) and a leave-one-problem-out analysis are both reported. The
ordering survives dropping any one problem; at its narrowest, with SERS removed, 16.4 %
against 1.4 % over 24 remaining units. The build-time guard on the title now requires the
leave-one-out result, so the paper cannot assert an ordering that one problem carries.

---

## What I could not fault

- **The decomposition is exact, and shown to be.** The identity error over the definitive
  run is 1.4e-14, reported in the paper.
- **The negative claim is enforced mechanically.** The build fails if any rule beats
  current practice at the stated threshold. It was run against the definitive results and
  passed.
- **Every number traces to a result file.** `audit_claims.py` matches every numeric token
  in the document against the collected values, the generated tables and a declared list
  of design constants, and was verified to catch an injected number.
- **The robustness variants do not rescue the proposal.** Across eight variants — forced
  block nesting, an alternative group definition, a different target, two reduced grids,
  four and twelve spatial blocks, and full spectral resolution — the empirical-Bayes rule
  was better on at most one group in any variant. The paper reports this as it is.

## What remains open, and is disclosed rather than fixed

1. Four libraries and 29 primary units. No analysis makes that a large evidence base; the
   paper says so in its limitations and reports library-clustered intervals alongside the
   unit-level ones.
2. The journal's guide for authors could not be retrieved automatically, so the abstract
   limit, highlight count and reference style must be re-checked by the authors.
3. Author names, affiliations, CRediT roles, funding and suggested referees' contact
   details are placeholders.
4. The impact factor and JCR quartile could not be verified against Clarivate; the
   measured acceptance timeline is the one timing figure from primary data.
