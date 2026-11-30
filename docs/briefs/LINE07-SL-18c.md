# LINE07-SL-18c: usage, extensions used and `std.*` factories (design note §8.1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 150k context; at the cap
commit what is complete, write where you stopped in `docs/F8_DECISIONS.md`, and end. Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed
(no `-n`); run long batteries in the background through `.claude/skills/line07/run.sh`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD d995bc42 (clean).

## Task

Implement work order **8.1 SL-18c** of `docs/design/LINE07-SL18-route-ruling.md` (lines ~301-345) exactly: files,
tests c1 to c8, DECISIONs SL18c-1 to -6 with their defaults, acceptance. Read the note's §0, §5 (ruling 3, F-1, F-2,
5.3) and §9 gates G3 and G16 first; read the rest of the note only if a step points there. Do not start SL-18d or
SL-18e.

## Facts established

- SL-18b (commits 20234efa, 93d49578, 90bb176b; `docs/F8_DECISIONS.md` :776-806) and the ruling d995bc42.
- Orchestrator check of F-1: `registry/__init__.py:841-850` `usage()` sets a ContextVar per block ("nested blocks
  record into the innermost"), so `revision_replay.py:350`'s outer block never sees `revision_run.py:890`'s
  resolves. c1 must show this failing at the base commit before the fix.
- At 17e314ae/90bb176b: F0 9/9; registry 211709c3 (84 descriptors, 8 tables) before the merge of the std factories;
  coverage 12 of 33; served digest unchanged by SL-18b; battery 3916 passed.

## Acceptance (judged on this alone)

The note's §8.1 acceptance: c1 to c8 pass; `tests/f6/`, `tests/test_f1_*.py`, `tests/test_f8_*.py`,
`tests/test_t05b_literal.py`, F0 (9/9) and the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) 0 failed; every registry or served move registered, old and new `registry_sha256`
recorded; `registry_builtin --check` and `coverage_matrix --check` clean; ruff clean; tree clean.

## Stops

As the rules and the note; plus: F0 moving; a legacy descriptor's bytes or a legacy admission verdict moving; a
served digest moving that the note does not name for SL-18c.
