# X10G: decisions and gate runs (append-only)

Grep, don't read whole. Newest at the bottom. Authority: `docs/derivations/X10G-registration.md`; work orders in
`docs/briefs/LINE07-X10G-WO*.md`.

## 2026-12-17: X10G-WO1 (classes and limitations; registration section 13 row 1)

Build lane, opus-engineer, worktree `.claude/worktrees/x10g`, base 887b40b8.

- DECISION X10G-WO1-1: `benchmarks/f6/coverage-limitations.yaml` carries `limitations_format:
  openflowsheet-coverage-limitations-v1` and a list `limitations` of `{method, capability, reason, remedy, owner,
  register}` (the registration names the fields, not the file's form; the format key follows `coverage-bases.yaml`'s
  `bases_format`). `register` names the register entry: syn001 R-1097 (section 3), pr-c1 `vocab:s:1` R-1096
  (section 4). Alternative: a mapping keyed by method. Reversible by: rewriting the file and `load_limitations`.
- DECISION X10G-WO1-2: the classifier (`coverage_matrix.predict`) has no MP-2 / step 0b branch; the brief puts step
  0b and `min_components` in X10G-WO3. Today no row would take it (no `max_components` is declared), so the classes
  are the same either way. Reversible by: WO3 adds the branch between MP-1 (b) and step 1.
- DECISION X10G-WO1-3: `counterpart` is a key of `built_as` rows only, as Amendment 8 (3) words it ("each row
  gaining `class` and, for `built_as`, `counterpart`"); other rows carry no such key. Alternative: `counterpart:
  null` on every row. Reversible by: one line in `classify` and `--write`.
- DECISION X10G-WO1-4: MP-1 (a) predicts refusal code `feed_phase_unmodelled` (the reference's), which admission
  never produces, so such a row always fails C4 as section 2.2 requires. A unit refused at step 0 has `class: null`
  and is reported `C3 unclassified(<unit>, <method>, <definition>)` (C4 is not reported for it separately).
- DECISION X10G-WO1-5: report form. Each problem is one summary item prefixed by its assertion (`C1` ... `C9`),
  named by triple or entry; the summary's parenthesis gains `; classes built N, not_meaningful N, limitation N,
  built_as N, internal N`; each log line gains a last field ` | class <c>` (appended last so the existing log
  assertions in `tests/f6/test_coverage_ci.py` hold unchanged).
- Consumers of `table_format` (`openflowsheet-coverage-matrix-v2` -> `-v3`): `tests/f6/test_coverage_cases.py`
  (the format pin) and `tests/f6/test_admission_sides.py` (the verdict-half comparison now drops `class` and
  `counterpart` beside `case`). No other reader of the format; `x10g_reference.py` reads `refusal`, `admitted` and
  `case` only (its `--check` PASS on the v3 table). The table is a D16 benchmark artifact, not a plan section 2.1 or
  2.2 frozen interface; v3 is Amendment 8 (3), proposed (card pending, so the branch merges only after it).
- Inert edit: `case_revision`'s template load is annotated `dict[str, Any]` (mypy `no-any-return`, present at the
  base); no behaviour change.
- Finding for WO2: M6 cannot be built with `Registry.build` on edited built-in tables: the legacy payload schema
  refuses `selectable: true` on `wilson-ig-v1` (`extension_invalid`, pointer `/payload/selectable`). The control was
  run on a registry view that replaces the one descriptor after the build (`dataclasses.replace` of its document);
  WO2's test can do the same.

### Gate (WO1)

- The v3 table equals the base table row for row once `class` and `counterpart` are dropped (every verdict and case
  member unchanged; only `table_format` and the two keys move). Per-row classes against
  `docs/derivations/scripts/x10g_reference.json`'s 132 base rows: 0 class mismatches, 0 counterpart mismatches.
- Mutations, each `coverage_matrix.run("check", ...)` exit 1: M1 (syn001 entry deleted) 11 `C7 ... matched by 0
  entries`; M2 (entry `cubic.pr-v1`, `vocab:s:1`) `C7 stale limitation cubic.pr-v1 (vocab:s:1)`; M3 (`admit`
  without step 0a) 3 `C4 disagreement` at pr-c1 x decanter, flash, pump plus `3 admitted cases not VERIFIED` and the
  table differs; M6 (`wilson-ig-v1` selectable) 11 `C7 ... matched by 0 entries` plus the table differs.
- `coverage_matrix --check` at the WO1 head: exit 0, "clean, 132 triples (11 v2 native units x 12 methods x accepted
  definitions; 50 admitted, 50 cases VERIFIED; 82 refused; classes built 50, not_meaningful 3, limitation 13, built_as
  44, internal 22)". `x10g_reference.py --check` PASS on the v3 table.
- `tests/f6`: base 887b40b8 588 passed, 1 xfailed (1108 s); the first branch run 1 failed, 587 passed, 1 xfailed:
  `test_e_f6_4_an_untyped_builtin_refusal_fails_the_check` (its mutation sets a refused row's `refusal` to `None`;
  C7 read `row["refusal"]["params"]` and raised). Fixed before the commit (`_capability` reads a missing refusal as
  no capability); the three touched files then 22 passed. F0 `corpus_identity.py --check` PASS (M1 50/50 ... M9
  42/42). Surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`): 2545 passed, 28 skipped.
