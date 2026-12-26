# LINE08-TX-WO2: events with variable steps, all registered cases, comparison with IDAS

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX` (head 6acfbb98c). TX-WO1a and WO1b are built there; their log is `docs/TX_DECISIONS.md`, read it whole first. Another engineer may work on wp/F7: touch no other worktree. Do not spawn sub-agents, do not push.
**Budget: 250k tokens planned, 350k hard stop, with a cut:** after part A commit and write in `docs/TX_DECISIONS.md` where you are; go on with part B only below 200k. Else report, and a fresh engineer takes part B. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** Row WO2 of `docs/design/TX-design.md` section 9, whole. ADR 0083 is Accepted; its decisions are the authority.
**Read:** the note's 2.4, 2.5, 2.6 (with "Band", "Cost limits"), section 1's table, row WO2 of section 9, G2 in section 10; `docs/derivations/TX-registration.md` sections 1 to 3, 5, 7, 8 (the bands stand there, not here); `src/openflowsheet/dynamic/{search,regroup,reader,run_state,stepper,control,slope}.py`; `tests/tx/{cases,test_small_cases}.py`.

**Part A: the loop with events.**
1. Location inside a step of any order; restart after every group with an action (2.5); which trials are error-tested. TX-WO1b-5 left open: the shortened trial that the search accepts after `domain` or `below_bound` is not error-tested yet.
2. The band `event_noise` of 2.6 for events that read algebraic columns; `bdf.fixed1` keeps its 1e-13.
3. The cases TX-4, 5, 7B, 7S, 9B (and 2) as `SpecProblem`s from the registration; `tests/tx/test_registered.py` with A1, A2, A3, A5 to A11, A16, A17, A18 as registered.
4. TX-A3: the test holds 1e-14 and 1e-10 as its own numbers and does not read the locator's; the same step solved to a length 100 tau_loc longer must fail it. Report both texts of A3 (open question P2 of section 11): take the accepted one from ADR 0083 D5.
**Part B.** `tests/tx/test_idas.py`; the controls of row WO2 and the 13 mutations of registration section 7 (without TX-8's and the refill's); G2's table at rtol 1e-6 and 1e-8: E/rtol, steps beside the probe's (at most 1.5 times), the order histogram (orders 4 and 5 used at 1e-8). An E/rtol over 5 times the probe's is explained before you report. Log for section 11's questions: the share of Jacobians and of location in the solves, the event functions' noise, steps with and without the doubling rule, the largest row-test ratio, the smallest h/s_0.

**Known facts.**
- WO1b's numbers, for comparison: TX-6 at 1e-6 in 436 steps, closure 3.5e-12, E 1.35e-6. A registered band alone passes a wrong control (an accept test 100 times too lax), so the step count and the histogram are checks of your work.
- FINDING TX-WO1b-16: noise of 1e-10 in a balance row does not stop the built loop (198 steps, closure 9.2e-12); the typed end comes from 3e-10.
- FINDING TX-WO1b-17 and DECISION LINE08-TX-SWITCH: the signed ledger rule works with F7's corrector. It stays runnable on `bdf.variable` through `StepSettings.corrector` of type `CorrectorSettings` (TX-WO1a-8) until 0.8 is prepared. **Keep one test of it on a case with an event.**
- `bdf.fixed1` keeps its results bit for bit; `tests/f7` passes unedited.
- The probes of the design and the review are under `~/.cache/line07`; the note names them.

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests/tx:tests/f7:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base <your start> --head HEAD`, `python scripts/doc_pages.py --check`, then `tests/tx`, `tests/f7` and `tests/test_msg_*.py` once on the clean tree (WO1a turned the message scan red through a docstring). **The orchestrator does the wide run and the prepush.** Known red: `t07_reference`, and `test_t08_w2_description_reviews` (waits for a review).
Faults only in scratch copies (whole tree without `evidence`; own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by id; no waiting loop in a second shell. DECISION, MEASURED and FINDING lines in `docs/TX_DECISIONS.md` as TX-WO2-n. A change of a number or rule of the note's sections 2 or 3, or of a registered band, is a STOP. A missed assertion is reported as missed.
Commits prefixed `TX-WO2`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** which assertions are met, missed or not run, per case; G2's worst numbers; what part B lacks; decisions; not verified.
