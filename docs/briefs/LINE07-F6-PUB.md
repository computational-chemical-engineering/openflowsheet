# LINE07-F6-PUB: the F6 constructs on the public route, and their messages

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6pub`, branch `wp/F6-PUB`, from 7d981b9e (wp/F6-FIX, code complete). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-PUB-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6pub/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 120k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.


**Why.** A user cannot use `std.pid`: `validate` and `solve` refuse it `signal_kind_mismatch`, though the compiler admits it and `run_v2_compiled` gives VERIFIED. F6's tests call
`run_v2_compiled` directly, so 6000 of them missed it. Findings: the audit is `docs/REL070_DOC_AUDIT.md` on wp/REL070-NOTES, read with `git show wp/REL070-NOTES:docs/REL070_DOC_AUDIT.md` (lines 12 to 40): REL070N-F1, D5, D6, D7, D8, D11, D12.

**Task.** (1) `revision_v2/validate.py:446`: a port of kind `from_port` takes the connection's kind; the compiler binds and checks it. No other refusal weakens: a wrong kind on a
fixed-kind port is still refused, and what only the compiler can see is refused typed by `admit` on the public route. (2) **One end-to-end test per F6 construct through the
public contract** (`LocalApplication`: validate, solve, fetch the result, replay), not the compiled entry: each `std.*` unit at least once; controller tracking and saturated; signal
from a derived probe into a specification and into a parameter; energy connection with heat curve; template, nested; per-unit bound of each refusal a user meets first (a dormant
probe, a second stream on an inlet, a preview slot). Reuse existing flowsheets. **Whatever else the public route breaks, fix it if it is small, else report it as a finding.** One
construct also through the CLI and through the HTTP or MCP binding. (3) Messages: D5, D6, D7, D11 as the audit's defaults; D8: the seven template and controller stubs written
(what, why, action; checked against the code), the other four if budget allows; D12.

**Acceptance (judged on this alone):**
1. `_pid_loop()` through `validate` and `solve`: VERIFIED, x bitwise the compiled entry's; a fixed-kind port with a wrong kind still `signal_kind_mismatch` (existing tests unchanged).
2. The table construct, test id, public result. Every F6 construct has a row; none calls `run_v2_compiled`.
3. Replay of a public controller run and of a template run: MATCH, or the documented `inspected`.
4. `msg_catalogue.py check` PASS; the stub count before and after; catalogue digest re-pinned once with its cause.
5. No numerics move: F0 PASS; PERF-2 pins move only by a compiler digest, if at all, with the proof.
6. **Narrow tests only** (cores are scarce): the files you touch and their neighbours, `tests/f6 -k "public or signal or template or energy"`, `tests/test_f2*.py tests/test_f8_*.py
tests/test_msg_*.py tests/test_package_imports.py tests/test_f1_builtin_identity.py tests/test_perf2_reconstruct.py`, and `python scripts/corpus_identity.py --check`. No wide run: the orchestrator runs one on
the merged stack. Every file under 100 lines wide, whole-tree `ruff check .`, `ruff format --check .`, `mypy`.

**Report (at most 250 words):** head SHA; items 1-6; what else was broken on the public route; findings left; pins.
