# CENSUS-2: the sources that CENSUS did not search (`sonnet-implementer`)

Worktree `.claude/worktrees/census`, branch `wp/CENSUS`. Rules, counting rules and definitions: `docs/briefs/CENSUS.md`. Context 200k tokens, hard stop. Do not spawn sub-agents yourself. Do not push.

## State

CENSUS (0e7a08e73) gives 48 distinct cases (54 more unsure) and 33 comparisons in 3 families. That is a lower bound: the sources below were not searched. Its script, row format and check stay as they are; you add rows, and correct a row only when its source says otherwise.

## Search, in this order; commit after each group

1. F4 to F8: `docs/design/F4*`, `F5*`, `F6*`, `F7*`, `F8*`, `docs/derivations/F*`, and the reference files these name under `benchmarks/` and `tests/`.
2. X13, X17, X11, X10G, X05, X06: `docs/derivations/X*-registration.md`, `X13-spec.md`, `X13-rulings.md`, and their reference files.
3. M01 to M07, E01, L01: their specs in `docs/derivations/`.
4. Reference values of T01 to T04, T07, T08 and the RRC pairs under `benchmarks/`.
5. `evidence/*/*/manifest.json`: by a script, not by reading. List every manifest that names a comparison with another program, or a case id the census lacks; open only those.

Work by `grep` and line ranges: find the table of cases, take its rows, go on. Do not read a document whole.

## Rules in addition

- Use the families already there. Add one only when none fits, and name it in the report.
- The choices under "What could count either way" stay open. Put rows that depend on them under `unsure` and name the choice in `note`. A reviewer of the design lane rules on them later.
- A comparison counts only with a recorded verdict that you have opened. An agreement with an independent solver or program (for dynamics, for example, IDAS) that has no `AGREE` verdict is listed as `unsure`, with its source: these matter most for the gap in families.

## Deliverables

The rows; `docs/roadmap/1.0-census.md` rewritten in place with the new counts, gaps and an honest "not searched" list, at most 120 lines; the test still passes.

## Acceptance

`python scripts/case_census.py --check` exits 0; `tests/test_case_census.py` passes; `ruff check .` and `ruff format --check .` are clean.

## Report

200 words: the printed summary line before and after, per group how many rows were added, possible comparisons outside the three families with their sources, and what is still not searched.
