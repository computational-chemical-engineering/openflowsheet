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

## F6-WO2 (sides, matrix skeleton, semantic roles), 2026-11-30 (SL-06 of `docs/derivations/LINE07-slice.md`; base 26d8484c)

Files: `src/openflowsheet/units_v2/{admission,manifest}.py`, `scripts/{coverage_matrix,registry_builtin,w5_identity}.py`,
`src/openflowsheet/registry/builtin/{units.json,tables.sha256}`, `tests/fixtures/registry/builtin-sha256.txt`,
`benchmarks/f6/coverage-matrix.json`, `src/openflowsheet/messages/catalogue/{registry,refusals}.yaml`,
`docs-site/messages/refusals.md` (generated), `tests/f6/test_admission_sides.py`, the table pins in
`tests/test_f1_{builtin_identity,legacy_builtins}.py`, the two `message_entry` schema fixtures (catalogue digest).
Commits e8cad239, 79f7dd4a, d96a117d, 5f081723.

- **DECISION WO2-1. The 18 built-in `semantic_role` descriptors live in a fifth built-in table,
  `registry/builtin/units.json`** (generated by `scripts/registry_builtin.py` from `units_v2.manifest`'s
  `SEMANTIC_ROLES` and `SEMANTIC_ROLE_DESCRIPTIONS`; the orchestrator's carry from SL-03): version `1.0.0`, title
  `Semantic role <id>`, status `implemented` until F6's close-out, no modules, no tokens, payload `{description}`;
  stability `preview` while ADR 0065 is Proposed (WO1-5). `std.*`'s equipment classes join this table at WO5.
  **Registry move (I8):** `registry_sha256` `1b7db34e39229654a2155069f505267d4d42f687b67de18aaec8f6c2422362e5` ->
  `03c38a48760dd19f751ebfd7afba87d6387c2f7b30cacb7690cc75c23accb143` (E-F1-5's constant, commit e8cad239);
  `tables.sha256` gains `e2ca0508… units`, its four other lines and the four existing tables byte-identical. No
  committed bundle or fixture other than the constant carries the old hash (`git grep`). Alternative: rows in
  `material.json` (ADR 0062's table; roles are ADR 0065's). The 18 descriptions, for the F6 review (SL-20):
  feed "A unit that brings a material stream into the flowsheet from outside it."; product_sink "A unit that takes
  a material stream out of the flowsheet as a product."; mixer "A unit that combines two or more inlet streams into
  one outlet stream."; heater "A unit that adds heat to, or removes heat from, a single stream."; flash "A unit that
  brings a stream to phase equilibrium and separates the phases that coexist."; splitter "A unit that divides one
  stream into outlet streams of the same composition."; reactor "A unit in which chemical reactions convert the
  material passing through it."; separator "A unit, such as a column, that separates its feed into outlet streams of
  different composition."; valve "A unit that lowers the pressure of a stream without exchanging work or heat.";
  pump "A unit that raises the pressure of a liquid stream with shaft work."; heat_exchanger "A unit that transfers
  heat between two streams without mixing them."; compressor "A unit that raises the pressure of a gas stream with
  shaft work."; turbine "A unit that lowers the pressure of a stream while delivering shaft work."; other "A unit
  whose function none of the other roles describes."; utility "A unit that supplies or absorbs heat or work as a
  service to other units."; controller "A unit that sets a manipulated input from a measured signal to hold a set
  point."; shaft "A unit that carries shaft work between the units it connects."; relief_device "A unit that
  discharges material when the pressure it protects exceeds a set limit."
- **DECISION WO2-2. D5's per-side admission** (`units_v2.admission.admit_sides`): `params.side` is added only when
  the manifest declares `sides` (a unit without `sides` returns `capability.admit`'s verdict itself, so D5's bitwise,
  E-F6-3); step 0's `model_unsupported` is unit-level and carries no side; the notices of a multi-side verdict are the
  union of the evaluated sides' (sorted, deduplicated as D5's). The conjunction (unit-level + side `requires`) is
  normalised as D2 normalises a descriptor's, so step 2 meets the clauses in D5's order. Side-`requires` tokens get no
  `capability_unresolved` flag: the registry resolves descriptor-level tokens only. Satisfaction is unaffected (a
  token a method or definition provides but no descriptor registers is in that provider's own `unresolved`). Their
  static validation (`capability_unknown`) belongs with WO1-4's wiring of the manifest check. **Found:** the WO1
  fixture `exchanger-two-sides.json` uses `prop:h_mass`, not a D4 space, so that wiring would refuse it (the WO2
  probe rewrites its sides to `x:probe.*` and `phase:*`). Alternative: extend `Registry._resolve` to payload sides.
- **DECISION WO2-3. Coverage matrix skeleton** (`scripts/coverage_matrix.py`): the definition axis is D16's
  `nTP-v1`, `mat-v1` restricted to those a `conn:` token of the unit's `requires` (unit-level or a side's) names,
  both when it names none ("the templates the unit accepts"); the registry is the built-in one (E-F1-5's; no installed
  extension enters a committed table); every side takes the same (method, definition) (D5: overrides `preview`);
  rows hold `admitted` and `refusal`, not notices. Table `benchmarks/f6/coverage-matrix.json`, log `--log` (default
  `<tmpdir>/coverage-matrix.log`). It holds 0 rows now: no v2 native unit is registered until WO5.
- **DECISION WO2-4. Catalogue:** `semantic_role_mismatch` (refusal, kind `input`) in `refusals.yaml`, params
  `{instance}` as D15 writes it; `capability_missing` gains the optional param `side` (D5's `params.side`) and the
  summary segment `[ on its side {side!raw}]`: an additive change to a released code's entry (MSG check PASS; the
  refusals page regenerated). The catalogue's sha256 moves `430780d5…` -> `456ec59c…`, re-pinned in the two
  `application_results/message_entry` fixtures (commit 5f081723, as F8-WO5 91d87742); the served tool list is
  unchanged.
- **STOP (reported, not done): Amendment 10's request form** (`check_admission` accepts `{unit, sides: {<side>:
  {method, definition}}}`). `CHECK_ADMISSION_REQUEST` (`application/operations.py:247`) is in the served MCP tool
  list, so the form moves the served digest; the brief makes that a stop to ask the orchestrator for the register
  number and chain link id first. Ready for it: `admit_sides`. Needed: the R-number and link id; then the request
  `$def`, the report's per-side pairs, a `without_f6` in `tests/test_t08_w2_surface_digest.py`.

Evidence (measured 2026-11-30 on `wp/F6` 5f081723; `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`):
- E-F6-3 `tests/f6/test_admission_sides.py` 9 passed: built-in registry 1085 single-side verdicts equal D5's bitwise
  (31 units x 7 methods x 5 definitions; 54 admitted, 1031 refused); built-ins plus probe 1760 (32 x 11 x 5; 65
  admitted, 1695 refused); the two-side probe admitted with the same and with different methods per side, refused
  `capability_missing(..., side: cold)`, first-failing `hot`, the unit-level clause conjoined, step 1 per side;
  `semantic_role_mismatch(E-101)` triggered and catalogued; 18 roles registered; verdict rows on the probe registry
  and the mutation control (an uncatalogued code is reported).
- `scripts/coverage_matrix.py --check`: clean, 0 triples (0 v2 native units x 7 methods); `--write` byte-identical.
- `scripts/registry_builtin.py --check`: clean, 75 descriptors in 5 tables; `registry_sha256 03c38a48…`.
- F0 `scripts/corpus_identity.py --check`: PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
- Surface suites: 2386 passed, 28 skipped, 1 failed (`test_t07_w5e_application_results`: the catalogue digest),
  re-pinned in 5f081723; the two fixture-reading modules then 71 passed. Served digests unmoved.
- f6, `test_f1_*`, `test_f2_*`, `tests/f2`, `test_msg_*`, `test_doc_pages`, `test_s19_w5_identity`, `test_x01*`:
  1191 passed, 3 xfailed. `scripts/msg_catalogue.py check` PASS (470 entries); `scripts/doc_pages.py --check` up to
  date; ruff, ruff format --check and mypy clean on the touched Python files.

Left: Amendment 10's request form (the stop above); side-token validation with WO1-4's wiring; the matrix's
generated cases, bases file and `VERIFIED` gate (WO5, with E-F6-4's mutation controls).

## Merge of wp/F5 (before SL-11)

`wp/F5` (670b2cfd: F4 to FR1, F5-S2a, links c_14 R-1077 and c_15 R-1078) merged into `wp/F6`. Eight files
conflicted, all in the registry built-in tables and the message catalogue (each branch added a table and entries from
main's `430780d5`); resolved as the union and every hash regenerated by its generator:

- `scripts/registry_builtin.py` (`UNITS_TABLE`, `unit_vocabulary`, `units_table` beside F5's `PHASE_TABLE` and
  `METHODS_TABLE`), `scripts/w5_identity.py` and the two F1 tests (seven tables: `core, legacy, material, methods,
  phase, records, units`; 80 descriptors) are hand-merged text; `registry_builtin --write` then `--check` clean:
  `registry_sha256 93eafd01c49208262da5c4542ca6e4b04e2e89631917b74c1bda206b019ebd0f`; table digests `methods`
  `1e2c7c72...`, `phase` `a794c68f...`, `units` `e2ca0508...` (unchanged by the merge), others unchanged.
- Message catalogue digest (F4's `4494240e...` and F6's `456ec59c...`, both from `430780d5...`) is now
  `159f6cfc063e732be22df0431521d9e477173979f8b1ea9eecb0dde5593d4b2b` (`CATALOGUE.sha256()`), re-pinned in the two
  `message_entry` fixtures; `scripts/msg_catalogue.py check` PASS (477 entries); `scripts/doc_pages.py` regenerated,
  `--check` up to date.
- Served digest after the merge: D_15 (`59eba35f...`), pinned by `tests/test_t08_w2_surface_digest.py`; F0 PASS (nine
  checks).
