# F4-BND: a v2-compiled run with more than one method set (ADR 0063 D5 at run level)

Design lane (`architect`), 2026-12-22, on `wp/F4-WO4b` at ad3d9416. Brief `docs/briefs/LINE07-F4-BND-D.md`.
Builds: ADR 0063 D5 (Accepted), inside ADR 0062 D11's preview field `property_methods` and ADR 0065 D5's
"every side of an instance takes the default method set unless an override is given". Serves exits E-F4-4 (Q1.A6)
and E-F4-2 (Q2.A9 (a), flowsheet half). **No ADR amendment and no Decision Desk card are needed** (section 3, D1, D6).
Implemented by two work orders (section 6); judged by the gates of section 7.

## 0. Decisions at a glance

| # | Question | Decision |
|---|---|---|
| D1 | What of `overrides` is admitted | Per **instance**, `method_set` a registered method id (the string form `default` already has). `side` stays preview and is refused. The MethodSet object form stays refused. |
| D2 | Material in the run | **One** `MaterialModel` per problem with **one composition per (substream, method set)**; one data lock with one extra `methods` row per (substream, override method). |
| D3 | Dispatch | Every composition the run builds is keyed `<substream>@<method-set digest>`; a point made **on behalf of a unit** uses that unit side's key, a point made **on behalf of a connection** uses its **producer** side's key. A bare substream key resolves only when the substream has one composition. |
| D4 | Shared currency | The connection's (n, ĥ, P) variables, unchanged. ĥ is on the revision's one convention for both sides; no conversion row, no boundary energy term. |
| D5 | Verifier | Same `fresh_material`/`fresh_compile`; every provider the verifier reads is the provider **of the point or stream it judges** (`MaterialModel.point_composition`, `MaterialModel.composition`). No new certificate check. |
| D6 | Boundary report | Built in the run after convergence, carried as a catalogued **notice** in `run-evidence.json` `notices` (code `method_boundary`, or `method_boundary_unevaluated`), plus the typed reports on `V2CompiledRun.boundaries`. No schema change. |
| D7 | Q1.A6 pair | `cubic.pr-v1` (producer, default) and a **test-only** ideal-gas form of the same native PR, `t4.ig-v1` (consumer), on `m01`'s five records at 5 MPa. |
| D8 | Q2.A9 (a) flowsheet half | Run level with synthetic X and test-only `t4.m1-v1` (default) and `t4.m2-v1` (override on a disjoint feed and sink), built on the same test face as D7; run-level mutation control with the former anchor clause. |

## 1. Problem and scope

A v2 run today evaluates every point with one method: `property_methods.overrides` is refused at
`revision_v2/validate.py:196-203` and `units_v2/binding.py:488-495`; the run builds one composition
(`application/v2_compiled_run.py:331-382`, `_Material.fresh`); the verifier rebuilds through that one
(`verify/v2_certificate.py:240`); the seam `material.boundary.method_boundaries` refuses any connection between two
method sets (`v2_compiled_run.py:650-652`, DECISION F4-WO4b-1). This design lets a revision assign a registered
method to an instance, runs the flowsheet with each instance's points under its own method, admits each method
boundary by D5 (i) to (iii), verifies the run on the same functions, and reports `T_B(ĥ) − T_A(ĥ)` per boundary.

**In scope:** per-instance overrides; one substream per run (the slice as built, `_Material.fresh`'s
`(substream,) = self.substreams`); boundaries where both sides evaluate the connection's own substream components;
the report; the verifier; the identity accounting; the Q1.A6 and Q2.A9 (a) run tests.

**Out of scope** (each stays refused, typed, as stated): `overrides[].side` (`construct_unavailable(property_methods:side,
F4)`); a MethodSet object (`{<substream>: {method, version, options, sources, assign}}`) in `default` or an override
(`construct_unavailable(property_methods, F4)`, as today); a boundary whose Q3.R5 conversion C is not the identity or
that drops a species (`construct_unavailable(method_boundary_conversion:<c>, F4)`, unreachable in 0.7, see 4.5);
several substreams; lowering a revision with overrides to v1 (`revision_v2/lower.py:178-180` keeps refusing);
freezing any preview field (ledger L07-SPEC1 decides that); a structured boundary member in run evidence (risk R2).

## 2. Constraints and invariants

1. **Energy (Q1 argument 2, D5).** Both sides read the same Ḣ = ṁ ĥ of the connection. ĥ is on the revision's one
   `convention` (ADR 0063 D4 shifts; a composition that cannot shift onto it is refused `convention_mismatch`), so it
   is the same physical quantity on both sides. No row, variable or check carries a boundary term.
2. **Anchors are the record's** (Q2.R2, Amendment 2): a composition's shifts do not depend on which other methods the
   run holds. Structurally guaranteed by `DataLock.narrowed(substream, method, version)` (`methods/lock_view.py:111-123`):
   a composition reads its own lock row only, so its `data_sha256` and shifts are set-independent.
3. **Same function.** The certificate's points and streams are evaluated by compositions built from the same lock and
   descriptors with the same keys as the solver's (CLAUDE.md, scientific conduct).
