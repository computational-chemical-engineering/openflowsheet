# POST080-KILL: build rulings 1 and 2 (A1 to A5, K1, K2; B1, B2)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE08_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/post080b`, branch `wp/POST080-BUILD` (the rulings are merged in). Authority: `docs/derivations/POST080-rulings.md`, sections 1 and 2; read those two whole.
No push; no edit in the worktree `rel080`, in `src/`, `schemas/`, `benchmarks/`, `release/`, `evidence/`, M02's design note or the release procedure. Commit named paths, prefix `POST080`, trailers as in `docs/briefs/POST080-BUILD.md`. Budget 100k tokens, hard stop 200k.

1. **Kill chain** (`tests/test_m02_kill_chain.py`, the synthetic child): A1, A2, A3, A5, K1 and K2 exactly as written. A4 (Linux, `wall_s <= 3.0`) in its own commit, because it goes when the user accepts the amendment. The comment at the bounds says what each proves. Use the same function for an assertion and its control.
2. **Long drum tests:** B1 and B2 with its test. Not B3: it waits for `release/lines/0.9.json`.

**Checks:** the kill-chain file five times in a row, and once while three busy processes share its core (`taskset -c <n>`): report the smallest and largest of the four recorded times; both controls fail without `pytest.raises` (try it, do not commit it); `tests/f7/test_drum_level.py` with and without `OPENFLOWSHEET_F7_LONG=1`;
the tests that read `ci.yml` (grep); `ruff check`, `ruff format --check`, `mypy` as `scripts/check.sh` calls them; `codehealth diff`. Independent checks side by side, at most 4 cores; the timed runs alone. Logs to files.
**Environment:** as in `docs/briefs/POST080-BUILD.md`.
**Stops:** a bound missed on this machine; a need to change `src/`; a ruling that cannot be built as written. Never widen a bound.
**Report, 15 lines:** commits, counts, the recorded times quiet and loaded, both controls, the health line, what you did not check (Windows and macOS are judged by CI).
