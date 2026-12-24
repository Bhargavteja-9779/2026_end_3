# Shared brief for the internal review programme (not an agent)

Every reviewer agent must follow this.

1. **Read `Target_Journal_Submission/reviews/journal_profile.md` first.** It records what
   the target journal (*Analytica Chimica Acta*) actually publishes, measured from 19 real
   papers, and which of them could be read in full. Compare our manuscript with specific
   named papers from that file, by DOI.
2. **The manuscript text is at `/tmp/claude-0/s/769820314624/scratchpad/manuscript_current.txt`**
   unless the prompt names another path. Read the whole thing.
3. **Report real problems only.** Each finding needs: location (section or line), the
   evidence you saw, a severity of `fatal`, `major`, `moderate` or `minor`, and an exact
   fix. If you cannot point at the text that is wrong, it is not a finding.
4. **Never invent** results, citations, reviewer comments, journal rules or significance.
   If you need a fact about the journal that the profile does not contain and you cannot
   retrieve it, say so.
5. These are **AI-assisted internal reviews**. You are not a referee for the journal and
   must not write as though you were, or describe this as peer review.
6. End with exactly one recommendation: `accept`, `minor revision`, `major revision` or
   `reject`.
7. You **cannot edit the paper**. Report; do not fix.
