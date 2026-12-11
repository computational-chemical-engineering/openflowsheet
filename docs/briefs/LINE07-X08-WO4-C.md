# LINE07-X08-WO4-C (W2): Part B of the native-failure diagnostics (continues X08-WO4-B)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Never use `git stash`.** **Hard budget 150k context**: read by line range, never whole files; do not re-read
what this brief states. If you reach about 120k, commit what is complete, write where you stopped in
`docs/F6_DECISIONS.md` `## X08-WO4-C`, and end. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base 107e28ed (tree clean).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo4c-scratch/`. Nobody else works in the tree.

## Binding (read these only)

- `docs/briefs/LINE07-X08-WO4-B.md` on main: sections Facts, Rejected, Part B, Acceptance. This order **is** that
  Part B, with the changes below.
- `docs/reviews/X08-review.md` (worktree) lines 87-141: ruling 1 (Q0-Q3, the class map).
- `docs/F6_DECISIONS.md` (worktree) section `## X08-WO4-B` (the last section): X08-WO4-B's measurements, DECISIONs
  X08-WO4-B-1, -2, findings Q4, F-B1..F-B3.
- `tests/f5/test_boundary_diagnostics.py` (b5786862): the Part A test you convert; 45 passed, 55 strict xfailed,
  632 s.
- `phase/contract.py:293` (`AttemptRecord`), `:311` (`ContractResult`), `:790` (`problem.pattern()`);
  `phase/multiphase.py:237`, `:865` (uncoded root-absent `FlashError`s); `numerics/newton.py` `NewtonResult.blocked_by`.

## Orchestrator's ruling on X08-WO4-B-Q4 (DECISION LINE07-X08-WO4-Q4, revertible)

A vanishing outlet that ends `BOUND_BLOCKED` (MG-VB, MG-VB', PR-LB) is zero flow. Within ruling 1's fields: when an
attempt ends `BOUND_BLOCKED` and `NewtonResult.blocked_by` names phase-amount variables, `AttemptRecord.observations`
gets `amount:<point>:<label>` for each (ruling 1's key and meaning: a vanishing slot's amount at the decision), value
as computed. The test's class map reads: a terminal `BOUND_BLOCKED` attempt with at least one `amount:` observation
is zero flow; with none it is numerical. No new field, code or cause word; no controller change. Convert the three
Q4 strict xfails.

## Additions to Part B

1. **F-B2:** add `indicator_untracked` (ADR 0064 "New catalogue codes", lines 136-140 of
   `docs/adr/0064-F5-phase-equilibrium.md` on main) to `notices.yaml`, complete with prose, beside `root_absent`.
2. **F-B3:** both uncoded root-absent `FlashError`s (`multiphase.py:237`, `:865`) take the `root_absent` code as
   their message prefix (ruling 1 Q3).
3. **F-B1:** the `DomainError` from `problem.pattern()` at an attempt's start (`contract.py:790`) escapes
   `contract.solve`. First check what the public route (`run_v2_compiled`) returns for it (reproducer: PR-LB, feed
   T_bd - 1 K, drum T_bd + 2 K duty, `_feed_start`, as logged). If the public route already ends typed (a catalogued
   refusal, not `internal_error`), log it and add that case to the test. If not: end the attempt terminal in
   `contract.solve` with the `DomainError`'s message on the attempt's notes and its existing outcome vocabulary (no new
   outcome word); if that needs a new outcome or code, **STOP** and log it as X08-WO4-C-Q5.

## Acceptance (judged on these alone)

As X08-WO4-B C1-C5, with: C1 counts all 18 producible cells (the 2 MG root cells stay strict xfail, not producible);
C5 battery copied to `~/.cache/line07/x08-wo4c.sh` (tag `x08-wo4c`), run through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo4c bash ~/.cache/line07/x08-wo4c.sh` in the
background (about 2 h), one completion notice, no polling: GATE all 0 but `matrix=1`; pytest 0 failed; matrix
50/53 with exactly the three pr-c1 misses; slice 8/8; F0 PASS. Hash moves (`compiler_sha256` cfbfa5a5, message
catalogue) registered as DECISIONs with their cause; any certificate, R0, bundle, replay or served-digest move is a
STOP.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; hash moves old -> new; F-B1's outcome; DECISIONs; findings; tokens used.
