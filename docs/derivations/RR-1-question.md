# RR-1: the Rachford-Rice stop test (K1 pilot finding K1P-F1), question to codex, 2026-12-14

Facts (pilot/K1P 8d15e63c, `docs/K1P_DECISIONS.md` on that branch, "Finding K1P-F1"):
- F5 (decanter) cold: every RR call ends within 10 iterations or runs to the 500-iteration cap; none between. The
  stop test `max|g| <= 1e-15` (`src/openflowsheet/phase/multiphase.py`, `_rachford_rice` :369, loop :397, test :402; Newton step `_rr_newton` :488) is never met on the
  capped calls. Reference (Python): 2738 calls, 903 at the cap = 451 500 of 461 076 RR iterations (98 %).
- C++ PR evaluate (81x faster per call, agreement 4.4e-14 scaled, discrete results equal) moves x by 1 ulp
  (1.9e-16 relative) and with it which calls stall: 4088 calls, 2253 at the cap; F5 cold 166.7 s native vs 106.2 s
  Python. Estimate (profile, not measured): K1 at an unchanged trajectory 106 -> about 70 s; an RR stop test the
  iteration can meet 106 -> about 45 s.
- Design note `docs/derivations/PERF-P2-design.md` §7.4 M-RR (deterministic Jacobi pseudo-inverse) does not address
  the stop test; ADR 0079 D4.1's RR gate expected 0 cap exits.
- A second finding: `tests/.../test_boundary_diagnostics::test_f_b1_the_logged_reproducer_ends_on_the_carrier` ends
  BOUND_BLOCKED on Python and CONVERGED on native.
- Policy now (ADR 0080, accepted): algorithmic changes judged by tolerance plus equal discrete results, not bitwise.

Questions:
Q1. What stop test for `_rachford_rice` should replace `max|g| <= 1e-15`: scaled (relative to which scale), a rounding-floor
    stall exit (no decrease of the objective or of |g| over k steps; Newton decrement at eps level), or both? Name the
    exact rule so a cap exit becomes a real failure, not the normal path at the rounding floor.
Q2. Does a stall exit at the rounding floor risk accepting a wrong phase split (pi > S, near-vanishing phases)? Which
    targeted cases must the change be tested on?
Q3. F_B1: is CONVERGED on native a defect or an improvement, and what decides it?
