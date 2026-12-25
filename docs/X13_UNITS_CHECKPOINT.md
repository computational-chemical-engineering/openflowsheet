# X13-UNITS checkpoint (brief `docs/briefs/LINE08-X13-UNITS.md`; start 170e08a4a)

Written by engineer 3, 2026-12-25 (context stop). Done: the equilibrium units (engineer 1), WO5 (engineer 2), and of WO6 the index `node`, `std.pfr`, its start and V7. Open: the inventories, the pins, E-X13-5's fixtures, A23, the wide run.
Commits: `git log 170e08a4a.. --grep=X13-UNITS`. Decisions: `docs/X13_DECISIONS.md` "X13-UNITS". Register: used to R-1169; next free R-1180.
Taken in: wp/D08-X13 at 672def357 (merge 26221a1cc; record digests of the new example, coverage case and tables renewed) and 859da7ce9 of wp/F7 (cherry-pick).

| # | State | Number |
| --- | --- | --- |
| U1 | done, repeated at 813c2840f | 17 of 17 cases; manifest, document and SHA of 14 of 14 older units equal |
| U2 | done for the units built; A25 for K: solver's K +1 % fails V6 `rate` and `rate_direction`, -1 % fails `rate`; a_ij open (V7) | `test_x13_units.py`, `test_x13_verifier.py`, `test_x13_cstr.py` |
| U3 | done except `discretisation_unresolved` (WO6) | one test per code |
| U4 | done but for one point of A18 | KC1 xi 0.7500000000000008; KC2, KC4 within 3.1e-8 mol/s; KC3 T1 and T3 within 1e-4 K; KC5 xi 0. At V = 1e6 m3 the certificate is UNVERIFIED (X13-UNITS-KC2-LIMIT) |
| U5 | see "WO6" below | |
| U6 | done for the units built | `reaction_at_rest`, `steady_state_not_unique_checked`, `trace_underflow`, `reaction_equilibrium` |
| U7 | done for V1, V2, V6; V7: written, A25 for a_ij is a test in `test_x13_pfr.py`; open: `verify/plug_flow_check.py` in the import test | |
| U8 | done, four of four | `examples/{gibbs,equilibrium,stirred-tank,plug-flow}-reactor.changeset.json`, CLI: VERIFIED |
| U9 | see "Whole" below | |

**Whole.** At 311232532: F0 PASS (M1 to M9); wide run (298 files, `wide.sh x13units-e2`) 1 failed, 7319 passed. The failure was `test_x04_shell_and_docs.py::test_a40_every_reference_row_is_named_on_the_page`: 9d4acd987 added a display unit without its row in `docs-site/guide/display-units.md`. Fixed in the commit after it and re-run alone with the documentation tests; the wide run was not repeated. `f6_parity`, `f6_equivalence`, registry, pages, legacy index, legacy-adaptable, anchors, x10 inventory and zero-flow `--check`: PASS. ruff, mypy: clean. `wo_ledger.py --check` fails on merge 92b7cace of another branch.

**WO6.** Code: `units_v2/nodes.py`, `material/reacted.py` (amounts from inlets and extents, value and derivative), `std/pfr.py`, `application/v2_plug_flow_start.py`, `verify/plug_flow_check.py` (own coefficients, own march), `v2_instances.{node_count,plug_path}`, `UnitTerms.path`. Test file `tests/x13/test_x13_pfr.py`; its results are in "Measured".
Measured: A20 at N = 1, 2, 4, 8, 16 passes; A21 and A22: PF2 at N = 16 gives 0.785208383202497 (registered ...501), VERIFIED; at N = 4 the check fails with estimate 1.54e-4; A30: PF4 at N = 8 through the service within 1e-9, order at N = 32 within 2.5 +- 0.2; A36: estimate 7.3e-8 passes alone, order -0.970 +- 0.01 fails the check; A24 for `uniform_flux` (duty, outlet T) and `isothermal` (duty, outlet T, T_R); A29; the refusal `discretisation_unresolved`; E-X13-6 (error below 1e-8, the control without nu above 1e-3).
**Not run or not done:** A23 (PF3, N = 40); the time per iteration at N = 32; E-X13-5 (parse of `xi[r][k]`, `#node.k` at K = 768, invalid fixtures for `nodes`); E-F6-9's generator with `isothermal`; U1 at this commit; the pins; F0; prepush; the wide run; code health.

