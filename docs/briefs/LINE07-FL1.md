# LINE07-FL1: the PH/PS flash at a phase-set change (ADR 0064 D1 amendment) (specifier)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Writes no production
code. Commit on `main` (docs only, named paths; another specifier commits on main at the same time). Budget about
200k context; read by `grep -n`/`sed -n`. Report 200-300 words.

## The question

F5's PH flash costs about 44 cold multiphase TP flashes where the textbook method needs a few Newton iterations plus
one stability test. Derive, from first principles, a PH/PS flash design that is correct at a phase-set change
(including the invariant case below), and write it as a proposed amendment to ADR 0064 D1 with numbered, falsifiable
exit tests and machine-checkable reference values.

## Read first

- `docs/derivations/F5-perf-hypotheses.md` (the cost model, tests 1-2, H6 and H7, remedies), and
  `docs/derivations/F5-REV-1-codex.md` (codex's independent review, finding 1 and its ablation numbers). These are the
  measured facts; do not re-measure them.
- ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`): D1 (:15), D8 (:100), exit tests (:117), Amendments 1 and 3.
  The code: `src/openflowsheet/phase/multiphase.py` `_bracketed` (:1605 at wp/RR f7952f53; the docstring "D1's
  bisection on T over the TP flash"), the PH boundary search above it (:1540-1600), `solve_set` (:575), `_lever`.
  Read the code at `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr` (wp/RR, the current numerics).
- ADR 0080 (accepted; D2.9 same-algorithm bitwise, D4 re-pin, D5 algorithmic changes), and `v2_certificate.py:326`
  (codex: a solver-only change fails the stock verifier on one bitwise output).

## Facts established

- F5's drum is an effective binary (HO at zero flow). Three phases at fixed P: F = C − π + 2 = 1, invariant at fixed
  P, T₃ = 335.167776 K. The TP flash's H(T) jumps at T₃; the PQ target lies in the jump.
- `_bracketed` bisects on T over a (150, 1500) K box to 1e-12 relative, each midpoint a cold `_tp`; it tries the
  fixed-set solve only when both ends' model multisets agree, which conflates two different two-slot PR regimes
  (codex). Measured: 44 TP flashes per drum PH flash = 2 + ⌈log₂(1350 / 1.82e-10)⌉.
- Codex's ablation (in memory, not a design): solving the union at the first bracket that straddles the set change
  (≤ 3.125 K): one drum flash 8.83 s → 1.44 s, TP 44 → 10, `solve_set` 219 → 28, stability tests 143 → 21, T within
  6e-14 K, stable. Its requirements for a production design: root- and model-aware set matching, a conditioned positive
  lever solution, stability, balances, fallback to the unchanged bracket, no fixture threshold; falsifiers: both sides
  of T₃, single-regime, near-duplicate cases.

## Deliver

1. `docs/derivations/FL1-ph-flash-set-change.md`: the derivation. At least: the phase rule and what it implies for
   H(T) (jump at an invariant point; kink at a non-invariant set change); the direct formulation (Michelsen 1987,
   multiphase isenthalpic flash: T and the phase amounts with the equilibrium conditions and the balances) and when
   it is well posed; the criterion for attempting the union without a fixture threshold; what guarantees the result
   is the global minimum (one tangent-plane test), and the fallback. Check the textbook citations; say which you
   verified.
2. `## Amendment 4 (proposed)` at the end of ADR 0064: decisions, exit tests with numbered assertions, the
   interaction with ADR 0080 (same-algorithm bit rule; the verifier at :326; what moves in F0 and how it is judged
   under D4/D5), and work orders for the build lane (Opus), each with an acceptance check.
3. Reference values with a generator script and `--check` (40 digits where a reference is claimed), for the T₃ case,
   both sides of T₃, a single-regime case and a near-duplicate case.

## Rejected (do not reopen)

A width threshold tuned to F5; relaxing the stability or balance checks; sharing a cache between solver and verifier.
