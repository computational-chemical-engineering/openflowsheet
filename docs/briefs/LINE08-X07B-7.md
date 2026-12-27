# LINE08-X07B-7: the kill chain of `c1.reactor` on Windows

Build lane, `opus-engineer`. New worktree `.claude/worktrees/x07bwin`, branch `wp/X07b-WIN` (from `wp/X07b`; the 0.8.0 release does not wait for this branch). Do not spawn sub-agents, do not push, dispatch no CI run: the orchestrator does both. **Budget: 100k tokens planned, 160k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Why.** The user signed card `ofs-08-c1-windows`, choice A (2026-12-26, VERIFIED): build after `docs/design/X07b-c1-windows.md`; ADR 0033 Amendment 1 accepted as proposed there; stop after three test runs of this order on Windows if K1 to K5 are not green.

**Do,** by the design's sections 3, 5 (K1 to K5) and 7 (row X07B-7):
1. First commit, texts: ADR 0033 Amendment 1, Accepted, with the design's wording of section 6; R-1344 and R-1345 in the register.
2. `_platform.py`: `child_job`, `cpu_features` (`_kill_on_close_job` split into create and assign). `adapters/external/launcher.py`: section 3.2 as written, `allow_unregistered`, the pipe errors, the hexadecimal exit code. New `adapters/external/windows_child.py`: section 3.1. The refusal on Windows stays.
3. `tests/test_m02_kill_chain.py` and `tests/support/synthetic_child.py` without `/proc`, with a child that starts the lifeline and then imports numpy; the three `NEEDS_SIGKILL` tests; K1 to K5 with the bounds of section 5, not changed. K1 also runs once without the bootstrap, for the record: that result decides nothing.
4. `ci.yml`: the job `reactor`, on dispatch only, input `reactor` = `none`, `windows` or `all`, with the K gates only, every number written to an artifact, so that one run answers as much as it can (three runs are all there are). Include, if K1 fails, the `PeekNamedPipe` fallback's result, and if K4 fails, the `__PYVENV_LAUNCHER__` route's.

**Unchanged, and proved:** `child.py`, `child_cont.py`, `reactor-env.lock`, stored results; on Linux x86-64 the command line, the child's variables and one fingerprint equal to the bytes before (state the comparison); no experiment key moves.
**Acceptance here (Linux):** the kill-chain module three times green in a row; the tests you touch, `tests/test_x07a_platform.py`, the workflow tests, ruff, mypy (with `--platform win32` for the new code too), `codehealth diff` without an unexplained rise, `python scripts/corpus_identity.py --check` PASS. **Acceptance on Windows** comes from the orchestrator's dispatch: say plainly that you have not seen it.

**Environment:** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src`, OPENBLAS, OMP and MKL threads 1, at most 2 processes side by side. DECISION, FINDING and MEASURED lines in `docs/X07b_DECISIONS.md`, part X07B-7. Commits prefixed `X07B-7`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 250 words):** what is built; the Linux checks with numbers; the exact dispatch command; what the first Windows run will answer; not verified.
