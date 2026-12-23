# Adversarial review round 8 — Reviewer #8: journal fit and significance

**Perspective.** Asked by the editor whether this belongs in an analytical chemistry
journal at all, and whether a reader will do anything differently as a result. Unmoved by
methodological elegance; wants to know what changes on Monday.

**Recommendation on the draft after round 7: accept with minor revision.**

---

## Major points

**8.1 — Is this analytical chemistry or applied statistics?** The machinery is
statistical and the datasets could be described as generic high-dimensional matrices. A
reader is entitled to ask why this is not a statistics paper.

*Status: answered by what is measured, not by framing.* The question the paper asks is
specific to instrumental analysis: it concerns which spectral preprocessing and model a
laboratory should deploy when the next samples come from another instrument, campaign or
region. The quantities are analytical performance figures, including the ratio of
performance to deviation that a soil or feed laboratory uses to accept a calibration
(Table 2). The leakage controls are chemometric ones: multiplicative scatter correction
references and scaling statistics fitted inside folds, and a block unit nesting inside
groups so that repeated measurements of one site cannot straddle a split. Three
measurement modalities and four distinct shift mechanisms are covered. The result changes
a chemometric recommendation, not a statistical one.

**8.2 — A metal-oxide gas-sensor array is not a spectrometer.** Its inclusion needs a
reason.

*Status: deliberate and stated.* It is chemical sensing with a documented temporal drift
across ten acquisition batches, which is the cleanest publicly available example of the
shift mechanism the paper studies. Including it alongside two soil spectral libraries and
a five-instrument surface-enhanced Raman dataset is what prevents the conclusions from
resting on one modality, and the per-problem results in Table 5 let a reader who rejects
the sensor array discount it and read the remaining three.

**8.3 — Negative results are difficult to act on.** If the answer is "keep doing what you
are doing", what has the reader gained?

*Status: fixed by making the action explicit.* The answer is not "keep doing what you are
doing": it is "stop paying for one thing, start doing another that is free". Section 4.12
now ends with a five-item reporting standard — the number of measurement groups and what
defines them, the validation scheme in those terms, the true size of the screened grid,
the separation ratio or equivalent evidence that the choice was resolvable, and whether
the evaluation set was split before any "best achievable" figure was quoted. None of it
requires adopting any method introduced in this paper, which is the point: a reader can
apply all five tomorrow with the matrix they already compute.

---

## Minor points

- **M8.1.** The title is long. *Retained deliberately*: it states the finding rather than
  the topic, and a reader scanning a table of contents learns the result from it. It is
  also now guarded — the manuscript cannot be built if the results stop supporting it.
- **M8.2.** Highlights should state findings, not activities. *Checked*: four of the five
  state results; the first states the design, which is the paper's instrument and is
  needed to make the others intelligible. All are within the 85-character limit, which the
  builder asserts.
- **M8.3.** The paper should say what it would take to overturn it. *Present in Section
  4.5*: a study whose candidates are genuinely near-tied — a small separation ratio —
  should see shrinkage help, and the ratio is computable before any decision is taken.

---

## What this round changed in the research, not the wording

1. A concrete five-item reporting standard, which converts a set of negative findings into
   something a laboratory can adopt without adopting any new method.
