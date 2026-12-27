# LINE08-F7-WO6e: the route writes the drum's rows; an optional `tau_t`; the kind of an event's value

Build lane, `opus-engineer`. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs. Do not spawn sub-agents, do not push. **Budget:** 250k tokens planned, 300k hard stop; at most 60k for reading before the first code. Commit each finished part; at the hard stop write where you stopped and end.

**Read.** `docs/design/F7-rulings-R3.md` sections 2, 7 and 10 (row WO6e): it is the specification, the declaration and the table of rows included. `docs/design/F7-refresh.md` 3.7. `docs/F7_DECISIONS.md` parts F7-WO6b and F7-WO6d. `tests/f7/{drum_problem,drum_units,drum_runs}.py`; `application/v2_dynamic*.py`; how the steady flash does it: `V2Problem._routed` in `application/v2_compiled_run.py` (read, do not edit) and `RoutedPoint` in `units_v2/`. ADR 0066 Amendment 2 (B-1 to B-3) is Proposed: build on it.

**State.** F7-WO6d and F7-WO7a are merged here. The step loop is checked by the orchestrator against an own solution: the level loop at 1800 s, a step to 138 mol/s, a feed that ramps to 0, a located reversal and a flooded drum, all of second order at order 2. `RunState` takes the `RunProblem` and holds `outlets`, the outlet amounts by unit and port; the located reversal needs that mapping complete, so for C > 1 every component's outlet amount must be in it.

**Work, in this order, one commit each.**
1. Manifest members `separated_contents` and `default_from`, both optional, with their schema and their checks at admission (a name that does not exist, a kind that differs, a chain or a cycle of defaults: refused, typed). A manifest without them keeps its bytes.
2. `application/v2_separation.py`, one class with `rows(x)` and `pattern()`, and its use in `TimedProblem.residual`, `jacobian`, `pattern`. One evaluation of the point per call. The assignment of phases to outlets is held from an opening to the next. A shut valve gives a row with one entry, so its flow is +0.0.
3. `tests/f7/drum_units.py` declares the member; `tests/f7/drum_problem.py` is deleted, with its constant 3e-4 m3/mol.
4. `tau_t` with `default_from: tau_i`. An event's `value` from an output of another kind is refused `quantity_kind_mismatch` at the bind.
5. The catalogue text of `outlet_flow_reversal`: the run now ends at the reversal itself, not at the last state before it. Digests that follow are re-taken by their generators, in one commit with the pins of item 1 (`units_v2/manifest.py`: `compiler_sha256`, `BASE_MODEL_VERSION`, PERF-2). Method and proof as in F7-WO7a2, `docs/F7_DECISIONS.md`: under the old source hashes the certificates are equal. **`model_version` moves only by that hash; a certificate that differs is a stop.**

**Acceptance** (each new test fails without its change, shown in a scratch copy).
- C = 1: rows and Jacobian of the new class equal to those of `drum_problem.py` bit for bit at the states of the level-loop run; take the reference before item 3 deletes it.
- C = 5: events at 11.35218 and 62.15253 s (order 1), 11.15192 and 62.24489 s (order 2). Level loop at 1800 s: 9.81284 bar, level 0.493377, valve 0.679875. A step to 200 mol/s at 60 s, order 2, h = 5 s: valve fully open at 250.6946 s, flooded at 776.2649 s.
- A closed valve's flow is +0.0 exactly; the test that allowed rounding goes back to exact 0.
- Jacobian against differences within 1e-6, for C = 1 and C = 5, at two-phase, one-phase and shut-valve states.
- C = 5 with a feed that ramps to 0, and a reversal at C = 5: typed or passing, with their numbers. Neither has been run by anyone.
- Every steady manifest document byte-equal; 17 of 17 v2 cases equal under the old source hashes.
- After the last code commit, once, on a clean tree: the wide run with the file list of `~/.cache/line07/f7wo6d_gate.sh` plus your new files, tag `f7wo6e`: 0 failures, F0 PASS; `scripts/prepush.py --base 43116f197` in a clean worktree at the commit (known red: ledger rows, GC-19); ruff check, ruff format, mypy; `codehealth diff --base a33ace7bc --head HEAD`: no rise, or the reason.

**Machine.** No wide run before 20:30 local time on 2026-12-25, and then two others wait (`f7wo6d`, `f7wo7a`): `wide.sh` queues for you. `light.sh` for one core. Own temporary folder; faults only in scratch copies; a process stopped only by its own id; no commits while tests run; read a background job's result file yourself. Threads at 1. New default tests under 3 minutes together on one core.

Register numbers R-1285 to R-1289; decisions and measurements in `docs/F7_DECISIONS.md`, part F7-WO6e. **Report (200 to 300 words):** per item the numbers, stops, open findings, what TX and WO7b need to know.
