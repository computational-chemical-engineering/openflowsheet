# LINE08-F7-WO10: a probe tank solved on the MEA, CO2, H2O group basis (the rest of E-F7-1)

Build lane, `opus-engineer`. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md` (stops, git, runs, cores). Worktree `.claude/worktrees/f7wo10`, branch
`wp/F7-WO10`, base e0a4d7f7f (TX's head; it does not move while you work). Do not spawn sub-agents yourself. Do not push.

**Budget.** 150k tokens planned, 300k hard stop; at most 45k of reading before the first code. At the stop commit what is complete, write in `docs/F7_DECISIONS.md` where you stopped, and end.
Register numbers R-1462 and R-1463 are yours if a decision belongs in `docs/decision-register.md`.

**Task.** E-F7-1 (ADR 0066 line 306; Q1.A10 and Q1.R7 in `docs/roadmap/foundation-rulings.md`) is met for declarations and the map only (`tests/f7/test_held_bases.py`). Solve the tank there:
a rigid, well-mixed volume whose contents are carried as the groups MEA, CO2 and H2O, with a **test-only** property method that takes group amounts, run in time through the ordinary compiler
and step loop, and compared with an answer that does not come from this code. Expected: test code only.

**The method.** Its components are the three groups; inside it true species are at chemical equilibrium, which is what makes a group basis differ from three renamed components. Proposed, for a closed
form: one compressible phase, an ideal gas of true species with one fast reaction that joins the groups, MEA + CO2 = MEACOOH (neutral; synthetic constants, said to be synthetic), so the extent is the root of one
quadratic. From G(T, P, n_groups) = the minimum over the extent: a group's potential is that of its free species; h, v and rho are per mole of groups and hold the reaction's heat and mole change; the
derivatives in T, P and n_g go through the extent. A single face class like `ActivityMethod` in `tests/f5/x08_methods.py` (its docstring lists what a face declares). Another method that is as consistent
and has a closed form is yours to choose; log it as a DECISION. The species set and content matrix of the layout must agree with the method (the nine species of `test_held_bases.SPECIES` are ionic; a set of
four neutral species over the same three groups is allowed, with the same group ids).

**Read, by range.** `tests/f7/tank_support.py` (`Medium` is the seam: components, masses, a fresh model, slots; `connection()` writes the `true` preset, you need the group one), `tests/f7/method_runs.py` whole,
`tests/f7/probes.py` 199 to 386 (`ProbeTank`), `tests/f7/test_held_bases.py` 47 to 145, `tests/f5/x08_methods.py` 1 to 222, `src/openflowsheet/material/layout.py` 290 to 312,
`src/openflowsheet/material/point_eval.py` 40 to 80, `docs/F7_DECISIONS.md` 204 to 262 (F7-WO2b: its decisions on the tank's rows, and the finding on an absent component).

**Facts.**
- No registered method evaluates a group basis; none may be registered here, and no admission, coverage or capability input changes.
- `ProbeTank` has its four rows (`n_hold`, `u_hold`, `energy_state`, `volume_state`) and the rows that give the outlet the contents' state; `outlet_n` divides by the total held. F7-WO3 to WO9 and TX have changed the step loop since: read
  the code, not the older notes, where they differ. FINDING F7-WO2b-1 (the column of an absent component) was repaired in F7-WO2c; hold it against your tank only if it fails.
- Molar masses of the groups come from `group_molar_masses`; mass and mole flows of a stream on this basis are those of the groups.
- **Premise to check first, before writing the method:** that `compile_units`, the material model and the step loop take a layout whose carried amounts are groups when the method's components are named as the groups.
  If a place in `src/` keys on the substream's species and refuses or misreads groups, that is a FINDING with `file:line` and the failing number.

**What not to do.** No change under `src/` unless the repair is a few lines, moves no pin, digest or steady result, and is a commit of its own with its reason; a larger one is a stop with numbers. No special case for groups in the
compiler or the kernel. No widened tolerance. Do not touch `docs/LINE08_*`: the orchestrator keeps them.

**Acceptance.**
1. The method alone: h, v, rho and ln phi against an independent evaluation (the true species' mixture at the extent found by bisection, or `mpmath`), 1e-12 relative; its T, P and n derivatives against Richardson differences, 1e-7;
   Gibbs-Duhem and Gibbs-Helmholtz, 1e-10. Control: with the extent frozen in the derivatives, the check fails.
2. The compiled problem's differential states are exactly the three group amounts and one energy; no species, no extent. M is 1.0 on the map and 0 elsewhere. The Jacobian against differences, 1e-6 relative.
3. In time: a constant feed whose CO2 fraction differs from the contents', a duty, and the outlet closed or a prescribed flow (your choice, said). The held amounts and the energy against their own closed form, and at three or more times
   T, P and the extent against a solution of "V and U and N_g given" made outside the library (no import from `openflowsheet`), at the step loop's own error with the order seen under refinement: give the errors at two or three step lengths or rtol.
4. **The reaction is felt and is no balance term:** the same run with the reaction off (K = 0) gives other T and P by far more than the error (numbers), with the same N_g(t). The heat of reaction enters through U = H - P V only.
5. The run's certificate, if the probe route has one: its verdict. If a probe cannot have one, say so with the `file:line`.
6. `tests/f7` whole, `tests/tx` files that import what you changed, F0 (`scripts/corpus_identity.py --check`), whole-tree ruff and ruff format, mypy, `codehealth diff --base e0a4d7f7f --head HEAD`.
   Split the test files over the two light slots and run them side by side (`~/.cache/line07/light.sh`, one file per process); no single run of your own check should need more than about a minute.

**Records.** A part "F7-WO10" in `docs/F7_DECISIONS.md` (acceptance, DECISIONs, FINDINGs), and the row of E-F7-1 in its exit table (line 822): `met` only if points 1 to 4 hold, else `partly` with what is open. Correct the docstring of
`test_held_bases.py`, which says that no such tank is solved.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1. The commit hook needs that PATH too. Commit messages name F7-WO10.

**Report (200 to 300 words):** each acceptance number, DECISIONs, findings, what was not run.
