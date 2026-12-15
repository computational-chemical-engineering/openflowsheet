# F5 performance: hypotheses and their tests (orchestrator, 2026-12-15)

Written before the profile is read, so the tests are fixed in advance. Prompted by the user (2026-12-15, chat): "Make
a hypothesis of why the performance is so bad, and then test it. The problem of F5 might also be present, in a
lighter form in other cases." A verdict per hypothesis is appended below the line when the test has run; a hypothesis
is never edited after its test.

## Facts (measured, P1 = wp/PERF d0f64eac unless named)

- F5 (the X08 VLLE decanter, `benchmarks/x08/changeset.json`) P1 timing medians, split solve / verify (card
  `evidence/PERF/d0f64eace9d7160bfb344379b51be60c82167e7e/card.md`): cold 108.2 s = 32.9 / 73.3; warm 104.5 = 32.3 /
  72.0; c1 128.7 = 40.8 / 87.7; c2 1465.8 = 488.2 / 977.4. P0 cold 398.1 s. Aspiration (X08) 2 s.
- With the RR fix (wp/RR f7952f53, one loaded sample, not timed): F5 cold about 36 s; RR passes 461 076 -> 10 512.
- Per drum PH flash (P1 count, `docs/PERF_DECISIONS.md` :82-85 on wp/PERF): 14 937 PR calls, 5 628 distinct, 44 `_tp`,
  219 `solve_set`, 40 closures; by face 75 129 + 30 003 + 21 880 = 127 012 for the run. c1: 20 493 PR calls per drum
  flash (5 519 distinct); c2: 289 449 (5 383 distinct, 98.1 % repeats).
- Other fixtures (P1 cold, total / solve / verify): F1 2.12 / 0.075 / 0.072; F2 2.49 / 0.071 / 0; F3 1.51 / 0.039 / 0;
  F4 1.86 / 0.24 / 0; F6 36.5 and F7 337.9 have no split.

## Hypotheses (each with the test that would refute it)

- **H1. The verifier repeats the solve's phase work, unshared and more than once.** It builds fresh providers
  (D7.8) and, per stream or state point check, reruns a full multiphase flash with stability analysis; F5 has several
  such points, so verify is about 2x solve. *Refuted if* the profile shows verify's time is not in flash or stability
  code, or if the count of flash calls made from `verify/` is not larger than the solve's.
- **H2. A PH flash nests a full multiphase TP flash, with its phase-attempt enumeration and stability tests, inside
  every outer temperature iterate.** That multiplies to about 15 000 EOS calls per PH flash where a direct (T, phase
  amounts) Newton would need a few hundred. *Refuted if* the 44 `_tp` per PH flash are not one per outer T iterate, or
  if most of the 14 937 calls are not under `_tp`.
- **H3. The closure witnesses (40 per PH flash) dominate the flash.** Each re-tests stability or re-solves a phase
  set. *Refuted if* closure code holds under a quarter of the flash's EOS calls.
- **H4. c2's 98 % repeats are recomputation that exact reuse does not see** (different object identity, fresh
  provider instances, or a key that includes an iteration-dependent field), plus a path with many more phase
  attempts. *Refuted if* the repeats are within one provider instance with equal keys (then the cache misses for
  another reason).
- **H5 (the lighter form elsewhere). Small cases are dominated by a fixed cost of about 2 s cold** (imports, store,
  registry) and F6/F7's 36 s and 338 s carry the same flash structure as F5. *Refuted if* F1 cold's 2 s is not in
  import or setup, or if F7's profile has no multiphase flash in its top functions.

## Tests (cheapest first)

1. cProfile of F5 cold at wp/RR f7952f53 (`run.py --mode profile --pilot --fixture F5 --kinds cold`), grouped by
   module (`verify/`, `phase/multiphase.py` by function, `phase/stability.py`, properties): decides H1, H2, H3.
2. Count mode with call-site attribution for c2 (who calls the repeated PR evaluations): H4.
3. Profiles of F1 cold and F7 cold: H5.

Codex is asked for an independent read from the facts only (not these hypotheses): request F5-REV-1.

## First-principles cost model (added 2026-12-15 at the user's request; it frames H1-H5)

The user: "Do proper reasoning from text book first principles." H1-H5 above are candidate causes. This section is
the expectation they are judged against. Written before the profile is read.

**The problem.** F5 is one feed (W 40, H 60, HO 0 mol/s; 300 K, 101 325 Pa) into one decanter with Q and ΔP = 0
specified, with three outlets, on Peng-Robinson (`benchmarks/x08/changeset.json`). Mathematically it is one PT flash
(the feed) and one PQ flash, a PH-type flash at given P and H_in + Q, which may give three phases. Nothing else couples
the two.

