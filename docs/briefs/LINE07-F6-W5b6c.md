# LINE07-F6-W5b6c (W2): E-F6-4 mutation controls, E-F6-9 generated from `coverage.specifications`, CI wiring

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## F6-W5b6c` where
you stopped, end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200
to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

E-F6-4's case half stands at 15 of 50 admitted triples `VERIFIED` (W5b-6a, W5b-6b; the 35 misses traced in
`docs/F6_DECISIONS.md` `## F6-W5b6b`, to F5-WO2 and the design batch; not yours). This order builds what E-F6-4 and
E-F6-9 still need besides those cases. E-F6-9 today runs `scripts/zero_flow_coverage.py` on cases each test builds by
hand, with specification sets chosen per test, for all ten `std.*` units; `check_sheet` matches sheet §4.10's ten rows.
ADR 0065 E-F6-9 asks for the generator over "every specification set in its `coverage.specifications`", which the
manifests now carry (W5b-6a). CI runs `scripts/check.sh` (ruff, format, mypy, pytest); script checks reach CI as pytest
tests (`tests/f6/test_admission_sides.py:290` runs `coverage_matrix.run("check", ...)` on the probe registry).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 77c724e8). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. One other agent runs (design
lane, read-only on this worktree, writes on `main` only). At 77c724e8: battery `GATE f6-w5b6b registry=0 records=0
matrix=1 ... pytest=0 slice=0 f0=0` (matrix=1 = the 35 traced misses), 4837 passed, 28 skipped, 16 xfailed;
`compiler_sha256` ff426b42; registry ad21fbfe.
Edits: `scripts/zero_flow_coverage.py`, `scripts/coverage_matrix.py` (mutation hooks only if a test cannot reach them),
tests under `tests/f6/`, `tests/test_t05b_literal.py` (task 5 only), the battery script. Read only: `src/` entirely.

## What is binding (read these lines only)

- ADR 0065 D7 coverage sentence (`docs/adr/0065-F6-unit-model-framework.md` about 250), D16 "Coverage matrix" paragraph
  (402-411), E-F6-4 (495-496), E-F6-9 (502-505). Sheet `docs/derivations/F6-std-seed.md` §4.10 (231-244): the `pid`
  row stays out (std.pid is F6-WO7's; say so in the output, do not fake a row).
- `scripts/zero_flow_coverage.py` docstring (1-35), `judge` (263), `run` (321), `check_sheet` (176);
  `tests/f6/test_zero_flow_coverage.py` (the case builders per unit: 258, 352, 508, 608, 759).
- D16's T-form sentence: Amendment 6's review note (ADR 638-642) drops "F6-WO5 builds the T-form variants first";
  sheet §4.8 says "F6-WO5's T-form variant uses the same V̇ΔP row".

## Defaults (record each as DECISION F6-W5b6c-n)

- (i) E-F6-9 [gen]: a `--check` mode of `zero_flow_coverage.py` that, for every registered `std.*` unit, builds its
  case from its manifest's `coverage` (feed state from the W5b-6a bases file on a method the unit is VERIFIED on, or
  the sheet method where a test does so today: say which) and judges every dormancy pattern x every specification set
  in `coverage.specifications` (read "set" as the whole list unless D2's schema says each entry is a set: state the
  reading), plus `check_sheet`. One summary line, log in a file. Reuse the per-unit builders; move them out of the
  test into the script only if needed. Existing hand-built tests stay.
- (ii) CI: a pytest test that runs `zero_flow_coverage --check` on the built-in registry (must pass), and one that
  runs `coverage_matrix --check` on the built-in registry, **strict xfail** naming the open findings (F5-WO2,
  F6-W4b1-F2, F6-W5b6a-Q1/F2/F3, F6-W5b4b-F1, F6-W5b6b-Q1) so it flips when the matrix is clean. No skip, no
  exception list inside the script.
- (iii) Mutation controls (E-F6-4), each a test that `coverage_matrix --check` fails, naming the problem: one bases
  entry deleted; one refusal made untyped (`untyped()` exists; reach it on the built-in run, not only the probe
  registry); one named state removed from a bases entry. Use a temporary bases file or a monkeypatched loader;
  never edit the committed files.
- (iv) D16's T-form reading: log only, as DECISION: either the T-form variants are still owed (name which units and
  where the line plans them) or D16 and the sheet no longer ask for them (quote the lines). No build.

## Task (one commit each, `F6-W5b6c: ...`)

1. `zero_flow_coverage --check` (default (i)); 2. the two CI tests (default (ii)); 3. the three mutation controls
(default (iii)); 4. D16's T-form DECISION (default (iv)); 5. `tests/test_t05b_literal.py::test_b06_no_registered_policy_names_v2`
fails on wp/X08 (passes on `main`): F5 tests since F5-W2a4 (`tests/f5/test_fluid_roots.py:74` and one more) name
the v2 literal outside `F5_EXEMPT_TESTS`; add them with their keyword counts pinned, as the existing rows do (no
other change). Add `tests/test_t05b_literal.py` to the battery's pytest list.

## Acceptance (judged on these alone)

- C1 `zero_flow_coverage --check` PASS on the built-in registry: units x patterns x sets judged / infeasible / failed
  counts, §4.10's ten rows matched, `pid` stated out of scope.
- C2 the CI tests: zero-flow passing; the matrix test strict xfail with the findings named.
- C3 three mutation controls failing `--check` with the problem named.
- C4 the T-form DECISION with its quoted lines.
- C5 `test_b06` passes; `git diff 77c724e8 -- src/` empty; `compiler_sha256` ff426b42 and registry ad21fbfe unmoved; F0
  PASS.
- C6 `ruff check .` and `ruff format --check .` clean before the battery; then once, at the end: copy
  `~/.cache/line07/x08-w5b6b.sh` to `~/.cache/line07/x08-w5b6c.sh` (GATE tag `f6-w5b6c`, diff base 77c724e8, a
  `zeroflow=` field for `zero_flow_coverage --check`, `tests/test_t05b_literal.py` in the pytest list) and run it
  through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b6c <cmd>` in the background; wait
  for its notice; report the GATE line (`matrix=1` with the 35 misses unchanged), pytest counts, slice SUMMARY.

## Report (200 to 300 words)

Commits; C1-C6 with numbers; DECISIONs and findings; tokens used. Next (not yours): F5-WO2; the design batch's rulings.
