# FIT-1: refuse what the run cannot handle (`sonnet-implementer`)

Worktree `.claude/worktrees/fit`, branch `wp/FIT`. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`. Context 200k tokens, hard stop. Do not spawn sub-agents yourself. Do not push.

## Task

Build the work order FIT-1 of `docs/roadmap/1.0-format-fit.md`, section 5, with its assertions F1 to F6 word for word, and change the probe in `docs/design/prototypes/fit/` as it says. Log choices in `docs/FIT_DECISIONS.md` (new). The four rules R1 to R4 below it are not yours.
Three test modules are named there as possibly affected (`tests/f7/test_held_bases.py`, `group_method.py`, `tests/prisma/test_isotherm_admission.py`). If a test that passes today must change its expectation, show why the new refusal is the right answer there; if it is not clear, stop at that point and report.
The stream table's pattern (F6) is a frozen schema (plan 2.2): ADR 0068 gets an amendment, Proposed, of a few lines, which quotes the FIT page.

## Acceptance

F1 to F6 as tests in `tests/test_format_fit.py`, through the public route; the tests of the touched files and `tests/f4` to `tests/f7`, `tests/prisma`, `tests/x13` pass (wide runs through `~/.cache/line07/wide.sh`); `scripts/corpus_identity.py --check`, 0 rows moved; generator checks that cover a touched file; `ruff`, `mypy` as `scripts/check.sh` has it; `codehealth diff`.

## Report

200 words: what changed with file and line, tests whose expectation changed and why, the gates' printed lines, open points for the design review, the commit ids.
