# ADR 0019 — The application contract v1: protocols, schemas, idempotency and authorization

**Status:** **Accepted, 2026-09-28**, with T07's tested evidence (`evidence/T07/`); approved by Frank
2026-09-27 (question round after the design note, `71c2e4e`); Amendments 1 and 2 approved by Frank
2026-09-27. Register R-091…R-096. It adds to the
frozen interface list (the precedents are ADR 0012, 0015 and 0018).
**Date:** 2026-09-27
**Author:** design lane (`architect`), T07. The build lane commits it as the design lane's text.
**Normative text:** `docs/design/T07-jobs-and-bindings.md`. §4 holds the surface, §5 the schemas,
§7 idempotency and §10 authorization.
**Amends (additively):** `docs/interfaces-frozen.md` §1, with two new protocols and one result
name, and §2, which delivers the K06/T07 row and adds four schemas.
**Reverses:** K06's replay-on-mismatch idempotency (`application/transactions.py:136`).
**Affected requirements:** D15 (common transport semantics), V17, blueprint §11.1–§11.3.
**Affected packages:** T07. Every later client (M-packages, the §12 workbench) builds on this.

## Context

Plan §2.1 froze `Application(validate, commit_change, solve, reproduce)` at P01. K06 never
declared it: it shipped `Application.commit(change_set)` with an in-memory store. T07 has to add
job control (submit, status, events, cancellation) and §11.2's inspection surface, and must bind
HTTP and MCP to the same contract. The K06/T07 row of the schema list names ChangeSet, Job, job
events and capability references without field sets. ADR 0008 Amendment 1 C6 J1–J6 constrains
Job and job events.

## Decision

- **D1 — The protocols.** `Application` keeps its four methods verbatim: names, parameter names,
  order, arity and return-type names. Type annotations follow the precedent of
  `CompiledProblem`/`PropertyProvider`. `commit_change` returns `TransactionResult`, and that name
  joins the frozen result-type names. Two sibling protocols are added: `JobControl` (`submit_job`,
  `get_job`, `list_jobs`, `list_job_events`, `wait_job`, `cancel_job`, `get_job_result`) and
  `Inspection` (`get_project`, `list_models`, `list_revisions`, `get_revision`, `diff_revisions`,
  `inspect_structure`, `preview_change`, `get_artifact`). The exact signatures are in design note
  §4.1. The frozen `solve` and `reproduce` are compositions: submit with a reserved `auto:` key,
  wait, return the result. They are exposed in-process only (Python, CLI).
- **D2 — The schemas.**
  - The K06/T07 row delivered: `change-set`, `job` (with `$defs` `job_request`, `artifact_ref`,
    `budgets` and `job_ending`), `job-event`, and `capability-reference`.
  - Added: `run-result`, `transaction-result`, `api-error` and `project-policy`.

  The field sets and enums are those of design note §5. `job_request` selects its body by the
  required, closed `operation` enum `["solve", "reproduce"]`, one `oneOf` branch per value (J3).
  Job outputs are an ordered, possibly empty array of `artifact_ref` with no maximum (J1). An
  `output` event carries exactly one reference (J2). Whether an event ends the job is the member
  `ends_job`, and consumers ignore unknown kinds (J5). Sequences are dense from 0, progress is
  `completed`/`total`, there is exactly one ending event, and a re-run is a new job (J6). Resume is
  absent (J4 is followed by absence). A later operation is an added enum value and branch.
- **D3 — Idempotency.** The scope is `(principal_id, operation, idempotency_key)`, compared by the
  normalized request's SHA-256. The same hash returns the original: a transaction `replayed`, the
  existing job with `replayed = true`. A different hash is refused `idempotency_key_reused`. The
  ledger is persistent in the project store. `auto:` is reserved.
- **D4 — Authorization.**
  - The rights are blueprint §11.3's six: `read`, `draft`, `execute`, `install`, `policy`,
    `publish`.
  - Authority comes only from the credential. HTTP presents a bearer token; an MCP stdio session
    is bound to a token file at start and re-authorized every call; in-process callers use the
    built-in `LOCAL_OWNER`, which no transport can produce.
  - `authorize(capability, operation, target_principal)` is pure and has no other input.
  - Policy is the schema-validated `project-policy.json`. It changes only through audited
    operator CLI commands, is hot-reloaded, and an invalid file is refused rather than defaulted.
  - No in-band `install`, `policy` or `publish` operation exists in v0.1.
- **D5 — Error shape.** One `ApiError{code, message, detail, retryable}` with the closed code enum
  and the HTTP mapping of design note §5.8. Domain results (a conflicted transaction, an INVALID
  report, a non-converged or cancelled job) are results, not errors.
- **D6 — Transports add nothing.**
  - One `OPERATIONS` table drives the Python dispatch, CLI `api`, HTTP (Starlette) and MCP
    (low-level SDK server, stdio).
  - A bijection test and an import-graph lint cover the table and the bindings, and one
    conformance suite runs over the four clients.
  - Every response string is bounded and sanitized by the contract's own projection function.

## Alternatives considered

- **Widening `Application` with the job and inspection methods.** Rejected: it changes a frozen
  signature where a sibling protocol suffices.
