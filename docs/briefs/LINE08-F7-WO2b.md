# LINE08-F7-WO2b: the probe tank (E-F7-1, E-F7-2) and three open tests of WO4

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO8. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree
`.claude/worktrees/f7`, branch `wp/F7`. Do not spawn sub-agents yourself.

**Budget.** 200k tokens of context, of which at most 45k for reading before the first code. Read the ranges below, not whole files; print one summary line per run. At the cap commit what is
complete, write in `docs/F7_DECISIONS.md` where you stopped, and end.

**Task,** in this order, each its own commit. Expected: test code only.
1. **FINDING LINE08-F7-WO4-GAPS.** Three mutations pass WO4's 85 tests. Write a test that fails for each: (a) `material/opening.py`, `seeded`: the cap `0.5 * np.array(...)` replaced by `5.0 *` (a largest slot that holds
   less of a component than the seed asks: at most half of it moves, no amount is negative, the total stays exact); (b) `dynamic/watch.py`, `phase_watches`: `holds=stable` replaced by `holds=True`, for an untracked slot with a witness;
   (c) the same function: `holds=not found.iota` replaced by `holds=True`, for one component past its boundary.
2. **The probe tank** in `tests/f7/probes.py`: a rigid, well-mixed volume with one inlet, one outlet, heat input Q, on `cubic.pr-v1`; exactly the four rows of `docs/design/F7-refresh.md` section 3.1's table (`n_hold[i]`, `u_hold`,
   `energy_state`, `volume_state`), with the outlet's state that of the contents. A steady variant beside it with the same row ids for the shared rows.
3. **E-F7-2.** The tank's dynamic residual at x' = +0.0, evaluated at the *steady variant's* solution, equals the steady variant's residual on every shared row, bit for bit. Also: the re-initialisation (holdups given, the rest solved) returns the
   state it started from.
4. **E-F7-1** (Q1.A10, `docs/roadmap/foundation-rulings.md` lines 200, 201; Q1.R7, lines 59 to 62): MEA, CO2, H2O as groups give three group holdups and one energy holdup, no species; with `probe.partition` its classes, not the parent; with
   `probe.moments` the moments 0 and 2.

**Read.** `docs/design/F7-refresh.md` 171 to 202 (3.1) and 417 to 425 (3.5, scales); `docs/F7_DECISIONS.md` "For WO2b" (two places) and F7-WO4-1 to -5; `tests/f7/probes.py` (`ProbeVessel` is the pattern), `tests/f7/edge_states.py`,
`tests/f7/test_phase_volumes.py` (how the volume rows are read); `src/openflowsheet/units_v2/holdups.py` lines 63 to 175; `tests/test_f2_probes.py` lines 55 to 110 and 368 to 400 (the definitions of the probe kinds).

**Facts.**
- WO1, WO2a and WO4 are judged PASS. Phase volumes fill themselves for a point with amounts `("holdup", <cv>)`.
- **Premise to check first for part 4:** the group basis of MEA, CO2 and H2O and the `probe.*` kinds exist as definitions; no registered property method carries that basis, and `units_v2/compile.py` has no word about groups or attributes. So this part is probably not a
  solved tank. Then test it where it can be tested: the holdup columns a volume on such a substream declares, their ids, kinds and scales, `unit_problem` and `lowered_map` on them, and one control per rule (a species column, a parent beside its classes). Say in the decisions
  file which half of Q1.A10 that leaves open. Do not widen the compiler and do not write a property method for it.
- An owned P needs a lower bound above 0: a one-component flash at a trial P < 0 ends in an untyped `ValueError` (FINDING F7-WO4-5). If the unit manifest has no way to state a bound, that is a finding with its `file:line`; bound the probe's start instead.
- `docs/F7_DECISIONS.md` has the environment of the identity comparison, not needed if no source file changes.

**What not to do.** No `dynamic/` module, no unit in `std/`, no change of the compiler or of a steady contribution. A defect you find in `src/` that blocks the exit is a stop with numbers, unless the repair is one line and moves no pin.

**Acceptance.**
1. Each of the three mutations fails at least one new test; name the test.
2. E-F7-2: 0 differing bits on the shared rows at C = 1 and C = 3, one and two phases. Control: a residual that adds `V - V` in another order, or an accumulation of 1e-300, shows that the comparison sees a bit.
3. The tank's Jacobian against central differences, <= 1e-6 relative with the measured floor quoted; M's entries exactly 1.0 on the map and 0 elsewhere.
4. Closure at the solution, from an independent calculation: sum of n_p v_p = V and U = H - P V with values taken from a fresh flash, 1e-10 relative.
5. E-F7-1 as far as the premise check allows, with what is left open stated.
6. `tests/f7`, `tests/f6/test_structure_v2.py` (no pin moved), F0 (`scripts/corpus_identity.py --check`), whole-tree ruff, mypy, `codehealth diff`.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, all three of `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1, at most 3 cores.
Decisions go into `docs/F7_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, DECISIONs, findings, what was not run, what WO3 and WO6a need to know about the tank.