- ruff check and format clean on the touched files; mypy clean on `scripts/coverage_matrix.py` (the project's mypy
  `files` are `src` and `benchmarks`; the two test files keep their base errors on untouched lines).
- At the code commit fb74be32: `--check` exit 0 (counts as above); M1, M2, M3, M6 each exit 1 again with the same
  problems; `tests/f6` 588 passed, 1 xfailed (1076 s), equal to the base. Mutation scripts (not committed; WO2 writes
  the tests): the scratchpad's `x10g_mutations.py` (M1-M3) and `x10g_m6.py` (M6, registry view).

## X10G-WO2 (coverage CI tests; registration §13 row 2)

- DECISION X10G-WO2-1: C13-C15 and M1-M6 are in `tests/f6/test_coverage_ci.py` (new tests, existing ones kept).
  C13 pins `class_counts` 50/3/13/44/22 (and 132 rows); C14 checks the 50 reference rows `class: built`,
  `projected: false` are `built` in the committed table by triple; C15 poses `std.pump` with `work_model:
  incompressible` on `composed.wilson-ig-v2` by replacing the unit's `coverage.parameters.work_model` on a
  descriptor copy and calling `run_case`: `refused`, `construct_unavailable`, `params.construct`
  `property:v:composed.wilson-ig-v2` (also `foundation: F4-WO4`, not asserted).
- DECISION X10G-WO2-2: M1, M2, M3, M6 run `cm.run("check", ...)` with the mutation (tmp limitations file,
  monkeypatched `admission.admit`, a registry view swapping `wilson-ig-v1` to `selectable: true`), exit 1 and the
  summary names the entry (M1 `C7 limitation std.pump, syn001, ...matched by 0 entries`; M2 `C7 stale limitation
  cubic.pr-v1 (vocab:s:1)`; M3 `C4 disagreement(std.pump, composed.pr-c1-v1, mat-v1)` plus 3 cases not VERIFIED; M6
  `C7 limitation std.pump, wilson-ig-v1, ...`).
- DECISION X10G-WO2-3: M4 (C10, `max_components`) and M5 (MP-1 (a) admission step) are `xfail(strict=True)` with
  reason "X10G-WO3: ..."; neither mechanic exists on this head (`max_components` appears nowhere in `src`). WO3 turns
  them into real tests.
- Numbers: `test_coverage_ci.py` 13 passed, 2 xfailed (313 s); `tests/f6` 595 passed, 3 xfailed (1155 s);
  `coverage_matrix.py --check` exit 0; F0 PASS (M1 50/50 ... M9 42/42); ruff clean on the test file.

## X10G-WO3 (step 0b, `min_components`, bases `units`; registration §13 row 3)

