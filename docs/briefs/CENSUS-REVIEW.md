# CENSUS-REVIEW: the ruling and the rows (`reviewer`)

Worktree `.claude/worktrees/census`, branch `wp/CENSUS`, head 8e1016034 and later. Context 250k tokens, hard stop. Do not spawn sub-agents yourself. Do not push. You change nothing but your report, `docs/reviews/CENSUS-review.md` (at most 120 lines).

## Object

`docs/roadmap/1.0-census-ruling.md` (the definitions and the plan), `benchmarks/case-census.yaml` (the rows), `scripts/case_census.py`, `docs/roadmap/1.0-census.md` (the public page). The originals: `docs/roadmap/1.0-contract-draft.md` section 3, blueprint section 14.6, `docs/implementation-plan.md` section 6.1, the registrations and comparison records that the rows name.

For every statement about a source: is each statement what the original itself says?
A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many statements you checked, of about how many, and which you could not decide.

## Questions

1. **The route of the column comparisons.** The 17 RC rows were solved by `solve_column` (the kernel), not from a revision, and all 17 column comparisons rest on them. The ruling asks for "a route that a user has". Do these comparisons count under the ruling's own words? Is the same column also solved from a revision, and has that result been compared with the kernel's, so that the comparison carries over? If not,
   what is the true number of comparisons, and what is the cheapest repair (for example: the same registered columns run from a revision and compared with the recorded numbers of the other programs)?
   The same question for the other 14 comparisons (S09 and S10 flashes, units, recycles): by which route was each of our numbers made?
2. Are the definitions what an expert reader of the public claim would expect? Name any that is too lenient or too strict, with the rows it moves.
3. Draw 20 counted rows at random (say the seed) and check each in its originals: components, topology, method, kind of expectation, independence of that expectation, route.
4. Does the public page say anything stronger than the evidence?
5. The plan (section 6): is any target tolerance or "independent" claim unsound? Do not check the tools' documentation again beyond what you need.

## Report

300 words: must-fix items first, each with file and line; the number of comparisons and cases that you would sign for; what you checked of how much; the commit id.
