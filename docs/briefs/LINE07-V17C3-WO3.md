# LINE07-V17C3-WO3: T11's fixture, FX-13 to FX-15, and the fixture digests (registration §7.7, A11, A12)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it
first; it binds you). No push, merge, tag, workflow dispatch, LLM session or billed call. Never read or touch
`~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 120k context: at the cap commit what is
complete, log where you stopped in `docs/V17C3_DECISIONS.md`, and end. Commit named paths only, messages prefixed
`V17C3-WO3`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 4a1b1db8. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed. **No
edit under `src/` or to `pyproject.toml`**.

## Task (complete spec; do not decide design questions)

In `benchmarks/t07/v17/fixtures.py`:
1. T11's fixture recipe, read from the c3 reference document `docs/derivations/scripts/t07_reference_c3.json` (its
   T11 task object, written by WO-1; registration §7.4). Follow the pattern of the existing recipes; T11 uses the
   T06 fixture's flowsheet (`T06-fixture`, grid row 80).
2. Three new fixture assertions, checked by the seeding code exactly as FX-01 to FX-12 are (the seeding refuses to
   write a fixture unless each holds), worded in registration §7.7 (lines ~487-495 of
   `docs/derivations/V17-c3-registration.md`): FX-13 no ref other than `head` at the session boundary; FX-14 no
   artifact of kind `solve_policy` and no `register_record` audit row at the session boundary; FX-15 the project
   policy has no `administration` member.
3. A script or test that seeds all 33 fixtures (T01-T11 x 3 repetitions) offline into a scratch directory and writes
   `evidence/V17C3/<commit>/fixture-digests.json`: per task, v17-c2's committed fixture digest, the c3 digest, and
   `equal: true|false`. The fixture digest keeps its T07 §4.3 definition (do not change it). v17-c2's digests are in
   its committed records under `benchmarks/t07/v17/runs/v17-c2/` (each run records its fixture digest; find the
   member by grepping one run's JSON).

## Acceptance (judged on this alone)

1. A11: all 33 fixtures seed and satisfy FX-01 to FX-15 where applicable; FX-10 holds for T11 (a test that passes).
2. A12 reported: `fixture-digests.json` committed; for T01-T10 every c3 digest equals c2's. **Any difference is a stop**
   (registration Q2): report the task and both digests; do not change the digest definition or the recipes to force
   equality.
3. The scorer tests (`tests/test_t07_v17_c3.py`, the other `tests/test_t07_v17*.py`), `t07_reference.py --check`, the
   surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and F0
   (`scripts/corpus_identity.py --check`) pass.

## Report

Commits; A11 count; A12 table (task, equal); test counts; F0 line; DECISIONs.