- **One generic `call(operation, request)` method.** Rejected: untyped, and it hides the contract.
- **Keeping job control and inspection informal** (module functions, with no protocol and no
  schemas). Rejected: HTTP and MCP clients would bind to shapes nobody froze, which is the
  migration cost ADR 0008 A1 C6 warns about.
- **Idempotency keyed on the key alone, or replay on mismatch.** Rejected: collisions across
  principals, and a changed request silently receives the old answer.
- **Authorization in the transports, or role fields in requests.** Rejected: two enforcement
  points drift, and request text would then grant authority (§11.3).
- **FastAPI, stdlib `http.server`, FastMCP decorators.** Rejected: respectively a second schema
  source, hand-written parsing with no MCP co-hosting, and schemas inferred from type hints rather
  than the reviewed JSON Schemas.

## Consequences

- `docs/interfaces-frozen.md` §1 gains the `JobControl` and `Inspection` signatures and the name
  `TransactionResult`. §2's K06/T07 row is marked delivered, with the four added schemas listed.
  No existing signature or schema changes.
- K06's `transactions.Application` becomes a façade over the shared transaction core, with the D3
  semantics. Any K06 test asserting replay-on-mismatch is updated with a reference to D3.
- An optional `server` extra (`mcp`, `starlette`, `uvicorn` and their closure) is added. The
  default install is unchanged. The licences are read from `dist-info` (ADR 0006).

## Acceptance evidence

Design note gates G2, G3, G4, G11, G13, G14 and G15. The ADR 0008 A1 module
`tests/test_t07_adr0008_jobs.py` covers (a)–(d). Schema fixtures are emitted by real jobs and
transactions. Register entries R-091 onward are added on acceptance.

## Amendment 1 (2026-09-27, T07 ruling round 4) — the JobControl and Inspection result shapes are frozen

**Authority:** design lane (`architect`). Design note `docs/design/T07-jobs-and-bindings.md`,
"Ruling round 4", W5a-Q2, with §11.3 and §11.4 as amended there. The amendment is additive.
**Approved by Frank, 2026-09-27** (in the session, after the build lane held the change on
`wp/T07-w5e`); Accepted with T07's tested evidence, like the ADR it amends.

- **D2 gains one schema,** `schemas/application-results.schema.json`.
  - Its `$defs` are the response shapes of the operations in `OPERATIONS` that have no published
    schema. Those are the `JobControl` and `Inspection` results other than `job`, `job-event`,
    `job_result`, `run-result` and `transaction-result`.
  - The members are those that `operations.py` states at `9b541df`, moved unchanged.
  - Each `$def` is named in snake_case after its Python result type, and a page is
    `<item>_page`.
- **Reason.** This ADR rejected keeping inspection informal because HTTP and MCP clients would
  bind to shapes nobody froze. D1 froze the signatures and the return-type names, but not the
  shapes. An MCP client binds to those shapes through `outputSchema`.
- **Unchanged.** D1, D3–D6; the eight schemas of D2; `solution-state` (ADR 0020, ruling round 2).
  Request shapes stay the method parameters of D1.
- **Migration.** None. No store or client has been released, and the move is proved inert: each
  operation's resolved response schema is canonically equal before and after (design note gate
  R4-G3).
- **Acceptance evidence.** Gates R4-G3 and R4-G4. The valid fixtures come from real responses,
  with one invalid fixture per `$def`. `docs/interfaces-frozen.md` §2 lists the file.
- **Approval.** The change rule of `docs/interfaces-frozen.md` asks for a design-lane ADR for an
  addition to the schema list, and this amendment is that ADR (precedent: T07 ruling round 2,
  F1.2). Frank approved D2's list explicitly, so he is informed. His approval is not a
  precondition.

## Amendment 2 (2026-09-27, T07 ruling round 6) — `list_models` pins list their specifications

**Authority:** design lane (`architect`). Design note `docs/design/T07-jobs-and-bindings.md`,
"Ruling round 6", B2 item 4, where this text was drafted. The amendment is additive.
**Approved by Frank, 2026-09-27** (question round after the `v17-c1` failure analysis,
`docs/T07_DECISIONS.md`). Accepted with T07's tested evidence, like the ADR it amends.

- **`application-results.schema.json#/$defs/model_registry_view`:** every pin and every choice
  option gains the required member `specifications`. It holds the encodings the revision binder
  reads for that pin, derived from `MODEL_SIGNATURES` and the target-path table
  (`revision_binding.pin_encodings`; design note ruling round 6, B2): an array (`minItems` 1) of
  `{object_type, object_id, path, component, kind, si_unit, fixes}`, all seven required and no
  other; `object_type` is `instance` or `connection`; `object_id` a template matching
  `^\{(instance|connection:[^}]+)\}$`; `component` is `{component}` or null; `kind` is
  `quantity.schema.json#/$defs/kind`; `si_unit` a string; `fixes` a non-empty string array.
- **Reason.** V17 `v17-c1` B2. Three of three agents did not find `heat_rate` / `duty.Q`.
- **Additive.** No store or client has been released, and there is no migration.
- **Acceptance evidence.** Gate G-R6-6. The response validates against the amended schema, and
  each pin's and option's `specifications` equals `pin_encodings`. R4-G3's snapshot is re-taken
  for `list_models` only; with the member removed it is the `b13d556` snapshot again, and every
  other operation stays canonically equal. One valid fixture from a real response and two
  invalid ones (`missing_models`, `pin_missing_specifications`), `scripts/t07_schema_fixtures.py`.
