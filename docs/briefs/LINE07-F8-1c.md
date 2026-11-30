# LINE07-F8-1c: the v17-c3 harness tests on a tree that serves past C

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed
(no `-n`); run long batteries in the background through `.claude/skills/line07/run.sh`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD 55377758 (clean).

## Problem (measured)

main (merged into wp/F8 at 6a0c587b) carries the v17-c3 harness. Its preflight A21,
`benchmarks/t07/v17/harness.py:689` `check_served_surface`, refuses unless `served_tools()` (line 628) digests to the
registered C list (`SERVED_SURFACES["v17-c3"]` line 152: `de241b22…`, 35 tools; this is
`tests/test_t08_w2_surface_digest.py`'s `F8_SERVED_SHA256`). That refusal is correct: v17-c3 ran at v0.6.0 and must
not run on a 0.7 tree. But wp/F8 serves D_17 `46ab5311…` (F5, F4, F6 and SL-18d's moves, each registered in the
surface chain), so `tests/test_t07_v17_c3_harness.py` has 11 failed and 6 errors on 55377758, all `HarnessError`
"v17-c3 is registered against 35 tools, digest de241b22…; the served list has 35, digest 46ab5311…" (two
confirmed; the rest: confirm each). The tests assume the tree serves C. On main they pass; at the slice merge they
would fail there too.

## Task

Make the harness tests exercise the harness at C without changing what the harness does:

1. In `tests/test_t07_v17_c3_harness.py`, the tests that need a served list equal to C get it from the strip chain:
   a fixture that monkeypatches `harness.served_tools` (and `harness.tool_descriptions_sha256` if a failing test reads
   it; check lines 635, 921, 1203) to return the served list with the 0.7 layers stripped, built exactly as
   `tests/test_t08_w2_surface_digest.py`'s `_before_f5` (line 310: `without_f5(without_f4(without_f6(
   without_f8_route(served))))`, helpers from the support modules it imports). The fixture asserts the stripped list's
   digest is `F8_SERVED_SHA256` and its length 35 before returning it. Reuse the helpers by import; do not copy them.
2. Add one test: on the live served list of this tree, `check_served_surface("v17-c3")` raises `HarnessError` naming
   both digests (the campaign cannot run past C).
3. Do not edit `benchmarks/`, `src/`, `docs/derivations/` or the registration. Do not change any assertion's expected
   value, skip, xfail, or delete a test. If a failing test cannot be served by the fixture (it needs something other
   than the served list), stop and report it with its error.

## Acceptance (judged on this alone)

`tests/test_t07_v17_c3_harness.py` 0 failed, 0 errors (report counts); then one background battery:
`tests/test_t07_*.py`, `tests/test_t08_w2_surface_digest.py`, `tests/test_m07a_surface_chain.py`, `tests/test_f8_*.py`,
`tests/test_t05b_literal.py`, each file once: 0 failed, 0 errors (report counts); ruff check and ruff format --check
clean on the touched file; record the change as one DECISION line in `docs/F8_DECISIONS.md` (F8-1c-1); tree clean.
