# LINE07-CH07-M1: `phase/multiphase.py`, the fixed-set kernel (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` (read "Code health" and the git rules). Do not spawn sub-agents yourself. Do
not push.

## Task

Carry out work order M1 of the CH07 split plan exactly as written: `docs/design/CH07-split-plan.md` on `wp/CH07`,
section 4.1 (the design), section 2 (constraints: bitwise behaviour, the gate's static rules, identity mechanics, the
seams of 2.4 that tests and the PERF harness patch, the numerical hazards of 2.5 and their rules, the performance rules
of 2.6), section 5 (the WO sequence, the commit trailer `Codehealth-Debt: <before> -> <after>`, the identity commit),
section 6 (gates). Read `docs/CH07_DECISIONS.md` first, including the WO-0 entries at its end. Work in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, **WO base `baf38471`** (main merged
in; the merge brought only `.codehealth/config.toml` `[diff] strict = true` and the codehealth pin 73465f0, no code).

## Facts established

- WO-0's baselines (entry `BASELINE CH07-WO0` and the orchestrator's rulings after it): F0 PASS M1..M9; arch 102, 1
  cycle, 11 edges; patch_noop 1 flag `tests/test_f8_platform_refs.py:245`; base counts in
  `~/.cache/line07/ch07/base-counts` (commit 851cac31; the code is identical at baf38471).
- `scripts/ch07/counts_equal.py` now masks run-to-run sample fields (DECISION CH07-WO0-MASK): pilot vs pilot PASS.
- G3 is split (DECISION CH07-WO0-G3SPLIT): G3a = the section 6 command without `tests/test_t07_v17_reference.py` and
  `tests/test_t07_w2d_noncanonical.py`; G3b = those two with `-p no:xdist --timeout=3600`. The exact commands are in
  `~/.cache/line07/ch07/quiet_chain.sh` (copy them; run them in this worktree).
- The quiet baselines for G3a, G3b and the full suite are running now (DECISION CH07-WO0-QUIET). **Do not run G3a or
  G3b before `~/.cache/line07/ch07/quiet-done` exists**; two concurrent suites made G3 hang at 97-98% before. Targeted
  tests (the files your step touches) are fine at any time. Your G3 standing set is the one `quiet-done` reports
  (failing ids in `~/.cache/line07/ch07-q-g3a.log` / `-g3b.log`, by `grep -a '^FAILED\|^ERROR'`).
- Anti-gaming (DECISION LINE07-CH-GAMING-1 in `docs/LINE07_DECISIONS.md` on main), in addition to G6: (a') in the
  `debt flow` line of `codehealth diff`, rises in files outside the module set stay at or below 0.2 x the module
  set's fall; (a'') report the `shape (touched, python)` line; the module-set cognitive total must not rise; an
  unchanged cognitive total while debt falls is relocation and the reviewer will weigh it. `[diff] strict = true` is
  on: no allow suppressions, no ignore markers, no `.codehealth/*` edits.

## Acceptance (judged on these alone; a miss is a miss)

G1, G3a, G3b, G4, G5, G6 (M1 <= 330 and the function ceilings of 4.1), G7, G8, G9, G10, G12 as section 6 states, with
the identity commit of section 5 ((a) to (d), (f)); (a') and (a'') above. Thread pins and `PYTHONPATH=src` on every
local run. Tools by absolute path from the main checkout as section 6 lists. Long runs via
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` with `run_in_background`.

## STOP (commit what is complete, write the stop in `docs/CH07_DECISIONS.md`, report)

Any differing leaf other than `/model_version` in G12 (b); any count difference in G5; a new failing id in G3a/G3b;
a needed edit outside the files of 4.1 (other than tests' pins the identity commit names); a reading of 4.1 that the
plan does not settle and that would change numerics. At about 150k context: commit, write the stop point, end.

## Report (200-300 words)

Commits; module-set debt before -> after and each 4.1 function's debt; the `debt flow` and `shape` lines; G1 exit and
checks; G3a/G3b counts against the quiet set; G4, G5, G8, G9, G10 lines; G12 (a) line and (b) result; the new
`COMPILER_SHA256_PIN` 8 chars; any DECISION or STOP; context used.
