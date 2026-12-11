# LINE07 X08: ADR 0064/0065 amendment card (DECISION-REQUEST to hub, 2026-12-11)

Card id proposal: `ofs-line07-x08-adr-amend`. ADRs 0064 and 0065 are Accepted (card `ofs-line07-slice-adr-accept`,
2026-12-03). X08 (the decanter work package, W2) added amendment texts during its build and review; they need the
user's acceptance before wp/X08 merges. This card is the acceptance; the merge gets its own card after CI.

## Facts for the card

- wp/X08 head 158c1dc6 (not pushed), evidence manifest `evidence/X08/95dcdb7d.../manifest.json` status `tested`
  (43 checks, 18 limitations). Reviewer pass at 39955c3f (`docs/reviews/X08-review.md`): "ready for the merge, yes
  after must-fixes"; must-fixes closed by X08-WO5, X08-WO4-B/C, X08-WO6 (orchestrator-judged).
- Battery at 95dcdb7d: 5884 passed, 14 xfailed, 2 failed, both closed after the run (digest re-pin spot run 116
  passed; harvest rows, 783 passed); slice 8/8; F0 9/9. Coverage matrix: 132 triples, 50 admitted, 50 VERIFIED
  (after card `ofs-line07-prc1-liquid-2`, A, executed).
- The full texts are in `docs/reviews/X08-review.md` §"ADR card texts" (lines 274-319 on wp/X08) and the files it
  points to; the X08-DA D5 paragraph is already in ADR 0065 (that card).

## Items the user accepts with option A

1. ADR 0065 Amendment 7: texts 7-1 to 7-12 (7-5 and 7-11 replaced as the review lists, 7-12 new: a bases state keeps
   every point of the cases it feeds inside the method's domain), the D1 carried index, R2 (pr-c1 compressor and
   turbine refused by `requires vocab:s:1`), X08-F3 (`std.decanter` joins the seed), sheet S-1 to S-3.
2. ADR 0064: 64-a to 64-h and R8. 64-e: new notice `root_absent`; 64-f: a failed attempt's record carries its
   diagnostic numbers and the nearest result, outside every certificate, R0 projection and bundle; 64-g: no controller
   refinement when an indicator turns from undefined to negative; 64-h: E-F5-4 also bounds |Δ ln x| ≤ 1e-8 for x < 1e-2.
3. Diagnostics choices recorded with 64-e/64-f: LINE07-X08-WO4-Q4 (a terminal BOUND_BLOCKED with amount
   observations reads as zero flow; no new field or code) and X08-WO4-C-1 to -3 (optional `phase_amounts` accessor,
   class-map precedence in the test only, the stall message names the last `root_absent`; no numeric change).
4. Named 0.7 limitations: E-F5-5 (X08.A14 kinetic heater half, X08.A15 salt disappearance) not met; finding
   X08-WO6-F1 (the Rachford-Rice coordinate pass bound 20 + 2Λ holds for π ≤ S only; for π > S, 247 of 372000 calls
   hit the 500-pass cap; design lane, 0.8).
5. Defaults set to 0.8: native failure details into bundle v2; an outlet-state coverage pre-check; decanter solve
   profiling (about 6.5 min per solve, LINE07-X08-WO3a-F1).
6. For the reader, not changes: X08-DA-1 (admission reads the unit's D16 `coverage.feed` block as its liquid need)
   and X08-DA-2 (the code `liquid_components_excluded` is catalogued in refusals.yaml).
7. E-F6-4 is now met in full (case half 50/50), not a limitation.

## Action texts (verbatim)

A: "Accept the X08 amendments to ADR 0065 (Amendment 7: 7-1 to 7-12, D1 carried index, R2, X08-F3, sheet S-1 to S-3) and ADR 0064 (64-a to 64-h, R8) as listed in docs/reviews/X08-review.md, with the seven notes on the card; insert them into the two ADRs on wp/X08 (docs-only commit), then push wp/X08 once for CI. The merge into main waits for its own card."

B: "Push wp/X08 once for CI now without changing the ADRs; the amendments come back on a later card before any merge."

C: "Do nothing now; nothing is pushed."

Default (no answer): C. Recommended: A.
