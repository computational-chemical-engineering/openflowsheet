# LINE08-TX-FIX-A: which steps have no solution, now that an absent component has no rounding

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX-F7` (71cf067b6 = `wp/TX`). Do not spawn sub-agents, do not push. **Budget: 170k tokens planned, 250k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1399, R-1400.

**What happened.** F7-FIX-F (R-1391, `docs/F7_DECISIONS.md`): the factorization gave an absent component 3e-24 mol as step, and steps were refused `below_bound` by that rounding. The repair (`corrector.still_columns`, in both correctors) is right and stays: 188 of 188 trace feeds run under `bdf.variable`, 78 were refused before. But six tests now fail, because they show things that no longer happen:
- `tests/tx/test_start_step.py`: `test_a_gas_that_enters_a_liquid[1e-06-0.0]` (closure 2.005e-13, the test asks 1e-13; the registered band is 1e-10, TX-A7), `test_the_start_step_itself_is_no_restart_state` (7.08 weights, asked over 10), `test_an_event_in_steps_without_a_solution_has_a_bracket_only`, `test_two_events_there_have_one_bracket`, `test_such_an_event_with_an_action_ends_the_run` (each now locates its event);
- `tests/tx/test_with_f7.py::test_without_the_pass_a_heater_has_what_rounding_leaves` (the flows are 0 without `zeros_passed`).
Logs: `~/.cache/line07/txf/out/`; the comparison with 5ea75d40f: 439 of 475 runs bit-equal; the moved ones are in `test_absent_steps`, `test_composed_events`, `test_zero_passing` (as in F7) and in the two files above.

**The question.** TX-design 2.5 (the start step; "The bubble's first steps have no solution up to 0.01 to 0.3 s") and ADR 0083 with Amendment 1 rest on measurements made with this rounding in them. Which of those measurements were the rounding, and which are the model's?

**Do, in this order:**
1. **Measure.** For every case that 2.5 and its table use (N2 into NH3 at the registered feeds and duties, the cubic drum, the two flooding water drums, the boiling water, the heater on a drum's liquid outlet): the range of step lengths from the restart at which the step is refused, and with which reason, with and without `_released` (a monkeypatch gives the old behaviour). A table, one row per case.
2. **The rules.** Start step, bracket of an event that cannot be located, `event_location_failed` for one with an action, `zeros_passed`: for each, does a case remain that needs it? Take the rule away in a scratch copy and say what breaks (runs, not reasoning). **Remove no rule and change no number of the integrator**: if a rule has no case left, that is a finding with your proposal, for the design lane.
3. **The tests.** Each of the six: rebuild it on a case where the thing it guards still happens, by nature if there is one, else with a refusal planted in the test (say so in the test's text). Its purpose stays; no assertion is only loosened. The closure bound: the number with its reason (what the ledger's roundoff is there), or the cause if 2e-13 is more than roundoff. Show for each new test that it fails when its rule is taken away.
4. **The texts.** In `docs/design/TX-design.md` 2.5 a dated correction where a sentence or a number was the rounding's; ADR 0083 is accepted, so there only a finding with the exact sentences.

**Acceptance.** `tests/tx` and `tests/f7` pass; the table of 1; no source file under `src/` changed, or a stop; ruff, mypy; F0. Tests on two kernels (`OPENBLAS_CORETYPE` unset and `Nehalem`), since chance is the subject.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, OPENBLAS/OMP/MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh` (never nested; two slots shared by all agents). Logs by `grep` and `tail`; scripts and logs in `~/.cache/line07/txfixa/`.
**Log:** a part TX-FIX-A in `docs/TX_DECISIONS.md`, committed before the last long run. Commit trailers as in the rules. No em dashes.
**Report (at most 220 words):** the table in short; which rules still have a case; sentences of ADR 0083 that no longer hold; the six tests; findings; head; not verified.
