# X13-UNITS checkpoint (briefs `docs/briefs/LINE08-X13-UNITS.md`, `docs/briefs/LINE08-X13-WO7.md`)

Rewritten by engineer 5, 2026-12-25, after X13-WO7. Done: the four units, the verifier's V1, V2, V6, V7, the inventories, the pins, the second start (rows W1 to W3 of `docs/derivations/X13-rulings.md` section 9). **Next: W4 to W6 (another order), then `prepush.py --base f3915d768` and the wide run once at the final commit (U9), then the judgment.**
Commits: `git log 170e08a4a.. --grep=X13-`. Decisions: `docs/X13_DECISIONS.md` "X13-UNITS" and "X13-WO7". Register: used to R-1184, R-1230 to R-1236 (rulings), R-1240 to R-1245 (WO7); free R-1246 to R-1249.

## X13-WO8 (rows W4 to W6; 2026-12-25)

| Row | State | Number |
| --- | --- | --- |
| W4 | **part**: the note 14-2 exception list, 14d45d4e9; `std.pfr`'s two forms **not built** (question below) | equilibrium units: exactly the registered pattern; zero-flow `--check` PASS, 68 judged, 0 failed |
| W5 | done, b1a5bdc5f | KC2: notice at 1e6 and 1e7 m3, none at 1e4; KC1 at 1e6 none; A18 control fails V6 both ways |
| W6 | done, 5bfd165e3 | `std.heater`, `std.gibbs_reactor`: VERIFIED; without the fix both raise `ValueError` |

Tests (tests/x13, message, F1 and F3 operations, import and zero-flow coverage tests): 714 passed, 1 skipped, 2 xfailed. ruff, mypy, both message `--check` pass; code health 33.00 -> 33.00 from 53f5c7b56. Not run: generator checks, prepush, the wide run.
Next: X13-WO9 (closing work: pins, generator checks, prepush, wide run). W5 and W6 change `application/`, a catalogue and `docs-site/messages/notices.md`; no unit module changed.
Open: **X13-WO8-PFR-FORMS** (`docs/X13_DECISIONS.md` "X13-WO8"). With two forms, `iso` freed by a specified T_R cannot serve the label on ĥ_O; needs a ruling on forms or `forms.py`.
Register: used to R-1248.

## X13-WO7

| Row | State | Number |
| --- | --- | --- |
| W1 | done, 76f8d7ec5 | A47: 489.6 and 495 K FAILED -> VERIFIED; `rate.R.r1` passes on `composed.pr-c1-v1` |
| W2 | done, 99bf38d6e, 054bfdd61 | A42 to A45: KC6, KC7 VERIFIED, KC8 `exhausted`; 25 of 36 cases bitwise equal to 062c9e4c3, the other 11 as the rows ask or PF5 |
| W3 | done, 23218684e | A46: PF6 VERIFIED; PF5 through the service changes its failure (question 1) |
| Gates | tests/x13 pass; both `--check` pass; code health 48.00 -> 48.00 | not run: `prepush.py`, generator checks, the wide run |

No pin moved: `compiler_sha256` 0c438136 and `registry_sha256` f7965f91 as before; no module of either set is touched.
New files: `verify/claimed_phase.py` (the one reader), `application/v2_start_march.py` (march, rates at a point); tests `test_x13_claimed_phase.py`, `test_x13_second_start.py`. Work folder with the reference and the scripts: `~/.cache/line07/x13wo7/` (`ref.py`, `cmp.py`, `base.json`, `all.sh`).

## X13-UNITS (engineers 1 to 4)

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

**Where things are.** Units `std/{equilibrium_units,cstr,pfr}.py`, rows `std/reactor_rows.py`; what a rate needs of the method and records `units_v2/rates.py` and `material.model.Composition.lacks`; index `node` `units_v2/nodes.py`, `material/reacted.py`; kinetics binding `application/v2_kinetics.py`; starts `application/v2_{reactor,plug_flow}_start.py`; verifier `verify/{reaction_check,rate_check,plug_flow_check}.py`, told of the unit by `v2_instances.{conserved_terms,kinetic_terms,plug_path}`; notices `v2_run_report.{trace_notices,kinetic_notices}`. Test documents: `tests/x13/unit_support.py`.

**A change of `src/` after this point needs:** `registry_builtin.py --write` (the new descriptors hash their modules), the compiler pin and PERF-2 (`X13-UNITS-PIN3`). Method: `~/.cache/line07/x13e4.OJmv/pins.sh` (certificates as they are, under the base's hashes, U1), results `certA.log`, `certB.log`, `u1/cmp.log`. Tests that import from `scripts/` need `PYTHONPATH=src:.:scripts`, else they skip. Do not edit `methods/compose.py`.

**Questions.** The six of engineer 4 are answered by X13-rulings 1 to 6 (R-1230 to R-1235). Open for the design lane, both in `docs/X13_DECISIONS.md` "X13-WO7", Open:
1. X13-WO7-PF5: PF5 through the service was refused `discretisation_unresolved`; it now fails `LINE_SEARCH_FAILED` without a code, its rows `colloc` at 4.1e-8 mol/s against 1e-9 by rounding of ĥ. `rate_beyond_resolution` for `std.pfr` too?
2. X13-WO7-RECYCLE: an ignited tank with a recycle fails from some crude hints (typed `flowsheet`) where the tank alone converges. One more propagation from the marched outlet?

**Code health.** `codehealth diff --base 170e08a4a`: PASS, debt 416.20 -> 405.40 over 38 touched files (482.40 before the split), no new layer violation, no new file smell. The split is bit-equal on 16 reactor documents (state, residual, Jacobian, certificate).
