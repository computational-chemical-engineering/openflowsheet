# F6WO6 checkpoint (capability-contract trial; brief `docs/briefs/CAP-PILOT-F6WO6.md`)

**Position:** engineer run 3 ended 2026-12-20 at about 130k context, `wp/F6WO6`, no open STOP. Builds on the S1 ruling
`docs/derivations/F6WO6-S1-ruling.md` (Proposed Amendment 10), S2, and the S3 ruling (kept below). History: git log.

## Done (run 3)
- 6a042b3c assertion 18: `binding.admit` guard (`unit_coordinate_unsupported(<i>, T)`, `thermal_coordinate_mismatch(<d>)`),
  `LEGACY_FOUNDATION = "design-lane"`; strings moved as ruling 2.5 lists; `tests/f6/test_coordinate_guard.py` 4 passed;
  admission suites 238 passed 1 xfailed; coverage_matrix --check clean (156 triples). **Met.**
- a3d7a479 `scripts/f6_equivalence.py` steps 1 and 2 + `benchmarks/f6/equivalence.json` (`--write`) +
  `tests/f6/test_equivalence_run.py` 3 passed. DECISIONs F6WO6-4 (std Π from a detached PH point per connection),
  -5 (control case), -6 (GP-M2's legacy leg is S11.A81's typed refusal, not VERIFIED: finding F6WO6-GAP-4).

## Numbers (run `scripts/f6_equivalence.py --write`, ~10 min; log ~/.cache/line07/f6wo6-eq1.log)
| case | step 1 | max D2.1 ratio (kind) | step 2 |
| --- | --- | --- | --- |
| GP-C1 / C2 / C3 | equivalent, R1 ok, R2 8 shared same | 1e-4 / 0.0113 / 1.3e-4 (beta) | refused anchor_unavailable |
| TH-V1 | equivalent, R2 4 shared | 5.8e-8 heat_rate, 4e-7 T | equivalent, max ratio 1.25e-7, max abs shift 45902.6 W, both shift controls fail |
| TH-C1, TH-C2 | std refused `state_point_spec:beta/P` | - | refused (same) |
| GP-M1 | std refused `flash:PS:zero_amount` | - | refused (+ anchor_unavailable) |
| GP-M2 | std refused zero_amount; legacy INITIALIZATION_FAILED `isentropic_state_two_phase(M)` | - | refused |
| TH-R1 | std refused `initializer:cycle` | - | refused (same) |
OQ-1: max ratio 0.0113 < 1 (no STOP). Controls (assertion 8): Wilson GP-C1 fails, IAPWS-95 TH-V1 fails, CoolProp not run.

## Assertions 1-18
1 met (87/9/78, pending printed + committed). 2, 3 met (run 2). 4 not met (4 of 9 both VERIFIED). 5 met on 4, not on 5.
6 R1 equal on the 4 (flash routing via R1 at flash outlets; not separately tested), 7 met on 4. 8 met Wilson, IAPWS;
CoolProp not run. 9 not built (no-coolprop skip path exists in `run_all`, untested). 10 met 1 of 4 (TH-V1). 11 non-vacuity
met on TH-V1; the "Delta/M equals P2's" cross-check NOT done. 12 met on TH-V1 (2/2). 13 met 5 of 5 (Wilson refused
anchor_unavailable). 14-17 not started. 18 met.

## Next step
1. Adapter (14-17): `legacy_adaptable.json` generator with `--check`. Open reading (decide as a DECISION, isolated):
   "phase-selecting point" = model in `orchestrator/splits.py` `SPLIT_RULES` or `STAGED_MODELS` (T05b lifted split);
   whether the thermal models (lifted namesakes `revision_binding.py:335`, declared stream `forms`) count. Default:
   SPLIT_RULES + STAGED_MODELS + the four thermal lifted namesakes not adaptable. Then `units_v2/adapter_v1.py`,
   admit: not adaptable -> `legacy_unit_not_adaptable(<model>)`, adaptable -> `construct_unavailable(legacy_unit:<m>,
   design-lane)` (already).
2. `scripts/f6_parity.py --check` -> `benchmarks/f6/parity.json` from `equivalence.json` (expected: no family at parity;
   thermal blocked by GAP-1..3), `legacy_family_closed` in admit (how admit reads parity.json from `src/` is an open
   choice: package data copy vs a generated constant; default a generated `units_v2/parity.py` constant with --check).
3. Assertion 11's Delta/M cross-check vs P2 (-2547981.539946992 J/kg H2O); assertion 9 test (monkeypatch find_spec).
4. A5 F0, A6 preflight, A7 codehealth diff. mypy clean on `scripts/f6_equivalence.py`.

## Ruling before run 3 (orchestrator, 2026-12-20, on STOP S3), standing
9 compared stays; TH-C1, TH-C2, GP-M1, GP-M2, TH-R1 reported not_equivalent with typed refusals; A1/assertion 4 not met
on 5 of 9; gaps F6WO6-GAP-1 (betaP on a delegating method, CH07 `material/model.py:1719`), GAP-2 (PS flash zero amount,
`phase/flash.py:467`), GAP-3 (`initializer:cycle`, F6-WO5) go to the design lane at review; F6WO6-2 text unedited.
Added by run 3: GAP-4 (GP-M2 legacy leg is a typed refusal by registration; DECISION F6WO6-6).
