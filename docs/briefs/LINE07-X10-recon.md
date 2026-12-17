# LINE07-X10-recon: location table for the X10 gaps specifier brief (read-only)

Role: `recon`. Read-only: no edits, no commits, no builds, no test runs. **Do not spawn sub-agents yourself.** Budget
about 80k context. Read narrowly (`grep -n`, `sed -n` ranges); never read `docs/LINE07_DECISIONS.md`,
`docs/F6_DECISIONS.md` or `docs/decision-register.md` whole: grep them. Repository `/home/eajfpeters/Code/OpenFlowsheet`,
branch main.

## Why

"X10 gaps: every physically meaningful unit x basis pair built or refused with a reason · F6 · none" (roadmap
`docs/roadmap/roadmap.md` "### 0.7") is next for a `specifier` pass (card `ofs-line07-scope` B). Earlier X10 and X10b
packages are merged; "gaps" is what they left. The 0.7 line acceptance also asks for "a complete coverage matrix",
which has no numeric definition yet (latest counts 132 triples / 50 admitted / 82; see LINE07_DECISIONS around :2930).
The specifier needs a digest.

## Question

Locate and quote (file:line, one-line quote or number each):

1. X10 and X10b: their registrations or specs, ADRs, manifests (`evidence/X10*/`), and what each declared done and
   deferred (grep "gap", "deferred", "X10 gaps", "0.7").
2. The coverage matrix: the generator (`scripts/coverage_matrix.py` or similar), its output files, how a row (unit x
   basis x method, or "triple") is enumerated, the meaning of the three counts (132 / 50 / 82), and every place that
   defines or hints at "complete" (grep "complete coverage", "coverage matrix complete", ADR 0065 exit tests E-F6-4,
   E-F6-9, E-F6-10, slice note `docs/derivations/LINE07-slice.md` :281).
3. The unit list today (`src/openflowsheet/std/*.py` plus legacy units) and the basis list (the "basis" vocabulary:
   where defined), and which unit x basis pairs are refused today and with which reason codes (a count per reason is
   enough; name the file that lists them).
4. "Physically meaningful": any existing rule or table that decides which pairs are meaningful (grep "meaningful",
   "physically", "not applicable" in docs/adr and docs/derivations).
5. Units coming in 0.7 from W3 (`std.conversion_reactor`, `std.component_separator`, heater T mode; wp/W3 registration
   `docs/derivations/W3-seider-vcm-registration.md` §2.1-2.2 via `git -C .claude/worktrees/w3`) and X09
   (`git -C .claude/worktrees/x09 show HEAD:docs/derivations/X09-registration.md`, §2, §15): which add matrix rows.

## Output

A numbered list matching the questions with anchors, then at most 8 lines on what "complete" could be defined as from
what exists. 300 words at most plus anchors.
