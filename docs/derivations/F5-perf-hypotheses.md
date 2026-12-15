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
