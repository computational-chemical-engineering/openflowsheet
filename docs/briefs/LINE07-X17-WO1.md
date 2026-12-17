# LINE07-X17-WO1: X17 kinds, vocab-v2, parameter set, premise (X17 registration §13 row 1)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, especially "Pre-1.0 policy", "Code health"
and "Before any push"). No push. **Never use `git stash`.** Budget about 100k context. Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Another engineer works on wp/X11 at the same time: keep your test runs
serial (no `-n`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **ec3569d7** (main with
E0 merged). Authority: `docs/derivations/X17-registration.md` on this branch (decisions 1-3, §13 row 1, Q1 and Q4,
assertion A1's inputs), ADR 0019 Amendment 20 and the X17 amendments of ADR 0062/0063/0068 (Accepted). Read the
registration by section (`grep -n '^#'`). Reference values: the JSONs the registration names (`x17_reference.py
--check` reproduces them, §15).

## Task

1. `schemas/units.json`: the new kinds of decision 2.
2. `methods/vocabulary.py`: vocab-v2 as decision 2 states it.
3. The `x17-transport-v1` parameter-set record beside the Wilson set (decision 3), in the Wilson set's form.
4. `tests/x17/conftest.py` reading both reference JSONs; tests for Q1 and Q4's premise and A1's inputs binding.
5. **Watch identity:** the record SHA of every m01/l01 component must stay unchanged. If a file you edit is hashed
   (`compile/structure_v2.py` COMPILER_MODULES, `registry/builtin`), a digest moves: **STOP** and report which, with
   the cause, before re-pinning anything. Log choices as DECISION X17-WO1-<n> in `docs/X17_DECISIONS.md`.

## Acceptance (judged on this alone)

The new tokens validate; the record SHA of every m01/l01 component unchanged (show the check); the new tests pass; F0
(`python scripts/corpus_identity.py --check`) PASS; `scripts/registry_builtin.py --check` clean;
`tests/test_f1_builtin_identity.py` passes; the LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) pass; ruff and mypy on touched files. Code health: run
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` before the last
commit and report the summary line; a rise needs a logged DECISION with its reason. Report the head SHA and counts.