- **Rejected.** An example specification per pin: every member of a specification other than
  `kind`, `unit` and `target` is independent of the model, and an example would duplicate the
  encoding and need its own rule for tolerance and provenance.

## Amendment 3 (Proposed 2026-10-06; approved by Frank 2026-10-08, M06) — what the diagnostic web shell needs: a structure index, element-level diffs, and the audit

**Status:** **Accepted, 2026-10-08**: approved by Frank 2026-10-08; accepted on the green CI runs 37839253802 and
37839266960 (review F1/F2 closed; `evidence/M06/4719a1a…/manifest.json` tested). Proposed 2026-10-06
by the design lane (`architect`), M06. Design note `docs/design/M06-web-shell.md` §4, where the detail and
rationale are; register R-172, R-192. The design-lane review (`docs/reviews/M06-review.md` §5) found it built as
designed; it moves to Accepted when the M06 manifest records G10 measured and a green CI run on both legs and
on `default-install` (review F1, F2). Additive: no existing member, value or signature changes. Frank informed; as for
Amendment 1, a design-lane ADR is what the change rule of `docs/interfaces-frozen.md` requires.

- **A3.1 — `inspect_structure` (Asks 1 and 2 of the M06 gap triage).** Its document gains, on the routed
  branch, `rows` and `columns`; on the branch where no route binds, `validation_structural_report` (the
  structural report `validate()` analysed for the document, or null), `rows` and `columns`. `rows` and
  `columns` are null on either branch when no declaration was traced: on the unroutable branch when no
  analysis ran, and on the routed branch when the declaration cannot be traced (the UNSUPPORTED report, with
  nothing to index; `revision_run.traced_analysis`, tested by
  `tests/test_m06_wo1_structure_index.py::test_an_untraceable_declaration_has_no_index`; M06 review F3a). A row entry is `{row_id, unit_id, instance_id, role, specification_id, kind, si_unit,
  columns}`; a column entry is `{column_id, kind, si_unit, owner_unit, owner_instance, connection, coordinate,
  component}`; members and derivations as in the design note §4.1. Both come from the same traced declaration
  and process graph that produced the report in that call; no member is parsed from an id (R-019). They sit
  beside `structural_report`, never inside it: `structural_sha256` and R0 cannot move, and
  `inspect_structure` is in no identity key.
- **A3.2 — `diff_revisions` (new Ask 6).** `application-results.schema.json#/$defs/semantic_diff` gains the
  required member `elements`: `[{member, id, change, paths}]` pairing the items of `instances`, `connections`
  and `specifications` by `id` (design note §4.2). `added`, `removed` and `changed` are unchanged.
  `transaction-result.schema.json` is not changed: `commit_change` and `preview_change` results, and every
  ledger replay, are as before. Because the MCP binding serves each tool's `outputSchema`, the served MCP
  tool-list digest moves from R-133's `171dd768…` to `6c4375b4…` (R-192), and by this member alone:
  `tests/test_t08_w2_surface_digest.py` takes `elements` out of `diff_revisions`' served `outputSchema` and
  recovers `171dd768…`. No tool description changes. This supersedes the design note's §2 item 2 ("every
  registered digest stays bit-identical") on this one point (M06 review F3b).
- **A3.3 — `list_audit` (Ask 4).** `Inspection` gains a ninth method,
  `list_audit(*, principal_id=None, operation=None, order="ascending", cursor=None, limit=50) ->
  Page[AuditRecord]`; `AuditRecord` joins the frozen result-type names. `OPERATIONS` row: right `read`,
  `GET /v1/audit`, transports Python, CLI and HTTP (no MCP tool). Schemas: `$defs` `audit_record` (closed:
  `seq, at, principal_id, capability_id, operation, outcome, code, request_sha256, effect, idempotency_key`,
  all required) and `audit_page`. `idempotency_key` is joined from the ledger on
  `(principal_id, operation, request_sha256)`. **D4 is amended:** `authorize` reads `target_principal` for
  `cancel_job` and `list_audit`; reading rows of another principal, or of all principals, needs `policy` as
  well as `read`. Cursor `{order, seq}`; a cursor used with the other order is `invalid_request`.
- **Deferred:** `blocked_by` in failure-bundle observations (Ask 3) — it writes a hashed replay artifact and is
  solver-record work outside M06. **Rejected:** operation rights in `get_project` (Ask 5) — the shell's route
  table is generated from `OPERATIONS` and checked; an agent learns a missing right from `forbidden`'s
  `required` detail.
- **Unchanged.** D1–D3, D5, D6; every other schema and operation; the store schema (`t07-store-v1`: no table,
  column or index added); every hashed artifact. Not unchanged: the served MCP tool-list digest (A3.2, R-192).
- **Migration.** No store migration. Released 0.1.x clients that validate `diff_revisions` responses against the
  0.1 schema would reject `elements` (a closed object); MCP clients read `outputSchema` from the serving
  version, and no other such client is known.
