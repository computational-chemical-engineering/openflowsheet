# LINE08-TX-WO1b: the integrator chooses its own steps; the deciding number

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX`. TX-WO1a is built there (one step at imposed lengths; its log is `docs/TX_DECISIONS.md`, read it whole first). F7-WO7b works on wp/F7 in `application/`, `runs/` and the surface: touch nothing there. Do not spawn sub-agents, do not push.
**Budget: 210k tokens planned, 300k hard stop.** WO1a took 320k for 170k planned, so this order has a cut: after part A commit, write in `docs/TX_DECISIONS.md` where you are, and go on with part B only below 200k. Else report; a fresh engineer takes part B. Rules: `docs/LINE08_RULES.md`.

**Task.** Row WO1b of `docs/design/TX-design.md` section 9. ADR 0083 is Accepted; its D1 to D4 are the authority.
**Read:** the note's 2.2 (norm and blocks), 2.4, 2.5, section 3 "Rounding" and "Noise", 6 rows of section 9 and gate G1; `src/openflowsheet/dynamic/{control,stepper,search,run_state,trials,row_corrector,weights,ledger}.py`; `tests/tx/cases.py`.

**Part A: the control and the deciding number.**
1. The control of 2.4 as a class beside `FixedControl` and `ImposedControl`: D_m, T(j), M, sigma, order and length after an accepted step, the three failure rules, the doubling rule (at order >= 3 a doubling only k + 1 steps after the last), `step_too_short`, `step_limit`.
2. The start of 2.5 at t_0: slope row, algebraic slopes by one solve with the held operator, h_0.
3. The error test of the full step in the loop, and the running closure per column at every accepted step (`closure_worst`'s number, in the run state).
4. `tests/tx/test_control.py`: D_m, T(j) and M against exact rational values on a history s^m with unequal steps, orders 1 to 5; a step just above and just below the limit (1 + 1e-6, 1 - 1e-6).
5. **TX-6 at rtol = 1e-6: at most 880 steps, closure <= 1e-10 of gross at every accepted step, E <= 1e-4.** The probe has 444 steps and 3.4e-12. If it misses, look for the cause for at most 60k tokens; then write the numbers down and stop: sections 2 and 3 go back to the design lane.
**Part B.** The norm per block (`owner_of`, 2.2) with its test (1000 quiet columns as a block of their own change nothing); restart at an input breakpoint; TX-1, TX-3, TX-6 at rtol 1e-4, 1e-6, 1e-8 (A1, A5, A6; A7 on TX-1 and TX-6); the controls that must fail and the M1 chain, all from the row in section 9; `balance_row_not_closed`: h/4 and the two counts that end the run.

**Known facts.**
- TX-WO1a-13 (a): `Ledger.throughput` takes the sources of a row as one net number; for B of TX-6 the closure over it is 1.7e-6 where it is 8e-12 over the registration's gross. DECISION of the orchestrator: a problem may give its source terms one by one (the note's 8.3); the ledger sums their absolute values; without them it stays as it is, and F7's numbers do not move. The cases of `tests/tx` give theirs.
- 2 and 3 of section 1's table are the numbers to compare with: steps at most 1.5 times the probe's; orders 4 and 5 used at rtol 1e-8. A registered band alone passes a wrong control (an accept test 100 times too lax still passes), so these two are checks of your work.
- `bdf.fixed1` keeps its results bit for bit from here on; `tests/f7` passes unedited.
- Log the smallest h/s_0 of every run (2^-48 is derived, not measured).

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests/tx:tests/f7:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`; at the end `ruff`, `mypy`, `codehealth diff --base <your start> --head HEAD`, `python scripts/doc_pages.py --check`, then `tests/tx` and `tests/f7` once on the clean tree. **The orchestrator does the wide run and the prepush:** report before them. Known red: `t07_reference`.
Faults only in scratch copies (whole tree without `evidence`; own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by id; read the result file of a background job yourself, and do not wait for one with a loop in a second shell. DECISION, MEASURED and FINDING lines in `docs/TX_DECISIONS.md` as TX-WO1b-n. A change of a number or rule of section 2 or 3 is a STOP.
Commits prefixed `TX-WO1b`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** the deciding number first; the table beside the probe's; what part B still lacks; decisions; not verified.
