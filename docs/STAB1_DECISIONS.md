# STAB1 build decisions (LINE07 STAB1: ADR 0064 Amendment 5, trial set F5-trials-v2)

Append-only. Brief `docs/briefs/LINE07-STAB1-WO1.md` (on `main`). Branch `wp/STAB1` from ba5c69e7 (wp/RR f7952f53
plus the accepted design docs) in `.claude/worktrees/stab1`. Rules `docs/LINE07_RULES.md`.

## STAB1-WO1 (2026-12-16, opus-engineer)

Commits: 0ca62cf6 (trial set, claim, reasons, registry), a72e36bb (phase-report mapping), bbbb93e7 (tests).

### DECISIONs

- **STAB1-WO1-1** 64-l's title (108 characters) does not fit the descriptor schema's `title.maxLength` 80, and the
  amendment allows no schema change. -> `Stability trial set F5-trials-v2 (v1's jobs, ideal vapour on the largest root)`
  (78). Alternative: a schema ADR. Reversible by: one constant (`phase/trials.py` `TRIAL_SET_TITLE`) and `--write`.
- **STAB1-WO1-2** Selection and v1's behaviour. The set is chosen by `tangent_plane(trial_set=...)` (the test seam) or
  else the face's `stability_trial_set` attribute (a method's selection), else the built-in `F5-trials-v2`. With
  `F5-trials-v1` selected the claim, `tm_min`, `minima` and witness rules are v1's code path unchanged (no retention,
  no job 2, no merging); its outcomes carry the new record fields (`end`, `evaluation`) only. The one-component
  `enumerate_roots` path keeps v1's rules under either set. Alternative: v2's claim rules for v1 too.
- **STAB1-WO1-3** `application/v2_compiled_run.py` built every non-witness phase-report entry as `stable`, so a reason
  in `UNSUPPORTED_REASONS` raised in `PhaseStabilityEntry` (true already for `near_critical`). It now maps such a
  reason to `unsupported`, so `inconclusive` reaches the verifier's unsupported row (64-m) instead of crashing. Only a
  former raise path changes. Reversible by: a72e36bb.
- **STAB1-WO1-4 (open question for the design lane)** Ties are exact-float, as in v1. At HO-z5-500 with S off, job 2
  and `wilson_vapour` reach the same vapour minimum and job 2's tm* is 2.2e-16 lower (-0.022068795736634117 against
  -0.022068795736633895), so the reported witness is `ideal_vapour`; `expected.v2_skip_off.witness.trial` (exact
  arithmetic) is `wilson_vapour`. Point, tm* and result agree within tolerance; with S on (the default) job 2 is
  skipped there and nothing changes. The test records it (`FLOAT_TIES`). Choice I would make: keep exact ties (a tie
  tolerance is a numerical rule the ADR does not state). Alternative: ties within a stated tolerance go to job order.
- **STAB1-WO1-5** The `reverse` seam (Q4.A1) reverses the v1 job list; job 2 runs after them either way, because the
  skip rule reads them. Outcomes come back in job-list order.
- **STAB1-WO1-6** Retention scores only finite W with a finite score (a non-finite point cannot be compared). The
  `<point>` of the records is `(<T!r>, <P!r>)`: `trial_search_incomplete((338.0, 101325.0), FLUID: ideal_vapour,
  <gradient!r>)`, `trial_search_refused((T, P), <model>)`.
- **STAB1-WO1-7** R (job 2's "R >= 2") is the face's root-axis length, read from the v1 jobs' own evaluations (no
  extra face call); the largest present root is the last present index (= `phase_model._pick`'s count - 1 on the
  ascending cubic roots). `TrialOutcome.tm/root/ln_v` are on the reporting root; job 2 also carries `held` = (held
  root, tm* there).

### Assertions (E-F5-12) in `tests/f5/test_stab1_coverage.py`

