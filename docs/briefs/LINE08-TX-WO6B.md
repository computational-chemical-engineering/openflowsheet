# LINE08-TX-WO6B: a scenario in the request, and its conditions in the scenario

Build lane, `opus-engineer`. Worktree `.claude/worktrees/txwo4`, branch `wp/TX-WO6B` from 5cf7b2c4e (TX-WO7 with the rulings of D08-TX-R8). Do not spawn sub-agents, do not push. **Budget: 220k tokens planned, 300k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1424, R-1425.

**Why it matters.** Nobody outside our tests can give a scenario today. After this order a user, or an AI agent, starts a run in time with one request, and can write "when the pressure rises above 24.5 bar, close the feed" in it.

**Authority.** ADR 0066 Amendment 3 (Accepted 2026-12-27, C-1 to C-4); `docs/design/TX-design.md` 14.1, 14.2 and section 9, TX-WO6B: its three commits with their files, tests, controls and pass lines are this order's build list. `docs/TX_DECISIONS.md`, parts TX-WO6 and TX-WO7. The served text is `docs/design/TX-WO9-submit_run.md`: it is signed as it stands (SHA-256 0649311f...), do not change a byte; what you build must make every sentence of it true, else report the sentence.

**Beside the list.**
4. FINDING TX-WO7-E: a certificate item with an infinite value ends the job `internal_error`. Write `value: null` with `outcome: fail`, if the schema allows it as it stands; the certificate is then `FAILED` and says which item. A test with a stored run that meets it.
5. The resume of a request that gave its scenario as a document: the second request with the `{artifact_id}` and with the `{document}` both go on from the checkpoint.

**Beside you** TX-WO8a works in `dynamic/exchange.py`, `dynamic/ledger.py` and tests (worktree txwo8). The kind stays `declared`.

**Acceptance.** The pass lines of section 9, TX-WO6B, each with its control; runs of `tests/f7` and `tests/tx` without a scenario event bit-equal (the hash plugin `~/.cache/line07/txwo4/plug/hashruns.py`); `tests/f7`, `tests/tx`, the run-kind, job, surface and operations suites; the changed files once in `~/.cache/line07/default-venv`; ruff; mypy; `generator_checks.py --affected 5cf7b2c4e`; F0; `codehealth diff` against 5cf7b2c4e without a new failure. A miss is reported as a miss.
**Stop:** an accepted text contradicts another or the code; the signed text cannot be made true. Then the smallest case and your proposal; the independent rest first.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, OPENBLAS, OMP and MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh` (never nested; the slots are shared with other agents, so gather small runs into one). Logs by `grep` and `tail`. Scripts and logs in `~/.cache/line07/txwo6b/`.
**Log:** part TX-WO6B in `docs/TX_DECISIONS.md`, committed before the last long run. Commits by named path, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes. The ledger hook refuses for merges of other branches only: then `--no-verify`, with the reason in the log.
**Report (at most 220 words):** per commit done or not, with its tests and controls; the pins that moved; what TX-WO9 must know; findings; head; not verified.
