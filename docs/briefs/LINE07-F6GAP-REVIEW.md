# LINE07-F6GAP-REVIEW: B10, one independent review of wp/F6GAP (reviewer)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push, do not merge, do not edit code.
No em dashes. Write the review to `docs/reviews/F6GAP-review.md` in the f6gap worktree and commit that one path.

## Task

Review the whole of `wp/F6GAP` (worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, head
c5ec9ce6, merge candidate e23a708b) against its design: `git diff main...HEAD` (63 files, about +7700/-340; main is
907ca69d). This is row B10 of the second capability-contract trial (`docs/briefs/CAP-PILOT-2.md`, the row table near
line 69: "one `reviewer` over the whole branch; no open must-fix"). The build rows B1-B9 were judged MET by the
orchestrator at 08851961 and re-measured unchanged at e23a708b (`docs/CAP2_ACCEPTANCE.md`, "Re-measure at e23a708b").

## Design authority

- `docs/derivations/F6GAP-rulings.md` (on the branch): GAP-1 section 2, GAP-2 section 3, end measurement 4.4, the
  rulings A1-A5 (sections 11, 12 and later), assertions F6GAP.G1.1-12, G2.1-9.
- ADR 0064 Amendment 9 (GAP-1, Accepted, R-1126); ADR 0062 D2 and ADR 0065 count errata (G1.11).
- Non-goals (CAP-PILOT-2 section 2): no change to `phase/multiphase.py`, `phase/contract.py`,
  `application/v2_compiled_run.py`; no new tolerance; no case added, removed or re-registered. Check that the diff keeps
  these.
- Decisions: `docs/F6GAP_DECISIONS.md` (grep; do not read whole).

## Items held for this review (rule on each: accept, must-fix, or route to the design lane)

1. **F6GAP-6** (design lane flag): E2 holds at the material layer only; `units_v2` `amount_weighted` gives -0.0 on an
   empty slot with a negative per-phase value.
2. **F6GAP-7**: the certificate rows added at f28c99b8.
3. **E7-1** (engineer 7's finding, ruled by A4).
4. **F6GAP-MERGE-1**: the merge resolution at e23a708b (ADR 0059 Amendment 9 kept for F6GAP, CH07's renumbered 10;
   schema pattern `...|F6WO6|F6GAP|CH07)$`; test alternatives). Read `git show e23a708b --cc` for the conflict hunks.
5. **B9**: `codehealth diff --base main` is FAIL 160.30 -> 179.90 on five files (accepted F6GAP-B9 reasons;
   `phase_check.py` 8.0 -> 10.0). Judge whether each rise is justified or a must-fix.
6. Documentation anchors codehealth reports as drifted after the merge (`v2_compiled_run.py`, `model.py`,
   `phase_check.py` and others): in scope for the fix round or a later CH item?

## Focus

Residual/Jacobian consistency on the new `flash:PBETA` path, edge handling at beta 0 and 1, signed-zero semantics
(GAP-2, +0.0 vs -0.0), the F0 re-pin rows (13 rows, A2/A3) and whether each moved value has its named cause, whether the
G1/G2 tests would actually catch the failure they name (strict xfail S5), and fixture regenerations (F6GAP-10, -11).

## Report (200-300 words, plus the file)

`docs/reviews/F6GAP-review.md`: verdict (approve / approve with must-fix / reject), numbered must-fix items each with
`file:line` and the failing scenario, should-fix items, the ruling on items 1-6. The chat report: the verdict, the
must-fix count and titles, the commit SHA of the review file.
