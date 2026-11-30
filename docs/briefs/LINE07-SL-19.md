# LINE07-SL-19: the slice's end-to-end harness `scripts/slice_e2e.py` (S-1 to S-8)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 100k context; at the cap
commit what is complete, write where you stopped in `docs/F8_DECISIONS.md`, and end. Commit named paths only,
trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed
(no `-n`); run long jobs in the background through `.claude/skills/line07/run.sh <name> <command...>` (one summary
line; log in `~/.cache/line07/<name>.log`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD 44c622a1 (tree clean).

## Task

Write `scripts/slice_e2e.py`: one script that checks the slice exit S-1 to S-8 exactly as
`docs/derivations/LINE07-slice.md` §5 (line 212 on) states them at this head, with its errata, and prints one line
per check (`S-n PASS|FAIL <key numbers>`) and a last line `SUMMARY slice_e2e PASS|FAIL <n>/8`. It writes its scratch
under a `--work <dir>` argument (default a fresh temp dir) and its full detail to a JSON file there. It never edits the
tree. It is a harness: it asserts registered criteria and does not decide them; if a criterion is ambiguous, log the
reading you took as a DECISION in `docs/F8_DECISIONS.md` (section "SL-19") and go on.

- **D-S8** (slice doc line 135): S-1, S-2, S-5 run through the **installed wheel** built at the head
  (`pip wheel --no-deps` or `python -m build --wheel`, then `pip install --no-deps --target <work>/site`), with the
  main environment's interpreter, `PYTHONPATH=<work>/site`, the working directory outside the tree, and an assertion
  that `openflowsheet.__file__` lies under `<work>/site`. S-5 runs both directions (written in the checkout,
  reproduced from the wheel; and the reverse).
- **S-2's numbers:** outlet beta, h, T, W against `benchmarks/f5/fb04/reference.json` (SL-01's registration; take
  its tolerances if it states them, else the slice's defaults: beta 1e-9 absolute, h and W 1e-9 relative, T 3e-9 K).
- **S-3** is test level: run SL-15's perturbed-start test(s) in `tests/f6/test_std_turbine.py` at the head and report
  PASS on 0 failed.
- **S-6:** the variant re-imports the s05 water payload under a project source assessed `unknown`;
  `tests/test_f8_replay_v2.py` and `tests/test_f8_v2_public.py` show how records, sources and reproduce are driven.
- **S-7:** `scripts/corpus_identity.py --check` (F0) 9/9; E-F5-1, E-F8-1, E-F8-10 by running their tests (grep the
  ids under `tests/`); the surface suites are not rerun by the script (the orchestrator judges them).
- **S-8:** exactly the text of `docs/design/LINE07-SL18-route-ruling.md` §12.5.3 (the five rows and the
  `get_stream_table` addition, with its pass rules for `step 2` and `run` rows), building each variant as
  `tests/test_f8_v2_public.py` `S8_PATHS` does. Prefer public operations (CLI or the application service the CLI
  calls) over internal functions throughout; record which you used per check.

Also add `tests/test_sl19_slice_e2e.py`: a fast test that imports the script and checks its argument parsing and
summary formatting (no full run). **DECISION SL19-1 (default, isolated commit):** add the script as one step of CI's
`clean-install` job (`.github/workflows/ci.yml`, job at about line 717) on both architectures (slice open question Q4,
default "add it at SL-19"); alternative: no CI step. Reversible by reverting that commit.

## Facts established

- SL-18f PASS at 44c622a1: `tests/test_f8_v2_public.py` 76 passed; battery 3977 passed 0 failed; F0 9/9; G17 FB-04
  identity unchanged (strings in `docs/F8_DECISIONS.md` section SL-18f).
- The public route: `solve_path` `v2_compiled`, default policy `F6-compiled-v1` (note §0 ruling 1).

## Acceptance (judged on this alone)

`run.sh sl19-e2e python scripts/slice_e2e.py --work <scratch>` ends `SUMMARY slice_e2e PASS 8/8`; the per-check lines
and the JSON's path recorded in `docs/F8_DECISIONS.md` "SL-19"; `tests/test_sl19_slice_e2e.py` passes; ruff check and
format --check clean; tree clean. A FAIL of any S-n is reported as such with its numbers; do not change source code
outside `scripts/`, `tests/test_sl19_slice_e2e.py`, `.github/workflows/ci.yml` (SL19-1) and `docs/F8_DECISIONS.md`
to make one pass: stop and report it instead.
