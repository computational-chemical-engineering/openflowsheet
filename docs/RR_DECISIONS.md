# RR build decisions (LINE07 RR1: the Rachford-Rice stop test, K1P-F1)

Brief `docs/briefs/LINE07-RR1.md` (on `main`); ruling codex RR-1 (`docs/derivations/RR-1-codex.md`, Q1, Q2). Branch
`wp/RR` from wp/PERF 65c67bcd in `.claude/worktrees/rr`. Each DECISION is isolated in the commit that introduces it.

## RR1-Q1: the diagnosis (codex Q1 "first log ... check 40-digit KKT")

**Verdict: the capped calls are NOT at KKT. They are far outside the scaled bound (5.5e14 units of (π+S)εr, |g_p|/r_p
about 0.61), so the cause is not the 1e-15 tolerance. The brief's stop applies: no rule is implemented, no tolerance
moved, no source line changed on this branch.**

How (reproducible; tools committed under `scripts/rr1/`, env of the brief, Python path, `OPENBLAS_NUM_THREADS=1`):
`scripts/rr1/record.py <pkl>` solves F5 (`benchmarks/x08/changeset.json`, `default`) in one process and records every
`_rachford_rice` call (operands, result, `_rr_direction` passes); `scripts/rr1/analyse.py <pkl>` replays every call
through an instrumented copy of the algorithm (checked bitwise against the recorded β: **0 mismatches of 2738**) and
logs pass kinds, holds, (|F|, lstsq rank), repeated β, line-search halvings, binary64 and 40-digit KKT;
`scripts/rr1/table.py` writes the table below and `tests/f5/data/rr1_f5_capped_operands.json` (the 52 distinct capped
operands, hex, with β at the cap and the minimiser); `scripts/rr1/probe.py` the minimiser and the variants below.

Census (F5 cold, wp/PERF 65c67bcd, outcome CONVERGED, wall 103.6 s in-process with the recorder):

| quantity | value |
|---|---|
| RR calls / passes | 2738 / 461 076 (K1P-F1: 2738 / 461 076, equal) |
| shape (π, S) of the calls | (2,2) 1627, (1,2) 208: none capped; **(3,2) 903: all capped** |
| pass histogram | ≤10: 1829; 11-84: 6 (K1P-F1's "none in between" is 6 calls); 500: 903 |
| exits | gradient stop (1e-15) 1835; cap 903; `direction None` 0; line-search exhaustion 0 |
| capped: pass kinds | (N) 451 500, (Fl) 0, (C) 0; hold re-solves 0; (|F|, rank) = (3, 2) on every pass |
| capped: line search | 0 halvings on every pass (λ = 1 accepted, F decreases) |
| capped: repeated β | none (500 distinct iterates in every capped call): no cycle, a slow zigzag |
| capped: distinct operands | 52 (repeats 3 to 96; every one has z = (40, 60)) |
| capped: KKT at the cap | binary64 v/((π+S)εr): 5.53e14 to 5.54e14; **40-digit on all 52 distinct: 5.53e14 to 5.54e14**; 0 within 3 |
| fast calls: KKT | binary64 max 0.75 units (all 1835 within 2) |
| exact minimiser (all 52) | β = (0, Σz, 0): slot 1 (1/φ the largest in both components) alone; 40-digit KKT ≤ 0.128 units |
| F(β at cap) − F(minimiser) | 60.5 to 61.1 (|F| ≈ 300): the capped β is not a rounding-level miss |

The 52 distinct capped operands (first 24 by first call; all 52 in the fixture; units (π+S)εr):

| call | repeats | z | β at the cap | passes N/Fl/C | holds | (\|F\|, rank) | repeated β | v64 units | KKT40 units | max\|g\|/r |
|---|---|---|---|---|---|---|---|---|---|---|
| 30 | 3 | (40, 60) | (23.7127, 29.3285, 25.4608) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 31 | 3 | (40, 60) | (23.592, 29.3835, 25.3907) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 32 | 3 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 33 | 15 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 34 | 15 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 35 | 15 | (40, 60) | (23.1304, 29.5866, 25.1522) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 36 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 37 | 15 | (40, 60) | (23.1337, 29.5852, 25.1538) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 38 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 39 | 15 | (40, 60) | (23.1304, 29.5866, 25.1522) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 40 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 41 | 15 | (40, 60) | (23.1337, 29.5852, 25.1538) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 42 | 15 | (40, 60) | (23.1352, 29.5846, 25.1545) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 43 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 44 | 15 | (40, 60) | (23.1304, 29.5866, 25.1522) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 45 | 15 | (40, 60) | (23.1352, 29.5845, 25.1545) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 46 | 15 | (40, 60) | (23.1352, 29.5846, 25.1545) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 47 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 48 | 15 | (40, 60) | (23.1337, 29.5852, 25.1538) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 49 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 50 | 15 | (40, 60) | (23.591, 29.3839, 25.39) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 71 | 6 | (40, 60) | (23.7127, 29.3285, 25.4608) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 72 | 12 | (40, 60) | (23.592, 29.3835, 25.3907) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 73 | 12 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |

**Mechanism.** These are π = 3 > S = 2 calls: the drum's three FLUID slots on the support {W, H} (HO has no feed, so
`z[on]` drops it). h = A diag(z/E²) Aᵀ has rank 2; F is linear along null(Aᵀ) and the gradient has a large
component there (the minimiser is a vertex, two slots at zero). Measured (`scripts/rr1/trace.py <pkl> 30`): |q|
decays from 1e-2 to 1e-4 over 500 passes with period-2 sign flips (about 0.99 per pass), so (N) applies every pass,
and (Fl), the pass meant for exactly this, is never reached. Reading, not proved: lstsq's minimum-norm step lives in
range(DhD) of the β-dependent Jacobi scaling, so the range iteration has no fixed point that Newton converges to
quadratically. Round 4's premise "the controller does not reach π > S (TP holds π ≤ C before substitution)" is
contradicted: C counts HO, S = |support| does not. A singular-step / active-set problem, as codex Q1 anticipated;
raising the tolerance would accept a β with |g|/r ≈ 0.6.

