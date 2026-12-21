# CAP-PILOT-2 checkpoint (engineer 6, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§2 GAP-1, §11.2 item 6), decisions `docs/F6GAP_DECISIONS.md`.
Earlier: GAP-2 done; F0 re-pin ca3a6da2; consumers 6df291d5; GAP-1 steps 1-2 (29220f19, 53aa034e,
95a61be0, 10ea226a). No STOP open.

## Done (engineer 6): f28c99b8, its registry commit, 3f0dac8b
- Certificate rows §2.4 (DECISION F6GAP-7, flagged for the reviewer): `capture` drops a zero-total
  slot at a βP point; `open_claimed` re-creates the pair (`phase.flash.saturated_pair()`);
  `_off_claim` and stream-source slot read skip the re-created slot only when slot counts differ;
  `phase_check` restates the route (faceless, C = 1, `Tsat`), signature row = claim label +
  incipient, equilibrium ONE_PHASE at an edge, two-sided `saturation` row.
  Separator D16 case (β 1): iapws95 VERIFIED tm* −2.671e-15; coolprop VERIFIED 6.786e-15 (OQ-1 holds).
- Registry: `registry_builtin.py` `_saturated_beta(delegate)` (one-record rule and `Tsat`) adds
  `flash:PBETA` to the two methods; registry_sha256 b24c6d6b -> b3c3d6be; `--check` clean.
- COMPILER_SHA256_PIN 5e6421d3 -> 12bbc29b (F6GAP-PIN-4). OQ-2: catalogue check PASS, no move.
- Suite at f28c99b8 + registry (tests/f5 w3 f6 x08 x09 + f1 identity, -n 8): 1878 passed,
  6 failed, 1 skipped, 15 xfailed (log `~/.cache/line07/e6-suite1.pytest`). The 6: compiler pin
  (fixed 3f0dac8b); matrix not yet regenerated (`test_admission_sides::test_the_committed_verdict
  _table_is_clean`, `test_coverage_cases::test_check_on_the_builtin_registry`,
  `test_coverage_ci::test_coverage_matrix_check_on_the_builtin_registry`); `test_vr2_reconciliation
  ::test_rc10_every_compiled_point_id_carries_a_hash` 56 != 54 (two separator rows now compile:
  move the count with the matrix commit); `test_equivalence_run::test_9_th_c2_live_matches_the_record`
  (TH-C2 pins trial 1's record; moves with B3's `f6_equivalence.py --write`).
- **Watch:** TH-C2 now runs past the refusal but step 1 is NOT equivalent: `own point G#isen at S2:
  T 325.3748421590814 vs 336.3204458395399` (11 K). Before B3, compare std vs legacy at the
  evaporator outlet (R134a 2e5 Pa, β 1: T, h, s) to tell a build defect from a real
  non-equivalence; a build defect is fixed, a prediction miss is reported (brief §6: not a STOP).

## Next, in order
3 (rest). `coverage_matrix.py --write` via run.sh (also regenerates the verdict table if it owns
   it, else find the admission-sides table writer); remove the two `flash:PBETA` entries of
   `benchmarks/f6/coverage-limitations.yaml` (iapws95, coolprop); expect counts 56/5/17/52/26;
   only two rows move. Same commit: `tests/w3/test_component_separator.py::test_6_the_separator_
   rows_of_the_matrix` (built on cubic + the two; limitation on pr-c1, wilson), rc10's 54 -> 56,
   errata ADR 0062 D2 (line 91 "Today `flash:PBETA` is provided by ...") and ADR 0065 line 1079
   (counts). Run W3/F6 matrix tests.
4. G1 tests `tests/f5/test_f6gap_gap1.py` from `f6gap_reference.json` `gap1` (G1.1-G1.12);
   PERF-2 re-take (`F6GAP_MOVED` values and comment, `without_perf2` for the registry move;
   A3 §11.2 item 6; `tests/test_perf2_reconstruct.py`, thread pins 1).
5. F2/F5 register entries, B3-B6 (§4.4), `docs/CAP2_ACCEPTANCE.md`, B7a-B9 (codehealth diff).

No job running. Venvs: main `.venv` serial, `.venv-testmap` for `-n 8` (`--basetemp` under
`~/.cache/line07/pt/`). Driver used: scratchpad `suite1.sh` (pytest of the five dirs, SUMMARY line).
