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

## VR-3

opus-engineer, 2026-12-13, branch `wp/VR` from `1e8ab620` (V-1: the declared specification tolerance is checked;
ruling §4.2, ADR 0065 Amendment VR D3/D4, card `ofs-line07-vr-amendments` A with defaults Q1, Q2, Q5, Q7).
Commits `2381e450` (reference script and `benchmarks/vr/reference.json`), `b26a1d83` (check, wiring, tests, R0).

- Placement: `_Verifier.specification_rows` runs inside `compiled_checks` right after the fresh Jacobian is built,
  appended to check (1)'s rows (after the last residual/label row, before `state_point.*`). It reads the fresh
  residual and the **unopened** fresh Jacobian (before swap or routing replacement), the verifier's swapped row ids
  and the fresh compile's points whose amounts in `x` are `_dormant`.
- DECISION VR-3-1: `s = |t|` (no scale, Q1) is the exact rational of the binary64 target, `Fraction(t)`, not
  `D(t)`. SC-4 gives 2.9815e-10 both ways (measured). Alternative `D(t)`. Reversible by: one line.
- DECISION VR-3-2: when the fresh residual is unavailable (`residual.all` unsupported, run already `UNVERIFIED`), no
  `specification.*` row is written. Alternative: write the variable-target rows anyway. Reversible by: one call.
- DECISION VR-3-3: order inside a row: form refusal, unit/value refusal, tolerance refusal, then dormancy
  (`not_applicable`), then target absence, then derived availability/degeneracy. A malformed declaration on a
  dormant stream is `unsupported`, not `not_applicable`. A `{derived}` target with `component` or `phase` is
  `specification_form_unsupported` (the binding refuses it as `construct_unavailable`). Reversible by: reorder.
- DECISION VR-3-4: `specification_declaration_missing(<S>)` rows follow the declared rows, in the fresh compile's
  row order, subject `<S>#spec`. Reversible by: one loop.
- DECISION VR-3-5: `sheet_method.declarations` declares the whole policy entry (`absolute`, `relative`, `scale`)
  and a derived target as `{derived, version: "1", stream}`; τ is then `RN(a + r·s)` exactly (equal to the policy
  float for every F6 kind, `relative` 0). Reversible by: the helper.
- DECISION VR-3-6: SC-9 to SC-12 and SC-19 re-certify FB-04's evidence with the declarations edited
  (`replace(evidence, x=..., specifications=...)`) rather than re-running an edited revision; SC-15 proves on a real
  run that a tolerance-only edit moves nothing upstream. SC-21 writes its own FB-04 bundle in the new test file;
  `test_fr2_f3_*` in `tests/test_f8_v2_route.py` carries the same removal chain.
- **SC-18 measured** (flowing T-mode heater, `run_t_mode(N1, 350.0)`): at the solve `specification.htr_out` = 0.0 K
  (r = 0.0 W, J = -3424.207765847702 W/K). With `x[htr_out~x[T]]` raised by 1e-6 K: `residual.htr_out#spec` =
  9.999999974752427e-07 (fail at 1e-9), `specification.htr_out` = **4.8169054821380975e-15 K** (pass;
  r = -0.003424207679927349 W, J = -3424.2077050667276 W/K). Below the 1e-11 K bound by 2000x; above §4.3's 5e-16 K
  second-order estimate and below its 4e-13 K roundoff floor.
- Other measured: SC-9 e* = 1.000017846308765e-10 bitwise (M3 holds on this host); SC-16 43 pins bitwise 0.0 in 14
  cases (FB-04 1, 13 coverage cases: 13 `q_unit` + 29 feed-amount pins). SC-14's 1.0 kW twin binds bitwise as the
  1000.0 W case, τ 7e-10.
- R0 registration: FB-04 `artifact_r0_sha256` `2ba4f91f...` (`FB04_R0_VR2`) ->
  `ecc9890607722a18fa211da10510e441f1eff1c5bb029e40a516d29988ef1363` (`FB04_R0_VR`); with `specification.n_feed`
  (pass, 0.0, 1e-09) removed it is `FB04_R0_VR2`, with `phase_admissibility.phase_report` removed too
  `FB04_R0_F5WO2A`, exactly. `structural_sha256` moves with R0 (no live pin). X08 has no R0 pin.
- Identity: `compiler_sha256()` `d0028d83...` and FB-04 `model_version` `FSR2-4dc08514026c@8883023c...` equal at
  `1e8ab620` and at this head (both trees run); no `COMPILER_MODULES` file and not `units/__init__.py` edited.
- Gates at `b26a1d83` (log `~/.cache/line07/vr3-gates/`): `tests/f6/test_vr3_specification_check.py` 21 passed;
  with `tests/test_f8_v2_route.py` 40 passed; `vr_reference --check` PASS; `coverage_matrix --check` clean, 50
  admitted, 50 VERIFIED, table bytes unchanged; `registry_builtin --check` clean (`1b705c14...`);
  `test_f1_builtin_identity` 6 passed; VR-1 + VR-2 tests 47 passed; `tests/f6 tests/f5 tests/f4 tests/test_f8_*.py
  tests/test_f2_*.py` 2003 passed, 14 xfailed; `tests/x08` 42 passed; F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4
  61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); surface suites 2544 passed, 28 skipped, 1 failed: the
  known `test_t08_w2_support_envelope.py::test_a21_*` (fixed on main `c422d2c7`). No served digest moved. ruff and
  format clean on the touched files; mypy clean on the touched `src` and `scripts` modules.
