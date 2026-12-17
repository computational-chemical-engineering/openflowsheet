# RR review (design lane, `reviewer`), wp/RR at 52422b51

Brief `docs/briefs/LINE07-RR-review.md`. Reviewed `git diff 65c67bcd..52422b51 -- src tests` against codex RR-1 (Q1,
Q2), codex RR1-Q (Q-a, Q-b, Q-c), ADR 0080 D2/D4.7/D7.12 and RR1b-1 to RR1b-6. Ran `tests/f5/test_rr_stop.py` and
`test_structure_v2.py::test_the_compiler_digest_is_pinned`: 77 passed (19 s). Probes in the reviewer's scratchpad
(seeded; the reproducer for finding 1 is below). Not examined: `scripts/rr1/`, the fixtures' contents, the native
build, the suite and F0 logs (taken as reported).

**Verdict: not ready to merge.** The stop rule itself is sound: every return of a β passes `_rr_kkt` (five sites),
every other exit raises, both `_substitution` call sites convert to FlashError before any β is used, the π ≤ S order
is untouched. But the π > S flat-first pass takes a *clipped* step that is no longer flat, ahead of Newton, and
stalls a class of operands that the old order solves (finding 1).

## Findings

1. **must-fix: a clipped flat-first step starves Newton** (`src/openflowsheet/phase/multiphase.py:522-527`).
   After `first[(beta == 0) & (first < 0)] = 0` the step is no longer in H's null space (F is not linear along it),
   yet it is taken before (N) whenever `g @ first < 0`, however small. Scenario: π = 3 > S = 2 with two ln φ rows
   δ apart (two FLUID slots near a duplicate collapse, or a staged witness near a bulk slot; codex RR-1 Q2's
   "duplicate slots/rank ties"). Seeded probe, 200 operands per δ (`rng = default_rng(7)`, `ln_phi =
   normal(0, 5, (3, 2))`, `ln_phi[1] = ln_phi[0] + δ normal(0, 1, 2)`, `z = dirichlet(ones(2))`): refused under
   the rule 32, 55, 61, 93, 80, 74, 82, 74 for δ = 1e-3, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9, 1e-11, 1e-13; the old pass
   order with the rule's exits (`flat_first=False`) refuses 0. A 2400-operand sweep over (3,2) to (6,3): 115
   refusals, every one solved by the old order. Trace of one, ln φ rows
   `[0x1.5410db050ff6dp+3, -0x1.09685544f25abp+4] [0x1.5410db048e38cp+3, -0x1.09685544cdd61p+4]
   [0x1.3f46b619e7811p+4, 0x1.656d48dc4a798p+4]`, z `[0x1.1af742161cc95p-1, 0x1.ca117bd3c66d5p-2]`: 498 of 500
   passes are flat-first with a clipped component while (N) is due (|q| > τr), rank 1 of |on| = 2, max|g| stuck at
   0.5, refused at 0.333 r. Before the rule these returned a capped β; now each is a FlashError at `solve_set`,
   which `_over_limit` (:1331) and `_closure_within_tau_beta` (:1219) swallow, so a discrete closure can change
   without a failing test. **Minimal correction:** take flat-first only when −ρ/d needs no clipping at the held
   zeros (or, equivalently in the probes, stays flat after clipping: |(H·first)_on| ≤ τ r_on); otherwise the
   original order. Both variants: 0 refusals on the 2400 sweep and every δ above; all 52×6 capped permutations
   still reach the vertex, but with up to 16 lstsq calls, so `test_capped_operand_reaches_the_vertex`'s `<= 8`
   must be re-measured. **Needs a decision** (it narrows codex RR1-Q a's "feasible nonzero descent after
   clipping"): I would take "no clipping" (simplest, no extra product) and send codex the numbers above. Add
   end-to-end near-duplicate π > S tests (δ = 1e-3, 1e-7, 1e-13) asserting no refusal and KKT within the rule.
2. **should-fix: `_rr_kkt` accepts where r overflows** (`multiphase.py:463-470`). `inf <= tau * inf` is true. At
   a = [[1, 1e-310], [1e-310, 1]], z = (0.5, 0.5), β = (1, 0) (E = (1, 1e-310) > 0, z/E overflows):
   `_rr_kkt` returns (True, nan), far from the minimiser (≈ (0.5, 0.5)). Needs a ln φ spread above about 709 on one
   component, so not reached on F5, but the test is now the only certificate of a β. Fix: return (False, inf)
   unless `r` is finite. Fold into finding 1's edit (one `compiler_sha256` move).
3. **should-fix: the tests miss the branches finding 1 lives in** (`tests/f5/test_rr_stop.py`). On the 52×6
   permutations plus the reached and fast fixtures, the flat-first gate fires 312 times and falls through 0
   times: the "otherwise the original order" clause is never exercised. Nothing pins that the rank is the
   post-hold one (a pre-hold rank would pass every test). Every π > S test is shape (3,2); none has π − S ≥ 2.
   The rank-cutoff tests are direction-level on a 2×2 matrix only. Add a direction-level fall-through case, a
   hold case where pre-hold rank < |F| but post-hold rank = |on|, and one (4,2) operand.
4. **should-fix: the drum PH test cannot see a refusal** (`test_rr_stop.py:334-359`). `recorded` appends only
   returned β; a refused π > S call raises past it into `solve_set`'s FlashError handling and the flash can still
   end on three FLUID slots. Count refusals in `recorded` and assert 0, which pins the proof's "refused 0".
5. **should-fix: the refusal census covers F5 only** (`docs/RR_DECISIONS.md` proof). Refusals are new behaviour on
   every multiphase flash and are swallowed at :1219 and :1331 (recorded as text at :1541, :1634). Count
   `_RRNotConvergedError` over the `tests/f5 tests/x08 tests/f6` runs after finding 1's fix (expect 0, or list
   them) and state that the flash `records` are equal (D2.8 covers refusal paths). The rest of the proof (F5 903
   → 0, native 2253 → 0, state bitwise on both backends, 1835 π ≤ S calls bitwise, closures unchanged) is
   sufficient for F5.
