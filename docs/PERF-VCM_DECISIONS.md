# PERF-VCM decisions

Purpose: the build DECISIONs and FINDINGs of PERF-VCM work orders on `wp/PERF-VCM` (brief
`docs/briefs/LINE07-PERF-VCM-a.md`; card `ofs-line07-perf-vcm-1` A). Append-only.

## PERF-VCM-a Part 1: evaluation-count audit (no `src/` change)

- **FINDING PERF-VCM-1** (2026-12-19, at b66f2a78, TR09, thread pins 1). Script
  `scripts/perf_vcm/count_evaluate.py` (reproduces every number here; ~38 s instrumented) on
  `scripts/w3/q7_probe.py`'s two stages: `precheck` (probe only, outside `run_v2_compiled`) and the run.
  `CubicPR.evaluate` calls (store misses) 16 986 = precheck 5 781 + run 11 205; P1-2 proxy requests 21 397
  (`evaluate_point` 13 166, `_at` 5 478, `_held_points` 1 600, `_least_gibbs_root` 740, `implicit_rows` 114,
  `_born` 105 (all hits), `_saturation` 103, `enumerate_roots` 49, `_one_phase` 42). Distinct exact keys
  `(face, phase, T, P, n)` over the whole probe 9 573; 89 flash stores (precheck 25, start 14, solve 22,
  certify 28); misses per flash median 7, max 2 659. Native flash calls: 75, all with distinct
  `(point, input bits)` (no whole-flash repeat P1-1 could have caught).

  Kinds over the probe: **new 9 573**, **cross-flash repeat 6 299** (a key an earlier flash's store held,
  recomputed because P1-2's store died with that flash), **repeat outside any store 1 114** (a key seen
  before, recomputed by a direct face call: the contract's `test_set` 649, `implicit_rows` 116,
  `evaluate_root` 121, `enumerate_roots` 33, `phase_outputs` 28, ...). In the run alone (11 205): new 6 693,
  cross-flash 3 456 (start -> solve 3 232, certify -> certify 206, solve -> solve 15, start -> start 3),
  outside a store 1 056. Exact repeats are **40 %** of the run's calls (4 512).

  | stage (run) | calls | new | cross-flash | outside store |
  | --- | ---: | ---: | ---: | ---: |
  | start: `_target_flow` (detached sibling) | 2 882 | 2 843 | 3 | 36 |
  | start: other | 33 | 25 | 0 | 8 |
  | solve: `_open` at x0 | 2 866 | 12 | 2 840 | 14 |
  | solve: Newton line search `residual > screen` | 3 205 | 2 487 | 238 | 480 |
  | solve: Newton `residual` | 36 | 0 | 0 | 36 |
  | solve: `converged` (stability at the answer) | 327 | 0 | 0 | 327 |
  | solve: `converged > settle` | 199 | 30 | 169 | 0 |
  | certify: `point_checks` | 1 526 | 1 254 | 202 | 70 |
  | certify: other | 131 | 42 | 4 | 85 |

  | site (whole probe) | calls | new | cross-flash | outside store |
  | --- | ---: | ---: | ---: | ---: |
  | `trials.evaluate_point` | 12 642 | 7 072 | 4 909 | 661 |
  | `multiphase._at` | 1 750 | 1 072 | 605 | 73 |
  | `trials._held_points` | 1 641 | 942 | 644 | 55 |
  | `multiphase._least_gibbs_root` | 267 | 160 | 107 | 0 |
  | `tpd_search._evaluate` (verifier) | 201 | 181 | 0 | 20 |
  | `implicit_rows` / `evaluate_root` / `enumerate_roots` / `phase_outputs` | 307 | 6 | 3 | 298 |
  | other (8 sites) | 178 | 140 | 31 | 7 |

  By point: `beta_12#xp` 7 981 and `separator_start:S12` 5 318 (13 299, 78 % of the probe); next
  `stream_point:S13` 486 (certify), the `T_*#xp` points ~150 each, every other point <= 147. By route:
  `_spec_bracket` 13 074 (7 606 new), `_bracketed` 1 175, `_tp` 835, contract `test_set` 670, `_spec_edge` 215.

  **Why ~13k trial evaluations for 16 streams and 2 Newton iterations.** One point does it: S12's C_active > 1
  βP edge (`beta_12#xp`, the separator's β* = 0/1 point). `_spec_bracket` bisects T over the method's box to
  1e-12 relative: **43 cold TP flashes**, each a stage-wise `_tp` with its full tangent-plane test (64
  `tangent_plane` calls per edge flash: the trial set's wilson/near_pure jobs on FLUID; ~42 evaluations per
  test, the set solves included), then `_spec_edge`'s ln W solve: **2 659 evaluations per edge flash** (3 558 requests, 899 in-flash
  hits). The run flashes that edge three times: the start's `separator_start:S12` on the detached sibling,
  the solve's `_open` of `beta_12#xp` at x0 at **the same bits** (2 659 keys, 2 840 cross-flash repeats with
  the `_born` and test re-reads), and once more in the first Newton line search at a new z (2 653, all
  new). The precheck repeats the first two (5 318, probe only). Everything else (14 other flashing points,
  certify's 28 flashes) is ~2 900 calls.

  **Reusable versus new.** Exact repeats a wider store can take without changing any trial: the start ->
  `_open` bracket (2 659 + the T_7/T_8/T_9 opens, 3 232 in all), certify's re-reads (206), the in-solve 15,
  and the 1 056 direct-face repeats if those sites read the same store. Genuinely new: 6 693 in the run,
  of which the Newton-iteration edge bracket (2 653 at a new z) is the one big item; only a different
  bracket (a warm start or a narrower box, changing which trials run) would remove it: a design-lane
  question, not taken here.

## PERF-VCM-a Part 2: exact reuse of the repeats (no trial dropped, skipped or reordered)

- **DECISION PERF-VCM-2** P1-2's store lives with the provider, not the flash call. `NativeProvider`
  holds `exact_store` (one dict, born empty in `__init__`); `native_flash` and `claimed_flash` hand it to
  `reusing_face(face, store)`, so every native flash on that provider reads one store: the run's solver
  model and its detached siblings (the start's seeds), which share the provider by construction
  (`MaterialModel.detached`). The key, the frozen values and the switch are unchanged. Invariants:
  **I1** the key is P1-2's exact bytes `(phase, shapes, T, P, n)`; the face is implicit and fixed, one
  immutable `CubicPR` per provider (read-only arrays, `pure_evaluate`), so a stored value is never read
  under another parameter set, material model composition or EOS face: a different method, lock or
  substream is a different `compose_native` call and so a different provider with its own store (the
  only sharers are `detached()` siblings, same lock, same compositions, same face object). **I2** the
  verifier's models come from `fresh_material()` -> `_Material.fresh()` -> `compose_method`: new
  providers, stores born empty (tested: `tests/w3/test_perf_vcm_store.py`, and P1-1's poison test still
  passes). **I3** proved below. **I4** `native.py`, `flash.py`, `reuse.py` are compiler modules:
  `compiler_sha256` moves by construction, nothing served. **I5** a raising `evaluate` stores nothing (the
  proxy code is unchanged). **I6** values frozen at insertion, as before. **I7** work counts move: F5's
  drum flash `CubicPR.evaluate` on 415 -> 333 (its earlier keys are already in the provider's store;
  off 644 unchanged), `PR_DISTINCT` re-pinned in `tests/test_perf2_ab.py` in the same commit. **I8**
  unchanged premise; the A/B on VCM is bitwise. Memory: the store grows with the provider (VCM run: 6 693
  distinct keys over the solver's provider); no bound added. Alternative: a store per `MaterialModel`
  (misses the start -> `_open` repeat, which crosses the detached sibling) or per solve via a
  `ContextVar` scope (global state). Reversible by: reverting the commit (the per-call store is
  `store=None`).
  Measured on the probe: `CubicPR.evaluate` 16 986 -> 10 719 (run 11 205 -> 7 781); distinct keys 9 573
  unchanged (the trial point set is the same); cross-flash repeats 6 299 -> 32.
- **DECISION PERF-VCM-3** The model's own reads of an opened native point use the same provider store:
  `MaterialModel._evaluate_face` (`_face_solve`, `implicit_rows`) and `_native_test` (`track`,
  `test_set`) take `_reading(provider)` = `reusing_face(provider.face, provider.exact_store)` instead of
  the bare face. These are the contract's evaluations and stability tests at the solved state, which
  repeat the flash's own last set solve and test at the same bits (FINDING PERF-VCM-1: 1 056 direct-face
  repeats in the run, `test_set` 649 of them). Same functions as inside the flash, which already take the
  proxy, so frozen values are no new premise. I1-I8 as PERF-VCM-2 (one provider, one face; a delegated
  face has no `pure_evaluate` and is not wrapped). Left direct: `phase_outputs` (ADR 0081 D3 compares
  the solver face's outputs with a fresh face's, so it recomputes), `evaluate_root`, `open_tracking`,
  `phase_face`, the claim's scalar `test_set` and every verifier-side call (the verifier's own
  `tpd_search`). Probe: 10 719 -> 9 847 (run 7 781 -> 6 927), distinct keys 9 573 unchanged, F5 drum
  counts unchanged (on 333, off 644). Reversible by: reverting the commit.
- **DECISION PERF-VCM-CH-1** (code health, LINE07-CH-1): `codehealth diff --base main --head HEAD` debt over
  touched files 244.80 -> 244.90, all of it `MaterialModel._evaluate_face` 49.1 -> 49.2 (nloc 111 -> 112): the one
  line `reading = provider_face(provider)` (DECISION PERF-VCM-3). Inlining the call at its two uses instead
  breaks a call line past E501 and makes ruff explode the call to seven lines; the store lookup itself went to
  `phase.reuse.provider_face` (shared with `flash.py`). Paydown: a split of `_evaluate_face` (nloc 111,
  cognitive 60 on main; no registered item found), proposed to the orchestrator for the code-health list.
- **DECISION PERF-VCM-4** `_born` (W3-D2-1) left as it is: on VCM all 105 of its evaluations are P1-2 hits
  (FINDING PERF-VCM-1, no `_born` miss), and on F5's drum the 4 are hits on the on path; it costs only on the
  reuse-off path (`PR_CALLS` 644 stays). Passing the witness's evaluation through to `_born` is a phase-logic
  change (W3-CI1-perf2-1's alternative) with no on-path gain. Reversible by: the W3-CI1 alternative.
- **FINDING PERF-VCM-2** (results at the PERF-VCM-a head, TR09, thread pins 1). Probe `CubicPR.evaluate`
  16 986 -> 9 847 (run 11 205 -> 6 927, -38 %), distinct keys 9 573 both, probe JSON bit-equal but for walls.
  Unprofiled wall of `run_v2_compiled` (q7_probe SUMMARY), alternating, three each: before (b66f2a78) 24.6,
  24.5, 24.3 s, median 24.5 s; after 16.2, 16.1, 15.9 s, median 16.1 s (-34 %). What remains: the new edge
  bracket in the first Newton line search (2 653 new evaluations) and the start's one (2 659): a warm-started
  or narrower edge bracket would change which trials run, so it is a design-lane question (not done).
- **DECISION PERF-VCM-PIN-1** (I4, registered code-hash move; not a served digest): the four edited compiler
  modules move `compiler_sha256` ea1fbb08 -> 31cdf471 (`tests/f6/test_structure_v2.py` `COMPILER_SHA256_PIN`) and
  with it `model_version`, so the PERF fresh-sample certificate digests move: F1 cold/replay 0a70a0b3 ->
  6476a265, F5D d1e9a415 -> fa29486b, F4 (legacy) unmoved (`tests/test_perf2_reconstruct.py` `PERF_VCM_MOVED`,
  first in `CERTIFICATE_MOVED`). Evidence: `benchmarks.perf.run --mode count --pilot` at base (b66f2a78 src)
  and head, same host: x, checks, outcome, status, Newton counters and refusal equal on all four samples;
  F1's certificate (525 leaves) and state documents differ in `/model_version` alone. F0 PASS (M1-M9 all) and
  `coverage_matrix --check` clean at the head, so no `without_<pkg>` registration was needed.

## Review (docs/reviews/PERF-VCM-review.md on main 58ff4e4a: sound, no must-fix)

- **DECISION PERF-VCM-RV-S1** (orchestrator): S1 fixed. The job-route test reads the bundle's
  `solution-state.json` and asserts the start's state (S2 Cl2 = HALF_CL2; S3 Cl2 and R-100 xi 0.0), so an earlier
  EVALUATION_ERROR cannot pass it. `tests/w3/test_w3_start_typed.py`: 2 passed.
- **DECISION PERF-VCM-RV-D1** (orchestrator): the provider store stays unbounded within a run. Measured by the
  reviewer on one VCM run at 952a563e: 5 394 entries, 28.4 MB values + 2.4 MB keys (about 5.7 kB per entry), peak
  RSS 163 MB, about 15 MB per new edge bracket, freed at the run's end. A cap is added only if a registered case's
  store passes 500 MB. Alternative: an LRU cap now (changes work counts, not values). Reversible by: a cap in
  `NativeProvider`. Correction to PERF-VCM-2's "6 693 distinct keys over the solver's provider": that count
  includes about 1 300 verifier keys; the solver's store holds 5 394.
- **DECISION PERF-VCM-RV-N2** (orchestrator): the stale "within one call" comment at `methods/cubic_pr.py:240-242`
  is fixed with the next edit of a compiler module (CH07 edits `material/model.py`, a compiler module), not alone:
  a comment-only edit would move `compiler_sha256` once more. N1 and N3 noted, no action.