- **Acceptance evidence.** Design note gates G2 (17 operations schema-valid over HTTP), G3 (structural reports
  and validation reports of the 50-revision T07 corpus byte-identical to `67029fa`; identity checks unchanged),
  G4 (index), G5 (elements; coarse members equal the pre-amendment output on every corpus pair), G6 (audit
  authorization matrix, key join, paging). R4-G3's snapshot is re-taken for `diff_revisions` only; with
  `elements` removed it equals the previous snapshot; likewise the served MCP tool-list digest, `6c4375b4…`
with `elements`, is `171dd768…` without it (`tests/test_t08_w2_surface_digest.py`, R-192). Fixtures: one valid per new or changed `$def` from a real
  response, one invalid each (`scripts/t07_schema_fixtures.py`). `docs/interfaces-frozen.md` §1–§2 list the
  method, the result name and the `$defs`.

## Amendment 4 (2026-10-09, M02) — pointer to ADRs 0033, 0034 and 0035

Amendment 4 is decided in M02's three ADRs; this paragraph points at its parts (M02 design note §9, WO-13).

- **Part 1 — ADR 0033 D9.** `job_request.operation` gains `experiment` (`$defs/experiment_body`), right `execute`; the
  job's outputs gain the `artifact_ref` kinds `experiment_request`, `experiment_result` and `experiment_attempt`;
  `get_job_result` widens by a `oneOf`. Idempotency is D3's.
- **Part 2 — ADR 0034 D7.** `run-result.solve_path` gains `revision_coupled`; `solve-event.outcome` gains
  `COUPLING_NOT_CONVERGED`; `job` `artifact_ref.kind` gains `external_coupling`.
- **Part 3 — ADR 0035 D4.** The `api-error` code `model_replacement_incompatible`; the
  `transaction-result.invalidations` description, generalized to every job operation in `EVIDENCE_OPERATIONS`.
- **Not unchanged:** the served MCP tool list, widened additively (R-234); with M02's additions removed it is
  Amendment 3's `6c4375b4…` (`tests/test_t08_w2_surface_digest.py`). The measured served digest is in M02's
  evidence manifest.

## Amendment 7 (Accepted 2026-11-11 with ADR 0060, Frank Peters; proposed 2026-11-05; F1) — pointer to ADR 0060

Amendment 7 is decided in ADR 0060 D11 (F1-WO4a); this paragraph points at it. Additive:

- **`Inspection.list_capabilities(*, kind=None, id_prefix=None, cursor=None, limit=50) -> CapabilityPage`** and
  **`Inspection.check_admission(*, pair=None, revision=None) -> AdmissionReport`**: the extension registry's
  descriptors, and D5's admission verdict on a (unit, method, definition) pair. Right `read`; both read the registry,
  not the project. All four transports (`GET /v1/capabilities`, `POST /v1/admission/check`; MCP tools of the same
  names; CLI `api`, plus `openflowsheet capabilities` and `openflowsheet admission`). Their rows follow `explain`.
- **Refusals, existing codes only.** `invalid_request` (the schema; a cursor this list did not issue; a pair whose unit
  requires no single definition, pointer `/pair/definition`; a member the draft form cannot read, pointer
  `/revision/<pointer>`), `not_found` (an unknown id or version, `detail {kind, id, version?, suggestions}`; in the
  draft form an unregistered model id refuses the whole report, with `pointer` `/revision/instances/<i>/model/id`),
  `revision_unsupported` (the draft form: a schema_version other than 1; a component set that selects no method, with
  `detail.unbound`). D5's `ApiError` and `API_EXIT_CODES` are unchanged. The registry's own codes (`capability_missing`, the quarantine reasons, the notices) travel inside the
  result as `{code, params}`, each a catalogue entry.
- **Schemas.** `application-results.schema.json` gains `capability_page`, `capability_descriptor` and
  `admission_report`; no existing `$def` changes.
- **Not unchanged:** the served MCP tool list, widened by the two tools; with them removed (`tests/f1_schema_support.py`)
  it is X04's `6be1c002…` (R-1010) exactly. The surface link is c_9, R-1030 (`F1_SERVED_SHA256` in
  `tests/test_t08_w2_surface_digest.py`). No other R4-G3 response moves.

## Amendment 8 (Accepted 2026-11-18 with ADR 0061, Frank Peters; proposed 2026-11-05; F3) — pointer to ADR 0061

Amendment 8 is decided in ADR 0061 D13 (F3-WO5b); this paragraph points at it. Additive:

- **A new protocol, `Records`**, with five methods: `search_records(*, key=None, scheme=None, record_type=None,
  cursor=None, limit=50) -> RecordPage`, `get_record(record_sha256) -> RecordView`, `register_record(*, record=None,
  file=None, defaults=None) -> RecordRegistrationResult`, `validate_record(*, record=None, records=None,
  components=None, reactions=None) -> RecordValidationReport` and `assess_rights(*, source_id, record_sha256, scope,
  assessment, basis, conditions=None) -> RightsAssessmentResult`: the project's record store over the read-only legacy
  store (D8, D9), and its rights register (D11). Rights `read` (search, get, validate), `draft` (register) and
  `policy` (assess, not in an agent's default grant). All four transports (`POST /v1/records/search`,
  `GET /v1/records/{record_sha256}`, `POST /v1/records`, `POST /v1/records/validate`, `POST /v1/records/rights`; MCP
  tools of the same names; CLI `api`, plus `openflowsheet records search|get|register|validate|rights`). Their rows
  follow `check_admission`. `register_record` and `assess_rights` write one audit row each.
