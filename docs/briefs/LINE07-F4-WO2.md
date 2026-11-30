# LINE07-F4-WO2 (SL-05): compose, delegating methods, identity (ADR 0063 WO2)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, merge, tag or workflow dispatch, no LLM session or billed call. Budget about 150k context: at
the cap commit what is complete, log where you stopped in `docs/F4_DECISIONS.md`, and end. Commit named paths only,
messages prefixed `F4-WO2`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4`, branch `wp/F4`, HEAD dabbed30 (F4-WO1 PASS:
`methods/vocabulary.py` `vocab-v1`, `methods/legacy_adapters/*`, `registry/tokens.py` VOCABULARY; decisions
`docs/F4_DECISIONS.md` F4-WO1-1, -2). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.` (add `:scripts` where a test needs it); pytest-xdist is not installed.

## Specification

- ADR `docs/adr/0063-F4-property-methods.md`: Decisions D2 (delegation, `records_not_delegable`), D5 (`MethodSet`
  `sources?`/`assign?`, `source_conflict`), D7, the Work orders row 2 (`methods/{compose,description,lock_view}.py`;
  four v2 descriptors), Exit tests E-F4-1 (i), E-F4-6 (`records_not_delegable`, `source_conflict`), E-F4-8 (point
  level), and the review-closure rows M4 (0063-1) and S12 (0063-7). Read by section (`grep -n '^#'`).
- The slice note `docs/derivations/LINE07-slice.md`: §2 invariants (I8 especially), §3 decisions that touch F4, §4 row
  SL-05, §9 risks 1 and 4 (their falsifiers are part of this acceptance).
- I8: a work order that adds a built-in descriptor moves the registry snapshot and possibly served digests and
  **registers the move in the same work order** (`tests/test_t08_w2_surface_digest.py`'s `without_<pkg>` pattern),
  old and new `registry_sha256` in `docs/F4_DECISIONS.md`. **A move of F0 is a stop.**

## Acceptance (judged on this alone)

1. `tests/f4/test_compose.py`: E-F4-1 (i) and E-F4-6 `records_not_delegable` and `source_conflict` (the latter by a
   test-only source, S12).
2. `tests/f4/test_m2_bitwise.py`: over M6's request sets, every value and derivative of a composed method equals the
   legacy provider's bitwise (count of comparisons printed).
3. A fresh-composition point check (E-F4-8's point level): a fresh composition evaluated at a solver state equals the
   solver-side values bitwise.
4. Risk 1: `grep -rln "_implementation_sha256" src/` lists exactly the seven legacy provider files (print the list);
   F0 PASS after the first descriptor commit and at the head (all nine checks).
5. Risk 4: `scripts/wheel_data_check.py`'s probe extended to compare `composed.iapws95-v1`'s `descriptor_sha256` and
   `self_sha256` between the checkout and a wheel built at that commit; equal.
6. Every registry or served-digest move registered as I8 says (old and new hashes in the log); surface suites
   (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`), `tests/f4`, and the F1/F2
   tests touched pass; ruff, ruff format --check and mypy clean on touched files.

## Stops

As the rules; plus: an F0 move; a bitwise difference in item 2 or 3 (report the item, request and both values; do not
loosen the comparison); a decision clause of ADR 0063 that the code cannot meet as written.

## Report

Commits; each acceptance item's line with numbers; registry and digest moves; F0 line; DECISIONs; what is left.