**Consequence beyond speed.** At the exact RR, `_substitution` would drop slots 0 and 2 (β = 0 ≤ τ_β n) on these 52
operands; at the capped β it keeps three slots of about (23.6, 29.4, 25.4). Any correct fix therefore changes the
substitution's set decisions and removal records on F5 (codex Q2's "closure decisions"), not only the pass count.

Probes (not product code, `scripts/rr1/probe.py`):

| variant | 52 capped operands | 1835 fast calls |
|---|---|---|
| today | 500 passes, KKT40 5.5e14 | ≤ 84 passes, KKT ≤ 0.75 |
| V1: (Fl) before (N) whenever some \|ρ_p\| > τ r_p | 8 passes, KKT40 ≤ 0.128 | sample of 263: 7 changed, some to the cap with KKT 3e17 (rejected) |
| V2: (Fl) before (N) only where lstsq truncated (a singular value of DhD below 1e-14 σ_max) and some \|ρ_p\| > τ r_p | **8 passes, KKT40 ≤ 0.128** | **all 1835 bitwise unchanged**, ≤ 84 passes, KKT ≤ 0.79 |

## Questions for codex (RR1 stopped here; nothing below is decided)

- **RR1-Q-a (the pass order for π > S).** Proposed default: V2 (take the flat pass first when lstsq truncated and ρ
  exceeds τ r), then codex RR-1's rule as written (accept iff every v_p ≤ 2(π+S)ε r_p at every exit; a repeated β,
  a cycle or an exhausted search outside the bound is not success). Evidence: the table above; V2 leaves every
  rank-full call bitwise unchanged on F5. Alternative: an active-set step for π > S (at most S positive slots), or a
  fixed (β-independent) scaling for the projection. Needs: codex's ruling on the pass order.
- **RR1-Q-b (nonconvergence).** What `_rachford_rice` returns when the rule refuses: a raise that `solve_set`'s
  fallback treats as `_NotDescentError`-like, or a FlashError for the attempt. Proposed default: an explicit
  `_RRNotConvergedError` that `_substitution`'s callers treat as a failed substitution (the attempt's existing refusal
  path), the outer fallback unchanged. Moot on F5 under V2 (every call accepted), live for the negative control.