Build lane, opus-engineer, worktree `.claude/worktrees/x10g`, base 90c1758d. Commits e30662be (admission), e0509e0f
(coverage matrix and tests).

- DECISION X10G-WO3-1: steps 0a and 0b share one helper, `registry/capability.py` `_coverage_refusal` (0a first, then
  0b; 0a's verdict unchanged); the unit-side default is `MIN_COMPONENTS_DEFAULT = 1` there. `units_v2/manifest.py`
  only documents `min_components` and `{from: bases}`: the closed schema states the integer >= 1 (no rule a schema
  cannot state), so `manifest_problem` needs no new rule. Alternative: an accessor in `manifest.py` (registry would
  import units_v2 at admission). Reversible by: moving the constant.
- DECISION X10G-WO3-2: `max_components: 1` is derived in `scripts/registry_builtin.py` from the delegate's ADR 0063 D2
  rule (`SINGLE_RECORD_RULES = {identity, record}`), not a hand list; C10 restates the rule independently in
  `coverage_matrix.py` (`max_components_problems`, reported from `classify`).
- DECISION X10G-WO3-3 (digests, pre-1.0 policy): registry_sha256 7887fe75 -> 00f3a0bb; `tables.sha256` methods
  df9c718c -> 9341e364 (other lines unchanged); descriptor_sha256 composed.iapws95-v1 f1b63c05 -> 849cfc47,
  composed.coolprop-heos-v1 90e6f088 -> dfb080d9 (the two payloads Amendment 8 (1) names; read as part of "the
  registry digests"; no other descriptor moves); catalogue sha256 0b8dac28 -> e45d48fe. The application-results
  fixtures were rewritten by `t07_schema_fixtures.py --write` (as F4-WO2-6a did), which also refreshed their masked
  volatile members (distribution_version 0.6.0 -> 0.7.0.dev0, registry_sha256, self_sha256; `REGISTRY_VOLATILE`).
  No legacy byte moves. Admitted-triple delta: none (`coverage-matrix.json` byte-identical).
- DECISION X10G-WO3-4: a sub-entry's reaction is `reaction: {<component>: [p, q]}` (ADR 0065 Amendment 9-8, accepted
  on wp/W3: "§5.3's `stoich` reads as that member"); `key` and `split_top` stay `{from: bases}` parameters. C11 and
  C12 check it; the generated case does not write it as a reaction set yet (that needs 9-1's admission of reaction
  sets on the v2-compiled route, on wp/W3; W3-WO2b adds it). Reversible by: one branch in `case_revision`.
- DECISION X10G-WO3-5: C11 is computed exactly (`Fraction` of the records' stored `molar_mass` doubles, as
  `records/reactions.py` D7 does). Section 5.3's pr-c1 ammonia reaction gives 6.37e-18 relative (the registration's
  0.0 is a binary64 sum of the same values); the 1e-4 bound is unaffected.
- DECISION X10G-WO3-6: C12's reading: in a sub-entry's `parameters` a string must name a component (W3 `key`), a map
  of quantities must have exactly the (sub-)entry's components as keys (`split_top`); a `reaction`'s components must
  be among them (then C11 is skipped for it). A choice parameter stays inline in the manifest (a choice string from
  the bases would be flagged). A component map is instantiated entry by entry as `{c: Quantity}` (Amendment 9-3's
  form; the revision schema's third arm is wp/W3's).
