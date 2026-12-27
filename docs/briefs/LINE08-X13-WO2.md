# LINE08-X13-WO2: the reactive equilibrium kernel at (T, P)

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO4. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree
`.claude/worktrees/x13`, branch `wp/X13`. Do not spawn sub-agents yourself.

**Budget.** 250k tokens of context, of which at most 50k for reading before the first code. Read the ranges below, not whole files; print one summary line per run. At the cap commit what is
complete, write in `docs/X13_DECISIONS.md` where you stopped, and end.

**Task.** A production kernel that gives the equilibrium state of a set of species at given T, P and feed: phases and amounts of least G. It is `docs/derivations/X13-spec.md` sections 2.2 to 2.4,
2.6 and 2.7 (lines 80 to 276 and 327 to 344), row WO2 of section 9. Put it in a **new** package `src/openflowsheet/reaction/` (`equilibrium.py`, split by responsibility where code health asks).
It is not wired into any unit, service or schema.

**Read.** The spec's lines above; assertions A1 to A9, A26, A27, A31, A33 to A35 (lines 622 to 667); cases 6.1, 6.3, 6.5, 6.6 (lines 492 to 498, 513 to 553, 574 to 621). `docs/derivations/scripts/x13_kernel.py`
(1225 lines) is the oracle for the order of the steps: read a function when you build its counterpart. `x13_sweeps.py`'s docstring gives the interface under which your kernel is judged.
The property calls: how `src/openflowsheet/phase/flash.py` and `phase/stability.py` call a method. Use the registered method `cubic.pr-v1` with its analytic derivatives; the oracle's own
derivatives are not a pattern to copy.

**Facts.**
- The specification passed its sweeps: S1 to S6 with 0 failures and at most 44 steps. `x13_reference.py --check` (383 claims) and `x13_sweeps.py --check` (65 s) pass.
- **FINDING LINE08-X13-BUBBLE, yours to solve.** The oracle ends in the typed failure `newton` on a bubble point, from about 1e-7 below to 1e-6 above it in relative P:
  (a) N2, H2, NH3, H2O with feed 0.0018, 0.0157, 1.7637, 0.1977 mol/s at 302.0 K and 6035325.200289829 Pa; (b) Ar, NH3, H2O, CO2, CH4, CO, H2, N2 with feed 0, 1.1571, 0.1318, 0, 0, 0, 0.0027, 0.0066 at
  263.4 K and 5238753.1517924825 Pa. At -1e-6 it returns two phases with 5e-8 and 2e-8 mol/s in the small one; at +1e-5 one phase. There the two G agree within the resolution of 2.4 (ε_G).
  Rule (DECISION in the log, `docs/LINE08_DECISIONS.md`): when they agree so, return the state with fewer phases and mark it `near_threshold`. It must still pass the stability test within its tolerance;
  if it does not, that is a stop: report the numbers, do not widen a tolerance.
- The orchestrator's hold-out is `~/.cache/line07/d08x13own/hold.py` (its own seeds). It will be run on your kernel with new seeds.

**Rules of the task.** No change to the spec, the oracle, a registered value, or a sweep state. Tests of S7 go into your test files, not into `x13_sweeps.json`. No edit of `src/openflowsheet/phase/` or of
a property method; if a call you need is missing, log it as a finding and work around it in your package. Constants of 2.4 stay as they are (X13-Q7). No pin may move: nothing imports the package yet.
A failure is typed; no silent fallback.

**Acceptance.**
1. A1 to A9, A26, A27, A31, A34, A35 as tests with the registered tolerances and controls (A7: the kernel's part only).
2. A33: `x13_sweeps.py --check --solver <module:function>` on S1 to S6: 0 failures, 0 witnesses, 0 above, at most 60 steps.
3. S7: states (a) and (b) at offsets 0, ±1e-7, ±1e-6, ±1e-5 in relative P: every one returned, none a witness; G/RT no more than ε_G above the best of both phase counts.
4. Time: S1 to S6 in total against the oracle on the same core, and the median and largest time per solve. A number, not a gate.
5. F0 (`scripts/corpus_identity.py --check`), `tests/f6/test_structure_v2.py` (no pin moved), whole-tree ruff, mypy on the package, `codehealth diff` without an unexplained rise.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, all three of `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1, at most 3 cores.
Decisions go into `docs/X13_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, what S7 does, times, DECISIONs, what was not run, what is left.
