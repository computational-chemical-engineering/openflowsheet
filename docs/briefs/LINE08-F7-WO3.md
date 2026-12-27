# LINE08-F7-WO3: the three operators, structural index, and the near-singular test (E-F7-4)

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO8. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree
`.claude/worktrees/f7`, branch `wp/F7`. Do not spawn sub-agents, do not push.

**Budget.** 200k tokens of context, of which at most 40k for reading before the first code. Read the ranges below, not whole files; print one summary line per run. At the cap commit what is
complete, write in `docs/F7_DECISIONS.md` where you stopped, and end.

**Task.** Two new modules, no other source file:
1. `src/openflowsheet/dynamic/operators.py`: the *held* and the *step* operator of Amendment A-2 (ADR 0066) over one `phase.compiled_problem.CompiledProblem`, with its rows, columns, scales and pattern. Held: each differential row r becomes
   `x_c - x*_c`. Step: each differential row becomes `F_r(x) - (a x_c + psi_r)`, `a > 0`, `psi_r` given. The steady operator is the object itself. Residual and Jacobian describe one function.
2. `src/openflowsheet/dynamic/index.py`: (a) D7's matching of the algebraic rows A and columns Z on the *opening's* pattern: perfect, or refused `dae_index_unsupported(<unmatched rows>)`; cached per signature; (b) rcond1 of the scaled dg/dz (Q5.R11): limitation
   `dae_index_near_singular` below 1e-8, `near_threshold` for a ratio in [1/10, 10]; (c) A-6: steady_at_t0, whose F has no perfect matching or rcond1 below tau_idx, is refused `initial_state_undetermined(<columns>)`.

**Read.** ADR 0066 lines 165 to 177 (D7) and A-2, A-6 in Amendment 1; `docs/roadmap/foundation-rulings.md` lines 912 to 921 (Q5.R11) and 1004 to 1019 (Q5.A13); `docs/design/F7-refresh.md` line 600 and its neighbours;
`src/openflowsheet/phase/compiled_problem.py` (118 lines); the public functions of `src/openflowsheet/graph/matching.py` and of `src/openflowsheet/verify/regularity.py` (the rcond1 estimate of K04: **reuse it, do not write a second one**);
`tests/f7/tank_support.py`.

**Facts.**
- `spec.differential_map` holds `DifferentialPair`s; `units_v2/holdups.py`, `mass_entries` gives M. `TankCase` in `tests/f7/tank_support.py` compiles the probe tank and has `dynamic_residual`, `mass_matrix` and `hold`; `hold` reaches into `V2Problem`'s private rows: your held operator
  replaces it in that file.
- FINDING F7-WO2b-1: the Jacobian's column of a component absent from the contents is wrong (ruling pending, D08-F7-ABSENT). Test your Jacobians with every component present, and quote the finding. Do not repair it.
- The example of the design note's section 3.7 (the drum) is not built before WO6b. Test A-6 on the tank instead: a tank whose outlet flow nobody fixes is undetermined at steady state, and its error must name the held amount that is free. Register the drum's case as left for WO6b.
- The codes `dae_index_unsupported`, `dae_index_near_singular` and `initial_state_undetermined` may be missing from the catalogue (`src/openflowsheet/messages/catalogue/`). If adding them moves a pin beyond the catalogue's own, that is a stop with the list of pins.
- A finding of a singular column by name needs a rule: which columns are reported when rcond1 is below tau_idx though the matching is perfect. Choose one that is deterministic, state it, test it.

**What not to do.** No step loop, no integrator, no event location (WO6a). No change of the compiler, the contract, a steady path or a unit. No new tolerance.

**Acceptance.**
1. E-F7-4: Q5.A13 (a) to (f) at the registered values: rcond1 within 1e-9 relative, the limitation and the flag as registered, (f) refused naming the volume row; an index-1 probe accepted.
2. The held solve leaves every differential column bit-equal to its given value, at C = 1 and C = 3, one and two phases.
3. The step operator's Jacobian against central differences, <= 1e-6 relative, at order 1 and at order 3 (a and psi of BDF1 and BDF3 at a constant step); the measured floor quoted first. Controls: `a` dropped from the Jacobian fails; psi in the Jacobian fails.
4. For a step of 1 s from a steady state of the tank, the step operator's solution is that state, to the solver's tolerance; with a changed duty, the amounts and the energy close to 1e-12 of the throughput.
5. A-6: refused with the free column named; the same tank with its flow fixed is accepted.
6. The matching is run once per signature (count it), and again when the signature changes.
7. `tests/f7`, `tests/f6/test_structure_v2.py` (no pin moved), F0 (`scripts/corpus_identity.py --check`), whole-tree ruff, mypy, `codehealth diff` without an unexplained rise.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, all three of `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1, at most 3 cores.
Every script of yours that changes directory or clones stops at the first failure (`set -euo pipefail`); plant faults only in a scratch copy whose path you checked.
Decisions go into `docs/F7_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, DECISIONs, findings, what was not run, what WO5 and WO6a need to know.