**Textbook method and its cost.** References: Michelsen and Mollerup, *Thermodynamic Models: Fundamentals and
Computational Aspects*, 2nd ed. (2007), chapters on stability analysis, the two-phase flash with other
specifications, and the multiphase flash. Michelsen, Fluid Phase Equilibria 9 (1982), 1-19 and 21-40 (stability; the
flash). Michelsen, FPE 33 (1987), 13-27 (multiphase isenthalpic flash). Citations are from memory; to be checked
against the books before any figure below is quoted outward.

1. *Stability test* (tangent-plane distance): about C + 2 trial phases (Wilson-based vapour and liquid, plus
   component-rich liquid trials for LLE). Each takes successive substitution, accelerated, then a few Newton steps:
   about 10-30 fugacity evaluations. With C = 2 active components: **about 50-150 evaluations.**
2. *Multiphase TP flash, cold start* (the stepwise method: flash, test stability, add a phase, flash again): two to
   three rounds of SS/Newton on π phases (π fugacity evaluations per iteration, about 5-20 iterations) plus a
   stability test per round: **about 200-500 evaluations.** *Warm start* (same phase set, nearby T): Newton,
   3-5 iterations, **about 10-30 evaluations, no new stability test needed until the end.**
3. *PH (PQ) flash.* Nested form: an outer Newton on T with dH/dT from the inner flash's derivatives, about 3-6 outer
   iterations, the first inner flash cold and the rest warm. Direct form (Michelsen 1987, the Q-function): T and the
   phase amounts in one Newton, about 5-10 iterations. Either way: **about 300-800 evaluations, with one stability
   test at the final T.**
4. *The flowsheet.* One unit, no recycle: one solve of each flash. If the flowsheet Newton needs flash sensitivities,
   the implicit-function theorem gives them from one linear solve at the converged flash, **not** from re-flashing.
   **N_PH ≈ 1-2.**
5. *Verification.* Checking a claimed solution is cheaper than finding it: evaluate the residuals (π evaluations per
   stream point) and **one** tangent-plane test at the overall composition. All equilibrium phases share one tangent
   plane (Baker, Pierce and Luks 1982), so one global TPD search decides the global Gibbs minimum. **About 100-200
   evaluations, at most of the order of the solve; verify/solve ≪ 1 to ≈ 1.**
6. *Cost per evaluation.* PR ln φ and its composition derivatives for C = 3 is O(C²) arithmetic, about 1 μs compiled
   and **about 20-100 μs in vectorised Python**.

**Expected total:** about 10³ evaluations at about 50 μs, so **about 0.05-0.2 s** of solve plus verify. The X08
aspiration of 2 s fits this with process overhead.

**Measured, as factors** (P1 count; to be completed by the profile):

| factor | textbook | measured | ratio |
| --- | --- | --- | --- |
| PH flashes per run, N_PH (solve + verify) | 1-2 | ≈ 127 012 / 14 937 ≈ 8.5 drum-flash equivalents | ~4-8x |
| TP flashes per PH flash, N_TP | 3-6 | 44 | ~7-15x |
| phase-set solves per TP flash | 1-3 | 219 / 44 ≈ 5 | ~2-5x |
| evaluations per TP flash | 300-500 cold, 10-30 warm | 14 937 / 44 ≈ 340: every TP costs like a cold one | ~10x on the warm ones |
| time per evaluation | 20-100 μs | ≤ 108 s / 127 012 ≈ 0.85 ms (upper bound: all time charged to EOS) | ~10-40x |
| verify / solve | ≲ 1 | 73 / 33 ≈ 2.2 | > 2x |

The product of the ratios (about 10³) accounts for 108 s against about 0.1 s. So the defect is not one factor but a
stack: (a) the drum flash is repeated about 8 times per run; (b) each PH flash re-runs a cold multiphase TP flash
about 44 times, never warm-starting; (c) each evaluation costs about 10-40 times what it should; (d) the verifier
re-solves instead of checking. **Each row is a falsifiable claim:** the profile and a call-site count either confirm
the measured column or correct it, and the correction is quoted, never the guess.

**What each factor predicts elsewhere (the lighter form).** (a) and (d) scale with the number of flashes and checks,
so they should appear in any multiphase or PH case: F6, F7 and X08's other rows. (c) is per evaluation, so it should
appear everywhere, F1 to F4 included. Measure F1 and F7's evaluation counts and per-evaluation cost against the same
table.

**Tests, revised (each measures one factor):**
1. Profile of F5 cold (running): time in the EOS evaluation function and its call count, giving t_eval; time under
   `verify/` against solve.
2. Call-site count: who calls the drum PH flash and how often (solve Newton iterations, finite-difference
   sensitivities, the verifier), giving N_PH by caller; and per `_tp` call, whether it is warm (previous phase set
   and composition) or cold.