- DECISION X10G-WO3-7: M5 needed no admission step: WO2-3's xfail reason read it as "MP-1 (a) step not built", but
  the registration's M5 is a mutation that must fail C4 *because* MP-1 (a) has no step (section 2.2; X10G-WO1-4).
  M5 cuts composed.iapws95-v1's `phase_models` to `[VAPOR]` on a registry view: std.pump (feed liquid) is predicted
  `feed_phase_unmodelled`, admitted by `admit`, so `C4 disagreement(std.pump, composed.iapws95-v1, mat-v1)`. M4
  deletes iapws95's `max_components` on a registry view: `C10 max_components(composed.iapws95-v1): declared None,
  rule identity gives 1`. The view helper `_patched_registry` is shared with M6 (M6 unchanged in effect).
- Anchor: `docs/derivations/F5-WO2b-design.md:89` `registry/capability.py:61` -> `:66` (codehealth drift warning).

### STOP X10G-WO3-S1 (at e0509e0f): the edit moves the compiler digest and the digests that follow it

The brief's STOP "the digest re-pin moves anything other than the registry and catalogue digests" is met. Amendment
8 (1) puts step 0b in `registry/capability.py`, which is in `COMPILER_MODULES` (`compile/structure_v2.py:123`; ADR
0060 D3 hashes those sources, docstrings included), so any edit there moves `compiler_sha256` and, through
`model_version`, v2 certificate and structure digests. X08-DA's step 0a moved it the same way (a9e7a8a6 -> c90e4c92).
Not re-pinned here. Failing at e0509e0f, all passing at 90c1758d (same commands):
- `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned`: b85bace6 -> a5f4c18f.
- `tests/test_perf2_reconstruct.py`: `test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot`
  (1b705c14 -> 1134d5d6), `test_the_canonical_certificate_digest_is_the_bundles_bytes` (F1-cold-1 ad0e2180 ->
  58e663f9, ...).
- `tests/test_f8_v2_route.py`: `test_sl18c_c7_g3_no_float_moves_and_the_structure_moves_only_in_unit_sources`,
  `test_fr2_f3_r0_moves_only_by_the_efficiency_row`, `test_fr2_f6_model_version_moves_only_by_the_descriptive_members`
  (e.g. FSR2 model_version af8e16b7 -> b2553515).
Default if ruled a registered move (pre-1.0 policy, STAB1F's pattern, fbff2b0f): re-take `COMPILER_SHA256_PIN`, an
`X10G_MOVED` map in `test_perf2_reconstruct.py` and the F8 route pins in one commit, after showing x, check values,
reasons and outcomes bitwise equal to 90c1758d's. Alternative: move step 0b out of a hashed module (contradicts
Amendment 8 (1)'s placement).

### Gate (WO3, at e0509e0f)

- `coverage_matrix.py --check` exit 0: 132 triples, 50 admitted, 50 VERIFIED, 82 refused; classes 50/3/13/44/22;
  table byte-identical (admitted-triple delta none). C10-C12 run (0 problems on the built-in bases).
- `tests/f6`: 1 failed (the compiler pin above), 621 passed, 1 xfailed (`test_f6s_a4_quality_b25`, F6-W5b2b-F1),
  1228 s; at 8cf4a24a (= 90c1758d's code) 595 passed, 3 xfailed. M4 and M5 now pass (0 xfail for them); new
  `test_too_few_components.py` (16) and `test_coverage_bases_units.py` (8).
- Surface suites: 2545 passed, 28 skipped. `test_f1_builtin_identity.py` + `tests/x08/test_liquid_admission.py`
  17 passed; `registry_builtin.py --check` clean; F0 PASS (M1 50/50 ... M9 42/42).
- ruff check/format clean, mypy clean on the touched src files and `coverage_matrix.py`.
- codehealth diff --base main --head HEAD: DIFF PASS, 2 touched files, debt 12.00 -> 12.00, 0 failures; one anchor
  drift fixed (above).
- DECISION X10G-WO3-S1-R (orchestrator, 2026-12-17): STOP S1 resolved as a registered move under the pre-1.0 policy
  (LINE07_RULES): step 0b must live in `registry/capability.py` (Amendment 8 (1)), a COMPILER_MODULES file, so
  `compiler_sha256` and the digests that carry it move. Re-take in one commit after a bitwise proof of x, check values,
  reasons and outcomes against 90c1758d, as STAB1F fbff2b0f. Work order `docs/briefs/LINE07-X10G-WO3r.md` (on main).
- DECISION X10G-WO3-S1-R2 (orchestrator, 2026-12-17, on WO3r's STOP): in scope of the registered move, each with its
  named cause and with x, state values (hex), check values, reasons, outcomes and r0 bitwise equal at 361b82c4 vs
  90c1758d (F5 cold, c1, c2; FB-04): (a) `registry_sha256` and the `data_lock` source row, from `methods.json`'s
  `max_components: 1` (Amendment 8 (1); the amendment names the registry digest as re-pinned); (b) FB-04's unit
  source rows (feed, sink, turbine), from `units_v2/manifest.py`'s bytes (Amendment 8 (2), `min_components`);
  (c) `compiler_sha256` and what carries it via `model_version`. Re-take all in one commit with these causes. Any
  other moved digest, or any numeric difference in the perf2 `fresh` sample (F1 cold/replay, F5D), is still a STOP.
- **S1-R2 proof and re-take (WO3r, 2026-12-17).** 0cf17019 vs 90c1758d, direct route F5 cold, c1, c2: CONVERGED
  VERIFIED each; 19 of 19 state values (hex) and every certificate field equal except `model_version` (1 field each).
  perf2 `fresh` (F1 cold, replay, F4 cold, F5D cold; `benchmarks.perf.run --mode count --pilot`): `x_sha256`, outcomes,
  (id, result), check values and reasons equal in 4 of 4; only certificate digests, F1's `structural_sha256`, timings,
  logs and `git_sha` differ; F4 (legacy_eo) digests unmoved. FB-04 (`fb04_run`): `x` equal, r0 `ecc98906` equal;
  structure rows moved: `compiler` (c), `data_lock` (a), `unit` feed, sink, turbine (b); structural document:
  `data_lock_sha256` (a), `composed.iapws95-v1` descriptor f1b63c05 -> 849cfc47 (a), `model_version`.
  Moves: `COMPILER_SHA256_PIN` b85bace6 -> a5f4c18f (c); `PRIOR_REGISTRY_PIN` 1b705c14 -> 1134d5d6, with STAB1 trials
  c3fd6c6f -> 47375d80, `P0_SNAPSHOT_SHA256` 384910f3 -> 5f1ec715 (a); F1 cold/replay certificate ad0e2180 -> 58e663f9
  (canonical 99c570b8 -> e31dbeb4, structural 0197e7e1 -> bbb27a33), F5D 5ee0b9cf -> 6a6e54a5 (a, b, c, via
  `model_version`; `X10G_MOVED`); FB-04 `model_version` @8bf7f33e -> @a961db2a, `structural_sha256` 0197e7e1 ->
  bbb27a33 (the f8 history tests undo `data_lock_sha256` and the descriptor: `_data_lock_before_x10g`).

## X10G-WO4 (close-out; registration §13 row 4), 2026-12-17 (base 58875472)

- DECISION X10G-WO4-1: the evidence directory and `work_package` are `X10g`, not `X10G`. The manifest schema's
  pattern (`X[0-9]{2}[a-z]?`, ADR 0059 D1, pinned by `test_rid_a01_pattern_is_one_alternative_added`) admits no
  upper-case suffix, and `test_evidence_manifests` requires directory name = `work_package`; the existing X10a, X10b,
  X10c use the lower-case form. Alternative: widen the pattern by an `X10G` alternative (a schema change and its pinned
  test; an ADR matter). Reversible by: renaming `evidence/X10g/` and the manifest field with that alternative.
- DECISION X10G-WO4-2: the manifest's directory commit is 58875472 (the head the checks ran at, as E0's c39f3d97);
  the WO4 commit itself carries manifest, harvest rows, `HARVEST_SIZE` (132, 1346, 193) -> (133, 1349, 193),
  `docs/support-matrix.md` and the F6 closing line. Three limitations, 0 non-pass checks, all class P.
- Gate (WO4, at 58875472): `coverage_matrix.py --check` clean, 132 triples, 50/50 VERIFIED, classes 50/3/13/44/22;
  `tests/f6` 622 passed, 1 xfailed (`test_f6s_a4_quality_b25`, F6-W5b2b-F1), 0 failed, 749.78 s; F0 PASS (M1 50/50 ...
  M9 42/42); `registry_builtin.py --check` clean (registry_sha256 eec7b884); `test_f1_builtin_identity.py` 6 passed.
  Finding F3 closed: `docs/F6_DECISIONS.md`, last section.

## X10G-FIX (fix round after the review `docs/reviews/X10G-review.md`; base e594304b), 2026-12-17

- DECISION X10G-FIX-1 (S1): a `property_method` payload's `max_components`, when present, must be an `int` (not
  `bool`) >= 1, else the registration refusal is `extension_invalid(<entry point>, <where>/payload/max_components)`,
  no new code. It is `_method_problem` in `registry/__init__.py`, reached from `_manifest_problem` (both
  registration paths; a separate call in each caller raised `Registry._package_descriptors`'s debt 8 -> 10, so none;
  `registry/__init__.py` debt 11.0 -> 11.0); not in `descriptor.py`'s `descriptor_problem`, whose module is in the composed methods'
  implementation sets (ADR 0060 D3: a source edit there would move the built-in registry identity). `registry/__init__.py`
  is a `COMPILER_MODULES` file: the re-take of DECISION X10G-FIX-5. `admit` unchanged. Tests: `"1"`, `0`, `-1`, `True`,
  `1.0`, `None` refused; `1`, `3` and absent accepted (`tests/f6/test_too_few_components.py`). Alternative: a schema
  `minimum` in `extension-descriptor.schema.json` (the payload is `{"type": "object"}` for every v2 kind, a schema
  change). Reversible by: removing `_method_problem` and its two calls.
- DECISION X10G-FIX-2 (S2): the ordering test uses `composed.pr-c1-v1` with `max_components: 1` added (a test double;
  it has `liquid_excludes`) against `std.pump` with `min_components: 2`, so both steps would refuse; it asserts
  `liquid_components_excluded`, then, with `liquid_excludes` emptied, `too_few_components`. With steps 0a and 0b
  swapped in `capability.py` it fails (`test_step_0a_comes_before_step_0b`, 1 failed, 24 passed); restored.
- DECISION X10G-FIX-3 (S3): the `scripts/coverage_matrix.py` docstring now says C8 checks that the counterpart is
  registered with `conn:mat-v1` and its row present, not that the counterpart row is built. Classes and counts
  unchanged (table bytes unchanged). The review's suggested line in registration section 12 is not added (outside the
  work order).
- DECISION X10G-FIX-4 (N5): `ZeroDivisionError` joins the C11 handler's tuple; a zero denominator or an all-zero
  reaction is a `C11 <where> reaction: ZeroDivisionError: ...` problem on that row
  (`tests/f6/test_coverage_bases_units.py`, two cases).
- DECISION X10G-FIX-5 (re-pin, one cause: "X10G-FIX S1, `registry/__init__.py`"). Proof, e594304b (detached worktree,
  removed) vs the fix: F5 cold, c1, c2 on the direct route (1776 fields over the three): equal except
  `certificate/model_version` (3 of 3); state values (hex) and every check's value, result and reason equal. perf2
  `fresh` (`benchmarks.perf.run --mode count --pilot`, F1 cold, replay, F4 cold, F5D cold): `x_sha256`, `checks_sha256`,
  outcome, status, newton counters equal in 4 of 4; only certificate digests, F1's `structural_sha256`, timings and
  load differ; F4 digests unmoved. FB-04 (`fb04_run`, tests/test_f8_v2_route.py): passes unchanged, `x` and r0 equal
  (its structure pins are history-undone). Moves: `COMPILER_SHA256_PIN` a5f4c18f -> 23b7d596; F1 cold/replay
  certificate 58e663f9 -> f346e153 (canonical e31dbeb4 -> d60804b8, structural bbb27a33 -> 09775b76), F5D 6a6e54a5 ->
  19b2d87d (`model_version`; `X10GF_MOVED`). No `registry_sha256` move, no admitted-triple change.
