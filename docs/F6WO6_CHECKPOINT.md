# F6WO6 checkpoint (capability-contract trial; brief `docs/briefs/CAP-PILOT-F6WO6.md`)

**Position:** engineer run 4 ended 2026-12-20 at about 125k context, `wp/F6WO6`, no open STOP. Builds on the S1 ruling
`docs/derivations/F6WO6-S1-ruling.md` (Proposed Amendment 10), S2, and the S3 ruling (kept below). History: git log.

## Done (run 4)
- e96509cd `scripts/f6_legacy_adaptable.py --write/--check` -> `benchmarks/f6/legacy_adaptable.json` + generated
  `units_v2/legacy_adaptable.py` (`NOT_ADAPTABLE`): 30 models, 18 adaptable, 12 not; `admit` refuses those
  `legacy_unit_not_adaptable(<model>)`. DECISIONs F6WO6-7 (the rule), -8 (generated constant).
- 6ff91e56 `units_v2/adapter_v1.py` (`LegacyAdapter`) + `tests/f6/test_adapter_v1.py` 6 passed: assertions 14, 15
  (3 x, ids/order/values/Jacobian `==`; swap and drop controls fail), 16 (12 of 12 refused, remedy text), 17 (h_mass
  and T: `construct_unavailable(legacy_unit:c1.feed_source, design-lane)` + `capability_missing(std.heater,
  composed.pr-c1-v1, conn:nTP-v1)`). DECISION F6WO6-9 (declaration ids, property blocks refused).
- 3d08b4f7 `tests/f6/test_binding.py` expected list + `unit_coordinate_unsupported(lfeed, T)` (ruling 2.5's listed
  move, missed by run 3: the module skips without `scripts` on sys.path; CI imports it).
- 2075e465 `scripts/f6_parity.py --write/--check` -> `benchmarks/f6/parity.json` + generated `units_v2/parity.py`
  (`CLOSED_MODELS` = {}): closed []; `admit` refuses a closed model `legacy_family_closed(<family>, <std>)`;
  `tests/f6/test_parity.py` 3 passed (forced-closed thermal refused in v2; TH-V1 legacy VERIFIED). DECISION -10.

## Assertions 1-18
1 met. 2, 3 met. 4 not met (4 of 9). 5 met on 4, not on 5. 6, 7 met on 4. 8 met Wilson, IAPWS; CoolProp not run.
9 NOT built. 10 met 1 of 4 (TH-V1). 11 non-vacuity met on TH-V1; Delta/M vs P2 cross-check NOT done. 12 met on TH-V1.
13 met 5 of 5. 14, 15, 16, 17 met. 18 met. A3 met (E-F6-20 test), A4 met (adapter tests; generator --check clean).

## Next step
1. Assertion 9: test with `coolprop` absent (monkeypatch `importlib.util.find_spec`): TH-C2 a pytest skip naming the
   import, printed compared count 8 (`run_all`'s no-coolprop path, `scripts/f6_equivalence.py:603`).
2. Assertion 11's cross-check: step 2's Delta/M on TH-V1 equals P2's -2547981.539946992 J/kg H2O (D2.1).
3. Check run 3's other listed string moves under `PYTHONPATH=src:scripts`: `tests/test_f2_amendment9.py:413-416`,
   `tests/f6/test_specifications.py:230` (both may be skipped without scripts on the path, as test_binding was).
4. A5 F0 (`scripts/corpus_identity.py --check`), A6 preflight (every generator `--check` incl. the two new ones,
   `git merge main`, touched suites at the merge with `PYTHONPATH=src:scripts`, whole-tree `ruff check .`,
   `ruff format --check .`, mypy via pyproject `files`), A7 `codehealth diff` with the 73465f0 pin (`shape` line).
5. mypy: running it on a single test file reports `f6_equivalence`/`f6_parity` import-not-found (same for run 3's
   `test_coordinate_guard.py`); confirm the project-wide mypy run is clean.

## Ruling before run 3 (orchestrator, 2026-12-20, on STOP S3), standing
9 compared stays; TH-C1, TH-C2, GP-M1, GP-M2, TH-R1 reported not_equivalent with typed refusals; A1/assertion 4 not met
on 5 of 9; gaps F6WO6-GAP-1 (betaP on a delegating method, CH07 `material/model.py:1719`), GAP-2 (PS flash zero amount,
`phase/flash.py:467`), GAP-3 (`initializer:cycle`, F6-WO5) go to the design lane at review; F6WO6-2 text unedited.
Added by run 3: GAP-4 (GP-M2 legacy leg is a typed refusal by registration; DECISION F6WO6-6). For the reviewer batch
from run 4: DECISIONs F6WO6-7, -9, -10 are readings D17 does not spell out.