4. **Identity.** F0 passes with unchanged counts. No existing case's lock, converged x, certificate check value,
   solution-state document or run evidence moves. The one registered move is `compiler_sha256` (and every
   `model_version` and digest over it) because `material/model.py` and `units_v2/compile.py` are in
   `COMPILER_MODULES` (`compile/structure_v2.py:83-101`; pin `tests/f6/test_structure_v2.py:291`; precedent
   PERF-VCM-PIN-1, PERF plan I4).
5. **Precision.** Stored values bitwise where stated. The temperature jump is a non-R0 float, never compared bitwise
   across runs, never in a certificate or identity.
6. **Determinism.** Composition order, key text and report order depend only on the revision, never on override list
   order or dict iteration of unordered sets.
7. **Code health.** `v2_compiled_run.py` and `v2_certificate.py` (paid down by CH07) do not gain debt; new logic goes
   into one new module `application/v2_method_sets.py`.

## 3. Decisions and the alternatives rejected

**D1. Admission: per instance, method id string.** The schema already has `overrides: [{instance, side?, method_set}]`
with `method_set` unconstrained (`schemas/process-revision-v2.schema.json`); `default` is read as one registered
method id bound on every substream (validate.py:197-199, binding.py:488-495, `_material`). An override's
`method_set` is read the same way. No registered std unit declares more than one side (`registry/builtin/std.json` has
no `sides`), so a side-resolution error could not be caught by any test: `side` stays preview and refused. *Rejected:*
per-side admission (untestable in 0.7, so not build-lane work by CLAUDE.md's lane rule); admitting the MethodSet object
form (needs `sources`/`assign`/`options` semantics that are not built, `method_options` is already refused at
composition). *ADR:* ADR 0062 D11 keeps the field `preview` (D13: preview means not frozen, not refused); ADR 0065 D5
anticipates overrides; ADR 0063 D5 is built as written. Logged as DECISION F4-BND-1, no amendment.

**D2. One model, one lock, a composition per method set.** D10's lock already sorts `methods` rows by
(substream, method, version) and `build_lock` refuses only a duplicate triple (`records/lock.py:96-99`), so an
override method is one more row. `MaterialModel` already takes a list of compositions and builds one property block
per composition (D7, `material/model.py:630-639`). *Rejected:* a `MaterialModel` per method set (two block-id spaces
both starting at `statepoints0`, duplicated caches, openings, claims and verifier plumbing, two locks in the identity);
alias substream ids per method (a lock row naming a substream the revision does not have, and a layout lie).

**D3. Keys and dispatch.** `composition_key(substream, method_set) = substream if method_set is None else
f"{substream}@{method_set}"` (`@` is outside the uid alphabet `^[A-Za-z0-9][A-Za-z0-9_.:-]*$`). The run gives every
composition its digest, the default's included, so in a boundary run a caller that still passes a bare substream
fails loudly (two compositions on it) instead of silently evaluating the default method. *Rejected:* bare key for the
default and qualified keys for overrides only: a stale stream-level caller would evaluate a boundary stream with the
default method whenever the producer is overridden, with no error. **Which side's key** (one rule, no exceptions):
on behalf of a unit, that unit side's method set; on behalf of a connection, its producer's (the `from` endpoint,
whose equations set ĥ, and whose point ADR 0081 D5 sources the stream check from). Consequence (semantics, risk R4):
the temperature of a boundary stream, a derived `T` specification on it and its stream check are the producer's T_A.

**D4. ĥ is the currency.** Constraint 1. *Rejected:* a consumer-side copy of the stream state with a conversion row
(would introduce exactly the boundary term D5 forbids); per-side ĥ variables (two ĥ for one stream, an energy
ambiguity).

**D5. The verifier reads the provider of what it judges.** Today six places use the single `fresh_material()[1]`
(v2_certificate.py:495, 504-546, 627/688/712, 1326-1382, 1436-1531, 1597-1652, 1707). Each becomes the point's or the
stream's composition. In a one-method run that is the same object, so every value is bitwise unchanged. *Rejected:*
a dispatching facade provider (a fake provider whose `describe()` is ambiguous); a boundary check in the certificate
(the jump has no pass criterion, ADR 0067 D6 bars notices from the certificate, and D5's admission is structural and
already enforced by composition and compile).

**D6. The report is a notice.** `run-evidence.json` is outside every identity (`run/evidence.py:1-30`), its
`notices` take producer notices (`run_evidence(..., notices=...)`, the path ADR 0065 Amendment 9-6's
`reaction_heat_datum` uses), and a notice changes no existing byte (absent from every existing run). In 0.7 a boundary
report's only run-varying content is (connection, producer, consumer, jump): C is the identity and there are no
limitations (4.5), and the consumer's bridges are its composition's, not the boundary's. The jump is the param string
`repr(T_B − T_A)` (shortest round-trip decimal, exact as a float). ADR 0063 D5 is silent on where the report lands, so
this is the reading that changes no byte (LINE07 rules), DECISION F4-BND-2. *Rejected:* a new optional run-evidence
member `method_boundaries` (a schema change to a document of Accepted ADR 0067 D6, so an amendment and a card, for a
structure that carries nothing more in 0.7; it is the upgrade path once non-identity C is admitted, risk R2); a member
of `solution-state-v2` (core and frozen, ADR 0062 D13); a certificate row (D5 above).

**D7. Q1.A6's pair is test-only.** The four delegating methods compose only on their own legacy file or record
(`methods/compose.py:1-25`: `file` for `composed.pr-c1-v1` and `composed.wilson-ig-v2`, `record` for coolprop,
`identity` for iapws95); `cubic.pr-v1` is the only method that composes on arbitrary records with PR entries. The one
record set known to carry two composing methods is `m01` (PR-C1 and PR), whose jump is 2.27e-13 K (F4-WO4b-3:
rounding, not a method difference); `composed.wilson-ig-v2` refuses `m01` (F4-WO4b-3). A test-only ideal-gas form of
the native PR on the same records is Q1.A6's own example ("a PR and an ideal-gas method"), shares PR's anchors exactly
(`CubicAnchors`: the ideal-gas c_p integral, exactly 0 at T°), and has an independent expectation for the jump:
h_IG(T_B) = h_PR(T_A) = h_IG(T_A) + h_res(T_A), so T_B − T_A = h_res(T_A, P)/c̄_p^ig (estimated about −10 to −30 K
for `m01`'s mixture at 320 K, 5 MPa). *Rejected:* the PR-C1 | PR pair as the Q1.A6 evidence (kept as a mechanics test
in WO-B, not as Q1.A6); an undetermined registered pair (risk R1 says how to look, the default does not wait on it).

**D8. Q2.A9 (a)'s flowsheet half at run level.** The assertion names synthetic X, m1 and m2. They are built as
test-only native methods on D7's face: m1 anchors X only in `l` (liquid-only in the anchor sense, Q2.A9's role), m2
anchors X in `l` (its own liquid) and evaluates `ig` (the property that makes the former clause bite). For the
flowsheet half m2 only has to compose and run a disjoint feed and sink; its face is the ideal gas. *Rejected:* a
literal γ-φ m2 with a liquid face (a native two-model face and flash for a test, F5-scale work, not needed for what the
half asserts, risk R3); a proxy with PR and IG only (the former clause would not bite on `m01`, whose anchors are `ig`
under both clauses, so the mutation control would be vacuous).