| id | status | note |
| --- | --- | --- |
| A0 | pass | `stab1_reference.py --check` PASS (111 claims), 86 s |
| A1 | pass | WH-339/340/341 fail via `ideal_vapour` on root 2; recheck <= 1e-12; v1 forced pass |
| A2 | pass | WH-338 tm_min 0.0137120896; bubble T_double: tm_min -1.11e-15 from job 2 |
| A3, A4, A5 | pass | ten states; A5 with WO1-4's tie at HO-z5-500 (S off) |
| A6 (a)-(c) | pass | double; WO-340 superseded, rescored +0.757160158 |
| A7 | pass | WH-338 capped -> unsupported / trial_search_incomplete / inconclusive; row unsupported, UNVERIFIED |
| A8 | pass | TP WH-340: slots root 0 + root 2, beta_V 0.0068784804113639 |
| A9 | pass | PH: T 339.99806094966476 K, beta_V 0.0068633239299370; v1 forced single L1 at 341 K |
| A10 | blocked | ADR 0081 (VS1) not on this base |
| A13 (a), (b) | pass | MG feeds, MG_LLE, SYN-001: v2 == v1 forced except `trial_set`; E-F5-1/2 suites green |
| A13 (c) | pass | see counts below |
| A15 | pass | two fresh processes and the test process: identical reprs (39 reports) |
| A16, A17, A18 | pass | SB-300; refusal doubles; end-class doubles |
| A11, A12, A13 (d), A14 | WO2 | |

A13 (c) counts (tests/f5, tests/x08, tests/f6; 29 511 v2 tests): tests with a `capped` or `nonfinite` job 6, all-refused
candidate 3. All but one are this file's constructed cases; the one other is
`test_rachford_rice.py::test_c1_iii_tp_two_phases[1e-06-300.0]` (near_pure[H] capped at gradient 3.2e-8, but a
witness exists, so `fail` as before). Results outside this file: no `trial_search_*`. F5 cold/c1/c2 are WO2's.

