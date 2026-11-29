# F6 build decisions (append-only)

Build-lane choices for package F6 (unit-model framework v2) that ADR 0065 leaves open. ADR 0065 is Proposed; the
build follows its text as it stands (rules file `docs/LINE07_RULES.md`). Where it is silent or ambiguous, the reading
taken is the one that changes no existing byte. Each line: `DECISION`, the choice, the alternative, and where it lives.
Each is revertible on its own. Batched for the package's one design-lane ruling round (CLAUDE.md, agent budget).

## F6-WO1 (types, manifest, ids), 2026-11-30 (SL-03 of `docs/derivations/LINE07-slice.md`; base 64fa9c19)

Files: `src/openflowsheet/material/vid.py`, `tests/f2/vid_parse.py` (docstring), `src/openflowsheet/units_v2/
{__init__,types,manifest}.py`, `schemas/{model-manifest-v2,unit-declaration}.schema.json`, `schemas/registry.json`,
`schemas/extension-descriptor.schema.json` (two payload `$defs`), `src/openflowsheet/registry/descriptor.py`
(`PAYLOAD_DEFS`), `src/openflowsheet/registry/builtin/tables.sha256`, `docs-site/guide/plugins.md` ("Kinds"),
`tests/f6/{test_vid_unit_fields,test_manifest_v2,test_types_v2}.py`, `tests/f6/fixtures/manifest-v2/`.

- **DECISION WO1-1. D2's "every row index set resolvable" reads: `carried` and `port` need a material port;
  `reaction` needs an internal variable indexed by `reaction`.** The ADR states the rule, not what resolves an index
  set. Alternative: leave the rule to the compiler (F6-S1), which sees the definitions. Isolated in commit a0a6dfcb
  (two invalid fixtures). **Design-lane question.**
- **DECISION WO1-2. Spellings where D2's table is terse** (`model-manifest-v2.schema.json`): `variant_of` is a
  top-level member beside `modes`; `t_seed` is a top-level member (not a key of `reactivation`, whose keys are port
  names in the same alphabet), spelled `{parameter: <name>}` | `{specification: true}` | `"first_flowing_inlet"`;
  a point's `amounts` is `{port: <name>}` | `{rows: [<row id>, ...]}`; a v2 `holdup_balance.holdup` is
  `{cv, kind, index: "carried" | null}` (D2's `{cv, kind, index}`; v1's `symbol`, `quantity`, `dimension` dropped,
  the row carries `quantity_kind` and `dimension`); `heat_curve` is one object or `null`; `phase_inactive.slot` is a
  string; quantity kinds are strings (F2 WO2-8). One spelling per manifest (F2 WO2-6): every member required except
  `sides` (D2: omitted = one side `main`), `coverage` (required by `status`, which is the descriptor's) and
  `equipment` (`preview`). Stated in the schema, not in the rule list: a signal port requires `quantity_kind`,
  `accepts` and `side` are material-only; a structural parameter is not manipulable; `cosimulation` requires
  `stateful: true` and `modes: [dynamic]`, `native` requires `stateful: false` (D2, D14). **Design-lane question**
  (the spellings).
- **DECISION WO1-3. D2's rules are refused `extension_invalid(<entry point>, <pointer>)`** (ADR 0060 D7's code; the
  pointer locates the rule: `units_v2.manifest.manifest_refusal`). No new code: "typed, at registration" is the
  registry's refusal of a descriptor, which is this code. Also checked, from D2's `sides` row: every material port in
  exactly one side (three fixtures). Holdup kinds: the default registered set is ADR 0066 D3's five seeds until
  F7-WO1 registers the F1 kind `holdup_kind` (`ManifestContext`). Alternative: one code per rule (none exists).
- **Not built: D2's `out_min <= out_max` for `std.pid`.** `out_min`, `out_max` are instance parameters (D10; every
  parameter is required in the instance, none in the manifest), so a manifest alone cannot break the rule. Default:
  F6-WO7 checks it when it binds `std.pid`; the code there is a design-lane question (no catalogue code names a
  parameter-order violation).
- **DECISION WO1-4. `unit_model`'s v2 payload is not in `PAYLOAD_DEFS`.** F1's tests register extension
  `unit_model` descriptors with `payload: {}` (`tests/f1_harness.py:43`); wiring the manifest check into
  `descriptor_problem` would quarantine them, and ADR 0060 D1 keeps the v2 form `preview` until ADR 0065 is Accepted.
  The check exists (`units_v2.manifest`); the switch is a branch in `descriptor_problem` plus those fixtures, at
  acceptance or when F6-WO5 registers `std.*`. Alternative: switch now and rewrite F1's fixtures.
