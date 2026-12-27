# LINE08-TX-WO5: the acceptance flowsheet, TX-4 and TX-9B as documents

Build lane, `opus-engineer`. Worktree `.claude/worktrees/txwo4`, branch `wp/TX-WO5` (5ea75d40f = `wp/TX`). Do not spawn sub-agents, do not push. **Budget: 280k tokens planned, 350k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1397, R-1398.

**Why it matters.** This run is the line's acceptance case: a flash drum with phase-change events and a PI level loop, **as a flowsheet of built-in units**, against the registered reference. The problem-level runs of the same cases pass (TX-WO2). This is the first time that the public units, the compiler, the route and the variable-step integrator meet the reference together.

**Authority.** `docs/design/TX-design.md` section 5 ("The acceptance flowsheet", lines 425 to 427) and section 9, row WO5; `docs/derivations/TX-registration.md` 3.4 (TX-4, the fluid), 3.9 (TX-9B), section 2 (E and its scales), section 7 (A1 to A18); `tx_reference.json` as `tests/tx/registered.py` reads it. `docs/TX_DECISIONS.md`, part TX-WO4, has what the units need. No registered number, band or scale is changed by this order.

**Build.**
1. `tests/tx/synthetic_method.py`: the test method `tx.synthetic-drum` in the test's own registry: ideal vapour, liquid v = v_0 (1 - kappa (P - P_r)), the enthalpies and K of 3.4, analytic derivatives. It must admit a liquid feed and `mat-v1` (TX-WO4, DECISION 2). **First check, before anything runs in time:** its point values against the registration's grid states to 1e-10 relative, one-phase and two-phase, and the derivatives against a complex step or differences.
2. `tests/tx/documents.py`: TX-4 (fixed valve, no controller) and TX-9B as revision and scenario documents, by the mapping of TX-design section 5. The duty is a `piecewise_constant` input with its break at 2000 s; the start is by `fills` at 320 K and 1.5 bar.
3. `tests/tx/test_flowsheet.py`: both documents at rtol 1e-6 and 1e-8 through the route a document takes (`application.v2_dynamic`), not through a problem built by hand.

**Acceptance, fixed now** (C and the bands as in the registration; the feed's and the controller's own columns are not in the table):
- A1: E <= C rtol on the registered grid. A2: the ids' order and the discrete states equal the reference's, times within C rtol tau_e (TX-4: 357.857107 and 2490.824606 s; TX-9B: 357.857107, 608.489361, 2218.971916, 2417.895850 s). No `saturated_low` in TX-9B.
- A6: accepted steps <= 5 times IDAS's of section 5. A7: every holdup column closes to 1e-10 of gross. A17: rcond_1 of the algebraic block recorded at t_0 and after each event, over 1e-7, and no `dae_index_near_singular`.
- Report beside each number the problem-level run's (`tests/tx/registered.py`). A flowsheet that passes but is more than 10 times worse than the problem is a finding with its cause.
- **Faults that must fail:** U closed as an enthalpy (about 6.5e-3 on TX-4); the frozen integral on TX-9B (about 4.1e-1). A liquid volume without kappa must be refused or fail typed (a flooded rigid vessel does not determine its pressure).
- Any miss is reported as a miss with its number. A repair in `src/openflowsheet/dynamic/` only with a logged cause and in its own commit; then the runs of `tests/f7` and `tests/tx` are hashed before and after (tools of TX-WO4: `~/.cache/line07/txwo4/`) and every difference is explained.
- `tests/f7`, `tests/tx`, the new tests once in `~/.cache/line07/default-venv`, ruff, mypy, `generator_checks.py --affected 5ea75d40f`, F0.
- A count of steps, solves or trials in a test is held as a bound with its reason, not as this machine's number (F7's second CI run failed on such a count on macOS and Windows). Look at the test on two kernels (`OPENBLAS_CORETYPE` unset and `Nehalem`).

**Stop:** an accepted text contradicts another or the units; a public unit's row, default or parameter would have to change. Then the smallest case, both texts, your proposal; the independent rest first.

**Known.** `newton_step` in `dynamic/corrector.py` gets a repair from F7 soon (wp/F7-X13 6b7836717: an absent component's step is exactly 0, R-1391). It is not in your base; do not build it again. If you meet a step refused `below_bound` by roundoff in an absent component, name it and go on.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:scripts`, OPENBLAS/OMP/MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh` (never nested; two slots shared by all agents, waits can be long: put related tests in one call). Logs by `grep` and `tail` only; scripts and logs in `~/.cache/line07/txwo5/`.
**Log:** a part TX-WO5 in `docs/TX_DECISIONS.md`, committed before the last long run. Commit trailers as in the rules. No em dashes.
**Report (at most 220 words):** a table of E, event errors, steps and closure for both documents at both tolerances beside the problem-level numbers; the faults; repairs with causes; what TX-WO6 must know; findings; head; not verified.
