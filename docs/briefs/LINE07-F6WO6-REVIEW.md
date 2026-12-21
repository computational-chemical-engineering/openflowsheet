# LINE07-F6WO6-REVIEW: the one reviewer pass over the capability trial (A8)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Advice and rulings only: no
code edits. Commit your review as `docs/reviews/F6WO6-review.md` on `wp/F6WO6` (worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo6`), named path only.

## What to review

`git diff 9909ea50..1ce91f84` on wp/F6WO6 (merge b9386da4 brought docs only). Against: ADR 0065 D17 and its exits
E-F6-5, -6, -20, -21; the Proposed Amendment 10 and assertions 1-18 in `docs/derivations/F6WO6-S1-ruling.md`
(f4086100); the outcome brief `docs/briefs/CAP-PILOT-F6WO6.md` (A1-A9). Read `docs/F6WO6_CHECKPOINT.md` (rulings S1,
S2, S3) and `docs/F6WO6_DECISIONS.md` (F6WO6-1..12) first.

## The orchestrator's integrated judgment (2026-12-20), for you to test, not to accept

A1 NOT MET (4 of 9 equivalent; 5 std legs refused typed, kept in the denominator by the S3 ruling); A2 1 of 9 (TH-V1;
Wilson refused `anchor_unavailable`); A3, A4 met; A5 F0 PASS; A6 met except `scripts/msg_identity_gate.py` not run
after the catalogue move b8a37e73 -> 4e0a590c (8154a173), and 5 of 50 generators not runnable here (inputs untouched);
A7 DIFF FAIL, 5 new `repo-layers` edges from `units_v2/adapter_v1.py`, debt 5.00 -> 5.00.

## Questions batched to you (design lane), each needs a ruling with a one-line reason

1. GAP-1 βP point on a delegating method (`material/model.py:1719`), GAP-2 PS flash refusing a zero-amount component
   (`phase/flash.py:467`), GAP-3 `initializer:cycle` (F6-WO5), GAP-4 GP-M2's legacy leg refused
   `isentropic_state_two_phase(M)` (S11.A81): for each, a std defect to fix in 0.7 (where, which lane), or a legitimate
   refusal; for GAP-4, whether "both legs refuse with these codes" is the same verdict under D17's relation.
2. F6WO6-2: `unit_coordinate_unsupported`'s catalogued text reads the other direction; fix (an identity move) or a new
   code.
3. F6WO6-7 (phase-selecting point), -9 (adapter declaration ids; refuses units with property blocks), -10 (parity
   reading; matrix-triple part fails rather than claiming parity), -11 (`wheel_data_check.F2_REFUSAL` string move).
4. A7: where `units_v2` sits in `repo-layers` (F8 DECISION CI1-1); whether the five edges are a layering defect to
   fix on the branch or a config question for the design lane.
5. `support_envelope.yaml` still says F6-WO6 "not built"; fixing it moves the T08 served digest: in this branch or
   after.

## Report (200-300 words) and the file

The file: must-fix (blocks merge), should-fix (fix round by a fresh engineer), rulings on 1-5. The report: counts of
each, the rulings in one line each, whether A1's miss should keep the branch from merging (your view; the user
decides), context used.
