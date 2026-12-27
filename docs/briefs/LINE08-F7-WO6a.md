# LINE08-F7-WO6a: the step loop, the event locator and the ledger

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO8. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Do not spawn sub-agents, do not push.

**Budget.** 300k tokens of context planned, hard stop at 350k; at most 70k for reading before the first code. Read ranges, print one summary line per run. At the stop commit what is complete, write in `docs/F7_DECISIONS.md` where you stopped, and end. A complete part 1 and 2 with an exact stopping point is better than all parts in haste.

**Task.** Row 6a of the table in `docs/design/F7-refresh.md` section 4, in this order, each part with its own commits:
1. **`dynamic/stepper.py`**: one loop for order 1 to 5, run at order 1 (`bdf.fixed1`), with the corrector, the history and the restart after an event of note 3.6; a refused step repeated with h halved, typed end at the smallest step. Rules 2, 4 and 6 of `docs/derivations/F7-absent.md` section 3.
2. **`dynamic/ledger.py`** and its schema: the balance ledger with the step formula's own weights (A-8).
3. **The locator**: two-sided and one-sided events of note 3.2 on `dynamic/watch.py`, events grouped and applied through `dynamic/events.py`, re-initialisation by the held solve from `held_start`, input breakpoints and the horizon as step ends.
4. **Probes and closed forms**: the linear tank, the drained vessel, Q1.A13.

Not yours: `std.flash.dynamic` and `std.pid.dynamic` as units that run, and the drum (WO6b); run kinds, `submit_run`, exposure (WO7); trajectory and checkpoint files (WO8), but the loop must hand out what they need (note 3.4, 3.6: rows `t, order, x`). Error control and order selection (TX).

**Read.** `docs/design/F7-refresh.md` 203 to 337 (3.2) and 426 to 457 (3.6). ADR 0066: A-8 and Amendment 1's clauses on events (grep `A-8`, `A-5`); E-F7-5, E-F7-14 (314, 330). `docs/derivations/F7-absent.md` section 3, AB11 to AB13 (section 6), Q-AB-3 and Q-AB-4 (section 10). `docs/derivations/F7-rulings.md` FR-7 (line 250) and the R1 to R3 it judges; `docs/derivations/scripts/f7_rulings.json`. `docs/roadmap/foundation-rulings.md` Q1.A11 (b) and Q1.A13, with the correction to (e) at F7-rulings 235. `docs/F7_DECISIONS.md`: grep `WO6a`.

**Rulings for this order** (defaults of the orchestrator; build each as an isolated commit or parameter, so that the reviewer can turn it):
- **Volume fraction (F7-WO4-3).** The one-sided stop reads the volume fraction as well as the amount fraction. Without it the re-initialisation restarts in the old two-phase set (2 attempts, 45 to 85 s).
- **C = 1.** On `cubic.pr-v1` no trial phase is tracked; the event is located by bisection on the stability test. Where the one-phase set does not evaluate at all (`composed.iapws95-v1`), bisection on "the step can be solved".
- **Q-AB-3.** A trial below the smallest normal double is evaluated at +0.0, and accepted there with `amount_underflow` only when the amount lost is itself below 1e3 times that number.
- **Q-AB-4.** A component that enters a volume whose phases do not hold it: the opening changes before the step, as an event at the step's start. FINDING LINE08-TRACE-FLASH: on `composed.pr-c1-v1`, liquid NH3 at 300 K and 30 bar with N2 at or below 1e-15 mol ends in `FlashError` ("held by no slot"); from 1e-12 a vapour opens. In a run this must end typed or step over it, never in an untyped error. If the default cannot be built, write the measured reason and stop on that item only.
- **Lower bound on an owned variable (F7-WO5-C, F7-WO4-5).** A trial P < 0 ends in an untyped `ValueError`. Add an optional `lower_bound` to `OwnedVariable`, read in `_lower_bounds`, if no steady document, manifest or hash moves; else refuse the trial in the loop and say so.
- **Refusals.** Every end of a run has a typed code. A refused step is never clipped.

**Facts.**
- `bind_dynamic(...)` (`application/v2_dynamic.py`) gives `problem` (`TimedProblem`: `set_values` changes inputs and real states without a compile), `spec`, `policy`; `open_run(problem, pairs, policy.solve, start, held)` (`dynamic/opening.py`) gives the state at t0. The locator's numbers are in the policy `F7-dynamic-v1`, not in code.
- F7-WO5b (e599c2b00) has just changed the binder, the scenario reader and the opening: one event sets one target once (`event_target_duplicate`), and a failed first solve is `initial_solve_not_converged`.
- A step row's rounding floor is about 1e-16 a |x_c|: it passes the row's 1e-9 mol/s at h below about 1 ms for 1e4 mol.
- An event value from a program output is not compared with the target's kind (FINDING F7-WO5b-A, open): not yours, do not decide it.
- Inventories that list files or codes were missed twice in this line: a new test that builds a policy with a `phase_contract` needs a row in `F5_EXEMPT_TESTS` (`tests/test_t05b_literal.py`); a new code needs its catalogue entry, page and schema.

**Rules of the task.** Steady results, documents, manifests and `F6_COMPILED_V1`'s hash do not move. No edit of `compiled.py` or `registry/descriptor.py` (STOP F7-WO1-A). Expected values come from closed forms or the reference integrator (the JSON), never from the loop itself. No placeholder: what is not built is refused by a typed code. When an interface changes, search every caller in `src/`, `scripts/`, `docs/derivations/scripts/` and `tests/`, stand-ins included.

**Acceptance.**
1. Linear tank against its closed form: the global error falls by a factor 1.8 to 2.2 per halving of h at order 1.
2. Drained vessel (Q1.A11 (b)): the drain event at t_d = 100 s to 1e-9 relative, the run ended typed.
3. E-F7-14: all cases of Q1.A13 at their registered tolerances. FR-7: W1 to W21 as step-loop tests with the bands and steps of the JSON.
4. Ledger closure <= 1e-12 of the throughput at order 1, 2 and 3 (test-only `StepFormula`) and at corrector tolerance 1e-6. Mutation: booking `h F` at order 2 gives >= 1e-5.
5. Two-sided events <= 12 solves from `armed`, one-sided <= 12.
6. F7.AB11, AB12 as registered; AB13 with the test-only order 2. The control of each fails without its rule.
7. The volume-fraction ruling: the C = 3 bubble point of F7-WO4-3 re-initialises without a second attempt; time before and after.
8. **After the last code commit, once and on a clean tree:** `wide.sh f7wo6a tests/f4 tests/f5 tests/f6 tests/f7 tests/w3` and `tests/test_{package_imports,x01_example_plugin,perf2_reconstruct,msg_coverage,f1_operations,f3_operations,t07_global_state,t07_w5e_application_results,t05b_literal}.py`, the message, schema, registry and catalogue suites: 0 failures, F0 PASS; whole-tree ruff check, ruff format and mypy; `codehealth diff --base e599c2b00` (`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth`) without an unexplained rise. Pins last, in their own commit.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, the wide run through `~/.cache/line07/wide.sh`. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there. Run mypy and ruff format before every commit.
Decisions go into `docs/F7_DECISIONS.md`; register numbers R-1190 to R-1199. **Report (200 to 300 words):** each acceptance number, DECISIONs, stops, pins moved, what was not run, what WO6b needs to know.
