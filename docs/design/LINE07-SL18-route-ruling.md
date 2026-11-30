# LINE07-SL-18-R: the public v2-compiled route, Q9.A4/A7 at the slice exit, S-4's usage clause

**Design lane (`architect`), 2026-11-30.** Brief: `docs/briefs/LINE07-SL-18-R.md` (main). Binding rules:
`docs/LINE07_RULES.md`. Base: `wp/F8` at 90bb176b (SL-18a, SL-18b done; stop note `docs/F8_DECISIONS.md` "SL-18b
stop"). This note writes no production code. It replaces SL-18's remaining scope with three work orders, SL-18c,
SL-18d and SL-18e (section 8), and changes SL-19's S-4 and S-6 (section 7.3).

## 0. The rulings

1. **Route value.** `RunResult.solve_path` gains `v2_compiled`. The `"default"` policy on that route is `F6-compiled-v1`,
   which is offered by name. The two route families refuse each other's policies (`policy_unsupported_on_route`). This
   is decided as an edit before acceptance of the Proposed ADR 0065 (ADR 0019 Amendment 10, part 2, and an ADR 0020
   pointer), shown on the slice's existing acceptance card. Only the solve path dispatches to it, through a new
   `select_solve_route`. `select_route` and its other callers are unchanged.
2. **Q9.A4/A7.** At the slice exit the evidence is F8-WO4's, as registered (DECISION F8-WO4-5, writer level, the
   SHA-substituting double), and E-F8-7 is closed with a stated limitation. One real-run clause is added to S-6: the R0
   half of D14. The real-run form of Q9.A4 and Q9.A7 moves to F4-WO5 (`cubic.pr-v1`) through a line note in ADR 0063.
3. **S-4 usage.** There are two parts. (a) `std.*` units are built through `registry.factory`: the descriptors get
   real factories and `_UNITS` goes, so they are recorded as used. (b) `phase_set` and `zero_flow_form` are an erratum:
   their descriptors carry no implementation, so a resolve would be a declared list. A test replaces that part of the
   clause. Two defects found on the way are fixed in the same work order. The rerun's usage set comes from an outer
   `usage()` block that the session's inner block shadows. And `extensions_used` is a union with the recorder, which
   contradicts ADR 0060 D8, so it returns to D8's derived set.

## 1. Problem and scope

**In scope:**
- the run-record route value and policy default for a revision whose D-S5 outcome is `compiled`;
- the public `solve`/`submit_job` dispatch to `revision_run.run_v2_compiled_session`;
- the refusals that make the route honest about what it does not apply;
- the evidence that closes Q9.A4/A7 at the slice exit, and an owner for their real-run form;
- S-4's usage clause, and the usage/extensions-used mechanics it depends on.

**Out of scope:** any change to the v1 routes, `select_route`, the v1 bundle or `solve-path.json`. Also out:
- warm starts, property-call budgets and tightened check tolerances on v2-compiled runs (refused typed, 5.3);
- failure bundles for v2-compiled runs (the route always writes a graded certificate, `v2_compiled_run.py:660-675`);
- the Q9.R6 semantics of constants as validation entries (R7);
- coordinate descriptors with modules (R8);
- F7's route ids (R10).

## 2. Constraints and invariants

- **I1 Identity.** F0 (`scripts/corpus_identity.py --check`) PASS 9 of 9 at each work order's head: M1 50/50,
  M2–M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (the counts measured at 93d49578). E-F8-1 and E-F8-10 hold, so
  v1 runs are byte-identical.
- **I2 Numerics do not move.** No work order changes a float of a v2-compiled run. Section 9 lists the digests that
  may move, and only through the named cause.
- **I3 Frozen interface.** `solve_path` is a frozen enum: `run-result.schema.json:67`, `job_records.SolvePath`
  (`:41`) and `orchestrator.policies.SolvePath` (`:69`). It changes only by an ADR, with no shims (the user,
  2026-11). The precedent is ADR 0034 D7, where `revision_coupled` went in as ADR 0019 Amendment 4, part 2.
- **I4 No false record.** A route value, policy, check policy or budget that the run records but does not apply is a
  false record. Such a request is refused at admission, before a job exists.
- **I5 Usage is resolution and extensions used is derivation.** This is ADR 0060 D8 (`docs/adr/0060*.md:336-345`).
  The usage set is exactly what `resolve`/`factory` returned during the run. `extensions_used` is derived from the
  documents, never from the recorder. The cross-check `usage ⊆ extensions_used` must be able to fail.
- **I6 Slice bundles are not references** (slice I6). A v2 `model_version` moves at a compiler or declaration edit by
  design (ADR 0065 risk 4).