- For the reviewer: the derived path is exercised only by hand-assembled sheets (M8); `x08`'s `q_decanter` at 1e-9 W
  measured 0.0 here (M5's risk is for other CI legs, §9 Q3).

## VR-4

opus-engineer, 2026-12-13, branch `wp/VR` from `962fdfa3` (brief `docs/briefs/LINE07-VR-4.md`: the fix round of
`docs/reviews/VR-review.md`, codex VR-RES-1's SC-4 discriminator, `main` merged in, the manifest). Commits
`017bc4d2` (finding 1), `e0a66a91` (item 2), `76d6c312` (SC-4), `0c002d6f` (item 5).

- **Finding 1, the two dormancy rules alone** (`specification_check.py:172`). New
  `test_sc17_each_dormancy_rule_alone_leaves_not_applicable` (pure function: a variable target with only
  `swapped={S#spec}`; a derived target with only `swapped={S#xform}`; a derived target with only `asleep={S#xp}`;
  each `not_applicable(ZERO_FLOW)`; the derived control with neither evaluates `pass`; a variable target with
  `asleep={S#xp}` still evaluates) and `test_sc17_a_swapped_variable_pin_on_a_dormant_heater_certifies` (a dormant
  `std.heater` sheet whose outlet ĥ is pinned at 5e5 J/kg by a variable target: `heater_dormant` swaps
  `spec_O_h#spec`; `specification.spec_O_h` is `not_applicable(ZERO_FLOW)`; certificate `VERIFIED`).
  **Mutant runs** (scratch edit of line 172, file restored by `git checkout`, `git diff` empty after):
  rule (a) deleted (`if derived is not None and point_id(...) in asleep:`): `-k sc17` 2 failed, 1 passed (both new
  tests fail; the old SC-17 passes, as the review measured). Rule (b) deleted (`if rows & swapped:`): 1 failed,
  2 passed (the pure-function test fails).
- DECISION VR-4-1: the route-level case certifies a dormant `std.heater` with a variable pin on its outlet ĥ, not
  the C2 probe mixer of `test_zero_flow_swap.py:71`. The probe mixer has no evidence builder (`probe_forms` builds a
  `V2Problem`, not a `Sheet`), and `std.mixer` has no free duty, so a pin on its outlet ĥ with every inlet dormant
  leaves the energy row `0 = 0` and the system singular. The heater is the review's other named failure scenario
  ("a dormant mixer's or heater's outlet `h`/`T` variable") and needed no product code. Alternative: build a
  `Sheet`-hosted probe mixer with a free `q` (new test scaffolding). Reversible by: the one test.
- **Item 2** (`v2_compiled_run.py:1392`): `specifications=tuple(copy.deepcopy(parsed.document["specifications"]))`.
  Same content; no byte moves (F0 and FB-04's R0 pins below).
- **Item 5**: `sheet_method.declarations` and the VR-3 `_derived` helper write `version: "1.0.0"` (the semver the
  schema accepts, as `tests/f6/test_specifications.py`'s C3 cases write it); supersedes VR-3-5's `"1"`. No
  registered derived-quantity descriptor carries a version yet; `"1.0.0"` is the string the route's tests use.
- **SC-4 discriminator** (codex VR-RES-1): 1.1 K, absolute 0, relative 1e-9, no scale: τ bitwise
  `0x1.2e5d9e5c45271p-30` (`Fraction(t)`, VR-3-1) against `0x1.2e5d9e5c45270p-30` under `D(t)`.
  `scripts/vr_reference.py` derives and self-checks both, and `benchmarks/vr/reference.json` gains the row
  `"SC-4 Fraction"`. Mutant `abs(_decimal(target))` at `specification_check.py:106`: `-k sc4` 1 failed; restored.
  The naive `1e-9 * 1.1` equals the `Fraction(t)` result here, so the test compares against `D(t)` bitwise.
- Recorded follow-ups, not done here: review item 3 (one `_asleep(points)` helper for `v2_certificate.py:512` and
  `:830`, which agree by construction today) and item 4 (a route-level SC-18 twin and a
  `specification_derived_unavailable` refusal if `<S>#xform` enters the routed set; both wait for W3-WO13).
- **Merge** `863f4f2c`: `main` at `692a7385` (carries X08's `c422d2c7`) merged into `wp/VR`, no conflicts (no file
  changed on both sides since `b0ededd3`). Before it, at `0c002d6f`: `tests/f6` plus the VR-touched tests 744 passed,
  1 xfailed (2242 s).
- **After the merge** (`863f4f2c`): VR-1/VR-2/VR-3 files, `test_f8_v2_route.py`, `test_m07a_harvest.py` 94 passed;
  surface suites (`test_t07_*`, `test_t08_w2_*` incl. `test_t08_w2_support_envelope.py`, `test_m07a_surface_chain`)
  2545 passed, 28 skipped, 0 failed; `test_f1_builtin_identity` + `test_evidence_manifests` 751 passed, 19 skipped;
  coverage clean, 50 admitted, 50 VERIFIED; F0 PASS (M1 50/50 ... M9 42/42); `vr_reference --check` PASS;
  `registry_builtin --check` clean (registry_sha256 `1b705c14...`); ruff and format clean on touched files; `mypy`
  no issues in 507 source files.
- DECISION VR-4-2: the evidence schema's `work_package` pattern refused `VR`. Admitted by ADR 0059 D3's own
  procedure (Amendment 2, `|VR` after `|V17C3`, one isolated commit `7fbe3a61`, as `V17C3` was). Alternative: file
  the evidence under another id. Reversible by: reverting `7fbe3a61` and re-keying the manifest. At `7fbe3a61`:
  manifest tests and F1 identity 757 passed, 19 skipped; registry clean; coverage 50 VERIFIED; F0 PASS.
- Manifest `evidence/VR/7fbe3a6154d06c4dae112a310f9ad1018651dc79/manifest.json`, status `implemented`.