## 4. The design

### 4.1 Admission

`revision_v2/validate.py`: a new public `method_overrides(document) -> tuple[dict[str, str], tuple[Coded, ...]]`.
For each entry of `property_methods.overrides`, in document order, the first rule that applies:

1. `"side" in entry`: refusal `construct_unavailable(construct="property_methods:side", foundation="F4")`;
2. `entry["method_set"]` not a `str`: `construct_unavailable(property_methods, F4)`;
3. `entry["instance"]` not an `instances[].id`: `instance_missing(instance=<id>)`;
4. else admitted: `{instance: method id}`.

Then `_duplicates([e["instance"] for e in overrides])` adds `id_duplicate(id=<instance>)` (the existing helper,
validate.py:132-135). `Checker.methods()` keeps its default test unchanged and adds: every admitted override's method
id must be in `self.context.providers`, else `construct_unavailable(property_methods, F4)` once; plus the refusals of
`method_overrides`. The existing fixture `tests/fixtures/schemas/v2/refusals/construct_unavailable_property_methods.yaml`
(`method_set: electrolyte`, not a provider) keeps its expected refusal.

`units_v2/binding.py`: `_method` no longer returns `None` because overrides exist; `admit` appends the refusals of
`method_overrides` and, per instance, admits the unit against **its** method (the override's, resolved by
`registry.resolve("property_method", id)`, else the default's); a `KeyError` or `ValueError` from resolution is that
instance's `_unavailable("property_methods", "F6-WO5")`, as today for the default. No coverage or capability input
changes, so no admitted triple changes (LINE07 rules, "Admission is public": the report lists none).

### 4.2 The run's material (`application/v2_method_sets.py`, new; `_Material` delegates)

- `resolve_overrides(document, registry, default) -> dict[str, Registered]`: instance id to descriptor for each
  admitted override; an override whose id equals the default's is dropped (same digest, so no boundary and no extra
  composition).
- Lock rows: `[method_entry(s, d) for s in members for d in (default, *distinct)]`, `distinct` the override
  descriptors without repeats, sorted by id (UTF-8 bytes). `build_lock` sorts rows; for a revision with no override the
  lock document is byte-identical to today's.
- `_Material` gains `overrides: Mapping[str, Registered]` (`MappingProxyType`, empty by default) and three members:
  `method_of(instance) -> Registered`, `method_set_sha256_of(instance) -> str` (`implementation_sha256` of
  `method_of`, DECISION S3-5's digest), and `fresh()` building, for the one substream, `[default, *distinct]` in that
  order, each by today's code path (`compose_method`, the `_CachedComposition` wrap for `_CACHED_METHODS` under
  `EXACT_REUSE`), as `Composition(substream, d.id, d.version, provider, method_set=implementation_sha256(d))`.
  `fresh()` returns `(MaterialModel(lock, compositions, scales), compositions[0].provider)`: the second element stays
  the default's, for the existing readers (`_reaction_notices`). The `method_set_sha256` property is removed.
- `_unit_binding` (v2_compiled_run.py:665-688): `method_sets = {"main": material.method_set_sha256_of(instance["id"])}`.

### 4.3 `material/model.py`

