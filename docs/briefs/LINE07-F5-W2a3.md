# LINE07-F5-W2a3 (W2): native opened-point determinism (ruling R1, R2); TP n = z at one slot

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (every W2 agent so far ran to 190-265k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 9bd65d5c). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## The ruling you implement

`docs/F5_DECISIONS.md` section `## F5-W2a3 ruling (restart)` (design lane, 9bd65d5c). Read it whole; it is short and
binding. No restart of the fixed-set solve. Its defaults stand (the orchestrator accepted them): a disagreeing settle
is ignored and check (2) reports it; TP at π = 1 sets n = z bitwise in its own DECISION commit; R2 goes into ADR 0064
D4 at acceptance (not in this work order).

## Facts (orchestrator battery at 06ba07ce, `~/.cache/line07/x08-w2a2.log`)

3928 passed, 28 skipped, 1 xfailed (X08.A6 `_A6_MISS`, `tests/f5/test_flash_cgt1.py:166-175`), 0 failed; slice_e2e
8/8; F0 PASS; registry, records index, coverage matrix, ruff clean. The miss: MG-VLLE PH point 1/3, x_A
0.14835589556232934 forward vs ...942 reversed. Native run certificate FAILED on `state_point.turbine#in` (1 output)
and `turbine#isen` (2 outputs), last bit (F5_DECISIONS.md about 515-534). Re-solve path: `material/model.py` about
630-645 (`solve_set` from the opening's slots). TP one slot: n = 100.00000000000004 for z = 100 (`_newton`'s
`feasible`, `phase/multiphase.py:341`).

## Task (one commit each, `F5-W2a3: ...`, DECISIONs F5-W2a3-n in `docs/F5_DECISIONS.md`)

1. **R1.** The `reverse_trials` flag goes through `_test` and `tangent_plane` to `run_trials`, which evaluates its job
   list reversed under the flag and returns outcomes and records in job-list order. Delete `_starts_of`. Prove the
   forward path a byte no-op (forward results bitwise equal before/after on the five X08 fixtures).
2. **R2.** `MaterialModel.settle(point, inputs)` and its call in `_Run.converged`, exactly as the ruling states.
3. **n = z** at TP, π = 1, separate DECISION commit; C = 1 legacy bytes unchanged.
4. Fix D7's "pure function" docstring as the ruling's "Not established" says.

## Acceptance (judged on these alone: the ruling's A1 to A4)

- A1: `_A6_MISS` dropped; the five fixtures give identical labels and bitwise-permuted states; Q4.A2's scan holds. On
  a miss: record the first differing `tangent_plane` outcomes, keep the strict xfail, stop task 1 and continue 2-4.
- A2: on `test_q9_route`'s run every `state_point.*` difference is 0.0 with equal signatures; no check FAILED; the
  unsupported set equals 706a2fca's (list it in the test). Model test (PR-VLLE drum, Q9 PS): open at A then settle at
  B equals a fresh open at B bitwise; exactly one flash per point per settle (counted).
- A3: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass; `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS; ruff clean. No served digest moves; any moved pin registered in the same
  commit.
- A4: `git diff 9bd65d5c -- src/openflowsheet/verify/` empty.

## Report (200 to 300 words)

Commits; A1 to A4 each with its number (A1's ulp difference, A2's max |difference| and flash count, battery counts);
settle's cost on the Q9 run (seconds); what is left. Next work order (not yours): F5-W2a4, Q4.A7-A11 and Q5.A10 (a).
