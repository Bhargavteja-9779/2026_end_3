# Review round 13 — reading the built document, not the numbers in it

Rounds 11 and 12 established that the remaining class of error in this package is a true
number attached to a false sentence. This round found a second class the checks could not
reach: a **true number from the wrong run**, and a sentence that summarised its own list
inaccurately. Both were found by reading the built document rather than by auditing it.

---

## F19 — A quick-mode table reached the built manuscript (serious)

`run_all.py --out <dir>` redirects the results directory. It did **not** redirect the
tables and figures: `stage_figures` resolved those to the project's own `../tables` and
`../figures` whatever `--out` said. So the quick-mode smoke-test run of round 12, which was
deliberately pointed at a scratch directory so it could not disturb anything, silently
overwrote the shipped tables and figures with quick-mode output — nine candidates per grid
instead of 240-320 — and the manuscript's Table 4 was then built from them.

The effect was visible in the document. Table 4 gave the deployment loss of current
practice as **0.2049**, while Section 4.4, computed from `statistics.json`, gave the best
median group a 0.0149 advantage over a current practice of **0.1830**. A reader who
subtracted would have found the table and the text describing it to be about different
runs.

**No existing check could have caught this.** `audit_claims.py` verifies that every number
in the manuscript traces to a result file; the tables *are* result files, and every number
in them was correctly computed from a real run. `audit_consistency.py` verifies that every
exhibit is referenced and numbered; it was. `recompute_independently.py` reads
`statistics.json`, not the tables. The numbers were real, traceable, internally consistent
and from the wrong experiment.

**Fixed in three places.**

1. `stage_figures` now resolves `figdir` and `tabdir` relative to `--out`, so a redirected
   run writes a complete, self-contained set of outputs and cannot touch the project's.
   Verified: a full-mode figures stage pointed at a scratch results directory left the
   project's `table4_main_comparison.csv` byte-identical and wrote its own tables beside
   its own results.
2. `make_all` now writes `_provenance.json` into both directories, recording the mode, the
   absolute results directory, the primary unit count, the git commit and the time.
3. `build_manuscript.py` and `build_supplementary.py` call `check_provenance` before
   building and refuse to proceed if the stamp is missing, if the mode is not `full`, or
   if the stamp names a different results directory. Verified by stamping a copy `quick`
   and confirming the refusal, with a message that says why a number-level check cannot
   catch this.

The tables and figures were regenerated from the full results and every document rebuilt.

## F20 — Two stale captions naming the wrong reference rule and the wrong n (serious)

The table captions in `make_figures.py` were written before the pilot run that refuted the
study's original hypothesis, and two still described that design:

> "Deployment loss, optimism and interval coverage per selection rule, paired over **29**
> held-out deployment groups. p-values compare each rule with **GEB-Select**."

The primary tier has **38** deployment groups, and p-values compare each rule with the
cross-validated minimum. GEB-Select was the reference rule only while the study expected it
to win; it is now one of the rules being compared, and a caption saying otherwise inverts
the paper's logic. `table3_decomposition`'s caption carried the same stale count. Both are
shipped in `tables/*.md`, which a reader of the reproducibility package sees.

**Fixed.** Both captions now take the unit count from `statistics.json` rather than a typed
constant, and Table 4's names the cross-validated minimum as the reference. The figure
label `GEB-Select (proposed)` became `GEB-Select (this work)`: the paper introduces the
rule as the sharpest available test of its own hypothesis and reports that it does not beat
current practice, so "proposed" read as a recommendation the paper does not make.

## F21 — Four cells of the main results table printed `nan` (serious)

Table 4's p-value, Holm p-value and effect-size columns read `nan` for the four
bias-correction rules. The cause is correct and is stated in the text — those rules select
the identical pipeline on every unit, so every paired difference is exactly zero and no
signed-rank test exists — but the table printed the floating-point artefact instead of
saying so.

**Fixed.** A `_num` helper renders a missing, NaN or infinite statistic as an em dash, which
is the convention the coverage column in the same table already used, and the caption now
states what the em dash means in the test columns.

## F22 — The paper summarised its own bounds as "a few per cent" when the loosest was 16.6 %

Section 4.4 lists the bound on any advantage for each re-ranking rule — 1.9, 2.4, 3.8, 4.5,
5.3, 6.8, 7.4, 10.0 and 16.6 % of the loss current practice achieves — and then said two
sentences later that "these intervals exclude any improvement larger than a few per cent".
The conclusions repeated it. Ten and sixteen per cent are not a few per cent, and the error
ran in the direction that flatters the paper's negative claim: it reported tighter bounds
than the study has.

**Fixed, by generating the summary from the numbers it summarises.** `report_values.py`
now collects the span of the bounds across the rules that actually re-rank (excluding those
whose bound is exactly zero, for which it is a tautology), and both sentences state the
range — 1.9 % to 16.6 % — and name the rule holding the loosest. The argument is then made
by the comparison that carries it rather than by an adjective: every one of those bounds is
smaller than the 30.3 % optimism the same workflow carries and smaller than the 23.1 %
shift term alone, which is the point.

## F23 — A stringified dict reached a built document (caught by a new guard)