- `Composition` gains a last field `method_set: str | None = None` (the digest; `None` keeps every existing
  construction valid). Module function `composition_key(substream, method_set)` as D3.
- `MaterialModel.__init__`: `self._compositions = {composition_key(c.substream, c.method_set): c ...}`; a duplicate
  key raises `ValueError`.
- `composition(methods: str) -> Composition`: (1) `methods` is a key: that composition; (2) else
  `s = methods.partition("@")[0]` and exactly one composition has `substream == s`: that one; (3) else
  `ValueError(f"no single composition for {methods!r}: {n} on substream {s!r}")`. `state_point` resolves its
  `methods` argument with it. Rule (2) keeps every existing caller and test fixture working where a substream has one
  composition; rule (3) makes a stale caller in a boundary run fail.
- `point_composition(point_id) -> Composition` (the registered point's).
- `_block_id(composition)`: index of the composition's **key** in `_compositions`; `blocks()`: a point belongs to a
  block iff `p.composition is composition` (today's `substream ==` test would merge two compositions' points);
  `_delegated` is keyed by the key, not the substream. `_masses`, `entries_read` and the lock reads keep
  `composition.substream`. In a one-composition run every block id, point id and output id is unchanged.

### 4.4 Who evaluates what (every `state_point` call site)

| Call site | On behalf of | Key |
|---|---|---|
| `units_v2/compile.py:334-375` `_bind_point` (unit points) | unit | `composition_key(substream, binding.method_sets[request.side])` |
| `units_v2/compile.py:560-600` derived XP point of stream S | connection S | `stream_methods[S]` |
| `v2_compiled_run.py:1676-1686` `_TearSeeding.state` | connection | `topology.stream_methods[connection]` |
| other `_TearSeeding.enthalpy_flow` callers (unit starts: flash, drum, separator, ...) | unit | that unit's side key |
| `units_v2/reactivation.py:387-394` outlet `t_seed` and `:415-422` `t_seed_from` | unit | that unit's side key |
| `verify/stream_point.py:208-228` `reflash` via `StreamSlots.substream` (check (6), audit) | connection | producer key |
| boundary report T_A / T_B (4.6) | producer / consumer | producer key / consumer side key |

`stream_methods(units: Sequence[UnitToCompile]) -> dict[str, str]` is a new pure function in `units_v2/compile.py`:
for each unit and each connection in `unit.outlets`, the key of the connection's one substream under the unit's side
method set; the side is the binding's only side (`(side,) = binding.method_sets`, a binding with more sides raises
`ValueError` until per-side overrides are built). `_enthalpy_flow` gains a `methods: str` parameter that each caller
supplies by the table. `_Topology` gains `stream_methods` (built once in `_topology` by the same function); `StreamSlots`
is built with `topology.stream_methods[c.connection]` in place of `next(iter(material.substreams))`
(v2_compiled_run.py:2410-2421); its docstring says "the producer side's `state_point` key". No other call site exists
(`grep -rn "state_point(" src` lists five, all above).

### 4.5 Boundary admission in the run

`_topology` keeps the seam call but stops refusing: `topology.boundaries = method_boundaries(...)`, connection ids in
first-seen order. After `solver = material.fresh()` (so composition refusals keep their precedence), the run calls
`admit_boundaries(document, topology, solver[0]) -> tuple[BoundaryReport, ...]` (in `v2_method_sets.py`). Per boundary
connection c, sorted by c:

- producer = the instance at `connections[c].from`, consumer = at `.to`; their keys by 4.4;
- D5 (i): established by the consumer's composition, which shifted every component onto the convention or was refused
  at `fresh()` (`anchor_unavailable`, `convention_mismatch`, `anchor_undetermined`); its bridges are
  `model.composition(consumer_key).provider.describe_method().bridges`;
