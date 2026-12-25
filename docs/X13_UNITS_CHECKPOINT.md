# X13-UNITS checkpoint (briefs `docs/briefs/LINE08-X13-UNITS.md`, `LINE08-X13-WO7.md` to `LINE08-X13-WO11.md`)

Rewritten by the engineer of X13-WO11, 2026-12-25. U1 to U9, rows W1 to W8 of `docs/derivations/X13-rulings.md`, and M1 to M3, S1 to S4 and N6 of `docs/reviews/LINE08-X13-review.md` are built.
**Next: the judgment of X13-WO11, then the card for the Proposed texts** (ADR 0082 Amendment 1 with 1-9, ADR 0065 notes 14-1 and 14-2). The merge waits for that card.
Decisions and all numbers: `docs/X13_DECISIONS.md` "X13-UNITS", "X13-WO7" to "X13-WO11". Register: used to R-1294 (R-1249 free). The tables of the earlier work orders are in this file at 92fe614b7.

## X13-WO11: the review's fixes

| Item | Commit | Number |
| --- | --- | --- |
| M1, row `isothermal.<unit>` | 0e587afdd | fault: FAILED by it alone, 7680 W at N = 4 (VERIFIED before); right 5.8e-11 W |
| M2, a line of rest states | fd2635572 | PF6 split in two, N = 8: VERIFIED (`LinAlgError` before); two irreversible: refused typed |
| S1, V3 tested | ee54ab873 | each half of V3 taken out fails its own test |
| S2, the step cap tested | a0a12cb57 | without the cap `steps` |
| M3, S3, N6, S4, the text of M1 | 92fe614b7 | text only |
| States against 9a934cc8a | | 36 cases and 81 runs of the tests (A17 to A51) bitwise equal, but for the new row |

## Closing run, at 92fe614b7 (the last commit of `src/` and `tests/` is a0a12cb57)

| Check | Result |
| --- | --- |
| Wide run `x13units-e7`, the 306 files of `x13units-e6` | 7516 passed, 0 failed, 39 skipped, 27 xfailed; F0 PASS |
| U1 | 17 of 17 cases; 14 of 14 older units |
| Pins | none moved: compiler 0584013d, PERF-2 F1 18f3bdbe, F5D a684656c (f491d608, 7a4eb1f9 under the base's hashes), registry ed27ac2e |
| `prepush.py --base origin/main`, clean worktree | 15 of 16 steps pass; FAIL `generators`: `t07_reference` alone (GC-19, as on main); UNMET `m06_w27_facts`, `x13_records_vetting` |
| `x13_records_vetting.py --check`, `venv-xcheck` | PASS, 14 controls on each record |
| ruff check, ruff format, mypy | pass |
| `codehealth diff --base 170e08a4a` | PASS, 416.20 -> 407.40 (405.40 before X13-WO11) |

## Open

- N1 to N5 of the review: not built, by the brief. `X13-RATE-ROW-SCREEN`: off (review, Q5).
- PF2 at N = 32: 0.85 s per iteration, 80 s for a run, most of it the openings (X13-Q6).

## Where things are

Units `std/{equilibrium_units,cstr,pfr}.py`, rows `std/reactor_rows.py`, rate law `std/rate_law.py`; index `node` `units_v2/nodes.py`, `material/reacted.py`; void labels `units_v2/forms.py`; kinetics binding `application/v2_kinetics.py`;
starts `application/v2_{reactor,plug_flow}_start.py`, their march `application/v2_start_march.py`, second and third start `application/v2_repropagation.py`; verifier `verify/{reaction_check,rate_check,plug_flow_check,claimed_phase}.py`, told of the unit by
`v2_instances.{conserved_terms,kinetic_terms,plug_path}`; notices `application/v2_run_report.py`. Test documents: `tests/x13/unit_support.py`.

**A change of `src/` after this point needs:** `registry_builtin.py --write` if a module of a descriptor changed, the compiler pin and PERF-2 if a module of `COMPILER_MODULES` changed. Method: the certificates as they are, under the base's hashes, and U1:
`~/.cache/line07/x13wo11.IrJV/u1.sh`. Bitwise comparison of the test runs: `recplug.py` (a pytest plugin) and `cmprec.py` there. Tests that import from `scripts/` need `PYTHONPATH=src:.:scripts`, else they skip. Do not edit `methods/compose.py`.
