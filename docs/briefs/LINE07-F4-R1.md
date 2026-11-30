# LINE07-F4-R1 (SL-09): reviewer pass on wp/F4 at the slice (F4-WO1, WO2, WO3, WO4a) and four rulings

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Review
only: write one review file and commit it; no other edit; no push; no LLM session or billed call. **Never use
`git stash`.** Budget about 200k context. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4`, branch `wp/F4`, HEAD 1e1242a2, base 64fa9c19
(`git log --oneline 64fa9c19..HEAD`). Specification: ADR `docs/adr/0063-F4-property-methods.md` (Accepted;
D1 to D7, Exit tests, Work orders); the slice note `docs/derivations/LINE07-slice.md` (§2 invariants, §3, §4 rows
SL-02, 05, 07, 08); the Q1/Q2 rulings `docs/roadmap/foundation-rulings.md`. Build log with every number and decision:
`docs/F4_DECISIONS.md` (F4-WO1-1 to F4-WO4a-6). Orchestrator's judgments: `docs/LINE07_DECISIONS.md` (2026-11-30
entries SL-02, SL-05, SL-07, SL-08). FB-04: `git show wp/F5:docs/derivations/FB04-registration.md`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## The question

Does `wp/F4` implement ADR 0063's slice part faithfully, keep every legacy value and identity bitwise, and give
the later slice work (F5-S1, F6-S1, the FB-04 turbine) a correct material model? Spot-run what you doubt. Judge in
particular: the bitwise claims (606 floats; 13959 floats at solved states; the O-1 residuals), the Jacobian check,
the registry and catalogue moves, and whether any test passes without testing.

## Rulings required (each: adopt the build's reading, or change the code, or amend the ADR with the clause text)

1. F4-WO2-1: ADR 0063 D2 vs M2 (i) on `state_definition`, `phases`, `flashes` (D2's values were taken).
2. The s05 water record has no InChIKey, so D2's iapws95 rule (ADR 0063:52) refuses the record FB-04 registered;
   tests use l01's H2O. Options: amend D2's identification rule; add the key to s05 (data change; identity risk:
   measure whether any F0 set or replay record hashes it); move FB-04 to l01 (its h values shift by a constant).
3. F4-WO3-3: wilson-ig-v2's T box [300, 400] K excludes T° = 298.15 K, so s10 components are refused an `ig`
   anchor; may an `ig` anchor from a method's ideal-gas part skip the declared box?
4. F4-WO4a-6: the record's molar mass 0.01801528 vs IAPWS 0.018015268 (7e-7 relative): which one FB-04's h per kg
   and W use, and whether S-2's tolerances survive it.

## Deliverable

`docs/reviews/F4-slice-review.md`: findings F-n (must-fix / should-fix / note, `file:line`, the fix); rulings 1 to 4;
closing line "F4's slice part ready for the milestone: yes / yes after must-fixes / no". Commit only that file on
`wp/F4`, message `F4: slice review (reviewer, SL-09)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
