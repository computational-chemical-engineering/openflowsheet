# LINE08-D08-TX-R10: the running integrals of the ledger in a run with many restarts, and four small questions

Design lane, `specifier`. Worktree `.claude/worktrees/txwo4`, branch `wp/TX-WO8c` (f9bbb6ed2). Do not spawn sub-agents, do not push, no change under `src/` or `schemas/`. **Budget: 120k tokens planned, 200k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Register: R-1448.

**Why it matters.** A sound run is called `FAILED`. A user with a co-simulated unit that exchanges often gets a certificate that says the interface does not close, and nothing is wrong. It may reach further than that: see question 1b. TX is merged after the build that follows from this ruling.

**Question 1. The integrals (FINDING TX-WO8c-A).** Facts, measured by TX-WO8c (part TX-WO8c of `docs/TX_DECISIONS.md`; scripts `~/.cache/line07/txwo8c/{closure,closure2,drum7}.py`):
- The job of the drum with the jacket, 1000 exchanges of 0.2 s, 10 097 steps, ends `FAILED`: `interface_closure` 2.8e-11, limit 1e-12 (TX-A14). TX-8 at rtol 1e-4 exceeds the limit at 1031 of 10 000 exchanges, at most 1.34e-12; at 1e-8 never.
- The record's side is exact to 5e-15. The loss is in `Ledger.booked` (`dynamic/ledger.py`): q runs over the whole run by q_new = (f - psi^q)/a, and each short step after a restart rounds at the size of that sum.
- Trial from outside: the interface's integral begins at 0 after each restart, the parts are added with `fsum`: closure 0.0 for 200 and 1000 exchanges. The limit does not change.
1a. Is that the repair for the interfaces? State what the ledger, `HistoryRow.q`, the checkpoint's body, the document and the certificate then hold, and what a resume needs for bit equality (TX-A12). No run without an exchange may move a bit, unless 1b says so.
1b. **The balances run in the same way** (`ledger_closure`, limit `_CLOSED` 1e-12, and `Ledger.unexplained`, which *ends a run* at 1e-12 of the throughput). Nobody has looked. Measure `closure_worst` and the largest `unexplained` ratio in runs with 100, 1000 and 10 000 restarts, with and without a co-simulated unit (for example a level loop with an on/off event, or an input with many breakpoints; and TX-WO8c's drum). Is there a sound run that fails or ends? If yes, does the same repair hold for the balances? It would move the last digits of the ledger of every run with a restart: say which members of which documents, that no row of a trajectory moves (or that one does), and what is to be re-taken. If no, say with which margin and up to which number of restarts, and leave the balances as they are.
Do not raise a limit unless a derivation says that it is wrong; give then the derivation.

**Question 2, the open proposals of the build lane; a ruling and at most three sentences each.**
2a. TX-WO8b-6, TX-WO8c-9: `time_step_refused` with the reasons `cosimulated_unit_failed` and `exchange_values_invalid` and the parameters `unit`, `detail`; for a replay that differs, a reason of its own (`exchange_differs_from_record`) or the present one.
2b. TX-WO8c-6: a parameter `detail` for `cosimulation_state_not_exported`, so that what the unit raised is not lost.
2c. TX-WO8c-2: the restart of an exchange makes no checkpoint due. F7-refresh 3.4 and TX-design section 6, read together, can say the opposite. Confirm, and give the sentence that closes it.
2d. TX-WO8b-3: a co-simulated unit gives energy only. Confirm for 0.8.0, with the sentence for the user guide.

**Output.** Section 16 of `docs/design/TX-design.md`, at most 70 lines: the ruling, a numbered claim for 1 that can be checked alone (assumptions, statement, the bound on the rounding as a function of the number of restarts and steps), the numbers, what is not shown. The assertions for its tests. The list for one build order (files, acceptance, controls). R-1448. The measuring script under `benchmarks/` beside TX's others, or named in the log with its result if it is not worth keeping. No accepted sentence is deleted.
**Stop and report:** a frozen schema's required members or an accepted ADR's text would have to change; rows of a trajectory would move.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, OPENBLAS, OMP and MKL threads 1. One process at a time through `~/.cache/line07/light.sh` (two slots, shared with another agent, never nested); short ones (under 3 min) outside it, one at a time, with `nice -n 5`. A run of 10 000 restarts takes long: use the cheapest problem, and split. Logs in `~/.cache/line07/txr10/`; wait with one background command, no polling.
**Commits** prefixed `D08-TX-R10`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`; if the ledger hook refuses for merges of other branches: `--no-verify`, with the reason in the message. No em dashes.
**Report (at most 220 words):** 1a and 1b with numbers; what moves; 2a to 2d; head; not verified.