- **I8 Process.** About 150k context per work order. Each acceptance includes F0 and the surface suites
  (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`). Every served-digest move is
  registered by the work order that makes it (the `without_<pkg>` pattern).

## 3. Ruling 1: the route value, the policy, the ADR, the dispatch

**Decision.** The route value is `v2_compiled`, appended last to every copy of the route enum. It is *not* added to
`revision_run.SOLVE_PATHS`, which lists the values a `solve-path.json` may hold. A v2 bundle has no `solve-path.json`:
its `bundle_format` is its route (DECISION F8-SL18b-5 stands). The invariant tested is that a solve job's
`RunResult.solve_path` is `v2_compiled` if and only if its bundle's `bundle_format` is `openflowsheet-bundle-v2`.

**Why the name.** The authorities call these runs "v2-compiled" (ADR 0064 D3, ADR 0067 D1, D-S5's outcome
`compiled`). The alternatives were rejected:
- *`v2_eo`*, after the `<binder>_<form>` pattern: it becomes false when v2 plans gain tears or a sequential-modular
  executor (slice §1, out of the slice, not out of the product).
- *`revision_v2`*: it is easily confused with `revision_eo` and with lowered v2 revisions, which run on the v1 routes.

The name is the user's call (merge card item 1). The default is `v2_compiled`.

**Policy.**
- `F6_COMPILED_V1` moves verbatim, with the nominal and row-tolerance tables it is built from, out of
  `application/v2_compiled_run.py` into the new module `orchestrator/compiled_policy.py`. The reason is that
  `orchestrator/policies.py` must import it without an upward import from `application`. The policy document's bytes
  must be identical after the move.
- `APPLICATION_POLICIES` gains `"F6-compiled-v1"` (appended), and `ROUTE_DEFAULT_POLICY["v2_compiled"] =
  "F6-compiled-v1"`.
- A pure predicate `route_admits(policy, solve_path) -> bool` in `orchestrator/policies.py` replaces the bare
  `POLICY_UNSUPPORTED_ON_ROUTE` membership test in `admission.resolve_policies`. That frozenset stays, still empty,
  for measured v1 pairs. The predicate is false exactly when one of these holds:
  - (a) `(policy_id, solve_path)` is in `POLICY_UNSUPPORTED_ON_ROUTE`;
  - (b) `solve_path == "v2_compiled"` and not (`policy.phase_contract == "F5-phase-contract-v3"` and
    `policy.energy_check is not None`), which are the route's necessary conditions (ruling S3-4; ADR 0064 D3);
  - (c) `solve_path != "v2_compiled"` and `policy_id in V2_COMPILED_POLICIES = frozenset({"F6-compiled-v1"})`.
- On the registered policies, only `F6-compiled-v1` is admitted on `v2_compiled`, and it is refused on the three v1
  routes. Project policies (`user.…`, ADR 0078) are admitted on `v2_compiled` iff (b) holds, and stay unchanged on the
  v1 routes. The refusal is the existing one: `unsupported`, `policy_unsupported_on_route(<id>,<route>)`, with detail
  `policy_id` and `solve_path`, catalogued at `refusals.yaml:1116`.
- *Rejected: reaching `F6-compiled-v1` through `"default"` only.* `RunResult.policy_id` would then name a policy that
  `get_solve_policy` and a resubmission cannot find.
- *Rejected: admitting `F6-compiled-v1` on the v1 routes.* That pair has never been run, and offering it would be the
  placeholder success the rules forbid. (R9 holds this as a reversible default.)

**ADR.**
- ADR 0065 (Proposed; F6-S3 built "the v2-compiled run route"; it already holds ADR 0019 Amendment 10) gains Amendment
  10 part 2 and an ADR 0020 pointer as an edit before acceptance (text in 7.1). Its acceptance is already on the
  slice's acceptance card for ADRs 0063 to 0065, so no extra card is needed.
- *Rejected: a new ADR*, a second acceptance for one enum value.
- *Rejected: amending ADR 0067.* It is Accepted (re-acceptance), and F8 does not own the run route.
- Slice §6 said "no ADR amendment". The erratum in 7.3 records why that changed: the frozen enum was unseen when §6
  was written.

**Dispatch.** `select_route` stays the v1 router. The new `revision_run.select_solve_route(document, *,
surrogates=None) -> Route | NoRoute` works as follows:
1. If `document.get("schema_version") == 2` and `validation.v2_admission(parse(document)).outcome == "compiled"`, it
   returns `Route("v2_compiled", <the parsed RevisionV2>)`.
2. Otherwise it returns `select_route(document, surrogates=surrogates)`.
3. It imports `validation` locally, as `capabilities.py:408` does.

Only three callers switch to it: admission step 3 (`admission.py:173`), the runner's `_resolve` (`runner.py:696`) and
`job_service._resolution` (`:468`), which must agree with admission. All other callers of `select_route` are left
alone, and for a compiled revision they keep their typed refusal from before SL-18:
- `structure_inspection`;
- `trust_region_parent`;
- `replacement`;
- `revision_routes`;
- `studies/nlp/host`.

*Rejected: widening `select_route`.* Each of those five consumers would receive a `Route` it cannot run, with crash
paths no test covers.

`bind_route` gains a first branch for `"v2_compiled"`. It returns the route iff the outcome is still `compiled`, else
`Unbound("unsupported", "not_v2_compiled")`, the word already used by DECISION F8-SL18b-7. This branch comes before
`lowered_document`, which raises on a compiled document. `v2_admission` costs no numerics, so running it four times
per job is accepted, with no cache (a cache keyed on documents would be one more identity surface).

## 4. Ruling 2: Q9.A4 and Q9.A7 at the slice exit

**Decision.** At the slice exit:
- The evidence is F8-WO4's tests: real `MaterialModel.entries_read` from composed delegates on committed records, with
  the edited record's SHA substituted by a test-only double (DECISION F8-WO4-5). That is the evidence ADR 0067's WO4
  row names for E-F8-7. Neither the slice exit (S-1 to S-8) nor the WO6 row asks for more.
- The F8 manifest at SL-21 lists E-F8-7 `tested` with the limitation text in 7.4.
- S-6 gains one real-run clause, labelled as what it is: the run on the project-imported water record and S-2's run
  have bitwise-equal certificate R0 projections (`run/identity.py` `_certificate_r0`) while their `data_lock_sha256`
  differ.

This S-6 clause is the R0 half of D14 ("no data origin changes a verification verdict"). It falsifies on a real run
what the double cannot: a record or data-lock identity leaking into a certificate check id or limitation kind. That
leak path is real: the data lock *is* a source of the v2 `model_version`, `units_v2/compile.py:492`.

**Where the real-run form goes.** It goes to F4-WO5 (`cubic.pr-v1`, `methods/cubic_pr.py`), through a line note in
ADR 0063 (text in 7.2). That is the first method that reads origin-bearing entries (its ideal-gas c_p correlation,
with a validity box) from the data lock. As a native, non-delegating method, it is not under ADR 0063 D2's
committed-record rule, so it admits project-imported records whose entry origin can be flipped.

**Rejected alternatives:**
- *An entries-reading delegate that admits a non-committed record, now.* It contradicts ADR 0063 D2 (a delegate
  "reads exactly the lock's data"), and it is new method work in a slice that excludes widening.
- *Counting the identity delegate's reads.* `composed.iapws95-v1` reads the record's identity, `molar_mass` and
  `formation` (ADR 0063 D2, [Amendment SL-09]). s05 has no `formation`. Whether a read constant such as `molar_mass`
  is a validation "entry" is a Q9.R6 semantics question that no ADR decides (R7). Deciding it here, to make a gate
  pass, would turn the validation class into a declared list.
- *Leaving the claim unowned.* An open evidence claim without a package stalls.

## 5. Ruling 3: S-4's usage clause

### 5.1 `std.*` through the registry (real resolution)

The legacy units have factories: 30 of the 31 legacy `unit_model` descriptors name
`application.model_builders:MODEL_BUILDERS[key]`, and only the tear-path `syn001.cascade` is null. The four composed
property methods name their `DELEGATE`. The three `std.*` descriptors say `factory: null` (`std/__init__.py:167`),
while the public route builds them from a private, version-blind table (`_UNITS`, `v2_compiled_run.py`). Once SL-18
opens the public route, "no factory constructs this descriptor" (ADR 0060 D7's meaning of null) is false.

**Decision:**
- Each std module gains `BUILDERS`, a mapping from the descriptor id to a callable `(parameters: Mapping[str, float])
  -> unit`. It holds exactly today's `_UNITS` lambdas: feed.py `{"std.feed": …}`, sink.py `{"std.sink": …}`,
  machines.py `{"std.turbine": …}`. Pump and compressor join machines.py's mapping in W5b.
- Each descriptor's factory is `{module: "openflowsheet.std.<module>", attribute: "BUILDERS", key: "<id>"}`. The
  factory module is the descriptor's own module, so its `self_sha256` covers the builder.
- `_topology` calls `registry.factory("unit_model", model_id, instance["model"]["version"])`, version-exact, inside
  the run's usage block, so each unit is recorded as used because the route got it from the registry.
- What moves: the three descriptors' `descriptor_sha256` and `self_sha256`, `registry_sha256`, `tables.sha256` row
  `std` and the snapshot. Through each instance's `declaration_sha256` (a `unit` source of the structure document v2),
  so do FB-04's `model_version`, `structural_sha256` and any digest that projects them. No float moves.
- *Rejected: an erratum for `std.*` too.* It would keep a descriptor that is false at SL-18 and a table that ignores
  the version the revision names.

### 5.2 `phase_set` and `zero_flow_form`: erratum

Both descriptors are payload `{}`, modules `[]` and factory null (`phase.json`, `units.json`). They are generated from
code constants (`contract_dispatch.DISCRETE_COORDINATES`, `units_v2/forms.COORDINATE`), and their semantics live in
`phase/contract.py` and `units_v2/forms.py`, which no descriptor hashes. The route has nothing to obtain from them.

A `resolve` whose result decides nothing is a declared list (rejected in the brief). It would also make replay report
`extension_changed` for an edit to a title, while staying blind to the code that defines the coordinate.

**Decision:** both coordinates are removed from S-4's usage list (text in 7.3). G16 replaces them with a test-level
check that the compiled problem's coordinates are registered `discrete_coordinate` descriptors in the bundle's
snapshot, and that usage holds no `discrete_coordinate` row.

### 5.3 Two defects on the same path (fixed in SL-18c)

- **F-1, the rerun usage is shadowed.**
  - `usage()` records into the innermost block (`registry/__init__.py:842`, "nested blocks record into the
    innermost").
  - `_reproduce_v2` opens its own block (`revision_replay.py:350`) around `run_v2_compiled_session`, which opens
    another around `run_v2_compiled` (`revision_run.py:890`).
  - So the set handed to `RerunV2` cannot contain any resolve made inside the run, and SL-18b's "usage non-empty"
    passed on resolves made outside the solve.
  - *Fix:* the session owns the run's record and hands it out through a new keyword `on_usage`. `_reproduce_v2` drops
    its block.
  - *Falsifier, the first test of SL-18c:* at the base commit, the rerun's recorded usage lacks
    `(property_method, composed.iapws95-v1, …)`, which `_material` resolves inside the inner block. If it does not
    lack it, F-1 is wrong: record that and skip the `on_usage` change.
- **F-2, `extensions_used` is a union with the recorder** (DECISION F8-SL18b-4).
  - ADR 0060 D8 says "derived from its documents, not from a recorder".
  - With the union, `usage ⊆ extensions_used` holds by construction at write time, so S-4's subset clause and E-F8-6's
    first clause cannot fail at the same head.
  - *Fix:* return to the derived set: each instance's `unit_model` at its version; each data-lock method row's
    `property_method` at its version; each distinct `materials.definitions[*].template` as `connection_definition`;
    each distinct lock record's `record_type` at its `type_version` (D8's "record types it reads"); no contributors on
    this route.
  - Then the write-time check is real. A use not in the derived set fails the assertion beside the existing
    `unregistered` one, as a producer defect (SL18c-4).
  - Expected on FB-04: the same rows as SL-18b's set, plus the `record_type` rows.

### 5.4 Other gaps the public route would publish

- **G-1.** `certify(evidence)` (`v2_compiled_run.py:660`) ignores the admitted check policy, while the manifest and
  `check-policy.json` record it. Fix: pass it through.
- **G-2.** The route applies no `warm_start`, no `max_property_calls` and no tightened `check_tolerances` (the v2
  checks read `KIND_TOLERANCE` directly, `v2_certificate.py:275`). It also raises untyped errors: `PolicyScalesError`
  is a `ValueError`, and `V2RunRefusedError` and `ContractRefusedError` are not in the runner's `_TYPED_ENDS`.

Both are handled in SL-18e (8.3).

## 6. Data and control flow of a public v2-compiled solve (after SL-18e)

```
admit_solve: 1 exists -> 2 validate (v2_admission: READY) -> 3 select_solve_route: Route(v2_compiled, parsed)
  -> 3a v2_compiled_request_refusal(body) -> 4-6 resolve_policies (route_admits; "default" -> F6-compiled-v1)
  -> 7-8 budgets
runner.solve: _resolve (select_solve_route; no lowering on v2_compiled; 3a again; _policies) -> at("bind"):
  bind_route("v2_compiled") -> run_v2_compiled_session(document, dir, run_id="run-<job>", store=<project stack>,
  policy, check_policy, policy_requested=body.policy_id, stage=self.at)   # emits solve, bundle
  -> _bundled_end(dir, manifest, run, [])   # RunResult.solve_path = "v2_compiled"
```

The stages emitted are `resolve`, `bind`, `solve` and `bundle`. `plan` and `verify` are skipped and never emitted (the
`Stage` contract, `revision_run.py:132`). The record store is the one the reproduce job passes to `_reproduce_v2` as
`store` (`ServiceCore.records`), through one accessor used by both, so the write and the rerun read through the same
`served_stack` base.

## 7. Text edits (verbatim; engineers paste them)

**7.1 ADR 0065, "Amends", appended to the Amendment 10 bullet:** "**Part 2** (edit before acceptance, LINE07-SL-18-R
ruling 1): `run-result.solve_path`, `job_records.SolvePath` and `orchestrator.policies.SolvePath` gain `v2_compiled`,
appended last: the route of a revision the v2 compiler admits (LINE07-slice D-S5's outcome `compiled`), chosen for a
solve by `select_solve_route` before `select_route`. Its registered policy is `F6-compiled-v1`, offered by name
(`"default"` resolves to it). A policy without `F5-phase-contract-v3` and an `energy_check` is refused on it, and
`F6-compiled-v1` on a v1 route, as `policy_unsupported_on_route`. `solve-path.json`'s values are unchanged: a
v2-compiled bundle has none, and its `bundle_format` is its route. ADR 0020 D4 (R2.1, R2.3) is amended by pointer
(the route and its registered policy). Not unchanged: the served MCP tool list and the R4-G3 responses that carry the
enum or the offered policies, each registered by F8-SL-18d (with the addition removed, equal to its prior pin)." The
ADR 0019 and ADR 0020 pointer paragraphs are written at ADR 0065's acceptance, as Amendments 9 and 12 were.

**7.2 ADR 0063, "Work orders", line note:** "(Line note, 2026-11-30, LINE07-SL-18-R ruling 2.) WO5 also carries the
real-run form of Q9.A4 and Q9.A7 (ADR 0067 E-F8-7, evidenced at writer level by F8 decision WO4-5).
- Q9.A4: two v2-compiled runs at C = 1 on `cubic.pr-v1`, from project-imported records identical but for one entry's
  `origin` (measured to synthetic). Their validation classes differ in exactly that entry's `origin`, every float of
  `solution-state-v2` is bitwise equal, and the certificates' R0 projections are bitwise equal.
- Q9.A7: a record whose ideal-gas c_p entry is `derivation: fitted` from inputs of origin {estimated} reports origin
  {estimated}, derivation `fitted`.
- If no C = 1 v2-compiled run on `cubic.pr-v1` is admitted when WO5 lands, the clause moves to the first package that
  admits one, logged in the F4 decisions file."

**7.3 `docs/derivations/LINE07-slice.md`.**
- *S-2*: add "`RunResult.solve_path = v2_compiled`, `policy_id = F6-compiled-v1`".
- *S-4*: replace from "the rerun's usage set" to the end with: "`extensions_used` is ADR 0060 D8's set derived from
  the documents (each instance's unit model at its version, the data lock's methods, the definitions' templates, the
  lock's record types). The rerun's usage set (the rerun session's own record) is non-empty, contains
  `composed.iapws95-v1`, `mat-v1`, `std.feed`, `std.turbine` and `std.sink`, equals the write run's, and is a subset
  of `extensions_used`. *(Erratum, LINE07-SL-18-R ruling 3: `phase_set` and `zero_flow_form` are removed. Their
  descriptors carry no implementation, so a resolve would be a declared list. That the run's coordinates are
  registered is checked at test level, G16.)*"
- *S-6*: add "The S-6 variant's water record is the s05 payload re-imported under a project source assessed
  `unknown`. The writing project's run and S-2's run have bitwise-equal certificate R0 projections and different
  `data_lock_sha256` (D14's R0 half on a real run; not Q9.A4, whose real-run form is F4-WO5's)."
- *§6*: add "ADR 0065 gains Amendment 10 part 2 (`solve_path` `v2_compiled`), an edit before acceptance ruled in
  LINE07-SL-18-R, because §6 had not seen the frozen enum."
- *§4*: SL-18's row gains "(continued as SL-18c, SL-18d, SL-18e, `docs/design/LINE07-SL18-route-ruling.md`)".

**7.4 F8 manifest `limitations` (SL-21):** "E-F8-7: Q9.A4 and Q9.A7 are tested at writer level (F8 decision WO4-5).
They are not run on a real run, because no method in the slice reads an origin-bearing entry from a non-committed
record (the identity delegate reads none; the record delegates admit committed records only, ADR 0063 D2). The
real-run form is F4-WO5's (ADR 0063 line note, LINE07-SL-18-R)."

## 8. Work orders (sequential on `wp/F8`; each Opus, about 120k to 150k context)

Every work order logs its DECISIONs and measured numbers in `docs/F8_DECISIONS.md`, measures the named digests at its
base commit and at its head, and runs F0 and the surface suites (I8). Any pin it updates is updated by reading, never
loosened, and each update is a logged DECISION.

### 8.1 SL-18c: usage, extensions used and `std.*` factories (closes ruling 3, F-1, F-2)

**Files:**
- `std/__init__.py`: `descriptor(...)` gains a required keyword `factory` and writes it.
- `std/{feed,sink,machines}.py`: `BUILDERS`, and the descriptor constants pass their factory.
- `registry/builtin/std.json` and `tables.sha256`: regenerated by `scripts/registry_builtin.py --write`, then
  `--check` clean.
- `application/v2_compiled_run.py`: `_UNITS` is deleted, and `_topology` builds each unit through `registry.factory`.
  A `FactoryRefusedError` with code `factory_unavailable` becomes the existing `construct_unavailable(v2_unit:<model>,
  F6-WO5)`; any other factory code is appended as its own `Coded` (SL18c-2).
- `application/revision_run.py` `run_v2_compiled_session`:
  - one `usage()` block around everything from `run_v2_compiled` to `run_evidence`;
  - `extensions_used` derived per 5.3 F-2;
  - `assert` that the set of used rows is a subset of the descriptor rows of `extensions_used`;
  - a new keyword `on_usage: Callable[[tuple[tuple[str, str, str], ...]], None] | None = None`, called once with
    `used.sorted()` before the bundle is written.
- `application/revision_replay.py` `_reproduce_v2`: the outer block is removed, and the usage comes from `on_usage`.

**Tests** (`tests/test_f8_v2_route.py`):
- (c1) F-1's falsifier, at the base commit and the result recorded.
- (c2) The FB-04 write usage holds the rows `(connection_definition, mat-v1, *)`, `(property_method,
  composed.iapws95-v1, *)` and `(unit_model, std.{feed,sink,turbine}, 1.0.0)`, has no `discrete_coordinate` row, and
  is a subset of `extensions_used`. The full set is recorded.
- (c3) The rerun usage, through `reproduce`, equals the write usage row for row.
- (c4) `extensions_used` equals the explicit derived rows.
- (c5) A test-only hidden resolve at write fails the assertion. In the rerun only, it gives `MISMATCH`
  `extension_use_undeclared` (the existing E-F8-6 test).
- (c6) `registry.factory("unit_model", "std.turbine", "1.0.0") is machines.BUILDERS["std.turbine"]`. The pin in
  `test_f1_discovery` ("std units declare `factory: null`") is updated.
- (c7) G3.
- (c8) G16.

**DECISIONs with defaults:**
- SL18c-1: one `BUILDERS` per module. Alternative: the class as factory, with a keyword convention.
- SL18c-2: the refusal mapping above.
- SL18c-3: the `std.*` version stays 1.0.0 (unreleased; FB-04's `revision.json` and `changeset.json` stay valid).
- SL18c-4: an undeclared use at write is an assertion (producer defect), as is the `unregistered` assertion beside it.
  Alternative: a typed `failed(operation_error)` end.
- SL18c-5: if `extensions_used` cannot take `record_type` rows (API or schema), omit them and add a limitation.
- SL18c-6: if usage holds a kind D8 does not list, derive it from the references' own descriptors' payloads (for
  example a method's phase families) and log it. Stop only if it cannot be derived from any document.

**Acceptance:** c1 to c8 pass, along with `tests/f6/`, `tests/test_f1_*.py`, F0 (9/9) and the surface suites. Every
registry or served move is registered, with old and new `registry_sha256` recorded.

### 8.2 SL-18d: route value and policy registration (closes ruling 1's contract part)

**Files:**
- `schemas/run-result.schema.json` `solve_path.enum`: append `v2_compiled`. Its description gains one sentence, citing
  7.1.
- `application/job_records.py` and `orchestrator/policies.py`: `SolvePath` gets `v2_compiled` appended.
- New `orchestrator/compiled_policy.py`: `F6_COMPILED_V1` and its tables, moved verbatim. `v2_compiled_run.py` and
  the tests import it from there, with no re-export.
- `orchestrator/policies.py`: `APPLICATION_POLICIES` and `ROUTE_DEFAULT_POLICY` entries, `V2_COMPILED_POLICIES` and
  `route_admits`.
- `application/admission.py`: step 4 uses `route_admits`, and module docstring item 4 is updated.
- `tests/test_t05b_literal.py`: the `V2_SOURCES` path moves.
- `revision_run.SOLVE_PATHS`: unchanged, with a comment explaining why.
- `docs-site/`: pages that list route values gain `v2_compiled` (grep `revision_coupled`).
- ADR 0065 (7.1), the slice doc (7.3), and the decision register: the next free R-id across `main` and `wp/F8`
  (R-1081 on `wp/F8` at 90bb176b).

**Served digests:** chain link c_17 of `scripts/m07a_rc.py` (c_13 is F8's, c_14 F5's, c_15 F4's, c_16 F6's), with
the pin `F8_ROUTE_SERVED_SHA256` and the stripper `without_f8_route`. The stripper removes `v2_compiled` from the enum
copies and `F6-compiled-v1` from any served list of offered policies. With it, the digest equals the one asserted at
90bb176b exactly. Each moved R4-G3 response (`tests/test_t07_w5e_application_results.py`) is re-pinned with the same
decomposition (SL18d-2).

**Tests:**
- (d1) `route_admits` truth table over the 6 offered policies × 4 routes (24 cells): `v2_compiled` admits only
  `F6-compiled-v1`; the v1 routes admit all but it.
- (d2) Two project policies, one v2-fit and one not.
- (d3) `resolve_policy("default", "v2_compiled") is F6_COMPILED_V1`.
- (d4) `policy_sha256(F6_COMPILED_V1)` is equal before and after the move (value recorded).
- (d5) `get_solve_policy("F6-compiled-v1")` returns that document, and the project summary lists it.
- (d6) Admission of a v1 corpus revision under `F6-compiled-v1` gives `unsupported`
  `policy_unsupported_on_route(F6-compiled-v1,revision_eo)`, and no job is created.

**DECISIONs:**
- SL18d-1: the module name `compiled_policy.py`.
- SL18d-2: the link number and pin names above.

**Acceptance:** d1 to d6, `tests/test_t07_b3_policies.py`, `tests/test_t05b_literal.py`, F0 and the surface suites,
with every move registered.

### 8.3 SL-18e: the public dispatch (closes ruling 1 and the 5.4 gaps; S-1, S-2, S-8 testable)

**Files:**
- `application/revision_run.py`: `select_solve_route`, the `bind_route` branch, and the `Route` docstring ("a parsed
  `RevisionV2` on `v2_compiled`"). In `run_v2_compiled_session`, exceptions are mapped to `RunUnsupportedError`:
  - `V2RunRefusedError` becomes the refusals rendered by `validation.rendered_coded` and joined by `"; "` in their
    order;
  - `ContractRefusedError` becomes its `coded`, rendered;
  - `PolicyScalesError` becomes `policy_unsupported_on_route(<policy_id>,v2_compiled)`;
  - and `check_policy` is passed to `run_v2_compiled`.
- `application/v2_compiled_run.py`: `run_v2_compiled(..., check_policy: CheckPolicy | None = None)` and
  `certify(evidence, check_policy)`.
- `application/admission.py`: step 3 uses `select_solve_route`. New step 3a is `v2_compiled_request_refusal(body)`,
  only on `v2_compiled`, and returns the first refusal of:
  - a declared `warm_start`, pointer `/body/warm_start`;
  - non-empty `check_tolerances`, `/body/check_tolerances`;
  - non-null `max_property_calls`, `/body/max_property_calls`.

  Each refusal is `_error("unsupported", "construct_unavailable(<member>:v2_compiled, unassigned)", pointer=…,
  construct="<member>:v2_compiled", foundation="unassigned")`. The module docstring steps are updated.
- `application/jobs/runner.py`: `_resolve` uses `select_solve_route`, skips `lowered_document` on `v2_compiled`, and
  runs step 3a again. `solve` gets a `v2_compiled` branch (section 6).
- `application/job_service.py` `_resolution`: uses `select_solve_route`.
- `_reproduce_v2`: a `RunUnsupportedError` from the rerun becomes `inspected_archived_results` with reason
  `rerun_unsupported(<code>)`, as for F8-SL18b-7.

**Tests** (new `tests/test_f8_v2_public.py`):
- (e1) G7: FB-04 from an empty project (apply `changeset.json`) through public `solve` and through `submit_job`.
- (e2) G8.
- (e3) G9 at the admission level (policy refusals; `revision_coupled` on the predicate only, unless a fixture exists).
- (e4) G10.
- (e5) G11, with S-8's five variants. Which path each takes (`revision_not_ready` at step 2 or `unsupported` at run)
  is measured and recorded.
- (e6) G12.
- (e7) G13.
- (e8) G1's coupling invariant, `solve_path` against `bundle_format`.

**DECISIONs:**
- SL18e-1: foundation `unassigned` (no work order builds these; the user may assign one, merge card item 5).
- SL18e-2: the `"; "`-joined codes. If the MSG-G3 audit refuses them, report the first and put the rest in the error
  detail.
- SL18e-3: the `bind` stage is emitted, and `plan`/`verify` are skipped.

**Acceptance:** e1 to e8, `tests/test_f8_v2_route.py`, `tests/test_f1_operations.py`, `tests/test_x06_mcp_http.py`,
F0 and the surface suites, with every move registered. `grep` every comparison on `solve_path` in `src/`: each site
either handles `v2_compiled` or is unreachable by it by construction, and the sites are listed in the decisions file.

**SL-19 delta (Sonnet, unchanged otherwise):** S-2, S-4 and S-6 as in 7.3. S-8's criterion is "a typed refusal
carrying the `construct_unavailable` code; no completed job; no bundle".

## 9. Verification gates (falsifiable; FB-04 unless stated)

| Gate | Criterion | WO |
| --- | --- | --- |
| G1 | F0 PASS 9/9 at the counts in I1; E-F8-1, E-F8-10 PASS; solve `RunResult.solve_path == "v2_compiled"` ⇔ bundle `bundle_format == openflowsheet-bundle-v2` | all |
| G2 | Surface suites PASS. Each moved served digest or R4-G3 pin decomposes: with the work order's additions stripped, it equals the base commit's pin exactly | c, d, e |
| G3 | Before and after SL-18c: every float in `solution-state-v2`, W, h, T and beta bitwise equal; certificate R0 projection equal; structure document v2 differs only in `sources` rows of role `unit`; old and new `model_version`, `structural_sha256`, `artifact_r0_sha256` recorded | c |
| G4 | Write usage ⊇ the five rows of c2, no `discrete_coordinate` row, ⊆ `extensions_used`; rerun usage = write usage | c |
| G5 | `extensions_used` = D8-derived rows exactly. A hidden resolve fails at write (assertion) and gives `MISMATCH`/`extension_use_undeclared` on a rerun only | c |
| G6 | `policy_sha256(F6_COMPILED_V1)` identical before and after the move; 24-cell `route_admits` table as in d1 | d |
| G7 | Public run: `completed`, `VERIFIED`, `solve_path v2_compiled`, `policy_id F6-compiled-v1`. `check_policy_sha256` equal in RunResult, manifest, certificate and `sha256(check-policy.json)`. `RunResult.structural_sha256` = the manifest's. `artifact_r0_sha256` and every `state_sha256` equal those of a direct `run_v2_compiled_session` on the same document and stack at the same head | e |
| G8 | `reproduce` (rerun) of the public bundle: `exact_replay`, `MATCH`, 0 R0 differences, 0 float differences | e |
| G9 | 5 v1 policies on `v2_compiled` and `F6-compiled-v1` on `revision_eo` and `legacy_eo`: `unsupported`, `policy_unsupported_on_route(<id>,<route>)`, 0 jobs created | d, e |
| G10 | `warm_start`, `check_tolerances`, `max_property_calls` on `v2_compiled`: `unsupported` with the 3a code and pointer, 0 jobs | e |
| G11 | S-8's 5 cases: typed refusal with the expected `construct_unavailable(...)`; no job `completed`; no `replay_bundle` artifact | e |
| G12 | Structure inspection, OPT submission and replacement on FB-04's revision: a typed refusal, no untyped exception (codes recorded) | e |
| G13 | For every revision document in the test corpus, `select_solve_route` gives the same `solve_path` and reason as `select_route` | e |
| G14 | `benchmarks/f5/fb04/changeset.json` applied to an empty project gives `revision.json`'s `content_hash`; admission outcome `compiled`, 0 refusals | c, e |
| G15 | S-6 (SL-19): R0 projections equal and `data_lock_sha256` different, as in 7.3 | SL-19 |
| G16 | The ids in the compiled problem's coordinates are {`phase_set`, `zero_flow_form`}, each a `discrete_coordinate` in `registry-snapshot.json`; usage has no `discrete_coordinate` row | c |

## 10. Risks and open questions (each with a default)

| # | Question | Needs | Default |
| --- | --- | --- | --- |
| R1 | Is F-1 real (does the outer block miss the inner resolves)? | fact (c1) | Fix as in 8.1; if c1 refutes it, skip `on_usage`, record that |
| R2 | Does FB-04's usage hold kinds D8 does not list? | fact (c2) | SL18c-6 |
| R3 | Does a `std.*` descriptor hash or `registry_sha256` reach a served response? | fact | Register any move per G2 |
| R4 | Is `CheckPolicy()` equal to admission's default check policy? | fact | Pass the admitted one regardless (G7 decides) |
| R5 | Public route name | user's preference | `v2_compiled` |
| R6 | Owners of the three 3a refusals | user's preference (scope) | `unassigned` |
| R7 | Is a read constant (`molar_mass`; `formation` under `ELEMENTAL-ref-v1`) a Q9.R6 validation entry? | design-lane ruling (specifier), not the user's | As built. Revisiting moves no identity (`run-evidence.json` is outside every identity, ADR 0067 D6); if yes, Q9.A4's real run can use S-6's variant (flip `molar_mass`'s origin) |
| R8 | Coordinate descriptors name no modules, so the code behind them is hashed by no descriptor | design-lane (F1/F5), later | Unchanged in 0.7. When an extension contributes a coordinate (TX, X25), the compiler assembles coordinates from the registry and the descriptors name modules |
| R9 | `F6-compiled-v1` on v1 routes | user's preference / fact | Refused; reversible by dropping clause (c) after a measured run |
| R10 | ADR 0066 D10's route ids predate `v2_compiled` | F7 (0.8) | No edit in 0.7; F7 maps it |
| R11 | v2 solves are interruptible only at stage boundaries; no v2 failure bundle | fact / F6 widening | Limitation in the F6 manifest; FB-04 solves in under a second |
| R12 | Can F4-WO5 run a C = 1 v2-compiled case on `cubic.pr-v1`? | fact (at WO5) | The 7.2 fallback clause |

## 11. For the cards

**Acceptance card (ADRs 0063 to 0065, already planned):**
- ADR 0065 Amendment 10 part 2: the public value `v2_compiled` (R5) and `F6-compiled-v1` offered by name (slice Q8;
  the pattern of existing registered ids holds). Both are listed under the merge card's public names as well.
- ADR 0063's WO5 line note (7.2).

**Merge card:**
- the public names (R5, Q8);
- the refusal owners (R6);
- `F6-compiled-v1` refused on the v1 routes (R9);
- the S-4 erratum and the S-6 addition (7.3);
- the E-F8-7 limitation (7.4).

R7 goes to the specifier's batch, not to the user.

## 12. Addendum R2 (after SL-18e)

**Design lane (`architect`), 2026-11-30.** Brief: `docs/briefs/LINE07-SL-18-R2.md` (main 2a3c1db6). Base: `wp/F8` at
b1d4a2e4, where SL-18e is met except G11 (3 of 5; table in `docs/F8_DECISIONS.md`, "S-8's five variants"). Rules:
`docs/LINE07_RULES.md`. No production code. This section restates G11, adds G17 and G18, replaces §8.3's SL-19 sentence
on S-8, and orders one work order, SL-18f.

### 12.0 The rulings

1. **Dormant turbine inlet: the code is fixed; S-8's row stands.** The start must not evaluate a dormant point (ADR
   0065 D6). It applies D7's dormancy test to the feed's declared forms before it flashes the feed, and refuses with
   D-S4's registered code `construct_unavailable(zero_flow_form:present, F6-WO4)`.
2. **`std.turbine` on `nTP-v1`: the criterion is restated (erratum to slice S-8, 12.5.1); no code changes, no std
   byte moves.** The registered "(F6-WO5)" would have the code claim a construct that nothing registered declares. The
   measured refusal is the honest one: port compatibility, `definition_incompatible` (ADR 0062 D11), and, in FB-04's
   `h_mass` revision, `thermal_coordinate_mismatch(nTP-v1)`.
3. **`get_stream_table` on a v2 bundle: a typed refusal in 0.7.** `unsupported` with
   `construct_unavailable(stream_table:openflowsheet-bundle-v2, unassigned)`, decided on the manifest's
   `bundle_format` before any member is read. The v2 stream table is an ADR 0068 amendment outside 0.7 (owner on the
   merge card; default 0.8).
4. **SL-18f is needed** (Sonnet, 12.6): two code hunks, two new tests and one edited table, two text pastes.

### 12.1 When a refusal is `construct_unavailable` (the rule all three items are judged by)

`construct_unavailable(<construct>, <foundation>)` says two things: something registered or submitted declares the
construct truthfully, and the platform cannot yet execute it; `<foundation>` is the work order that builds the
execution (or `unassigned`). It is true exactly when building `<foundation>` would remove that refusal for that
request, other refusals aside. The slice's precedents: the turbine declares a `work` port (its rows compute W) but
energy connections are F6-WO7's; a revision declares `expression` kinetics (F6-WO3); a revision declares a
two-component substream (F5-WO2); `std.feed` and `std.turbine` declare zero-flow forms whose swap is W4b's (F6-WO4).

Two other kinds of refusal must not be dressed as one:
- **A registered declaration that excludes the request** (a port whose `accepts` omits the template). The honest code
  is the declaration's own (`definition_incompatible`). Making the descriptor claim the template so that a later stage
  can refuse it would be a false declaration: I4's principle, applied to descriptors.
- **A lower layer's precondition guard** (`flash:zero_flow`, `phase/flash.py:110`, F5 decision S1-3). It tells a
  caller that it broke the flash's contract. When it reaches the public surface, the caller is what is wrong.

Where a refusal happens (admission step 2, or at run before any solve) is not part of S-8: both leave no completed
job and no bundle.

### 12.2 Item 1: dormant turbine inlet (`n_feed` = 0)

**What happens.** `run_v2_compiled` (`application/v2_compiled_run.py:577`) calls `_start` (`:437`) before `solve`. In
the `std.feed` branch `_start` calls `model.open("feed#feed", (*amounts, t, p))` with amounts `(0,)`, and
`phase.flash` refuses `flash:zero_flow`; DECISION F8-SL18e-5 maps that refusal. The contract's `_open`
(`phase/contract.py:520`), which refuses `zero_flow_form:present`, is never reached.

**Why this is a defect, not an accident of order.** ADR 0065 D6 (dormant points, sheet C4): "A state point whose input
amounts are all exactly +0.0 is dormant: it is not evaluated". The start breaks that rule, and the flash's guard
catches it. Both units on the path declare forms whose trigger is exactly this dormancy: `std.feed`'s `feed_dormant`
(trigger port `outlet`, `std/feed.py:88`) and `std.turbine`'s on `inlet` (`std/machines.py:123`). The request asks for a
declared construct (the swap) that is not built, so D-S4's registered refusal is the true one. As a pointer,
`flash:zero_flow` is also untrue: under D6 the flash is never called at zero amounts, so no work order builds it.

**Rejected.** (a) Restating S-8 to `flash:zero_flow`: it names a guard, not the missing construct (12.1). (b) Catching
the `StatePointRefusedError` and re-labelling it: that maps on error content, and it would also re-label a dormant
point that no form covers, which belongs to D7's coverage check (`zero_flow_form_missing`), not to a present form.
(c) Refusing at admission: dormancy is a property of the state (D7: "selected exactly when its trigger is exactly
dormant"), and specification values do not enter admission or `model_version`. (d) Building D6's labels in the start:
that is W4b's work.

**The change** (`src/openflowsheet/application/v2_compiled_run.py` only):
- A new private function, placed directly before `_start`:
  ```
  def _dormant_refusal(topology: _Topology, instance: str, port_amounts: Mapping[str, Sequence[float]]) -> None:
      """ADR 0065 D6/D7 at the start: `instance`'s declared port-triggered forms whose port amounts are known
      here, refused as D-S4 refuses a present form until W4b (LINE07-SL-18-R2 §12.2)."""
      forms = [form for (owner, _), form in topology.forms.items()
               if owner == instance and form.trigger[0] == "port" and form.trigger[1] in port_amounts]
      refusals = zero_flow.present_refusals(zero_flow.coordinate_values(instance, forms, port_amounts))
      if refusals:
          raise V2RunRefusedError(list(refusals))
  ```
  (`zero_flow` is the module's existing alias of `units_v2.forms`, line 77.)
- In `_start`'s `std.feed` branch, as the first statement after `amounts = ...` and before `model.open`:
  `_dormant_refusal(topology, terms.instance, {"outlet": amounts})`.
- The module docstring's **Start.** paragraph (line 27) gains: "A feed whose outlet is exactly dormant is refused
  `construct_unavailable(zero_flow_form:present, F6-WO4)` before its point is evaluated (ADR 0065 D6; LINE07-SL-18-R2
  §12.2)."

Nothing else is edited. `units_v2/forms.py` and `phase/flash.py` stay as they are. `forms.py` is inside the
compiler's self-hash closure (`compile/structure_v2.py`, `COMPILER_MODULES`), and the application module is not.
`contract.py:520` stays: it covers dormancy that first shows at the start's state some other way, as later units will
produce. **Why the feed branch is enough:** in the slice's start only the `std.feed` branch evaluates a point, and every
amount in the start comes from a feed (`std.turbine` copies its inlet's amounts and `std.sink` has no outlet). So a
dormant port anywhere means a dormant feed outlet, and that is refused first. When the outlet is not dormant, the
function reads the fixed amounts and returns without evaluating anything, so no float or digest of FB-04 can move
(G17 proves it).

The path after the fix is unchanged: admitted; job `failed`, `unsupported`; message
`construct_unavailable(zero_flow_form:present, F6-WO4)`; no bundle.

### 12.3 Item 2: `std.turbine` on `nTP-v1`

FB-04 is an `h_mass` revision, and the variant sets both material connections' `definition` to `nTP-v1`.
- ADR 0062 D11: "`h_mass` admits `std.*` units only (... no `nTP-v1` connection, whose coordinate is `T`; F2 review
  ruling 2)". `revision_v2/validate.py:452-454` refuses each such connection `thermal_coordinate_mismatch(nTP-v1)`. No
  work order lifts this. A `construct_unavailable(..., F6-WO5)` on this document would claim that F6-WO5 makes it
  runnable, which is false.
- Port compatibility (the same D11 paragraph): every std material port declares `accepts: ["mat-v1"]`
  (`std/__init__.py:112`, shared by every std manifest). That is true of the units as built, whose rows are the
  `h_mass` forms. Hence `definition_incompatible(S1, turbine.inlet)` and `definition_incompatible(S2, turbine.outlet)`,
  plus the feed's and the sink's ends. The `std.*` T-form that accepts `nTP-v1` (ADR 0065 D16 and its coverage
  matrix's `nTP-v1` axis) is F6-WO5's. F6-WO5 changes these descriptors when it builds those rows, and its coverage
  matrix judges every (std unit, method, `nTP-v1`) triple. F6-WO5's ownership is tested there, not in S-8.
- ADR 0060 D5 step 1: `composed.iapws95-v1` provides no `conn:nTP-v1`, hence
  `capability_missing(std.turbine, composed.iapws95-v1, conn:nTP-v1)`. That is a fact about the method, not about F6.

**The std descriptor edit (the brief's question): not acceptable.** Adding `nTP-v1` to `accepts` would declare rows
that do not exist (12.1), only so that the compiler could refuse them afterwards. It would move every std
`descriptor_sha256`, because the port helper is shared, and with them every FB-04 `declaration_sha256`, the structure
document's `unit` rows, `model_version` and the registry snapshot SHA. The objection is not identity: a v2
`model_version` may move by design (I6) and F0 would not move (it is the v1 corpus). The objection is truth: the move
would register a false capability. It would not even yield the F6-WO5 code on this variant, because D11's refusal is
revision-wide and is reported at step 2 anyway. **Also rejected:** a plan pointer added to the validator's port rule
for `std.*` and `nTP-v1`. It would be true only in a `T` revision, which the slice does not exercise, and it would put
the roadmap into a generic rule whose registered answer is already true.

**Authority.** Slice S-8 belongs to the specifier. It receives the erratum in 12.5.1, verbatim and on the merge card,
on the precedent of ruling 3's S-4 erratum. This note's G11 is restated in 12.7.

### 12.4 Item 3: the stream table of a v2-compiled job

**What happens.** `stream_table.from_bundle` (`application/stream_table.py:1113`) reads the manifest, then
`revision.json`, and parses it with v1's `component_basis`. The v2 document fails (`schema_invalid(/schema_version)`),
and the failure is reported as `internal_error`, which ADR 0068 D2 reserves for an inconsistent bundle. A v2 bundle is
consistent; the operation simply does not read its format. The right code is `unsupported`, an existing D2 code, and
the construct is truthfully declared: the job's `replay_bundle` exists and declares its format (`bundle_format`, ADR
0067; its presence selects the v2 reader, `run/manifest_v2.py:42`), and ADR 0068 D1 serves every job's bundle by one
path.

**The 0.7 behaviour.** In `from_bundle`, directly after `manifest = _read(root, MANIFEST, present)` and before any
member is read:
```
if isinstance(manifest, dict) and "bundle_format" in manifest:
    fmt = str(manifest["bundle_format"])
    raise StreamTableError("unsupported", f"construct_unavailable(stream_table:{fmt}, unassigned)",
                           construct=f"stream_table:{fmt}", foundation="unassigned", bundle_format=fmt)
```
`ArtifactService.get_stream_table` already has an `unsupported` branch (`artifact_service.py:170-173`) that maps this,
with detail `job_id` plus the three keys; nothing else changes. A v1 bundle has no `bundle_format` and takes the
unchanged path. The docstring's "Raises" clause gains the case. The foundation is `unassigned`, as in SL18e-1.

**Rejected for 0.7: a v2 stream table.** ADR 0068 D3's phase rule `st-phase-rule-v1` is written over the v1 state and
certificate (R1 and R1′ read the stored split rows), whereas the v2 state carries the phase report and D-S6's stream
points. Whether the result stays `stream-table-v1` (additive, C5) or becomes `stream-table-v2` is a design question,
and 0.7's scope is closed (rules, Scope). **Where the full answer goes:** an ADR 0068 amendment (design lane,
`architect`), computed on read per D1 from `solution-state-v2`, the v2 certificate's stream points and the data lock.
The default line is 0.8, beside F7, and the user assigns it (R2-1).

### 12.5 Text edits (verbatim; SL-18f pastes them)

**12.5.1 `docs/derivations/LINE07-slice.md` §5, appended to S-8's pass criterion:** "*(Erratum, LINE07-SL-18-R2
§12.3: `std.turbine` on `nTP-v1` names no foundation. The `std.*` ports accept `mat-v1` only, which is true of the units
as built, so the refusal is port compatibility, `definition_incompatible(<connection>, <instance>.<port>)` (ADR 0062
D11), and in FB-04's `h_mass` revision also `thermal_coordinate_mismatch(nTP-v1)`, which no work order lifts. The
`std.*` T-form that accepts `nTP-v1` is F6-WO5's and is judged by its coverage matrix (ADR 0065 D16). "Never run"
means no job `completed` and no `replay_bundle`; a refusal at the run's start (job `failed`, `unsupported`) meets it.
Addition, §12.4: `get_stream_table` of S-2's job is refused `unsupported` with
`construct_unavailable(stream_table:openflowsheet-bundle-v2, unassigned)`; no operation on a v2-compiled job ends
`internal_error`.)*"

**12.5.2 ADR 0068, D2, after "and `internal_error` (an inconsistent bundle).":** "(Line note, 2026-11-30,
LINE07-SL-18-R2 §12.4; shown on the merge card.) A bundle whose manifest has `bundle_format` (a v2 bundle, ADR 0067)
is refused `unsupported` with `construct_unavailable(stream_table:<bundle_format>, unassigned)`, detail `{job_id,
construct, foundation, bundle_format}`, before any member is read. D1's 0.3.0 clause and every v1 path are unchanged;
the v2 stream table is a later amendment."

**12.5.3 §8.3's SL-19 delta: the sentence beginning "S-8's criterion is" is replaced by the following.** "S-8: build
each variant from the documents of `benchmarks/f5/fb04/changeset.json` as `tests/test_f8_v2_public.py` `S8_PATHS`
does, commit it as one revision, and `run` it with policy `default`. Every row must show no job `completed`, no
`replay_bundle` artifact, and no error code `internal_error`. For a `step 2` row the error code is
`revision_not_ready`, no job exists, and each listed string is a substring of the `message` of some FAIL check in
`detail.report.checks`. For a `run` row there is one job, with `job_status` `failed`, `solve_path` `v2_compiled`,
`error.code` `unsupported`, and `error.message` equal to the listed string."

| variant | change to FB-04 | path | strings |
| --- | --- | --- | --- |
| two-component feed | s07's N2 added to the component set and to the `water` definition's substream; specification `n_n2` = 1 on `S1@mixed~n[N2]` | run | `construct_unavailable(flash:multicomponent, F5-WO2)` |
| dormant turbine inlet | the first specification (`n_feed`) value 0 | run | `construct_unavailable(zero_flow_form:present, F6-WO4)` |
| connected `work` port | energy connection `W1` from `sink.work` to `turbine.work`, definition `work-v1` | step 2 | `construct_unavailable(energy:W1, F6-WO7)` |
| `std.turbine` on `nTP-v1` | both material connections' `definition` set to `nTP-v1` | step 2 | `thermal_coordinate_mismatch(nTP-v1)`; `definition_incompatible(S1, turbine.inlet)`; `definition_incompatible(S2, turbine.outlet)`; `capability_missing(std.turbine, composed.iapws95-v1, conn:nTP-v1)` |
| an expression | reaction set `rs`, no reactions, kinetics `{kind: expression, version: 1.0.0}` | step 2 | `construct_unavailable(expression:rs, F6-WO3)` |

"And `get_stream_table` of S-2's completed job ends with error code `unsupported`, message
`construct_unavailable(stream_table:openflowsheet-bundle-v2, unassigned)`, `detail.foundation` `unassigned` and
`detail.bundle_format` `openflowsheet-bundle-v2`."

### 12.6 SL-18f (Sonnet; about 80k context; on `wp/F8` after this commit)

**Files.**
1. `src/openflowsheet/application/v2_compiled_run.py`: 12.2's change, exactly.
2. `src/openflowsheet/application/stream_table.py`: 12.4's change, exactly.
3. `tests/test_f8_v2_public.py`:
   - In `S8_PATHS` every expected value becomes a tuple of strings (1-tuples, except `ntp`). `dormant` becomes
     `("construct_unavailable(zero_flow_form:present, F6-WO4)",)`, and `ntp` becomes 12.5.3's four strings in that
     order. The `step 2` branch asserts that every string is a substring of some FAIL message; the `run` branch
     asserts that the message equals the 1-tuple's string. The parametrization stays at 5 cases.
   - New `test_sl18f_1_a_dormant_feed_is_refused_before_its_point_is_evaluated`. Take the dormant document (`_dormant`
     applied to the change set's documents, as `_variant` builds them) and call `run_v2_compiled` directly, with the
     store and policy (`F6_COMPILED_V1`) that e1's direct run uses. Wrap `MaterialModel.open` and
     `MaterialModel.evaluate` with monkeypatch so that they delegate and record the point id. Assert that
     `V2RunRefusedError` is raised, that its refusals render to exactly
     `["construct_unavailable(zero_flow_form:present, F6-WO4)"]`, and that `"feed#feed"` was never recorded.
   - New `test_sl18f_3_the_stream_table_of_a_v2_job_is_unsupported_typed`. Solve FB-04 as e1 does (`completed`),
     then call `get_stream_table(<its job id>)`. It must raise `ApplicationError` with code `unsupported` and message
     `construct_unavailable(stream_table:openflowsheet-bundle-v2, unassigned)`, and its detail must contain
     `job_id`, `construct` `stream_table:openflowsheet-bundle-v2`, `foundation` `unassigned` and `bundle_format`
     `openflowsheet-bundle-v2`. `list_audit(operation="get_stream_table", order="descending", limit=1)` must give
     `[("refused", "unsupported")]`.
4. `docs/derivations/LINE07-slice.md` (12.5.1) and `docs/adr/0068-stream-table.md` (12.5.2).
5. `docs/F8_DECISIONS.md`: an SL-18f section with the DECISIONs below, G17's strings, the test counts and the gate
   numbers. The SL-18e "Open (escalated)" item gains "ruled: LINE07-SL-18-R2 §12.4".

**DECISIONs (already made; log them).**
- SL18f-1: a rendered `definition_incompatible` string may differ from 12.5.3 only in formatting, with the same code
  and parameters. If it does, the test uses the measured string, the string is logged, and SL-19 takes it from the
  decisions file. A missing code is a stop.
- SL18f-2: no new transport test. No transport or service code changes, and the shared `unsupported` branch is
  already tested on every transport (`tests/test_st_operation.py`).

**Acceptance.** These must pass:
- `tests/test_f8_v2_public.py`: 74 + 2 passed.
- `tests/f6`: 160 passed.
- Unchanged: `tests/test_st_*.py`, `tests/test_s11_*.py`, `tests/test_f8_v2_route.py`, `tests/test_f1_operations.py`
  and `tests/test_x06_mcp_http.py`.
- F0 PASS 9/9 at I1's counts.
- The surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`), with any
  served-digest move registered by the `without_<pkg>` pattern (none expected).