While fixing F22 a relative figure was read without its `mean` key. Those figures are
stored as a dictionary of mean, median, interval, p-value and n, so the document printed

> "smaller than the optimism the same workflow carries, {'mean': '30.3', 'mean_raw':
> 30.260277061722036, ...} % on the same scale"

mid-sentence. Every number inside it is real and traceable, so `audit_claims.py` passed.

**Fixed, and guarded.** `build_manuscript.py` now scans the rendered document for values
that were never resolved to a number — `{'`, `': '`, a standalone `n/a`, `None`, `nan`,
`inf`, `dict_*` and object reprs — and refuses to publish, quoting the surrounding text.
The first version of the guard matched `nan` inside "analysis", which is why the patterns
are anchored to word boundaries; it then immediately found the real `nan` cells of F21.

## F24 — Equations (6)-(9) were printed after the prose that introduces them

Section 2.4 emitted all five of its paragraphs and then all four equations. Four sentences
therefore ended in a colon with nothing after them, and the equations defining the
interaction variance, the effective number of candidates, the prior variance and the
shrunken mean appeared together, out of context, at the end of the section. Sections 2.2
and 2.3 interleave correctly, which is why this was not noticed earlier.

**Fixed.** The equations are emitted after the paragraphs that introduce them, driven by a
map indexed on those paragraphs, with an assertion on the paragraph count so that adding or
removing a paragraph fails the build rather than silently displacing an equation again.

---

## What this round changed about how the package is checked

The three rounds now have a pattern. Round 11 and 12 found true numbers attached to false
sentences. Round 13 found true numbers from the wrong run, and a sentence that
misdescribed its own list. The common feature is that every one passed every automated
check, because each check verifies a relation between a number and its source and none
verifies that the source is the right one or that the sentence around it is true.

Two of this round's fixes are therefore checks of a different kind: a provenance stamp,
which pins *which run* an exhibit came from, and an unresolved-value scan, which reads the
rendered document rather than its inputs. Both are cheap and both found a real defect
within minutes of being written.

## Verification after this round

| Check | Result |
| --- | --- |
| `pytest tests -q` | 108 passed |
| `audit_claims.py` | every number traces to a result file or a declared design constant |
| `audit_consistency.py` | 54 cross-references resolve; every exhibit accounted for |
| `verify_references.py` | 35/35 verified cleanly |
| `recompute_independently.py` (full) | agrees with the shipped analysis; identity error 2.776e-17 |
| Build guards | title claim, negative claim, abstract length, provenance, unresolved values |
| Redirected run leaves project tables untouched | verified byte-identical |
| Quick stamp refused by both builders | verified |
| Table 4 against Section 4.4 | current practice 0.1830 in both; 0.0149 advantage reconciles |
| `nan` in any shipped table | none |
| Internal rule or problem keys in any document | none |

---

## Second pass: Sections 4.9 to 6 and the limitations

## F25 — The headroom analysis equated two different aggregations (serious)

Section 4.10 stated the apparent headroom as 28.3 % of current practice's loss, the
attainable part as 17.4 % "(2.8434 loss units [0.9064, 5.2100] in the pooled mixed units)",
and the remainder as the oracle's own selection luck, over "n = 81 deployment groups".
Three things were wrong with that.

The percentages are a mean of per-unit ratios; the raw figure 2.8434 is a mean of raw
differences, and its ratio to the current-practice mean quoted in the next sentence
(11.5937) is **24.5 %**, not 17.4 %. The parenthesis therefore presented one aggregation as
an expression of the other, and a reader who divided would have got a third number. The
percentages are also computed over the **78** units with a non-zero denominator, not the
81 the sentence quotes — Section 4.1 makes exactly that distinction for its own relative
figures, and this section did not. And 17.4 + 11.0 = 28.4 against a stated 28.3, which is
only display rounding but invites the subtraction.

**Fixed.** The paragraph now says that each unit's headroom is divided by what current
practice achieved on that same unit before averaging, names the count that applies to the
relative figures, and then gives the other aggregation explicitly — ratio of means, 24.5 %,
with the raw figure attached to it where it belongs — noting that the conclusion does not
turn on the choice. `report_values.py` computes both and the denominator count.

## F26 — Four generated lists read as comma-separated data rather than prose

"The seed therefore reaches the result only through the subsample, and on Austrian SOC,
multi-instrument SERS it does." Three more sentences had the same shape, including the one
naming the rules excluded from the omnibus test and the one naming the family that needs no
test. All four were built by joining names with ", ".

**Fixed** with a single `_and_list` helper used by every list the manuscript writes into
prose, so two names take "and" and longer lists take a final "and".

## F27 — A sentence began with a numeral, which Elsevier style disallows

Section 4.12 opened "11 analyses test whether the conclusions depend on contestable design
choices". The dataset entries of Section 3.1 had the same shape in a milder form, as a
label closed by a full stop followed by a count: "Multi-instrument SERS. 1600 samples, ...".

**Fixed**: the count is spelled ("Eleven analyses"), the dataset label now takes a colon,
and the build scans the rendered document for a sentence beginning with a digit, skipping
matches that follow one of the abbreviations this paper ends with a full stop (Fig., Eq.,
Table, and the rest) so that "Fig. 2 shows" is not flagged.