- **RR1-Q-c (the substitution's set decisions move).** Fixing these 52 operands removes two slots per call in SS on
  F5; F5's outcome, phase set {FLUID, FLUID.2, FLUID.3} and VERIFIED must then be re-proved (codex Q2), and F0 may
  move under the pre-1.0 policy. Not run: it depends on Q-a.

## Not done at RR1 (closed by RR1b below)

RR1 stopped at the brief's Q1 stop: tasks 2 to 4 were left for RR1b (`docs/briefs/LINE07-RR1b.md`).

## RR1b: the rule, the tests, the proof (codex RR1-Q, `docs/derivations/RR1-Q-codex.md` on main)

Commits: the rule 4772d340, the tests 98034a60, this record and the proof tools (`scripts/rr1/record_b.py`,
`compare_b.py`, `reached_b.py`) in the commit that adds this section. The diagnosis tools above (`probe.py`,
`analyse.py`) reproduce RR1-Q1 at 139960ba only (`_rr_newton` now also returns lstsq's rank).

**The rule** (`multiphase._rachford_rice`, `_rr_kkt`, `_rr_direction(flat_first=)`, `_RRNotConvergedError`):
codex RR-1 Q1's projected KKT test (v_p ≤ 2(π+S)ε r_p, no tiny-positive cutoff) at every exit; codex RR1-Q a's
flat-first pass for π > S where the final post-hold lstsq's own rank is below |F| and some |ρ| > τr, taken only if
the clipped step is a nonzero descent; codex RR1-Q b's routing at both `_substitution` callers in `solve_set`.

- **DECISION RR1b-1 (the gradient stop off KKT).** The 1e-15 gradient stop is one exit; where the KKT test fails
  there (possible only for π + S ≤ 2, τ < 1e-15), the loop takes another pass instead of refusing: the pass logic
  and the safeguarded search are unchanged and every later exit applies the test. Alternative: refuse at once.
  Reversible by: replacing the fall-through with `raise refused("gradient stop", beta)`. No F5 call reaches it.
- **DECISION RR1b-2 (a repeated iterate).** A β seen before in the call (bytes) is a cycle (a pass is a function
  of β alone): accepted if the KKT test holds there, else `_RRNotConvergedError("repeated iterate")` at once,
  not at the cap. No recovery step (no new numerics). Alternative: run on to the cap. Reversible by: dropping
  the `seen` set.
- **DECISION RR1b-3 (an exhausted line search).** 60 halvings without acceptance: β (unchanged) is returned if the
  KKT test holds at it, else refused. Codex's text ("an exhausted search outside the bound") reads this way.
- **DECISION RR1b-4 (S in π > S).** S is the RR operand's component count, `z[on]`, the components with z_i > 0
  (codex "S positive support"); `flat_first = pi > components` in `_rachford_rice`.
- **DECISION RR1b-5 (the error type).** `_RRNotConvergedError` is a plain `Exception` (as `_NotDescentError`), not
  a `FlashError`, so it cannot pass a FlashError handler unconverted; `solve_set` converts it at both call sites
  to `FlashError("successive substitution: Rachford-Rice <reason>, KKT residual <worst v/r>")` or
  `"fallback substitution: ..."`, before any record or removal.

**Proof** (F5 = `benchmarks/x08/changeset.json`, F1 = `benchmarks/f5/fb04/changeset.json`, default policy, one
process each, `OPENBLAS_NUM_THREADS=1`; before = 139960ba, the same `src` as 65c67bcd; native = pilot/K1P
8d15e63c with its scratch build, `OFS_KERNEL=native`, its `multiphase.py` equal to 65c67bcd's, after = the same
tree with the rule's `multiphase.py`; walls are in-process with the recorder, not timing samples):

| quantity | Python before | Python after | native before | native after |
|---|---|---|---|---|
| RR calls (shapes (2,2) / (3,2) / (1,2)) | 2738 (1627 / 903 / 208) | 2420 (1627 / 117 / 676) | 4088 (1627 / 2253 / 208) | 2420 (1627 / 117 / 676) |
| capped / refused | 903 / 0 | **0 / 0** | 2253 / 0 | **0 / 0** |
| passes | 461 076 | 10 512 (max 84) | 1 136 076 | 10 512 |
| KKT at 40 digits, all calls, units (π+S)εr | max 5.5e14 | **max 0.787** | n/a | as Python (same operands but 4) |
| SS removals (intermediate) | 52 (51 FLUID.3, 1 FLUID.2) | 286 (165 FLUID.3, 118 FLUID.2, 3 FLUID) | 52 | 286 |
| closure-witness solves (`_closure_within_tau_beta`) | 120, all None | 120, all None, same slot sets | 120, all None | 120, all None |
| `flash_face` calls through `phase.flash` | 10 | 10, same slots, T bitwise | 10 | 10, same, T bitwise |
| final drum set / outcome / VERIFIED | FLUID+FLUID.2+FLUID.3 / CONVERGED / yes | equal | equal | equal |
| solution state | sha b227104b9943 | **bitwise equal** | sha a90428786552 | **bitwise equal** |
| certificate checks, phase report | | equal | | equal |
| wall in the recorder, s | 105.4 | 35.8 | 163.9 | 5.2 |

- **Intermediate SS removals vs the final set.** Every new removal is in the 117 three-slot SS calls of the
  closure-witness solves (π = 3 > S = 2): at the exact RR minimiser (a vertex) the first substitution keeps one
  slot (3 → 1, 117 times; 4 one-slot SS calls follow each, 468 = 676 − 208), where the capped β kept three
  (3 → 3, then Newton and the fallback: the 786 other (3,2) calls before). Each of the 120 witness solves returns
  None (not converted) before and after, so the drum's stable three-phase set, the closure decisions and every
  flash result are unchanged: **no discrete closure result changed (no STOP)**.
- **π ≤ S unchanged:** all 1835 pre-rule fast calls replay bitwise under the rule (81 kept as a fixture).
- **Newly reached operands:** 4 (all one-slot), 3 Python, 1 native, in `tests/f5/data/rr1b_f5_reached_operands.json`,
  all within the rule. Native vs Python after: the same RR census; state differs by 1 ulp in I~h (1.86e-16), as
  before the rule (K1P).
- **F1:** no RR call (FB-04's method has none); state, certificate and VERIFIED equal (sha b77e8241d5f9 both).
- **F0:** `scripts/corpus_identity.py --check` PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105,
  M9 42/42: F0 does not move.
- **DECISION RR1b-6 (the compiler digest moves; ADR 0080 D4.7 report by hand).** ADR 0060 D3 hashes the source
  bytes of `COMPILER_MODULES`, `phase/multiphase.py` among them, so any edit to the RR moves `compiler_sha256`:
  8746d30f1b835287f10ee8cab1698876a02858662cbb1bf1654a2f34fa8f13e4 -> 0f86f837f4e06d1463a5a9f1c513532e0762bfc54c7ed89de7a3468a4f070578.
  With it move every v2-compiled `structural_sha256`, the `model_version` suffix and the bundle digests: F5
  40719449f116 -> d26110be8c39 (model_version FSR2-d9d65463f660@fedc13404859 -> @12bed38d2c97), F5 native
  bd94a97bc5c5 -> 369c1d56444d, F1 99f933ab3705 -> ca6c96056cf6. Discrete results equal and solution states
  bitwise equal on all three (table above); F0 PASS; the surface suites pass. Reason: the commit's own edit
  (D4.3: explained by the commit). Re-pinned in `tests/f6/test_structure_v2.py` (126fbd4d, isolated) under the
  pre-1.0 policy (a working pin, equal discrete results). For the `reviewer`.

**Suites** (wp/RR at 98034a60 plus the re-pin, Python path, one thread): `tests/f5` 457 passed, 13 xfailed
(24 min); `tests/x08 tests/f6 tests/test_t03_phase*` 596 passed, 1 xfailed, 1 failed before the re-pin
(`test_the_compiler_digest_is_pinned`, RR1b-6), 7/7 of `test_structure_v2.py` after it; surface suites
(`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) 2545 passed, 28 skipped;
`tests/test_f1_builtin_identity.py` passed, `scripts/registry_builtin.py --check` clean (94 descriptors).
ruff (check, format) and mypy clean on `phase/multiphase.py` and `tests/f5/test_rr_stop.py`.

**F5 cold wall**, one sample (no timing job; a POL gate job was running, load 3.7; `taskset -c 3`, plain CLI
solve, `OPENBLAS_NUM_THREADS=1`): **36.4 s**, CONVERGED, VERIFIED (before: 103.6 to 106 s, K1P-F1 and RR1).

**Not done / for the design lane.** The native wall after the rule (5.2 s in the recorder, from 163.9 s) is a
recorder number, not a timing sample. No question is open for codex: no discrete closure result changed.


## RR-fix: the review's fix round (codex RR-REV-1, `docs/derivations/RR-REV-1-codex.md` on main)

Brief `docs/briefs/LINE07-RR-fix.md`; findings in `docs/reviews/RR-review.md`. **The rule's edit** (findings 1, 2,
8, one commit): the π > S flat-first pass −ρ/d goes first only if no component points out at a zero β (no clipping),
and is a nonzero descent; otherwise the original (N)/(Fl)/(C) order (not a refusal). Post-hold rank, the ρ threshold,
strict descent and the step-length limit for positive β unchanged. `_rr_kkt` returns (False, inf) unless β is finite
and ≥ 0 and E and r are finite with E > 0; v = r = 0 is no violation (worst 0, not nan). `_rr_direction`'s None is
"no direction" (the caller applies the KKT test).

- **compiler_sha256 (ADR 0080 D7.12):** 0f86f837f4e06d1463a5a9f1c513532e0762bfc54c7ed89de7a3468a4f070578 ->
  45b1e19e4c62be8db108946ca7a3002948ba52cd9cd7fe722640e929784512cc, the rule's edit commit (RR-fix), edited
  `src/openflowsheet/phase/multiphase.py`; pin re-taken in `tests/f6/test_structure_v2.py` in that commit.
- With it move the v2-compiled `structural_sha256` (bundle digests and `model_version` suffix follow): F5
  d26110be8c39 -> 4440b6fdd78f, F5 native 369c1d56444d -> 8ab5e54d1d50, F1 ca6c96056cf6 -> e932c17f3397; reason: the
  commit's own edit; discrete results equal, states bitwise (proof below). For the `reviewer`.

**Finding 1, measured** (seeded probes as the review's, OpenBLAS 1 thread): at 52422b51 the δ sweep (200 (3, 2)
operands per δ, `default_rng(7)`) refuses 32, 55, 61, 93, 80, 74, 82, 74 at δ = 1e-3, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9,
1e-11, 1e-13 (the review's numbers, reproduced), after the fix 0 at every δ (KKT40 max 2.08 units); a 2400-operand
sweep (3,2), (4,2), (4,3), (5,2), (5,3), (6,3) × δ in {1e-3, 1e-7, 1e-9, 1e-13} (`default_rng(11)`): 434 refused
before, 0 after (KKT40 max 2.06). The review's hex trace: 500 passes, residual 0.33331692024119436 before; (0, 1, 0)
after (codex's result). **lstsq bound re-measured:** max 8 calls over the 52 capped operands and max 8 over the 312
permutations (codex: 8); `<= 8` kept and now also asserted per permutation. (The review's "up to 16" was its own
variant, not the ruled one.)

**Tests** (03deadb1): 10 captured operands refused at 52422b51 (`scripts/rr1/capture_fix.py`, δ = 1e-3, 1e-7, 1e-13
on (3, 2), 1e-7 on (4, 2)) plus the hex trace (`tests/f5/data/rr_fix_near_duplicate_operands.json`), KKT40 ≤ 3
units (finding 9; measured max 0.943, lstsq 11 to 18 calls); the trace reaches (0, Σz, 0); a direction-level
fall-through (−ρ/d out at β_1 = 0: (N), where 52422b51 took the clipped (1e-6, 0)); a hold case (pre-hold rank 2 <
|F| = 3, post-hold rank 2 = |on|, ρ 1.2e6 τr above by rounding): (N); `_rr_kkt` on overflow, NaN, inf, negative β
and v = r = 0; the drum PH test asserts 0 refusals. Discrimination: 14 new tests fail on 52422b51's src; the hold
test fails on a pre-hold-rank mutant (the rest pass there). The hold test's descent precondition (−ρ/d a descent)
is rounding-dependent and not asserted: on another BLAS it may not discriminate, but it cannot fail spuriously.

**Refusal census (finding 5)**: `_RRNotConvergedError` constructions and every `FaceFlash` (records; slots, T and
amounts as hex) per test over `tests/f5 tests/x08 tests/f6` (in-process only; a census plugin, both trees as
`git archive` copies, 52422b51 and 21ce0d38):

| | 52422b51 | RR-fix |
|---|---|---|
| refusals, real | **2**: `test_within_tau_beta.py::test_c2_iii_ph_sweep[1e-08-2-stable]` (500 passes, 0.1025), `[1e-06-2-stable]` (500 passes, 0.9692), both swallowed, the tests passed | **0** |
| refusals a test forces (negative controls) | 5 (`test_rr_stop.py`: stalled control, repeated iterate, no direction, 2 forced) | the same 5 |
| `FaceFlash` built | 2339 in 274 tests | 2339 in 274 tests; records equal in 274/274, records + slots + T + n bitwise in 274/274 |
| suites | f5 459 passed, 13 xfailed; x08+f6 589 passed, 1 xfailed | the same |

So the two refusals the review predicted were swallowed without changing any flash result.

**Proof** (`scripts/rr1/record_b.py`, one process, `OPENBLAS_NUM_THREADS=1`; baseline = the RR1b "after" records,
52422b51's `multiphase.py`; native = pilot/K1P 8d15e63c's tree with the fixed `multiphase.py`, `OFS_KERNEL=native`):

| quantity | Python 52422b51 | Python fix | native 52422b51 | native fix |
|---|---|---|---|---|
| RR calls (2,2)/(3,2)/(1,2) | 2420 (1627/117/676) | equal | 2420 | equal |
| capped / refused | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| passes | 10 512 | 10 512 | 10 512 | 10 512 |
| every RR call's operands, β and pass count | | **bitwise equal (2420/2420)** | | **bitwise equal** |
| SS removals; closure witnesses; flashes | 286; 120 all None; 10 | equal | equal | equal |
| outcome / VERIFIED / phase sets | CONVERGED / yes / FLUID+FLUID.2, FLUID+FLUID.2+FLUID.3 | equal | equal | equal |
| solution state | sha b227104b9943 | **bitwise (max rel 0)** | sha a90428786552 | **bitwise** |
| certificate checks, phase report | | equal | | equal |

F1 (FB-04): no RR call; state b77e8241d5f9 bitwise, certificate and VERIFIED equal. F0 PASS (M1 50/50, M2-M5 61/61,
M6 85/85, M7 52/52, M8 105/105, M9 42/42). `tests/test_t03_phase*.py tests/f5/test_rr_stop.py
tests/f6/test_structure_v2.py` 107 passed at 03deadb1; `tests/test_f1_builtin_identity.py` 6 passed;
`scripts/registry_builtin.py --check` clean (94 descriptors); surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`) 2545 passed, 28 skipped at 03deadb1. ruff (check, format) clean on the touched files; mypy
(`MYPYPATH=src`) clean on `phase/multiphase.py` and `tests/f5/test_rr_stop.py`. No timing sample (brief).

## RR-close (LINE07-RR-close.md)

- **DECISION RR-close-1 (work-package id `RR`).** The manifest schema's `work_package` pattern did not admit `RR`; the
  brief names the id per ADR 0059 D3. Appended `|RR` (ADR 0059 Amendment 4, schema, pinned pattern in
  `tests/test_evidence_manifests.py`) in one isolated commit, as PERF-1-11 did for `PERF`. Alternative: a different id
  (rejected: the brief fixes `work_package: "RR"`). Reversible by reverting that commit.
- The merge of main (749f67ef) into wp/RR (f6abebb8) had no conflict. The manifest `evidence/RR/f6abebb8.../manifest.json`
  is `tested`, never `reviewed`; its harvest (3 limitations, 0 non-pass checks) moves `HARVEST_SIZE` to (129, 1335, 191).

## RR-pins-1 (orchestrator, 2026-12-16): the fast-call bitwise pin judged on its recording kernel only

CI 49769413199 at f228f9f8: `tests/f5/test_rr_stop.py::test_fast_calls_bitwise_unchanged` failed on ubuntu-latest
(EPYC 9V74, OpenBLAS SkylakeX), ubuntu-24.04-arm and macOS with β a few ulps from the pre-rule β (every other test
passed: 24 006 on ubuntu-latest). Cause class 3 of DECISION PERF-pins-1: the OpenBLAS kernel, chosen at load time,
moves `lstsq`'s last bits. Fix: the bitwise half is judged on `x86_64/Haswell` (TR09, where the β were recorded)
only; KKT within the rule is judged everywhere. No value changed. Codehealth's debt ratchet (multiphase.py 444.7 ->
468.7) is informational (`continue-on-error`), not a leg.
