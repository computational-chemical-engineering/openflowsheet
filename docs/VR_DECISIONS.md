# VR — build decisions (verification and replay repairs V-1, V-2, V-3)

Append-only. One line per choice: `DECISION: <question> -> <choice>. Alternative: <x>. Reversible by: <how>.`
Ruling: `docs/derivations/VR-verification-repairs.md`; card `ofs-line07-vr-amendments` VERIFIED A.

## VR-1

opus-engineer, 2026-12-13, branch `wp/VR` from `b0ededd3` (V-2: the manifest's outcome reaches the replay).

- DECISION VR-1-1: where the manifest entries go in `differences` -> after every existing entry: the artifact
  differences, then (v2) the usage cross-check (`NO_USAGE` / `extension_use_undeclared`), then the manifest entries
  (`NO_MANIFEST` or `manifest_differences`, members in code-point order). Every entry that exists today keeps its
  index, so a report differs from today's only by appended manifest entries (§5.1's last sentence). Alternative:
  manifest entries first. Reversible by: moving one `found +=` line in `replay_v2._compared` and `replay.replay`.
- DECISION VR-1-2: how RP-5 (D2.4 drift, MATCH) is built -> the archive is written with the rerun's
  `near_threshold` flag on check 0 too, so the verdict word is the one thing that moves. Measured: a flag on the
  rerun's side alone is itself an R0 difference (`solution-certificate.json<root>.checks[0].near_threshold: True
  against False`, verdict `MISMATCH`), because `run.identity` projects the flag. RP-6 and RP-7 use the plain and the
  flagged archive respectively. Alternative: none that leaves the flag uncompared without a rule change. Reversible
  by: editing the `flagged_archive` fixture.
- DECISION VR-1-3: the test-only factory's rerun manifest (`tests/f8_bundle_v2_support.py` `rerun_v2`) -> the v1
  route's fresh manifest recorded as `_record` records one (`as_v2`, factored out of `_record` unchanged), over the
  bundle's own data lock and the process registry at rerun time. `extensions_used` and `environment.registry` are
  not compared, so an edited registry still reaches step 5 as before. Alternative: copy the archive's v2 members.
  Reversible by: one function.
- Runtime rule: `manifest_differences` compares by exclusion (every structural member but `EXCLUDED`), so a member
  added later is compared by default at runtime and fails RP-11 until it is classed; the v1 path restricts to
  `RESULT_WORDS` (§9 Q4 default).
- Re-pin (not a choice, the rule's consequence): `tests/test_t08_adr0025.py::test_a14_the_rc_controls[c2]` named one
  path; `t08_rc.reseal` writes C2's manifest with the certificate's `FAILED`, so the v1 replay now also names
  `run-manifest.json<root>.verification_status` ('VERIFIED' against 'FAILED'). Verdict `MISMATCH` and the RC
  script's `passed` unchanged; the expected paths gain the manifest entry.
- Measured at the VR-1 head: `tests/test_vr1_replay_manifest.py` 36 passed (RP-9 11 cases, RP-10 12 cases + the
  class check); core set (VR-1, f8 replay v2, k05 replay, t08 adr0025, f1 builtin identity, f8 run evidence, f8 v2
  route, t08 w2 cli rerun) 216 passed after the C2 pin; surface suites 2544 passed, 28 skipped, 1 failed:
  `test_t08_w2_support_envelope.py::test_a21_every_item_is_classified_once_and_resolves` (26 unmapped
  `evidence/X08/26932a44.../manifest.json` checks), which fails identically at `b0ededd3` without VR-1 (pre-existing,
  X08's evidence vs the A21 envelope; not touched here). F0 PASS (M7 52/52); `registry_builtin --check` clean
  (`registry_sha256 1b705c14...`); mypy clean (506 files); Codex probe: control `MATCH ()`, mutant `MISMATCH`
  with the outcome entry.

## VR-2

opus-engineer, 2026-12-13, branch `wp/VR` from `6348203b` (V-3: the verifier reconciles the phase report with the
compiled points; ruling §3.2, ADR 0064 Amendment VR D7). Code commit `b9ea5815`.

- Anchors rechecked at this head: the point loop is `verify/v2_certificate.py` `point_checks` (`:773` on), the
  certificate's copy of the report `certify` (`:1072`). The row is appended once after the loop (after the last
  point's rows, before `stream_point.*`), only when `phase_report is not None`; `U` and `Z` use the loop's own
  `self.e.points` and `_dormant(values[:count])`. A point whose verifier opening is refused counts as active.
- DECISION VR-2-1: how RC-10 reaches the 50 coverage cases and X08 -> a compile-only helper in the test
  (`parse`, `admit`, `route._material`, `_topology`, `_compile`: `run_v2_compiled`'s first steps, no solve), its
  control that it returns FB-04's run's point set exactly; X08 on `test_std_decanter`'s sheet route. Measured: a
  full X08 sheet run inside the test took 447 s; the helper runs RC-10 in seconds (whole file 48 s). X08's
  producer report reconciling is judged by X08's existing `VERIFIED` tests (`tests/f6/test_std_decanter.py`,
  `tests/x08/`), which now include the row. Alternative: 51 full runs. Reversible by: one helper.
- Test strength (not a choice of the ruling): every mutation compares the whole certificate with its control
  (same state re-certified unmodified), every check as a document in order, except the rows the ruling names
  (the reconciliation row; RC-5/RC-9 the `turbine#isen` rows; RC-7 the three points' rows).
- R0 registration (the rule's consequence): FB-04 `artifact_r0_sha256` `91b5236f...` (`FB04_R0_F5WO2A`) ->
  `2ba4f91f337b0ddcf36f38c5029673c05f23f9414691b2df3b6e770fb8393120` (`FB04_R0_VR2`, `tests/test_f8_v2_route.py`);
  with the one row `phase_admissibility.phase_report` (pass, 0.0, 0.0) removed from the written certificate R0 is
  `FB04_R0_F5WO2A` exactly (`test_fr2_f3_*`). The manifest's `structural_sha256` moves with R0; no test pins it
  live (the structural tests restore R0 first). X08 has no R0 pin. `compiler_sha256` and `model_version` did not
  move (no `COMPILER_MODULES` file edited; `test_fr2_f6_*` passes unchanged).
- Measured at `b9ea5815`: `tests/f6/test_vr2_reconciliation.py` 11 passed (RC-1 to RC-9, RC-10 in two: FB-04 and the
  50 coverage cases, 90 point ids in 51 cases; X08 `feed#feed`, `decanter#drum`); `tests/f6 tests/f5 tests/x08
  tests/test_f8_*.py tests/test_vr1_replay_manifest.py tests/test_f1_builtin_identity.py` 1355 passed, 14 xfailed;
  `coverage_matrix --check` clean, 50 admitted, 50 VERIFIED, table bytes unchanged; F0 PASS (M1 50/50 ... M7 52/52,
  M8 105/105, M9 42/42); `registry_builtin --check` clean (`registry_sha256 1b705c14...`); surface suites 2544
  passed, 28 skipped, 1 failed: the known `test_t08_w2_support_envelope.py::test_a21_*` (26 unmapped
  `evidence/X08/26932a44.../manifest.json` checks; fixed on main `c422d2c7`, not here). No served digest moved.
  ruff, format clean on the touched files; mypy clean on `v2_certificate.py` (tests are outside mypy's `files`).
