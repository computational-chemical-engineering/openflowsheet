# LINE07-X09-WO1: X09 premise and loader (tests only)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
No push, never `git stash`, no edits under `src/`. Budget about 80k context. Commit named paths only, trailers
`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150-250 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, head ad64bd4f. Registration
`docs/derivations/X09-registration.md` (§3 property method and data, §15 work-order table row 1).

## Task

1. `tests/x09/__init__.py` (empty, if the other `tests/<pkg>/` directories have one) and `tests/x09/conftest.py` with
   a session fixture `x09_reference` that loads `benchmarks/x09/reference.json` (path relative to the repository root,
   resolved from `__file__`) and returns the dict; and a fixture `m01_records` that returns
   `[(ident, record), ...]` for the lock `composed.pr-c1-v1`, exactly as `tests/f4/test_cubic_pr.py:258-261` `_m01()`
   does (`legacy_lock("composed.pr-c1-v1")`, `lock.components("mixed")`, `lock.record(sha)`; copy its imports).
2. `tests/x09/test_x09_premise.py`, the WO1 premise of assertions A2-A13:
   - (a) `parameters_from_records` (`src/openflowsheet/methods/cubic_pr.py:93`) binds all five m01 records (H2, N2,
     NH3, Ar, CH4, in lock order) without raising, and binds NH3 alone (`[r for r in records if r[0] == "NH3"]`).
   - (b) NH3's record sha256 is `83fbd253f84885a6e97384c41c35db06f9200e5cae7848e8d4b335d02bb1f79f` (as
     `benchmarks/f6/coverage-bases.yaml:40` lists it): read the sha from `lock.components("mixed")`.
   - (c) The reference's `constants` match the method: `constants["records"] == "benchmarks/m01/components.yaml"`,
     `constants["kij"] == "0"`, and `constants["R"]` equals the R that `cubic_pr.py` uses (find its constant by
     `grep -n "8.314" src/openflowsheet/methods/cubic_pr.py`; compare as strings or with `float(...) ==`).
   - (d) The NH3 parameters' critical temperature, critical pressure and acentric factor equal the record's entries
     exactly (`==`), read from the bound `CubicParameters` (inspect its fields in `cubic_pr.py`).
   If (a) raises, **STOP**: do not copy or re-type any record; report the exception text.

## Acceptance (judged on this alone)

`python -m pytest -q -p no:cacheprovider tests/x09` all pass (report the count); `ruff check tests/x09` and
`ruff format --check tests/x09` clean; one commit on wp/X09 naming X09-WO1; a line `DECISION X09-WO1-<n>` in
`docs/X09_DECISIONS.md` only if you had to choose something not stated here. `git status` clean at the end.
