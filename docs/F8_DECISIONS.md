# F8 build decisions (append-only)

Build-lane choices for package F8 (identity, replay and evidence v2) that ADR 0067 leaves open. ADR 0067 is Proposed;
the build follows its text as it stands (D1 to D12, the W1 P3 review edits applied). Where it is silent or ambiguous,
the reading taken is the one that changes no existing byte. Each line: `DECISION`, the choice, the alternative, and
where it lives. Each is revertible on its own. Batched for the package's one design-lane ruling round (CLAUDE.md,
agent budget).

## F8-WO1 (manifest v2 and schemas), 2026-11-27

Brief `docs/briefs/LINE06-F8-WO1.md`. Files: `src/openflowsheet/run/{manifest,manifest_v2}.py`,
`schemas/{run-manifest,bundle-v2,records-index,run-evidence}.schema.json`, `schemas/registry.json`,
`benchmarks/f8/numerical_policy_external.yaml`, `scripts/t08_numerical_policy.py` (`ADDENDA`),
`tests/test_f8_manifest_v2.py`, `tests/test_k05_replay.py`.

- **DECISION F8-WO1-1. D2's and D5's member shapes live in a new F8 schema, `schemas/bundle-v2.schema.json`, and
  `run-manifest.schema.json` reaches them by `$ref` (R-1032's structure); its top level is closed by
  `unevaluatedProperties: false` instead of `additionalProperties: false`.** D2 puts `data_lock_sha256` at the
  manifest's top level, and `run-manifest` is in `T08-numerical-policy-v2`'s domain: declared there, the name is an
  unclassified `sha256` name and ADR 0025 A1(d) fails (`t08_numerical_policy.py --check`). A bare `$ref` cannot help
  for a top-level key, so the key is declared in the `$def` `data_lock` of `bundle-v2` and joined by `allOf`;
  `additionalProperties` would then refuse it, `unevaluatedProperties` (draft 2020-12) keeps the object closed to
  every other key. `environment` keeps `additionalProperties: false` (its new key `registry` carries no `sha256`).
  Every v1 manifest validates as before (52 committed 0.3.0 manifests and the K05 fixture, in
  `tests/test_f8_manifest_v2.py`); an unknown key at the top level or in `environment` is still refused (tested).
  Measured: `--check` passes with v2's bytes `6b449911…` unchanged; deleting `data_lock_sha256` from F8's addendum
  makes it fail with "(f8) unclassified sha256 names: ['data_lock_sha256']". Alternatives: add the names to v2's
  `exact_sha256` (changes a registered policy's content; R-1032 rejected (a) and (c) for the same case); a separate
  `run-manifest-v2.schema.json` (departs from D2's "`run-manifest.schema.json`, optional members").
  **Design-lane question** (schema structure under ADR 0025 D2.3).
- **DECISION F8-WO1-2. F8's numerical-policy addendum `F8-numerical-policy-external-v1`**
  (`benchmarks/f8/numerical_policy_external.yaml`, appended to `ADDENDA`): schemas `bundle-v2`, `records-index`,
  `run-evidence`; new exact names `data_lock_sha256`, `snapshot_sha256`, `recorded_registry_sha256`,
  `current_registry_sha256`. `registry_sha256` (F1), `sha256` (v2) and `source_sha256` (F3) keep their classes.
  `run-evidence` holds no `sha256` name yet; it is listed so that WO4's `record_sha256` lands in F8's table.
- **DECISION F8-WO1-3. `RunManifestV2` requires `data_lock_sha256`, `extensions_used` and `environment.registry`;
  `run_kind` and `documents` are optional (absent when `None`).** D2 makes every member optional in the schema,
  which stays so (no conditional `if bundle_format then …`): a v2-compiled run always has a lock, a registry and a
  used set (D3's layout carries `data-lock.json` and `registry-snapshot.json`), while `run_kind`/`documents` are
  ADR 0066's (0.8). `extensions_used` must arrive sorted by (kind, id, version key) with each (kind, id, version)
  once, or the constructor refuses it (`extensions_used_rows` builds it so from `Registered` descriptors).
  Alternative: all members optional in Python too, or a `dependentRequired` in the schema.
- **DECISION F8-WO1-4. `run-evidence.schema.json` is the envelope (brief): the top level, `verification`,
  `validation` and `optimality` are closed and typed from D6; a validation entry and an extension row are open
  objects, their members F8-WO4's (with F4-WO4, after 0.6).** Notices are `{code, params}` as `Coded.as_document`
  writes them. Alternative: type the entries from D6's prose now (types such as `uncertainty` and `origin` are not
  fixed by D6, and a closed shape would bind WO4).
- **DECISION F8-WO1-5. `records-index.schema.json` has exactly D3's members (no format id); `assessment` is ADR 0061
  D11's enum by `$ref` to `record-results.schema.json#/$defs/effective_rights`; `conditions` is string or null.**
  Alternative: a `records_index_format` const as the other v2 documents carry (D3 shows none).
- **DECISION F8-WO1-6. The `forced_replay` refusal is `run.manifest_v2.refuse_reserved_mode(report)`**, which raises
  `ReplayModeRefusedError` carrying `construct_unavailable(forced_replay, TX)` (`RESERVED_REPLAY_MODES`). It is a
  reader-side check before schema validation; `run/replay.py` and `ReplayReport` are untouched (WO3 dispatches). No
  catalogue code is added: `construct_unavailable` exists (ADR 0058 C3: WO1 raises no new code).
- **Note F8-WO1-7.** `tests/test_k05_replay.py`'s exclusion walk asserted `set(full) - set(structural) ==
  NON_STRUCTURAL`; with `bundle_format` listed it now asserts that a v1 manifest has no `bundle_format` and that the
  excluded keys present are `NON_STRUCTURAL - {"bundle_format"}`. `scripts/k05_evidence_manifest.py` lists
  `sorted(NON_STRUCTURAL)` in a K05 evidence manifest when rerun; committed evidence is untouched.
- **STOP F8-WO1-8. `replay-report.schema.json` (Amendment 12: `forced_replay` in `mode`, `registry_comparison`,
  `data_availability`) is not changed: it moves served digests.** Probe at `6209110b` (not committed): adding only
  the enum value `forced_replay` fails 39 of the 85 surface tests (`test_t07_w5e_application_results.py`,
  `test_t08_w2_surface_digest.py`, `test_m07a_surface_chain.py`): R4-G3 (`reproduce` `8e62572a…` -> `f65aba0a…`, and
  `get_job`, `cancel_job`, `get_job_result`, which embed the report) and the MCP served digest (F2's `9a4b4eb3…`), so every chain link fails. The
  member shapes are ready in `bundle-v2.schema.json#/$defs/{registry_comparison,data_availability}` (tested);
  wiring them is two `$ref`s and the enum value, plus the registration of the move (a `without_f8` strip, new
  snapshot constants and a chain link). The link number is the orchestrator's (X06 holds `c_12`, R-1073).
- **STOP F8-WO1-9. `job.schema.json`'s artifact kinds (D3) are not added: they move the R4-G3 snapshots.** Probe at
  `6209110b` (not committed): appending one kind (`data_lock`) to `artifact_ref.kind` fails 7 of the 85 surface
  tests, all in `test_t07_w5e_application_results.py` (R4-G3 `solve`, `submit_job`, `get_job`, `list_jobs`,
  `list_job_events`, `wait_job`, `cancel_job`, `get_job_result` and the `without_<pkg>` decompositions); the MCP
  served digest does not move (MCP serves J5's consumer reading, the enum opened). Adding the kinds also needs
  `jobs/model.py`'s `ArtifactKind` and `ARTIFACT_FILE_NAMES` (D3 names `data-lock.json`, `registry-snapshot.json`,
  `records-index.json`, `run-evidence.json`; `record` and `decision_record` are per instance, `None`;
  `exchange_record`'s name is not given by D10).
- **Note F8-WO1-10. Pre-existing reds, not F8's.** `tests/test_v03_semantic_roles.py` `test_a29`, `test_a31_a`,
  `test_a31_b` fail at the branch point `df796cc2` as at the WO1 head (`crystallizer.yaml` refused
  `capability_unknown(probe.*)`, `revision_v2/lower.py` names the role): wp/F2's, F2-WO6c's territory.

### F8-WO1 gate numbers (SMM-TR09, 2026-11-27)

Commits `6209110b` (NON_STRUCTURAL), `a236a064` (schemas, addendum; WO1-1, WO1-2), `ea6503eb` (`manifest_v2.py`, tests).
- F0 (`scripts/corpus_identity.py --check`, own detached worktree): PASS at `6209110b` and at `ea6503eb`, both
  M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
- `t08_numerical_policy.py --check`: PASS, v2 bytes `6b449911…` unchanged.
- Battery 1 (144 files that touch `schemas/` or `run/`, before the pin fixes): 5945 passed, 56 skipped, 6 failed: the
  three v03 reds (WO1-10), `test_x05_lock::test_a12` and `test_m05_study_record::test_the_m05_addendum…` (pins, fixed in
  `a236a064`), `test_m07_journey::test_a21` (the tree was dirty during the run; green on the committed tree).
- Battery 2 at `ea6503eb` (the surface suites `test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain` 34, and
  `test_f8_manifest_v2` 34, `test_k05_replay` 30, `test_k05_schemas` 14, `test_f2_amendment9` 124, `test_x05_lock` 50,
  `test_m05_study_record` 211, `test_m07_journey` 111, `test_package_imports` 24, `test_v03_semantic_roles` 20):
  2936 passed, 28 skipped, 3 failed (the v03 reds only). No served digest moved.
- ruff check, ruff format --check (1347 files), mypy `src` (368 files): clean.

## F8-WO1b (STOPs F8-WO1-8 and F8-WO1-9 built as surface link c_13, R-1076), 2026-11-27

Brief `docs/briefs/LINE06-F8-WO1b.md`. Files: `schemas/{replay-report,job}.schema.json`,
`src/openflowsheet/application/jobs/model.py`, `tests/f8_schema_support.py` (new), `scripts/m07a_rc.py`,
`tests/test_{m07a_surface_chain,t07_w5e_application_results,t08_w2_surface_digest}.py`, `docs/decision-register.md`
(R-1076 only).

- **DECISION F8-WO1b-1. `exchange_record`'s file name is `None` (named per instance), as `record` and
  `decision_record`.** ADR 0067 D10 names no file. Alternative: `exchange-record.json`. Revertible by one line in
  `ARTIFACT_FILE_NAMES`; file names enter no schema and no digest.
- **DECISION F8-WO1b-2. D3's seven kinds are appended at the end of `artifact_ref.kind` and `ArtifactKind`, in D3's
  order (`data_lock`, `registry_snapshot`, `records_index`, `record`, `run_evidence`, `decision_record`,
  `exchange_record`); `forced_replay` is appended at the end of `mode`'s enum.** The additive F2 pattern
  (`without_f2` cuts an enum's tail). The enum's and the report's descriptions are unchanged. Alternative: sorted
  insertion (would break the tail-cut decomposition).
- **DECISION F8-WO1b-3. `registry_comparison` and `data_availability` are bare `$ref`s by absolute URI,
  `https://github.com/frankp/process-runtime/schemas/bundle-v2.schema.json#/$defs/<name>`.** `replay-report`'s `$id`
  has the other base (`raw.githubusercontent.com/.../clearsheet/main/schemas/`), so the relative
  `bundle-v2.schema.json#/$defs/...` the brief names would resolve to an id no schema has. Neither is in `required`
  (D5: absent for v1 bundles). D5's `decision_comparison` (TX) is not added. Python `ReplayReport` and
  `ReplayMode` are untouched (WO1-6; WO3 dispatches). Alternative: a relative `$ref` after moving one `$id` (moves
  every digest that resolves either schema).
- **DECISION F8-WO1b-4. R-1076's entry is not on wp/F8 (branched before it landed on `main`): main's text is copied
  after R-1072 with only its Evidence cell filled**, so `test_f8_link_c_13_is_f8s_strip_and_digest` reads it as the
  c_11 test reads R-1072. At the merge into `main`, keep main's entry in place with this Evidence cell (the register
  will conflict on its tail). Alternative: no register check in the c_13 test.
- **Note F8-WO1b-5.** `without_f8` recognises a replay report by its member `verdict_changed_near_threshold` (no
  other schema has it) and drops the two members; it cuts `forced_replay` only from the exact four-value mode enum
  and the seven kinds only from an enum that ends in them. On the served list only `get_job_result`'s
  `replay_report` moves; the job kinds reach R4-G3 alone (MCP serves the kind enum opened, J5).
- **Note F8-WO1b-6.** `jobs/runner.py`'s `KIND_OF_FILE` now also maps `data-lock.json`, `registry-snapshot.json`,
  `records-index.json` and `run-evidence.json`; no v1 bundle or job directory holds these names, so no v1 import or
  producer path changes. WO2's writer relies on it.
- **Note F8-WO1b-7.** `tests/test_m07a_surface_chain.py`'s positional controls count one more passing row before
  each inner link (c_13 is now the first item-2 row); the c_11 control carries `L11` so that it fails at c_11's strip,
  not at item 1. F2's decompositions in the three surface tests now strip F8 first (`without_f8`, `strip_f8`).

### F8-WO1b gate numbers (SMM-TR09, 2026-11-27)

Commits `f2ab3db3` (schemas, `ArtifactKind`, `without_f8`, c_13, re-pins, R-1076 entry), `9cefd000` (M02's and M04's
decompositions strip F8 first).
- Served MCP digest: F2's `9a4b4eb3…` -> `F8_SERVED_SHA256` `c11d38778d2f8aba8240a6a2b5ee9d9e1e7b93c5c6fae4cc40ca82177cb50ddd`
  (`D_13`); `without_f8(served)` = `9a4b4eb3bd9f28e6…` exactly; only `get_job_result` moved.
- R4-G3 re-pins (`SNAPSHOT_F8`, old -> new; `without_f8` returns each to its old value exactly):
  `solve` `e7f66229…` -> `c1689978…`; `reproduce` `8e62572a…` (b13d556) -> `2251b1df…`; `submit_job` `9a6b2d26…` ->
  `2821206f…`; `get_job` and `cancel_job` `8d01b63a…` -> `8026df21…`; `list_jobs` `c7bb7114…` -> `44153df8…`;
  `list_job_events` `751ec851…` (OPT) -> `899d4dab…`; `wait_job` `fd16741d…` -> `75137a9d…`; `get_job_result`
  `866c3ca9…` -> `bddb2dd5…`. Old values are X04's unless marked.
- F0 (`scripts/corpus_identity.py --check`, own detached worktree at `f2ab3db3`): PASS, M1 50/50, M2-M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42.
- Surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`; 62 files): 2325 passed, 28 skipped, 0
  failed. Per file: `test_m07a_surface_chain` 36, `test_t07_w5e_application_results` 39, `test_t08_w2_surface_digest`
  14, `test_t07_types` 113, `test_t07_w1f_followup` 11.
- `test_f8_manifest_v2` 34, `test_k05_replay` 30, `test_k05_schemas` 14, `test_m02_schemas` 23, `test_m04_study_job`
  10; 26 files touching job or replay schemas: 634 passed, 4 failed before `9cefd000` (the three v03 reds, WO1-10;
  `test_m04_study_job::test_a42`, fixed by `9cefd000`); 8 digest-dependent files (`test_f1_operations`,
  `test_f3_operations`, `test_m02_schemas`, `test_m04_study_job`, `test_m07_v0_2_gate`, `test_m07_rc_records`,
  `test_rel_ci_release_rc`, `test_t08_w4_rc`): 314 passed.
- ruff check, ruff format --check (1348 files), mypy `src` (368 files): clean.
- Left over: ADR 0019's Amendment 12 pointer paragraph (as F2's Amendment 9 one); `ReplayReport`/`ReplayMode` in
  Python and D5's `decision_comparison` (TX) are WO3's and TX's.

## F8-WO2 (bundle writer v2, test-only factory), 2026-11-27

Brief `docs/briefs/LINE06-F8-WO2.md`. Files: `src/openflowsheet/run/bundle_v2.py` (new),
`tests/f8_bundle_v2_support.py` (new, the factory), `tests/test_f8_bundle_v2.py` (new). `run/bundle.py`
is untouched (D3).

- **DECISION F8-WO2-1. The factory derives a v1 revision's lock and `extensions_used` itself (test-only).**
  A v1 run resolves nothing through the registry (`usage()` records an empty set for TH-C1, GP-C1 and
  SYN-001-nominal, measured), and no `src/` function maps a v1 revision to ADR 0060 D8's references or to
  a lock. The factory takes: components = `component_set.components` in revision order, each the record
  of that id in the legacy file `record_source` names (committed legacy index); parameter sets = every
  `parameter_set` record of that file (`build_lock` checks D5's matching); methods = one row, the
  revision's provider (`component_basis(...).provider_id`); references = each instance's `unit_model`,
  that `property_method`, `connection_definition nTP-v1`, `record_type component` (and `parameter_set`
  when the lock holds one), `data_source legacy-yaml`, each at its highest registered version. The real
  derivation belongs to the v2 compile (F6/F8-WO6) and WO3's usage cross-check. Alternative: the
  `usage()` set (empty for v1 runs). Revertible by editing `tests/f8_bundle_v2_support.py` only.
- **DECISION F8-WO2-2. The `methods` row's substream is `mixed`** (the id v2 fixtures give the one mixed
  substream of an `nTP-v1` material). A v1 revision names no substream. Test-only (`SUBSTREAM`).
- **DECISION F8-WO2-3. The writer refuses, never overwrites, a manifest whose `data_lock_sha256` or
  `environment.registry` disagrees with the lock and snapshot it is given (`BundleError`)**, and refuses a
  caller artifact that takes a D3 name. `data_lock_sha256` is R0 and the run's, so a silent fix would
  change identity at write time; the `artifacts` index is still built from the bytes written, as in v1.
  `run-evidence.json` (D6) is not written: F8-WO4's (out of 0.6).
- **DECISION F8-WO2-4. E-F8-3's referenced records come from the test's own project register.** Every
  corpus source is `permitted` in the repository register (the `legacy.s10` seed `unknown` is overridden
  by the later row "NOTICE Wilson block", 2026-10-29), so no corpus case references a record. Before
  GP-C1 is recorded, `RecordStore.append_rights` adds record-scoped project rows (D11's first precedence
  row) to the test's in-memory project store: `refused` for `S10-wilson-ig-real-v1`'s source, `unknown`
  for C2H5OH's. The bundle then embeds CH3OH and H2O and references the set and C2H5OH. The re-assessment
  test flips them (set and C2H5OH `permitted`, H2O `refused`) in a fresh stack and rewrites; a second
  test appends a whole-source `refused` repository row for TH-C1's `legacy.s05`. Alternative: edit the
  package register (shipped data; not the test's to change).
- **Note F8-WO2-5. `verify_bundle` (v2) reuses `run/bundle.py`'s private cross-checks**
  (`_cross_check_solution_state`, `_cross_check_solve_path`) for the v1 artifacts a v2 bundle carries;
  D3 keeps `bundle.py` untouched, so they are imported, not moved. It adds D3's checks: the lock and the
  snapshot hash to the manifest's values, the index names exactly the lock's records, the record files are
  exactly the embedded entries and each hashes to its own SHA (a forger who rebuilds the index and both
  self-hashes is still caught; tested).
- **Note F8-WO2-6. For WO3.** The v1 `read_manifest` fails on a v2 manifest with `TypeError` at
  `Environment(registry=...)`, before its unknown-member `BundleError`; D5's dispatch must test
  `bundle_format` before calling it (pinned by `test_the_v1_reader_does_not_read_a_v2_bundle`).

### F8-WO2 gate numbers (SMM-TR09, 2026-11-27)

Commits `da02b48a` (`run/bundle_v2.py`), `5e11abb9` (factory and tests).
- F0 (`scripts/corpus_identity.py --check`, own detached worktree at `5e11abb9`): PASS, M1 50/50, M2-M5 61/61,
  M6 85/85, M7 52/52, M8 105/105, M9 42/42.
- `tests/test_f8_bundle_v2.py` 21 passed (E-F8-2: 9 incl. the two-case parametrisation; E-F8-3: 7; writer 2;
  E-F8-10 2; D4 no-network 1). Mutation controls (not committed): embedding forced `True` fails 3 E-F8-3
  tests; dropping the record-name hash check fails the forged-index test; dropping `_cross_check_v2` fails 3
  E-F8-2 tests.
- Battery (`test_f8_bundle_v2` 21, `test_f8_manifest_v2` 34, `test_k05_replay` 30, the 62 surface files,
  `test_v03_semantic_roles` 20, `test_f3_lock_rights` 16, `test_package_imports` 24): 2467 passed, 28 skipped,
  3 failed (the three v03 reds, WO1-10). No served digest moved (surface suites green, no re-pin).
- ruff check, ruff format --check (1351 files), mypy `src` (369 files): clean.
- Left over: `run-evidence.json` (D6, WO4); replay of a v2 bundle and the dispatch (WO3).

## F8-WO3 (replay of a v2 bundle), 2026-11-27

Brief `docs/briefs/LINE06-F8-WO3.md`. Files: `src/openflowsheet/run/{replay,replay_v2,bundle_v2}.py`,
`src/openflowsheet/messages/catalogue/replay.yaml` (new), `docs-site/messages/refusals.md`, the two `message_entry`
fixtures, `tests/f8_bundle_v2_support.py`, `tests/test_f8_replay_v2.py` (new), `scripts/f8_v1_replay_reports.py` (new),
`tests/fixtures/f8/v1-replay-reports.json` (new).

- **DECISION F8-WO3-1 (the step-7 premise). D5 is met as written for the factory's bundles; the rerun provably does
  not need the embedded records.** Measured: the recorded revision (GP-C1, TH-C1) is a v1 document; its binder reads
  the packaged legacy YAML its `component_set.record_source` names and consults no record store, and `usage()` records
  nothing during the rerun (empty set, both cases). Step 7's order is built (`replay_v2.served_stack`: the embedded
  records, identity rule re-applied, before the local project and legacy stores) and handed to callers (`rerecord`
  writes through it); a v1 rerun does not read it. That it needs nothing else is shown by
  `test_e_f8_4_the_rerun_reads_the_records_the_bundle_embeds`: for every record the lock names, the shipped legacy
  files as imported (`LegacyStore(available_records)`, F3-WO3's drift-checked import) hold the same bytes as the
  bundle's `records/<sha>.json`, so the rerun reads exactly the locked data. E-F8-4's "embedded, the replay runs and
  matches" is a replay with a local store holding no record: step 6 resolves every SHA from the bundle (GP-C1
  embedded 4, TH-C1 1, from_store 0), the rerun runs, `exact_replay` / `MATCH`. Not exercisable in 0.6: a rerun whose
  binder reads the served stack (a v2-compiled document; F6, F8-WO6). **Design-lane question** (with the package's
  ruling round): accept this reading, or require WO6 to add a rerun that reads the served stack.
- **DECISION F8-WO3-2. `extension_use_undeclared(<kind>, <id>)` is listed in `differences`, not `reasons`**, so the
  verdict follows from the comparison as every other step-7 finding does. D5 names the code and the verdict, not the
  member. Alternative: `reasons` plus a forced `MISMATCH`.
- **DECISION F8-WO3-3. An unknown `bundle_format` is checked before the v2 reader runs, and step 1 for it re-hashes
  only what every format indexes** (each file under `artifacts/` against the manifest's `artifacts` map; unexpected
  files counted); report: `inspected_archived_results` / `NOT_RUN`, the one reason
  `bundle_format_unsupported(<value>)`, the raw recorded `environment`, no Amendment 12 member. The v2 reader refuses
  any other value, so its `verify_bundle` cannot run. Alternative: integrity "not checked" (`ok: false`).
  *Amended by F8-FR item 3 (review F8 S1):* when that check fails the reasons are
  `(FAILED_INTEGRITY, bundle_format_unsupported(<value>))`, step 1's first as D5 accumulates them; an `artifacts`
  member that is not an object indexes nothing (every file `unexpected`).
- **DECISION F8-WO3-4. "A changed built-in of the running distribution" is a used row whose current registry entry
  has `origin: builtin`** (the recorded origin is not consulted). Alternative: built-in on both sides.
- **DECISION F8-WO3-5. A rerun without a usage set (a plain `Rerun`) does not match:** `differences` gets
  `replay_v2.NO_USAGE`. Step 7's cross-check cannot be skipped silently. `RerunV2(Rerun)` adds `usage`; `Rerun` and the
  v1 path are untouched. As in v1 the rerun is the caller's, made before `replay` is called.
- **DECISION F8-WO3-6. E-F8-5's test-only registry is `edited_registry`**: a shallow copy of the process registry
  whose `_entries` map has named descriptors replaced by `dataclasses.replace` (`self_sha256` `0…0`; plus
  `origin: installed` for the non-built-in case) or removed (`extension_unavailable`); `snapshot()` and
  `registry_sha256` then follow from the copy. `replay_v2` compares the recorded rows with `registry.snapshot()` only.
- **DECISION F8-WO3-7. Reasons accumulate in D5's step order** (integrity, policy, environment, extensions in
  `extensions_used` order, data by SHA); steps 3 to 6 are all evaluated before the decision, so every reason is listed.
  An unknown policy is `NOT_RUN` as in v1. `no rerun was supplied` is appended as v1 does. A changed built-in turns
  an `exact_replay` into `compatible_reproduction`; any other mode stays.
- **DECISION F8-WO3-8. The local store `replay_v2` resolves from, when the caller names none, is an empty project
  store over the installation's legacy records** (`LegacyStore(available_records)`); `run.replay.replay`'s dispatch
  uses this default. Alternative: a project store argument on `replay` (changes the v1 signature).
- **DECISION F8-WO3-9. `ReplayMode` gains `forced_replay` and `ReplayReport.__post_init__` refuses it**
  (`refuse_reserved_mode`, WO1-6); `registry_comparison` and `data_availability` are optional members, absent from a
  v1 report's document. The comparison loop of `run.replay` is reused by `replay_v2` through its private helpers
  (`_as_recorded`, `_verdict_drift`, `_is_verdict_only`); the v1 loop is not refactored (the brief's one dispatch).
- **DECISION F8-WO3-10. Catalogue: the four codes WO3 emits, in a new `catalogue/replay.yaml`, all `refusal`,
  `complete: true`:** `bundle_format_unsupported` (`not_supported`, gap), `extension_unavailable` and
  `extension_changed` (`input`), `extension_use_undeclared` (`bug`, as the ADR marks it). Step 6 reuses
  `data_unavailable` and `store_object_corrupt`. `platform_reference_used` (WO5), `record_referenced`,
  `forced_replay_divergence`, `not_rechecked`, `cache_bypassed` are left to the work orders that emit them.
- **Note F8-WO3-11. `bundle_v2._cross_check_v2` (WO2) raised `KeyError` on a lock without D10's members; it now
  reports the lock tampered** (`d16da4f0`). *Corrected by F8-FR item 1 (review F8 M1):* that did not make step 1
  raise-free; a records index or lock that does not parse, or an index not of D3's shape, still raised
  (`JSONDecodeError`, `AttributeError`, `KeyError`). Since F8-FR item 1 both are parsed under `try` and shape-checked,
  and step 1 reports them tampered.
- **Note F8-WO3-12. Re-record tool:** `f8_bundle_v2_support.rerecord(bundle, directory, local, registry=...)` reruns
  a registered v2 case's recorded revision (`V2_CASES`) and writes a new v2 bundle with the bundle's own lock, its
  records served from the bundle first, under the given registry. Tested: after a built-in changed on purpose the
  old bundle replays `compatible_reproduction` with `extension_changed`, the re-recorded one `exact_replay` / `MATCH`
  with the same `data_lock_sha256` and `artifact_r0_sha256` (its `structural_sha256` moves with `extensions_used`).

### F8-WO3 gate numbers (SMM-TR09, 2026-11-27)

Commits `d16da4f0` (integrity fix), `a9534610` (catalogue, doc page, digest re-pin), `a269aabc` (`replay_v2.py`, dispatch,
Amendment 12 members), `1b3b55f2` (tests, re-record tool, E-F8-1 expectation).
- E-F8-1 expectation: computed at `ddac950f` (detached worktree; `run/{replay,bundle,compare,identity}.py` identical to
  the branch point `df796cc2`) with `scripts/f8_v1_replay_reports.py`: 52 bundles x 4 scenarios (inspect: 52
  `exact_replay`/`NOT_RUN`; self: 8 `MATCH`, 44 `MISMATCH`; other_platform: `compatible_reproduction` 8/44;
  changed_lock: 52 `inspected_archived_results`/`NOT_RUN`); `--check` at the head: PASS, 0 reports moved.
- Catalogue digest re-pin (the two `message_entry` fixtures, `t07_schema_fixtures.py --write`): `2b22709239d0c823…`
  -> `4ca46ea400613968f4f9c2efac2bf198ba6c5668a0a0a4ea4b35509c0c5db76d`. No other fixture or served digest moved.
  `msg_catalogue.py check`: PASS, 456 entries, G1/G2 0 missing.
- F0 (own detached worktree at `1b3b55f2`): PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
- `tests/test_f8_replay_v2.py` 38 passed (two cases where parametrised). Mutation controls (not committed), each
  KILLED: E-F8-1 a v1 report gains `data_availability: null` (2 fail); E-F8-4 SHAs walked in reverse (1), embedded
  records not resolved from the bundle (5); E-F8-5 every changed extension treated as built-in (2), unused differences
  not counted (2); E-F8-6 usage cross-check skipped (4); an unknown format read as v2 (2).
- Battery (`test_f8_*` 93, `test_k05_replay` 30, the MSG suites, the surface suites, `test_v03_semantic_roles`,
  `test_doc_pages`, `test_t08_adr0025`, `test_opt_replay`, `test_m02_wo10_coupled`, `test_m02_experiment_job`,
  `test_m04_study_job`, `test_m07_journey`, `test_k05_schemas`, `test_x04_messages`, `test_x07a_*`, `test_x05_lock`,
  `test_f1_operations`, `test_f3_operations`, `test_package_imports`): 3081 passed, 28 skipped, 3 xfailed, 3 failed
  (the three v03 reds, WO1-10).
- ruff check, ruff format --check (1354 files), mypy `src` (370 files): clean.
- Left over: a rerun that reads the served stack (v2-compiled documents, F8-WO6); the ADR's other new codes (their
  work orders); ADR 0019's Amendment 12 pointer paragraph (from WO1b).

## F8-WO5 (orchestrator, 2026-11-27)

- **DECISION F8-WO5-0 (orchestrator). The X07a ruling's ADR 0067 D7 errata E-D7-1 to E-D7-5
  (`docs/X07a-platform-ruling.md` section 5.2, "fold in before ADR 0067 is accepted") are folded into D7, the build
  table row 5 and open question 5 before WO5 is briefed.** Consequences for WO5: platform ids are ADR 0060 D2's
  spelling of ADR 0007 D3.3's registered set (`REGISTERED_PLATFORMS`, `run/replay.py:61`); a per-platform record exists
  only for a registered platform other than the reference `linux-x86_64`; there is no ADR 0025 layout, so
  `<case>.<platform>.json`. Goes on the ADR 0067 acceptance card as an edit before acceptance. Alternative: brief WO5 on
  the unamended text. Reversible by: reverting this docs commit.

## F8-WO5 (per-platform reference records, ADR 0067 D7, exit E-F8-8)

- **DECISION F8-WO5-1. Reference record accessor:** no reference-shaped record with per-platform siblings exists in the
  repository (`tests/fixtures`, `benchmarks`: the sweep finds 0 cases; the only `"artifacts"` carriers are M06 store
  exports, a different shape). The brief's shape `{"artifacts": {...}, ...}` is taken as written; one accessor,
  `platform_refs.record_artifacts`, is the only place that names the key. Reversible by: changing that function.
- **DECISION F8-WO5-2. Notice parameter name:** `platform_reference_used` has one parameter, `platform` (type `text`),
  rendered `platform_reference_used(<id>)` by `replay_v2.coded_reason`. Family `notice`, kind `notice` (as the entries
  of `notices.yaml`), in `replay.yaml` after the WO3 entries; doc page `docs-site/messages/notices.md`.
- **DECISION F8-WO5-3. Tests use the v1 policy id (`V1_POLICY_ID`):** v2 policy refuses a solution state without
  `variable_kinds`; the selection logic is policy-independent, and the moved float differs under v1.
- **DECISION F8-WO5-4. R0 mutation in the invariant test is an id** (`solve-plan.json` `inner_row_ids[0]`): a solver
  counter change is not R0 (only `counters` listed by `_solver_counters` are, and GP-C1's change did not move it).
- Catalogue digest re-pin (the two `message_entry` fixtures, `t07_schema_fixtures.py --write`):
  `4ca46ea400613968f4f9c2efac2bf198ba6c5668a0a0a4ea4b35509c0c5db76d` ->
  `bbdcfb51ae0d95785f91507b1596fefa5753e6c6ab55ad7b49147afd92516d0d`. No other fixture or served digest moved.
- Mutation controls (not committed), each KILLED: `select_reference` ignoring the record (2 fail); invariant skipping
  R0 (1); invariant skipping `reference_sha256` (1); loader skipping the self-hash check (1).

## F8-WO5 Opus review (build lane, 2026-11-27; review of 369150d3..dcf4b89f)

- **DECISION F8-WO5-R1. The loader refuses what spec 4's "validates the above" covers but `dcf4b89f` let through as a
  `TypeError`, `ZeroDivisionError` or silent acceptance:** a file not named `<case>.<platform>.json` for its own `case`
  and `platform` (spec 2; a record copied to another case or platform was selected and its notice named the file's
  platform, not the record's); a departure value that is not a number, a bound <= 0, a non-boolean `near_threshold`; a
  non-string `platform`. The self-hash check now precedes the file-name check (a tampered `case` reports
  `bad self_sha256`). Non-finite numbers need no check of their own: the self-hash's canonical JSON refuses them
  (`CanonicalizationError`, a `ValueError`). Alternative: spec 4's list only. Reversible by: reverting the commit.
- **DECISION F8-WO5-R2. `invariant_problems` reports per-platform records without their reference record** (`all_cases`
  derives the reference path from a per-platform file; before, a missing one raised `FileNotFoundError` in the sweep).
- **DECISION F8-WO5-R3. Point 2 measured (GP-C1, `/home/eajfpeters/.cache/line06/f8-wo5r/r0probe.log`):
  `r0_projection` is right about counters; F8-WO5-4's reason was imprecise.** GP-C1 has 6 events; the counters are
  cumulative and the projection carries the last event's three solver counters (`identity.py:84-85`), here
  `residual_calls 1, jacobian_calls 0, factorizations 0`. +1 on `residual_calls`, `jacobian_calls` or `factorizations`
  of the last event (`solve_closed`) moves `r0_sha256` (3/3); +1 on `property_calls`, `requested_evaluations`,
  `cache_hits` there does not (ADR 0007 D1 "recorded, not reproducible", D5.3); +1 on any counter of event 0 does not.
  No FINDING on the replay path. The R0 invariant test now changes an id and the last event's `residual_calls`
  (acceptance 3: "an id or a counter"). Event `message` is outside `_event_r0` by R-104, not an omission.
- **DECISION F8-WO5-R4. F8-WO5-3 answered: a v2-policy case is cheap.** `declared_kinds(select_route(revision)
  .binding.spec)` (as `f8_bundle_v2_support.rerun_v2` does) gives GP-C1's 32 kinds; `test_selection_under_the_v2_policy`
  runs the selection under `T08-numerical-policy-v2`. The v1 tests stay.
- Tests strengthened (`tests/test_f8_platform_refs.py`, 19 -> 29 passed): the reference-platform selection asserts the
  one difference is the moved float at its path and value, against a self-comparison control (before: any non-empty
  list passed); the fake platform is first compared against the reference by `compare_to_reference`; unknown id
  `solaris-sparc`; file name; malformed departures (4); missing reference record; CRLF and indented file loads (ADR
  0060 D3). Mutation controls (not committed), each KILLED: file-name check removed (1 fail), departure value check (3),
  `near_threshold` check (1), missing-reference guard (1), `select_reference` ignoring the record (v2 test, 1).
- Acceptance: ruff, ruff format --check, mypy src clean; `tests/test_f8_*.py tests/test_x07a_*.py
  tests/test_t07_w5e_*.py` 178 passed (before the counter case); F0 PASS: M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52,
  M8 105/105, M9 42/42. No served digest moved (no catalogue or schema change).
- Left for the F8 `reviewer` pass: (a) `select_reference` does not check the record's `reference_sha256` against the
  reference record at selection time (D7 puts the invariant in a test over every case; a stale record would be used
  between a re-record and the next sweep); (b) no check that a departure's `reference_value` and `platform_value` are
  the values at its `path` in the two records (the path syntax is unspecified); (c) `registered_platform_ids()` drops a
  registered pair missing from `PLATFORM_IDS` silently (fail-safe: such a platform's records are refused).

## F8 close-out (ADR 0067 WO1 to WO3, WO5; 2026-11-27)

- **DECISION F8-CO-1. ADR 0019 Amendment 12 pointer paragraph written** (the item left over since WO1b), placed between
  Amendments 9 and 13 (numeric order), in the style of Amendment 13 and F2's Amendment 9. Every fact is from
  `schemas/`, `src/openflowsheet/run/replay.py`, `catalogue/replay.yaml`, `scripts/m07a_rc.py` (c_13) and the WO1b,
  WO3 and WO5 entries above. Header "Proposed 2026-11-27; F8" (the ADR is Proposed). Reversible by: reverting this
  commit.
- **DECISION F8-CO-2. Manifest rows for E-F8-7 and E-F8-9 use `result: not_applicable`** (the schema's enum has no
  `not_in_scope`; the reason is in `value`). The inherited red `test_j16_...` (F2-WO4's v2 specification fixtures,
  reproduced on the f2 head `a64f93fb`) is recorded as a `fail` check, not hidden and not fixed here (no change under
  `tests/`). Reversible by: editing the manifest.
- **STOP F8-CO-3 (for the orchestrator). The manifest moves the harvest size, and its fix is outside this brief.**
  `tests/test_m07a_harvest.py::test_m07a_a50_the_harvest_size_is_the_quoted_one` measures (109, 1180, 150) against the
  pinned (108, 1176, 147). F2's manifest commit (`2bba85c3`) closed the same test by adding rows to
  `benchmarks/t08/support_envelope.yaml`, `docs/support-matrix.md` and `HARVEST_SIZE` in the test. The brief forbids
  a change under `tests/`, and F2's `HARVEST_SIZE` (109, 1180, 151) will conflict with F8's at the merge. Left red;
  the manifest passes `test_evidence_manifests.py`. Needs a ruling: add the harvest rows and the pin here, or at the
  merge of F2 and F8 together.
- **DECISION F8-CO-4 (orchestrator; resolves STOP F8-CO-3). The harvest rows and pin are added now on wp/F8**, as F2
  did at `2bba85c3`, because CI judges the branch: 7 rows (class P) in `benchmarks/t08/support_envelope.yaml`,
  `docs/support-matrix.md` re-emitted (`t08_support_matrix.py --emit`, `--check` 0 problems), `HARVEST_SIZE`
  (108, 1176, 147) -> (109, 1180, 150). At the F2-into-F8 merge the pin is recomputed: F2's (1, 4, 4) plus F8's
  (1, 4, 3) over (108, 1176, 147) gives (110, 1184, 154). harvest + envelope + evidence tests: 717 passed, 19 skipped.
  The inherited red (`test_j16`) is fixed on wp/F2 (`6913c4a0`, DECISION F2-J16). Alternative: defer the rows to the
  joint merge (rejected: wp/F8 would be red in CI). The brief's "no change under tests/" was the orchestrator's gap.

## F8-FR0 (merge wp/F2 `4b820b97` into wp/F8), 2026-11-27

Brief `docs/briefs/LINE06-F8-FR0.md`. Merge commit `b3d73fce` (`git merge --no-ff wp/F2`). Eight conflicts:
`scripts/m07a_rc.py`, `tests/test_m07a_surface_chain.py`, `tests/test_t08_w2_surface_digest.py`,
`tests/test_m07a_harvest.py`, `benchmarks/t08/support_envelope.yaml`, `docs/support-matrix.md` and the two
`message_entry` fixtures. `docs/decision-register.md` and the catalogue YAMLs merged without conflict.

- **DECISION F8-FR0-1. c_13 is recomputed onto F2-WO8's D_11 (R-1072/R-1073: the second to merge decomposes onto
  the first).** Measured on the merged tree: served `D_13` `c11d38778d2f8aba8240a6a2b5ee9d9e1e7b93c5c6fae4cc40ca82177cb50ddd`
  -> `3571c5c3f57abe2a4ecb3e93970cb95cc8ce7856259f832aa78a2dcbcff7c10c`; `strip_f8` gives
  `8eee5313e1dff685ed3f5c7a60c6aa8fb7fea31d8fcd5c8ac608eac9450f304a` (F2's head D_11) exactly, `strip_f2` of that
  `f7ec3c94…` (D_10) exactly; only `get_job_result` differs between served and `strip_f8`. No R4-G3 snapshot moved
  (`test_t07_w5e_application_results` 39 passed unchanged). Followers: `F8_SERVED_SHA256`, the c_13 `Link`, R-1076's
  Evidence cell (re-take note, both D_11s), ADR 0019 Amendment 12's pointer paragraph, `tests/f8_schema_support.py`'s
  docstring. Reversible by: reverting the merge.
- **DECISION F8-FR0-2. Both sides of each prose conflict are kept;** F2's test
  `test_f2_control_c_11_restores_the_text_only_with_the_strip` gets `L11` appended to its link tuple (c_13 is the
  outermost link on wp/F8, as Note F8-WO1b-7 did for the c_11 control) and F2's surface-digest test reads
  `_before_f8(mcp)`. No assertion is relaxed.
- **DECISION F8-FR0-3. Harvest rows: F2's, then F8's, at the envelope's tail.** `HARVEST_SIZE` (110, 1184, 154),
  measured by `tests/test_m07a_harvest.py` (5 passed) and equal to the sum; `docs/support-matrix.md` re-emitted
  (`t08_support_matrix.py --emit`): 1338 items, 73 manifests.
- Catalogue digest (`doc_pages.py` up to date; `msg_catalogue.py check` PASS, 457 entries): F2 `3af0a794…` / F8
  `bbdcfb51…` -> `43687c797072dc4516f6416f309d86f9c10a763a38b38a709d45f3bd97f2f004` in the two `message_entry`
  fixtures (`t07_schema_fixtures.py --write`; no other fixture written).

### F8-FR0 gate numbers (SMM-TR09, at `b3d73fce`)

- F0: PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42. `w5_identity.py sets --check` PASS.
- `test_f2_*` 564 passed (1 deselected by the opt-in marker); `test_f8_*` 122; `test_k05_replay` 30; `test_x07a_*` 18;
  `test_msg_*` 186 (3 xfailed); `test_t07_*` 2144 (28 skipped); `test_t08_w2_*` 145; `test_m07a_*` 238;
  `test_adr_0002_a1_integers` + `test_evidence_manifests` + `test_s19_w5_gate` 808 (19 skipped);
  `test_v03_semantic_roles` 22 passed (the three WO1-10 reds are gone with F2's fixes). 0 failed.
- ruff check, ruff format --check (1356 files), mypy `src` (371 files): clean.

## F8-FR (the F8 review fix round, `docs/reviews/F8-review.md` work order F8-FR), 2026-11-27

Brief `docs/briefs/LINE06-F8-FR.md`. Logs under `~/.cache/line06/f8-fr/`. Each mutation control below was applied to
the working tree, run, and reverted (not committed).

- **Item 1 (M1). `bundle_v2._cross_check_v2` parses the records index and the lock under `try`** and requires the
  index to be an object whose `records` is a list of objects, each with a string `sha256` and a boolean `embedded`
  (`_index_entries`); a failure appends the file to `tampered` and returns. An index without `records` is now
  tampered (it was read as empty); no writer emits one. Test
  `test_a_malformed_v2_document_is_reported_tampered_not_raised`, four tampers (index not JSON, index `[]`, index
  `{"records":[{}]}`, lock not JSON) x two cases through `run.replay.replay`: 8 passed, each
  `inspected_archived_results` / `NOT_RUN`, `FAILED_INTEGRITY` first, the file in `integrity.tampered`. Control: the
  test against the unfixed `bundle_v2.py` (HEAD `00d094c0`): 8 of 8 fail (KILLED). `test_f8_*`: 130 passed.

- **Item 2 (M2). `reproduce_bundle`'s rerun path and the CLI's `inspect` dispatch on `bundle_format`.**
  `revision_replay._rerunnable_manifest`, before `verify_bundle`: a manifest naming any `bundle_format` stages
  `compare` and returns `_inspected(directory, reason)`, the reason `V2_RERUN_UNAVAILABLE` for
  `openflowsheet-bundle-v2` and none for any other value (the report already says `bundle_format_unsupported`).
  `cli.command_inspect` reads a v2 bundle with `bundle_v2.read_manifest` / `verify_bundle`, and refuses any other
  value with the layered text of `bundle_format_unsupported(<value>)` on stderr, exit 1. A v1 bundle carries no
  `bundle_format`, so neither v1 path changes.
- **DECISION F8-FR-2. The construct name is `v2 bundle rerun`, foundation `F8-WO6`:**
  `construct_unavailable(v2 bundle rerun, F8-WO6)`, the review's wording, through the existing catalogue entry (no
  catalogue change, so no digest moves). Alternative: a new code `v2_rerun_unavailable` (rejected: a catalogue and
  digest change for an interim refusal WO6 removes). Reversible by: changing `V2_RERUN_UNAVAILABLE`.
- Item 2 tests (`tests/test_f8_replay_v2.py`, x two cases): `reproduce_bundle` with and without a rerun on the factory
  bundle (inspected / `NOT_RUN`, reasons exactly `(construct_unavailable(v2 bundle rerun, F8-WO6),)` and
  `(no rerun was supplied,)`, no rerun bundle written) and on a `-v3` copy (reasons exactly
  `(bundle_format_unsupported(openflowsheet-bundle-v3),)`); CLI `inspect` on the v2 bundle (exit 0, its
  `structural_sha256`, integrity ok) and on the `-v3` copy (exit 1, nothing on stdout, the coded reason on stderr):
  12 passed. Controls: the `_rerunnable_manifest` dispatch disabled: the 4 rerun cases fail with the review's
  `TypeError: Environment.__init__() got an unexpected keyword argument 'registry'` (KILLED); `cli.py` at HEAD: the 4
  CLI cases fail (KILLED). `test_t07_w5b_cli`, `test_k06_application`, `test_k05_replay`, `test_f8_replay_v2`: 119
  passed.
- **Item 3 (S1). `replay_v2._unsupported` lists `FAILED_INTEGRITY` before `bundle_format_unsupported(<value>)` when
  its integrity check fails, and reads a non-object `artifacts` as empty** (WO3-3 amended above). Test
  `test_an_unknown_format_lists_a_failed_integrity_check_first` (x two cases): a `-v3` copy with a garbage
  `solution-state.json` (tampered), with `artifacts` a list, with `artifacts` a string: 6 passed. Controls: reasons
  left `(reason,)`: 6 of 6 fail (KILLED); the guard back to `artifacts or {}`: the list and string cases, 4 of 6,
  fail with `AttributeError` (KILLED). `test_f8_replay_v2`: 64 passed.
- **Item 4 (S2). D5 steps 3 and 4 on the v2 path, and the order across steps, are pinned** (`tests/test_f8_replay_v2.py`):
  (a) `test_d5_another_platform_and_a_changed_built_in_rerun_as_a_compatible_reproduction` (x two cases):
  `compatible_reproduction`, reasons exactly (the environment's one reason, `extension_changed(...)`), rerun and
  compared, `MATCH`, bitwise; (b) `test_d5_a_changed_lock_and_a_changed_built_in_rerun_nothing` (x two cases):
  `inspected_archived_results` / `NOT_RUN`, reasons (the lock's, `extension_changed(...)`), no differences;
  (c) `test_d5_reasons_accumulate_in_step_order` (GP-C1, manifest rewritten with policy `x-unknown-policy-v9`,
  integrity still ok; `data_source` row removed from the registry; C2H5OH absent from the store): `NOT_RUN`, reasons
  exactly (policy, `extension_unavailable`, `data_unavailable`), and on the other registered platform (policy, the
  environment's, `extension_unavailable`, `data_unavailable`). 6 passed. Controls over the whole file (70 tests):
  `policy_reasons` and `environment_reasons` swapped at the reasons line: 1 fails, (c) on the other platform
  (KILLED; the review's (c) as written has no environment reason, so the platform variant is what kills it);
  `mode == "exact_replay" and` dropped from the changed-built-in rule: 2 fail, (b) both cases (KILLED). Before this
  item both mutations survived the file (measured: the pre-item file, 64 passed under each).
- **Item 5 (S3). `test_e_f8_6_the_usage_set_is_within_extensions_used` asserts `plain_rerun.usage == ()`**, with a
  comment naming F8-WO6: E-F8-6's first clause holds vacuously on this line (the factory's reruns of v1 revisions
  record an empty usage set, GP-C1 and TH-C1), and the undeclared-use control
  (`test_e_f8_6_a_hidden_resolve_is_extension_use_undeclared`, usage non-empty there) is the evidence. The test
  fails when real v2 runs arrive. E-F8-6 tests: 6 passed. The manifest's E-F8-6 row says so (item 9).
- **Item 6 (S5). Per-platform records, leftovers (a), (b)(i) and (c) closed; (b)(ii) an obligation.**
  (a) `select_reference` loads `<case>.json` and refuses (`ValueError`, "stale") a per-platform record whose
  `reference_sha256` is not that file's `record_sha256`. (b)(i) A departure's `path` is an RFC 6901 JSON Pointer into
  `artifacts` (`/solution-state.json/...`; `load_platform_record` refuses one not starting with `/`), resolved by
  `platform_refs.pointer_value`; `invariant_problems` checks that the value there is the row's `reference_value` in
  the reference record and its `platform_value` in the per-platform record (one problem per side). (c)
  `test_every_registered_platform_has_an_id`: `set(replay.REGISTERED_PLATFORMS) <= set(PLATFORM_IDS)`. The test
  helper writes pointers (`_pointer`, `~0`/`~1` escaped). New tests: the stale refusal, swapped departure values,
  a path naming nothing, the pointer grammar, a non-pointer path refused, (c). `test_f8_platform_refs`: 35 passed.
  Controls: (a) dropped: `test_selection_refuses_a_stale_per_platform_record` fails (KILLED); the departure-value
  check dropped: the swapped-values and names-nothing tests fail (KILLED; a swap keeps the ratio, so before this item
  nothing saw it). No per-platform record exists in the repository (`test_invariant_holds_over_the_repository`: 0
  cases), so the path format moves no committed byte.
- **Obligation F8-FR-S5(b)(ii) (for the first real per-platform record, not built now):** the record departs from the
  reference beyond the policy only at its `departures`; checking it needs the record to name its policy. Recorded in
  ADR 0067's WO5 row as an edit before acceptance.
- **Item 7 (S4). ADR 0019 Amendment 12's "Not unchanged" states its R4-G3 effect** as the sibling amendments do: nine
  responses move (`SNAPSHOT_F8`, re-pinned at F8-WO1b: `solve`, `reproduce`, `submit_job`, `get_job`, `cancel_job`,
  `list_jobs`, `list_job_events`, `wait_job`, `get_job_result`), `without_f8` returns each to its prior pin exactly
  (`test_f8_without_its_additions_every_response_is_its_pre_f8_snapshot`), no other moves. "D5's other codes" reads
  "ADR 0067's other new codes". Text only; `test_t07_w5e_application_results` + `test_f1_draft_admission` (both read
  the ADR): 164 passed.
- **DECISION F8-FR-1 (item 8; review ruling 2). ADR 0067's WO6 row carries ruling 2's obligations, marked as an edit
  before acceptance:** E-F8-2 on real v2 runs; E-F8-4's embedded clause with a v2-compiled rerun that reads
  `served_stack` while the local store lacks the record; E-F8-6's first clause on a non-empty usage set; the
  application's `reproduce` of a v2 bundle reruns through `served_stack` with the project's store (WO3-8) and a
  `RerunV2` (WO3-5), replacing M2's interim refusal. Placed in the Acceptance cell. The ADR is Proposed; the
  acceptance card lists this edit with the D7 fold (WO5-0) and the WO5 row's obligation (item 6). Reversible by:
  reverting this commit.
- **Item 9 (S6). The battery at head `18676313`** (`~/.cache/line06/f8-fr/battery.sh`, logs `b-*.log`, summary
  `battery.sum`; 13 of 13 steps exit 0): ruff check clean; ruff format --check 1356 files formatted; mypy `src` 371
  files clean; `test_f8_*` 160 passed (bundle_v2 21, manifest_v2 34, platform_refs 35, replay_v2 70);
  `test_k05_replay` 30; `test_x07a_*` 18; `test_msg_*` 186 passed, 3 xfailed; `test_t07_*` 2144 passed, 28 skipped;
  `test_t08_w2_*` 145; `test_m07a_surface_chain` 38; `test_m07a_harvest` 5 (old manifest); `test_evidence_manifests`
  + `test_k06_application` 694 passed, 19 skipped; F0 PASS, M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61,
  M6 85/85, M7 52/52, M8 105/105, M9 42/42. No served digest moved (the surface suites pass with their pins
  unchanged; no fixture written in the round).
- **DECISION F8-FR-3. The manifest moves:** `evidence/F8/18676313…/manifest.json` (`tested`, 13 checks: 11 pass, 2
  `not_applicable`; 4 limitations, E-F8-6's vacuity stated in its check and in `limitations[2]`; only the commands
  run at that head) replaces `evidence/F8/32981fb3…` (removed, with its 7 envelope rows), as F2's (`2bba85c3`) and
  F3's moves did; the `fail` row `F8.INHERITED-RED` is gone (test_j16 green since F8-FR0). Alternative: keep the old
  manifest beside the new one, as X07a and X01 did (rejected: it would keep a `fail` check of a branch that no longer
  fails in the harvest). Reversible by: restoring the old file and its rows. 6 envelope rows (class P) for the new
  manifest; `docs/support-matrix.md` re-emitted (`t08_support_matrix.py --check`: 0 problems). `HARVEST_SIZE`
  measured by `test_m07a_harvest` with the new manifest: (110, 1184, 154) -> (110, 1184, 153) (one non-pass check
  fewer). With the manifest present: `test_m07a_harvest` + `test_evidence_manifests` +
  `test_t08_w2_support_envelope`: 723 passed, 19 skipped.
- 2026-11-27 **F8 CI failed** (run 46014961220 at `14409696`): Linux x86/arm and default-install green. Windows 47
  failed + 10 errors: 6 are F2's (fixed by F2-CI1), the rest because `verify_bundle` listed the files under
  `artifacts/` with "\" (`records\<sha>.json`) against an index that names them with "/", so every v2 bundle failed
  its integrity check. macOS 2 (and Windows the same 2): `test_d5_another_platform_and_a_changed_built_in_...`
  records on the host and needs both sides on a registered platform. `identity`: F2's jsonschema (F2-CI1-2). Fix
  round F8-CI1 by the orchestrator:
  - DECISION F8-CI1-1: `bundle_v2.verify_bundle` and `replay_v2`'s unsupported-format integrity list the present
    files with `as_posix()` (POSIX unchanged: `str()` and `as_posix()` agree there). v1 `bundle.py:136` keeps `str()`
    (v1 bundles are flat). Alternative: normalise the index to the OS separator (would change the identity bytes).
  - DECISION F8-CI1-2: that D5 test skips where the host's (architecture, OS) is not in `REGISTERED_PLATFORMS`; the
    Linux x86_64 and aarch64 legs run it. Alternative: record the bundle under a forged Linux environment (more
    machinery for the same check). Reversible by: reverting the commit.
  - wp/F2 `80cdcfb3` (F2-CI1) merged into wp/F8 for the Windows E-F2-3 path and the identity job.

## F8-CI2 (CI run 46047518103 at `d0bc2996`: Windows 4 failed of 18445), 2026-11-27

- DECISION F8-CI2-1 (orchestrator): the four Windows reds are test-side path spelling, not product: E-F8-2's
  `test_e_f8_2_the_index_covers_every_file_under_artifacts[gp,th]` and
  `test_a_non_canonical_embedded_record_is_store_object_corrupt[GP-C1,TH-C1]` built artifact names with
  `str(path.relative_to(root))` ("records\\<sha>.json" against the index's "records/<sha>.json"). Both now use
  `.as_posix()`; the forged record is written with `write_bytes` so Windows newline translation cannot change the
  bytes its name hashes. Linux: the two files 91 passed. All other legs (ubuntu x86/arm, macOS, default-install,
  identity) green on d0bc2996. Not pushed: wp/F8 next merges main after F2 (and X06), then gate, push, CI.

## F8-FR1 (merge wp/X06 `7a4dcde7` into wp/F8), 2026-11-28

Brief `docs/briefs/LINE06-F8-FR1.md` (on `main`). Merge commit: see `git log` (`git merge --no-ff 7a4dcde7`, base
`80cdcfb3`). Fifteen conflicts, as the trial merge listed; everything else merged clean (ADR 0019's amendment status
lines are left as each side has them). Logs `~/.cache/line06/f8-fr1/`.

- **DECISION F8-FR1-1. c_13 is recomputed onto X06's D_12 (R-1072/R-1073: F2 and X06 merge first, F8 third
  decomposes onto the second's; chain order c_11, c_12, c_13 kept, no renumbering).** Measured on the merged tree:
  served `D_13` `3571c5c3f57abe2a4ecb3e93970cb95cc8ce7856259f832aa78a2dcbcff7c10c` ->
  `de241b22b43681d81d4afc02a2250ddef684b83fb258e9ae491bc8fee2c7fd94`; `strip_f8` gives
  `ba4b5ce59af4ac4c1e5d29f157ccd5d6308cc0a6282f0dc3434fc3b5cf88db62` (X06's D_12) exactly, `strip_x06` of that
  `8eee5313…` (D_11) exactly, `strip_f2` of that `f7ec3c94…` (D_10) exactly; only `get_job_result` differs between
  served and `strip_f8`. Followers: `F8_SERVED_SHA256`, the c_13 `Link` and docstring in `scripts/m07a_rc.py`,
  R-1076's Evidence cell, ADR 0019 Amendment 12's pointer paragraph (not its status line), `tests/f8_schema_support.py`'s
  docstring; `test_f8s_surface_move_decomposes_onto_f2s` is renamed `..._onto_x06s` (as X06-FR0 renamed its own).
  Decompositions take F8 out first, then X06, then F2 (t07, M02, M04, the surface-digest helpers `_before_f8` ->
  `_before_x06` -> `_before_f2`, the chain test's `before_*`). Reversible by: reverting the merge.
- **DECISION F8-FR1-2. R4-G3: the six job rows both packages move are re-taken in `SNAPSHOT_F8`.** `submit_job`,
  `get_job`, `cancel_job`, `list_jobs`, `wait_job` and `get_job_result` carry X06's candidate-ChangeSet `branch` and
  F8's report members and artifact kinds, so neither side's pin is the merged value. Measured, each `without_f8` of the
  merged response is X06's pin exactly: `submit_job` `2821206f…` -> `df781568…`, `get_job` and `cancel_job` `8026df21…`
  -> `edb99372…`, `list_jobs` `44153df8…` -> `7360318d…`, `wait_job` `75137a9d…` -> `cbe7897d…`, `get_job_result`
  `bddb2dd5…` -> `deab711d…`. `solve`, `reproduce`, `list_job_events` unchanged; no other row moved
  (`SNAPSHOT_X06`, `SNAPSHOT_F2` unchanged). F8's pre-F8 dict now includes `SNAPSHOT_X06`; X06's R4-G3 test strips F8
  first. This is the snapshot decomposition the brief names, not a new move: every re-taken value returns to a pinned
  one under `without_f8`. Reversible by: reverting the merge.
- **DECISION F8-FR1-3. Appends in merge order F2, X06, F8** (as X06-FR0-2): refusal catalogue, numerical-policy
  `ADDENDA` (`… f2, x06, f8`, pinned in `tests/test_m05_study_record.py`), envelope rows, register rows (R-1073 to
  R-1075 from X06 before F8's R-1076). In `tests/test_m07a_surface_chain.py` every link tuple gains `L12` and each
  control's passing-prefix count grows by one; X06's c_12 link test and control read `strip_f8(served)` / gain `L12`.
  `tests/test_x06_mcp_http.py::test_e_x06_2_…` (merged clean, red without this) now pins `F8_SERVED_SHA256` and
  checks `without_f8` of the HTTP list is `X06_SERVED_SHA256`. No assertion is relaxed. Reversible by: reverting the
  merge.
- Catalogue (`doc_pages.py` rewrote `docs-site/messages/refusals.md`; `msg_catalogue.py check` PASS, 469 entries):
  F8 `43687c79…` / X06 `41dc5421…` -> `430780d5bb11d8801710034af6df5b689b00c2cf717a9d13ea07a1ce202607ce` in the two
  `message_entry` fixtures (`t07_schema_fixtures.py --write` wrote those two only).
- Harvest: `HARVEST_SIZE` (111, 1188, 154) = X06-FR0's (110, 1184, 152) + F8's (1, 4, 2) (its re-taken manifest
  `1867631…`, 4 limitations, 2 non-pass checks), measured by `tests/test_m07a_harvest.py` (5 passed). The brief's
  expected (110, 1184, 155) took F8's increment as (0, 0, 3) from F8-FR0-3's numbers; F8-FR item 9 had since moved
  F8's own size to (110, 1184, 153), and the manifest count adds too. `docs/support-matrix.md` re-emitted: 1342 items,
  74 manifests.

### F8-FR1 gate numbers (SMM-TR09, at `448be495`)

- F0: PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42. `w5_identity.py sets --check` PASS.
- `test_f8_*` 160 passed; `test_f2_*` 564 (1 deselected by the opt-in marker); `test_x06_*` 95 (1 deselected);
  `test_msg_*` 186 (3 xfailed); `test_t07_*` 2206 (28 skipped); `test_t08_w2_*` 140; `test_m07a_*` 241;
  `test_m02_schemas` + `test_m04_study_job` + `test_m05_study_record` 244; `test_k05_replay` +
  `test_v03_semantic_roles` 52; `test_evidence_manifests` + `test_s19_w5_gate` + `test_adr_0002_a1_integers` 814
  (19 skipped). 0 failed.
- ruff check, ruff format --check (1371 files), mypy `src` (379 files): clean. Logs `~/.cache/line06/f8-fr1/b/`.

## F8-CYC (CI codehealth diff, run 46098069377: import cycle run.replay <-> run.replay_v2), 2026-11-28

- **DECISION F8-CYC-1. The v1 replay rules move to a new leaf, `run/replay_rules.py`.** CI's codehealth diff on
  `d3846b8d` (base main `9532829b`) reported the cycle `run.replay -> run.replay_v2` (the lazy import in `replay()`'s
  D5 step 2 dispatch) and `run.replay_v2 -> run.replay` (its reuse of v1's rules); the standing rule is 0 cycles.
  Moved verbatim, code and comments, from `run/replay.py` to `run/replay_rules.py`: `ReplayMode`, `ReplayVerdict`,
  `REGISTERED_PLATFORMS`, `ReplayReport`, `decide_mode` with its three rung helpers (`_alike_and_pinned`,
  `_unverified_lock_reason`, `_unset_thread_pins_reason`), `Rerun`, `_as_recorded`, `unknown_policy_reason`,
  `_verdict_drift`, `_is_verdict_only`. The leaf imports `run.bundle`, `run.compare`, `run.lock`, `run.manifest`,
  `run.manifest_v2`, neither replay module (layer `openflowsheet.run`, as before). `run/replay.py` keeps `replay()` and
  re-exports the seven public names (listed in a new `__all__`, the `numerics/ptc.py` idiom) and imports back the
  three private helpers `replay()` calls, so every import path (`run.replay.ReplayReport`, `.decide_mode`,
  `.REGISTERED_PLATFORMS`, `._as_recorded`) keeps working; `replay_v2` now imports `run.replay_rules`. The dispatch
  stays a function-level import so that importing `run.replay` stays as light as before. `platform_refs` is
  unchanged (`platform_refs -> replay -> replay_v2 -> replay_rules`, no edge back). The suggested shape was taken; no
  smaller one removes the edge without moving `replay()` off its public path.
  - `__module__` of `ReplayReport` and `Rerun` (and the moved functions) is now `openflowsheet.run.replay_rules`.
    No digest, schema, fixture or message depends on it: F0, the surface suites (served-interface, `list_models` and
    chain digests) and every replay test pass unchanged, nothing re-pinned. `docs-site/api/replay.md`'s
    `::: openflowsheet.run.replay.ReplayReport` resolves through griffe as an alias of
    `openflowsheet.run.replay_rules.ReplayReport` (checked with `griffe.load`; a full local `mkdocs build --strict`
    fails at HEAD and here alike on the notebook kernel's import path, so the site build is CI's).
  - Reversible by: reverting the F8-CYC commit.

### F8-CYC gate numbers (SMM-TR09, logs `~/.cache/line06/f8cyc-*.log`)

- F0: PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
- Surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`): 2387 passed, 28 skipped, 0 failed.
- Replay tests (`grep -rlE 'run\.replay|run import replay|replay_v2|platform_refs' tests`): 305 passed, 0 failed.
- ruff check, ruff format --check, mypy on the three touched modules: clean.
- **DECISION F8-CYC-2. The comparison loop both replays carried becomes `replay_rules._compare_artifacts`.** With the
  cycle gone, codehealth diff failed on `run/replay.py: new file smell(s) duplication (nloc 113)`: `replay()`'s
  artifact loop and S4 check were copied in `replay_v2._compared` (16 duplicated lines each side since F8-WO3),
  which F8-CYC-1's split concentrated into 113 nloc (14.2% > the 10% threshold; the "concentrated, not added" note
  does not apply because the 32 lines are new against main). The loop moves verbatim, comments included, into
  `_compare_artifacts(directory, names, rerun, policy_id, *, as_recorded)`; `replay()` passes
  `sorted(manifest.artifacts)` (the set it walked and checked before), `replay_v2` `_v1_artifacts(...)` (sorted, as
  before). `as_recorded` is passed by each caller from its own module: R-148's v1-recording substitution
  (`tests/t08_v2_substitution.py:81`) patches `run.replay._as_recorded`, and a first cut that called
  `replay_rules._as_recorded` directly failed `test_t07_identity::test_with_v1_recorded_the_document_minus_t07_is_the_registered_one`
  and `test_t07_w5b_cli::test_r148_with_v1_recorded_the_commands_print_the_v1_pins` (AttributeError); passing the
  name keeps that seam exactly where it was (v1 patched, v2 bound at import, as before). Duplicated lines over the
  three files: 32 -> 0. Alternative: drop this commit and carry the duplication smell (or a file-level allow) into
  CI. Reversible by: reverting the F8-CYC-2 commit (F8-CYC-1 stands alone).

### F8-CYC-2 gate numbers (SMM-TR09, at the F8-CYC-2 tree; logs `~/.cache/line06/f8cyc3-*.log`)

- F0: PASS, M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
- Surface suites: 2387 passed, 28 skipped, 0 failed. Replay tests (the brief's grep plus `t08_v2_substitution`
  users): 355 passed, 0 failed. ruff check, ruff format --check, mypy on the three modules: clean.
- `codehealth diff --base 9532829b --head 1f963813`: no import cycle edge, no layer violation, no file smell;
  `codehealth arch`: 0 violations, 0 cycles. The one remaining FAIL is F8's debt over touched files, 19.30 -> 48.00
  (was 54.60 at `d3846b8d`; `run/replay.py` 7.3 -> 0.0, `replay_rules.py` 2.0, `replay_v2.py` 2.0, the rest is F8's
  `platform_refs.py` 23.0, `bundle_v2.py` 9.0 and others, untouched here).

## F8-WO4 (the evidence report `run-evidence.json`, ADR 0067 D6, exit E-F8-7), 2026-11-30

Brief `docs/briefs/LINE07-F8-WO4.md` (SL-12). Branch `wp/F8` from `wp/F4` at `c4b42cb6`. Files:
`src/openflowsheet/run/evidence.py` (new), `run/bundle_v2.py`, `run/identity.py`,
`schemas/run-evidence.schema.json`, `tests/f8_bundle_v2_support.py`, `tests/test_f8_bundle_v2.py`,
`tests/test_f8_run_evidence.py` (new). Nothing in `material/` or `methods/` changed.

**The call SL-18 makes.** `run_evidence(manifest, artifacts, snapshot, *, model, converged, records,
optimality=SIMULATION)` returns the document; `write_bundle(..., evidence=<it>)` writes it. `converged` maps each
state point id the run solved to its converged state `{variable: value}` (`T`, `P`): the brief's "converged point
ids" carry no values, and a validity box is judged on values (DECISION F8-WO4-7). `records` is `StoreStack.record`.

- **DECISION F8-WO4-1. A bound is reported by its value**, `{variable, bound: <number>}` (D6 says `{variable,
  bound}`; Q9.R6 says `extrapolated(<component>, <entry>, <variable>)`). The box is closed (a state on a bound is
  inside); `near_threshold` is |x − b| ≤ 1e-9·|b|, on either side, so a state just outside is both. Rows sorted by
  (component, entry), bounds by (variable, bound). Alternative: `"lower"`/`"upper"`. Reversible in
  `run/evidence.py::_bounds` and the schema's `bound`.
- **DECISION F8-WO4-2. A (component, entry) read at several converged points is judged against all of them**, each
  bound listed once (D6's row has no point member). The same (component, entry) from two record SHAs is refused
  (`ValueError`); it cannot arise with one substream per component.
- **DECISION F8-WO4-3 (test-only). A corpus case recorded as v2 by the factory has an empty validation class.** It
  is a v1-path run: its providers read records through the legacy loaders, which have no F4 hook, and it has no
  `MaterialModel`. `run_evidence(model=None)` means exactly that and refuses converged states. Tests pass a model.
- **DECISION F8-WO4-4. "Mutating `run-evidence.json` leaves the replay verdict unchanged" is read on a bundle written
  with a different report.** A byte edit in place leaves the recomputed `r0_sha256` unchanged (tested) but, like an
  edit of any indexed artifact, fails `verify_bundle` (`tampered`), so replay is `NOT_RUN`; exempting the report from
  the integrity index would be a new rule, not this WO's. Written through `write_bundle`, the different report gives
  the recorded `structural_sha256`, `artifact_r0_sha256` and R0 hash, and replay `exact_replay`/`MATCH` with the
  original's reasons and differences. `replay_v2` compares only the run's own artifacts (`V2_NAMES` now holds the
  report's name).
- **DECISION F8-WO4-5 (test-only). Q9.A4 and Q9.A7 read edited records through a SHA-substituting double of the F4
  hook.** A composed delegate admits only the committed legacy records (ADR 0063 D2, `records_not_delegable`), so
  no `MaterialModel` can be built on a record whose origin was flipped or whose fit origin was set. The double
  returns the real model's `entries_read` with the edited record's SHA. Q9.A4's full-run form (one run per record,
  certificates compared) needs a v2-compiled run: SL-18.
- **DECISION F8-WO4-6. The schema's entry and extension-row members are filled in** (closed objects, D6's members;
  the snapshot schema's enums for `origin`, `effective_status`, `evidence_class`, `stability`). Checked against D6,
  the envelope matched; its items were open objects marked "Members: F8-WO4", which is the only change. Not a
  silent edit: own commit `8e467dfd`.
- **Note F8-WO4-8. Integrity and identity.** `verify_bundle` reports a v2 bundle without the report `missing` (D6:
  every v2 run has one). `run.identity.R0_EXCLUDED` (the report, the snapshot, the records index) and
  `R0_EXCLUDED_PREFIX` (`records/`) are dropped before `r0_projection` reads anything; none is a name it reads, so
  no projection moves (F0 below).
- **Observation for SL-18.** PR-C1 refuses a state outside its `ideal_gas_cp` box (`out_of_domain`), so with today's
  delegates a converged state cannot be extrapolated for an entry whose box the provider enforces; the extrapolated
  cases in the tests are constructed converged states. The writer judges whatever converged state it is given.

### F8-WO4 gate numbers (SMM-TR09, logs `~/.cache/line07/wo4-*.log`)

Commits `8e467dfd` (schema), `fbc04b42` (writer, wiring, tests), `1ffce7e8` (debt split, no behaviour change).
- F0 (`scripts/corpus_identity.py --check`, in this worktree at `1ffce7e8`, no commit during the run): PASS, M1
  50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (also PASS at `fbc04b42`). E-F8-10: v1 paths
  untouched; `test_e_f8_10_*` green.
- Battery once after the last change (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`, `test_f8_*`,
  `tests/f4`): 2681 passed, 28 skipped, 0 failed (29 min). No served digest moved (surface suites green, no re-pin);
  no catalogue code or registry descriptor added (I8: nothing to register).
- `tests/test_f8_run_evidence.py`: 14 passed. Mutation controls (not committed): the near margin 1e-8 or 1e-10
  fails the near-threshold test; an open box (`>=`) fails it; per-point keys fail 10 tests.
- ruff check, ruff format --check (src, tests): clean; mypy on the three `run/` modules: clean. `codehealth arch`: 0
  cycles, no violation in `run/`; `codehealth diff --base c4b42cb6`: no cycle, no layer violation; debt over touched
  files 21.00 -> 25.00 (`bundle_v2.py` 9 -> 10, `evidence.py` 3; was 38.00 before `1ffce7e8`), informational in CI.
- Left over: the real wiring (SL-18) and Q9.A4's full-run form; doc anchors into `run/identity.py` drifted by
  10 lines (`codehealth docs` warning: S11-design.md:924, T08-build-first-spec.md:354, 00-core-inventory.md:678).

## LINE07 SL-18b (F8-WO6 and the public v2-compiled route, D-S5), 2026-11-30

- **DECISION F8-SL18b-1. D-S5's dispatch, read literally with one guard.** `v2_admission` returns
  `V2Admission(outcome, lowered, refusals, notices)`, outcome `lowered` | `compiled` | `refused`. F2 runs against
  `units_v2.binding.validation_context`. A revision that lowers is `lowered` (with an F2 error, `refused` with F2's
  errors, as before). One that does not lower is `compiled` iff `admit()` is empty and F2's only errors are its
  `construct_unavailable(<construct>, F4)` previews (convention, property methods: F4 is built and the compiler
  judges them); otherwise `refused` with F2's errors plus the compiler's, unique and sorted. The lowering's
  `construct_unavailable` list is dropped, and with it F2 WO4-6's filter (it dropped `component_unknown(c)` only
  where the lowering reported `component:c`; keeping it would leave that fault with no refusal). Alternative: the
  bare text (compiled iff `admit()` empty, F2 ignored), which would run a revision F2 refuses structurally.
  Changed expectations (all in `tests/test_f2_amendment9.py`): `test_s6_one_fault_one_refusal...` message
  `construct_unavailable(component:H2O, F4); construct_unavailable(property_methods, F4)` ->
  `component_unknown(H2O); construct_unavailable(legacy_unit:syn001.feed_source, F6-WO6);
  construct_unavailable(legacy_unit:syn001.product_sink, F6-WO6); construct_unavailable(property_methods, F4);
  construct_unavailable(specification_target:legacy, F6-WO6)`, `unbound` `unsupported(component_unknown(H2O))`;
  `test_rows_8_9_check_admission_refuses_a_non_expressible_v2_draft` hint `construct_unavailable(energy:S1, F6)`
  -> `construct_unavailable(energy:S1, F6-WO7)`. No v1 document is affected (its path never reaches the dispatch).
- **DECISION F8-SL18b-2. `validate` of a `compiled` revision** is `READY_FOR_SIMULATION` with one check, `SCHEMA-01`
  `PASS` ("every required key present; admitted by the v2 compiler (D-S5)"), `structural_counts` null with the
  reason "the revision runs on the v2-compiled route; its structure is analysed by the compiler", `produced_by`
  "K06 validator; v2 compiler admission (LINE07 D-S5)". The v1 structural stages read a v1 document and have none.
  Alternative: a structural stage on the compiled problem (new checks; F6/F7 work).
- **DECISION F8-SL18b-3. `check_admission`'s draft form on a `compiled` revision** refuses
  `revision_unsupported`, `unbound` `unsupported(v2_compiled)`, hint: send `sides` per unit (ADR 0065 D5). The
  draft form reads v1 pairs, which a compiled revision has none of. Alternative: per-instance verdicts from
  `admit` (a new report shape).
- **DECISION F8-SL18b-6. `admit` skips an instance whose model version the registry cannot read** (not semantic,
  e.g. `1.0.0-declared`): `resolve` raised `ValueError`, uncaught; such a model is F2's to refuse, as an unknown
  one is. Found by `test_row_7...` once the dispatch reached `admit` for every non-lowering revision.
- **DECISION F8-SL18b-4. `extensions_used` of a v2-compiled run** is the registry's rows of the references the
  revision makes (each instance's `unit_model` at its version, the default `property_method`) and of every
  descriptor the run resolved under `registry.usage()`. On FB-04 the run resolves only `composed.iapws95-v1`
  (the route builds `std.*` from `_UNITS`, not through `resolve`), so the recorded rows are `mat-v1`,
  `composed.iapws95-v1`, `std.feed`, `std.sink`, `std.turbine`. Alternative: the document's references only.
- **DECISION F8-SL18b-5. A v2 bundle carries no `solve-path.json`**: the route is the bundle's format (only the
  v2-compiled route writes one), and v1's `_cross_check_solve_path` would judge `F6-compiled-v1` against the v1
  routes' policy registry. The reproduce reads the policies from `solve-policy.json`/`check-policy.json`
  (`_recorded_policies`, the hashes recomputed). Alternative: a `v2_compiled` solve path (a frozen enum).
- **DECISION F8-SL18b-7. A v2 bundle whose `revision.json` is not a v2 document** (F8-WO2's test-only factory's)
  is inspected on reproduce with `rerun_unsupported(not_v2_compiled)`; `V2_RERUN_UNAVAILABLE` is gone.
  `test_the_served_reproduce_of_a_v2_bundle_is_inspected`'s rerun reason changed accordingly.

### SL-18b stop (context cap), where the work stands

Done (commits `20234efa`, `93d49578`): D-S5 dispatch; `revision_run.run_v2_compiled_session` (bundle v2 with
evidence); `revision_replay._reproduce_v2` (D5 decides first, rerun through `served_stack` with the project's store,
`RerunV2` with usage; `exact_replay`/`MATCH` on FB-04, also from a store with no record); FB-04 `changeset.json`
(hash equal, `READY_FOR_SIMULATION`). Tests: `tests/test_f8_v2_route.py` (9).
Not done:
1. **The job path (public `solve`/`submit_job`)**: admission step 3 and the runner call `select_route`, which has no
   route for a `compiled` revision, so the public operation still refuses it `revision_unsupported` after
   validation READY. Wiring it needs a route value for the run record: `run-result.schema.json` `solve_path` and
   `job_records.SolvePath` are the frozen enum (`revision_eo`, `legacy_eo`, `revision_coupled`), plus admission's
   policy resolution for `F6-compiled-v1` (`orchestrator.policies` registers none for a v2 route). Proposed:
   `solve_path` `v2_compiled`, default policy `F6-compiled-v1`, a schema enum addition registered as the next
   free surface link (served digests move); the runner calls `run_v2_compiled_session` with
   `ServiceCore.records`. Needs the design lane (frozen interface, D-S5 is silent on the route name).
2. **Q9.A4 and Q9.A7 on a real run: blocked by the method, escalated.** FB-04's `composed.iapws95-v1` is the
   `identity` delegate: `entries_read` is `()` and the s05 water record has no `entries` (nor `formation`), so the
   real run's validation class is empty; flipping an origin cannot change it. The `file`/`record` delegates
   (`composed.pr-c1-v1`, `wilson-ig-v2`, `coolprop-heos-v1`) refuse an edited record (`records_not_delegable`). A
   real-run Q9.A4/A7 needs an entries-reading delegate that admits a non-committed record (X17 sources) or a
   ruling that the identity delegate's reads count. The WO4-5 double stays the evidence until then.
3. S-4's usage clause (`std.*`, `phase_set`, `zero_flow_form` in the rerun's usage) does not hold: the route does
   not resolve them through the registry (SL-19 will see it).

### SL-18b gate numbers (SMM-TR09)

- Battery at `93d49578` (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`, `test_x06_mcp_http`, `tests/f4
  f5 f6`, `test_f8_*`, `test_t05b_literal`, `test_f1_*`, `test_f2_*`, `test_s19_w5_identity`): 3916 passed, 28
  skipped, 1 failed (41 min): `test_e_f1_10...` found an uncatalogued `extension_unregistered` spelling in
  `run_v2_compiled_session`; replaced by an assertion (a producer defect, `admit` resolved every reference), then
  `test_f1_operations.py` + `test_f8_v2_route.py`: 55 passed. No surface test failed, so no served digest moved.
- F0 (`scripts/corpus_identity.py --check`, this worktree, at `93d49578`): PASS, M1 50/50, M2-M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42. ruff check and format: clean.

## LINE07 SL-18c: usage, extensions used, `std.*` factories (SL-18-R §8.1; base d995bc42)

Commits `261ea776` (std factories, registry), `dc639514` (`_topology` through `registry.factory`), `8ee3c086`
(one usage block, `on_usage`, derived `extensions_used`, tests c1 to c8).

- **DECISION F8-SL18c-c1. F-1's falsifier, as measured.** At d995bc42 the rerun's usage (`_reproduce_v2`'s
  outer block) was `(property_method, composed.iapws95-v1, 1.0.0)` only. It does **not** lack the row the note
  names: `run_evidence` (`evidence.py:84` -> `validation_entries` -> `model.entries_read` -> `_delegate`) resolves
  `composed.iapws95-v1` outside the session's inner block. It lacks `(connection_definition, mat-v1, 1.0.0)`,
  which `binding.admit` and `_topology` resolve only inside the inner block (resolve trace: every inner resolve
  recorded into the inner `Usage`, only the evidence report's into the outer). Read as: F-1 holds (the outer block
  misses the inner resolves, R1's question); the note's witness row was masked by a second resolve of the same
  row. The `on_usage` change was made. Alternative: the note's literal clause ("if it does not lack it, skip
  `on_usage`"). Reversible by: revert `8ee3c086`'s `revision_replay.py` hunk. **For the reviewer.**
- **DECISION F8-SL18c-1.** One `BUILDERS` per module (`std/feed.py`, `sink.py`, `machines.py`), the factory
  `{module: <own module>, attribute: BUILDERS, key: <id>}`; `descriptor(...)` takes a required keyword `factory`
  (the module name). Default of the note.
- **DECISION F8-SL18c-2.** `_builder`: `factory_unavailable` -> `construct_unavailable(v2_unit:<model>, F6-WO5)`;
  any other factory refusal is its own `Coded`. Also mapped to the same `construct_unavailable`: a model or version
  the registry does not hold (`KeyError`, `ValueError`), which `admit` skips (F8-SL18b-6) and `_UNITS` used to
  refuse that way; the reading that keeps the old refusal.
- **DECISION F8-SL18c-3.** `std.*` stays 1.0.0; FB-04's `revision.json` and `changeset.json` unchanged (G14 test
  passes).
- **DECISION F8-SL18c-4.** An undeclared use at write is an assertion beside the `unregistered` one, checked after
  the evidence report (the block's end), before `on_usage` and the bundle write.
- **SL18c-5/-6 not needed.** `record_type` rows go into `extensions_used` (any kind is schema-valid); FB-04's usage
  holds no kind outside D8's list.

**Moves (all through the named cause, no float):** `registry_sha256` 211709c395d99ec06662ae5d1c0351bc867eea3ead0304db4b92cbc15c879126
-> 7a091ad368ca8074ba40b9d92c53f7f828098a3c77cfa209b13c71c9cbf175d5 (only `tables.sha256` row `std`; 84
descriptors, 8 tables). `std.feed` descriptor b7e274f5 -> f07e116c, self c6819604 -> 3ce98a60; `std.sink`
f0fb28c8 -> 6b4a4425, a78c3fd8 -> cae803e6; `std.turbine` 532e2fe3 -> 877f83c9, 8150a6c1 -> 0026c44e. FB-04:
`model_version` FSR2-31a6aa2ba65f@68507267... -> @ff4fc85e...; manifest `structural_sha256` 6ad92b18c338de1d...
-> 00eafb491360d6b5... (std rows and the new `record_type component 1.0.0` row); `artifact_r0_sha256`
35f4b790bf8f52dc... unchanged. G3: 9 unknowns bitwise equal (pinned in c7), `solution-state.json` bytes equal
(93721a5d), certificate R0 projection equal (certificate differs only in `model_version`), structure document v2
differs only in its three `unit` sources rows. FB-04 usage (c2, G4): `connection_definition mat-v1`,
`property_method composed.iapws95-v1`, `unit_model std.{feed,sink,turbine}` at 1.0.0; rerun usage equal (c3);
`extensions_used` = those plus `record_type component 1.0.0` (c4). Coverage matrix 12 of 33 unchanged.

**SL-18c gate numbers (SMM-TR09, at `8ee3c086`).** Battery (`tests/f6`, `tests/test_f1_*.py`, `tests/test_f8_*.py`,
`tests/test_t05b_literal.py`, `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`):
3057 passed, 31 skipped, 0 failed (26.6 min); no surface test failed, so no served digest moved (R3: no). F0 PASS
9/9 (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). `registry_builtin --check` clean (84
descriptors, 8 tables, 7a091ad3); `coverage_matrix --check` clean (33 triples, 12 admitted); ruff check and format
clean; mypy clean (488 files). SL-18d and SL-18e not started.

## LINE07 SL-18d: route value and policy registration (SL-18-R §8.2; base 3c63504d)

Commits `79b16300` (the policy move), then the registration commit and the docs commit after it (`git log`).

- **DECISION F8-SL18d-1.** The module is `orchestrator/compiled_policy.py` (the note's default). `F6_COMPILED_V1`,
  `_NOMINALS` and `_ROW_TOLERANCES` moved verbatim; no re-export from `v2_compiled_run.py` or `policies.py`; T05b spec
  §6.6's register row and B06's `V2_SOURCES` name the new source (B06 checks both). `policy_sha256(F6_COMPILED_V1)`
  `b65f43774381a4de66bf0db336158316051070573146e33fbcc8524199a87184` before and after (d4 pins it).
- **DECISION F8-SL18d-2.** Link c_17 (R-1081), pin `F8_ROUTE_SERVED_SHA256`, strip `strip_f8_route` /
  `without_f8_route` in a new `tests/f8_route_schema_support.py` (the module name is the engineer's; c_13's
  `f8_schema_support.py` is left unchanged). The R4-G3 rows are pinned as `SNAPSHOT_F8_ROUTE` (7 operations).
- **DECISION F8-SL18d-3.** `route_admits(policy, solve_path, *, unsupported=frozenset())`: clause (a)'s set is passed
  by the caller. `POLICY_UNSUPPORTED_ON_ROUTE` stays in `admission` (still empty), where two tests monkeypatch it
  (`test_t07_w1f_followup`, `test_t07_w3c_admission`); moving it to `policies` would need an upward import or break
  those patches. Admission passes it at call time. Alternative: move the frozenset to `policies` and repoint the two
  tests. Reversible by: that move.
- **DECISION F8-SL18d-4.** The ADR 0063 WO5 line note (note §7.2) is pasted in SL-18d: no work order of §8 names it
  and the brief names "the ADR text from §7". Reversible by: dropping that hunk.
- **DECISION F8-SL18d-5.** `test_the_application_policies_are_the_registered_ones` (W3a): the T06 registry's ensemble
  policies predate `v2_compiled`; the test now reads `ROUTE_DEFAULT_POLICY == {**registry, "v2_compiled":
  "F6-compiled-v1"}` and asserts the registry has no `v2_compiled` row. No check relaxed.
- **DECISION F8-SL18d-6.** Support envelope `solve_policies` (T08.A20 holds the members equal to the code): member
  `F6-compiled-v1`, one statement sentence (offered by name, `v2_compiled` only, public dispatch SL-18e), evidence
  `test_d1`; `docs/support-matrix.md` re-emitted by `t08_support_matrix.py --emit`. The file is pinned
  `v0.6-envelope-1` on `wp/F8` (main holds the working form); the pin lines are untouched.
- **DECISION F8-SL18d-7 (question for the design lane).** A copy of `F6-compiled-v1` is not registrable as a project
  policy: ADR 0078's validator (`solve_policy_problems`) refuses `/residual_tolerances/entropy_flow`,
  `/scales/entropy_flow`, `/scales/power`, `/scales/specific_enthalpy` (v1 kind registry: heat_rate, molar_flow,
  molar_flow_squared, pressure, temperature). E-X06-11c ("every offered policy's copy passes") now pins exactly those
  four refusals for `V2_COMPILED_POLICIES` and keeps `[]` for the five v1 policies. So ruling 1's "project policies
  admitted on `v2_compiled` iff (b)" holds for `route_admits` (d2) but no such project policy can be registered
  today. Default: validator unchanged. Needs: a ruling whether ADR 0078 D4's registry check admits the v2 kinds.
- **DECISION F8-SL18d-8.** E-X06-15's committed pre-X06 documents (`get_project`, the eight policy refusals) are held
  by decomposition: each response differs from its fixture and equals it after `without_f8_route`.
- **DECISION F8-SL18d-9.** `tests/test_t07_b3_policies.py`: `F6-compiled-v1` joins the offered policies that are
  not registry policies (beside `T08-*` and `RRC-revision-v1`); `test_an_offered_policy_is_admitted[F6-compiled-v1]`
  now asserts its refusal on SYN-001's `revision_eo` (`unsupported`, detail `{policy_id, solve_path}`, no job), the
  other five cells unchanged (`completed`).
- **DECISION F8-SL18d-10.** MR-7 (`tests/test_t08_b50_surface_content.py`): `F6-compiled-v1` is a register-sourced
  addition to `get_project`'s `solve_policies`, named by R-1081 (as `RRC-revision-v1` by R-995), stripped exactly once
  with it. `_register_entry` also accepts the colon heading form (`## R-1081: ...`) of the recent entries beside the
  dash form; the entry must still name the id.
- **docs-site:** no page lists the route values (`grep revision_coupled docs-site`: 0 hits); no edit.
- **Fixtures:** `scripts/t07_schema_fixtures.py --write`: 2 files changed (`project_summary` valid and invalid), each
  by the one `{F6-compiled-v1, b65f4377…}` entry; every other fixture `same`.
- **State between SL-18d and SL-18e:** `F6-compiled-v1` is offered and listed, but no public solve reaches
  `v2_compiled` until `select_solve_route` (SL-18e), so every public solve naming it is refused
  `policy_unsupported_on_route(F6-compiled-v1,<v1 route>)` (d6).

**Moves.** Served MCP list `D_16` 046edf692ea61e920898523755b61847f7e6882e80d6f73d8ded72cc1e4f4ed7 -> `D_17`
46ab5311f91ddea0c391d1afb5bb74952fafc844ed363be11f5858e637c267ab; only `get_job_result`'s `outputSchema`
(`run_result.anyOf[0].solve_path`: the enum value and one description sentence); `without_f8_route` gives `D_16`
exactly. R4-G3 rows moved (each equal to its `SNAPSHOT_F8` value after the strip): `solve` 46a1a200…, `submit_job`
2cae8901…, `get_job` and `cancel_job` f5980bb2…, `list_jobs` 3a228a6f…, `wait_job` a2f6f9ba…, `get_job_result`
062c3e4b…. No other served digest moved.

### SL-18d stop: V17-T10's carried-surface reference (design lane)

`tests/test_t07_v17_reference.py` fails 8 tests (`test_g16b_reference_run[V17-T10-{python,cli,http,mcp}]`,
`test_rrc1_t10_answers_rrcs_five_and_fails_t08s_four[{python,cli,http,mcp}]`): the T10 reference run now answers six
offered ids (`F6-compiled-v1` added), and T10-C3 is an `exact_set` against `t07_reference_rrc.json`'s five. R-996
(Amendment RRC-1, design lane `specifier`) rules that each content change to `get_project.solve_policies` gets its own
carried-surface reference document in T08-1's form, and lists "a later offered id without its own amendment" under
Watch for. The note (SL-18-R) does not name it. Not done here: it is a T07 V17 spec amendment (design lane). Needed: an
Amendment (call it F8-1) writing `t07_reference_f8.json` from `t07_reference_rrc.json` with exactly `carry`,
`constants.offered_policy_ids` and `tasks.V17-T10.answer.offered_policy_ids.expected` changed (the six ids), its GC
claims, and `scorer.CARRIED_SURFACE_REFERENCE_PATH` moved; the RRC-1 test then reads "meets under F8-1's, fails under
RRC-1's". Default if the design lane prefers: the same form as RRC-1. The 8 tests stay failing until then; nothing was
relaxed.

**SL-18d gate numbers (SMM-TR09).** d1 to d6 (`tests/test_f8_route_policy.py`): 9 passed. Four shards (logs
`~/.cache/line07/sl18d-s{A,B,C,D}.log`): A (`tests/f6`, `test_f1_*`, `test_f8_*`, `test_t05b_literal`, `test_x06_*`,
`test_rrc_edge3` and six policy-adjacent files) 1269 passed, 4 skipped, 0 failed; B (`test_t07_*` first 26 files) 682
passed, 28 skipped; C (`test_t07_*` last 26) 1518 passed, 10 failed: 8 the stop above, 2 fixed after the shard
(`test_t07_w1f_followup`, `test_t07_w5a_inspection`; re-run 23 passed); D (`test_t08_*`, `test_m07a_surface_chain`,
the v0.2 gate and changelog tests) 927 passed, 24 skipped, 5 failed, all `test_t08_b50_surface_content` (MR-7,
SL18d-10; re-run 8 passed). F0 PASS 9/9 (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8
105/105, M9 42/42). `t08_support_matrix --check` 0 problems; `doc_pages --check` up to date; `msg_catalogue check`
PASS; ruff check and format clean; mypy clean (489 files). SL-18e not started.

## LINE07 F8-1 (design lane, `specifier`; brief `docs/briefs/LINE07-F8-1.md`; base 24c644ef), 2026-11-30

### F8-1 stop: the brief's base is not the carried-surface reference on `main`

- **The premise, measured false.** The brief holds that `wp/V17C3` "does not move `CARRIED_SURFACE_REFERENCE_PATH`".
  `main` (125c6d60) carries the V17C3 build (merge 78da88da), and there `benchmarks/t07/v17/scorer.py:140` reads
  `CARRIED_SURFACE_REFERENCE_PATH: Final = REFERENCE_C3_PATH` (V17-c3 registration §10 WO-4, F-C3-2). `main`'s G16-b
  runs eleven tasks over five clients against `t07_reference_c3.json` (sha256
  `b839c85e7009dbe5c99872131f01941072c59051db7dac35e228a0d35320ef20`, the same on `wp/V17C3`). Its T10-C3 is the five
  RRC ids, held in exactly `constants.offered_policy_ids` and `tasks.V17-T10.answer.offered_policy_ids.expected`. The
  T10 reference answers from the live `get_project` (`main:benchmarks/t07/v17/reference.py:867`). None of `wp/F4`,
  `wp/F5`, `wp/F6`, `wp/F8` contains 78da88da.
- **Consequence.** A document built on `t07_reference_rrc.json` would clear wp/F8's 8 failures only until `main` is
  merged into wp/F8. On the merged tree G16-b reads c3, and T10-C3 fails again: six ids served, five expected. If the
  scorer line were resolved toward F8's document instead, WO-4 would be reverted: c2's T10 items 4 to 6 would come back
  into G16-b, expecting `"unsupported"` for capabilities that 0.6 serves (F-C3-2), and T11 and `mcp-http` would drop out.
- **Also measured.** On `main`, GC-19 is v17-c3's family (`run_c3_claims`, section 11 of `t07_reference.py`). F8-1's
  family is therefore GC-20 in a section 12. The live `get_project.solve_policies` at 24c644ef (fresh project, sorted)
  is `["F6-compiled-v1", "RRC-revision-v1", "T04-W12", "T06-revision-v2", "T08-ptc-v1", "T08-warm-v1"]`, with
  `F6-compiled-v1` at `b65f4377…` (R-1081).
- **Not written:** the amendment text, the generator part, `t07_reference_f8.json` and a register entry. The four
  documents are untouched: `cba24a92…`, `23b924b8…`, `f946a88f…`, `621003a8…`, the same before and after.
- **Recommended default.** This needs the orchestrator's merge action, not a scientific choice. Merge `main` into
  wp/F8 (build lane). Then one `specifier` pass on the merged tree writes Amendment F8-1 in RRC-1's form, based on
  `t07_reference_c3.json`. `t07_reference_f8.json` is c3's document with exactly these changed:
  - `carry`, a new member after `registration`;
  - `constants.offered_policy_ids` and `tasks.V17-T10.answer.offered_policy_ids.expected`, both set to the six ids
    above.

  The carry's `base` is `v17-c3` (c3's sha; G17 met, 27 of 30, verdict d8bf1962). Its `supersedes` is c3 in its
  carried-surface role (WO-4).

  GC-20, in `run_f8_claims`, holds these claims:
  - `c3.reference_frozen` (built and file);
  - `changes_exactly` (against c3, `generator_claims` aside);
  - `offered.adds_exactly_f6_compiled_sorted_unique`;
  - `offered.item_7_still_unoffered`;
  - `register.names_added_id` (R-1080 and R-1081 name `F6-compiled-v1`);
  - `carry.names_frozen_documents`;
  - `spec.*`.

  After the pass, `CARRIED_SURFACE_REFERENCE_PATH` points to the f8 document. The successor of `main`'s c3 T10 test
  reads: the T10 run meets T10-C3 under F8-1's document and fails it under c3's. There is one document for the one
  content change (R-996). GC-19.frozen keeps c1, c2, t08 and rrc frozen.
- **Rejected.** (a) The brief's rrc-based document now and a c3-based one at the merge: that makes two documents for
  one content change, and the first is read on no `main` tree. (b) The rrc-based document with the scorer line
  resolved toward it: that reverts WO-4.
- **Meanwhile** wp/F8's 8 failures stand as recorded under SL-18d. Nothing is relaxed.

### DECISION F8-1-2: ruling on F8-SL18d-7

- **The refusal stands for 0.7.** The validator is unchanged, and the refusal is listed on the merge card as "no
  project policy can use the v2 kinds in 0.7". The reasons:
  - ADR 0078 D4.3(d) (Accepted, the user) checks the keys against "the registry the solver dispatches on". A policy is
    registered without a route, so admitting `entropy_flow`, `power` and `specific_enthalpy` needs a check that
    depends on the route. That is a new rule in an Accepted ADR, not a validator edit.
  - R-1075's grant of `scales` rests on `QUANTITY_KINDS` being closed.
  - The refusal is explicit and pinned (E-X06-11c, four pointers).
  - No 0.7 scope item (R-1070) needs it.
- **Premise corrected (measured at 24c644ef).** F8-SL18d-7 says no project policy can satisfy route_admits (b). One
  can: `F6-compiled-v1`'s document with the four v2-kind entries removed registers with `problems == []`, and it
  carries `F5-phase-contract-v3` and `energy_check`. On `v2_compiled` such a policy would raise `PolicyScalesError`
  ("no residual tolerance for kind 'entropy_flow'", `v2_compiled_run.py:421-426`) at run time. **SL-18e's exit should
  add:** that policy on `v2_compiled` ends in a named refusal at admission or an explicit failure that names the
  kind, never `internal_error` and never a defaulted tolerance.
- **The widening, if wanted, goes to 0.8, not to 0.7:** an ADR 0078 amendment to D4.3(d), with keys checked against
  the union of the route registries at registration and against the named route's registry at admission. Its exit:
  - E-X06-11c's F6 copy gives `[]`;
  - a v2-kind policy on a v1 route is refused `policy_unsupported_on_route`;
  - a v3 policy without v2 kinds is refused at admission;
  - R-1075 is restated over the union.

### F8-1 second pass: Amendment F8-1 written (base 6a0c587b)

- **Written.** T07 V17 spec "## Amendment F8-1" (after RRC-1, in RRC-1's form, with Q1 and the numbered successor
  assertions F8-R1 to R4 and F8-S1 to S6); `t07_reference.py` section 12 (`carry_f8`, `f8_document`,
  `register_section`, `run_f8_claims` = GC-20, `build_f8`), `--emit-f8`, the module docstring's emit list;
  `docs/derivations/scripts/t07_reference_f8.json` (260931 bytes, sha256
  `2e1dccec4c7311a0a4905497e843ce1a9164a8640fe57fb86d57fffa6d8b7712`); register R-1082.
- **Measured.** `--check` exit 0: GC-01 to GC-15 2808/2808, GC-16 40/40, GC-17 7/7, GC-18 8/8, GC-19 73/73,
  GC-20 11/11 (control `GC-20.changes_exactly` fails as it must); claim count 2936 -> 2947. Against c3's document
  the f8 document differs in exactly `carry`, `constants.offered_policy_ids` and
  `tasks.V17-T10.answer.offered_policy_ids.expected`, plus `generator_claims` (`count` and the six `GC-20.*`
  families), as T08-1's and RRC-1's do. The five earlier documents are byte-identical before and after:
  `cba24a92…`, `23b924b8…`, `f946a88f…`, `621003a8…`, `b839c85e…`.
- **Next (build lane).** Amendment F8-1's B1 to B4: the scorer line, the RRC-1 test's new reading, the successor of
  c3's T10 test, the g16b count table, two docstrings. The 15 failures stand until then; nothing was relaxed.

### F8-1c: the v17-c3 harness tests serve C from the strip chain

- **DECISION F8-1c-1.** `tests/test_t07_v17_c3_harness.py`: a module-scoped autouse fixture `served_at_c` patches
  `harness.served_tools` to `_before_f5(mcp)` of `tests/test_t08_w2_surface_digest.py` (imported, not copied), after
  asserting 35 tools and digest `F8_SERVED_SHA256` (`de241b22…`); module scope because the `dry_run` fixture is
  module-scoped. New `test_the_campaign_cannot_run_past_c`: on the live list `check_served_surface("v17-c3")` raises
  `HarnessError` naming both digests (`de241b22…`, live `46ab5311…`). Alternative: patch per test. Reversible by:
  removing the fixture and the test. No `benchmarks/`, `src/` or expected value touched.
- **Not served by the fixture (stop).** Three tests fail for a reason other than the served list, on `main` as well:
  `test_the_c3_preflight_has_ten_preconditions_and_p1_is_the_users_card`, `test_the_preflight_command_takes_the_campaign`,
  `test_f1_the_committed_attestation_line_is_what_starts_the_campaign` expect P1 not met, but
  `docs/V17C3_DECISIONS.md:155` now carries `V17C3 P1 VERIFIED:` (commit 0c9774ad), so `p1_c3()` passes.
- **DECISION F8-1c-2 (orchestrator).** Three c3 harness tests (`test_the_c3_preflight_has_ten_preconditions_and_p1_is_the_users_card`, `test_the_preflight_command_takes_the_campaign`, `test_f1_the_committed_attestation_line_is_what_starts_the_campaign`) assumed P1 unattested; main 0c9774ad (unpushed) committed `V17C3 P1 VERIFIED: ofs-line07-v17c3-campaign …`, so they failed on main too (3 failed, 36 passed). They now read a copy of `docs/V17C3_DECISIONS.md` without lines beginning `P1_ATTESTATION_C3` (fixture `unattested_p1`); new `test_the_committed_decisions_attest_the_campaign_card` pins the committed attestation. No expected value changed. File: 41 passed. Alternative: drop the `is False` assertions (loses the refusal check). Reversible by: revert this commit.

## LINE07 SL-18e: the public dispatch (SL-18-R §8.3; base 57facc1a), 2026-11-30

Commits `868a2c7d` (the dispatch), `324d43a4` (SL18e-7), `794872c1` (tests), then this docs commit.

- **DECISION F8-SL18e-1.** Step 3a's three refusals have foundation `unassigned` (the note's default; merge card
  item 5): `construct_unavailable(<member>:v2_compiled, unassigned)` for `warm_start`, `check_tolerances`,
  `max_property_calls`, in that order, at `/body/<member>`, detail `{pointer, construct, foundation}`.
- **DECISION F8-SL18e-2.** A `V2RunRefusedError` is one `RunUnsupportedError` whose code is the refusals rendered
  and joined by `"; "` in their order. The MSG-G3 audit accepts the joined form (test
  `test_sl18e_2_several_refusals_are_joined_in_order_and_audited`: no miss), so the fallback (first code, rest in the
  detail) is not used.
- **DECISION F8-SL18e-3.** A v2-compiled solve job emits `resolve`, `bind`, `solve`, `bundle` (measured in e1);
  `plan` and `verify` are skipped.
- **DECISION F8-SL18e-4 (engineer).** One record-stack accessor: `record_stack` (and `LEGACY_STORE`) moved verbatim
  from `service_core` to `jobs/runner.py` (service_core already imports the runner; the reverse is a cycle).
  `RunContext` gains `records` (the caller's `ServiceCore.records`, passed by `ServiceCore.context()`) and
  `record_stack()` (that, else the stack over the project's directory, as a worker process opens it). The solve's
  `run_v2_compiled_session` and the reproduce job's `reproduce_bundle(store=...)` both read it. Before, the reproduce
  job passed no store (`installation_stack()`); a v1 bundle never reads it. Alternative: a new module for the
  accessor. Reversible by: reverting the runner/service_core hunks of `868a2c7d`.
- **DECISION F8-SL18e-5 (engineer).** `StatePointRefusedError` (a state point the material model refuses, e.g. a
  zero-flow feed in `_start`) maps like `ContractRefusedError`: its `coded`, rendered. The note lists three
  exceptions; without this one S-8's dormant variant ended `internal_error`.
- **DECISION F8-SL18e-6 (engineer).** `PolicyScalesError` maps to `policy_unsupported_on_route(<id>,v2_compiled)`
  with detail `{policy_id, solve_path, missing: <the error's text>}`; `RunUnsupportedError` gains an optional
  `detail` that `_typed_end` merges under `reason` and the route keys. The message stays the code; the kind is named
  in `detail.missing`. Alternative: `<code>: <text>` as the message.
- **DECISION F8-SL18e-7 (engineer, isolated in `324d43a4`).** A v2-compiled run whose connections carry more than
  one amount is refused `construct_unavailable(flash:multicomponent, F5-WO2)` in `_topology` before any unit is
  built: `std.turbine` raised an untyped `ValueError` ("carries one amount in the slice") for S-8's two-component
  feed. No C = 1 run moves (tests/f6 160 passed). Not done in `std/machines.py`, whose bytes the std descriptors
  hash. Reversible by: reverting `324d43a4`.
- **R4 measured:** `CheckPolicy()` equals admission's default (sha256 `21c44e10…`); the admitted one is passed anyway.

**F8-1-2's exit (measured).** `F6-compiled-v1` without the four v2-kind entries, as `user.f6-without-v2-kinds`,
registers, meets `route_admits`, and its public solve on FB-04 ends `failed`, `unsupported`, message
`policy_unsupported_on_route(user.f6-without-v2-kinds,v2_compiled)`, `detail.missing` = "policy carries no
scales['specific_enthalpy'] (ADR 0063 D6)" (raised by `energy_scales` in `_material`, before the row tolerances), no
bundle. It is a run-time typed end, not an admission refusal, and the kind is in the detail, not the message.

**S-8's five variants of FB-04 (e5, measured):**

| variant | construction | path | code |
| --- | --- | --- | --- |
| two-component feed | s07 N2 added, `n_n2` = 1 | admitted; job `failed` `unsupported` at run | `construct_unavailable(flash:multicomponent, F5-WO2)` (SL18e-7) |
| dormant turbine inlet | `n_feed` = 0 | admitted; job `failed` `unsupported` at run | `construct_unavailable(flash:zero_flow, F6-WO4)`: the start's feed flash refuses before the contract sees the form; S-8 names `zero_flow_form:present` |
| connected `work` port | energy `W1` `sink.work` -> `turbine.work`, `work-v1` | `revision_not_ready` at step 2, 0 jobs | `construct_unavailable(energy:W1, F6-WO7)` (beside `port_unsupported(sink, work)` and F2's `property_methods, F4` preview) |
| `std.turbine` on `nTP-v1` | both connections' definition `nTP-v1` | `revision_not_ready` at step 2, 0 jobs | no `construct_unavailable(…, F6-WO5)`: `capability_missing(std.*, composed.iapws95-v1, conn:nTP-v1)`, `definition_incompatible`, `thermal_coordinate_mismatch(nTP-v1)` and others |
| an expression | reaction set `rs`, kinetics `{expression, 1.0.0}` | `revision_not_ready` at step 2, 0 jobs | `construct_unavailable(expression:rs, F6-WO3)` |

None completed, none wrote a bundle. G11's "expected `construct_unavailable`" holds for three of five; the dormant and
`nTP-v1` variants refuse typed with other codes (for the orchestrator and SL-19).

**`solve_path` comparison sites in `src/`** (`grep -rnE 'solve_path\s*(==|!=|in )'`, plus dispatch reads):
handles `v2_compiled`: `revision_run.bind_route` (:301), `admission.admit_solve` (3a), `runner._resolve` and
`runner.solve`, `policies.route_admits` (:201), `policies.resolve_policy` (`ROUTE_DEFAULT_POLICY`). Unreachable by
`v2_compiled` by construction (a v2-compiled route never reaches them: `runner.solve` branches before them, or their
route comes from `select_route`/`bind_route` of a v1 path): `revision_run` :311, :313, :370, :536, :562, :565, :572,
:610, :629, :640, :1108, :1223, :1238, :1243, :1255, :1259 (`solve_route`, `run_revision_session` and helpers, v1
only); `runner` :364 (`declared_coupled_start`), :688, :792 (`_warm_start`), :810 (`_continuation`), all in the v1
branch; `revision_replay` :435 (`SOLVE_PATHS` has no `v2_compiled`; a v2 bundle goes to `_reproduce_v2` first), :450;
`trust_region_parent` :81, :130 and `studies/nlp/request` :621 (`select_route`); `run/identity` :119, `run/bundle`
:278 (read `solve-path.json`, which a v2 bundle lacks).

**Open (escalated, not fixed).** `get_stream_table` on a v2-compiled job ends `internal_error` ("the bundle's
revision does not parse: schema_invalid(/schema_version)"): `stream_table` reads the v2 `revision.json` with the v1
parser. A typed refusal or a v2 stream table is an ADR 0068 question. Default: unchanged in SL-18e. Ruled: LINE07-SL-18-R2 §12.4.

**SL-18e gate numbers (SMM-TR09, logs `~/.cache/line07/sl18e-*.log`).** `tests/test_f8_v2_public.py` 74 passed.
Shard A (`tests/f6`, `test_f1_*`, `test_f8_*`, `test_t05b_literal`, `test_x06_*`, `test_m07a_surface_chain`,
`test_t08_w2_*`) 1031 passed, 3 skipped, 0 failed. Shard B (`test_t07_*` first 27, with `test_t07_b3_policies`) 687 passed, 28 skipped, 1 failed;
shard C (last 28, with `test_t07_v17_reference`, `test_t07_v17_c3_harness`) 1660 passed, 2 failed. The 3 failures patched `select_route` on admission and the runner; repointed to `select_solve_route` in
`794872c1` (with `test_m02_experiment_body_isolation`'s tripwires): those three files 152 passed. F0 PASS 9/9 (M1
50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). No served digest moved
(the surface suites pass unchanged; no c_18, R-1083 not used). `t07_schema_fixtures.py --write`: every fixture
`same`. `msg_catalogue check` PASS; `doc_pages --check` up to date; `t08_support_matrix --check` 0 problems; ruff
check and format clean; mypy `src/openflowsheet/application` clean.

## SL-18f (LINE07-SL-18-R2 §12.6)

Code: `v2_compiled_run._dormant_refusal` (called in `_start`'s `std.feed` branch before `model.open`; a dormant
feed outlet ends `construct_unavailable(zero_flow_form:present, F6-WO4)`); `stream_table.from_bundle` refuses a
manifest with `bundle_format` `unsupported`, `construct_unavailable(stream_table:<fmt>, unassigned)`. Text pastes:
`docs/derivations/LINE07-slice.md` S-8 (12.5.1) and `docs/adr/0068-stream-table.md` D2 (12.5.2).

- **SL18f-1:** every `definition_incompatible` string of 12.5.3's `ntp` row matched as written (substring of a FAIL
  check message): no substitution; SL-19 takes 12.5.3's strings.
- **SL18f-2:** no new transport test (the shared `unsupported` branch is tested in `tests/test_st_operation.py`).

**G17** (FB-04 direct `run_v2_compiled_session`, run_id `g17`, one script, b1d4a2e4 in a detached worktree vs
the SL-18f code): equal.
`model_version` FSR2-31a6aa2ba65f@ff4fc85e34377ccd2386105d2e9912080bc13c9413857468f28485884dff9a48;
`structural_sha256` 00eafb491360d6b51613f46ea1b63eeaefc8c621814f68619893ebb1996eeb4c;
`artifact_r0_sha256` 35f4b790bf8f52dcf8773321c97e5af782286a9318d9087a21accac80fc52132;
`state_sha256` (sorted, every key of that name in the bundle's JSON) [b77e8241d5f9713b58f222a6a005d53480f5d139c1e7a50709b35e35d2a8594c].

**Gate numbers (SMM-TR09).** `tests/test_f8_v2_public.py` 76 passed (74 + the two new tests; S8_PATHS now tuples,
5 cases). F0 PASS 9/9. G18: `test_sl18f_3_*` passes (`unsupported`, audited `refused`/`unsupported`).
Battery (`tests/f6`, `test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`, `test_st_*`, `test_s11_*`, `test_f8_v2_route`, `test_f1_operations`, `test_x06_mcp_http`, `test_t05b_literal`): 3977 passed, 34 skipped, 0 failed (log `~/.cache/line07/f8f-battery.log`); no served digest moved. `msg_catalogue check` PASS; ruff check and format clean; mypy `src/openflowsheet/application` clean.


## SL-19 (LINE07-SL-19; `scripts/slice_e2e.py`, `tests/test_sl19_slice_e2e.py`; base 44c622a1)

Commits: e0038ba5 (script and test), 14911c8f (SL19-1, the CI step). The harness runs from a clean `--work`
directory: `.claude/skills/line07/run.sh sl19-e2e python scripts/slice_e2e.py --work <scratch>` (about 155 s; log
`~/.cache/line07/sl19-e2e.log`; full detail JSON `<scratch>/slice_e2e.json`, here
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/58ebdb09-dd41-417c-94a9-b51b2d273dbe/scratchpad/wfinal/slice_e2e.json`).

**Result at 14911c8f: `SUMMARY slice_e2e FAIL 4/8`. S-2, S-5, S-6 and S-8 are NOT MET.** The harness changed no
source; the three causes are in the tree at this head, outside SL-19's allowed files, so they are reported, not fixed.

```
S-1 PASS outcome compiled refusals 0; 1 revision, 1 change set; admitted on main with composed.iapws95-v1/mat-v1: std.feed, std.turbine, std.sink
S-2 FAIL the installed wheel's run is failed v2_compiled, error internal_error the job runner raised DataLockError; see the log DataLockError; no bundle, no outlet to compare
S-3 PASS tests/f6/test_std_turbine.py -k g3_f (SL-15's perturbed-start test): 1 passed, 0 failed
S-4 PASS bundle_format openflowsheet-bundle-v2; verify_bundle ok=True; data-lock sha == data_lock_sha256 True; registry-snapshot sha == snapshot_sha256 True; validation entries [] == entries_read []; extensions_used 6 rows == derived True; rerun usage [['connection_definition', 'mat-v1', '1.0.0'], ['property_method', 'composed.iapws95-v1', '1.0.0'], ['unit_model', 'std.feed', '1.0.0'], ['unit_model', 'std.sink', '1.0.0'], ['unit_model', 'std.turbine', '1.0.0']] == write usage True, subset of extensions_used True
S-5 FAIL ['wheel->checkout: no bundle written by the wheel (S-2 failed)'] | checkout->wheel: exact_replay MATCH, 0 differences, bitwise floats True, structural/R0/state sha equal {'artifact_r0_sha256': True, 'state_sha256': True, 'structural_sha256': True}
S-6 FAIL ["S-2's run did not complete; R0 compared with the checkout's run instead", "without: inspected_archived_results NOT_RUN ['data_unavailable(e656cf32046753fa8ad8972162c64ef8a13c337d4a392cbcd5e55361e2073e8d)', 'no rerun was supplied']"] | record e656cf320467 under source user.s05 assessed unknown, referenced not embedded; without: inspected_archived_results NOT_RUN ['data_unavailable(e656cf32046753fa8ad8972162c64ef8a13c337d4a392cbcd5e55361e2073e8d)', 'no rerun was supplied']; writing project: exact_replay MATCH; certificate R0 equal to S-2's True (artifact_r0 True), data_lock_sha256 differs True
S-7 PASS F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42; E-F5-1 1 passed 0 failed; E-F8-1 3 passed 0 failed; E-F8-10 3 passed 0 failed; surface suites not rerun (the orchestrator judges them)
S-8 FAIL ["S-2's job did not complete (no v2 bundle for its stream table)", "get_stream_table: exit 6 not_found 'job job-000001 has no replay bundle'"] | two-component feed run refused 1 string(s); dormant turbine inlet run refused 1 string(s); connected work port step 2 refused 1 string(s); std.turbine on nTP-v1 step 2 refused 4 string(s); an expression step 2 refused 1 string(s); get_stream_table not_found 'job job-000001 has no replay bundle' foundation None bundle_format None; get_job/get_job_result/list_job_events no internal_error True
SUMMARY slice_e2e FAIL 4/8
```

**Findings (each measured; none is a harness defect)**

- **F-1 (S-2, S-5, S-8; D-S8's claim).** The installed wheel cannot run FB-04: `benchmarks/s05/components.yaml`
  (the water record, `legacy.s05`) is neither in `resources.PACKAGED` nor in `pyproject.toml` package-data nor linked
  under `src/openflowsheet/_data/benchmarks/s05/` (only `iapws95_coefficients.json` is), so
  `records/importers/legacy.available_bytes` finds no copy in an installed tree and `build_lock` raises
  `DataLockError(data_unavailable)`. The public `solve` of the wheel ends `job_status failed`, `error.code
  internal_error` ("the job runner raised DataLockError"), no bundle. The checkout-written bundle embeds the record, so
  the direction checkout->wheel of S-5 is `exact_replay MATCH`, 0 differences, bitwise floats, structural, R0 and
  state hashes equal; the direction wheel->checkout has no bundle. **Falsifier (scratch copy, not the tree):** a
  `git archive` of 44c622a1 with three lines added (a `"benchmarks/s05/components.yaml"` entry in `resources.PACKAGED`,
  the same in `pyproject.toml` package-data, and the `_data/benchmarks/s05/components.yaml` symlink, as the coefficient
  file has) run through this script unchanged gave `SUMMARY slice_e2e FAIL 7/8`: S-1, S-2 (beta |d| 4.06e-16, h
  2.17e-10 J/kg, T 1.11e-13 K, W rel 7.05e-16; energy -1.46e-11 <= tau_E 1.8135e-02), S-3, S-4, S-5 (both directions
  `exact_replay MATCH`), S-7, S-8 PASS; S-6 FAIL by F-2 alone. Note the unpatched wheel has the same registry and
  self hashes as the checkout (`registry_sha256` 7a091ad368ca, self hash of `composed.iapws95-v1` 193e9da9ab6a), so
  the fix is a packaging change, not an identity change; `resources.py` is among the self-hashed files, so the fix
  moves those hashes in the checkout and the wheel alike (F0 and the registered bundle hashes need a look by whoever
  makes it).
- **F-2 (S-6).** The public `reproduce` of the S-6 variant in a project without the record gives
  `inspected_archived_results`, `NOT_RUN`, reasons `[data_unavailable(e656cf32...), "no rerun was supplied"]`, not
  the single reason S-6 states. `_reproduce_v2` returns `replay_v2(directory, None, ...)`'s report as it is when it
  inspects; the v1 path's `_inspected` strips "no rerun was supplied" (`revision_replay.py:143`, `:586`). The
  registered E-F8-4 tests pass a rerun, so they see one reason. In the writing project the same bundle is
  `exact_replay MATCH`; the variant's certificate R0 projection equals S-2's (the checkout run's, as S-2 did not
  complete) and its `data_lock_sha256` differs. Either the v2 reproduce strips the reason or S-6's criterion takes an
  erratum: a design-lane call; the harness asserts the criterion as written.
- **F-3 (not an S-n; for the record).** `openflowsheet inspect <bundle>` on a real v2 bundle ends `internal_error`
  (`BundleError: the bundle has no artifact 'solve-events.json'`, `cli.py:280`); `test_the_cli_inspects_a_v2_bundle`
  passes on its own fixture. The reproduce, solve and job operations are unaffected.
- **F-4.** A job failing for a missing record ends `internal_error` where a typed `unsupported` or `data_unavailable`
  is the pattern of S-8's erratum ("no operation on a v2-compiled job ends `internal_error`"); same cause as F-1.

**DECISIONs (each reversible by editing the one place named)**

- **SL19-1:** `slice_e2e.py` is a step of CI's `clean-install` job (both architectures), run with the clean
  environment's interpreter and `--only S-1,S-2,S-4,S-5,S-6,S-8` (S-3 and S-7 need pytest, which that environment lacks;
  the test jobs run them). Alternative: no step. Reversible by reverting 14911c8f. **At this head the step fails** (F-1,
  F-2) until they are resolved.
- **SL19-2 (S-2 tolerances):** `reference.json` states none; SL-01's registration `docs/derivations/FB04-registration.md`
  section 4 does, and they are applied: beta 1e-10 absolute, h 1e-5 J/kg absolute, T 3e-9 K, W 1e-9 relative (all
  tighter than or equal to the slice's defaults; the defaults are reported in the JSON as `slice_defaults_met`). Edit
  `TOLERANCES`.
- **SL19-3 (S-2 numbers):** h and W are read from the bundle's `solution-state.json`; the outlet T and beta are not
  returned by any public operation (`get_stream_table` is refused for a v2 job by design), so a worker re-solves the
  bundle's revision on `run_v2_compiled` and reads the `S2` stream point, asserting its state equals the bundle's bitwise.
- **SL19-4 (S-1):** the admission outcome and refusal count come from `v2_admission(parse(revision.json))` in a worker
  (no operation returns them); the public evidence is `commit_change`'s validation check `PASS` "admitted by the v2
  compiler (D-S5)", one revision, and `check_admission` in its per-side form (`sides`, side `main`) for `std.feed`,
  `std.turbine`, `std.sink` with `composed.iapws95-v1` and `mat-v1`.
- **SL19-5 (S-6):** "project-imported record under a source assessed `unknown`" cannot be driven through the public
  `solve`: the validation context (`validation.revision_context`) knows legacy records only, so a revision naming a
  project-registered record validates `component_unknown(H2O)` (measured) and `solve` refuses it
  `revision_not_ready`. The record is registered and assessed through the public operations (`register_record`: the s05
  water with `legacy.s05` renamed `user.s05` and the reserved `legacy` member removed; `assess_rights` scope `source`,
  `unknown`), the run is `run_v2_compiled_session` on the project's record stack (the route's own function, as the
  tests drive it), and `reproduce` (in the writing project and in an empty one) is public.
- **SL19-6 (S-4):** the write run's own usage record is not stored, so a worker runs the session once more from the
  bundle's revision on the project's stack to get `entries_read` at the converged state and the write usage; the
  rerun's usage is `reproduce_bundle`'s own session, read through a spy on `run_v2_compiled_session` (as
  `test_sl18c_c3`). FB-04's validation entries and `entries_read` are both empty (the water record carries one entry
  that the IAPWS-95 method does not read); the comparison is still made.
- **SL19-7 (S-5):** "every `state_sha256`" is every key of that name in the bundle's artifacts, compared by artifact
  name (the G17 convention); the structural and R0 hashes are the rerun manifest's. Public `reproduce` gives the mode,
  verdict, differences and `bitwise_floats`.
- **SL19-8 (S-3, S-7):** S-3 is `tests/f6/test_std_turbine.py -k g3_f` (SL-15's one perturbed-start test; it asserts
  the criterion's numbers itself). S-7 runs `corpus_identity.py --check` (nine measures, each n/n) and `-k e_f5_1` in
  `tests/f5/test_dispatch.py`, `-k e_f8_1` in `tests/test_f8_replay_v2.py`, `-k e_f8_10` in `tests/test_f8_bundle_v2.py`
  and `tests/test_f8_manifest_v2.py`; the surface suites are not rerun.
- **SL19-9 (method):** the wheel is built by `pip wheel --no-deps` from a `git archive` of HEAD placed in `<work>`
  (the tree is never written; the build needs pip's isolated build environment), installed `--no-deps --target
  <work>/site`; every run and replay carries the thread pins (`OPENBLAS`, `OMP`, `MKL` = 1; unset is never exact); every
  subprocess runs from `<work>/cwd`; `--site` (development) reuses an installed tree and says it is not D-S8 evidence;
  the exit status is 0 iff every check that ran passed, and the SUMMARY line is `FAIL` for any subset.
- **S-8** is 12.5.3's five rows, built from FB-04's change set as `S8_PATHS` does (the test asserts the harness's table
  equals it), plus `get_stream_table` of S-2's job and `get_job`, `get_job_result`, `list_job_events` of it (no
  `internal_error`). Its five rows PASS at this head; its stream-table part fails only because S-2's job did not complete.

## SL-19b (LINE07-SL-19b; base 3d4ff4b8)

Commits: a65e109b (F-1), 7c9d81e0 (F-2), e219bbf5 (F-3), 23c5dbff (SL19b-2, L40), 740fca01 (F-1 follow-up:
G3's structure pin), cd428d0c (SL19b-2 follow-up: two `message_entry` fixtures), this section.

**Result.** `.claude/skills/line07/run.sh sl19b-e2e python scripts/slice_e2e.py --work <scratch>`: `SUMMARY slice_e2e
PASS 8/8` (log `~/.cache/line07/sl19b-e2e.log`). S-2: beta |d| 4.06e-16, h 2.17e-10 J/kg, T 1.11e-13 K, W rel
7.05e-16, energy -1.46e-11 <= tau_E 1.8135e-02: the SL-19 falsifier's numbers exactly. CI form (wheel of HEAD from a
`git archive`, a fresh venv with `-c requirements.lock` and no pytest, the wheel `--no-deps`, run from outside the
tree, `--only S-1,S-2,S-4,S-5,S-6,S-8`): six of six PASS, exit 0, the same S-2 numbers; its SUMMARY line reads `FAIL
6/8` because SL19-9 prints FAIL for any subset (log `~/.cache/line07/sl19b-e2e-ci.log`). CI's step judges the exit
status.

**F-1 identity moves** (all from `resources.py`'s bytes, which `compile/structure_v2.COMPILER_MODULES` and the four
composed methods' implementation sets in `registry/builtin/methods.json` hash; no float moved):

| identity | old | new | registration |
| --- | --- | --- | --- |
| `compiler_sha256()` | 73fa6630a4a0a63216514cb373e51f6a336edcdd9fc5c70963678dc7fdabc0a8 | f55364df9230272022afd74d5d62f3545ac719e1f9432ccb8ad956ca108ae36e | none pins it (grep) |
| built-in `registry_sha256` (E-F1-5) | 7a091ad368ca8074ba40b9d92c53f7f828098a3c77cfa209b13c71c9cbf175d5 | 644cebd9a5001ad7ddbdede0ba4d494653db8786a9368091230210b979eddcf2 | `scripts/registry_builtin.py --write`, `--check` clean |
| self `composed.coolprop-heos-v1` | 305d8371360df0b3012b1b9eefe1a58ef1eafd9ddbf7365e3fa70becfb7097e9 | 880f9f1cdbdf853b22db7c1470934789bbe30c085919862a9d72aec0fad74b11 | none pins it |
| self `composed.iapws95-v1` | 193e9da9ab6ace9e95f9d1c4c0445ad1629e55398d2328a98e9d630a166dbbe2 | 1b6c459e9248b3353560a218a95fdc7308a55d52375641e193de4af8f1f83e69 | none pins it |
| self `composed.pr-c1-v1` | 10b351f580862d23f42f56c0b0df5aacd008f20328a325e8bf2add91605dc3d3 | 435cdaa9c78c6763c51366e6f5889aa94f7bcd84a345dfcb9e071ff814ca42a5 | none pins it |
| self `composed.wilson-ig-v2` | 9eed6068580eec0352f2b3c878998254d02574a315a6a6625d968a92fedba9ab | 04f53154ff3a3a6cb7972b88febb27e5727d1c18e1ffb2fa1f278933f4acfaf3 | none pins it |
| G17 `model_version` | FSR2-31a6aa2ba65f@ff4fc85e34377ccd2386105d2e9912080bc13c9413857468f28485884dff9a48 | FSR2-31a6aa2ba65f@1704b7a86291666c03bfaf087fbde3b6ac53b7411ff921956e56788862f75cad | none pins it |
| G17 `structural_sha256` | 00eafb491360d6b51613f46ea1b63eeaefc8c621814f68619893ebb1996eeb4c | 17496c93b92eda2ed30069d89cf72c9327c6cc00d99f4d547f7b7e01eea64a2d | none pins it |
| FB-04 `data_lock_sha256` (G3 fixture's run) | 93d71487d59c3395dd66d597012ac48e371d4878ddcb9f9be71847b41b5429e1 | aececa47518cca67fd17cc771c9b0698d2e818de11e5156f3ca04c00d0c33f5a | through `composed.iapws95-v1`'s `implementation_sha256`; no pin |
| G3 structure without unit sources (`test_f8_v2_route.py`) | 064e7543d89c04b7cc692234582e806474d2a0634ac522875b54c093c009b181 | 46111eace8ad5672bf75cce04e3b8339d94a7dff2c24393e0309a8797aa5f7be | 740fca01: new pin, and with the `compiler` and `data_lock` rows at their old values the document is 064e7543 exactly; the unit rows move by their sides' `method_set_sha256` |
| message catalogue `sha256` (by L40, SL19b-2) | f50466825ee58e8e2cb1e791420ac9b9a251f33a0a9932bfa0d4e069b41af136 | b65f624d038654e2bc290bbc803cd7d9a894bb06bc904f0661854b9eb70ca1e3 | cd428d0c: `t07_schema_fixtures.py --write`, two fixtures, that member only |

Unchanged: G17 `artifact_r0_sha256` 35f4b790... and `state_sha256` [b77e8241...]; `registry/builtin/tables.sha256` (the
tables list paths, not hashes); F0 9/9 (M9's 42 files exclude `resources.py`); the served digests (surface suites
pass); the X05 lock; the message catalogue apart from L40. New pins: T08.A32 `ATTRIBUTED_DATA` entry for the record,
SHA-256 2950a28ed5f1fcf87d27677f63f0a8734de1e0f7bd07d252f1ece5227bae5db7, with controls (`PRE_SL19B_NOTICE_BYTES`
9207, changed bytes); T08 W4's packaged-file count 16 -> 17. The rights entry (`rights-register.json`, `legacy.s05`:
permitted, attribution) allows the wheel; NOTICE gains an appended block naming the path with IAPWS's three strings.

**Gate numbers (SMM-TR09, at 23c5dbff).** Battery (`tests/test_f8_*.py`, `tests/f4/`, `tests/f5/`, `tests/f6/`,
`test_t07_*`, `test_t08_*`, `test_m07a_*`, `test_t05b_literal`, `test_sl19_slice_e2e`, `test_x05_*`, `test_s05_*`,
`test_f1_*`, `test_f2_*`, `test_f3_*`, `test_x04_shell_and_docs`, `test_msg_coverage`, `test_v03_*`,
`test_s07_registration`, `test_m01_records`, `test_st_*`): 3 failed, 5771 passed, 57 skipped (log
`~/.cache/line07/sl19b-battery.log`). Two were registrations this WO owed (740fca01, cd428d0c; the two files then
pass); the third, `test_v03_semantic_roles.py::test_a31_a_no_source_file_names_the_role`, fails identically at the
base 3d4ff4b8 (measured in a detached scratch worktree; outside this WO's acceptance list and its files). F0 PASS 9/9
(S-7). `registry_builtin --check` clean; `msg_catalogue check` PASS; `t08_support_matrix --check` 0 problems; ruff
check and format clean over src, tests, scripts; mypy `src/openflowsheet/application` clean.

**DECISIONs (each reversible by reverting its commit or the one entry named)**

- **SL19b-1 (not taken):** `inspect` already read v2 bundles with the v2 reader (review F8 M2); only the trace
  section lacked a guard for `solve-events.json`, which a v2-compiled bundle does not write. Per the brief's fallback
  that guard is the fix (e219bbf5): the section prints "not recorded", the exit status stays the integrity verdict, v1
  output unchanged. The CLI `inspect` is not an audited operation.
- **SL19b-2:** L40 (`support_envelope.yaml`) names the record (23c5dbff), since "and nothing else" would be false
  (R-617 rejected leaving L40 false); `limitations.yaml` re-synced, `docs/support-matrix.md` re-emitted.
- **SL19b-3:** the record is T08.A32 *attributed* data (R-617's rule, as Wilson's `s10/records.yaml`), not
  `SHIPPED_DATA` (m01's class): its rights carry IAPWS's condition. Alternative: `SHIPPED_DATA`.
- **SL19b-4 (for the reviewer):** S05.A26 (a) (S05 spec §16.2) said nothing else below `benchmarks/s05` is an entry;
  the test now asserts the exact other entry list `["benchmarks/s05/components.yaml"]`. Not a relaxation (an exact
  set, one file entry, no directory entry), but it amends a registered spec assertion from the build lane.
- **SL19b-5:** F-2 drops "no rerun was supplied" only where another reason remains (a decision whose only reason is
  that one keeps it, as v1's `_inspected(directory)` does).

**0.6.0 wheel.** Built at main 012563de (`pip wheel --no-deps` of a `git archive`; `resources.py`, the legacy importer
and `revision_flowsheet.py` byte-equal to v0.6.0, pyproject differs in the version line only): it carries only
`iapws95_coefficients.json` under `_data/benchmarks/s05`, yet TH-C1 (IAPWS-95, v1 route) from the installed wheel,
outside the tree, commits and solves `completed`, `CONVERGED`. The v1 route does not read the record file, so 0.6.0
does not have the defect; nothing changed on main.

**SL19-5 (measured; no code).** None of the three ADRs says whether a project-registered record must validate on the
public route. ADR 0067 D4 (`docs/adr/0067-F8-identity-replay-evidence.md:90-97`) rules embedding versus referencing
of a record the lock names, by rights; it presumes such records reach a bundle and is silent on validation. ADR 0060
D5 (`docs/adr/0060-F1-extension-registry.md:212`): admission checks no component coverage or anything a revision
supplies. ADR 0062 D12 (`docs/adr/0062-F2-material-model.md:276-283`) is the lowering criterion: a non-legacy
component set is refused `construct_unavailable(component:<id>, F4)` on the lowered path, which FB-04 does not take.
The legacy-only `revision_context` is the build decision F2 WO6b-4 (`docs/F2_DECISIONS.md:589-594`), whose recorded
alternative is "components from the project's F3 record store (F4's)"; ADR 0061 D8
(`docs/adr/0061-F3-component-data.md:273-280`) reads records through `[project store, legacy store]`, data locks
included. So the question is open, deferred by WO6b-4 to F4; a design-lane call.

## FR1 (LINE07-F6F8-FR1; the SL-20 must-fixes; base 0d16b5c0)

- **F-1:** ruling 1's line pasted into ADR 0065 D15 verbatim (its conditional `model_version` clause included, as
  written); A31 (a) restated in `tests/test_v03_semantic_roles.py` as five AST tests (sites, lowering, admission,
  binding, declaring files) plus a read-form control; (c) runs FB-04 twice. Measured: R0 35f4b790... and both
  `state_sha256` b77e8241... equal with every role `other`; `model_version` differs (F-6, FR2). 32 passed.
- **F-2:** `_unbuilt` refuses `phase_assertion:<c>` (F5), `references:<instance>` (F6), `section:<namespace>` (F6),
  the lowering's own foundations (the review: "the lowering's own code ... the same way"). A `references` or
  `phase_assertion` member is refused on presence, as the lowering does.
- **DECISION F8-FR1-1:** the parity test (every kind `lower._unclassified`/`_structure` refuses is refused by `admit`
  or listed as honoured) found a fourth gap the review did not name: a reaction set whose kinetics is not an
  `expression` (or has none) was `compiled` and ignored (measured on FB-04 + `power_law`: `compiled`, no refusal).
  `_unbuilt` refuses it `construct_unavailable(reaction_set:<id>, F6)` (the lowering's code); an `expression` set
  keeps its one refusal `expression:<id>, F6-WO3`, so S-8's registered strings do not move. Alternative: refuse
  every reaction set `reaction_set:<id>` besides `expression:<id>` (moves S-8's expression variant). Reversible by
  reverting this commit (the parity test then fails on `reaction_set`, by design). Honoured (the test's `HONOURED`):
  `thermal_coordinate`, `semantic_role`, `definition`, `target` (a `{variable}` target). `probe` and `parameter`
  endpoints exist only on signal connections (schema), refused `signal:<c>, F6-WO7`.
- **F-3 STOPPED (not committed).** The minimal fix (`bounds_and_domain.<unit>.efficiency` in `unit_checks`, v1's
  `outside`, tolerance 0) works: `eta` 1.5 gives value -0.5, 0.0 gives 1.0, both `FAILED`; FB-04 stays `VERIFIED`
  with 39 checks (36 pass, one more). No std byte and no state moves (`solution-state.json` 93721a5d...). But the
  certificate is inside R0, so FB-04's `artifact_r0_sha256` moves 35f4b790... -> 71b6cdde1c519bce4bdf70bf292496e4
  cb5dbe6565dd39a165aa4df8e4a7e7a7, which the brief lists as a stop. The move decomposes exactly: the new
  certificate with that one row removed equals the old certificate member for member. Needs: the caller's
  acceptance of the R0 move (re-pin `FB04_R0_BASE` with this decomposition registered), or another placement.
- **DECISION F8-FR1-2 (F-4 (a)):** `_refused_typed` maps `DomainError` to `RunUnsupportedError` whose code is the
  message after the `<instance>#<point>: ` prefix, the provider's own text, which the catalogue parses with all
  params (`out_of_domain: temperature 200.0 K outside [273.16, 1273.15] K`); `detail.point` = `feed#feed`. A
  message without that prefix is the code whole. Alternative: `out_of_domain(<point>)`, which the parser reads with
  no params (measured). No bundle is written (a refusal before the solve).
- **DECISION F8-FR1-3 (F-4 (b)):** an unopened point (signature `None`) is absent from `state_points`, the review's
  first option; the turbine at `p_spec = 1 Pa` now ends `completed`, `EVALUATION_ERROR`, `FAILED`, with its bundle.
  Alternative: refuse typed. FB-04's R0, certificate and state are unchanged (measured equal).
- **F-8:** `tests/test_f8_fr1.py` pins the guard to the turbine's raise (AST of `Turbine.contribute`); measured with
  the guard removed: `ValueError: turbine: std.turbine carries one amount in the slice`, test fails. Carry registered
  in `docs/F5_DECISIONS.md` (appended section, with S2-4's `mole[<component>]`).
- **SL18c-2 (ruling 6, :880):** `_builder`'s `KeyError`/`ValueError` branch raises `AssertionError` (an explicit
  raise, not `assert`, so it holds under `-O`, F-9's point); `factory_unavailable` keeps
  `construct_unavailable(v2_unit:<model>, F6-WO5)`.
- **Texts (one docs commit):** ruling 3's A26 (a) row and the rationale line's "each further file needs a ship
  decision" into `docs/derivations/S05-IAPWS95-spec.md` §16.2; ruling 2's S-6 erratum into
  `docs/derivations/LINE07-slice.md` §5 S-6. F-15: L40's tail (`benchmarks/t08/support_envelope.yaml`) now names
  the vetted real records (M01's five, L01's nine, Wilson's three) and the provider-identity records (IAPWS-95
  water, CoolProp), as T08.A32 enforces; re-synced through `msg_catalogue.py sync-limitations` (`limitations.yaml`),
  `t08_support_matrix.py --emit` (`docs/support-matrix.md`) and `t07_schema_fixtures.py --write` (the two
  `message_entry` fixtures, the catalogue `sha256` member only). Message catalogue `sha256` b65f624d038654e2bc290bbc
  803cd7d9a894bb06bc904f0661854b9eb70ca1e3 -> 9fa7d4dd87b7faa354c8cb67935cd1183d03a7c7b05269e9e1eafba6b9b373e7 (L40
  only; no other pin, grep). `msg_catalogue.py check` PASS (479 entries), `t08_support_matrix.py --check` 0 problems.

## FR2 (LINE07-F6F8-FR2; the v2 identity moves F-3 and F-6, and F-7; base bc9cb3f8)

- **F-3 (item 1; LINE07_DECISIONS 2026-11-30 accepts the R0 move).** FR1's patch applied unchanged: the v2
  certificate's `unit_checks` carry `bounds_and_domain.<unit>.efficiency` (v1's `outside`, tolerance 0). FB-04:
  `artifact_r0_sha256` 35f4b790bf8f52dcf8773321c97e5af782286a9318d9087a21accac80fc52132 ->
  71b6cdde1c519bce4bdf70bf292496e4cb5dbe6565dd39a165aa4df8e4a7e7a7; decomposed: R0 recomputed from the bundle's
  written artifacts with that one certificate row removed is 35f4b790 bitwise. The manifest's `structural_sha256`
  holds R0, so it moves with it: 17496c93b92eda2ed30069d89cf72c9327c6cc00d99f4d547f7b7e01eea64a2d ->
  1fca5b220182735c0c9a2fa2df7b8832ccf26bebd1d277d2fdcb5f239f96d846; decomposed: the structural document with R0 at
  35f4b790 hashes to 17496c93. Pinned in `tests/test_f8_v2_route.py` (`FB04_R0_FR2`,
  `test_fr2_f3_r0_moves_only_by_the_efficiency_row`). `model_version`, `state_sha256` b77e8241...,
  `solution-state.json` 93721a5d... and the unknowns (`FB04_X_BASE`) unchanged. `eta` 1.5 and 0.0 through public
  `solve`: `completed`, `FAILED`, the row `fail` with value -0.5 and 1.0 (`tests/test_f8_fr2.py`). Old code: the
  three new tests and the G3 pin fail (4 failed, measured by reverting `v2_certificate.py`).
- **F-6 (item 2; LINE07_DECISIONS 2026-11-30 adopts it).** ADR 0065 D3 gains the line "Amended (SL-20 F-6): ...";
  `structure_v2.configuration_document` keeps of an instance, a connection and a `sections` entry only the members
  that select rows or ids. FB-04 (three roles; no notes, descriptions or sections): `configuration_sha256`
  31a6aa2ba65f2c697762b077ff9d15e2cfb3f5635919990b9a2eb1a11a6da3d3 -> 4dc08514026c0dc62642bf590f63e4ddf32dc6b6e8fc33c3
  af1270dd600a5a32 (label `FSR2-31a6aa2ba65f` -> `FSR2-4dc08514026c`). `compile/structure_v2.py` is in
  `COMPILER_MODULES`, so its edit also moves the `compiler` row (the self-hash, as SL-19b's `resources.py` did):
  f55364df9230272022afd74d5d62f3545ac719e1f9432ccb8ad956ca108ae36e -> 1aab274f49c7e4e2f4123eea13e95cf98f4545d212b9
  1d8ef167fdfb3bc5ba58. Decomposed: with the dropped members restored the configuration document hashes to 31a6aa2b
  bitwise; with that row and the compiler row at f55364df the structure document gives SL-19b's `model_version`
  ...@1704b7a8 exactly; with that `model_version` the manifest's structural document hashes to item 1's 1fca5b22.
  Pinned in `tests/test_f8_v2_route.py` (`FB04_ROWS_BEFORE_FR2`, `test_fr2_f6_model_version_moves_only_by_the_
  descriptive_members`; the G3 structure pin undoes both rows first). R0, `state_sha256`, the unknowns and
  `solution-state.json` unchanged. A31 (c) now asserts `model_version` equal with every role `other` (ruling 1 (c)).
  Old code: the six "stays" cases, the registration test, A31 (c) and the schema guard fail (measured by reverting
  `structure_v2.py`; the "moves" cases pass on both, as they must).
- **DECISION F8-FR2-1 (how F-6 is written).** The first form named the dropped members; it failed V03.A31 (a) as
  restated (ruling 1: no file under `compile/` contains the text `semantic_role`, docstrings included). So the rule
  lists what stays (`_INSTANCE_MEMBERS`, `_CONNECTION_MEMBERS`, `_SECTION_MEMBERS`), which on every schema-valid
  document (the schema's objects are closed) is the same function; `tests/test_f8_fr2.py` holds each list equal to
  the schema's member set minus the descriptive ones, so a new schema member fails until it is classed (the safety a
  drop-list had by default). Alternative: name the members and add `compile/structure_v2.py` to A31 (a)'s site list
  (a design-lane restatement). Reversible by reverting the item-2 commit's `structure_v2.py` hunk and that test.
- **F-7 (item 3; LINE07_DECISIONS 2026-11-30 adopts it).** `policies.V2_COMPILED_UNAPPLIED` (`derivative_path`,
  `initializer_chain`, `linear_solver`, `max_property_calls`, `recycle`) and `unapplied_on_route`; `route_admits`
  on `v2_compiled` is now the two necessary conditions and no such member differing from `F6_COMPILED_V1`'s
  (compared as the policy documents write them). Admission step 4's refusal adds `detail.members` when they are the
  reason. Tests (`tests/test_f8_fr2.py`): per member, `route_admits` false on `v2_compiled` and true on the three v1
  routes, `resolve_policies` refuses naming it, the public `solve` refuses with 0 jobs; a policy equal in the five
  is admitted (pure: resolved to itself; public: a job, ending at the run's own `missing` refusal, F8-1-2's). A
  differing `linear_solver` never registers (`solve_policy_invalid`, ADR 0004 D1), so its public case is that
  refusal. G6's 24-cell table (`test_f8_route_policy.py` d1) unchanged and passing. Old behaviour (route_admits
  without the member clause): 14 of the 19 F-7 tests fail; the 5 that pass assert admission or no member.
- **DECISION F8-FR2-2 (F-7's detail).** `unapplied_on_route` is `()` for a policy that lacks contract v3 or an
  `energy_check`: such a policy is refused for those, and its refusal's detail stays `{policy_id, solve_path}` as
  before (measured: without this, `T08-warm-v1` on `v2_compiled` gained `members: [initializer_chain]` and
  `test_e3_g9_*[T08-warm-v1]` failed). Alternative: name the differing members on every `v2_compiled` refusal
  (moves that registered detail). Reversible by dropping the `_v2_conditions` guard in `unapplied_on_route`.

**G17 after FR2** (FB-04 direct `run_v2_compiled_session`, run_id `g17`, at e9413ae9; item 3 moved nothing):
`model_version` FSR2-4dc08514026c@af8e16b7b571be4342502779116eda41da2e9987d1fb7e6895333afb0f738390;
`structural_sha256` 44c3dc5fd1aacc43b4667ef09b10d750b154cf84bb66ed37362370dd422afb79;
`artifact_r0_sha256` 71b6cdde1c519bce4bdf70bf292496e4cb5dbe6565dd39a165aa4df8e4a7e7a7;
`state_sha256` [b77e8241d5f9713b58f222a6a005d53480f5d139c1e7a50709b35e35d2a8594c] (unchanged); `solution-state.json`
93721a5d... and every unknown (`FB04_X_BASE`, `float.hex`) unchanged. Chain: structural 17496c93 (SL-19b) -> 1fca5b22
(item 1, by R0) -> 44c3dc5f (item 2, by `model_version`), each step exactly decomposed in `tests/test_f8_v2_route.py`.

**FR2 gate numbers (SMM-TR09, thread pins).** `run.sh fr2-e2e python scripts/slice_e2e.py`: `SUMMARY slice_e2e PASS
8/8`. F0 PASS 9/9 (M1 50/50 ... M9 42/42). FR1 brief's test set: 4566 passed, 56 skipped, 0 failed (log
`~/.cache/line07/fr2-battery.log`); the surface suites in it pass, so no served digest moved. ruff check and format
clean (repo); mypy `src/openflowsheet` clean (426 files); `msg_catalogue.py check` PASS (479 entries).

## CI1 (LINE07-CI1; CI run 47153197880 at 42b3173c red on every leg; base 42b3173c)

Group A reproduced locally: the same 26 failures in 7 files (`~/.cache/line07/ci1/groupA-0.log`).

- **DECISION CI1-1 (item 2, layers).** `methods` (F4), `phase` (F5), `units_v2` and `std` (F6) join
  `test_package_imports.LAYERS` as `material` and `revision_v2` did (c29a0b40, 7709d60d), each `__init__` docstring
  gaining "This layer was introduced by package F<n> (ADR ...)". None of the four `__init__.py` is in a hashed module
  set (`COMPILER_MODULES`, the built-in descriptors' implementation sets). `.codehealth/config.toml`'s `repo-layers`
  order is not extended: the measured import graph is not a layering (`material` <-> `methods`, `material` <->
  `phase`, `registry` <-> `methods`/`units_v2`, `units_v2` -> `application`), so a placement there is a design-lane
  question for the codehealth ratchet, and that job is informational (LINE06 rule 2026-11-27). Reversible by adding
  the four entries in one commit.
- **DECISION CI1-2 (item 4, wheel inventory).** The new package-data file is `benchmarks/s05/components.yaml`, the
  IAPWS-95 water record SL-19b packaged (a65e109b). `tests/test_rel_wheel_f1_f3.py` now describes the branch as it
  is: package data m01, s05, s10 (N_pkg 10 = 5 + 1 + 4; N stays 149), and control (e) lists 5 records (s05's water
  and s10's four). The file stays in the wheel. Shipping it is item F-5 on the coming merge card, the user's call:
  **F-5's sign-off gates the merge of wp/F8**; if F-5 is refused, a65e109b and this test edit revert together.
- **DECISION CI1-3 (item 5, WHEEL-F2; isolated in its own commit).** One cause for the 18 cases: D-S5's dispatch
  (DECISION F8-SL18b-1, registered; ADR 0065 "v1's target") drops the lowering's `construct_unavailable` list and
  refuses a non-lowering revision with F2's errors plus the compiler's. (i) N (the h_mass twin) no longer lowers into
  `thermal_coordinate:h_mass, F6`: `check_admission(N)` raises `revision_unsupported`, `unbound`
  `unsupported(construct_unavailable(specification_target:legacy, F6-WO6))` (measured in the checkout; main 9da5df80
  still gives the h_mass string), so the `refusal` clause failed on every pair and every `_passing` case with it. (ii)
  Control (b)'s GP-C1 v2 SCHEMA-01 is `component_unknown(CH3OH); construct_unavailable(specification_target:legacy,
  F6-WO6)` (main: `construct_unavailable(component:CH3OH, F4)`); `component_unknown` is an incomplete catalogue entry,
  so the rendered message no longer names CH3OH. The code follows the registered decision (the same decision re-based
  `tests/test_f2_amendment9.py`'s H2O row identically), so the expectations follow it: `F2_REFUSAL` is the new string;
  `_committed_run` records the report's `FAIL` checks with a raised `ApplicationError` (`failing_checks`, additive,
  WV-3 only) and control (b) asserts `SCHEMA-01: component_unknown(CH3OH)` in it (the cause stays asserted, not
  relaxed); control (d) alters `F6-WO6` to `F6-WO7`. For the design lane: REL060-line-0.6 WV-5 and WV-6 (b) name the
  old strings; N's refusal is now the v1-target one and will change again when F6-WO6 lands. Reversible by reverting
  this commit.
- **Group B (no decision; cause).** macOS, Windows and `default-install` fail the three `TH-C2`/`coolprop-heos-v1`
  cases with the same text on each (`assert isinstance(route, Route), name` -> `TH-C2`; `assert (0 >= 1)`, no `ok`
  result): CoolProp is absent there (`ci.yml` installs `requirements-coolprop.lock` only `if runner.os == 'Linux'`
  and unsets `OPENFLOWSHEET_REQUIRE_COOLPROP` off Linux; `default-install` has no extras). Not a bit difference
  between platforms. The cases now call S07's `require_coolprop()` (skip when absent, fail under the flag, so the
  Linux legs still must run them). Measured locally with CoolProp hidden: 3 skipped; hidden and the flag set: 3
  failed; present: 3 passed.
- **Local gate find (not in CI).** The first full gate at 7204ed7c: 1 failed, 22906 passed, 107 skipped
  (`test_sl19b_f2_a_bundle_whose_record_is_unavailable_is_inspected_with_that_reason_alone`): its `reproduce` ran
  outside `gate.pinned_threads()`, so without CI's job-level thread variables a second reason `thread pins differ`
  joined `data_unavailable(...)`. The replay now runs pinned as the file's other runs do; it passes with the
  variables unset and set.

## F5-W2a Task 0 (the FR2 compiler pin; base 0c4370d9)

- **DECISION F8-FR2-PIN.** `test_fr2_f6_model_version_moves_only_by_the_descriptive_members` pinned the live
  compiler row to `FB04_COMPILER_FR2` (1aab274f...), so every edit to a `COMPILER_MODULES` module
  (`compile/structure_v2.py:83`) failed it: F4-WO5b's `material/model.py`, F5-W1's `phase/stability.py` and the
  closure registration moved the row to 28f42ada... and with it FB-04's `model_version` and `structural_sha256`.
  The test now proves that since FR2 **only the compiler row** moved: the live row equals `compiler_sha256()`; the
  configuration row stays `FB04_CONFIGURATION_FR2`; with the compiler row set back to `FB04_COMPILER_FR2` the
  structure document gives `FB04_MODEL_VERSION_FR2`; the manifest's structural document hashes to the live
  `structural_sha256`, and with `model_version` set back to FR2's it hashes to `FB04_STRUCTURAL_FR2`. The SL-19b
  chain below it is unchanged. Not a relaxation: any other moved member still fails, and the FR2 constants stay as
  history. Alternative: re-pin the three strings at every compiler edit (rejected: W2 keeps editing those modules).
  Reversible by reverting this commit.
- **Values at 0c4370d9** (G17 traceability): compiler `28f42ada5ee36622f592a8882622a4b651da32fe59c926f027465cca9f1d52ed`;
  `model_version` `FSR2-4dc08514026c@81f8a054f5415b7d6f20c96db0a0501e91cf28fe70ba21c6c2b251dc8c1b8f3e`;
  `structural_sha256` `9ffde99636a8090b760bf0d4716e7906feffb93e5ce93668aebe62a5d8297044`.