- **DECISION WO1-5. `semantic_role` and `equipment_class` payloads are installed in `PAYLOAD_DEFS`** (D15), `preview`
  while ADR 0065 is Proposed (F2 WO2-8's pattern). Identity: `registry_sha256` unchanged
  (`1b7db34e…`, `tests/fixtures/registry/builtin-sha256.txt`); the four built-in tables byte-identical;
  `tables.sha256` moves on every line by design (the descriptor schema's bytes enter each table's SF-8 digest; no
  F0 check or served digest reads it): core `3538f634`→`0855fcb5`, legacy `c2d5190f`→`cb35cac9`, material
  `504bd862`→`20e631ed`, records `c6861f41`→`0352ff6c`. Revert: that commit alone.
- **STOP (reported, not done): `semantic_role`'s 18 built-in descriptors (D15) are not registered.** Registering
  them moves `registry_sha256` (E-F1-5's committed constant), which the brief makes a stop. Ready for it:
  `units_v2.manifest.SEMANTIC_ROLES` (ADR 0054's 14 in the v1 enum's order, held equal by a test, then `utility`,
  `controller`, `shaft`, `relief_device`) and the payload schema. Choice I would make: a fifth built-in table
  (`registry/builtin/units.json`, from `scripts/registry_builtin.py`), the E-F1-5 constant re-registered in that
  commit (I8), the 18 `description` texts written from ADR 0054. Needs: the orchestrator's go and the description
  texts' source.
- **DECISION WO1-6. D4's id shapes** (`material/vid.py`): `Q[<port>]`, `W[<port>]`, `x`, `xi`, `r`, `p`, `z` take
  exactly one index, no point, no substream (a connection's `Q`, `W` keep zero indices, so the index count tells
  them apart); at a control volume `N`, `A` are on a substream with a connection's `n`, `a` index counts, `U` takes
  none, `K` one, and none takes a phase (D4's table shows none). Every existing id renders and refuses as before.
  Alternative: allow a phase on a volume (per-phase holdups, ADR 0066's to ask for).

- **DECISION WO1-7. F6's `sha256` names are classified in an F6 addendum** (`benchmarks/f6/
  numerical_policy_external.yaml`, listed last in `scripts/t08_numerical_policy.py` `ADDENDA`; F2 WO6a-4 and F8
  WO1-2's precedent): `method_set_sha256` exact; `definition_sha256` keeps F2's class. Found by
  `tests/test_f1_operations.py::test_fu_a6_the_partition_still_guards_v2s_domain` (ADR 0025 D2.3's closed
  partition). `numerical_policy_v2.yaml` is unchanged (sha256 `6b449911…`, `--check`).

Evidence (measured 2026-11-30 on `wp/F6`; `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:scripts`):
- E-F6-2 schema part: `tests/f6/test_manifest_v2.py` 33 passed (7 valid shapes; 18 invalid fixtures: 12 over D2's
  rules incl. the sides partition and WO1-1, 6 schema refusals; each `extension_invalid` at its pointer).
  `tests/f6/test_types_v2.py` 3 passed.
- E-F2-5 extended: `tests/f6/test_vid_unit_fields.py` 32 passed (10^4 structures + 200 two-substream holdups, 9862
  distinct ids, none a legacy form); `tests/test_f2_vid_layout.py` unchanged, passes (E-F2-5's own: 8756 distinct).
- F0 `scripts/corpus_identity.py --check`: PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
- Surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`): 2387 passed, 28 skipped (served
  digests unmoved).
- f1, x01, f2, f6, schema-registry tests (`grep -l registry.json tests/`): all pass, except 5
  `test_m05_study_record.py::test_the_schema_rejects_an_undeclared_field[...]` that fail only when that module runs
  after this file set. **Found, not caused:** main 28da062d fails the same 5 with the same command (alone, the
  module passes 53/53 on both).
- `scripts/t08_numerical_policy.py --check`: `numerical_policy_v2.yaml` equals its regenerated bytes (`6b449911…`).

Left for WO2/WO3 and later: per-side admission (`units_v2/admission.py`, WO2); expressions (WO3); wiring the v2
manifest check into `descriptor_problem` (WO1-4); the 18 `semantic_role` built-ins (the stop above) and the
`std.*` equipment classes (WO5); `out_min <= out_max` (WO7); the v2-compiled fingerprint (F6-S1).
