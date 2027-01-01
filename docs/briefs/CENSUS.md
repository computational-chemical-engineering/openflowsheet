# CENSUS: what of the evidence for 1.0 exists (`sonnet-implementer`)

Worktree `.claude/worktrees/census`, branch `wp/CENSUS`. Rules: `docs/LINE08_RULES.md`, `docs/LINE07_RULES.md`. Context 200k tokens, hard stop. Do not spawn sub-agents yourself. Do not push.

## Task

Count, by a script, the registered scientifically distinct cases and the cross-implementation comparisons, by the definitions in `docs/roadmap/1.0-contract-draft.md` section 3 (terms) and rows C08 and C09. The definitions are a draft: where they leave a choice,
count both ways and say so. Change no registry, test or definition.

## Where cases are

`benchmarks/registry.yaml` (29 cases in two families at the last look) and the registrations of other packages: search `benchmarks/`, `docs/derivations/*registration*.md`, `docs/derivations/*spec*.md`, `evidence/*/*/manifest.json`, `docs/reviews/S09-verdicts.md`,
`tests/` fixtures of an independent oracle. List what you searched; "not found" is not "absent".

## Deliverables

1. `scripts/case_census.py` with a data file `benchmarks/case-census.yaml`: one row per case with id, family, component system, topology, property method, specification set, phase regime, kind of expectation (analytic, independent, reference tool, self-generated), its source as file and
   line, and the comparison's implementation, tolerance and verdict if there is one. `--check` verifies that every source exists and holds the id, and prints one line: distinct cases, comparisons, families, implementations.
2. `docs/roadmap/1.0-census.md`, at most 120 lines: the counts per family against 100 cases, 25 comparisons over 5 families and 2 implementations; the rows that could count either way; the gaps, and which step 2 package of `docs/roadmap/roadmap.md` would fill each.
3. `tests/test_case_census.py`: `--check` passes; a row with a missing source fails.

Rules for counting: cases that differ only in values, starts, tolerances or platform are one case. Self-generated outputs never count. A typed refusal is listed apart. When unsure, do not count, and list it as unsure.

## Acceptance

`python scripts/case_census.py --check` exits 0; the new test passes; `ruff check .` and `ruff format --check .` are clean; `codehealth diff --base main --head HEAD` passes (command in `docs/LINE07_RULES.md`, "Code health"). Report the summary lines as printed.

## Report

200 words: the counts, the three largest gaps, how many rows are unsure and why, what you did not search.
