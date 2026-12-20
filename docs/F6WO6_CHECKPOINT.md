# F6WO6 checkpoint (capability-contract trial; brief `docs/briefs/CAP-PILOT-F6WO6.md`)

**Position:** engineer run 2, 2026-12-20, `wp/F6WO6`. **STOPPED** on section 4 (S3 below). Builds on the S1 ruling
`docs/derivations/F6WO6-S1-ruling.md` (Proposed ADR 0065 Amendment 10) and the S2 ruling (both as recorded in this
file at d822bf76, "Rulings before run 2"; OQ-1..3 defaults taken). Run 1's history: git log
4016b720, d822bf76.

## Done (run 2)
- 8154a173 S2: `legacy_family_closed`, `legacy_unit_not_adaptable` (refusals), `equivalence_pending` (notice)
  catalogued; catalogue b8a37e73 -> 4e0a590c; F0 PASS M1 50/50 ... M9 42/42 unchanged (DECISION F6WO6-1, -2).
- 96ba414c `benchmarks/f6/equivalence-map.yaml`, `scripts/f6_equivalence.py` (std-document builder, both legs),
  `tests/f6/test_equivalence_map.py` 11 passed: assertion 2 met (map = registration's 24 counterparts), assertion 3
  met on 9/9 documents (h_mass, step-1 convention, std_method, legacy ids). DECISION F6WO6-3 (spec forms).

## STOP S3 (design lane; assertion 4 "9 of 9 VERIFIED" fails): the std leg is refused typed on 5 of 9 compared cases
Probe: `std_document` + `run_v2_compiled(..., F6_COMPILED_V1)`; legacy leg `run_legacy` VERIFIED on all probed.
| case | std leg | cause (owner) |
| --- | --- | --- |
| GP-C1, GP-C2, GP-C3, TH-V1 | VERIFIED | - |
| TH-C1, TH-C2 | `construct_unavailable(state_point_spec:beta/P, design-lane)` | legacy heater C `outlet_vapor_fraction` 0 -> C3 `{derived: vapor_fraction}`; a betaP point registers only on a native provider (`material/model.py:1719` `_beta_admitted`, W3 rulings 17.4; CH07 module) |
| GP-M1, GP-M2 | `construct_unavailable(flash:PS:zero_amount, design-lane)` | feed C2H5OH 0.0 mol/s; delegated PS flash refuses a zero amount (`phase/flash.py:467`, LINE07-F5-WO2b1-R4) |
| TH-R1 | `construct_unavailable(initializer:cycle, F6-WO5)` | the recycle S8 -> M; no std cycle initializer |
None is fixable inside the trial (CH07 module, phase/, F6-WO5) and no map change avoids them without changing the
case. Readings to rule: (a) count them as registered refusals (like ruling 2.2's Wilson step 2) and amend the 9 -> 4
compared count; (b) build the three capabilities first (out of trial scope); (c) a legacy-equivalent spec form (none
found: a T spec at saturation does not fix beta for one component). Engineer's preference: (a) for 0.7, with the
three gaps listed as the parity blockers of `thermal` (E-F6-20's expected `thermal` parity then fails, report it).

## Numbers so far (OQ-1, step 1 on the 4 VERIFIED cases; D2.1 ratio |dq|/tol, max per kind)
molar_flow: GP-C1 2.32e-7, GP-C2 4.65e-6, GP-C3 0, TH-V1 0; pressure 0 on all four; duty: GP-C1 H 1.21e-6,
D 7.49e-7; GP-C2 D 0; GP-C3 H 3.05e-6; TH-V1 D 0. OQ-1 ratio far below 1 on these kinds. Not yet compared: T at
non-specified connections (needs a std stream-point T), H_native, phase signatures R1, check ids R2, split points.
A1 not met (S3), A2 not started (4 step-2 cases include TH-C1, TH-C2, TH-R1: only TH-V1 runs), A3-A7 not started.

## Next step (after S3's ruling)
1. Finish `f6_equivalence.py` step 1 (assertions 1, 5-9): std T and beta per connection from the run's state points
   (or `converged_states`), H_native, R1/R2, controls (+1e-6 feed), pending list printed and committed; then step 2
   (10-13). Legacy state keys: `<S>.n.<c>`, `<S>.T`, `<S>.P`, `<i>.Q`, `<S>.vap.<c>`/`.liq.<c>`, `<S>.V`/`.L`.
2. Independent of S3: guard in `units_v2/binding.admit` (assertion 18; `unit_coordinate_unsupported`,
   `thermal_coordinate_mismatch`; string moves `tests/f6/test_binding.py:52-63`, `tests/test_f2_amendment9.py:413-416`,
   `tests/f6/test_specifications.py:230`); `legacy_adaptable.json` generator + `units_v2/adapter_v1.py` (14-17);
   `scripts/f6_parity.py` + `legacy_family_closed` (A3).
3. mypy not yet run on `scripts/f6_equivalence.py`; ruff clean.

## Ruling before run 3 (orchestrator, 2026-12-20, on STOP S3)
- **Denominator unchanged.** The 5 cases whose std leg is refused (TH-C1, TH-C2 `state_point_spec:beta/P`; GP-M1,
  GP-M2 `flash:PS:zero_amount`; TH-R1 `initializer:cycle`) stay `compared`: 9 compared. Each is reported
  `not_equivalent` with the std leg's typed refusal and the legacy leg's VERIFIED result, never moved to
  `equivalence_pending` and never dropped. Assertion 4 and A1 are recorded as **not met on 5 of 9**; `parity.json`
  shows `thermal` (and the GP families) not at parity, with these cases as the reason. Change no generator count to
  make them pass.
- **No fix inside the trial.** The causes are capability gaps, logged as findings (not built here):
  F6WO6-GAP-1 βP point on a delegating method (`material/model.py:1719`, CH07 module: after CH07 MM);
  F6WO6-GAP-2 PS flash refuses a zero-amount component (`phase/flash.py:467`, zero-flow semantics: design lane);
  F6WO6-GAP-3 `initializer:cycle` (owner F6-WO5). They go to the design lane in one batch at the trial's review.
- **F6WO6-2** (`unit_coordinate_unsupported`'s text reads the other direction): do not edit the text; record it for
  the reviewer batch. Use the code as Amendment 10 names it.
- Continue: step 1 and step 2 on all 9 (step 2 compares only where both native and ELEMENTAL std legs are VERIFIED;
  a refused leg is reported, not counted as a pass), then assertion 18 guard, adapter 14-17, `f6_parity.py`, A5-A7.
