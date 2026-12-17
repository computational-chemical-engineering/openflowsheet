# LINE07-F6-W4b3d (W2): the rest of D8 that the lagging-amount question does not block; E-F6-9 on `std.*`

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

F6-W4b3c (wp/X08 39f6bcd7..1de138c3) built the architect's ruling (`docs/F6_DECISIONS.md` `## F6-W4b3b ruling`,
1128-1225): `CompiledProblem.reopen`, R2, R3, step 4, `V2Problem.reopen`. On Q1.A9 (b) the label count is 0 at every
call site, but the warm start is singular (ESCALATION F6-W4b3c-Q1: a flowing inlet pinned by a specification, its
outlet's amounts still the root's `+0.0`, so the outlet ĥ column is empty) and the 1.3e7 J/kg floor does not hold on
any store we have (finding F6-W4b3c-F1). **Both are parked for the design lane** (DECISION LINE07-W4b3c-park,
`docs/LINE07_DECISIONS.md`); their tests stay strict xfail. **This order does the parts that question does not block**:
Q1.A9 (a), the restart refusal, the T_seed fallback (finding F6-W4b3b-F2), E-F6-9 on `std.feed`, `std.sink`,
`std.turbine`, and a measurement of Q1.A9 (c). Not yours: Q1.A9 (b)'s C3 and floor, W5b, X08-WO2.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 5a990e1d). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs. Edits: `units_v2/reactivation.py`, `application/v2_compiled_run.py`,
`material/model.py` (only for the T_seed point, default (ii)), `scripts/zero_flow_coverage.py`, `std/{feed,machines}.py`
only if E-F6-9 shows a declared kind or `t_seed` missing, test-only probes and tests under `tests/f6/`.
`phase/contract.py` (W4b3c's state is the ruling's), `verify/`, the v1 orchestrator and registered policies are read only.

## What is binding (read these lines only)

- `docs/F6_DECISIONS.md`: the ruling (1128-1225); `## F6-W4b3c` (grep; from about 1230): DECISIONs -1 to -3,
  finding F1, ESCALATION Q1, "Not done", the `phase_outlet` note.
- ADR 0065 D8 (`docs/adr/0065-F6-unit-model-framework.md` 258-270), D7 (235-256), E-F6-9 (502-504).
- `docs/roadmap/foundation-rulings.md`: Q1.R6 (52-58, its (2) is the fallback), Q1.A9 (189-194).
- `docs/derivations/F6-std-seed.md`: §4.1 (102-113), §4.2 (114-116), §4.8 (191-225), **§4.10 (231-244)**.
- `docs/F6_DECISIONS.md` `## F6-W4b1`: DECISION F6-W4b1-8 (the generator).

## Defaults (record each as DECISION F6-W4b3d-n)

- (i) Q1.A9 (a) on a test-only splitter probe (sheet §4.4: `SPL-h:<j>` copy rows, no form, `copy_inlet`), fraction
  0 -> 0.3 warm from the dormant root. If the probe's branch ĥ is never labelled (no form), say so: the assertion is
  then "ĥ bitwise the inlet's, count 0", not a re-seed.
- (ii) Q1.R6 (2): `Ḣ(T_seed, P, n)/ṁ` from a TP point under the side's method, built by the framework for the
  reactivation only (not compiled into the declaration, not moving `model_version`); `T_seed` per the port's `t_seed`.
  If the material model cannot evaluate a TP point outside a unit's declaration without a compiled-interface change,
  stop on this item: record it as a finding and refuse typed (as now).
- (iii) Q1.A9 (c): run it; if it fails on the lagging amount (`phase_outlet` dividing by ṁ = 0, W4b3c's note) or on a
  singular opening, record it under ESCALATION F6-W4b3c-Q1 with the numbers and keep it strict xfail. Do not design
  around the question.

## Task (one commit each, `F6-W4b3d: ...`)

1. Q1.A9 (a) (default (i)).
2. C4 of the W4b3b brief: `reactivation_seed_unavailable(<connection>)` on a probe whose outlet is released at a
   **restart** opening with no kind and no `t_seed`; un-xfail W4b3b's C4 test if it now holds.
3. The T_seed fallback (default (ii)).
4. E-F6-9 on `std.feed`, `std.sink`, `std.turbine` through `scripts/zero_flow_coverage.py`.
5. Q1.A9 (c) measured (default (iii)).

## Acceptance (judged on these alone)

- C1 (Q1.A9 (a)): ĥ at the opening(s) bitwise the inlet's; `LABEL_INPUTS.count` 0 by call site; `same_root` as a
  cold start. Report the attempts.
- C2: the restart refusal on its probe (report the opening at which it is raised).
- C3: the T_seed fallback on a probe outlet with no kind: the seeded ĥ bitwise `Ḣ(T_seed, P, n)/ṁ` at that point;
  count 0; or the stop of default (ii) recorded.
- C4 (E-F6-9): the generator's case count for the three units, 0 failures; forms selected exactly; block regular
  after the swap; dormant ĥ bitwise its label; count 0; the forms, kinds and `t_seed` reproduce §4.10's rows for feed,
  sink and the turbine (print them); a mutation (a dropped form or a wrong kind) names its failure.
- C5 (Q1.A9 (c)): the outcome and numbers, met or recorded under Q1 (default (iii)).
- C6: `git diff <start head> -- src/openflowsheet/verify/ src/openflowsheet/phase/contract.py` empty;
  `tests/f6/test_no_read*.py`, `test_zero_flow_swap.py`, `test_zero_flow_coverage.py`, `test_routed_compiled.py`,
  `test_reactivation*.py`, `test_fb04_verified.py` pass (strict xfails named); no served digest moves unless
  registered; a moved `compiler_sha256` or catalogue digest is stated. An edit to `src/openflowsheet/std/*.py` moves
  the built-in `registry_sha256` and FB-04's unit rows: register it as DECISION LINE07-W4b3c-repin did
  (`registry_builtin.py --write`; the `*_BEFORE_W4B3B` pattern in `tests/test_f8_v2_route.py`), in the same WO.
- C7: `ruff check .` and `ruff format --check .` clean (**before** the battery); then once, at the end, the battery
  through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w4b3d <cmd>` (copy
  `~/.cache/line07/x08-w4b3c.sh` to `x08-w4b3d.sh`; read run.sh's usage line): `tests/f4 tests/f5 tests/f6
  tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass; `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message
  catalogue's check and `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS. **Wait for
  the summary line and report it** (W4b3c ended before reading its battery).

## Report (200 to 300 words)

Commits; C1 to C6 with the numbers; C7's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b (`std.flash`, the rest of the seed; finding F6-W4b2b-F1).