- D5 (ii), (iii): both sides' bases are `SpeciesBasis.true_basis(components, charges)` of the connection's substream
  (components in substream order; charges from the records' component facts, `_facts`, 0 where none), producer
  `solid_candidates=None`; `material/boundary.py` gets `admit_composed(connection, producer, consumer, bridges, *,
  definition, substream)`, which runs the same C solve and limitation code as `admit` (factor both through one private
  helper; `admit`'s signature and its tests are unchanged). `species_basis_incompatible` raises `BoundaryRefusedError`,
  which the run turns into `V2RunRefusedError((coded,))`;
- `BoundaryReport.identity` (new property): C square and the identity, and no limitations. With equal bases it is true;
  if not, the run refuses `construct_unavailable(method_boundary_conversion:<c>, F4)` (one layout per connection
  cannot carry b′ = C b; an explicit unsupported result, not a silent pass). The property is unit-tested on
  `test_boundary.py`'s salt and dropped-species sides.

### 4.6 The report and the notices

After the solve, `boundary_jumps(reports, problem, result) -> tuple[BoundaryReport, ...]` (in `v2_method_sets.py`):
if `result.converged` and the connection's amounts in x are not all exactly 0.0, T_A = mixture T of
`reflash(model.detached(), StreamPointInput(c, n, ĥ, P, producer_key))` and T_B likewise with the consumer key, each on
its own `detached()` model (reflash registers `stream_point:<c>`, so one model per side), `model` the solver's;
`report.with_jump(T_A, T_B)`. A `DomainError` or `StatePointRefusedError` on either side leaves the jump absent.

`BoundaryReport.as_notice() -> Coded`:
`method_boundary(connection, producer, consumer, temperature_jump=repr(jump))` when the jump is known, else
`method_boundary_unevaluated(connection, producer, consumer, reason)` with reason `not_converged`, `zero_flow` or
`refused`. `producer`, `consumer` are method ids. `V2CompiledRun` gains `boundaries: tuple[BoundaryReport, ...] = ()`;
its `notices` become the reaction notices plus `as_notice()` of each report (the writer sorts and dedupes,
`run/evidence.py:93-96`). Catalogue entries in `messages/catalogue/notices.yaml`, beside `reaction_heat_datum`:

```yaml
  # ADR 0063 D5 (F4-BND, DECISION F4-BND-2): a method boundary's report (evidence, not verification).
  # Emitter: `application/v2_method_sets.py`, written by `run/evidence.py`.
  - code: method_boundary
    family: notice
    kind: notice
    complete: true
    title: A stream is produced under one property method and read under another
    args: [connection, producer, consumer, temperature_jump]
    params:
      connection: {type: text, label: stream}
      producer: {type: text, label: producing method}
      consumer: {type: text, label: consuming method}
      temperature_jump: {type: text, label: temperature difference in K}
    summary: "Stream {connection!raw} is produced under {producer!raw} and read under {consumer!raw}; at the stream's specific enthalpy the consumer's temperature minus the producer's is {temperature_jump!raw} K."
    why: "Both methods put enthalpy on the same convention, so the stream's enthalpy flow is the same number on both sides and the energy balances need no correction. The two methods map that enthalpy to different temperatures; the difference shows how far the two models disagree at this state. No verification verdict or identity changes."
    action: "Nothing is needed if the difference is acceptable for the purpose. If it is not, use one method on both sides of the stream."
    examples:
      - params: {connection: S2, producer: cubic.pr-v1, consumer: composed.wilson-ig-v2, temperature_jump: "-12.5"}
  - code: method_boundary_unevaluated
    family: notice
    kind: notice
    complete: true
    title: A method boundary's temperature difference could not be evaluated
    args: [connection, producer, consumer, reason]
    params:
      connection: {type: text, label: stream}
      producer: {type: text, label: producing method}
      consumer: {type: text, label: consuming method}
      reason: {type: text, label: reason}
    summary: "Stream {connection!raw} crosses from {producer!raw} to {consumer!raw}; the temperature difference was not evaluated ({reason!raw})."
    why: "The difference is evaluated only at a converged, flowing state that both methods can evaluate. The energy balances do not depend on it."
    action: "Nothing is needed. A converged run with flow in the stream reports the difference."
    examples:
      - params: {connection: S2, producer: cubic.pr-v1, consumer: composed.wilson-ig-v2, reason: zero_flow}
```

If the catalogue's lint rejects a field above (`!raw`, an example value), the engineer makes the smallest change
the lint asks for and logs it; the codes, args and meaning are fixed.

### 4.7 The verifier (`verify/v2_certificate.py`)

Replace the single provider by the judged object's: `bind` and `_bound_temperature` (point's composition);
`_point_rows`/`_point_row` (per point); `point_checks`: per point `provider = model.point_composition(p).provider` and
`context = EvaluationContext(composition.method, provider.describe().data_sha256)`; `_stream_sources`/`source`:
`model.composition(stream.substream).provider`; `audit`/`_audited`: per point; `_claimed_slots`: `saturated_beta`
cached per composition key (a dict) instead of once; `unit_checks`: `single` from the composition of the unit's first
point in `self.e.points` order whose id starts with `<unit>#`. `V2Evidence.method_id` loses its only reader and is
removed (constructors updated). No check is added or removed; in a one-method run each provider is the same object as
before, so every value is bitwise unchanged.

### 4.8 Run order (pseudocode, `run_v2_compiled`)

```
refusals = admit(parsed)                         # 4.1, per-instance methods
material = _material(parsed, store, scales)      # 4.2, lock with override rows
topology = _topology(parsed, material)           # bindings with per-instance digests; .boundaries, .stream_methods
solver   = material.fresh()                      # all compositions; refusal -> V2RunRefusedError
reports  = admit_boundaries(document, topology, solver[0])   # 4.5; refusal -> V2RunRefusedError
... compile, start, solve, certify: unchanged ...
reports  = boundary_jumps(reports, problem, result)          # 4.6
notices  = reaction notices + tuple(r.as_notice() for r in reports)
```

## 5. Identity

| Digest | Existing revisions | Revisions with overrides |
|---|---|---|
| `compiler_sha256`, every v2 `model_version`, digests over them (PERF fresh-sample certificate pins, any certificate or R0 pin carrying `model_version`) | **move once, in WO-A** (registered code-hash move, re-pinned in the same commit with reason "F4-BND: model.py, compile.py") | follow |
| data lock (`data_lock_sha256`) | unchanged (no override row) | + one row per (substream, override method) |
| converged x, certificate check values, `solution-state-v2` | unchanged bitwise | new |
| run evidence | unchanged (no new notice) | + `method_boundary` notices; schema unchanged |
| registry (`registry_builtin --check`, `test_f1_builtin_identity`) | unchanged (test methods are an extension package in tests) | n/a |
| message catalogue | +2 notice entries; `doc_pages` regenerated in the same commit | n/a |
| F0 | PASS, counts unchanged | n/a |

WO-B edits no `COMPILER_MODULES` file, so `compiler_sha256` does not move again (gate I-6). The assignment of methods
to instances is in the identity: two revisions differing only in which instance is overridden differ in
`model_version` and R0 (gate I-3).

## 6. Work orders

Both Opus (numerics-adjacent and verifier-adjacent); about 150k context each; no `reviewed` on own package; codehealth
diff reported (LINE07 rules). Test methods live in tests as an extension package (precedent
`tests/w3/test_w3s1_grammar.py:88-102`, served to the run as `tests/w3/test_w3s1_notice.py:168-178` does), namespace
`t4`, import root `tests/f4/bnd_ext/`; descriptor documents copied from `cubic.pr-v1`'s with the id, factory and
anchors changed, so heaters, feeds and sinks admit them.

### WO-A: plumbing, test face, disjoint runs (no boundary yet)

Files: `revision_v2/validate.py`, `units_v2/binding.py`, `application/v2_method_sets.py` (new),
`application/v2_compiled_run.py`, `material/model.py`, `units_v2/compile.py`, `units_v2/reactivation.py`,
`verify/v2_certificate.py`, `tests/f6/test_structure_v2.py` (re-pin), `tests/f4/bnd_ext/` (new), `tests/f4/bnd_support.py`
(new), `tests/f4/test_bnd_plumbing.py` (new), `docs/F4_DECISIONS.md`. The seam refusal stays (boundaries still refused).

The test face (`tests/f4/bnd_ext/t4_methods.py`): `IdealGasFace(CubicPR)` overriding `evaluate` for phase `FLUID`:
one root Z = 1 (branch 2, other slots NaN), h = Σ x_i h_i^ig(T) from `CubicPR.ideal_gas`, s = Σ x_i s_i^ig(T)
− R ln(P/P°) − R Σ x_i ln x_i (CubicPR's convention for the mixing term), g = h − T s, c_p = Σ x_i c_p,i^ig, ln φ_i = 0,
v = R T/P, derivatives analytic as CubicPR's; `t4.ig-v1 = NativeMethod("t4.ig-v1", parameters_from_records,
IdealGasFace, IgAnchors, adsorbed_face)` with `IgAnchors(CubicAnchors)` returning its own id.

Acceptance (numbered; each decides pass or fail):
1. Admission: unit tests for 4.1's four refusals and `id_duplicate`, exact `Coded` values; the `electrolyte` fixture
   unchanged; `tests/test_f2_lowering.py` unchanged and passing.
2. Face: on `m01` at (300 K, 5e6 Pa) and (600 K, 1e5 Pa), `IdealGasFace` h, s, c_p equal `CubicPR.ideal_gas`'s mixture
   values within 1e-15 relative; Z == 1.0 and every ln φ == 0.0 exactly; each derivative within 1e-6 relative of a
   central difference (step 1e-4 K, 1 Pa, 1e-7 mol/s).
3. Equal override: a W3 PR heater revision (builder of `tests/w3/test_w3_heaters.py`) with an override naming the
   default: `data_lock_sha256`, the packed x and every certificate check value bitwise equal to the same revision
   without it.
4. Disjoint run: revision P = feed F (300 K, 5e6 Pa, `m01` n = (0.3, 0.1, 0.05, 0.01, 0.2) mol/s in record order
   H2, N2, NH3, Ar, CH4) -> heater H1 (T mode, 320 K) -> sink K, default `cubic.pr-v1`, no parameter sets; P' = P plus
   disjoint feed G (same state) -> sink L, overrides `t4.ig-v1` on G and L. Both `VERIFIED`; P' has exactly two blocks,
   `statepoints0` holding every F/H1/K point and `statepoints1` every G/L point; every ĥ of F's and H1's connections
   bitwise equal between P and P'; the default composition's `describe_method().shifts` bitwise equal; G's outlet ĥ
   equals Ḣ/ṁ of a TP point on a fresh `t4.ig-v1` composition at G's state within 1e-12 relative, and differs from
   the PR value by more than 1e-6 relative.
5. Loud stale key: on P''s model, `state_point(..., "<substream>", ...)` raises `ValueError`.
6. Verifier mutation: P' re-certified with a `fresh_material` that composes `t4.ig-v1`'s slot with `cubic.pr-v1` is not
   `VERIFIED`, and at least one `state_point.G#...` or `state_point.L#...` row fails.
7. Identity: F0 PASS M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42; `compiler_sha256` re-pinned once;
   every other moved pin listed with its preimage carrying `model_version` or `compiler_sha256`; for the revisions of
   `tests/w3/test_w3_heaters.py`, `tests/x08/test_decanter.py`, `tests/f5/test_vs1_streams.py` (one each): sha256 of the
   packed x, `data_lock_sha256`, the solution-state document, and the certificate JSON equal at ad3d9416 and at the head
   except members carrying `model_version` (the diff lists no other member).
8. Suites: `tests/f4 tests/f5 tests/f6 tests/w3 tests/x08`, `test_f2_revision_v2`, `test_f1_builtin_identity`,
   `test_msg_*`, `test_m07a_harvest`, `test_package_imports`, the surface suites (`tests/test_t07_*.py`,
   `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass with thread pins at 1; `registry_builtin --check`
   clean; mypy on touched modules; whole-tree `ruff check` and `ruff format --check` clean.
9. Code health: `v2_compiled_run.py` and `v2_certificate.py` debt at most base; any rise in `model.py`/`compile.py`
   logged as a DECISION with its CH paydown item.

### WO-B: boundary admission, report, Q1.A6, Q2.A9 (a) run half

Files: `material/boundary.py`, `application/v2_method_sets.py`, `application/v2_compiled_run.py` (seam refusal ->
`topology.boundaries`; the two calls of 4.8; `V2CompiledRun.boundaries`), `messages/catalogue/notices.yaml`,
regenerated doc pages, `tests/f4/bnd_ext/t4_methods.py` (+ `t4.m1-v1`, `t4.m2-v1`), `tests/f4/bnd_support.py`
(+ store with X), `tests/f4/test_bnd_boundary.py`, `tests/f4/test_boundary.py` (+ `identity` property cases),
`docs/F4_DECISIONS.md`. Checkpoint for a fresh engineer: items 1 to 5 committed, then 6 to 8.

Synthetic X (one component record, origin `synthetic`, identity without InChIKey): `molar_mass` 0.1 kg/mol; formation
only in `l`: Δf h° = −1.0e5 J/mol, s° = 150.0 J/(mol K); no bridge datum; PR entries T_c = 600 K, P_c = 3.0e6 Pa,
ω = 0.3, c_p/R coefficients (150.0/8.31446261815324, 0, 0, 0, 0). `t4.m1-v1`: `IdealGasFace`, anchors `phases(X) =
("l",)`, `evaluate(X, "l")` = the face's ideal-gas (h, s) at T° (= (0.0, 0.0) by the native datum). `t4.m2-v1`:
`IdealGasFace`, anchors `phases(X) = ("l", "ig")`, `ig` -> (0.0, 0.0), `l` -> (−4.0e4, −100.0).

Acceptance:
1. `BoundaryReport.identity`: true on `m01`'s true sides, false on the salt and the dropped-species sides of
   `test_boundary.py`; `admit_composed` returns the same report as `admit` on the Q1.A6 material-level case.
2. Q1.A6 run: Q = feed F (300 K, 5e6 Pa, n as WO-A 4) -> H1 (`cubic.pr-v1`, T mode 320 K) -> c2 -> H2 (T mode 600 K)
   -> c3 -> sink K, overrides `t4.ig-v1` on H2 and K; exactly one boundary, c2. `VERIFIED`; every
   `energy_balance.*` row `pass`, and their id set equal to that of the same flowsheet without overrides (no boundary
   row); `run.boundaries` has one report, c2, producer `cubic.pr-v1`, consumer `t4.ig-v1`,
   C the 5x5 identity, no limitations; |T_B − T_A| ≥ 1.0 K; with h_res = (Ḣ_PR − Ḣ_IG)/n_tot at (T_A, P, n) from
   fresh TP points and c_p^ig of `IdealGasFace` at T_A: |jump − h_res/c_p^ig| ≤ 0.03 |jump| and the signs agree;
   Ḣ of a fresh `t4.ig-v1` TP point at (T_B, P, n) equals ṁ ĥ(c2) within 1e-9 relative, and of a fresh `cubic.pr-v1`
   point at (T_A, P, n) likewise; ĥ(c3) equals the fresh `t4.ig-v1` value at 600 K within 1e-9 relative.
   If the run's phase report shows two phases anywhere, raise F, H1 by 50 K steps until it does not, and log it.
3. Notice: `run.notices` holds `method_boundary(c2, cubic.pr-v1, t4.ig-v1, repr(jump))` and `float(...) == jump`;
   through `run_v2_compiled_session` the written `run-evidence.json` validates against the unchanged
   `schemas/run-evidence.schema.json` and holds that notice once; the variant with F's amounts all exactly 0.0
   carries `method_boundary_unevaluated(c2, cubic.pr-v1, t4.ig-v1, zero_flow)` (if an existing zero-flow rule refuses
   that run, use Q1.A5's dormant-branch shape for the boundary branch instead and log it).
4. Mechanics with registered methods: Q with `composed.pr-c1-v1` in place of `t4.ig-v1` (H2, K): `VERIFIED`, one
   report, |jump| ≤ 1e-9 K (the PR forms agree, F4-WO4b-3). If `composed.pr-c1-v1` refuses this lock or a heater, log
   the refusal and drop this item (not a miss).
5. Replay: Q run twice in fresh processes (thread pins 1): certificate document bytes and R0 identical; Q and the same
   revision with the override moved from H2 to H1 differ in `model_version` (I-3).
6. Q2.A9 (a) run half: R1 = feed X (1.0 mol/s, 350 K, 1e5 Pa) -> heater (T mode 400 K) -> sink, default `t4.m1-v1`;
   R2 = R1 plus disjoint feed X (400 K, 1e5 Pa) -> sink with overrides `t4.m2-v1` on both. R1, R2 `VERIFIED`; every
   stored ĥ of R1's connections bitwise equal in R2; the `t4.m1-v1` composition's `shifts["X"] == -1.0e5` exactly in
   both; R3 = R1 plus the disjoint pair overridden to `t4.ig-v1` is refused with `anchor_unavailable(t4.ig-v1, X, l)`
   among its refusals.
7. Mutation control: with `openflowsheet.methods.native.shifts` wrapped so each record is re-anchored by
   `test_boundary.py`'s former clause over the run's method set ({m1} for R1, {m1, m2} for R2), R1 still passes and
   R2 is refused `anchor_unavailable(t4.m1-v1, X, ig)`, so item 6's helper raises.
8. Identity: F0 PASS, counts as WO-A 7; `compiler_sha256` unchanged from WO-A's pin (I-6); no other pin moves
   except the catalogue count and regenerated doc pages; `msg_catalogue check`, `doc_pages --check` pass; suites as
   WO-A 8; code health as WO-A 9.

## 7. Verification gates

| Gate | Invariant | Measured how | Tolerance | Where |
|---|---|---|---|---|
| G-E1 | energy closes with no boundary term | certificate `energy_balance.*` rows; row-id set | each row `pass` at its τ_E; ids = units + `overall` | WO-B 2 |
| G-E2 | the jump is physical, not rounding | |T_B − T_A|; first-order h_res/c_p^ig | ≥ 1.0 K; within 3 % | WO-B 2 |
| G-E3 | each side's T reproduces ĥ | fresh TP points at T_A, T_B | 1e-9 relative | WO-B 2 |
| G-D1 | dispatch: a unit's points use its method | outlet ĥ vs fresh composition | 1e-12 (WO-A), 1e-9 (WO-B) relative; PR differs > 1e-6 | WO-A 4, WO-B 2 |
| G-D2 | no silent default for a stale key | bare substream on a 2-composition model | `ValueError` | WO-A 5 |
| G-V1 | the certificate checks the solver's functions | verifier mutation | not `VERIFIED` | WO-A 6 |
| G-A1 | anchors set-independent | stored ĥ and shifts across R1/R2, P/P' | bitwise | WO-A 4, WO-B 6 |
| G-A2 | the run-level test bites | former-clause mutation | R2 refused, helper raises | WO-B 7 |
| I-1 | no existing case moves | F0; probe of three revisions | counts equal; bytes equal but `model_version` | WO-A 7, WO-B 8 |
| I-2 | the code-hash move is the only move | pin list with preimages | none unexplained | WO-A 7 |
| I-3 | assignment in identity | override moved H2 -> H1 | `model_version` differs | WO-B 5 |
| I-4 | equal override is a no-op | lock, x, check values | bitwise | WO-A 3 |
| I-5 | determinism | two fresh processes | bytes equal | WO-B 5 |
| I-6 | WO-B moves no compiler hash | `compiler_sha256` | equal to WO-A's pin | WO-B 8 |

## 8. Risks and open questions (each with a default)

- **R1 (fact).** Is there a registered pair on one record set that differs physically (for example `cubic.pr-v1` and
  `composed.iapws95-v1` on a water record carrying PR entries, formation and IAPWS's exact M)? Settle by a probe
  composing the five v2 methods on each record set of `records/legacy_index.json` and measuring the jump at one state.
  *Default:* D7's test-only pair; a registered pair, if found, is added as an extra test, not a replacement.
- **R2 (user preference).** Should the boundary report be a structured run-evidence member (needs an ADR 0067 D6
  amendment and a card) rather than a notice? *Default:* notice (D6); revisit when a non-identity C is admitted, the
  first time the report carries more than the jump.
- **R3 (user preference / verdict).** Is D8's m2 (ideal-gas face, liquid only at the anchor) faithful enough for
  E-F4-2's flowsheet half? *Default:* yes, the half asserts stored ĥ under m1 when m2 joins, which needs m2 to compose
  and be ig-capable, not to flash; the package reviewer judges it. A literal γ-φ test method would be a separate item.
- **R4 (semantics, decided here, revisable).** A boundary stream's temperature, its derived `T` specification and its
  stream check are the producer's T_A (D3). *Alternative:* refuse derived specifications on boundary connections.
  *Default:* producer, logged DECISION F4-BND-3; reversible by one rule in `stream_methods`.
- **R5 (fact).** Does the extension mechanism admit a `property_method` descriptor from a test import root with a
  native factory? *Default:* yes (WO-A's first step proves it with `t4.ig-v1`); if the registry refuses, STOP and
  report: test methods are not moved into `src/`.
- **R6 (fact).** Does any F0 or X08 refusal-path case carry a non-empty override? Searched: only the `electrolyte`
  fixture (still refused) and the lowering test (lowering unchanged). *Default:* proceed; WO-A 7 and 8 re-check.
- **R7 (scope, not decided here).** L07-SPEC1 decides whether the string form of `default`/`method_set`, `side` and the
  MethodSet object are frozen. This design builds the string subset only. *Default:* no action until SPEC1.
- **R8 (fact).** The two new catalogue entries may need small lint-driven wording changes (4.6). *Default:* the
  smallest change the lint asks for, logged.
