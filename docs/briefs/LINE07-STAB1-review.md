# LINE07-STAB1-review: the one reviewer pass on wp/STAB1 (STAB1 + FL1 + VS1, fast lane)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read "Fast lane": this is
the single review the card allows, in place of derivation checks per fix; wall-clock time matters, so prioritise).
Advice only: write `docs/reviews/STAB1-review.md` and commit it on wp/STAB1; edit no source or test. Budget about 150k
context; read by `git diff`, `sed -n`, `grep -n`. Report 200-300 words: must-fix (with the failing case), should-fix,
notes, and a verdict on each listed ruling (uphold / reverse, one line each).

## What to review

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1`, branch `wp/STAB1`, head 61db6b48. Diff the
source and tests against the merged base: `git diff f713c95d..61db6b48 -- src tests scripts/stab1_census.py
scripts/vs1_*.py` (f713c95d = wp/RR's head, already reviewed as RR-review; its merge is f01eef21). Priority order:
1. `src/openflowsheet/verify/` (VS1: `tpd_search.py`, `phase_check.py`, `stream_point.py`, `audit.py`,
   `v2_certificate.py` incl. the merge resolution at f01eef21) and `material/model.py` (`open_claimed`): can a wrong
   state certify? (D1.1 binding, D5 parent rule, D7 independence: `tpd_search.py` must not import `openflowsheet.phase`.)
2. `src/openflowsheet/phase/multiphase.py` (FL1 `_early_union`: gates G1-G4, A1-A5; fallback bit-identical).
3. `src/openflowsheet/phase/trials.py`, `stability.py` (STAB1: job 2, skip rule S, 64-m coverage, 64-n).
4. The re-take (4fb1537d, 633ac45a): every re-pin has a cause; exact pins on BLAS paths carry the PINNED_ON guard.

## Against

ADR 0064 Amendment 5 (STAB1) and Amendment 4 (FL1), ADR 0081 (VS1), all Accepted 2026-12-16; ADR 0080 D2, D4, D7.12.
Build logs: `docs/STAB1_DECISIONS.md`, `docs/FL1_DECISIONS.md`, `docs/VS1_DECISIONS.md` (grep the ids below).

## Rulings to uphold or reverse (orchestrator's, `docs/LINE07_DECISIONS.md` 2026-12-16)

- STAB1-WO1-4: exact-float ties between trial ends (HO-z5-500, 2.2e-16).
- a72e36bb: an unsupported stability reason (incl. `near_critical`) reaches the phase report as `unsupported` instead
  of raising.
- FL1-WO1-4: an absent-component solid counts as uncovered (union rejected, fallback decides).
- VS1-WO1-Q1: a verifier witness beats a solver `within_tau_beta` (row fails). VS1-WO1-Q2: no search on pure solids at C > 1.
- VS1-WO2: the exact-reuse poison test's reason `claim_unbound(T)` filed under E-VS1-9.3's seam; VS1-WO2-Q1.
- VS1-WO3-Q2: the six `test_v2_certificate_routing` id sets gaining `stream_point.V/L` registered as an expected class.
  VS1-WO3-Q1: E-VS1-12.5 tested at x[L~P] + 1000.
- VS1-WO4-Q1: E-VS1-10.7's ambiguous case passes (condensate tm about 5e-10 below τ_tm), xfail strict, a recorded miss:
  keep, or change the reference shift? VS1-WO4-Q2: F5 and FB-04 as RC preflight cases.
- STAB1-close-5: the census's 3 witnesses at mutated test states are not decisive.

## The open STOP: STAB1-close-Q1 (A12 cost band), decide it

A12: v2 − v1 ≤ 15 % of v1 face evaluations on F5. Measured +17.6 % at the head (380 -> 447, 15 tests, job 2 at 10)
and +17.6 % on the STAB1-only base e94c384f (14 634 -> 17 208; 560 -> 595 tests; job 2 at 251, skipped at 344). The
derivation predicted +1 490 (+10.2 %) (`docs/derivations/STAB1-trial-coverage.md` §6.4, §12 Q8: "if it exceeds 12 %
the band is re-argued here, not widened in the test"). Absolute cost now: 67 evaluations on a 3.45 s F5 cold run.
Say why the prediction missed (35 more tests? job 2 cost per test about 10 on the base vs 6.7 at the head?) and give
the band that should stand, with its argument.
