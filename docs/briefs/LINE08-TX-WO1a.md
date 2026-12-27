# LINE08-TX-WO1a: one step of the integrator with variable order and step

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX` (from wp/D08-TX2, which holds the design and the code of wp/F7 at 4d70df1fa). F7-WO7b works on wp/F7 at the same time, in `application/`, `runs/` and the surface: touch nothing there. Do not spawn sub-agents, do not push. **Budget: 170k tokens planned, 300k hard stop**; commit each finished part. Rules: `docs/LINE08_RULES.md` (it names LINE07's).

**Task.** Row WO1a of `docs/design/TX-design.md` section 9: the step itself (rows, formula, predictor, corrector, row test) with imposed lengths and orders. Not the start, the control or the loop: that is WO1b.

**Read first:** the note's sections 2.1, 2.3, 2.6 and 3, the row WO1a in section 9, section 8; ADR 0083 D1 to D3; `src/openflowsheet/dynamic/{formula,corrector,trials,run_state,stepper,ledger}.py`; `docs/derivations/TX-registration.md` only for TX-A4, TX-A8 and the rows of TX-1, TX-3, TX-6. Nothing else of the design is needed.

**Order of work, one commit each.**
1. `HistoryRow.own` (X, one value per differential column) and up to 7 rows; `bdf.fixed1` keeps x_c = X_c. **`tests/f7` passes unedited and bit-equal.** Show it: the final states of the drum cases and of the level loop to the last bit, before and after.
2. `s` in place of `t` in the rows, `t_r` in `RunState`. Its own commit because digits of `bdf.fixed1` may change: log which, and by how much. A pinned number that moves by more than rounding is a stop, not a new pin.
3. `BDF_VARIABLE`: gamma_k, a, w for orders 1 to 5 from the stored rows, the predictor; `control.py` with `FixedControl` and `ImposedControl`.
4. The corrector of 2.3 for the new integrator, with the row test 1e-11 and the rule at the bound before it; underflow sets x and X to +0.0 in every row; the refusal `balance_row_not_closed(<row>)` in the catalogue. The per-iteration Jacobian stays a setting of `bdf.fixed1`.
5. `tests/tx/`: `cases.py` (the registration's rows written anew as `SpecProblem` cases; do not copy a probe), `test_order_table.py`, `test_row_test.py`.

**Known facts.**
- The two-value rule in one line: X only in psi_r, x_c everywhere else; closure = this step's x_c - X_c + rounding. Two integrators outside the product gave the same behaviour (`docs/reviews/LINE08-D08-TX-check.md`, `LINE08-TX-review.md`).
- The signed rule stays for `bdf.fixed1` until the user has answered the card on ADR 0083; build the new rule for `bdf.variable` only.
- `StepFormula` and `Ledger.booked` stay; the ledger uses the same a and w.

**Exit, each with its number.** TX-A4 at 1e-12 in 15 entries (the probe has 6e-14), the same bits with t_r = 0 and 6e5 s. TX-A8 on TX-3. Controls that must fail: the variable leading coefficient at order 2 (7.6e-5); one row less in the history; X replaced by x; a row test left out on a step with a defect of 1e-9. A step on a radical (TX-6's B far below what passes) keeps x_c, and X_c may be negative. An exact 0 stays 0.

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests/tx:tests/f7:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`; at the end one wide run on the clean tree after the last commit, `~/.cache/line07/wide.sh txwo1a <tests/tx, tests/f7, the tests that name a file you changed>`, then `scripts/prepush.py --base <your start>`; `ruff`, `mypy`, `codehealth diff --base <your start> --head HEAD` (not above the start). Pins that carry `compiler_sha256` or the registry digest are re-taken with their generators; `python scripts/doc_pages.py` after a change of the catalogue. Known red: `t07_reference` (GC-19), repaired on wp/D08-T07.
Faults only in scratch copies; own temp folder by `mktemp -d -p ~/.cache/line07`; no commits while tests run; stop only your own processes, by id; read the result file of a background job yourself. A choice is one commit with a DECISION line in `docs/TX_DECISIONS.md` (new, append-only); a choice that changes the numbers of section 2 or 3 is a STOP: write it there and end.
Commits prefixed `TX-WO1a`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** the exit numbers beside their bands, what moved in `bdf.fixed1`, decisions, what WO1b must know, what is not verified.
