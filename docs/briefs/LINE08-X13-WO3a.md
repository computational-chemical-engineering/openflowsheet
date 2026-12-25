# LINE08-X13-WO3a: the reactive kernel at (h, P), its derivatives, and the band X13-Q8

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO4. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree
`.claude/worktrees/x13`, branch `wp/X13`. Do not spawn sub-agents yourself.

**Budget.** 250k tokens of context, of which at most 50k for reading before the first code. Read the ranges below, not whole files; print one summary line per run. At the cap commit what is
complete, write in `docs/X13_DECISIONS.md` where you stopped, and end.

**Task.** Extend `src/openflowsheet/reaction/` (WO2's kernel at (T, P), judged PASS) by three things, in this order, each its own commit:
1. **X13-Q8** (spec line 291 and the row X13-Q8 of section 11): if a slot opened for a witness leaves by 2.4 step 4 (a) and G has not fallen by more than ε_G since that opening, the state without it is the result,
   marked `near_threshold`.
2. **Derivatives** of the equilibrium state by the bordered system (2.4) at (T, P) and at (h, P), with respect to the inlet amounts (absent species included), T or h, and P.
3. **The state at (h, P)** by section 2.5: the bracketed search in T with the slope of (2.4), the joint system (2.5) from the union of the slots when Newton leaves the bracket, and the acceptance rule.
The phase service, the compiler, a unit, a schema and a registry entry are **not** in this order: that is WO3b (ADR 0082 D1, D2). Nothing outside `reaction/` imports the package yet, so no pin may move.

**Read.** `docs/derivations/X13-spec.md` lines 278 to 353 (the band, near_threshold, 2.5) and, in section 7, the rows A8, A10, A11, A13, A28, A32, A33. The oracle `docs/derivations/scripts/x13_kernel.py`, by function, when you
build its counterpart: `tangent` (980), `union` (1059), `joint` (1078), `at_enthalpy` (1109). The first 30 lines of `x13_sweeps.py` (the interface you are judged under). `docs/X13_DECISIONS.md`. Your package: `equilibrium.py`, `descent.py`,
`state.py`; `tests/x13/x13_support.py`.

**Facts.**
- WO2: S1 to S6, 1930 states, 0 failures, at most 45 steps, 127 s. `cubic.pr-v1` has no call for ln φ alone (2 ms per `evaluate`), so batch calls and do not call it per slot; that is X13-WO2c's to fix, not yours.
- X13-Q8's registered state: N2 0.0012, H2 0, NH3 0.4023, H2O 3.6919 mol/s, 379.4 K, 12141153.32889871 Pa: typed `phases` at relative offsets 0 and -1e-9 in P, two phases from -5e-9 down, one phase from +1e-9 up. Reproduced in the kernel and in the oracle.
- At (h, P) the equilibrium is the state of largest entropy, not of least G at that enthalpy (2.5). A bracket closed at 1e-12 T is no proof of a jump: the lever rule alone is wrong by a factor 31 in HJ3.
- `docs/derivations/scripts/x13_shrink.py --scan` scans for bands without a result.

**Rules of the task.** No change to the spec, the oracle, a registered value or a sweep state. No edit under `src/openflowsheet/phase/`, `material/`, `units_v2/` or of a property method; a missing call is a finding. The constants of 2.4 and 2.5 stay as they are.
A failure is typed (`enthalpy`, `newton`, `phases`, ...), no silent fallback. The derivative and the state describe the same function: use one set of property values for both.
If the rule of X13-Q8 returns a state that has a witness beyond its tolerance, or loses a second phase at -1e-8, that is a stop: report the numbers.

**Acceptance.**
1. X13-Q8: a result at offsets 0, ±1e-9, ±5e-9, ±1e-8 of its state; at -1e-8 still two phases (the control); S1 to S6 unchanged: 0 failures, 0 witnesses, at most 60 steps.
2. A8, A10, A28, A32 and A13 (the kernel's part) as tests with the registered tolerances and controls.
3. A11, the kernel's part: measure and quote the floor of the central difference first; the controls (m_p dropped; a zero CO2 column) must fail.
4. A33: `x13_sweeps.py --check --solver <module:function> --sets H1,H2`: 0 failures, 0 witnesses, at most 60 steps.
5. Time of H1 and H2 against the oracle on the same core, median and largest. A number, not a gate.
6. `tests/x13`, `tests/f6/test_structure_v2.py` (no pin moved), F0 (`scripts/corpus_identity.py --check`), whole-tree ruff, mypy on the package, `codehealth diff` without an unexplained rise.

The orchestrator will run a hold-out at (h, P) with its own seeds: near saturation, with traces, and with starts at both ends of the temperature domain.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, all three of `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1, at most 3 cores.
Decisions go into `docs/X13_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, the floor of A11, times, DECISIONs, what was not run, what WO3b needs to know.