- G17, `msg_catalogue check`, `ruff check` and `ruff format --check`, and mypy on `src/openflowsheet/application`.

**Stops.** Stop on any listed test failing for a cause not named here, on a G17 miss, or on a served-digest move that
the new message does not explain. Commit twice, code with tests and then docs, and do not push.

### 12.7 Gates (restated and new)

| Gate | Criterion | WO |
| --- | --- | --- |
| G11 (restated) | The five rows of 12.5.3 at test level (e5), each on its path with every listed string; no job `completed`; no `replay_bundle` artifact; no `internal_error` | f |
| G17 | FB-04's direct `run_v2_compiled_session` (as in e1) gives equal strings at b1d4a2e4 and at SL-18f's head for `model_version`, `structural_sha256`, `artifact_r0_sha256` and the sorted `state_sha256` list. Measured with one script, at b1d4a2e4 in a detached worktree (`git worktree add --detach`, removed afterwards; never `git stash`), and recorded | f |
| G18 | `get_stream_table` of a v2-compiled job: `unsupported` with 12.4's message and detail, audited `refused`/`unsupported`; every v1 stream-table test passes unchanged | f |

SL-19 asserts S-8 with 12.5.3's text, which makes it the slice exit's S-8.

### 12.8 Risks and open questions (each with a default)