## Sections read and found sound

Sections 4.9, 4.11, 4.13, 4.14, 6 and the whole of Section 5 were read closely in this pass
and needed no change. Three things are worth recording as checked rather than silent:

- **Section 4.9** quotes interval widths pooled across problems on different scales and
  says so in the sentence that follows, and separately notes that coverage, being a
  proportion, carries no such caveat. That is the right treatment and it is already there.
- **Section 4.11** explains the ablation in terms of what each component does rather than
  only reporting that it changed nothing, which is what rules out an implementation defect
  as the explanation for the null result.
- **Section 5** is unusually candid for a limitations section: it states that K_eff cannot
  be compared across studies with different G, that the NeoSpectra group assignment is a
  decision not forced by the data, that one baseline is an approximation of a published
  method, that no figure is given in concentration units because the predictions needed to
  back-transform honestly were not retained, and that convolutional networks on raw spectra
  are an open question the framework can answer and this study does not. Nothing in it
  overstates what was done.

---

## Third pass: looking at the figures

The figures had never been looked at. They are also result files, so the provenance
defect of F19 had quietly replaced them with quick-mode versions too, and regenerating
them was the first step. Four defects were then visible on sight.

## F28 — Eleven series shared seven colours in legends where colour was the only key

The palette is Paul Tol's bright qualitative scheme, seven colours, indexed modulo its
length. With eleven prediction problems, Fig. 3(b) gave four pairs the same colour —
Austrian phosphorus and Québec SOM, Austrian SOC and Québec clay, Austrian pH and Québec
pH, the gas-sensor array and multi-instrument SERS — so the legend could not be used to
tell them apart. Fig. 1 and Fig. 2(b) had the same wrap over groups and over thirteen
rules.

**Fixed** by adding a second channel rather than more colours: beyond about eight,
qualitative colours stop being reliably distinguishable and would not survive a greyscale
print. Each series now carries a marker, line style or hatch that advances whenever the
colour wraps, so every series is unique on two channels at once.

## F29 — Figure 2 plotted mixed units, and said the opposite of what the paper measures

Both panels plotted optimism in raw loss units pooled over prediction problems whose
losses are on different scales. One of those is a clay content in g/kg, three orders of
magnitude larger than the rest, so it set the axis and the other ten benchmarks were drawn
as a flat line at zero. The figure said optimism happens on one benchmark. The text says
the opposite, and §4.1 explains at length why every aggregate in the paper is expressed
relative to the median candidate's loss — a convention the figure did not follow.

**Fixed.** Both panels now use that same denominator. Because the relative scale has its
own outlier — on the SERS problem the median candidate's loss is near zero, so every ratio
for it is inflated — the axis is symmetric-logarithmic, linear within ±10 %, which shows
all eleven benchmarks without letting any one of them flatten the others. Units whose
median candidate achieved exactly zero are dropped, as §4.1 already does for its relative
figures, and the build prints how many.

Two further things came out of that rewrite. The old y-axis label read "optimism (reported
− true new-group loss)", which is **the sign convention backwards**: the stored quantity
is true − reported, positive when optimistic. And the caption promised "vertical bars
bootstrap 95 % confidence intervals of the mean", which the rewrite had removed because
those intervals are in raw units; rather than invent relative intervals, the caption now
describes what is drawn and points to Table 4 for the means and their intervals.

## F30 — Section 4.9 reported one tier and cited exhibits showing another (serious)

Section 4.9 opens "Table 4 and Fig. 7 report coverage of the intervals…" and then gives
coverage and widths at the 90 % level. Those came from `alpha_sweep.csv`, which carried no
tier column and therefore pooled **all 82** deployment groups, while Table 4 and Fig. 7
report the **38** primary ones. Every number a reader cross-checked differed: the text
gave BBC-CV (group) a mean width of 8.3238 where the figure's whole axis topped out at
0.22, because the secondary tier includes the clay content in g/kg.

**Fixed.** The sweep now records the tier, the prose is restricted to the primary tier so
that it agrees with both exhibits it cites, and Table S3 reports both tiers in a labelled
column with a caption saying which is which. Checked after rebuilding: BBC-CV (group)
coverage 0.61 in the text and 0.61 in Table 4, widths now 0.04 to 0.23 in both the text
and Fig. 7.

## F31 — Panel titles overran their panels and collided

In Figs. 2 and 7 the left panel's title ran past its axes and overlapped the right panel's
title, so the rendered figures read "…per held-out group(b) By benchmark" and "…(Wilson
95% C(b) Interval width". Neither figure called `tight_layout`.

**Fixed**: shorter titles, a smaller title font, and `tight_layout` on both.

## What the figure pass adds to the pattern

Every one of these was visible at a glance and invisible to every check in the repository,
because a figure is a result file: its numbers are real and traceable whatever they are
plotted on, whatever colour they are drawn in, and whichever tier they come from. F30 is
the same defect as F19 in a different place — the text and the exhibit it cites were
computed over different units — and it is the one a referee would have found first.
