# Card ofs-line07-f6gap-m3-reading, replacement text (rulings A2, 2026-12-21; acting session OpenFlowsheet-TR09)

This text replaces version 1 of the open card (filed through hub 2026-12-21T02:45Z) under the same id. Why: version 1's
option A cites rulings A1 section 9.2, whose rule (iii) says "a substring or prefix match is never replaced". Amendment
A2 (`docs/derivations/F6GAP-rulings.md` section 10, wp/F6GAP commit `F6GAP: rulings A2 (S3)`) adds one prefix
replacement: the model_version label at the start of a plan id. The question, option B, the recommendation, `blocks` and
`due` are unchanged. The context and option A's action change. A signature on version 1 does not cover A2: if version 1
is signed before this text reaches the Desk, the card is asked again before wp/F6GAP merges.

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-f6gap-m3-reading --action "<text>"`, using
the action text exactly as below (without the "A (recommended): " marker).

Question (unchanged): OpenFlowsheet: may F0's M3 (the R0 structural projection, ADR 0080 D2.7, "kept exact" by OQ-3's
default) be judged by substitution when only an identity hash inside it moves, so that wp/F6GAP's 13-row identity re-pin
can merge?

Context: CAP-PILOT-2's ruled GAP-2 edit to thermo/wilson_ig_v2.py moves wilson-ig-v2's source-hash implementation_sha256 (fff6d9ebaea2 -> 5d3b7b9d70d8). F0 then fails 13 rows: M2 5, M3 5, M6 2, M9 1 (five s11-gp cases plus the provider sample and the file hash). With the old bytes served at the identity sites, F0 passes all 9 measures bitwise (ADR 0077 identity pin), so only identity moves. M2, M6 and M9 re-pin under ADR 0080 D4 as written. Inside R0, M3 holds the run's model_version in two forms: as a whole string, and as the label at the start of each execution-plan id, because the plan id is built from that label. The design lane (rulings A1 section 9.2, amended by A2 section 10) judges M3 the way M6 is judged under D4.4. The registered model_version is put back, and so is the registered label at the start of each plan id. R0 must then hash bitwise to the registered value, so every structural byte stays exact, the rest of each plan id included. The 0.7.0 notes will list the moved hash.

A (recommended): merge wp/F6GAP into main with the 13-row F0 re-pin (M3 judged by substitution per F6GAP rulings A1 section 9.2 as amended by A2 section 10) once its CI is green, and record the M3 reading for ADR 0080's next amendment

- label: Allow the M3 reading, re-pin merges
- detail: The 13-row re-pin merges with wp/F6GAP. ADR 0080 gets the reading, the plan-id label clause included, as a text amendment at its next revision.

B (unchanged): send GAP-2 back to the design lane for a placement that leaves wilson_ig_v2.py's bytes unchanged (option (a), the rule outside the hashed source), and drop the M3 re-pin from wp/F6GAP

- label: Keep M3 strictly exact
- detail: No re-pin of M3 rows; GAP-2's rule moves outside the hashed source.

Recommendation (unchanged, verbatim from version 1): A. The structural projection stays bit-exact under substitution; only a provenance hash moves, exactly as D4.3 already allows for M2 and M9; B splits GAP-2's rule from the provider it belongs to (against the ruling's R4 "one function").

Blocks (unchanged): only the merge of wp/F6GAP into main (the trial continues on the branch meanwhile). Due (unchanged):
none (before wp/F6GAP's merge, about 1-2 days).
