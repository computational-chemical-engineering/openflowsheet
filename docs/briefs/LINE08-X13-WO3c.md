# LINE08-X13-WO3c: the kernel's states at a phase boundary (rulings of D08-X13-R4)

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO4. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree
`.claude/worktrees/x13`, branch `wp/X13` (wp/D08-X13 747a0b057 is merged in). Do not spawn sub-agents yourself.

**Budget.** 300k tokens of context planned, hard stop at 350k; at most 60k for reading before the first code. Read ranges, print one summary line per run. At the stop commit what is
complete, write in `docs/X13_DECISIONS.md` where you stopped, and end.

**Task.** Bring `src/openflowsheet/reaction/` to the amended sections 2.4 and 2.5 of `docs/derivations/X13-spec.md`, so that set S8 (section 6.6) passes. One commit per group:
1. **Wrong state first.** `enthalpy.run`: a T that Newton no longer moves is a result only if |H_dot - H| <= 1e-9 RT n_tot; else the joint system is started from that state (2.5, rule (ii) of the path). Today row N1 comes back with a residual
   of 1.3e-3, 1.7e-3 and 2.6e-3 W from the starts 205, 480 and 990 K (up to 1.05e-6 of RT n_tot). Write the test on the residual itself, not through the sweeps' judge, and see it fail before the change.
2. **The joint system** (`enthalpy._joint`, `_between`, `controls.bracket_slack`): the stop on sigma, the retry with no slot added, the slack of 1e-5 T, and up to six typed solves survived in the search.
3. **The descent** (`descent._merge`, `_newton`, `_damped`, `slots.merged`): forget `_convex` when a slot leaves; spare the newly opened slot for two steps; after a restoration a step is cut to 1/m and not refused.
4. **Slots below tau_beta** (`equilibrium._judge`, `_restore`, `_open`, `slots.find_witness`): the witness left unopened, its mark `near_threshold`, one reopening after 4 (d), 400 steps for the whole solve.
The spec's text decides, not this list. Where the text and the reference kernel differ, stop and report the state and both numbers.

**Read.** `git diff e0464c50f 747a0b057 -- docs/derivations/X13-spec.md docs/derivations/scripts/x13_kernel.py` (the whole change, spec and reference). Section 13.4 of the spec names the cause of each item. The docstring, `STATES` and `problems` of
`docs/derivations/scripts/x13_boundary.py`. `docs/X13_DECISIONS.md`, the entries of WO3a. Your package: `enthalpy.py`, `equilibrium.py`, `descent.py`, `slots.py`, `controls.py`; `tests/x13/x13_support.py` (`solver`, `at_enthalpy`).

**Facts.**
- S8 against the present build: 16 of 24 rows fail. At (h, P), from three starts: J1, J2, J3, J5, N2 always typed, J4 typed from two; J6 and N3 return a right state.
- The reference kernel, repeated by the orchestrator: S8 OK with its controls; own seeds h 9101 and t 9102, 2002 solves, 0 wrong, 0 typed; all sweeps OK.
- The solver interface of S8 has two additions: a fifth argument at (h, P) is followed by the start in K, and the function may return `near_threshold` as a fourth value. Extend `x13_support`, so that B5 is checked on the build and not skipped.
- `cubic.pr-v1` takes 2 ms per `evaluate`; that is WO2c's to fix.

**Rejected, do not try again.** A bound on tm* (row D1 is right at -7.2e-7); weighing the whole of Delta ln n by a slot's share (a composition error of 100 % would pass); a longer wait after a restoration (2000 steps do not end); a slack of 1e-9 T.

**Rules of the task.** No change to the spec, the reference scripts, a registered value or a tolerance. No edit under `phase/`, `material/`, `units_v2/`, `dynamic/` or of a property method. A failure is typed, no silent fallback. The derivatives (`response.py`) must
describe the state that is returned: where a phase is left unopened, they are those of the state without it.

**Acceptance.**
1. `x13_boundary.py --check --solver <module:function>`: 24 states OK, B5 included. In the test suite as well.
2. The test of item 1 on N1 to N3 and J1 to J6, three starts each: residual <= 1e-9 RT n_tot, or for a state with an unopened phase the bound that 2.5 gives (quote it).
3. The seven controls of the reference, each set in the build, each failing at its named row. A control that does not fail in the build is reported, not removed.
4. `x13_sweeps.py --check --solver`: S1 to S6, H1, H2, 0 failures, 0 witnesses, at most 60 steps; `tests/x13` passes, the derivative tests included.
5. Hold-out: `x13_boundary.py --holdout h 8101 1500 --solver` and `t 8102 1500`: 0 wrong. Every typed exit listed, compared with the reference kernel at the same state. Typed is allowed only where the spec's limits name it.
6. Median and largest time of H1 and H2 before and after, same core. A number, not a gate.
7. `tests/f6/test_structure_v2.py`, F0 (`scripts/corpus_identity.py --check`), whole-tree ruff, mypy on the package, `codehealth diff` without an unexplained rise.

**Records.** `docs/X13_DECISIONS.md`: this order's decisions, and X13-Q8, -CYCLE, -SLACK, -SATURATION, -ENDLESS closed with a pointer to 13.4. `docs/decision-register.md`: R-1148, the rule for a phase below tau_beta and the stop on sigma, with the rejected
alternatives above.

The orchestrator repeats 1, 2 and 5 with other seeds and with its own check of the energy balance.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1, every run through `~/.cache/line07/light.sh`. Any script that clones or changes directory:
`set -euo pipefail`, and check the path before a commit; faults only in scratch copies.
**Report (200 to 300 words):** each acceptance number, times, DECISIONs, what was not run, what WO3b needs to know.
