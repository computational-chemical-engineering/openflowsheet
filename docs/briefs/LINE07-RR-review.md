# LINE07-RR-review: the reviewer pass on wp/RR (reviewer)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Advice only: write the
review file and commit it on wp/RR; edit no source or test. Budget about 150k context; read by `git diff`, `sed -n`,
`grep -n`. Report 200-300 words.

## What to review

Branch `wp/RR` in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr`, head 52422b51, on top of wp/PERF
65c67bcd: commits 139960ba (diagnosis), 4772d340 (the rule, `src/openflowsheet/phase/multiphase.py`), 98034a60 (tests,
`tests/f5/test_rr_stop.py`), 126fbd4d (`compiler_sha256` re-pin), 52422b51 (proof). Review the source and test diff
(`git diff 65c67bcd..52422b51 -- src tests`), not the 52-operand fixture's contents or the tools under `scripts/rr1/`.

## Against

- The binding rulings: codex RR-1 (`docs/derivations/RR-1-codex.md`, Q1, Q2) and codex RR1-Q
  (`docs/derivations/RR1-Q-codex.md`, Q-a, Q-b, Q-c), both on main; the briefs `docs/briefs/LINE07-RR1.md` (task 2's
  rule) and `docs/briefs/LINE07-RR1b.md`.
- ADR 0080 (accepted; `docs/adr/0080-pre-1.0-numerics-policy.md`): D2 kept exact, D4.7 (the hand-written move report),
  D7.12 (`compiler_sha256` moves).
- The engineer's decisions RR1b-1 to RR1b-6 in `docs/RR_DECISIONS.md` (lines ~118-175), RR1b-1 above all (at the
  1e-15 gradient stop a failed KKT test takes another pass instead of refusing).

## Questions

1. Does the code implement both rulings exactly (the rank taken from the final post-hold scaled lstsq; flat first only
   for π > S, rank < |F| and some |ρ| > τr, with a feasible nonzero descent after clipping; the π ≤ S order unchanged;
   the 2(π+S)ε64 r_p test at every exit; nonconvergence a FlashError at both callers before any record or removal;
   never consuming an unconverged β)?
2. Are RR1b-1 to RR1b-5 sound (can any of them accept an off-KKT β or loop)? Is RR1b-6 a correct D7.12 move?
3. Do the tests verify what they claim: the negative control refused, the 52 cases at high-precision KKT and the
   vertex, rank cutoff both sides, a nonunique minimiser, permutations, forced failure at both callers?
4. The measured facts (`docs/RR_DECISIONS.md` proof section): F5 capped calls 903 -> 0 (native 2253 -> 0), discrete
   closure results unchanged, the state bitwise equal on both backends, the π ≤ S calls bitwise. Is the evidence
   enough, or is a case missing?

## Output

`docs/reviews/RR-review.md` on wp/RR: numbered findings, each must-fix, should-fix or note, with `file:line` and a
concrete failure scenario. Commit it (named path, prefix `RR review:`). Report: the counts per class and each
must-fix in one line.