3. Per-evaluation microbenchmark: one PR ln φ plus derivative call for C = 3, in the code as is against a minimal
   numpy implementation, separating arithmetic from overhead.

---

## Verdicts (appended after each test)

### Test 1: cProfile of F5 cold at wp/RR f7952f53 (2026-12-15; profiled wall 44.7 s, unprofiled about 36 s)

Pstats: `/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/12d87324-fb3c-4a10-ad44-8481dc312f8f/scratchpad/f5prof/out/artifacts/profile-run1/F5-cold1.pstats`
(sha256 cf67609e...). Self time by group: Peng-Robinson 78 %, flash search 16 %, other 6 %.

| factor | textbook | measured (profile) | verdict |
| --- | --- | --- | --- |
| cost per evaluation | 20-100 μs | `cubic_pr.evaluate` 16 959 calls, 36.9 s cumulative = **2.2 ms/call**; under it about 850 k `__mul__`, 509 k `_dot`, 407 k `__truediv__`, 373 k `np.stack` (an operator-overloaded derivative scalar, 2-5 μs per scalar operation) | **confirmed, factor about 20-100** |
| evaluations per run | about 10³ | 16 959 | factor about 17 |
| verify / solve | ≲ 1 | `certify` 33.0 s of 44.7 s: verify/solve about 2.8 | **confirmed (H1)**: the verifier opens the material model and re-runs the full flash, in `point_checks` (2 calls, 11.5 s) and `compiled_checks` (2 calls, 11.5 s), against the solve's one (`_flash_start`, 11.3 s) |
| stability tests per run | a handful | `tangent_plane` 560 calls, 28.6 s (64 % of the run), all from `multiphase._test` | factor about 50-100 |
| outer method of the PH flash | Newton or direct (3-10 iterations) | `_bracketed`: "D1's bisection on T over the TP flash", each midpoint a **cold** `_tp` (no warm start), to `hi − lo ≤ 1e-12·hi` on the box (150, 1500) K; the fixed-set direct solve is tried only when both bracket ends have the same phase set | the outer loop is bisection (H2 as stated is refuted: it is not a nested Newton) |

**New first-principles explanation (H6), from the Gibbs phase rule.** With HO at zero flow the drum is an effective
binary (C = 2). Three-phase coexistence then has F = C − π + 2 = 1, so **at fixed P it is invariant: VLLE exists at one
temperature T₃ only**. The TP flash's H(T) has a jump at T₃, and a PQ target inside the three-phase region lies in the
jump. The two bracket ends then never share a phase set, so the bisection must close on T₃ to 1e-12 relative:
2 + ⌈log₂(1350 K / (10⁻¹² T₃))⌉ ≈ **44 cold TP flashes for T₃ ≈ 300-400 K**, each with stability tests. **P1's count
measured exactly 44 `_tp` per drum PH flash.** The direct formulation (Michelsen 1987: three-phase equilibrium plus the
mass and enthalpy balances in (T, β)) is well posed at T₃ and needs a few Newton iterations plus one stability test.
The profile shows 7 `_bracketed` calls with 205 `_tp` (29 per call on average), so not every call is a drum flash:
Test 2 below counts per call.

### Correction (codex F5-REV-1, `docs/derivations/F5-REV-1-codex.md`)

The per-drum counts in "Facts" (14 937 / 20 493 / 289 449 PR calls, "98.1 % repeats") are **P0's** (8e405f27), not
P1's; I misattributed them. At P1 (d0f64eac count-run1) the PR calls per drum flash equal the distinct ones: 5 628 /
5 519 / 5 383. **H4 is withdrawn**: its premise (repeats that the exact cache misses) does not hold at P1. The
"evaluations per TP flash" row of the cost model used the P0 figure; the profile's 16 959 evaluations per run
replace it. The 44 `_tp` and 219 `solve_set` per drum flash hold at P1 as well (codex measured them at f7952f53).

### Agreement with codex's independent read

Codex's first-ranked finding, reached separately: `_bracketed` repeats unstable fixed-set attempts and bisects to
1e-12 relative before solving the union. Its in-memory ablation on the first drum PH flash at f7952f53, solving the
union at the first bracket that straddles the set change (≤ 3.125 K): **8.83 s → 1.44 s; TP flashes 44 → 10,
solve_set 219 → 28, stability tests 143 → 21; T within 6e-14 K, stable.** c2: 9.14 s → 1.45 s. This is H6's
prediction made operational. At T₃ the union solve is the direct formulation's problem, so narrowing the bracket from
3 K to 10⁻¹⁰ K buys nothing. Codex also gives the mechanism that keeps the fixed-set shortcut failing: the bracket
compares model multisets, which conflates two different two-slot PR regimes (two FLUID slots on either side of T₃).
Codex's second finding matches H1: the verifier re-runs discovery (`compiled_checks` 11.5 s, `point_checks` 21.4 s,
of which `stream_point` 9.84 s re-flashes V and L at about 33 TP each). Those stream flashes are the other four
`_bracketed` calls.

