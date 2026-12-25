# X13-UNITS checkpoint (brief `docs/briefs/LINE08-X13-UNITS.md`; start 170e08a4a)

Written by engineer 1, 2026-12-25. The equilibrium units are done; the kinetic units (WO5, WO6) are not started.
Commits: `git log 170e08a4a.. --grep=X13-UNITS`. Decisions: `docs/X13_DECISIONS.md` "X13-UNITS". Register used to R-1165, next R-1166.

| # | State | Number |
| --- | --- | --- |
| U1 | done at the pin commit; repeat at the end | 17 of 17 cases, 14 of 14 older units (manifest, document, SHA) equal |
| U2 | done, except A25 for K and a_ij (V6, V7: kinetic units) | `test_x13_units.py` 10 passed, `test_x13_verifier.py` 13 passed |
| U3 | done for the equilibrium codes; open: `rate_order_unsupported`, `rate_equilibrium_inconsistent`, `reaction_phase_ambiguous`, `discretisation_unresolved` | `test_x13_unit_refusals.py`: 19 passed; Haber 8 of 8 states |
| U4 | open (WO5: `power_law`, `volumetric_reaction_rate`, label rows on `xi`, `std.cstr`, V6) | |
| U5 | open (WO6: index `node`, `std.pfr`, V7, time per iteration at N = 32) | |
| U6 | done for `reaction_equilibrium` and `trace_underflow`; open: `reaction_at_rest`, `steady_state_not_unique_checked` | |
| U7 | done for the equilibrium checks (imports, ln phi and s° defects caught by V2; a tampered claim by V1, V2, D1.1); open: V6, V7 | |
| U8 | two of four | `examples/{gibbs,equilibrium}-reactor.changeset.json`, CLI: VERIFIED |
| U9 | partly: F0 PASS; ruff, mypy clean; the wide run at 116bb8024 had 7 failures | 7 failed, 7211 passed (293 files, `wide.sh x13units-e1`): all seven were inventories that list or count the std units. Fixed in 452389acb and re-run alone (52 passed); the wide run was not repeated, and is due at the final commit. `--check` clean: registry, pages, legacy index, messages, legacy-adaptable, anchors, x10 inventory; zero-flow and coverage by their tests; not run: `f6_parity`, `f6_equivalence` |

**Next step.** WO5, in this order: `volumetric_reaction_rate` (ADR 0082 D5), the kinetics kind `power_law` (D6; `application/v2_instances` and `binding._set_unbuilt` refuse every set with kinetics now), label rows on `xi` (D4), `std.cstr` on `std/reactor_rows.py`, V6 as a function of its own in `verify/`, then the notices. `tests/test_f8_fr1.py:175` uses `power_law` as its refused example: change it to `probe_unregistered`.

**Where things are.** Units `std/equilibrium_units.py`, shared rows `std/reactor_rows.py`; start `application/v2_reactor_start.py`; verifier `verify/reaction_check.py`, called in `v2_certificate.point_checks` and `_balances`, told of the unit by `v2_instances.conserved_terms`; notices `v2_run_report.trace_notices`. Test documents: `tests/x13/unit_support.py` (`document` takes `kinetics`, `parameters`, `method`, `records` already).

**A new std unit also needs:** `registry_builtin.py --write`; an entry in `benchmarks/f6/coverage-bases.yaml` (and `-limitations.yaml`), `coverage_matrix.py --write` (3 min); a row in `scripts/zero_flow_coverage.py`; counts in `tests/f6/test_coverage_cases.py`, `test_coverage_ci.py` (three places), `test_public_constructs.py`, `tests/test_f1_legacy_builtins.py`, `f6/test_{admission_sides,binding,vr2_reconciliation,vr3_specification_check}.py`, `w3/test_w3s1_grammar.py`, `NEW` in `w3/test_w3_start_rules.py`, `scripts/f6_heat_capacity.py --write`, `X13_UNITS` in `tests/test_perf2_reconstruct.py`; the table in `docs-site/guide/generic-units.md`.

**Pins.** Engineer 1's one move: X13-UNITS-PIN (the table is in the decisions). For the comparison under the base's source hashes, `~/.cache/line07/x13units.S9hx/{u1,site2,certs.py}`.

**Open stops.** None that blocks. One question to the design lane, X13-UNITS-CODES (a): A16's ν = (1, 1, 1) is refused `references_invalid(one_sided)` by ADR 0065's rule before `reactions_not_conservative` can be; both answers have a test.

**Code health.** `codehealth diff --base 170e08a4a`: debt 198.6 -> 221.6: 18 in three new files (the feature), 5 in `compile.py` (+3), `model.py` (+1), `v2_certificate.py` (+1), one branch each for a point with a basis.
