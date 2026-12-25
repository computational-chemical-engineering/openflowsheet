# X13-UNITS checkpoint (brief `docs/briefs/LINE08-X13-UNITS.md`; start 170e08a4a)

Written by engineer 4, 2026-12-25. All four units, the verifier's V1, V2, V6, V7, the open cases, the inventories, the pins and the decisions are done. Open: `prepush.py`, the wide run (U9), then the judgment.
Commits: `git log 170e08a4a.. --grep=X13-UNITS`. Decisions: `docs/X13_DECISIONS.md` "X13-UNITS". Register: used to R-1184; next free R-1185.

| # | State | Number |
| --- | --- | --- |
| U1 | done, repeated at 2587787a2, the last commit that changes `src/**/*.py` | 17 of 17 cases; manifest, document and SHA of 14 of 14 older units equal; PERF-2 certificates under the base's hashes equal those of 170e08a4a |
| U2 | done | A25: `test_x13_units.py`, `test_x13_verifier.py`, `test_x13_cstr.py`, `test_x13_pfr.py` |
| U3 | done | one test per code |
| U4 | done but for one point of A18 | at V = 1e6 m3 the extent is met and the certificate UNVERIFIED (X13-UNITS-KC2-LIMIT) |
| U5 | done, E-F6-9 with a finding | A23 xi 0.8932075166466021 (AD1 ...6015), VERIFIED; A36 fails as registered, order -0.970; E-X13-5, E-X13-7 in `test_x13_nodes.py`; time below |
| U6 | done | `reaction_at_rest`, `steady_state_not_unique_checked`, `trace_underflow`, `reaction_equilibrium` |
| U7 | done | `reaction_check`, `rate_check`, `plug_flow_check` in the import test |
| U8 | done, four of four | `examples/{gibbs,equilibrium,stirred-tank,plug-flow}-reactor.changeset.json`, CLI: VERIFIED |
| U9 | **open** | see "Whole" |

**Whole.** Not run at the last commit: the wide run and `scripts/prepush.py --base f3915d768` (held by the orchestrator for a release run). Run both on a clean tree; if something fails, repair and repeat: U9 is met by a run at the final commit only.
Run at f482f1bd7 on one core, `generator_checks.py --affected f3915d768` (39 checks, F0 among them; 35 pass). The others: `t07_reference` (GC-19 `fit_record`, open item D08-T07-GC19, red on main), `x10g_reference` (repaired in b5aa8f0bb, X13-UNITS-X10G) and two UNMET (`cantera`, the W27 archive). The first `prepush.py` was stopped in its generator step; its failures (registry digest, generator list, schema registry) are repaired, and its surface tests passed.

**Time (X13-Q6).** PF2 at N = 32 (96 points, 206 variables): one iteration 0.85 s (residual and Jacobian), 8 to 9 ms per node, linear in N; the start is the solution, so no iteration is needed. The whole run takes 80 s, of which one opening costs about 0.55 s per node.

**Defects found and repaired by engineer 4.** The manifest of `std.pfr` failed its own schema (names `H`, `T_R`; now `h_node`, `t_reactor`). `schemas/registry.json` had no line for the kinetics schema, so an installed package lacked it. Four scripts with `--check` had no entry in `scripts/generator_checks.yaml` (INFRA-1's test came in with 6a1443c4b). The registry digest was stale after the split (now f7965f91).

**Finding, kept.** The start uses plain Newton steps: an element that holds an ignition point can end in `discretisation_unresolved` where the verifier's march, which restarts from the state far downstream, finds the ignited solution.

**Where things are.** Units `std/{equilibrium_units,cstr,pfr}.py`, rows `std/reactor_rows.py`; what a rate needs of the method and records `units_v2/rates.py` and `material.model.Composition.lacks`; index `node` `units_v2/nodes.py`, `material/reacted.py`; kinetics binding `application/v2_kinetics.py`; starts `application/v2_{reactor,plug_flow}_start.py`; verifier `verify/{reaction_check,rate_check,plug_flow_check}.py`, told of the unit by `v2_instances.{conserved_terms,kinetic_terms,plug_path}`; notices `v2_run_report.{trace_notices,kinetic_notices}`. Test documents: `tests/x13/unit_support.py`.

**A change of `src/` after this point needs:** `registry_builtin.py --write` (the new descriptors hash their modules), the compiler pin and PERF-2 (`X13-UNITS-PIN3`). Method: `~/.cache/line07/x13e4.OJmv/pins.sh` (certificates as they are, under the base's hashes, U1), results `certA.log`, `certB.log`, `u1/cmp.log`. Tests that import from `scripts/` need `PYTHONPATH=src:.:scripts`, else they skip. Do not edit `methods/compose.py`.

**Open questions (design lane).**
1. X13-UNITS-CODES (a): the code of A16's nu = (1, 1, 1).
2. X13-UNITS-KC2-LIMIT: must A18 be VERIFIED at V = 1e6 m3?
3. V6 on `composed.pr-c1-v1`, which has no face: fugacity and concentration rates solve and stay UNVERIFIED.
4. X13-UNITS-VOID-LABEL (R-1180): the void zero-flow label on T_R.
5. X13-UNITS-PATTERNS: is E-F6-9 to be read on the dormancy patterns a mole balance allows? On those there is no failure on the four units. With only the outlet dormant the points of the equilibrium units and of `std.pfr` are evaluated with a label input (3, 6, 18 evaluations); with only the feed dormant the isothermal `std.pfr` block is singular.
6. X13-UNITS-X10G: do the four units join X10G's projection, or stay held to its rule beside the 0.7.0 set (as now)?

**Code health.** `codehealth diff --base 170e08a4a`: PASS, debt 416.20 -> 405.40 over 38 touched files (482.40 before the split), no new layer violation, no new file smell. The split is bit-equal on 16 reactor documents (state, residual, Jacobian, certificate).
