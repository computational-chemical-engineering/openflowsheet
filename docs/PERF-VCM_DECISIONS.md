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