### Test 2: TP flashes per `_bracketed` call (count mode at f7952f53, `_tp`/`_bracketed` wrapped; log scratchpad `f5count/br.jsonl`)

| call | caller | TP flashes | result | 2 + ⌈log₂(box width / final bracket)⌉ |
| --- | --- | --- | --- | --- |
| `decanter#drum` PH | solve | 44 | 3 phases, T₃ = 335.167776 K, bracket [335.16777551776613, 335.16777551794803] K (1.8e-10 K) | 2 + ⌈log₂(1350 / 1.82e-10)⌉ = 2 + 42 = **44** |
| `decanter#drum` PH | verify | 44 | same | 44 |
| `verify:decanter#drum` PH | verify | 44 | same | 44 |
| `stream_point:V` PH | verify | 33 | 1 phase at T₃, bracket 3.7e-7 K, then one set | 2 + ⌈log₂(1350 / 3.7e-7)⌉ = 2 + 32 = 34; measured 33 (the box edge evaluation is shared) |
| `stream_point:L` PH | verify | 33 | same | as V |
| `stream_point:H` PH (pure, z = [36.05, 0]) | verify | 2 | 1 phase | ends equal: no bisection |
| `stream_point:I` PH (feed) | verify | 5 | 2 phases at 300 K | one set early |

Total 3 × 44 + 2 × 33 + 2 + 5 = 205 = the profile's `_tp` count. **H6 confirmed**, by count and by bracket width.

**H7 (new, first principles): every outlet of an equilibrium stage is saturated.** V and L leave the drum as
saturated phases at T₃, so their compositions sit on a phase boundary at the stream's own (P, h). The verifier's PH
re-flash of each outlet (`stream_point`) therefore starts at a phase-set change, and the bisection closes on it (here
to 3.7e-7 K, 33 TP flashes each) before the fixed-set solve succeeds. Prediction for other cases: every flash drum,
decanter or column stage costs one boundary bisection per outlet in the verifier, whatever the phase count. Falsifier:
count TP flashes per `stream_point` call on another fixture with an equilibrium stage (F6's flashes) and on a
subcooled or superheated stream (expect ≤ 5).

**Where F5's run goes (counts × cost):** 3 drum PH flashes × 44 cold TP flashes (two of them in the verifier) + 2
saturated-stream re-flashes × 33 in the verifier, at about 83 PR evaluations per TP flash × 2.2 ms per evaluation.
The textbook budget differs by: drum repetitions 3 against 1; TP flashes per PH flash 44 against about 5 (the bisection
on an invariant point, H6); outlet re-flashes against direct evaluation at the claimed state (H7); and per-evaluation
cost 2.2 ms against about 50 μs.

**Remedies, each tied to its factor (design lane; none built):**
1. H6: solve the union (the direct (T, β) formulation) as soon as the bracket straddles a set change, with fallback to
   the unchanged bracket. Codex's ablation: drum 8.83 s → 1.44 s, T within 6e-14 K. Needs an ADR amendment of the
   flash design (D1) and the same-algorithm bit rule handled by ADR 0080 (codex: the stock verifier refuses the
   solver-only change on one bitwise output, v2_certificate.py:326).
2. H7 and H1: verify a stream point at the claimed (T, P, x) (residuals plus one tangent-plane test) instead of
   re-solving from (P, h). This keeps independence (fresh providers, no solver cache) and drops rediscovery. Needs a
   verifier ADR (independence argument).
3. Per-evaluation cost: K1 (compiled kernels, ADR 0079/0080) or a plain vectorised PR without the overloaded scalar.

### Correction to H6 (FL1, `docs/derivations/FL1-ph-flash-set-change.md` §1, §2.5; commit 1227f2a1)

Two errors in my H6 and Test 2: the drum's T box is the method's (200, 1000) K, not (150, 1500) K (the measured final
width 1.8190e-10 K = 800/2⁴² exactly; the count 44 = 2 + 42 stands, the stated formula with 1350 K does not); and the
bisection does **not** close on T₃. It closes on the band where the stability tolerance τ_tm accepts a metastable phase
set: FL1 predicts the bracket at T₃ − 2.3511e-7 K, measured T₃ − 2.3506e-7 K. The diagnosis (an invariant point at
fixed P, approached by bisection) stands; its fine structure was mine to get wrong.
