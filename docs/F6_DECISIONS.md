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

## F6-S1 (SL-11: the v2 unit compiler), 2026-11-30 (base 73538cb8)

Files: `src/openflowsheet/units_v2/{compile,points,forms,binding}.py`, `src/openflowsheet/compile/structure_v2.py`,
`tests/f6/{probe_units,test_compile,test_structure_v2,test_no_read,test_binding}.py`, catalogue `inactive_phase_read`
(`refusals.yaml`, `docs-site/messages/refusals.md`, the two `message_entry` fixtures), `scripts/registry_builtin.py`
(`unit_coordinates`), `registry/builtin/{units.json,tables.sha256}`, `tests/fixtures/registry/builtin-sha256.txt`,
`tests/test_f1_legacy_builtins.py` (count pin 80 -> 81). Commits 92dbfda3, 8a9f9527, b3b15e3e.

- **DECISION F6-S1-1. Compiled ids.** Row `<instance>.<row>` (a manifest row id holds no `.`, so the last `.`
  splits it), origin `<model id>#<row>`; point `<instance>#<point>` (D4's `#point` slot); variables are the given
  connections' slots in order, then each instance's owned variables; parameters each instance's, declaration order.
- **DECISION F6-S1-2. The `configuration` source** (`structure_v2.configuration_document`): v1's rule ("the
  revision minus every pinned value", `models/revision_flowsheet.py` `configuration_sha256`; P6 row 4's
  `coupled_run.py` anchors hold the R0 constants guard, not this rule) applied to the v2 document: drop
  `revision_id`, `parent_revision`, `content_hash`, `title`, `description`, `provenance`; each instance parameter
  keeps only its `kind`; each specification drops `value`, `bounds`, `unit`, `tolerance`, `provenance`, `notes`.
  Everything else stays (target, kind, role, stoichiometry, wiring, definitions, methods, sections). D3's literal
  "every pinned numeric value removed" would keep `content_hash` and `revision_id`, which move on every edit.
  **Design-lane question** (tolerance and unit in or out).
- **DECISION F6-S1-3. `COMPILER_MODULES` is the whole import closure of `units_v2/compile.py`** (37 modules by F0's
  AST scan, `TYPE_CHECKING` imports included: `material/*`, `methods/{compose,convention,description,lock_view,
  vocabulary}`, `registry/*`, `messages/{catalogue,template,yaml_io}.py`, `thermo/__init__.py`, ...), held equal
  (not only contained) by `test_structure_v2.py`; F-5's three modules are in it. `binding.py` is outside it
  (admission, not compilation). Alternative: containment only.
- **DECISION F6-S1-4.** The signature entry of the coordinate is `("zero_flow_form", "<instance>:<form>", value)`.
- **DECISION F6-S1-5. The compiler returns `model_version` beside the `ProblemSpec`; the CasADi backend is not
  edited**, so `compile_problem(spec).metadata.model_version` is still v1's digest of the spec (label
  `FSR2-<12>`). SL-17 wires the v2 value into the compiled problem (default: an optional `model_version` argument of
  `compile_problem`, inert when absent).
- **DECISION F6-S1-6. Point binding in the slice:** amounts `{port}` with one connection of one substream; the two
  spec inputs are that connection's `h`/`T`/`P` slots; D2 kinds map `specific|molar|extensive` to the material
  model's kinds. Else `construct_unavailable(state_point_amounts:rows | state_point_port:<k> |
  state_point_substreams | state_point_spec:<q>, F6-WO5)`. **Question for SL-15:** the turbine's isentropic point
  (s from the inlet, P at the outlet) has spec inputs that are not one connection's slots; D2's `state_points` has
  no member naming them. Default I would take: unit-owned `x[<point>_<quantity>]` variables tied by rows.
- **DECISION F6-S1-7.** Dynamic mode is `construct_unavailable(mode:dynamic, F6-WO5)` (E-F6-13's
  `mode_unsupported` is WO5's and not catalogued).
- **DECISION F6-S1-8. Raw-read sets are recorded by the compiler** (each row built once over inert operands, no
  backend) and replace whatever the unit put in `RowSpecV2.raw_reads`. At π = 1 `n_p` of the active slot is the sum
  of the point's input amounts (the material model has no phase-amount output yet).
- **DECISION F6-S1-9. `admit`:** method = `property_methods.default` when it is one registered `property_method`
  and no override is given, else `construct_unavailable(property_methods, F6-WO5)`; per side, each template of the
  side's connections (product over sides); `expression:<id>` only from an `expression` kinetics body (the v2 schema
  has no other expression member); a model unknown to the registry is left to F2; a registered non-v2 `unit_model`
  is `legacy_unit:<model>`.
- **Not built (escalated as questions, defaults stated):** specification rows (D4 has no pin id for a specification
  value; default: `p[<spec id>]` owned by the revision, SL-17); dormant-point evaluation (D6/C4; the material model
  evaluates every point; with a selected form refused, a dormant port with no form reaches it); Q5.A8's reported
  `null`/`phase_inactive` outputs (the run report, SL-17).
- **Identity moves (I8).** `registry_sha256` `93eafd01c49208262da5c4542ca6e4b04e2e89631917b74c1bda206b019ebd0f`
  -> `b9f860fa02bb0948592515c0779249abafa152247ecbb7b289ca31ec7e5e3595` (commit b3b15e3e); `tables.sha256` units
  `e2ca0508...` -> `6ba9088b...`, other tables unchanged. Catalogue digest `159f6cfc...` -> `86de8722b3c7324e...`
  (`inactive_phase_read`), re-pinned in the two `message_entry` fixtures (commit 92dbfda3).

Evidence (measured 2026-11-30 on `wp/F6` b3b15e3e; `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`; log
`~/.cache/line07/f6-s1-battery.log`):
- Acceptance 1 `tests/f6/test_compile.py` 4 passed: probe rows bitwise equal to hand-written rows over 24 states,
  336 entries (3 residuals + 11 Jacobian nonzeros each); refusals `mode:dynamic`, `state_point_phases:discovery`
  (the material model's, F5-WO1), `zero_flow_form:present` at a `-0.0` inlet; the coordinate `absent` at 5e-324.
- Acceptance 2 `tests/f6/test_structure_v2.py` 6 passed: `model_version` moves on declaration, definition SHA,
  data lock, configuration, compiler self-hash and an expression source; not on `p[dp]` (constants move); the
  configuration source moves on target kind, target quantity, stoichiometric coefficient, model version, not on
  specification value, unit, tolerance, parameter value, title, content hash, revision id; F-5: closure equal to
  `COMPILER_MODULES`, holds `material/{model,point_solve,scales}.py`; a one-byte edit of `point_solve.py` moves it.
- Acceptance 3 `tests/f6/test_no_read.py` 4 passed: Q5.A8 12 states, 168 entries bitwise unchanged under label 1.0,
  all finite; mutation control refused `inactive_phase_read(U1.raw_read, LIQUID)` and, with the rule off, the row
  moves at all 12 states.
- Acceptance 4 `tests/f6/test_binding.py` 6 passed (I4 refusals, D15, D5, catalogue, `validation_context`).
- F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). Surface suites 2395 passed, 28 skipped
  (served digests unmoved: D_15 holds). `tests/f4 f5 f6 f2`, `test_f1_*`, `test_f2_*`, `test_msg_*`,
  `test_doc_pages`, `test_x01*`, `test_s19_w5_identity`: 1338 passed, 3 xfailed. `registry_builtin --check`,
  `msg_catalogue check`, `doc_pages --check`, `coverage_matrix --check` clean. ruff, ruff format --check, mypy clean
  on the touched Python files.

## F6-S1 rulings (architect, `docs/derivations/F6-S1-rulings.md`, 9577854d), applied 2026-11-30 (SL-15a)

ADR 0065 Amendment 6 (ruling note §5) pasted into the ADR (header Amends list, D2, D3, D4, D8, D16, E-F6-2,
E-F6-17, review table row, Amendment 6 section); the ADR stays Proposed.
- **DECISION F6-S1-2 confirmed (R1).** `unit` and `tolerance` stay out of the `configuration` source, exactly as
  built; D3's text now states the drop list. Added invariant: a specification's `tolerance` (with `scale`) sets no row
  or column scale of a v2-compiled problem; only the verifier reads it.
- **DECISION F6-S1-5 superseded (R2).** No inert override: `ProblemSpec.structure_sources` carries the sorted sources,
  and the backend and the parametric twin compute the v2 `model_version` from the spec through one helper in
  `compile/structure_v2.py`; `CompiledUnitsV2.sources` is removed. Lands as SL-17's first commit (gate G2).
- **DECISION F6-S1-6 ruled (R3).** A D2 state point may declare `inputs: [source, source]` parallel to `spec`;
  `{port: <name>}` (the port's one connection's slot) or `{variable: <name>}` (an internal `x` variable without
  index, of the spec entry's kind). Omitted = the amounts port twice (the slice's binding). Non-slot values reach a
  point only through an owned `x` variable and a tie row. Built in SL-15a (WO R1).
- **Specification rows ruled (R4).** A `fixed` specification `S` with a `value` and a `{variable: <vid>}` target
  gives parameter `<S>~p` (field `p` without index, owner `S`, value in SI) and row `<S>#spec`: x[<vid>] - `<S>~p`,
  after every unit row and parameter, in `specifications` order; refusals per ruling §3 R4. Built in SL-15a (WO R4).

## F6-S15a (SL-15a: point `inputs` R3, specification rows R4), 2026-11-30 (base 9577854d)

Commits: Amendment 6 and DECISION entries above (87363e91); R1 point inputs (9a72cd64); R4 specifications (this
section's commit).
- **DECISION S15a-1. `inputs` is not in the declaration document** (`UnitDeclaration.as_document` unchanged): the
  declaration's `model` carries the descriptor's `descriptor_sha256`, which covers the manifest and so its `inputs`;
  the probes' declaration SHAs do not move. Alternative: an `inputs` member per point (moves every declaration SHA).
- **DECISION S15a-2. The compiler checks a `{variable}` source's kind too** (`OwnedVariable.quantity_kind` against the
  spec entry's), refused with the slot check's code `state_point_spec:<q>/<k>`; a `{variable}` source the
  contribution does not own is a `ValueError` (the unit broke its contract, as `_checked`). D2's rules
  (`units_v2.manifest._point_inputs`) refuse both at registration first.
- **DECISION S15a-3. `derived:<id>` names the target's `derived` member** (the derived quantity's id), as
  `specification-v2.schema.json`'s description spells `construct_unavailable(derived:<id>, F4)`.
- **DECISION S15a-4. `specification_conflict` params `{specification: <later>, conflicts_with: <earlier>}`.** The
  catalogue entry has no `args` (`complete: false`); it is left unchanged (no catalogue digest move). QUESTION for
  the design lane: R4's "catalogued args, naming both" may mean the entry gains `args: [specification,
  conflicts_with]` (a catalogue move, I8); default: unchanged.
- **DECISION S15a-5. `SpecificationRow` has a fifth field `dimension`** (ADR 0001 D1.2's vector of the kind, from
  `openflowsheet.units.KINDS`, set by `binding`), because a `RowSpecV2` needs one and importing `openflowsheet.units`
  into `units_v2/compile.py` would add it to `COMPILER_MODULES`' import closure (F-5). Alternative: the ruled four
  fields and `units` in the closure. Reversible: drop the field and import `KINDS` in the compiler.
- **DECISION S15a-6. Reader call:** `convert_input_value(S, value, unit, kind, kind, "", None, {})`. With no component,
  ADR 0016's `component`-class rows (`mol/h`, `kmol/h`) and every mass row are refused
  `specification_unit_unsupported(<S>)` on a `{variable}` amount; only rows without a target class (kPa, degC, ...)
  convert. QUESTION for the design lane: admit the scale rows for `{variable}` amounts (R4 names only the
  molecular-weight case)? Default: refused (no wrong number, a typed refusal).
- **DECISION S15a-7.** An overflow in the reader is `specification_value_unsupported(<S>)` (`convert_specification`'s
  code). A fixed specification without `value` cannot reach the binding (schema: value xor bounds); `bounds` is
  refused first.
- **DECISION S15a-8.** `admit` now carries the specification refusals, so `legacy_only`'s v1-form `t_legacy` is
  refused `construct_unavailable(specification_target:legacy, F6-WO6)`; `tests/f6/test_binding.py`'s two expected
  lists gain that line (R4, not a relaxed check).

Gates (measured 2026-11-30; G1 and G4 on a **minimal probe revision**: `legacy_only` with four `{variable}`
specifications on the probe heater's connections `S1`, `S2` and owned `U1~x[q]`, until SL-15 builds FB-04's units):
- **G3 (a)** seven invalid fixtures for the `inputs` rules (two schema: three entries, an open source object; five D2
  rules: rows point without inputs, port not a material port of the side, port quantity `s`, variable undeclared,
  variable kind), each refused `extension_invalid` at its pointer; the flash fixture now declares
  `inputs: [{variable: h_drum}, {port: vapor}]`. `tests/f6/test_manifest_v2.py` 40 passed.
- **G3 (g)** (h, molar) from an `h_mass` port's `h` slot: `construct_unavailable(state_point_spec:h/molar, F6-WO5)`,
  explicit `{port}` and omitted default alike (`tests/f6/test_point_inputs.py`, 5 passed).
- **R1 identity.** The three probe problems (plain, raw-read, form) before (87363e91) and after: every variable,
  equation and parameter id, every block input and the structure document apart from `sources` are equal; only the
  `compiler` source moves, `8046a427...` -> `1fc871ca1c977dd0...` (v2-only, unreleased).
- **G4** rows `n_feed#spec` ... after `U1.pressure`, parameters `n_feed~p` = 100.0 ... after `U1~p[dp]`,
  `p_feed~p` = 3.0e6 from 3000 kPa; Newton on the square probe: n = 100.0 exactly (|n - 100| = 0). Value 100 -> 120:
  `model_version` `FSR2-624d061f8017@eaa598ef...` unchanged, `constants_sha256` `2c7a96843c5c` -> `01fde79d6287`.
  One test per R4 refusal code (role, bounds, derived, energy, signal, legacy, unit, value; target unknown, kind
  mismatch, conflict), all catalogued. vid: `<S>~p` round-trips as (owner S, field p, no index); E-F2-5 extended:
  9718 distinct of 10^4 plus 300 shared-owner triples, `p*` 771, no legacy collision (`test_vid_unit_fields.py`).
- **G1** `configuration_sha256`, `model_version`, `constants_sha256` equal under (i) tolerance `{1e-6, 1e-8, scale
  50}` and (ii) `p_feed` 3000 kPa -> 3.0e6 Pa (reader double 3.0e6 asserted first); `configuration_sha256` equal under
  (iii) `dp` 10 kPa -> 1.0e4 Pa (reader double asserted); it differs under (iv) kind and target, (v) role, (vi) id.
- Served digest: `tests/test_t08_w2_surface_digest.py` 17 passed with the schema edit (D_15 holds; the manifest-v2
  schema is not in the served list's digest). Registry and catalogue digests unchanged (no catalogue edit).
- Battery after the last change (log `~/.cache/line07/f6-s15a-battery.log`): F0 PASS (M1 50/50, M2-M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42); surface suites 2395 passed, 28 skipped; `tests/f2 f4 f5 f6`, `test_f1_*`,
  `test_f2_*`, `test_msg_*`, `test_doc_pages*`, `test_x01*`, `test_s19_w5_identity*` 1363 passed, 3 xfailed;
  `tests/f6/test_compile.py`'s 336 probe entries bitwise unchanged; `registry_builtin --check` clean (registry_sha256
  `b9f860fa...` held), `msg_catalogue check` rc 0, `doc_pages --check` and `coverage_matrix --check` clean; ruff,
  ruff format --check, mypy clean on the touched source files.

## Merge of wp/F5 (F5-S1, S2b, S3) before SL-15 (orchestrator, 2026-11-30)

- One conflict (`registry/builtin/tables.sha256`), regenerated by `scripts/registry_builtin.py --write`; `--check`
  clean, 81 descriptors in 7 tables; MSG check PASS (478 entries); F0 PASS 9/9.
- The closure test (F4 review F-5) caught F5's modules entering `units_v2/compile.py`'s import closure through
  `material/model.py`: `COMPILER_MODULES` 37 -> 45 (+ `material/point_eval.py`, `phase/{fixed_set,flash,indicators,
  labels,order,stability,types}.py`); the compiler self-hash moves by design. tests/f6 122 passed.

## F6-S2 (SL-15: `std.feed`, `std.sink`, `std.turbine`, FB-04), 2026-11-30 (base a30bd900)

Commits df12c6b5 (compiler: equilibrium points), 36acbb47 (std units, `revision.json`, test). Files:
`src/openflowsheet/units_v2/{compile,points,types,manifest}.py`, `src/openflowsheet/std/{__init__,feed,sink,
machines}.py`, `benchmarks/f5/fb04/revision.json`, `tests/f6/test_std_turbine.py`.
- **DECISION S2-1. The `std.*` descriptors are not registered in the built-in registry yet.** Each unit states its
  manifest (`MANIFEST`, D2's rules pass: `manifest_problem` is `None` for all three) and its `unit_model` descriptor
  (`std.descriptor`, status `preview`, `requires [["conn:mat-v1"]]`); the declaration's `model` is (id, `1.0.0`,
  that descriptor's `descriptor_sha256`, SHA-256 of the module's bytes). No registry, catalogue, coverage-matrix or
  served digest moves. Alternative: a built-in table entry now (moves `registry_sha256` and the coverage matrix,
  needs WO1-4's `descriptor_problem` switch); S-1 (SL-18) needs it. **Question for the orchestrator.**
- **DECISION S2-2. `PointOpening(mode="equilibrium")`** (`units_v2.compile`): the point registers with
  `PhasePolicy("method", "equilibrium")`, `active` = every candidate, `n_p` = the model's `<slot>.n` output (+0.0
  at an inactive slot, Q5.R7), so the compiled spec is one function at every opening and the contract opens the
  points. A `raw` read of such a point is refused `construct_unavailable(state_point_raw:<point>, F6-WO4)` (the
  no-read rule per opening is W4b's). `fixed` openings unchanged (`test_compile.py`'s 336 entries bitwise).
- **DECISION S2-3. An unconnected energy port's variable** is owned `W[work]` for a port named `work`, else
  `Q[<port>]` (`std.declaration`): D2's port entry has no heat/work member. Kind `power`, row kind `heat_rate`.
- **DECISION S2-4. `std.turbine` declares one `mole` row** and raises `ValueError` when its inlet carries more than
  one amount: D2's `carried` index has no compiled-id rule (C > 1 is `flash:multicomponent` in the slice anyway).
  **Design-lane question:** the compiled id of an indexed row (`mole[<c>]`?).
- **DECISION S2-5. The contract adapter is test code** (`Fb04Problem` in the test): CasADi backend of the spec,
  coordinates = points then forms in compile order, `pattern` the backend-declared structure (nnz 24 at every
  opening), scales by kind nominal (`entropy_flow` 1e3 W/K per ruling §6 item 6), row tolerances 1e-6 (Pa, W),
  1e-9 otherwise. SL-17's `v2_compiled_run.py` owns the real one.
- **Not built:** `evaluate` (causal initialization; the start is upstream propagation plus `initialize`'s seeds,
  P_O = p_spec, W = 0, ĥ_O = ĥ_I); `benchmarks/f6/coverage-bases.yaml`; `entropy_flow` was refused by no consumer
  on this path (no kind table edit).

Gates (measured 2026-11-30 at 36acbb47; `pytest -s tests/f6/test_std_turbine.py`, 5 passed):
- **G3 (b)** 9 variables, 9 rows, 5 parameters (623.15, 3.0e6, 7.5e4, 0.85, 100.0); `isen`'s block inputs
  (`S1@mixed~n[H2O]`, `turbine~x[isen_s]`, `S2~P`).
- **G3 (d) / acceptance 1** (start P_O = p_spec): 1 attempt, `isen` {VAPOR, LIQUID}, 1 Newton iteration; outlet
  |Δβ| 4.0e-16, |Δĥ| 2.2e-10 J/kg, |ΔT| 1.2e-13 K, |ΔW|/|W| 7.1e-16, W = -1 091 880.2976597717 W < 0; n = 100.
- **G3 (c)** worst |r|/max|term| 1.1e-14 (`tie_isen_s`); `mch_work` 6.4e-16, `feed_h` 3.4e-16 (class R 1e-12).
- **G3 (e)** mutation `isen` inputs `[{variable: isen_s}, {port: inlet}]`: W = 0.0 (τ_E 1.8e-2 W); A4 fails.
- **G3 (f) / S-3** (start P_O = P_I): 2 attempts, opening `isen` {VAPOR} (`PHASE_UPDATE_REQUIRED`, wall
  VAPOR->VAPOR+LIQUID), closing {VAPOR, LIQUID} from the α = 1 trial, 1 iteration; |Δβ| 4.0e-16, |Δĥ| 4.5e-11
  J/kg vs the reference; vs the unperturbed solve |Δĥ| 2.6e-10 J/kg, |ΔW| 4.7e-10 W (bound τ_E/ṁ = 1.0e-2 J/kg).
- Battery after the last code change (36acbb47; log `~/.cache/line07/f6-s2-battery.log`): F0 PASS (M1 50/50,
  M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); surface suites 2395 passed, 28 skipped; `tests/f2 f4 f5
  f6`, `test_f1_*`, `test_f2_*`, `test_msg_*`, `test_doc_pages*`, `test_x01*`, `test_s19_w5_identity*` 1432 passed,
  3 xfailed; `registry_builtin --check` clean (`registry_sha256` b9f860fa... held), `coverage_matrix --check` clean
  (0 v2 units registered); ruff, ruff format --check, mypy clean on the 9 touched Python files. The compiler
  self-hash moves (v2-only, unreleased); no registry, catalogue or served digest moves.

## Merge of wp/F5 (F5-FR1) before SL-17 (orchestrator, 2026-11-30; merge a43486b1)

- Clean merge (15 files, no conflict); `registry_builtin.py --check` clean (81 descriptors, 7 tables, registry
  b9f860fa), no regeneration. F0 PASS 9/9; surface suites 2395 passed, 28 skipped; `tests/f2 f4 f5 f6`, `test_f1_*`,
  `test_f2_*`, `test_msg_*`, `test_doc_pages*`, `test_x01*`, `test_s19_w5_identity*`, `test_t05b_literal.py`: 1448
  passed, 1 failed (`test_b06_no_registered_policy_names_v2`: `tests/f6/test_std_turbine.py:82`).
- **DECISION S2-6.** `tests/f6/test_std_turbine.py` joins F5-FR1's `F5_EXEMPT_TESTS` table (Ruling 1's pattern) with 1
  pinned keyword: its policy `F6-S2-fb04` is a test-only, unregistered v3 policy; it registers nothing. SL-15's
  acceptance did not run `tests/test_t05b_literal.py`; it joins every F6 work order's test set from SL-17 on. SL-18's
  registered v2 policy goes through `V2_SOURCES`' pattern, not this table. Alternative: rename the table to cover
  both packages (churn in a frozen test). Reversible by: dropping the entry.

## F6-S3 (SL-17: the v2-compiled run route and its certificate), 2026-11-30 (base 4f68117e)

- **R2 (first commit).** `ProblemSpec.structure_sources` (default `None`); `compile/structure_v2.py`
  `spec_model_version(spec)` (one helper, called by `CasadiCompiledProblem` and `ParametricTwin` after their v1
  lines, which are untouched) and `check_structure_sources(label, sources)` (called by `ProblemSpec.validate`);
  `CompiledUnitsV2.sources` removed (tests read `spec.structure_sources`). The compiler self-hash moves (`spec.py`,
  `structure_v2.py`, `units_v2/compile.py` are in `COMPILER_MODULES`; v2-only, unreleased).
- **G2** (`tests/f6/test_structure_sources.py`, 4 passed): FB-04 compiler = backend = twin =
  `FSR2-31a6aa2ba65f@83bd14d4...0d6a`; `S1@mixed~n[H2O]` and `S1~h` swapped: `...@71e98106...`; label `"x"`
  refused (`labelled`), no `data_lock` source and two `compiler` sources refused; an AST scan of `src` finds
  `structure_sources=` set only in `units_v2/compile.py`, so every v1 spec has `None`. F0 PASS (M1 50/50, M2-M5
  61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `tests/f6` and the backend/twin suites 311 passed.
- **`verify/energy_check.py`** (D-S6 (4)): `energy_checks(scales, units)` gives `energy_balance.<unit>` per balanced
  unit and `energy_balance.overall` (inner connections cancel and leave E); residual Σ_out Ḣ − Σ_in Ḣ − ΣQ − ΣW by
  `math.fsum`; τ_E through F4's `material.scales.energy_tolerance` (no second formula). `tests/f6/test_energy_check.py`
  4 passed on FB-04's registered numbers: residual 2.9e-11 W, τ_E 0.018134910176597713 W = reference
  `tau_E_turbine` (E = |W| + 2 ṁ c_ref ΔT_ref = 1 812 491.0 W); Ḣ shifted by 1e6 J/mol·n (E-F4-5): τ_E identical,
  residual 1.4e-9 W, pass; W + 2τ_E fails unit and overall.

### Where S3 stopped (context cap, 2026-11-30): handoff for a fresh engineer

Done: R2 + G2 (16a5485b), `verify/energy_check.py` (this commit). **Not built:** `application/v2_compiled_run.py`,
`verify/{v2_certificate,stream_point}.py`, `tests/f6/test_fb04_verified.py`, acceptance 2 to 5. Plan, with anchors:
- **Route.** Lift `tests/f6/test_std_turbine.py`'s `compiled_fb04` (units from the revision's instances: `std.feed`,
  `std.turbine`, `std.sink` by `model.id`; connections drafted with `revision.connection_inputs()` and
  `MaterialFacts` as `revision_v2/validate.py:494-515`; `binding.specification_rows`) and `Fb04Problem` + `_start`
  (`:157-243`) into `application/v2_compiled_run.py`; the material model from the data lock as
  `tests/f4/material_support.py:33-42` (`compose(descriptor, lock, substream, convention=revision["convention"])`,
  `MaterialModel(lock, [Composition(...)], energy_scales(policy))`); solve by `phase.contract.solve`.
- **Certificate.** `verify/v2_certificate.py` builds `SolutionCertificate` with `grade()` (`verify/verdict.py:222`):
  (1) residual rows from a second `compile_units` on a fresh `compose` of the same lock (ADR 0063 D8), category
  `residual`; (2) each point's `evaluate` on the fresh model vs the solver model, bitwise (struct pack), count
  printed; (3) `turbine.mole` as `material_balance`; (4) `energy_check.energy_checks` with Ḣ = ṁ ĥ from the slots;
  (5) `verify.phase_check.phase_check` per point (`tests/f5/test_phase_check_c1.py:66-130` shows `PhasePoint` and
  `PointPhaseReport` from `model.open(...)`'s `signature`/`stability`), spec tolerance τ_E of the point's unit (PH)
  and τ_E/T (PS) per ADR 0064 Amendment 1 D7; (6) `stream_point` per flowing connection (`_stream_point`,
  `test_std_turbine.py:283-301`, on the fresh composition), refusal → `bounds_and_domain` fail with reason
  `stream_point_refused(<connection>)`; (7) turbine one-sided: P_spec ≤ P_I, W ≤ 0, inlet signature without
  LIQUID, category `phase_admissibility`/`bounds_and_domain`; (8) `verify/regularity.screen`. Any that cannot run:
  `unsupported` in a REQUIRED category → `UNVERIFIED`.
- **Open choices (defaults):** S3-1 the route takes a `StoreStack` (the lock's records) and the policy as
  arguments; tests pass `compose_support.stack()`. S3-2 `stream_point_refused` is not in the catalogue yet (ADR 0065
  line 531 lists it): adding it moves the catalogue digest (I8: re-pin the two `message_entry` fixtures). **S3-3
  (stop-adjacent, for the orchestrator): `SolvePolicy` has no `energy_check` member** (`numerics/solve_record.py`
  ~:679; ADR 0063 D6 names it, required in a v2 policy, absent from v1 so v1 `policy_sha256` must not move). Until
  it lands the route reads `{capacity_ref, delta_T_ref}` from a test-only v2 policy document passed beside the
  `SolvePolicy`. E-F4-5: `tests/f4/compose_support.water_with_formation(store, 1e6)`.

### Orchestrator rulings on S3-1 to S3-3 (2026-11-30, after the S3 handoff at e261cf27)

- **S3-3 ruled: `SolvePolicy.energy_check: EnergyCheckPolicy | None = None`** (frozen dataclass `{capacity_ref,
  delta_T_ref}`, both > 0). `as_document` writes the member only when it is not `None`; `from_document` reads it as an
  `optional` member of `_members`; `solve-policy.schema.json` already carries it (c_15, R-1078, on wp/F5). Every v1
  policy document and `policy_sha256` stays byte-identical (prove it: F0 and the policy round-trip tests). The v2 route
  requires it: a v2-compiled run under a policy without `energy_check` grades check (4) as unable to run, so
  `UNVERIFIED` (D-S6), never a code default. The test-only side document of the handoff's default is rejected (a
  second source of a policy constant outside `policy_sha256`). Reversible by: dropping the member.
- **S3-2 accepted:** `stream_point_refused` enters the catalogue; the catalogue move registered under I8 (two
  `message_entry` fixtures re-pinned); a served-digest move is still a stop.
- **S3-1 accepted:** the internal route takes the record store and the policy as arguments; SL-18 supplies them on the
  public route.

## F6-S3b (SL-17 second half): the v2-compiled route and its certificate (2026-11-30)

Commits: 24e932e3 (S3-3 `SolvePolicy.energy_check`), 8bae8c16 (`verify/{v2_certificate,stream_point}.py`,
`units_v2.compile.material_spec`), 9a092681 (`application/v2_compiled_run.py`, `tests/f6/test_fb04_verified.py`),
bcaf9323 (S3-2 catalogue). Built as the handoff above planned; the open choices:

- **DECISION S3-4. A policy without `energy_check` is refused before the solve** (`PolicyScalesError`), not graded
  `UNVERIFIED` as ruling S3-3 words it: `MaterialModel` needs D6's constants to solve any PH or PS point
  (`material/model.py` `point_scales`), so no state reaches the verifier. `verify/v2_certificate.py` still grades
  check (4) `unsupported` (so `UNVERIFIED`) when handed no scales. QUESTION for the orchestrator: accept the refusal,
  or have the route solve under some other constants (which would be a code default). Reversible by: the route's
  `energy_scales` call.
- **DECISION S3-5. `UnitBinding.method_sets["main"]` = the default method's `implementation_sha256`** (ADR 0061 D10's
  lock row). ADR 0063 D5 names a method-set SHA but no recipe for it; this value enters each declaration, so it is in
  the structure sources and `model_version`. Alternative: a document SHA of the method set. Reversible by:
  `_Material.method_set_sha256`.
- **DECISION S3-6. Component facts from the locked records** (`amount_basis`, `molar_mass` through ADR 0016 D5's
  reader, `charge`), not `validation_context`'s legacy index, which has no facts for a project record (E-F4-5's
  formation record failed there with `KeyError: 'H2O'`). Same M for s05's water (0.018015268).
- **DECISION S3-7. Nominals and row tolerances from the policy:** column and row nominal = `scales[kind]`, row
  tolerance = a + r·s of `residual_tolerances[kind]` (K04's rule); a kind the policy lacks is refused. The test
  policy `F6-S3-fb04` carries SL-15's numbers (relative 0) and `entropy_flow` 1e-9 W/K explicitly, so ruling F6-S1
  §9 item 2's default (τ_E / s_T) is not used. SL-18 registers the real policy.
- **DECISION S3-8. Check (2)** is category `residual`, id `state_point.<point>`, value = differing floats, tolerance
  0; a signature that differs or a fresh refusal fails it. **Check (5)**: the verifier registers its own points
  (outputs T, Ḣ, Ṡ, n per phase) on a second fresh model; a point's spec flow is the spec input times ṁ (specific),
  Σn (molar) or 1 (flow); its tolerance τ_E of the point's unit (PH), τ_E/T (PS). **Check (8)** screens the fresh
  Jacobian scaled by the policy's nominals, without a target identity.
- **DECISION S3-9. Start** (`_start`): upstream propagation over a table of the slice's units (feed point at
  (n_spec, t_spec, p_spec), turbine outlet = inlet at p_spec); owned variables not seeded by `initialize` start at
  0.0 (an initial guess, W). Another model is refused `construct_unavailable(v2_unit:<model>, F6-WO5)`.
- **E-F4-5 reading:** scales, step bounds and verdict are equal; τ_E (reads |W|) moves by rounding only, worst
  5.454e-15 relative over 4 checks, because W = ṁ(ĥ_O − ĥ_I) is formed from ĥ ~ 5.6e7 J/kg after the shift.

Acceptance numbers (`pytest -s tests/f6/test_fb04_verified.py`, 13 passed): `VERIFIED`, 0 checks failed or
unsupported; (1) max |r|/tol 1.819e-3 (`turbine.tie_isen_s`, |r| 1.819e-12); (2) 11 floats bitwise equal; (4) energy
residual -1.455e-11 W vs τ_E 1.813491e-2 W (= reference `tau_E_turbine`); (5) |ln f_V − ln f_L| at isen 5.659e-15;
(8) `NO_RANK_LOSS_DETECTED`, rcond_1 1.858e-2. Outlet vs reference: |Δβ| 4.0e-16, ĥ 5.7e-15 rel, |ΔT| 1.24e-13 K, W
7.1e-16 rel (W = -1091880.2976597717 W). phase_report feed, in {VAPOR}, isen {VAPOR, LIQUID}, claim `exact`.
E-F6-22: S2~h = 5e7 J/kg fails `stream_point.S2` with `stream_point_refused(S2)`. Mutations failing their check:
(1) ĥ_O + 1 J/kg (`residual.turbine.mch_energy`), (2) one ulp on the solver's values (`state_point.turbine#isen`),
(3) n_S2 + 1e-6 (`material_balance.turbine.H2O`), (4) W + 2τ_E (`energy_balance.turbine`), (5) a one-phase report
at isen (`...isen.signature`), (7) p_spec = P_I + 1 Pa (`bounds_and_domain.turbine.p_out`). No mutation of (8).
Catalogue (S3-2): `stream_point_refused` entered; digest 86de8722… -> f5046682…, the two `message_entry` fixtures
re-pinned; `msg_catalogue check` PASS (479 entries), `doc_pages` regenerated.
- **DECISION S3-10.** `tests/f6/test_fb04_verified.py` joins `F5_EXEMPT_TESTS` in `tests/test_t05b_literal.py` with 1
  pinned keyword (S2-6's pattern): its policy `F6-S3-fb04` is a test-only, unregistered v3 policy. Found by the
  acceptance battery's `test_b06_no_registered_policy_names_v2` (1 failed before, passes after).

## F6-A10 (`check_admission`'s per-side form, ADR 0065 D5 / Amendment 10; R-1079, c_16), 2026-11-30 (base d3178da3)

Brief `docs/briefs/LINE07-F6-A10.md`; ruling LINE07_DECISIONS "wp/F6 merges wp/F5 (73538cb8)".

- **DECISION A10-1. The request member.** The third member of the "exactly one of" set is `sides`, whose value is
  the ADR's form `{unit, sides: {<side>: {method, definition}}}` (as `pair` wraps D11's pair): the request keeps
  `minProperties`/`maxProperties` 1 and gains exactly one member, the one `without_f6` removes. Alternative: `unit`
  and `sides` at the request's top level (two new members, the one-member rule dropped). Reversible by: the schema
  member and `_check_sides`.
- **DECISION A10-2. `definition` is required per side**, no default: the ADR writes `{method, definition}` and names
  no default rule for a side (the pair form's `default_definition` reads the unit-level `conn:` clause only).
  Alternative: the pair form's default per side.
- **DECISION A10-3. The report's pairs.** One `AdmissionPair` per side evaluated, in manifest order, up to and
  including the first refused side (`units_v2.admission.side_verdicts`, from which `admit_sides` is now composed;
  the sides after it are not evaluated, as D5 reads). `admitted`, the last pair's refusal and the report's `notices`
  equal `admit_sides`'s verdict (tested). `AdmissionPair` gains no member; a pair's side is its manifest position,
  and the refusal's `params.side` names the failing one. Alternative: evaluate every side and report each.
- **DECISION A10-4. Refusals.** A side set other than the manifest's: `invalid_request` at `/sides/sides` naming the
  unit's sides (checked before `side_verdicts`; its `ValueError` is still mapped). An unknown id: `not_found` with
  `detail.pointer` (`/sides/unit`, `/sides/sides/<side>/method|definition`), as the draft form's. The "exactly one"
  message stays `send exactly one of pair and revision` byte for byte when `sides` is absent; with `sides` it is
  `send exactly one of pair, revision and sides`.
- **DECISION A10-5. CLI left on the two old forms.** A `--side SIDE=METHOD:DEFINITION` option needs its own parsing
  and its combination rules with `--method` and `--revision`: more than a few lines. Alternative: add it with WT.
- **DECISION A10-6. Amendment 10's `list_capabilities` part** (v2 unit port and parameter schemas from the manifest):
  not this link; to F6 widening (WT).
- **DECISION A10-7. `check_admission.md` unchanged.** The schema carries the new form; a description change would
  move item 4 (the texts) and `texts_before_links`. To WT with A10-6.

Evidence (measured 2026-11-30 on `wp/F6`; `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`):
- `side_verdicts` refactor inert: old vs new `admit_sides` over the probe registry, 3525 verdicts identical
  (2400 single-side, 1125 two-side; dataclass and canonical JSON); `tests/f6/test_admission_sides.py` 9 passed.
- The old forms' bytes: 21 `check_admission` responses (pair, draft, refusals, schema refusals, two direct-call
  refusals) identical before and after, sha256 `5e29b1be…` both.
- `tests/f6/test_check_admission_sides.py` 27 passed: two-side probe admitted (a pair per side); refusals at the
  first failing side (`cold`, `hot`, unit-level clause, step 1) with `params.side`; three wrong side sets and a
  `sides`-less unit sent `hot` -> `invalid_request`; E-F6-3 at the operation: 1705 pair-form documents equal the
  per-side form's bitwise (31 units x 11 methods x 5 definitions; 54 admitted), and `probe.heater`; two forms at
  once refused (3); 12 schema refusals at the same pointer over `dispatch` and the Python transport; REST and MCP
  give `dispatch`'s documents (4 requests).
- Served digest `D_16` = `046edf692ea61e920898523755b61847f7e6882e80d6f73d8ded72cc1e4f4ed7`; `without_f6` takes it
  to `D_15` = `59eba35f…` exactly; only `check_admission`'s input schema moved; output schema, descriptions, R4-G3
  snapshots (`test_t07_w5e_application_results`) and the Q26 inventory unmoved. No registry or catalogue move.
- Acceptance battery: surface suites + `test_x06_mcp_http` + `test_t05b_literal` + `test_f1_*` + the register readers
  (`test_l01_records`, `test_m07_mr12_extras_v02`, `test_v03_post_release`, `test_t08_b50_surface_content`): 2889
  passed, 29 skipped, 0 failed; `tests/f4 tests/f5 tests/f6` 374 passed; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42); `registry_builtin --check` clean (81 descriptors, `b9f860fa…`); MSG check PASS
  (479); ruff, ruff format and mypy clean on the touched files.

Left: A10-5 (CLI), A10-6 and A10-7 (WT).

## F6-SL18a (std descriptors registered; the registered v2 policy), 2026-11-30 (base 27d4ec8c)

Brief `docs/briefs/LINE07-SL-18a.md`. On wp/F6: f29415ce (std descriptors, S18a-1/2), acf63f3b (WO1-4's switch,
S18a-4), a35fcf7e (policy, S18a-5 to S18a-7). **Held** on the local branch `wp/F6-sl18a-std`: 10155a56 (the `std.json`
table, S18a-3), blocked by S18a-Q1.

- **DECISION S18a-1. Status `implemented`, stability `preview`.** `std.descriptor` wrote `status: "preview"`, which the
  descriptor schema refuses (`/status`; status is D2's evidence field, `declared` to `released`). `preview` is the
  registry-derived stability of a legacy-form kind's v2 form while ADR 0065 is Proposed (ADR 0060 D1). Status is
  `implemented` (F6's `UNITS_STATUS`). `descriptor_sha256` does not move (status is outside it).
- **DECISION S18a-2. The declaration's `self_sha256` is ADR 0060 D3's**, `sha256(canonical_json([[path, file_sha]]))`
  over the descriptor's implementation set, not the raw file SHA-256: ADR 0065 D3 names `self_sha256`, and the brief's
  equality with the registered entry needs it. Bridge `units_v2.manifest.implementation_digest` (lazy import, as
  `descriptor_digest`); each unit's descriptor is a module constant (`DESCRIPTOR`, `TURBINE_DESCRIPTOR`) that both the
  class and the generator read. FB-04: solved state and every certificate check bitwise equal; `model_version` moves
  (v2-only, unreleased).
- **DECISION S18a-3. A new table `std.json`**, not rows in `units.json`: no existing table byte moves and
  `tables.sha256` gains one line (`std ec3d92cf…`) with no existing line moved; `units.json` would move its bytes and
  its digest line. Alternative: `units.json`. Reversible by: the generator's `STD_TABLE` entry.
- **DECISION S18a-4. WO1-4's switch sits beside `descriptor_problem`, not in it**
  (`registry/__init__.py` `_manifest_problem`, at the built-in path when not SF-8-validated and at the extension
  path). `registry/descriptor.py` is in the four composed methods' implementation sets (`methods.json`), so an edit
  there moves their `self_sha256`, and an import added to it enters their closures (measured: `schema_check.py` and
  `units_v2/manifest.py` joined all four). F1's fixtures default a `unit_model` payload to `std.sink`'s manifest
  (`f1_harness.v2_manifest`); two `{"bindable": True}` payloads dropped (legacy members a closed v2 manifest refuses);
  two quarantine cases added (schema, `/payload`; D2 rule, `/payload/state_points/0/side`). `registry_sha256` unmoved.
  The lazy import brings `units_v2/manifest.py` into `units_v2/compile.py`'s closure (through `registry/__init__`):
  `COMPILER_MODULES` 45 -> 46, the compiler self-hash moves (v2-only, unreleased; found by
  `test_f5_the_compiler_closure_holds_the_material_face`).
- **DECISION S18a-5. `F6-compiled-v1`** (`F6_COMPILED_V1` in `application/v2_compiled_run.py`), after
  `s01-default-v1`'s pattern (the route's module holds its root; `orchestrator/policies.py` already holds `T05b-v2`'s
  one `phase_contract` keyword, which B06 pins at one per source). Defaults + `F5-phase-contract-v3` + SL-17's nominals
  and row tolerances + D6's `energy_check (2.0e3, 100.0)`. Not in `APPLICATION_POLICIES` or `REGISTERED_POLICY_IDS`
  (the public route is SL-18b's). For the merge card (Q8).
- **DECISION S18a-6. `F6-S3-fb04` retired**: it equalled `F6_COMPILED_V1` but for the id (dataclass and document
  equal); its `F5_EXEMPT_TESTS` entry dropped. `test_std_turbine.py`'s `F6-S2-fb04` stays (SL-15's direct solve).
- **DECISION S18a-7. `V2_SOURCES` rows pin their own contract** (a fifth member; `T05b-v2` and `s01-default-v1` keep
  `V2`, so their check is unchanged). §6.6's table has the row. Left for the design lane: D1's sentence still says a
  root is constructed "with `phase_contract = "T05b-phase-contract-v2"`"; and the register entry (an R number) the
  sentence asks for in the same commit is the orchestrator's.
- **STOP S18a-Q1 (design lane): registering `std.*` makes ADR 0060 D5 refuse FB-04.** D5 step 1 needs
  `conn:<definition id>` in P_m; no registered method provides `conn:mat-v1` (F4-WO2-6 gives the composed methods
  `vocab:` tokens only; legacy methods provide `conn:nTP-v1`). Before, `units_v2.binding.admit` skipped the unregistered
  std units. With 10155a56: the route refuses FB-04 `capability_missing(std.{feed,sink,turbine}, composed.iapws95-v1,
  conn:mat-v1)`; coverage matrix 33 triples, 0 admitted. Choice I would make: the four composed methods provide
  `conn:mat-v1` (D6's symmetry: every legacy method provides `nTP-v1`); it moves `methods.json`, their
  `descriptor_sha256` and `implementation_sha256` (so S3-5's `method_sets` and FB-04's `model_version`); no legacy
  byte, no numerics. Alternative: a D5 reading where a template's `conn:` is the definition's. Needs: an F4/F1 ruling.
- **Hash moves (held commit only):** `registry_sha256` `b9f860fa02bb0948592515c0779249abafa152247ecbb7b289ca31ec7e5e3595`
  -> `b2f1e585006f6acdcb5769ec9828050baff89e92705d856738088e8321fe8145` (84 descriptors, 8 tables); coverage matrix
  `2f91f22f06bcd72ae5f1b8cf858f6e80f917275d0d4683b0354457d873d64702` -> `f156972f4a84d04b813023bfde797b1c25d1deea06b6cfed36cd4b9b79b7ee03`.
  Not pinned by F0 or a released artifact (only `tests/fixtures/registry/builtin-sha256.txt` holds it). Also failing
  there, to update with the ruling: F1's table-set and "81 descriptors in 7 tables" pins, `test_admission_sides`,
  `test_binding::test_validation_context_adds_the_v2_units`, `test_structure_v2` closure.

Gates on wp/F6 (measured 2026-11-30 at a35fcf7e plus the closure line; `PATH=<main>/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`; logs `~/.cache/line07/sl18a-battery.log`, `sl18a-f456.log`):
- FB-04 through `run_v2_compiled` under `F6-compiled-v1`: `VERIFIED`, 13 passed; worst |r|/tol 1.819e-3
  (`turbine.tie_isen_s`); energy residual -1.455e-11 W vs tau_E 1.813491e-2 W; E-F4-5 tolerances move by rounding,
  worst 5.454e-15 relative. Solved state (hex floats) and all certificate checks identical to the SL-17b baseline
  (diff of dumps: only `model_version` and `policy_id`).
- `tests/test_t05b_literal.py` with the new row: passes (B06 13 + FB-04 13 = 26 passed).
- Surface suites + `test_x06_mcp_http` + `test_t05b_literal` + `test_f1_*`: 2731 passed, 28 skipped, 0 failed.
  `tests/f4 tests/f5 tests/f6`: 373 passed + the closure test after its fix (`tests/f6` 180 passed).
- F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). `registry_builtin --check` clean (81,
  `b9f860fa…` held on wp/F6); `coverage_matrix --check` clean (0 v2 units registered on wp/F6). Served digest: not
  moved (no surface byte touched; `test_t08_w2_surface_digest` in the surface run). ruff, ruff format clean.
- Not met: acceptance 1 (the three `std.*` descriptors resolvable from the built registry) is held on
  `wp/F6-sl18a-std` by S18a-Q1.


## F6-SL18a2 (wp/F4 merged with F4-WO2-6a; `std.json` lands), 2026-11-30 (base df6be293)

Brief `docs/briefs/LINE07-SL-18a2.md` (main). Ruling S18a-Q1 (orchestrator, ADR 0060 D5 and ADR 0062 D7): the four
composed methods provide `conn:mat-v1`, nothing else new; on wp/F4 as DECISION F4-WO2-6a (cf1adbfb,
`docs/F4_DECISIONS.md`). On wp/F6: d2cf7091 (merge of wp/F4), 531e71f8 (cherry-pick of 10155a56 with the regenerated
tables and the pins), then this log, R-1080 and the T05b erratum (S18a-8). Local branch `wp/F6-sl18a-std` deleted.

- **Merge d2cf7091.** Conflicts only in `tables.sha256` and `builtin-sha256.txt`; resolved by `registry_builtin.py
  --write` (81 descriptors in 7 tables): `methods` `1e2c7c72…` -> `3eb3a45d4e66a3b83a401b834077794064b3c6f5fef33b629ab755fc5475961f`,
  the other six lines unchanged; `registry_sha256` `b9f860fa…` -> `60d38531617eb9353be098e00f9471b700915275d7aabe1c955203dbc5bc01a2`.
  `methods.json` against df6be293: only the four `"conn:mat-v1"` lines. `t07_schema_fixtures.py`: all same.
- **Cherry-pick 531e71f8.** `registry_builtin --write`: 84 descriptors in 8 tables, `registry_sha256` `60d38531…` ->
  `211709c395d99ec06662ae5d1c0351bc867eea3ead0304db4b92cbc15c879126`; `tables.sha256` gains `std ec3d92cf…` (the held
  commit's, so `std.json`'s bytes are 10155a56's), no other line moves. Coverage matrix `2f91f22f…` ->
  `f7c1b159f3dafee3ed6a6ad74028328d538ed1d16ddec26265c7cbcefe22a10a`: **33 triples, 12 admitted** (`std.feed`,
  `std.sink`, `std.turbine` × the four composed methods, on `mat-v1`), **21 refused**, every one
  `capability_missing(<std unit>, <legacy method>, conn:mat-v1)` at D5 step 1: the seven legacy methods provide
  `conn:nTP-v1` (D6) and not `conn:mat-v1`, and the std units name `conn:mat-v1` only. Each refusal follows from the
  declarations.
- **Pins updated by reading** (no assertion loosened; each gains the std part): `test_f1_builtin_identity` (table set
  and the two `prevalidated` sets gain `std`); `test_f1_legacy_builtins` ("84 descriptors in 8 tables"; the process
  registry's `std.*` part named beside the composed one, the legacy part still equal to the legacy build);
  `test_f1_discovery` (the std units declare `factory: null`, so `factory_unavailable`, as `syn001.cascade`);
  `tests/f6/test_binding` (`v2_units` gains the three); `tests/f6/test_admission_sides` (verdict rows: the probe part
  keeps its `2 * methods` on `nTP-v1`; the std part is `3 * methods` on `mat-v1`; total their sum). S18a's
  `test_structure_v2` closure failure did not recur (it passed at 531e71f8).
- **Observation (for the reviewer), the 120 refusal reasons.** Over the built-in 31 legacy units × 11 methods × 5
  definitions (1705, as at df6be293): admitted 54 before and after, no verdict flips, no row with a legacy method
  moves. 120 rows move their refusal parameter: (legacy unit, composed method, `mat-v1`) was refused at D5 step 1
  `conn:mat-v1` and is now refused at step 2 `conn:nTP-v1` (the unit's own clause), exactly what F4-WO2-6a implies
  through D5's step order. These pairs are F4's, unreleased; no fixture or served byte holds them (F0 and the surface
  suites unchanged). Measured on wp/F4 (c4b42cb6 -> cf1adbfb) and on wp/F6 (df6be293 -> 531e71f8): same 120.
- **DECISION S18a-8. The T05b D1 erratum and R-1080.** §6.6's D1 sentence read "with `phase_contract =
  "T05b-phase-contract-v2"`" for every root; it now reads "with the phase contract its row names" (`T05b-v2`,
  `s01-default-v1`: v2; `F6-compiled-v1`: `F5-phase-contract-v3`), with an erratum note. `## R-1080` registers the root
  (R-560's rule: spec row, register entry, `V2_SOURCES` row). To the SL-20 review.
- **Fix 3b465adc (as F4-FR2).** `tests/test_s19_w5_gate.py::test_s2_the_real_chain_passes_a_comment_edited_tier_3_step`
  failed at 531e71f8 ("held None" for the three `std:unit_model:std.*` rows): `w5_identity.measure_facts` holds
  `STD_TABLE` beside `UNITS_TABLE` (same `getattr` pattern). After: 63 passed; `w5_identity.py sets --check` PASS
  (|R| 83, |F| 42, tiers 41/28/13/1, T-2a 27 unit hashes). No registry byte moves.

Gates on wp/F6 (2026-11-30, at 531e71f8 plus the fix; `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`; logs
`~/.cache/line07/sl18a2-f6.log`, scratch pytest log in the session):
- FB-04 through `run_v2_compiled` under `F6-compiled-v1`, the `std.*` descriptors registered and admitted by
  `units_v2.binding.admit`: `VERIFIED`, CONVERGED; worst |r|/tol 1.819e-3 (`residual.turbine.tie_isen_s`, |r|
  1.819e-12); energy residual -1.455e-11 W vs tau_E 1.813491e-2 W; recomposed floats bitwise 11; E-F4-5 tolerances
  moved by rounding 4, worst 5.454e-15 relative. SL-18a's numbers to the printed digit.
- E-F6-3: 1870 pair-form documents equal the per-side form's bitwise (34 units × 11 methods × 5 definitions; 66
  admitted = A10's 54 + the 12 std triples); its 1705 legacy-unit rows as at df6be293 but for the 120 refusal
  parameters above (no admission moves). Single-side verdicts: builtin 1870, probed 2625 equal D5's.
- `registry_builtin --check` clean (84 in 8, `211709c3…`); `coverage_matrix --check` clean (33, 12 admitted, 21 refused).
- Surface suites + `test_x06_mcp_http` + `test_t05b_literal` + `tests/f4 tests/f5 tests/f6` + `test_f1_*` +
  `test_s19_w5_gate`: 3170 passed, 28 skipped, 1 failed (the W5 S2 test, fixed by 3b465adc; that file then 63
  passed). Served digest D_16 `046edf69…` unchanged (`test_t08_w2_surface_digest` in the run). F0 PASS (M1 50/50, M2
  to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). ruff, ruff format clean (src, scripts, tests).

## F6-W4b1 (the zero-flow swap, labels, C5, closure, E-F6-9 on probes), 2026-12-05 (base 504df764)

Brief `docs/briefs/LINE07-F6-W4b1.md` (on main). Build lane, one engineer.

- **DECISION F6-W4b1-1 (premise check, task 0).** (a) A v2-compiled run compiles once (`v2_compiled_run._compile`,
  every point `equilibrium`, no state), and the backend recomputes `model_version` from the spec's own equation ids
  (`compile/structure_v2.spec_model_version`, called by `casadi_backend` at 354 and 751). A spec whose row set held a
  label row id would therefore carry a different `model_version`: the swap cannot be in the `ProblemSpec` without an
  edit to `compile/` (out of this order's file list). Reading taken, the v1 precedent verbatim (ADR 0012 D4 (c),
  `verify/zero_flow.py` module doc: "the label row ... exists ... in the attempt's system, built by its own code";
  `region_problem._swapped_row_test` evaluates the swapped rows on the unchanged compiled problem): `compile_units`
  decides the swap (which rows leave, which label rows enter, with their ids) and records it on `CompiledUnitsV2`; the
  spec, the structure document and `model_version` stay those of the declared rows; the attempt's system
  (`V2Problem`) applies the swap per opening, the label row at the swapped row's position. (b) The grammar validates
  both triggers (`units_v2/manifest.py`; `ZeroFlowFormInstance.trigger`), and `forms.selected` evaluates both.
  (c) The contract closes a `phase_set` difference in `_Run.converged` with a `Conversion` (`closure_projection`) that
  `decide` turns into a restart; `zero_flow_form` reuses it. A terminal swapped-row conflict is not a `Conversion`
  (`decide` is shared, `orchestrator/`): `solve` turns a converged decision into `SPECIFICATION_CONFLICT`,
  `zero_flow_conflict(<row>)`, as v1's `_swapped_row_test`. (d) `graph/matching.maximum_matching` and
  `dulmage_mendelsohn` exist; the generator uses `maximum_matching`.
  **Finding F6-W4b1-F1 (premise that fails, question for the design lane).** Sheet C4 / ADR 0065 D6 "dormant points"
  (a point whose input amounts are all `+0.0` is not evaluated; outputs `+0.0`, derivative `+0.0`) is not built: the
  material model raises `dormant_state: composition undefined` (measured on `ProbeHeater` at n = 0). No work order
  names it (W4b2 is routing, W4b3 reactivation and the per-opening no-read rule). Without it no run reaches a
  converged state with a dormant port that a state point reads (FB-04 dormant, `std.feed`, `std.turbine`). Choice
  here: the probes that carry C1 to C3 read no state point on a triggering port; the v2 route's start refuses a
  dormant point typed `construct_unavailable(dormant_point:<point>, F6-WO4)` instead of evaluating it (DECISION
  F6-W4b1-6). Needed to decide: which work order builds C4 (I would put it in W4b3, beside the no-read rule of D6).
- **DECISION F6-W4b1-2 (label row ids).** A label row's compiled id is `<instance>.<label row>`, the form's declared
  `labels[i].row` under DECISION F6-S1-1's compiled-row scheme; `label_rows` refuses (`ValueError`, a declaration
  error) a label row id that is a declared row, a swap row that is not, and a form whose `swap` and `labels` do not
  pair (`swap[i]` with `labels[i]`). *Alternative:* `<instance>:label:<row>` (the brief's example). Reversible in
  `forms.label_rows` (one f-string).
- **DECISION F6-W4b1-3 (default (ii), flagged: the label is a variable).** The row is `<field>_out - <field>_in = 0`,
  derivative `+1` at the outlet's field and `-1` at the first inlet's (ADR 0012 D4 (c)'s label row, as v1's
  `verify/zero_flow.py` writes it); `"zero"` is `<field>_out - 0.0`. The target is the field of the unit's one
  material outlet connection; the source the same field of its first material inlet in the revision's `connections`
  order (`UnitToCompile.inlets`/`outlets`, new, filled by the v2 route from the connections' `from`/`to`). Measured:
  the probe mixer's dormant outlet `h` is bitwise its first inlet's (2.9e6 J/kg) and the source's is `+0.0` after
  the solve. *Alternative:* the inlet's value at the opening as a constant: stale when the first inlet moves across
  Newton steps, and D7's closure test would then compare against a value the state no longer holds.
- **DECISION F6-W4b1-4 (C5 in the slice; selection).** Specifications in the slice pin `{variable}` targets only
  (a `{derived}` one is refused, F6-WO5), so "the specification row reading the dormant point" is read as a
  specification whose target is the label's target variable: its row `<S>#spec` leaves for the label row
  (`LabelRow.tested` false, `report` `("not_applicable", "zero_flow")`) and the unit's swap row stays; otherwise the
  unit's row leaves and is tested at closure. A selected form whose unit has not exactly one material outlet is
  refused `construct_unavailable(zero_flow_label:<instance>:<form>, F6-WO5)` (unit-owned targets, `std.flash`'s ĥ_D,
  are W5b's); an unselected one compiles without label rows, as before.
- **DECISION F6-W4b1-5 (default (iv), flagged: the closure).** `_Run.converged` first recomputes `zero_flow_form` at
  x*: every differing form is flipped and the solve restarts (`closure_projection`, cause
  `kernel_disagrees(<instance:form>, <value>)`, the dormancy test read as this coordinate's kernel: a
  catalogued cause, where `zero_flow_form(...)` would be a new code) through `decide`, as a `phase_set` closure does; then the existing
  phase closure; then, at an admissible state, each tested swapped row against its kind's tolerance (the policy's);
  the first outside closes the solve `SPECIFICATION_CONFLICT`, `zero_flow_conflict(<row>)`, observation
  `swapped_row:<row>`, no restart (v1's `_swapped_row_test`). The problem protocol gains `open_forms(present)`
  (called when the present set changes, at `_open` and `_reopen`) and `swapped_rows(x)`. The screen half of ADR 0064
  D3 for this coordinate (dormancy agreement per trial) is not built here (the brief limits `contract.py` to the
  closure half): finding F6-W4b1-F3.
- **DECISION F6-W4b1-6 (C4 not built).** The v2 route's start refuses a feed whose outlet is exactly dormant
  `construct_unavailable(dormant_point:<point>, F6-WO4)` before its point is evaluated (was
  `zero_flow_form:present`), the same place and order as SL-18-R2 §12.2 (finding F6-W4b1-F1).
- **Finding F6-W4b1-F2 (policy).** `F6-compiled-v1` carries no residual tolerance for `specific_enthalpy`, the kind
  of a label row on `mat-v1`; `V2Problem.open_forms` raises `PolicyScalesError` there (the module's rule: never
  defaulted). Unreachable on the public route until C4 (F1). The probes run under `F6-W4b1-probe` (the registered
  policy plus `specific_enthalpy`: 1e-9 + 1e-12 × 1e6 J/kg). Amending the registered policy is the design lane's.
- **Finding F6-W4b1-F3 (screen).** Without the per-trial dormancy screen a trial that changes a form's trigger is not
  rejected; the closure catches the difference (tested both ways on the probe mixer, two attempts each).
- **DECISION F6-W4b1-7 (the four tests that asserted the I4 refusal).** Old expectation in each:
  `construct_unavailable(zero_flow_form:present, F6-WO4)`. New:
  `tests/f6/test_compile.py::test_what_sl11_does_not_build_is_refused_typed` (the same call, a `ProbeHeater` form
  with a dormant inlet and no outlet named) `construct_unavailable(zero_flow_label:U1:inlet_dormant, F6-WO5)`, plus
  two new tests there (the swap in the opened rows with identity unmoved; a `phase_inactive` trigger);
  `tests/f5/test_contract_v2.py::test_a_present_zero_flow_form_is_opened_and_closed` (renamed from
  `..._is_refused_until_w4b`): converges `present`, `open_forms` told once, swapped-row test run once;
  `tests/test_f8_v2_public.py` S8 `dormant` and `test_sl18f_1_...`:
  `construct_unavailable(dormant_point:feed#feed, F6-WO4)` (DECISION F6-W4b1-6).
- **DECISION F6-W4b1-8 (E-F6-9's generator, default (v)).** `scripts/zero_flow_coverage.py` (beside
  `coverage_matrix.py`, where W5b's `--check` will sit; outside `src`, so its failure strings need no catalogue
  entry). A case builds the unit's flowsheet and probe state per (pattern, specification set); a pattern at which
  the unit's `molar_flow` rows do not hold is unreachable and counted `infeasible`, not judged (D7 says "all 2^k";
  the mixer's one-port-dormant patterns contradict its mole row). Structural regularity by
  `graph.matching.maximum_matching`, numerical by full rank at the probe state, the label checked bitwise after a
  Newton solve of the block; the Jacobian's label rows are written from `LabelRow` independently of `V2Problem`.
  Cases: the probe mixer (2 ports × sets {q, h}: 4 judged, 4 infeasible) and the probe source (1 port × {n}:
  2 judged); no failure. Mutation (the mixer without its form): exactly one failure,
  `zero_flow_form_missing(M1, energy)` at both ports dormant with q pinned; the h-pinned set passes without a form
  (C5). `std.feed` and `std.turbine` (the `std.*` units that declare forms) are not cases: each reads a state point
  on its triggering port (F1).
  Also `scripts/slice_e2e.py` S-8 `dormant turbine inlet`: the same new string (found by the battery's first run,
  S-8 FAIL 7/8 on the old string; 8/8 after).

Gates on wp/X08 (2026-12-05, at 803df2b7 plus the S-8 expectation; `~/.cache/line07/x08-w4b1.log`):
- C1/C2 (`tests/f6/test_zero_flow_swap.py`, 6 tests; `tests/f6/test_compile.py` swap and identity): the dormant
  probe mixer converges `present`; `M1.energy` out, `M1.h_label` in; outlet h bitwise 2.9e6 (its first inlet's),
  the source probe's `+0.0`; declaration, spec ids, structure and `model_version` equal with and without the form
  selected; C5 spec row `not_applicable(zero_flow)`; q = 1 kW closes `SPECIFICATION_CONFLICT`,
  `zero_flow_conflict(M1.energy)`, one attempt; the closure difference restarts both ways (two attempts each).
- C3: 6 pattern × set pairs judged, 4 infeasible, 0 failures; mutation: 1 failure, `zero_flow_form_missing(M1,
  energy)`.
- C4: `grep 'zero_flow_form:present\|present_refusals' src tests`: 3 hits, each a comment quoting the old expectation.
- C5: `git diff 504df764 -- src/openflowsheet/verify/` empty; `test_no_read.py` and the fixed-opening compile tests
  pass unchanged; `compiler_sha256` moved `dbf2f6ab…` -> `045418ae…` (expected: `units_v2/compile.py` changed); no
  served digest moved (surface suites pass, none re-registered).
- C6: 4596 passed, 28 skipped, 1 deselected, 3 xfailed (F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2), 0 failed (tests/f4 f5 f6,
  test_f1/f2/f3/f8_*, test_msg_coverage, surface suites); slice_e2e 8/8 (rerun after the S-8 edit); registry,
  records, coverage_matrix `--check` clean; F0 PASS (M1 50/50 ... M9 42/42); ruff, ruff format clean; mypy: no
  error in the touched src files (the 20 pre-existing errors in `material/`, `phase/flash.py` unchanged).

**Stopped at:** W4b1 done. Open for the design lane: F1 (who builds C4), F2 (`specific_enthalpy` tolerance in
`F6-compiled-v1`), F3 (the per-trial dormancy screen), and flagged defaults (ii) F6-W4b1-3, (iv) F6-W4b1-5.

## F6-W4b2 (port routing of phases, ADR 0065 D9; E-F6-10 (b-d, f, g)), 2026-12-05 (base e9c1395f)

Brief `docs/briefs/LINE07-F6-W4b2.md` (on main). Build lane, one engineer.

- **DECISION F6-W4b2-1 (premise check, task 0).** (a) A point's phases at a state are the flash's
  `EquilibriumResult.phases` (`phase/types.PhaseOutlet`): id, `n` per component, `v` the specific volume (m3/kg, so
  rho = 1/v) and `character` (FLUID only, from pi against `LIQUID_LIKE_ABOVE` = 1, `phase/multiphase.py:1423`).
  `MaterialModel.open`, `discover` and `settle` return it; q (pi, Venkatarathnam and Oellrich's parameter) is computed
  by the same flash (`FaceFlash.pi`) but dropped before `PhaseOutlet`: **premise holds except q** (DECISION -2).
  (b) **Fails for C > 1.** Outlet rows are CasADi rows built once by the unit's builders through `PointHandle`;
  a point's per-phase outputs are `PHASE_OUTPUTS` (`h s v Z cp n`, `n` the phase total) and on a native face only the
  chain head's items are emitted (`material/model.py:707-735`): no per-component phase amount `n_p,i` exists as a
  compiled output, so the framework cannot emit a routed port's per-component rows in `V2Problem` at C > 1 without a
  new material-model output (F5's, out of this order's files). PR-INV and MG-LL are both C = 2. Smallest consistent
  reading taken: the framework owns the router (`units_v2/routing.py`, pure), the `phase_routing` coordinate in the
  contract (opening, fixed for the attempt, closure, adjacency, flags) and a value-level helper that sums an
  assignment's phases per port (`routing.port_amounts`); the routed-row consumers in this order are test-only
  hand-built `CompiledProblem`s (the `tests/f5/test_contract_v2.py` `TurbineToy` pattern) that evaluate the point's
  flash at x and route it with the frozen assignment. `V2Problem` refuses a declaration with routing
  `construct_unavailable(phase_routing:<instance>, F6-WO5)` (nothing in `std` routes; no placeholder success).
  Open for the design lane (batched to the reviewer pass): the routed rows in `V2Problem` need per-component phase
  amounts (and FLUID.k's items) as point outputs; who builds them (F5 follow-up or W5b with `std.flash`).
  (c) A `single` point with FLUID, FLUID.2 and a `split` point with VAPOR, LIQUID, LIQUID.2 both give
  `PhaseOutlet`s with a `PhaseId` (family, ordinal); the router input is (id rendering, family, character, q, rho)
  with character and q `None` off FLUID: one input type serves both.
- **DECISION F6-W4b2-2 (q on the flash's phases).** `PhaseOutlet` gains `q: float | None` (pi of the phase at the
  flash's state for a FLUID phase, `None` otherwise), set by `native_flash` from `FaceFlash.pi`, the number
  `character` is computed from. Declared `repr=False, compare=False`: no existing repr, equality or byte moves
  (`phase/types.py`, `phase/flash.py`; outside the brief's file list, the reading that changes no byte). Alternative:
  a `MaterialModel` accessor to the private face. Reversible by reverting the commit.
- **DECISION F6-W4b2-3 (the router, default (i)).** `units_v2/routing.py` `route(Routing, phases) -> Routed`: pure,
  Q4.R13 as written, the tie broken by the input order (the flash's canonical signature order). Flags are strings,
  `q(<phase>)` for every FLUID phase in the band (whatever its group: Q4.A16 (10) flags c, a vapour-group phase) and
  `rho(<a>|<b>)` per adjacent liquid-group pair; band `10.0 * 1e-6`. The value's rendering (`Assignment.render`)
  lists every declared port `<port>=<ids>` in routing order, `-` when empty, and marks a vapour-group member that
  leaves by a liquid port (`vapor: null`) with `*`, so the rendering is injective on (groups, liquid order) and the
  cycle rule's signature comparison sees an order change inside the last port. X08.A19: Q4.A16 (1) to (10) and both
  mutation controls verbatim (`tests/f6/test_routing.py`, 34 passed). Q4.A16 (10)'s q test is run on (2), (3), (4)
  as stated; D9's rule would also flag (7) and (8) at q_c = 1 + 5e-6 (c is in them); "no other case flags" is read
  as the base vectors, which flag nothing (tested).
- **DECISION F6-W4b2-5 (the adjacent assignment, default (iii)).** When the assignment recomputed at x* is more than
  one step away, `routing.toward` opens one step on the way: the first phase in canonical order whose group changed
  moves (entering the liquid group at its position in the recomputed order), else the first density-adjacent pair
  the recomputed order reverses is transposed (one bubble step). With two phases (PR-INV, MG-LL) the step is the
  recomputed assignment. Alternative: open the recomputed assignment whatever its distance. Reversible in `toward`.
- **DECISION F6-W4b2-4 (the assignment at an opening, default (ii); the closure, default (iii)).** `phase/contract.py`
  registers `phase_routing` (per routing instance; value `routing.Assignment`, rendering `Assignment.render`;
  `_step` is `routing.distance`). The problem protocol gains `phase_routing(instance, x) -> Routed` and
  `open_routing(instance, assignment)`, the pair W4b1's `zero_flow_form`/`open_forms` set: the assignment is opened
  after the points (`_open_routing`) at every opening, from the opening state's flash, and is never part of the
  declaration (C5 tests the digest and `model_version` bitwise). A routing restart opens the conversion's
  assignment; every other restart routes afresh at its state. **Closure order: zero-flow, phase, routing, swapped
  row** (the brief's default put routing before phase): the routing reads the phases of the set the closure has just
  confirmed; at an inadmissible state the kernel's set restarts and the routing is recomputed at that opening, so a
  phase change is never misreported as `routing_order_changed`. Cause `routing_order_changed(<unit>)`, a new
  catalogue stub (`messages/catalogue/refusals.yaml`, `kind: numerical`; `docs-site/messages/refusals.md`
  regenerated by `scripts/doc_pages.py`); restart through `decide` (`closure_projection`), cycle rule unchanged.
  Flags: `ContractResult.near_threshold` by instance, the router's flags at the last closure (else the last
  opening). `V2Problem` refuses a routing declaration `construct_unavailable(phase_routing:<instance>, F6-WO5)`
  (DECISION -1 (b)). Finding (pre-existing, not touched): `scripts/doc_pages.py --check` also reports
  `docs-site/messages/notices.md` stale at e9c1395f (`root_switch` missing).
- **DECISION F6-W4b2-7 (the screen, default (v); finding F6-W4b1-F3).** `_Run.screen` recomputes every
  `zero_flow_form` at each screened trial (ADR 0064 D3, the dormancy agreement per trial); a differing form reports
  the changed signature, rejected `phase_update_required` as a phase-screen rejection is, counted
  `flags["zero_flow_form"]`. Routing gets no per-trial screen: D9 and Q4.R13 name the closure only and fix the
  assignment for the attempt (read: ADR 0065 D9 272-288, Q4.R13, ADR 0064 D3 58-68; ADR 0064 D3's general carry-over
  of ADR 0005 D3 is read as overridden by D9's specific "fixed for the attempt"). Consequence: W4b1's
  `test_c2_a_closure_difference_opens_the_adjacent_signature_both_ways` now restarts on the first trial through the
  phase wall (`phase_wall(stall|patience, zero_flow_form:M1:inlet_dormant:...)`), same signatures in the same order,
  where the closure (`kernel_disagrees`) did before; its cause assertion is updated, nothing else. The zero-flow
  closure stays as the check at x* (reached when x* is an unscreened opening).
- **DECISION F6-W4b2-6 (the probes, task 4).** `tests/f6/probe_routing.RoutedDrum`: a hand-built `CompiledProblem`
  (unknowns T and each port's per-component amounts; rows `T - T_spec` and the routed rows, dn/dT by central
  differences, h = 1e-3 K) over the method's own face flash (`flash_face`), with the `phase_routing` coordinate only
  (no `phase_set` slot: the TP point's set is the flash's at x; the routing closure is what is under test).
  Results (`tests/f6/test_routing_probes.py`, 10 passed): PR-INV densities at 300 and 360 K within 2.2e-16 relative
  of the registration (pi 21.9518/15.6011 and 17.4208/12.4694, no q flag); 300 K: one attempt, light FLUID, heavy
  FLUID.2, no flag; 360 K warm-started from 300 K: attempt 0 converges (2 iterations) and closes
  `routing_order_changed(DR)`, attempt 1 opens `closure_projection` with the transposition and converges
  (1 iteration), light FLUID.2, heavy FLUID, no flag: **2 attempts**; at T_x's double the router flags
  `rho(FLUID.2|FLUID)`. MG-LL: LIQUID.2 (744.76) to light, LIQUID (1094.35) to heavy; the slot-ordinal mutation sends
  LIQUID to light and is caught. E-F6-10 (c) on a probe: pure W at PR-WSAT's T_sat -/+ 5 K routes the lone FLUID to
  `liquid`/`vapor`, the other port +0.0.
- **F6-W4b2 gates (2026-12-05).** Battery (`~/.cache/line07/x08-w4b2.sh`, log `x08-w4b2.log`): 4639 passed, 28
  skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2), **1 failed**:
  `tests/test_t07_w5e_application_results.py::test_the_fixtures_are_what_real_responses_emit_today`, the message
  catalogue digest 916efd85 -> c49e3974 moved by the `routing_order_changed` stub. Re-pinned in the two
  `message_entry` fixtures as F6-S3 did (bcaf9323, I8); that file then 51 passed (rerun alone, not the whole battery).
  slice_e2e PASS 8/8; F0 PASS (M1-M9 all); registry, records, matrix, msg_catalogue check clean; ruff and format
  clean; `git diff e9c1395f -- src/openflowsheet/verify/` empty; `tests/test_t08_w2_*` pass (no served digest moved).
  mypy: no error in the new or changed lines; `phase/flash.py`, `material/model.py` carry pre-existing errors (22
  in the checked set, the same at e9c1395f). `compiler_sha256` not recomputed here (no compiler file changed).

## F6-W4b2b (routed outlet rows through compiled units at C > 1, ADR 0065 D9), 2026-12-05 (base 7552dc52)

Brief `docs/briefs/LINE07-F6-W4b2b.md` (on main, f38ece4e). Build lane, one engineer. DECISION LINE07-W4b2b.

- **DECISION F6-W4b2b-1 (premise check, task 0).** (a) Holds. At C > 1 every opened point is a native face point
  (`_evaluate_face`; the composed two-phase path is C = 1 only); `rows.amounts[k, c, j]` holds dn_p,c/d(raw input j)
  for **every** slot k, and `slot.n` its amounts; only the head slot's items were emitted. (b) Holds: W4b1's in-place
  replacement by row index carries per-opening rows; a routed row keeps its declared id, kind (the port amount slot's,
  `molar_flow`), the policy's nominal and tolerance. (c) Failed as stated: nothing left a routed port's rows to the
  framework (std's `declaration` sets `routing=()`, the compiler ignored routing). Smallest consistent reading:
  DECISIONs -3, -4. Default (i)'s stop rule was not met: no new output name was needed.
- **DECISION F6-W4b2b-2 (the channel, default (i)).** `PointEvaluation` gains `phase_amounts` (per slot, per component
  n_p,i, signature order) and `phase_amount_rows` (dn_p,i/d(inputs)), `repr=False, compare=False`: no repr, equality,
  output name, `PHASE_OUTPUTS` entry or byte moves. Filled on the face path (all slots), the composed pi = 1 opened
  path (identity rows) and the C = 1 two-phase path. `material/model.py` diff in one line: two internal
  `PointEvaluation` fields and their filling, nothing else. Test `tests/f6/test_phase_amounts.py` (3 passed): bitwise
  `PhaseOutlet.n` at 300 and 360 K (both slots); rows against central differences at (0.5, 0.5, 301 K, 5 bar), h =
  (1e-6, 1e-6 mol/s, 1e-3 K, 1 Pa): worst relative difference 1.76e-8.
- **DECISION F6-W4b2b-3 (the framework rows, default (ii)).** `ContributionV2.routing` (new, default `()`) carries the
  manifest's `phase_routing` entries (the declaration holds only (point, ports), which cannot tell `vapor: null` from
  a first liquid port). `compile_units` checks it against `decl.routing`, then adds per routed port and carried
  component a framework row `<instance>.route_<port>_<k>` (origin `framework#phase_routing`) whose declared form is
  the port amount `x[n_k]`; `CompiledUnitsV2.routed` lists them. They depend on the routing entry only, so the
  structure document and `model_version` hold them and do not move with the assignment. The unit's rows hold none
  (the contribution's rows must equal `decl.rows`, which cannot name a framework row: a clash raises). One routed
  point per instance (the coordinate is per instance; more raises `ValueError`). Alternative: rows appended outside
  the spec (rejected: the certificate's check (1) would silently not see them).
- **DECISION F6-W4b2b-4 (V2Problem, default (iii)).** The refusal and stubs went. Coordinates gain
  `(phase_routing, <instance>)` after the forms. `phase_routing(instance, x)` routes `MaterialModel.discover` at the
  point's inputs at x (id, family, character, q, rho = 1/v); `open_routing` stores the assignment; residual, Jacobian
  and pattern replace each routed row by `port_k - sum_{p in port} n_p,k` (from +0.0, routing order) with `+1` at the
  port amount and `-dn_p,k/d(inputs)` at the point's input variables. A dormant port's row is `port_k - 0.0`; a
  phase outside the opened set raises `DomainError`.
- **C1 (X08.A16, `tests/f6/test_routed_compiled.py`, 3 passed).** 300 K: 1 attempt, light FLUID, heavy FLUID.2, no
  flag. 360 K warm from 300 K: attempt 0 converges (2 iterations), closes `routing_order_changed(DR)`; attempt 1
  `closure_projection`, converges (1 iteration), light FLUID.2, heavy FLUID, no flag: **2 attempts**, as RoutedDrum.
  Densities within 1e-8 relative of the registration; port amounts equal the slots' n sums within the row tolerance.
  **C4**: the two runs' final assignments differ; `model_version` and the declaration digest equal bitwise.
  **C3**: `grep -rn 'phase_routing:.*F6-WO5' src` empty; `PHASE_OUTPUTS` unchanged. `compiler_sha256` moves
  (`units_v2/compile.py` changed); no served digest is expected to move (battery below).
- **Finding F6-W4b2b-F1 (for W5b, `std.flash`).** A routed unit through `run_v2_compiled` is still refused at C > 1 by
  `_topology` (`flash:multicomponent`, F5-WO2); at C = 1 it would reach `verify/v2_certificate` check (1), which
  evaluates the fresh compile's declared rows: the routed rows' declared form (`x[n_k]`) fails there loudly. The
  certificate needs the routed rows (out of this order: `verify/` is read only).
- **Where this order stopped (context cap).** Not done: **C2** (X08.A18 MG-LL through compiled units) and its
  slot-ordinal mutation. Needed: a `NativeProvider` over `x08_methods.mg()` (phase models VAPOR, LIQUID) and a lock
  or test-only `MaterialModel` whose substream masses are MG_M (the router's rho = 1/v uses the point's masses), then
  `probe_routed_units.Drum` with `D = Routing("drum", None, ("light", "heavy"))`, z (0.4, 0.6), 300 K, 1e5 Pa. Also
  not done: an enthalpy channel for routed ports (the probe's outlets use thermal coordinate `T`, so none was needed).
- **DECISION F6-W4b2b-5 (the compiler's module set).** The new imports (`units_v2/routing.py` in `types.py` and
  `compile.py`; `units/__init__.py` for `dimension_of`) grew the import closure of `units_v2/compile.py`;
  `tests/f6/test_structure_v2.py::test_f5_the_compiler_closure_holds_the_material_face` caught it in the battery.
  Both modules added to `COMPILER_MODULES` (`compile/structure_v2.py`, outside the brief's file list: the closure
  check requires it). **`compiler_sha256` moves** (it moved with `compile.py` anyway); F0 PASS after the change.
- **F6-W4b2b gates (2026-12-05).** Battery (`~/.cache/line07/x08-w4b2b.sh`, log `x08-w4b2b.log`, at ca827cfd):
  4644 passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2), **1 failed** (the
  closure test above; fixed by DECISION -5, then `test_structure_v2.py`, `test_f8_v2_route.py`, `test_compile.py`,
  `test_routed_compiled.py` 34 passed; the whole battery was not rerun). slice_e2e PASS 8/8; F0 PASS (M1-M9 all,
  rerun after -5); registry, records, matrix, `doc_pages --check`, msg catalogue check clean; ruff and format clean;
  `git diff 7552dc52 -- src/openflowsheet/verify/` empty; `tests/test_t08_w2_*` pass (no served digest moved).

## F6-W4b2c (X08.A18 MG-LL through compiled units; F6-W4b2b's battery), 2026-12-05 (base 1383c9ca)

Brief `docs/briefs/LINE07-F6-W4b2c.md` (on main, 473fa73e). Build lane, one engineer. No change under `src/`.

- **DECISION F6-W4b2c-1 (MG's material model, test only).** MG has no records, so `routed_support.mg_ll()` composes
  `cubic.pr-v1` over the W, HO lock (`x08_lock`) and wraps `x08_methods.mg()` (VAPOR, LIQUID) in a `NativeProvider`
  with PR's capabilities and description, `fluid_model` and `phase_models` replaced by MG's. The component ids stay
  W, HO (W carries MA's numbers, HO MB's; the face reads only amount vectors). A test-only `MaterialModel` subclass
  overrides `_masses` to return `MG_M` (the router's rho = 1/v reads the point's masses). Alternative: an MA, MB lock
  with records (a records change, out of this order's files). Reversible by: one commit (a04f838e).
- **C2 (a04f838e).** `tests/f6/test_routed_compiled.py`: drum `Routing("drum", None, ("light", "heavy"))`, z (0.4, 0.6),
  300 K, 1e5 Pa. One attempt, CONVERGED, no near-threshold flag; `{light: LIQUID.2, heavy: LIQUID}`. Compiled rho
  LIQUID 1094.3495192808643, LIQUID.2 744.762087640715; hand-built flash 1094.3495192808643, 744.7620876407151
  (relative 0.0 and 1.1e-16). Routed rows `DR.route_{light,heavy}_{0,1}`: |port - slot sum| 0.0 (tolerance 1e-9).
  The warm start already satisfies the routed rows (Newton 0 iterations), so a second test starts the outlets at
  0.5 n + 0.05: Newton 1 iteration, C2 holds. Mutation (`routing._groups` by slot ordinal): CONVERGED with
  `{light: LIQUID, heavy: LIQUID.2}`; the C2 check raises at the port assertion, and the test catches it.
- **C6 battery (`~/.cache/line07/x08-w4b2c.sh`, log `~/.cache/line07/x08-w4b2c.log`, at a04f838e).** 4648 passed,
  28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2), 0 failed (51 min 56 s). slice_e2e
  PASS 8/8; F0 PASS (M1 50/50 ... M9 42/42); registry, records, matrix, `doc_pages --check`, msg catalogue clean;
  ruff and format clean; `git diff 7552dc52 -- src/openflowsheet/verify/` empty. This closes F6-W4b2b's open rerun
  after DECISION F6-W4b2b-5.

## F6-W4b3a (ADR 0065 D6 in full: C4 dormant points, the no-read rule per opening, Q5.A8 at C > 1), 2026-12-05 (base 75bf3ef8)

Brief `docs/briefs/LINE07-F6-W4b3a.md` (on main, b2b10dad). Build lane, one engineer.

- **DECISION F6-W4b3a-1 (premise check).** (a) Every point evaluation goes through `MaterialModel.evaluate` (and
  `evaluate_many` for a native block), above the face (`_evaluate_face`), open (`_evaluate_open`) and declared
  (`_evaluate`) paths, so C4 is one test there on the point's input amounts at x: no provider call, every output
  the label with derivative `+0.0`. The handle (`units_v2.points`) is traced once into CasADi at compile, so it cannot
  branch on x or on the opening; it sees the block outputs the material model returns. **Premise that fails:** on
  the v2 route every point is `equilibrium` and the contract opens it with the unrestricted flash
  (`MaterialModel.open`), which raises at n = 0. Smallest consistent reading (DECISION F6-W4b3a-2): a dormant point
  opens with the empty signature `()` (every candidate inactive) without a flash. (b) The opened signature is
  `MaterialModel.signature(pid)` after `_open`/`_reopen`; the contract calls no `V2Problem` method at every opening
  except `pattern()` (once per attempt, right after its opening), and `phase/contract.py` is outside this order's
  files. Reading: `V2Problem` runs the rule when the opening key (each point's signature, the swapped rows) differs
  from the last one checked, from `pattern()` and `residual()`; a refusal raises `V2RunRefusedError` as W4b1's
  `open_forms` refusal does (out of `solve`, typed, DECISION F6-W4b3a-4). (c) The handle's slots of an
  `equilibrium` point are the candidate **families** (MG: VAPOR, LIQUID); LIQUID.2 is a chain ordinal written by no
  output name, and no per-phase mole fraction is an output (`PHASE_OUTPUTS` h, s, v, Z, cp, n). So "one liquid
  candidate inactive" and "LIQUID.2's water fraction" cannot be addressed; reading: Q5.A8 at C > 1 on MG at a state
  whose opened signature leaves a candidate family inactive (VAPOR at the MG-LL drum state), the mutation row reading
  that slot's `h` raw. The C > 1 label is the material model's (inactive outputs of an opened point), not the
  handle's: DECISION F6-W4b3a-5.
- **DECISION F6-W4b3a-2 (default (i), C4 at the point level; the dormant opening).** `MaterialModel.evaluate` (and
  `evaluate_many`) test the point's input amounts at every evaluation (`_dormant`: all `+0.0` after
  `normalize_zero`); a dormant point is not evaluated: every output the label, `<slot>.n`, `enthalpy_flow` and
  `entropy_flow` `+0.0` (Q1.R4: amounts and extensive flows are `+0.0`), every derivative `+0.0`, T the label, no
  active phase (`amounts`, `phase_amounts` empty). `open`/`discover` of a dormant point run no flash; the
  `phase_set` coordinate cannot hold the empty set (`render_phase_set` refuses it, `material/phase_id.py:105`, measured),
  so the point opens with its **first candidate's** signature as a nominal value and `MaterialModel.opened_dormant`
  records that the opening found it dormant (records `("dormant_point",)`). `indicators` at a dormant point: none;
  `stability`: no trial, no witness (`reason` `zero_flow`). Alternative: an empty phase set in the F1 coordinate
  (a change to `phase_id` and the contract, outside this order). Reversible by: the C4 hunks of `material/model.py`.
  Not built here (W4b3b, D8): a point that opened dormant and gains flow keeps its nominal signature until the screen
  flags it; a point whose last opening was not dormant and turns dormant keeps its signature (no flag).
- **DECISION F6-W4b3a-3 (`_dormant_refusal` removed; the feed's start).** The start opens a dormant feed's point
  (no flash) and seeds the outlet's ĥ with `+0.0` (D7's `zero` label: a feed has no inlet) instead of ĥ = Ḣ/ṁ
  (0/0). `grep -rn 'dormant_point:' src` and `grep -rn 'state_point_raw' src` are empty.
- **DECISION F6-W4b3a-4 (default (ii), where the rule runs).** `V2Problem._check_opening`, called first in
  `pattern()` and `residual()`: when the opening key (each point's signature and `opened_dormant`, the swapped rows)
  differs from the last one checked, `opening_refusals` runs on every declared row's raw-read set (compiled point
  ids) with the inactive set (each `equilibrium` point's candidate families its signature does not hold; every slot
  of a point opened dormant) and the rows a present form swaps; a refusal raises `V2RunRefusedError`, which leaves
  `solve` untouched as W4b1's `open_forms` refusal does (the contract catches `DomainError` only). The contract
  calls `pattern()` once per attempt right after its opening, so the refusal is raised there, before Newton. The
  compile-time rule stays for `fixed` openings (their active set is the compile's: `test_no_read.py` unchanged);
  the `state_point_raw:` refusal is gone. Alternative: an opening hook in `phase/contract.py` (outside this order).
- **DECISION F6-W4b3a-5 (the C > 1 label).** An `equilibrium` point's handle is traced once into CasADi and sees the
  material model's block outputs, so the label of an inactive candidate's outputs is the material model's:
  `material.model.INACTIVE_LABEL` (0.0; used for an opened point's inactive outputs other than `n`, on the face and
  open paths, and for a dormant point). The material layer cannot read `units_v2.points.INACTIVE_LABEL` (units_v2
  imports material: a package cycle), so Q5.A8's seam at C > 1 sets both. At 0.0 the outputs are the former `+0.0`
  bit for bit. Reversible by: `_inactive_output` back to `(0.0, row)`.
- **DECISION F6-W4b3a-6 (default (iv), the public route's expectation).** FB-04 dormant now opens the feed dormant,
  reaches the turbine's `present` form and stops at finding F6-W4b1-F2: `open_forms` raises `PolicyScalesError` (no
  `specific_enthalpy` tolerance in `F6-compiled-v1`), which the public route already types (`revision_run.py:1073`).
  Old string (S8 `dormant` in `tests/test_f8_v2_public.py`, S-8 "dormant turbine inlet" in `scripts/slice_e2e.py`):
  `construct_unavailable(dormant_point:feed#feed, F6-WO4)`. New: `policy_unsupported_on_route(F6-compiled-v1,v2_compiled)`.
  `test_sl18f_1_...` (renamed `..._opens_dormant_and_stops_at_the_label_tolerance`): `run_v2_compiled` raises
  `PolicyScalesError` matching `'specific_enthalpy'`, and `feed#feed` is opened and evaluated. No new code, no
  catalogue move; the policy is not amended. Whether the turbine's rows raw-read its dormant inlet is not reached
  (the refusal at `open_forms` comes first).
- **Finding F6-W4b3a-F1 (reporting).** No run report nulls a point's outputs with `phase_inactive`/`zero_flow`
  today (as `test_no_read.py` notes, SL-17's); C3 checks the data such a report would null: the inactive family's
  outputs the label with rows `+0.0`, its `n` `+0.0`.
- **Commits.** The C4 and the per-opening rule share their files and their tests (a dormant raw read is refused by
  the per-opening rule), so they are one commit, not two; C3 (test only) is its own.
- **Identity.** `compiler_sha256` moves c69e8a209b1e905b81e0d416c16e3b085bf2a87eb278300d9a5a9d5281df33b4 ->
  2bb552f4fbf8cea6a0d2296fb4ad50d92dae1fb6c2c0720220a12e8988c0f998 (`units_v2/compile.py` and `material/model.py`
  are in `COMPILER_MODULES`), so every v2 `model_version` moves with it (as at every W4b change under `src/`). No
  catalogue code was added (`inactive_phase_read`, `policy_unsupported_on_route` exist).
- **C1 (dad567b2, `tests/f6/test_dormant_points.py`).** `ProbeHeater` with `equilibrium` points (water, candidates
  VAPOR, LIQUID), S1 n = 0: CONVERGED; provider-reaching calls at `U1#inlet`/`U1#outlet` (`_evaluate`,
  `_evaluate_open`, `_evaluate_face`, `_at_solved_state`, `flash`, `native_flash`, counted): **0**; both points
  `opened_dormant`, nominal signature VAPOR; every output and every Jacobian entry of both points `+0.0` bitwise; q
  `+0.0`; the `energy` row's only Jacobian entry is q's. Raw read of the dormant inlet's VAPOR `h`, no form:
  refused `inactive_phase_read(U1.raw_read, VAPOR)` at the opening; with a form swapping `raw_read` (h_in 0.0, so the
  swapped row holds at closure): CONVERGED, `U1:inlet_dormant present`, `U1.h_label` in the rows.
- **C2.** Same probe family (raw row `M h_out - raw(h, VAPOR)`), n = 1: inlet opened `("LIQUID",)` (h -2.0e6 J/kg,
  3 MPa): refused `inactive_phase_read(U1.raw_read, VAPOR)`; inlet opened `("VAPOR",)` (h 4.0e5, 1 bar): opens,
  CONVERGED.
- **C3 (e6e6b9c1, `tests/f6/test_no_read_multicomponent.py`).** MG (`mg_ll()`), z (0.4, 0.6) scaled 1, 2, 7, 300 K,
  1 bar; opened `("LIQUID", "LIQUID.2")`, inactive family VAPOR. Seam 1.0 (both labels): 3 states, 18 entries
  (residual and Jacobian) bitwise unchanged, all finite. VAPOR.v the label 1.0, VAPOR.n `+0.0`, rows `+0.0`.
  Mutation row raw(v, VAPOR): refused `inactive_phase_read(VD.raw_read, VAPOR)` at `pattern()`; its value moves
  under the seam at all 3 states.
- **C6 battery (`~/.cache/line07/x08-w4b3a.sh`, log `~/.cache/line07/x08-w4b3a.log`, at e6e6b9c1).** 4653 passed,
  28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2), 0 failed (51 min 46 s). slice_e2e
  PASS 8/8; F0 PASS (M1 50/50 ... M9 42/42); registry, records, matrix, `doc_pages --check`, msg catalogue (481
  entries) clean; ruff and format clean; `git diff 75bf3ef8 -- src/openflowsheet/verify/` empty; `tests/test_t08_w2_*`
  pass (no served digest moved). Earlier targeted run f5 + f6 + `test_f8_v2_public.py`: 524 passed, 3 xfailed.

## F6-W4b3b (ADR 0065 D8 reactivation; E-F6-7; E-F6-9 on std.*), 2026-12-05 (base 18ef493d): STOPPED at the context cap

Brief `docs/briefs/LINE07-F6-W4b3b.md` (on main). Build lane, one engineer. Built: task 1 core. Not built: C1, C3, C5
(E-F6-9), C7 battery. **Escalation Q1 below blocks C1 to C4 as specified.**

- **DECISION F6-W4b3b-1 (premise check).** (a) The v2 route's only opening whose start vector can change before a
  point is evaluated without touching `phase/contract.py` is the first one: the vector given to `solve` (cold start
  `_start`, or a warm start). `_open` evaluates points first (`model.open` per `phase_set` coordinate, before any
  `zero_flow_form`), and a restart's `_reopen` opens at `conversion.opening`, a local array; no `V2Problem` hook sees
  it before `model.open`. Reading taken: re-seed on the start vector (`V2Problem.reactivate`, called by
  `run_v2_compiled` and by warm-start callers before `solve`). (b) Labelled = targets of label rows of forms present
  at the previous opening (`V2Problem.labelled`, grown in `open_forms`) or, for a root, `reactivation.labelled_at(root
  x)`. (c) `std.turbine` declared `unit_code` without `reseed` (premise failed: built here, sheet §4.8); `std.feed`'s
  point `feed` is addressable (amounts = outlet's carried amounts).
- **DECISION F6-W4b3b-2 (default (ii), kinds; types).** `OpeningView(instance, values, point(local, overrides),
  material)`, `ReseedValue(h, owned)` (frozen, `units_v2/types.py`). Kinds read from the unit model's `reactivation`
  and `t_seed` attributes (std feed/turbine expose their MANIFEST's). `phase_outlet`: routed point opened at the
  opening, `fsum(n h)` over the port's phases by rendering. Turbine `reseed`: ĥ_O = ĥ_I + W/ṁ_I, W = η(Ḣ^isen − ṁ_I ĥ_I),
  isen_s = Ṡ^in re-seeded with it (sheet C6).
- **DECISION F6-W4b3b-3 (default (iii), counter; FLAG).** `material.model.LABEL_INPUTS.count`, incremented in
  `evaluate`, `evaluate_many` (native path) and `_flash` (open/discover/settle/indicators/stability) of a non-dormant
  point whose input positions `mark_label_inputs` names; the problem marks positions from `labelled` (form state,
  never the value). Not in `state_point` (registration only today). A target stays labelled until re-seeded
  (conservative: an over-count fails a test, never hides).
- **Finding F6-W4b3b-F2.** Q1.R6 (2) (TP point at T_seed for a port without a kind, and the turbine's fallback) is
  not built: the material model has no TP point outside a unit's declaration. Such an outlet refuses typed.
- **Default (iv)** (dormant point gaining flow takes the opening flash's signature) is satisfied at the first opening
  by `_open`'s flash after the re-seed; at a restart it depends on Q1.
- **ESCALATION Q1 (conceptual; design lane).** In a warm start from a dormant root only *specification* values
  change; every amount Newton computes (turbine outlet S2, a splitter branch, a flash vapour port) is still the
  root's `+0.0` at the warm opening, so it does not flow there and is not re-seeded. It starts to flow only at a
  **restart opening inside the contract** (form closure present -> absent), where its ĥ is still the label and no
  hook exists. Q1.A9 (a), (c) and the S2 half of (b) are all restart reactivations. Measured (FB-04 at 300 K /
  101 325 Pa / turbine 75 kPa, `tests/f6/test_reactivation.py`): warm opening seeds only `S1 feed_spec`; S2 not seeded;
  C4's refusal not raised (S2 not flowing). Choice I would make: a `reopen(x) -> x` hook on `CompiledProblem`
  called by `_open`/`_reopen` before any point opens (an edit to the contract's attempt semantics: needs the design
  lane and is a stop in the brief). Alternative: a warm start that re-propagates amounts upstream (changes "warm").
- **Finding F6-W4b3b-F3 (Q1.A9 (b) floor).** On FB-04's store (`compose_support.stack()`) the feed's causal ĥ at
  300 K, 101 325 Pa is −2 435 326.640 292 369 8 J/kg (≈ −Δh_vap: the reference is the ideal gas, not ELEMENTAL), so
  |ĥ − 0| = 2.4e6 < Q1.A9's 1.3e7 floor; the floor holds only on `ELEMENTAL-ref-v1` (probe_units' `material()`).
- **Measured.** C2 mutation (label kept): counter **6**, outcome `LINEAR_SOLVE_FAILED` ("SuperLU: Factor is exactly
  singular"), not a domain refusal (reported, not relaxed). Cold start: re-seed is a no-op, start bitwise
  (`test_a_cold_start_seeds_nothing_and_keeps_the_start_bitwise`). C2 and C4 tests committed as strict xfail
  naming Q1. C6: `git diff 18ef493d -- verify/ phase/contract.py` empty; no_read*, zero_flow_swap,
  zero_flow_coverage, routed_compiled, dormant_points, fb04_verified, test_f8_v2_public: 116 passed, 2 xfailed.
  Catalogue: `reactivation_seed_unavailable` added (482 entries, `msg_catalogue.py check` PASS); catalogue digest
  c49e3974 -> ec03a625 re-pinned in the two message_entry fixtures; `test_t07_w5e_*` + `test_t08_w2_surface_digest`
  71 passed. `compiler_sha256` moves (model.py in COMPILER_MODULES; not measured). Battery, slice_e2e, F0 not run.
- **Where it stopped / next.** Resume after the Q1 ruling: hook, then C1 (splitter probe, copy_inlet), C3, C4 on a
  restart, C5 generator on feed/sink/turbine, C7 battery (`~/.cache/line07/x08-w4b3b.sh` not yet written).

## F6-W4b3b ruling (reactivation at restart openings)

(2026-12-05, design lane `architect`, on 4f47bc35; answers ESCALATION Q1.) **Yes: re-seeding belongs in the attempt
loop, at every opening, through one problem hook. Two adjacent contract defects that would make Q1.A9 fail even with
the hook are fixed in the same work order (R2, R3).** DECISION F6-W4b3b-1 (the caller re-seeds the start vector
before `solve`) stands for the first opening's flowing targets: that set comes from the root, outside the solve.

**R1, the hook.** `CompiledProblem.reopen(x, present: frozenset[str]) -> x`, called by the contract once per
opening and only when `coordinates` hold a `zero_flow_form` (a problem without forms never has a label, need not
implement it, and is never called: as `phase_routing`). `present` is the opening's set of present forms
(`<instance>:<form>`, the set `_open_forms` derives from the slots). It re-seeds every **released** target: a target
in `labelled` that no form in `present` labels (D7's dormancy test per port, whatever the trigger). For an amount
trigger this equals the built `flows` test (under D7's 2^k coverage a dormant port is always labelled by a present
form); it differs only for `phase_inactive` triggers, where the port's amount coordinates lag the opening flash
(Q1.A9 (c)). It may write only (a) the `h` (or `T`) coordinate of each released target and (b) the owned variables a
`unit_code` seed returns in `ReseedValue.owned` (sheet C6). Never an amount, a specification value or another unit's
variable; a value that is not finite or lies below the variable's lower bound refuses that target. Passes in plan
order as built. **Inside the contract the hook never calls `model.open`**: every point it reads is evaluated
(`model.evaluate`) at the opening the contract has given it. The label marking is updated per seed (a seeded target
is unmarked before a later pass evaluates a point), so its own evaluations count nothing. It returns `x` itself
(bitwise) when it seeds nothing. Its refusal (`reactivation_seed_unavailable(<connection>)`, `V2RunRefusedError`) is
not caught by `solve`: it propagates as at the first opening (no placeholder path); a seed whose producer point is
still opened dormant refuses (impossible under the lemma below; a refusal names the gap).

**Order.** `_open` (first opening): points and forms as now, then `x = reopen(x, present)`, then `_open_routing`,
`_open_forms`; `_open` returns `(signature, x)` and `solve` uses that `x`. `_reopen` (restart), in this order:
1. open the `phase_set` points whose value changed, at `x` (as now, with its assertion);
2. recompute every `zero_flow_form` slot at `x` with those openings (`problem.zero_flow_form`): R3;
3. `x = reopen(x, present)`;
4. default (iv): every `phase_set` point opened dormant at entry, not changed in the target and not dormant at `x`
   is opened at `x` (`model.open`), its slot taking the flash's signature;
5. `_open_routing`, `_open_forms` (as now); `_reopen` returns `(signature, x)`; `solve` uses that `x` as Newton's
   start and as `opening=` (the unscreened state), and records it.

**Lemma (step 1 reads no label).** Premise P1: a point whose inputs include a connection's `h` takes that
connection's amounts. With R2, a target from `_zero_flow_closure` or from a screened trial whose form flipped changes
no `phase_set` slot, so step 1 opens nothing. Every other conversion leaves every form agreeing at `x` (the closure
tests `zero_flow_form` first; the screen found no flip), so every labelled port is dormant there and, by P1, so is
every point reading it: `model.open` runs no flash and counts nothing. Hence changed points may open before the
re-seed, which a `phase_outlet` seed needs (Q1.A9 (c): the vapour `h` is the flash point's evaluation at its
restart opening).

**R2, the screen (required for count 0).** Today `screen` evaluates every `phase_set` point at a trial even when a
form has flipped there; that is where FB-04's S2 is read with its label (the turbine's outlet point is non-dormant at
every trial of the warm attempt, all of them rejected), and a flagged point's `discover` on a label input can put a
label-derived phase set into the restart target. Rule: when any `zero_flow_form` slot differs at a trial, `screen`
returns the frozen signature with the differing forms flipped, every `phase_set` slot as frozen, `refused = None`, and
evaluates no point (flag `zero_flow_form` counted as now). This is the closure's precedence (zero flow first) applied
per trial. The trial is rejected either way; a phase change it hid is found by the next attempt.

**R3, forms at a restart.** The module docstring says `zero_flow_form` is evaluated at every opening; `_reopen` takes
the target's values. After a phase-set restart a `phase_inactive` form is stale (it read the old opening), so the
attempt opens with a label the trigger no longer holds and cannot accept a trial. Step 2 makes `_reopen` match its
docstring. For form-flip targets the recomputed values equal the target's (same `x`, step 1 opened nothing).

**Records and replay.** No new field. Attempt 0 records the vector `_open` returns (the caller's re-seeded start,
unchanged unless a `phase_inactive` release seeded at the first opening); a restart records step 5's `x`. The
`trial` field still names the candidate. The replay's start is the vector given to `solve`; restart seeds are
recomputed in the replayed solve (deterministic: a function of `x`, the openings and `labelled`, which the solve
itself builds).

**What changes no existing byte.** Every change sits behind a `zero_flow_form` slot (the hook call, R2, R3) or a
dormant opening (step 4); both are F6-only (W4b3a, W4b3b), unreleased. F0 cannot move: the v1 path never runs
`phase/contract.py`. `contract.py` and `reactivation.py` are not in `COMPILER_MODULES`. Problems without forms and
without dormant openings (the F5 slice, `test_q9_route`) keep every byte. Existing F6 form tests may move where a
trial flips a form (R2) or a phase restart stales a `phase_inactive` form (R3): each move is registered with its cause.

**Rejected.** (a) Re-propagating amounts at a warm start: changes what "warm" means and misses every reactivation
born inside a solve (Q1.A9 (c), chained units). (b) The hook before step 1: a `phase_outlet` seed then needs the
hook to open the flash itself. (c) The hook calling `model.open` at a restart: it resets the faces, caches and
signature of a point whose frozen opening must persist (F5 restart invariant). (d) Re-seeding inside `residual`: the
residual would depend on history (Scientific conduct: residual and Jacobian describe one function). (e) The `flows`
(amounts) criterion inside the contract: (c) seeds one attempt late and stays counted. (f) Re-seeding inside
`opening_check`/`decide`: shared T03/T05b code on the v1 path (F0 risk).

**Work orders.** W1 (Opus; touches phase logic, so one `reviewer` pass): `contract.py` R1 call sites, R2, R3,
step 4, protocol docstring and module docstring. W2 (Opus): `V2Problem.reopen` on the released criterion, per-seed
unmarking, no `model.open` inside the contract (`_Opening.point` takes a flag), P1 checked over every `std.*` unit
(cheap structural test). W3: un-xfail C2, C4; then C1, C3, C5, C7 as briefed.

**Gates.** G1 counter: `LABEL_INPUTS.count == 0` on Q1.A9 (a), (b), (c), broken down by call site (screen, opening,
reopen, residual, closure); any nonzero names its point. G2 (a): branch `h` at the restart opening bitwise the inlet's.
G3 (b): S1 bitwise its causal evaluation and |ĥ| > 1.3e7 J/kg on the ELEMENTAL-ref-v1 store; S2 at its restart opening
bitwise the turbine `reseed` value at that `x`. G4 (c): vapour `h` at the restart opening bitwise `model.evaluate`'s
vapour `h` of the flash point after step 1. G5: each root `same_root` as a cold start. G6: hook disabled (mutation)
gives count >= 1. G7: `x` returned unchanged (`is`) on a cold start and on every form-less problem; slice_e2e 8/8,
F5 suites and `fb04_verified` bitwise; `git diff` of `verify/` empty; F0 PASS; surface suites.

**Open, with defaults.**
- (fact) P1 may fail for an owned `{variable}` input read by a non-dormant point (the turbine's `isen_s`). Default: such
  a variable is released when its reading point is non-dormant at the opening and seeded by its unit's `unit_code`
  (D8's last sentence); G1 names it if it occurs.
- (preference) A chained reactivation (a point opened in step 4 whose own `phase_inactive` forms then release) takes
  one restart per link; no in-opening fixed point. Default: accept; revisit if a registered case meets the attempt cap.
- (fact) R2 may add attempts on existing F6 form tests. Default: accept and register the counts.
- (fact) Q1.A9's mutation control asks "refused out of domain"; W4b3b measured `LINEAR_SOLVE_FAILED` before R2.
  Default: re-measure after R2; on a miss record it and keep that half strict-xfail for the specifier (no relaxing).
- (preference) The order above enters ADR 0065 D8 and ADR 0064 D4 as an amendment line at acceptance (as F5-W2a3 R2).

## F6-W4b3c (ruling W1, W2; Q1.A9 (b) end to end), 2026-12-05 (base ef16d364)

Brief `docs/briefs/LINE07-F6-W4b3c.md` (on main). Build lane, one engineer. Built: W1 (`contract.py`: R1 call sites
in `_open` and `_reopen` steps 1 to 5, `_reopen`/`_open` return `(signature, x)`, `solve` uses that `x`; R2; R3;
step 4; protocol `reopen` and module docstring), W2 (`V2Problem.reopen` on the released criterion; `reactivate(...,
released=, unmark=)`: per-seed unmarking, `_Opening(opens=False)` inside the contract, a seed not finite or below its
lower bound refuses), P1 structural test, Q1.A9 (b) tests. **C2's floor and C3 are misses (F1, Q1 below).**

- **DECISION F6-W4b3c-1 (step 4's dormancy test).** The contract has no dormancy predicate (the material model's
  `_dormant` is private; `model.py` was not to be touched). Step 4 opens again every `phase_set` point opened dormant
  at entry and unchanged in the target; one still dormant opens dormant again (no flash, the same set, nothing
  counted). Alternative: a public `MaterialModel.dormant(point, inputs)`. Reversible by: that method and a guard.
- **DECISION F6-W4b3c-2 (ruling open item 1, the turbine's `isen_s`).** Measured: under the ruling's order as
  written, FB-04's warm opening releases S2 in `_open` (`machine_dormant` is absent at x0: S1 flows, S2's amounts
  are still the root's 0), but `_open` has already opened `turbine#isen` at the stale `isen_s = +0.0`, as
  VAPOR+LIQUID; the turbine seed then evaluates it at Ṡ_in and is refused (`VAPOR at saturation: out_of_domain: the
  H2O flow -0.131...`), so the run refuses `reactivation_seed_unavailable(S2)`. Default taken: the caller's start
  re-seed (DECISION F6-W4b3b-1) also seeds a `unit_code` outlet whose unit has a non-dormant point reading one of the
  unit's own variables (`reactivation._reader_flows`), so the point opens at a seeded value; and such variables
  (`reactivation.riders`: per `unit_code` target, the own variables the unit's points read) are marked as label
  inputs while their target is labelled, so G1 names them. Alternative: the released criterion for the caller too.
  Reversible by: the commit `F6-W4b3c: DECISION 2`.
- **Facts.** The ruling's remark "Attempt 0 ... unchanged unless a `phase_inactive` release seeded at the first
  opening" does not hold at a warm start: an amount-trigger target is released at `_open` whenever its port's
  amounts lag the trigger (here S2). With DECISION 2 the hook seeds nothing on (b) (it returns `x` itself, `is`).
- **Finding F6-W4b3c-F1 (Q1.A9 (b)'s floor; DECISION LINE07-W4b3b-F3's premise fails).** `probe_units.material()`
  (legacy lock, `ELEMENTAL-ref-v1`) gives the same TP liquid point at 300 K, 101 325 Pa, 1 mol/s as FB-04's store
  (itself `ELEMENTAL-ref-v1`): Ḣ = −43 873.062 092 406 64 J/s, ĥ = −2 435 326.640 292 369 8 J/kg. |ĥ| < 1.3e7 on
  both: the floor cites a formation enthalpy this convention's water does not carry. Kept strict xfail
  (`test_c2_feed_seed_clears_the_floor`) for the specifier; not relaxed.
- **ESCALATION F6-W4b3c-Q1 (C3, conceptual; design lane).** The warm start (root state, n written to 1) has a
  singular Jacobian at its opening: S2~h's column is empty (its only entry, in `mch_energy`, is −ṁ_S2 = −0.0, the
  root's amount); rank 8 of 9. Attempt 0 closes `LINEAR_SOLVE_FAILED` ("SuperLU: Factor is exactly singular") at
  iteration 0, whatever the re-seed (same with the hook disabled or the label kept). No re-seed can fix it: it is the
  lagging amount, not the label. Options for the design lane: a warm start that propagates amounts (ruling's rejected
  (a), for other reasons), or a core fallback on a structurally singular opening. Kept strict xfail
  (`test_c3_warm_root_same_as_cold`).
- **DECISION F6-W4b3c-3 (probe mixer kind).** Under R1, `test_zero_flow_swap`'s first case (opened `present`,
  restart `absent`) releases the probe mixer's labelled outlet S at the restart; with no D8 kind it refused
  `reactivation_seed_unavailable(S)`. `ProbeMixer.reactivation = {outlet: copy_inlet from inlet}` (exact while B
  carries +0.0). Both solves stay bitwise (x sha256 a5f3b40c9e8a0f22, 745b5391e94ea182; 2 attempts each, as before).
  Alternative: strict-xfail it naming W4b3d's T_seed fallback. Reversible by: commit 90159abd.
- **Measured (Q1.A9 (b), FB-04's store; `probe_units.material()`'s lock gives identical numbers).** Caller seeds
  `[S1 feed_spec −2 435 326.640 292 369 8, S2 unit_code −2 435 349.093 982 983]` J/kg; S1 bitwise the start's causal
  evaluation; S2 bitwise `Turbine.reseed` at that x (fresh problem, points opened there). Labelled after: none.
  C1/G1 count **0**, by site: screen 0, opening 0, reopen 0, residual 0, closure 0 (the hook returns `x` itself).
  Attempts: 1 (attempt 0, initializer, `LINEAR_SOLVE_FAILED` at iteration 0, terminal): Q1 above. Cold start at n = 1:
  CONVERGED, 1 attempt, count 0. G6 (DECISION 2 disabled): count **2**, both `turbine#isen` at the opening, then the
  hook refuses `reactivation_seed_unavailable(S2)`; with only the contract hook disabled, count 0 (nothing is released
  inside the contract on (b)). Label-kept mutation (start re-seed and hook both off): count **12** (was 6 at W4b3b:
  `isen_s` is now counted with S2's label), outcome `LINEAR_SOLVE_FAILED`, not "refused out of domain": open item 4's
  miss, strict xfail.
- **C5/G7.** Before/after solve log over every `tests/f5` and `tests/f6` test file (ef16d364 in a detached worktree vs
  this branch; a pytest plugin logs each `contract.solve`: outcome, attempt count, sha256 of x): every pre-existing
  solve identical (attempt count and x bitwise), including `test_fb04_verified`, the F5 suites and every F6 form test.
  **No attempt count moved under R2 or R3: nothing to register.** Form-less problems never call `reopen` (the F5 SL
  and fluid-root fakes do not implement it). `git diff ef16d364 -- src/openflowsheet/verify/` empty.
- **Not done (next order F6-W4b3d):** Q1.A9 (a), (c); C4's restart refusal; the T_seed fallback F6-W4b3b-F2; E-F6-9 on
  `std.*`. A `phase_outlet` seed on a released port whose amounts lag divides by ṁ = 0 and refuses as not finite
  (Q1.A9 (c)'s case; the ruling expects such lag): W4b3d should check it first.
- **Where it stopped (context cap).** All work committed (39f6bcd7..this commit). The C6 battery was started on
  2a385e55 via `.claude/skills/line07/run.sh x08-w4b3c bash ~/.cache/line07/x08-w4b3c.sh` (PID
  3407859, log `~/.cache/line07/x08-w4b3c.log`, summary line `GATE f6-w4b3c ...`); not yet
  read. ruff check and ruff format --check clean before it.
- **C6 battery (read after the handback; 2a385e55, 52 min).** `GATE f6-w4b3c registry=1 records=0 matrix=0 ruff=0
  format=0 docpages=1 pytest=1 slice=0 f0=0`: pytest 7 failed, 4653 passed, 28 skipped, 1 deselected, 7 xfailed
  (3 standing + 4 of this order's, as committed); slice_e2e PASS 8/8; F0 PASS (M1 to M9 all); verify diff 0; MSG
  check PASS (482). **The failures are inherited from W4b3b, not this order:** `registry_builtin --check` (fixture
  5e03c78f..., built-in d7458d95...) and `doc_pages --check` (`docs-site/messages/refusals.md`, the new
  `reactivation_seed_unavailable` entry) fail identically on ef16d364; of the 7 pytest failures, 6 are named and fail
  identically on ef16d364 (`test_f1_discovery::test_the_generator_writes_without_building_the_process_registry`,
  `test_f1_builtin_identity` x3, `test_f8_v2_route::test_fr2_f3_r0_moves_only_by_the_efficiency_row`,
  `::test_fr2_f6_model_version_moves_only_by_the_descriptive_members`: W4b3b's catalogue entry and `model.py` in
  `COMPILER_MODULES`); the 7th is not named (the battery script prints no failure list). Next: regenerate the
  registry fixture and doc pages and register the moved digests (a W4b3b carry, its own commit).

## F6-W4b3c close-out (orchestrator, 2026-12-05): battery read; registered re-pins

- The engineer's battery at 2a385e55 (`~/.cache/line07/x08-w4b3c.log`): GATE registry=1 docpages=1 pytest=1, others 0;
  rerun with names (`~/.cache/line07/x08-w4b3c-rerun.log`): 4653 passed, 7 xfailed, **7 failed**: 5 F1 registry
  identity tests (built-in `registry_sha256` 5e03c78f -> d7458d95) and `test_f8_v2_route.py::test_fr2_f3_*`,
  `test_fr2_f6_*` (FB-04 `model_version` FSR2-4dc08514026c@ed437d6f.. -> @daca5a2a..). slice 8/8, F0 PASS.
- Cause, measured against a detached 18ef493d: F6-W4b3b's edits to `std/feed.py` and `std/machines.py` (D8 members,
  `Turbine.reseed`) moved those modules' `implementation_sha256` (`extensions_used`: feed 3ce98a60 -> ac667744,
  turbine 0026c44e -> 4895c33d) and their `unit` source rows (feed 0ec5fb8b -> 17aa5ed4, turbine 75433057 ->
  eb74a48b); descriptors unchanged. A module-bytes move by design (ADR 0065 D3); no served digest moved
  (`test_t08_w2_surface_digest` passes).
- DECISION LINE07-W4b3c-repin: `registry_builtin.py --write` (fixture `builtin-sha256.txt` d7458d95);
  `tests/test_f8_v2_route.py` registers the move (`FB04_UNIT_ROWS_BEFORE_W4B3B`, `FB04_IMPLEMENTATIONS_BEFORE_W4B3B`;
  with them restored FR2's strings hold bitwise); `docs-site/messages/refusals.md` regenerated
  (`reactivation_seed_unavailable`). Touched suites: 88 passed; registry and doc_pages checks clean; ruff clean.

## F6-W4b3d (D8 rest: Q1.A9 (a), the restart refusal, the T_seed fallback, E-F6-9 on `std.*`), 2026-12-05 (base 5a990e1d)

Brief `docs/briefs/LINE07-F6-W4b3d.md` (on main). Build lane, one engineer. Commits 9142308b (task 1), 0c0826a3
(task 2), d48545db (task 3), e4c066fd (task 4). **Task 5 (Q1.A9 (c)) not done** (context budget; see below).

- **DECISION F6-W4b3d-1 (default (i), Q1.A9 (a)).** `ProbeSplitter` (`tests/f6/probe_forms.py`): one `inlet`, an
  `outlet` port with branches O1, O2, parameter `fraction`; rows `n_1` (n_1 - f n_I), `n_2`, copy rows `h_<j>`
  (`SPL-h:<j>`), `P_<j>`; no form; D8 `copy_inlet`. O1's ĥ is never written by a label (the copy row keeps its rank):
  nothing is labelled or re-seeded, and the claim is "ĥ bitwise the inlet's, count 0". The fraction is a parameter, so
  the warm start is the root's x unchanged. Alternative: an owned fraction pinned by a specification.
- **DECISION F6-W4b3d-2 (default (ii), the detached model).** `MaterialModel.detached()`: a sibling over the same lock,
  compositions and scales with no point (shares the providers only). Q1.R6 (2)'s TP point (`<inst>#t_seed:<conn>`) and
  the `first_flowing_inlet` PH point (`<inst>#t_seed_from:<conn>`) are registered and **opened there**, also inside the
  contract: the ruling's "the hook never calls `model.open`" protects the problem's frozen openings, which a sibling
  never touches. Never compiled, `model_version` unmoved by the point; `compiler_sha256` moves by the file edit
  (762ab867... -> 465ac10b...; no test pins it; FR2, F1 identity, surface digest: 45 passed). Alternative: a
  `V2Problem` constructor argument giving a fresh `_Material` model (every call site changes). Reversible by: d48545db.
- **DECISION F6-W4b3d-3 (when the fallback runs).** No D8 entry for the port, **or** the declared seed refused
  (`DomainError`, `StatePointRefusedError`): sheet §4.8 states the latter for the turbine; applied to every kind (a
  refused `feed_spec` point refuses again at T_spec, harmless). `t_seed`: `{parameter}` its value from the compiled
  parameters; `"first_flowing_inlet"` the PH T of the first inlet (connection order) that flows and holds no label;
  `{specification}` not built (unseeded, refuses). ṁ = 0 (amounts lagging) leaves the outlet unseeded (refusal), not
  `ZeroDivisionError`. Seeds record kind `t_seed`.
- **DECISION F6-W4b3d-4 (E-F6-9's sheet check).** `scripts/zero_flow_coverage.py` renders a manifest's forms, kinds
  and `t_seed` in sheet §4.10's words (`SHEET_4_10`, `sheet_row`, `check_sheet`). Measured: `std.sink`'s manifest
  carries `t_seed: first_flowing_inlet` (`common_manifest`'s default; the schema requires the member) where the sheet
  has "—". Taken: `t_seed` renders `-` for a unit with no material outlet (no seed reads it). Alternative: give
  `std.sink` an explicit value (moves `registry_sha256`; no grammar value means "none"). Reversible by: e4c066fd.
- **C1 (Q1.A9 (a), `test_reactivation_probes.py`).** Root f = 0 converged, n_O1 bitwise +0.0, labelled {}. Warm f = 0.3:
  start bitwise the root's (reactivate seeds nothing); ĥ_O1 at the opening 2 900 000.0 bitwise the inlet's; count 0,
  every site 0 (no point; sites screen/opening/reopen/closure/residual named by a stack spy); `reopen` never called
  (form-less); 1 attempt; CONVERGED, n_O1 0.3; warm x **bitwise** the cold start's x (worst scaled diff 0.0), same
  signature.
- **C2 (restart refusal).** `ProbeMixer` with `reactivation = {}`, no `t_seed`, `test_zero_flow_swap`'s first case:
  `solve` raises `reactivation_seed_unavailable(S)` at **opening 1** (the restart; `reopen` calls: present
  {M1:inlet_dormant}, then {}), from `_reopen` -> `_reseed` -> `reopen`. W4b3b's FB-04 C4 test stays strict xfail with
  the reason: at the warm start S2 does not flow (Q1's lagging amount), so the caller releases nothing.
- **C3 (T_seed fallback).** Same case, `t_seed: first_flowing_inlet`, A at ĥ -2.4e6 J/kg (2.9e6 lies outside
  IAPWS-95's T box on `ELEMENTAL-ref-v1`: PH refused "no root in [273.16, 1273.15] K"; `mixer_flowsheet(h_a=)` added,
  default unchanged). Restart: S's label -2 400 000.0 -> seed -2 399 999.999 999 994, **bitwise** an independent
  `Ḣ(T_seed, P_S, n_S)/ṁ_S` (own PH and TP points on a detached model); count 0; CONVERGED in 2 attempts; final ĥ_S the
  seed (the energy row holds within tolerance). G6 unchanged (count 2, `turbine#isen` twice, refusal S2: ṁ_S2 = 0).
- **C4 (E-F6-9).** feed (1 port x {n}): 2 judged; sink (1 x {inlet}): 2 judged (empty block); turbine (2 x {inlet}):
  2 judged, 2 infeasible (one port dormant contradicts `mole`); **0 failures**: forms exact, blocks structurally and
  numerically regular, dormant ĥ bitwise its label, count 0 (the label targets are no point input: by P1, so check 4
  is 0 by structure here). §4.10: feed `outlet -> feed_h (label zero)`, `feed_spec`, `T_spec`; sink none, none, `-`;
  turbine `inlet -> mch_energy (label first_inlet)`, `unit_code`, `inlet T`. Mutations: feed without its form ->
  `zero_flow_form_missing(feed, feed_h)`; turbine kind `copy_inlet` -> `std.turbine: reactivation {'outlet':
  'copy_inlet'}, sheet §4.10 {'outlet': 'unit_code'}`. No `std/*.py` edit: no registry move.
- **Not done: task 5 (Q1.A9 (c)).** No v2 probe has a `phase_inactive` form with a `phase_outlet` kind on `h_mass`
  connections (`ProbeDrum` is on T-coordinate connections, form-less); building one is the next order's first step,
  then default (iii). Expectation, unmeasured: the vapour outlet's amounts lag at the restart (ṁ = 0), so the seed
  refuses as W4b3c's note says (ESCALATION F6-W4b3c-Q1).
- **C6/C7 battery (e4c066fd, 53 min; `~/.cache/line07/x08-w4b3d.log`).** `GATE f6-w4b3d registry=0 records=0
  matrix=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`: 4665 passed, 28 skipped, 1 deselected, 7 xfailed (3 F5
  standing; 4 F6 strict: `test_c2_feed_seed_clears_the_floor` F1, `test_c3_warm_root_same_as_cold` Q1,
  `test_c2_mutation_keeping_the_label_is_refused_out_of_domain` open item 4, `test_c4_an_outlet_no_kind_seeds_refuses_
  the_opening` (reason updated)); slice_e2e PASS 8/8; F0 PASS (M1 to M9); `git diff 5a990e1d -- verify/
  phase/contract.py` 0 lines; MSG check PASS (482); registry_sha256 d7458d95 unmoved; no served digest moved.
  ruff check and format clean before the battery.

## F6-W5b1 (the sheet method; F6S.A1 on `std.feed`; `std.valve`), 2026-12-05 (base ca59de2b)

Brief `docs/briefs/LINE07-F6-W5b1.md` (on main). Build lane, one engineer. Commits ba758753 (task 1), d00f32d3
(task 2), 5d65e5fe (task 3), then the valve's registration. **Stopped at the 150k context cap: task 4 (`std.splitter`,
F6S.A3, Q1.A9 (a)) and task 5's E-F6-9 part (generator cases for valve and splitter) not done** (handoff below).

- **DECISION F6-W5b1-1 (default (i), the sheet method).** `tests/f6/sheet_method.py`: X08's SYN-001 face
  (`tests/f5/x08_methods.syn001()`, §2's potentials with the shifts applied in closed form, datum ig at the double
  nearest 298.15 K) as a test-only `NativeProvider` over X08's three-component lock (ids W, H, HO standing for A, B,
  C), molar masses 0.1 kg/mol (`_SheetModel._masses`), as `routed_support.mg_ll`. ADR 0063's route composes no SYN-001
  method (finding A4-a), so composing through it needs a production change; not taken. Closed forms in `decimal` (50
  digits) with the generator's constants (R the decimal string 8.31446261815324, M the double 0.1): they reproduce
  `f6_std_seed_reference.json` (FEED-1 ĥ, HTR-T ĥ and β) within 1e-20 relative. Reversible by: ba758753.
- **DECISION F6-W5b1-2 (FEED's `h_mass` variant).** `thermal_spec: h_mass` is not built in `std/feed.py` (not in the
  edit list); the test-only `FeedH` (`test_std_feed.py`) states sheet §4.1's rows `feed_p`, `feed_h` = ĥ − ĥ_spec
  (`specific_enthalpy`), no point, no form, D8 `feed_spec`. Alternative: the structural parameter in `std/feed.py`
  (moves feed's implementation SHA and FB-04's re-pin constants).
- **DECISION F6-W5b1-3 (the valve's mole rows).** Production `std.valve` declares one `mole` row and refuses C != 1
  (`ValueError`), as `std.turbine` (DECISION S2-4): ruling S2-4 (`mole[<component>]`, F-8's work order) cannot be
  applied in `declare` (finding F6-W5b1-F3). The rows' ids live in `Valve._moles`; the tests at C = 3 subclass it
  (`SheetValve`: `mole[W]`, `mole[H]`, `mole[HO]`); every other row is the production class's.
- **DECISION F6-W5b1-4 (registration).** `std.valve` in `STD_UNITS`; `registry_builtin.py --write`: registry_sha256
  d7458d95... -> 57a2340a...; descriptors 86 -> 87; `test_f1_legacy_builtins.py` pins (count, std id set) updated.
  `std/__init__.py` gained `specific_enthalpy` in the shared dimension table (no registered digest moved by it).
- **Finding F6-W5b1-F1.** D-S6 (5) at C = 3: `verify/phase_check.py` reports every `phase_admissibility.<point>.*`
  `unsupported` ("phase_check: C = 3, split, labels ('LIQUID',): the state gives no per-phase compositions"), so any
  run with a state point at C > 1 grades `UNVERIFIED` (FEED-1: every other check passes). Strict xfail
  `test_f6s_a1_feed1_is_verified`. Owner: F5-WO2 (multicomponent verifier).
- **Finding F6-W5b1-F2.** `application/v2_compiled_run._phase_report` raises `ValueError("phase_report: stable reason
  'zero_flow'")` on a dormant point's closure: a run with a dormant `std.feed` cannot be certified. Strict xfail
  `test_f6s_a1_feed_z_certifies`.
- **Finding F6-W5b1-F3.** D1's `UnitBinding` names no carried components, so `declare` cannot list a `carried`-indexed
  row family (S2-4's `mole[<component>]`); the compiler's `_checked` compares the contribution's ids with the
  declaration's exactly. A framework change (binding or compiler), F5-WO2's F-8 work order.
- **Finding F6-W5b1-F4.** D-S6 (7) has no `std.valve` check (P_spec <= P_I, T05 §8; default (ii) keeps it a verifier
  check). **Finding F6-W5b1-F5.** The route's `_start` propagates `std.feed` and `std.turbine` only; a valve or
  splitter outlet ends `initializer:cycle`. The tests here assemble the route's problem, solve and certificate by hand
  (`sheet_method.Sheet`, `certified`), since the route also refuses C > 1.
- **C1.** Equilibrium TP points on the method vs the closed forms: liquid (300 K, P_r) rel ĥ 2.59e-16, ŝ 3.35e-16;
  vapour (420 K, 6e4 Pa) 2.51e-16, 4.24e-16; two-phase (350 K, P_r) 1.31e-15, 1.21e-15, β 0.1013687234267287 (|d|
  9e-16). K_B(360 K, P_r) = 1.0 exactly.
- **C2 (F6S.A1).** FEED-1 rows at the closed form: worst 1.63e-16 (`feed.feed_h`). Solved from ĥ = 0: CONVERGED, 1
  attempt, ĥ −298149.9999999999 (|d| 7.7e-11 <= τ_E/ṁ 2.03e-3), T 300.00000000000006 K LIQUID; UNVERIFIED by F1 only.
  `h_mass` variant: ĥ bitwise ĥ_spec (−298149.99999999994), VERIFIED. FEED-Z: ĥ +0.0, `stream_point.S1`
  `not_applicable` ZERO_FLOW, `feed#feed` evaluations 0 (spy on `_evaluate`, `_evaluate_open`), opened dormant.
  Mutations: molar ĥ |r|/term 0.90, dropped L_c 1.006, each failing exactly `feed.feed_h`.
- **C3 (F6S.A5).** VLV-1 T_O 300.08000000000004 K (|d| 4.1e-14); VLV-2 T_O 348.4998644192089 K (|d| 2.1e-14), β
  0.04298405766257268 (|d| 1.5e-16); VLV-3 T_O 420.0 K (|d| 0); ĥ_O bitwise ĥ_I in all three; each VERIFIED, 1
  attempt, every residual exactly 0.
- **Handoff (next engineer).** Task 4: `std/splitter.py` per default (iii): J = 2 on one `outlet` port (multiplicity
  2), parameter `split_fraction` r, rows `spl_n` per branch (n_O1 − r n_I, n_O2 − (1 − r) n_I, the legacy
  `SPLIT-recycle`/`SPLIT-purge`), copy rows `spl_h[<j>]`, `spl_p[<j>]` (j 1-based; port-indexed ids are declarable
  from the binding), mole rows through a `_moles`-style hook as the valve; Q1.A9 (a) as
  `test_reactivation_probes.test_q1_a9_a_*` on it. Task 5: `SHEET_4_10` rows for valve and splitter (`((),
  {"outlet": "copy_inlet"}, "-")`); `sheet_row` renders `t_seed` `inlet T` for them today (the schema has no "none"):
  render `-` when every outlet's kind is `copy_inlet` (a copy reads no T), a DECISION; generator cases on
  `sheet_method` connections (valve ports (inlet, outlet) x 1 set: expect judged 2, infeasible 2; splitter ports
  (inlet, O1, O2) x sets (r 0.3, r 0): expect judged 4, infeasible 12); one wrong-kind mutation. Then register the
  splitter (a second re-pin: `registry_builtin.py --write`, the count 87 -> 88).
- **C6/C7 battery (74c31fba, 53 min; `~/.cache/line07/x08-w5b1b.log`).** First run (594ac4ec, `x08-w5b1.log`):
  `GATE ... matrix=1 pytest=1` (3 failed): the registered valve was missing from `benchmarks/f6/coverage-matrix.json`
  and from the pinned std unit sets in `test_admission_sides.py`, `test_binding.py`; fixed in 74c31fba
  (`coverage_matrix.py --write`, 36 -> 48 triples). Second run: `GATE f6-w5b1 registry=0 records=0 matrix=0 ruff=0
  format=0 docpages=0 pytest=0 slice=0 f0=0`: 4679 passed, 28 skipped, 1 deselected, 9 xfailed (the 7 standing plus
  F6-W5b1-F1, -F2); slice_e2e PASS 8/8; F0 PASS (M1 to M9); `git diff ca59de2b -- verify/ phase/contract.py
  units_v2/ models/` 0 lines; MSG check PASS (482). registry_sha256 d7458d95 -> 57a2340a (registered, 3ec6a6eb);
  `compiler_sha256` unmoved (no `units_v2`/`compile` edit); no served digest moved (surface suites pass unchanged).

## F6-W5b1b (`std.splitter`, F6S.A3, Q1.A9 (a); E-F6-9 on valve and splitter), 2026-12-06 (base 9524c7b4)

Brief `docs/briefs/LINE07-F6-W5b1b.md` (on main). Build lane, one engineer. Commits 014668bf (task 1, with the
registration), b32a4a34 (task 2), ebd8ce6b (task 3).

- **DECISION F6-W5b1b-1 (default (i), the splitter's shape).** `std/splitter.py`: J = 2 on one `outlet` port
  (multiplicity 2, `BRANCHES`), parameter `split_fraction` (dimensionless, domain [0, 1]: no SYN-001 loop here, so
  r = 1 is not refused as the legacy unit refuses it), rows `spl_n[<j>]` (n_Oj − φ_j n_I with φ_1 = r, φ_2 = 1 − r
  formed as `models/rows.scaled_row` forms it), `spl_p[<j>]`, `spl_h[<j>]` (j 1-based, binding order); manifest rows
  `spl_n`, `spl_p`, `spl_h` indexed `port`; no form; D8 `copy_inlet` from `inlet`. Mole rows through `_moles(j)` as the
  valve's (DECISION F6-W5b1-3); the tests at C = 3 subclass it (`spl_n[<j>][<component>]`). Reversible by: 014668bf.
- **DECISION F6-W5b1b-2 (default (ii)).** `sheet_row` renders `t_seed` `-` when every material outlet's kind is
  `copy_inlet`. Consequence: the turbine wrong-kind mutation (`copy_inlet`) now names two failures (kind and
  `t_seed`); its expectation is updated in the same commit. Reversible by: ebd8ce6b.
- **DECISION F6-W5b1b-3 (starts of the copy tests).** F6S.A3's solves and Q1.A9 (a)'s root start the branches at ĥ
  0.0 (the valve tests' start), not at the probe pattern's 1e6 J/kg: see F1. Both starts are tested; the 1e6 ones are
  strict xfails naming F1.
- **Finding F6-W5b1b-F1 (bitwise copies depend on the start; design lane).** A copy row's solve ends on one Newton
  update h0 − fl(h0 − ĥ_I), which is bitwise ĥ_I only when the update rounds exactly. Measured (sheet method, ĥ_I
  −238069.99999999997; water ĥ_I −2435326.6402923698): starts 0.0 and −1e5 give 0 ulp; 1e6 and 2.9e6 give +1 ulp; 1.5
  ĥ_I gives −1 ulp; the solve stops there (CONVERGED, 1 iteration; the residual 1 ulp, far inside tolerance). So
  sheet class (B) on copies (F6S.A3, F6S.A5, Q1.A9 (a)) holds for the start, not for the method. Options: a final
  exact pass for copy rows in the contract (`phase/contract.py`, not this lane's), or (B) read as "within one ulp of
  the last update". Not chosen. Pinned: `test_f6s_a3_bitwise_from_a_start_away_from_zero`,
  `test_q1_a9_a_the_root_from_the_probes_cold_start` (strict xfail).
- **C1 (F6S.A3).** Rows at the closed form (VLV-1's n (1.2, 0.9, 0.3), r 0.3, 360 K, 1.8e5 Pa): all ten |r|/term 0.0.
  SPL-F (r 0.3, (1, 1, 1)), SPL-Z (dormant inlet), SPL-0 (r 0): CONVERGED, 1 attempt, VERIFIED at C = 3 (no state
  point, so F6-W5b1-F1 does not apply); both outlets' ĥ bitwise ĥ_I −238069.99999999997 in all three; SPL-F T_O
  360.00000000000006 K (|d| 5.7e-14); SPL-0 n_O1 +0.0; SPL-Z every n_O +0.0.
- **C2 (Q1.A9 (a)).** Production splitter, water, ĥ_I(300 K, 101325 Pa) −2435326.6402923698 J/kg: root r 0 converged
  (O1 dormant, nothing labelled); warm at r 0.3: start bitwise the root, ĥ_O1 at the opening bitwise ĥ_I;
  `LABEL_INPUTS.count` 0, sites {} (no state point); `reopen` never called; attempts warm 1, cold 1; signature the cold
  start's; worst scaled difference 0.0 (state bitwise the cold start's).
- **C3 (E-F6-9).** valve judged 2, infeasible 2; splitter judged 4, infeasible 12 (reachable: none and all dormant at
  r 0.3; O1 and all dormant at r 0; a flowing branch whose share is 0 carries 0.5 mol/s, unreachable by its mole row);
  0 failures. §4.10 rows: feed (('outlet -> feed_h (label zero)',), {'outlet': 'feed_spec'}, 'T_spec'); sink ((), {},
  '-'); turbine (('inlet -> mch_energy (label first_inlet)',), {'outlet': 'unit_code'}, 'inlet T'); valve and
  splitter ((), {'outlet': 'copy_inlet'}, '-'); `check_sheet` []. Mutation (splitter outlet `unit_code`): "std.splitter:
  reactivation {'outlet': 'unit_code'}, sheet §4.10 {'outlet': 'copy_inlet'}" and "std.splitter: t_seed 'inlet T',
  sheet §4.10 '-'".
- **C4 / registration.** registry_sha256 57a2340a -> fd4ae7db (88 descriptors; `std.json` 5 unit models); coverage
  matrix 48 -> 60 triples (25 admitted, 35 refused); pins: `test_f1_legacy_builtins.py` (count, std set),
  `test_binding.py`, `test_admission_sides.py` (set, 5 x methods). No `units_v2`/`compile` edit: `compiler_sha256`
  unmoved; `tests/test_f8_v2_route.py` passed unchanged (no `_BEFORE_W5B1B` constant needed).
- **C5 battery (83b93aab, 53.5 min; `~/.cache/line07/x08-w5b1b2.log`).** Before it: `ruff check .`, `ruff format
  --check .` clean, `coverage_matrix.py --check` clean (60), `pytest -q tests/f6` 284 passed, 8 xfailed. `GATE f6-w5b1b
  registry=0 records=0 matrix=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`: 4687 passed, 28 skipped, 1
  deselected, 11 xfailed (W5b1's 9 plus F6-W5b1b-F1's two); slice_e2e PASS 8/8; F0 PASS (M1 to M9); C4 diff 0 lines;
  MSG check PASS (482).

## F6-W5b1c (the v2-compiled run route at C > 1 for unrouted units; F6-W5b1-F1, F2, F5), 2026-12-06 (base a5d7770e)

Brief `docs/briefs/LINE07-F6-W5b1c.md`. Build lane, one engineer. Commits 7133d743 (task 1, F1), 3a6076cb (task 2,
F2), dc81fa55 (task 3, F5).

- **DECISION F6-W5b1c-1 (the sheet face's component names).** `verify/phase_check._many` matches the face's
  components with the method's by name; `x08_methods.syn001()` names them A, B, C while the sheet lock's ids are W, H,
  HO, so every FEED-1 phase check was `unsupported` ("the face's components ('A', 'B', 'C') are not the method's")
  once F1's compositions were fed. `sheet_method._syn001(ids)`: `syn001()`'s constants on the lock's ids (the face
  reads no name). Numerics unchanged: W5b1's and W5b1b's bitwise pins pass unchanged. Reversible by: 7133d743's
  `sheet_method.py` hunk.
- **F1 (task 1).** `verify/v2_certificate.py`'s `PhasePoint` call passes the verifier opening's
  `PointEvaluation.phase_amounts` (every active slot's n_p,i, signature order, the point's component order) as
  `compositions`; read at C > 1 only (C = 1 runs unaffected). For a `split` point it holds the flash's per-slot
  amounts (FEED 350 K: VAPOR (0.20154, 0.07810, 0.02447), LIQUID (0.79846, 0.92190, 0.97553)).
- **DECISION F6-W5b1c-3 (a dormant point in the phase report).** `_phase_report` gives a point its last opening found
  dormant no entry (ADR 0065 D6: null in reports, `zero_flow`; D7's `phase_stability` vocabulary has no word for it, so
  no status is invented). Alternative: an entry with a new reason (a D7 vocabulary change). Reversible by: 3a6076cb.
- **DECISION F6-W5b1c-4 (the certificate's row tolerances).** FEED-Z's solve ends with `feed.feed_h` swapped for
  `feed.h_label` (D7); the evidence carried the swapped dicts while the fresh compile checks the declared rows
  (`KeyError: 'feed.feed_h'` in `compiled_checks`). The evidence now carries `V2Problem.declared_tolerance` /
  `declared_nominal` (the same dict objects when no form is open, so no run without an open form moves). Route and
  hand path (`sheet_method.certified`) alike. Reversible by: 3a6076cb.
- **Finding F6-W5b1c-F1 (STOP, design lane).** With F2 fixed FEED-Z certifies with every check `pass` or
  `not_applicable` but `phase_admissibility.feed#feed` `unsupported` ("no phase_report entry"), so it grades
  `UNVERIFIED`. D6 says a dormant point's checks are `not_applicable(ZERO_FLOW)`; the certificate has no such dispatch
  (and `phase_check` at zero support refuses `unsupported`). Making it `not_applicable` is a change to what the
  certificate checks, a stop by the brief. Proposed: in `v2_certificate`'s points loop, a point whose amounts are all
  exactly `+0.0` (sheet C4, `material/model.py` 1205's test) records `dormant(id="phase_admissibility.<point>")` and
  opens nothing. Strict xfail `test_f6s_a1_feed_z_certifies` (reason F6-W5b1c-F1).
- **DECISION F6-W5b1c-5 (the C > 1 refusal).** `_topology` no longer refuses every revision carrying more than one
  component. At C > 1 a unit whose declaration names a routed outlet (W5b-5), or whose `contribute` raises
  `ValueError` (the production `std.turbine`, `std.valve`, `std.splitter`: one `mole` row, DECISION S2-4), is refused
  `construct_unavailable(flash:multicomponent, F5-WO2)`, once per run (the same code as DECISION F8-SL18e-7, so FB-04 +
  N2 and `slice_e2e` "two-component feed" keep their pin). At C = 1 a `ValueError` still propagates. Alternative: a
  per-model allow-list. Reversible by: dc81fa55's `_topology` hunk.
- **DECISION F6-W5b1c-6 (default (i), the start).** `_start`: a unit whose every outlet port is D8 `copy_inlet` seeds
  each connection on that port with its inlet port's first connection's state (amounts, ĥ, P). No production unit
  has an `initialize` hook that seeds an outlet (feed and turbine seed owned variables only), so the hook part of
  default (i) adds nothing. Units that reach the route's start after this order: `std.feed`, `std.turbine` (as
  before), `std.valve`, `std.splitter` (copy rule), `std.sink` (no outlet); any other unit's outlets stay unseeded
  (`initializer:cycle` downstream). Reversible by: dc81fa55's `_start` hunk.
- **DECISION F6-W5b1c-7 (VLV-2 as a revision).** A v2 material connection needs a port at both ends (schema
  `port_endpoint`), so VLV-2's inlet is a `std.feed` at (360 K, 1.8e5 Pa) (W5b1 pinned the inlet's n, ĥ, P). The route's
  material and layout facts are the sheet's (`_material`, `_facts` patched; ADR 0063 composes no SYN-001 method), and
  the valve is W5b1's `SheetValve` through a patched `_builder` (`tests/f6/test_route_c3.py`).
- **C1.** FEED-1 `VERIFIED`; phase checks signature pass, amounts pass (0.0), balance pass (0.0 <= 3.1e-8),
  equilibrium `not_applicable` ONE_PHASE, spec `not_applicable` TP_POINT, stability pass (stable). Two-phase FEED
  (350 K, P_r) `VERIFIED`, equilibrium −4.4e-16 (tol 1e-10). Negative controls (δ 1e-3 mol/s in the verifier's
  per-phase compositions): `swap` fails exactly `equilibrium` (0.0427); `drop` fails `balance` (−1.0e-3, tol 3.1e-8) and
  `equilibrium` (−8.8e-4); each run `FAILED`.
- **C2.** FEED-Z: ĥ +0.0; certificate `UNVERIFIED`, every row pass or `not_applicable` but the dormant point's phase
  row (F6-W5b1c-F1); evaluations past the dormant shortcut 0 (solve and certificate). MISS on "VERIFIED" (the stop).
- **C3.** FEED-1 through the route: CONVERGED, 1 attempt, `VERIFIED`, ĥ −298149.9999999999, T 300.0 LIQUID; bitwise
  the hand path's from the route's seed. From W5b1's cold start (ĥ0 = 0) ĥ bitwise, T 300.00000000000006 (1 ulp):
  that Newton step leaves n[HO] at 0.9999999999999997 against its pin 1.0; the route starts on the pins. VLV-2 through
  the route: `VERIFIED`, ĥ_O −238069.99999999997, T_O 348.4998644192089 (VAPOR, LIQUID), bitwise the hand-assembled
  feed + valve + sink and bitwise W5b1's pinned-inlet VLV-2 (|d| 0 in both). A routed valve and the production valve at
  C = 3: refused `construct_unavailable(flash:multicomponent, F5-WO2)`.
- **C4.** `git diff a5d7770e -- verify/phase_check.py phase/ units_v2/ std/ models/`: 0 lines. `compiler_sha256`
  465ac10b… unmoved (measured at a5d7770e and at dc81fa55).
- **C5 battery (da97e580, 54.4 min; `~/.cache/line07/x08-w5b1c.log`).** Before it: `ruff check .`, `ruff format
  --check .` clean; `pytest -q tests/f5 tests/f6` 491 passed, 10 xfailed. `GATE f6-w5b1c registry=0 records=0 matrix=0
  ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`: 4696 passed, 28 skipped, 1 deselected, 10 xfailed (W5b1b's 11
  less F6-W5b1-F1's and F6-W5b1-F2's, plus F6-W5b1c-F1's); slice_e2e PASS 8/8; F0 PASS (M1 to M9); C4 diff 0 lines;
  `compiler_sha256` 465ac10b… unmoved; no served digest moved (surface suites pass unchanged); MSG check PASS (482).

## F6-W5b2 (the dormant point's certificate row; `std.mixer`; `std.heater` duty mode), 2026-12-06 (base e37ffc18)

Brief `docs/briefs/LINE07-F6-W5b2.md`. Build lane, one engineer. Commits 215c8ab6 (task 1), e82c2e07 (task 2, mixer),
3e4a3e2b (task 3, heater), fc6590c3 (task 4, E-F6-9).

- **DECISION F6-W5b2-1 (default (i), the dormant row).** `v2_certificate._Verifier.point_checks`: a point whose
  amounts in `x` are all `== 0.0` (signed zero normalised, as `material/model._dormant` and `stream_point` test it)
  records `dormant(phase_admissibility.<point>)` (`not_applicable`, `ZERO_FLOW`) before any opening, and its check (7)
  label set is `()` (a dormant turbine inlet holds no LIQUID). Ruling LINE07-W5b1c-F1 as written. Reversible by:
  215c8ab6.
- **Finding F6-W5b2-F1 (STOP, design lane): FEED-Z is still `UNVERIFIED`, held by check (8).** With the row
  `not_applicable`, every FEED-Z check is `pass` or `not_applicable`; the one limitation is `rank_limitation`
  `RANK_DEFICIENT`. Check (8) screens the fresh compile's **declared** rows (DECISION F6-W5b1c-4), where the dormant
  `feed.feed_h` (ṁ ĥ − Ḣ) has a zero ĥ column; the solve's swapped label row `feed.h_label` is never screened. Every
  dormant case with a form (feed, mixer, heater, turbine) grades the same way. Proposed: check (8) screens the fresh
  Jacobian with the forms the verifier's own state selects (D7: trigger read from `x`), each swapped row replaced by its
  label row as `V2Problem.open_forms` does, the swapped row's residual still checked (ADR 0012 D4 (c)). A change to
  what the certificate checks, so not taken. `test_f6s_a1_feed_z_certifies` strict xfail on it;
  `test_f6s_a1_feed_z_dormant_row` pins the rest.
- **DECISION F6-W5b2-2 (the mixer's port).** `inlet` multiplicity `"many"` (the legacy `syn001.adiabatic_mixer`'s
  value, schema-valid); rows summed in binding order; production `mole` (DECISION S2-4), the C = 3 test class
  `mole[<c>]`. Reversible by: e82c2e07.
- **DECISION F6-W5b2-3 (the mixer's pressure row) and finding F6-W5b2-F2 (design lane).** Sheet §4.3 / C1 say "pressure
  rows verbatim"; the T-form `TM-pressure:<k>` is P_k − P_O for **every** inlet k. In the simultaneous v2 system each
  inlet P is fixed upstream, so K rows over-determine P_O (E-F6-9's block would not be square). Built: one row
  `mix_p` = P_1 − P_O (the first inlet in connection order). Consequence: unequal flowing inlet pressures are not refused
  (the legacy units refuse them, ADR 0001 D4.5); no check of the certificate sees them. Needs a ruling: a verifier check
  (P_k = P_O for every flowing k) or a typed refusal at the opening. Reversible by: e82c2e07's `mix_p`.
- **DECISION F6-W5b2-4 (the mole-weighted mutation).** The sheet method has M_c = 0.1 for every component, so the mole
  and mass weights of the inlets coincide; the mutation is the molar mean Σ N_k (M ĥ_k) / Σ N_k (J/mol, as F6S.A1's
  "molar" mutation): `mix_energy` fails at 9.0 (|r|/max term). The permuted index (inlet ĥ swapped between flows) fails
  it at 4.5e-2. A mass-vs-mole weighting difference proper needs distinct M_c (not in the sheet).
- **DECISION F6-W5b2-5 (`t_seed` in §4.10's words).** Heater `t_seed` `{specification: true}` (the D2 grammar; the
  fixture `heater-energy-forms.json`'s), rendered `T_spec`; not built in `units_v2.reactivation` (its duty-mode
  `unit_code` seed reads no point). Mixer `first_flowing_inlet` (the schema requires one), rendered `-` by a new rule:
  a unit without state points whose every outlet has a declared seed never takes the fallback. The splitter wrong-kind
  mutation now names the kind alone (its `t_seed` line went). Reversible by: fc6590c3's `sheet_row` hunk.
- **DECISION F6-W5b2-6 (route vs hand-assembled).** Every C2/C3 case is hand-assembled (`sheet_method.Sheet`,
  `certified`): the heater's duty is an `{energy}` target (F6-WO7; route case waits for it); the production mixer at
  C = 3 is refused by the route (`construct_unavailable(flash:multicomponent, F5-WO2)`, DECISION F6-W5b1c-5) and a
  mixer `_start` plus a patched `_builder` (VLV-2's way) was not built (budget). `application/` untouched.
- **DECISION F6-W5b2-7 (reseed at a dormant inlet).** Sheet C6: a quotient only of a flowing ṁ. Mixer and heater
  `reseed` return the form's label (ĥ_1, ĥ_I) when no inlet flows: reached at a start whose outlet is seeded flowing
  while every inlet is dormant (the all-dormant cases from ĥ_O 1e6 hit ZeroDivisionError before). Reversible by:
  e82c2e07 / 3e4a3e2b `reseed`.
- **C1.** FEED-Z: `phase_admissibility.feed#feed` `not_applicable` ZERO_FLOW; other checks all pass/`not_applicable`;
  0 evaluations (solve and certificate); grade `UNVERIFIED` (F6-W5b2-F1): MISS on "VERIFIED". 1e-300 control:
  `phase_admissibility.feed#feed` `unsupported` "no phase_report entry", not the dormant path.
- **C2 (F6S.A2).** MIX-R rows ≤ 1.25e-16. Closed ĥ_O (decimal) −291899.999999999941…, the double −291899.99999999996
  as registered. MIX-1 `VERIFIED`, ĥ_O −291900.0 (|d| 4.0e-11, (S) bound 2.0e-3), T_O 310.0. MIX-Z `VERIFIED`, ĥ_O
  bitwise ĥ_1 (rel 0), T_O 300.0. All dormant (from ĥ_O 1e6): ĥ_O bitwise ĥ_1, labelled {O~h}. Mutations fail
  `mix_energy` alone (above).
- **C3 (F6S.A4 duty).** HTR-R ≤ 2.2e-16. HTR-Q `VERIFIED`, T_O 350.0, β 0.10136872342672753 (|d| 2.3e-16), ĥ_O
  −220690.4986897685 (|d| 3.7e-11, bound 4.0e-3), (VAPOR, LIQUID). HTR-L6000/L3000/L0 `VERIFIED` LIQUID, T_O
  320.00000000000006 / 310.0 / 299.99999999999994. Dormant, Q 0: ĥ_O bitwise ĥ_I, labelled {O~h}; Q 23237.85…:
  `SPECIFICATION_CONFLICT` `zero_flow_conflict(heater.htr_energy)`. Dropped latent: T_O 377.4595 K. All hand-assembled.
- **C4 (E-F6-9).** mixer 4 judged / 4 infeasible, heater 4 / 4 (sets duty 0, duty 1000), 0 failures; §4.10's seven rows
  match (heater in duty mode; its C5 X-form swap is W5b-2b's). Formless mixer: `zero_flow_form_missing(mixer,
  mix_energy)`.
- **C5.** `git diff e37ffc18 -- verify/phase_check.py phase/ units_v2/ models/ application/`: 0 lines; the
  `v2_certificate.py` diff is 215c8ab6 alone (+16). `registry_sha256` fd4ae7db → 296b6990 (mixer) → 432d3220 (heater),
  90 descriptors; coverage matrix 60 → 72 → 84 triples; `compiler_sha256` 465ac10b… unmoved.
- **C6 battery (7233247a, 54.6 min; `~/.cache/line07/x08-w5b2.log`).** Before it (`x08-w5b2-pre.log`): `ruff check .`,
  `ruff format --check .`, `coverage_matrix.py --check` clean; `pytest tests/f5 tests/f6` + surface suites 3054 passed,
  28 skipped, 10 xfailed. `GATE f6-w5b2 registry=0 records=0 matrix=0 ruff=0 format=0 docpages=0 pytest=0 slice=0
  f0=0`: 4714 passed, 28 skipped, 1 deselected, 10 xfailed (W5b1c's 10 less F6-W5b1c-F1's, plus F6-W5b2-F1's);
  slice_e2e PASS 8/8; F0 PASS (M1 to M9); C5 diff 0 lines; `compiler_sha256` 465ac10b… unmoved; surface suites pass
  unchanged (no served digest moved); MSG check PASS (482).

## F6-W5b2b (sheet C3/C5: `{derived}` specifications; `std.heater` T and quality modes), 2026-12-06 (base 8caaf801)

Brief `docs/briefs/LINE07-F6-W5b2b.md`. Build lane, one engineer. Commits 03d8db6e (task 1), 93df2d34 (task 2),
dbd484af (task 3), 5fe9b0d3 (task 4). Point requests and forms for C3 live in `units_v2/compile.py` (`_derived`).

- **DECISION F6-W5b2b-1 (derived ids, kinds, the X input).** `{derived: T}` (kind `temperature`) and
  `{derived: vapor_fraction}` (β, molar; kind `dimensionless`, the legacy heater's `outlet_vapor_fraction`) are
  lowered (`binding.DERIVED`); ŝ, v and a `component`/`phase`-qualified target stay
  `construct_unavailable(derived:<id>, F6-WO5)`; a wrong kind is `quantity_kind_mismatch(<S>)` (the refusal test's
  `vapor_fraction`-with-`pressure` case now says so). The X input is the variable `<S>~x[X]`, not the reserved
  `<S>~x`: `VariableId` refuses `x` without an index and `tests/f6/test_vid_unit_fields.py` pins `U1~x` invalid
  (a grammar change is a frozen-interface change). An instance sharing S's id that owns `x[X]` is refused
  `construct_unavailable(derived_input:<S>~x[X], F6-WO5)`. Reversible by: 03d8db6e.
- **DECISION F6-W5b2b-2 (default (i), the compile).** `<S>#spec` = `<S>~x[X]` − `<S>~p` (D4's row on the X input);
  the XP point `<S>#xp` (equilibrium, the method's candidates, no declared phase; `opening` not read); the X-form row
  `<S>#xform` = ṁ_S ĥ_S − Σ_p n_p h_p (`amount_weighted` only, origin `specification#derived`, kind `heat_rate`);
  order `<S>#spec`, `<S>#xform`; the X input after the units' owned variables. C5: the X-form row pins S's `h` in
  `forms.label_rows`' `pins`. `CompiledUnitsV2.derived` gives each XP point's D2 spec (the verifier's evidence reads
  it in `sheet_method.certified`). Reversible by: 03d8db6e.
- **DECISION F6-W5b2b-3 (default (ii), degeneracy).** `MaterialModel.state_point(..., degenerate=<Coded>)` (an
  equilibrium TP point only); `open` raises it as `StatePointRefusedError` where the support is one component and
  the flash's scalar stability test gives `tm_min == 0.0` exactly (the inactive candidate exactly as stable: pure B
  at 360 K, 1e5 Pa). Exact zero, not τ_tm = 1e-8 (which would refuse T within ~4e-7 K of T_sat, where the state is
  fixed). ADR 0062 D10 calls it "ADR-F4's opening check", hence `material/`, outside the brief's edit list (the
  only route to the opening: `phase/contract` calls `model.open`). Catalogue: `specification_degenerate` (refusal,
  input; MSG check 483 entries). Reversible by: 93df2d34.
- **DECISION F6-W5b2b-4 (`std/heater.py` unchanged).** The modes are framework specifications; a docstring edit
  moves `registry_sha256` (heater.py is in its implementation set), so the module docstring's pointer ("T and quality
  modes ... are F6-W5b2b's") stays; registry unmoved (432d3220).
- **DECISION F6-W5b2b-5 (reseed).** Sheet §4.5's X-form `unit_code` seed (Ḣ^XP(n_O, X_spec, P_O)/ṁ_O) is not built:
  `OpeningView.point` evaluates the unit's own points, not a specification's. The heater re-seeds ĥ_I + Q/ṁ_I in
  every mode; no acceptance case reactivates in T mode.
- **Finding F6-W5b2b-F1 (STOP, design lane): no βP point.** `phase/` and `material/` solve TP, PH and PS only
  (`SPECS`, `spec_form`); the quality mode's XP point is a βP flash (fixed vapour fraction, T solved), a new numeric in
  `phase/` (read only). Built: compile refuses `construct_unavailable(state_point_spec:vapor_fraction/P, F5-WO1)`.
  C2's quality half and C3's quality half are MISS; `test_f6s_a4_quality_b25` strict xfail on it.
- **Finding F6-W5b2b-F2 (route).** F2's `revision_v2/validate.py` refuses every `{derived}` target
  (`construct_unavailable(derived:<id>, F4)`); the route's `_Topology.kinds` and `_declared_spec` do not know the X
  input or the XP point; `run_v2_compiled` does not catch `StatePointRefusedError` from an opening. Every C3 case is
  hand-assembled (`sheet_method`, with the X input's kind and `compiled.derived` added there).
- **Finding F6-W5b2b-F3 (pre-existing): a label at a form present from the start is a Newton step, not a copy.** From
  ĥ_O = 1e6 at a dormant inlet, ĥ_O ends −298150.0 against ĥ_I −298149.99999999994 (one ulp), in duty mode too
  (W5b2's duty test starts flowing, n_O = 0.5). From upstream propagation's start (ĥ_O = ĥ_I) it is bitwise.
  Strict xfail `test_f6s_a4_c5_dormant_from_a_far_start_is_bitwise`.
- **Finding F6-W5b2b-F4 (verifier, not this order's).** Pure B at 359 K (the degeneracy control) solves (ĥ_O
  −239149.99999999997, the closed form's within τ_E/ṁ) but grades `UNVERIFIED`: the verifier's phase check at a
  one-component support of the C = 3 sheet method refuses `lnphi_H not served by a native composition` (checks
  `phase_admissibility.htr_out#xp.{equilibrium,spec,stability}` `unsupported`).
- **C1 (HTR-T), hand-assembled.** X-form row at the closed form |r|/max|term| 1.3e-15, `htr_energy` 2.2e-16 (R).
  Solve `VERIFIED`: ĥ_O −220690.4986897681 (|d| 3.4e-10, bound 4.0e-3), Q 23237.850393069544 W (|d| 9.5e-11, bound
  1.2e-3), T_O 350.0, β 0.10136872342672884 (|d| 1.1e-15), XP vapour amounts (0.2015374298478556,
  0.07809825365168556, 0.024470486780644975) (|d| ≤ 2.6e-16 ... 1.8e-15).
- **C2.** Pure B, T_spec 360 K: `StatePointRefusedError` `specification_degenerate(htr_out)` at the XP point's first
  opening. Quality β = 0.25: MISS (F1), refused typed at compile.
- **C3 (C5).** T mode, dormant inlet (propagated start): `heater_dormant` swaps `htr_out#xform` →
  (`not_applicable`, `zero_flow`), `htr_energy` stays; ĥ_O bitwise ĥ_I (−298149.99999999994); Q bitwise +0.0;
  `swapped_rows` empty. Certificate `UNVERIFIED`: `phase_admissibility.htr_out#xp` `not_applicable` ZERO_FLOW, every
  other check pass/`not_applicable`, the one limitation `rank_limitation` RANK_DEFICIENT (check (8), F6-W5b2-F1
  only); strict xfail. Quality mode: MISS (F1).
- **C4 (E-F6-9).** Heater sets duty 0, duty 1000, T 300, T 450 (probe water, 2e5 Pa): judged 8, infeasible 8, 0
  failures; mixer 4/4 unchanged. §4.10's heater row in full: the dormant inlet swaps `heater.htr_energy` (tested) in
  duty mode and `htr_out#xform` (`not_applicable`) in T mode. Mutation (X-form row left at dormancy, `htr_energy`
  swapped): `zero_flow_form_missing(heater, htr_out#xform)` at both T sets. The generator's block now holds
  `#xform` rows, and names the rows with a numerical +0.0 coefficient when no block row reads the dead column.
- **C5.** `compiler_sha256` 465ac10b… → 23da8a52d163c311… (compile.py and material/model.py, both in
  `COMPILER_MODULES`; no test pins it). Served digest: the message catalogue's sha256 ec03a625… → 8fa312da… (the new
  `specification_degenerate`), re-pinned in the two `application_results/message_entry` fixtures (5cae857f, as
  F6-WO2-4); the surface-digest suite passes unchanged; `registry_sha256` 432d3220 unmoved. `git diff 8caaf801 --
  verify/ phase/ models/`: 0 lines. F0 PASS. `tests/test_f8_fr1.py`'s refused derived kind is now `s_mass` (0c2d4e12).
- **C6.** f5+f6 before the battery: 528 passed, 13 xfailed. Battery 1 (`x08-w5b2b.log`): docpages=1 (refusals page
  not regenerated), pytest 2 failed (the catalogue fixture; F8 parity, found in run 2). Battery 2: pytest 1 failed
  (F8 parity). Battery 3 (`~/.cache/line07/x08-w5b2b-3.log`, 0c2d4e12, 55.4 min): `GATE f6-w5b2b registry=0 records=0
  matrix=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; 4733 passed, 28 skipped, 1 deselected, 13 xfailed (W5b2's
  10 + F6-W5b2b-F1, F3, and F6-W5b2-F1 on the T-mode dormant case); slice_e2e PASS 8/8; F0 PASS (M1 to M9); MSG check
  PASS (483).

## F6-CERT1 (ruling LINE07-F6-cert, CERT-1: the v2 certificate at zero-flow forms), 2026-12-06 (base 772b0de5)

Spec: `docs/derivations/F6-certificate-forms-ruling.md` (on main) §2, §4 R1, R2, R4 to R7, R9, §5, §7 CF-1 to CF-8,
§8 O1 to O5 as written. `verify/v2_certificate.py`: `_dormant` (check (5) switched to it), R2's selection from `x`
(`_Verifier.select`), R7's agreement checks after check (2) (`form_checks`), R4's swapped-row checks
(`_swapped_check`), R5's label rows, R6's opened Jacobian (`_opened`, `_label_entries`, the run's COO construction)
and row scaling; `FreshCompile.triggers`, `V2Evidence.{claimed,label_tolerance,label_nominal}` (all required).
`application/v2_compiled_run.py`: `_claimed`, `_label_scales`, the closure's `triggers` (§5 only).
`tests/f6/sheet_method.py`: `evidence()` split out of `certified()`, the same three items.

- **DECISION F6-CERT1-1.** R7's undeclared-coordinate check reads `zero_flow_form` claims only; `phase_routing`
  claims (and every routing check) are CERT-2's. Alternative: judge undeclared routing claims now. Reversible by:
  CERT-2 widening `form_checks`' filter.
- **DECISION F6-CERT1-2.** An undetermined selection (R2: the `phase_inactive` point's fresh opening refused) writes
  its R7 check `unsupported(selection_undetermined)` whatever the claim; check (8) is then
  `_unscreened("selection_undetermined")`, ahead of `label_row_unscaled` when both hold. No `std.*` unit declares such
  a trigger (O1), so nothing exercises it. Reversible by: one condition in `form_checks`.
- **DECISION F6-CERT1-3.** The undeclared claim's check id is `phase_admissibility.<instance>.zero_flow_form.<form>`
  (the subject split at the first `:`), `evaluated` at value 1.0, tolerance 0.0, reason `undeclared_coordinate`.
- **DECISION F6-CERT1-4.** CF-2's FB-04 at feed amount 0.0 runs through the route under the sheet's `RUN_POLICY`
  (F6-compiled-v1 plus the `specific_enthalpy` residual tolerance), because F6-compiled-v1 refuses (finding F2).
- **Reading.** The ruling's "REGULAR" is the screen's passing status `NO_RANK_LOSS_DETECTED`.
- **Finding F6-CERT1-F1 (design lane; CF-3).** At the dormant heater with Q_spec = 23 237.850 393 069 45 W the
  certificate is `FAILED` with `residual.heater.htr_energy` (value bitwise +Q_spec, reason
  `zero_flow_conflict(heater.htr_energy)`) the only failing residual, and the label row passes, but check (4) fails
  too: `energy_balance.heater` and `energy_balance.overall` (Q into no flow). CF-3's "exactly {htr_energy}" overlooked
  check (4), and its mutation ("a verifier that skips swapped rows does not grade FAILED") cannot hold while check (4)
  stands: the mutated verifier grades `FAILED` on the two balances alone. The test asserts the measured set and judges
  the mutation by `htr_energy` leaving the failing set. Not relaxed; CF-3 as written is a MISS for the orchestrator to
  judge; the criterion needs amending.
- **Finding F6-CERT1-F2 (outside the certificate).** FB-04 at feed amount 0.0 under F6-compiled-v1 raises
  `PolicyScalesError` ("no residual tolerance for kind 'specific_enthalpy'") from `V2Problem.open_forms` during the
  solve: any route run whose solve opens a label row refuses under the shipped compiled policy (cf. F6-W4b1-F2). Strict
  xfail `test_cf2_fb04_at_zero_feed_under_f6_compiled_v1`.
- **CF-1..CF-7 (measured, `tests/f6/test_v2_certificate_forms.py -s`).** CF-1 FEED-Z `VERIFIED`; `feed_h`, `h_label`
  (τ 1.001e-06) and the form check pass at 0.0, ĥ bitwise +0.0; regularity `NO_RANK_LOSS_DETECTED`, rcond_1 1.0, no
  check near threshold. CF-2 all-dormant mixer, dormant heater (Q = 0), FB-04 zero feed (route, `RUN_POLICY`; feed and
  turbine forms claimed and selected): `VERIFIED`, every label row bitwise 0.0. CF-3 see F1. CF-4 FEED-Z ĥ = 1e3 τ:
  `FAILED` {`residual.feed.h_label`}; at base 772b0de5 the same state grades `UNVERIFIED`, no failing check,
  `RANK_DEFICIENT`. Mixer ĥ_O = ĥ_1 + 1e3 τ: {`residual.mixer.h_label`}; + 0.5 τ: `VERIFIED`. CF-5 N2 {form check},
  `selection_mismatch(run=present, state=absent)`; N3 {form check, `residual.feed.h_label`},
  `selection_mismatch(run=unclaimed, state=present)`; a claim-replaying verifier: `UNVERIFIED`. CF-6 `htr_out#xform`
  `not_applicable` `ZERO_FLOW`, `htr_energy` 0.0, label 0.0, `VERIFIED`. CF-7 opened residual and CSC (data, indices,
  indptr) bitwise `V2Problem.residual/jacobian` and selections equal `zero_flow_form` at FEED-Z, mixer, heater, FB-04
  zero; N5 on the five vectors agrees with `forms.port_dormant` and `material.model._dormant`; N6 both mutations
  `UNVERIFIED` `RANK_DEFICIENT`.
- **CF-8.** Canonical-JSON SHA-256 of every certificate `certify` produced in `tests/f5 tests/f6`, base vs after (a
  pytest plugin wrapping `certify`): 34 test ids at base, 33 equal (39 certificates), among them FEED-1 (af8791f5…,
  route 94e96bf2…), FEED 350 K (d42bd504…), VLV-2 (4712dd6b…, route e69da0ad…), FB-04 S-2 (00c91572…), MIX-1
  (9f563c22…), MIX-Z (7d66304d…), HTR-Q (f7ac988c…), HTR-L6000/L3000/L0 (eb24bc65…, 339921f7…, c449035c…). The one
  move is `test_f6s_a1_feed_z_negative_control_takes_no_dormant_path` (689ca161… → 62863ec3…): the run claims
  `feed_dormant` present, the 1e-300 state selects absent, so R7 adds `selection_mismatch(run=present, state=absent)`
  (outside §2's identity premise; the test's `!= VERIFIED` holds). `compiler_sha256` 23da8a52d163c311… at base and
  after (the ruling's 465ac10b… predates W5b-2b's C5 move). `git diff 772b0de5 -- src/openflowsheet/{units_v2,phase,
  material,std,models}/`: 0 lines. f5+f6: base 528 passed, 13 xfailed; after 552 passed, 12 xfailed (lifted:
  `test_f6s_a1_feed_z_certifies`, `test_f6s_a4_c5_dormant_t_mode_certifies`; added: F2's).
- **DECISION F6-CERT1-5.** MSG-G2's scan finds the f-string heads `selection_mismatch(` and
  `label_tolerance_missing(`: both go to `catalogue/scan-allow.yaml` as certificate check-reason labels, not to the
  catalogue (`scan-allow.yaml` is outside the catalogue's digest, so no served digest moves; an entry would move
  8fa312da…). Alternative: two stub entries and a re-pin. Reversible by: moving the two lines into `refusals.yaml`.
  Commit 36c6f626.
- **Battery** (`~/.cache/line07/x08-cert1.log`, b3881cca, 56.2 min): `GATE f6-cert1 registry=0 records=0 matrix=0
  ruff=0 format=0 docpages=0 pytest=1 slice=0 f0=0`; 3 failed (MSG-G2 on `selection_mismatch`:
  `test_msg_coverage` G2, F1 E-F1-10, F3 E-F3-11), 4754 passed, 28 skipped, 1 deselected, 12 xfailed; slice_e2e PASS
  8/8; F0 PASS (M1 to M9); CF-8 diff 0 lines; `compiler_sha256` 23da8a52…. After F6-CERT1-5: MSG check PASS (483),
  the three tests and `test_t08_w2_surface_digest.py` (20) pass, `doc_pages --check` up to date.

## F6-W5b3 (`std.pump`, `std.compressor`; F6S.A7, A8, A9, A11), 2026-12-06 (base ac80496e)

Brief `docs/briefs/LINE07-F6-W5b3.md`. Build lane, one engineer. Commits 88d774ea (task 1), 1698b1d9 (task 2),
7ac4a908 (task 3), caeab7a4 (task 4), 27113dac (task 5).

- **DECISION F6-W5b3-1 (one class).** `std/machines.py`: `Machine` holds sheet §4.8's rows, `reseed`, `initialize`;
  `Turbine`, `Compressor`, `Pump` name model id, manifest, descriptor and `expander` (the side of η). The C > 1 guard
  is the heater's (`len(into.amounts) != len(names)`, `_moles` one `mole`), so `tests/test_f8_fr1.py`'s F-8 AST probe
  now reads `Machine.contribute` and `Machine._moles` (premise unchanged: the turbine refuses C > 1). Turbine bitwise:
  FB-04 through the route, x, residual and Jacobian (data, indices, indptr) identical to base; the certificate document
  identical but `model_version` (the module's bytes; `test_f8_v2_route`'s restore pattern holds). `TURBINE_DESCRIPTOR`
  identical. Alternative: three classes. Reversible by: 88d774ea.
- **DECISION F6-W5b3-2 (default (i)).** `incompressible`: η W − (P_O − P_I) V̇, V̇ = Σ_p `in.amount_weighted("v", p)`
  (`x[out.P]`, not p_spec); `in` requests `v` only; no `isen`, no `isen_s`, no `tie_isen_s`. Reversible by: 88d774ea.
- **DECISION F6-W5b3-3 (the pump's manifest).** The registered `PUMP_MANIFEST` is the union (parameter `work_model`
  structural, `domain.values` [isentropic, incompressible]; `in` outputs Ṡ and v; `isen`, `isen_s`, `tie_isen_s`;
  `mch_work`'s statement names both forms); an instance declares its work model's manifest (`_PUMP_VARIANTS`,
  without `work_model` among the `p[...]` parameters) and `structural_parameters={"work_model": ...}`. The schema has
  no conditional member. Reversible by: 88d774ea.
- **DECISION F6-W5b3-4 (reseed at a dormant inlet).** As F6-W5b2-7 for all three: the label ĥ_I (the turbine raised
  ZeroDivisionError there before). Flowing seeds unchanged for the turbine. Reversible by: 88d774ea.
- **DECISION F6-W5b3-5 (default (ii), check (7)).** In `unit_checks` only: per machine (sign, inadmissible phase):
  turbine (−1, LIQUID), compressor (+1, LIQUID), pump (+1, VAPOR); `p_out` max(0, −s (P_spec − P_I)), `work`
  max(0, −s W). The verifier opens every point `equilibrium`, so the `split`/`single` distinction is not seen there:
  the check is the turbine's code path for all three (as the turbine before). The module docstring's item 7 still names
  the turbine alone (outside `unit_checks`; left for the next edit of the module).
- **Finding F6-W5b3-F1 (route, structural parameter).** The route's `_si` converts every instance parameter as a
  quantity, so a string structural parameter (`work_model`) cannot reach `BUILDERS["std.pump"]` from a revision.
  PMP-W runs through `run_v2_compiled` with `_builder` patched for `std.pump` only (F6-W5b1c's VLV-2 way).
- **C1 (F6S.A7, PMP-1), hand-assembled (sheet method, C = 3).** Rows at the closed form ≤ 2.6e-16 (isentropic),
  0 (incompressible). Isentropic `VERIFIED`, W 25.59999999999612 (|d| 3.9e-12), T_O 300.02666666666664, T_s 300.0;
  incompressible `VERIFIED`, W 25.600000000000005 (|d| 3.8e-15), T_O 300.0266666666667; W rel 1.5e-13, ĥ_O rel 2.1e-16.
- **C2 (F6S.A8, PMP-W), route.** incompressible `VERIFIED` W 9934.210037875726 (rel 5.6e-15); isentropic `VERIFIED`
  W 9912.552011103835 (rel 5.2e-13), T_s 300.2002949234035 (rel 4.2e-15). Each read as the other misses by 21.66 W.
- **C3 (F6S.A9), hand-assembled.** CMP-1 rows ≤ 2.0e-16; `VERIFIED`, W 11280.559834025687 (|d| 2.9e-11), T_O
  417.60186611341896 (|d| 9.2e-14), T_s 410.0814928907352 (|d| 3.9e-14). TRB-1 rows ≤ 2.2e-16; `VERIFIED`, W
  −8043.366386075789 (|d| 5.3e-12), T_O 403.18877871308075, T_s 398.45738672127146 (|d| 6.6e-14). Wrong side: W
  −11132.687039551263 (|d| 3089.3 W, bound 1.2e-3).
- **C4 (F6S.A11), hand-assembled.** Pump (both), compressor, turbine at a dormant inlet: W bitwise +0.0, ĥ_O bitwise
  ĥ_I, labelled {O~h}, 0 machine point evaluations (solve and certificate; the counter sees 9 at TRB-1 flowing),
  `VERIFIED`.
- **C5.** Pump at CMP-1's vapour inlet: `FAILED`, {`phase_admissibility.machine.inlet`} `inadmissible_phase(inlet,
  VAPOR)`; compressor at PMP-1's liquid inlet: `FAILED`, `inadmissible_phase(inlet, LIQUID)`; pump 1.8e5 → 1e5 Pa:
  `FAILED`, `bounds_and_domain.machine.p_out` 8e4 and `.work`. At the registered cases all four check (7) rows pass.
  These are certificate grades (the verifier's check (7)), not closure refusals, as for the turbine.
- **C6 (E-F6-9).** Pump isentropic, pump incompressible, compressor (water): judged 2, infeasible 2 each, 0 failures;
  `check_sheet` matches §4.10's nine rows. Mutation (the pump's form gone): `zero_flow_form_missing(machine,
  mch_energy)`.
- **C7.** `compiler_sha256` 23da8a52d163c311… at base and after. `registry_sha256` 432d3220 → 4d7409f7 (92
  descriptors; machines.py's bytes move the turbine's implementation hash too); coverage matrix 84 → 108 triples.
  `git diff ac80496e -- phase/ models/ material/ methods/`: 0 lines; `verify/`: `unit_checks` only (4 hunks).
- **C8.** Before the battery: `ruff check .`, `ruff format --check .`, `coverage_matrix.py --check`,
  `registry_builtin.py --check` clean; `pytest tests/f5 tests/f6` + surface suites 3124 passed, 28 skipped, 12 xfailed
  (46 min). Battery (`~/.cache/line07/x08-w5b3.log`, 4c6f9c26, 57.8 min): `GATE f6-w5b3 registry=0 records=0
  matrix=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; 4784 passed, 28 skipped, 1 deselected, 12 xfailed (the
  CERT-1 set, none new); slice_e2e PASS 8/8; F0 PASS (M1 to M9); C7 diff 0 lines, `verify/` 4 hunks; `compiler_sha256`
  23da8a52…; MSG check PASS (483). No served digest moved (the surface suites pass unchanged).

## F6-W5b4a (`std.flash` through the route at C = 3; F6S.A6, FLS-1, E-F6-9), 2026-12-06 (base 2588d76a): STOPPED at the context cap

Brief `docs/briefs/LINE07-F6-W5b4a.md`. Build lane, one engineer. Commits 6da8f097 (task 1), 3b9314c7 (task 2, C1 part).

- **DECISION F6-W5b4a-1 (one inlet).** The drum point's amounts are a port's (`units_v2.compile` refuses `state_point_amounts:rows` and a port of more than one connection), so `std.flash` takes one `inlet` connection (multiplicity 1); `FLS-Pin` has no row. Sheet §4.7's many inlets need n_D as rows (F6-WO5). P_D is the `vapor` port's P (input `{port: vapor}`; `fls_p_vapor` makes it P_1 − ΔP). Row and form ids snake_case as the seed's (`fls_energy`, `fls_h_<port>`, `fls_p_<port>`, `flash_dormant`, `flash_outlet_<port>`). Reversible by: 6da8f097.
- **DECISION F6-W5b4a-2 (FLS-h per opening).** Σ_{p→port} Ḣ_p depends on the opened D9 assignment, which no compiled row knows. `fls_h_<port>` is declared ṁ_port ĥ_port; `V2Problem` (unit attribute `routed_enthalpy_rows`) subtracts Σ n_p h_p of the assignment's phases (from +0.0, routing order, the point's `<slot>.n`, `<slot>.h` outputs) and adds −(h dn + n dh) at the point's inputs to the declared Jacobian row, unless a form swaps the row. Design-lane review wanted (it is the energy analogue of DECISION F6-W4b2b-3). Reversible by: 3b9314c7's route hunks.
- **DECISION F6-W5b4a-3 (labels at a multi-outlet unit).** `compile._label_target`: one outlet connection as before (no existing unit moves); else a form triggered by an outlet port of one connection labels that connection; else the unit-owned `x[<field>]` of its one label (ĥ_D); else `zero_flow_label` as before. `forms.label_rows` takes the owned target. `compiler_sha256` 23da8a52 → 66c96a43 (compile.py, forms.py; no test pins it). Reversible by: 3b9314c7's `units_v2/` hunks.
- **DECISION F6-W5b4a-4 (start).** `_flash_start`: Q = its fixed value else 0.0; ĥ_D = (ṁ ĥ_1 + Q)/ṁ, bitwise ĥ_1 when Q = 0 or dormant; ports from the opened drum (D9 assignment, Σ phase amounts, fsum(n h)/ṁ), a port with none dormant at the label ĥ_1; P = P_1 − ΔP.
- **DECISION F6-W5b4a-5 (C > 1 refusal).** `_topology` now calls `contribute` for routed units too and refuses `flash:multicomponent` only where the contribution does not route the declared ports (`RoutedValve` keeps its pin) or raises `ValueError`.
- **Registry.** `registry_sha256` 4d7409f7 → 57a59e17 (task 1) → d5636f2a (flash.py bytes, task 2); 93 descriptors; coverage matrix 108 → 120 triples. Read-only diff vs 2588d76a (`phase material methods models verify`): empty.
- **C1 (through `run_v2_compiled`, feed pure B 300 K, Q_spec = ṁ(ĥ_D − ĥ_1) in Decimal).** B25/B50/B75 CONVERGED; ĥ_D within 1e-9 rel; T 360 within 3e-9; B port amounts β, 1 − β within 1e-10; `vapor` ← VAPOR, `liquid` ← LIQUID. Certificate FAILED: `residual.flash.{fls_h_*,route_*_1}` (the verifier reads declared forms of routed rows: CERT-2) and `phase_admissibility.{feed#feed,flash#drum}.*` unsupported (F6-W5b2b-F4). Strict xfail `test_f6s_a6_pure_b_drum_certifies`.
- **Tests run:** `tests/f6/test_std_flash.py`, `test_routed_compiled`, `test_route_c3`, `test_compile`, `test_zero_flow_swap`, `test_routing`, `test_fb04_verified`, `test_std_turbine`: 77 passed, 1 xfailed; registration tests 37 passed.
- **Not done (next engineer, in order).** (a) C1's T-spec refusal and C2's T half: `compile._derived` must put the X-form row on the drum's inputs for a routed outlet S (sheet C3; pins ĥ_D for C5); the route refuses `{derived}` (F6-W5b2b-F2), so hand-assemble. (b) slot-ordinal mutation (patch `route` in `_flash_start`/`phase_routing` to slot order; B75's vapour to `liquid`). (c) C2 duty (FEED-1 300 K, Q = HTR-T `Q_double`), C3 (Q = 0: `flash_outlet_vapor` selected, ĥ_V bitwise ĥ_1), C4 (dormant inlet; drum counter 0). (d) `SHEET_4_10` flash row + E-F6-9 (C5). (e) FB-04 bitwise x/residual/Jacobian vs base (not measured), C8 battery (`~/.cache/line07/x08-w5b4a.sh` not written).

## F6-W5b4a2 (the rest of W5b-4a: flash T specification, mutation, FLS-1, subcooled and dormant drums, E-F6-9), 2026-12-06 (base 4bbfca63)

Brief `docs/briefs/LINE07-F6-W5b4a2.md`. Build lane, one engineer. Commits 6e57a51d (a), 46303d28 (b), 2dbf4bf4 (c),
c1282558 (d); this entry (e). F6-W5b4a-1..5 stand as written.

- **DECISION F6-W5b4a2-1 (T on a routed outlet).** `compile._routed_inputs`: a connection at a routed port maps to its
  routed point's inputs when the point is PH (`(h, specific)`, `(P, specific)`) on one port's one substream; `_derived`
  writes the XP point at those amounts with P the point's P input, and the X-form row ṁ_D ĥ − Σ_p n_p h_p on the
  point's ĥ input (std.flash: ĥ_D, `V~P`), which C5 pins (`flash_dormant`'s label swaps `<S>#xform`; `fls_energy`
  stays). Another routed point: `derived_stream:<S>`. A plain connection: unchanged code path. `compiler_sha256`
  66c96a43 → 51efffd4 (compile.py only; no test pins it). Every existing compile bitwise: x, residual, Jacobian
  (data/indices/indptr) and ids of FB-04 (route), HTR-T T mode (hand) and FLS-B75 (route) identical to 4bbfca63
  (18 arrays) and FB-04/HTR-T to 2588d76a (12 arrays), at 6e57a51d and again at c1282558. Reversible by: 6e57a51d.
- **DECISION F6-W5b4a2-2 (the mutation).** The sheet method's candidates are (VAPOR, LIQUID), so "port k ← slot k"
  over the ports (vapor, liquid) is D9's own map and cannot fail. The mutation built: `routing._groups` without the
  vapour family, every slot by ordinal over `light_to_heavy` (D9's family step dropped): B75 opens
  `vapor=-;liquid=VAPOR+LIQUID`, solves, and C1's check fails `FLS-B75: vapor <- ()`. Reversible by: 46303d28.
- **DECISION F6-W5b4a2-3 (E-F6-9 on a routed unit).** The generator reads the backend's declared rows; a routed row's
  declared form is not its residual (F6-W4b2b-3, F6-W5b4a-2). `Built.routed` (default empty: no existing case moves)
  carries the routed rows' residuals from the case's opened drum: `route_<port>_0` = n_port − n_phase (D9 at a VLE
  drum), a flowing port at its phase's amount (1.0 where the drum has none), `fls_h_<port>` taken 0 (ĥ_port the
  start's `phase_outlet`); Jacobian rows stay declared and the values are held through the block solve. Reversible by:
  c1282558's generator hunks.
- **C1 (refusal, hand-assembled; mutation, route).** Pure B, T_spec 360 K on `V` and on `L`: `StatePointRefusedError`
  `specification_degenerate(fls_t)` at the XP point's opening. Mutation above. C1's solve: as F6-W5b4a.
- **C2.** Duty (route, Q_spec = HTR-T `Q_double`): CONVERGED; ĥ_D −220690.4986897684 (|d| 5.6e-11, bound τ_E/ṁ
  4.0e-3); T_D 350.0; β 0.10136872342672787; n_V (0.201537429847854, 0.07809825365168487, 0.024470486780644736)
  (each within 1e-10); D9 ports. Grade FAILED (CERT-2: `residual.flash.{fls_h_vapor,fls_h_liquid,route_vapor_0..2,
  route_liquid_0..2}`), strict xfail. T_spec 350 K (hand): CONVERGED; Q 23237.850393069493 W (|d| 4.0e-11, bound
  1.2e-3); T_D 350.0; β 0.10136872342672830; D9 ports. FAILED by the same checks, strict xfail.
- **C3 (route).** FEED-1, Q = 0: `vapor=-;liquid=LIQUID`; `flash_outlet_vapor` present, the others absent;
  `h_label_vapor` in place of `fls_h_vapor`; ĥ_V bitwise ĥ_1 (−298149.9999999999); ĥ_L − ĥ_D = 0.0. FAILED (CERT-2,
  the `liquid` rows only), strict xfail.
- **C4.** Duty (route): every form present, `h_label_drum` in place of `fls_energy`, Q and ĥ_D bitwise (+0.0, ĥ_1 =
  +0.0, the dormant feed's label), evaluations {} (drum 0); `VERIFIED`. T_spec 350 K (hand): every form present,
  `h_label_drum` in place of `fls_t#xform`, `fls_energy` kept, Q +0.0, ĥ_D bitwise ĥ_1, no evaluation at all
  (drum and XP 0); `VERIFIED` (the ZERO_FLOW checks `not_applicable`).
- **C5 (E-F6-9).** Sets duty 0 / duty two-phase / duty 450 / T 300 / T 450 (pure water, 1e5 Pa, 300 K inlet): each
  judged 2, infeasible 6, 0 failures (reachable: the drum's split and all dormant). §4.10's ten rows match. Mutation
  (no `flash_dormant`, duty 0): `zero_flow_form_missing(flash, fls_energy)` at the all-dormant pattern, the only
  failure.
- **C7.** `compiler_sha256` 66c96a43 → 51efffd4 (above). `registry_sha256` d5636f2a (unmoved: flash.py untouched),
  93 descriptors, coverage matrix 120 triples. FB-04 through the route bitwise as at 2588d76a (x 9, Jacobian nnz 24,
  max|r| 1.16e-10). Read-only diff and served digests: the battery's line below.
- **C8.** `ruff`, `format`, `coverage_matrix --check`, `registry_builtin --check` clean; `tests/f6` within the battery.
  Battery `~/.cache/line07/x08-w5b4a2.sh` (diff base 2588d76a): `GATE f6-w5b4a2 registry=0 records=0 matrix=0 ruff=0
  format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4798 passed, 28 skipped, 1 deselected, 16 xfailed (12 at 2588d76a
  + the 4 CERT-2 strict xfails here, `test_f6s_a6_pure_b_drum_certifies` among them); `SUMMARY slice_e2e PASS 8/8`; F0
  PASS (9/9); read-only diff (`phase models material methods`) 0 lines, `verify/` 0 hunks; `compiler_sha256` 51efffd4.
- **Next (not this order's).** F6-W5b4b: CERT-2 CR-1..CR-8 (the verifier's routed rows, certifying `fls_h_<port>`
  per opening as F6-W5b4a-2 builds them), E-F6-10 (e). Then the route's `{derived}` targets (F6-W5b2b-F2) would let
  C1's refusal and C2/C4's T halves run through `run_v2_compiled`.

## F6-W5b4b (CERT-2: the v2 certificate at routed outlets on `std.flash`; E-F6-10 (e)), 2026-12-06 (base b7635ae6)

Brief `docs/briefs/LINE07-F6-W5b4b.md` (main); ruling `docs/derivations/F6-certificate-forms-ruling.md` (main) R3, R6
to R10, §5, CR-1..CR-8 with DECISION LINE07-W5b4b-gates. Build lane, one engineer. Commits 2e2d6742 (tasks 1 and 2 in
one: R3's rows enter check (1) and R6's matrix in one pass, and R7 reads R3's assignment), efda4419 (task 3),
61db295a (task 4, DECISION 3, 4), this entry.

- **DECISION F6-W5b4b-1 (`fls_h_<port>` in the verifier; review with F6-W5b4a-2).** `FreshCompile` gains
  `routed_enthalpy` (instance -> port -> compiled row id), required, filled by both closures (`run_v2_compiled`,
  `sheet_method.evidence`) by `v2_compiled_run._routed_enthalpy(topology)` from the units' `routed_enthalpy_rows`
  (as §5's `triggers`: the parsed revision's unit models, no solver state; the verifier cannot name the rows
  otherwise). An unswapped `fls_h_<port>` is its fresh declared value (ṁ ĥ) plus `-Σ n_p h_p` over the verifier's
  own R3 assignment (from +0.0, assignment order, `<phase>.n`, `<phase>.h` of check (2)'s stored evaluation); its R6
  row keeps the declared entries and gets `(v, -(h dn + n dh))` per phase and input, appended after the routed rows'
  entries, each set in row order (the run's COO order). A swapped `fls_h` row follows R4 as declared (the run's
  `swapped_rows`). R10: increment -0.0, no entries. Alternative: row names in the verifier, or a registry lookup of
  the unit class. Reversible by: 2e2d6742's `FreshCompile`/closure hunks.
- **DECISION F6-W5b4b-2 (R3 undetermined; R7 order).** When R3 cannot route, the routing check is
  `unsupported(routing_undetermined)` whatever the claim (as F6-CERT1-2); every routed and unswapped `fls_h` row
  `_failed(<reason>)` (opened value NaN); check (8) `INCONCLUSIVE(routing_undetermined)`, after
  `selection_undetermined`, before `label_row_unscaled`. A `phase_routing` claim on an instance the fresh compile does
  not route gets `undeclared_coordinate` (widens F6-CERT1-1); undeclared claims of both coordinates follow the routing
  checks, in claim order (no existing certificate moves). Reversible by: one branch in `form_checks`.
- **DECISION F6-W5b4b-3 (the verifier never raises on a routed point).** A routed point with no check (2) evaluation,
  or a phase on an enthalpy port whose `<phase>.n`/`.h` the point does not output (F1), is undetermined with R3's
  `fresh routing refused: ...`. Not reachable through the route today (F1 refuses first).
- **DECISION F6-W5b4b-4.** `routing_phase_not_open` goes to `messages/catalogue/scan-allow.yaml` as a check reason
  label (as F6-CERT1-5; outside the catalogue digest). MSG check PASS (483).
- **Finding F6-W5b4b-F1 (design lane, with F6-W5b4a-2).** A `single` method's chain gives `<slot>.n`/`.h` outputs
  for its head only: `cubic.pr-v1` W/HO drum symbols `T, FLUID.h, FLUID.n`, opened phases `FLUID, FLUID.2`. The
  route's `_flash_start` raises `KeyError('FLUID.2.n')` before the solve, and `V2Problem._routed`'s `fls_h` rows would
  raise `ValueError` too: `std.flash` cannot run a two-liquid PR drum. It needs a per-slot `h` channel like
  `phase_amounts` (DECISION F6-W4b2b-2; `material/` is read-only here). Strict xfail
  `test_e_f6_10_e_through_the_route` (raises KeyError).
- **CR (measured, `tests/f6/test_v2_certificate_routing.py -s`).** CR-1 B75: routing check and all 6 routed + 2
  `fls_h` rows pass at 0.0; not passing exactly F4's 6 `phase_admissibility.{feed#feed,flash#drum}.{equilibrium,spec,
  stability}` unsupported; `UNVERIFIED` (C1's strict xfail now names F4 only). CR-1b FLS-1 duty: `VERIFIED`,
  `vapor=VAPOR;liquid=LIQUID`, all 8 rows 0.0. CR-2: `VERIFIED`, `vapor=-;liquid=LIQUID`, `h_label_vapor` bitwise 0.0,
  `flash_outlet_vapor` check passes. CR-3 (N7): B75 {route_vapor_1, route_liquid_1, fls_h_vapor, fls_h_liquid};
  FLS-1 {route_*_{0,1,2}, both fls_h}; balances and routing check pass. CR-4 N8 (both cases): {phase_routing},
  `selection_mismatch(run=vapor=LIQUID;liquid=VAPOR*, state=vapor=VAPOR;liquid=LIQUID)`; N9: CR-3's set plus the
  routing check. CR-5 (D9's vapour-family step dropped in the verifier's `route`): `FAILED`; B75 {route_vapor_1,
  route_liquid_1, both fls_h, phase_routing}, FLS-1 {all 6 routed, both fls_h, phase_routing}. CR-6 dormant drum:
  `VERIFIED`, routing `not_applicable ZERO_FLOW`, routed rows pass, Q1.A9 counter +0, `discover` 0 and evaluations 0
  at the drum through certification. CR-7 (B75, FLS-1, subcooled, dormant): opened residual bitwise, CSC
  indices/indptr bitwise, data entries differing 0 (O3's <= 2 ulp not needed; rows 18, nnz 76/76/54/23);
  near-threshold not exercised (no flag at any routed case). R3 negative control (an assignment naming FLUID.9):
  all 8 rows `routing_phase_not_open(FLUID.9)`, routing `unsupported(routing_undetermined)`, check (8) INCONCLUSIVE.
- **CR-8.** Certificate canonical-JSON SHA-256 per test id over `tests/f5 tests/f6` (a plugin wrapping
  `SolutionCertificate` in `v2_certificate`), b7635ae6 vs efda4419: 82 common ids, 70 equal (among them every CF-8
  case and CERT-1's `test_v2_certificate_forms.py`); the 12 moved are all `test_std_flash.py` (`std.flash`, a routed
  instance, outside §2's identity premise: routed rows now R3's, the routing check added). The plugin itself makes the
  same 3 tests fail at base and after (`test_cf7_n6_*` monkeypatch interplay); without it they pass (battery).
- **E-F6-10 (e).** Through the route: refused (F1). Hand-assembled: `std.flash`'s routing entry
  (`Routing.from_manifest(flash.ROUTING)`) on `probe_routed_units.Drum` (routed rows only), `cubic.pr-v1` W/HO,
  z = (0.5, 0.5), 300 K, 5 bar: CONVERGED, `vapor=-;liquid=FLUID+FLUID.2`, both `liquid_like` (q 21.95, 15.60),
  rho 840.87 (FLUID, x_HO 0.99960) and 847.60 kg/m3 (FLUID.2, x_HO 7.8e-69): the hexane-rich liquid leaves by
  `liquid`, first; no flag. Grade: none (the probe is not a v2-compiled run; the route refuses before a certificate).
- **Flash tests.** `test_std_flash.py` 12 passed, 4 xfailed at b7635ae6 -> 15 passed, 1 xfailed (C2 T, C2 duty, C3
  lifted; C1's kept, F4 only). `compiler_sha256` 51efffd4 unmoved.
- **Battery** (`~/.cache/line07/x08-w5b4b.sh`, 61db295a, pytest 61.5 min): `GATE f6-w5b4b registry=0 records=0
  matrix=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; 4819 passed, 28 skipped, 1 deselected, 14 xfailed
  (16 at b7635ae6, minus the 3 lifted CERT-2 xfails, plus F1's); `SUMMARY slice_e2e PASS 8/8`; F0 PASS (M1 to M9);
  read-only diff vs b7635ae6 (`units_v2 std phase material methods models verify/phase_check.py`) 0 lines;
  `compiler_sha256` 51efffd4; MSG check PASS (483).
- **Next (not this order's).** F6-W5b5 (Q1.A9 (c), E-F6-7). Design lane: F1 (a per-slot `h` channel for routed
  enthalpy rows at a chain) with F6-W5b4a-2 and DECISION F6-W5b4b-1; F6-W5b2b-F4 (C1's last strict xfail).

## F6-W5b5 (Q1.A9 (c) on `std.flash`; E-F6-7 assembled), 2026-12-06 (base e961d4d1)

Brief `docs/briefs/LINE07-F6-W5b5.md` (main). Build lane, one engineer. Commits 0db1a75d (task 1), a6a2577c (task 2),
this entry (task 3). Test file `tests/f6/test_reactivation_flash.py`. No `src/` change.

- **DECISION F6-W5b5-1 (the case, default (i)).** Hand-assembled (`test_std_flash.run_t`, `sheet_method.Sheet`): the
  route refuses `{derived}` targets (F6-W5b2b-F2). Sheet method, C = 3, FEED-1 at 300 K, P_r, the drum in T
  specification. Root: T_spec 300 K, CONVERGED (2 attempts), `vapor=-;liquid=LIQUID`, n_V +0.0, `labelled_at` {V~h}.
  Warm start: the root with `fls_t~x[T]` = 350 (FLS-1 T), re-seeded as the route's start: V does not flow, nothing
  seeded, V~h stays labelled. Cold: `run_t(FEED_1, 350.0)` (4 attempts). Reversible by: the test file.
- **C1 (Q1.A9 (c)), measured.** Warm: CONVERGED in 3 attempts: (0) restart `phase_wall(patience,
  phase_set:flash#drum:LIQUID->VAPOR+LIQUID)`, (1) restart `phase_wall(stall, zero_flow_form:flash:flash_outlet_vapor:
  present->absent)` (LINE_SEARCH_FAILED, 0 iterations), (2) CONVERGED. `LABEL_INPUTS.count` 0, no call site (spy on
  `_count_label_input`). No domain refusal (no attempt cause or message names one). One restart opening re-seeds,
  writing V~h only (`phase_outlet`), with every form absent there. `same_root` (T03 §8.3, fingerprints built in the
  test, `branch_found` the final signature, scales the problem's column nominals): **SAME**, scaled distance 8.73e-16;
  final signature equal to the cold start's. **Bitwise: not met, by 1 ulp.** Seed 51850.00000000001 vs an independent
  evaluation of the drum point at that opening (fresh problem, `fsum(n h)` of VAPOR over the mass of VAPOR's own
  `phase_amounts`) 51850.000000000015, |d| 7.275957614183426e-12 J/kg. Strict xfail
  `test_q1_a9_c_restart_vapour_h_is_the_opening_flash_bitwise`.
- **W4b3c's lag expectation did not hold here.** The released port's amounts at the restart opening are
  (0.20153742984785555, 0.07809825365168557, 0.02447048678064497), not +0.0: attempt 1 ran with the drum two-phase and
  `flash_outlet_vapor` present (V~h held by its label row), so the route rows moved V's amounts before the form
  flipped. No singular Jacobian, no not-finite seed: default (iii) was not reached, ESCALATION F6-W4b3c-Q1 gets no
  numbers from (c). They differ from the drum's VAPOR amounts (0.20153742984785553, 0.07809825365168556,
  0.024470486780644965) in the last ulp, which is the whole of C1's miss.
- **ESCALATION F6-W5b5-Q2 (design lane; default (ii) not applied).** (ii)'s trigger (a lagging ṁ = 0, refused as
  not finite) did not occur, and its condition (no existing byte moves) cannot be met. Built and measured, not
  committed (patch `~/.cache/line07/f6-w5b5-q2-phase-amounts.patch`, `reactivation.py` only: `_Opening.evaluation`;
  `phase_outlet` over the assigned phases' `phase_amounts`, summed from +0.0 in assignment order; no routed mass falls
  to Q1.R6 (2)). With it, C1 is bitwise (|d| 0.0). Before/after over `tests/f5 tests/f6` (a plugin logging every
  `_seed` value and every `contract.solve` outcome, attempts and sha256 of x; base detached at e961d4d1): 150 common
  tests, 148 identical; the 2 moved are `test_fls_1_t_specification` and `..._certifies`. FLS-1 T's restart seed
  moves 51849.999999999905 -> 51850.000000000015 (15 ulp) and its root moves V~h by 1 ulp (7.3e-12; 17 of 18 x
  entries bitwise, Q bitwise 23237.850393069493, 4 attempts both); both tests still pass. Question: is D8's "its
  routed phase's `h` from the opening flash" the phase's own amounts (bitwise (c), FLS-1 T's root moves 1 ulp in V~h)
  or the port's (today; (c) 1 ulp off)? I would take the phase's: it is D8's wording, it is how `_flash_start` and
  CERT-2 (DECISION F6-W5b4b-1) already sum, and the move is one unreleased ulp on an unmerged branch.
- **DECISION F6-W5b5-2 / Finding F6-W5b5-F1 (the mutation control, task 2).** `reopen` replaced by the identity at
  the warm run (V~h keeps its label at every restart): CONVERGED, the same 3 attempts, count 0, no call site. No
  state point reads V~h (sinks only), so the counter cannot see the label, and the fls_h row solves V~h linearly
  (final 51849.99999999994). It is caught by C1's own check: the released opening holds ĥ_V = ĥ_1 = -298149.99999999994
  (bitwise the label) against the flash's 51850.000000000015 (`test_q1_a9_c_mutation_keeping_the_label_fails_the_
  bitwise_seed`, passing). Q1.A9's form (count ≥ 1 or refused) is strict xfail
  `test_q1_a9_c_mutation_keeping_the_label_counts_or_is_refused` (F1): it needs a reader of the vapour `h` downstream
  (a turbine or heater on V). Not `LINEAR_SOLVE_FAILED`: neither counted nor refused. Design lane: whether (c)'s
  control is the bitwise opening check or a counted read on a changed flowsheet.

**E-F6-7 (Q1.A9 (a)-(c) with the mutation control).** `tests/f6/` ids; status at a6a2577c.

| item | test | status |
|---|---|---|
| (a) probe splitter 0 -> 0.3 | `test_reactivation_probes.py::test_q1_a9_a_splitter_fraction_0_to_0_3_warm_from_the_dormant_root` | passing |
| (a) `std.splitter` 0 -> 0.3 | `test_std_splitter.py::test_q1_a9_a_std_splitter_0_to_0_3_warm_from_the_dormant_root` | passing |
| (a) root from the probe's cold start | `test_std_splitter.py::test_q1_a9_a_the_root_from_the_probes_cold_start` | strict xfail, F6-W5b1b-F1 |
| (b) warm opening seeds, count 0 | `test_reactivation.py::test_c2_warm_opening_seeds_s1_causally_and_s2_by_the_turbine_counter_0` | passing |
| (b) > 1.3e7 J/kg from the label | `test_reactivation.py::test_c2_feed_seed_clears_the_floor` | strict xfail, F6-W4b3c-F1 |
| (b) root `SAME` as cold | `test_reactivation.py::test_c3_warm_root_same_as_cold` | strict xfail, ESCALATION F6-W4b3c-Q1 |
| (b) mutation: count ≥ 1, not converged | `test_reactivation.py::test_c2_mutation_keeping_the_label_counts_and_is_refused_out_of_domain` | passing |
| (b) mutation: refused out of domain | `test_reactivation.py::test_c2_mutation_keeping_the_label_is_refused_out_of_domain` | strict xfail, open item 4 (F6-W4b3c-Q1) |
| (c) count 0, no refusal, `SAME` | `test_reactivation_flash.py::test_q1_a9_c_restart_count_0_no_refusal_same_root` | passing |
| (c) restart ĥ_V bitwise the opening flash's | `test_reactivation_flash.py::test_q1_a9_c_restart_vapour_h_is_the_opening_flash_bitwise` | passing after LINE07-W5b5-Q2 (was strict xfail, ESCALATION F6-W5b5-Q2) |
| (c) mutation: bitwise check bites | `test_reactivation_flash.py::test_q1_a9_c_mutation_keeping_the_label_fails_the_bitwise_seed` | passing |
| (c) mutation: count ≥ 1 or refused | `test_reactivation_flash.py::test_q1_a9_c_mutation_keeping_the_label_counts_or_is_refused` | deleted in X08-R2 (LINE07-X08 ruling 3: Q1.A9's mutation control is registered for (b) only; (c)'s control is the bitwise row above) |

**E-F6-7: not met.** Blocked by ESCALATION F6-W4b3c-Q1 ((b) `SAME`, (b) mutation's domain refusal), F6-W4b3c-F1 ((b)
floor), ESCALATION F6-W5b5-Q2 ((c) bitwise) and F6-W5b5-F1 ((c) control's form); F6-W5b1b-F1 is (a)'s extra
cold-start case, not (a) itself.

- **C4.** `git diff e961d4d1 -- src/` empty (`units_v2/` included); `compiler_sha256` 51efffd4. C4 set
  (`test_reactivation*.py test_std_flash*.py test_std_splitter.py test_v2_certificate_routing.py
  test_zero_flow_coverage.py test_fb04_verified.py`): 76 passed, 8 xfailed at e961d4d1 -> 78 passed, 10 xfailed (the
  2 new passes, the 2 new strict xfails), every pre-existing xfail as named.
- **C5 battery** (`~/.cache/line07/x08-w5b5.sh`, a5ffd0cb, pytest 61.8 min; ruff and format clean before it):
  `GATE f6-w5b5 registry=0 records=0 matrix=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; 4821 passed, 28
  skipped, 1 deselected, 16 xfailed (e961d4d1: 4819 passed, 14 xfailed; +2 passed, +2 strict xfails, all in
  `test_reactivation_flash.py`); `SUMMARY slice_e2e PASS 8/8`; F0 PASS (M1 to M9); read-only diff (`verify phase
  material methods models std`) 0 lines, `units_v2/` no file; `compiler_sha256` 51efffd4.
- **Next (not this order's).** F6-W5b6 (E-F6-4, E-F6-13, E-F6-9 on §4.10 in full). Design lane: ESCALATION
  F6-W5b5-Q2 (the patch is ready; applying it lifts C1's strict xfail and moves FLS-1 T's V~h 1 ulp), F6-W5b5-F1.

## F6-W5b5 Q2 adopted (orchestrator, 2026-12-06)

- **DECISION LINE07-W5b5-Q2** (orchestrator): ESCALATION F6-W5b5-Q2 closed by ADR 0065 D8's own text ("its routed
  phase's `h` from the opening flash"): the `phase_outlet` seed divides fsum(n h) of the routed phases by the mass of
  those phases' own amounts (`phase_amounts`, summed from +0.0 in assignment order, the `_flash_start`/CERT-2
  convention), not the port's. The engineer's patch applied unchanged (`reactivation.py` only); the Q1.A9 (c) bitwise
  test lifted (1 ulp, 7.28e-12 J/kg, -> bitwise). Moves (F6-only, unreleased; the engineer's comparison): FLS-1 T's
  restart seed 15 ulp, its root V~h 1 ulp; 148/150 f5/f6 tests' numbers identical, the 2 that move pass. No released
  byte: F0 PASS 9/9; `compiler_sha256` 51efffd4 (reactivation.py is not a compiler module). Touched suites: tests/f5
  tests/f6 tests/test_f8_* 958 passed 15 xfailed 0 failed (`~/.cache/line07/x08-w5b5-q2.log`); surface suites
  (t07, t08_w2, m07a) 2545 passed 28 skipped. For the reviewer with F6-W5b4a-2 and F6-W5b4b-1. Alternative: keep the
  port's mass (today's code; (c) then misses bitwise by 1 ulp). Reversible by: reverting this commit.
- E-F6-7 still not met: F6-W4b3c-Q1, F6-W4b3c-F1, F6-W5b5-F1 remain (design lane).

## F6-W5b6a (E-F6-4's generated cases: bases file, `coverage` blocks, the case generator), 2026-12-06 (base 6dde4d56)

- **DECISION F6-W5b6a-1 (bases entries).** `benchmarks/f6/coverage-bases.yaml` (`openflowsheet-coverage-bases-v1`):
  one entry per admitted method, keyed by method id: the revision `convention`, the component records (SHA-256 of
  the committed legacy record the method's lock admits, in file order: coolprop-heos `s07` R134a, iapws95 `s05`
  H2O, pr-c1 `m01` H2 N2 NH3 Ar CH4, wilson-ig `s10` CH3OH C2H5OH H2O with set S10-wilson-ig-real-v1, cubic.pr
  `x08` W H HO with set X08-pr-synthetic-v1), `total_flow` 1 mol/s split by z, and the states (T, P, z; z > 0).
  Convention ELEMENTAL-ref-v1 (FB-04's) except wilson-ig, whose native WILSON-IG-ref-v1 is taken because under
  ELEMENTAL its composition is refused `anchor_unavailable(CH3OH, ig, out_of_domain)`. `phase_set` is the method's
  own TP flash (`coverage_matrix.measure`): a delegating method's frozen-protocol flash (`TWO_PHASE` recorded as
  `[LIQUID, VAPOR]`), a native method's phase-service flash (its signature); `--check` re-measures every state.
  Omitted: `two_phase` for coolprop-heos and iapws95 (one component, off saturation); `liquid` for pr-c1 (its flash
  keeps the supercritical H2, N2, Ar, CH4 out of the liquid: TWO_PHASE at 240 K, 5e6 and 3e7 Pa with z_NH3 =
  0.9996, β = 4.1e-4, 4.2e-4; finding F6-W5b6a-F2); `supercritical` for wilson-ig (domain 300 K to 400 K, below
  every Tc; its flash `out_of_domain` at 600 and 700 K). Measured (T K, P Pa, phase set):

  | method | liquid | vapour | two_phase | supercritical |
  |---|---|---|---|---|
  | composed.coolprop-heos-v1 | 280, 5e5: LIQUID | 300, 1e5: VAPOR | omitted | 400, 5e6: VAPOR |
  | composed.iapws95-v1 | 350, 1e5: LIQUID | 450, 1e5: VAPOR | omitted | 700, 2.5e7: VAPOR |
  | composed.pr-c1-v1 (z 0.2 each; 2-ph 0.3/0.1/0.5/0.05/0.05) | omitted | 300, 1e5: VAPOR | 260, 1e7: LIQUID+VAPOR | 450, 3e7: VAPOR |
  | composed.wilson-ig-v2 (z 0.3/0.3/0.4) | 320, 1e5: LIQUID | 390, 1e5: VAPOR | 350, 1e5: LIQUID+VAPOR | omitted |
  | cubic.pr-v1 (liq/2-ph z 0.001/0.5/0.499; else 0.3/0.3/0.4) | 350, 1e5: FLUID | 700, 1e5: FLUID | 370, 1e5: FLUID+FLUID.2 | 900, 3e7: FLUID |

  cubic.pr-v1 has one phase model (FLUID), so its liquid and vapour states are told apart by (T, P, z) only.
  Alternative: per-method convention ELEMENTAL throughout (wilson-ig then refused at composition). Reversible by:
  editing the bases file.
- **DECISION F6-W5b6a-2 (`coverage` blocks).** On the ten `std.*` manifests (descriptor payloads): `feed` the
  state, `parameters` `{name: {value, unit}}` (numeric only; the generator takes the kind from the manifest's
  parameter and builds the revision quantity), `specifications` full Specification v2 documents whose `{variable}`
  targets name the case's unit instance `unit`. feed, sink, mixer: `vapour`, none; splitter: `vapour`,
  split_fraction 0.25; heater: `vapour`, pressure_drop 0 Pa, `unit~Q[duty]` = 1000 W; valve: `vapour`, p_spec 5e4
  Pa; flash: `liquid`, pressure_drop 0 Pa, `unit~Q[duty]` = 1e4 W (a liquid feed heated into two phases); pump:
  `liquid`, p_spec 1e7 Pa, eta 0.75 (no `work_model`: default (ii)); compressor: `vapour`, 3e5 Pa, 0.75; turbine:
  `vapour`, 5e4 Pa, 0.85. All vapour states are at 1e5 Pa, so one valve, turbine and compressor pressure serves
  every method. std.feed's own (t_spec, p_spec) are the state's (its `parameters` empty). The pump and the flash
  name `liquid`, which pr-c1 lacks: ESCALATION F6-W5b6a-Q1. Registry re-pinned (LINE07-W4b3c-repin pattern):
  `registry_builtin.py --write`: `std.json`, `tables.sha256`, `builtin-sha256.txt` d5636f2a -> ad21fbfe. Reversible by:
  the commit.
- **DECISION F6-W5b6a-3 (the case).** `case_revision`: FB-04's revision header; definition `mat` (`mat-v1`, its
  `h_mass`, one `mixed` substream); one `std.feed` `feed<i>` per inlet slot (a `many` port takes two) -> `unit` ->
  one `std.sink` `sink<i>` per outlet slot; connections `F<i>`, `O<i>`; the amounts fixed on each feed connection
  (on `O1` when the unit is the feed); `run_v2_compiled(..., F6-compiled-v1)` with the route's default check policy
  (as `test_std_pump_water`, `test_fb04_verified`). Any exception is the case's outcome: typed -> `refused` with its
  code, untyped -> `error`. Reversible by: the generator commit.
- **DECISION F6-W5b6a-4 (table `-v2`).** Each row gains `case`: `null` for a refused triple, else `status`,
  `outcome`, `attempts`, `failing` (or `refusal`, `error`, `reason`): members that do not move across platforms. The
  floats (worst residual check against its tolerance, the energy check's value and tolerance; E-F6-19) go to the
  log only, so the committed table stays bitwise reproducible on every CI leg. Alternative: floats in the table.
- **DECISION F6-W5b6a-5 (D2's rule, where).** D2: `coverage` "required for `status` >= `implemented`" ("which the
  registry checks"). Put in `registry._manifest_problem` (status is known there), the rule moved `compiler_sha256`
  51efffd4 -> 4fd18913: `registry/__init__.py` and `units_v2/manifest.py`, the brief's two places, are both in
  `COMPILER_MODULES` (`compile/structure_v2.py`), and C2 holds 51efffd4. So the rule is the coverage check's
  (`coverage_matrix.uncovered`: every registered v2 `unit_model` at >= `implemented` without `coverage` is a
  problem); the registry's refusal is a strict xfail (`test_coverage_cases.py`). ESCALATION F6-W5b6a-Q2.
- **DECISION F6-W5b6a-6 (tests).** `test_coverage_cases.py`: `--check` on the built-in registry has no problem but
  the misses, and those are exactly the committed table's non-VERIFIED admitted rows (no exception list; the check
  itself stays failed); E-F6-4's case half a strict xfail; one case by hand (turbine on iapws95 from FB-04) equal to
  the generator's outcome and bitwise in W, ĥ, P; D2's rule in the check (4 cases) and the registry's refusal
  (strict xfail, Q2). WO2's
  `test_the_committed_verdict_table_is_clean` now compares the verdict half (rows without `case`) and untyped
  refusals; the case half is the new file's.
- **ESCALATION F6-W5b6a-Q1 (design lane).** Default (ii) wants no unit naming a state an admitted method lacks;
  pr-c1 has no `liquid` with z > 0 (F2), yet a pump or a flash on a vapour feed is not the unit's case. Chosen: pump
  and flash name `liquid`; pr-c1 x {pump, flash} fail as `bases entry lacks state liquid` (both are blocked by F1
  as well). Alternatives: (b) both on `vapour` (flash by cooling, pump on vapour); (c) a pr-c1 liquid with the
  lights at z = 0 (F6-W5b2b-F4's degenerate support).
- **ESCALATION F6-W5b6a-Q2 (design lane).** D2's registry refusal moves `compiler_sha256` wherever the brief
  allows it (DECISION F6-W5b6a-5), which moves every v2 run's `model_version`. Options: (a) accept the move with the
  registry rule (patch: in `_manifest_problem`, after `manifest_problem`, return `/payload/coverage` when
  `STATUSES.index(status) >= STATUSES.index("implemented")` and `coverage` is absent; import `STATUSES`); (b) keep it
  the coverage check's (today). Chosen (b) until ruled.
- **Finding F6-W5b6a-F1 (route, F5-WO2).** A delegating method's phase service admits one component with z > 0
  (DECISION F5-W2a2-2), so with D16's z > 0 every pr-c1 and wilson-ig case is refused
  `construct_unavailable(flash:multicomponent, F5-WO2)` at its first point: 17 triples. E-F6-4 cannot be met for
  them before F5-WO2 or a native face of those methods.
- **Finding F6-W5b6a-F2 (method).** pr-c1's flash realises no liquid with z > 0 (DECISION F6-W5b6a-1).
- **Finding F6-W5b6a-F3 (verifier).** `std.flash` on coolprop-heos (R134a, 280 K, 5e5 Pa, Q 1e4 W): CONVERGED,
  β = 0.461, certificate FAILED by `stream_point.O1` (`stream_point_refused(O1)`): the verifier's point on the
  saturated-vapour outlet is refused (the delegating PH flash inside its pure-fluid guard band, presumably); iapws95's
  same case is VERIFIED.
- **The measured matrix (task 5; `coverage-matrix.json` -v2, `mat-v1`).** V = `VERIFIED` (1 attempt, CONVERGED).
  MC = `construct_unavailable(flash:multicomponent, F5-WO2)`; on pr-c1 and wilson-ig at the first point (F1), on
  cubic.pr-v1 from the route's `_topology` at C = 3 (DECISION F6-W5b1c-5, F8-SL18e-7). CYC =
  `construct_unavailable(initializer:cycle, F6-WO5)`, the route's start seeds no heater or mixer outlet (F6-W5b1-F5).
  POL = `PolicyScalesError` "no residual tolerance for kind 'specific_enthalpy'" (an untyped error, F6-W4b1-F2). WM
  = `KeyError: 'work_model'` (F6-W5b3-F1). NL = `bases entry lacks state liquid` (F2, Q1).

  | unit | coolprop-heos | iapws95 | pr-c1 | wilson-ig | cubic.pr |
  |---|---|---|---|---|---|
  | std.feed | V | V | MC | MC | V |
  | std.sink | V | V | MC | MC | V |
  | std.mixer | CYC | CYC | MC | MC | MC |
  | std.splitter | POL | POL | MC | MC | MC |
  | std.heater | CYC | CYC | MC | MC | MC |
  | std.valve | POL | POL | MC | MC | MC |
  | std.flash | FAILED `stream_point.O1` (F3) | V | NL | MC | `KeyError: 'FLUID.2.n'` (F6-W5b4b-F1) |
  | std.pump | WM | WM | NL | WM | WM |
  | std.compressor | V | V | MC | MC | MC |
  | std.turbine | V | V | MC | MC | MC |

  11 of 50 `VERIFIED`; 39 misses: F1 17 (pr-c1 8, wilson-ig 9), C = 3 route refusal 6, F6-W5b3-F1 4, F6-W5b1-F5 4,
  F6-W4b1-F2 4, F2 2, F6-W5b4b-F1 1, F3 1. No untyped refusal among the 70 refused triples; the 20 bases states
  re-measure as recorded. **E-F6-4's case half: not met** (11/50). Largest residual check over the 11 VERIFIED
  cases: `residual.unit.mch_work` on compressor/iapws95, 1.46e-11 against 1e-6 (the log has each case's, for
  E-F6-19).
- **C2/C4.** `compiler_sha256` 51efffd4 unmoved; no served digest moved (`test_t08_w2_surface_digest` 20 passed);
  `git diff 6dde4d56 -- src/openflowsheet/{application,verify,phase,material,methods,models}/` 0 lines;
  `units_v2/` untouched; `std/` diffs are the `coverage` blocks only. Registry re-pinned d5636f2a -> ad21fbfe.
- **C5 battery** (`~/.cache/line07/x08-w5b6a.sh`, e7eae412, pytest 62.9 min; ruff and format clean before it):
  `GATE f6-w5b6a registry=0 records=0 matrix=1 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; `matrix=1` is
  exactly the 39 misses above (its one problem). 4828 passed, 28 skipped, 1 deselected, 17 xfailed (w5b5 battery:
  4821 passed, 16 xfailed; +7 passed = the 6 new tests and Q2's lifted bitwise test; xfails +2 new strict
  (`test_e_f6_4_every_admitted_case_is_verified`, the registry refusal, Q2) -1 lifted by LINE07-W5b5-Q2);
  `SUMMARY slice_e2e PASS 8/8`; F0 PASS (M1 to M9); MSG check PASS.
- **Next (not this order's).** F6-W5b6b (mutation controls, CI wiring, E-F6-9, E-F6-13, D16's T-form reading).
  Design lane: ESCALATIONS F6-W5b6a-Q1, Q2; findings F1 to F3.

## F6-W5b6b (route start and text parameters: CYC, WM; E-F6-13; D2's registry rule), 2026-12-06 (base a69c7e99)

- **DECISION F6-W5b6b-1 (CYC, default (i)).** `_start` (`_unit_code_start`): a unit whose one outlet connection is
  on a D8 `unit_code` port is seeded in topological order from the unit's own `reseed` (an `OpeningView` over the
  start's values; its `point` opens and evaluates the unit's compiled points as `reactivation` does): amounts the
  inlets' (bitwise for one inlet connection, `math.fsum` per component over several, connection order), P the
  first inlet's, ĥ the seed; an owned variable reads its specification's value, else its seed so far, else 0.0,
  and the fixed ones and `ReseedValue.owned` are written into x0 (as std.flash's Q, F6-W5b4a-4). Not a per-model
  list; feed, machines, flash and `copy_inlet` keep their branches (their cases bitwise). P is the first inlet's,
  not P − ΔP: the start reads no parameter by name, and Newton closes the linear pressure row (the coverage
  heater has ΔP = 0). Alternative: P_in − `parameters["pressure_drop"]`. Reversible by: 9c9ab389.
- **DECISION F6-W5b6b-2 (WM): not built; ESCALATION F6-W5b6b-Q1.** C2 not met.
- **DECISION F6-W5b6b-3 (E-F6-13, default (iii)).** `units_v2/compile.py`: a binding mode other than `steady` is
  `mode_unsupported(<mode>)` (was `construct_unavailable(mode:dynamic, F6-WO5)`; `test_compile.py` updated). The
  route's `_builder`, before the factory: `execution.class` `cape_open` is `construct_unavailable(cape_open,
  X15)`; a manifest whose `modes` lack `steady` is `mode_unsupported(steady)` (D14's `cosimulation` declares
  `[dynamic]`; `construct_unavailable(cosimulation, TX)` is the dynamic run's, not built). Catalogue entry
  `mode_unsupported` (`not_supported`, args `[mode]`); docs-site refusals page regenerated; catalogue sha256
  8fa312da -> ef86c8fc re-pinned in the two `message_entry` fixtures. Alternative: the two unit checks in
  `units_v2.binding.admit`. Reversible by: 273e49ea.
- **DECISION F6-W5b6b-4 (ruling LINE07-W5b6a-Q2 (a)).** `registry._manifest_problem`: a v2 `unit_model` payload at
  `status` >= `implemented` without `coverage` is `/payload/coverage` (`extension_invalid`); the strict xfail lifted,
  the check test folded into one registry test (quarantined iff refused; `coverage_matrix.uncovered` then finds
  none). **`compiler_sha256` 51efffd4 -> b877dd33 (task 3, `units_v2/compile.py`) -> ff426b42 (task 4,
  `registry/__init__.py`)**; no test or fixture pins it (FB-04's compiler row in `test_f8_v2_route.py` is the live
  `compiler_sha256()`; it passes); `registry_sha256` ad21fbfe unmoved. Reversible by: 365cc896.
- **ESCALATION F6-W5b6b-Q1 (design lane; WM, finding F6-W5b3-F1).** A text instance parameter cannot reach the
  route: the v2 revision schema types every instance parameter as `quantity.schema.json` (`value: number`), so
  PMP-W with `work_model` = `{kind: dimensionless, unit: "1", value: "isentropic", ...}` is refused
  `schema_invalid(/instances/1/parameters/work_model/value)` by `parse`, before `_si`. And `std.pump`'s `coverage`
  (`std/machines.py`, read-only here) names no `work_model` (F6-W5b6a default (ii)), so the 4 WM triples stay
  `KeyError: 'work_model'` whatever the route does. Options: (a) a schema amendment (ADR; frozen §2.2): a text
  form for a structural parameter whose manifest `domain.values` lists strings, the route passing it through,
  the builder refusing a wrong value typed, and `work_model` in the pump's `coverage` (moves `machines.py`'s
  implementation sha: registry and FB-04 unit rows re-pinned); (b) a numeric encoding (index into
  `domain.values`; schema unchanged, unreadable revisions); (c) one unit id per work model (reverses
  F6-W5b3-3's union manifest). Engineer's choice if asked: (a). Nothing built; PMP-W keeps its `_builder` patch
  (`test_std_pump_water.py` untouched, F6S.A8 numbers as before).
- **Note (pre-existing, not this order's).** `tests/test_t05b_literal.py::test_b06_no_registered_policy_names_v2`
  fails at a69c7e99 as here (offenders `tests/f5/test_fluid_roots.py:74`, `tests/f6/probe_routing.py:41`, files
  this order does not touch); the battery does not run that file.
- **The measured matrix (task 5; `coverage-matrix.json` regenerated, only the 4 CYC rows changed).** As
  F6-W5b6a's table, with mixer and heater on coolprop-heos and iapws95 now V:

  | unit | coolprop-heos | iapws95 | pr-c1 | wilson-ig | cubic.pr |
  |---|---|---|---|---|---|
  | std.mixer | V | V | MC | MC | MC |
  | std.heater | V | V | MC | MC | MC |
  | std.pump | WM | WM | NL | WM | WM |

  **15 of 50 `VERIFIED`**; 35 misses: F1 17, C = 3 route refusal 6, WM 4 (Q1), POL 4 (F6-W4b1-F2), F2 2,
  F6-W5b4b-F1 1, F3 1. The 4 CYC cases: 1 attempt, CONVERGED; largest residual check heater/coolprop-heos
  `htr_energy` 1.14e-13 W against 1e-6. The 11 previously VERIFIED cases: converged state and certificate checks
  bitwise unchanged after tasks 1, 3 and 4 (sha256 of the state's float hex and of the checks document, per
  case, before and after; std.flash/coolprop-heos's FAILED likewise). WM on wilson-ig and cubic.pr would, given a
  `work_model`, presumably stop at F5-WO2's refusal as the compressor does there (not run).
- **C5 battery** (`~/.cache/line07/x08-w5b6b.sh`, a91f9584, pytest 62.9 min; ruff and format clean before it):
  `GATE f6-w5b6b registry=0 records=0 matrix=1 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; `matrix=1` is
  exactly the 35 misses above, each traced. 4837 passed, 28 skipped, 1 deselected, 16 xfailed (w5b6a: 4828, 17:
  +5 `test_route_start.py`, +4 `test_modes_refused.py`; the registry xfail lifted into the folded test);
  `SUMMARY slice_e2e PASS 8/8`; F0 PASS (M1 to M9); MSG check PASS (484 entries); read-only diff (verify phase
  material methods models std) vs a69c7e99 0 lines; `compiler_sha256` ff426b42; `registry_sha256` ad21fbfe.
- **Next (not this order's).** F6-W5b6c (E-F6-4 mutation controls, E-F6-9 from `coverage.specifications`, zero-flow
  `--check` wiring, D16's T-form reading). Design lane: ESCALATION F6-W5b6b-Q1 (WM).

## F6-W5b6c (E-F6-9 [gen] `--check`, the matrix and zero-flow checks in CI, E-F6-4 mutation controls), 2026-12-06 (base 77c724e8)

- **DECISION F6-W5b6c-1 (the generated cases' method).** `zero_flow_coverage --check` builds every case on the probe
  material (`tests/f6/probe_units.material`: water on `composed.iapws95-v1`, `ELEMENTAL-ref-v1`), the method every
  hand-built E-F6-9 test runs on, with the feed state `coverage.feed` names in that method's entry of
  `benchmarks/f6/coverage-bases.yaml` (`liquid` 350 K / 1e5 Pa; `vapour` 450 K / 1e5 Pa). The compressor, feed,
  flash, heater, mixer, sink and turbine are `VERIFIED` on it in the matrix; the pump (WM, F6-W5b3-F1), splitter and
  valve (POL, F6-W4b1-F2) are not and run on it as their hand-built cases do. Alternative: one case per method each
  unit is `VERIFIED` on (needs a material model per method; the generator's own Jacobian path is method-independent).
  Reversible by: `METHOD` and `_probe` in the script.
- **DECISION F6-W5b6c-2 (reading of "every specification set in `coverage.specifications`").** D2's schema (ADR 0065
  line 115) types the member `[Specification v2…]`: a list of rows, not of sets. The whole list is one set (empty for
  eight units; the heater's and flash's one `q_unit` duty row). Reading each entry as a set would give the eight
  units with `[]` no case at all. Reversible by: `Case.sets` in `_generated`.
- **DECISION F6-W5b6c-3 (the pump's `work_model`).** `coverage` cannot carry the structural string (F6-W5b3-F1), so
  a string parameter with a `values` domain that `coverage` omits gives one case per value: `std.pump` runs as
  `work_model=isentropic` and `=incompressible` (11 cases of 10 units). Alternative: refuse the pump as the matrix
  does (WM). Reversible by: `_parameter_sets`.
- **DECISION F6-W5b6c-4 (where the builders live).** The generated builder is one function in the script
  (`_generated`), not the eleven hand-built builders moved: it reads ports, multiplicities (`many` = two connections,
  as F6-W5b6a-3), forms' trigger ports, state points, routing and specifications from the registered manifest, and
  builds the unit with its descriptor's factory (`BUILDERS`). Two unit-shaped lines remain, both commented: the
  machines' `tie_isen_s` (x[isen_s] = the `in` point's first output) and the routed rows' names (`route_<port>_0`,
  `fls_h_<port>`). It imports the probe helpers from `tests/f6` (`probe_forms`, `probe_units`) as the hand-built
  tests do. The hand-built tests stay unchanged. `judge` now reports a form the case triggers that the unit does not
  contribute (`form <id> declared, not compiled`) instead of raising `KeyError` (the hand-built cases never reach it).
- **DECISION F6-W5b6c-5 (the matrix in CI).** `tests/f6/test_coverage_ci.py` runs `coverage_matrix --check`
  (`run("check", ...)`) on the built-in registry and asserts it clean, a strict xfail naming F5-WO2, F6-W4b1-F2,
  F6-W5b6a-Q1/F2/F3, F6-W5b4b-F1, F6-W5b6b-Q1, so it XPASSes (fails) when the matrix is clean. Its matrix runs share
  a memo of `run_case` keyed on (unit id, version, method id, version, the method's bases entry): an outcome is
  replayed only for identical inputs (the check's byte-identical regeneration of the committed table shows
  `run_case` deterministic); a mutated entry misses the memo and runs. The first matrix run in a session costs about
  60 s, each later one seconds. The zero-flow test runs `zero_flow_coverage --check` (about 41 s) and must pass; a
  second test is the generator's own mutation (the mixer without its form: `form mixer_dormant declared, not
  compiled` and `zero_flow_form_missing(unit, mix_energy)`). Alternative: no memo (about 4 min more per pytest run).
  Reversible by: the `memo` fixture.
- **E-F6-4 mutation controls (task 3; `tests/f6/test_coverage_ci.py`, committed files untouched).** Each runs
  `coverage_matrix --check` on the built-in registry and asserts exit 1 with the problem named: (a) the
  `composed.iapws95-v1` entry deleted from a temporary bases file: 42 misses (35 + the seven units `VERIFIED` on it),
  each row `{"reason": "no bases entry", "status": "missing"}`; (b) its `vapour` state removed: 41 misses (35 + the
  six `vapour` units; the flash, on `liquid`, stays `VERIFIED`), rows `bases entry lacks state vapour`; (c) the
  built-in run's first refused row (`std.compressor/coolprop-heos-v1/mat-v1`) with its `refusal` dropped
  (`verdict_rows` wrapped): `untyped refusal std.compressor/coolprop-heos-v1/mat-v1: None`. (a) and (b) also name
  `coverage-matrix.json differs from the regenerated table`. 3 passed, 82.8 s with the memo cold.
- **DECISION F6-W5b6c-6 (D16's T-form reading; log only, nothing built).** D16 and the sheet no longer ask for
  T-form variants. Quoted: ADR 0065 Amendment 6's review note (lines 640-642): "in D16, the sentence \"F6-WO5 builds
  the T-form variants first; the `h_mass` forms wait for the sheet\" is dropped with B-4, since the sheet is
  approved." D16 as it stands (394-397) names the T-form rows only as the **equations source** ("Design-approved
  now: the T-form rows of the legacy units they replace (SYN-001 units design §4, ADR 0051's thermal rows, ADR 0012
  D12's forms) and Q1.R1–R6 for the `h_mass` coordinate"). The two remaining mentions are conditional on a variant
  existing, not an order to build one: D16 "`std.pump`'s `incompressible` is V̇ΔP/η in both coordinates" and sheet
  §4.8 (line 200) "F6-WO5's T-form variant uses the same V̇ΔP row" (they fix the work row such a variant would
  use). The T-form path is the legacy units' (D17's freeze; `nTP-v1`), the registered `std.*` units name
  `conn:mat-v1` only, and ADR 0062 D11 forbids `nTP-v1` in an `h_mass` revision (LINE07 SL-18-R erratum); no line
  item plans a `std.*` T-form variant. Alternative: read sheet §4.8's sentence as an order and build an `nTP-v1`
  pump variant (needs a design ruling: a second registered manifest or a variant per definition). For the design
  lane: sheet §4.8's "F6-WO5's T-form variant" has no builder left; an erratum ("a T-form variant, if one is
  built, uses ...") would close it. Reversible by: a ruling that orders the variants (then a work order).
- **Task 5 (`test_b06`).** Failed on wp/X08 with two unexempted `phase_contract=` keywords:
  `tests/f5/test_fluid_roots.py:74` (`F5-W2a4-roots`, F5-W2a4) and `tests/f6/probe_routing.py:41`
  (`F6-W4b2-routing`, F6-W4b2); both rows added to `F5_EXEMPT_TESTS`, one keyword each pinned; `test_t05b_literal.py`
  13 passed. The file joins the battery's pytest list.
- **C6 battery** (`~/.cache/line07/x08-w5b6c.sh`, at 403794cc; ruff and format clean before it):
  `GATE f6-w5b6c registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`;
  `matrix=1` is the 35 traced misses unchanged (50 admitted, 15 `VERIFIED`). `zero_flow_coverage --check: PASS, 11
  cases of 10 std units ... judged 24, infeasible 28, failed 0; sheet §4.10 10 of 10 rows matched; §4.10 pid out of
  scope`. pytest 4855 passed, 28 skipped, 1 deselected, 17 xfailed (65.5 min; w5b6b 4837/16: +5 `test_coverage_ci.py`
  passing and 1 strict xfail, +13 `test_t05b_literal.py`); `SUMMARY slice_e2e PASS 8/8`; F0 PASS (M1 to M9); MSG
  check PASS (484); `git diff 77c724e8 -- src/` 0 lines; `compiler_sha256` ff426b42; `registry_sha256` ad21fbfe.
- **Next (not this order's).** F5-WO2; the design batch's rulings (F6-W5b6b-Q1, F6-W5b6a-Q1; sheet §4.8 erratum of
  DECISION F6-W5b6c-6).

## X08-R3 (`specific_enthalpy` row tolerance in `F6-compiled-v1`, LINE07-X08 ruling 4), 2026-12-07 (base 148aef39)

Build lane (`sonnet-implementer`). The ruling (`docs/derivations/F6-X08-batch-rulings.md` §4) is applied as written:
`_ROW_TOLERANCES["specific_enthalpy"] = 1e-6` (J/kg, absolute, relative 0, scale the nominal 2.0e5 J/kg) in
`src/openflowsheet/orchestrator/compiled_policy.py`; the probe policy `F6-W4b1-probe` is untouched. Commits:
policy and re-pins, xfail removal, matrix regeneration.

- **Policy sha.** `policy_sha256(F6_COMPILED_V1)` `b65f4377...7184` -> `bff135db...d033`
  (`tests/test_f8_route_policy.py`, `F6_COMPILED_V1_SHA256`, old value in its comment).
- **What moved (before/after run of `tests/test_f8_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`:
  535 passed before; 10 failed after the edit, all registered below).**
  - `tests/test_f8_v2_route.py`: the manifest's `policy_sha256` (and `check_policy_sha256`) are members of the
    structural document, so FB-04's `FB04_STRUCTURAL_FR2` and `FB04_STRUCTURAL_FR2_F3` strings moved
    (2 tests). Registered as `F6_COMPILED_V1_SHA256_BEFORE_X08R3`, restored by `_implementations_before_w4b3b`
    (the existing "move undone" pattern); the pinned strings are unchanged.
  - `tests/test_f8_fr2.py` (5 tests) and `tests/test_f8_v2_public.py` (`f8_1_2`): the "registrable" project policy
    deletes the v2 kinds the v1 kind registry refuses at registration (`registered: heat_rate, molar_flow,
    molar_flow_squared, pressure, temperature`); `residual_tolerances.specific_enthalpy` is now one of them, so
    `("residual_tolerances", "specific_enthalpy")` joins `V2_KIND_MEMBERS` in both files.
  - Fixtures `tests/fixtures/schemas/application_results/project_summary/{valid/two_revisions_one_job,
    invalid/missing_capability_id}.json` carry `policy_sha256` of `F6-compiled-v1`, emitted by a real response
    (`scripts/t07_schema_fixtures.py`): the battery's `test_t07_w5e_application_results.py::
    test_the_fixtures_are_what_real_responses_emit_today` caught it (the pre-edit surface run did not include that
    file); regenerated with `--write`, the diff is those two sha lines only (old -> new above).
  - No tolerance was edited in any test; no served surface digest moved (`test_t08_w2_*` and
    `test_m07a_surface_chain.py` pass unchanged).
- **INTERPRETED (design lane to confirm): the S-8 `dormant` variant.** FB-04 with the feed dormant ended typed
  `policy_unsupported_on_route(F6-compiled-v1,v2_compiled)` for want of this tolerance (F6-W4b1-F2). With it the
  public solve runs `completed` on `v2_compiled` (and `run_v2_compiled` returns `CONVERGED`). That is the ruling's
  own effect (the CF-2 zero-feed test is `VERIFIED`), but two tests pinned the old refusal:
  `test_e5_g11_s8_variants_are_refused_typed_and_never_run[dormant]` (entry dropped from `S8_PATHS`, new
  `test_x08r3_the_dormant_variant_is_completed_not_refused`) and
  `test_sl18f_1_a_dormant_feed_opens_dormant_and_reaches_the_label_rows` (was: raises `PolicyScalesError`; now
  asserts `CONVERGED` and that `feed#feed` is opened and evaluated). The SL-18e wording "S-8's five variants end
  typed, none `completed`" in `tests/test_f8_v2_public.py`'s docstring now holds for four.
- **CF-2.** The strict xfail of `test_cf2_fb04_at_zero_feed_under_f6_compiled_v1` is removed; it passes
  (`VERIFIED`).
- **POL triples** (`benchmarks/f6/coverage-matrix.json`, regenerated by `scripts/coverage_matrix.py --write`):
  `std.valve` and `std.splitter` x `composed.coolprop-heos-v1`, `composed.iapws95-v1`: each `CONVERGED`, 1 attempt,
  no failing check, `VERIFIED`; no `PolicyScalesError`. **Matrix: 19 of 50 admitted cases `VERIFIED` (was 15); 31
  misses (was 35).** The CI matrix test (`tests/f6/test_coverage_ci.py`) stays a strict xfail on the remaining
  misses; `F6-W4b1-F2` is dropped from its `FINDINGS` reason and from `METHOD`'s comment (the pump, F6-W5b3-F1,
  remains).
- **C5 battery** (`~/.cache/line07/x08-r3.sh` at the first commit's tree plus the fixture regeneration, ruff and
  format clean): the run before the fixture fix: `GATE x08-r3 registry=0 records=0 matrix=1 zeroflow=0 ruff=0
  format=0 docpages=0 pytest=1 slice=1 f0=0`; pytest 1 failed (the fixture test above, fixed afterwards and passing
  alone), 4855 passed, 28 skipped, 1 deselected, 16 xfailed (65 min); `matrix=1` is the 31 misses (19 of 50
  `VERIFIED`); F0 PASS (M1 50/50 to M9 42/42); MSG check PASS (484); read-only `git diff 148aef39 --` of `verify phase
  material methods models std units_v2 application`: 0 lines; `compiler_sha256` ff426b42 (unchanged).
- **OPEN: `SUMMARY slice_e2e FAIL 7/8`.** `scripts/slice_e2e.py` S-8 expects the "dormant turbine inlet" variant
  refused; it now runs `completed` on `v2_compiled` (the same effect as the two tests above). The script is not
  edited here: its S-8 is SL-18's acceptance wording, a design-lane statement (E-F8 S-8 "five variants refused").
  For the design lane: ratify that the dormant variant leaves the S-8 list (then the script's S-8 row and the
  SL-18e docstring change in a follow-up), or rule otherwise. Reversible by: reverting the policy commit.

## X08-R1 (LINE07-X08 ruling 1 with A1-A3: outlet triggers, E-F6-9 at every pattern, riders), 2026-12-07 (base 650e8ed5)

- **Step A** (DECISION LINE07-X08-R3-S8) 29d32b8c: `S8_ROWS` four refusal rows (`S8_PATHS` order); `check_s8`
  adds the dormant variant's completion row (committed, one job, `completed` on `v2_compiled`, no `internal_error`).
  `test_sl19_slice_e2e.py` + `test_f8_v2_public.py`: 88 passed. Slice 8/8: see the battery line below.
- **Step 0 (C1)**, `~/.cache/line07/r1-falsifier/r1_falsifier.py a` at 29d32b8c (not committed; kept instead as
  the mutation `test_x08r1_the_inlet_trigger_fails_checks_1_prime_and_2`): 156 judged, 92 with failing mole rows,
  34 failing = 19 rank (`mch_energy` x8 incl. turbine, `htr_energy` x5 incl. T sets, `mix_energy` x6) + 15 check-1'
  only; feed, sink, valve, splitter, flash 0. The FAIL/ok lines equal the checker's `r1_mode_a.log` line for line
  (smin column aside). Met.
- **Step 1** 1cfad036: `trigger {port: outlet}` (manifest + `contribute`) in mixer, heater, machines;
  `registry_sha256` ad21fbfe...f7bc -> c6a17144...f06e (std table 603ad181 -> 19c26885), fixture in the same
  commit; `compiler_sha256` ff426b42 unchanged. `SHEET_4_10` to S-1.
- **Step 2** c95beb69: checks 1, 1', 2, 4 at every pattern; check 3 where mole rows hold (`Report.unbalanced`);
  check 1' per A3 (fields labelled by a form on a one-connection port, labelled iff the connection's amounts are all
  `+0.0`); probes (`test.probe_*`) keep `infeasible`. `--check`: PASS, judged 52 (28 with failing mole rows), failed
  0, sheet 10 of 10. Hand-built: counts re-pinned (e.g. heater (16, 8, 0), flash (8, 6, 0) per set), mutation
  lists now include the outlet-dormant patterns; probe counts unchanged ((6, 4), (4, 4)).
- **Step 3** 61ca823e, **DECISION X08-R1-1**: the rider release state (which riders were released since the start
  or their target's seed) lives in `reactivation._RELEASED`, a `WeakKeyDictionary` by problem, because
  `application/` (where `V2Problem.mark_labelled` reads `riders`) is read-only for this order. Alternative: a field on
  `V2Problem` (cleaner; an `application/` edit). Reversible by: reverting 61ca823e. G6's hook is `_reads_flowing`.
- **Step 4** 0d602a6e, dc7d03d4, f520a203. **C3**: warm 0 -> 1 CONVERGED, 2 attempts, count 0 at screen, opening,
  reopen, residual, closure; final signature = cold; max |dx|/max(1,|x|) 5.55e-17. C2 (G3): S1 causal bitwise at
  x0; S2 not seeded at x0 (label 0.0); released once at attempt 1's opening, bitwise `Turbine.reseed` there
  (-2435349.093982983). **G6**: count 7 (opening 1, reopen 1, residual 5), all `turbine#isen`; CONVERGED, 3
  attempts. Label-kept mutation: count 53, now CONVERGED (was LINEAR_SOLVE_FAILED). W4b3's FB-04 C4 (no kind): start
  seeds S1 only, the restart seeds S2 by `t_seed`; CONVERGED, 3 attempts, count 0 (strict xfail kept, reason restated).
- **C4 before/after** (`phase.contract.solve` logged per call over `tests/f5 tests/f6`: before 221 calls at
  650e8ed5, after 222; 206 identical). Moves: (i) the reactivation warm-start tests above (cause: ruling 1).
  (ii) **ESCALATION X08-R1-Q1**: cold solves with every inlet dormant whose start leaves the outlet amounts not
  `+0.0` (`test_std_heater::..._dormant_inlet_label_is_bitwise_the_inlet`, `..._duty_into_a_dormant_inlet_is_a_conflict`,
  `test_std_mixer::..._all_inlets_dormant_label_is_bitwise_the_first`, `test_v2_certificate_forms` cf2/cf3/cf4/cf7
  heater and mixer): 1 -> 2 attempts (attempt 0 has no form; its first step zeroes the outlet; the flip opens it), and
  the root moves: ĥ_O is 1 ulp from ĥ_I (heater; mixer 1 ulp), so 4 tests FAIL (two bitwise-label tests; cf2 heater
  and mixer: `h_label` residual not `+0.0`, 0x3dd0... / 0xbdd0...). The ruling's "every converged result is unchanged"
  holds at roots, not on this path: the label row is entered at attempt 1 from attempt 0's ĥ_O and one Newton step
  leaves an ulp (A4's caveat, here on a label). Choice I would make: the label row's Newton step lands bitwise only if
  the restart opening writes the label (ĥ_O := ĥ_I) as the hook does for a release; that is a D8/contract decision
  (design lane). FB-04 and Q1.A9 (a), (c), `test_fb04_verified` are bitwise (in the identical set).
- **Other**: `test_coverage_ci.py` summary text re-pinned (52/28). Finding: with no `unit_code` kind (the C4
  mutation) `riders` is empty, so a stale `isen_s` would not be marked (mutation only). `test_f8_v2_public.py` module
  docstring still says "S-8's five variants ... none completed" (step A allowed no other edit).
- **Not done / where stopped**: X08-R1-Q1 open (4 failing tests above); battery result below.

## X08-R9 (LINE07-X08 ruling 11: the settle pass at a converged attempt; closes ESCALATION X08-R1-Q1), 2026-12-07 (base c707c87b)

- **Step A** 811f99a0, **DECISION LINE07-slice-tmp**: `scripts/slice_e2e.py` removes the work dir it made itself
  (`execute` wraps `_execute` in a `finally`); `--work` keeps today's behaviour. `/tmp/slice-e2e-*` count 1 before
  and after one run (the 1 is an older leak); `SUMMARY slice_e2e PASS 8/8`, unchanged.
- **Step 1** 16399ebe: `CompiledProblem.settle` (optional member) in `phase/contract.py`; the contract calls it, when
  the problem has it (`getattr`), on a CONVERGED attempt's `result.x` right after `solve_newton` and before `decide`
  (closure) reads it; `ContractResult` carries the settled x. Inert at that commit.
- **Step 2** 90c3159d: `V2Problem.settle`: per unit in compile order, its present label rows (`_swap`, row order),
  then its D8 `copy_inlet` ports' `h` (each connection of the port := the inlet's first connection's `h`); `x` itself
  when no bit changes, else a copy (the caller's array is never written). **DECISION X08-R9-1**: the copy rows are
  read from the units' D8 `reactivation` entries (`copy_inlet`), not from `_copies(unit, terms)`, because the probe
  topologies (`tests/f6/probe_forms.problem_of`) carry no `terms`; and only the `h` copy is settled (D8's
  `copy_inlet` names `h`; the splitter's `spl_p` copy is left to Newton). Alternative: every unit-coefficient copy
  row (P too). Reversible by: reverting 90c3159d's `_copy_rows`. The three strict xfails on F6-W5b1b-F1 and
  F6-W5b2b-F3 now pass and lost their markers. **Finding X08-R9-F1**: `test_f6s_a3_bitwise_from_a_start_away_from_zero`
  called `run_splitter(*CASES["SPL-0"], h_in=...)`, a TypeError the strict xfail hid since W5b1b; fixed.
- **Step 3** 000242b4: `sheet_method.STARTS` (0.0, -1e5, 1e6, 2.9e6, 1.5 ĥ_I); bitwise from every start: F6S.A3
  (SPL-0, SPL-Z), F6S.A5 (VLV-1..3), Q1.A9 (a)'s root, C5's dormant heater: 30 passed. `test_x08r9_settle.py` (6):
  with the member removed, `splitter.spl_h[1]`, `[2]` end at -2^-35 and `heater.h_label` at -2^-34 from 1e6, named;
  moves at settle targets only, one ulp each; `is` when nothing changes; a `zero` label to `+0.0` (from -0.0,
  5e-324, -3e5). Mutation with `settle` removed globally: 21 of the bitwise tests and the four X08-R1-Q1 tests fail.
- **Solve log** (pytest plugin wrapping `contract.solve`: test, call index, problem type, settle calls and the ids it
  moved, outcome, attempts, sha256 of x; `tests/f5 tests/f6`; c707c87b vs 000242b4; listing
  `~/.cache/line07/x08-r9-solvelog-diff.txt`): before 222 solves (4 failed: the X08-R1-Q1 four), after 266 (0
  failed; 44 new, all in this order's tests). Of the 222: 210 identical, 12 moved, 0 with a changed outcome or
  attempt count. Every move is one ulp at a settle target: `O~h` (label) in heater/mixer dormant tests
  (`test_f6s_a4_dormant_inlet_label...`, `..._duty_into_a_dormant_inlet_is_a_conflict`, `test_f6s_a2_all_inlets...`,
  cf2 heater/mixer, cf3, cf4 x2, cf7 heater/mixer), the far-start heater `O~h`, and the probe splitter root's
  `O1~h`, `O2~h` (copy). F5: 14 solves in `tests/f5`, all identical; 12 on F5 problems (TurbineToy, RootToy,
  DilutionPath, _FormedToy), settle calls 0; 2 are `V2Problem` (`test_family_scan`), settled, unmoved.
  `Fb04Problem` and `RoutedDrum` do not implement it (0 calls). E-F6-9: `zero_flow_coverage --check` PASS, judged
  52, infeasible 0, failed 0.
- **Digests**: `compiler_sha256` ff426b42 and `registry_sha256` c6a17144 unchanged (nothing to register);
  read-only diff (`verify material methods models std`) vs c707c87b empty; T08 W2 surface suites + M07a 194 passed.
- **Not applied** (the orchestrator's): texts 7-9 (ADR 0065 D7) and S-3 (sheet §5.2).
- **Battery (C5)** at 74774165 (`~/.cache/line07/x08-r9.sh`, log `~/.cache/line07/x08-r9.log`): `GATE x08-r9
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4897 passed, 28
  skipped, 12 xfailed, 0 failed (X08-R1: 4854 passed, 4 failed, 15 xfailed; +43 = the 4 fixed, the 3 un-xfailed, 36
  new); `SUMMARY slice_e2e PASS 8/8` (`/tmp/slice-e2e-*` still 1 after it); F0 PASS; matrix 19/50 VERIFIED, as at
  X08-R1 (E-F6-4's open case half, strict xfail); MSG check PASS; read-only diff 0; `compiler_sha256` ff426b42.

## X08-R2 (LINE07-X08 ruling 2: Q1.A9 (b) on a formation-enthalpy water store; ruling 3: (c)'s counted xfail retired), 2026-12-07 (base 3037e132)

- **Store (ruling 2).** Reused F4's record, no new fixture: `tests/f4/compose_support.py::water_with_formation`
  (s05's H2O plus l01's `formation`, Δf h°(ig) = -241 822 J/mol, ATcT 1.112, and its `sources`), registered in the
  leg's in-memory project store; FB-04's revision has H2O's `record` replaced by that SHA (c6789530...). Composed on
  `ELEMENTAL-ref-v1`: anchor `ig` (from the formation entry), h_ig(T°) = 45 902.570 J/mol, shift -287 724.570 J/mol;
  notices `entropy_datum` only, no `anchor_*` (`test_c2_the_formation_store_composes_on_its_formation_anchor`). The
  fb04 leg's shift is -h_ig exactly (datum 0). The l01 value differs from s10's -241 824.62 J/mol named in the ruling's
  fallback; the ruling reuses F4's record first, so no s10 copy was made.
- **ĥ_S1 at the warm opening (n = 1, 300 K, 101 325 Pa), bitwise its causal evaluation on both legs:** formation
  -15 858 496.364 994 77 J/kg (|ĥ| > 1.3e7: floor met; expected about -1.586e7); fb04 -2 435 326.640 292 370 J/kg. S2's
  restart seed: formation -15 858 518.818 685 368, fb04 -2 435 349.093 982 983 J/kg, each bitwise `Turbine.reseed`.
- **Both legs:** warm opening count 0, CONVERGED in 2 attempts; warm root `SAME` as cold, max rel dx 5.55e-17,
  signature equal, no label read at any site.
- **Mutation (label kept).** formation: count 1, EVALUATION_ERROR at the opening, no attempt; DomainError text
  `opening: turbine#in: no root in [273.16, 1273.15] K: r = -204087.74109944195 at the box end 1273.15 K`. fb04:
  CONVERGED, count 53 (count ≥ 1; no floor, no domain refusal on this leg, as ruled).
- **DECISION X08-R2-1:** the refusal assertion is the ruling's form (outcome EVALUATION_ERROR, no attempt, the message
  the opening's DomainError: `turbine#in: no root in [273.16, 1273.15] K`), not the old xfail body's substring
  `out_of_domain`, which the measured text does not contain (the point solve's box refusal is a `PointSolveError`
  wrapped in `DomainError`; `contract.solve` maps only a `DomainError` at the opening to EVALUATION_ERROR). Alternative:
  require the code token, which needs a `src/` change (STOP under this order). Reversible by: editing the one assert.
- **Ruling 3.** `test_q1_a9_c_mutation_keeping_the_label_counts_or_is_refused` deleted; the E-F6-7 table's row cites
  the ruling. (c-r) not built: (c) is hand-assembled (`test_std_flash.run_t`; the route refuses `{derived}` targets,
  F6-W5b2b-F2), so a V -> `std.heater` -> sink variant is a second three-unit hand assembly; optional, left out.
- **E-F6-7 rows at X08-R2, all passing** (`-rA`, 21 tests): (a) probe splitter, `std.splitter`, the root from the
  probe's cold start and from every start (5); (b) warm opening count 0 [fb04, formation], formation composes, floor,
  `SAME` [fb04, formation], mutation counts [fb04, formation], mutation refused out of domain; (c) count 0 / `SAME`,
  restart ĥ_V bitwise, mutation fails the bitwise seed. No E-F6-7 row is open; the table's older ids at a6a2577c
  (`..._by_the_turbine_counter_0`, `..._counts_and_is_refused_out_of_domain`) are the renamed tests above.
- **C4.** `git diff 3037e132 -- src/` empty (0 lines). Tests only: `tests/f6/test_reactivation.py`,
  `tests/f6/test_reactivation_flash.py`; `compose_support.py` unchanged.
- **Battery (C5)** at 380c346d (`~/.cache/line07/x08-r2.sh`, log `~/.cache/line07/x08-r2.log`): `GATE x08-r2
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4903 passed, 28
  skipped, 9 xfailed, 0 failed (X08-R9: 4897 passed, 12 xfailed; +6 passed = the 2 un-xfailed plus 4 new formation-leg
  tests; -3 xfailed = those 2 plus the deleted (c) one); `SUMMARY slice_e2e PASS 8/8`; F0 PASS 9/9; matrix 19/50
  VERIFIED, as at X08-R9 (E-F6-4's open case half); MSG check PASS; `git diff 3037e132 -- src/openflowsheet` 0 lines;
  `compiler_sha256` ff426b42 (unchanged).

## X08-R4 (LINE07-X08 ruling 5: the per-slot molar enthalpy channel; routed reads by slot; F6-W5b4b-F1), 2026-12-07 (base aae728dd)

- **Channel (step 1, 6687b16d).** `PointEvaluation.phase_enthalpies` (h_p per slot, signature order, J/mol, the
  quantity `<label>.h` carries) and `phase_enthalpy_rows` (dh_p/d(inputs), `phase_amount_rows`' layout), `repr=False,
  compare=False`, filled at the three `phase_amounts` sites: the composed π = 1 path (`<family>.h` evaluated beside the
  outputs when not one; each output's value and row are its own in `_evaluate`), the C = 1 two-phase path and the
  native face (every slot, the chain's second included), each by `<family>.h`'s own `output_partials` and row formula.
- **C1 (i)** `tests/f6/test_phase_enthalpies.py` (5 passed): `phase_enthalpies[k]`, its row bitwise `<label_k>.h` and
  its row, and the sequential sum of `phase_amounts[k]` bitwise `<label_k>.n`, on iapws95 TP (π = 1, VAPOR), iapws95
  PH two-phase and coolprop-heos PH two-phase (FB-04 `isen`, VAPOR+LIQUID, both named), the sheet method at C = 3
  (350 K, 1 bar, both named), the cubic PR face (PR-LL W/H, 300 K, 5 bar: FLUID named, FLUID.2 unnamed).
- **C2 (ii)** (ffb84f42) at E-F6-10 (e) (PR-LL W/H, z = (0.5, 0.5), 5 bar; 300 K the opening, 301 K the set solve),
  both slots, steps (1e-6, 1e-6 mol/s, 1e-3 K, 1 Pa): **worst relative difference 4.26e-7** on the columns the
  quotient resolves (T, P; the worst is dh/dP, about 2 ulp of h over 2 Pa). The amount columns are +0.0 exactly
  (binary, two phases, fixed T, P: Gibbs' phase rule fixes the phase compositions): row (≤ 2.7e-12) and quotient
  (≤ 5.5e-6 = 3 ulp(h)/2e-6) both within the rounding floor 8 ulp(h)/(2 step), worst 0.375 of it; at a 1e-3 mol/s step
  the quotient is 3.64e-9. **DECISION X08-R4-2:** the amount columns are judged against the rounding floor, not by
  relative difference (a relative measure of a zero derivative is FD noise over noise: with the amounts test's floor
  max(|fd|, 1e-3) it reads 5.5e-3, with 1e-3 max|fd| 2.92e-5). Alternative: a fixed absolute floor in J/mol per mol/s.
  Reversible by: the test's two floor asserts.
- **Readers (step 3, 07d6a548).** `V2Problem._routed`'s `fls_h` rows: n_p = `phase_amounts[slot]` summed from +0.0
  (`<label>.n`'s value), dn_p = Σ_c `phase_amount_rows[slot][c]`, h_p and dh_p from the channel. `_flash_start`'s port
  flows and the `phase_outlet` seed: `reactivation.slot_enthalpy_flow` (fsum n_p h_p by slot). **DECISION X08-R4-1:**
  the feed start (`v2_compiled_run.py`, std.feed branch) and the `feed_spec` seed read an opened point's every slot from
  the channels and a declared-phase point's one slot by name (`reactivation.point_enthalpy_flow`; a declared-phase
  point has no channel, ruling 5 fills it where `phase_amounts` is). Alternative: fill the channel at the declared
  path too (a further `model.py` change). Reversible by: 07d6a548's two feed hunks. `units_v2/compile.py:365` unchanged:
  a `single` chain's candidates are its heads (FLUID), each with `<slot>.n`, so the selection holds.
- **C3 (iii): named misses beyond the channel; strict xfail kept** (`raises=AssertionError`, citing these). The route
  now solves E-F6-10 (e) (CONVERGED, 3 attempts; F6-W5b4b-F1's KeyError gone) but the certificate is FAILED
  (`false_success_detected`), `vapor=FLUID.2;liquid=FLUID+FLUID.3`, drum 386.45 K with three phases:
  - **Finding X08-R4-F2 (design lane; a residual).** `std.feed`'s `feed_h` (`std/feed.py:143-145`) is ṁĥ −
    `enthalpy_flow(point, point.slots)`, n·h over the point's slots by output name, the chain's head only. At 300 K
    the feed point opens (FLUID, FLUID.2), h_p (-30 983.29, -45 562.39) J/mol, n_p (0.50020, 0.49980): the full Ḣ/ṁ is
    -734 614.78 J/kg, the residual's -297 487.66 J/kg (FLUID only), and the drum, at that ĥ and Q = 0, lands at
    386.45 K, three phases. Outside this order's files (STOP): every unit residual reading `<slot>.n`, `.h` over
    `point.slots` has the same gap at a `single` chain.
  - **Finding X08-R4-F1 (design lane; the verifier).** `verify/v2_certificate.py:556-568` (DECISION F6-W5b4b-3's
    guard) refuses `fresh routing refused: flash#drum outputs no n, h of FLUID.2`, and `:597` reads the `fls_h` rows
    by name: the certificate's own routed reads need ruling 5's switch too. Outside this order's files (STOP). With
    F1 fixed the certificate would grade the F2 state, so F2 decides (iii).
- **Matrix row** `std.flash` @ `cubic.pr-v1`: was `error` `KeyError: 'FLUID.2.n'`; now runs (solves) and misses on
  X08-R4-F1/F2; `coverage-matrix.json` regenerated (DECISION X08-R4-3: a derived table, X08-R3's pattern;
  `test_coverage_ci.FINDINGS` names X08-R4-F1, F2 for F6-W5b4b-F1): the case is FAILED, CONVERGED in 1 attempt,
  failing exactly the 2 `fls_h` and 6 `route_*` rows (F1). **19 of 50 VERIFIED (unchanged; not the 20 hoped for).**
- **C4 (iv).** Solve logs over `tests/f5 tests/f6` (harness `~/.cache/line07/x08-r4-scratch/plugin`, X08-R9's, x as
  hex and sha256): before (aae728dd) 270 solves, after (07d6a548) 273; **all 270 before solves bitwise, in order, per
  test** (`align.py`); the 3 extra are the new E-F6-10 (e) route solve and the matrix's `std.flash`@`cubic.pr-v1` case
  in `test_coverage_cases` and `test_coverage_ci` (CONVERGED, 1 attempt). **`compiler_sha256` ff426b42 -> f4e05107**
  (26c7a4c2; cause `material/model.py` in `COMPILER_MODULES`, LINE07-W5b6a-Q2 (a)); `registry_sha256` c6a17144 unmoved.
- **Battery (C5)** at b4d88ef0 (`~/.cache/line07/x08-r4.sh`, log `~/.cache/line07/x08-r4.log`): `GATE x08-r4
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4909 passed, 28
  skipped, 9 xfailed, 0 failed (X08-R2: 4903, 9; +6 = the new channel tests; xfailed unchanged since (iii) stays a
  strict xfail on X08-R4-F1/F2); `SUMMARY slice_e2e PASS 8/8`; F0 PASS 9/9; matrix 19/50 VERIFIED; MSG check PASS;
  `src/` diff vs aae728dd outside the allowed files 0 lines; `compiler_sha256` f4e05107 (registered). A first battery
  run was stopped before its end when the after-log showed `test_check_on_the_builtin_registry` failing on the stale
  table (fixed by 5e363b9b).

## X08-R5 (LINE07-X08 ruling 6: a choice parameter as a JSON string; `std.pump` coverage `work_model`), 2026-12-07 (base 9b3fcd88)

- **Branches.** In-scope step 1 on `wp/X08` (cc13028a). Everything that depends on the STOP below is on the local
  branch `wp/X08-r5-config` (cc13028a..HEAD: 4392dee4, 2f70dfc7, 1c587946, 81f3870e, 107491b7 and this log), for the
  orchestrator to fast-forward `wp/X08` to or drop.
- **STOP X08-R5-S1 (`src/openflowsheet/compile/structure_v2.py`, not on the edit list).** PMP-W from a revision
  document raised `AttributeError: 'str' object has no attribute 'items'` in `configuration_document` (it reduces
  each instance parameter with `quantity.items()`), called by `_compile` -> `configuration_sha256`. Proposed reading,
  isolated in 4392dee4: a choice parameter's string stays as given in the configuration document (it selects rows,
  pins nothing; v1's rule "the revision minus every pinned value"). Alternatives: drop it (the value re-enters through
  the unit's `declaration_sha256` anyway), or reduce it to `{"kind": "dimensionless"}` (needs the manifest). No
  existing document carries a string, so no `configuration_sha256` moves under any of them. `compiler_sha256`
  f4e05107 -> 4de60e06 (structure_v2.py is in `COMPILER_MODULES`); pinned nowhere (only cited in a docstring of
  `tests/f6/test_phase_enthalpies.py`).
- **Edit outside the list (scripts/, reported).** 2f70dfc7: `coverage_matrix.case_revision` passes a `coverage`
  string as given; `zero_flow_coverage._parameter_sets` reads it and keeps one case per value of a string `domain`
  (F6-W5b6c-3), so its output is identical before and after (11 cases of 10 units, judged 52, PASS).
- **DECISION X08-R5-1 (refusal params).** `parameter_quantity_invalid` has no catalogued args; the route's refusal
  carries `{instance, parameter}` as `parameter_not_manipulable` does. The check is `_parameter_refusals` in
  `v2_compiled_run.py`, before the factory; an undeclared name with a quantity is admitted as before. Reversible by:
  cc13028a.
- **DECISION X08-R5-2 (`_si`).** `_si` stays `-> float` (its molar-mass caller); `_parameter` wraps it and leaves a
  string. `UnitTerms` gets the numeric parameters only (its type and docstring say so; under the old `_builder` patch
  the pump's held no `work_model` either). Reversible by: cc13028a.
- **C1.** 44 committed v2 revision documents (`git ls-files tests benchmarks`, `.json/.yaml/.yml` with
  `schema_version: 2` and `instances`: 3; plus the 41 patch fixtures of `tests/fixtures/schemas/v2/{process_revision/
  invalid,refusals}` applied by `test_f2_revision_v2._patched`): 35 parse, 9 refused; before and after lists
  byte-identical (`~/.cache/line07/x08-r5-scratch/{before,after}.txt`, script `fixture_hashes.py` there).
- **C2.** PMP-W from the revision document, no patch: incompressible W 9934.210037875726 W, isentropic W
  9912.552011103835 W, T_s 300.2002949234035 K, both CONVERGED VERIFIED; identical reprs and identical sha256 of the
  solved x's float hex (3d75858a..., b28f6f4c...) to the patched run at 9b3fcd88. Mutation: |d| 21.66 W both ways.
- **C3.** `tests/f6/test_x08_r5_choice_parameters.py`: string outside `values`, string on `p_spec`, quantity on
  `work_model` each `V2RunRefusedError((parameter_quantity_invalid(instance=pump, parameter=<name>),))`; an empty
  string is `schema_invalid(/instances/1/parameters/work_model)`.
- **C4 (matrix 19 -> 20 of 50).** WM triples: iapws95 VERIFIED (1 attempt; `mch_work` -5.7e-14 against 1e-6);
  coolprop-heos FAILED, EVALUATION_ERROR before the first attempt: **finding X08-R5-F1**: the coverage case's p_spec
  1e7 Pa is outside composed.coolprop-heos-v1's TP-flash domain [100, 5e6] Pa at `unit#isen` (the incompressible
  model there converges but its `stream_point.O1` is refused likewise); wilson-ig-v2 and cubic.pr-v1 refused
  `construct_unavailable(flash:multicomponent, F5-WO2)`. Registry: `std` table 19c26885 -> 7c4c1841,
  `registry_sha256` c6a17144 -> 22dd895d (81f3870e); no served digest moved (surface digest 20 passed).
- **C5 battery** at 107491b7 on `wp/X08-r5-config` (`~/.cache/line07/x08-r5.sh`, log `~/.cache/line07/x08-r5.log`;
  ruff and format clean): `GATE x08-r5 registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0
  slice=0 f0=0`; `matrix=1` is the 30 misses above. pytest 4915 passed, 28 skipped, 9 xfailed, 0 failed (72.5 min;
  X08-R4: 4909; +6 = `test_x08_r5_choice_parameters.py`); `SUMMARY slice_e2e PASS 8/8`; F0 PASS 9/9; MSG check PASS;
  `src/` diff vs 9b3fcd88 outside the allowed files 25 lines, all `compile/structure_v2.py` (STOP X08-R5-S1);
  `compiler_sha256` 4de60e06.
- **Open for the orchestrator.** STOP X08-R5-S1 (take 4392dee4 or rule another reading); finding X08-R5-F1 (coverage
  p_spec against coolprop-heos's domain: a design-lane choice of the case or of the bases, not this order's). 7-6 and
  7-7 still gate the merge.

## X08-R8 (LINE07-X08 ruling 9: the phase check on a degenerate support; finding F6-W5b2b-F4), 2026-12-07 (base 528ec6bb)

Brief `docs/briefs/LINE07-X08-R8.md`. Build lane, one engineer. Commits cf717536 (step 1, `verify/phase_check.py`),
79d0698b (step 2, tests); this entry (step 5). No digest moved (step 4 empty).

- **Established (step 1).** Before this order the only defective case was a `split` method with a face at a
  one-component support: `phase_check` sent it to the C = 1 path, which asked `evaluate_phase` for `lnphi_<c>`
  (native compositions serve `h, s, v` only). A `single` method at a one-component support was already judged on its
  face (`_roots`), a faceless one by the frozen protocol, and every support > 1 by `_many` on the face. `_many` at a
  partial support already keeps absent components out of every logarithm and trial: `equilibrium` takes
  ln x_i only where x_i > 0, `_closed_forms` gives W_i = 0.0 for x_i = 0, `recheck_witness` skips x_i = 0 or w_i = 0,
  and `_ln_phi`'s root choice masks n > 0. `_many` is unchanged.
- **DECISION X08-R8-1 (where the one-component face test lives).** The split face's answers at a one-component
  support are `_models` (each model of the face evaluated once at the point's amounts in the face's order, a −0.0
  normalised to +0.0, its one root; every face model no active label names an inactive candidate) feeding the existing
  scalar judge (`_stability`, the C = 1 body), not a branch inside `_many`. Reason: ruling 9's argument makes the
  reduced test at one component the scalar test, tm* = ln φ_trial − ln φ_ref, which is the C = 1 body; `_many` would
  need per-phase compositions the C = 1 states do not carry and refuses `exact` without composition-free K. A
  `single` method keeps `_roots`, so its results stay bitwise. Reversible by: cf717536.
- **DECISION X08-R8-2 (the balance row at a partial support).** `_many`'s `balance` keeps an absent component's
  per-component error Σ_p n_p,i − 0.0: it is exactly 0.0 at a consistent state and is the one row that catches a phase
  holding a component the point lacks. Read as a check on the state, not a residual of the solved system (64-a's
  "every residual and sum"). Design-lane review wanted. Reversible by: restricting `errors` to the support in `_many`.
- **C1.** Pure B at 359 K (heater T mode, sheet C = 3, the finding's case): `htr_out#xp` signature, amounts, balance
  pass, `equilibrium` `not_applicable` (π = 1), `spec` `not_applicable` (the XP point is TP), `stability` pass, claim
  `exact`, tm* = 0.02791837396534924 (VAPOR against LIQUID); `VERIFIED`. FLS-B75's drum (one component, PH, π = 2):
  all six pass, `equilibrium` 0.0, `spec` 1.8189894035458565e-12 W, `stability` "no inactive candidate answered"
  (both models active); its feed (TP, π = 1) `stability` tm* 2.004539250712101. `test_f6s_a6_pure_b_drum_certifies`
  `VERIFIED`, strict xfail removed.
- **C2.** A + C, B absent, drum at 350 K through the route (`tests/f6/test_x08_r8_degenerate_support.py`): all six
  pass, `equilibrium` 8.881784197001252e-16, `spec` 0.0, `stability` tm* −8.326672684688674e-17 (≥ −τ_tm), `exact`
  by the closed forms; `VERIFIED`. No ln 0: the route and the certificate run under `np.errstate(all="raise")`, the
  verifier's `math.log` raises on 0.0 by itself, and the guards above. The face's own x ln x (`x08_methods`, masked
  under its own `errstate`) is the method's, not the verifier's.
- **C3.** Pure B held `LIQUID` at 361 K (T_sat(P_r) = 360 K), claim `exact`, stable: `stability` `fail`, "witness
  VAPOR (tm* = -0.027763701533408958)"; the only failing row. Controls LIQUID at 359 K and VAPOR at 361 K pass.
- **C4 (step 3).** Dumps of every `phase_check` result over `pytest tests/f5 tests/f6` (plugin
  `~/.cache/line07/x08-r8-scratch/pcdump.py`, `-p pcdump`; `before.jsonl` at 528ec6bb, `after.jsonl` at 79d0698b,
  diff `pcdiff.py`, `diff.txt`): before 280 calls, 1680 results, 1494 at a full support (C = 1: 924, C = 2: 84,
  C = 3: 486). After: the 280 calls identical in key; 1494 full-support results bitwise (`repr` of every float, every
  reason); at the 31 calls at a C = 3 one-component support, 93 results unchanged (signature, amounts, balance) and 93
  changed, all `unsupported` (`lnphi_H not served by a native composition`) -> 61 `pass`, 32 `not_applicable`,
  0 `fail`; no partial support in the before set. 8 new calls (the new tests). pytest before 697 passed, 9 xfailed;
  after 704 passed, 8 xfailed. `tests/f5/test_phase_check_c1.py` unchanged and passing.
- **C5 battery** at 79d0698b (`~/.cache/line07/x08-r8.sh`, log `~/.cache/line07/x08-r8.log`): `GATE x08-r8
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; `matrix=1` is the
  same 30 misses as X08-R5 (120 triples, 50 admitted, 20 VERIFIED; the miss list unchanged, no triple moved). pytest
  4922 passed, 28 skipped, 1 deselected, 8 xfailed, 0 failed (71.5 min; X08-R5: 4915 and 9 xfailed; +6 new tests,
  +1 the converted strict xfail); `SUMMARY slice_e2e PASS 8/8`; F0 PASS 9/9; MSG check PASS; `src/` diff vs 528ec6bb
  outside the allowed files 0 lines; `registry_sha256` 22dd895d and `compiler_sha256` 4de60e06 unchanged; no served
  digest moved (step 4: nothing to re-pin).
- **Open for the orchestrator.** DECISIONs X08-R8-1 and X08-R8-2 for the package's `reviewer` pass (ruling 9 says
  `verify/`, so `reviewer`). C1's wording: at the finding's own point (TP, π = 1) `equilibrium` and `spec` are
  `not_applicable`, not `pass`; both are evaluated and pass at FLS-B75's one-component drum.

## X08-R7 (LINE07-X08 ruling 8: the refused stream point at a saturated pure-fluid outlet; finding F6-W5b6a-F3), 2026-12-07 (base 015276cd)

Brief `docs/briefs/LINE07-X08-R7.md`. Build lane, one engineer. Commit 3a20e351 (step 1, the reproducer
`tests/f6/test_x08_r7_saturated_point.py`); this entry (steps 2, 3). **Outcome C3b: STOP, ESCALATION X08-R7-Q1; no
`src/` change.** Scratch `~/.cache/line07/x08-r7-scratch/` (`diag.py`, `diag2.py`, `optb.py`, logs).

- **Step 1 (measured).** `std.flash` x `composed.coolprop-heos-v1` through `coverage_matrix.run_case`: CONVERGED, 1
  attempt, FAILED by `stream_point.O1` only. Outlets from the run (n mol/s, ĥ J/kg, P = 5e5 Pa): O1 (vapour)
  n = 0.46136155477233404, ĥ = -18883.681611736083; O2 (liquid) n = 0.538638445227666, ĥ = -204853.35413673433.
  The method at P: T_σ = 288.8846394202847 K, ĥ_V,σ = -18883.681611736083, ĥ_L,σ = -204853.3541367343 (Ḣ_p,σ/ṁ);
  ĥ(O1) − ĥ_V,σ = 0 ulp, ĥ(O2) − ĥ_L,σ = 0 ulp. The stream point on the verifier's fresh model at ĥ + k ulp:

  | k | O1 | O2 |
  |---|---|---|
  | 0 | **refused** | pass, LIQUID, 288.88463942028477 K |
  | +1 / +4 / +16 | pass, VAPOR, 288.8846394202847(7) K | pass, VAPOR+LIQUID, T_σ |
  | −1 / −4 | **refused** | pass, LIQUID, 288.884639420284(7/66) K |
  | −16 | pass, VAPOR+LIQUID, T_σ | pass, LIQUID, 288.88463942028443 K |

  Every refusal: `openflowsheet.compile.spec.DomainError: stream_point:<id>: LIQUID at saturation: dormant_state:
  composition undefined`, raised by `material/model.py:585` `_flash` from the `FlashError` of
  `phase/fixed_set.py:145` `solve_fixed_set` (the residual loop "the spec row over the phases at their amounts"); the
  message is the provider's `thermo/coolprop_heos.py:1055` dormant refusal. iapws95's same case (control): all 14
  points pass (O1 at 0, +k VAPOR, at −k VAPOR+LIQUID; O2 at 0, +k VAPOR+LIQUID, at −k LIQUID).
- **Step 2 (the layer and the cause).** Not CoolProp, not the adapter's guard, not a band: the delegating C = 1 path of
  `phase/`. At O1 the spec target ṁĥ = -888.923670788725 W is one ulp (1.137e-13) below Ḣ_V,σ = n·h_V(T_σ), the
  round trip ĥ = Ḣ_V,σ/ṁ, then ṁĥ, losing it. `phase/flash.py` `discover` sees r_V = Ḣ_V,σ − ṁĥ = +1.137e-13 > 0 and
  r_L = −8754.27 < 0 and admits {VAPOR, LIQUID} (correct in exact arithmetic: the liquid amount is
  n·r_V/(Ḣ_V,σ − Ḣ_L,σ) ≈ 6e-18 mol/s > 0). `solve_fixed_set`'s lever rule β = (ṁĥ − Ḣ_L,σ)/(Ḣ_V,σ − Ḣ_L,σ) rounds to
  1.0 exactly (1 − β ≈ 1.3e-17 < 2^-54), so the second amount total − β·total is exactly 0.0, and the residual loop
  evaluates LIQUID at n = (0.0,), which every provider refuses as dormant (ADR 0001 D3.1). The same at −1 and −4 ulp;
  at −16 1 − β = 4.4e-16 and both amounts are positive. The lever rule's first slot can never round to zero (ṁĥ > Ḣ_L,σ
  gives a nonzero difference), so only the vapour side fails: O2 cannot. iapws95 escapes by luck of the round trip
  (r_V = 0.0 exactly at O1, so `discover` returns VAPOR alone). Ruling 8's premise holds: O1 is in the method's domain,
  the PH problem is well posed there, and the refusal is the method's, not the verifier's.
- **Step 3 (decision by ruling 8): STOP.** Every fix I can see needs a rule the design lane has not made:
  (a) compute the amounts from the residuals (n_L = n·r_V/spread): positive whenever `discover` admits two phases, but
  it moves the bits of every C = 1 two-phase PH/PS amount (and Σ n_p = n no longer holds bitwise), so certificates
  move; (b) a lever amount of exactly 0.0 reduces the set to the other phase (the point is the saturated single phase):
  a boundary-classification rule, though it can change only points that are refused today (every provider refuses a
  dormant phase), so every certificate that exists stays bitwise by construction; (c) carry an active slot at +0.0
  with sheet C4's inactive outputs: a new convention for an active phase of zero amount (per-phase ĥ would be 0/0 in
  `output_partials`).
- **ESCALATION X08-R7-Q1 (design lane: `phase/` C = 1, the boundary of the two-phase set).** Which of (a), (b), (c)?
  My choice would be (b), placed in `discover` or at the top of `solve_fixed_set` by the lever rule's own amounts, as
  the one that changes no evaluating point. Scratch probe without a `src/` edit (`optb.py`, a monkeypatched
  `phase.flash.discover` applying (b)): the coolprop-heos case becomes `VERIFIED` (largest residual
  `residual.unit.fls_h_vapor` −1.137e-13 against 1e-6), iapws95 stays `VERIFIED`; (b) fired once, at the O1 point.
  Needed to decide: the reading of ruling 8 for a point whose exact-arithmetic state is two-phase with a liquid amount
  below the double's resolution of n. Until ruled the triple stays a recorded FAILED; F6-W5b6a-F3 stays in `FINDINGS`.
- **DECISION X08-R7-1 (the reproducer is `bitwise_baseline`).** The refusal turns on one ulp of CoolProp's output, so
  the test module carries `@pytest.mark.bitwise_baseline(row="X08-R7")` (runs on Linux x86_64/aarch64 only, as
  X07a ruling P2's other bitwise rows); off those platforms a strict xfail could XPASS on a different rounding.
  Reversible by: dropping the `pytestmark` line.
- **C4 battery** at 523bb5dd (`~/.cache/line07/x08-r7.sh`, log `~/.cache/line07/x08-r7.log`): `GATE x08-r7
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; `matrix=1` is the same
  30 misses as X08-R8 (120 triples, 50 admitted, 20 VERIFIED; no triple moved). pytest 4925 passed, 28 skipped,
  1 deselected, 9 xfailed, 0 failed (71.1 min; X08-R8: 4922 and 8 xfailed; +3 new tests, +1 the new strict xfail);
  `SUMMARY slice_e2e PASS 8/8`; F0 PASS 9/9; MSG check PASS; `src/` diff vs 015276cd 0 lines; `compiler_sha256`
  4de60e06 unchanged; no digest moved, nothing to re-pin.

## X08-R6

Base ce13b94b. Grid of LINE07-X08 ruling 7 (z_light = H2 = N2 = Ar = CH4, NH3 = 1 - 4 z_light), measured with `coverage_matrix.measure` on composed.pr-c1-v1 (scratch `~/.cache/line07/x08-r6-scratch/grid.py`, output `grid.out`). Precedence order.

| z_light | P / Pa | T / K | measured phase set |
|---|---|---|---|
| 1e-05 | 5000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 5000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 5000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 10000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 10000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 10000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 30000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 30000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-05 | 30000000.0 | 350.0 | ['VAPOR'] |
| 1e-06 | 5000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 5000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 5000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 10000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 10000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 10000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 30000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 30000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-06 | 30000000.0 | 350.0 | ['VAPOR'] |
| 1e-07 | 5000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 5000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 5000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 10000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 10000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 10000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 30000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 30000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-07 | 30000000.0 | 350.0 | ['VAPOR'] |
| 1e-08 | 5000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 5000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 5000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 10000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 10000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 10000000.0 | 350.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 30000000.0 | 240.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 30000000.0 | 300.0 | ['LIQUID', 'VAPOR'] |
| 1e-08 | 30000000.0 | 350.0 | ['VAPOR'] |

Chosen state: none. No point is `[LIQUID]` (33 TWO_PHASE, 3 VAPOR at 350 K and 3e7 Pa). `liquid` stays omitted; the reason in `benchmarks/f6/coverage-bases.yaml` is extended by one clause. No exception on any point.

NL triples (unchanged): pr-c1 x std.flash and pr-c1 x std.pump read status `missing`, reason `bases entry lacks state liquid`. Matrix count unchanged at 20/50 VERIFIED; `coverage-matrix.json` regenerated byte-equal (JSON equal to the pre-edit file), so no triple moved. Open question 6 stands: the two triples stay honest CI failures.

## X08-R10 (LINE07-X08 round 2, ruling 1: pooled outputs of a multi-phase family; certificate reads by slot; X08-R4-F1, F2), 2026-12-07 (base 4b2a4b50)

Brief `docs/briefs/LINE07-X08-R10.md`. Build lane, one engineer. Commits 08eb147c (step 1, `_evaluate_face` pooling),
3291e1b7 (step 2, certificate by slot, `unread` guard of DECISION F6-W5b4b-3 deleted), 28b70253 (step 3, tests (ii),
(iii), FINDINGS, matrix), ce5eb331 (step 5, `compiler_sha256` registered), 584cef20 (step 3 addendum, from step 4's
after-log), this entry. Scratch `~/.cache/line07/x08-r10-scratch/` (`logs.sh`; plugins `x08r4_solvelog` (copy) and
`x08r10_certdump` (every `v2_certificate.certify` call, checks and regularity as `repr`); `align.py`, `certdiff.py`).

- **Step 1.** A family with one solved slot keeps today's code path (`head or pool` = `head` there). With k >= 2 every
  member's `<family>.<item>` partials come from `output_partials` as the head's do, `<family>.n` included even when not
  requested (n_k); `_pooled` then forms n_f = Σ n_k, o_f = (Σ n_k o_k) / n_f, r_o,f = (r_A - o_f r_n,f) / n_f, sums
  from +0.0 in signature order. Channels unchanged.
- **Step 2.** `fls_h` rows: n_p = Σ_c `phase_amounts[slot][c]`, dn_p = `sum(r[j] for r in phase_amount_rows[slot])`,
  h_p, dh_p from `phase_enthalpies`/`phase_enthalpy_rows[slot]`, `V2Problem._routed`'s expression and order.
- **C2 (ii)** (`tests/f6/test_phase_enthalpies.py::test_c3_*`, replaces the head-equals-name check at this state):
  `FLUID.n` = 1.0, `FLUID.h` = -38269.98753998348 J/mol, values and both rows bitwise the pooled formulas on the
  channel's values (n_k row = Σ_c channel row + 0.0, `output_partials`' zero T, P terms); ṁ⁻¹ n h =
  **-734614.7782117884 J/kg**, |rel - Σ_k n_k h_k/ṁ| <= 1e-9; rows vs central differences (F6-W4b2b-2's steps, 300 K
  and 301 K) worst 1.06e-7 on resolved columns, floor columns 3.41e-5 of the floor.
- **C3 (iii)** E-F6-10 (e) through the route: CONVERGED (1 attempt; was 3), VERIFIED, T_drum = 299.99999999999994 K
  (|ΔT| 5.7e-14 K), two phases, amounts (0.5001957879224157, 0.49980421207758435), bitwise the feed point's; strict
  xfail converted (`test_v2_certificate_routing.py::test_e_f6_10_e_through_the_route`).
- **C1, C4 (i), (iv): before (4b2a4b50) vs after (ce5eb331) over `tests/f5 tests/f6`.** Solves 282 / 282: **280
  bitwise**; certificates 180 / 180: **176 identical** (every check and regularity field by `repr`). The changed cases,
  each at a family of >= 2 phases (the k = 1 path is the old code; the certificate change reaches routed units only):
  1. E-F6-10 (e) route solve and certificate: feed Ḣ/ṁ (`I~h`) -297487.65798887727 -> -734614.7782117884 J/kg;
     drum 386.45 K three phases -> 300 K two phases; FAILED -> VERIFIED.
  2. `std.flash`@`cubic.pr-v1` matrix case (twice: `test_coverage_cases`, `test_coverage_ci`): solve bitwise; certificate
     FAILED -> VERIFIED (F1 only: 8 `fls_h`/`route_*` rows and `phase_routing` now pass).
  3. **Not foreseen by the ruling (open question 1):** `test_family_scan::test_q4_a11` (FB-04 on `cubic.pr-v1`, pure
     W, the `single` record of `test_q9_route.x08_w`; the turbine's isentropic outlet point is a C = 1 VLE, FLUID +
     FLUID.2): S2 ĥ -148560.65262471326 -> -56638.32193546835 J/kg, W -1247765.8327810026 -> -1082165.2905258655 W,
     `turbine~x[isen_s]` in its last digits (-488.640580911717 -> -488.64058091171586). VERIFIED -> VERIFIED (7 check values
     move, all pass). Independent check: FB-04's IAPWS-95 reference W = -1091880.30 W; after is 0.9 % off (PR vs
     IAPWS), before 14.3 % (the isentropic ĥ missed FLUID.2's amount). Re-judged a correction (default of OQ1).
  4. `tests/f5/test_flash_wiring.py:107` (PR_VLLE drum, FLUID + FLUID.2 + FLUID.3) failed in the after-log: it pinned
     `FLUID.n` to the head's amount. 584cef20: now bitwise the pooled sum. No other test failed (707 passed).
- **C4 (v).** `std.flash`@`cubic.pr-v1` VERIFIED; matrix **21/50** (`--check` exits 1 on the 29 honest misses, was 30);
  FINDINGS drops X08-R4-F1, F2. `compiler_sha256` 4de60e06 -> 055500e9 (ce5eb331; `material/model.py` in
  `COMPILER_MODULES`; pinned nowhere, live in `test_f8_v2_route`); `registry_sha256` and served digests: no registry,
  manifest or descriptor edit.
- **Open question 6.** No reader of pooled cp: std manifests request `h`, `T`, `v`, `entropy_flow` only
  (`std/feed.py:79`, `std/flash.py:92`, `std/machines.py:109,132,225,242`); `cp` appears in `src/` only in registry
  method/legacy descriptors. Pooled `v` is read by the pump (`std/machines.py:333-335`), now Σ over every phase.
- **Note (not acted on).** `_pooled` divides by n_f; at k >= 2 each solved slot holds a positive amount, so n_f > 0.
  The generator `coverage_matrix.py` writes its log to `/tmp/coverage-matrix.log` (not this order's file).
- **Battery (C5)** at 584cef20 (`~/.cache/line07/x08-r10.sh`, log `~/.cache/line07/x08-r10.log`): `GATE x08-r10
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4926 passed, 28
  skipped, 1 deselected, 8 xfailed, 0 failed (xfailed 9 -> 8: the converted E-F6-10 (e) route test); surface suites
  in it (served digests unmoved); `SUMMARY slice_e2e PASS 8/8`; F0 PASS 9/9; matrix 21/50 VERIFIED (`matrix=1`: the
  29 honest misses); MSG check PASS; `src/` diff vs 4b2a4b50 outside the allowed files 0 lines; `compiler_sha256`
  055500e9 (registered).

## X08-R13 (LINE07-X08 round 2, ruling 4: the falsifier of pr-c1's light exclusion), 2026-12-07

Measurement by a Sonnet engineer, read-only (`~/.cache/line07/x08-r13-scratch/measure.py`, `result.md`); committed by
the orchestrator after X08-R10. composed.pr-c1-v1, 240 K, 5e6 Pa, the method's own TP flash as `coverage_matrix.measure`
calls it:

| z_light | phases | beta_V | x_L (H2, N2, Ar, CH4) | y_NH3 | 4 z_light/(1 - y_NH3) |
|---|---|---|---|---|---|
| 1e-8 | TWO_PHASE | 4.142530068033665e-08 | 0.0, 0.0, 0.0, 0.0 | 0.03440652588945947 | 4.142530068033665e-08 |
| 1e-5 | TWO_PHASE | 4.142530068033665e-05 | 0.0, 0.0, 0.0, 0.0 | 0.03440652588945948 | 4.142530068033665e-05 |

F1 PASS (every light's liquid fraction exactly 0.0: the method excludes the lights from its liquid). F2 PASS (deviation
0.0, a consequence of F1 by mass balance). y_NH3 is 0.0344, not ruling 4's estimate P_sigma/P of about 0.02; the
conclusion stands. The bases' `omitted` reason quotes these numbers; the two NL triples wait for F5-WO2 (card
`ofs-line07-prc1-liquid`, default option 1).

## X08-R12 (LINE07-X08 round 2, ruling 3: a lever amount of exactly 0.0 at C = 1 discovery; X08-R7-Q1), 2026-12-08 (base c1127618)

Brief `docs/briefs/LINE07-X08-R12.md`. Build lane, one engineer. Commits 22d0ef9c (step 1, `phase.fixed_set.lever_rule`
extracted, pure refactor), 56700176 (step 2, the rule in `discover`), bc002044 (step 3, tests, FINDINGS, matrix), this
entry. Scratch `~/.cache/line07/x08-r12-scratch/` (`logs.sh` with the X08-R4 solve log and X08-R10 certificate dump
plugins; `table.py`, the X08-R7 table; plugin `x08r12_lever` and `leveranalyze.py`, the C3 instrumentation).

- **Step 1.** `lever_rule(method, active, n, name, target, pressure, context) -> LeverRule` (T_σ, dT_σ/dP, both
  phases' `extensive` at n, spread, β, amounts) is the old block verbatim; total is the same `_sum(n)`.
- **Step 2.** After the sign tests admit two phases, `discover` calls `lever_rule` on `canonical((below, above))`; an
  amount `== 0.0` (matches −0.0) returns `_admitted((other,), candidates)` with the record `lever amount of <phase> is
  0.0: <other> alone`. Neither Tsat call edited; `solve_fixed_set` unchanged (a fixed set still refuses).
- **C1 (i)** (`tests/f6/test_x08_r7_saturated_point.py`, `bitwise_baseline` kept; table pinned in `TABLE`): O1 at
  k = 0, −1, −4 is VAPOR, T = 288.8846394202847 K (0x1.20e277baa2e01p+8), with the record; the other 11 coolprop rows
  (O1 +1, +4, +16, −16; all 7 O2) keep phase set and T bits; iapws95's 14 rows bitwise (probe before vs after: only the
  three O1 lines differ). The fixed set {VAPOR, LIQUID} at O1 still raises `LIQUID at saturation: dormant_state:
  composition undefined` (new test). Strict xfail converted.
- **C2 (ii)** `std.flash`@`composed.coolprop-heos-v1` VERIFIED (1 attempt), largest residual
  `residual.unit.fls_h_vapor` −1.1368683772161603e-13 against 1e-6; matrix **22/50**; F6-W5b6a-F3 out of `FINDINGS`.
- **C3 (iii)** Instrumented run over `tests/f5 tests/f6` (matrix included; 711 passed, 7 xfailed): the rule fired **9**
  times, all at coolprop O1 (3 in the two matrix tests and `test_case_verified`, the verifier's point; 6 in the table
  and ruling-8 tests at k = 0, −1, −4); at each the baseline (two-phase `solve_fixed_set`) raised `dormant_state`
  (9/9). `lever_rule` calls: discover 174, solve_fixed_set 296. discover's own Tsat (from `below.family`) equals the
  helper's (from `active[0].family`) bitwise at **174/174**; at all **165** non-firing two-phase discoveries the
  following `solve_fixed_set` has Tsat and both amounts bitwise equal (165/165, 0 unpaired). Open question 2: yes.
- **C4 (iv)** before (c1127618) vs step 1 (22d0ef9c): solves 282/282 bitwise, certificates 180/180 identical. Before vs
  after (bc002044): solves 281/282 by test id; the one unmatched is the renamed `test_case_fails_by_o1` ->
  `test_case_verified`, bitwise (same sha256); the iapws95 table test adds one solve. Certificates 177/180 identical;
  the 3 others are the coolprop flash triple (`test_coverage_cases`, `test_coverage_ci`, the renamed test): FAILED ->
  VERIFIED, only `stream_point.O1` fail -> pass, state and regularity identical.
- **C5, finding X08-R12-F1 (brief fact wrong).** `phase/fixed_set.py` and `phase/flash.py` *are* in `COMPILER_MODULES`
  (`compile/structure_v2.py` :111-112), so `compiler_sha256` moved 055500e9 -> 71b3a308 (step 1) -> 8324c336 (step 2),
  a source self-hash moving with the source; registered in `tests/f6/test_phase_enthalpies.py`'s docstring as X08-R10
  did; `registry_sha256` 22dd895d unmoved; pinned nowhere (F0 and the surface suites pass).
- **Battery** (`~/.cache/line07/x08-r12.sh` at 99b9b42c): `GATE x08-r12 registry=0 records=0 matrix=1 zeroflow=0 ruff=0
  format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4929 passed, 28 skipped, 7 xfailed, 0 failed; slice_e2e 8/8; F0
  PASS; matrix 22/50 (`--check` exits 1 on the 28 honest misses, was 29); src diff outside the two files 0 lines;
  MSG check PASS. The docstring-only registration commit after it ran `test_phase_enthalpies`, `test_structure_v2`.
- No DECISION taken, no escalation. mypy on the two modules: the 9 errors present at the base, none in new lines.

## X08-R11a (LINE07-X08 round 2, ruling 2: the pump's coverage p_spec 2.0e6 Pa; split from X08-R11), 2026-12-08 (base a4593e89)

- **Commit.** eb776ad2: `std.pump` coverage `p_spec` 1.0e7 -> 2.0e6 Pa (`std/machines.py`, the coverage block only);
  `registry_builtin.py --write` and `coverage_matrix.py --write`. The pre-check (X08-R11 step 1) is not part of this
  order: parked as ESCALATION X08-R11-Q1 (11 violations at 1e7, not 1).
- **Cause of the digest moves.** The pump's coverage block is a registered descriptor field (`registry/builtin/std.json`),
  so `registry_sha256` 22dd895d -> fd675c6b (`tests/fixtures/registry/builtin-sha256.txt`, `tables.sha256`). The matrix
  moved one row. No served digest moved (surface suites pass unchanged, no re-pin).
- **C1.** coolprop-heos x `std.pump`: EVALUATION_ERROR (p_spec 1e7 outside the method's declared 5e6 Pa upper bound,
  X08-R5-F1) -> CONVERGED VERIFIED, 1 attempt, largest residual `residual.unit.mch_work` -1.42e-14 (tolerance 1e-6).
  iapws95 x `std.pump` VERIFIED (it was VERIFIED at 1e7), largest residual `residual.unit.mch_work` -7.11e-15.
  wilson-ig-v2 and cubic.pr-v1 x `std.pump` unchanged: `construct_unavailable` (flash:multicomponent, F5-WO2).
- **C3.** Matrix 22/50 -> 23/50 (`--check` exits 1 on the 27 honest misses, was 28); the only changed matrix row is
  the coolprop pump; no VERIFIED triple lost. `compiler_sha256` 8324c336 (unchanged).
- **C4.** Battery (`~/.cache/line07/x08-r11a.sh` at eb776ad2): `GATE x08-r11a registry=0 records=0 matrix=1 zeroflow=0
  ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4929 passed, 28 skipped, 7 xfailed, 0 failed (68 min);
  slice_e2e 8/8; F0 PASS; src diff outside the two allowed paths 0 lines; MSG check PASS.
- No DECISION taken; no new escalation (X08-R11-Q1 stands).

## X08-WO2 (W2 §12 row 8: `std.decanter`), 2026-12-08 (base 5ef1fc19)

- **Commits.** bdb1e725 `std/decanter.py` (sheet §4.7's rows over {vapor, light, heavy} as `dec_*`; forms
  `flash_dormant`, `flash_outlet_<port>`; reactivation `phase_outlet`; `t_seed` T_spec; coverage block as the flash's).
  442ddc18 registry (`STD_UNITS` in `scripts/registry_builtin.py`; `std.json`; tests enumerating the seed). c558e373
  X08.A20 tests and §4's case (`tests/f6/test_std_decanter.py`). 00ca22a6 E-F6-9's registration row table
  (`scripts/zero_flow_coverage.py` `REGISTRATION_ROWS`, the sheet's `SHEET_4_10` untouched).
- **DECISION X08-WO2-1.** `inlet` multiplicity 1, as `std.flash` (DECISION F6-W5b4a-1: the drum's amounts are one
  port's; `_flash_start` reads one inlet). Registration §4 says "many". Alternative: multiplicity many with a summing
  point. Reversible by: the port entry and a new start path.
- **DECISION X08-WO2-2.** `semantic_roles: ["separator"]` (registered vocabulary; no `decanter` role exists and adding one
  moves `units.json`, outside the order). Alternative: `["flash"]`. Reversible by: the manifest member.
- **DECISION X08-WO2-3.** Registration is in `scripts/registry_builtin.py` `STD_UNITS` (the flash's precedent);
  `std/__init__.py` holds no unit list and is unchanged.
- **Cause of the digest moves.** One new `unit_model` descriptor in `std.json`: `registry_sha256` fd675c6b -> 3f45f2db
  (`tests/fixtures/registry/builtin-sha256.txt`, `tables.sha256`); `registry_builtin --check` 93 -> 94 descriptors.
  No served digest moved: the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`) at the registry change: 2565 passed, 28 skipped, 0 failed; no `without_x08` needed.
  `compiler_sha256` not touched (no `units_v2`/compiler edit).
- **C1 (X08.A20).** Manifest valid (`manifest_problem` None; routing ports outlets of the drum's side); rows, forms,
  reactivation, ports, point equal the flash's restated over the three ports; `git diff 5ef1fc19 --
  docs/derivations/F6-std-seed.md src/openflowsheet/std/flash.py` empty (sha256 19c05bf2…, 985d1654… pinned).
- **FINDING X08-WO2-F1 (STOP: src edit outside the order).** `application/v2_compiled_run.py:1009` dispatches the routed
  drum's start by model id (`terms.model_id == "std.flash"` -> `_flash_start`); `std.decanter` falls to
  `_unit_code_start`, which returns nothing for three outlets: the run is refused `construct_unavailable(initializer:cycle,
  F6-WO5)`. `_flash_start` is generic over `routed.ports`; the one-line fix (`in ("std.flash", "std.decanter")`, or a
  dispatch on `phase_outlet` reactivation) needs a ruling on the form.
- **FINDING X08-WO2-F2 (F5 phase layer).** Probe with F1's one-line fix applied, uncommitted: §4's case CONVERGED,
  routing vapor = FLUID.2, light = FLUID, heavy = FLUID.3, drum signature {FLUID, FLUID.2, FLUID.3}, T_drum
  335.1677757530086 K (relative error 9.0e-17), outlets V (3.8634322716629454, 16.136567728337084), L
  (0.08335189652516457, 43.863432271662916), H (36.05321583181188, 8.124624488318845e-17) mol/s (worst relative error
  1.38e-15, V n_W; heavy's trace n_H 1.30e-14), energy balance 1.02e-10 W against τ_E 0.0351 W; certificate **FAILED** by `stream_point.H` alone
  (`stream_point_refused(H)`): the verifier's fresh PH point on the saturated aqueous outlet (x_H 2.25e-18) does not
  settle ("stage: FLUID.16 from near_pure[H] (tm* -8.20e22)", merge/stage loop). The same with n_H = 1e-10 (β 4.95e-40
  removed, re-staged); exact n_H = 0.0 opens one FLUID at 335.168 K. A tm* of -8e22 at a phase on its own binodal is a
  stability-scaling defect, not a two-phase state. The case test is a strict xfail naming F1, F2.
- **C3 partial (X08.A21).** `zero_flow_coverage --check`: PASS, 12 cases of 11 std units, judged 68 (42 with failing
  mole rows), infeasible 0, failed 0; sheet §4.10 10 of 10 rows matched; registration rows 1 of 1 matched. The decanter's
  generated case (IAPWS-95 water, liquid feed): 16 patterns, 14 with failing mole rows (the flash's 8/6 analogue),
  label-input counter 0 by the generator's judge. Not done: A21's three named PR patterns (inlet dormant, `vapor`
  dormant at the feed's LL state, `heavy` dormant at one liquid): the last two run through the route, blocked by F1.
- **Open question 8 (batch rulings).** On the decanter's 16 generated patterns the generator's routing `infeasible`
  count is 0: every pattern with a routed port flowing and no phase for it is counted as failing mole rows instead. No
  change to the generator's judgement.
- **Not done (X08-WO2b).** Step 6: `coverage_matrix.py --write` (the committed verdict table lacks the 5 decanter rows,
  so `test_admission_sides::test_the_committed_verdict_table_is_clean` and `test_coverage_cases::
  test_check_on_the_builtin_registry` fail until it is regenerated: in memory `coverage_matrix --check` gives 132
  triples, 55 admitted, 23 VERIFIED, 32 not VERIFIED = the 27 named misses + the 5 decanter triples); A21's PR
  patterns; the battery. Both
  wait on F1's ruling: regenerating now would register 5 `initializer:cycle` misses to be redone.

## X08-WO2b (X08-WO2 step 6; the drum start; X08.A21's PR patterns), 2026-12-08 (base 876a0877)

- **Commits.** b440b0f7 the dispatch (DECISION LINE07-X08-WO2-F1, the orchestrator's): `_start` sends any unit with a
  `phase_routing` entry (`terms.instance in compiled.routed`) to `_flash_start`, in `std.flash`'s place and order;
  docstring "A routed drum's start". 221def58 §4's case split. c61734d0 X08.A21's three PR patterns. eb9983e9 matrix.
- **C1 (dispatch inert for std.flash).** `coverage_matrix --write` before (876a0877) and after (b440b0f7): 132 rows,
  129 byte-equal, the 3 changed all `std.decanter` (coolprop-heos, iapws95, cubic.pr: `initializer:cycle` ->
  VERIFIED). Committed JSON diff vs 876a0877: 196 insertions, 0 deletions, no `std.flash` line. `tests/f6`
  test_std_flash, test_route_start, test_reactivation_flash and the E-F6-10 files (test_v2_certificate_routing,
  test_phase_enthalpies, test_routing_probes, test_routing): 92 passed before and after.
- **C2 (§4's case).** `test_x08_case_converges_with_the_registered_routing` passes: CONVERGED, signature {FLUID,
  FLUID.2, FLUID.3}, vapor = FLUID.2, light = FLUID, heavy = FLUID.3, T_drum 335.1677757530086 K (rel 9.03e-17), worst
  relative amount error 1.38e-15 (vapor n_W), heavy's trace n_H 8.1246e-17 (ln error within 1e-8), τ_E 0.03513 W.
  Certificate FAILED by `stream_point.H` alone (plus `phase_admissibility.feed#feed.spec` not_applicable):
  `test_x08_case_through_the_route` strict xfail (raises AssertionError), reason X08-WO2-F2 only. Two latent errors in
  WO2's test, hidden behind F1, fixed: `CheckResult.id` (not `check_id`); the energy check id `energy_balance.decanter`.
- **C3 (X08.A21, cubic.pr-v1 W/H, 300 K, 101 325 Pa, Q_spec 0; `LABEL_INPUTS` reset per run).** Inlet dormant: all four
  forms present, label rows in place of `dec_energy`, `dec_h_<port>`; Q, ĥ_D bitwise (+0.0, ĥ_1 +0.0); ports +0.0 at
  the label; drum evaluations 0; counter 0; VERIFIED. `vapor` dormant at the feed's LL state: `flash_outlet_vapor`
  alone; ĥ_V bitwise ĥ_1 -625240.6438647727; T_drum 300.00000000000006 K; light (0.02358071490265858,
  59.999999999999986), heavy (39.97641928509734, 1.3995760234196083e-20) against §4's feed split (β_L2, x_W(L1),
  x_H(L2)) within 1e-8 relative (heavy n_H in ln); counter 0; certificate FAILED on `stream_point.H` alone (the
  saturated aqueous outlet, x_H 3.5e-22): X08-WO2-F2, a strict xfail `test_x08_a21_vapor_dormant_certifies`; the
  zero-flow test passes. `heavy` dormant at one liquid: water alone (40, 0) (DECISION X08-WO2b-1); the lone aqueous
  liquid leaves by `light` with (40.0, 0.0) exactly (Q4.R13, finding F4); vapor and heavy at the label; counter 0;
  VERIFIED. `zero_flow_coverage --check` exit 0 (judged 68, infeasible 0, failed 0; registration rows 1 of 1).
- **DECISION X08-WO2b-1.** A21's one-liquid state is water alone (n_H = 0), F4's lone aqueous liquid. Alternative: a
  hexane-rich single liquid (x_W < 3.93e-4). Reversible by: `ONE_LIQUID` in `tests/f6/test_std_decanter.py`.
- **C4 (matrix).** 132 triples, 55 admitted, 26 VERIFIED (26/55); 29 misses = the 27 named + std.decanter on
  composed.pr-c1-v1 (`bases entry lacks state liquid`, F6-W5b6a-F2) and composed.wilson-ig-v2 (`flash:multicomponent`,
  F5-WO2), the same as std.flash's on those methods: no new finding. E-F6-4's two mutation controls still fail the
  check (tests pass). `test_check_on_the_builtin_registry`'s admitted count 50 -> 55.
- **C5 (battery, `~/.cache/line07/x08-wo2b.sh` at eb9983e9).** `GATE x08-wo2b registry=0 records=0 matrix=1 zeroflow=0
  ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0` (matrix=1 is E-F6-4's standing miss, its CI test a strict xfail);
  pytest 4940 passed, 28 skipped, 1 deselected, 9 xfailed, 0 failed (1:14:22); slice_e2e SUMMARY PASS 8/8; F0 PASS (M1
  50/50 ... M9 42/42); src diff vs 5ef1fc19 outside `std/decanter.py`, `application/v2_compiled_run.py`,
  `registry/builtin`: 0 lines; compiler_sha256 8324c336...; MSG check PASS.
- **Open.** X08-WO2-F2 (F5's stability layer) holds X08.A22's VERIFIED and the `vapor`-dormant pattern's certificate.

## X08-WO2c (design round 3, item 1, part c1: the Rachford-Rice repair), 2026-12-08 (base f3de015f)

Brief `docs/briefs/LINE07-X08-WO2c.md`; ruling `docs/derivations/F6-X08-round3-rulings.md` item 1. Build lane, one
engineer. Commits 1b0cfb6f (step 1: Jacobi scaling D_pp = h_pp^-1/2, 1 where h_pp <= 0; per-slot stop
|Δβ_p| <= 4ε max(β_p, β'_p); F-R3-1 docstring), dbf867bb (step 2: `tests/f5/test_rachford_rice.py`), c6a68c1a (step 5:
`compiler_sha256` 8324c336 -> f524b8a7 registered; `registry_sha256` 3f45f2db unmoved), this entry. Scratch
`~/.cache/line07/x08-wo2c-scratch/` (`logs.sh`; plugins `x08r4_solvelog`, `x08r10_certdump` (copies), `x08c_phaselog`
(every `flash_face`/`solve_set` result; with `X08C_RRSHADOW` every RR call re-run by a verbatim f3de015f copy);
`shadow.py`, `phasediff.py`, `trace.py`, `worst.py`; logs `before.*`, `after.*`, `baseshadow.*`).

- **c1-i MET.** On the ruling's operands β = (1.0018912383624956e-06, 36.053215829920645) against a 50-digit two-slot
  RR computed in the test (mpmath bisection between the poles): relative error 2.6e-16 and 2.7e-17 (bound 1e-12);
  β_0 > 1e-7 (old 4.08e-17). At f3de015f the new file fails 13 of its 16 tests (the three 360 K points pass there too).
- **c1-iii MET.** TP 335.1677757530086 K, n_H 1e-8: FLUID + FLUID.2; aqueous n_H 8.124624488314226e-17 (rel 5.7e-13
  of 8.124624488318845e-17). TP at 200/300/335/360 K x n_H 1e-10/1e-8/1e-6: 12/12 two phases (base: 3/12, only
  360 K). Repro PH at n_H 1e-10 SETTLED (T 335.16777574547007); at 8.12e-17 REFUSED (strict xfail, until c2).
- **c1-ii: STOP.** Harness check: the base copy run in the base tree is bitwise on 62511/62511 calls. In the after
  tree (tests/f5, f6, test_t03_phase*; 746 passed, 10 xfailed, 0 failed): 62538 calls, 19707 bitwise, π > S: **0**
  (open question 5: none seen). Old meets KKT to 1e-12 on 60895; over those max |Δβ_p|/β_p (β_p > τ_β Σz) =
  **2.77e-4** (bound 1e-12). KKT cross-table: both 60453, old only 442, new only 793, neither 850. Listed 6140 calls,
  5949 with min z_i/Σz > 1e-6, i.e. outside trace-component points. Worst: `test_spec_rows_against_central_
  differences[MG-TBETA]` call 43807, z (0.1, 0.8999982), ln φ [[0, 0], [2.78567482092393, -0.09917286482936576]]:
  old β (0.9999980947437356, 1.0525626448459932e-07), |g| 1.1e-16; new (0.999998094711592, 1.0528537314172826e-07),
  |g| 3.0e-12. Mechanism (`trace.py`): after pass 4 the Newton step's decrease (~1e-22) is below F's round-off
  (~2e-16); F(trial) > F by an ulp, so the line search halves to λ ~ 1e-6 ... 5e-13 where F ties, the moves fall
  under 4 ulp and the new stop fires. Scaling alone changes the trajectory (unscaled + either stop: |g| 1e-16 here);
  the old RR has the same limitation on other calls (the 793 "new only").
- **Open question 7: FINDING.** Max passes 500 (the cap) on 52 calls; 82 calls >= 100 (`test_check_on_the_builtin_
  registry` and its CI twin, z ~ (8.9e-4, 5.9e-2, 2.9e-5), 2 slots x 3 components; A21's decanter). There the
  tie-accepted micro-moves of a β ~ 1.09e-7 slot are 16 ulp each, so the 4-ulp stop never fires; |g| stays 1.8e-10.
  Old: 14 passes, β_0 differs by 9.3e-13 relative. The base max is 48.
- **c1-iv: STOP (two kinds), no verdict moved.** Phase log (`phasediff.py`): 24220 calls identical, 7966 moved within
  bounds, worst |ΔT|/T 1.77e-15, 0 now-refused, 0 now-settling; **220 beyond |Δ ln n| 1e-8** (13 `flash_face`, 207
  `solve_set`; worst 5.44e-6, `test_q4_a10_boundary` call 57), all on near-vanishing slots where Newton's own
  stop amplifies (γ) by ~Σz/β: e.g. `test_q4_a10_boundary` FLUID(water) 6.440222567046303e-12 ->
  6.440214349895971e-12 (Δ ln n 1.28e-6), MG-PBETA VAPOR n_0 6.917759825529748e-09 -> 6.917760529879792e-09
  (1.0e-7); **60 `solve_set` set changes** (15 each in the X08 case's two tests
  and A21's two), all at the trace-H points (n_H 8.1e-17, 1.4e-20): two identical slots (18.0266 each) -> one.
  Sequence changes (more or fewer calls, all ok) in 9 tests. Route solves: 272 bitwise, 24 moved, 0 outcome/attempt
  changes. Certificates: 175/194 identical; 19 changed, 12 VERIFIED -> VERIFIED, 7 FAILED -> FAILED.
- **Stopped on (design lane).** (1) c1-ii's 1e-12 agreement cannot hold while the line search compares F values
  whose difference is below F's round-off: RR's answer is defined only to that round-off, ~|g| 1e-12..1e-10 on a
  1e-7 slot. Default I would propose: accept a trial when its predicted decrease |g·step| is below ~ε|F| and |g|
  falls, or stop on the Newton decrement; that is new numerics, not taken. (2) c1-iv's 1e-8 ln-n bound is exceeded
  by (γ) on slots of β 1e-12..1e-8; it is the bound or a seed-independent Newton stop that has to give. (3) The 60
  trace-point set changes look like the intended (α) effect (two identical slots were a degenerate split), but the
  ruling calls a set change at a settled solve a STOP. Not done: no reversion of 1b0cfb6f; the battery (below).
- **Battery** at c6a68c1a (`~/.cache/line07/x08-wo2c.sh`, log `~/.cache/line07/x08-wo2c.log`): `GATE x08-wo2c
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0` (matrix=1 E-F6-4's
  standing miss); pytest 4956 passed, 28 skipped, 1 deselected, 10 xfailed (the new c2 xfail), 0 failed (1:15:57);
  matrix 26/55 VERIFIED (unchanged); slice_e2e PASS 8/8; F0 PASS (M1 50/50 ... M9 42/42); src diff vs f3de015f outside
  `phase/multiphase.py` 0 lines; MSG check PASS. The surface suites are in the battery and pass (no served digest moved).
  The battery is green; the order's STOPs are c1-ii and c1-iv above, which the battery does not judge.

## X08-R11b (round 3, ruling 3: coverage pressures as feed ratios; the pre-check; the pr-c1 finding name), 2026-12-08 (base 6b3683f9)

Commit a5c6f7d7 (code, registry, tests). Files: `scripts/coverage_matrix.py` (`_instantiated`: `{value: r, unit: "1",
of: "feed.P"}` -> r x the method's own feed state P in Pa; `_material_of` extracted; `domain_problems` from
`precheck-wip.patch`, selection changed to ratio-form parameters only, bounds inclusive, one log line per ratio
parameter, called from `run`), `std/machines.py` (turbine `p_spec` 0.5, compressor 1.5, pump 1.5, each
`{"unit": "1", "of": "feed.P"}`), `tests/f6/test_coverage_domain.py` (new), `tests/f6/test_coverage_ci.py`.
The manifest schema does not validate coverage parameter dicts (`registry/__init__.py` checks only the block's
presence), so no schema edit.
- **Pre-check.** 15 log lines (5 methods x 3 units), 0 problems; `construct_unavailable` triples included. The one
  non-line: std.pump x composed.pr-c1-v1 has no `liquid` feed state, so its line says "no feed state liquid (case
  reports missing)" and judges nothing (card prc1-liquid: `liquid` stays omitted for pr-c1).
- **Rows.** Turbine rows (coolprop, iapws95): bitwise (0.5 x 100000.0 = 50000.0). VERIFIED rows moved (old -> new
  unit work W, P_out): compressor coolprop 3748.2388022613986 -> 1345.079043759722 (3e5 -> 1.5e5 Pa); compressor
  iapws95 6216.248187172944 -> 2109.871031718988 (3e5 -> 1.5e5); pump coolprop 160.11738094097137 -> 26.723166150453228
  (2e6 -> 7.5e5); pump iapws95 46.85118347863317 -> 1.233409427659353 (2e6 -> 1.5e5). All four stay VERIFIED. Matrix
  26/55 unchanged; `coverage-matrix.json` bytes unchanged (statuses only).
- **Cause of the digest move.** `std.json` payload (three `p_spec` coverage entries): `registry_sha256` 3f45f2db ->
  04e2648c (`tests/fixtures/registry/builtin-sha256.txt`, `tables.sha256`). `compiler_sha256` f524b8a7 unmoved.
- **Finding rename (card ofs-line07-prc1-liquid, A).** pr-c1 `liquid` triples (std.pump, std.flash, std.decanter)
  are named under F5-WO2 in `tests/f6/test_coverage_ci.py`. F6-W5b6a-F2 then names nothing there and is dropped from
  `FINDINGS` (now "F5-WO2, F6-W5b6a-Q1, X08-R5-F1").
- **Found by the battery.** The zero-flow generator (`scripts/zero_flow_coverage.py` `_parameter_sets`) read the ratio as Pa
  (1.5 Pa, out of domain); it now takes r x P_feed (commit 90680b5e), and `test_one_case_by_hand_is_the_generators` asserts
  the ratio block (the hand case stays 5e4 Pa). Battery at 90680b5e (`~/.cache/line07/x08-r11b.log`): `GATE x08-r11b
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4960 passed, 10 xfailed,
  0 failed; slice 8/8; F0 PASS; matrix 26/55; src diff outside machines/registry 0 lines; `compiler_sha256` f524b8a7.

## X08-WO2c2 (design round 4: the Rachford-Rice termination), 2026-12-08 (base 8a1da71e)

Brief `docs/briefs/LINE07-X08-WO2c2.md`; ruling `docs/derivations/F6-X08-round4-rulings.md` sections 3-6. Build lane,
one engineer. Commits 7750dd3c (section 3 exactly; the scaled Newton step moves to `_rr_newton`, bitwise today's;
`_RR_ULPS` removed), 475b811b (F1-F4 in `tests/f5/test_rachford_rice.py`), 469c050f (`compiler_sha256` f524b8a7 ->
8a4deda5 registered; `registry_sha256` 04e2648c unmoved), this entry. Scratch `~/.cache/line07/x08-wo2c2-scratch/`
(`logs.sh`; plugin `x08c2_phaselog` (X08-WO2c's phase log plus every RR call's operands and β, tagged with the phase
index written next) and `x08c2_rr` (an instrumented copy of the new RR generated from the source, checked bitwise on
every call: 62412/62412); `rrgate.py` (section 4's RR gate, mpmath at 40 digits), `solveclass.py` (section 4's solve
classes); logs `ref.*` (8a1da71e with f3de015f's `multiphase.py`, per the orchestrator's amendment) and `after.*`
(475b811b)).

- **a MET.** c1-i (2 tests) and c1-iii (13 tests, 1 strict xfail) pass unchanged: 16 passed, 1 xfailed.
- **b MET.** At the new RR: F1 41 lstsq calls (bound 101); F2 β rel 2.0e-15 / 1.82e-8, KKT 0.146 units of (π+S)εr,
  6 calls (bound 25); F3 β_2 = 0, β_0, β_1 rel 2.95e-15 / 5.01e-15, KKT 0.089, 8 calls (7 passes after the stop, one
  hold; bound 22); F4 β rel 2.09e-12 / 1.14e-16, KKT 0.102, 6 calls (one flat pass; bound 73). At 6b3683f9's RR (the
  test file in a detached worktree): F2, F3, F4 FAIL, F1 passes; F2 β_1 rel 2.77e-4, KKT 3.42e3 units, 15 calls; F3
  β = (0, 1.4622023925372045, 0.14013807834918313), KKT 1.26e14 units; F4 β = (0.24255443936431081,
  0.24255443936432805) (the start split), β_0 rel 1.78e12, KKT 3.7e10 units.
- **c MET.** Shadow over tests/f5, f6, test_t03_phase* (754 passed, 10 xfailed, 0 failed): **62412 calls, 0
  exceptions.** Max KKT 2.26 units (bound 3); forward on 60015 two-slot calls with both β ≥ τ_β Σz: max 0.174 of the
  bound; passes max 118 (117 lstsq calls; c1-iii TP at n_H 1e-6, 200 K, Λ 93.4, bound 206.8), max(passes − 2Λ) 6.71;
  exits: 61353 on the gradient (1e-15), 1059 converged (τ), 0 at the cap, 0 line-search exits. Passes: (N) 314425 in
  60504 calls (0 gradient fallbacks), (Fl) 1 (the F4 test itself), (C) 0; hold re-solves 48 in 48 calls (16 each in the
  X08 case's two tests, the rest in f5 settle/wiring/cgt1 tests and F3). Shapes: π=1 1908, (2,2) 55488, (2,3) 5015,
  (3,3) 1 (F3). Base (reference run, f3de015f RR): 63428 calls, **1943 fail the same gate**, all on KKT (max 6.73e21
  units): kind H 47, Fl 30, other 1866 (other: an absolute-move stop short of τ on a free slot; kind by the base β at a
  zero slot, else whether the round 4 RR takes a flat pass or a hold on the operands). 45 further base calls (the X08
  case's trace-H duplicate split (18.0266, 18.0266), KKT 0.0025 units) have β* on the boundary (n, 0) and pass the
  forward bound only because |h⁻¹|η there exceeds n; 225 base calls with two bitwise-identical slots have h singular
  and no forward check.
- **d MET (0 STOP).** Phase log, reference against head, matched per test in call order: 24276 identical, 8488 (γ)
  (worst |ΔT|/T 1.77e-15, |Δ ln x| 1.66e-9, |ΔN| 0.0042 of its bound), 75 (α′) duplicate collapses (15 each in
  `test_c1_iii_ph_repro_case_point`, the X08 case's two tests and A21's two `vapor`-dormant tests: (18.0266, 18.0266)
  -> one slot), 0 (α″) needed, 0 refused -> settled, 0 settled -> refused, 0 `flash_face` set changes. Sequence
  changes (listed, not judged) in 17 tests, all ok calls: 11 c1-iii tests (the reference RR fails them; 17 -> 3 calls
  at TP), `test_q1_a9_c_restart_count_0_no_refusal_same_root` 340 -> 333, three `test_f6s_a1_two_phase_feed_phase_check`
  20 -> 19, `test_fls_1_t_specification` 145 -> 138, `test_fls_1_t_specification_certifies` 318 -> 195. Route solves
  296/296 with the same outcome, attempts and type (269 bitwise, 27 moved x). Certificates 194/194 with the same verdict
  and every check's result unchanged (172 identical; 22 moved values: 13 VERIFIED, 9 FAILED). The (α″) list (base
  calls failing the RR gate inside a set-changing solve) is empty; the base failures above are in solves that did not
  change set.
- **Open questions.** OQ-R4-1: (H) 48 hold re-solves; (Fl) none in the flows (1, the F4 test); OQ-R4-2: (C) never
  fired (0); OQ-R4-3: no (γ) miss and no unexplained set change, so nothing traced to Newton's slot-total resolution.
- **DECISIONs (build lane, reversible).** (1) RR calls are attributed to the `flash_face`/`solve_set` record written
  next in the test (the innermost enclosing solve). (2) Passes = loop passes including the stopping pass; the bound
  20 + 2Λ is checked on passes and on lstsq calls. (3) The base-failure kind (H/Fl/other) as described in c. (4) The
  battery ran in a detached worktree at 469c050f (`~/.cache/line07/x08-wo2c2.sh` cds there) so this log could be
  written during the run; otherwise the script is X08-WO2c's with tag, diff base and exclusion changed.
- **Battery** at 469c050f (`~/.cache/line07/x08-wo2c2.sh`, log `~/.cache/line07/x08-wo2c2.log`): `GATE x08-wo2c2
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0` (matrix=1 E-F6-4's
  standing miss, 26/55 VERIFIED unchanged); pytest 4964 passed (base 4960 + F1-F4), 28 skipped, 1 deselected, 10
  xfailed, 0 failed (1:14:41); slice_e2e PASS 8/8; F0 PASS (M1 50/50 ... M9 42/42); `registry_sha256` 04e2648c
  unmoved; `compiler_sha256` 8a4deda5 (registered); src diff vs 8a1da71e outside `phase/multiphase.py` 0 lines; MSG
  check PASS. The surface suites are in the battery and pass (no served digest moved). The X08 case and A21's
  `vapor`-dormant pattern stay strict xfails (c2, X08-WO2d).

## X08-WO2d (design round 3 item 2, part c2: `within_tau_beta`), 2026-12-08 (base 43c557bb)

Brief `docs/briefs/LINE07-X08-WO2d.md`; ruling `docs/derivations/F6-X08-round3-rulings.md` item 2 ("The rule (c2)"),
round 4 §1 ruling 4. Build lane, one engineer, parts A and B in one order. Commits 0225d471 (`stability.within_tau_beta`,
`REASONS["stable"]` + `within_tau_beta`, the stage-wise loop rule in `_tp`, docstrings), 7f3a6907 (c2-ii tests; three
strict xfails converted), 0672ba1e (bracket closures: `_bracketed` in-set and union tail, `_spec_bracket` in-set),
9187dde0 (c2-i, c2-iii tests), 001eaca8 (`compiler_sha256` 8a4deda5 -> 276e03ae registered; `registry_sha256` 04e2648c
unmoved), c3545b56 (catalogue entry `stable_within_tau_beta`, notice; docs page; catalogue digest re-pin), this entry. Tests `tests/f5/test_within_tau_beta.py`. Scratch `~/.cache/line07/x08-wo2d-scratch/` (`logs.sh`,
plugin `x08c2_phaselog` extended with each `flash_face` row's P, stability result, reason, witness flag, tm_min and
records; `pointdiff.py`, `seqalign.py`, `phasediff.py`, `certdiff.py`, `align.py`; `sweep.py`, `tp_probe.py`; logs
`ref.*` (43c557bb) and `after.*` (001eaca8)).

- **c2-i MET.** The repro settles: one FLUID, reason `stable`, T 335.1677757530084 K (|ΔT| 1.7e-13 K).
- **c2-ii MET.** TP 200 K, 101325 Pa, n_W 36.05321583181188: n_H 8.124624488318845e-17 and 3e-11 give one FLUID, n = z
  bitwise, `pass`/`within_tau_beta`/`local`, record `stable_within_tau_beta(point, FLUID.2: near_pure[H], tm* ..., ...)`
  (removal β np.float64(8.124625847646459e-17) and np.float64(3.0000005019287787e-11) by SS). tm_min at 8.12e-17 =
  -8.20401129984443e+22, equal to the reference (no difference). n_H 1e-10: two FLUID, the organic slot's n_H
  9.999999999999996e-11 (rel 4e-16). Edge pair (fact, not a gate): 3.5e-11 one FLUID `within_tau_beta` (tm*
  -3.534198972507806e+28, β 3.5000005855835744e-11); 3.7e-11 two FLUID, plain `stable`. As expected.
- **c2-iii MET.** The repro's PH over n_H, every point SETTLED (box [200, 1000] K at the first bracket):
  1e-18, 1e-17, 8.124624488318845e-17: one FLUID `stable` (T 335.1677757530084); 1e-16, 1e-15, 1e-14, 1e-13, 1e-12,
  1e-11, 3e-11: one FLUID `within_tau_beta` from the bracket's in-set closure, ΔT -1.71e-13, -2.27e-13, -1.65e-12,
  -1.31e-11, -1.32e-10, -1.32e-9, -3.97e-9 K; 1e-10, 1e-8, 1e-6: two FLUID `stable` (ΔT -7.54e-9, -6.17e-7, -6.17e-5 K;
  those are not bounded by c2-iii).
- **c2-iv MET (0 STOP, 0 changed settled point).** tests/f5, f6, test_t03_phase*: ref 754 passed 10 xfailed; after 776
  passed 7 xfailed. Phase log: 27119 calls bitwise identical, 0 moved, 0 settled -> refused; `flash_face` points 548/548
  bitwise (slots, T, P, result, reason, tm_min, records). 17 tests change call sequence; in every one the reference rows
  are an in-order bitwise subsequence of the after rows, the extras being the closures' staging solves
  (`solve_set` ok, one slot returned: the bulk, not the staged slot, vanished, so no conversion): family scan +200,
  mg_lle +40, order invariance +40, drum wiring +78, q4_a8 +42/+15, q4_a9 +75, three phase_check_fluid +36, settle
  +117/+120, X08 case two tests +314 each. Refused -> settles (listed, the intended effect): the repro case point and
  the verifier's `heavy` stream point in four decanter tests (14 reference rows of the looping 200 K TP flash replaced
  by 2). Bracket closures whose report today is a witness and now `within_tau_beta`: none outside the new tests.
  Route solves 296/296 bitwise. Certificates 190/194 identical; 4 FAILED -> VERIFIED (`stream_point.H` fail -> pass;
  state and regularity unchanged): `test_x08_a21_vapor_dormant_at_the_feeds_ll_state`, `..._certifies`,
  `test_x08_case_converges_with_the_registered_routing`, `test_x08_case_through_the_route`.
- **xfail conversions.** All three X08-WO2-F2 strict xfails XPASSed already at part A (the stage-wise rule settles the
  200 K box end): `test_c1_iii_ph_repro_case_point`, `test_x08_case_through_the_route`,
  `test_x08_a21_vapor_dormant_certifies`; converted in 7f3a6907.
- **DECISIONs (build lane, reversible).** (1) The removal's value in the record is the text the removal record carries
  (`np.float64(...)` repr), taken from it, not recomputed. (2) Bracket in-set: the staging solve runs only when the
  closure would otherwise be accepted (len(slots) = len(start)); with a slot lost the closure is refused either way.
  (3) The closure record goes after the solve's removal records and before `bracket [...], one set`. (4) No C ≥ 2
  guard is coded: at C = 1 the stage-wise rule cannot fire (`_over_limit` replaces a bulk slot, so the labels never
  return), and in the battery every C = 1 bracket staging solve lost the bulk (no conversion).
- **Open (for the reviewer).** The bracket bullet has no explicit C ≥ 2 condition; ADR text 64-c says "At C ≥ 2". A
  C = 1 closure whose staged root is dropped by τ_β while the bulk survives would convert; none occurs in the battery.
  Pre-existing: mypy reports `_rachford_rice` lines 380/384 (int array to `_rr_newton`), not touched here.
- **DECISION (5).** The new record is a code literal, so MSG G2 needs a catalogue entry: `stable_within_tau_beta`
  (notice, args point, slot, trial, tm, amount) after `root_switch`; `docs-site/messages/notices.md` regenerated; the
  two `message_entry` fixtures' catalogue sha256 ef86c8fc -> bc4a9094 (precedent F2-WO8 item 8). No served digest moved
  (surface suites pass). The battery's src-diff exclusions gained `messages/catalogue/notices.yaml`.
- **Battery** at c3545b56 (`~/.cache/line07/x08-wo2d.sh`, log `~/.cache/line07/x08-wo2d.log`): `GATE x08-wo2d
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0` (matrix=1 E-F6-4's standing
  miss, 26/55 VERIFIED unchanged); pytest 4986 passed, 28 skipped, 1 deselected, 7 xfailed, 0 failed (1:34:36);
  slice_e2e PASS 8/8; F0 PASS (M1 50/50 ... M9 42/42); `registry_sha256` 04e2648c unmoved; `compiler_sha256` 276e03ae;
  src diff vs 43c557bb outside the allowed files 0 lines; MSG check PASS (485 entries, G2 0 missing). The first run at
  001eaca8 had pytest=1 (the three G2 tests, fixed by c3545b56).

## X08-WO3 (the decanter case on the public route; step 0 premise check: STOP), 2026-12-08 (base a952bdb5)

Brief `docs/briefs/LINE07-X08-WO3.md`. Build lane, one engineer. Step 0 only; parts A to C not started (no change set,
no test, no slice case). Scratch `~/.cache/line07/x08-wo3-scratch/`: `premise.py` (wheel built from `git archive HEAD`
into `site/`, `project init`, `api register_record`, `commit_change`, `solve` under `default`; logs `premise.log` on the
wheel, `premise-co.log` on the checkout), `probe_route.py` (`run_v2_compiled` on the same revision, no monkeypatch,
`record_stack(None)`), `revision.json` (the probe's revision: `decanter_revision()` with `property_methods.default`
`cubic.pr-v1`, component HO and the `pr_kij` set added).

| Item | Yes/no | Where |
| --- | --- | --- |
| (a1) W, H records in the project | yes | `api register_record` (`record-v2-json`, the four identity projections of `benchmarks/x08/components.yaml`) stores W 765dbd4e, H 6c56a69a, HO d904f165, set 4b1ea5b2: the legacy index's SHAs (`application/records_service.py:281`); the wheel's legacy store lacks the file (`pyproject.toml:89-120` packages no `benchmarks/x08`), so on the wheel the project store is the only source |
| (a2) the public route accepts W, H | **no** | `commit_change` commits INVALID and `solve` refuses `revision_not_ready` (SCHEMA-01): `component_unknown(H); component_unknown(HO); component_unknown(W)`, on the wheel and on the checkout alike. F2's context `revision_context` (`application/validation.py:579-593`) knows a component only through the v1 basis of its record's legacy file, `component_basis` (`models/revision_flowsheet.py:230-238`), which has no row for `benchmarks/x08/components.yaml` and returns SYN-001's basis (A, B, C); `revision_v2/validate.py:177-179` refuses each; `application/validation.py:530-545` passes only `construct_unavailable(..., F4)` previews |
| (b) `cubic.pr-v1` with the W-H k_ij set at C = 2 | yes (behind the validator) | `_material` (`application/v2_compiled_run.py:213-228`) builds the lock from the revision's components and `parameter_sets`; the probe, unpatched: CONVERGED, VERIFIED (only `phase_admissibility.feed#feed.spec` `not_applicable`). Condition: the set's rows name HO, so the change set must list HO in `component_set` (not in any substream), else `parameter_set_component_missing` (`records/lock.py:17`; `tests/f4/test_x08_lock.py:28-33`) |
| (c) `std.decanter` and the sinks dispatched | yes (behind the validator) | `_builder` (`application/v2_compiled_run.py:291-316`) by the registry factory (`scripts/registry_builtin.py:82`); the probe ran the registered units, no unit-map patch |

**STOP (C0).** (a2) needs a src edit, which the brief and C4 forbid. What the gap needs (design lane to rule, then a
build order): F2's validation context must know a component from its record, not from a v1 basis table, for a record
that only the project store holds (the wheel case): `revision_context` reads `molar_mass` and `amount_basis` from the
record (as `_facts` already does from the lock, DECISION S3-6), which needs the project's record stack passed into
validation (`validate(revision, task)` today takes no store; callers: commit validation, `solve` readiness in
`application/admission.py:181`, the v2 admission). Size: about 30 lines in `application/validation.py`, the store
plumbing through two or three callers (about 40 lines), tests (about 80 lines). Identity: it changes what validates
(a revision INVALID today becomes READY); every revision valid today keeps its context only if the legacy basis stays
the source for v1 records, so F0 should hold, but `compiler_sha256`/`registry_sha256` coverage of `validation.py` is
not established here. A second, smaller question for the same ruling: §4 says "components W, H"; the registered
`pr_kij` set forces HO into `component_set` (D10). Either the change set lists HO (unused) or a W-H-only set record
is registered (a new record in `components.yaml` moves the legacy index). Default if asked: list HO (no byte moves).

Timing note for the slice case: the unpatched probe had used 6 min 13 s CPU before it finished (end not timed) for one solve and
certificate.

## X08-WO3a (F2's context knows a record-defined component on the compiled route; design round 5): STOP at a(T1), 2026-12-08 (base 6cf34660)

Brief `docs/briefs/LINE07-X08-WO3a.md`; binding `docs/derivations/F6-X08-round5-rulings.md` §3, §4. Build lane, one
engineer. Commits: fbfa10d3 (§3.1-3.4), c2a6fd58 (callers, §3.5), 9221c45b (tests), this log. Scratch
`~/.cache/line07/x08-wo3a-scratch/` (`measure.py`, `sweep.py` + `sweep.log`, `probe_e.py` + `probe_e.log`).

**STOP (a, T1 with the stack; T5).** With the project's stack the case is still INVALID:
`construct_unavailable(property_methods, F4); specification_target_unknown(q_decanter)`. The widening works (W, H, HO
are known; no `component_unknown` is left), and F2 then reaches a second refusal the component fault masked: its
`variables()` (`revision_v2/validate.py:494-516`) renders only connection variable ids, so the unit-field target
`decanter~Q[duty]` (`target_kind`, :524-528) resolves to nothing. At the base it was hidden: with components unknown,
`draft_connection` raises, `undrafted` is set and unresolved variable targets go unreported (:507-511, :526). The
compiler resolves the same target (step 0 (b): the run is CONVERGED, VERIFIED). No existing compiled-route revision
with a unit-field target passes F2 (the flash builder `flash_revision`, also on the X08 records, is refused the same
way with the stack, sweep supplement). Not chosen here (a new F2 rule or a compiled-branch filter is a design
question). Options for the design lane: (i) F2's context also knows each v2 unit's fields from its manifest and
`variables()` renders `<instance>~<field>[<tag>]` for instances of v2 units; (ii) on the compiled branch F2's
`specification_target_unknown` of a `{variable}` target the compiler's `specification_rows`/`admit` resolves is
dropped, as `construct_unavailable(..., F4)` previews are (DECISION F8-SL18b-1). `revision_v2/validate.py` is not
in `COMPILER_MODULES`. Evidence: `test_t1_with_the_stack_ready_on_the_compiled_route` and
`test_t5_through_the_application_service`, both strict xfail with this reason, fail exactly there under
`--runxfail`.

- **DECISION X08-WO3a-1** (T1's message): §4 quotes the no-stack message as `component_unknown(H);
  component_unknown(HO); component_unknown(W)`; the base renders `...; component_unknown(W);
  construct_unavailable(property_methods, F4)` (the F4 preview joins the refused list; step 0's `premise-co.log`
  shows the same 4 items; the step 0 table quoted 3). The no-stack path is base code, so T1 asserts base's bytes.
  Alternative: filter previews from a refused message (moves bytes; not asked). Reversible: the `WITHOUT` constant.
- **DECISION X08-WO3a-2** (an extra test): `test_t5_plumbing_without_the_duty_specification` runs T5's service path
  on the case less `q_decanter` (the STOP's one refusal): commit READY, validate READY, the solve admission admits,
  the job's resolution `v2_compiled`; without the stack the same document is INVALID. It shows §3.5's callers pass
  the stack while T1 and T5 wait. Reversible: delete the test.
- **DECISION X08-WO3a-3** (T4's revision): SYN-001-T06-NET02 with H2O, N2 of `benchmarks/l01/components.yaml` in
  place of A, B (C's specification dropped), raised by `raise_v1` (SYN-001's provider and convention, ADR 0050 D1, as
  `legacy_providers` selects for that source). It lowers; `v2_admission` refuses it `component_unknown(H2O),
  component_unknown(N2)` on the lowered branch with and without the stack, field by field equal, while the stack
  holds both as component records.

| Item | Result | Numbers |
| --- | --- | --- |
| a. T1-T5 | **miss** (STOP above) | `tests/f6/test_record_admission.py`: 5 passed (T1 without the stack, T2, T3, T4, the X08-WO3a-2 plumbing test), 2 strict xfail (T1 with the stack, T5); T1's no-stack message is base's bytes (X08-WO3a-1) |
| b. sweep | met | 2054 JSON files under `benchmarks/`, `tests/`; N = 1 parsed (`benchmarks/f5/fb04/revision.json`, compiled), 0 differences. Supplement (not §4's): 52 v2 documents built in Python (T07 corpus raised by `raise_v1`, the decanter and flash builders): 49 lowered, 3 refused, 2 differences, both in b's admissible class (compiled branch, X08 records the basis lacks and the stack holds: the decanter and flash builders), each now refused `construct_unavailable(property_methods, F4); specification_target_unknown(...)`, the STOP |
| c. battery | met | `GATE x08-wo3a registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4991 passed (4986 + 5 new), 28 skipped, 9 xfailed (7 + 2 new), 0 failed, 1 h 34 min; slice 8/8; matrix 26/55 (standing); MSG check PASS; no existing test changed |
| d. identity | met | `compiler_sha256` 276e03ae..., `registry_sha256` 04e2648c...; F0 PASS (M1 50/50 ... M9 42/42); src diff vs 6cf34660 names only §3's 10 files (148+, 35-), 0 lines outside; surface suites in the battery's pytest set, no served digest moved |
| e. run part | met (S = 2) | `probe_e.py` (checkout; `run_v2_compiled` with the project's stack, records registered as step 0 did, HO last): CONVERGED, VERIFIED, only `phase_admissibility.feed#feed.spec` `not_applicable`; signature (FLUID, FLUID.2, FLUID.3), routing as §4; T_drum rel 9.03e-17; worst relative outlet amount 1.38e-15 (τ_E 0.0351 W). `_rachford_rice` 6663 calls, all `ln_phi.shape[1]` = 2; stability entries (`tangent_plane` per active phase, `stability`) 2133, all length 2 |
| e. premise.py | blocked | commit is INVALID by the STOP, so the CLI solve (wheel and checkout) was not run |

**OQ-R5-1 (timing).** One solve with certificate: wall 390.9 s, CPU 390.7 s (OMP 1); profiled 506.7 s. cProfile top
cumulative: `_bracketed` (12 calls, 504.8 s) > `solve_set` (1917, 408.0 s) > `_closure_within_tau_beta` (320,
343.2 s) > `cubic_pr.evaluate` (127 012 calls, 270.7 s) > `_substitution` (6663, 252.5 s); 17 `native_flash` calls.
The time is the multiphase flash's bracketing and τ_β closure at C = 2, not HO.

## X08-WO3a2 (a unit-field specification target on the compiled branch; DECISION LINE07-X08-WO3a-ii): STOP at c, 2026-12-08 (base 929e6a84)

Brief `docs/briefs/LINE07-X08-WO3a2.md`. Build lane, one engineer. Commits: 93c3defd (`units_v2/binding.py`
`unit_field_targets`, `admit` carries it; `application/validation.py` drops F2's refusal of a judged target), fdf3a107
(T1 with the stack and T5 converted from strict xfail; M1, M2), this log. Scratch `~/.cache/line07/x08-wo3a2-scratch/`
(`sweep2.py`, `base.json`/`head.json`, `m2.py`, `premise2.py`, `checkout/`, `wheel/`, `site/`).

**STOP (c).** Commit is READY on the checkout and the wheel; the solve job fails before compiling:
`revision_unsupported: route v2_compiled no longer binds revision 'x08-r1'`, `unbound` `unsupported(not_v2_compiled)`
(solve 2.1 s checkout, 1.4 s wheel). Cause: the job's execution re-binds the recorded route with
`revision_run.bind_route(solve_path, document, surrogates=...)` (`jobs/runner.py:656`), whose `v2_compiled` branch
calls `_compiled(document)` without the project's record stack (`revision_run.py:307`), so F2 sees the X08 components
as unknown and the outcome is not `compiled`. WO3a §3.5 passed the stack to the route's *selection*
(`runner.py:739`, `_resolution`; T5 checks that) but not to this re-bind; `revision_replay.py:444` (rerun) is the same
call. Proposed fix (outside this order's two files, hence the STOP): `bind_route(..., records=None)` passed on to
`_compiled(document, records)`, and the runner passes `self.context.record_stack()` at :656 (rerun: the replay's stack).
Neither file is in `COMPILER_MODULES`.

- **DECISION X08-WO3a2-1 (the lookup).** A unit's fields are `declare(binding).owned_variables` on the unit the run
  builds (`v2_compiled_run._builder`, `_parameter_refusals`, `_parameter`, imported lazily, only when some `{variable}`
  target names an instance of a v2 unit), bound on its material ports by connection id as the run binds them, without
  definition SHA or method set (the D4 owned ids read neither). These are the ids `compile_units` adds to `kinds`
  (`_checked` holds the contribution's owned variables to them). Alternative rejected: the registry manifest's
  `internal_variables` plus unconnected energy ports (`std.declaration`'s rule restated: a second list, and wrong for
  `std.pump`, whose fields follow its `work_model` variant). Reversible: the one function `_owned_variables`.
- **DECISION X08-WO3a2-2 (fail closed).** An instance the run does not build (a `_builder` refusal, a parameter refusal,
  or the builder or `declare` raising `KeyError`/`ValueError`/`UnitConversionError`) is not judged; F2's refusal of its
  target stays (base bytes). A target that names a point (`<i>#<p>~...`) of a v2 instance is judged and refused, as the
  compiler (no point variable is in its `kinds`) and F2 both do.
- **DECISION X08-WO3a2-3 (M1's "exactly").** With the stack `v2_admission` refuses `(construct_unavailable(
  property_methods, F4), specification_target_unknown(q_decanter))`: F2's F4 preview joins any refused list
  (X08-WO3a-1); the target refusal is the one other item, and `admit` alone returns exactly
  `(specification_target_unknown(q_decanter),)`.
- **Open (design lane).** A judged target's *kind* is still the compiler's (`quantity_kind_mismatch` at the solve):
  `declare` gives ids only; kinds come from `contribute`, which needs the material. The run's `admit` now refuses a bad
  unit-field target before `compile_units` (`V2RunRefusedError`, same code).

| Item | Result | Numbers |
| --- | --- | --- |
| a. T1, T5, M1, M2 | met | `tests/f6/test_record_admission.py` 9 passed, 0 xfail (T1 with the stack and T5 converted; M1 refused `(construct_unavailable(property_methods, F4), specification_target_unknown(q_decanter))`, `admit` alone the target refusal; M2 `construct_unavailable(property_methods, F4); specification_target_unknown(n_feed)` with and without the stack, base 929e6a84's bytes, `unit_field_targets` empty) |
| b. sweep | met | `sweep2.py` on the base tree (git archive 929e6a84) and the head, field-by-field: 2054 JSON files, N = 1 parsed (FB-04, compiled), 0 differences; 52 Python-built documents, 2 differences, both with the stack only, both admissible: `decanter` and `flash` refused `construct_unavailable(property_methods, F4); specification_target_unknown(q_decanter / q_flash)` at the base, `compiled` at the head. Without the stack 0 differences. Head outcomes without/with stack: lowered 49/49, refused 3/1, compiled 1/3 |
| c. premise.py | **miss** (STOP above) | `premise2.py` (copy; per-mode project dirs, solve timed), checkout and wheel (`pip wheel` of fdf3a107, installed `--target site`): register 4 records, commit READY_FOR_SIMULATION on both; solve job `failed`, `revision_unsupported` / `unsupported(not_v2_compiled)`, 2.1 s and 1.4 s; no solve ran |
| d. identity | met | `compiler_sha256` 276e03ae9038..., `registry_sha256` 04e2648c8740... (the battery's one-liner called it as a method; re-read as the attribute); F0 PASS (M1 50/50 ... M9 42/42); `git diff --stat 929e6a84 -- src`: 2 files, 106+, 2-; 0 lines outside the two |
| e. battery | met | `GATE x08-wo3a2 registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4995 passed (4991 + 2 converted + M1, M2), 28 skipped, 7 xfailed (9 - 2), 0 failed, 1 h 35 min; slice 8/8; matrix 26/55 (standing); MSG check PASS |

## X08-WO3a3 (the job's route re-bind carries the record stack): STOP at d (battery pytest=1), 2026-12-08 (base a19903e2)

Commit `8c33dcc0`. `bind_route(..., records=None)` passes `records` to `_compiled`; `jobs/runner.py` (the bind at the
job's `bind` stage) passes `records=self.context.record_stack()`; `ApplicationRevisionRoutes.bind` gains the same
keyword (and the `StoreStack` import) and forwards it.

- **`.bind(` callers (grep over `src`).** `studies/nlp/revision_host.py:227, 297, 410, 480` call `routes.bind(ROUTE, ...)`
  with `ROUTE = "revision_eo"` (`:93`), and `studies/nlp/host.py:239`'s protocol types `solve_path` as
  `Literal["revision_eo"]`; `studies/trust_region/parent.py:239, 285` call a services `bind` of the same route. None can
  reach `v2_compiled`, and `studies` is outside the allowed files (and never imports `application`): unchanged.
- **Step 2 (`revision_replay.py:444`, `_rerun_inputs`).** Unreachable for `v2_compiled`: `SOLVE_PATHS`
  (`revision_run.py:133`) excludes `v2_compiled` ("a v2-compiled bundle has no `solve-path.json`", `:131-132`), so
  `solve_path in SOLVE_PATHS` is false for it; and a v2-format bundle goes to `_reproduce_v2` at `:255-256` before
  `_rerun_inputs`. Nothing changed there.
- **Test.** `test_t1_the_jobs_rebind_carries_the_stack` (`tests/f6/test_record_admission.py`): with `records` a `Route`
  on `v2_compiled`; without, `Unbound("unsupported", "not_v2_compiled")`. File: 10 passed.

| Item | Result | Numbers |
| --- | --- | --- |
| a. tests | met | `test_record_admission.py` 10 passed |
| b. premise | met | checkout: commit READY_FOR_SIMULATION, solve rc 0, CONVERGED, VERIFIED, wall 399.1 s; wheel (`pip wheel` of 8c33dcc0, `--target site`): same, wall 404.5 s; the certificate's only `not_applicable` is `phase_admissibility.feed#feed.spec` (both) |
| c. identity | met | `compiler_sha256` 276e03ae9038..., `registry_sha256` 04e2648c8740...; F0 PASS (`f0=0`); src diff outside the allowed files 0 lines |
| d. battery | **miss** | `GATE x08-wo3a3 registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=1 slice=0 f0=0`; pytest 4996 passed, 28 skipped, 7 xfailed, 0 failed (rc 1); slice 8/8; matrix 26/55 |

**STOP (d).** pytest's exit code is 1 with 0 failures: `tests/conftest.py:pytest_sessionfinish` (MSG-G3) sets
`TESTS_FAILED` for a code emitted at the audit hook with no catalogue entry. The new test's `Unbound("unsupported",
"not_v2_compiled")` (without `records`) is the first test emission of `not_v2_compiled` (`binding_common.py:46`); the
battery's grep drops the line `MSG-G3 miss: not_v2_compiled (first emitted by openflowsheet.application.revision_run)`
(seen in the targeted run). `src/openflowsheet/messages/catalogue/refusals.yaml` has no entry for it, and the catalogue
is outside this order's files. Resolution is the caller's: add the catalogue entry (a stub or complete one), or drop the
"without records" half of the test.

## X08-WO3 (resumed after X08-WO3a, a2, a3: the decanter case on the public route), 2026-12-09 (base 18571326)

Brief `docs/briefs/LINE07-X08-WO3.md` (amended 2026-12-08 by design round 5 §5). Build lane, one engineer.

**Step 0 (premise check).** Evidence: X08-WO3a3's premise run (`~/.cache/line07/x08-wo3a3-scratch/premise3.py`,
records registered with `api register_record`, the change set with HO last, `solve` under `default`) at 8c33dcc0; the
only commit since (18571326) adds a catalogue stub and re-pins the catalogue digest, nothing on the route.

| Item | Yes/no | Where |
| --- | --- | --- |
| (a1) W, H from records in the project | yes | `api register_record` stores W 765dbd4e, H 6c56a69a, HO d904f165, set 4b1ea5b2 (`application/records_service.py:281`); on the wheel the project store is the only source |
| (a2) the public route accepts W, H | yes | commit READY_FOR_SIMULATION on wheel and checkout: F2's context reads a record-defined component from the record stack (X08-WO3a, `application/validation.py`); the job's re-bind carries the stack (X08-WO3a3, `application/jobs/runner.py`, `revision_run.py` `bind_route(..., records=)`); solve rc 0, CONVERGED, VERIFIED, wall 399.1 s (checkout), 404.5 s (wheel) |
| (b) `cubic.pr-v1` with the W-H k_ij set at C = 2 | yes | `_material` (`application/v2_compiled_run.py:217`) locks W, H, HO and the `pr_kij` set; HO is in no substream, so every point and row has C = 2; data lock in the bundle |
| (c) `std.decanter` and the sinks dispatched | yes | `_builder` (`application/v2_compiled_run.py:295`) by the registry factory (`scripts/registry_builtin.py`); certificate rows `residual.decanter.*`, `stream_point.{V,L,H}` pass |
| (d) the four X08 records embedded in the v2 bundle | yes | the wheel bundle's `records-index.json`: all four entries `embedded: true`, each source `legacy.x08` `permitted` (`run/bundle_v2.py:113`); the replay reads them through `served_stack` (`run/replay_v2.py:129`) |

Every row yes: parts A to C proceed.

**Parts A to C.** Commits fb9f4716 (A and B: `benchmarks/x08/{changeset,revision}.json`, `tests/x08/test_decanter.py`),
dd6c5fb6 (C: `scripts/slice_e2e.py --case x08-decanter`, `tests/test_sl19_slice_e2e.py`).

- **A22 (public route, checkout, in-process CLI `api commit_change` + `solve` under `default`).** READY_FOR_SIMULATION;
  completed, CONVERGED, VERIFIED, solve wall 416.5 s. Routing vapor=FLUID.2; light=FLUID; heavy=FLUID.3; drum
  signature FLUID+FLUID.2+FLUID.3; drum T 335.1677757530086 K (rel 9.03e-17); worst relative amount error 1.38e-15
  (heavy n_H trace: |Δ ln n| within 1e-8); worst outlet ĥ error 4.657e-10 J/kg (heavy), worst ratio to τ_E/ṁ_port
  1.25e-08; worst outlet T rel 5.99e-16; Q 1155601.09751954 W == Q_spec; τ_E 0.03513054025519541 W.
- **A23.** Energy residual 2.328e-10 W ≤ τ_E. All to `light`: residual 2.328e-10 W (closes), A22 misses vapor n_total
  20.000 and heavy n_total 36.053 mol/s.
- **A24** (test doubles at the converged state). Light/heavy swapped: light n_total off by 7.8936 mol/s (heavy the
  same). Slot-ordinal router: vapor=FLUID; light=FLUID.2; heavy=FLUID.3, light n_total off by 23.947 mol/s. T read as
  ĥ (feed ĥ 300.0 J/kg, ĥ_D 196 459.42 J/kg): drum signature FLUID (one phase), drum T 417.3528 K (rel 0.245).
  Control: the registered router at the same state gives no miss. File: 7 passed in 562 s.

**DECISION X08-WO3-1.** A25's "replay class `identical`" read as S-5's criterion: `reproduce` (rerun) `exact_replay`,
`MATCH`, 0 differences, `bitwise_floats` true, and the rerun's structural, R0 and state SHAs equal to the bundle's (no
class named `identical` exists in `src`). Alternative: a new replay-class field. Reversible by: rewording, no code.

**DECISION X08-WO3-2.** A22's readings that no public operation returns (the drum's routing, the outlets' T) come
from the route's own `run_v2_compiled` result, taken by a spy that returns it unchanged during the in-process CLI
`solve` (the inline executor); the test asserts its `solution_state` equals the bundle's. Alternative: S-2's pattern, a
second solve from the bundle (+7 min per test run). Reversible by: swapping the fixture.

**DECISION X08-WO3-3.** A24's mutated runs are test doubles evaluated at the converged state, not re-solved: the
decanter's routed rows tie each port to the summed amounts of the phases its assignment names, so a mutated router's
ports are the drum's phases regrouped (`discover` at the drum, `routing.route` with the swapped `Routing`, an
ordinal `Assignment`); the T-as-ĥ feed moves `I~h` to 300.0 and `decanter~x[h]` by DEC-energy, and `discover` gives
the drum there. Alternative: three mutated solves (about 20 min). Reversible by: one test each.

**DECISION X08-WO3-4.** `revision.json`: `revision_id` `x08-decanter-r1`, provenance actor `X08-WO3`; both files
generated by the test's `case_revision()`/`case_change_set()` from f6's `decanter_revision()` and asserted equal to
them. The test does not register records (the checkout's legacy store holds them); the slice registers the four on
both trees (a worker `x08records` exports them from the checkout, since the wheel ships no `benchmarks/x08`).

**DECISION X08-WO3-5.** Parts A and B share one test file and one commit; `--case` with `--only` is refused; the
checkout's case run (S-5's second source) reports its problems on S-5's line.

**Battery** (`~/.cache/line07/x08-wo3.sh`, base 18571326, no src exclusions, `tests/x08` and
`tests/test_sl19_slice_e2e.py` added, plus the `--case` run): `GATE x08-wo3 registry=0 records=0 matrix=1 zeroflow=0
ruff=0 format=0 docpages=0 pytest=0 slice=0 case=0 f0=0`; pytest 5014 passed, 28 skipped, 7 xfailed, 0 failed
(6230.6 s); `SUMMARY slice_e2e PASS 8/8`; matrix 26/55 (E-F6-4's standing miss); `compiler_sha256` 276e03ae9038...,
`registry_sha256` 04e2648c8740...; F0 PASS; src diff vs 18571326 0 lines; MSG check PASS.

**A25 / C3** (`slice_e2e --case x08-decanter`, in the battery): `S-1 PASS` on the wheel: READY_FOR_SIMULATION,
CONVERGED VERIFIED in 398.3 s, drum FLUID+FLUID.2+FLUID.3, worst amount error 1.38e-15 relative, 4/4 records embedded
and permitted; `S-5 PASS` checkout->wheel and wheel->checkout: `exact_replay` MATCH, 0 differences, bitwise floats
true, structural/R0/state SHAs equal; `SUMMARY slice_e2e x08-decanter PASS 2/2`.

## X08-WO4 (native phase-boundary failures made diagnostic; Codex R6, DECISION LINE07-CR-1), 2026-12-09 (base 964e4e6b)

**Step 0: the class table** (read at 964e4e6b; anchors verified by line).

*Route.* A native F5 point (MG face, `cubic.pr-v1` on W/H) is reached only through `run_v2_compiled` ->
`phase/contract.solve` (`application/v2_compiled_run.py:1290`). The legacy emitters and carriers the brief names,
`models/thermal/kernel.py:552` (`phase_regime_mismatch`), `orchestrator/region_screen.py:154-156, :243-246`,
`orchestrator/region.py`, `RegionAttempt.observations`, the partial checkpoint and `FailureBundle` (`region_bundle`
:284, `refusal_bundle` :420), are never reached from a native point: nothing in `orchestrator/` or
`verify/failure.py` imports `phase/` or `material.model`, and a v2-compiled session writes bundle v2 with no failure
bundle (`application/revision_run.py:963-964`). The native carriers are `ContractResult` (in memory: `outcome`,
`signature`, `attempts: AttemptRecord`, `closure`, `message`, `flags`, `x`) and, on a converged run only, the
certificate's `phase_report` (`v2_compiled_run.py:1233-1264`, `tm_min` per point). `AttemptRecord`
(`phase/contract.py:293-308`) has no `observations` field: the controller's `Decision.observations`
(`orchestrator/phase_contract.py:385-386`; e.g. `swapped_row:<row>` at `contract.py:822`) is dropped when the
record is built (`contract.py:825-837`). `flash:zero_flow` (`phase/flash.py:129, :194`) is unreachable on the
route: a dormant point is not flashed (`material/model.py:576`).

*Paths.* MG-VB (P 1.5e5 Pa, z_A 0.1, T_bub +- 1 K) on a `std.flash` drum under MG-LL's material patch
(`tests/f6/routed_support.py` `mg_ll`); PR-LB (P 5e5 Pa, z_W 1e-3, T_bd +- 2 K) on `std.decanter` under
`decanter_route` (`tests/f6/test_std_decanter.py:179`, W/H PR), feed T and P moved to the path. Perturbations
(DECISION X08-WO4-1): **MG-VB'** = MG-VB at P 2.0e5 Pa (T_bub moves up); **PR-LB'** = PR-LB at z_W 2e-3 (T_bd moves
up). States and methods from `test_e_f5_7_boundary_paths` (`tests/f5/test_indicators_cgt1.py:224`), not restated.

*Legend.* Items: (v) decisive stability or admissibility value, (s) phase signature, (r) attempted restart,
(n) nearest valid result. C carried; F absent, fillable in an existing field; N(Qk) needs a new semantic, design
question X08-WO4-Qk. "all four" = MG-VB, MG-VB', PR-LB, PR-LB' (same emitter, code and carrier; production differs
only by the path state).

| class | path | produced by | emitter | surfaced code | carrier | (v) | (s) | (r) | (n) |
|---|---|---|---|---|---|---|---|---|---|
| wrong regime | MG-VB, MG-VB' | state: drum T spec at T_bub + 1 K, initializer opening one-liquid; mutation if the opening is already two-phase: `MaterialModel.discover` at the opening answers `(LIQUID,)` | `contract.py:561-571` (screen) or `:494-501` (closure) | cause `kernel_disagrees(<point>, <set>)` / `inadmissible(<point>, <set>)` on a `phase_set` slot | `ContractResult.attempts[k].cause`, `.decision` | N(Q1): ι, tm_min of the refused attempt computed (`Indicators.iota`, `run.closure`) but not on the record; `phase_report.tm_min` is the final state's | C `AttemptRecord.signature` | C `decision` restart, next record's `opening_source`, `opening_trial` | C on a converged restart (certified x, `phase_report`); else N(Q2) |
| wrong regime | PR-LB, PR-LB' | state: decanter T spec at T_bd - 2 K, opening one-FLUID at T_bd + 2 K; same mutation, answering `(FLUID,)` | as above | as above | as above | N(Q1) | C | C | C converged; else N(Q2) |
| zero flow | MG-VB, MG-VB' | state: drum T in (T_bub - 1 K, T_bub), vapour outlet opened present (form flip); spec: an outlet specification on the vanished vapour for the terminal `zero_flow_conflict` | `contract.py:503-522` (form closure); `:815-822` (conflict) | cause `kernel_disagrees(<unit>, absent\|present)` on a `zero_flow_form` slot; terminal `SPECIFICATION_CONFLICT`, `zero_flow_conflict(<row>)` | `attempts[k].cause`, `signature` coordinate; `ContractResult.outcome`, `.message` | N(Q1): the swapped row's value is in `Decision.observations`, dropped; the vanishing amount not kept | C | C | C converged; else N(Q2) |
| zero flow | PR-LB, PR-LB' | state: decanter at T_bd + 2 K with the heavy outlet opened present; spec as above on the heavy outlet | as above | as above | as above | N(Q1) | C | C | C converged; else N(Q2) |
| ambiguous phase or root | MG-VB, MG-VB' | mutation: `material_model.track` answers every slot untracked (as `test_c3_tracked_screen_and_the_untracked_fall_to_the_closure`); root ambiguity **not producible**: the MG face has no root choice | `phase/indicators.py:73-78` (`Untracked`), read at `contract.py:420-433` | **none on the carrier**: `indicator_untracked(<point>, <p>)` stays in `Indicators`; the contract counts `flags["indicator"]` and the closure decides | `ContractResult.flags` (count only) | N(Q3) (λ_min(B) at W_p not kept) | C | C | N(Q2) |
| ambiguous phase or root | PR-LB, PR-LB' | mutation as MG; root: a slot's root forced absent (`multiphase.py:222`) | `indicators.py:73-78`; `multiphase.py:222` -> `DomainError` (`material/model.py:589`) -> `contract.py:430` flag `refused` | **none on the carrier**: untracked as MG; the absent root is an uncoded `FlashError` message | `flags`, `message` text | N(Q3) | C | C | N(Q2) |
| numerical failure | MG-VB, MG-VB' | mutation: the residual answers a non-finite value at the path state (or a policy iteration cap of 1) | `numerics/newton.py:314` (`EVALUATION_ERROR`, `LINE_SEARCH_FAILED`), `:733-737` (`LINEAR_SOLVE_FAILED`); `contract.py:772` (opening `DomainError`) | `ContractResult.outcome` in `SolveOutcome` (no catalogue refusal code) | `.outcome`, `attempts[k].core_outcome`, `.decision` terminal | N(Q1): the failing residual norm or evaluation not on the record | C | C (terminal: none attempted, recorded as such) | N(Q2): `x` is the last iterate, no admissibility claim; no partial checkpoint on the contract |
| numerical failure | PR-LB, PR-LB' | as MG | as MG | as MG | as MG | N(Q1) | C | C | N(Q2) |

*Reading.* No item on the native route is "absent, fillable in an existing field": every absent item needs a
carrier field the contract does not have. Part B therefore has nothing to fill without the design lane; the four
classes separate on the carrier as: wrong regime and zero flow by the restart cause's slot coordinate
(`phase_set` vs `zero_flow_form`; both use the cause word `kernel_disagrees`), numerical failure by `outcome`; the
ambiguous class has no surfaced code (Q3).

*Design questions (for the X08 reviewer pass).*
- **X08-WO4-Q0** The brief's carriers (`FailureBundle`, `RegionAttempt.observations`, the partial checkpoint) belong
  to the legacy region route, which no native point reaches; which carrier is the public one for a native failure
  (`ContractResult` is in memory; bundle v2 serializes neither attempts nor a failure bundle)?
- **X08-WO4-Q1** May `AttemptRecord` carry `observations: Mapping[str, float]` with `RegionAttempt.observations`'
  meaning (the numbers behind the cause: ι or tm_min of the refused point, the swapped row's value, the failing
  residual norm), copied from `Decision.observations`?
- **X08-WO4-Q2** The nearest valid result on the contract: K03 §12.5's partial checkpoint (last attempt that accepted
  a step) as a `ContractResult` field, or `merge_best_iterate`, or none?
- **X08-WO4-Q3** The ambiguous class surfaces no code: should `indicator_untracked(<point>, <p>)` and an absent root
  reach the record (a cause or a flag code), and is an absent root its own code or `root_switch`?

*Stopped here* (context cap, brief "commit after a part"): Parts A and B not started; the rest runs from the brief
as **X08-WO4-B**, starting at Part A with this table (no item is F, so Part A's xfails are all strict N(Qk)). C4 and
C5 not run (no code changed).

## X08-WO5 (the X08 review's fix round), 2026-12-11 (base 39955c3f)

- **F-1** c61c60db: `v2_certificate.py` `unit_checks`: when the fresh method's `description.fluid_model` is `single`,
  `phase_admissibility.<unit>.inlet` is `not_applicable` ("single fluid model: no character test (sheet §4.8)"); `split`
  keeps the test. `tests/f6/test_machine_inlet_character.py`: split LIQUID at a turbine inlet fails, single gives
  `not_applicable`, split without the phase passes. `coverage_matrix.py --check`: 53 admitted, 50 VERIFIED, the three
  pr-c1 misses (std.decanter, std.flash, std.pump on composed.pr-c1-v1) alone, 1 problem; no case changes status. F6S-Q4's fact: the three
  `cubic.pr-v1` machine cases (turbine, compressor, pump) are all VERIFIED; the inlet signature is `FLUID` (one slot)
  in each (inlet T 700 K, 700 K, 350 K); the run does not record the root character (vapor-like or liquid-like),
  only the label, so that fact is not on the record.
- **F-2** 6993ef38: `test_c4_...` asserts the measured path (CONVERGED, 3 attempts, count 0); manifest limitations[11]
  removed, "Strict xfail k of 7" read "of 6" (the old 7 of 7 is 6 of 6).
- **F-3** 92407136: the two `Coded` xfail escapes and `TODAY`/`CLOSES` removed; each is now `assert not isinstance(..., Coded)`.
- **F-5, F-6, F-7** 17845d09: `solve_set` docstring (2τ r_p; the 3(π+S)εr gate empirical); A22 pins τ_E =
  0.03513054025519541 W (rel 1e-12, X08-WO3's measured double; no helper outside the certificate computes it);
  concurrency sentences in `delegated_face.py` and `material/model.py` module docstrings.
- **Harvest follow-on** (DECISION X08-WO5-1: removing limitations[11] moved `tests/test_t08_w2_support_envelope.py::test_a21`;
  the X08 rows of `benchmarks/t08/support_envelope.yaml` re-indexed and re-hashed mechanically (row for the removed entry
  dropped), `docs/support-matrix.md` re-emitted, `HARVEST_SIZE` (118, 1247, 176) -> (118, 1246, 176). Alternative: keep the
  manifest entry. Reversible by: revert this commit and the F-2 manifest edit.)
- **Gate numbers.** C1: coverage `--check` 53 admitted, 50 VERIFIED, misses decanter/flash/pump @ pr-c1 only; 3 new tests
  pass. C2: `tests/f6 tests/f4/test_q9_route.py tests/x08 tests/f5`: 834 passed, 6 xfailed, 0 failed. C3: surface suites,
  evidence manifests, harvest 1148 passed, 19 skipped, 0 failed after the harvest follow-on (one failure before it:
  test_a21); F0 PASS; ruff clean.

## X08-WO4-B (native phase-boundary failures made diagnostic, Parts A and B): STOP at Part A (C1 miss), 2026-12-11 (base ae18ec52, X08-WO5's head)

*Part A* (`tests/f5/test_boundary_diagnostics.py`): 20 cells (4 paths x {wrong regime, zero flow, ambiguous
untracked, numerical, ambiguous root}; the 2 MG root cells strict xfail, not producible), each one
`run_v2_compiled` run read off `V2CompiledRun.result`; class test (20) and item test (20 x v, s, r, n).
Perturbed boundaries on `_boundary` (test_indicators_cgt1): MG-VB 347.5988642968 K, MG-VB' (2 bar)
357.5445751714 K, PR-LB 319.9901109504 K, PR-LB' (z_W 2e-3) 336.6202566693 K.

- DECISION X08-WO4-B-1 (test class map): the route's restart cause is `phase_wall(<why>,
  <coordinate>:<subject>:<from>-><to>)` (not the table's `kernel_disagrees`/`inadmissible`); the map reads its
  coordinate. A wrong-regime run and a zero-flow run each carry both a `phase_set` and a `zero_flow_form` cause
  (MG-VB: `phase_set LIQUID->VAPOR+LIQUID`, then `flash_outlet_vapor present->absent`; PR-LB': `phase_set
  FLUID+FLUID.2->FLUID`, then `flash_outlet_heavy absent->present`), so a form moving to `present` (an outlet
  vanished) decides zero flow, any other phase-set or form move wrong regime. Alternative: first cause wins
  (misclasses PR-LB' zero flow). Reversible by: editing `CAUSES` in the test.
- DECISION X08-WO4-B-2 (harness): the route's `_flash_start` opens the drum at its solved state (ĥ_D from
  Q_spec): every cell converged in 0 iterations, no screen ran. The test double `_feed_start` opens it at the
  feed's state (Q read as 0), the step-0 table's "initializer opening one-liquid". The root-absent double arms
  after `contract._open` (armed earlier, the opening's own PH flash met it: EVALUATION_ERROR with no attempt).

*Measured* (outcome; attempts' causes): wrong regime, all 4 paths: CONVERGED, 3 attempts (`phase_wall(patience,
phase_set ...)`, `phase_wall(stall, zero_flow_form ... present->absent)`, converged). Zero flow: PR-LB'
CONVERGED, 3 attempts (above); **MG-VB, MG-VB', PR-LB: BOUND_BLOCKED, 1 attempt, terminal, no cause**.
Ambiguous untracked, 4 paths: CONVERGED in 1 attempt, nothing on the carrier (Part B's notes). Numerical (cap
1): BUDGET_EXHAUSTED, terminal, no cause, all 4. Root absent: PR-LB, PR-LB' STAGNATION, terminal, no cause
(`flags.refused` 77 / 79).

*Findings.*
- **X08-WO4-B-Q4 (design question, C1 miss).** On MG-VB, MG-VB' and PR-LB a vanishing outlet surfaces as
  `BOUND_BLOCKED` (the vanishing phase's amount on its lower bound; `NewtonResult.blocked_by` holds the
  variables) before any zero-flow screen or closure fires: no cause, so the carrier cannot tell it from a
  numerical failure. Ruling 1's fields do not close it (`observations` is floats; `blocked_by` is ids). Needs a
  ruling: e.g. a `blocked:<variable>` observation or note, and a class rule "BOUND_BLOCKED on a phase amount =
  zero flow"; or a controller change (rejected for this WO). The three cells are strict xfails naming it.
- F-B1: a `DomainError` escapes `contract.solve` from `problem.pattern()` at an attempt's start
  (`contract.py:790`): PR-LB, feed T_bd - 1 K, drum T_bd + 2 K duty, `_feed_start`: "drum#drum: removed
  FLUID.2: amount fraction 2.14e-13 (the set changed)". No `ContractResult`.
- F-B2: `indicator_untracked` (ADR 0064 "New catalogue codes") has no catalogue entry; ruling 1 calls the notes
  "catalogued codes". Only `root_absent` is in this WO's scope.
- F-B3: two uncoded root-absent `FlashError`s, `phase/multiphase.py:237` (the brief's :222) and `:865`.

*Stopped here* (brief: "a miss is a STOP"; context about 145k of 150k): Part A committed with the strict xfails
(Part B items v, n; the ambiguous class; the three Q4 cells). Part B not started: the three fields, `root_absent`
(notices.yaml; not in released-codes.txt, unreleased notices are not listed there), the message prefix, the
xfail conversion. C3 to C5 not run. Part A run: 45 passed, 55 xfailed (strict), 632 s.

## X08-WO4-C (Part B of the native-failure diagnostics, continues X08-WO4-B), 2026-12-11 (base 107e28ed)

Commits: 618fed45 (notices), 4df7edec (multiphase), 0cece199 (contract carrier + Q4), 2e59c532 (test), 8085f27c
(two test doubles).

- **Part B.** `AttemptRecord.observations` (`iota:<point>:<label>`, `tm_min:<point>` from the refused screen's
  `Indicators`, keyed by the trial state's bytes and read off the conversion's opening; `tm_min:<point>` of an
  `inadmissible` closure; `amount:<point>:<label>`; `residual_norm` = the core's `residual_inf` on any non-converged
  core outcome; the decision's own, e.g. `swapped_row`), `AttemptRecord.notes` (`indicator_untracked(<point>,
  <label>)` from every screen's `Indicators.untracked`; `root_absent(<point>, <label>, <root>)` parsed from a
  `DomainError` the screen or residual met), `ContractResult.nearest` (`NearestResult`: last core-converged attempt,
  else the last attempt's x when it accepted a step, else `None`). All defaulted, out of `render()`; nothing else
  reads them.
- **DECISION X08-WO4-C-1 (Q4's phase-amount test).** `blocked_by` names port amount variables, not slots; the
  contract asks the problem through an optional `CompiledProblem.phase_amounts(vid, x)` (getattr, as `settle`):
  `V2CompiledProblem` answers from its routed rows (`_route_rows`, the open assignment), value = the phase's
  amount of that component at x (`evaluation.phase_amounts[slot][k]`, the number the routed row reads). Measured:
  MG-VB `O_vapor@mixed~n[HO]`, PR-LB `O_heavy@mixed~n[H]`. Alternative: any terminal BOUND_BLOCKED with a non-empty
  `blocked_by` (would call a feed-bound block zero flow). Reversible by: 0cece199's `phase_amounts` hunks.
- **DECISION X08-WO4-C-2 (class-map precedence, test only).** Real C = 2 screens leave the next-but-one slot
  untracked on ordinary runs (MG `LIQUID.2`, PR `FLUID.3`), so MG's numerical cells carried
  `indicator_untracked` notes and read ambiguous. Order now: causes, terminal code, Q4 rule, a `root_absent` note,
  a failure outcome (numerical), an `indicator_untracked` note. Alternative: notes before failure (misclasses 2).
  Reversible by: `BEFORE_FAILURE` in the test.
- **DECISION X08-WO4-C-3 (absent root reaches the record).** The face's root-absent `FlashError` is met inside the
  fixed-set Newton's line search, which backtracks from it and ends "stalled": the code never reached the contract
  (root cells: 77 domain messages, all "stalled"). The stall message now appends the last `root_absent: ...` it
  backtracked from (`multiphase.py` line search); no numeric change. Reversible by: 4df7edec's second hunk.
- **DECISION X08-WO4-C-4 (zero flow on a refused screen).** PR-LB' zero flow's decisive attempt restarts on a
  `refused` screen ("removed FLUID.2: amount fraction np.float64(2.106e-13) (the set changed)"): its
  `amount:<point>:<label>` is read back from that message (`repr`, exact). Alternative: a typed refusal carrying the
  value (a new field). Reversible by: the `_REMOVED` hunk of 0cece199.
- **F-B1:** not reproduced. The logged reproducer through `run_v2_compiled` returns `BOUND_BLOCKED` (1 attempt) on
  107e28ed and on this branch; 9 neighbouring PR-LB/PR-LB' feed/drum offsets return CONVERGED or BOUND_BLOCKED, none
  raises. No `contract.solve` change; the case is `test_f_b1_the_logged_reproducer_ends_on_the_carrier`.
- **F-B2/F-B3:** `indicator_untracked` and `root_absent` notices (complete, prose); both absent-root
  `FlashError`s lead with `root_absent: `.
- **Hash moves.** `compiler_sha256` cfbfa5a5 -> 2459dbb3 (phase/contract.py, phase/multiphase.py in
  COMPILER_MODULES). Message catalogue sha256 b3f36033 -> a50daf98 (two notices), re-pinned in the two
  `message_entry` fixtures; `docs-site/messages/notices.md` regenerated. `registry_sha256` 26ea37e9 unmoved.
- **C1** 18 producible cells, 4 classes, 18/18 classified (2 MG root cells strict xfail, not producible). **C2**
  91 passed, 10 strict xfailed, 676 s. **C3** (`~/.cache/line07/x08-wo4c-scratch/c3.py`): relabel wrong regime 4
  cells fail, zero flow by cause 1, zero flow by Q4 3, ambiguous 6, numerical 4; drop observations 12, notes 6,
  nearest 18, `amount:` 3 (classes).
- **C5 run 1** (at 2e59c532): GATE matrix=1 (3 pr-c1), pytest=1: 3 failed (two screen test doubles lacked the new
  state: `test_c3_the_screen_reads_the_indicator_at_pi_2[False/True]`, `test_x08_a15_measured`), 5863 passed;
  slice 8/8, x08-decanter 2/2, F0 9/9, MSG PASS 488. Fixed in 8085f27c; re-run below.
- **C5 run 2** (at 8085f27c, `~/.cache/line07/x08-wo4c.sh`, log `~/.cache/line07/x08-wo4c.log`): `GATE x08-wo4c
  registry=0 records=0 matrix=1 zeroflow=0 verified_rows=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 x08dec=0
  f0=0`; pytest 5866 passed, 16 xfailed, 0 failed (1 h 58 min); matrix 50/53, the three pr-c1 misses only; VERIFIED
  rows byte-identical 33/33; slice 8/8; x08-decanter 2/2; F0 9/9. No certificate, R0, bundle, replay or served
  digest moved (surface suites pass unchanged). C1-C5 met.

## X08-WO6 (the RR (C) pass under test, review F-4; a typed removed amount, X08-WO4-C-4), 2026-12-11 (base 43fb642c)

Commits: 7ddc977e (F5 test), 47a4a42d (typed removal). Scripts and outputs: `~/.cache/line07/x08-wo6-scratch/`
(`search.py`, `marginal.py`, `judge.py`; the instrumented RR of X08-WO2c2, bitwise against the module's RR on every
call).

- **C1 (F-4): (C) is reached; committed as `tests/f5/test_rachford_rice.py::test_f5_coordinate_pass`.** Grid 1
  (`search.py`, 2000 draws per cell, seeds `[6, cell]`): family A, two slots bitwise identical or 1 ulp, 1e-12,
  1e-8 apart, (π, S) in {3,4} x {2..5} with π ≤ S; family B, π > S, π in 3..6, S in 1..3; ln φ uniform on ±{1, 5, 20};
  z Dirichlet, or one trace component (1e-4 to 1e-12). 186 cells, 372000 calls, bitwise 372000, holds in 68192,
  **(C) 0**. Grid 2 (`marginal.py`, the same cells, 200 draws, seeds `[66, cell]`): the last slot (A, B) or the pair
  (A) shifted so its composition sum at the minimiser of the other slots is 1 + k units ((π+S)ε), k in
  {−1, 0, 1, 2, 3, 4, 8, 16, 64}. 2754 cells, 550800 calls, bitwise 550800, holds in 141427, **(C) 8 passes in 6
  calls**: A 3 (pair) + 3 (last), B 2. Total 922800 calls. All 6 end converged or on the gradient; 40-digit KKT 0.06
  to 2.23 units (gate 3). The test is the first in cell order (A, π = S = 4, pair, k = 0): slots 0, 1 one ulp
  apart, scaled h's smallest singular value 3.5e-17 (rcond 1e-14 truncates β_0 − β_1), both held at zero with
  g_p = −1.0 and −1.06 τ r_p, slots 2, 3 converged; one (C) pass into slot 1; KKT 0.234 units, 11 lstsq calls
  ≤ 20 + 2Λ = 23. The pass is counted by `sys.monitoring` LINE events on `_rachford_rice`'s code (tool id 3 or 4,
  freed after), not by a copy. The review's argument holds: every hit has h singular or near-singular and g at the
  τ threshold. No docstring change (the brief's alternative applied only when none was found).
- **Finding X08-WO6-F1 (no change; changing the RR is rejected).** π > S: grid 1 had 58 and grid 2 had 189 calls
  ending at the 500-pass cap (all family B, mostly span 20); and one (C) call, B π = 6, S = 2, k = 3, took 73 lstsq
  calls against 20 + 2Λ = 33.5 (KKT 2.01, converged). Both are the docstring's π > S case ("the flat pass reaches
  the minimiser, slowly"), which the controller does not reach (TP holds π ≤ C). Round 4's lstsq bound is therefore
  a π ≤ S bound; for the design lane at the next touch of round 4 §1.
- **DECISION X08-WO6-1 (the carrier).** `solve_set(..., removals=None)`: a keyword-only out-list (the module's own
  `records` idiom of `_substitution`) that receives `(slot.phase.render(), float(gone.fraction))` beside the
  unchanged text record; `material.model.SetChangedError(DomainError)` with `removed: tuple[tuple[str, float], ...]`
  (default `()`, so pickling keeps working), raised at the one `(the set changed)` site with the same message; the
  screen reads `error.removed` when `isinstance(error, SetChangedError)`; `_REMOVED` deleted (`grep`: 0). The
  holder (the exception, the out-list) is not serialized: messages are rendered by `str()` everywhere (checked:
  casadi_backend, assessment/blocks, revision_run, trust_region), and only `str(error)` reaches records. Rejected:
  a field on `compile.spec.DomainError` (a frozen interface), a sixth return element (eight call sites, two of them
  `*_, removed`), a `str` subclass record (records flow into notes that are serialized). Reversible by: 47a4a42d.
- **DECISION X08-WO6-2 (a test double typed).** `tests/f5/test_salt_disappearance.py`'s material-model double
  raised a plain `DomainError` with `{removed}` (a list repr) that `_REMOVED` parsed; it now raises
  `SetChangedError` with the same text and the data. Equivalence probe (temporary, uncommitted, in the screen):
  regex result vs typed data on every refused screen of `tests/f5 tests/x08 tests/f6/test_coverage_cases.py`: 176
  refusals, 6 with removals; 2 (real model) equal, 4 (the double) unequal before this change and 4 of 4 equal after.
- **DECISION X08-WO6-3 (`compiler_sha256` 2459dbb3 -> a9e7a8a6).** Cause: the source bytes of
  `phase/multiphase.py` and `material/model.py` (both in `COMPILER_MODULES`; `phase/contract.py` is not). Proved:
  HEAD with those files restored to 43fb642c hashes 2459dbb3. Note: the brief expected phase/ bytes only;
  `material/model.py` moves too because the refusal is raised there.
- **C2.** `pytest tests/f5 tests/x08 tests/f6/test_coverage_cases.py` 0 failed (inside the battery);
  `test_boundary_diagnostics.py` 91 passed, 10 xfailed (as at base).
- **C3** (`x08-wo6`, 1 h 58 min): GATE registry 0, records 0, matrix 1 (the three pr-c1 misses, unchanged), zeroflow
  0, verified_rows 0 (33/33 byte-identical), ruff 0, format 0, docpages 0, pytest 0 (5867 passed = 5866 + F5, 47
  skipped, 16 xfailed), slice 8/8, x08-decanter 2/2, F0 PASS (M1 to M9). Registry 26ea37e9 unchanged. No
  certificate, R0, bundle, replay or served-digest move (F0, surface suites, slice).

## X08-CI1 (wp/X08 green on CI: run 48909256489 at ffd16d20), 2026-12-12 (base ffd16d20)

Build lane (Opus). `main` e9bf708f (run 47333042618) is green, so every failure is X08's. Windows' log is not
retrievable (BlobNotFound); its leg is covered by A and B below, C unknown there. CoolProp is installed on the Linux
`check` legs only (`ci.yml` "Install the coolprop extra's lock", `if: runner.os == 'Linux'`): macOS and Windows lack
it, as does `default-install`.

**A. All legs.**
- A-1 `test_rel_wheel_f1_f3::test_the_index_and_its_package_data_at_c` (`153 == 149`). Cause: F4-WO5c (196cf280)
  indexed `benchmarks/x08/components.yaml` (W, H, HO, X08-pr-synthetic-v1), a checkout file, not package data
  (`PACKAGE_PATHS` unchanged: m01, s05, s10; N_PKG 10). Fix: pin 153 with its provenance (86accad2).
- A-2 `test_rel_wheel_f2::test_control_b_...` (`legacy_record_drift`, not `SCHEMA-01: component_unknown(CH3OH)`).
  Cause: X08-WO3a (fbfa10d3, design round 5 ruling 1, R-1084): on the compiled branch `with_record_components`
  reads the project's record stack for a component the bases lack, and a store error other than `data_unavailable`
  propagates, so the altered installed index is refused at the store. The control still holds (v2 does not run;
  `v2_runs_as_v1` fails). Fix: pin the exact error `{"type": "RecordStoreError", "message": "legacy_record_drift"}`
  (8f3f5e07).
- A-3 `test_x06_solve_policies::test_e_x06_11c_...`. Cause: X08-R3 (23502f59) gave F6-compiled-v1 a
  `specific_enthalpy` row tolerance, which the v1 registries do not hold; the pin (which exists to show such a
  change) lacked `/residual_tolerances/specific_enthalpy`. Fix: add it (c72ae815).
- A-4 `tests/f5/test_rachford_rice.py::test_f5_coordinate_pass` (ubuntu-latest, arm, default-install): passes on
  this host; **FINDING X08-CI1-F1, not fixed** (below).

**B. CoolProp absent** (default-install 13, macOS). `main`'s rule: every test that needs CoolProp calls
`s07_coolprop_support.require_coolprop()` (skip where absent, fail under `OPENFLOWSHEET_REQUIRE_COOLPROP=1`). On
`main` the coverage matrix ran no cases, so it had no missing-backend rule; X08's `--check` runs every admitted
case, the coolprop-heos ones included. Fix (70e6f3dd, and 8118b683 for `test_delegated_route`): the coolprop cases
of `test_delegated_route`, `test_phase_enthalpies`, `test_route_start`, and the coverage tests that run `--check` on
the built-in registry (`test_coverage_cases::test_check_on_the_builtin_registry`, `test_coverage_ci._check`) call
`require_coolprop()`. Hidden CoolProp (pytest plugin `sys.modules["CoolProp"] = None`, so `import CoolProp` raises
`ModuleNotFoundError`): before 9 failed, 24 passed, 5 skipped; after 24 passed, 14 skipped, 0 failed.
- Observation X08-CI1-O1: without CoolProp, `coverage_matrix.py --check` ends in an uncaught
  `CompositionRefusedError(anchor_unavailable)` (from `methods/convention.py:176`), not a typed refusal row.
  Nothing in CI runs the script without the extra now; a design-lane question whether it should refuse instead.
- Observation X08-CI1-O2: A-2's refusal leaves `LocalApplication.commit_change` as an uncoded `RecordStoreError`,
  where `main` gave an `ApplicationError` with a validation report. R-1084 says "propagates, as in `records.lock`";
  whether the application should wrap it is the design lane's.

**C. Platform bits.** `conftest.BITWISE_BASELINE_PLATFORMS` holds Linux x86-64 and aarch64, but X08's pins are not
bit-identical on aarch64, so the `bitwise_baseline` marker is too wide for them.
- **DECISION X08-CI1-1** (8118b683): `tests/x08_platform_support.py` (`BITWISE_HERE`, Linux x86-64 only;
  `same_or_within_policy`: `==` there, ADR 0007 D2.1 elsewhere), following S07 A31a's x86-64 restriction, rather
  than widening `conftest`'s marker (a `main` file). Classes stay asserted everywhere. Alternative: a `platforms=`
  keyword on `bitwise_baseline`. Reversible by reverting 8118b683.
- `test_fluid_labels` A8 β = 0.5 and the mutation test (aarch64, macOS: masses 0.009007634 against
  0.009007634000000002): bitwise here, D2.1 elsewhere. The mutated order at β = 0.5 (v̂ dropped) is then decided by
  a one-ulp mass off this host; the test asserts no order there.
- `test_reactivation_flash::test_q1_a9_c_...` (aarch64: `010000004051e940` against `020000004051e940`, one ulp):
  bitwise here, D2.1 elsewhere.
- `test_x08_r7_saturated_point::test_table_phase_sets_and_temperatures` (aarch64): **not a class change**. O2 k = 0
  is LIQUID on both; T 288.8846394202848 against 288.88463942028477, one ulp. Phase set everywhere, T bitwise here,
  D2.1 on aarch64 (the module's `bitwise_baseline` marker still skips macOS and Windows).
- `test_delegated_route` coolprop-heos PH digest (aarch64: e87ff4c6 against 5065f3a2): digests compared here only;
  the `saturation` route and `delegated_face is None` everywhere.
- Self-check: the four files 24 passed on this host, and 24 passed with `BITWISE_HERE` forced False.

**Findings for the design lane (class changes; not loosened, still failing on CI).**
- **X08-CI1-F1** `test_f5_coordinate_pass` depends on the OpenBLAS kernel, not the platform. Here (Threadripper
  2950X, numpy's OpenBLAS 0.3.28, Zen or Haswell kernel): (C) passes 1, β = (0, 0x1.8b00adb1fc031p-49,
  0x1.91b4ddad432ffp-2, 0x1.372591295e66ap-1), KKT 0.234 units, 11 lstsq calls. With `OPENBLAS_CORETYPE=Prescott`
  or `Sandybridge` (and on CI's ubuntu-latest, arm, default-install): (C) passes 0, β = (0, 0, 0x1.91b4ddad43310p-2,
  0x1.372591295e661p-1), KKT 1.9997 units (inside the bound 3), 11 calls. The active set differs (β_1 2.8e-15 against
  0); the KKT certificate holds on both. The case's premise (rcond truncates a 3.5e-17 singular value) is the
  kernel's rounding. Options: an input whose truncation is robust across kernels; or the path assertion only where
  the premise is measured to hold, with the KKT bound everywhere. Not chosen here (the second relaxes a check).
- **X08-CI1-F2** macOS `test_boundary_diagnostics::...[PR-LB'-zero_flow]`: `wrong_regime`, not `zero_flow`. macOS
  attempt 1 drops the drum to `FLUID` after a phase-rejected trial (alpha 0.33796119576297556) and converges with
  `heavy=-`. Passes here with CoolProp hidden.
- **X08-CI1-F3** macOS std heater dormancy: `test_std_heater::test_f6s_a4_dormant_inlet_label_is_bitwise_the_inlet`
  ĥ_O 999999.9999999995 (the seed h0 = 1e6) against ĥ_I -298149.99999999994, so `heater_dormant` did not open;
  `test_v2_certificate_forms` cf2 (`KeyError: 'residual.heater.h_label'`) and cf7 (`heater_dormant` `absent`, not
  `present`) are the same class. All pass here with CoolProp hidden, so not CoolProp.

**Gates** (this host, Linux x86-64, CoolProp 8.0.0 present; `x08ci1-c2`, 1 h 48 min). C2: `tests/f5 tests/f6
tests/x08`, `tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`, and the three group-A
files: 3557 passed, 28 skipped, 1 deselected, 14 xfailed, 0 failed. F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85,
M7 52/52, M8 105/105, M9 42/42). `coverage_matrix --check` clean: 132 triples, 50 admitted, 50 VERIFIED, 82
refused. C3: `ruff check` and `ruff format --check` clean on the 12 touched Python files. Only test files and this
log change; no `src/` byte moves. CI will still fail on F1 (ubuntu-latest, arm, default-install), F2 and F3 (macOS)
until the design lane rules.

## X08-CID (design lane, `architect`: rulings on X08-CI1's class changes F1, F2, F3), 2026-12-12 (base f96ba631)

Brief `docs/briefs/LINE07-X08-CID.md`. Probes, plugins and logs: `~/.cache/line07/x08cid/` (`run_cores.sh`,
`probe_c.py`, `perturb_c.py`, `c_unit.py`, `c_unit_conv.py`; pytest plugins `plug/hide_coolprop.py`,
`plug/perturb_step.py` (every Newton step from `solve_linear(_kept)` times 1 + kε), `plug/land_settle.py` (rejected
alternative (ii) below), `plug/land_newton.py` (R2's prototype); `site/sitecustomize.py` applies R2's prototype to
scripts). Only this section changes in the repository.

**Kernels settable here** (Threadripper 2950X; numpy 2.2.4 and scipy 1.15.3, each with its own OpenBLAS). Every
`OPENBLAS_CORETYPE` name maps to one of four kernel families: Katmai (Prescott, Core2, Penryn, Dunnington, Opteron,
Athlon, Nano, Banias, Northwood), Nehalem (Atom, Barcelona, Bobcat), Sandybridge (Bulldozer, Piledriver, Steamroller,
Excavator), Haswell (Zen; the host's default). SkylakeX and Cooperlake die with SIGILL inside the suites (no AVX512).
"Every core type" below means `Prescott Nehalem Sandybridge Haswell`.

**Reproduction** (`run_cores.sh f123`: the F1 test, the F2 cell, the F3 test and `test_v2_certificate_forms.py`,
CoolProp hidden). F1 fails under Prescott, Nehalem and Sandybridge, passes under Haswell. **F2 reproduces under
Prescott**, in the macOS class: attempt 1 drum `FLUID`, `heavy=-`, `flash_outlet_heavy` absent, `CONVERGED`
(alpha 0.3379611957629794; macOS 0.33796119576297556). F3 passes under all four. **Falsifier** (`perturb_step.py`):
with every Newton step scaled by 1 − 4ε, Haswell reproduces F3 (ĥ_O 999999.9999999999, labelled `[]`) and F2, and
turns cf2 (mixer, heater), cf3 (`STAGNATION`, not `SPECIFICATION_CONFLICT`), cf4 (both) and cf7 (both) red, 7 of 23;
with 1 + 4ε, F3 passes under Haswell and F2 passes under Prescott. The class follows the sign of the factorization's
rounding, not the platform.

### Ruling 1 (F1): the path assertion is not a valid test; (C) gets a deterministic test

**Why the path cannot be a class.** At a (C) pass the hold has left an on-set with |q| ≤ τr and |ρ| ≤ τr, so
|g_on| ≤ 2τr, and a held slot k with β_k = 0, g_k < −τ r_k whose Newton component pointed out. With M = h⁺ (positive
semidefinite) and g_on = 0, the component is s_k = −M_kk g_k > 0; for a set D dropped in one hold round,
(−g_D)ᵀ s_D = g_Dᵀ M_DD g_D + g_Dᵀ M_D,on g_on with −g_D > 0, so without the g_on term the sum is ≥ 0 and some slot
of D points in (or the step on D is the g_on term alone). The hold therefore
drops a slot beyond −τr only through the sub-τ residue g_on amplified by an ill-conditioned h, or with g_k within
rounding of −τ r_k. Both lie below the method's resolution (`_rachford_rice`'s docstring: "nothing below τ is resolved
by binary64"). Whether (C) is reached is a property of the arithmetic, not of the input. X08-WO6's search agrees: all
six hits had h near-singular and g at the threshold.

**Measured.** X08-WO6's six hits (`marg200.jsonl`, `probe_c.py`): hits 0, 2, 3, 4 take (C) under Haswell only; hits 1
and 5 under all four kernels (5 is π = 6 > S = 2, outside the controller's domain and over the lstsq bound, X08-WO6-F1).
Under random moves of each z_i by −1, 0 or +1 ulp (`perturb_c.py`, 200 draws, seed 7), the share of draws that take
(C): hit 0 (the committed case) 38/200 Prescott, 70/200 Haswell; hit 1 159/200, 172/200; hit 3 14/200, 8/200. KKT max
over all draws 2.16 units (gate 3). No input is robust: the best one misses (C) in 14 to 20 % of one-ulp moves, so it
would only move the failure to another kernel. Also, the committed test's KKT assertion does not see (C): with (C)
removed the loop stops at g_1 = −1.06 τ r_1 = 2.12 units, inside the gate 3. Only the path assertion saw it.

**Ruling.** (a) One pass's direction moves out of `_rachford_rice` into `_rr_direction` (bit-identical).
(b) `test_f5_coordinate_pass` becomes a deterministic test of (C) on a constructed pass state, with a control.
(c) The one-ulp-pair input stays as `test_f5_one_ulp_pair_certificate` and asserts the method's promises only: KKT
≤ 3 units and lstsq calls ≤ 20 + 2Λ = 23. No path assertion. This is not a relaxed check: the path was never a promise
(it is decided below τ), and review F-4's obligation, (C) under test, is now met on every platform by a test that
asserts more (the step, bitwise) and fails when (C) is removed. The old assertions caught that only on the Haswell
kernel. Rejected: a robust input (none exists, above); the path asserted only where measured (a relaxed check, and
GitHub's runner fleet varies); a fake `_rr_newton` (it would fake the arithmetic the loop then reads).

**The constructed state** (`c_unit.py`, `c_unit_conv.py`; identical under the four kernels): π = S = 3, so
τ = 2(π+S)ε = 12ε; C = [[1, 0.5, 0.52], [0.5, 1, 0.999], [0.52, 0.999, 1]], dg = (2.0, 0.5, 4.0),
h = np.outer(dg, dg) * C (elementwise, exact: powers of two); β = (0.0, 0.4, 0.6); g = (−48ε, 6ε, −6ε) with
ε = `np.finfo(float).eps`; r = 1.0 − g; free = (0, 1, 2). Measured: the first Newton step s/ε = (−100.34, −17416.46,
2201.34), so slot 0 is held; on = (1, 2); |q|/bound = 0.5, |ρ|/bound ≈ 0; σ(C) = (2.377, 0.622, 7.29e-4), no
truncation at rcond 1e-14; g_0/(τ r_0) = −4.0. Expected: `_rr_direction` returns `(step, False)` with step bitwise
(12ε, 0.0, 0.0), i.e. −g_0/h_00 = 48ε/4. Control: g_0 = −6ε returns `None` (slot 0 is still held, s_0/ε = −119.8, and
the threshold rejects it). Margins: s_0 ≈ −100ε against a lstsq error near κε|s| ≈ 1e-12 |s|, |q| at half the bound,
g_0 at 4× the threshold. The test is robust by construction on any LAPACK, not by sampling.

### Ruling 2 (F2, F3): a defect in K03 §5.3's exact landing, not in the tests; the fix needs a card

**What decides dormancy.** `port_dormant` (`units_v2/forms.py:62-71`, exact `+0.0`) through
`V2Problem.zero_flow_form` (`application/v2_compiled_run.py:682-694`), read at the opening (`phase/contract.py:775`),
at every trial by the screen (`contract.py:495-499`) and at closure (`contract.py:608-627`). A solved amount becomes
exactly `+0.0` only through an exact step or §5.3's landing, and the landing fires only when the step crosses the bound
(`numerics/newton.py:975-990`, `(x + direction) < lower`, strict). So an amount whose exact Newton target is `+0.0`
lands when the LU's rounding overshoots and never when it undershoots. It then converges from above, and the tolerance
test accepts it as a flowing stream (F3 under the −4ε falsifier: n_O goes from 0.5 to 4.4e-16 in one step; F2 under Prescott:
the heavy outlet at 5.9e-38).

**Why F3 fails at the seed.** The test seeds O flowing (n_O = 0.5, ĥ_O = 1e6) at a dormant inlet, the warm-start
pattern ADR 0065 7-2 names. The outlet trigger (7-1, S-1) makes `heater_dormant` follow n_O. The mole rows set n_O's
exact Newton target to `+0.0` at the first step. Accelerate's rounding undershoots, so n_O stays a residue and the form
stays absent. `htr_energy`'s ĥ_O column is −ṁ_O ≈ 1e-17, numerically null, so ĥ_O keeps the seed (999999.9999999995)
and the attempt converges in the wrong class. With Q ≠ 0 the same undershoot gives `STAGNATION` where the class is
`SPECIFICATION_CONFLICT` (cf3 under the falsifier). **F2** is the same defect: attempt 1 routes no phase to the heavy
outlet (`heavy=-`), its route rows read n_heavy,c = 0 (one Jacobian entry), the target is `+0.0`, and the undershoot
leaves `flash_outlet_heavy` absent.

**Classification.** It is not a test asserting a path the method does not promise: 7-1 and 7-2 label a dormant
connection at every state, a warm start included, and a converged ĥ_O at its seed is a wrong answer. It is not a
platform difference: the falsifier reproduces it on Linux. **It is a defect**: the class depends on the sign of the
LU's rounding. The seat is `numerics/newton.py` `_bound_aware_step` (:992-1036, with `_bound_aware_alpha` :968-990),
which is `main`'s code. X08's outlet triggers and route rows expose it.

**Rule R2 (K03 §5.3 (c), exact-target landing).** At a step with α_max = 1 (no component crosses its bound), a
component k with lower_k = 0.0, x_k > 0.0, d_k < 0.0 and x_k + d_k > 0.0 lands on `+0.0` at the full step when some row
r has J_rk ∈ {+1.0, −1.0}, every other nonzero entry of row r is at a column j with x_j == 0.0 and d_j == 0.0 (d the
direction as taken, after the release), and F_r(x) == J_rk · x_k bitwise. Row r alone then fixes the exact Newton step
on k at −x_k, and the factorization's rounding of d_k is discarded (d_k := −x_k, k joins `landing`), as R-064
discards it on Z*. Overshoot (crossing) and exact steps are untouched, so every path that lands today keeps its bits.

**Prototype** (`plug/land_newton.py`). F2 passes under Prescott (1 landing), under the −4ε falsifier (2) and on the Haswell
baseline (0).
`test_std_heater.py` with `test_v2_certificate_forms.py`: 31/31 under the −4ε falsifier (18 landings, cf3 included)
and 31/31 on the Haswell baseline (2 landings: the Q ≠ 0 dormant case undershoots on Linux too, and its outcome is
unchanged). **F0 PASS** with R2 applied in every process (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105,
M9 42/42; `x08cid-f0-nland`). `coverage_matrix --check` with R2 applied: clean, 50 VERIFIED, 82
refused, **0 landings** (`x08cid-cov-nland`), so no VERIFIED case can move.

**Rejected.** (i) Dormancy within a tolerance at closure: it contradicts D7's exact test (ADR 0001 D3.1). (ii)
Landing at a converged attempt in X08's `settle` (prototyped, `plug/land_settle.py`): it fixes F2, F3, cf2, cf4 and
cf7, but not cf3, which never converges (`STAGNATION`), and it would need an ADR 0065 D7 amendment. (iii) Reading
dormancy through the rows at the screen and at openings (an X08-local D7 amendment): it makes a copy unit's outlet
dormancy its inlet's, the effect S-1 removed, and it rewrites warm-start openings. (iv) A tolerance on the landing
test in Newton: a tolerance where an exact criterion exists.

**STOP: needs a card.** R2 changes `main`'s `numerics/newton.py` (K03 §5.3, the lineage of R-064, R-782 and R-786),
which is `main`'s behaviour outside X08's files. Measured: F0 does not move, and neither do X08's VERIFIED cases
(`coverage_matrix --check` 50 VERIFIED with 0 landings). Card action (option A): "Amend K03 §5.3 with exact-target landing (X08-CID R2) and implement it on
wp/X08 as X08-CID-2; register it as a new R entry beside R-064". Option B: "Keep §5.3; X08's F2 and F3 tests stay red
on macOS; wp/X08 does not merge." Option C: "Rule alternative (iii) through an ADR 0065 D7 amendment instead".
Default: A.

### Work orders

| id | lane | scope and files | acceptance (numbers) |
|---|---|---|---|
| X08-CID-1 | Opus | F1. `src/openflowsheet/phase/multiphase.py`: move lines 410-439 of `_rachford_rice` (from `diagonal = np.diag(h)` to the (C) step) into `_rr_direction(beta, g, r, h, free, tau) -> tuple[Array, bool] \| None`. It returns `(step, flat)`, or `None` where the loop has `break  # converged`. Same operations in the same order; the loop calls it after computing `h` and keeps everything after it. Docstring: the module docstring's (N), (Fl), (C) text moves with it, and `_rachford_rice` points to it. `tests/f5/test_rachford_rice.py`: `test_f5_coordinate_pass` is replaced by the constructed state of ruling 1 (expected step and control), and the old body becomes `test_f5_one_ulp_pair_certificate` without `coordinate == 1` and `beta[0] == 0.0 < beta[1]`, its docstring citing X08-CID. Log `## X08-CID-1` with `DECISION X08-CID-1-a` (the `compiler_sha256` move, proved as in X08-WO6-3 by restoring the file). | (1) Bit-identity: a probe compares `_rachford_rice` at the base (`git show f96ba631:...` loaded as a module) with the new one, bitwise on β, over the six hits, the committed input and ≥ 20 000 draws from X08-WO6's grid-1 generator (`~/.cache/line07/x08-wo6-scratch/`, fixed seed): 0 differences. (2) `tests/f5/test_rachford_rice.py` passes under each of `Prescott Nehalem Sandybridge Haswell`. (3) Mutation: the (C) block returning `None` makes `test_f5_coordinate_pass` fail, and the control still passes; reverted, recorded. (4) `pytest tests/f5 tests/x08`, 0 failed; surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) 0 failed. (5) `coverage_matrix --check`: 50 VERIFIED, 82 refused, VERIFIED rows byte-identical. (6) F0 PASS. (7) ruff check and format clean on the touched files. |
| X08-CID-2 | Opus | F2, F3, **after the card is VERIFIED**. `src/openflowsheet/numerics/newton.py`: new `_target_landing(x, direction, lower, residual, jacobian) -> tuple[int, ...]` implementing R2 exactly (CSC to find the rows of k, CSR for each row's support; the candidates are the R2 mask, with no tolerance anywhere). `_bound_aware_step` calls it on the direction it returns, only when that step's α_max == 1.0; a nonempty result sets those direction entries to −x_k and joins `landing` (sorted union). At :365-368, for landed indices, `step_scaled[k]` is the scaled value of −x_k (the inverse of the column unscaling `unscale_state` applies), so the record is the step taken, as for the release. Module docstring: a third bullet beside §5.3 and R-064. New `tests/x08/test_x08_rounding_sign.py`: (a) a unit test of `_target_landing`: x = (0.5, 0.0), row [1, −1], F = (0.5,), d = (−0.5·(1 − 4ε), 0.0), lower 0, which lands index 0; controls that do not land: x_1 = 1e-20 with d_1 = 0; F = 0.5 − 1.0 (a spec row n − 1); J = 2.0; d_1 = −1e-30; (b) the step-sign falsifier as a fixture: monkeypatch `openflowsheet.numerics.newton.solve_linear` and `solve_linear_kept` to scale the step by 1 + kε, run for k ∈ {−4, +4} on the F3 test's case (class `heater_dormant` present, ĥ_O bitwise ĥ_I), cf3's case (`SPECIFICATION_CONFLICT`, `zero_flow_conflict(heater.htr_energy)`), the mixer dormant case of cf2 (`mixer_dormant` present), and for k = −4 only the PR-LB' zero-flow cell (`classify` gives `zero_flow`, about 60 s). Log `## X08-CID-2`, and a register entry drafted for the orchestrator. | (1) `tests/f5/test_boundary_diagnostics.py`, `tests/f6/test_std_heater.py`, `tests/f6/test_v2_certificate_forms.py` and the new file pass under each of `Prescott Nehalem Sandybridge Haswell`, CoolProp hidden (`plug/hide_coolprop.py`). (2) The same three files pass with `plug/perturb_step.py` at k = −4 and at k = +4 on Haswell. (3) X08's VERIFIED cases bitwise on Linux x86-64: `coverage_matrix --check` 50 VERIFIED, 82 refused, rows byte-identical; X08's bitwise pins (`tests/x08_platform_support.py` users) pass. (4) F0 PASS (prototype: PASS). (5) `main`'s own Newton tests (the files under `tests/` that name `_bound_aware_step` or `BOUND_BLOCKED`) and `tests/f5 tests/f6 tests/x08` 0 failed; surface suites 0 failed. (6) Count R2's landings over (3) to (5) through a temporary counter, report them, then remove it. |

Order: X08-CID-1 now, independent of the card. X08-CID-2 starts on the VERIFIED card. Then one CI run of wp/X08 judges
both, with the four `check` legs and `default-install`.

### Open questions (each with a default)

- Q1 (**preference**, the card): R2 in `main`'s Newton, A/B/C above. Default A. Meanwhile X08-CID-1 runs.
- Q2 (**fact**): the deterministic (C) test and R2 on aarch64, Accelerate and AVX512, which cannot be set here. Both
  are exact by construction: the (C) test's margins are ≥ 2×, and R2 applies a bitwise criterion. Default: the CI run
  after X08-CID-2 decides; a miss there is a new finding, never a loosened assertion.
- Q3 (**fact**): whether `main`'s legacy route has undershoot dormancy that R2 now lands. F0 does not move, which
  shows no released number does. Default: X08-CID-2's landing count is reported; no further search.
- Q4 (**preference**): `compiler_sha256` moves with X08-CID-1 (precedent X08-WO6-3; it is not a registered value).
  Default: move it and log the move.
- Q5 (**preference**): the attempt history (count, causes, restart source) may still differ across kernels where a
  step crosses on one and lands by R2 on another: the bits of the cut α differ, the class does not. Default: classes
  are asserted, histories are not. Tests that pin history stay on `BITWISE_HERE`, as X08-CI1-1 rules.

## X08-CID-1 (build lane, `opus-engineer`: F1, the coordinate pass gets a deterministic test), 2026-12-12 (base 0c2c6b9b)

Brief `docs/briefs/LINE07-X08-CID-1.md`; ruling X08-CID ruling 1. Commits 97bf0caf (`_rr_direction`), 1c8ba095
(tests). Probes and logs: `~/.cache/line07/x08cid1/` (`bitid.py`, `cores.sh`, `gates.sh`; gates log
`~/.cache/line07/x08cid1-gates.log`).

**Change.** `phase/multiphase.py`: the (N)/(Fl)/(C) block of `_rachford_rice` (from `diagonal = np.diag(h)` to the
(C) step) is `_rr_direction(beta, g, r, h, free, tau) -> tuple[Array, bool] | None`, same operations in the same
order (`np.zeros(pi)` reads `pi = beta.size`); `None` is the loop's `break  # converged`. The (N), (Fl), (C) text
moved from `_rachford_rice`'s docstring to `_rr_direction`'s; `_rachford_rice` points to it.
`tests/f5/test_rachford_rice.py`: `test_f5_coordinate_pass` runs `_rr_direction` on ruling 1's constructed state
(`_pass_state`) and asserts `flat is False` and the step bitwise (12ε, 0, 0); `test_f5_one_ulp_pair_certificate` keeps
the old input with KKT ≤ 3 units and lstsq calls ≤ 23 only; `_coordinate_passes` (the `sys.monitoring` counter) and
the `inspect` import are gone.

- **DECISION X08-CID-1-a (`compiler_sha256` c90e4c92 -> dbf95450).** Cause: the source bytes of
  `phase/multiphase.py` (in `COMPILER_MODULES`). Proved: HEAD's `src` (git archive) with that one file restored to
  f96ba631 hashes c90e4c92a72e…, as f96ba631's own `src`; HEAD hashes dbf95450a222…. Not a registered value
  (c90e4c92 is quoted only in X08's evidence manifest and `docs/X08_DECISIONS.md` as history).
- **DECISION X08-CID-1-b (the control is its own test, `test_f5_coordinate_pass_control`).** The ruling puts the
  expected step and the control under `test_f5_coordinate_pass`; acceptance (3) needs the test to fail while the
  control passes, which pytest shows only if they are separate functions. Alternative: one function, the control
  judged by hand. Reversible by folding the control's one assertion back.

**Acceptance.**
(1) Bit-identity (`bitid.py 120`): `_rachford_rice` at f96ba631 (from `git show`, loaded as a module) against HEAD,
bitwise on β: the six hits of `marg200.jsonl` and the committed input, 7 cases, 0 differences; X08-WO6's grid-1
generator (search.py's `cells`/`operands` copied verbatim, seed `default_rng([6, cell])`), 186 cells × 120 = 22 320
draws, 0 differences. The same under each of Prescott, Nehalem, Sandybridge, Haswell and the default kernel. Probe
sensitivity: with the (C) mutation of (3) applied, the 7 fixed cases differ 7/7 and the grid draws 0/22 320 (no grid-1
draw takes (C), as X08-WO6 found: its (C) hits came from the marginal family).
(2) `tests/f5/test_rachford_rice.py` at 1c8ba095, CoolProp hidden: 24 passed under each of Prescott, Nehalem,
Sandybridge, Haswell.
(3) Mutation: the (C) block replaced by `return None`: `test_f5_coordinate_pass` FAILED (`assert None is not None`),
`test_f5_coordinate_pass_control` PASSED; reverted (file restored from the clean copy, `grep` of the marker empty).
(4) `pytest tests/f5 tests/x08`: 391 passed, 13 xfailed, 0 failed (46 min 26 s). Surface suites
(`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`): 2545 passed, 28 skipped, 0 failed.
(5) `coverage_matrix --check`: clean, 132 triples, 50 admitted, 50 VERIFIED, 82 refused (clean = every row,
VERIFIED rows included, byte-identical to the committed matrix).
(6) F0 PASS: M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
(7) `ruff check` and `ruff format --check` clean on the two touched Python files.

Not done here: X08-CID-2 (waits for its card); no push.

## X08-CI2 (build lane, `opus-engineer`: wp/X08 passes mypy), 2026-12-12 (base 65393d1f)

Start: `mypy` (as `scripts/check.sh`) 29 errors in 9 files. End (31876d8d): `Success: no issues found in 506 source
files`. No `# type: ignore` added, no `pyproject.toml` override.

**Error groups and fixes.**
- G1 providers (model.py 394, 672, 760, 777, 786, 905, 1189, 1194, 1196; flash.py 241), dba230ac. One design fact:
  the one-phase functions declare `ComposedProvider` and are given `NativeProvider`, `DelegatedProvider` and
  `FaceProvider`. They read two surfaces, so one Protocol does not cover all sites (`DelegatedProvider` and
  `FaceProvider` have no `evaluate_phase`). Home `material/point_eval.py` (their first consumer): `DescribedMethod`
  (`describe`, `describe_method`: `extensive`, `output_partials`, `one_phase_sensitivities`, `candidates_of`), and
  `EvaluatingMethod(DescribedMethod)` adding the frozen `evaluate_phase` (`evaluate_state`, `one_phase_temperature`,
  `solve_fixed_set`, `lever_rule`, `indicators`, `stability`, `_at_solved_state`'s callable). Not in
  `methods/description.py`: that file is in the composed methods' implementation sets (`methods.json`), so a byte
  there moves released `implementation_sha256`s.
- G2 one local, two types (model.py 927-928, 1189/1192; reactivation.py 537-538; v2_compiled_run.py 1106), bcbec296:
  renamed (`by_output`, `achieved`, `written`, `port_phases`). **X08-CI2-F3**: each name is rebound before every read,
  so the runtime value is right today (reactivation's `owned` str key; model's `value` a float after the T loop's
  array); the hazard is the reuse.
- G3 annotations, 99c24435: `spec_form`/`SPECS` return `Literal["TP", "PH", "PS"]`; `_rr_direction` and
  `_rr_newton` take `free`/`on` as `NDArray[np.intp]` (what `np.flatnonzero` gives); `native_target`'s
  `NDArray[np.float64]`; machines `owned: tuple[OwnedVariable, ...]`; splitter `rows: list[RowSpecV2]`; phase_check
  a narrowing `cast` after the existing `None in` refusal.
- G4 native.py, 31876d8d: **X08-CI2-F1** (216-218): `PropertyRequest.state` declares `StreamState`; the composed
  paths pass an `EvaluationState`, so mypy proved the served branch unreachable. Today it runs (an
  `EvaluationState` is served). `cast("StreamState | EvaluationState", ...)`. The true fix is the frozen
  interface's state type (design lane, ADR). **X08-CI2-F2** (310, 343): a native method's `native_convention` is
  `None` (DECISION F4-WO5-3) where `AnchorEvaluator` and `MethodDescription` declare `str`; two casts. The true fix,
  `str | None` in `methods/convention.py` and `methods/description.py`, moves the composed methods' released
  `implementation_sha256`, so it waits for a release that may move them.

**Identity.** AST of base vs head with annotations, docstrings, `cast`, imports and the G2 renames removed: 14 of 15
files identical; native.py differs only by `anchors = cast(...)` as a local inside the same `try`. Runtime imports
added only from modules already imported. Moved: `compiler_sha256` dbf95450a222… -> d0028d83ed1d… (src bytes of
`COMPILER_MODULES`; DECISION X08-CI2-a, precedent X08-CID-1-a), and the X08-new std self hashes of machines.py
(compressor, pump, turbine 2b4efb64… -> f893f4b1…) and splitter.py (663ab5a5… -> 04c7f44c…), already differing from
`main`'s. All 12 method self hashes unchanged.

**Gates** (`x08-ci2`, at 31876d8d). C2: `tests/f5 tests/x08` 391 passed, 13 xfailed, 0 failed; `tests/f6` 531
passed, 2 skipped, 1 xfailed, 0 failed; surface suites 2545 passed, 28 skipped, 0 failed. F0 PASS (M1 50/50, M2-M5
61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). `coverage_matrix --check` clean: 132 triples, 50 VERIFIED, 82
refused. C3: `ruff check .` and `ruff format --check .` clean. Not done: push, CI run.

## X08-CID-2 (build lane, `opus-engineer`: R2, exact-target landing in K03's Newton), 2026-12-12 (base bff154c6)

Brief `docs/briefs/LINE07-X08-CID-2.md`; ruling X08-CID ruling 2; card `ofs-line07-x08-cid-landing` A (verified by
the orchestrator). Commits 27ed23d7 (`numerics/newton.py`), 4302b590 (tests), dc3dab1c (DECISION X08-CID-2-a), the
docs commit (K03 §5.3 (c), R-1085, this log). Probes, plugins and logs: `~/.cache/line07/x08cid2/` (`run_k.sh`,
`gates12.sh`, `gates345.sh`; `plug/no_r2.py` the R2-off mutation, `plug/count_r2.py` and `site/sitecustomize.py`
the temporary counter; runner log `~/.cache/line07/x08cid2-g345.log`).

**Change.** `_target_landing(x, direction, lower, residual, jacobian)`: candidates are R2's mask; for each, its
rows from the CSC form, each row's support from the CSR form (both after `sum_duplicates` on a copy, the matrix
`J` means); exact comparisons only. `_bound_aware_step` is now `_release_step` (the former body, unchanged) and, at
`α_max == 1.0`, `_target_landing` on the direction it returns: those entries take `−x_k`, the landing set is the
sorted union. At the call site the targeted indices are the landings whose direction entry changed (a crossing
landing keeps its entry; a released entry is not a landing), and `step_scaled` there is `scale_state(−x_k)`.
Module docstring: a third §5.3 bullet. `tests/x08/test_x08_rounding_sign.py`: (a) the unit test and its four
controls, plus `_bound_aware_step` on [[1, −1], [0, 1]]; (b) the falsifier fixture (k = −4, +4) on the dormant
heater, the duty heater, the dormant mixer, and PR-LB' zero-flow at k = −4 (run uncached).

- **DECISION X08-CID-2-a (the k = +4 duty case is a strict xfail naming X08-CID-2-F1).** The row lists it; it
  fails with R2 and without it (measured, below), so it is outside R2. Alternative: leave it red (wp/X08 cannot
  merge) or drop it (a removed case). Reversible by deleting `OVERSHOOT_TIES` (dc3dab1c).
- **X08-CID-2-F1 (escalation, design lane).** Under the +4ε falsifier on Haswell, `test_std_heater.py::
  test_f6s_a4_duty_into_a_dormant_inlet_is_a_conflict` and `test_v2_certificate_forms.py::test_cf3_...` end
  `STAGNATION` (2 failed, 120 passed, 10 xfailed), and they do with R2 off too (`duty-p4-nor2`; k = 0 R2 off
  passes). Trace (`probe_duty.py`): `α_max = 0.9999999999999991`, §5.3's first paragraph lands only the
  exact-minimum-ratio outlet amounts ((6, 7) or (5,)), the others keep a residue, the trial halves, and n_O halves
  per iteration until stagnation. The overshoot analogue of R2's defect; any fix needs a rule the ruling does not
  state. Acceptance item (2) at k = +4 is therefore a MISS on these two tests. Q: does the design lane want a ruling
  on crossing ties (a real platform whose LU overshoots unevenly would show it)?
- **X08-CID-2-F2 (Q3 answered).** `main`'s legacy route lands by R2: `tests/test_t06_f4_g7.py` starts 3 (1) and 17
  (2), residues such as `[0, 0, 1.38778e-17]` in `H_S6_liquid`'s input before; trajectories change, the G7 line
  (20/20 VERIFIED, 6/14, worst 0.0348) is identical with and without R2; F0 does not move.
- **X08-CID-2-F3 (counter artifact, not R2).** With the counter's `sitecustomize` on, the surface suite fails
  `test_t07_c2_t03_variants.py` (its P5 check: the independent script imports nothing from `openflowsheet`; the
  counter imports it). Without the counter: 1 passed.
- **X08-CID-2-F4 (register).** R-1084 exists on `main` only; wp/X08's register ends at R-1083, so R-1085 follows
  R-1083 here and the merge orders them.
- No generator with `--check` covers the register or K03 (`scripts/k03_evidence_manifest.py` writes a manifest for
  a given commit; it has no check mode). `compiler_sha256`: `numerics/newton.py` is not in `COMPILER_MODULES`.

**Acceptance.**
(1) The four files, CoolProp hidden, at 4302b590: 134 passed, 10 xfailed, 1 failed (the k = +4 duty case, F1)
under each of Prescott, Nehalem, Sandybridge, Haswell; at dc3dab1c the new file 12 passed, 1 xfailed under each.
Landings 26 Prescott (the F2 cell), 25 the other three.
(2) The three files on Haswell: k = −4 122 passed, 10 xfailed (56 landings); k = +4 2 failed (F1), 120 passed.
(3) `coverage_matrix --check` clean: 132 triples, 50 VERIFIED, 82 refused (rows byte-identical), 0 landings;
X08's bitwise pins (`test_delegated_route`, `test_fluid_labels`, `test_reactivation_flash`,
`test_x08_r7_saturated_point`) 24 passed, 0 landings.
(4) F0 PASS: M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42; 0 landings.
(5) `main`'s Newton tests (33 files) 767 passed (3 landings, F2); `tests/f5 tests/x08` 403 passed, 13 xfailed,
1 failed (the k = +4 case before dc3dab1c; 23 landings, all in the new file); `tests/f6` 531 passed, 2 skipped,
1 xfailed (2 landings); surface 2544 passed, 28 skipped, 1 failed (F3; without the counter it passes), 0 landings.
(6) Counts as above; the counter lived only in `~/.cache` (no repository file), so nothing to remove.
(7) mypy: `Success: no issues found in 506 source files`. (8) ruff check and format clean on the touched files.
Mutation: with R2 off the new file fails 7 (the unit test, the step test, the four k = −4 cases and the k = +4 duty case).

Not done: push, CI run.

## D5 (design lane, `architect`: X08-CID-2-F1 crossing ties, W3 review S1, W3-RV-1-F1), 2026-12-12 (base 7f85dae9)

Brief `docs/briefs/LINE07-D5.md`; card `ofs-line07-x08-f1-overshoot` VERIFIED A. Probes, plugins and logs:
`~/.cache/line07/d5/` (`probe_heater.py`; `plug/d5rule.py`: a per-index step perturbation `D5_UNEVEN=i:k` (entry i
of every Newton step times 1 + kε, on top of the global `D5_K`), the candidate rules `D5_RULE=B` (adopted, (d) below)
and `A` (rejected), a firing counter; `site/sitecustomize.py` applies a rule in every process; `gates.sh`). Only
this section changes in the repository; nothing here is built.

### Item 1 (X08-CID-2-F1): crossing ties; ruling K03 §5.3 (d)

**Notation.** `T` = the components that §5.3 (c)'s row criterion names, without (c)'s undershoot condition: `lo_k =
0.0`, `x_k > 0.0`, `d_k < 0.0`, and some row `r` with `J_rk ∈ {+1.0, −1.0}`, every other nonzero of row `r` at a
column `j` with `x_j == 0.0` and `d_j == 0.0`, and `F_r(x) == J_rk · x_k` bitwise. Row `r` alone fixes the exact
Newton step on `k` at `−x_k`, a bound ratio `(0 − x_k)/d_k` of exactly 1. `C` = the crossing set of §5.3's first
paragraph (`d_i < 0`, `x_i + d_i < lo_i`). `d` is the direction as taken, after the release. In the heater cases `T` is
the outlet amounts `(5, 6, 7)` (rows `n_O,c − n_I,c`, `n_I` on `+0.0` and not moving).

**The defect.** The computed ratios of `T`'s members spread over a few ulps around 1. Today: all ≥ 1 → `α_max = 1`, (c)
lands the undershoots and an exact step lands by arithmetic; every member of `C` at the same minimum ratio → the first
paragraph lands them all; **otherwise** (`C ∩ T` not all tied, or a member of `T` short of the minimum) `α_max` is the
minimum ratio, only the members at it land, and the rest keep a residue of order `ε x_k`. What follows depends on the
case, not on the defect: at `Q = 0` the trial is accepted and the residue passes the convergence test at the next
iteration (CONVERGED, form `absent`, ĥ_O at its seed); at `Q ≠ 0` the trial fails Armijo, the halvings land nothing
and `n_O` halves per iteration (STAGNATION, F1), or the landed member is blocked at the next step (BOUND_BLOCKED),
or the residue carries the duty at an absurd ĥ_O and the attempt converges (a false success, row 3 below).

**Measured** (`probe_heater.py`, Haswell; "today" is 7f85dae9, "(d)" is rule B):

| step perturbation | dormant heater (Q = 0, h0 1e6) today | duty heater today | with (d), both cases |
| --- | --- | --- | --- |
| none | present, labelled `O~h` | SPECIFICATION_CONFLICT | unchanged |
| global +4ε | present (iteration 1: `(5, 6, 7)` tie at 0.9999999999999991) | STAGNATION (iteration 2: ratios 5: 0.9999999999999998, 6, 7: 0.9999999999999991; later 5: 1.0000000000000004, a mixed step), `n_O` 1.32e-4 | present / SPECIFICATION_CONFLICT |
| global +4ε, entry 5 × (1 − ε) | **CONVERGED, absent, ĥ_O 999999.9999999999, labelled []**, `n_O,5` 1.11e-16 | **CONVERGED**, `n_O,5` 1.11e-16, ĥ_O 2.09e21 (a false success) | present / SPECIFICATION_CONFLICT |
| global +4ε, `5:+2, 7:−2` | CONVERGED, absent, residues 2.2e-16, 5.6e-16 | (not run) | present |
| none, entry 5 × (1 + 4ε) | CONVERGED, absent, residues 4.44e-16 on 6, 7 | BOUND_BLOCKED | present, `O~h` / SPECIFICATION_CONFLICT |
| none, `5:+4, 6:−4` (mixed) | CONVERGED, absent | BOUND_BLOCKED | present / SPECIFICATION_CONFLICT |

The last three rows' patterns as X08-CID-3 (b) uses them (single overshoot, mixed, macOS-like) give the same outcomes,
today and with (d), under each of Prescott, Nehalem, Sandybridge and Haswell (`kernels-tie.log`, `kernels-tie2.log`,
48 runs): the construction is kernel-independent on x86.

**The macOS failure, read** (CI 48998122709, `test_x08cid2_dormant_heater_under_either_sign[k+4]`: CONVERGED, form
`absent`, ĥ_O 999999.9999999995, labelled `[]`). The orchestrator's reading is right about the mechanism and wrong
about the outcome. It is F1's crossing tie (Accelerate's LU rounds the three outlet amounts unevenly, so the +4ε
falsifier makes them cross at different ratios), but the outcome is a converged-but-unlabelled attempt, not a
stagnation: at Q = 0 the partially landed trial is accepted. The x86 emulation (global +4ε, entry 5 × (1 − ε))
reproduces macOS's outcome: CONVERGED, `absent`, labelled `[]`, ĥ_O at its seed (999999.9999999999 here,
999999.9999999995 on macOS). Two qualifications: the CI case needs the synthetic
+4ε (bare macOS passes F3 through (c)), but the single-overshoot row shows that a kernel whose LU overshoots one member
of `T` by 4 ulps gets the wrong class with no falsifier at all; this is reachable on a real platform.

**Ruling (K03 §5.3 (d), crossing-tie landing; register R-1086).** At a step with `0 < α_max < 1`, if `C` is not empty
and `C ⊆ T`, every member of `T` lands on `+0.0` at `α_max` (joins the landing set). `d`, `α_max` and the step record
are unchanged. Every comparison is exact. *Why it is right:* in exact arithmetic every member of `T` has ratio 1, so
when only members of `T` cross, the exact step crosses nothing, is the full step, and puts every member of `T` on
`+0.0`. Both `α_max < 1` and the split of `T` into landed and residue are the factorization's rounding. (d) discards
the split. It keeps the computed `α_max` because that is today's bits for every other component. *Inertness, by
construction:* a step with `α_max ∈ {0, 1}`, or with a crossing component outside `T`, or whose landing set already
holds all of `T` (every member crossing and tied, the Haswell +4ε dormant case), is bitwise today's. Only a step that
today leaves a member of `T` as a residue changes.

**Measured with (d) in every process** (`gates.sh B`, at 7f85dae9): `coverage_matrix --check` clean, 132 triples, 50
VERIFIED, 82 refused, **0 firings**; F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42),
**0 firings**; X08's bitwise pins (4 files) 24 passed, 0 firings; `main`'s Newton tests (33 files) 767 passed, **1
firing**: `test_t06_f4_g7.py` start 3, `α_max` 0.9999999999999999, landing `(7,)` → `(5, 6, 7, 27, 28, 29)` (`main`'s
legacy route, the file where (c) lands too, X08-CID-2-F2); the G7 line is identical to X08-CID-2's
(`g7-r2.log`): 20/20 VERIFIED, first solve 6, through the restart 14. `tests/f5 tests/x08` 403 passed, 13 xfailed,
1 failed, the failure being the strict xfail
`OVERSHOOT_TIES` now passing (1 firing, that case); `tests/f6` 531 passed, 2 skipped, 1 xfailed, 0 firings (X08-CID-2's
numbers); surface 2541 passed, 28 skipped, 0 firings, with 1 failed and 3 errors that are not (d)'s: the failure is
`test_t07_c2_t03_variants.py`'s P5 check tripped by the probe's `sitecustomize` importing `openflowsheet`
(X08-CID-2-F3's artifact), the errors are `test_t07_w7a_harness.py`'s three tests refusing because an empty `/tmp/.git`
(created 23:16 today by something outside this round) is visible from their temporary directories. The +4ε
falsifier on Haswell
(`perturb_step.py` with (d)): `test_std_heater.py`, `test_v2_certificate_forms.py`, `test_x08_rounding_sign.py`
43 passed and 1 failed, the failure being the strict xfail `OVERSHOOT_TIES` now passing (XPASS(strict)); at −4ε
the same (43 passed, the strict xfail passing). No other test of the three files fails at either sign.

**Rejected.** (A) R2 made symmetric (`d_k := −x_k` for every member of `T`, whatever its sign, `α_max` recomputed):
exact and one sentence shorter, but it moves `α_max` from `1 − cε` to 1 on every step that lands correctly today
through the first paragraph (all of `T` crossing and tied), so every other component's trial bits move on paths
that are right today. Its inertness is a measurement, not a construction. Measured (`gates.sh A`, the prototype replacing `d_T` at
every step with `α_max < 1`): coverage and F0 0 firings, but `main`'s Newton files 49 firings (`test_rrc_candidates.py`
30, `test_s02_column_wo2b.py` 7, `test_s02_column_wo2.py` 6, `test_rrc_edge3.py` 4, `test_s08_reentry.py` 1, G7 1)
and 1 failed (`test_k03_r782_release.py::test_v_a_zero_direction_on_the_bound_returns_the_input_without_a_release`),
against (d)'s 1 firing and 0 failed. Restricted to `C ⊆ T` it would fire as rarely, but it still moves `α_max` to 1
on the steps that land correctly today. (B′) A ratio
tolerance (land every crossing component within cε of `α_max`): a tolerance where an exact criterion exists
(X08-CID (iv)), and it misses `T`'s non-crossing members in a mixed step. (C′) Land every crossing component at
`α_max`: lands components whose exact step does not reach the bound. (D′) Land all of `T` whenever the minimum is
attained in `T`: wrong when a component outside `T` crosses at a ratio a few ulps above it (the exact `α_max` is then
that component's, and `T` should keep `x_k (1 − α)`). (E′) A contract-level fix (closure or screen): rejected for
the reasons X08-CID ruling 2 gives for (ii) and (iii).

**Not covered (named, Q-D5-1).** A crossing component outside `T` (an amount fixed at zero only jointly by several
rows, or with a non-unit entry) within rounding of `T`'s ratios. No exact criterion names its target, (d) stays
silent, and today's behaviour stands.

**K03 text** (X08-CID-3 adds it after (c), verbatim):

> *Amended 2026-12-12 (design lane, LINE07-D5 item 1; `docs/F6_DECISIONS.md` `## D5`; register R-1086; card
> `ofs-line07-x08-f1-overshoot`, signed A by the user 2026-12-12; reaches `main` with the X08 merge card).* **(d)
> Crossing-tie landing (R-1086).** Let `T` be the components that (c)'s row criterion names with `lo_k = 0.0`, `x_k >
> 0.0` and `d_k < 0.0`, whatever the sign of `x_k + d_k`, and `C` the components that cross their bound (`d_i < 0`,
> `x_i + d_i < lo_i`), `d` the direction as taken after the release. At a step with `0 < α_max < 1`, if `C` is not
> empty and every component of `C` is in `T`, every component of `T` lands on `+0.0` at `α_max`: it joins the landing
> set. `d`, `α_max` and the step record are unchanged. Every comparison is exact. There is no tolerance. *Why:* each
> member of `T` has the exact bound ratio 1, so when only members of `T` cross, the exact step is the full step and
> lands all of them; `α_max < 1` and the split of `T` into the members at the minimum ratio (landed by the first
> paragraph) and the rest (left a residue of order `ε x_k`, which converges as a flowing stream or stalls the line
> search) are the factorization's rounding (D5 item 1: under an uneven overshoot of the outlet amounts the dormant
> heater converges with its form absent and the duty heater ends `STAGNATION` or `BOUND_BLOCKED`). *Inertness:* a
> step with `α_max` 0 or 1, with a crossing component outside `T`, or whose landing set already holds all of `T` is
> bitwise unchanged. *Scope:* the Newton core's, as (c).

**Card.** None beyond the X08 merge card. Card `ofs-line07-x08-f1-overshoot` A authorises implementing this ruling on
wp/X08 as X08-CID-3. The K03 paragraph and R-1086 reach `main` with wp/X08, and the merge card's action text must
name them ("... including K03 §5.3 (c) (R-1085) and (d) (R-1086), `main`'s Newton") so that the user's signature
covers `main`'s numerics, as card `ofs-line07-x08-cid-landing` did for (c).

### Item 2 (W3 review S1): the conversion state follows the trial map; adopted with the order amended

**Ruling.** Adopted. On a problem with a `trial_map`, the line search walks the enthalpy-flow path (§15.3), so the full
step that method intends is the mapped one; `blocked`'s linear `x + d` reads P's kernel at an invented ĥ (HR φ 0.01:
ĥ_D −2.99977e6 against −302886 on the path). **Amended order:** L's outlet amounts are zeroed **first**, then the map
runs, with those positions as `landed`. That is the line search's order: landing first, then the map, which skips
landed indices. The reviewer's order (map, then zero) computes the outlet's ĥ from `mass(x + d)` at an outlet whose
amounts x̂ does not carry (the blockers among them have `x + d < 0`), dividing by a mass about to be discarded. Without a
map, x̂ is today's, bit for bit (acyclic problems: F0, coverage, PB, X08 untouched by construction).

**§15.4 sentence** (a new bullet after **Records**, W3-D5-1 adds it verbatim): "**Conversion state** (R1-4, `_Run.blocked`;
D5 item 2, W3 review S1): when the problem has a `trial_map`, the full blocked step is built as a full trial is:
x̂ = x + d with every amount of L's outlet set to `+0.0`, then x̂ := `trial_map(x, d, 1.0, x̂, Z)` with `Z` those
amounts' positions in ascending order, before the bound check and P's kernel read x̂. Without a map, x̂ is unchanged."

### Item 3 (W3-RV-1-F1): a restart's `StatePointRefusedError` is the restart's refusal

**Fact.** `_restart_opening` (wp/W3 `phase/contract.py:991-1016`) catches `DomainError` only. `_reopen` calls
`model.open` twice (`:943`, `:954`), and `MaterialModel.open` raises `StatePointRefusedError` for a degenerate point
(`material/model.py:549-558`). That error leaves `solve` and is caught by `run_v2_compiled` (`v2_compiled_run.py:1688`)
as `V2RunRefusedError`, the whole run's typed refusal. So it is not untyped at the API, but it is the wrong level:
attempt records, certificate and the restore (W3-RV-1) are lost, and a mid-solve restart is reported as if the
document were refused at its first opening. `opening_check` (`:784`) already maps the same error from the kernel to
`OpeningRefusal("active_set", point)`.

**Ruling.** Default adopted: `_restart_opening` catches `(DomainError, StatePointRefusedError)` alike: `_restore`,
then terminal `CHECKPOINT_INCOMPATIBLE`, message `checkpoint_incompatible(<point>)`, cause and observations as
today. The point: `_reopen` wraps each of its two `model.open` calls and re-raises a `StatePointRefusedError` as a
module-private `_OpenRefusedError(StatePointRefusedError)` carrying the same `coded` and `point = slot.subject`
(`raise ... from error`; still a `StatePointRefusedError` for any other catcher). `_restart_opening` takes the detail
from `error.point` when present, else from `_POINT` as today, else `"opening"`. The first opening (`_open` in `solve`)
is unchanged: a refusal there has no attempt to end and stays the run's typed refusal (module docstring of
`v2_compiled_run.py`, line 52).

### Work orders

| id | lane | scope and files | acceptance (numbers) |
|---|---|---|---|
| X08-CID-3 | Opus | Item 1 on wp/X08 (base 7f85dae9). `src/openflowsheet/numerics/newton.py`: (i) factor (c)'s row test out of `_target_landing` into `_exact_targets(x, direction, lower, residual, jacobian, candidates) -> tuple[int, ...]` (the same loop, same order, the candidates passed in); `_target_landing` calls it with its present mask (bit-identical). (ii) `_bound_aware_step`: after `_release_step`, when `0.0 < α_max < 1.0`: `crossing = (d < 0) & isfinite(lower) & (x + d < lower)` on the returned direction; if `crossing.any()`, evaluate (c)'s row test on the crossing members first and stop at the first that fails it (then as today); if all pass, `T` = the row test over `flatnonzero((lower == 0.0) & (x > 0.0) & (d < 0.0))` (the crossing members already known) and return `(d, α_max, tuple(sorted(set(landing) \| set(T))), released)`; else as today. `α_max == 1.0` keeps (c); nothing else changes. (d) lives in `_bound_aware_step` only: `_bound_aware_alpha`, which PTC imports (`numerics/ptc.py:58`, :572, :915), is untouched. At `solve_newton` (:376-385) (d)'s landings leave the direction unchanged, so they are not `targeted` and the record is the computed step, as for a first-paragraph landing (check, no edit expected). (iii) The module docstring's (c) bullet gets one sentence for (d). (iv) `docs/derivations/K03-solver-spec.md` §5.3: D5's paragraph verbatim after (c); `docs/decision-register.md`: R-1086 (or the next number free on `main`, wp/X08 and wp/W3 at commit time) beside R-1085, pointing at `## D5`. Tests, `tests/x08/test_x08_rounding_sign.py`: (a) `_bound_aware_step` on `x = (0.5, 0.5, 0.0)`, `J = [[1, 0, −1], [0, 1, −1], [0, 0, 1]]`, `F = (0.5, 0.5, 0.0)`, lower 0, opening `x`: d = (−0.5 − 2ε, −0.5, 0.0) gives `α_max` 0.9999999999999991 and landing `(0, 1)` (today `(0,)`), the direction bitwise unchanged; d = (−0.5 − 2ε, −0.5 + ε, 0.0) (mixed) gives `(0, 1)`; controls: d = (−0.5 − 2ε, −0.5 − 2ε, 0.0) gives `(0, 1)` as today; d = (−0.5 + ε, −0.5, 0.0) gives `α_max` 1.0, landing `(0,)` (R2); a fourth component `x_3 = 0.5`, `d_3 = −0.5 − 2ε`, row `[0, 0, −1, 2]`, `F_3 = 1.0` (outside `T`, crossing) gives `(0, 3)` as today (all five measured with the D5 prototype). (b) The constructed tie, kernel-independent: a fixture scaling only the step entry of O's first amount (index from `problem.variable_ids`, asserted to be that id) by 1 + kε; patterns {5: +4}, {5: +4, 6: −4} with no global factor, and global +4ε with {5: −1}; dormant heater (Q = 0, h0 1e6): `heater_dormant` present, ĥ_O bitwise ĥ_I, labelled `O~h`; duty heater: `SPECIFICATION_CONFLICT`, `zero_flow_conflict(heater.htr_energy)`. (c) Delete `OVERSHOOT_TIES` and its use (DECISION X08-CID-2-a reversed by this ruling). Log `## X08-CID-3` with the counts. | (1) `tests/x08/test_x08_rounding_sign.py`, `tests/f6/test_std_heater.py`, `tests/f6/test_v2_certificate_forms.py`, `tests/f5/test_boundary_diagnostics.py` pass under each of `Prescott Nehalem Sandybridge Haswell`, CoolProp hidden; 0 xfailed in the new file. (2) The three files of X08-CID-2's item (2) with `plug/perturb_step.py` at k = −4 and k = +4 on Haswell: 0 failed (X08-CID-2: 2 failed at +4). (3) Mutation, then revert, recorded: with (d)'s branch removed, every (b) case fails on Haswell (measured by the D5 probe: dormant CONVERGED absent; duty BOUND_BLOCKED, or CONVERGED with ĥ_O 2.09e21 for the macOS-like pattern), the (a) landing cases fail, and the k = +4 duty case fails. (4) `coverage_matrix --check`: 132 triples, 50 VERIFIED, 82 refused, rows byte-identical; X08's bitwise pins pass; F0 PASS M1 to M9. (5) `main`'s Newton tests (the 33 files of X08-CID-2 (5)) 767 passed, and the G7 line identical to X08-CID-2's; `tests/f5 tests/x08`, `tests/f6`, the surface suites 0 failed. (6) A temporary counter outside the repository counts (d)'s firings over (4) and (5): expected 0 in coverage, F0 and the pins, 1 in the Newton files (G7 start 3); any firing in coverage, F0 or the pins is a STOP. (7) ruff check and format clean on touched files; mypy clean. Then one push of wp/X08 and one CI run (four `check` legs and `default-install`); macOS's `test_x08cid2_dormant_heater_under_either_sign[k+4]` must pass there. |
| W3-D5-1 | Opus | Items 2 and 3 on wp/W3, after the running W3 engineer's work order lands (do not share its worktree). `src/openflowsheet/phase/contract.py`: (i) `blocked`: after L's outlet is zeroed (today's loop), `trial_map = getattr(self.problem, "trial_map", None)`; if not None, `x_hat = trial_map(np.asarray(result.x, dtype=np.float64), direction, 1.0, x_hat, tuple(sorted(position[vid] for vid in outlet)))`; the bound check and everything after read the mapped x̂. (ii) `_OpenRefusedError(StatePointRefusedError)` with `point`; `_reopen` wraps both `model.open` calls; `_restart_opening` catches `(DomainError, StatePointRefusedError)`, detail as ruled. Docstrings of `blocked`, `_reopen`, `_restart_opening` name D5. `docs/derivations/W3-round1-rulings.md` §15.4: the D5 sentence. Tests in `tests/w3/`: (a) S1, on F-B1's reproducer (`tests/w3/test_w3_reopen_restore.py`'s case, which reaches `blocked` and converts): inject a `trial_map` on the problem that, only while `_Run.blocked` runs (a wrapper sets a flag), records its call; outside the flag it returns `trial` unchanged, so the line search's trajectory is bitwise the base's; assert one call with α 1.0, `landed` = the drum's L-outlet positions (non-empty, ascending), `trial` bitwise `result.x + blocked_direction` with those positions `+0.0`; and a second map that, under the flag only, adds 1.0 to one non-landed carrier ĥ shows that value in the conversion's opening or, if the kernel refuses there, in the x̂ `_kernel` received. Control: no map, the conversion's opening bitwise as at the base. (b) RV-1-F1, as `test_w3_reopen_restore.py`: during `_reopen` only, `run.model.open` raises `StatePointRefusedError(Coded(<a catalogued code model.open raises, e.g. the degenerate point's>))` for `DRUM`; expect `CHECKPOINT_INCOMPATIBLE`, last record (`BOUND_BLOCKED`, `terminal`, `checkpoint_incompatible(<DRUM>)`), frozen openings restored, the certificate completes. | (1) Both tests pass; mutations, recorded and reverted: without the map line, (a) fails; with the reviewer's order (map before zeroing), (a)'s `trial` assertion fails; without the widened catch, (b) fails with `V2RunRefusedError`. (2) No registered value moves: `tests/w3` (98p 11x at 65974de6, plus the new tests), `tests/f5`, `tests/f6`, `tests/x08`, surface suites 0 failed; HR rows (φ 0.1, 0.01, 0.001) render and x SHA unchanged against wp/W3's head; `coverage_matrix --check` 132/50/82 clean; F0 PASS. (3) ruff and mypy clean (mypy count not above the base's). Log `## W3-D5-1` in wp/W3's decisions file. |

Order: X08-CID-3 now, then the push and CI of wp/X08, then the X08 merge card. W3-D5-1 is independent and rides to
the W3 merge; it blocks nothing on X08.

### Open questions (each with a default)

- Q-D5-1 (**fact**): a crossing tie with a component outside `T` (zero target fixed only jointly by several rows, or a
  non-unit entry). No registered case and no CI leg shows one. Default: no rule. If a case or CI run shows one, it is a
  new design-lane finding. The candidate is a block form of (c) (a square row block closed on a set `Z` with `F_R`
  equal to `J_RZ x_Z`), which needs an exactness argument that the single row gives for free.
- Q-D5-2 (**fact**): aarch64, Accelerate and Windows for (d). The rule is bitwise; the constructed tie is
  kernel-independent on four x86 families. Default: the one CI run decides; a miss there is a new finding, never a
  loosened assertion.
- Q-D5-3 (**preference**): the K03 (d) paragraph rides on the X08 merge card (default) rather than its own K03 card.
  Default: the merge card, with (c) and (d) named in its action text.
- Q-D5-4 (**fact**): (d) changes one trajectory of `main`'s legacy route (G7 start 3). The G7 line and F0 do not move.
  Default: report it in X08-CID-3's log, as X08-CID-2-F2 did; no further search.
- Q-D5-5 (**preference**, item 2): zero first, then map (default, the line search's order) or the reviewer's map
  first. Default: zero first. Reversible in one line if the reviewer's re-review disagrees.
- Q-D5-6 (**preference**, item 3): name the refused point through `_OpenRefusedError` (default) or accept the detail
  `opening` for a `StatePointRefusedError` (one line, no class). Default: the subclass.
- Q-D5-7 (**fact**): who created the empty `/tmp/.git` (23:16 today) that makes `test_t07_w7a_harness.py` refuse.
  Default: the orchestrator asks the sessions on this host before anyone removes it; X08-CID-3's surface run counts
  those three errors as environment, not as a miss, only if they are the same three with the same message.

## X08-CID-3 (build lane, `opus-engineer`: K03 §5.3 (d), crossing-tie landing), 2026-12-13 (base fae3066f)

Brief `docs/briefs/LINE07-X08-CID-3.md`; ruling `## D5` item 1; card `ofs-line07-x08-f1-overshoot` A (verified by
the orchestrator). Commits 7b11ec48 (`numerics/newton.py` and tests), the docs commit (K03 §5.3 (d), R-1086, this
log). Gate script, counter and logs: `~/.cache/line07/cid3/` (`gates.sh`, `k2bd.sh`; `site/sitecustomize.py` the
temporary firing counter, which patches `_bound_aware_step` lazily after `numerics.newton` is imported, so no
process imports `openflowsheet` early; runner logs `~/.cache/line07/cid3-gates.log`, `cid3-k2bd.log`).

**Change.** `_exact_targets(x, direction, lower, residual, jacobian, candidates)` is (c)'s row loop moved out of
`_target_landing` unchanged (same order); `_target_landing` passes its mask. `_crossing_tie`: `C` on the direction
as taken; empty unless every member of `C` has `lower == 0.0`, `x > 0.0` and passes the row test; then `T` = `C` ∪
the row test over the rest of the mask `(lower == 0) & (x > 0) & (d < 0)`. `_bound_aware_step`, at `0 < α_max <
1`, returns the direction, `α_max` and the release as `_release_step` gives them and the landing `sorted(landing ∪
T)`. `α_max == 1.0` is (c) as before; `_bound_aware_alpha` (PTC) untouched. `solve_newton` (:376-385) checked, no
edit: (d)'s landings keep their direction entry, so they are not `targeted`, and the record is the computed step.
Module docstring: one sentence in the (c) bullet. Tests (`tests/x08/test_x08_rounding_sign.py`): (d-a) the five
`_bound_aware_step` cases of the row; (d-b) the uneven-step fixture (positions of O's amounts from the problem's
`variable_ids`, asserted to be O's `n` ids after the run; measured (5, 6, 7)) on the dormant and duty heater, three
patterns each; `OVERSHOOT_TIES` deleted (DECISION X08-CID-2-a reversed by D5).

- **DECISION X08-CID-3-a (the early stop).** The row says to test the crossing members first and stop at the first
  that fails. The vectorised mask test on `C` stops before any row is read; the row test then runs on all of `C`
  in one call and is compared by count, rather than member by member (each call rebuilds the CSR/CSC copies). The
  result is the same set in every case; only the cost of a failing case differs. Reversible by a per-member loop.

**Acceptance.**
(1) The four files, CoolProp hidden (`plug/hide_coolprop.py`): 146 passed, 10 xfailed under each of Prescott,
Nehalem, Sandybridge, Haswell; the 10 xfailed are all `tests/f5/test_boundary_diagnostics.py`, **0 xfailed in the
new file** (24 passed: 13 X08-CID-2, 11 new). 15 firings per kernel, all in the new file.
(2) The three files of X08-CID-2 (2) with `plug/perturb_step.py` on Haswell (plus the new file): k = −4:
`test_boundary_diagnostics.py` 91 passed, 10 xfailed; `test_std_heater.py`, `test_v2_certificate_forms.py`,
`test_x08_rounding_sign.py` 55 passed; k = +4: the same, 91 passed 10 xfailed and 55 passed. **0 failed** (X08-CID-2:
2 failed at +4). Firings at +4: 17 (cf3 and `test_f6s_a4_duty_...` 1 each, the rest in the new file); at −4: 2 (the
new file's (d-a)).
(3) Mutation (`if False and 0.0 < alpha_max < 1.0`, reverted, `git diff` clean before commit), Haswell: 9 failed,
4 passed of the new and k+4 cases. (d-a) split-tie and mixed fail (landing `(0,)`); dormant heater, all three
patterns: CONVERGED, ĥ_O 999999.9999999999, labelled []; duty heater: `BOUND_BLOCKED` (single overshoot, mixed),
CONVERGED (macOS-like, the false success); `duty_into_..._under_either_sign[k+4]`: `STAGNATION`. Controls pass.
(4) `coverage_matrix --check` clean: 132 triples, 50 VERIFIED, 82 refused (rows byte-identical), 0 firings; X08's
bitwise pins (4 files) 24 passed, 0 firings; F0 PASS M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9
42/42, 0 firings.
(5) `main`'s Newton tests (33 files) 767 passed, 1 firing (`test_t06_f4_g7.py`, `α_max` 0.9999999999999999, landing
`(7,)` to `(5, 6, 7, 27, 28, 29)`, as D5's prototype); G7 line identical to `x08cid2/g7-r2.log` (`diff` empty): "G7:
20/20 VERIFIED; first solve 6, through the restart 14 ...". `tests/f5 tests/x08` 415 passed, 13 xfailed, 15
firings (all in the new file); `tests/f6` 531 passed, 2 skipped, 1 xfailed, 0 firings; surface 2545 passed, 28
skipped, 0 failed, 0 errors (no `/tmp/.git`: Q-D5-7 did not arise), 0 firings.
(6) Firings as in (4) and (5): 0 in coverage, F0 and the pins; 1 in the Newton files. No STOP.
(7) `ruff check`, `ruff format --check` clean on the touched files; `mypy` (pyproject's file list) no issues in
506 source files.
Not done here: the push and CI run (the orchestrator's); macOS's `[k+4]` case is judged there (Q-D5-2).

## Closing line on E-F6-4 (X10G-WO4, 2026-12-17)

Every "standing miss" line above on E-F6-4 (matrix 26/55, 11/50 and the like) is closed: X08 built the 50 admitted
cases (50/50 VERIFIED) and X10G (ADR 0065 Amendment 8; R-1098) made `coverage_matrix.py --check` the complete matrix
(132 triples, classes 50/3/13/44/22, 0 unclassified rows, 0 rule-admission disagreements). Evidence:
`evidence/X10g/` (X10G.C1-C15, M1-M6); the lines above are history and are not edited.

## F6-WO3 (build lane, `opus-engineer`: ADR 0065 D12, E-F6-12, expression documents), 2026-12-22 (base 6f732a43)

Brief `docs/briefs/LINE07-F6-WO3.md`. Built: `src/openflowsheet/expressions/{__init__,grammar,canonical,dimensions,
compile,evaluate}.py`, `schemas/expression.schema.json` (registered), the refusals `expression_invalid` and
`expression_dimension_mismatch`, `tests/f6/test_expressions.py` with `tests/f6/fixtures/expression/valid/` (three
canonical documents: `std.heater`'s `htr_energy`, `std.pump`'s incompressible `mch_work`, an every-operator row with a
`regime`). Uses stay `preview`; `content_hash` and structure-v2 `sources` are untouched.

- **DECISION F6-WO3-1 (names are bound by the use).** D12 names `v`, `p`, `q` and a coordinate but not how a use binds
  them. The reading that changes no byte: the caller binds them, `RowNames` for `compile_row` (`v` -> variable id,
  `p` -> parameter id, coordinate -> its value at this opening, known when the row is built), `Scope` for
  `dimensions.check` (the quantity kind of each name, each point output `(at, q)`, each point's amount; each
  coordinate's values), `Values` for `evaluate`. The schema checks only the form: `v`/`p` = `<field>[index]` with at
  most one index, any field. An unbound name, an undeclared coordinate, a case value outside the coordinate's values,
  or a held value with no case is `expression_invalid(<pointer>)`; cases need not cover every value (a use may hold
  one regime only). Reversible by tightening the schema or `check`.
- **DECISION F6-WO3-2 (leaves).** A JSON integer `c` is read as its binary64 and `-0.0` as `+0.0` (ADR 0001 D1.5; the
  value its canonical spelling `0` reads back as, so the AST and its canonical bytes agree). `q` without `phase` is
  D6's point-level `point_output(q)`, with `phase` `raw(q, phase)`, with `weighted` `amount_weighted(q, phase)`;
  `weighted` without `phase` is refused by the schema (`dependentRequired`): D6's `amount_weighted` is per slot.
- **DECISION F6-WO3-3 (dimension rules beyond D12's; design-lane question).** D12 writes four rules (`exp`/`log`
  argument dimensionless, `add`/`sub` operands equal, and, by the brief, the body against `quantity_kind` and `regime`
  cases equal). Taken as the only readings consistent with D1.2's integral exponent vectors: a constant is
  dimensionless (the grammar gives it no unit; a dimensioned constant is a parameter, so `std.heater`'s molar masses,
  constants in the hand-written row, are parameters `M[c]` of kind `molar_mass` in the expression, the same floats);
  `mul` adds, `div` subtracts; `sqrt` halves and refuses odd exponents; `pow` refuses a dimensioned exponent, and a
  dimensioned base unless the exponent is a constant giving integral exponents. All refuse
  `expression_dimension_mismatch(<pointer>, <expected>, <found>)`, the dimensions written `[L,M,T,Θ,N,I,J]` (or the
  rule, `even exponents` / `integral exponents`). Kinds are inferred where one follows (leaves from the `Scope`;
  `add`/`sub` by `units.combine_kinds`, `None` where it defines none; `neg`; a `regime`'s common kind; `exp`/`log`
  `dimensionless`; else `None`) and refuse nothing: D12 refuses on dimension only, so `temperature + temperature`
  passes (its kind is `None`). Question for the design lane: should a kind rule (ADR 0001 D1.3) refuse too, and should
  a constant be allowed to carry a unit? Reversible in `dimensions.py` alone.
- **DECISION F6-WO3-4 (the evaluator's domain, the mapping).** `evaluate` raises `ExpressionDomainError(ValueError)`,
  whose `status` is `invalid_trial_state`, the `EvaluationStatus` the compiled problem reports for a non-finite
  residual; a verifier maps it there as the compiled problem maps `compile.spec.DomainError` (which `evaluate.py` may not
  import). A domain violation is any node whose value is not a finite float: `log` of `<= 0`, `sqrt` of a negative,
  division by zero, `exp`/`pow` overflow or `pow` outside its domain (`math.pow`), an `add`/`mul` overflow. It is
  stricter than the compiled path only where a non-finite intermediate turns finite later (`exp(-inf)`, `1/inf`):
  CasADi then reports `ok`, the evaluator refuses. `compile.py` adds no check, so its graph is the hand-written row's:
  the backend's semantics stand (CasADi NaN -> `invalid_trial_state`; `FloatAlgebra` raises `ValueError`, as today).
- **DECISION F6-WO3-5 (catalogue).** `expression_invalid(pointer)` is added beside `expression_dimension_mismatch`
  (both in ADR 0065's "New catalogue codes"): grammar, schema and binding errors need a typed code, and D12's list has
  this one. Not in `released-codes.txt` (written at a release by `msg_catalogue.py freeze`).
- **DECISION F6-WO3-6 (layout).** `dimensions.py` is a sixth module beside the WO's five (keeps `grammar.py` small).
  `compile.py` reads a point through `o.point(at)` (duck-typed, `units_v2.points.PointOutputs`'s method) rather than
  importing `units_v2`: `std` imports `expressions`, and a later `units_v2` reading expression rows would otherwise
  close a cycle. `expressions` imports `canonical`, `schema_check`, `registry.tokens` and `units` only. Fixtures sit in
  `tests/f6/fixtures/expression/` (F6-WO1's pattern for `manifest-v2`). `tests/test_package_imports.py` gains the
  `expressions` layer (D16 line 424).
- **Backlog (not done here):** `std/__init__.py`'s `_DIMENSIONS` duplicates `units.dimension_of`'s table (the brief
  left it alone).
- **Pin moved (one):** the catalogue `sha256` in `tests/fixtures/schemas/application_results/message_entry/{valid/
  phase_regime_mismatch,invalid/missing_code}.json`, `e7b8b561...85ca2` -> `db2aa74d...8dc2f`, cause the two new
  refusals (as F6WO6's 01b5f440). No served digest, harvest or registry pin moved; no evidence manifest written.
- **Gates (2026-12-22, head of `wp/F6-WO3`).** E-F6-12: (1) 3/3 fixtures byte-identical; SHA fixed under >= 50
  distinct key orders each (80 draws), moves on an operand swap; (2) six clauses, each `expression_dimension_mismatch`
  at its pointer, plus four sqrt/pow and eight `expression_invalid` cases; (3) value and every Jacobian entry equal by
  `float.hex` at 100 states each: `htr_energy` through `compile_problem`, `mch_work` (two active sets) and the
  every-operator row (both `zero_flow_form` values) on the backend's MX graph, and each through `FloatAlgebra`;
  falsifier: re-associating one sum in the fixtures fails (3); (4) evaluator max relative deviation 0.0 (bitwise)
  over all 500 states; (5) `log`/`sqrt` of -2: `invalid_trial_state` compiled, `ValueError` on `FloatAlgebra`,
  `ExpressionDomainError` evaluated; (6) import closure empty. `tests/f6/test_expressions.py` 38 passed. F0 PASS
  (M1 50/50 ... M9 42/42). Battery (surface suites, `tests/f6`, F1 identity, `test_msg_*`, k05, harvest, package
  imports, T08 W4 package data): 3576 passed after the re-pin (baseline main 6f732a43: 3504 passed, 0 failed).
  `msg_catalogue.py check`, `registry_builtin.py --check`, `doc_pages.py --check` clean; mypy 540 files, whole-tree
  ruff check/format clean. codehealth: `DIFF FAIL ... 6 touched files, debt 0.00 -> 0.00, 6 failure(s)`, all six
  `repo-layers` for the unlisted `expressions` package, because `diff` reads `.codehealth/config.toml` from the base;
  with the config commit (d150621a) as base: `DIFF PASS ... debt 0.00 -> 0.00, 0 failure(s)`, each new module
  health 10.0. The config commit must land on `main` first (or with the merge).

## F6-WO7 (build lane, `opus-engineer`: ADR 0065 D10 first paragraph, constructs), 2026-12-22 (base 396ac540)

**STOP F6-WO7-S1 (sign and port direction of an energy connection; brief: "a sign ... STOP and report").**
Acceptance (1) asks for two `std.heater`s joined by `heat-v1` with duties +Q and −Q. Every `std.*` energy port is
`direction: inlet` (`std/heater.py:65`, `component_separator.py:97`, `conversion_reactor.py:84`, `decanter.py:75`,
`flash.py:69`, `machines.py:150`), and F2 requires `from` on an outlet port (`revision_v2/validate.py:410`). Measured
(scratch script, `heater_revision("E-101")` of `tests/w3/test_w3_heaters.py` plus a second heater `E-102` and
`Q1: E-101.duty -> E-102.duty`): `v2_admission` refuses `port_direction_conflict(Q1, E-101.duty)`; `admit` alone gives
only `construct_unavailable(energy:Q1, F6-WO7)` (`run_v2_compiled` reads `admit`, not F2). So no revision the public
route admits can carry an energy connection between registered units, and the two readings of D10's "D4.1's sign
(inlet port: into the unit)" disagree exactly on acceptance (1)'s case: by port, both heaters read +Q (Σ Q = 2Q, the
overall balance cannot close); by end (ADR 0062 D9's "Value = energy flow from `from` to `to`"), `to` reads +Q and
`from` −Q. On every revision F2 admits the two readings coincide. Needed from the design lane, one of:
(A) by end, and F2's direction rule waived for energy ports (a validate change and an ADR 0062 D9 amendment);
(B) by port, F2's rule kept, and std units that may give heat away get an outlet energy port (a manifest change: every
std descriptor and `builtin-sha256` move); (C) acceptance (1) moves to WO7c's condenser–reboiler with a unit that has an
outlet heat port. Default if asked to proceed: (A) (conserves energy on any connection; equal to (B) on admitted
revisions). The energy part (shared `~Q`/`~W`, `{energy: c}` specification and probe targets, the heater's D16 duty
specification on a connected port) waits on this; nothing was built for it.

**DECISION F6-WO7-1 (lowering keeps its codes).** `revision_v2/lower.py:230-238`'s `construct_unavailable(energy|signal|
probe|parameter, F6)` are ADR 0062 D12's v1-expressibility criterion: `application/validation.py:571` discards them
and takes the compiled branch; `tests/test_f2_lowering.py:326-347` pins them; `reaction_set` and `thermal_coordinate`
already keep their lowering code while the compiled route admits them. Acceptance (5)'s grep is read as scoped to the
compiled route (`units_v2/`, `application/v2_*`, `verify/v2_*`). Alternative: re-code the lowering refusals (moves
pinned bytes). Reversible by: widening the grep and re-pinning `test_f2_lowering`.
**DECISION F6-WO7-2.** `application/v2_instances.py:147` `parameter_index` (a carried-indexed parameter on a connection
whose carried index is not one component per amount) is not a D10 construct; it stays.
**DECISION F6-WO7-3.** The specification-sink / time-input `parameter_binding_conflict` (`validate.py:632`) is vacuous
until TX builds ADR 0066 D5's time inputs; the check stays as is.

**Where this WO stopped (context cap; no code committed).** The signal part has no sign question and is buildable now.
Plan for the next engineer, anchors at 396ac540:
1. `units_v2/compile.py` `compile_units` (:660): a keyword `signals` of per-connection lowerings (connection id, kind,
   dimension, probe target as a `SpecificationRow` with `id` = the connection, sinks = parameter ids). Variables
   `<c>~s` after the derived inputs; probe row `<c>#probe` = x[`<c>~s`] − x[target] (origin `signal#probe`); a derived
   probe target reuses `_derived` (:552) with target `<c>~x[X]`, no `<c>#spec`. Sinks: a parameters view that maps
   each sunk id (`<U>~p[<name>]`, `<S>~p`) to `symbols[<c>~s]`, wrapped around every row builder as `_lowered` (:454)
   wraps outputs and passed to `record_raw_reads`; sunk ids leave `parameter_ids`/`parameters` (one variable). This is
   a `COMPILER_MODULES` edit: every v2 `model_version` moves once (re-pin pattern `tests/test_perf2_reconstruct.py:444-539`).
2. `units_v2/binding.py` `_unbuilt` (:304-307): admit signal connections whose ends are a probe, a parameter or a
   specification; a unit signal port end stays refused (no std unit has one; `std.pid` is WO7b). `_specification`
   (:325-327): `{signal: c}` -> target `<c>~s`.
3. `application/v2_compiled_run.py` `_topology` (:615): build the lowerings; a sunk unit parameter goes into
   `UnitTerms` (new member, name -> `<c>~s`) so `verify/v2_certificate.py:1711, :1732` read x, not the instance value.
4. `_start` (:1508): `<c>~s` starts at its target's start value; a derived target's `<c>~x[X]` from the stream's start
   state (T of a PH point on the detached sibling, as `_TearSeeding` uses it).
5. Tests on `tests/w3/test_w3_heaters.py`'s revision helpers and `test_component_separator._run`: probe on `{derived:
   T, stream}`; probe -> `std.heater.pressure_drop` (manipulable) and a non-manipulable parameter refused; probe ->
   `{specification}` sink; the grep test of (5).

## F6-WO7s (build lane, `opus-engineer`: ADR 0065 D10, the signal part), 2026-12-22 (base a0f25db6)

Built from F6-WO7's five-step plan. `units_v2/signals.py` (new, in `COMPILER_MODULES`): `SignalRow`, `<c>~s`,
the probe row `<c>#probe` = x[`<c>~s`] − x[t] (origin `signal#probe`) and the sink view `sunk` (a row's parameters
with each sunk id read as the signal's symbol). `units_v2/compile.py` `compile_units(signals=...)`: `<c>~s` after the
derived X inputs, then each derived probe's `<c>~x[X]` (its XP point `<c>#xp`, `_derived` under the connection id);
rows `<c>#probe`, then `<c>#xform`, after the specifications'; every equation wrapped by `sunk` when a sink exists;
the sunk ids leave `parameter_ids`/`parameters` (one variable). `units_v2/binding.py`: `signal_rows(revision)`,
`{signal: c}` target -> `<c>~s`, `admit` carries the signal refusals. `application/v2_compiled_run.py`: `_Topology.signals`,
`UnitTerms.sunk`, `_signal_start`. `verify/v2_certificate.py`: `UnitTerms.parameter` (`:1711`, `:1732` read x for a
sunk parameter), `V2Evidence.signals`; `verify/specification_check.py`: the `{signal}` form and the sunk target.

**DECISION F6-WO7s-1 (a signal's variable is the compiler's).** F2 drafts a `signal-v1` connection a layout with an
`s` slot, so `C~s` came twice (`variable_ids contains duplicates ['C2~s']`). `_layouts` and the run's
`MaterialLayout` now take material connections only; `<c>~s` is `compile_units`'s, after the derived inputs, as the
plan said. No admitted revision had a non-material connection, so no existing byte moves. Alternative: keep the layout
slot and have the compiler only add the probe row (every material-only reader of `topology.layouts`, StreamSlots,
carriers, stream checks, would need a kind filter). Reversible by: dropping the two filters and the compiler's append.
**DECISION F6-WO7s-2 (a unit signal port end).** Refused `construct_unavailable(signal_port:<c>, F6-WO7b)` (was
`signal:<c>, F6-WO7`), so acceptance (5)'s grep finds no `signal:` construct on the compiled route. Re-pinned
`tests/f6/test_binding.py` (cause: this rename). Alternative: keep the old code (changes no byte; (5) then finds it).
Reversible by: one line in `binding._unbuilt` and the pin.
**DECISION F6-WO7s-3 (the verifier on a sink; D10 silent).** A specification sink's `specification.<S>` check takes
x[`<c>~s`] as its target in place of the declared value (D10: the row reads `~s` "in place of its pinned value"); the
verifier finds the sink in the revision's signal connections as written (`V2Evidence.signals`, as VR-3's
`specifications`), not in the compile. A `{signal: c}` target's actual is x[`<c>~s`]. Tolerance as declared, `s`=|t|.
No existing case has a signal, so no byte moves. Alternative: judge the declared value (fails every sink whose value is
not the probed one). Reversible by: `specification_check.check_specification`'s `signal` argument.
**DECISION F6-WO7s-4 (starts).** `<c>~s` starts at its probe target's start value, in document order; a derived `T`
target's `<c>~x[T]` at the T of its flowing stream's start (n, ĥ, P), a PH point `probe_start:<c>` on the detached
sibling (`_TearSeeding.mixture`, `enthalpy_flow` now calls it; same calls, same values); a `vapor_fraction` X starts at
0.0 (no mixture β output; untested). A `{signal: c}` specification also fixes c's probed variable in the start's
`fixed` (a feed amount pinned only through a signal had no start: `KeyError: 'S5@mixed~n[EDC]'`). Starts only.
**DECISION F6-WO7s-5 (admission on the run route).** `run_v2_compiled` reads `admit`, not F2, so `admit` repeats F2's
`parameter_not_manipulable`, `signal_kind_mismatch` (sink kind) and `parameter_binding_conflict` (two sinks into one
id) for the signal constructs, with F2's params (one entry after `v2_admission`'s unique sort).
**DECISION F6-WO7s-6.** A probe's `SpecificationRow.value` is unused (0.0); a probe's X-form row is not a C5 pin of its
stream's ĥ (it determines X from ĥ, it pins nothing).

**FINDING F6-WO7s-F1 (for WO7b/the reviewer; not in scope).** E-101 with its T specification replaced by a probe of
S6's derived T and `{signal: C1}` = 515.15 K: CONVERGED but FAILED (`residual.C1#xform` −6.2e6 at the certificate;
the reflash T(S6) 510.55 K). The heater's start is then duty mode (no derived specification on S6, `_heater_start`),
so `C1#xp` opens at 364 K and Newton stays on the liquid root. A controller (`std.pid`) setting a T through a signal
has this shape; its start needs the T-mode reseed keyed on the probe. The acceptance cases keep the heater in T mode.
**FINDING F6-WO7s-F2.** A derived probe on a dormant stream: its X-form row is 0 = 0 in X (no C5 swap, no `asleep`
treatment as a derived specification has); not built, not tested.
**DECISION F6-WO7s-7 (layers).** `units_v2/signals.py` imports no compiler layer (codehealth `repo-layers` placed it
below `compile` and `material`): the probe row is `units_v2/compile.py`'s `_probe_row`, and `signal_variable_id`
spells `VariableId((c,), "s").render()` as `f"{c}~s"` (a uid holds none of `/@#~[`; tested against the rendering).

**F6-WO7s-PIN.** `compiler_sha256` 4884c0fb -> 02afedcf (`tests/f6/test_structure_v2.py`), cause `units_v2/signals.py`
in `COMPILER_MODULES` and `units_v2/compile.py`; `F6_WO7S_MOVED` first in `CERTIFICATE_MOVED`: F1 cold/replay
c9fa29e7 -> e25dce5b, F5D e3910dfe -> 3fc0b77a, F4 de76bd51 unmoved. Evidence: `benchmarks.perf.run --mode count
--pilot --fixture F1 F4 F5D --kinds cold replay --core 3` at base 396ac540 (`~/.cache/line07/f6wo7s/base-counts`) and
head 537eb55b (`head-counts`); `scripts/ch07/counts_equal.py base head --moved certificate_sha256,
certificate_canonical_sha256,bundle_certificate_sha256,structural_sha256` -> `FAIL samples.jsonl/2/flags/0` (the
head's `load` flag on two samples: another session's process at 100 % CPU; two head runs, flagged on different
samples), and with `flags` masked on both copies (`m-base`, `m-head`) -> `PASS counts files=3 samples=4`; x_sha256 and
checks_sha256 equal on all four. F1 cold `solution-certificate.json` (525 leaves) differs in `/model_version` alone
(`@c61ef8c2...` -> `@93049735...`), `solution-state.json` (52 leaves) equal. Other pins moved:
`tests/f6/test_binding.py` (`signal:Y1, F6-WO7` -> `signal_port:Y1, F6-WO7b`, F6-WO7s-2) and
`tests/f6/test_specifications.py` (a `{signal}` target lowers to `C1~s`, no refusal).

**Codehealth (LINE07-CH-1).** Per function, base 396ac540 -> head: `compile_units` 90.0 -> 85.5 (the derived,
specification and signal lowering moved to `_derived_rows`, `_specification_rows`, `_signal_rows`, `_sunk`),
`run_v2_compiled` 5.4 -> 4.3, `binding._specification` 2.0 -> 1.0; rises: `_TearSeeding.mixture` 1.0 (was
`enthalpy_flow`'s body), `specification_check.check_specification` 16.0 -> 17.0 and `specification_checks` 2.0 ->
3.0 (D10's sink target is one branch and one argument of the verifier's one check; splitting `check_specification`
goes with F6-WO7c, whose `{energy}` target adds the next branch: the target resolution moves to a helper there). Files: compile.py 103.0 -> 99.5, v2_compiled_run.py 49.4 -> 49.3,
binding.py 5.0 -> 4.0, specification_check.py 18.0 -> 20.0.

**Gates at 79bc6892** (thread pins 1; three pytest groups in parallel, no xdist in the venv): `tests/test_t07_*.py`
2357 passed, 28 skipped; `tests/test_t08_w2_*.py`, `test_m07a_surface_chain`, `test_f2_revision_v2`,
`test_f2_lowering`, `test_f1_builtin_identity`, `test_msg_*`, `test_m07a_harvest`, `test_package_imports`,
`test_perf2_reconstruct`, `tests/f6`: 1410 passed, 8 skipped, 4 xfailed; `tests/w3` (with the new
`test_w3_signals.py`, 6 tests): 317 passed, 1 xfailed. F0 PASS (M1 50/50 ... M9 42/42); `msg_catalogue check` PASS;
`registry_builtin --check` clean; `doc_pages --check` up to date; mypy (7 touched modules) clean; `ruff check .` and
`ruff format --check .` clean. Acceptance numbers: (2) `C1~s` 515.15 K, reflash T(S6) 515.15 K, |diff| 0 <= tau 1e-9
K (`residual.C1#probe`); (3) `C3~s` = P6 = 1317225.0 Pa = P5/2 (2634450.0 Pa), `E-101~p[pressure_drop]` not a
parameter; T-100 `p_top` refused `parameter_not_manipulable` by the run and by `v2_admission`; (4) T(S8) 515.1500000000001
K, `specification.T_8` target 515.15 K (declared 443.15); all VERIFIED.

**Where this WO stopped: done.** Left for F6-WO7c (energy part, after ruling S1): shared `~Q`/`~W`, `{energy: c}`
specification and probe targets (both still `construct_unavailable(energy:<c>, F6-WO7)` in `units_v2/binding.py`), the
heater's D16 duty on a connected port, and the `check_specification` split above. For F6-WO7b: unit signal ports
(`signal_port:<c>`), and FINDING F6-WO7s-F1's start.

## F6-WO7b (build lane, `opus-engineer`: ADR 0065 D10, `std.pid` and `controller_regime`), 2026-12-22 (base 97c38e33)

**Built (bf30d32f).** `units_v2/controller.py`: Q5.R9 as pure functions of a `Reading` (sigma, e = sp - pv, out,
limits, tau_pv, tau_out): `closes`, `transition(regime, reading, visited)`, `exhausted`, `step` (tracking 1 from each
saturated value, low-high 2), `near_threshold`, `notice` (`controller_saturated`); `REGIMES[0]` = `tracking` opens
every solve. Not in `COMPILER_MODULES`: no pin moved. `tests/f6/test_controller_regime.py` (14 passed): Q5.A11 (a)-(d)
on the closed form T = 300 K + Q/(300 W/K) (sequences [tracking]; [tracking, saturated_high] Q 3000 e +10;
[tracking, saturated_high, saturated_low] Q 0 sigma e -20; (d) tracking flagged), the wrong-sign start opening
`tracking` and the visited case opening the other saturated regime, both mutation controls, the cycle end.
Codehealth `diff --base 97c38e33 --head bf30d32f`: PASS, debt 0.00 -> 0.00 (7 functions, cognitive 13).

**DECISION F6-WO7b-1 (closure at tolerance; for the reviewer).** Q5.R9's inequalities are read at the certificate
tolerance of the signal each bounds: tracking iff out_min - tau_out <= out <= out_max + tau_out, saturated_high iff
sigma e >= -tau_pv, saturated_low iff sigma e <= tau_pv. Reason: a solved state holds its rows only to tolerance; the
exact test fails Q5.A11 (d) on rounding (out = out_max + 1e-9 fails tracking, then e = -1e-12 fails saturated_high and
the search goes to saturated_low: test `test_decision_1_tolerant_reading`). Alternative: exact (d) can cycle.
Reversible by: three comparisons in `controller.closes`.

**Where this WO stopped (context cap, 130k).** Acceptance 1, 2, 4, 5 and 6 are not built; 3 holds at the function
level only. Plan for the next engineer, anchors at bf30d32f:
1. `std/pid.py` on the `std/heater.py` pattern: ports `pv` (signal, inlet), `out` (signal, outlet); one row `pid`
   declared as tracking `p[sp] - x[pv]`, kind pv's; owned variable `wiring.variables["out"][0]` (kind out's, role not
   work/duty); `action` a choice parameter (`_choice`, v2_compiled_run.py:405). Register in `std.json`
   (`scripts/registry_builtin.py`), and `controller_regime` as a discrete coordinate in `unit_coordinates` (:1071).
2. Wiring: `_instance_terms` (v2_compiled_run.py:600) passes `WiringV2(..., {})`; give signal ports their `<c>~s`.
   `binding._connection_unbuilt` (:386) lifts `signal_port:<c>` for pid ports; `signal_rows` (:429) yields a
   `SignalRow` with `probe=None` (from a unit port) or `sink=None` (into one) (make both optional in
   `units_v2/signals.py`). `compile.py`: `_probe_row`/`_derived_rows`/`_signal_refusals` skip `probe None`; `added`
   (:866) only probe-ended `~s` (the out `~s` is the pid's owned variable); `_sunk` (:693) skips `sink None`. A
   `COMPILER_MODULES` edit: one `model_version` re-pin with the PERF count proof (pattern F6-WO7s-PIN above).
3. `phase/contract.py`: coordinate `controller_regime` in `_open` (:967, value `tracking`), `_step` (:215) via
   `controller.step`, `_Run.visited[instance]`; closure after `_routing_closure` in `converged` (:648):
   `problem.controller_reading(instance, x)` -> `controller.transition`, a `Conversion` cause
   `controller_regime_changed(<instance>)`; `exhausted` -> ADR 0005's cycle status; `_reopen` (:1040) tells the problem
   the regime; flags into `run.near_threshold[instance]`.
4. `V2Problem.open_regime`: the saturated row `x[out] - limit` (+1 at out, out's kind, nominal and tolerance) in place
   of `<pid>.pid`, as `open_forms` (:1209) swaps (keep `mark_labelled` on label rows only). Put it in a new
   `application/v2_controllers.py` so `v2_compiled_run.py` does not regrow.
5. Verifier: the claimed `controller_regime` entry (`_claimed`, :1487) chooses the row in `compiled_checks`
   (v2_certificate.py:634) and a check `phase_admissibility.<pid>.controller_regime` (`controller.closes` at x); the
   notice as `_reaction_notices` (v2_compiled_run.py:2574). New module `verify/v2_controller.py`.
6. Tests: Q5.A11 is C = 3 (liquid (1, 1, 1)); the route refuses C > 1, so the cases run on `tests/f6/sheet_method.Sheet`
   (hand-assembled `V2Problem`), which then needs `signals=` in `compile` and `_Topology.signals`.
7. F6-WO7s-F1: `_heater_start` (v2_compiled_run.py:2065) keys the T-mode seed on a derived specification; extend the
   key to a specification sunk by a signal whose probe is the outlet's derived T. Not started.
8. Dormant `pv`: `inactive_phase_read(<c>#probe, <point>)` at the opening when the probe's stream is dormant; this is
   F6-WO7s-F2's dormant probe (its X-form row is 0 = 0 there).

**Open questions (each with a default; batch for the package's ruling round).**
- **Q-F6-WO7b-A (design lane):** D2 fixes one `quantity_kind` per manifest parameter, but `sp` has pv's kind and
  `out_min`/`out_max` out's, which vary by loop. Default: the kind is read from the `pv`/`out` connection at binding
  (an ADR 0065 D2 amendment: a parameter kind `from_port`). Alternative: a `std.pid` per kind pair (not generic).
- **Q-F6-WO7b-B:** the code of `out_min > out_max`. Default `parameter_quantity_invalid(<instance>, out_min)`
  (`_parameter_refusals`' instance code); no domain check exists for instance parameters today.
- **Q-F6-WO7b-C:** `mode_unsupported` is catalogued with args `[mode]`; `(steady, proportional_only)` needs a second
  arg (`reason`): a catalogue edit and the `msg_catalogue` sha re-pin.

**Continuation 1 (2026-12-22, from cc8fda3c; stopped at the context cap, checkpoint (i) partial).** Built, unregistered,
in one WIP commit (see the log): `std/pid.py` (manifest: signal ports `pv`/`out` and parameters `sp`, `out_min`,
`out_max` of kind `from_port`, choices `action`, `law`, `gain`; one row `pid` built as tracking `p[sp] - x[pv]` of pv's
kind; owned `out~s`, role `signal`); `WiringV2.kinds` (signal variable -> (kind, dimension), default empty);
`application/v2_controllers.py` (`signal_ports`: a pid's signal ports' `~s`, kinds and `BoundConnection(c, None, ())`;
`controller_refusals`: `parameter_quantity_invalid(<U>, out_min)` and `mode_unsupported(steady, proportional_only)`),
called from `_instance_terms`/`_instance_refusals`; `binding._connection_unbuilt` lifts `signal_port:<c>` only for
`std.pid` ends (`_foreign_port`), `signal_rows` yields port-ended rows (`probe`/`sink` `None`); `compile` reads only
probe-ended signals for `~s`, probe rows and refusals (`SignalRow.probed`), `_sunk` only sink-ended. Tests at the WIP
head: `tests/w3/test_w3_signals.py`, `tests/f6/test_controller_regime.py`, `test_binding.py`, `test_specifications.py`
pass; **`test_structure_v2::test_the_compiler_digest_is_pinned` FAILS: 02afedcf -> b417e4ec**, cause the
`COMPILER_MODULES` edits above; the re-pin waits for the PERF count proof vs 97c38e33 (pattern F6-WO7s-PIN). Not
yet proved bit-identical: F0 not run.
**DECISION F6-WO7b-2** (ruling A): kinds `from_port`, bound from the connections through `WiringV2.kinds`; the
manifest row `pid` states `from_port` with the zero dimension vector (the schema requires one; the bound row carries
pv's). D2 amendment text owed at F6's ADR acceptance. **DECISION F6-WO7b-4:** integral action is the structural
choice `law: pi | p` (no time kind exists in `units.KINDS` for a reset time); `gain` dimensionless, unused in steady.
**Q-F6-WO7b-D (blocks registration; build-lane default):** `registry._builtin` refuses an `implemented` v2 payload
without `coverage` (`extension_invalid(/payload/coverage)`), and D16's coverage case needs a material feed; `std.pid`
has no material port. Default: register `std.pid` with a coverage block that `scripts/coverage_matrix.py` skips for
a unit without a material port (or status below `implemented`), logged; the design lane confirms.
**F6-WO7b1 (2026-12-22, from 61d70ae6; checkpoint (i) closed).** Commits 78d99c17 (catalogue), 12f9ebd8
(registration), 8718492a (tests), 56a03c62 (start guard, lint), 1def72c8 (compiler re-pin), then the T07 fixture
re-pin and this log. Built: `std.pid` in `std.json` (`STD_UNITS`); the discrete coordinate `controller_regime`
(`registry_builtin.unit_coordinates`, payload `{}` as `zero_flow_form`'s; values and opening `tracking` from
`units_v2.controller.REGIMES`; the brief's "v2_compiled_run.py:1071" is `scripts/registry_builtin.py:1072`);
`Pid.declare` declares its owned `out~s`; `mode_unsupported` gains the optional `reason` (args `[mode, reason]`, a
`proportional_only` summary variant); `_signal_kinds`, `_start`, `_seed_signals`, `_probe_t` read probe-ended signals
only (inert for every existing case: all of them are probe-ended). Tests (`tests/w3/test_w3_signals.py`, 4 new):
registration and coordinate; `out_min > out_max` -> `parameter_quantity_invalid(P-1, out_min)`; `law: p` ->
`mode_unsupported(steady, proportional_only)`; E-101 with `T_out` replaced by `Q_E101` (target `E-101~Q[duty]`) sunk
from `P-1.out`, `P-1.pv` probing S6's derived T: compiles with `P-1.pid`, `C1#probe`, `C1~s`, `C2~s`, no
`Q_E101~p` (stopped at `_start`, which F6-WO7b2 extends for the port-ended `C2~s`).
**DECISION F6-WO7b-5 (ruling Q-F6-WO7b-D).** `std.pid`'s `coverage` is `{parameters: {}, specifications: []}`, no
`feed`: the manifest schema's `coverage.feed` is no longer required (described as absent only for a unit with no
material port). `zero_flow_coverage`: `SHEET_4_10["std.pid"] = ((), {}, "-")`, matched (11 of 11 rows; no other row
differs from §4.10), no generated case (`NO_FEED`), `OUT_OF_SCOPE` removed. Alternative: a `feed` enum value `none`.
Reversible by: the schema's `required` and the two generators' `NO_FEED` branches.
**DECISION F6-WO7b-6.** `coverage_matrix`: a unit without a material port is crossed with `mat-v1` only (no
connection definition applies; both definitions gave C2/C7 problems on `nTP-v1`); its admitted triples carry
`case: {status: no_material_case}` and are no miss. Admission is public: 12 new triples, `std.pid` x {composed.
coolprop-heos-v1, composed.iapws95-v1, composed.pr-c1-v1, composed.wilson-ig-v2, cubic.pr-v1} admitted (`built`);
{coolprop-heos-v1, iapws95-v1, pr-c1-v1, wilson-ig-v2} `built_as`, {pr-lib-v1, wilson-ig-v1} `internal`, syn001
`limitation`, all `capability_missing`; the 156 existing rows byte-equal. Alternative: leave pid out of the matrix.
**F6-WO7b1-PIN.** `compiler_sha256` 02afedcf -> b417e4ec (`tests/f6/test_structure_v2.py`), cause the WIP's
`units_v2/signals.py`, `compile.py`, `types.py` (port-ended signals, `WiringV2.kinds`); `F6_WO7B_MOVED` first in
`CERTIFICATE_MOVED`: F1 cold/replay e25dce5b -> 59ea58c9, F5D 3fc0b77a -> 43a28ffb, F4 de76bd51 unmoved. Count pilot
(`--fixture F1 F4 F5D --kinds cold replay --core 3`) at 97c38e33 and 8718492a: `counts_equal` PASS counts files=3
samples=4 (no mask needed); x_sha256, checks_sha256 equal on all four; F1 `solution-certificate.json` (525 leaves)
differs in `/model_version` alone, `solution-state.json` (52) equal. Other pins: registry b3c3d6be -> e0a1e3cb
(`std.pid`, `controller_regime`; PERF-2's reconstruction leaves both out, `F6_WO7B_REGISTERED`); message catalogue
db2aa74d -> 827e850a in two T07 fixtures (the `reason` argument).
**Gates (head 1def72c8 + fixture re-pin).** F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9
42/42; no case moved). pytest (tests/f6, w3 signals, structure_v2, surface suites, msg, package imports, F1
identity, perf2 reconstruct): 2828 passed, 36 skipped, 3 xfailed, 1 failed (the T07 fixture pin, then re-pinned: 52
passed). msg_catalogue check, registry --check, doc_pages, coverage_matrix, zero_flow_coverage, whole-tree ruff and
format: PASS; mypy clean on the 8 touched modules.
**DECISION F6-WO7b-7 (code health).** `codehealth diff --base 97c38e33`: debt 153.80 -> 160.90 over 8 files. Rises:
`std/pid.py` new at health 9.8 (debt 1.0, `Pid.__init__`'s 6 params); `units_v2/binding.py` 4.0 -> 8.0
(`signal_rows` cognitive 12 -> 18, `_unbuilt` 17 -> 18) and `units_v2/compile.py` 99.5 -> 101.6 (`compile_units`
cognitive 82 -> 84), both from the WIP 61d70ae6; `v2_compiled_run.py` did not rise. Not paid here: both are
`COMPILER_MODULES`, so a split would take another compiler re-pin and count proof. Paydown: F6-WO7b2, which re-pins
the compiler anyway: lift `signal_rows`' sink branch into a helper and `compile_units`' probe filter into
`_probed_signals`.
**F6-WO7b2 (2026-12-22, from 5df1a8fa; plan steps 3-4 and the F6-WO7b-7 paydown).** Commits fab3ea6a (coordinate,
row swap, start; checkpoints (i) and (ii) in one commit, the coordinate cannot run without the swap), 27f4d3da
(paydown), f72eb6b7 (re-pin), then this log. Built: `phase/contract.py`'s `controller_regime` (`CONTROLLER_REGIME`;
opens `_OPENS` = `tracking`; `_step` by `controller.step`; `_open_regimes` at every opening, last, marks the regime
visited and tells the problem `open_regime` only on a change; `_Run._controller_closure` after `_routing_closure`
through `_discrete_closure`, cause `controller_regime_changed(<instance>)`, a closed regime's flag
`near_threshold[<pid>] = (controller_regime,)` or `()`); `V2Problem.controller_reading`/`open_regime` through
`application/v2_controllers.Loops` (e = the declared `<pid>.pid` row's residual, so a sunk sp reads its signal; tau_pv,
tau_out the policy's tolerances of pv's and out's kinds) and `RegimeRow` `x[out] - limit`, id `<pid>.<regime>`, out's
kind, in place of `<pid>.pid`; `open_forms`' row bookkeeping lifted into `_apply_rows` over label and regime rows
(`_replaced`; residual, Jacobian and pattern read it; `settle`, `swapped_rows`, `mark_labelled` and the no-read rule
still read label rows only). Tests `tests/w3/test_w3_signals.py` (5 new; numbers below).
**DECISION F6-WO7b-8 (start).** A unit port's `<c>~s` (`std.pid`'s `out`) starts at its sink's declared value, a
specification's `<S>~p` or a unit parameter's `<U>~p[<name>]` (SI; `v2_controllers.sink_start`), so the sunk row holds
at the start and the unit downstream starts from the same value (`_start`'s `fixed`). Not clamped into [out_min,
out_max] (tracking opens regardless). Alternative: start the loop at sp (plan step 7's heater start). Reversible by:
`sink_start` and its call in `_signal_start`.
**DECISION F6-WO7b-9 (cycle).** A conversion into a visited regime (`controller.exhausted`) in a signature not yet used
(another coordinate moved since) ends the solve at `_restart_opening` as `decide`'s `ACTIVE_SET_CYCLING`, same message
grammar (`_cycling`); in a used signature `decide` itself ends it. Alternative: `decide` alone (the search can then run
past Q5.R9's three attempts). Reversible by: the two lines in `_restart_opening`.
**Finding Q-F6-WO7b-E (design lane; for the reviewer).** The closure's `MaterialModel.settle` replaces an XP point's
face by the flash's at x*, and nothing re-checks the rows after it. With the duty starting at its declared 0 W, S6
starts at S5's liquid T, the probe point `C1#xp` opens on that face and tracking converges on it to 515.15 K at
Q = 7.96 MW; after `settle` the state violates `C1#xform` by 6.2e6 (the contract says CONVERGED, the verifier fails
`residual.C1#xform`, value 6.2e6 against 1e5). The same at a saturated state below about 510 K (507.1 K at 13.8 MW:
6.4e6). The cases start the duty at 8 MW (vapour; Q 14.17 MW at sp). Default: plan step 7's heater start; whether the
contract should re-test the rows after `settle` is the design lane's. Also seen, not investigated: attempts that end
at S6's T = 535.156 K (sp 560 K, out_max 14.1 MW: LINE_SEARCH_FAILED; the wrong-sign start at 20 MW: STAGNATION).
**F6-WO7b2-PIN.** `compiler_sha256` b417e4ec -> 973c1959 (`tests/f6/test_structure_v2.py`), cause
`units_v2/compile.py`'s `_lowered_probes` (paydown); `F6_WO7B2_MOVED` first in `CERTIFICATE_MOVED`: F1 cold/replay
59ea58c9 -> 0f9cd36b, F5D 43a28ffb -> 2ba9b3b7, F4 de76bd51 unmoved. Count pilot (`--fixture F1 F4 F5D --kinds cold
replay --core 3`, `~/.cache/line07/f6wo7b2/{base,head}`) at 5df1a8fa and 27f4d3da: `counts_equal` PASS counts
files=3 samples=4 (no mask); x_sha256 and checks_sha256 equal on all four; F1 cold structural 021f3add -> 3d2057fb
(moved with the compiler). The certificate documents were not leaf-diffed this time.
**Catalogue.** `controller_regime_changed` (the cause, MSG-G2) gets a stub refusal entry (kind numerical, as
`routing_order_changed`); `docs-site/messages/refusals.md` regenerated; message catalogue sha 827e850a -> a5c59a48 in
the two T07 fixtures (`tests/fixtures/schemas/application_results/message_entry/`).
**Acceptance numbers.** (1) `test_wo7b2_a_reachable_setpoint_converges_tracking`: one attempt, `tracking`, T = 515.15
K = sp (|T - sp| = 0.0 <= 1e-9, the `P-1.pid` row's tolerance), Q = 14.167154 MW, every verifier check passes. (2)
`..._unreachable_setpoint_saturates_high` (sp 530 K, out_max 14.1 MW): [tracking, saturated_high], cause
`controller_regime_changed(P-1)`, out = 1.41e7 W exactly, T = 513.658 K; the run is CONVERGED, the verifier fails
`residual.P-1.pid` alone (16.34 K = e, step 5). (3) wrong-sign start (`_OPENS` patched, out_max 15 MW):
[saturated_high, tracking], converges at sp; never-closing reading: [tracking, saturated_high, saturated_low] then
`ACTIVE_SET_CYCLING`; `_restart_opening`'s cycle path by itself.
**Gates (code head f72eb6b7, battery in a detached worktree; catalogue fix after).** F0 PASS (M1 50/50, M2-M5 61/61,
M6 85/85, M7 52/52, M8 105/105, M9 42/42; no case moved; also at fab3ea6a). tests/f5 810 passed; tests/x08 42 passed;
tests/w3 324 passed, 2 failed; surface + msg + package imports + F1 identity 2779 passed, 1 failed (MSG-G2, fixed by
the catalogue entry: the msg, msg-docs and T07 application-result suites then 69 passed); tests/f6 752 passed, 6
failed. **The 8 remaining failures fail identically at 5df1a8fa** (F6-WO7b1's, not run there): f6
`test_admission_sides::test_the_verdict_rows_cover_the_v2_native_units`, `test_binding::test_validation_context_adds_the_v2_units`,
`test_coverage_ci::test_coverage_matrix_check_on_the_builtin_registry` and `::test_x10g_c13_class_counts_are_pinned`
(std.pid's registration and DECISION F6-WO7b-6's 12 triples), `test_modes_refused::test_mode_unsupported_is_catalogued`
(the `reason` argument), `test_vr2_reconciliation::test_rc10_every_compiled_point_id_carries_a_hash` (`KeyError:
'feed'`, DECISION F6-WO7b-5); w3 `test_w3_start_rules::test_cases_without_the_new_units_keep_their_start_digests`,
`test_w3s1_grammar::test_every_std_manifest_and_both_probes_are_valid`. msg_catalogue check, registry --check (99
descriptors), doc_pages --check, coverage_matrix --check (168 triples), whole-tree ruff and format: PASS; mypy clean on
the 5 touched modules. Codehealth `diff --base 97c38e33 --head f72eb6b7`: PASS, debt 174.20 -> 170.20 over 9 files;
binding.py 4.0, compile.py 98.5, v2_compiled_run.py 49.3 -> 45.3, contract.py 20.4 unchanged, v2_controllers.py 10.0.
**Next (resume here, row F6-WO7b steps 5-8):** 5 verifier (`_claimed`'s `controller_regime` chooses `<pid>.pid` or
`<pid>.<regime>` in `compiled_checks`, v2_certificate.py; `phase_admissibility.<pid>.controller_regime`; the
`controller_saturated` notice; new `verify/v2_controller.py`): acceptance 2's run then certifies (today
`residual.P-1.pid` fails, value 16.34 K = e); 6 Sheet-harness Q5.A11 cases (C = 3); 7 F6-WO7s-F1 heater start (would
remove the 8 MW start of the tests, Q-F6-WO7b-E); 8 dormant pv. First: the 8 tests F6-WO7b1 left failing (list above;
each is a stale expectation of std.pid's registration, coverage or `reason`, to be re-pinned with its cause).

## F6-WO7b3 (build lane, `opus-engineer`: the 8 tests F6-WO7b1 left failing), 2026-12-22 (base 4fbad62e)

| Test | Kind | Cause |
| --- | --- | --- |
| `test_admission_sides::test_the_verdict_rows_cover_the_v2_native_units` | stale | `std.pid` registered (F6-WO7b1): unit set, 13 -> 14 `std.*` units per method |
| `test_binding::test_validation_context_adds_the_v2_units` | stale | `std.pid` registered |
| `test_w3s1_grammar::test_every_std_manifest_and_both_probes_are_valid` | stale | `std.pid` registered: 13 -> 14 |
| `test_modes_refused::test_mode_unsupported_is_catalogued` | stale | ruling Q-F6-WO7b-C: args `(mode, reason)`; `reason` asserted optional, `mode` not |
| `test_coverage_ci::test_x10g_c13_class_counts_are_pinned` | stale | DECISION F6-WO7b-6's 12 rows (5, 0, 1, 4, 2); the 156 other rows' counts asserted apart, unchanged |
| `test_coverage_ci::test_coverage_matrix_check_on_the_builtin_registry` | stale | the test had its own miss rule; both now read `coverage_matrix.is_miss` |
| `test_vr2_reconciliation::test_rc10_every_compiled_point_id_carries_a_hash` | defect (harness) | built a case for `std.pid`, whose `coverage` has no `feed` |
| `test_w3_start_rules::test_cases_without_the_new_units_keep_their_start_digests` | defect (harness) | the same, in `scripts/w3/start_digests.py` |

**DECISION F6-WO7b-10.** One predicate, `coverage_matrix.no_material_case(unit)`, judged on the ports and not on the
absence of `coverage.feed`: since F6-WO7b-5 the schema no longer requires `feed`, so a unit with a material port that
forgot it would have passed as `no_material_case`. It is now a miss (`missing`, "coverage names no feed") in
`coverage_matrix` and a problem in `zero_flow_coverage`. `admitted_cases(registry)` yields the admitted rows that have
a case (used by `start_digests.py` and both tests). Alternative: keep `"feed" not in coverage`. Reversible by: the
predicate's body.
**Readers of `coverage["feed"]`.** `coverage_matrix.case_revision` (callers skip through `admitted_cases` or
`run_case`), `run_case` (guarded), `domain_problems` (safe for `std.pid` only because it has no ratio parameter; now
guarded), `zero_flow_coverage.generated_cases` (guarded), `start_digests.case_digest` (callers skip);
`coverage_matrix._not_meaningful` and `src/openflowsheet/registry/capability.py` use `.get`: safe.
`tests/f6/test_vr3_specification_check.py` filters by `SPECIFIED_UNITS`: safe. `src/` unchanged.
**Mutation controls.** `test_e_f6_4_a_deleted_bases_entry_fails_the_check` still fails the check on its misses; new
`test_f6_wo7b3_the_miss_rule_still_finds_a_real_miss`: a `missing` row and `std.valve` without its `feed` are misses.
**Identity.** Against 97c38e33 (before `std.pid`, its own tree): the start digests of all 56 admitted cases (x0, x,
status, refusals) and the point ids of all 56 are equal; `coverage-matrix.json` 156 rows equal plus `std.pid`'s 12.
No digest, matrix or evidence file changed from 4fbad62e.
**Gates (code head 3df4e495).** tests/f6 759 passed, 1 xfailed; tests/w3 326 passed, 1 xfailed; surface suites, msg,
package imports, F1 identity 2780 passed, 28 skipped, 3 xfailed; 0 failed in all. `coverage_matrix --check` (168
triples, 61 admitted, 56 VERIFIED), `zero_flow_coverage --check` (12 cases of 14 units), `registry_builtin --check`
(99), `doc_pages --check`, whole-tree ruff and format: PASS. F0 not run: `src/` unchanged.

## F6-WO7b4 (build lane, `opus-engineer`: verifier regime, heater start under a signal), 2026-12-22 (base af4d214a)

**Built.** `verify/v2_controller.py` (new; does not import `units_v2/controller.py`): `Controllers` reads each
`std.pid` from the evidence (pv, out and out's kind from `V2Evidence.signals`; sp and limits through
`UnitTerms.parameter`, a sunk one from x; sigma from the new `UnitTerms.choices["action"]`) and the run's claims
(`_claimed` now also hands `controller_regime`). A saturated claim's `out - limit` replaces `<pid>.pid` in place, as
`residual.<pid>.<regime>`, in check (1) and check (8)'s matrix, at out's kind (`_label_scales` carries the saturated
rows). `phase_admissibility.<pid>.controller_regime`: the violation of the claim's inequality at x (tracking
out_min <= out <= out_max at tau_out; saturated_high sigma e >= 0, saturated_low sigma e <= 0 at tau_pv; DECISION
F6-WO7b-1), near threshold within 10 tolerances of the edge (Q5.R9). Unknown, missing or doubled claim:
`controller_regime_unknown(<claims>)`, fails; a claim on no `std.pid`: `undeclared_coordinate`, fails. Notice
`controller_saturated(<instance>, <regime>)` on a CONVERGED saturated run (`v2_controllers.regime_notices`), evidence
only. Heater: `v2_controllers.setpoint_target`, `_duty_target`, `_heater_start`.
**DECISION F6-WO7b-11 (no check for the replaced row).** Under a saturated claim the certificate holds no
`residual.<pid>.pid` (e is judged by the regime check), as a routed row is replaced, not followed, by its opened form.
Alternative: keep it as `not_applicable`. Reversible by: `_replaced_checks`.
**DECISION F6-WO7b-12 (start; amends F6-WO7b-8).** A heater duty set by a controller whose `pv` probes that heater's
outlet T starts at the duty of T = sp, not at its declared value, and `out` starts at the start value of the variable
its specification sink targets, so the sunk row still holds at x0. Without such a controller the two values are equal
(the start honours a fixed duty). Not clamped into [out_min, out_max]. Alternative: F6-WO7b-8's declared value (F1
then stays FAILED). Reversible by: commit d6838ef9 alone.
**DECISION F6-WO7b-13 (the check's subject).** The regime check reads e = sp - pv itself, not the fresh compile's
declared row, so the two are independent readings. Alternative: the row's value. Reversible by: `_loops`.
**Not changed.** `settle`, the contract's re-check of rows (Q-F6-WO7b-E, the reviewer's). Seen again, not
investigated: attempts passing S6's T = 535.156 K fail (sp 560 K with out_max 14.1 MW: LINE_SEARCH_FAILED; sp 460 K
with out_min 14.1 MW: STAGNATION, in `saturated_low`); both runs are FAILED, none certified.
**Acceptance numbers.** (1) sp 530 K, out_max 14.1 MW: VERIFIED, [tracking, saturated_high], out = 14100000.0 W, T =
513.6583865422999 K, `residual.P-1.saturated_high` 0.0, notice present; reachable: VERIFIED, `tracking`. Also sp 300 K:
VERIFIED, `saturated_low`, out = 0.0 W. (2) `test_wo7b4_an_altered_claim_fails` (6 swaps),
`_a_missing_or_unknown_claim_fails` (3), `_a_claim_on_no_controller_fails`, `_a_saturated_claim_with_the_wrong_sign_
fails` (2; the regime check alone fails), `_the_verifier_does_not_trust_the_run_s_closure` (`closes` accepts all,
opened saturated_high at 15 MW: run CONVERGED, T - sp = 19.036 K, verifier FAILED by the regime check alone). (3)
F6-WO7s-F1's case, declared duty 0 W: VERIFIED, T = 515.15 K = sp, `residual.C1#xform` = 0.0 (was -6.2e6), Q =
14167154.253907189 W; no test starts the duty at 8 MW any more. (4) `test_wo7b4_a_loop_s_run_replays_equal`
(tracking, saturated_high): `MATCH`, certificate and state byte-equal.
**Pins.** Message catalogue sha a5c59a48 -> 2c43008a (two T07 fixtures; the notice entry and three stub refusals
`controller_regime_open`, `controller_regime_unknown`, `controller_tolerance_missing`). `compiler_sha256` unmoved (no
`COMPILER_MODULES` edit).
**Gates.** Wide run at 182e2185: tests/f6 758 passed, 1 failed:
`tests/f6/test_v2_certificate_forms.py::test_cf3_duty_into_a_dormant_inlet_fails_htr_energy`, this work order's defect
(`_swapped_check`'s return type, which the test's mutation patches), fixed in 72074d8d, the test unchanged. At 72074d8d:
tests/f6 759 passed, 1 xfailed; tests/w3 344 passed, 1 xfailed; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8
105/105, M9 42/42). At 182e2185 only (not rerun after the fix): tests/f5 810 passed, 1 skipped, 13 xfailed; tests/x08 42
passed; surface, msg, package imports, F1 identity 2780 passed, 28 skipped, 3 xfailed; msg_catalogue, registry (99),
doc_pages, coverage_matrix (168 triples, 56 VERIFIED) checks PASS. Mypy, whole-tree ruff and format PASS at the fix.
Codehealth `diff --base af4d214a --head 72074d8d`: PASS, debt 52.80 -> 52.80; v2_controller.py health 10.0,
v2_certificate.py 7.5, v2_compiled_run.py 45.3, v2_controllers.py 0.0 (each unchanged).
**Next (resume here, row F6-WO7b):** step 6, the Sheet-harness Q5.A11 cases at C = 3 (`tests/f6/sheet_method.py`: its
`UnitTerms` need `choices`, its `V2Evidence` `signals`, its `_label_scales` call the `saturated_rows`); step 8,
dormant pv.

## F6-WO7b (last part) (build lane, `opus-engineer`: Q5.A11's registered cases, dormant `pv`), 2026-12-22 (base b8b45106)

**Built.** Step 6: `Sheet.loop` (`tests/f6/sheet_method.py`, test-only) adds a `std.pid` with its two signals; the problem,
the compile and the evidence carry them (`choices`, `signals`, `saturated_rows`). `tests/f6/test_q5_a11.py`. Step 8:
`v2_controllers.Loops.dormant_reads`, called by `V2Problem._check_opening`.
**DECISION F6-WO7b-14 (what is refused).** A `pv` whose probe is `{derived}`, also when reached through `{signal: c}`
probe targets, is refused at any opening that finds the probe's XP point dormant: `inactive_phase_read(<c>#probe,
<c>#xp)` (the code's `phase` parameter holds the point, sheet §4.9). A `pv` on a `{variable}` target is not refused: an
amount or P is defined at n = 0. Alternative: refuse every `pv` on a dormant stream. Reversible by: commit e5ebfb6d.
**DECISION F6-WO7b-15 (start of the A11 cases).** One start for all: Q = 0 W, outlet amounts 0.5 mol/s, h_O = 0 J/kg,
T = sp; it holds no case's answer except (c)'s Q. Reversible by: `Case` in the test.
**FINDING F6-WO7s-F2 stands.** The rule does not cover a probe without a controller. Measured: S6 dormant, probed into
V-100's `T_8`: no refusal, LINEAR_SOLVE_FAILED (singular factor), certificate FAILED.
**Acceptance numbers** (differences from the closed form; bounds 1.01e-3 W, 3.4e-6 K), each VERIFIED:

| case | regimes | dQ (W) | dT (K) | also |
| --- | --- | --- | --- | --- |
| (a) | tracking | 4.547e-12 | 0 | no notice |
| (b) | tracking, saturated_high | 0 | -5.684e-14 | `controller_saturated` |
| (c) | tracking, saturated_high, saturated_low | 0 | -5.684e-14 | `controller_saturated` |
| (d) | tracking | 4.547e-12 | 0 | `near_threshold` |

Mutations: sigma flipped closes (b) at `saturated_low`, (c) at `saturated_high`; `closes` accepting all leaves (b) at
`tracking`, Q = 6000.000000000005 W. The verifier's regime check alone fails all three.
**Gates, all at e5ebfb6d** (this section is the only later change). Wide run, 214 files: 4777 passed, 37 skipped, 18
xfailed, 0 failed; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). msg_catalogue, registry
(99), doc_pages, coverage_matrix (168 triples, 56 VERIFIED), mypy on the two touched modules, whole-tree ruff and format:
PASS. No pin moved. Codehealth `diff --base b8b45106`: PASS, 2 touched files, debt 45.30 -> 45.30.
**Next.** F6-WO7b is complete; F6-WO7c starts from this head (the energy part, "Left for F6-WO7c" in section F6-WO7s).

## F6-WO7c (build lane, `opus-engineer`: ADR 0065 D10, the energy connection), 2026-12-22 (base 064bb3bd)

Ruling: L07-SPEC1 S1 (`docs/derivations/L07-SPEC1-rulings.md` on `main`; the values
`docs/derivations/scripts/l07_spec1_reference.json`, copied here). Tests: `tests/f6/test_energy_sigma.py` (S1.1,
S1.2), `tests/f6/test_energy_connections.py` (S1.3 to S1.10, items 2 and 4).

**Built.** `units_v2/energy.py`: `sigma(end, direction)`, the one function (S1-R2), called once, by
`units_v2.binding.energy_connections`; everything else reads the resolved ends. A unit's code is unchanged and knows
no connection: it declares and contributes with the port unconnected, `connected` has its rows read the port variable
as `+<c>~Q` or its IEEE negation, and `compile_units` adds `<c>~Q` / `<c>~W` once. D3's declaration is the one
`std`'s `declaration` gives with the port bound (no owned variable). Re-seeds (`units_v2/reactivation.py`) and starts
use the same readings. `verify/v2_energy.py` reads the connections as written: the `from` unit's D4.1 input is minus
the variable, the `to` unit's plus it, no port direction and no import of `sigma`.

**DECISION F6-WO7c-1 (the units are not edited).** The energy ports are rewritten by the compiler, not in `std/*`: no
`builtin-sha256` moves and an outlet energy port needs no unit code. Alternative: each unit reads its wiring.
**DECISION F6-WO7c-2 (two ends on one energy port).** Neither F2 nor the route checked multiplicity; two connections
on one port would have silently kept the last. `admit` refuses `port_multiplicity_unsupported(<c>, <port>)`, a code
the catalogue has, also for a connection from a port to itself. Material ports are not touched.
**DECISION F6-WO7c-3 (start order).** `application/v2_start_order.py`: a unit whose connection has no start value yet,
and no derived specification of its own, starts after its partner; if none can give it, at 0. Without an energy
connection the sweep is the old one, unit by unit. Not numerics of the solve: x0 only.
**DECISION F6-WO7c-4 (structure sources).** An energy port's declaration entry carries no definition SHA (`null`, as a
signal's). The ends enter `model_version` through the configuration, which keeps the wiring.
**DECISION F6-WO7c-5 (verifier's `check_specification`).** The split F6-WO7s left: `_target` resolves the target and
its tolerance. `{energy: c}` reads `<c>~Q` (declared kind `heat_rate`) or `<c>~W` (`power`).
**DECISION F6-WO7c-6 (replay).** The sheet method is no registered method, so HD-a itself has no servable bundle. Its
rerun's certificate and state are equal bytes; the bundle replay is HD-a's topology and T specification on
`composed.wilson-ig-v2` (the coverage matrix's heater case twice).
**DECISION F6-WO7c-7 (`tests/test_f8_fr1.py`).** Its `signal`, `probe` and `parameter` rows failed at the base
(064bb3bd: 3 failed, 22 passed; stale since F6-WO7s, outside its gate list). Moved to `HONOURED` with `energy`.

**Numbers (sheet method, route's own start, every solve 1 attempt).** HD-a `Q1~Q` 5999.999999999985 W, T(O2) 320.0 K,
balance 1.5e-11 W; HD-a-rev -5999.999999999985 W, same states; CR-1 119999.99999999997 W, T(O2) 399.99999999999994 K,
balance 0.0, reversed the negative; SP-1 +-6000.0 W, T(O2) 320.00000000000006 K; PR-1 `C1~s` 6000.0 W, T(O3)
320.00000000000006 K, negated probe 279.99999999999994 K. By-port reading planted in `sigma` (solver and fresh
compile): CONVERGED, T(O2) 280.00000000000006 K, sum -11999.999999999942 W, certificate `FAILED` by `energy_balance`,
no `residual.*` row fails. S1.4: `Q1~Q` entries of `htr_energy` -1.0 (E-101), +1.0 (E-102), swapped when reversed;
`W1~W` on turbine and compressor bitwise sigma times the unconnected `mch_energy` and `mch_work` entries.
**A dormant side.** Receiver without flow, donor giving 6000 W: `SPECIFICATION_CONFLICT`,
`zero_flow_conflict(E-102.htr_energy)`, certificate FAILED. The same with `{energy: Q1}` = 0: VERIFIED. Donor without
flow: its T specification does not apply (sheet C5), `Q1~Q` = 0, VERIFIED, the receiver passes its feed.
**S1.8 (a).** Every solve of `test_std_heater.py`, `test_std_heater_modes.py` and the coverage matrix's five
`std.heater` cases dumped (outcome, x in hex) at 064bb3bd and 3d20ae84: files equal byte for byte.
**S1.11.** F0 at 4699a11b (validation change alone): PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9
42/42.

**F6-WO7c-PIN.** `compiler_sha256` 973c1959 -> 53a88e26 (`tests/f6/test_structure_v2.py`), cause `units_v2/energy.py`
in `COMPILER_MODULES` and `units_v2/compile.py`; `F6_WO7C_MOVED` first in `CERTIFICATE_MOVED`: F1 cold/replay 0f9cd36b
-> 81148196, F5D 2ba9b3b7 -> 65ac5d73, F4 de76bd51 unmoved. Count pilot (`--fixture F1 F4 F5D --kinds cold replay
--core 3`) at 064bb3bd and 87173a8d: `counts_equal` PASS counts files=3 samples=4; x_sha256 and checks_sha256 equal on
all four. No `builtin-sha256` moved.

**Tests that pinned `construct_unavailable(energy:...)`, moved.** `test_f8_v2_public.py` (`S8_PATHS["work"]`: now
`port_unsupported(sink, work)`; the joined-refusals sample's string), `test_f8_fr1.py` (`REFUSED["energy"]`),
`test_f2_amendment9.py::test_rows_8_9_...`, `f6/test_binding.py::test_the_constructs_not_built_are_refused_typed`,
`f6/test_specifications.py::test_r4_forms_not_lowered_yet_are_refused_at_admission`,
`f6/test_cycle_start.py::test_c12_a_hint_on_an_energy_connection_is_unassigned`,
`w3/test_w3_signals.py::test_5_...`, `f6/test_vr3_specification_check.py::test_sc6_...` (the verifier's `form` row).

**FINDING F6-WO7c-F1.** S1.10's control plants a negated `<c>#probe` row in the compiler, so in the verifier's fresh
compile too: E-103 leaves at 280 K and the certificate is `VERIFIED`. The verifier has no reading of its own of a
probe (since F6-WO7s, for every probe target); the test catches it by the state alone. Not changed here: for the F6
reviewer.

**Codehealth (LINE07-CH-1).** `diff --base 064bb3bd --head 3d20ae84`: PASS, 11 touched files, debt 438.40 -> 420.20.
Rises: `v2_compiled_run.py` 45.3 -> 45.4 (`run_v2_compiled` hands the verifier one more argument),
`v2_start_order.py` new at 2.0 (six parameters on each of its two functions: it takes the start's state piecewise so
that it need not import the route). Arch violations 102 -> 102.

**Gates at 3d20ae84.** Wide run `f6wo7c-wide` (item 5's list with `test_f8_fr1`, `test_f8_v2_public`,
`test_f8_v2_route`): PASS, 242 files, 5651 passed, 37 skipped, 18 xfailed, 1 deselected, no failure; F0 PASS (M1
50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). `msg_catalogue check`, `registry_builtin --check`,
`doc_pages --check`, `coverage_matrix --check` (168 triples, 61 admitted, 56 VERIFIED) clean; mypy (11 files) and
whole-tree ruff clean.

**Where this WO stopped: done**, but for S1.7's `heat_direction` clause. F6-WO7d starts from: `_Topology.energies`
(resolved ends), `V2Evidence.energies` and `_Verifier.heats` (D4.1 heats by unit), `heat_ports` empty in
`std/__init__.py`, CR-1's registered value -130 K.

## F6-WO3b (build lane, `opus-engineer`: L07-SPEC1 §6, EX.1 to EX.5, `expression_kind_mismatch`), 2026-12-22 (base b8b45106)

Brief `docs/briefs/LINE07-F6-WO3b.md`. Built at afa2a4e0: `expressions/dimensions.py` refuses `temperature +
temperature` and `temperature_difference - temperature` (`_UNDEFINED`) as `expression_kind_mismatch(<pointer>,
temperature_difference, temperature)` at the right operand; `neg(temperature)` has no kind. Closes the kind question of
DECISION F6-WO3-3 (EX-R2); its other half, a unit on a constant, stays refused (EX-R1).
**DECISION F6-WO3b-1 (an explicit pair set).** The two operations are listed in `_UNDEFINED`, not derived from
`units.combine_kinds` raising, which also raises on distinct kinds of equal dimension (`heat_rate + power`, admitted by
EX-R2). Alternative: a typed error in `combine_kinds`. Reversible in `dimensions.py` alone.
**DECISION F6-WO3b-2 (a kind lost stays lost).** Once a running kind is `None`, a later `temperature` operand passes:
`T1 + neg(T2) + T3` is admitted, as EX-R2 names a pair of known kinds only. Alternative: none in EX-R2.
**Pin moved (one).** Message catalogue sha 2c43008a -> bbc2a27c in the two T07 `message_entry` fixtures, cause: the one
new refusal (`refusals.yaml` 291 -> 292 entries, the 291 equal). `schemas/expression.schema.json` is not edited.
**Gates.** `tests/f6/test_expressions.py` 57 passed; with the refusal removed the three `test_ex1_undefined_*` cases
fail and the other 54 pass. The three fixtures' `document_sha256` are pinned at their base values (EX.3). Wide run at
afa2a4e0: 5499 passed, 37 skipped, 18 xfailed, 1 deselected, 0 failed; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7
52/52, M8 105/105, M9 42/42). msg_catalogue, registry (99), doc_pages, coverage_matrix (168 triples) checks clean; mypy
on `src/openflowsheet/expressions`, whole-tree ruff and format clean. Codehealth `--base b8b45106 --head afa2a4e0`:
DIFF PASS, 3 touched files, debt 0.00 -> 0.00, 0 failures.

## F6-WO7d (build lane, `opus-engineer`: ADR 0065 D11, `heat_ports`, `heat_direction`, `heat_curve`), 2026-12-22 (base f5a20438)

Tests: `tests/f6/test_heat_direction.py`; admission in `tests/f6/test_manifest_v2.py` (four new invalid fixtures).

**Built.** `heat_ports` of `std.heater` and `std.conversion_reactor` (inlet to outlet), `std.flash` and `std.decanter`
(inlet to the point `drum`, since their outlets are routed). `units_v2/manifest.py` admits the member: an energy port, once; a
declared side; `from` `inlet` or a point of the side, `to` `outlet` or a point of the side; `heat_curve` names a
`heat_ports` entry. `verify/v2_heat.py`: `heat_direction.<connection>`, category `bounds_and_domain`, after the
`stream_point` rows; Q by `v2_energy.connection_flow`, T from check (6)'s derived streams and the bound claims' points.
`application/v2_heat_curve.py`: `heat_curves(run)`, on request; in no artifact, certificate or digest.

**DECISION F6-WO7d-1 (no row).** A `heat-v1` connection with an end that has no `heat_ports` entry for its port, and
every `work-v1` connection, have no `heat_direction` row: D11 defines the check on two intervals and gives no word for
their absence. Alternative: `not_applicable` with a new word.
**DECISION F6-WO7d-2 (component separator).** `std.component_separator` has no `heat_ports`: its duty is the net of a
condenser and a reboiler whose split is not modelled, so no one interval belongs to it. A connection there has no row.
Alternative: inlet to both outlets.
**DECISION F6-WO7d-3 (order and several streams).** `zero_flow` is read before |Q| <= tau_Q (Q5.A12 (e) has Q = 0). An end
of several streams (the reactor's inlet) takes its flowing ones, and is dormant when all are. Reasons are spelled as
Q5.A12 has them, lower case (`zero_flow`), where the older rows say `ZERO_FLOW`.
**DECISION F6-WO7d-4 (no temperature).** A flowing end whose `stream_point` or claim did not pass makes the row
`unsupported`; that run is not `VERIFIED` anyway.
**DECISION F6-WO7d-5 (tolerances).** tau_hd = 1e-6 K and tau_Q = 1.01e-3 W are `KIND_TOLERANCE`'s, as the exchanger's
cross check reads them, not the solve policy's a + r s.
**DECISION F6-WO7d-6 (which curves).** `heat_curve` (21 points) on `std.heater` and `std.flash`. Not on `std.decanter`
(no VLLE curve was tested) nor `std.conversion_reactor` (composition changes along the side, so "PH points between
`from` and `to`" does not say which). Only a `VERIFIED` run has curves (ADR 0068, rule C5); a dormant side has none.
**DECISION F6-WO7d-7 (a valid fixture corrected).** `fixtures/manifest-v2/valid/exchanger-two-sides.json` named the
material port `hot_in` in `heat_ports`. D11 says "that energy port" and the exchanger has none: the member is now `[]`.
Alternative: admit material ports there.

**Numbers (sheet method).** Q5.A12: (a) -40.0 K `pass`; (b) 20.0 K `fail`, the only failing row, certificate `FAILED`;
(c) 0.0 K `pass`; (d) `not_applicable(no_heat_flow)`; (e) `not_applicable(zero_flow)`; (f) 20.0 K `fail`; none flagged.
Mutation |Q| for Q: (f) reads -40.0 K `pass`, `VERIFIED`; (b) does not see it. CR-1 forward and reversed: -130.0 K, `pass`,
not flagged, `VERIFIED`. Curves against the `decimal` closed forms (inverted by bisection), max |T - closed| 5.7e-14 K
on HD-a, CR-1 (16 of 21 points between bubble and dew point) and a flash; last Q 5999.999999999984 W (HD-a receiver) and
119999.99999999997 W (CR-1 reboiler).

**F6-WO7d-PIN.** Cause for all: D11's manifest members and their admission. `registry_sha256` e0a1e3cb -> a77781c4, table
`std` 56f1c86e -> 67a75269 (`std/__init__.py`, four units). `compiler_sha256` 53a88e26 -> cd38a253
(`units_v2/manifest.py`). `F6_WO7D_MOVED`: F1 cold/replay 81148196 -> 35dceaf0, F5D 65ac5d73 -> 9fe9d3f0, F4 unmoved. Count
runs (`--fixture F1 F4 F5D --kinds cold replay --core 3`) at f5a20438 and e6f09c12: `counts_equal --moved` (the certificate digests and
`structural_sha256`) PASS counts files=3 samples=4; x_sha256 and checks_sha256 equal on all four samples. The P0 registry reconstruction
(`test_perf2_reconstruct.py`) restores three payloads and eleven `std.*` sources, asserted load-bearing.

**Codehealth (LINE07-CH-1).** `diff --base f5a20438 --head 6e9fbe3c`: PASS, 13 touched files, debt 68.90 -> 68.90, no rise.

**DECISION F6-WO7d-8 (X08.A20's byte guard on `std/flash.py`).** The registration has `std.flash`'s manifest
byte-unchanged by X08-WO2; this order gives it D11's members. The registered hash 19c05bf2 stays: the test removes exactly
the four D11 lines (each asserted present once) and hashes the rest. Alternative: re-pin to ff8e7b4a, which guards less.
For the F6 reviewer: a registered assertion's test was edited.

**Gates.** Wide run `f6wo7d-wide` at 596f52da: 250 files, 5912 passed, 1 failed, 37 skipped, 18 xfailed, 1 deselected; F0
PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). The failure, caused here (the base's file has the
pinned hash): `tests/f6/test_std_decanter.py::test_x08_a20_flash_and_sheet_byte_unchanged[src/openflowsheet/std/flash.py]`,
closed by DECISION F6-WO7d-8 and rerun with its file and `test_heat_direction.py`; the wide run was not repeated, as only
that test and this log changed after it. A first launch was killed in the slot queue (code 147) and ran no test.
`msg_catalogue check`, `registry_builtin --check`, `doc_pages --check`, `coverage_matrix --check`, mypy on the 14 touched
`src` modules, whole-tree ruff check and format: clean.

## F6-WO7e (build lane, `opus-engineer`: the verifier's own reading of a probe, FINDING F6-WO7c-F1), 2026-12-22 (base f5a20438)

**Built.** `verify/v2_signal.py` (new): one row `signal.<c>` per signal connection from a probe, in document order after
the `specification.<S>` rows: x[`<c>~s`] minus the verifier's own value of the target as the revision writes it.
`{variable}`, `{signal}`, `{energy}` read `x`; `{derived: X, stream: S}` is an unrestricted flash at S's (n, ĥ, P) in
`x`, at a point the verifier registers on a material model of its own (`stream_point.rediscovered`). Neither
`units_v2/signals.py`, the compiler nor `phase/` is imported for it. FINDING F6-WO7c-F1 is closed.

**DECISION F6-WO7e-1 (the row).** Neither ADR 0065 D10 nor ADR 0062 D9 names a check family or tolerance for a probe.
Row `signal.<c>`, category `specification` (a statement of the revision, judged as declared; no new category, so no
schema change), subject `<c>~s`, at the policy's tolerance of the signal's kind, read from `row_tolerance` of `<c>#probe`
as `v2_controller` does. Reversible by: `v2_signal._check`.
**DECISION F6-WO7e-2 (a flash, not the inherited stream state).** A derived target is flashed at S's own inputs, not read
from check (6)'s inherited state, which carries the producer's T: std.flash at 350 K, probe of T on its vapour outlet:
the inherited T and the flash used without the next decision both leave -1.944e-11 K. One flash per derived probe; none in
a run without one. Alternative: `stream_points`, no flash, but a claim of the run. Reversible by: `v2_signal._derived`.
**DECISION F6-WO7e-3 (the solver's remainder).** The solver closes `<c>#xform` to 1e-6 W, about 1e-8 K at 1 mol/s, above
the 1e-9 K tolerance, so a sound run could fail. As in `specification_check` (VR §9 Q2) r / J is taken out at first order,
from the fresh compile's residual and Jacobian, and only for |r| within the row's own tolerance (above it the residual row
fails). In the case above the row's value becomes 2.0e-15 K. Limitation: a compiler fault in J is seen here only through
this bounded r. Alternative: no correction. Reversible by: `Solved.remainder`.
**DECISION F6-WO7e-4 (refusals).** A target or signal not in `x`, a form not lowered, a missing tolerance and a refused
flash are `unsupported` (`signal_target_absent`, `signal_form_unsupported`, `signal_tolerance_missing`,
`signal_probe_refused`), never a pass. A derived probe of a dormant stream is `unsupported(signal_probe_dormant(<c>))`, not
`not_applicable`: T does not exist there. FINDING F6-WO7s-F2's case stays FAILED.

**ADR sentence owed (D10, after its first paragraph).** "The verifier reads each probe itself: for every signal connection
whose source is a probe, a required row `signal.<c>` (category `specification`) compares x[`<c>~s`] with the target as the
revision writes it, a derived target by the verifier's own flash of the stream at `x` (less the X-form row's remainder at
first order), at the policy's residual tolerance of the signal's quantity kind; a probe it cannot read, a derived quantity
of a dormant stream included, is `unsupported`."

**Planted faults** (in the compiler, so in the fresh compile too). Each run CONVERGED, certificate FAILED, `signal.C1` the
only row that fails; without the fault VERIFIED:

| form | fault | `signal.C1` | tolerance |
| --- | --- | --- | --- |
| `{energy}` (PR-1) | sign | -12000.0 W | 1e-6 |
| `{variable}` | n[VC] of S7 for n[EDC] | 67.19886962962963 mol/s | 1e-9 |
| `{derived}` | T of S7 for T of S6 | 258.0000000000001 K | 1e-9 |
| `{signal}` | factor 1/2 | -67.19886962962963 mol/s | 1e-9 |

**Existing runs.** `test_w3_signals`, `test_energy_connections`, `test_q5_a11`, `test_controller_regime` at base and head:
71 certificates; without the `signal.*` rows the checks of all 71 are equal; the one status that moved is the planted
negated probe (VERIFIED -> FAILED); the 23 without a probe are equal whole. E-101 (`heater_revision`, no signal):
certificate document 15553 bytes, sha256 219b987e at both.

**FINDING F6-WO7e-F1 (not in scope).** Two failures of signal runs, both also at base code: a probe of `vapor_fraction` on a
stream at β = 1 starts its X input at 0.0 (F6-WO7s-4) and stays there (`residual.C1#xform` 2.8e6 W, FAILED); a drum in T
mode at 340 K sinking its vapour's T into a second drum raises `numpy.linalg.LinAlgError: Eigenvalues did not converge`
from the run, untyped.

**Gates.** Wide run `f6wo7e-wide` at 74a9af6f (the final `src/`), 249 files: 5903 passed, 1 failed, 37 skipped, 18
xfailed, 1 deselected; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). The failure,
`tests/w3/test_w3_signals.py::test_wo7b4_the_verifier_does_not_trust_the_run_s_closure`, was this work order's own test
edit (the dormant-probe assertion inserted in a second test too), not inherited; removed in e453b1ca, a test-only commit, and
the file rerun there: 49 passed. The wide run was not repeated. msg_catalogue, registry (99), doc_pages, coverage_matrix
(168 triples, 56 VERIFIED) clean at e453b1ca; mypy on the three touched
modules, whole-tree ruff and format clean. No pin moved. Codehealth `--base f5a20438`: PASS, 3 touched files, debt 11.50
-> 11.50.

## F6-WO8 (build lane, `opus-engineer`: templates and flattening, ADR 0065 D13, E-F6-11), 2026-12-22 (base b8b45106)

**Built.** `units_v2/templates.py`: `flatten(document, read, root)`, pure, recursive, with every D13 refusal.
`application/v2_templates.py`: `stored_revision` (the project's v2 revision of a `content_hash`, recomputed) and
`flattened`, which `v2_admission`, `run_v2_compiled` and `_v2_references` call; the reader travels with the record
stack (`StoreStack.revisions`, set by `jobs.runner.record_stack`), so a reproduce's rerun has it too. The v2 schema
closes `instances[].template` to the registered shape. The run compiles the flattened document; `revision.json` in the
bundle is the authored one. New codes `template_unavailable(revision)`, `template_cycle(revision)`,
`template_port_unknown(instance, port)` (catalogue stubs).
**DECISION F6-WO8-1 (compiler self-hash moves; for the reviewer).** `VariableId` was built with the whole id as one owner
part in `material/layout.py` (connection ids) and `units_v2/compile.py` (specification ids), so a flattened id
`<outer>/<inner>` raised `ValueError`. Both are `COMPILER_MODULES`: D13's ids cannot be compiled without an edit there,
and any edit moves `compiler_sha256` and with it every v2-compiled `model_version` (ADR 0065 D3, risk 4). So the brief's
"`model_version` unchanged" holds for v1-compiled problems and, for v2-compiled ones, for all structure sources but the
`compiler` row (`test_a_revision_without_a_template_keeps_its_identity` recomputes the base's FB-04 `model_version`
071a7d20 with the base's compiler row). `compile_units` takes the `template` sources in the same move. Alternative: no
prefix on specification ids plus a layout subclass outside the compiler; two instances of one template then collide.
Reversible by: commits 1c72e16a and its paydown.
The connection's path is data, not parsed there: `ConnectionInput.owner` and `ConnectionLayout.owner`, set by
`revision_v2.parse` and `run.solution_state` (E-F2-6: `material/layout.py` splits no string).
**DECISION F6-WO8-2 (`model` of a template instance).** D11 requires `model`; D13 gives it no meaning. Its id must be
`template`, else `model_unsupported(<instance>, <model>)`: a template instance that also names a unit would be ignored
silently. Not in the schema, so the registered slot shape is as registered. Alternative: ignore `model`. Reversible by:
one check in `_Flattener.template`.
**DECISION F6-WO8-3 (document-wide members).** D13 is silent on a template whose `convention`, `component_set`,
`materials`, `reaction_sets` or default method set differs from the outer revision's. Refused
`construct_unavailable(template_<member>:<instance>, design-lane)`; its definitions and reaction sets may be a subset of
the outer's, by id and body. No merging rule is invented. A template's `sections`: `section:<namespace>`, F6.
**DECISION F6-WO8-4 (codes D13 does not name).** Depth above 8: `construct_unavailable(template_depth:<instance>,
design-lane)`; a parameter not exposed: `parameter_unsupported(<instance>, <parameter>)`; an outer target on a flattened
id: `specification_target_unknown(<S>)` (F2's); a connection end on one: `schema_invalid` (no authored id holds `/`).
Alternative: new codes. An unavailable, cyclic or too deep template ends the flattening; the others are all reported.
**DECISION F6-WO8-5 (`sources`).** One `template` row per template instance, nested ones included, `(<instance path>,
<content_hash>)`; not one per inner unit instance (`unit` rows have those). Alternative: a row per flattened unit.
**DECISION F6-WO8-6 (order).** Inner instances take their template instance's place; inner connections and
specifications follow the outer ones. Ids do not depend on it; column order does, as for any revision.
**DECISION F6-WO8-7 (no lowering).** A revision with templates never lowers to v1: its ids are not v1 ids.
**DECISION F6-WO8-8 (layer entry).** `openflowsheet.units_v2.templates` is listed in `repo-layers` above
`material`, as `adapter_v1` was; `units_v2` has no layer of its own yet (F8 CI1-1).
**DECISION F6-WO8-9 (health).** `units_v2/compile.py` debt 98.5 -> 99.5: the `templates` argument and its source row
(a frozen interface's one new input). Paydown: the compile.py split (F6-WO7b-7's item).
**Limits.** A bundle embeds no template: a replay where the store lacks it is `inspected`,
`rerun_unsupported(template_unavailable(<hash>))`. `check_admission` on a draft with templates has no store, so it
answers `template_unavailable`. An outer specification cannot target an inner variable: the shape exposes ports and
parameters only.
**Identity.** FB-04 through a two-level template against the same document flat: x, residuals, point inputs, property
evaluations and state equal bitwise; the certificates differ in `model_version` only, `structure_sources` in the two
`template` rows; the revision hash and id differ. One-off sweep (not a test): all 56 admitted coverage cases wrapped in
a template: 56 VERIFIED, x equal bitwise, ids equal but for the prefix, 0 differences.
**Pins.** `compiler_sha256` 973c1959 -> f530ce11 (F6-WO8-1); PERF-2 certificates F1 0f9cd36b -> 47a6b4d2, F5D 2ba9b3b7 ->
666315a4 (`model_version` only: x_sha256, checks_sha256 and counts equal on all four samples); message catalogue
2c43008a -> 5dc10e8e (three stubs; two T07 fixtures).
**Gates.** The one wide run, at 2ff31432: 6206 passed, 37 skipped, 18 xfailed, 6 failed, F0 PASS. Three were stale at the
base (`tests/test_f8_fr1.py::test_f2_parity_admit_refuses_each_refused_kind[parameter|probe|signal]`, fixed on
wp/F6-WO7 by 7e212ab4). Three were this work order's: E-F2-6 `[layout.py]` (code changed: the owner path above) and two
pins of the preview slot, `tests/f6/test_binding.py::test_the_constructs_not_built_are_refused_typed` (now
`template_unavailable(<hash>)`) and `tests/test_f2_lowering.py::test_refused_instance_preview_field[template]` (the slot
now has the closed shape; the refusal is unchanged). No second wide run: after the fix the touched files, `tests/test_f2_*.py`
and F0 were rerun.

## F6-WO8b (build lane, `opus-engineer`: the scaling measurement, E-F6-15), 2026-12-22 (base acb1a0a2)

**Verdict: E-F6-15 is a MISS.** Compile: slope 0.528, within 1.3. Time per Newton iteration: no slope exists on the code
as it is, because N = 20 did not end in 30 min; with the blocking call replaced (a diagnostic, not the criterion) the
slope is 1.384, and N = 100 does not converge.
**Built.** `scripts/f6_scaling.py` (column, clocks, JSON, summary line) and `tests/f6/test_scaling_column.py` (5 and 10
stages: one template, ids, squareness, flat twin; the 5-stage solution bitwise). No change under `src/`. The data:
`benchmarks/f6/scaling/diagnostic.json` and `probe.json` (one process, BLAS threads 1, 1-min load 8 to 15).
**DECISION F6-WO8b-1 (the case).** An adiabatic counter-current absorber: gas below stage N, liquid (EDC) above stage 1,
`cubic.pr-v1`, k_ij = 0, ten components of the registered profiles `l01` (N2, CH4, CO2, C2H6, C3H8) and `w3` (C2H4, HCl,
Cl2, VC, EDC). One template revision (`std.mixer` -> `std.flash`, duty 0, `pressure_drop` exposed, 200 Pa), N instances
of the registered slot shape, unchanged. The rising vapours are the tears, each hinted with the gas feed's state. ADR
0065 fixes none of this. Alternative: another mixture or start. The start was not tuned after the N = 100 result.
**DECISION F6-WO8b-2 (the clock).** CPU time. Compile: the run's begin to its start, flatten included. Iteration: all of
`solve_newton` over its accepted iterations, so rejected line-search trials count. The certificate runs in the first
repeat only (it is in neither quantity). Alternative: time per residual evaluation, which would hide the N = 100 miss.
**FINDING F6-WO8b-F1 (blocks every larger flowsheet of this kind).** `numerics/linear.py:121` calls scipy 1.15.3's
`structural_rank` before each factorization. On this column's Jacobian it takes 0.018, 0.53 and 17.2 s at N = 8, 10 and
12: about 5.5-fold per stage, exponential. SuperLU itself takes 0.7 ms at N = 10. `maximum_bipartite_matching` and
`min_weight_full_bipartite_matching` are as slow; the transpose only delays it (1.3 s at N = 12).
**DECISION F6-WO8b-3 (not fixed here).** The brief allows a fix of a plain O(N^2) loop only; this is an exponential
library call in the solver's core, so it is reported. `--rank-check matching` replaces it in the script's process by
`graph.matching`'s augmenting paths. Proposed fix: the same in `factorize`, made iterative. Only the integer is used, so
no value should move: the two ranks were equal on 412 matrices (12 Jacobians, 400 random, 280 of them deficient). F0
and a bitwise run must confirm it.
**Series** (diagnostic, median of 3, CPU s; compile does not reach the replaced call):

| N | variables | nonzeros | flatten | compile | iteration | residual | Jacobian | linear | iterations / evaluations | outcome |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 406 | 3940 | 0.0128 | 0.729 | 2.82 | 2.80 | 0.011 | 0.003 | 4 / 5 | CONVERGED, VERIFIED |
| 20 | 786 | 7830 | 0.0238 | 0.943 | 5.58 | 5.54 | 0.020 | 0.007 | 5 / 6 | CONVERGED, VERIFIED |
| 40 | 1546 | 15610 | 0.0484 | 1.30 | 11.1 | 11.0 | 0.044 | 0.022 | 5 / 6 | CONVERGED, VERIFIED |
| 70 | 2686 | 27280 | 0.0808 | 1.89 | 20.0 | 19.8 | 0.084 | 0.059 | 6 / 7 | CONVERGED, VERIFIED |
| 100 | 3826 | 38950 | 0.114 | 2.48 | 101.1 | 100.8 | 0.135 | 0.135 | 6 / 23 | STAGNATION, FAILED |

Slopes: compile 0.528 (a fixed part of about 0.5 s flattens it; 0.70 over N = 40 to 100), flatten 0.956, iteration
1.384 (1.005 over N = 10 to 70, information only), Jacobian 1.10, linear 1.70. As-is, N = 10: compile 0.727, iteration
3.43, of which linear 0.532; CONVERGED, VERIFIED.
**N = 100.** The jump is in evaluations, not in the cost of one (26 s against 17 s at N = 70). The trace: the first trial
step is alpha 0.058, later ones 0.002 to 0.0002, the merit falls 6.99 to 6.987 in five steps, and the largest rows are
the drums' `fls_h_vapor`, 3e10 times their tolerance at the start and at the end. So the cold start is far off and the
step is cut; it is no rounding floor. Not diagnosed further: start or globalization, a design-lane question.
Of `solve_newton` at N = 100 (profile, 769 s) 87 % is the stability test of the screened residual
(`phase/stability.py` `tangent_plane`, 2200 calls of 13 trials) and 89 % is `methods/cubic_pr.py` `evaluate` (229747
calls, 3 ms each, interpreted); both are linear in N per evaluation. Outside the criterion at N = 100: start 218 s,
certificate 210 s.
**The 1e4-variable probe is not buildable.** `std` has no rate-based stage: missing are a unit with interphase mass and
heat transfer rows, a transfer-coefficient or diffusivity source, and points along a stage. Nearest case: the same
column at N = 263, 10020 variables, 85416 nonzeros, one sample, diagnostic rank check: flatten 0.29 s, compile 6.25 s,
iteration 240 s (residual 238, Jacobian 0.79, linear 1.41; 2 iterations, 13 evaluations), start 691 s, certificate 661 s;
BOUND_BLOCKED, FAILED.
**For the architect (ADR 0065 R1).** Its trigger is met: a slope above 1.3 and absolute times of minutes per iteration.

## F6-MM (build lane, `opus-engineer`: templates merged into the F6 branch, tested with energy connections and probes), 2026-12-22 (base f4cd81de)

Merge 22b2e62b (parents f4cd81de and 99d867f3); tests efea1d82 (`tests/f6/test_template_energy.py`, 13 tests).

**DECISION F6-MM-1 (conflicts: both meanings kept).** `compile_units` and the route's `_compile` take `energies` and
`templates`. `binding.py` (docstring): energy connections compile, a template left in `admit` is
`template_unavailable(<hash>)`. `test_binding.py`, `test_f8_fr1.py`: the template refusals of F6-WO8; `energy`, `signal`,
`probe` and `parameter` stay honoured (F6-WO7c-7). `test_structure_v2.py`, `test_perf2_reconstruct.py`: both histories, then
one new entry. The two `message_entry` fixtures: re-taken. This file: F6-WO7 sections first, then F6-WO8's.
**No `src/` line beyond the merge.** Everything of item (iii) held as merged: `energies`, `signals` and `heat_ports` are read
from the flattened document, and `<c>~Q`, `<c>~W`, `<c>~s` take the path as it stands. No defect found.

**Results (sheet method).** Each run and its flat twin (instances, connections and specifications in the flattened order,
DECISION F6-WO8-6) have x equal bitwise and all certificate checks equal but for the prefix; both VERIFIED:

| case | wrapped | rows with the twin's result and value |
| --- | --- | --- |
| HD-a | whole in `U`, and nested `U/V` | `heat_direction.U/Q1`, `.U/V/Q1`; heat curves equal |
| HD-a, both directions | `Q1` outside, on the exposed duties of `A`, `B` | `heat_direction.Q1` |
| PR-1 (`Q_1` on `{energy: Q1}`, probe of `Q1`) | whole in `U` | `signal.U/C1`, `heat_direction.U/Q1`, `specification.U/Q_1` |
| PR-1 | `Q1`, `Q_1`, `C1`, E-103 outside | `signal.C1`, `heat_direction.Q1`, `specification.Q_1` |
| Q5.A11 (b) | whole in `U` | regimes tracking, saturated_high in both; `controller_regime` of `U/tic` |

`U/Q1~Q` 5999.999999999985 W, HD-a's flat value. S1.4's shaft (`work-v1`) on the exposed `work` ports of two templates: same
variables and Jacobian bits as flat (compile only, as S1.4). On a registered method the two joined heaters in a template are
admitted, VERIFIED, and the bundle replays to MATCH with equal certificate and state bytes.
**Planted faults.** By-port `sigma`: FAILED, rows `energy_balance.U/E-101`, `energy_balance.overall`, `heat_direction.U/Q1`
(outside: `energy_balance.A/E-101`, `energy_balance.overall`, `heat_direction.Q1`). Negated probe: FAILED, the only failing row
`signal.U/C1` (outside `signal.C1`), -12000 W.
**Refusals.** A duty joined inside and exposed to an outer connection: `port_multiplicity_unsupported(U/Q1, U/unit.duty)`. An
outer target `{energy: U/Q1}`: `schema_invalid(/specifications/0/target)`.

**F6-MM-PIN.** One re-pin; causes: F6-WO7c and -7d (`units_v2/energy.py`, `compile.py`, `manifest.py`) and F6-WO8 (owner
paths, `templates` sources).

| pin | wp/F6-WO7 | wp/F6-WO8 | merged |
| --- | --- | --- | --- |
| `compiler_sha256` | cd38a253 | f530ce11 | d9db315e |
| message catalogue (F6-WO3b's refusal, F6-WO8's three) | bbc2a27c | 5dc10e8e | 717f5be3 |
| PERF-2 F1 cold and replay (`F6_MM_MOVED`) | 35dceaf0 | 47a6b4d2 | e4099543 |
| PERF-2 F5D cold | 9fe9d3f0 | 666315a4 | 538ebf24 |
| PERF-2 F4 cold | de76bd51 | de76bd51 | de76bd51 |

Proof, `tests/test_perf2_reconstruct.py` with `compiler_sha256` forced in every process (a `sitecustomize.py`): cd38a253 and
wp/F6-WO7's pins: 32 passed, 8 skipped. f530ce11 and wp/F6-WO8's pins: F1 passes, F5D does not (73833933), because F6-WO7d
also moved the `std.*` descriptors; with those files as at 99d867f3 too, the certificate test passes (31 passed; the one failure
is the registry reconstruction, which needs the moved descriptors). Control, d9db315e with wp/F6-WO7's pins: fails.
Counts (`--fixture F1 F4 F5D --kinds cold replay --core 3`) at efea1d82 against f4cd81de and against 99d867f3: `counts_equal
--moved` (the three certificate digests and `structural_sha256`) PASS counts files=3 samples=4 both times; x_sha256 and
checks_sha256 equal on all four samples.

**DECISION F6-MM-2 (health).** `diff --base f4cd81de --head efea1d82`: 15 touched files, debt 244.20 -> 243.90, and DIFF FAIL on
three `repo-layers` lines of `units_v2/templates.py`: `diff` reads the layer list of the base, which lacks the entry of
DECISION F6-WO8-8; wp/F6-WO8 alone fails the same way against b8b45106. `codehealth arch` with the head's list: 102 violations,
as at the base (F6-WO7c). Rise: `units_v2/compile.py` 88.2 -> 89.2, F6-WO8-9's `templates` argument, same paydown.

**Gates.** The one wide run, `f6mm-wide` at efea1d82, 255 files (the brief's list with `tests/test_t05_factorize_guard.py`):
5990 passed, 0 failed, 37 skipped, 18 xfailed, 1 deselected; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105,
M9 42/42). After it one comment line of `tests/test_perf2_reconstruct.py` was shortened (E501, found by the last whole-tree
ruff) and that file rerun: 32 passed, 8 skipped. `msg_catalogue check`, `registry_builtin --check` (99), `doc_pages --check`,
`coverage_matrix --check` (168 triples, 61 admitted, 56 VERIFIED): clean on the merged tree. mypy on the 15 touched `src`
files, whole-tree ruff check and format: clean.

## F6-WO8c (build lane, `opus-engineer`: the structural rank in polynomial time), 2026-12-22 (base 99d867f3)

**Verdict: FINDING F6-WO8b-F1 is closed; E-F6-15 stays a MISS.** On the code as it is, compile has slope 0.595 (limit
1.3, within), time per Newton iteration 1.383 (outside), and N = 100 ends in STAGNATION. The cause is F6-WO8b's: 23
residual evaluations at N = 100 against 7 at N = 70 (iteration slope over N = 10 to 70: 1.011, information only).
**Built.** `numerics/transversal.py` `structural_rank`, called by `factorize` in scipy's place; `f6_scaling.py` without
`--rank-check`, each sample with the solution's `x_sha256`; `tests/f6/test_structural_rank.py`. The refusal's class and
message are unchanged. ADR 0004 D3.3 already states the check as O(nnz sqrt(n)); that now holds.
**DECISION F6-WO8c-1 (the method).** A greedy pass, then Hopcroft-Karp phases, iterative: O(sqrt(n) (n + nnz)) for every
pattern. Alternative: single augmenting paths (O(n nnz), less code). Reversible: one function behind `factorize`.
**DECISION F6-WO8c-2 (the pattern read).** The stored pattern, stored zeros included, duplicates as one entry: measured
to be scipy's reading, and pinned by a test.
**DECISION F6-WO8c-3 (a module of its own).** `numerics/transversal.py`, not `linear.py`: no import from `graph` (the layer
above), and `linear.py` keeps its debt of 0.
**DECISION F6-WO8c-4 (the diagnostic's data).** `benchmarks/f6/scaling/diagnostic.json` and `probe.json` stay as F6-WO8b's
evidence; the script no longer makes them. The as-is series is `series.json`.
**Rank.** Equal to scipy's on 1500 random patterns in the test (3000 more outside it, 1865 deficient) and on the first
Jacobians at N = 5 to 12; equal to brute force on all 512 patterns of 3 x 3. Greedy pass alone: 52 for 55, caught.
**Time of the rank**, median of 15, CPU ms: N = 10, 20, 40, 70, 100: 2.17, 4.36, 7.76, 13.6, 19.4, slope 0.94. scipy: 519
at N = 10, 16110 at N = 12. Long chains: 1e4 columns in one path 0.012 s; 140 chain lengths (9870 columns, 139 phases)
0.47 s. Against scipy, us: 3 x 3 1.3 / 70.5; 44 x 44 12.4 / 73.7 (234 entries), 44.9 / 80.8 (full). Where scipy's search
does not blow up it is faster than ours on the column: N = 5, 6, 7, 9 at 0.2 to 0.7 ms against 1.2 to 2.3 ms.
**Series** (`series.json`, commit c3c3459f, median of 3, CPU s, one core, 1-min load 8 to 11):

| N | variables | nonzeros | flatten | compile | iteration | residual | Jacobian | linear | iterations / evaluations | outcome |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 406 | 3940 | 0.0123 | 0.707 | 2.75 | 2.73 | 0.011 | 0.0033 | 4 / 5 | CONVERGED, VERIFIED |
| 20 | 786 | 7830 | 0.0228 | 0.877 | 5.50 | 5.46 | 0.020 | 0.0061 | 5 / 6 | CONVERGED, VERIFIED |
| 40 | 1546 | 15610 | 0.0448 | 1.27 | 11.2 | 11.1 | 0.060 | 0.011 | 5 / 6 | CONVERGED, VERIFIED |
| 70 | 2686 | 27280 | 0.0763 | 2.44 | 19.6 | 19.4 | 0.082 | 0.019 | 6 / 7 | CONVERGED, VERIFIED |
| 100 | 3826 | 38950 | 0.110 | 2.43 | 98.2 | 97.9 | 0.131 | 0.028 | 6 / 23 | STAGNATION, FAILED |

Slopes: compile 0.595, iteration 1.383, flatten 0.952, residual 1.384, Jacobian 1.102, linear 0.926 (1.699 with the
diagnostic's rank). **x**: F6-WO8b kept no solution, so its diagnostic was run again on the tree of 99d867f3; the
sha256 of x is equal at all five sizes, N = 100's last state included, and in all three repeats.
**Gates** at c3c3459f. Wide run: 8099 passed, 3 failed, F0 PASS (M1 to M9 complete). The failures are
`tests/test_f8_fr1.py::test_f2_parity_admit_refuses_each_refused_kind` `[parameter]`, `[probe]`, `[signal]`; the same three
fail on the tree of 99d867f3. The four generator checks, mypy, ruff check and format: clean. `codehealth diff --base
99d867f3`: debt 0.00 -> 0.00, PASS.

## F6-FIX: the review's must-fixes M1 to M3, and S1, S3, S4, S5 (`docs/reviews/F6-review.md`; brief `LINE07-F6-FIX.md`)

Every planted fault below sits in the compiler, so in the run and in the verifier's fresh compile alike; tests in
`tests/f6/test_review_fixes.py` unless named.

**M1.** `specification_check.REMAINDER_BOUND`: 1e-6 K (`KIND_TOLERANCE["temperature"]`), 1e-6 for a vapour fraction.
A passing `specification.<S>` of a `{derived}` target is held to the verifier's own X of the named stream after check (6).

| case | before | now |
| --- | --- | --- |
| T specifications of S6 and S8 swapped | VERIFIED | FAILED, `specification.T_out` 72.0 K, `specification.T_8` -72.0 K |
| `vapor_fraction` of S11 and S12 swapped (T-100) | not run | FAILED, 1.0 and -1.0 |
| T of two drums' vapour outlets swapped (350, 345 K) | not run | FAILED, 5.0 and -5.0 K |
| `_pid_loop` 530 K, k = 1e-4 | VERIFIED | VERIFIED (C1~s - T(S6) -7.73e-11 K) |
| the same, C1's X-form row x 1e-3 | VERIFIED | FAILED, `signal.C1` -2.0e-4 K |
| k = 1e-7, no fault | VERIFIED | FAILED, `signal.C1` -2.0e-4 K |

**DECISION F6-FIX-1 (where the own X comes from).** T: check (6)'s `StreamPoint.temperature`. A vapour fraction, and a T
whose stream has no such point: one flash (`stream_point.rediscovered`) at the stream's inputs, for a routed outlet at its
drum's (sheet C3: X there is the drum's). Without an X: `unsupported(specification_derived_unread(<S>))`. A failing row
keeps what it said. Reversible by: `_Verifier.own_specifications`.
**DECISION F6-FIX-2 (what the failed row shows).** The quantity that broke the bound with the bound as its tolerance, reason
`specification_derived_remainder(<S>)` or `specification_derived_inconsistent(<S>)`; the declared error would read as a pass.
**DECISION F6-FIX-3 (`test_sc18`).** Its planted shift of x[T] was 1e-6 K, the new bound itself (r/J one rounding above it);
it is 5e-7 K now, the assertion otherwise the same.

**M2.** `v2_controller._tracked`: a `tracking` claim inside its limits also fails when |sigma e| > tau_pv (1e-9 K), value
|sigma e|, reason `controller_regime_open(tracking)`. The row at sp + 5 K: S6 at 520.15 K for 515.15 K, and `U/tic` on
`U/Q1` in a template: both VERIFIED before, FAILED now by that row alone (5.0 K). A passing check keeps its value and
tolerance. `test_wo7b4_an_altered_claim_fails`: a saturated state claimed `tracking` now fails the regime check besides
`residual.P-1.pid`; its status was FAILED and stays so.

**M3.** `verify/v2_sink.py`: a row `sink.<c>` per signal into a unit's parameter, from a second compile
(`V2Evidence.pinned_compile`) with no parameter sunk and `<U>~p[<name>]` a constant of value x[`<c>~s`]. The sink halved:
`sink.C3` fails by -878150.0 Pa (row `E-101.htr_p`, C3~s 1756300.0 Pa), the only failing row; in a template `sink.U/C3` by
-33333.3 Pa. Without the fault both differences are 0.0.
**DECISION F6-FIX-4 (which rows a connection answers for).** The rows of the unit it sinks into and of the units without a
parameter sink: a signal read by the wrong unit then shows too, and two sinks do not blame each other. Two sinks into one
unit both fail. One second compile for all sinks, points opened from the claims; none without a parameter sink.

**S1.** `phase/contract.py`: a move of one controller clears the other controllers' `visited`; the search ends
`ACTIVE_SET_CYCLING` on a joint regime opened before (`_joint_regime`). With one loop the joint regime is that loop's, so
nothing moves. Route case (`tests/f6/test_controllers_interacting.py`, sheet method, two heaters in series, feed 380 K):
`tic2` holds T(O2) = 400 K with 0 to 7000 W, `tic1` T(O1) = 375 K. Before: `ACTIVE_SET_CYCLING`, FAILED. Now CONVERGED,
VERIFIED in 4 attempts, (tic2, tic1): tracking/tracking, saturated_high/tracking, saturated_high/saturated_low,
tracking/saturated_low; duties 0 and 6000 W. The contract's own closure on the review's three gains, 2000 set points each:
all close, at most 5 attempts.
**FINDING F6-FIX-F1 (limit, not changed).** The policy allows 5 attempts and a phase-set change costs one: the same
flowsheet with 8000 W and T(O1) = 370 K meets two and ends `ATTEMPTS_EXHAUSTED` in the right direction, typed.
**FINDING F6-FIX-F2 (not in scope).** The sheet case with a 300 K feed ends `EVALUATION_ERROR` at the start (`probe_start:PV1`
outside the T box): a start of the derived T probe on O1 at 300 to 310 K in series, before any attempt.

**S5.** FINDING F6-WO7e-F1's case reproduces, but in `phase/trials.py` `_minimise` (`eigvalsh` on a NaN Hessian at T = 0.0 K,
where a derived specification that a signal sinks into has its probe's X at the 0.0 start), not in `stability.py`'s `eigh`.
Both calls now raise `FlashError` (`trials.unscreened`), which the material model already turns into the point's refusal:
the case ends `EVALUATION_ERROR`, `opening: C1#xp: stability: LIQUID at T 0.0 K, P 100000.0 Pa refused: Eigenvalues did not
converge`, certificate FAILED. The start itself is not changed (a start rule: 0.8, with the beta = 1 start).
`stability.py`'s call is tested with a planted error.

**S4.** `Loops.dormant_reads` collects every derived probe, not a `pv`'s only: S6 dormant and probed into V-100's `T_8` is
refused `inactive_phase_read(C1#probe, C1#xp)`; it ended `LINEAR_SOLVE_FAILED` (FINDING F6-WO7s-F2, closed). A derived probe
that nothing dormant reaches is not touched. The verifier's `signal_probe_dormant` stays, tested alone.

**S3.** `binding._multiplicity_refusals` covers every port whose manifest says multiplicity 1, of any kind, besides the
energy ports: two streams on `E-101.inlet` are `port_multiplicity_unsupported(S7, E-101.inlet)` at admission (the run raised
`ValueError` after `compiled`). `std.mixer.inlet` (`many`) takes any number. The one port of multiplicity 2
(a `std` outlet) is not counted here. An unregistered unit has no manifest and is refused elsewhere.

**DECISION F6-FIX-5 (`application/v2_fresh_compile.py`, new).** M3's second compile took `v2_compiled_run.py` over the
2000-line health limit (2012), so what the route hands the verifier (`routed_enthalpy`, the fresh and the pinned compile's
record, the connections as written) moved there, code unchanged. Part of M3: revert this commit with M3's.

**F6-FIX-PIN.** `compiler_sha256` d9db315e -> 87851324: S5 edits `phase/trials.py` and `phase/stability.py`, the only two of
`COMPILER_MODULES` this branch touches, so `model_version` moves in every v2 certificate. PERF certificate digests: F1
e4099543 -> c6ccc90f, F5D 538ebf24 -> 1bc61e63, F4 unmoved, x_sha256 equal. Message catalogue 717f5be3 -> 77ee6fda (two codes
of M3) in two `message_entry` fixtures. Proof: with S5's two files put back to 4b87cf7c's, the old compiler and PERF pins pass,
and E-101, T-100, HD-a, PR-1, a drum in T mode, two trains and three `std.pid` runs give certificate documents equal to
4b87cf7c's; with them, only `model_version` differs (E-101, 15553 bytes, canonical JSON sha256 d9d1c12e -> 2f781bb8), x equal
bitwise. The parameter-sink run differs by `sink.C3` besides.

**Gates.** Wide run `f6fix-wide` at 7d981b9e (the final `src/`), 325 files: 7889 passed, 5 failed, 39 skipped, 18 xfailed, 1
deselected; F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). The five are this branch's own stale
pins and pages, green at base: `test_structure_v2.py::test_the_compiler_digest_is_pinned`,
`test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes`,
`test_t07_w5e_application_results.py::test_the_fixtures_are_what_real_responses_emit_today`, and two of `test_msg_docs.py`
(`test_each_page_anchors_exactly_its_familys_codes_in_key_order`, `test_every_entrys_docs_url_resolves_to_its_section`).
Re-taken after it; those files and every `test_msg_*`: 286 passed. The wide run was not repeated (no `src/` edit since).
Code health 4b87cf7c to 7d981b9e: 13 touched files, debt 215.60 -> 209.50, no file's debt rose.

## F6-WO9a (build lane, `opus-engineer`: GAP-3, E-F6-1, E-F6-19, FR.1/FR.2/O-FR-2), 2026-12-22 (base 4b87cf7c)

**GAP-3 is not closed: step 1 holds, step 2 does not.** `scripts/f6_equivalence.py --write` over the 9 frozen ids:
corpus 87, compared 9, pending 78, skipped 0; every document digest as frozen; the other 8 cases unchanged in the record.
Step-1 statuses (G4.1): 8 `equivalent`, 1 `legacy_refused` (GP-M2), 0 `not_equivalent`, 0 `refused`. Step 2: 3 of 4.

| TH-R1 | std | other leg | largest ratio to D2.1's bound (at most 1 is within) |
| --- | --- | --- | --- |
| step 1 | VERIFIED | legacy VERIFIED | T 1.05e-5, beta 1.38e-6, heat rate 1.27e-6, n 3.58e-8, P 0; equivalent |
| step 2 | native VERIFIED | `ELEMENTAL-ref-v1` FAILED | none formed: `ACTIVE_SET_CYCLING`; not equivalent |

The bound per kind is max(1e-9 max(abs a, abs b), floor), floors n 3.1e-8 mol/s, heat rate 1.01e-3 W, T 1e-6 K, P 1e-2 Pa.

- **DECISION F6-WO9a-1** *The start.* The legacy route starts its traversal with a dormant stream at the torn unit's first
  computed inlet's `(T, P)` (`RevisionFlowsheet._tear`): S8 gets n = 0, T = 300 K, P = 5e5 Pa, the feed's specified
  values. `legacy_tears` asks the legacy flowsheet itself (one causal pass, no solve, no run read), so tear and seed
  cannot drift from the route's rule. Chosen before any run. Alternative: G(0), the value the first pass computes for
  S8 and the route's second pass starts from. Reversible by: `first.computed_torn` for `first.streams`.
- **FINDING F6-WO9a-F1** *The std pump's inlet point sits on a phase boundary.* S6 leaves the drum as saturated liquid, so
  `P#in` flips between LIQUID and VAPOR+LIQUID. On `ELEMENTAL-ref-v1` the attempt with VAPOR+LIQUID is asked back to
  LIQUID, a signature already tried: `active_set_cycling(... phase_wall(patience, phase_set:P#in:VAPOR+LIQUID->LIQUID))`.
  Diagnostic only, not adopted: from G(0) (n 0.273787 mol/s, 393.410 K) the outcome is reversed, the native leg
  CONVERGED but certificate FAILED, the elemental leg VERIFIED. Neither start passes both, so the outcome depends on
  the start and on the convention, not on the tear. A solver question (design lane): the phase contract at a saturated
  machine inlet. The start was not tuned.
- **DECISION F6-WO9a-2** *One status per case.* `f6_parity.case_status` gives G4.1's four statuses; `legacy_refused` now also
  needs the std leg `VERIFIED` (L07-SPEC1 2.3 (ii), not checked before), else `refused`. G4.2's test mutates the
  committed GP-M2 record both ways. No committed status moves by it.
- **STOP F6-WO9a-S1** *E-F6-20's table cannot be regenerated.* With TH-R1 step-1 equivalent, `thermal` passes every leg of
  D17's parity that the script reads, and `scripts/f6_parity.py` stops by design (`matrix-triple leg of D17's parity
  needs a design-lane reading`; review ruling on F6WO6-10: fail rather than claim parity on part of the rule). So
  `tests/f6/test_parity.py::test_e_f6_20_the_parity_table_is_current_and_closes_nothing` fails, `parity.json` is the
  base's (stale for TH-R1), and `CLOSED_MODELS` stays empty: nothing is closed. Not worked around. The design lane
  rules (a) which matrix triples D17 means, and (b) whether `thermal` closes while E-F6-6 is open. My choice if asked:
  record `parity: false` with the blocker `matrix_triples(unread)` until (a) is ruled.
- **E-F6-10 (a).** Split points (the drum's S5, S6; the splitter's S8, S9): each phase leaves by the same connection on both
  legs, exactly. The amounts are not bitwise on TH-R1: 5 ulp on all four. TH-V1 is bitwise (0 ulp); GP-C1 at most 519
  ulp, GP-C2 at most 11144 ulp. The legs solve in different coordinates (h against T), so the literal "bitwise" holds
  for the route, not for the amounts. S3 of the review holds (`test_s3_...`).
- **E-F6-1.** `tests/f6/test_architecture_imports.py`: no finding outside `adapter_v1`; ten planted imports are found
  (function-level, relative, `import_module`, `__import__`, and a call with no literal module name).
- **E-F6-19.** `scripts/f6_heat_capacity.py`, table `benchmarks/f6/heat-capacity.json`: 63 VERIFIED runs (56 of E-F6-4, 7 of
  E-F6-6; TH-R1's elemental leg is not VERIFIED), 148 flowing one-phase points, 13 connections not one-phase.
  c_p,eff min 793.194, median 1708.49, max 4392.43 J/(kg K). Smallest energy-check margin 4.38e6, at
  `std.conversion_reactor` on `composed.wilson-ig-v2`; 33 runs have every energy value exactly 0.0.
- **DECISION F6-WO9a-3** *A point is a flowing connection*, its derivative that of a PH point at the run's state (the harness's
  detached sibling), since a run's own TP and PS points have no dT/dh. Also fixed: `coverage_matrix.py`'s log read the
  category `energy_check`, which no check carries (`energy_balance` is the name), so its E-F6-19 part was never printed.

**FR.1, FR.2** (`tests/f6/test_preview_slots.py`, all rows but 2 and 7; "also" names a test that existed before):

| Row | Refusal (code and construct) | Status |
| --- | --- | --- |
| 1 | `construct_unavailable(property_methods, F4)`, object `default` | new fixture `..._property_methods_default.yaml` |
| 2 | per-instance `overrides` admitted | at the merge (wp/F4-WO4b) |
| 3 | `construct_unavailable(property_methods:side, F4)` | new fixture `..._side.yaml`; the construct is new here (F6-WO9a-4) |
| 4 | `construct_unavailable(property_methods, F4)`, object `method_set` | new fixture `..._method_set.yaml`; also `construct_unavailable_property_methods.yaml` |
| 5 | `construct_unavailable(phase_assertion:S2, F5)` | also `test_f8_fr1.py`, `test_f2_lowering.py` |
| 6 | manifest list: `extension_invalid` at `/payload/state_points/0/candidates` | new |
| 6 | descriptor list: `construct_unavailable(derived_quantity:candidates, F6)` | new refusal (F6-WO9a-5) |
| 7 | templates, frozen as D13 | existing, `test_templates.py` (F6-WO8) |
| 8 | `extension_invalid` at `/payload/ports/0` | new |
| 9 | `construct_unavailable(expression:rs, F6-WO3)` | also `test_f8_v2_public.py` |
| 10 | `construct_unavailable(reaction_set:rs, F6)` | also `test_w3s1_grammar.py`, `test_f2_lowering.py` |
| 11 | `extension_invalid` at `/payload/expression` | also `test_f2_definitions.py` (schema level) |
| 12 | no `equipment_class` descriptor, no `std.*` manifest with `equipment` | new |
| 13 | `construct_unavailable(section:ext.notes, F6)` | also `test_f8_fr1.py`, `test_f2_lowering.py` |

Rows 6 and 8 say `schema_invalid`; a manifest's schema refusal carries the registered code `extension_invalid`.

- **DECISION F6-WO9a-4** *Row 3's construct.* This branch refused a `side` as `property_methods`; the validator now names
  `property_methods:side`, as wp/F4-WO4b does. At the merge take F4's `method_overrides`.
- **DECISION F6-WO9a-5** *O-FR-2, measured.* A non-`builtin` `expression` was already refused at registration by the payload
  schema (`const`), so the ruling's default code is not needed. A `candidates` list was refused nowhere: the schema
  admits it (ADR 0062 D5, `test_f2_definitions.py`). Registration now refuses it, in a package (quarantine) and in a
  built-in table (build error), with the ruling's form: `derived_quantity:candidates`. No registered descriptor has one.

**F6-WO9a-PIN.** Cause: `registry/__init__.py` (F6-WO9a-5) is in `COMPILER_MODULES`. `compiler_sha256` d9db315e -> e6f21188;
PERF-2 F1 cold and replay e4099543 -> a0312874, F5D 538ebf24 -> 49000127, F4 de76bd51 unmoved (`F6_WO9A_MOVED`). Proof:
`tests/test_perf2_reconstruct.py` at the head with d9db315e forced in every process and the old pins: 32 passed, 8 skipped.
Count samples at 4b87cf7c and at the head: equal on all four but for these digests, F1 cold's `structural_sha256` (it reads
`model_version`), times and memory; x_sha256 and checks_sha256 equal. F0 PASS.

**Wide run** (ab7760b0, before the re-pin): 6135 passed, 3 failed, 37 skipped, 18 xfailed; F0 PASS. Failing:
`test_the_compiler_digest_is_pinned` and `test_the_canonical_certificate_digest_is_the_bundles_bytes` (the pins above, pass
after the re-pin), and E-F6-20's parity test (F6-WO9a-S1, stays failing). All three pass at 4b87cf7c: none is inherited.

**Sentence owed to ADR 0065 Amendment 10** (ruling 2.1): "The map also declares a tear where the legacy route tears: an
`initialization_hint` on that connection, seeded by the legacy route's own tear-start rule (a dormant stream at the
`(T, P)` of the torn unit's first computed inlet) from document data, never from the legacy run's solution."

## F6-SATB (build lane, `opus-engineer`: ruling F6-SAT built, D17's triples, F6-SAT-F2), 2026-12-22 (base dffbc547)

Brief `docs/briefs/LINE07-F6-SATB.md` (main checkout); specification `docs/derivations/F6-SAT-rulings.md`.

**Ruling 1.** Items 1 to 4 in `phase/flash.py`, `material/model.py`, `phase/stability.py` and `phase/contract.py`; `decide` is
not edited. `f6_sat_probe.py --check --no-patch` on the implementation: 0 claims failed. TH-R1's four legs: `VERIFIED`,
iterations 2, 2, 1 each; FP0 and FP0e 2, 3, 0; FP1 2, 3, 1; FP2 and FP2e 3, 2, 0; FP3 2, 3, 0, all as the prototype's.
SAT.A6: -1.58979e-12 against -1.59924e-12, ratio 0.99410. The controls beta = 1e-11 and 1e-6 are `FAILED` on `P.inlet` alone.

- **DECISION F6-SATB-1** *r0 costs nothing.* The norm at an opening is taken from the residual Newton evaluates there
  (`_Run.attempt_problem`), not from an extra call as in the prototype; the one added residual is at a recurrence, and it
  is not in `Counters` (it belongs to no attempt). Reversible by: counting it in `_progressed`.
- **DECISION F6-SATB-2** *Any refusal on the way keeps `ACTIVE_SET_CYCLING`*: `opening_check`'s, as the ruling says, and also
  `_reopen`'s own (the ruling is silent; an ordinary restart ends `CHECKPOINT_INCOMPATIBLE` there) and a residual the point
  refuses. The solve then ends as it did before the rule. Reversible by: returning `_restart_opening`'s decision.
- **DECISION F6-SATB-3** *The forms are undone too.* `_restore` was written for openings that refuse before the forms are
  applied; a refused recurrence comes after that, so `_recurrence` also applies the frozen signature's forms again.
- **DECISION F6-SATB-4** *The new `cycle_rule` value under contract v1 or v2 is not refused.* The ruling says those contracts
  keep the old rule, and no registered policy combines the two; a project policy that did would run under the old, stricter
  rule while its document names the new one. Not built, since the ruling asks for no refusal: named for the card.

**F6-SAT-F2, measured first** (the coverage matrix's 12 machine cases and the 9 compared corpus cases, |W| in W; every work
row's tolerance is 1e-6 W):

| unit | wilson-ig-v2 | iapws95-v1 | coolprop-heos-v1 | cubic.pr-v1 | corpus |
| --- | --- | --- | --- | --- | --- |
| `std.pump` | **0.0** (by the method) | 1.2334 | 26.723 | 17.353 | TH-C1 72.487, TH-R1 8.3671 |
| `std.compressor` | 1672.8 | 2109.9 | 1345.1 | 3125.0 | GP-M1 878.17, TH-C2 4728.6 |
| `std.turbine` | 1683.0 | 2017.9 | 1396.3 | 3372.1 | GP-M2 1306.5, TH-C1 15905 |

Zero by the method: `std.pump` on `composed.wilson-ig-v2` only. The smallest non-zero work is 1.2334 W, and 1e-6 W is 8.1e-7 of it,
under the brief's stop of 1e-6. The margin is small: a registered pump case below 1 W would trip that stop.

- **DECISION F6-SATB-5** *Where the tolerance is read:* the evidence's `row_tolerance` of `<unit>.mch_work`, the number
  `residual.<unit>.mch_work` is judged by; a unit without that row keeps 0. So a project policy that loosens the `heat_rate`
  tolerance loosens the sign check with it, as it does the residual checks.

**Ruling 2.** `thermal`: 16 triples, 10 `equivalent`, 1 `legacy_refused`, 5 `no_case`, and those five are its whole `blocking`;
`syn001` 14 (2 `no_case`); `c1` 5 (all `no_case`), as the ruling counts them.

**F6-SATB-PIN** (one re-pin on the integrated tree; causes F6-FIX, F6-WO9a, F6-SATB).
- `compiler_sha256` e6f21188 -> a5192e85: F6-FIX's `phase/stability.py` and `phase/trials.py`, F6-WO9a's `registry/__init__.py`
  (in e6f21188), ruling 1's `phase/flash.py`, `phase/stability.py`, `material/model.py`.
- PERF-2 F1 cold and replay a0312874 -> bb2deaa6, F5D 49000127 -> e1982527, F4 de76bd51 unmoved. Proof: count samples of the
  head with e6f21188 forced and F2's tolerance back at 0 give a0312874 and 49000127 exactly; between the two trees
  x_sha256, checks_sha256 and every count are equal on all four samples (F1 cold's `structural_sha256` reads `model_version` and follows it).
- `policy_sha256(F6-compiled-v1)` 21cc1f66 -> 1cbd22c1 (M3): with `cycle_rule` set back it is 21cc1f66 (test d4).
- M2: exactly the ruling's eleven rows moved, T by at most 29 ulp. M1: E-F6-6 4 of 4, E-F6-5 8 + 1 of 9.
- `heat-capacity.json` moves beyond M1's TH-R1 row: O2 of two E-F6-4 cases and S5 of two E-F6-6 legs, saturated liquids that the
  script re-flashes, were two-phase by round-off and are one phase (M2's mechanism; no run moved). Runs 63 -> 64, points
  148 -> 159, not one-phase 13 -> 11, none not `VERIFIED`; the median 1708.49 -> 1975.2 follows the added points.

- **DECISION F6-SATB-6** *Code health.* `codehealth diff --base dffbc547`: 178.30 -> 177.00, PASS. Two files rise:
  `phase/contract.py` 20.4 -> 23.6 (`_recurrence` and its norm; the attempt observations moved to `phase/observations.py`
  to stay under the 1000-line limit) and `material/model.py` 30.0 -> 31.0 (the removal at a fixed set). `phase/flash.py`
  falls 55.4 -> 50.4. The next addition to `contract.py` has to split it: a paydown item.

**Gates at 3772ec81 (narrow; no wide run).** `tests/f5 tests/f6`: 1824 passed, 1 skipped, 14 xfailed, 0 failed (base dffbc547:
`test_the_compiler_digest_is_pinned` and E-F6-20's parity test failed; both pass). `tests/w3 -k "not vcm"`: 314 passed, 1 xfailed.
T03, T05, PERF-2, F8, MSG, F1 identity: 1271 passed, 8 skipped, 3 xfailed, 2 failed, both in `tests/test_msg_docs.py` and both
failing at dffbc547 too (`test_each_page_anchors_exactly_its_familys_codes_in_key_order`,
`test_every_entrys_docs_url_resolves_to_its_section`: `sink_rows_missing` and `sink_unread` have no section in the refusals
page). F0 PASS, `coverage_matrix --check` clean (56 of 56 `VERIFIED`), `mypy` and whole-tree ruff clean.
**What moved.** Every v3 solve and v2 certificate of those runs, base against head by test: attempts, iterations, causes, x
bytes, final signature, status and failing rows. 1524 records in both, 1523 equal; the one that moved is TH-R1 step 1 (M1).
That covers FB-04, HD-a, Q5.A11, w3 and the 56 coverage cases (SAT.A11); PERF-2's x digests and counts are equal (above).

## F6-PUB (build lane, `opus-engineer`: the F6 constructs on the public route), 2026-12-22 (base 7d981b9e)

**REL070N-F1.** `revision_v2/validate.py`: a port or parameter of the manifest kind `from_port`
takes its connection's kind (`FROM_PORT`); a fixed kind is compared as before. `_pid_loop()` through
`LocalApplication`: CONVERGED, VERIFIED, x bitwise the compiled entry's, replay MATCH
(`tests/w3/test_w3_signals.py`, `tests/f6/test_public_constructs.py`).
**DECISION F6-PUB-1 (what admission now says of a controller).** `v2_controllers.loop_refusals`,
read beside `admit` by `v2_admission` and by the run (inside `admit` it broke the `repo-layers`
rule): `out_min > out_max` and `law: p` (before only the run refused them, after a READY
`validate`), an unconnected `pv` or `out` (`port_unconnected`), and kinds that differ within the
loop: `sp` against pv's, `out_min` and `out_max` against out's (`parameter_quantity_invalid`;
`signal_kind_mismatch` for a signal sunk into `sp`). Nothing compared these kinds before.
**DECISION F6-PUB-2 (previews beside a refusal).** A refused document on the compiled branch no
longer lists F2's `construct_unavailable(<construct>, F4)` previews: a controller with `law: p` was
told that `derived:T` and its property method are unavailable, which they are not. The outcome is
unchanged: the compiler judged them before too, and a document with previews alone was already
admitted. An unregistered method is one refusal with its id (D11):
`construct_unavailable(property_method:<id>, F4)`, said for every document, also one without a
`std.*` unit (there only the preview said it: `tests/test_f2_amendment9.py`; two lists of
`tests/f6/test_binding.py`). Five expected lists changed in `tests/f6/test_record_admission.py` and
one in `tests/test_f8_v2_route.py`; each lost a preview or gained the id.
**DECISION F6-PUB-3 (messages).** D5, D6, D7 as the audit's defaults; the stream table has its own
code `stream_table_unavailable(<bundle_format>)`; the three template and four controller stubs are
written; D12's docstring. `not_v2_compiled`, `routing_order_changed`, `specification_degenerate` and
`vanishing_slot` stay stubs (budget).
**FINDING F6-PUB-F1 (F6-WO7s-F1's shape, not changed: a start rule).** A signal sunk into a
controller's `sp` whose value is far from the declared 515.15 K: at 510 K and 480 K the run ends
CONVERGED with certificate FAILED (`residual.C1#xform` 6.5e6 and `signal.C1` -30.6 K at 480 K),
443.15 K ends STAGNATION; 515.0 K is VERIFIED. The compiled entry gives the same. Never VERIFIED
wrongly.
**FINDING F6-PUB-F2.** A heat curve has no public operation (REL070N D4): `heat_curves` takes a
`V2CompiledRun`. The public test covers the energy connection between two units that declare a
curve, not the curve.
**Pins.** The message catalogue's digest
(`tests/fixtures/schemas/application_results/message_entry/`, two files) is re-taken once: seven
stubs written, three texts changed, `stream_table_unavailable` added, and F6-FIX's two codes, which
had left it stale; `docs-site/messages/` re-emitted for the same causes.
**FINDING F6-PUB-F3 (already red at the base 7d981b9e, not re-pinned).**
`tests/test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes`:
certificate `c6ccc90f...` against the pin `e4099543...`, the same value at the base and here, so
F6-PUB does not move it.
**Left out (budget).** The refusal of an instance parameter the manifest does not declare (F7
refresh review).

## ST-V2: a stream table for `std.*` runs, design half (build lane, `opus-engineer`; brief `LINE07-ST-V2.md`), 2026-12-22 (base 7d981b9e)

**Position: STOPPED after the design half, no code.** Bundle and certificate need nothing new. The frozen
`schemas/stream-table.schema.json` (ADR 0068, `interfaces-frozen.md` ST row) does:

1. `evaluator.phase_rule` is `const "st-phase-rule-v1"` (pinned in `tests/test_st_schema.py`). That rule is R0 to R3 over a
   stored T: carried split, declared phase, TP flash. A v2 state stores no T; its phases come from the verifier's sources
   (ADR 0081 D5: `point`, `routed`, `rediscovered`). The const would state a rule that was not applied.
2. Energy connections (Q or W) and signals (value, kind) have no member. The root and `energy` are open, so undeclared members
   would validate, but they would be new, undescribed fields of a frozen document.

ADR 0068 D2 also says that the v2 table "is a later amendment".

**What is recorded.** No T of a stream: the certificate holds `stream_point.<c>` rows (results, no T) and the phase report's
sets; the state holds (n, h, P) and each state point's set; the evidence report uses the points' T and does not write it.
So T is evaluated on read, once.

**Measured** (scratch probe, one core; `~/.cache/line07/stv2/probe.py`). A fresh composition, every point opened by its
unrestricted flash at the x read from the state document, the phase report read from the certificate document, `claimed=()`, then
`certify`; T and phase set compared with the run's own `Certified.stream_points`:

| case | streams with a derived state | largest dT, reopened | sets equal | point sets equal to the recorded | s |
| --- | --- | --- | --- | --- | --- |
| FB-04 | 2 | 0.0 | yes | yes | 0.09 |
| `_pid_loop` | 2 | 0.0 | yes | yes | 0.18 |
| template plant | 2 | 0.0 | yes | yes | 0.08 |
| decanter, one liquid | 2 | 0.0 | yes | yes | 0.10 |
| decanter, vapour dormant | 3 | 0.0 | yes | yes | 1.15 |
| decanter, three phases | 4 | 0.0 | yes | yes | 1.75 |

A plain re-flash of every stream at its (n, h, P) gives the same sets and at most 2.9e-13 K. FB-04's outlet is
364.9079988854087 K, VAPOR+LIQUID. **Not shown:** the probe took the compile closures from the live run, not from a bundle on
disk with its embedded records; no failed run; no compositions or fractions compared.

**DECISION ST-V2-1 (proposed): the table's states are the verifier's.** The reader rebuilds the evidence from the bundle
(`revision.json`, both policies, `data-lock.json`, the records through `replay_v2.served_stack`), without a solve, opens the points at x and runs check
(6)'s own code. `v2_compiled_run.run_v2_compiled` splits into "compile and evidence" and "solve"; `verify/v2_certificate.py`
exposes the sources' members beside `stream_points`. Alternative: re-flash each stream; simpler, but a second truth, and a
saturated drum outlet may gain a trace phase. `substream.phase_source` (a free string) says `claimed_point`,
`claimed_routed`, `flash` or `zero_flow`.
**DECISION ST-V2-2 (proposed): refusals.** Integrity is checked first; a method, unit or record that is missing or has another
hash than the bundle's is `unsupported`, before any number. A reopened set that differs from the recorded one gives no number:
`flash_failed(<stream>, phase_set_differs)`. A run that is not VERIFIED keeps its `verification_status` at the root, and a
stream without a verified source is flashed at its (n, h, P) with `phase_source: "flash"`.

**Options (the orchestrator decides).** None moves a bundle, certificate, run digest, replay or existing v1 table.

- **A (recommended): additive edit of `stream-table-v1` by an ADR 0068 amendment.** `phase_rule` becomes an enum with
  `st-phase-rule-v2`; optional `energy.connections` and root `signals`. Cost: the schema file's bytes (its hash is found only
  in past releases' archives), the pin in `test_st_schema.py`, the text of ADR 0068 D2 and the tests of the refusal. v1
  documents stay byte-identical and valid. A client that validates with the old schema rejects a v2 run's table; today it gets a refusal.
- **B: a new `stream-table-v2` schema.** Cost: one more schema and `schemas/registry.json` row (F0 to be checked), and a
  branch in the CLI, CSV, web shell and `displayed`. Cleaner if v2 rows must later differ more.
- **C: no schema change.** `phase_rule` keeps v1's name, energy connections and signals are left out. Rejected: false provenance.
- **D: record T and phases in the certificate or the bundle.** Moves R0 and every v2 digest. Rejected: the probe shows no need.

**Questions for the design lane, with defaults.**

1. A `single` method's phases are `FLUID`, so ADR 0068 D5's vapour fraction (family VAPOR) would read 0 for a gas. Default: count the
   phases of character `vapour_like`, as `stream_point.rediscovered` does.
2. The three-phase decanter runs only with a material that the tests patch in (`test_std_decanter.decanter_route`). No bundle
   of it can be read back, so acceptance 1 cannot be met "through `get_stream_table`" by that case. Default: test it on the
   builder below the public route, and say so; or name a registered method that gives three phases.
3. Where a method offers no s or v, the members are absent with `property_not_provided`. Default: as v1.

**F4 (per-unit methods).** The place is the rebuilt evidence: each source is read at its producer's method, and
`substream.convention` is per row already. `basis.provider_id` is one string: under F4 the amendment also needs a method per
substream (optional member, same edit as A). A T jump at a method boundary then shows as two rows, not as an error.

**Next action after a ruling for A:** amend the schema and ADR 0068, split `run_v2_compiled`, then a new module
`application/stream_table_v2.py`, called where `from_bundle` and the service refuse today.

### ST-V2b: built (option A; brief `LINE07-ST-V2b.md`), 2026-12-22

ADR 0068 "Amendment (Proposed)" holds the rules. Code: `application/stream_table_v2.py` (document), `application/v2_reopen.py`
(checks and rebuild), `application/stream_table_records.py` (records shared with v1), `application/v2_run_report.py` (moved
out of `v2_compiled_run.py`, which would have passed the size limit). Tests: `tests/test_st_v2.py`, `tests/test_f8_v2_public.py`.

- **DECISION ST-V2-3:** `run_v2_compiled` is `compile_v2` (no solve), the solve, `evidence_at` (the verifier's evidence at an
  x). Alternative: a second builder of the evidence; rejected, two truths. The four certificate digests of
  `test_perf2_reconstruct.py` are the same before and after the split.
- **DECISION ST-V2-4:** `Certified` carries the verified sources, the claims and the units' energy terms as side numbers; the
  certificate document has nothing new.
- **DECISION ST-V2-5:** a stream's `H_flow` is m·h of the recorded state (the verifier's energy arithmetic), not the phases'
  sum; it is given also when the phases are not. The two agree within the verifier's own tolerance.
- **DECISION ST-V2-6:** one point of the producer with another phase set blocks every outlet of that producer. Alternative:
  only the source point's stream; less strict.
- **DECISION ST-V2-7:** environment differences alone do not refuse a table (v1 does not either); a used extension that
  changed does, built-in ones included.

**v1 unchanged:** documents, text and CSV of the ST corpus (53 documents, 9 refusals): one SHA-256 over all,
`0a07f4baff17...`, at dd96168e and here.

**Not shown.** No decanter, and no plant with an energy connection, was read from disk: their materials are patched in by the
tests, so they are tested on `build`, below the public route (the energy connection as well as the decanter). A template plant
needs a store that holds the template: from a bundle directory alone (`streams BUNDLE_DIR`) it is refused typed. No failed
run was read. FB-04's UNVERIFIED case is an edited certificate, not a real unverified run.

**Lines for the guide page and the example** (files held by wp/REL070-NOTES):
`openflowsheet streams --project DIR --job JOB_ID` prints each stream's temperature, pressure, vapour fraction and phases,
for `std.*` flowsheets too; `--format csv` gives one row per phase. In Python:
`table = app.get_stream_table(job_id).value; print([(s["id"], s["T"]) for s in table["streams"]])`.
For FB-04 this gives S1 623.15 K (VAPOR) and S2 364.908 K (VAPOR+LIQUID, vapour fraction 0.933).

**Gates of ST-V2b.** F0 PASS (M1 to M9), no re-pin. `test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes`
fails here and at dd96168e with the same digest (F1-cold-1 `c6ccc90f...`, pin `e4099543...`): the pin was stale before this work,
its cause was not traced, and it is not re-pinned here. `test_st_core.py::test_g15` patches `CODES` in the module that now holds it.

## SCALE-A (build lane, `opus-engineer`: the re-propagated start, D08-SCALE WO-A), 2026-12-23 (base dffbc547)

**Verdict: E-F6-15 is MET** at c3f87cdc4 (interpreted kernel, one core, 3 repeats, CPU time; `benchmarks/f6/scaling/repropagated.json`):
compile slope 0.564, iteration slope 1.261, limit 1.3. The margin is thin and rests on N = 100, whose median averages 32
evaluations over 12 accepted iterations of two solves (F6-WO8b-2's definition). N = 263 was not run.

| N | outcome | iterations | evaluations | compile, s | per iteration, s (before) |
| --- | --- | --- | --- | --- | --- |
| 10 | CONVERGED, VERIFIED | 4 | 5 | 0.688 | 2.69 (2.75) |
| 20 | CONVERGED, VERIFIED | 5 | 6 | 0.859 | 5.21 (5.50) |
| 40 | CONVERGED, VERIFIED | 5 | 6 | 1.202 | 11.81 (11.18) |
| 70 | CONVERGED, VERIFIED | 6 | 7 | 1.817 | 18.34 (19.61) |
| 100 | STAGNATION, then CONVERGED, VERIFIED | 6 + 6 | 23 + 9 | 2.562 | 63.73 (98.17) |

N = 10 to 70: `x_sha256` as in `series.json`. **Identity** (base tree against head, every `run_v2_compiled` of the W3, x08
and named f5/f6/f8 suites, 332 runs, and the coverage matrix's 56 cases): x, certificate and state documents, attempts,
counters and messages equal, but for the two runs of SCALE-A-5. F0 passes, M1 to M9.

**Runs that fail at the base and get the second start** (of those 388):

| Run | Before | After |
| --- | --- | --- |
| `test_row5_pb.py::test_f3_n2...[minus-1e-3]`, `[minus-denormal]` (fault injected into the first solve) | BOUND_BLOCKED, FAILED | CONVERGED, VERIFIED, x bitwise PB-B's (`prop`) |
| `test_w3_failed_run_typed.py::test_the_pre_step_1_start_fails_typed` | LINE_SEARCH_FAILED, FAILED | the same, every byte |
| E-F6-15 at N = 100 | STAGNATION, FAILED | CONVERGED, VERIFIED |

- **DECISION SCALE-A-1** *What "refused or failed in any way" catches.* `StatePointRefusedError`, `ValueError` (so
  `DomainError`, `V2RunRefusedError`, `PolicyScalesError`) and `ArithmeticError` out of the second start or solve report the
  first result. Any other exception is a defect and is raised. Alternative: `Exception`, which would hide defects.
- **DECISION SCALE-A-2** *Where a run says which start it used.* `V2CompiledRun.start_source`, typed `StartSource`, read from the
  attempts' `opening_source`. No bundle, certificate or state member carries a v2-compiled attempt record today, so a reader of
  the bundle alone cannot tell. A notice would need a new catalogued code: left to the design lane.
- **DECISION SCALE-A-3** *The script.* `solves` lists each solve's outcome, iterations and evaluations; iterations are summed over
  all solves. A second start's compile (about 2 s at N = 100) is in no part.
- **DECISION SCALE-A-4** *Code health.* `v2_compiled_run.py` debt 44.0 -> 45.0: it passes 2000 lines (2019, `huge_file`). The logic is
  in `v2_repropagation.py`; the rest is the call and the start's argument. Paydown: ST-V2b's split of the file.
- **DECISION SCALE-A-5** *F3-N2 tests one solve.* Its injection reaches the first call of the contract's `blocked` hook only, so the
  second start converges. The test switches the second start off and keeps every assertion. Isolated in one commit; the
  alternative, `BOUND_BLOCKED` out of `RETRY`, departs from D08-SCALE 5.1.

**Red at the base too, unchanged:** `test_parity.py::test_e_f6_20_the_parity_table_is_current_and_closes_nothing`,
`test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes`,
`test_t07_w5e_application_results.py::test_the_fixtures_are_what_real_responses_emit_today` (same digests on both trees).

## F6-INTEG (build lane, `opus-engineer`: the F6 packages and F4 merged into one head), 2026-12-23 (base 221dc180b)

Brief `docs/briefs/LINE07-F6-INTEG.md` (main checkout). **Position: part A is merged and committed; parts B, C and D are not
started** (list at the end of this section).

**Merges** (each `--no-ff`, in the brief's order): 56ffcc576 F6-FIX, 518d303ac F6-PUB, a93329979 ST-V2, 8e0e53bda X01-SEL,
7186136fc SCALE-A, f85e0b3b5 REL070-NOTES, ce6e68d81 F4 (with main and F5).

- **DECISION F6-INTEG-1** *`stream_table_unavailable` is gone.* ST-V2 serves every v2 bundle and refuses another format as
  `bundle_format_unsupported(<value>)`, so F6-PUB's code had no emitter left: catalogue entry and page section removed; its one
  test (`test_sl18f_3_...`) is ST-V2's two tests of the served table.
- **DECISION F6-INTEG-2** *`transport=True` on a v2 bundle is refused*, `construct_unavailable(stream_table:transport,
  unassigned)`. Main's X17-A3 reads v1 phases only, and before ST-V2 the whole table was refused for v2; ignoring the request would
  be a silent success. Alternative: transport cells for v2 phases (new work). Reversible by: the `if transport` in
  `stream_table_v2.from_bundle`.
- **DECISION F6-INTEG-3** *An unregistered method of an override is refused by its id*, `construct_unavailable(property_method:<id>,
  F4)`, as F6-PUB-2 does for the default. The two sides differed: F4 refused them as one `construct_unavailable(property_methods,
  F6-WO5)`. `tests/f4/test_bnd_plumbing.py` (WO-A 1) expects the two ids now; nothing is admitted that was refused.
- **DECISION F6-INTEG-4** *Documentation the merge made false is corrected in merge 6*: controllers on the public route, the
  stream table of `std.*` runs, plugin units (X01-SEL's text kept). The strict xfail of REL070N-F1 is a plain test.

**Moved on one side, changed on the other** (checked definition by definition against both parents, base = the merge base):

| Merge | Definition | Where the change is now |
| --- | --- | --- |
| 3 | `run_v2_compiled`'s report helpers moved to `v2_run_report.py` (ST-V2) | not changed on the other side |
| 5 | SCALE-A's `problem_on` and second start in `run_v2_compiled`, which ST-V2 split | `V2Compilation.again`, `_solved_from`, `run_v2_compiled`; `evidence_at` reads the compilation whose solve is reported |
| 7 | X17's `transport` in `stream_table._phase`, whose record ST-V2 moved to `stream_table_records.phase_record` | `stream_table._phase`, after `phase_record` |
| 7 | F4's `_boundaries`, `_notices`, `boundary_jumps` in `run_v2_compiled` | `compile_v2` (before the compile, same refusal order), `run_v2_compiled` after `certify` |
| 7 | F4's `property_methods`, `connections`, `_stream_slots`, `_evidence_points` in the evidence | `evidence_at` |
| 7 | F4's `producers` in `compile_units`' derived rows, which F6 moved to `_derived_rows` | `_derived_rows`, `_lowered_probes` |
| 7 | F4's `_TearSeeding.register` with a side key; F6's `mixture` with an `output`, `_xp_flow`, `_probe_t` | `register(..., output)`, `mixture(pid, inputs)`; every caller passes the stream's producer key |

**Semantic conflicts without a textual one** (merge 7; tests in `tests/f6/test_integration_methods.py`):
- `MethodAssignment.read` took `from.instance` of every connection: a `KeyError` on each run with a signal. It reads material
  connections only, and a derived signal probe's point `<c>#xp` is assigned its stream's producer's method (else such a run under
  an override would fail `method_not_assigned`).
- `_Verifier.pinned_residual` (F6) called `_point_rows` with F4's dropped argument.
- `stream_table_v2` read the removed `V2Evidence.method_id` and evaluated every stream by the default method: each stream is
  now evaluated by its producer's, and `property_method` and `convention` are that method's.
- `plugin_identity.selection_refusals` (X01-SEL) read the default method only: it reads the overrides' too.

**Measured at merge 6** (f85e0b3b5, exported tree): `coverage_matrix.py --check` clean, 56 cases VERIFIED; `f6_equivalence.py`
8 + 1 of 9 and step 2 4 of 4; `f6_parity.py --check` PASS; `f6_heat_capacity.py` 64 runs, none not verified. The files written
equal the committed ones byte for byte, so no run changed status between 221dc180b and merge 6. **At merge 7** (ac8efe340):
the same four results, and again every table byte for byte (56 VERIFIED, E-F6-5 8 + 1 of 9, E-F6-6 4 of 4). No status change.

**Left:** `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3` and `tests/x08` as a whole have not been run at merge 7 (eight files were:
152 passed and the one test of F6-INTEG-3, corrected since), and FR.1 row 2 (per-instance `overrides` admitted) has no row in
`tests/f6/test_preview_slots.py` yet;
B; C1 to C4 (C3's two tests already pass since merge 2; C4 is unmeasured); D (`COMPILER_SHA256_PIN` holds F4's 30962450 and the
PERF table's newest entry is F6-SATB's: both red); F0; the scaling run; the narrow tests; code health.

## F6-INTEG2 (build lane, `opus-engineer`: the undeclared-parameter refusal and the small items), 2026-12-23 (base 1ead665f)

Brief `docs/briefs/LINE07-F6-INTEG2.md` (main checkout). **Position: B and C1 to C5 are done; no pin moved.**

**B.** `units_v2.binding.admit` refuses a parameter that the manifest of a v2 unit (`std.*` or plugin) does not declare. The public
`validate` and the compiled entry both read `admit`, on the flattened revision, so an instance inside a template is held to it too.
- **DECISION F6-INTEG2-1** *The code is `parameter_unsupported(<instance>, <parameter>)`*, not a new one: it is what a template
  instance's unexposed parameter (F6-WO8) and a v1 unit's unknown parameter already have. Alternative: a new
  `parameter_unknown`, a second code for one fault. Reversible by: `_undeclared_parameters`. Its catalogue entry stays the stub it was
  (the refusal names the instance and the parameter); an explanation would move the catalogue digest.
- A string under an undeclared name was `parameter_quantity_invalid` at the compiled route's topology and nothing at `validate`; both
  now give the one code.
- Tests: `tests/f6/test_undeclared_parameter.py` (each route, a quantity and a string), one case in `test_public_constructs.py`
  (`std.pid`), one in `tests/test_x01_plugin_selection.py` (plugin unit). With the check switched off these six fail.
- **Committed documents, no finding.** Every member with `instances` in the 2425 tracked JSON, YAML and notebook files of `benchmarks/`,
  `examples/`, `docs-site/` and the fixtures: 193 distinct documents in `benchmarks/`, 11 with a v2 unit (`f5/fb04`, `w3`, `w3/panel/hr`,
  `w3/panel/pb` (7 in one file), `x08`), none in `examples/` (its v2 flowsheet, `heat-recovery.ipynb`, is built by code and is run by
  `test_doc_examples.py`); no undeclared parameter. Read without a record stack, only `f5/fb04` is admitted and the ten others are refused
  `component_unknown`, with or without B; their own suites run them on their stacks. The last test of the new file keeps the JSON files to it.

**C1.** `test_the_public_stream_table_of_the_plant`, by `get_stream_table`: COLD 330.00 K (1e-3), HOT 330.08 K (5e-3, the two decimals
stated), `hot/hx` -2258.8 W and `cold/hx` +2258.8 W (0.05 W, the file's own tolerance).
**C2.** `docs/briefs/REL070-notes-draft.md`: E-F6-15 is met, three places, and a bundle does not say which start was used.
**C3.** `tests/test_msg_docs.py` passes; the sections of `sink_rows_missing` and `sink_unread` are on the page since merge 2. Nothing changed.
**C4.** Debt of `v2_compiled_run.py`: 44.0 at 221dc180b, 41.0 at 1ead665f (ST-V2's split had already paid SCALE-A's rise), 33.0 now. At
1ead665f it had the new smell `huge_file` (2080 lines of code, limit 2000).
- **DECISION F6-INTEG2-2** *What moved*: the declared tears to a new `v2_tear_seeds.py` (`hint_seeds`, split in two for its
  complexity), the parameter readers to `v2_instances.py` (`parameter_value`, `parameter_refusals`, formerly with an underscore).
  `units_v2.binding` keeps importing them through `v2_compiled_run`, its one registered exception to the layers.
**C5.** FR.1 row 2 in `tests/f6/test_preview_slots.py`: one and two overrides admitted; an instance twice, an unknown instance and an
unregistered method refused.

**FINDING F6-INTEG2-F1** (repaired, test support only, its own commit). Five tests of `tests/f6/test_q5_a11.py` were red at 1ead665f:
`UNVERIFIED`, `controller_tolerance_missing(tic.saturated_high)`. Merge 7 kept both parents' call of `_label_scales` in
`tests/f6/sheet_method.py`, and F4's, without F6-FIX's saturated rows, came last. The product route was right.
**FINDING F6-INTEG2-F2** (red at 1ead665f with the same digests, no pin moved; for F6-INTEG3).
`tests/f6/test_template_run.py::test_a_revision_without_a_template_keeps_its_identity`: model version `...8923bbc0` against the pin
`...071a7d20`. It is not in the brief's list of expected reds; its cause was not looked into.

**Measured.** The 136 test files that use `std.*` units, `admit` or the compiled route: 2935 passed, 8 failed, the same 8 as at
1ead665f: the five of F1 (green since), F2, `COMPILER_SHA256_PIN` and the certificate digest of `test_perf2_reconstruct.py`.
Bitwise, base tree against head: start, solution and r0 of the hinted loop (`test_cycle_start.digests`), the states of FB-04 and of
the `std.pid` loop. `coverage_matrix.py --check` clean, 56 cases VERIFIED; `f6_equivalence.py` 8 (+ 1 `legacy_refused`) of 9 and
4 of 4. Not run: F0, the scaling run, `tests/test_t07_*`, `tests/test_t08_w2_*`, `tests/test_m07a_surface_chain.py`.

## F6-INTEG3 (build lane, `opus-engineer`: the served surface, one re-pin, the gate), 2026-12-23 (base 4a97dff1e)

Brief `docs/briefs/LINE07-F6-INTEG3.md` (main checkout). No file under `src/` changed.

**The surface.** Tool lists and all 40 resolved responses compared member by member, c31ebd9f against 4a97dff1e: three places
moved, one cause, `cycle_rule`'s second value (68d087c8, F6-SATB 1; ADR 0064 Amendment 11). `register_solve_policy`'s input
schema, `get_solve_policy`'s output schema and its resolved response. The stream table and the other packages move nothing served.
- Link **c_21** onto X17's c_20: `without_f6_cycle` (`tests/f6_cycle_schema_support.py`), served 724a4809 -> 01991c15; removed, the
  list is 724a4809 exactly. R4-G3: `get_solve_policy` alone, `SNAPSHOT_F6_CYCLE`; removed, it is F4's 3b6f1cec. Tests of the link, its control
  and the snapshot in `test_t08_w2_surface_digest.py`, `test_m07a_surface_chain.py`, `test_t07_w5e_application_results.py`.
- de241b22 (the v17-c3 harness's list, F8's 0.6 surface) is what the strip chain gives again; no record of the campaign was touched.
- **DECISION F6-INTEG3-1** *The link's register label is `F5-A11`* (ADR 0064 Amendment 11, Proposed), as PrISMa's is `PRISMA-A2`: its
  register entry is written with the amendment's card. Alternative: an R number now. Reversible by: the label in `scripts/m07a_rc.py`.

**F6-INTEG3-PIN** (one re-pin; cause: merge 7, F4's head c31ebd9f with main, F5 and X17).

| Pin | Old | New |
| --- | --- | --- |
| `COMPILER_SHA256_PIN` | a5192e85 (F6), 30962450 (F4) | 1d8b9be7 |
| PERF-2 F1 cold and replay | bb2deaa6 | 72d5b2da |
| PERF-2 F5D | e1982527 | f005da0e |
| PERF-2 F4 | de76bd51 | unmoved |
| FB-04 `BASE_MODEL_VERSION` (`test_template_run.py`) | 071a7d20 | 8923bbc0 |

- Two identities move: the compiler's modules (13 differ between merge 6 and the head) and the method rows' `implementation_sha256`
  (`composed.iapws95-v1` ba6fd3dd -> eac2a284, `cubic.pr-v1` 399a1f2f -> e9fd673b). The row enters `data_lock` and each unit's
  declaration (`sides[0].method_set_sha256`). That second path is F6-INTEG2-F2's cause: its test puts back the compiler's digest only.
- **Proof.** The head's code with merge 6's compiler digest and method rows forced gives bb2deaa6 (F1 cold), e1982527 and de76bd51, and all
  nine structure sources of FB-04 equal merge 6's. Merge 6 against the head: F1's certificates differ in `model_version` alone; x_sha256, checks_sha256 and every
  count are equal on the three cold samples (call-site line numbers and wall times apart). F1's replay was not forced (an exported tree inspects a
  bundle and does not solve it); at the head it has the cold run's digest. FB-04 with `data_lock` and the three `unit` sources of merge 6 is 071a7d20.

**Found besides the brief's list.** `test_t08_w2_recovery_edges.py::test_a33_the_bijection_holds` was red: `_recurrence`'s restart
(F6-SATB) had no row in `docs/recovery-edges.yaml`. It is edge E4's; label, trigger and its test (SAT.A8) added.

**Gates** (source as at 4a97dff1e, which no commit here changes). F0 PASS (M1 50/50 to M9 42/42). `coverage_matrix.py --check` clean, 56 cases
VERIFIED; `f6_equivalence.py` 8 (+ 1 `legacy_refused`) of 9 and 4 of 4; `f6_parity.py --check` PASS; `f6_heat_capacity.py` 64 runs, none not
verified. E-F6-15 (`f6_scaling.py`, one core through `jobrun`; the host had other jobs, load 7 to 12): compile **0.598**, iteration
**1.254**, limit 1.3, MET, 5 of 5 sizes VERIFIED, N = 100 with 3826 variables; information only: solve 1.448, start 1.198, certify 0.993.
Tests: `test_t07_*`, message pages, X06 HTTP and the surface chain 2451 passed, 28 skipped; `test_t08_w2_*`, F1 identity and PERF-2 187
passed, 8 skipped, and the recovery-edge test, green since; M02 and M04 schemas, `test_structure_v2.py` and `test_template_run.py` pass. Whole-tree ruff and mypy clean.
Code health at dc2f191e5: against 221dc180b PASS, debt 925.60 -> 886.60; against c31ebd9f **FAIL**, debt 823.50 -> 789.80 with 9 "new
architecture violation" lines, all imports of `expressions` (6) and `units_v2.templates` (3). Main's `.codehealth/config.toml` has no layer
entry for either module; the head's has both (F6-WO3, F6-WO8), and `codehealth arch` at the head lists none of the nine. So the diff appears to
judge the head by the base's layers (inferred, the tool's code was not read). Expect the same FAIL line at the merge into main.

## F6-WO9 (LINE07-F6-WO9): close-out (2026-12-23)

- **Part 1.** ADR 0065 Amendment 12, ADR 0062 F6-A1, ADR 0068 A5 (Proposed), ADR 0064 Amendment 11's numbering note.
  No Accepted text changed. Item 4 of Amendment 12 matches `application/v2_repropagation.py` (`RETRY` and the module
  docstring); no clause corrected.
- **Part 2b, L15** (DOCFIX's STOP). The text is generated from `benchmarks/t08/support_envelope.yaml`, so that row is
  edited too and `limitations.yaml` re-synced. Platforms as `docs-site/guide/limitations.md` gives them. Catalogue
  sha256 `dde87aec` (computed from the part-1 head's `src/`) -> `1a64d1ac`; the two `message_entry` fixtures change in
  that field only. `docs/support-matrix.md` and `docs-site/messages/limitations.md` re-emitted.
- **Part 2.** `evidence/F6/23fcbb3a1ac65c728d0d0dadfd7727ad30951fd7/manifest.json`: E-F6-1 to E-F6-22 pass, F6.F0 pass, 15
  limitations, status `tested`. At the code head: the exit-bearing test files 1193 passed, 1 xfailed, 0 failed (43 min,
  `jobrun`), then F0 PASS (M1 to M9). E-F6-15's slopes (0.598, 1.254) are F6-INTEG3's, not re-measured. `HARVEST_SIZE`
  (149, 1476, 205) -> (150, 1491, 205). The F6 slice manifest `ab11af66` is unchanged.
- **Part 3, preflight** (at 77b17bde3): registry, msg catalogue, doc pages, coverage matrix, `f6_parity.py --check`, F1
  identity, support envelope, harvest, ruff, format and mypy clean. `f6_equivalence.py` and `f6_heat_capacity.py` have no
  `--check` (the brief names it): run plain, 8 + 1 `legacy_refused` of 9 and 4 of 4; and with `--write`, no diff in
  `heat-capacity.json` (64 runs, none not verified). The manifest's two commands are worded so.

## F6-CI1 (orchestrator): CI 51264520546, one red test on macOS, 2026-12-23

`test_sat_a7_each_item_is_needed[tie]` failed on macos-latest only (1 of 22677 tests): with the fix left out, TH-R1 start 2 ended `VERIFIED`, because the vapour
amount at the landing is round-off and has the other sign there. No product code is involved: SAT.A1 (the rule in place) passes on that leg.
- **DECISION F6-CI1-1** *The tie control runs at a planted state*, `probe.control(1e-13)`: without the rule `FAILED` with exactly `phase_admissibility.P.inlet`, as registered, at each of
  beta = 5e-14, 9e-14, 1e-13, 1.1e-13, 2e-13, 5e-13; with it `VERIFIED` at each. Alternative: accept either end on macOS, which would control nothing. Reversible by: this commit.

`default-install` (no `server` extra) failed on one test of 22300, `test_public_controller_through_mcp`: it lacked the `importorskip("mcp")` every other MCP test has. Added; run with the extra and with
`mcp`, `anyio` and `fastapi` hidden. The preflight before a push had no such run: the hidden-extra run joins it (LINE07_DECISIONS LINE07-F6-CI1).
