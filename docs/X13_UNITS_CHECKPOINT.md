# X13-UNITS checkpoint (briefs `docs/briefs/LINE08-X13-UNITS.md`, `LINE08-X13-WO7.md` to `LINE08-X13-WO9.md`)

Rewritten by the engineer of X13-WO10, 2026-12-25. Rows W1 to W8 of `docs/derivations/X13-rulings.md` are built. **U9 is met** (X13-WO10). **Next: the judgment and the `reviewer`.** ADR 0082 Amendment 1 is Proposed; the merge waits for it.
Decisions: `docs/X13_DECISIONS.md` "X13-UNITS", "X13-WO7" to "X13-WO10". Register: used to R-1259 (R-1249 free).

## X13-WO10: U9 (2026-12-25)

| Item | Number |
| --- | --- |
| X13-WO9-VID, open item 1 of X13-WO9 | closed, 42a4f71a9: the second index of `x` and `xi` is `[1-9][0-9]*`; the 4 refused ids fail the test without it |
| Pins, e150de867 | compiler d44d603b -> 0584013d; PERF-2 F1 18f3bdbe, F5D a684656c (under the base's hashes f491d608, 7a4eb1f9 as at 170e08a4a); registry ed27ac2e unmoved, `--check` clean |
| U1 | 17 of 17 cases; 14 of 14 older units |
| Wide run `x13units-e6`, at e150de867, the 306 files of `x13units-e5` | 7508 passed, 0 failed, 39 skipped, 27 xfailed; F0 PASS |
| `prepush.py --base origin/main`, at e150de867, clean worktree | 15 of 16 steps pass; FAIL `generators`: `t07_reference` alone (GC-19, 72 of 73); UNMET `m06_w27_facts`, `x13_records_vetting` |
| ruff check, ruff format, mypy | pass |
| `codehealth diff --base 170e08a4a` | PASS, 416.20 -> 405.40 |

**Not run here:** `x13_records_vetting` (no `cantera`), a check of this package; its inputs and script are unchanged since 7014f4f86.

## X13-WO9 (2026-12-25)

| Item | State | Number |
| --- | --- | --- |
| W4, two forms of `std.pfr` | done, 51b7bb7eb | 0 failures of the generator in all five specification sets, four patterns each; A24 as it stands; label rows of all other units equal |
| W7 | done, 8073a5470 | A48: S 6.96e6; A49: S 7.05e3, only `discretisation.R` fails; both controls fail the test |
| W8 | done, 88547b298 | A50, A51 VERIFIED; 35 cases without `std.pfr` bitwise equal, 12 of them converged at the second start |
| U1 | met at 47248f71d, the last commit of `src/` | 17 of 17; 14 of 14 |
| Pins | registry 47248f71d (ed27ac2e), compiler and PERF-2 76d05d48e (d44d603b), coverage row 860eec76d, catalogue hash in two fixtures e7b034ced | |
| Generator checks | `--affected 170e08a4a`, 120 due | 9 UNMET, `t07_reference` red as on main (GC-19, 72 of 73); the others pass, six of them at a second run |
| `prepush.py --base origin/main` | at 194e8c20b in a clean worktree (its last six minutes saw the two fixtures of e7b034ced) | 14 of 16 steps pass; FAIL: `t07_reference`, and the catalogue hash, repaired in e7b034ced |
| Wide run `x13units-e5` | at 194e8c20b, 306 files | F0 PASS; 7501 passed, 2 failed: the catalogue hash (repaired, passes), and open item 1 |
| Code health | `diff --base 170e08a4a` | PASS, 416.20 -> 405.40 |

Open item 1 of X13-WO9 (X13-WO9-VID) is closed by X13-WO10.

## X13-WO8 (rows W4 to W6; 2026-12-25)

| Row | State | Number |
| --- | --- | --- |
| W4 | the note 14-2 exception list, 14d45d4e9; `std.pfr`'s two forms: X13-WO9 | equilibrium units: exactly the registered pattern; zero-flow `--check` PASS, 68 judged, 0 failed |
| W5 | done, b1a5bdc5f | KC2: notice at 1e6 and 1e7 m3, none at 1e4; KC1 at 1e6 none; A18 control fails V6 both ways |
| W6 | done, 5bfd165e3 | `std.heater`, `std.gibbs_reactor`: VERIFIED; without the fix both raise `ValueError` |

Tests (tests/x13, message, F1 and F3 operations, import and zero-flow coverage tests): 714 passed, 1 skipped, 2 xfailed. ruff, mypy, both message `--check` pass; code health 33.00 -> 33.00 from 53f5c7b56. Not run: generator checks, prepush, the wide run.
W5 and W6 change `application/`, a catalogue and `docs-site/messages/notices.md`; no unit module changed.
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
| U9 | done | see X13-WO10 above |

**Time (X13-Q6).** PF2 at N = 32 (96 points, 206 variables): one iteration 0.85 s (residual and Jacobian), 8 to 9 ms per node, linear in N; the start is the solution, so no iteration is needed. The whole run takes 80 s, of which one opening costs about 0.55 s per node.

**Defects found and repaired by engineer 4.** The manifest of `std.pfr` failed its own schema (names `H`, `T_R`; now `h_node`, `t_reactor`). `schemas/registry.json` had no line for the kinetics schema, so an installed package lacked it. Four scripts with `--check` had no entry in `scripts/generator_checks.yaml` (INFRA-1's test came in with 6a1443c4b). The registry digest was stale after the split (now f7965f91).

**Where things are.** Units `std/{equilibrium_units,cstr,pfr}.py`, rows `std/reactor_rows.py`; what a rate needs of the method and records `units_v2/rates.py` and `material.model.Composition.lacks`; index `node` `units_v2/nodes.py`, `material/reacted.py`; kinetics binding `application/v2_kinetics.py`; starts `application/v2_{reactor,plug_flow}_start.py`; verifier `verify/{reaction_check,rate_check,plug_flow_check}.py`, told of the unit by `v2_instances.{conserved_terms,kinetic_terms,plug_path}`; notices `v2_run_report.{trace_notices,kinetic_notices}`. Test documents: `tests/x13/unit_support.py`.

**A change of `src/` after this point needs:** `registry_builtin.py --write` (the new descriptors hash their modules), the compiler pin and PERF-2 (`X13-UNITS-PIN3`). Method: `~/.cache/line07/x13e4.OJmv/pins.sh` (certificates as they are, under the base's hashes, U1), results `certA.log`, `certB.log`, `u1/cmp.log`. Tests that import from `scripts/` need `PYTHONPATH=src:.:scripts`, else they skip. Do not edit `methods/compose.py`.

**Questions.** The six of engineer 4 and the two of X13-WO7 are answered by X13-rulings 1 to 6, 11 and 12.

**Code health.** `codehealth diff --base 170e08a4a`: PASS, debt 416.20 -> 405.40 over 38 touched files (482.40 before the split), no new layer violation, no new file smell. The split is bit-equal on 16 reactor documents (state, residual, Jacobian, certificate).
