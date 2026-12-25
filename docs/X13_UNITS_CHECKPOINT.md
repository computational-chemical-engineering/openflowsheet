# X13-UNITS checkpoint (brief `docs/briefs/LINE08-X13-UNITS.md`; start 170e08a4a)

Written by engineer 2, 2026-12-25. Done: the equilibrium units (engineer 1) and WO5 (`std.cstr`, V6). Not started: WO6 (`std.pfr`).
Commits: `git log 170e08a4a.. --grep=X13-UNITS`. Decisions: `docs/X13_DECISIONS.md` "X13-UNITS". Register: used to R-1169; next free R-1180.
Taken in: wp/D08-X13 at 672def357 (merge 26221a1cc; record digests of the new example, coverage case and tables renewed) and 859da7ce9 of wp/F7 (cherry-pick).

| # | State | Number |
| --- | --- | --- |
| U1 | done, repeated at 813c2840f | 17 of 17 cases; manifest, document and SHA of 14 of 14 older units equal |
| U2 | done for the units built; A25 for K: solver's K +1 % fails V6 `rate` and `rate_direction`, -1 % fails `rate`; a_ij open (V7) | `test_x13_units.py`, `test_x13_verifier.py`, `test_x13_cstr.py` |
| U3 | done except `discretisation_unresolved` (WO6) | one test per code |
| U4 | done but for one point of A18 | KC1 xi 0.7500000000000008; KC2, KC4 within 3.1e-8 mol/s; KC3 T1 and T3 within 1e-4 K; KC5 xi 0. At V = 1e6 m3 the certificate is UNVERIFIED (X13-UNITS-KC2-LIMIT) |
| U5 | open: all of WO6 | |
| U6 | done for the units built | `reaction_at_rest`, `steady_state_not_unique_checked`, `trace_underflow`, `reaction_equilibrium` |
| U7 | done for V1, V2, V6 with the import test on both files; open: V7 | |
| U8 | three of four | `examples/{gibbs,equilibrium,stirred-tank}-reactor.changeset.json`, CLI: VERIFIED |
| U9 | see "Whole" below | |

**Whole.** At 311232532: F0 PASS (M1 to M9); wide run (298 files, `wide.sh x13units-e2`) 1 failed, 7319 passed. The failure was `test_x04_shell_and_docs.py::test_a40_every_reference_row_is_named_on_the_page`: 9d4acd987 added a display unit without its row in `docs-site/guide/display-units.md`. Fixed in the commit after it and re-run alone with the documentation tests; the wide run was not repeated. `f6_parity`, `f6_equivalence`, registry, pages, legacy index, legacy-adaptable, anchors, x10 inventory and zero-flow `--check`: PASS. ruff, mypy: clean. `wo_ledger.py --check` fails on merge 92b7cace of another branch.

**Next step.** WO6 (X13-spec 3.3, section 7 from A20): the index `node`, `std.pfr` (Radau IIA collocation; structural `elements` and `thermal`; rows `colloc`, `node_h`, `iso`; ids `xi[<r>][<k>]`, `#<point>.<k>`), V7 `discretisation.<unit>` with a_ij of its own, A20 to A23, A30, A36, the time per iteration at N = 32, the example. The rates come from `std/rate_law.py`; V6's own law is in `verify/rate_check.py` (`RateTerms`).

**Where things are.** Units `std/{equilibrium_units,cstr}.py`, rows `std/reactor_rows.py`; what a rate needs of the method and records `units_v2/rates.py`; kinetics binding `application/v2_kinetics.py`; start `application/v2_reactor_start.py`; verifier `verify/{reaction_check,rate_check}.py`, told of the unit by `v2_instances.{conserved_terms,kinetic_terms}`; notices `v2_run_report.{trace_notices,kinetic_notices}`. A unit with rates sets `MaterialModel.entering` (R-1169). Test documents: `tests/x13/unit_support.py` (`rate`, `power_law`, `document`).

**A new std unit also needs:** `registry_builtin.py --write`; an entry in `benchmarks/f6/coverage-bases.yaml` (rates key `r`), `coverage_matrix.py --write` (3 min), `f6_heat_capacity.py --write` (2 min); a row in `scripts/zero_flow_coverage.py`; counts in `tests/f6/test_coverage_cases.py`, `test_coverage_ci.py` (six places), `test_public_constructs.py`, `tests/test_f1_legacy_builtins.py`, `f6/test_{admission_sides,binding,vr2_reconciliation,vr3_specification_check}.py`, `w3/test_w3s1_grammar.py`, `NEW` in `w3/test_w3_start_rules.py`, `X13_UNITS` in `tests/test_perf2_reconstruct.py`; the table in `docs-site/guide/generic-units.md`; `EXAMPLES` in `tests/x13/test_x13_examples.py`. A new module that `units_v2/compile.py` imports joins `COMPILER_MODULES`.

**Pins.** X13-UNITS-PIN and -PIN2. WO6 moves `compiler_sha256` again if it touches a module of that set. Method: `certs.py` in `~/.cache/line07/x13units.S9hx` under `~/.cache/line07/x13e2/site3` (base sources, new modules left out of the set: add yours to its filter); U1: `~/.cache/line07/x13e2/u1` with `PYTHONPATH=u1/site:src:.:scripts`. Do not edit `methods/compose.py`: it is in the implementation hashes of the shipped composed methods.

**Open questions (design lane).** X13-UNITS-CODES (a), the code of A16's nu = (1, 1, 1). X13-UNITS-KC2-LIMIT: must A18 be VERIFIED at V = 1e6 m3? V6 on `composed.pr-c1-v1`, which has no face: fugacity and concentration rates solve and stay UNVERIFIED.

**Code health.** `codehealth diff --base 170e08a4a`: FAIL, debt 409.20 -> 450.40 over the touched files. Two new layer violations: `units_v2/rates.py` imports `registry` and `registry.tokens` inside one function, to ask what a method provides. Moving it into `methods/compose.py` leaves one violation but moves the identity of the shipped methods (tried, reverted).
