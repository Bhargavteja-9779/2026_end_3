# Adversarial review round 9 — Associate Editor

**Role.** Weighs the eight reports, decides whether the paper is publishable in this
journal and in what form, and is responsible for what the journal's readers get: an
argument of the right length, with the right material in the right place, and claims that
survive a reader checking them.

**Decision on the draft after round 8: minor revision, then accept in principle.**

---

## Editorial assessment

The reviewers converge. Reviewers #1, #3, #4 and #7 each found a substantive defect and
each has been answered with a change to the research rather than to the prose: a
scale-free normalisation with a build-time guard on the title's claim (#1), a measurement
of the separation ratio that the paper's own explanation had been resting on without it
(#3), two further robustness variants aimed squarely at design choices that are modelling
decisions rather than properties of the data (#4), and the disclosure that one explanatory
quantity is bounded above by the number of groups (#7). Reviewer #6 found a sign error in
the direction of the central comparison, which was fixed at the source and verified
against an independent computation, and Reviewer #2's objection that units within a
library are not independent was answered by extending library-clustered inference to the
primary analysis.

I note particularly that the paper now refuses to build itself if the data stop supporting
either of its two central claims. That is more protection against overclaiming than most
submissions offer, and it is the right response to a paper whose contribution is a set of
carefully bounded negative findings.

---

## Editorial points

**E1 — Length and the division of material.** The body prose ran to roughly 11 700 words
including captions and the reference list, which is long for this journal even allowing
for eight figures. The argument did not need to be shortened, but several of its supports
did not need to be in the main text.

*Status: fixed.* A supplementary material document (`scripts/build_supplementary.py`) now
carries the full candidate grid, the ablation table and figure, the coverage sweep at all
four nominal levels, the group-count table, the robustness table, the separation ratio per
problem, and the per-problem results — Tables S1–S7 and Figure S1. The main text keeps the
finding in each case and points at the supplement for the figures behind it. The robustness
section in particular is now a summary naming every variant and reporting the one most
favourable to the proposal, rather than a paragraph per variant. Body prose is now about
9 600 words including the abstract, declarations and front matter; the argument proper is
under 9 000. The builder reports the breakdown — body prose, captions, references, table
cells — on every run, so length cannot drift unnoticed.

**E2 — The paper must be readable by someone who skips the theory.** A chemometrician who
reads Sections 1, 4 and 6 should get the whole result.

*Status: satisfied.* Each results subsection is posed as a question in its heading and
answered in its first sentence, and the reporting standard at the end of Section 4.12 is
self-contained.

**E3 — The negative findings must not be oversold as a methodological contribution.** The
empirical-Bayes rule is the paper's own construction and it does not work. A reader must
not come away thinking it is being recommended.

*Status: satisfied.* It is introduced as the correction the hypothesis implies and
therefore the sharpest available test of it, reported as such throughout, and the
supplementary ablation exists to show the null result is not an implementation defect. The
novelty map records the hypothesis as refuted rather than quietly reframing it.

**E4 — The pivot must be visible to a reader, not only to the authors.** A paper
re-centred after its premise failed must say so.

*Status: satisfied.* Section 3.5 names the three post-hoc analyses and the fact that they
were added after a pilot refuted the original hypothesis;
`supplementary/experimental_design.md` tabulates the pre-specification status of every
research question; `supplementary/research_log.md` records the hypothesis, the
measurements that refuted it, the nine further criteria it was tested against before being
abandoned, and the defects found along the way, including the interval-level bug that cost
a complete experimental run.

**E5 — Suggested referees.** The cover letter lists five names drawn from the verified
bibliography, deliberately without contact details, with a note that the authors must
supply and verify them. That is the correct division of responsibility and should stay.

---

## Conditions on acceptance

1. The definitive full run must complete, and every number in the manuscript must come
   from it rather than from the quick-mode smoke test. Until then the figures in the draft
   are placeholders from a reduced-grid run, and the two build-time guards must be
   re-checked against the final numbers.
2. The journal's current guide for authors must be re-checked by the authors for the
   abstract limit, the highlight count and length, and the reference style. The guide page
   could not be retrieved automatically, and that failure is recorded in
   `journal_selection/selected_journal.md` rather than papered over.
3. Table file names must be reconciled with the display numbers before submission.
