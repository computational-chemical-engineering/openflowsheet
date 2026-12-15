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

---

## Verdicts (appended after each test)
