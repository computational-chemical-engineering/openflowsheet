# LINE07-SL-18f: dormant refusal, v2 stream-table refusal, S-8 restated (ruling SL-18-R2 §12.6)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 80k context; at the cap
commit what is complete, write where you stopped in `docs/F8_DECISIONS.md`, and end. Commit named paths only, twice
(code with tests, then docs), trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed
(no `-n`); run long batteries in the background through `.claude/skills/line07/run.sh <name> <command...>` (one
summary line; log in `~/.cache/line07/<name>.log`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD a3304391 (tree clean).

## Task

Implement `docs/design/LINE07-SL18-route-ruling.md` §12.6 exactly: read §12.0, §12.2 (the `_dormant_refusal` change),
§12.4 (the stream-table refusal), §12.5 (verbatim text edits to paste) and §12.7 (gates G11 restated, G17, G18)
first. Files, tests, DECISIONs SL18f-1 and -2, acceptance and stops are all in §12.6; do not widen them.

G17 is a bit-identity check: measure FB-04's direct `run_v2_compiled_session` strings (`model_version`,
`structural_sha256`, `artifact_r0_sha256`, sorted `state_sha256` list) with one script at b1d4a2e4 in a detached
worktree (`git worktree add --detach <scratch path> b1d4a2e4`, removed afterwards) and at your head; record both in
`docs/F8_DECISIONS.md`. Any difference is a stop.

## Facts established

- SL-18e (b1d4a2e4): `tests/test_f8_v2_public.py` 74 passed; `tests/f6` 160 passed; F0 9/9; no served digest moved.
- The S-8 measurement at b1d4a2e4 is in `docs/F8_DECISIONS.md` ("S-8's five variants").
- Rejected: editing the std descriptors or `std/machines.py` (hashed bytes, ruling §12.3); editing `forms.py` or
  `flash.py` (§12.2).

## Acceptance (judged on this alone)

§12.6's acceptance list (74 + 2 passed in `tests/test_f8_v2_public.py`; `tests/f6` 160; the unchanged suites; F0 9/9;
surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py` 0 failed; G17 equal;
G18; `msg_catalogue check`; ruff check and format --check; mypy on `src/openflowsheet/application`), plus
`tests/test_t05b_literal.py` 0 failed, and the tree clean.