Cost on the panel (face evaluations per test, v1 / v2 / v2 no skip): +6 where job 2 runs (WH-338..341, WO-340,
HO-z5-450), 0 where S skips; panel total 311 / 347 / 377 (+11.6 % / +21.2 %). Merging fired nowhere on the panel
(SB-300's Wilson starts z*K and z/K are not bitwise equal).

### Moved pins (not re-pinned; WO2)

| test | old | new | cause |
| --- | --- | --- | --- |
| `tests/f5/test_stability_cgt1.py::test_q5_a4_pr_lle_state` | `{o.reached}` == {0, 1} | {0, 1, None} | 64-l item 2 / 64-n: job 2 runs (superseded, recorded in the trials only); result, tm_min unchanged |
| `tests/f5/test_delegated_route.py::test_native_method_flashes_bitwise_as_before` | 6960479b... | 8337c97f... | phase-report `trial_set` word (migration impact "Moved"); v1 forced reproduces 6960479b exactly, the repr differs only in `trial_set` |
| `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` | 45b1e19e4c62... | 612a676a1361... | source self-hash over `phase/trials.py`, `phase/stability.py` (the files WO1 must edit); not a named row: for the caller to judge |
| `tests/test_f1_legacy_builtins.py::test_the_generator_check_is_clean` | 94 descriptors | 95 | the `F5-trials-v2` descriptor (D2.11) |
| `tests/fixtures/registry/builtin-sha256.txt` | 498ce425... | 7887fe75... | written by `registry_builtin.py --write` (D2.11); `--check` clean |

Suites: tests/f5 + tests/x08 + tests/test_t03_phase.py 523 passed, 2 failed (rows 1-2); tests/f5 + x08 + f6 with the
new file 1118 passed, 3 failed (rows 1-3). F0 `corpus_identity.py --check` PASS (M1 50/50 ... M9 42/42), as
predicted. ruff and mypy clean on touched files.

Not edited: `schemas/solution-certificate.schema.json`'s description lists D7's four reasons (text only; the
amendment rules no schema change).

## STAB1-close (LINE07-STAB1-close.md; STAB1, FL1, VS1 combined, card `ofs-line07-fastlane` A)

- **DECISION STAB1-close-1 (work-package id `STAB1`).** The manifest schema's `work_package` pattern did not admit
  `STAB1`; the brief names the id ("admitted as RR did"). Appended `|STAB1` (ADR 0059 Amendment 5, schema, pinned
  pattern in `tests/test_evidence_manifests.py`) in one isolated commit, as RR-close-1 did for `RR`. Alternative: three
  manifests (STAB1, FL1, VS1; rejected: the brief asks one manifest covering the three). Reversible by reverting that
  commit.

### Merge of wp/RR (f01eef21)

wp/RR f713c95d into wp/STAB1 30947e11. Two conflicts, both resolved keeping both sides: `docs/VS1_DECISIONS.md`
(add/add; wp/RR's file is byte-equal to the first 67 lines of ours, the design-lane entries, so ours stands: design
entries first, build entries after) and `src/openflowsheet/verify/v2_certificate.py` (VS1's claim capture, D3/D4, D5
with VR's `specification.<S>` rows and `phase_admissibility.phase_report` reconciliation; docstring items 1 and 5 carry
both texts; `_substream` stays deleted as VS1 left it). `v2_compiled_run.py` merged clean (VR's `specifications`).
After the merge: `tests/f5/test_vs1_*.py` 67 passed, 1 xfailed, 1 failed (E-VS1-1.1: VR's four rows, re-taken below);
`test_fl1_early_union.py -k "a13 or a16"` 4 passed; `test_stab1_coverage.py` + `test_rr_stop.py` 149 passed, 1
skipped; `tests/test_perf2_*.py` 33 passed, 8 skipped, 3 failed (PERF's pins, re-taken below). F5 after the merge:
VERIFIED, 46 (id, result): WO-VS1-4's 42 equal and in order, plus VR's `specification.n_I_W`, `.n_I_H`, `.q_decanter`
and `phase_admissibility.phase_report`, all `pass`.

### The one re-take (4fb1537d; ADR 0080 D4, cause per pin)

| pin | old | new | cause | guard |
| --- | --- | --- | --- | --- |
| `tests/f6/test_structure_v2.py` compiler digest | 45b1e19e... | b0d3d4ed... | STAB1-WO1, FL1-WO1, WO-VS1-2 edits to `COMPILER_MODULES` (D7.12) | none (source hash) |
| `tests/f6/test_fb04_verified.py` `recomposed_floats` | 11 | 48 | ADR 0081 D3: every output of each claimed phase model | none (a count of floats compared) |
| `tests/f6/test_fb04_verified.py::test_e_vs1_2_1` | 39 (id, result) | 39 equal + VR's 2 (`specification.n_feed`, `phase_admissibility.phase_report`) apart | VR merged from main after the parent fixture (bad82fdd) | none |
| `tests/f5/test_vs1_certify_claim.py::test_e_vs1_1_1` | 42 | 42 equal + VR's 4 apart | as above | none |
| `test_v2_certificate_routing.py` CR-3, CR-4 N9, CR-5 [B75, FLS-1] | failing sets | + `stream_point.V`, `.L` | ruling VS1-WO3-Q2 (E-VS1-12.1's class) | none (discrete) |
| `tests/f5/test_exact_reuse.py::test_poison_...` | fail, value > 0 | fail, value None, `claim_unbound(T)` | E-VS1-9.3's seam class (D1.1) | none (discrete) |
| `tests/f5/test_delegated_route.py::test_native_method_flashes_bitwise_as_before` | 6960479b... | 8337c97f... | STAB1 `trial_set` word | **new PINNED_ON** (LAPACK path) |
| `tests/f5/test_stability_cgt1.py::test_q5_a4_pr_lle_state` | {0, 1} | {0, 1, None} | STAB1 job 2 superseded | none (discrete) |
| `tests/f5/test_fluid_labels.py` Q4.A8 [0.5], mutation | masses bitwise equal | (0.009007634, 0.009007633999999999) | FL1 early union at [200, 400] K | **new PINNED_ON**; D2.1 elsewhere |
| `tests/test_f1_legacy_builtins.py` generator check | 94 | 95 descriptors | STAB1 `F5-trials-v2` (D2.11) | none |
| `tests/test_perf2_ab.py` PR_CALLS / PR_DISTINCT | 14 937 / 5 628 | 640 / 415 | per step: RR 8 685 / 4 272 (f713c95d), STAB1 8 997 / 4 575 (e94c384f), FL1 640 / 415 (abf7b5d8) | existing PINNED_ON |
| `tests/test_perf2_ab.py` drum hits | M0 4, M1 1; `verify:` M2 0; on 3 flashes, off 8 | M0 4; points drum, feed; on 1, off 5 | VS1 D3-D5: the verifier flashes nothing on F5 | none (structure) |
| `tests/test_perf2_reconstruct.py` registry reconstruction | prior pin from the head | prior pin with `F5-trials-v2` left out (`without_perf2(added=...)`); with it c3fd6c6f... | STAB1 D2.11 descriptor | none (registry hash) |
| `tests/test_perf2_reconstruct.py` F1 / F1 replay certificate | 7a977fd3... | dcc6c431... | `model_version` (RR then STAB1/FL1/VS1 compiler digests) and `stream_point.S1` judged on its source claim (D5) | existing PINNED_ON |
| `tests/test_perf2_reconstruct.py` F5D certificate; x | 3136df6e...; e83e571c... | 940d32a4...; 89227638... | FL1 (bisected: e94c384f equal to wp/RR, abf7b5d8 equal to the head): 8 of 19 x entries, at most 2.4e-15 relative; VS1 rows' values | existing PINNED_ON |

Two moves found that wp/RR did not re-pin (both fail locally on TR09 at f713c95d; CI skips them off the Haswell kernel):
the PERF drum counts (14 937 / 5 628 -> 8 685 / 4 272) and the F1 certificate digest (7a977fd3 -> d531371f: only
`model_version`, RR's `phase/multiphase.py` in the compiler digest). Re-taken here with the rest. No pin moved without
a cause in this table.

**DECISIONS** (each isolated in the re-take commit or its own; reversible there).
- DECISION STAB1-close-2: the native PR digest and Q4.A8's half masses are now judged exactly on PINNED_ON only (the
  brief's rule for an exact pin on a BLAS path); off it the digest is not asserted and the masses take ADR 0007 D2.1.
  Alternative: keep them unguarded (they passed CI before). Reversible by removing the two guards.
- DECISION STAB1-close-3: E-VS1-1.1 and E-VS1-2.1 compare the parent fixture's (id, result) with VR's rows removed and
  assert VR's rows apart (all `pass`). Alternative: re-record `tests/f5/data/vs1_parent_certificates.json` on a merged
  parent (no such commit exists). Reversible in the two tests.
- DECISION STAB1-close-4: `benchmarks/perf/reconstruct.without_perf2` gains `added` (descriptors registered after
  PERF-2, left out), so the prior registry pin and the P0 snapshot stay proved. Alternative: re-pin the reconstructed
  hash to c3fd6c6f (the proof would then no longer reach P0). Reversible by reverting the parameter.

### Small items

- `schemas/solution-certificate.schema.json`: D7's reasons four -> six in the phase-report description (text only).
- `scripts/vs1_audit_preflight.py` audits two registered cases beside the corpus (`REGISTERED = ("F5", "FB-04")`,
  `registered/F5`, `registered/FB-04`); release-procedure §6.11 says so. Measured: PASS, 2 v2 certificates audited,
  20 audit rows, fail 0, saturation_ambiguous 0, other unsupported 0, no status moved.

The final run (below) reached four more moved pins that only the merged suite holds (main's VR and PERF tests meet VS1
here first), re-taken in 633ac45a with cause: `test_vr2_reconciliation.py` rc7 (`stream_point.S1`
`unsupported(stream_point_unsourced(S1, feed#feed))` without a phase report, E-VS1-12.7's class); `test_vr3_
specification_check.py` sc18 (its helper now opens the fresh points on the solver's claim, as check (2) does since
ADR 0081 D2; the bitwise identity holds unchanged); `test_perf5_property_cache.py` DISTINCT (40, 35, 48) -> (44, 20,
18), bisected: WO-VS1-2 (44, 20, 33), WO-VS1-3 (44, 20, 18); `test_perf3_verifier_bookkeeping.py` S1 `mass_flow`
calls (20, 200) -> (40, 400) (WO-VS1-3's stream inputs; still linear). None is on a BLAS path.

### End-to-end exits (measured at 224a330c / 633ac45a; thread pins 1, host 16 cores)

- **STAB1.A11 met.** F5 cold, c1, c2 (PERF runner, count mode, public route) against the parent wp/RR f713c95d:
  CONVERGED VERIFIED on both; 46 (id, result) equal on each (42 of WO-VS1-4 plus VR's 4). The state is not bitwise:
  8 (cold, c1) and 9 (c2) of 19 floats differ, max relative 1.43e-14 (the 8e-17 near-zero amount), max absolute
  9.3e-10 on `H~h` (relative 4e-16): within (γ) (|ΔT|/T ≤ 1e-10, |Δ ln x| ≤ 1e-8); every discrete field equal; cause
  FL1's early union (bisected on F5D, the same flowsheet and x digest: e94c384f equal to the parent, abf7b5d8 equal to
  the head). `stream_point.L` pass on both (VS1 D5: judged on its routed source, no re-flash). The count of tests
  where only job 2 has a witness is not re-measured: the 12 were in the verifier's L re-flash, which VS1 removed on F5
  (E-VS1-1.2 streams 0).
- **STAB1.A12 MISS (STOP STAB1-close-Q1).** `scripts/stab1_census.py cost`, face evaluations inside `run_trial_set`
  on F5 direct, v2 against v1 forced at every test: head 447 against 380 (15 tests on both flows; job 2 run at 10,
  skipped at 5): **+17.6 %**, above the 15 % band and the 12 % report line. On the STAB1-only base e94c384f: v1 14 634 on
  560 tests (the derivation's count exactly), v2 17 208 on 595 tests (job 2 run at 251, skipped at 344, as predicted):
  also +17.6 %; about 1 500 of the 2 574 are job 2 (the predicted +10.2 % on v1's flow), the rest are v2's own flow's 35
  extra tests. At the head the share rises because FL1 removed most tests where S skips (job 2 costs about 6.7
  evaluations per test where it runs, about 25 per test for the v1 jobs). Not re-argued, not widened (STAB1-Q8).
- **STAB1.A13 (d) met.** F0 `corpus_identity.py --check` PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42 (as predicted under migration impact).
- **STAB1.A14 met, with one classification for the reviewer (DECISION STAB1-close-5).** Census over `tests/f5`,
  `tests/x08`, `tests/f6` (in-process, eight jobs) and F5 cold, c1, c2 (direct): 341 certified C > 1 stability passes
  in 121 tests or runs (155 at S = 2, 169 at S = 3, 17 at S = 5), 77 distinct (T, P, x) (41, 34, 2); the two S = 5
  states are outside A14's grids, not scanned. Witnesses: 0 at an unmutated state. Three at mutated states, each the
  point of its test: E-VS1-10.5 (`test_e_vs1_10_5_a_disagreement_only_the_scan_sees`: the verifier's `ideal_vapour`
  dropped by a seam; least −0.0423593579 at u −2.2, 23 grid witnesses, VS1's own scan's value); E-VS1-4 δ = −1e-4
  (`test_e_vs1_4_wrong_claimed_t_at_the_drum[-1e-4]`: the claimed drum T moved, status FAILED on equilibrium; the
  witness, −3.98e-6, is the other claimed phase below the moved plane); E-VS1-6.7 σ = 0.3 (`_Narrow`, a test double;
  −0.313127). Positive control: a single liquid at z = (0.4, 0.6) at the drum's (T, P) gives 1 012 grid witnesses.
  The strict script line reads `FAIL ... decisive 3` because it counts every production face; the classification
  is this log's, not the script's.
- **FL1.A14 met.** F5 cold, c1, c2 CONVERGED VERIFIED; `state_point.decanter#drum` value 0 on each; (id, result)
  equal to the parent's; drum T and every outlet within (γ) (above); balances pass (material ≤ 1.1e-14 mol/s, energy
  ≤ 9.0e-10 W); `stab1_census.py records`: three drum `_bracketed` calls (one per run), each with "early union at
  [300.0, 350.0] K: union of 3 slots". Time (PERF runner, timing, smoke, core 3, load below 1): F5 cold median of 3
  **3.452 s** (3.432, 3.452, 3.477) against the parent's 37.391 s (36.825, 37.391, 37.398); c2 one sample (count
  mode, instrumented) 1.676 s against 35.988 s. `certify` median of 3 (`vs1_counts.py`): **0.3338 s**, PR evaluate
  174; audit 12.99 s, 10 rows pass.
- ADR 0080 D5 S5/S6: S5 (early union) is FL1.A1-A9's table above (every discrete result equal, within (γ)); S6 is
  F5 (this section) and F1 (FB-04: VERIFIED, 39 + VR's 2 (id, result) equal, `test_fb04_verified.py` green). Worst
  error per class: F5 state 1.43e-14 relative; no breach, no discrete change.

**DECISIONS.**
- DECISION STAB1-close-5: the census's witnesses at mutated states (a seam on the verifier, a moved claim, a test
  double) are classified as not decisive; A14 is judged on the unmutated states (0 witnesses). Alternative: STOP on
  any production-face witness (the script's strict line). Reversible by: reading the strict line instead.
- DECISION STAB1-close-6: the census scans S = 2 on `verify.tpd_search.scan_grid` (STAB1 §8's base grid without its
  per-state windows, as VS1's `audit.scan`). Alternative: the windows too. Reversible in `stab1_census._grid`.
- DECISION STAB1-close-7: A11's parent is wp/RR f713c95d (STAB1's base f7952f53 plus RR's close-out and VR from
  main), so the 46 (id, result) compare like with like. Alternative: f7952f53 (no VR rows). Reversible: rerun.

**Open for the design lane.** STAB1-close-Q1 (A12 above): default, re-argue the band per test where job 2 runs
(its cost is about 6.7 face evaluations per test, the panel's +6) instead of per F5 flow, whose mix FL1 changed.

### Final run (224a330c; the four re-taken files again at 633ac45a)

`tests/f5` 658 passed, 1 skipped, 14 xfailed; `tests/f6` 584 passed, 1 xfailed (2 failed, re-taken: rc7, sc18);
`tests/x08` + `tests/test_t03_phase*` 50 passed; `tests/test_t07_*` 2 351 passed, 28 skipped; `tests/test_t08_w2_*` +
`tests/test_m07a_surface_chain.py` 194 passed; `tests/test_perf*.py` 124 passed, 8 skipped (2 failed, re-taken: perf3,
perf5); `tests/test_evidence_manifests.py` + `tests/test_m07a_harvest.py` + `tests/test_f1_builtin_identity.py` 804
passed, 19 skipped; the four re-taken files at 633ac45a 78 passed. `registry_builtin.py --check` clean, 95
descriptors; F0 PASS (above); `doc_pages.py --check` up to date; ruff check, ruff format (1 622 files), mypy (516
files) clean. Wall clock of this close-out: about 1 h 10 min to here (13:47 to 14:55).

## STAB1F (2026-12-16, opus-engineer; the STAB1 review's should-fixes, `docs/briefs/LINE07-STAB1F.md`)

Branch `wp/STAB1F` from wp/STAB1 4b97a0b4. Each item has a test that fails on 4b97a0b4's source and passes after
(checked by reverting the source file alone and re-running the new test).

| Item | Commit | Test | Before / after |
| --- | --- | --- | --- |
| 1 pure solids at C > 1 | 2cd72c7c | `test_vs1_tpd_search.py::test_a_claim_missing_a_precipitating_solid_fails` (face double `_Ice`) | no `pure_phase[A]` job, row pass / fail −1.30685 on `SOLID(A)`; the tm* > 0 control passes `local` |
| 2 faceless one state | 82227d26 | `test_fb04_verified.py::test_a_faceless_claim_one_ulp_off_its_evaluation_fails[T, n]` | `state_point.turbine#isen` pass 0 / fail 1 |
| 3 sheet C3 at a claim | 602b4cce | `test_std_heater_modes.py::test_a_claim_at_saturation_is_refused_as_open_refuses_it` | 360 K claim opened / refused `specification_degenerate(htr_out)` as `open` (flash tm_min 0.0); 359 K opens on both |
| 4 E-VS1-10.7 | c9807ac9 | `test_vs1_audit.py::test_e_vs1_10_7_…[condensing]` | no case / `unsupported(saturation_ambiguous(V))`; `ambiguous` now expects pass (`docs/VS1_DECISIONS.md`) |
| 5 VS1-WO1-Q1 | df54bd8b | `test_vs1_tpd_search.py::test_vs1_wo1_q1_a_witness_against_within_tau_beta` | fail / `unsupported(within_tau_beta)`; reason `stable` still fails |
| 6 A12' | e80d09e2 | `tests/f5/test_stab1_a12_cost.py` (S, S-off) | no criterion / (i) 0, (ii) 67 in 10 runs, mean 6.70; S off: (i) 5, fails |

- **A12' measured** (`stab1_census.py cost`, F5 direct): PASS (i) 0, (ii) mean 6.70 ≤ 10; information: v1 380, v2 447
  (15 tests each), +17.6 % (A12's 15 % band stays recorded as missed). (iii) (v1's states replayed with v2) not run.
  ADR 0064 Amendment 5 carries a note under STAB1.A12. The derivation's §12 Q8 line the review mentions is not added.
- **F5 cold, c1, c2** (direct route) at the head against 4b97a0b4: CONVERGED VERIFIED, 46 (id, result) each, and every
  check's value (hex) and reason bitwise equal. `certify` median of 7 (`vs1_counts.py`): **0.3331 s** head, 0.3414 s
  parent, same session (load 2.1, 2.5); PR evaluate 174 both; audit 13.06 s, 6 441 evaluations, 10 rows pass.
- **Pins moved (fbff2b0f), one cause:** should-fix 3 edits `material/model.py`, a `COMPILER_MODULES` file.
  `compiler_sha256` b0d3d4ed → b85bace6 (`test_structure_v2.py`); F1 cold/replay certificate dcc6c431 → ad0e2180, F5D
  940d32a4 → 5ee0b9cf (`model_version`; `STAB1F_MOVED`, compared on PINNED_ON only as before); `x` unchanged.
- **DECISION STAB1F-1:** a faceless claim's T/amount mismatches add to `state_point`'s differing floats, not to
  `recomposed_floats` (D3's count stays 48 on FB-04). Alternative: a separate fail reason. Reversible: `_off_claim`.
- **DECISION STAB1F-2:** `open_claimed`'s C3 rule computes the scalar test at the claim with the flash's own test
  (`test_set` on the face; `phase.stability` without one), not the phase report's `tm_min` (the claim's own number).
  A two-slot pure claim has no inactive candidate (tm_min `None`) and is not refused, as `open`. The faceless branch
  has no test (no delegating-method XP point in the suites). Reversible: `_claim_tm_min`.
- **DECISION STAB1F-3:** the solid job's id is `pure_phase[<c>]`, as for narrow fluids (told apart by model).
- **Open (STAB1F-Q1):** one-component confined fluids `<FAMILY>(<k>)` are scalar-tested by the solver at C > 1 but
  not searched by the verifier (`_candidates` drops models with "("), the same D7 gap as solids. Default: none
  (out of this brief); alternative: the same `pure_phase` job on the least-Gibbs root.
- **Open (STAB1F-Q2):** `audit.stability` reads no claim reason, so a `within_tau_beta` witness still fails it under
  `audit=True`. Default: unchanged (the audit is the stronger check); alternative: pass the reason to `audit_checks`.
- **Suites** (thread pins 1, 19 groups, 12 in parallel, 15:24 to 15:38): `tests/f5` 666 passed, 13 xfailed, 1
  skipped; `tests/f6` 572 passed, 1 xfailed, 2 skipped, 1 failed (the compiler pin, re-taken); `tests/x08` 42;
  `tests/test_t07_*` 2 351 passed, 28 skipped; `tests/test_t08_w2_*` + `tests/test_m07a_surface_chain.py` 194;
  `tests/test_perf*.py` + `tests/test_f1_builtin_identity.py` 131 passed, 8 skipped, 1 failed (the certificate
  digests, re-taken); the two re-taken files then 39 passed, 8 skipped. F0 `--check` PASS (M1 50/50 … M9 42/42);
  `registry_builtin.py --check` clean, 95 descriptors; `vs1_reference.py --check` PASS (130 claims); ruff check,
  ruff format (1 623 files), mypy (516 files) clean.
- Wall clock: 15:01 to 15:45.
