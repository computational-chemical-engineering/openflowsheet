# CENSUS-3: the census by the ruling (`sonnet-implementer`)

Worktree `.claude/worktrees/census`, branch `wp/CENSUS`. Rules: `docs/LINE08_RULES.md`. Context 200k tokens, hard stop. Do not spawn sub-agents yourself. Do not push.

## Task

Carry out CR-1 to CR-6 of `docs/roadmap/1.0-census-ruling.md` (40a5410fd), section 5, with the definitions of its sections 2 to 4, in `benchmarks/case-census.yaml`, `scripts/case_census.py`, `tests/test_case_census.py` and `docs/roadmap/1.0-census.md` (at most 120 lines; it says in its first line that the ruling's defaults are used and that the user has not yet approved them).

The ruling's numbers (61 cases, 31 comparisons, the table of section 2, 19 real cases, 0 real comparisons) are expectations. Set every row by the definition, then count. If a count differs, report the rows that cause it and leave the count as it falls. Do not set a row to reach a number.
If the ruling does not decide a row, leave it `unsure` and list it.

## Acceptance

`python scripts/case_census.py --check` exits 0; the new controls fail as CR-2, CR-4 and CR-5 say, each in a test; `tests/test_case_census.py` passes; `ruff check .`, `ruff format --check .`; `codehealth diff --base main --head HEAD` by the command in `docs/LINE07_RULES.md`, "Code health".

## Report

200 words: the printed summary lines, every difference from the ruling's numbers with its rows, rows left `unsure` and why, the gates' lines, the commit id.