6. **note: the "no removal recorded" asserts are vacuous** (`test_rr_stop.py:293, 309`). `_substitution` writes
   only to the local `records`, discarded on raise; `removals` is appended only on `_VanishedError`, which these
   tests never raise. The property holds by construction; the FlashError match is the real check.
7. **note: RR1b-6 is a correct D7.12 move except "the pin re-taken in the same commit"**: the pin is in 126fbd4d,
   so 4772d340 and 98034a60 fail `test_the_compiler_digest_is_pinned` (a bisect hazard; do not rewrite history).
   Finding 1's edit moves the digest again: re-pin in that commit.
8. **note: `_rr_direction`'s docstring** (`multiphase.py:496`) still calls None "converged"; it is now "no
   direction" and the caller applies the KKT test. Fix with finding 1's edit.
9. **note: RULE = 2 at 40 digits is stricter than codex's 3(π+S)εr gate** and not implied by the binary64 test: a
   random (3,2) operand passed the rule at 2.05 units at 40 digits. The fixed operands keep today's tests
   deterministic (max 0.787); use 3 for newly captured operands.
10. **note: the trigger is the shape π > S** (ruling, RR1b-4). A π ≤ S rank-deficient H (two confined slots on one
    component, `_substitution` :652-655) keeps the old order; the probe converged (KKT 0.07 units), and a stall
    there is now refused, not returned. No action.

## RR1b-1 to RR1b-5

Sound. RR1b-1: at |g_free| ≤ 1e-15 every free r_p ≈ 1 and the held slots give v = 0, so the KKT test can fail
there only for τ < 1e-15 (π + S ≤ 2), as stated; the later exits bound it. RR1b-2: a pass is a function of β
(`value` is recomputed from β), so a byte repeat is a true cycle. RR1b-3 and RR1b-4 follow the rulings. RR1b-5:
`_substitution` has no other caller and both sites are wrapped. No exit returns a β off KKT apart from finding 2.
Every loop is bounded (500 passes × 60 halvings, ≤ π hold re-solves).
