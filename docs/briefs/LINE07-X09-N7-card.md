# LINE07: X09 reactor box, N7 card (sent to hub as DECISION-REQUEST 2026-12-17)

Card id: `ofs-line07-x09-n7`. Trigger: X09-WO5 (wp/X09 c30df860) selected no box; X09 registration §6 (line 155):
"else neither: v3 stays and N7 goes to the user (R-315's rule; no further narrowing without the user)".

## Facts for the card

- Candidates: W1 = V5 with T_in 573.15 to 773.15 K, W2 = V5 with T_in 643.15 to 733.15 K, 21 points each, two full
  runs each. W1 19/21 and W2 20/21 points ended `ok` in both runs (`benchmarks/x09/reactor-box.json`, summary
  `selected_box: none`).
- The three refusals are hot-side points at stage `certificate`: W1-10 (773.15 K, 9 MPa, H2/N2 3.5, 3.5 % inerts),
  W1-20 (773.15 K face), W2-14 (733.15 K, 11 MPa). KPI drift 1.08e-3 to 1.13e-3 against a threshold of 1e-3; the
  passing points reach up to 9.93e-4. The threshold is not relaxed (repo rule: no relaxed checks).
- At those three inlets the v3-direct start (S1) and the cold march both pass. The cold face, which the new start
  strategy was designed for, passes at all 9 W1 points.
- Every other gate met: R2 (defect 2.11e-8), R3 21/21, DG0 21/21 bitwise, R4 61/61 bitwise, R6, DG1 1.21e-7 over 36
  inlets, DG2. One box job takes about 40 min (2231 s).
- The engineer's options (X09_DECISIONS X09-WO5-2): fall back to S1 where the new start's certificate fails, or
  trigger round 2 after the continuation start; or accept none.

## Action texts (verbatim)

A (recommendation): "X09 gets one more hot-side start round: the design lane picks one fix (fall back to the v3-direct
start S1 where the continuation start fails its certificate, or a round-2 trigger after the continuation start), one
work order implements it, and the reactor box job runs again (two full runs); W1 or W2 is selected by the unchanged
section 6 rule, else X09 closes as in B."

B: "X09 closes with no wider reactor box: v3's domain (V5) stays the shipped reactor domain, child_cont.py and its
CHILD_SCRIPTS entry leave the package, the box record stays as evidence, and the rest of X09 (PR liquid regime,
pure-ammonia flash) goes on to review and merge."

Reason for A: the miss is narrow (three points, 8 to 13 % over the drift threshold) and S1 already passes at all three,
so one round (design pass, one work order, about 40 min of runs) is likely to select W1. Against A: about half a day of
wall clock, and the hot side sits near the threshold even where it passes, so the result is not certain.
