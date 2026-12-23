# Adversarial review round 4 — Reviewer #4: soil and NIR spectroscopy applications

**Perspective.** Runs a soil spectroscopy laboratory and builds spectral libraries for a
living. Reads this kind of paper to decide whether to change how the laboratory validates
its calibrations, and is quick to spot a framing that does not match practice.

**Recommendation on the draft after round 3: minor revision.**

---

## Major points

**4.1 — The Québec spatial blocks are an arbitrary choice.** Eight blocks were produced by
k-means on projected coordinates. The number of blocks is a modelling decision, not a
property of the data, and it directly determines G — the quantity the whole paper says
matters most. If the conclusions move when the library is split into four or twelve
blocks instead, the reader needs to know.

*Status: fixed.* Two robustness variants, `quebec_4_blocks` and `quebec_12_blocks`, were
added to the robustness stage, and Section 4.10 reports them alongside the others with the
explanation that this is the standard ambiguity of spatial cross-validation rather than
anything specific to this work.

**4.2 — The setting risks reading as a straw man.** No competent laboratory deploys a
calibration on a new instrument or a new region without local recalibration, spiking with
samples from the new material, or calibration transfer. A paper that measures how badly a
non-adapted model performs, and concludes that adaptation is where the gains are, could be
accused of demonstrating the obvious.

*Status: fixed by stating the boundary explicitly.* Section 4.12 now says plainly that
nothing in the paper argues against local recalibration, spiking or calibration transfer,
that those remain the right responses, and that the question answered here is the prior
one every such workflow still contains: given a validation matrix and many candidate
pipelines, which candidate should be chosen and what may be reported about it. The
practical conclusion — take the minimum, validate by group, do not pay for a bias
correction — is what frees effort for the adaptation step.

**4.3 — Is campaign year really the deployment axis for the Austrian library?** A
laboratory worries about instruments and regions more than about years.

*Status: addressed by design, now also by variant.* The four libraries were chosen to span
four different shift mechanisms precisely so that no single reading of "deployment group"
carries the paper: sensor batch and time (gas-sensor array), instrument identity (SERS),
geographic region (Québec), and campaign year (Austrian). The `austrian_zone_groups`
variant additionally re-runs the Austrian library grouped by Metzger environmental zone,
which is a geographic rather than temporal axis, and it is reported in Section 4.10.

**4.4 — Reporting on a log10 scale.** Many practitioners model untransformed carbon and
report error in g/kg; a log10 RMSE is not what a laboratory report contains.

*Status: addressed in two ways.* Table 2 now reports, per problem, the reference standard
deviation of each held-out group and the resulting RPD, which is the ratio a soil or feed
laboratory uses to judge a calibration, so the abstract loss figures can be read in
familiar terms. Separately, the `austrian_pH_target` variant models pH, which is not
transformed at all, and it is reported in Section 4.10. Back-transforming the log10 RMSE
into concentration units was considered and rejected: that transformation is not a
function of RMSE alone, and the predictions required for an honest back-transformation
are not stored. This is stated rather than approximated.

---

## Minor points

- **M4.1.** The leakage audit should state whether sites recur across Austrian campaign
  years, because revisited sites would hide the shift. *Already reported* in Table 1 and
  handled by the `austrian_nested_blocks` variant.
- **M4.2.** The licences and DOIs of all four libraries should be in the paper, not only
  in a data-availability statement. *Already in Table 1.*
- **M4.3.** Spectral binning factors should be stated per library. *Already in
  Section 3.1* (×5, ×5, ×4, and none for the gas-sensor array).
- **M4.4.** "Deployment group" should be defined on first use for readers who do not think
  in those terms. *Fixed in round 1 wording*: the introduction names the four concrete
  axes — instrument, campaign year, geographic region, sensor batch — at first use.

---

## What this round changed in the research, not the wording

1. Two further robustness variants that vary the number of spatial blocks, aimed at the
   one design choice in the paper that is purely a modelling decision and that directly
   sets G.
2. An explicit statement of the question's boundary, so that the paper's recommendation is
   not mistaken for an argument against adaptation.
3. A decision recorded rather than fudged: no back-transformation of log10 errors into
   concentration units, because the stored quantities do not support an honest one.
