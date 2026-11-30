# LINE07-F8-1b: apply Amendment F8-1's build-lane changes (B1 to B4)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed
(no `-n`); run long batteries in the background through `.claude/skills/line07/run.sh`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD e6172c73 (clean).

## Task

Apply exactly the "**Build-lane changes**" paragraph of Amendment F8-1 in `docs/derivations/T07-v17-tasks-spec.md`
(the amendment starts at line 2274; the paragraph at line 2316). Read the whole amendment first; the assertions
F8-R1 to R4 and F8-S1 to S6 it names are the spec of the two tests you write. In summary (the amendment governs if
this differs):

- B1 `benchmarks/t07/v17/scorer.py`: `REFERENCE_F8_PATH`; `CARRIED_SURFACE_REFERENCE_PATH` points at it;
  `CAMPAIGN_REFERENCES` unchanged (v17-c3 keeps c3).
- B2 `tests/test_t07_v17_reference.py`: constants `C3_REFERENCE`, `F8_REFERENCE`, `F8_OFFERED`;
  `test_g16b_reference_run` unchanged; `test_a19_…` names `t07_reference_f8.json`; `test_rrc1_…` renamed
  `test_rrc1_t10_answers_six_and_fails_t10_c3_under_rrc_and_t08` (F8-R1 to R4); `test_c3_t10_…` replaced by
  `test_f8_1_t10_meets_t10_c3_under_f8_and_fails_it_under_c3` (F8-S1 to S6); module docstring.
- B3 `tests/test_t07_v17_c3_harness.py`: the G16-b count table gains `"t07_reference_f8.json": 55`.
- B4 docstrings in `benchmarks/t07/v17/reference.py` and `scripts/m07a_rc.py`.

Do not edit `docs/derivations/` (the generator, the documents, the spec), `src/`, or any other test. If the amendment
text cannot be applied as written (a count or an assertion is false when measured), stop and report the measured
number; do not adjust the assertion.

## Facts established

- On 6a0c587b `tests/test_t07_v17_reference.py` plus `tests/test_t08_w2_surface_digest.py`: 219 passed, 15 failed,
  all T10-C3 (six offered ids served, five expected): `test_g16b_reference_run[V17-T10-*]`, `test_rrc1_…[*]`,
  `test_c3_t10_…[*]` over five clients (python, cli, http, mcp-stdio, mcp-http).
- `t07_reference_f8.json` sha256 `2e1dccec4c73…`; the generator's `--check` passes with GC-20 11/11.

## Acceptance (judged on this alone)

`tests/test_t07_v17_reference.py`, `tests/test_t07_v17_c3_harness.py`, `tests/test_t08_w2_surface_digest.py`,
`tests/test_m07a_surface_chain.py` (if present), `tests/test_t07_*.py` in full, `tests/test_f8_*.py`,
`tests/test_t05b_literal.py`: 0 failed (report passed/skipped counts per command); ruff check and ruff format --check
clean on the touched files; mypy clean on `benchmarks/t07/v17/scorer.py`; tree clean.
