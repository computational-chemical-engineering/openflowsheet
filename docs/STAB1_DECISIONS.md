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
