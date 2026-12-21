# Review W3-CI1-F3: the PB-B hint blocker fix (reviewer, one pass)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Report 200-300 words.
Advice only: do not edit or commit code. Write the review to `docs/reviews/W3-CI1-F3-review.md` in the worktree and
commit that one file.

## Scope

The diff of work order W3-CI1-F3 on wp/W3, in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`:
`git diff 467db003..<head named in the work order's log>`. The work order's log: the section `## W3-CI1-F3` at the end
of `docs/W3_DECISIONS.md`. Its brief: `docs/briefs/LINE07-W3-CI1-F3.md` on main.

The design it implements: `docs/derivations/W3-round1-rulings.md` §24.4 and §24.5 (lines about 2511-2600 on wp/W3;
`grep -n '^### 24'`), which amend §8 step 1. Read §24.1, §24.4, §24.5, §24.6 only.

## Questions (answer each: holds / must-fix / should-fix, with `file:line`)

1. `phase/contract.py` `_Run.blocked`: does the hook count exactly the blockers whose recorded direction is still
   negative after the exactly-zero-step entries are cleared, with an exact comparison and no tolerance (§24.4)? Can a
   genuine bound block now go uncounted, or a non-blocking entry still count, on any input?
2. Is the residual/Jacobian path untouched, and does the change alter any phase-attempt outcome on the reference host
   other than the PB-B hint case (the engineer reports existing test outcomes unchanged; check the claim's basis)?
3. Does F3-N1 actually inject the Prescott blocker set independent of the BLAS kernel, and would it fail at 3e103665?
   Is F3-N2 a real control (passes both before and after for the right reason)?
4. E (`tests/f6/test_route_derived.py:178`, 1e-15 -> 1e-12) and F2 (§24.3's assertions replacing the count pin): do
   the edits match §24.2 and §24.3 exactly, with no check relaxed beyond what the ruling states?
5. Any `COMPILER_SHA256_PIN` move: is the cause the one logged, per corrigendum LINE07-W3-S3-WO-1?

Do not re-run the full suite; run the new tests and any test whose basis you doubt, with
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1.