- **Refusals, existing codes only.** `invalid_request` (the schema; a cursor this list did not issue; a `source_id`
  that is not a source of the record; a record or user file D7 or D11 refuses: the first refusal's code in
  `detail.reason` and its `{code, params}` in `detail.refusal`, every error in `detail.errors`, `detail.pointer` the
  request location continued by the refusal's own pointer (R-1052)), `not_found` (a record SHA no layer holds, `detail.record_sha256`, with
  `reason: data_unavailable` when the committed legacy index names it), `unsupported` and `internal_error` by the
  catalogue kind of a record refusal (F3 decision WO5b-1), `forbidden` (`assess_rights` without `policy`). A record
  naming a `legacy.` source, or carrying a `legacy` member, whose SHA is not in the committed legacy index is refused
  `reserved_namespace(legacy)` (ADR 0060's code), in the code's record variant (R-1056). D5's `ApiError` and `API_EXIT_CODES` are unchanged.
- **Schemas.** `application-results.schema.json` gains eight `$defs` (`record_page`, `record_view`,
  `record_registration_result`, `record_validation_report`, `rights_assessment_result`, `effective_rights`,
  `rights_row`, `record_finding`), each a bare `$ref` to the `$def` of the same name in the new
  `record-results.schema.json` (R-1032's structure, F3 decision WO5b-8); the report's items are a `$def` of its own
  there, `record_report_item` (`{code, params, at}`, R-1053); no existing `$def` changes.
- **Not unchanged:** the served MCP tool list, widened by the five tools; with them removed (`tests/f3_schema_support.py`)
  it is F1's `e2c44b6b…` (R-1030) exactly. The surface link is c_10, R-1051 (`F3_SERVED_SHA256` in
  `tests/test_t08_w2_surface_digest.py`). No other R4-G3 response moves.

## Amendment 9 (Accepted 2026-11-27 with ADR 0062, Decision Desk `ofs-f2-merge`; proposed 2026-11-27; F2) — pointer to ADR 0062

Amendment 9 is decided in ADR 0062 D12 (D8 for runs; F2-WO6b); this paragraph points at it. Additive; no method,
parameter or result field changes, and nothing a v1 document is read, stored, hashed or run as changes:

- **v2 documents accepted.** `commit_change`, `preview_change`, `diff_revisions`, `validate`, `check_admission`'s draft
  form (ADR 0060 D11) and run submission (`solve`) accept a `ProcessRevision` with `schema_version: 2`
  (`process-revision-v2.schema.json`, D11). `parse_revision` dispatches on `schema_version`: 1 to the untouched v1
  reader, 2 to `revision_v2.parse`, never one read as the other (ADR 0002 D7.5). `ChangeSet` paths address v2 fields
  unchanged. A stored v2 revision's `content_hash` is `revision_v2.content_hash` (v1's rule over D3's normal form).
- **Read and run as its lowering.** A v1-expressible v2 document (D12's criterion) is read by every binder, the
  validator's later stages, the verifier and the stream table as its lowered v1 document; a run of it is the v1 run of
  that document in every artifact (`revision.json`, `solution-state.json` and `artifact_r0_sha256` included), and the
  run's record (`RunResult.revision_id`, `revision_content_sha256`) names the v2 revision (D8). `verify_bundle` judges
  a `solution-state-v2` (written only by a v2-compiled run, ADR-F6) by its own consistency rule.
- **Refusals, existing codes only.** `validate` reports a v2 document the v2 schema refuses as `SCHEMA-01`
  `schema_invalid(<pointer>)`, and one F2's rules or the lowering refuse as `SCHEMA-01` with every refusal
  (`construct_unavailable(<construct>, <foundation>)` and ADR 0062's codes); a run has no route, both binders
  refusing with the lowering's refusal. `check_admission` refuses a v2 draft `invalid_request` at the v2 schema's
  pointer or `revision_unsupported` (`detail.unbound`, `detail.hint`), and adds F2's notices to `notices`. D5's
  `ApiError` and `API_EXIT_CODES` are unchanged.
- **Not unchanged:** the served MCP tool list, by F2's kinds in `list_models` (D1) and `check_admission`'s description
  widened to a `schema_version` 1 or 2 document (F2 review ruling 3, F2-WO8), now `8eee5313…` (chain link c_11 of
  `scripts/m07a_rc.py`, R-1072; `F2_SERVED_SHA256` in `tests/test_t08_w2_surface_digest.py`; `9a4b4eb3…` before
  F2-WO8); with F2's additions removed (`tests/f2_schema_support.py`) it is F3's `f7ec3c94…` exactly.

## Amendment 11 (follows from ADR 0066, Accepted 2026-12-24 with its Amendment 1; F7) — pointer to ADR 0066

This text is what ADR 0066 D11, D12 and Amendment 1 A-7, A-9 fix (Accepted by the user, Decision Desk
`ofs-08-f7-adr-0066`, 2026-12-24); it decides nothing of its own. Additive; no `required` list changes, and every
stored request keeps its SHA:

- **`JobControl.submit_run`** (right `execute`, all four transports: `POST /v1/runs`, MCP tool `submit_run`). Request
  `{run_kind: {id, version?}, documents: {<role>: {revision_id} | {artifact_id} | {sha256}}, policy_id, options,
  resume_from: <artifact_ref> | null, idempotency_key}`; response the `Job`. The kind's `inputs` judge the documents.
- **Dispatch by `job_operation: "solve" | "optimize" | "run"`.** `simulation` makes exactly the job of
  `submit_job({operation: "solve"})`, `optimization` exactly that of `optimize`; every other kind makes a job with the
  operation `run`. A declared kind is `ApiError unsupported` with `detail.code = run_kind_unavailable`, no job made.
- **`job.schema.json`.** `operation` gains `run`; `job_request` the branch `run_body` (the request above less its key);
  `job_result` gains `run_kind: [id, version]`, `result: <artifact_ref> | null` and `verification_status | null`,
  present iff the operation is `run`; `progress` gains the optional, nullable `time_s`, `time_end_s` and `segment`.
- **`validation-report.schema.json`.** `task` gains `transient`, `synthesis`, `batch`, `analysis`, `status` the four
  `READY_FOR_*` of them. `validate` for a task whose kinds are all unbuilt is refused `run_kind_unavailable`.
- **`resume_from`** on a kind without checkpoints is refused `checkpoint_unsupported(<kind>)`, `simulation` always.

Built by F7-WO7a and F7-WO7b (`docs/F7_DECISIONS.md`); the served MCP tool list moves by the links c_23 and c_24.

## Amendment 12 (Accepted 2026-11-27 by the user, with ADR 0067; Proposed 2026-11-27; F8) — pointer to ADR 0067

Amendment 12 is decided in ADR 0067 D2, D5; this paragraph points at it. Additive; nothing a v1 manifest, bundle or
replay report is read, stored, hashed or replayed as changes:

- **`ReplayReport`** gains two optional members, `registry_comparison` and `data_availability` (`$ref`s of
  `bundle-v2.schema.json`; written only by the replay of a v2 bundle, absent from a v1 report's document), and
  `ReplayMode` the value `forced_replay`. `forced_replay` is reserved, not built: `ReplayReport.__post_init__` refuses
  it `construct_unavailable(forced_replay, TX)` until F8-WO7 builds it with TX (F8 decision WO3-9; WO1-6).
- **Schemas touched.** `replay-report` (the two members, the mode value); `run-manifest` (the optional members
  `bundle_format`, `data_lock_sha256`, `extensions_used`, `run_kind`, `documents` and `environment.registry`, by
  `$ref` to the new `bundle-v2.schema.json`; the object is closed by `unevaluatedProperties` where it was by
  `additionalProperties: false`); `records-index` and `run-evidence`, new and registered (`schemas/registry.json`);
  `job` (`artifact_ref.kind` gains D3's seven kinds `data_lock`, `registry_snapshot`, `records_index`, `record`,
  `run_evidence`, `decision_record`, `exchange_record`, appended at the end).
- **Catalogue.** `catalogue/replay.yaml`, new: `bundle_format_unsupported`, `extension_unavailable`,
  `extension_changed`, `extension_use_undeclared` (F8 decision WO3-10) and the notice `platform_reference_used` (WO5-2);
  doc pages `docs-site/messages/refusals.md`, `notices.md`. ADR 0067's other new codes (`record_referenced`,
  `forced_replay_divergence`, `not_rechecked`, `cache_bypassed`) are left to the work orders that emit them.
  D5's `ApiError` and `API_EXIT_CODES` are unchanged.
- **Unchanged:** every v1 manifest, bundle and replay report: the 0.3.0 bundles replay with the same mode, verdict and
  reasons and a byte-identical report (E-F8-1), and v1-path runs write no new member (E-F8-10).
- **Not unchanged:** the served MCP tool list, by the replay report's mode and two members in `get_job_result`'s
  `outputSchema` (D3's artifact kinds do not reach it: MCP serves the kind enum opened), now `de241b22…` (chain link
  c_13 of `scripts/m07a_rc.py`, R-1076; `F8_SERVED_SHA256` in `tests/test_t08_w2_surface_digest.py`); with F8's
  additions removed (`tests/f8_schema_support.py`) it is X06's `ba4b5ce5…` exactly (F2 and X06 merge first; F8-FR1).
  Nine R4-G3 responses move (`SNAPSHOT_F8` in `tests/test_t07_w5e_application_results.py`, re-pinned at F8-WO1b and,
  for the six job rows X06 also moves, at F8-FR1): `solve`, `reproduce`,
  `submit_job`, `get_job`, `cancel_job`, `list_jobs`, `list_job_events`, `wait_job` and `get_job_result`, by the
  report's mode and two members and by D3's seven artifact kinds; with F8's additions removed (`without_f8`) each is
  its prior pin exactly. No other R4-G3 response moves.

## Amendment 13 (Accepted 2026-11-08 by Frank, with ADR 0068; Proposed 2026-11-06; ST) — pointer to ADR 0068

Amendment 13 is decided in ADR 0068; this paragraph points at it (ST design note §6.1, §7).

- **`Inspection.get_stream_table(job_id, *, pointer="", depth=12, cursor=None, limit=50) -> Projection`.** An ended
  job's `stream-table-v1` document, computed on read from its replay bundle (nothing stored); `subject_id`
  `stream-table:<job_id>`, `sha256` the document's canonical hash. Right `read`, every principal's job; all four
  transports (`GET /v1/jobs/{job_id}/stream-table`; MCP tool `get_stream_table`). Its row follows `get_artifact`.
- **Refusals, existing codes only.** `not_found` (an unknown job; no replay bundle; a missing member, with MSG's member
  detail), `not_ready`, `unsupported` (`basis_unavailable(<id>)` with its hint), `internal_error`. D5's `ApiError` and
  `API_EXIT_CODES` are unchanged.
- **Schemas.** `stream-table.schema.json` added and registered; no existing schema changes.
- **Not unchanged:** the served MCP tool list, widened by the one tool; with it removed (`tests/st_schema_support.py`)
  it is OPT's `3fdc797a…` (R-960). The surface link is c_7, R-1000 (`tests/test_t08_w2_surface_digest.py`,
  `ST_SERVED_SHA256`).
## Amendment 15 (Accepted 2026-11-08 by Frank, with ADR 0070; Proposed 2026-11-07; X02) — pointer to ADR 0070

Amendment 15 is decided in ADR 0070 ("Amends", D1; X02 design note §5.1); this paragraph points at it. Three optional
members, none required, so no `required` list changes:

- `job.schema.json#/$defs/solve_body` gains `warm_start: {job_id?, coupling?}` (a declared start, R-951);
- `experiment.schema.json#/$defs/request` gains `start` (R-952);
- `experiment.schema.json#/$defs/result` gains `profile_sha256` (R-952).

- **Not unchanged:** the served MCP tool list, widened additively; with X02's additions removed
  (`tests/x02_schema_support.py`) it is MSG's `eaff4585…` (R-976). The surface link is c_5, R-950.

## Amendment 16 (Accepted 2026-11-08 by Frank, with ADR 0071; Proposed 2026-11-07; OPT) — pointer to ADR 0071

Amendment 16 is decided in ADR 0071 ("Amends"; OPT design note §4.10–§4.13); this paragraph points at it. Additive,
nothing required, so no `required` list changes:

- `job.schema.json`: the job operation `optimize` (enum value, its `job_request` branch with `optimize_body`, its
  `job_result` branch) and `job_result.optimization`;
- six artifact kinds: `optimization_request`, `optimization_report`, `optimization_manifest`, `optimizer_record`,
  `candidate_revision`, `candidate_verification`;
- `validate`'s input gains the optional `optimization` member;
- a new schema, `schemas/optimization-request.schema.json`, and additive optional members of
  `optimization-report.schema.json`.

- **Not unchanged:** the served MCP tool list, widened additively, and two description texts (`validate.md`,
  `submit_job.md`); with OPT's additions removed and the two texts restored (`tests/opt_schema_support.py`) it is X02's
  `f51b69bf…` (R-950). The surface link is c_6, R-960.

## Amendment 17 (Accepted 2026-11-09 by Frank, with ADR 0075; Proposed 2026-11-09; X04) — pointer to ADR 0075

Amendment 17 is decided in ADR 0075 (D7, D8; X04 test specification §5 M, T); this paragraph points at it. Additive;
the one `required` list that changes is `project_summary`'s (`ambient_pressure`, nullable, D6.3); nothing stored or
hashed changes (D11):

- **`JobControl.get_job_result(job_id, *, display_units=None)`** and **`Inspection.get_stream_table(…,
  display_units=None)`**: an optional display preference (`display_units: {type: string, minLength: 1, maxLength:
  1024}` in both request schemas; HTTP the query parameter, MCP the tool argument, CLI `api` and `streams
  --display-units`). It is resolved against the project's declared ambient pressure and echoed as the root
  `display_units: {units, ambient_pressure}` iff the request carried it. No other operation accepts it (A32).
- **Schemas.** `job.schema.json#/$defs/job_result` gains the optional root `display_units`; the
  `application-results.schema.json#/$defs/explanation` `numbers` item gains the optional `display` item
  (`{value, unit}`, or `{value: null, unit, reason: {code: "display_out_of_range", params: {kind, unit}}}`);
  `project_summary` gains the required, nullable `ambient_pressure` (D6.3); `project-policy.schema.json` the optional
  `ambient_pressure`; `stream-table.schema.json` its `display` members and root echo (D7.3).
- **Refusals.** `invalid_request` with pointer `/display_units` (`display_units_invalid`,
  `ambient_pressure_undeclared`) and `unsupported` with reason `display_unit_unsupported` (D9). D5's `ApiError` and
  `API_EXIT_CODES` are unchanged.
- **Not unchanged:** the served MCP tool list (`get_project`'s and `explain`'s output schemas, two input schemas, two
  description texts), now `6be1c002…` (chain link c_8 of `scripts/m07a_rc.py`, R-1010; `X04_SERVED_SHA256` in
  `tests/test_t08_w2_surface_digest.py`); with X04's additions removed (`tests/x04_schema_support.py`) it is ST's
  `553b7612…` (R-1000) exactly. Nine R4-G3 responses move (`SNAPSHOT_X04`); stripped, each is its earlier snapshot.

## Amendment 18 (Accepted 2026-11-28 with ADR 0078, Decision Desk `ofs-x06-merge`; proposed 2026-11-27; X06) — pointer to ADR 0078

Amendment 18 is decided in ADR 0078 (D1, D2, D4, D5, D6; exit tests E-X06-1 to E-X06-24); this paragraph points at
it. The ADR is Accepted (2026-11-26, the user, Decision Desk `ofs-x06-accept-adr0078`); this amendment is Accepted
with the X06 merge (Decision Desk `ofs-x06-merge`, 2026-11-28). Additive; no `required` list changes, nothing stored or hashed changes, and the store
schema stays `t07-store-v1`:

- **Three sibling protocols**, nine operations, each on all four transports: `Branches` (`list_branches`,
  `create_branch`, `delete_branch`; D2.5), `SolvePolicies` (`register_solve_policy`, `get_solve_policy`; D4.5) and
  `Administration` (`get_policy`, `grant_capability`, `revoke_capability`, `set_ambient_pressure`; D5.2). Rights
  `read` and `draft` for the first two; `policy` for the third, whose three writes also need the operator's switch
  (D5.1). D4's "no in-band `policy` operation" is replaced by D5; in-band `install` and `publish` stay excluded.
- **MCP over streamable HTTP (D1).** The MCP transport gains a second carrier: `serve-http` serves `/mcp`
  (stateless, JSON responses, bearer per request). The `Transport` literal gains no value and the tool list is the
  same object on both carriers.
- **Members and `$defs`.** `change-set.schema.json` gains the optional `branch` and the `$def` `branch_name` (D2.4);
  `project-policy.schema.json` the optional `administration: {in_band: true}` (D5.1);
  `application-results.schema.json` the `$defs` `branch`, `branch_page`, `branch_result`,
  `solve_policy_registration`, `solve_policy_view`, `grant_result`, `revoke_result` and `ambient_pressure_result`;
  the two `SolvePolicies` `$defs` are bare `$ref`s into the new `solve-policy-results.schema.json` (R-1032's
  structure; X06 decision X06-CI1-1).
- **Refusals.** No `ApiError` code is added (the enum stays closed). New `detail.code` values, each with a catalogue
  entry: `origin_refused`, `branch_name_reserved`, `branch_not_found`, `solve_policy_id_invalid`,
  `solve_policy_invalid`, `solve_policy_not_found`, `administration_disabled`, `administration_remote_refused`,
  `grant_exceeds_caller`, `revoke_exceeds_caller`, `capability_not_found`, `capability_exists`.
- **Not added:** job resume (D3: deferred to F7 D14, 0.8); the ADR 0078 D4 offering of the seven benchmark-registered
  policies.
- **Not unchanged:** the served MCP tool list, widened by the nine tools and two description texts
  (`commit_change.md`, `preview_change.md`), now `ba4b5ce5…` (chain link c_12 of
  `scripts/m07a_rc.py`, R-1073; `X06_SERVED_SHA256` in `tests/test_t08_w2_surface_digest.py`; `7792576e…` before
  X06-FR0 merged F2); with X06's additions removed (`tests/x06_schema_support.py`, `without_x06`) it is F2's
  `8eee5313…` exactly (F2 merges first, R-1072/R-1073).

## Amendment 19 (Accepted 2026-12-17, LINE07-X11; X11 rest) — pointer to ADR 0061 Amendment 1

**Status: Accepted, 2026-12-17** (the user, Decision Desk `ofs-line07-x11-adr`, choice A (X11 rest's 0.7 scope A), signed 2026-12-17T07:32:03Z; proposed 2026-12-17). Additive. Protocol `Records`
gains `fit_record(*, record_sha256, property, form, table, origin, source, rounding=None) ->
RecordRegistrationResult` on all four transports (route `POST /v1/records/fit`, MCP tool `fit_record`, CLI `records
fit --request`), right `draft`, one audit row per call; no new result type. `RecordPage` items gain the member
`origins`. `docs/interfaces-frozen.md` §2's Records line gains both; the served MCP tool list moves by one tool
(chain link `without_x11`). Built by X11-WO2 (`docs/X11_DECISIONS.md`).

## Amendment 20 (Accepted 2026-12-17, LINE07-X17) — pointer to ADR 0068 Amendment X17-A3

**Status: Accepted, 2026-12-17** (the user, Decision Desk `ofs-line07-x17-adr`, choice A, signed 2026-12-17T07:33:35Z; proposed 2026-12-17). Additive. `get_stream_table` gains the keyword `transport: bool = False` on all four
transports and each phase an optional `transport` object (`docs/derivations/X17-registration.md` section 1.4);
computed on read, stored nowhere; F0 unchanged. The served MCP tool list moves, with no tool added or removed and no
tool description changed. `get_stream_table`'s input schema gains the optional boolean `transport`. The
quantity-kind enum in `list_models`' output schema gains the four kinds `dynamic_viscosity`,
`thermal_conductivity`, `diffusivity` and `electric_dipole_moment`, and its description gains one sentence. The
served digest is `0b168aaa…`. The served schema chain gains the link c_18 `without_x17`, which removes exactly these
and restores F8-SL-18d's `46ab5311…`. (Sentence corrected 2026-12-18 by X17 review ruling 5, Decision Desk
`ofs-line07-x17-routing`, choice A, signed 2026-12-18T00:59:55Z.) Numbered after ADR 0019 Amendment 19 (X11, on wp/X11).
