# CENSUS-RULE: what counts toward C08 and C09, and the plan for the gaps (`specifier`)

Worktree `.claude/worktrees/census`, branch `wp/CENSUS`. Rules: `docs/LINE08_RULES.md`. Context 250k tokens, hard stop. Do not spawn sub-agents yourself. Do not push. No production code.

## Facts

- `docs/roadmap/1.0-census.md` and `benchmarks/case-census.yaml` (c34c4d48a): 50 distinct cases, 110 more unsure; 33 comparisons, 8 unsure, in 3 families, with BioSTEAM, DWSIM and IDAES. Asked: 100 cases; 25 comparisons over 5 families and 2 implementations (blueprint section 14.6; draft rows C08, C09).
- Every counted comparison is on synthetic component data.
- `docs/roadmap/1.0-contract-draft.md` section 3 defines "distinct case" and "comparison", not "case family". The draft binds nothing until the user has reviewed it.
- IDAS agrees on 8 dynamic cases (`docs/reviews/REL080-verdicts.md:135`, met), but both integrate the same rows, and there is no `AGREE` verdict.

## Rule on

1. "Case family": a definition, and the list of families.
2. Each open choice in the census page's table: property and phase-equilibrium states, unit-level cases (T05, X13), optimisation problems, studies. One sentence of reason each. Judge by what a reader of "100 scientifically distinct cases" would take it to mean; the number that results is no argument.
3. Whether an independent integrator on the same equations is an "independent implementation" in the sense of C09, or evidence of another kind.
4. What of this changes a definition the user must approve: mark it, with a default.

## Plan for the gaps

At most 15 rows: the comparisons and cases that close the gaps best, with real components and real property methods first, in families that have none (recycle networks, dynamics, thermal cycles, reactors). Per row: the case, the other program (free and scriptable first), what is compared, the tolerance to be registered
beforehand, the step 2 package it belongs to or "none", and the effort in work orders. Do not run anything.

## Deliverables

`docs/roadmap/1.0-census-ruling.md`, at most 150 lines, committed. The rows of the census are changed afterwards by a build-lane agent, by your ruling.

## Report

200 words: the rulings, the counts they lead to as an estimate, the five most useful comparisons, and what only the user can decide.
