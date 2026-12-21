# CAP-PILOT-2 checkpoint (engineer 1, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md`, decisions and STOPs `docs/F6GAP_DECISIONS.md` (read the STOP first).

## Done
- **GAP-2 built**, commit cc1f3a06 (base ba10a9ae): `thermo/wilson_ig_v2.py` (refuse only the zero
  component's own ds/dn), `phase/flash.py` `delegated_flash` (pre-flash refusal removed; `screen` hook on
  `native_flash` refuses `flash:PS:zero_amount` when a present s-column or a row is non-finite, DECISION
  F6GAP-3), `methods/delegated_face.py` docstring. Tests: `tests/test_s11_wilson_v2.py` A78 (G2.1-2),
  `tests/f5/test_f6gap_gap2.py` (G2.3-6, G2.8), `tests/f5/test_delegated_route.py` R4 PS now served,
  `tests/f5/test_delegated_face.py` split test on a pre-F6GAP stub + `test_wilson_s_takes_the_retry`.
- Pins moved and logged: `COMPILER_SHA256_PIN` 84ede3cd -> 5e6421d3 (F6GAP-PIN-1); builtin
  `registry_sha256` 03aa9f67 -> b24c6d6b (wilson's source-hash `implementation_sha256`, F6GAP-PIN-2, flagged).
- Measured: tests/f5 + S11 wilson/GP suites at cc1f3a06's tree: 787 passed, 1 skipped, 13 xfailed,
  1 failed (STOP F6GAP-S1's node only; log `~/.cache/line07/f6gap-g2d.log`). G2.3 Z1: T rel 1.50e-16,
  amounts 0.0 mol/s. G2.4 trace 1e-12: Z1 −2.379e3, Z2 −4.768e1. Whole-tree ruff check/format clean; mypy
  clean on the two source files.
- Pending at hand-over: job `f6gap-g2e` (structure_v2, f1_builtin_identity, surface suites t07/t08_w2/
  m07a_surface_chain, then F0) - log `~/.cache/line07/f6gap-g2e.log`, F0 log `f6gap-g2e-f0.log`. Read its
  SUMMARY line; a red there is the next engineer's first item.

## Result of f6gap-g2e (arrived after hand-over)
- F0 at cc1f3a06: FAIL (M2 5/61, M3 5/61, M6 2/85, M9 1/42): **STOP F6GAP-S2**, see the decisions file.
- The pytest part did not run: xdist collection mismatch. The param ids of `tests/test_t07_w2d_noncanonical.py`
  carry an object address. Run the surface suites without `-n`, or with `-p no:xdist` for that file.

## Open STOPs
- **F6GAP-S2**: wilson-ig-v2's source-hash `implementation_sha256` sits in the S11-GP cases' `model_version`, so
  GAP-2's ruled edit moves F0 M2/M3/M6/M9 for GP-C1..C3, GP-M1, GP-M2. Not re-pinned.
- **F6GAP-S1**: G2.4's "|.| > 1e2 at 1e-12" contradicts the ruling's P13 at Z2 (−47.7). Node fails as
  written; design-lane reading needed (proposed in the decisions file). No tolerance changed.

## Next step: GAP-1 (ruling §2; nothing built yet)
Recon anchors (at cc1f3a06):
- `phase/flash.py` `flash()` ~l.171: refuses PBETA on every non-native method (`flash_spec:beta/P`); C = 1
  delegating route goes `discover` -> `solve_fixed_set` (`phase/fixed_set.py` l.114) -> route "saturation".
  Add PBETA to the C = 1 two-phase reduction (`lever_rule` l.81 reads Tsat and slope τ'; for PBETA β is given:
  amounts (β n, n − β n) by family, rows of ruling §2.2), E1 (empty family evaluated at whole n), E2 (+0.0).
- `material/model.py` `_beta_admitted` ~l.1696 (registration refusal `state_point_spec:beta/P` unless native
  with `beta_phase`), `_beta_refusal` ~l.1710 (value refusals; add `invalid_spec` {point, quantity, value} for
  β outside [0,1]/NaN/inf, −0.0 -> +0.0), PBETA evaluation sites l.546, 921, 1049, 1163, 1217, 1735, 1796.
  Static route condition: not `NativeProvider`, one component, answers `Tsat` (iapws95-v1, coolprop-heos-v1).
- `verify/phase_check.py` l.483 (`saturation on a split face is not built`), `_beta_spec` l.532,
  `_saturated` l.558, `_saturation_one` l.581: spec row with VAPOR counted, saturation row at β* ∈ {0,1}, τ_tm 1e-8.
- Registry `flash:PBETA` provision (W3S3.A4), `scripts/registry_builtin.py --write`, `coverage_matrix --write`
  (two separator rows -> built; OQ-1), ADR 0062 D2 and ADR 0065 count errata in the matrix-move commit,
  OQ-2 catalogue check, G1.12 pins (W3S1.A10 third clause, `tests/f6/test_specifications.py` β line).
- Reference values: `docs/derivations/scripts/f6gap_reference.json` `gap1`.
Then: F2 register entry for GAP-2 (`docs/decision-register.md`), B3-B6 end measurement (ruling §4.4, add
`f6_equivalence.py --summary`), `docs/CAP2_ACCEPTANCE.md`, B7a-B9.

Test runs: no xdist in `.venv`; use `.venv-testmap/bin/python -m pytest -n 8` through
`.claude/skills/line07/run.sh` (LINE07_CORES=8); it queues behind CH07 jobs on the flock.