At the WO6 commit `test_x13_{pfr,examples,cstr,verifier,labels}.py`, `f6/test_structure_v2.py` and `f6/test_manifest_v2.py` give 133 passed, 1 skipped and one expected failure: `test_the_compiler_digest_is_pinned` (004d78b0 is not re-taken). The four examples are VERIFIED by the CLI. Expect more failures in the inventories, until step 1 is done.

**Next step.** (1) The list below for a new unit: the code lists, bases, zero-flow rows, guide and example are written; `coverage_matrix.py --write`, `f6_heat_capacity.py --write` and the counts in the tests are not. (2) The open items above. (3) The pins, U1, then prepush and the wide run.

**Decisions to log in `X13_DECISIONS.md`** (not yet there): X13-UNITS-VOID-LABEL (`forms.label_rows`: a label on T_R that a specification fixes is void and frees `iso` for the label of h; ADR 0082 D4 is silent, C5 would leave Q undetermined); the manifest's two points `node` and `node_t`; `enthalpy_flow` scaled as `heat_rate` (`v2_run_report._SCALED_AS`, the policy carries no such kind); `rate_at_rest` and V7 judge a plug flow, V6's `rate` row does not exist for it; `reaction_phase_ambiguous` once per signature over all points.

**Findings.** One opening costs about 0.55 s per node on `cubic.pr-v1` (the flash with its stability search), so a run at N = 16 takes about 40 s and at N = 32 about twice that: a number for X13-Q6. The start uses plain Newton steps: an element that holds an ignition point can end in `discretisation_unresolved` where the verifier's march, which restarts from the state far downstream, finds the ignited solution.

**Where things are.** Units `std/{equilibrium_units,cstr}.py`, rows `std/reactor_rows.py`; what a rate needs of the method and records `units_v2/rates.py`; kinetics binding `application/v2_kinetics.py`; start `application/v2_reactor_start.py`; verifier `verify/{reaction_check,rate_check}.py`, told of the unit by `v2_instances.{conserved_terms,kinetic_terms}`; notices `v2_run_report.{trace_notices,kinetic_notices}`. A unit with rates sets `MaterialModel.entering` (R-1169). Test documents: `tests/x13/unit_support.py` (`rate`, `power_law`, `document`).

**A new std unit also needs:** `registry_builtin.py --write`; an entry in `benchmarks/f6/coverage-bases.yaml` (rates key `r`), `coverage_matrix.py --write` (3 min), `f6_heat_capacity.py --write` (2 min); a row in `scripts/zero_flow_coverage.py`; counts in `tests/f6/test_coverage_cases.py`, `test_coverage_ci.py` (six places), `test_public_constructs.py`, `tests/test_f1_legacy_builtins.py`, `f6/test_{admission_sides,binding,vr2_reconciliation,vr3_specification_check}.py`, `w3/test_w3s1_grammar.py`, `NEW` in `w3/test_w3_start_rules.py`, `X13_UNITS` in `tests/test_perf2_reconstruct.py`; the table in `docs-site/guide/generic-units.md`; `EXAMPLES` in `tests/x13/test_x13_examples.py`. A new module that `units_v2/compile.py` imports joins `COMPILER_MODULES`.

**Pins.** X13-UNITS-PIN and -PIN2. WO6 moves `compiler_sha256` again if it touches a module of that set. Method: `certs.py` in `~/.cache/line07/x13units.S9hx` under `~/.cache/line07/x13e2/site3` (base sources, new modules left out of the set: add yours to its filter); U1: `~/.cache/line07/x13e2/u1` with `PYTHONPATH=u1/site:src:.:scripts`. Do not edit `methods/compose.py`: it is in the implementation hashes of the shipped composed methods.

**Open questions (design lane).** X13-UNITS-CODES (a), the code of A16's nu = (1, 1, 1). X13-UNITS-KC2-LIMIT: must A18 be VERIFIED at V = 1e6 m3? V6 on `composed.pr-c1-v1`, which has no face: fugacity and concentration rates solve and stay UNVERIFIED.

**Code health.** `codehealth diff --base 170e08a4a`: FAIL, debt 409.20 -> 450.40 over the touched files. Two new layer violations: `units_v2/rates.py` imports `registry` and `registry.tokens` inside one function, to ask what a method provides. Moving it into `methods/compose.py` leaves one violation but moves the identity of the shipped methods (tried, reverted).
