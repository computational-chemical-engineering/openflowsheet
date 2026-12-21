# LINE07-CH07-M1FIX: clear M1's layer violation and re-take the identity commit (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` ("Code health", git rules). Do not spawn sub-agents yourself. Do not push.
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, head 802aa1d3, WO base
baf38471. Plan: `docs/design/CH07-split-plan.md` sections 2, 4.1, 5, 6. Read `docs/CH07_DECISIONS.md` from
"## CH07-M1" to its end first, then the orchestrator's judgment `CH07-M1-JUDGED` appended after it.

## Judgment of M1 (orchestrator, 2026-12-20 01:05Z): partly met

Met: G4 F0 PASS M1..M9; G6 module-set debt 560.9 -> 300.2 (<= 330), functions under 4.1's ceilings; G7 clean; G8 one
baseline flag; G10 clean; G12 (b) only `/model_version`; (a') rises 16.0 <= 0.2 x 276.7; (a'') cognitive 931 -> 837.
Bitwise: 97,887 recorded calls, 0 differ. Missed: **G9** 103 > 102 and **G6 DIFF FAIL** (both DECISION CH07-M1-2:
`phase.pure_saturation -> registry.tokens`); G3a/G3b not run; G5 not clean (load flag from the concurrent chain).

Rulings (orchestrator, reversible, logged as CH07-M1-RULE-1..3):
1. **M1-2: neither keep nor revert.** The split stays; the new edge goes. A duplicate of an existing violation is still a
   rise. `pure_saturation` must not import `registry.tokens` (or any layer above `phase`): it signals "absent" with a
   module-local value or exception (no `Coded`), and multiphase, which already owns that import, builds the
   `saturation_absent` `Coded` at the boundary with the same fields and message as today. No numeric change; same
   call order. Target: arch 102, 1 cycle, 11 edges; `codehealth diff` PASS.
2. **G1 reading (FINDING CH07-M1-G1).** Removing every tier, as section 6 prescribes, makes `config` fail by
   construction. G1 is judged on the static checks other than `config`, all ok, with `literals` ok except the two
   `COMPILER_MODULES` entries plan 2.3 mandates (named in the report). Any other failing check is a miss.
3. **G5 (FINDING CH07-M1-G5).** Extend `scripts/ch07/counts_equal.py`'s mask to the `log` path field only, and accept
   `structural_sha256` only when passed with `--moved` (it follows `model_version`, G12). Add a self-test for each.
   `flags` is not masked: G5 is re-run when no suite runs on the host (below), and a `load` flag then is a miss.

## Task

1. Ruling 1, in `phase/pure_saturation.py` and `phase/multiphase.py` only (plus the tests that patch the moved seam,
   if any, by name). Targeted tests on the touched files; F0; the 97,887-call bitwise comparison as before.
2. Ruling 3, with its self-test.
3. Re-take the identity commit (section 5 (a)-(d), (f)) at the new head; G12 (a)(b); new `COMPILER_SHA256_PIN`.
4. G1 (per ruling 2), G4, G6, G7, G8, G9, G10, (a'), (a''). Do **not** run G3a, G3b or G5 while
   `~/.cache/line07/ch07/quiet-done` is missing (the full-suite baseline holds the host until about 04:30Z); if it
   exists when you reach this step, run G3a, then G3b, then G5, one at a time (commands in
   `~/.cache/line07/ch07/quiet_chain.sh`, in this worktree, via `.claude/skills/line07/run.sh` with
   run_in_background). Standing sets: G3a 4628 passed 0 failed, G3b 309 passed 0 failed (any failing id is new).
   If it is still missing, stop after step 4 and say so; the orchestrator runs G3a, G3b and G5.

## STOP

A cycle that ruling 1 cannot avoid without an edit outside those two files; any numeric or count difference; any
differing leaf other than `/model_version`. Commit what is complete, write the STOP in `docs/CH07_DECISIONS.md`, report.
At about 130k context: commit, write the stop point, end.

## Report (200-300 words)

Commits; arch line; `codehealth diff` verdict and the `debt flow` and `shape` lines; module-set debt; G1 checks; G4,
G7, G8, G10, G12 lines; new pin 8 chars; G3a/G3b/G5 if run; any DECISION or STOP; context used.