| # | Question | Needs | Default |
| --- | --- | --- | --- |
| R2-1 | Who owns the v2 stream table (foundation `unassigned`)? | user's preference (scope) | `unassigned` in 0.7; recommended: an ADR 0068 amendment in 0.8, beside F7 (merge card, with R6) |
| R2-2 | What does a `T`-coordinate FB-04 (std units on `nTP-v1`) refuse with? | fact | Not measured in 0.7; F6-WO5's coverage matrix owns the triple |
| R2-3 | Should the dormant refusal come at admission, with no job? | design | No: dormancy is a state property (12.2 (c)). Revisit only if D-S5 gains state-dependent rules |
| R2-4 | Does the new `unsupported` message move a served digest? | fact (SL-18f) | Register it per G2; none expected (SL-18e's three new `construct_unavailable` messages moved none) |
| R2-5 | `flash:zero_flow` can still be reached by a dormant point that no form covers | fact (no such unit in the slice) | No change; D7's coverage check (`zero_flow_form_missing`) is F6-WO5's |
| R2-6 | Should other start branches call `_dormant_refusal`? | design, when a new unit enters the start | Yes, at the time: whoever adds a start branch that evaluates a point adds the call (F6-WO5 builds the general start) |

### 12.9 For the cards

The merge card adds the S-8 erratum and addition (12.5.1), the ADR 0068 line note (12.5.2) and the owner of
`construct_unavailable(stream_table:openflowsheet-bundle-v2, unassigned)` (R2-1, beside R6). The acceptance card
gains nothing.
