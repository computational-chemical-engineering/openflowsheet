# ADR 0065 — F6: unit-model framework v2 (`UnitModel` v2, `ModelManifest` v2, `std.*`, expressions, legacy retirement)

**Status:** **Accepted, 2026-12-03** (the user, Decision Desk `ofs-line07-slice-adr-accept`, choice A, signed
2026-12-03T16:21:25Z: accepted as amended after the 0.7 slice exit SX (8/8 at wp/F8 0b70bfd2), the card's items 1 to 6
at wp/F8 9f74219c). Proposed 2026-11-05. Design wave W1, pass P3 (ADR 0057, R-928). Takes effect when Accepted after the W1
P3 reviewer pass over ADRs 0065–0067; built in 0.6 on `wp/F6`. The core (D19) freezes at the end of W1; the template,
method-set and phase-assertion slots and the expression *uses* stay `preview` to the end of 0.6 (R-929).
**Author:** design lane (`architect`). **Brief:** `docs/roadmap/brief-architect-W1-P3.md`.
**Refines:** `target-architecture.md` §2.4, §3 F6, §8 (`ModelManifest`, `UnitModel` rows). Departures are marked
**[departure]** with their reason. **Note edits:** `docs/roadmap/W1-P3-note-edits.md`.
**Adopts verbatim** (foundation rulings; this ADR is their authority once Accepted): Q1.R4's zero-flow form and label
value for unit rows (F2 adopted the predicates), Q1.R6 and Q1.A9; Q5.R7's no-read rule and Q5.A8; Q1.R8's zero-holdup
*form grammar* (its mechanics are ADR 0066's); finding A2-b (decided in D9). From Amendment 4 (2026-11-05): Q4.R9,
Q5.R9, Q5.R10, Q2.A12 (b), (c), Q4.A12, Q5.A11, Q5.A12, and the equation sheet `docs/derivations/F6-std-seed.md`
(SQ-F6-2). Findings A4-a (D17) and F6S-a (D11), as the W1 P3 review rules them. From Amendment 5 (2026-11-06): Q4.R13,
Q4.A16, and Q4.R9 as amended.
**Amends** (each additive; every v1 document, legacy digest and identity-bearing module unchanged):
- ADR 0060: D1 (payloads of `unit_model` v2, `semantic_role`, `equipment_class`, discrete coordinates `zero_flow_form`,
  `phase_routing`, `controller_regime`); D12 (per-side `requires` and admission, D5).
- ADR 0062 D7 (unit-owned variable fields and the v2 parameter-id fields, D4); D8 (the v2-compiled fingerprint, D3);
  D9 (energy and signal constructs are read; `construct_unavailable(<construct>, F6)` retires, D10).
- ADR 0062 D9: a `{specification}` signal sink (D10).
- `compile/spec.py` `ProblemSpec`: optional `structure_sources` (Amendment 6, D3); absent on every v1 spec, whose
  `model_version` is computed as before.
- ADR 0002 D2.7: `compiled-problem-structure-v2` for v2-compiled problems only (D3); migration report: no instance
  migrated, no stored digest changes.
- ADR 0012 D4(c)/D12: generalised to v2 units as the `zero_flow_form` discrete coordinate (D7); v1 untouched.
- ADR 0050 D3: a new family is written against `MaterialModel` only (D16); legacy families keep D3.
- ADR 0054: `semantic_role` becomes a registered vocabulary (D15); the v1 schema enum is unchanged.
- ADR 0019 D1 as **Amendment 10**: `check_admission` gains a per-side form; `list_capabilities` returns v2 unit port and
  parameter schemas from the manifest (D5, D2). No new operation. **Part 2** (edit before acceptance, LINE07-SL-18-R
  ruling 1): `run-result.solve_path`, `job_records.SolvePath` and `orchestrator.policies.SolvePath` gain `v2_compiled`,
  appended last: the route of a revision the v2 compiler admits (LINE07-slice D-S5's outcome `compiled`), chosen for a
  solve by `select_solve_route` before `select_route`. Its registered policy is `F6-compiled-v1`, offered by name
  (`"default"` resolves to it). A policy without `F5-phase-contract-v3` and an `energy_check` is refused on it, and
  `F6-compiled-v1` on a v1 route, as `policy_unsupported_on_route`. `solve-path.json`'s values are unchanged: a
  v2-compiled bundle has none, and its `bundle_format` is its route. ADR 0020 D4 (R2.1, R2.3) is amended by pointer
  (the route and its registered policy). Not unchanged: the served MCP tool list and the R4-G3 responses that carry the
  enum or the offered policies, each registered by F8-SL-18d (with the addition removed, equal to its prior pin).

---

## Context

Today a unit is `UnitModel` (`models/__init__.py:369`: `ports`, `declared_equations`, `manifest`, `contribute(wiring,
components)`, `evaluate`); rows are `EquationSpec`s built against an `Algebra` (`compile/spec.py:112`), properties come
from `PropertyBlock`s the unit builds from its own provider, and `MODEL_BUILDERS`/`MODEL_BASES`/`MODEL_SIGNATURES`
(`application/revision_binding.py:1579–1674`) are identity tables. Each family encodes its provider's physics (ADR 0050
D3). `model_version` = `<label>@sha256(structure document v1)`, whose five members are the variable, equation and
parameter ids and the row accumulation (`canonical.py:444–496`); ADR 0002 D2.7 planned a `-v2` document with a
`sources` member for when problems are assembled from manifests. P1/P2 give the registry (ADR 0060), records by SHA
(ADR 0061), `mat-v1` definitions, vids, `ProcessRevision` v2 and lowering (ADR 0062), `MaterialModel.state_point`
(ADR 0063 D7) and the generalised phase contract with discrete coordinates (ADR 0064 D3). A v2 document in the
v1-expressible subset is *lowered* and runs the untouched v1 path; every other v2 document needs this ADR's compiler.

## Decisions

### D1. The `UnitModel` v2 protocol and its types (`src/openflowsheet/units_v2/`)

```python
class UnitModelV2(Protocol):
    model_id: str; version: str                      # = the unit_model descriptor's (id, version)
    def declare(self, binding: UnitBinding) -> UnitDeclaration: ...          # pure; no state, no property call
    def contribute(self, decl: UnitDeclaration, wiring: WiringV2,
                   material: MaterialModel, mode: Literal["steady", "dynamic"]) -> ContributionV2: ...
    # optional, present iff the manifest declares them:
    def evaluate(self, decl, inlets: Mapping[str, Sequence[MaterialState]], material) -> UnitEvaluationV2: ...
    def reseed(self, decl, port: str, opening: OpeningView) -> ReseedValue: ...   # D8, kind `unit_code` only
    def initialize(self, decl, inlets, material) -> Mapping[str, float]: ...       # guesses for owned variables
```

- `UnitBinding` (frozen): instance path (D13), validated parameter values, per port the ordered connection ids and
  their `definition_sha256`, per side the method set (ADR 0063 D5; default one method set), mode.
- `WiringV2` maps each port to its connections' `MaterialLayout` slots (ADR 0062 D8) or energy/signal variable ids; it
  never exposes an id to be parsed.
- `ContributionV2` (frozen): `rows: tuple[RowSpecV2]` (`EquationSpec` plus `kind`, `dimension` and the build-time raw-read
  set, D6), `owned_variables: tuple[(vid, quantity_kind, role)]`, `parameters: tuple[(pid, value)]` in declaration
  order, `state_points: tuple[StatePointRequest]`, `forms: tuple[ZeroFlowFormInstance]`, `blocks` (opaque, D14 only);
  in dynamic mode also `differential_pairs`, `discrete_states`, `event_functionals`, `zero_holdup_forms`, `transfers`
  (types defined by ADR 0066; F6 refuses dynamic mode, D18).
- `UnitEvaluationV2`: outlets as `MaterialState`, energy and work per port, `status`; on any status but `ok` nothing
  else (no partial answer), as v1's `UnitEvaluation`.

v1's `UnitModel`, `Contribution` and `EquationSpec` are untouched; `RowSpecV2` is a new type that the v2 compiler lowers
to `EquationSpec` (`accumulation` widened only through ADR 0066's `state_rate`).

### D2. `ModelManifest` v2 = the `unit_model` v2 payload (`schemas/model-manifest-v2.schema.json`, closed objects)

`manifest_format: "openflowsheet-unit-manifest-v2"`. Identity, title, status and `requires` are the F1 descriptor's
(ADR 0060 D2); the manifest is its `payload`, so `descriptor_sha256` covers it. Name alphabet for ports, sides,
parameters, points, rows, forms and internal variables: `^[a-z][a-z0-9_]*$`.

| Field | Content | Freeze |
| --- | --- | --- |
| `modes` | non-empty subset of `steady`, `dynamic`; `variant_of: <unit id> \| null` (a dynamic variant names its steady model, ADR 0008 X4′) | core |
| `ports` | `[{name, kind: material\|energy\|signal, direction, multiplicity: int ≥ 1 \| "many", side?: <side>, accepts?: [template id…] (material: `mat-v1`, `nTP-v1`), subset_fill: bool, quantity_kind?: (signal)}]` | core; declared maps `preview` |
| `sides` | `[{id, ports: [name…], requires: CNF}]`; every material port in exactly one side; omitted = one side `main` over all material ports | core |
| `parameters` | `[{name, quantity_kind, structural: bool, domain: {min?, max?, values?, integer: bool}, manipulable: bool}]`; every parameter is required in the instance (no defaults, R-924 explicitness); a structural parameter may change the row set and enters the declaration (D3); a manipulable one may be bound by a signal (D10) and is never structural | core |
| `internal_variables` | `[{name, field: x\|xi\|N\|A\|U\|K\|r, quantity_kind, index?: "carried"\|"reaction"\|"holdup_kind"}]` (D4) | core |
| `state_points` | `[{id, side, amounts: {port} \| {rows}, spec: [[quantity, kind], [quantity, kind]] (quantities from {T, P, h, s, v, beta}, kind `molar`, `specific` or `extensive`; `extensive` is the quantity at the point's amounts, e.g. (Ṡ, P), sheet C8), inputs?: [source, source], candidates: "method", outputs: [vocabulary item…], formulation: "procedural"}]`; `inputs[i]` supplies `spec[i]`: `{port: <name>}` (that port's one connection's single-valued slot of the quantity, whose quantity kind must equal the spec entry's) or `{variable: <name>}` (a declared internal variable); omitted = `{port: <amounts port>}` twice. A value that is not a slot (a point output, a parameter, a specification value) reaches a point only through an owned `x` variable and a tie row (Amendment 6). | core; `candidates` assertion `preview` |
| `control_volumes` | `[{id, side, holds: "side_definition", energy: bool, non_material: [{kind: <holdup_kind id>, datum?: {T_ref}}], zero_holdup_form: <form id> \| null}]`: the volumes the `#<cv>` slot (D4) and a `holdup_balance` row name; ADR 0066 builds `HoldupDecl` from it | core |
| `rows` | `[{id, index?: "carried"\|"port"\|"reaction", accumulation: ADR 0008 D3 object (+ `state_rate`, ADR 0066), quantity_kind, dimension, statement}]` | core |
| `zero_flow_forms` | D7 | core |
| `zero_holdup_forms` | D7 (grammar only; built with TX) | core grammar |
| `reactivation` | `{<outlet port>: D8 object}`; `t_seed: {parameter: <name>} \| {specification} \| "first_flowing_inlet"` | core |
| `phase_routing` | `[{point, vapor: <port> \| null, light_to_heavy: [outlet port…], solids: <port> \| null}]` (D9; `light_to_heavy` lists the liquid ports) | core |
| `heat_ports`, `heat_curve` | D11 | core |
| `derivatives` | v1's `DerivativeDeclaration` list | core |
| `initialization` | v1's object | core |
| `execution` | `{class: native\|opaque_block\|external_process\|cosimulation\|cape_open, derivative_method: analytic\|ad\|finite_difference\|unavailable, thread_safety, cost_class}` (D14) | core envelope |
| `stateful` | bool; `true` iff state lives outside `x` (required `true` for `cosimulation`, `false` for `native`) | core |
| `causal_evaluation` | bool: whether `evaluate` exists (traversal and initializers use it) | core |
| `semantic_roles` | non-empty list of `semantic_role` ids, first the default (D15) | core |
| `equipment` | `[{item, class: <equipment_class id>, sizing: [{name, quantity_kind, from: {parameter}\|{variable}\|{derived}}]}]` | `preview` |
| `coverage` | `{parameters: {…}, specifications: [Specification v2…], feed: <named state>}` (a state of the method's bases entry: `liquid`, `vapour`, `two_phase` or `supercritical`, D16): the generated case of D16; required for `status` ≥ `implemented` | core |
| `validity` | v1's object, `phases` as phase-set renderings (ADR 0062 D6) | core |

Validation (typed, at registration; a built-in failing any is a build failure): every row index set resolvable; every
`holdup_balance` row's `holdup.kind` a registered holdup kind (ADR 0066 D3); every point's `side` declared; every
`reactivation` key an outlet material port; every `phase_routing` port an outlet of the point's side; at most one
`variant_of` chain level; every `holdup_balance` row names a declared volume (its `holdup` is `{cv, kind, index}` of a
`control_volumes` entry); volume ids and point ids disjoint; `out_min ≤ out_max` for `std.pid` (D10). E-F6-2 has one
invalid fixture per rule. `inputs` has two entries; a `{port}` source names a material port of the point's side and a
quantity in {T, P, h}; a `{variable}` source names an internal variable with `field: x` and no `index` whose
`quantity_kind` is the spec entry's (T `temperature`, P `pressure`; h and s with `specific`, `molar`, `extensive`:
`specific_enthalpy`, `molar_enthalpy`, `enthalpy_flow`, `specific_entropy`, `molar_entropy`, `entropy_flow`; v and
beta take no `{variable}` source); a point with `amounts: {rows}` declares `inputs`. The compiler checks a `{port}`
slot's kind against the spec entry's and refuses a mismatch `construct_unavailable(state_point_spec:<q>/<k>, F6-WO5)`
(Amendment 6).

### D3. The unit declaration and the v2-compiled fingerprint

`declare(binding)` returns a canonical document (`schemas/unit-declaration.schema.json`): `{declaration_format:
"openflowsheet-unit-declaration-v1", instance, model: [id, version, descriptor_sha256, self_sha256], mode, ports:
[{port, connections: [ids], definition_sha256}], sides: [{side, method_set_sha256}], structural_parameters: {…},
state_points: [{id, spec, candidates rendering, side}], control_volumes: [ids], rows: [row ids], owned_variables:
[vids], parameters: [pids], forms: [form ids], routing: [{point, ports}]}`. Numeric parameter values are **not** in it
(they are pinned inputs, in `constants_sha256`). `declaration_sha256 = document_sha256(declaration)`. Raw-read sets (D6)
are not in the declaration document.

**Structure document v2** (`src/openflowsheet/compile/structure_v2.py`, a new module; `canonical.py` is not edited):
v1's five members with `structure_schema: "compiled-problem-structure-v2"`, plus `sources`: a list of `[role, id,
sha256]` sorted by (role, id) in UTF-8 bytes, with roles `compiler` (id `openflowsheet.units_v2`, sha = ADR 0060 D3's
self-hash over the declared compiler module set, with D3's import-closure completeness check), `configuration` (id
`""`, sha = `document_sha256` of `structure_v2.configuration_document`: v1's rule (`models/revision_flowsheet.py`
`configuration_sha256`: what selects rows or ids, never a pinned value) applied to v2: `revision_id`,
`parent_revision`, `content_hash`, `title`, `description`, `provenance` dropped; each instance parameter reduced to its
`kind`; each specification without `value`, `bounds`, `unit`, `tolerance`, `provenance`, `notes`. A specification's
`tolerance` sets no scale of a v2-compiled problem; it is the verifier's input, identified by the revision's
`content_hash` (Amendment 6)), `data_lock` (id `""`,
the run's `data_lock_sha256`, ADR 0061 D10), `definition` (each connection-definition id, its `definition_sha256`),
`expression` (each expression document id, its SHA, D12), `template` (each flattened instance path, the template
revision's `content_hash`, D13) and `unit` (each instance path, its `declaration_sha256`); plus `differential_map`
when ADR 0066 makes the problem dynamic. `model_version = <label>@sha256(structure document v2)`, with `<label>` =
`FSR2-<configuration_sha256[:12]>` (within ADR 0002's 64-character label pattern). The compiler puts the sorted
`sources` in the `ProblemSpec` (`structure_sources`); the backend and the parametric twin compute `model_version` from
the spec by this formula when they are present, so `compile_problem(spec).metadata.model_version` equals the
compiler's. `ProblemSpec.validate` refuses sources whose label is not `FSR2-<configuration sha[:12]>` or that lack
exactly one `compiler`, `configuration` and `data_lock` source (Amendment 6).

Who uses which: v1 documents and lowered v2 documents compile through the v1 path with structure v1 (ADR 0062 D8; F0
M2 unchanged). Every problem the v2 compiler builds uses v2. **[departure]** ADR 0002 D2.7 sketched "the content
hashes of the contributing manifests *and of the revision*". The revision hash is left out: it carries every pinned
numeric value, which ADR 0002 keeps in `constants_sha256`; with it, `model_version` would move on every parameter edit
and every structure-compatibility rule keyed on `model_version` (warm starts, sparsity reuse) would break. The
revision's structural half comes back as the `configuration` source (W1 P3 review M1): the declarations alone do not
see a specification's target kind or quantity, a stoichiometric coefficient, `phase_order_keys`, or the probe and sink
wiring of energy and signal connections.

Amended (SL-20 F-6): the `configuration` source also drops each instance's and connection's `semantic_role`, `notes`
and `description`, and each `sections` entry's `body` (its namespace and `schema` stay): by ADR 0054 D2's
descriptiveness rule no solver or verifier code reads them, so they select no row or id and leave `model_version`
unmoved (LINE07 DECISION 2026-11-30; FB-04's move registered in `docs/F8_DECISIONS.md` FR2).

### D4. Unit-owned variable and parameter ids (ADR 0062 D7 field table, appended; core)

Owner = the instance path (`uid ("/" uid)*`, D13). Control volumes and state points share one per-unit id namespace
declared in the manifest (`control_volumes` and `state_points`, D2, disjoint; the `#point` slot of the grammar names
either, and `#<cv>` names a `control_volumes` id). Fields (closed; additions by amendment):

| Field | Index | Meaning | Kind |
| --- | --- | --- | --- |
| `Q` | `[<energy port>]` | heat through that port when unconnected (connected: sigma * the connection's `~Q`, D10; no `Q` variable then) | `heat_rate` |
| `W` | `[<energy port>]` | work through that port when unconnected (connected: sigma * the connection's `~W`, D10; no `W` variable then) | `power` |
| `x` | `[<name>]` | an algebraic internal variable | declared |
| `xi` | `[<reaction id>]` | an extent rate | `molar_flow` (or `segment_molar_flow`) |
| `N`, `A` | carried index as connection `n` / `a`, with the `@<sub>` slot exactly as they carry it | material holdup of a control volume (`<U>#<cv>~N[...]`) | the amount / attribute kind |
| `U` | — | energy holdup of a material control volume | `energy` |
| `K` | `[<holdup kind id>]` | non-material holdup (`<U>#<cv>~K[wall_energy]`, Q1.R9) | the kind's |
| `r` | `[<name>]` | a `state_rate` state (ADR 0066) | declared |

Parameter ids of v2-compiled problems use the same grammar with fields `p[<name>]` (unit parameter) and `z[<name>]`
(discrete state held as a pinned input, ADR 0066 D4). A `fixed` specification `S` with a `value` has the parameter
`S~p` (field `p` without an index, owner the specification id; with one index `p` is a unit parameter), its value in
SI by ADR 0016 D5's reader, and the row `S#spec`: target − `S~p` = 0, of the specification's kind, algebraic, origin
`specification#<target form>`; specification rows and parameters follow the units' in `specifications` order. A
`{variable: <vid>}` target is lowered so (`specification_target_unknown`, `quantity_kind_mismatch`,
`specification_conflict` at compile). Until their work orders: role other than `fixed`
`specification_role_unsupported`; `bounds` `construct_unavailable(specification_bounds:<S>, F7)`; `{derived}`
`construct_unavailable(derived:<id>, F6-WO5)`; `{energy}`, `{signal}` `construct_unavailable(<kind>:<c>, F6-WO7)`;
v1's target `construct_unavailable(specification_target:legacy, F6-WO6)`; a unit needing a molecular weight
`specification_unit_unsupported`. `S#xp` and `S~x` are reserved for C3. A specification sink (D10) replaces `S~p`
(Amendment 6). Index rendering: decimal for integers, the name otherwise.
`tests/f2/vid_parse.py` extends its injectivity proof to these fields (E-F2-5's generator, which includes a
two-substream holdup).

### D5. Sides and per-side admission (ADR 0060 D12, additive)

A side is a manifest-declared group of material ports evaluated with one method set (ADR 0063 D5). Admission for a
unit with sides `S1…Sk`: `admit_sides(unit, {side: (method, definition)})` runs ADR 0060 D5 steps 0–3 once per side,
with the unit-level `requires` conjoined to that side's `requires`, and refuses with the first failing side in
manifest order,
`capability_missing(<unit>, <method>, <clause>)` plus `params.side`. A unit without `sides` has one side whose
`requires` is empty, so its verdict is exactly D5's (E-F6-3 proves it over the full matrix). `check_admission`
(Amendment 10) accepts `{unit, sides: {<side>: {method, definition}}}` beside ADR 0060 D11's forms. In 0.6 a revision's
`property_methods.overrides[].side` stays `preview` (ADR 0062 D11): every side of an instance takes the default method
set unless an override is given.

**Amendment (card ofs-line07-prc1-liquid-2, 2026-12-11).** The user's decision: "Amend ADR 0065 D5 so that std.pump,
std.flash and std.decanter refuse composed.pr-c1-v1 at admission with a new catalogued code (the method's liquid cannot
hold its light components); the three triples leave the admitted set (53 -> 50 with the compressor/turbine
de-admission already proposed for the ADR 0065 card); the bases' omission becomes the refusal's documented reason."
The code is `liquid_components_excluded(<unit>, <method>)`. Mechanism: the method declares the restriction in its
payload, `liquid_excludes` (the components its liquid cannot hold; only `composed.pr-c1-v1` carries it: H2, N2, Ar,
CH4, ADR 0026); the unit's need is its D16 coverage feed, `coverage.feed: liquid` (std.pump, std.flash, std.decanter);
`admit()` refuses such a pair in a step 0a after the bindable check, before ADR 0060 D5's step 1, so every side of a
unit with sides is refused the same way.

### D6. State points, raw reads and the no-read rule (Q5.R7, adopted)

A row builder reads a state point through a handle with two accessors per phase slot: `amount_weighted(output)` returns
`n_p · o_p` (both block outputs; at an inactive slot both are `+0.0` with derivative `+0.0`, so any label value leaves
the row and its Jacobian unchanged), and `raw(output)` returns `o_p`. While each row is built, the handle records every
`raw` access as `(point, slot, output)`; the record is the row's **raw-read set** (deterministic, row metadata beside
the declaration: not in the declaration document, D3, nor in the structure document). At every opening, for each active
row and each raw read of a slot that is inactive in the opening signature: if an active zero-flow form (D7) swaps that
row, nothing happens; otherwise the opening is refused `inactive_phase_read(<row>, <phase>)`. Amounts and phase
fractions are always readable (they are amounts). Q5.A8's seam (labels set to 1.0) is the test of this design.

**Dormant points (sheet C4).** A state point whose input amounts are all exactly `+0.0` is dormant: it is not
evaluated; every output is the label `+0.0` with derivative `+0.0` (null in reports, `zero_flow`). An
`amount_weighted` read of it is `+0.0`; a `raw` read must be swapped by a form, else the opening is refused by the rule
above. Point-level outputs (T, P) of a point that is not dormant are readable at any slot.

### D7. Zero-flow forms (Q1.R4 for unit rows) and zero-holdup forms

A form: `{id, trigger: {port: <material port>} | {phase_inactive: {point, slot}}, swap: [row id…], labels: [{row: <new
row id>, field: "h" | "T", label: "first_inlet" | "zero"}]}`. It is **selected exactly when its trigger is exactly
dormant** (every carried amount of every connection on the port `== 0.0` after signed-zero normalisation, ADR 0062 D4;
or the slot inactive). Then the swapped rows leave and the label rows `<field>_out − <field>_label = 0` enter, with
`<field>_label` the `h` (on `mat-v1`) or `T` (on `nTP-v1`) of the unit's first material inlet in the revision's
`connections` order, or `+0.0` for `"zero"` (a unit with no inlet). A label row is never compiled into the declaration
and never moves `model_version` (ADR 0012 D4(c)'s rule). A label may also target a unit-owned ĥ (`std.flash`'s ĥ_D).
**One label per dormant ĥ (sheet C5):** when a connection's ĥ or a unit-owned ĥ loses rank at dormancy, exactly one row
leaves for its label row: the specification row reading the corresponding dormant point if there is one (sheet C3),
reported `not_applicable(zero_flow)` and not tested; else the unit's declared swap row, which must hold at closure
(`zero_flow_conflict(<row>)`). **Carrying it:** F6 registers the F1 `discrete_coordinate` `zero_flow_form` (values
`absent`, `present` per (instance, form); adjacency absent ↔ present); the F5 contract (ADR 0064 D3) treats it as one
more coordinate: screen = dormancy agreement per trial, closure = agreement both ways and ADR 0012 D4(c)'s swapped-row
test (`zero_flow_conflict(<row>)`). **Coverage is generated** (a CI check, E-F6-9; the registry runs no numerics): for
every dormancy pattern of a unit's material ports (all 2^k patterns, k ≤ 6; larger k sampled with a fixed seed) and
every specification set in the unit's `coverage.specifications` (C5 swaps a different row per specification mode), the
unit's Jacobian block with the selected forms must be structurally regular (DM matching) and numerically regular at the
generator's probe state; a failure names `zero_flow_form_missing(<unit>, <row>)` and fails CI. `zero_holdup_forms` use
the same object with `trigger: {holdup: <control volume>}`; F6 validates their grammar, ADR 0066 gives their mechanics
and TX builds the units that use them.

### D8. Reactivation (Q1.R6, adopted)

Per outlet material port, the manifest declares how its `h` is re-seeded at an opening where it flows again after a
label wrote it: `{kind: "copy_inlet", inlet: <port>}` (bitwise the inlet's `h`: splitter, valve), `{kind: "feed_spec"}`
(`Ḣ(T_spec, P, n)/ṁ` from the feed's own point), `{kind: "phase_outlet", point}` (its routed phase's `h` from the
opening flash, D9), `{kind: "unit_code"}` (the unit's `reseed`). A port without an entry falls to Q1.R6 (2): `Ḣ(T_seed,
P, n)/ṁ` from a TP point under the side's method, `T_seed` per `t_seed`. An owned ĥ last written by a label is re-seeded
(`unit_code`) before any point that reads it; the kinds of each `std.*` unit are the sheet's §4.10 table. The opening
runs passes in plan order until a pass seeds nothing; a stream left unseeded fails the opening
`reactivation_seed_unavailable(<connection>)`. An instrumented counter in `MaterialModel.state_point` counts evaluations
with a label input; it must stay 0 (Q1.A9). An owned variable that is a state point's `{variable}` input is re-seeded
at a reactivation from the value its tie row gives at the opening, before the point that reads it (sheet C6;
Amendment 6).

**Amendment (Accepted 2026-12-19, card `ofs-line07-w3-accept` A, W3-WO4).** *Declared tear seeds on the v2-compiled route.* A material
connection of a v2 revision whose `initialization_hint` is a non-empty object is a declared tear: the start sets its
state from the hint before upstream propagation and never overwrites it with its source unit's propagated outlet; a
revision without one starts byte-identically. The hint's keys are the connection's own rendered variable ids (ADR
0062 D7): each carried amount's id (omitted: `+0.0`), `<connection>~T` and `<connection>~P` (both required), read in
SI as instance parameters are. The seed is (n, ĥ, P), ĥ = Ḣ(T, P, n)/ṁ from a TP point under the connection's method
with the method's equilibrium candidates on the problem model's `detached()` sibling (D8's Q1.R6 (2) mechanism:
never compiled, never touching the problem's openings); every amount zero: dormant, ĥ the label `+0.0`, no point.
The tear is a start only: the solve stays one EO block (LINE07 slice D-S2). A hint the seed cannot represent (not a
one-substream `h_mass` material connection without attributes) is `construct_unavailable(initialization_hint:
<connection>, unassigned)`; a key or value it cannot read is `initialization_hint_invalid(<connection>, <key>)`. A
cycle with no declared tear stays `construct_unavailable(initializer:cycle, F6-WO5)`. The hint is part of the
revision's `content_hash` and of the v2 configuration source (D3), so replay reproduces the start. ADR 0070 D1
("a start is method, not problem") governs starts declared in a solve request; the connection hint is the
revision's own labelled guess (ADR 0001 D3.1), read as a start and never as a constraint. A routed drum whose ĥ is
pinned by a derived specification starts at that specification's state: ĥ_D from the XP point at (n_D, X*, P_D) on the
detached sibling, Q from the drum's energy balance. On the lifted path, a terminal `BOUND_BLOCKED` whose blockers are
one slot's amounts at a point the kernel still holds is read as that slot's disappearance when the kernel at the
blocked direction's full step, with that slot's outlet set to zero, drops exactly that slot.
**New catalogue codes** (added): `initialization_hint_invalid`.

### D9. Port routing of phases (A2-b; decided here)

A unit whose outlets take phases of a state point declares `phase_routing`: a `vapor` port or `null`, the liquid
ports from light to heavy (`light_to_heavy`), and optionally a `solids` port. At every **opening** the routing is fixed
for the attempt by Q4.R13 (Amendment 5, SQ-F6-5): the vapour group (VAPOR phases and FLUID phases whose `character` is
`vapour_like`) leaves by `vapor`, or by the first liquid port when `vapor` is null; the liquid group (the other fluid
phases, confined ones included) goes over `light_to_heavy` in mass-density order, ascending, an exact tie by canonical
ordinal, phases beyond the last liquid port by the last port; SOLID phases by `solids`, else by the last port. With two
`split` candidates this is today's routing exactly (equivalence step 1 depends on it); with one fluid phase it is Q4.R9.
Each character is fixed with the routing at the opening, and |q − q*| ≤ 10 τ_char |q*| on any FLUID phase flags
`near_threshold`. The assignment is the F1 discrete coordinate `phase_routing` (value: port → phase-set rendering;
adjacency: one transposition of density-adjacent liquid-group phases, or one fluid phase moved between the groups).
Closure checks the groups and the order at the converged state; a difference closes the attempt
`routing_order_changed(<unit>)` and the controller opens the adjacent assignment (cycle rule as ADR 0005). An adjacent
liquid-group pair with |ln ρ_a − ln ρ_b| ≤ 10 τ_ρ attaches `near_threshold` (Q4.R5's pattern; τ_ρ = τ_char = 1e-6,
Q4.R9, R13).

### D10. Energy and signal constructs; manipulable parameters; steady controllers

ADR 0062 D9's constructs compile in v2: an energy connection's `~Q`/`~W` is one variable, the energy flow
from the `from` unit to the `to` unit (ADR 0062 D9). Each endpoint unit reads sigma * `~Q` in place of its port variable,
in the port's own convention (an inlet port: into the unit, ADR 0001 D4.1; an outlet port: out of it), with sigma = +1
for the `to` end on an inlet port or the `from` end on an outlet port and -1 otherwise; so the `from` unit's D4.1 input
is -`~Q` and the `to` unit's +`~Q` on every connection. An energy port's direction is its sign convention and constrains
no connection (no `port_direction_conflict`). A `{energy: c}` target or probe reads `~Q`. (Amended: card `ofs-line07-spec1` A, signed 2026-12-22; L07-SPEC1
§1.9.) A probe `{probe: target}` adds the signal variable `~s` and the
algebraic row `s − target = 0` (target as a Specification v2 target, a derived quantity through its state point). A
parameter sink makes the parameter `p[name]` a column equal to the signal's `~s` (one variable; the unit's rows read
the signal symbol in place of the pinned value), refused if the parameter is not `manipulable`. A specification sink
`{specification: <id>}` makes that specification's row read the signal's `~s` in place of its pinned value (ADR 0066
D5's time-input target mirrored); a specification bound also by a time input is `parameter_binding_conflict`.

**Steady controller `std.pid`** (ports `pv` signal inlet, `out` signal outlet; parameters `sp`, `out_min`, `out_max`,
`action: direct | reverse` (structural), gains (unused in steady mode)). With integral action it contributes one owned
variable (the `out` connection's `~s`) and one row chosen by the F1 discrete coordinate `controller_regime` ∈
{`tracking`, `saturated_low`, `saturated_high`}: tracking `e = sp − pv = 0` (the row ADR 0066's `state_rate` integral
row reduces to at `ṙ = 0`, so steady and dynamic agree bitwise); saturated `out − out_min = 0` or `out − out_max = 0`.
Adjacency: tracking ↔ each saturated value. Closure and transitions per Q5.R9 (the normal-cone condition σe ∈ N(out); a
saturated regime with the wrong sign opens `tracking` unless visited in the solve, else the other saturated regime;
near-threshold flags; notice `controller_saturated`); out_min ≤ out_max is a D2 validation rule. Steady mode requires
integral action, else `mode_unsupported(steady, proportional_only)`; a P-only law is TX's. Ratio, lead–lag, selector and
split range are TX's seed (**[departure]**: note §2.4.11 lists them with `std.pid`; F6's exit needs only the PI loop,
and their dynamic semantics are TX's).

### D11. Heat intervals, heat curves and `heat_direction`

`heat_ports: [{port, side, from: "inlet" | <point>, to: "outlet" | <point>}]`: the temperature interval of the process
side exchanging heat through that energy port is [min, max] of the derived T at `from` and `to`. The verifier check
`heat_direction` (judged, outside the residual): for a heat connection from A to B, `max T_A ≥ min T_B − τ_hd`, with
the direction from the sign of the connection's Q, `not_applicable(no_heat_flow)` for |Q| ≤ τ_Q and
`not_applicable(zero_flow)` for a dormant side; τ_hd the policy's `temperature` tolerance (Q5.R10). `heat_curve: {port,
side, points: int ≥ 2}`: a post-solve projection (rule C5; never in identity) of (T, cumulative Q) at `points` PH points
evenly spaced in `h` between `from` and `to` at the side's outlet P, computed through `MaterialModel`; X14 reads it.

**Stream points (finding F6S-a).** The verifier check `stream_point`: for every flowing material connection, its PH
point under the producer side's method is evaluated (sheet C7; ADR 0063 D8), and a refusal fails the check
`stream_point_refused(<connection>)`. Such a run is never `VERIFIED`.

### D12. Expression documents (`schemas/expression.schema.json`; `src/openflowsheet/expressions/`)

```
document := {expression_format: "openflowsheet-expression-v1", quantity_kind, body: expr}
expr := {c: <finite float>}                                   # constant, ADR 0002 canonical float
      | {v: <field>[index]}  | {p: <parameter name>}           # unit-local variable / parameter
      | {q: <vocabulary item>, at: <point>, phase?: <rendering>, weighted?: true}   # state-point output (D6 accessor)
      | {op: "add"|"mul", args: [expr, expr, …]}               # n-ary, evaluated left to right as written
      | {op: "sub"|"div"|"pow", args: [expr, expr]} | {op: "neg"|"exp"|"log"|"sqrt", args: [expr]}
      | {regime: <discrete coordinate id>, cases: {<value>: expr}}   # piecewise only through declared regimes (E01 D3)
```

No reordering, folding or simplification in canonical form: the document's SHA (`document_sha256`) pins the
floating-point evaluation order. Validation infers each node's quantity kind and dimension (ADR 0001 D1.2 exponent
vectors; `exp`/`log` arguments dimensionless; `add`/`sub` operands equal) and refuses `expression_dimension_mismatch`
and, for ADR 0001 D1.3's two undefined temperature operations, `expression_kind_mismatch` (L07-SPEC1 §6.4).
The compiler maps the AST onto the same `Algebra` that `EquationSpec.build` receives; a domain violation at evaluation
raises `DomainError` (an invalid trial, as today). The verifier re-evaluates every expression with its own evaluator
(`expressions/evaluate.py`, plain Python floats, no import of the compiler). Expression documents enter `content_hash`
where the revision holds them and the structure-v2 `sources`. **Uses** (declarative user units as `unit_model`
descriptors whose rows are expressions, controller laws, the `expression` kinetics kind, TX events and inputs, recipe
conditions, report quantities) are `preview` to the end of 0.6; Python units stay admitted under the `install` right.

### D13. Templates and flattening (`preview` to the end of 0.6)

An instance may carry `template: {revision: <content_hash>, ports: {<exposed>: "<inner instance>.<port>"},
parameters: {<exposed>: "<inner instance>.<parameter>"}}` (ADR 0062 D11's `template` slot). At bind time the template
revision (from the project store; absent: `template_unavailable(<hash>)`) is flattened: each inner instance and
connection id becomes `<outer id>/<inner id>`, recursively (depth ≤ 8, a repeated hash on the path refuses
`template_cycle(<hash>)`); exposed ports are replaced by the inner endpoints; inner specifications are kept with
prefixed targets; exposed parameters override the inner values. Ids therefore depend only on instance ids, never on
array order. The flattened revision is derived, never stored; each flattened instance's template hash enters `sources`.

### D14. Execution classes: external, co-simulated and CAPE-OPEN seams

`native` units contribute rows. `opaque_block` units (ADR 0033/0034's in-process external models) contribute one
`PropertyBlock`-shaped unit block with a declared Jacobian pattern and `derivative_method`; `finite_difference` and
`unavailable` carry ADR 0034's limitations. `external_process` keeps ADR 0034 D6 (R3). `cosimulation` (R-923) requires
`stateful: true` and `modes: [dynamic]`; it is refused `mode_unsupported(steady)` in steady runs and
`construct_unavailable(cosimulation, TX)` until TX. `cape_open` is refused `construct_unavailable(cape_open, X15)` until
X15, and its descriptor declares `platforms: ["windows-x86_64"]`. No class but `native` is admitted by D16's matrix.

### D15. Semantic roles and equipment classes

`semantic_role` (F1 kind; payload `{description}`; built-in only, core): the v1 enum's fourteen values (ADR 0054) plus
`utility`, `controller`, `shaft`, `relief_device` (ADR 0062 D11). An instance's role must be in its unit's
`semantic_roles` or be `other` (`semantic_role_mismatch(<instance>)`); roles stay descriptive (ADR 0054 D2): no solver
or verifier code reads them. `equipment_class` (F1 kind, `preview`, shared with X12, X16, X23): payload `{parent: <id> |
null, sizing_quantities: [{name, quantity_kind}]}`; F6 seeds one class per `std.*` unit (`vessel.drum`, `exchanger.duty`,
`valve.control`, `pump.centrifugal`, `compressor.centrifugal`, `turbine.expander`, `mixer.junction`, `splitter.tee`)
and leaves the taxonomy's growth to X12. Identity follows use (note §2.4.10).

V03.A31 is restated (SL-20): (a) under `src/openflowsheet/` the text `semantic_role` occurs only in
`revision_v2/lower.py` inside `_unclassified` (F2-R1); in `units_v2/admission.py`, whose one read of an instance's role
is `role_refusal`'s test `role == OTHER_ROLE or role in manifest["semantic_roles"]`, returning
`semantic_role_mismatch(<instance>)` or `None`; in `units_v2/binding.py`, one call of `role_refusal` in `admit`; and as
a declared name never read from an instance (the manifest member `semantic_roles` in `units_v2/manifest.py` and
`std/*.py`, the F1 kind in `registry/descriptor.py` and `units_v2/manifest.py`). No file under `compile/`, `numerics/`,
`phase/`, `material/`, `orchestrator/`, `verify/` or `run/` contains it. (b) unchanged. (c) FB-04 with every role set
to `other`: `v2_admission` is `compiled`, and the run's `artifact_r0_sha256` and every `state_sha256` equal the
original's (and `model_version` once F-6 is decided that way). (Ruling 1, `docs/reviews/F6F8-slice-review.md`.)

### D16. The `std.*` seed, its equations, and the coverage matrix

**Seed** (`src/openflowsheet/std/`): `std.feed`, `std.sink`, `std.mixer`, `std.splitter`, `std.heater`, `std.valve`,
`std.flash` (inlet multiplicity `many`; fixed-P with duty, the TP and PH modes of the legacy flashes being
specifications), `std.pump` (structural parameter `work_model: isentropic | incompressible`, matching `thermal.pump` and
`syn001.liquid_pump`), `std.compressor`, `std.turbine` (isentropic reference = a PS state point at `(n, Ṡ_in, P_out)`
(sheet C8) with candidates = the method's, no declared phase, ADR 0064 D4), and `std.pid` (D10). Every module imports
only `openflowsheet.units_v2`, `openflowsheet.material`, `openflowsheet.expressions` and the standard library (E-F6-1).
**Equations source.** Design-approved now: the T-form rows of the legacy units they replace (SYN-001 units design §4,
ADR 0051's thermal rows, ADR 0012 D12's forms) and Q1.R1–R6 for the `h_mass` coordinate. Approved:
`docs/derivations/F6-std-seed.md` (rows, forms, reactivation, `t_seed`, C1–C8); `std.pump`'s `incompressible` is V̇ΔP/η
in both coordinates. The sheet method `test.syn001-elemental` (sheet §2) is a test-only composition registered only in
test registries.

**Coverage matrix** (`scripts/coverage_matrix.py --check`, one summary line, log in a file). Axes: every registered
v2 `unit_model` with `execution.class: native` × every `property_method` × the definition templates the unit accepts
(`nTP-v1` and a generated `mat-v1` with one `mixed` substream and the revision's coordinate). The verdict of each triple
comes from D5. *Admitted:* the generator builds feed(s) → unit → sink(s) from the method's entry in
`benchmarks/f6/coverage-bases.yaml` (component set and named feed states `liquid`, `vapour`, `two_phase`,
`supercritical`, each a T, P, z inside the method's domain) and the manifest's `coverage` block, whose `feed` names one
state; the case must reach `VERIFIED`. *Refused:* the refusal must be typed with a catalogued code. CI fails on an
admitted triple without a bases entry, whose entry lacks the named state (a CI failure, not a refusal), or not
`VERIFIED`, and on an untyped refusal; so a new method or unit enters
automatically and fails until it is covered. Legacy units are outside the generated cases (their admission set is ADR
0060 E-F1-1's; their corpus is F0's).

**Sheet notes (Amendment 6; no registered number moves).** §4.8: the isentropic machines own `x[isen_s]`
(`entropy_flow`) with row `tie_isen_s`: x[isen_s] − Ṡ(in) = 0, and `isen` takes `inputs: [{variable: isen_s}, {port:
outlet}]`; C8 unchanged. §4.1: D2 parameters are scalar, so `n_spec` is not a feed parameter: the feed's amounts are
fixed by `fixed` `{variable}` specifications on its outlet's `n` slots, whose rows are FEED-n:<c> verbatim (C1); the
T-form point `feed` takes `inputs: [{variable: feed_t}, {port: outlet}]` with row `tie_feed_t`: x[feed_t] − p[t_spec]
= 0.

### D17. Legacy freeze, v1 adapter, equivalence and retirement (R-929)

**Byte freeze** as the note (S1; F0 M9). **v1 adapter** (`units_v2/adapter_v1.py`): wraps a legacy unit for a
v2-compiled revision that mixes it with v2 units: `declare` from its v1 manifest and signature (one side, `nTP-v1`
ports, no state points, its ADR 0012 D12 forms as D7 forms), `contribute` delegating to v1 `contribute` with today's ids
(ADR 0062 D7 keeps them on `nTP-v1`). **[departure]** Admitted only for legacy units with no phase-selecting point (no
lifted split, no T05b regime; the generated table `legacy_adaptable.json` reads T05b's signature-unit registry); others
are refused `legacy_unit_not_adaptable(<model>)` with the remedy "use the `std.*` counterpart or keep the revision
v1-expressible". Reason: carrying T05b's kernel-driven split regimes into the generalised controller is a second phase
contract inside the first; nothing in the corpus needs it.

**Equivalence** (M2), exactly the note's relation and Π (§2.4 migration proof), in two steps: step 1, `std.*` on a `T`
flowsheet (`nTP-v1`, native convention, the legacy provider through its delegating composed method) against the legacy
units on every corpus case whose units the seed covers, on the Wilson, IAPWS-95 and CoolProp bases; the `syn001` leg is
`equivalence_pending(syn001)` until a delegating SYN-001 composition exists (A4-a: `composed.syn001-v1` is a later
additive ADR 0063 amendment, needing a specifier mapping of SYN-001's `lnK` onto `lnphi`, in the package that retires
`syn001`; until then F6S.A1–A11 on the sheet method are the analytic evidence for the `std.*` rows on SYN-001's
potentials); step 2,
`std.*` on `T` against `std.*` on `h_mass` with `ELEMENTAL-ref-v1` at every non-degenerate corpus state. The legacy →
`std.*` correspondence for the harness is a committed table `benchmarks/f6/equivalence-map.yaml` (model id → std unit,
parameter map, specification map); it is not a user tool (U4). A case with a unit outside the seed is reported
`equivalence_pending(<family>)`.

**Retirement.** `scripts/f6_parity.py --check` writes `benchmarks/f6/parity.json`: per legacy family, parity iff every
unit of the family has a map entry and passes step 1 on all its corpus cases and its matrix triples. A family at parity
is closed: a closed family is refused in **v2-compiled** revisions (`legacy_family_closed(<family>, <std model>)`);
lowered revisions are v1 runs and unaffected (ADR 0062 D8), and v1 revisions are unaffected forever. Expected in 0.6:
`thermal` reaches parity; `syn001` and `c1` do not (column, cascade, reactors, exchanger, separator are outside the
seed).

### D18. Modes

F6 builds steady variants. `mode: dynamic` is refused `mode_unsupported(dynamic)` until TX; dynamic variants are
separate manifests (`variant_of`) sharing kernels with the steady ones (ADR 0008 X4′).

### D19. Core at the end of W1, and preview

**Core (frozen):** D1's protocol and type field sets; D2's fields marked core; D3's declaration document and structure
v2 (members, roles, ordering); D4's fields; D5's per-side admission; D6's accessors and the opening rule; D7's form
grammar, selection rule, label values and the `zero_flow_form` coordinate; D8's kinds; D9's routing rule and coordinate;
D10's endpoint semantics, `std.pid`'s steady rows and `controller_regime`; D11's interval rule and `stream_point` check;
D12's document format and node set (additions by amendment); D14's class envelope; D15's role vocabulary; D16's matrix
rule; D17's freeze, adapter limit and retirement rule. **Registered at 0.7.0** (L07-SPEC1 §3;
card `ofs-line07-spec1` A, signed 2026-12-22; the byte-level schema freeze is the 0.9 rehearsal's, pre-1.0 policy): templates as D13
(confirmed when F6-WO8 passes; else they join the preview list); per-instance method overrides `{instance, method_set:
<method id>}`. **Preview into 0.8:** per-side method overrides, the MethodSet object form, phase assertions in
`candidates`, declared port maps, expression *uses*, `equipment` and `equipment_class`, sizing and costing hooks; each
refused typed (L07-SPEC1 §3.3). *(Note, card `ofs-08-x11-rest` A, 2026-12-30: not in 0.8 and without a line yet, roadmap "Later, no line yet"; events and outputs of a run in time take expressions since 0.8.)*

## Alternatives rejected

- *Extending v1 `UnitModel`/`Contribution` with optional fields.* `Contribution` instances feed identity-bearing v1
  paths; any default-valued field risks a changed `asdict` digest (the ADR 0062 `PropertyCapabilities` lesson), and the
  v1 contract has no state points, sides or forms to hang them on.
- *Inferring raw reads from the CasADi graph.* The graph cannot tell `n_p·o_p` from `o_p` once multiplied by other
  terms, so the no-read rule would be heuristic; the accessor record is exact and costs nothing at evaluation.
- *Zero-flow forms as a per-call switch inside the residual.* A switch makes the function depend on a threshold of `x`
  without a recorded decision; ADR 0012 D12 chose attempt-level coordinates for the same reason.
- *Routing by `character` alone for every FLUID point.* It would split two liquid-like phases by an identification
  parameter that does not separate them. D9 (ii) uses `character` only to pick the phases for `vapor` and orders the
  rest by density (W1 P3 review M4; SQ-F6-5).
- *A family per provider; refactoring legacy families in place; a built-in two-phase assumption; code-only user
  models* — the note's rejections, unchanged.

## Migration proof

F0 PASS on every work order (no frozen module edited; `canonical.py`, `models/__init__.py` and `compile/spec.py`
untouched; v1 and lowered runs keep structure v1, so M2 cannot move). Equivalence steps 1 and 2 (E-F6-5, E-F6-6) are
the numerical proof that `std.*` describes the same processes. The ADR 0002 D7 migration report: no instance migrated;
structure v2 applies only to problems no released artifact contains.

## Exit tests (F0 PASS implied on each)

- **E-F6-1** Architecture: an AST scan finds no import of `openflowsheet.thermo.<provider>`, `openflowsheet.models` or
  `application.revision_binding` from `openflowsheet.std` or `openflowsheet.units_v2` (except `adapter_v1.py`).
- **E-F6-2** Every `std.*` manifest validates; one invalid fixture per D2 validation rule, each refused with its code,
  and one invalid fixture per `inputs` rule of D2 (Amendment 6).
- **E-F6-3** Per-side admission: over the full `admission_matrix`, every single-side verdict equals ADR 0060 D5's
  bitwise (same list); a two-side probe is admitted per side and refused naming the failing side.
- **E-F6-4** Coverage matrix complete; mutation controls: deleting one bases entry, or making one refusal untyped,
  fails the check.
- **E-F6-5** Equivalence step 1 on every covered corpus case (CoolProp leg on a machine with the extra); the
  `equivalence_pending` list is printed and committed; the `syn001` leg prints `equivalence_pending(syn001)` (A4-a).
- **E-F6-6** Equivalence step 2 at every non-degenerate corpus state.
- **E-F6-7** Q1.A9 (a)–(c) with the mutation control.
- **E-F6-8** Q5.A8 with the mutation control.
- **E-F6-9** Zero-flow coverage **[gen]**: every `std.*` unit, every dormancy pattern of its material ports × every
  specification set in its `coverage.specifications`: forms selected exactly; the block regular after the swap;
  dormant `h` bitwise its Q1.R4 label; label-input counter 0; the generated forms, reactivation kinds and `t_seed`
  reproduce the sheet's §4.10 table.
- **E-F6-10** Routing: (a) split points route bitwise as legacy (inside E-F6-5); (b) a `single`-method decanter probe
  with a heavy-oil/water density inversion between two specifications routes by density, the inversion restarting by
  adjacency with `routing_order_changed`; (c) a single FLUID phase follows D9 (iii) (Q4.A12); (d) an adjacent pair
  within 10 τ_ρ flags `near_threshold` (Q4.A12); (e) `cubic.pr-v1` water/n-hexane at 300 K and 5 bar in `std.flash`
  (two liquid-like FLUID phases, no vapour): the hexane-rich liquid goes to `liquid`, not `vapor` (regression for the
  W1 P3 review's M4); (f) a two-port liquid–liquid decanter on a `split` method (`vapor: null`) sends the lighter liquid
  to its light port and the heavier to its heavy port; (g) the routing vectors of Q4.A16, the `vapor: null` VLLE case
  (4) included.
- **E-F6-11** Templates: a two-level template flattens to stable ids (permuting inner arrays or re-flattening changes no
  id; renaming the outer instance changes only prefixes); a cycle is refused `template_cycle`.
- **E-F6-12** Expressions: round trip and SHA stability under key order; dimension refusals; a compiled expression row
  equals the hand-written row bitwise in value and Jacobian at 100 generated states; the verifier's evaluator agrees
  within 1e-14 relative; `log` of a negative is an invalid trial.
- **E-F6-13** `mode_unsupported(dynamic)`; `cosimulation` and `cape_open` refused typed.
- **E-F6-14** Steady PI (Q5.A11): a heater's duty specification driven by `std.pid` through a specification sink
  (D10) on the outlet T solves as a design specification (`VERIFIED`,
  outlet T = sp within the certificate tolerance); with sp out of reach the attempt sequence is tracking →
  `saturated_high`, `out = out_max`, `VERIFIED`, the regime sequence recorded.
- **E-F6-15** Scaling (N9): `std` flash-stage column template, 10 components, stages {10, 20, 40, 70, 100}, median of 3:
  log–log slope ≤ 1.3 for compile time and for time per Newton iteration; the 1e4-variable rate-based probe (50 stages,
  10 components, 3 points per stage) records absolute times (R1).
- **E-F6-16** The FB-04 turbine on `std.turbine`, `composed.iapws95-v1`, `mat-v1` `h_mass`, `ELEMENTAL-ref-v1`, wet
  outlet, no declared phase: `VERIFIED`; outlet β and `h` within the registered tolerance of E-F5-6's reference.
  Q2.A12 (b), (c).
- **E-F6-17** Structure v2: `model_version` moves on a change of a declaration, definition SHA, expression, data lock or
  compiler self-hash, and not on a numeric parameter value (which moves `constants_sha256`); it moves on a
  specification's target kind and on a stoichiometric coefficient, and not on a specification value (the
  `configuration` source, D3). `compile_problem(spec)`'s and the parametric twin's `model_version` equal the
  compiler's; neither `model_version` nor `constants_sha256` moves on a specification's `tolerance`, or on its `unit`
  with the value re-expressed to the same SI double; `constants_sha256` moves on its value (Amendment 6).
- **E-F6-18** Constructs: a condenser–reboiler probe joined by `heat-v1` closes energy within τ_E; `heat_direction`
  passes on it and fails on a reversed fixture (Q5.A12); a probe and a parameter sink compile; no
  `construct_unavailable(…, F6)` remains for them.
- **E-F6-19** R19 measurement: over every `VERIFIED` `h_mass` run of E-F6-4 and E-F6-6, the log gives min, median and
  max of ĉ_p,eff = 1/(dT/dh) at flowing one-phase points and each run's energy-check margin.
- **E-F6-20** Retirement: with `parity.json` forced closed for a test family, a v2 revision using it is refused
  `legacy_family_closed`; the same unit in a v1 revision runs unchanged.
- **E-F6-21** v1 adapter: a legacy source unit with no phase-selecting point, on a basis ADR 0063 composes and of a
  family not closed in 0.6 (the candidate: a `c1` source on `composed.pr-c1-v1`; if none exists, a test-only
  legacy-shaped unit registered on that basis), feeding `std.heater` runs; adapted rows equal the v1 rows bitwise at
  the same `x`; a legacy flash in a mixed revision is refused `legacy_unit_not_adaptable`.
- **E-F6-22** `stream_point`: a probe whose outlet ĥ lies outside the method's domain fails the check
  `stream_point_refused(<connection>)`, and the run is not `VERIFIED`.

## New catalogue codes (ADR 0058 C3)

`mode_unsupported`, `inactive_phase_read`, `reactivation_seed_unavailable`, `zero_flow_form_missing`,
`routing_order_changed` (notice), `semantic_role_mismatch`, `legacy_family_closed`, `legacy_unit_not_adaptable`,
`template_unavailable`, `template_cycle`, `template_port_unknown`, `expression_invalid`,
`expression_dimension_mismatch`, `expression_kind_mismatch` (ADR 0001 D1.3's `temperature + temperature` and
`temperature_difference - temperature` in an expression; L07-SPEC1 §6), `controller_saturated` (notice), `equivalence_pending` (notice),
`stream_point_refused`, `dynamic_variant_ambiguous` (reserved for TX); check ids `heat_direction`, `stream_point`;
`initialization_hint_invalid` (added 2026-12-19, card `ofs-line07-w3-accept` A, W3-WO4).

## Work orders (`wp/F6`, 0.6; WO1–WO3 may start once F1-WO2 and F2-WO3 are on `main`; WO4 on needs F4-WO4 and F5's contract)

(Line note, 2026-11-29, LINE07 slice, the user's adoption of the Codex review row 1, `docs/LINE07_DECISIONS.md`.) WO4 is built as **S1** (`units_v2/{binding,compile,points,forms}.py`, `compile/structure_v2.py`, the `zero_flow_form` coordinate with `present` refused; E-F6-17, E-F6-8), **S3** (with WO5: the v2-compiled run route, its certificate, the `stream_point` check; E-F6-16, E-F6-22) and **W4b** (swaps, labels, routing, reactivation, the sheet method, `phase_routing`; E-F6-9, E-F6-10 (b to d, f, g)). WO5 as **S2** (`std.feed`, `std.sink`, `std.turbine` on `h_mass`; the `composed.iapws95-v1` bases entry) and **W5b** (the rest of the seed and the T-form variants; E-F6-4, -7, -9, -10 (e), -13; F6S.A1 to A9, A11). S1 needs F4-WO4a and F5-S2a, not all of F4-WO4 and F5-WO3.

| # | WO | Content and files | Acceptance | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **F6-WO1** Types, manifest, ids | `units_v2/{__init__,types,manifest}.py`; `schemas/{model-manifest-v2,unit-declaration}.schema.json`; vid fields in `material/vid.py`, `tests/f2/vid_parse.py`; F1 payload schemas for `unit_model` v2, `semantic_role` (+ built-ins), `equipment_class` | E-F6-2 (schema part), E-F2-5 extended | no | Opus (types); Sonnet (schema fixtures) |
| 2 | **F6-WO2** Sides and matrix skeleton | `units_v2/admission.py`; `scripts/coverage_matrix.py` (verdict table only); Amendment 10 request form | E-F6-3 | no | Opus |
| 3 | **F6-WO3** Expressions | `expressions/{grammar,canonical,compile,evaluate}.py`; `schemas/expression.schema.json` | E-F6-12 | no | Opus |
| 4 | **F6-WO4** v2 compiler and phase machinery | `units_v2/{binding,compile,forms,routing,reactivation}.py`; `compile/structure_v2.py`; registration of `zero_flow_form`, `phase_routing`, `controller_regime`; test-only probe units; `tests/f6/sheet_method.py` (the test-only `test.syn001-elemental`, sheet §2); the `stream_point` check | E-F6-17, E-F6-8, E-F6-9 (probes), E-F6-10 (b–d, f, g), E-F6-22 | no | Opus |
| 5 | **F6-WO5** `std.*` seed | `std/*.py`; `benchmarks/f6/coverage-bases.yaml`; matrix cases; `h_mass` forms per the sheet | E-F6-4, -7, -9, -10 (e), -13, -16; F6S.A1–A11 (A10 is E-F6-16) | no | Opus |
| 6 | **F6-WO6** Equivalence, retirement, adapter | `benchmarks/f6/equivalence-map.yaml`; `scripts/{f6_equivalence,f6_parity}.py`; `units_v2/adapter_v1.py`, `legacy_adaptable.json` generator | E-F6-5, -6, -20, -21 | no | Opus |
| 7 | **F6-WO7** Constructs and controller | energy/signal compile path with the specification sink; `std/pid.py`; heat intervals, curves, `heat_direction` in the verifier | E-F6-14, -18; Q5.A11, Q5.A12 | no | Opus |
| 8 | **F6-WO8** Templates and scale | `units_v2/templates.py`; `scripts/f6_scaling.py` | E-F6-11, -15 | no | Opus |
| 9 | **F6-WO9** Close-out | E-F6-1 test; catalogue entries; R19 log; evidence manifest; full gate; CI both legs | E-F6-1, -19, all | no | Sonnet |

**Unblocks.** WO1–WO4: X10 gaps, X08, X09, X13, X19 (`std.*` work on the framework). WO5–WO6: X10 gaps' matrix, the
`thermal` retirement. WO7: TX controllers (dynamic `std.pid`), X12 utilities (energy connections), X14 (heat curves and
intervals). WO8: X22 (templates, rate stages), X24 superstructure blocks. D14's seams: X15 (CAPE-OPEN), TX
(co-simulation). F7 needs WO1–WO4 (manifest rows, structure v2, `differential_map` slot).

## Risks and open questions (each with a default)

1. **SQ-F6-2 delays the `h_mass` seed.** *Resolved* (the sheet, `docs/derivations/F6-std-seed.md`).
2. **R1 scale** (fact: E-F6-15). *Default:* keep D02; a slope > 1.3 or unusable absolute time is an architect question
   recorded as an ADR on the expression layer (note R1).
3. **The adapter limit** (preference: Frank). Mixed revisions with legacy flashes or columns are refused. *Default:* as
   D17; lifting it is a later ADR if a user needs it before `syn001` reaches parity.
4. **Compiler self-hash in `model_version`** (preference). Every compiler edit re-registers the v2 corpus, as legacy
   module edits would. *Default:* keep it; an inert refactor is still proved by `state_sha256` and certificates.
5. **c_ref, ΔT_ref** (fact: E-F6-19). *Default:* keep 2.0e3 J/(kg K) and 100 K; propose an ADR-F4 amendment if the median
   ĉ_p,eff lies outside [c_ref/10, 10 c_ref] or any run's energy-check margin is below 10×.
6. **Coverage bases for CoolProp's 118 fluids** (fact). *Default:* one bases entry per method id (a representative fluid
   set), not per fluid; per-fluid coverage stays with ADR 0063's tests.

## Specifier questions (batched for the round after P3; defaults let work proceed)

- **SQ-F6-1** *Ruled (Amendment 4): Q4.R9.* (A2-b residue) Routing of exactly one active FLUID phase, and τ_ρ.
  *Default:* D9 (iii) by `character` (O-11's rule, which then gains a numerical consequence: Frank should know when
  answering O-11); τ_ρ = 1e-6 relative.
- **SQ-F6-2** *Ruled (the sheet, `docs/derivations/F6-std-seed.md`).* The `std.*` equation sheet: per unit, the `h_mass`
  row set (division-free, Q1.R2), its zero-flow forms, reactivation kinds and `t_seed`. *Default:* the mechanical
  restatement `Ḣ_S = ṁ_S h_S` of the approved T-form rows; a form for every row whose `h` coefficient is the `ṁ` of a
  port that can be dormant; Q1.R6's three examples as kinds.
- **SQ-F6-3** *Ruled (Amendment 4): Q5.R9.* Steady saturation closure (D10): the sign condition and the adjacency.
  *Default:* as D10.
- **SQ-F6-4** *Ruled (Amendment 4): Q5.R10.* `heat_direction`'s tolerance τ_hd and whether an equal-temperature contact
  passes. *Default:* the exchanger temperature-cross check's tolerance; equality passes.
- **SQ-F6-5** *Ruled (Amendment 5): Q4.R13; default changed for `vapor: null`* (the vapour group takes the first liquid
  port, as (i) does for VAPOR; the default's 'all by density' sent the light liquid of a VLLE feed to the heavy port).

## W1 P3 review applied (`docs/reviews/W1-P3-review.md`, 2026-11-06)

Status stays Proposed. S7 (retirement scope) follows the orchestrator's decision on the reviewer's default; M4's
two-or-more-FLUID case is SQ-F6-5.

| Finding | Edit |
| --- | --- |
| 0065-4 | Header: Q4.R9, Q5.R9, Q5.R10, Q2.A12 (b), (c), Q4.A12, Q5.A11, Q5.A12 and the sheet adopted; Amends: ADR 0062 D9 `{specification}` sink; risk 1 resolved; SQ-F6-1…4 ruled. |
| M1 | D3: `sources` role `configuration`; label `FSR2-<configuration_sha256[:12]>`; departure text; E-F6-17 two cases. |
| M2 | D2: `control_volumes` row and validation (declared volume; ids disjoint from points); D3 declaration member; D4 `#<cv>`. |
| M3 | D10: `{specification: <id>}` signal sink, `parameter_binding_conflict`; E-F6-14 uses it; F6-WO7. |
| M4 | D2 `phase_routing.vapor`; D9 rules (i), (ii) rewritten; E-F6-10 (e), (f); SQ-F6-5 added. |
| M5, A4-a | D17 step 1: `syn001` leg `equivalence_pending(syn001)`; E-F6-5; E-F6-21 rebased. |
| S3 | D2 `coverage.feed` a named state; D16 bases entries carry named states. |
| S4 | D2 `state_points.spec` kind `extensive`; D16 `(n, Ṡ_in, P_out)` (C8). |
| S6 | D4: `N`, `A` carry `@<sub>`; E-F2-5 two-substream holdup. |
| S7 | D17: closure applies to v2-compiled revisions; lowered revisions are v1 runs. |
| S9 | D7 and E-F6-9: dormancy patterns × `coverage.specifications`. |
| S10 | D10: steady mode requires integral action, `mode_unsupported(steady, proportional_only)`. |
| S8 | F6-WO4 (`tests/f6/sheet_method.py`, `stream_point`), F6-WO5 (F6S.A1–A11), F6-WO7 (sink, Q5.A11, Q5.A12). |
| N1 | D3 and D6: raw-read sets are not in the declaration document. |
| 0065-1 | D9 (iii) and near-threshold sentence per Q4.R9; E-F6-10 (c), (d) cite Q4.A12. |
| 0065-2 | D10 closure per Q5.R9; D2 validation `out_min ≤ out_max`; E-F6-14 cites Q5.A11. |
| 0065-3 | D11 `heat_direction` per Q5.R10; E-F6-18 cites Q5.A12. |
| B-1, B-2, B-3 | D6 dormant points (C4); D7 unit-owned ĥ labels and C5; D8 owned-ĥ re-seeding, kinds per sheet §4.10. |
| B-4 | D16: the sheet approved; `incompressible` V̇ΔP/η; `test.syn001-elemental` test-only. |
| B-5 | F6-WO5 acceptance F6S.A1–A11; E-F6-9 checks the sheet's §4.10 table. |
| F6S-a | D11 `stream_point` check; E-F6-22; codes `stream_point_refused`, `dynamic_variant_ambiguous` (TX). |
| Amendment 5 (2026-11-06) | 0065-5 (D9 rules), 0065-6 (E-F6-10 (g), F6-WO4 acceptance), 0065-7 (header; SQ-F6-5 ruled). |
| Amendment 6 (2026-11-30) | 6-1 (D2 `inputs`), 6-2 (D3 configuration rule; sources in the spec), 6-3 (D4 specification value and row), 6-4 (D8), 6-5 (D16 sheet notes), 6-6 (E-F6-2, E-F6-17); ruling note `docs/derivations/F6-S1-rulings.md`. |
| Amendment 7 (2026-12-12) | 7-1 to 7-12 (D7, D8, D9, D6, D2, D16, E-F6-7, header Amends), D1 carried index, R2 (D16), X08-F3 (D16), sheet S-1 to S-3; card `ofs-line07-x08-adr-amend` A; sources in `docs/derivations/F6-X08-*-rulings.md`, `F5-WO2b-design.md`. |

Not applied: none of the edits for this ADR. Two readings: in D11, 0065-3's replacement keeps the inequality
`max T_A ≥ min T_B − τ_hd` and replaces only its tolerance clause; in D16, the sentence "F6-WO5 builds the T-form
variants first; the `h_mass` forms wait for the sheet" is dropped with B-4, since the sheet is approved.

## Amendment 6 (2026-11-30)

Design lane (`architect`), ruling note `docs/derivations/F6-S1-rulings.md` §5 (R1 to R4 of the F6-S1 build questions).
Edits 6-1 to 6-6 are applied in place (header Amends list, D2, D3, D4, D8, D16, E-F6-2, E-F6-17) and listed in the
review table above. Status stays Proposed.

## Amendment 7 (2026-12-12, X08; card ofs-line07-x08-adr-amend A)

Accepted by the user on Decision Desk card `ofs-line07-x08-adr-amend` (option A, signed 2026-12-11T15:17Z, VERIFIED 2026-12-12). Each entry names the section it edits and quotes its source, the design lane's ruling text, verbatim; the amended sections are not rewritten here. Status unchanged.

- **7-1** (D7). Source `docs/derivations/F6-X08-batch-rulings.md:83`, quoted whole:
  > **7-1** (ADR 0065 D7, inserted after "…or the slot inactive)."): "**A port trigger is the labelled quantity's own
  > port** (LINE07-X08 ruling 1): a form whose label targets a connection's `h` or `T` triggers on that connection's
  > port; one whose label targets a unit-owned ĥ triggers on the port whose amounts are the amounts of the state point
  > that ĥ defines (`std.flash`'s ĥ_D: the inlet). A connection's field is then labelled exactly when the connection is
  > dormant, at every state, a start included."

- **7-2** (D7). Source `docs/derivations/F6-X08-batch-rulings.md:88`, quoted whole:
  > **7-2** (ADR 0065 D7, coverage sentence): replace "for every dormancy pattern of a unit's material ports (all 2^k
  > patterns, k ≤ 6; larger k sampled with a fixed seed)" with "for every dormancy pattern of a unit's material ports
  > (all 2^k patterns, k ≤ 6; larger k sampled with a fixed seed), whether or not the unit's mole rows hold at it (an
  > opening may present such a pattern: a warm start writes a feed's amounts while the outlets keep the root's)". After
  > "…and fails CI." add: "At every pattern each connection's field is labelled iff the connection is dormant."

- **7-3** (D8). Source `docs/derivations/F6-X08-batch-rulings.md:93`, quoted whole:
  > **7-3** (ADR 0065 D8, last sentence, replaced): "An owned variable that is a state point's `{variable}` input is
  > re-seeded at an opening where a point reading it is not dormant while the variable still holds the value its tie row
  > gave with every reading point dormant: the seed is the value its tie row gives at the opening (the unit's
  > `unit_code` seed's `ReseedValue.owned`), written before that point is opened or evaluated, whether or not the unit's
  > outlet is released at that opening (sheet C6; Amendment 6; LINE07-X08 ruling 1)."

- **7-4** (Exit tests, E-F6-7). Source `docs/derivations/F6-X08-batch-rulings.md:159`, quoted whole:
  > **7-4** (ADR 0065 Exit tests, E-F6-7 replaced): "**E-F6-7** Q1.A9 (a)–(c). The mutation control is Q1.A9's, on (b):
  > keeping the label counts ≥ 1 and the opening is refused out of domain. (b) runs on a store whose water record carries
  > `standard_formation_enthalpy`, the premise of its 1.3e7 J/kg floor (a datum-0 store is an extra leg without the
  > floor). For (c), keeping the label at the restart fails (c)'s bitwise opening check (LINE07-X08 rulings 2, 3)."

- **7-5** (D9 (replaced)). Source `docs/derivations/F6-X08-round2-rulings.md:82`, quoted whole:
  > **7-5 (replaced; ADR 0065 D9, same place)**: "Routed reads, the run's and the certificate's alike, take each assigned
  > phase's amounts and molar enthalpy by slot, in the point's signature order, from the point's evaluation
  > (`phase_amounts`, `phase_enthalpies` and their derivative rows), never by output name; a `single` method's chain
  > (`FLUID`, `FLUID.2`, …) is routed like split families (LINE07-X08 ruling 5; round 2, ruling 1)."

- **7-6** (header, Amends list). Source `docs/derivations/F6-X08-batch-rulings.md:256`, quoted whole:
  > **7-6** (ADR 0065 header, **Amends** list, new item): "- ADR 0062 D11 (LINE07-X08 ruling 6): an instance's
  > `parameters` value is a quantity or, for a choice parameter (D2), a string; additive (every v2 document valid before
  > is valid after and parses to the same objects; v1 untouched)."

- **7-7** (D2, `parameters` row). Source `docs/derivations/F6-X08-batch-rulings.md:259`, quoted whole:
  > **7-7** (ADR 0065 D2, `parameters` row, replace "`domain: {min?, max?, values?, integer: bool}`"): "`domain: {min?,
  > max?, values?, integer: bool}` (`values` are numbers, or strings for a **choice** parameter: `structural: true`,
  > `manipulable: false`, `quantity_kind` `dimensionless`, whose instance value is a string from `values`; any other
  > value, or a string on a non-choice parameter, is refused `parameter_quantity_invalid`)".

- **7-8** (D16). Source `docs/derivations/F6-X08-batch-rulings.md:288`, quoted whole:
  > **7-8** (ADR 0065 D16, after "…and the manifest's `coverage` block, whose `feed` names one state;"): "every admitted
  > method's entry carries that state with every component at z > 0 (no per-method fallback; LINE07-X08 ruling 7);".

- **7-9** (D7). Source `docs/derivations/F6-X08-batch-rulings.md:379`, quoted whole:
  > **7-9** (ADR 0065 D7, appended to the paragraph on carrying the coordinate): "At a converged attempt the problem
  > settles each present label row and each `copy_inlet` unit's copy row exactly, in plan order (the target takes its
  > source's value, or `+0.0`), before closure: the bitwise label (Q1.R4) and the bitwise copy (sheet §5.2) are
  > properties of the root, not of the start (LINE07-X08 ruling 11)."

- **7-10** (D6). Source `docs/derivations/F6-X08-round2-rulings.md:73`, quoted whole:
  > **7-10** (ADR 0065 D6, a new paragraph after "…Q5.A8's seam (labels set to 1.0) is the test of this design."):
  > "**Families of more than one phase (LINE07-X08 round 2, ruling 1).** A candidate slot is a phase model of the
  > method, named by its family's first phase (`FLUID`, `LIQUID`). When the point's evaluation holds k ≥ 2 phases of
  > that family (`FLUID`, `FLUID.2`, …), the slot's per-phase outputs are the family's pooled values over those phases,
  > sums from +0.0 in signature order: `<slot>.n` = Σ_k n_k, and for every other per-phase output o, `<slot>.o` =
  > (Σ_k n_k o_k) / Σ_k n_k (cp: the frozen value at fixed phase amounts), with derivative rows by the same formulas; at
  > k = 1 they are that phase's own. Σ over slots of `amount_weighted(o, slot)` is then the point's total over every
  > phase it holds. Each phase's own amounts and molar enthalpy are read by slot index from the point's channels (D9). A
  > per-phase output enters `PHASE_OUTPUTS` only with its pooled form stated here."

- **7-11** (D16 (replaced)). Source `docs/derivations/F6-X08-round3-rulings.md:195-202`, quoted whole:
  > **7-11 (replaced)** (ADR 0065 D16, directly after 7-8's inserted text): "the block's parameters are one set for every
  > method (no per-method values). A parameter that fixes a point's absolute pressure is given as a ratio to the pressure
  > of the method's own `feed` state (`{value: r, unit: "1", of: "feed.P"}`), and the case takes r·P_feed. A parameter of
  > quantity kind `pressure` given in a pressure unit is a difference and is taken as given. Before any case runs,
  > `--check` verifies that r·P_feed lies inside `describe().domain["P"]` (bounds inclusive) of every admitted method
  > with a bases entry, whether or not the triple constructs today. A value outside is a defect of the block, named
  > `coverage_parameter_out_of_domain(<unit>, <method>, <parameter>)`, not a refusal (LINE07-X08 round 2, ruling 2;
  > round 3, ruling 3);"

- **7-12** (D16, after 7-11). Text as accepted on the card (`docs/reviews/X08-review.md`, "ADR card texts"):
  > A bases state is chosen so that every state point of each admitted case it feeds (outlets and
  > internal points included) lies inside the method's domain; a case that leaves it is a defect of the bases entry
  > or the block, not a refusal (LINE07 X08-R, ruling 3).

- **D1 carried index** (D1, bullet 1). Source `docs/derivations/F5-WO2b-design.md:95-104`, quoted whole:
  > 
  > **Q5 (a). Row-id source: option A, the carried index on `BoundConnection`.** `declare(binding)` stays pure; the binding
  > carries what the rows are named by. B (hidden state) breaks ADR 0065 D1; C (positional ids) still needs C from the
  > binding and loses D4's index rendering. ADR 0065 D1, bullet 1, amended to read: "`UnitBinding` (frozen): instance path
  > (D13), validated parameter values, per port the ordered connections, each with its id, its `definition_sha256` and its
  > **carried index** (the index of each carried amount slot as the connection's `n` renders it, in the layout's carried
  > order, ADR 0062 D8; `()` for an energy or signal connection and where no layout exists, as in owned-id discovery), per
  > side the method set (ADR 0063 D5; default one method set), mode. `declare` may name rows by the carried index (D4's
  > index rendering); owned variable and parameter ids never read it." D3's declaration document is unchanged (the ids
  > land in `rows`). This joins the ADR 0065 acceptance card.

- **R2** (D16). Source `docs/derivations/F5-WO2b-design.md:240-241`, quoted whole; the review adds "pr-c1 compressor and turbine refused at admission by `requires vocab:s:1` (55 -> 53); the user's preference":
  > **R2 (user preference)** De-admitting std.compressor and std.turbine on pr-c1 (55 -> 53 admitted). Default: do it
  > (otherwise two permanent misses). Alternative: keep admitted and refused at registration. Goes on the ADR 0065 card.

- **X08-F3** (D16, line note). Text as accepted on the card (`docs/reviews/X08-review.md`, "ADR card texts"):
  > `std.decanter` (X08 registration §4) joins the seed; no seeded unit changes (X08-R).

- **S-1** (sheet §4.10). Source `docs/derivations/F6-X08-batch-rulings.md:98`, quoted whole:
  > **S-1** (sheet §4.10, Forms column): mixer "all inlets → `MIX-energy`" becomes "outlet → `MIX-energy`"; heater
  > "inlet → `HTR-energy`, or the X-form spec (C5)" becomes "outlet → `HTR-energy`, or the X-form spec (C5)"; pump,
  > compressor, turbine "inlet → `MCH-energy`" becomes "outlet → `MCH-energy`". The flash row is unchanged.

- **S-2** (sheet §5.1). Source `docs/derivations/F6-X08-batch-rulings.md:101`, quoted whole:
  > **S-2** (sheet §5.1, replace "When the trigger port is dormant the mole rows make n_O = 0, the row's ĥ_O entry
  > vanishes, and"): "The trigger is the port whose amounts are the coefficient of the labelled ĥ: the outlet for ĥ_O,
  > the inlets for the flash's ĥ_D (ADR 0065 D7, LINE07-X08 ruling 1). When it is dormant the row's ĥ_O entry vanishes
  > whether or not the mole rows hold (a start need not satisfy them); at a root, where they hold,".

- **S-3** (sheet §5.2). Source `docs/derivations/F6-X08-batch-rulings.md:383`, quoted whole:
  > **S-3** (sheet §5.2, after "…returns the label bitwise"): "at the root, by the settle pass of ADR 0065 D7 (a Newton
  > update alone is bitwise only from favourable starts, finding F6-W5b1b-F1)".

### Notes accepted with this amendment

3. Diagnostics choices recorded with 64-e/64-f: LINE07-X08-WO4-Q4 (a terminal BOUND_BLOCKED with amount
   observations reads as zero flow; no new field or code) and X08-WO4-C-1 to -3 (optional `phase_amounts` accessor,
   class-map precedence in the test only, the stall message names the last `root_absent`; no numeric change).
4. Named 0.7 limitations: E-F5-5 (X08.A14 kinetic heater half, X08.A15 salt disappearance) not met; finding
   X08-WO6-F1 (the Rachford-Rice coordinate pass bound 20 + 2Λ holds for π ≤ S only; for π > S, 247 of 372000 calls
   hit the 500-pass cap; design lane, 0.8).
5. Defaults set to 0.8: native failure details into bundle v2; an outlet-state coverage pre-check; decanter solve
   profiling (about 6.5 min per solve, LINE07-X08-WO3a-F1).
   *(Note to 4 and 5, card `ofs-08-x11-rest` A, 2026-12-30: the bound, the failure details and the pre-check are in 0.9, roadmap "F5-NOTES"; the solve time was done in 0.7, 398 s to 2.54 s.)*
6. For the reader, not changes: X08-DA-1 (admission reads the unit's D16 `coverage.feed` block as its liquid need)
   and X08-DA-2 (the code `liquid_components_excluded` is catalogued in refusals.yaml).
7. E-F6-4 is now met in full (case half 50/50), not a limitation.

Item 7 supersedes the review's last line ("E-F6-4's case half not met"). Reviewed text: `docs/reviews/X08-review.md` lines 274-320.

## Amendment 8 (Accepted 2026-12-17, LINE07-X10G): the meaningful-pair rule in admission and the coverage matrix

**Status: Accepted, 2026-12-17** (the user, Decision Desk `ofs-line07-adr0065-am8`, choice A, signed
2026-12-17T07:31:53Z; proposed 2026-12-17). Design lane (`specifier`), registration
`docs/derivations/X10G-registration.md` (sections 2 to 7 the rule, the classes and "complete"; section 9 this text;
section 13 the work orders X10G-WO1 to WO4). Register: R-1096 to R-1099.

(1) **D5, step 0b** after step 0a: a unit whose D16 `coverage` declares
`min_components: k` is refused on a method whose payload declares `max_components: m` with m < k, as
`too_few_components(<unit>, <method>)` (catalogued, ADR 0058 C3). `max_components` is declared by a method whose
composition admits a bounded component count: `composed.iapws95-v1` and `composed.coolprop-heos-v1`, 1 (ADR 0063 D2
rules `identity`, `record`). (2) **D2**: the manifest's `coverage` block gains optional `min_components` (integer ≥
1, default 1); a coverage parameter may be `{from: bases}`. (3) **D16**: a bases method entry gains optional `units`
(per-unit parameters and optional own component set and states); the table becomes
`openflowsheet-coverage-matrix-v3`, each row gaining `class` and, for `built_as`, `counterpart`; "complete" in
E-F6-4 is X10G-registration section 6 (C1-C15, M1-M6). (4) The legacy methods stay refused
`capability_missing(conn:mat-v1)` on `std.*`; D17's adapter is not their path. No legacy byte moves; the registry
and catalogue digests move by (1) and are re-pinned in the same commit (pre-1.0 policy).

Alternatives rejected: deriving `max_components` inside `admit` from the factory (admission reads three descriptors
and nothing else, ADR 0060 D5); a token for "multicomponent" (would read as a buildable limitation).

## Amendment 9 (Accepted, 2026-12-17, LINE07-W3-S1): reactions by reference, component and carried-indexed parameters, reacting units in the certificate and the evidence

**Status: Accepted, 2026-12-17** (the user, Decision Desk `ofs-line07-w3-s1`, choice A, signed
2026-12-17T07:33:23Z; proposed 2026-12-17; design lane, `specifier`; brief `docs/briefs/LINE07-W3-S1.md`; DECISIONs W3-S1-1 to
W3-S1-7 in `docs/W3_DECISIONS.md`; the STOP W3-WO2-S1, -S3, -S4 at 10fc6c3b, `docs/W3_DECISIONS.md` "W3-WO2"). Takes
effect on a signed Decision Desk card (text `docs/derivations/W3-S1-card-text.md`); wp/W3 does not merge before it.
Until then D1, D2, D3, D4, D16 and ADR 0062 D11 stand as Amendments 6 and 7 left them. Amendment 8 (X10G, proposed on
wp/X10G) is independent of this one; 9-8 states the one place they meet.

Amends, once accepted: D1 (`UnitBinding`), D2 (a `reactions` member; parameter `index` and `domain.values_from`), D3
(one configuration-source rule), D4 (parameter ids with an index), D16 (the seed), ADR 0062 D11 (instance parameter
values; what `references` names), the v2-compiled route's refusals of ADR 0062 D12's constructs
(`units_v2.binding._unbuilt`), the v2 certificate's checks (3) and (7) (LINE07-slice D-S6, `verify/v2_certificate.py`),
and ADR 0067 D6's notice list. Equations: W3 registration §2.1 and §2.2 as amended by W3-S1 (DECISION W3-S1-2).

### Decisions

**9-1 Reactions reach a unit by reference** (ADR 0062 D11; D1, D2, D4).
- *Manifest* (D2): a new optional member `reactions: {multiplicity: int ≥ 1 | "many"}`, declared iff an internal
  variable or a row of the unit has `index: "reaction"` (a validation rule).
- *Revision* (ADR 0062 D11): an instance's `references` lists reaction set ids. For an instance whose manifest declares
  `reactions`, its **reactions** are the reactions of the referenced sets, in `references` order and then each set's
  `reactions` order. D2's `reaction` index resolves over them and renders the reaction id (D4: `<U>~xi[<reaction id>]`).
- *Binding* (D1): `UnitBinding` gains `reactions: tuple[BoundReaction, ...]`, `BoundReaction(id: str, stoichiometry:
  tuple[tuple[str, int, int], ...])`: (component, p, q) for each non-zero coefficient, in the binding's carried order;
  `()` for a unit without `reactions`, and for owned-id discovery the same tuple (the ids `xi[<r>]` read it). A
  stoichiometric coefficient used in a row or a check is the double nearest p/q (`p / q` on Python ints).
- *Admitted on the v2-compiled route* (narrows `_unbuilt`): a reaction set without `kinetics` that at least one instance
  with `reactions` references, and `references` on such an instance. *Unchanged:* a set with `kinetics` (kind
  `expression`: `construct_unavailable(expression:<id>, F6-WO3)`; any other: `construct_unavailable(reaction_set:<id>,
  F6)`), a set no reacting instance references (`reaction_set:<id>`, F6), `references` on an instance whose manifest has
  no `reactions` (`references:<instance>`, F6; a template reference is F6-WO8's).
- *New refusal* `references_invalid(<instance>, <reason>)` (catalogued, ADR 0058 C3), at most one per (instance,
  reason), reasons in this order: `unknown` (a reference names no reaction set of the revision), `count` (the number of
  reactions breaks the manifest's multiplicity; none at all included), `duplicate` (two of its reactions share an id),
  `not_carried` (a component with a non-zero coefficient is not carried by every material connection of the unit),
  `one_sided` (a reaction without both a negative and a positive coefficient).

**9-2 Component parameters** (D2). A parameter whose `domain` has `values_from: "reactants"`: `structural: true`,
`manipulable: false`, `quantity_kind: dimensionless`, no `values`, `min` or `max`; allowed only with `reactions:
{multiplicity: 1}` (validation rules). Its instance value is a string naming a component whose coefficient in the
instance's one reaction is negative; a quantity, any other string, or an instance without its reaction is
`parameter_quantity_invalid(<instance>, <parameter>)`. The configuration source keeps strings whole (as choice values),
so the key enters `model_version`; it selects which inlet amount the extent row reads.

**9-3 Carried-indexed parameters** (D2, D4, ADR 0062 D11). A parameter with `index: "carried"`: one quantity per
carried amount of the unit's material connections (D1's carried index), `structural: false`, `manipulable: false`, on a
unit with a material port (validation rules). Its instance value is a map `{<component id>: Quantity}` with at least one
member: ADR 0062 D11's `parameters` values gain this third `oneOf` arm, disjoint from a Quantity (whose members are not
all Quantities) and from a string. Exactly one member per carried amount: one absent is `parameter_missing(<instance>,
<name>[<c>])`, one naming no carried amount `parameter_quantity_invalid(<instance>, <name>[<c>])`; each value is checked
against `domain` as a scalar would be. A connection whose carried index is not one component per amount (more than one
substream, or classes) is refused `construct_unavailable(parameter_index:<instance>.<name>, F6)`. Parameter ids (D4):
`<U>~p[<name>][<c>]`, one per carried amount in the binding's carried order (D4's "with one index `p` is a unit
parameter" gains "with two, one entry of a carried-indexed unit parameter"). The builder receives the values as a
`Mapping[str, float]` in carried order; D1's `UnitBinding.parameters` and the BUILDERS signature widen to `float | str |
Mapping[str, float]`. With it, a manifest parameter the instance omits is refused `parameter_missing(<instance>,
<name>)` on the v2-compiled route (D2's "every parameter is required", now typed).

**9-4 Configuration source** (D3). One addition: a carried-indexed parameter is reduced to its keys, each value to its
`kind` (which amounts are split is structural; the fractions are pinned values in `constants_sha256`). Reaction sets and
`references` already stay whole in `configuration_document`, so a stoichiometric coefficient moves `model_version`
(E-F6-17's clause, testable once reaction sets are admitted). No revision in the repository has an indexed value: no
`configuration_sha256` moves.

**9-5 Reacting units in the certificate** (LINE07-slice D-S6; `verify/v2_certificate.py`). For a unit with reactions:
- check (3): `material_balance.<unit>.<c>` = `math.fsum` of Σ_out n_c, −Σ_in n_c and −ν_c,r·ξ_r for each reaction r, with
  ν read by the verifier from the revision's referenced reaction sets (never from the unit's declaration) and ξ_r =
  x[`<U>~xi[<r>]`]; tolerance unchanged (`KIND_TOLERANCE["molar_flow"]`). For every unit without reactions the terms,
  their order and the value are unchanged, bitwise;
- check (7): `bounds_and_domain.<unit>.outlet_amounts`, value max(0, −min over the unit's outlet carried amounts) (0.0
  when every amount is ≥ 0), tolerance `KIND_TOLERANCE["molar_flow"]`. A miss grades the run UNVERIFIED; it is not a
  refusal.
Unchanged: check (4), the energy balance, holds for a reacting unit as written (Ḣ = ṁ ĥ on the run's convention carries
the formation shifts where the records have them); no notice enters the certificate (ADR 0067 D6).

**9-6 The reaction-heat notice** (ADR 0067 D6). For each instance with reactions and each component c with a non-zero
coefficient in one of them (once per pair), the evidence notice `reaction_heat_datum(<instance>, <c>)` (catalogued),
unless c's enthalpy carries a formation datum on the run's convention: on `ELEMENTAL-ref-v1`, the component's record has
a `formation` entry in its anchor phase (ADR 0063 D4 step 4's Δf h°, not Q2.R4's datum 0); on a native convention, the
convention is in ADR 0011 D2's reaction-consistent set (`thermo/conventions.is_reaction_consistent`). The v2-compiled
route computes the notices from the revision and the locked records and passes them to `run_evidence`, which writes
them in `run-evidence.json` `notices` with D6's order ((code, params), each once). They are evidence, not verification:
the certificate, the outcome, `structural_sha256` and `r0_sha256` do not see them (D6; Q9.A4: no data origin changes a
verification verdict). W3 registration VCM.A14's "absent from the verified set" reads "compared by no assertion"
(DECISION W3-S1-3).

**9-7 The seed** (D16). `std.conversion_reactor` and `std.component_separator` join the seed; their equations are W3
registration §2.1 and §2.2 as amended by W3-S1. Neither has a state point or an owned temperature: an outlet's thermal
state is a specification (sheet C3: `{derived: T}` or `{derived: vapor_fraction}` on the outlet connection), and at a
dormant outlet C5 swaps that specification's X-form row, else the unit's declared swap row (`rx_energy`,
`sep_energy`), as for `std.heater`'s T and quality modes. `{derived: vapor_fraction}` compiles through a βP point
(sheet C3 already lists β; finding F6-W5b2b-F1's gap, built by W3-WO3a). Both modules import only what D16 allows.

**9-8 Coverage** (D16; meets Amendment 8). A reacting unit's generated case takes its reaction from the bases: the
`units.<unit id>` sub-entry of Amendment 8 gains `reaction: {<component>: [p, q]}` (ADR 0062 D11's form), which the
generator writes as the generated revision's one reaction set (id `coverage`, one reaction `r`, scope the generated
definition's substream) and the instance's `references: ["coverage"]`. X10G registration §5.3's `stoich` reads as that
member; `key` and `split_top` stay `{from: bases}` parameters (a string; a map). If Amendment 8 is not accepted, the
reactor's coverage needs the design lane before W3-WO2b.

### Why

**9-1 over option (b)** (a general component-indexed parameter grammar carrying ν as `stoich`):
1. The revision already holds stoichiometry, as exact rationals with a validator (ADR 0062 D11; target architecture
   §2.1: "`references` binds an instance to a reaction set"; Q7.A3). A unit parameter would be a second copy that nothing
   ties to the first.
2. D3 requires the configuration source to see a stoichiometric coefficient, and E-F6-17 tests that `model_version`
   moves on one. Reaction sets are kept whole by `configuration_document` today; a quantity parameter is reduced to its
   kind. Under (b) the support of ν (which mole rows carry ξ, a sparsity choice) would change without moving
   `model_version`, unless a special rule were added.
3. Check (3) must subtract ν ξ, or no reactor run is ever VERIFIED (today's check is Σ_out − Σ_in; at R-100 it would
   miss by 201.6 mol/s). Under (a) the verifier reads ν from the revision, a source independent of the unit's code;
   under (b) it reads the unit's own parameter.
4. The fields exist and are core: `xi[<reaction id>]` (D4), `index: "reaction"` (D2), `references` (ADR 0062 D11). (a)
   gives them their meaning; (b) adds a grammar and leaves them unused.
5. Part of (b) is needed anyway, for `split_top` (a split is not a reaction): 9-3 adds exactly one index kind,
   `carried`, for quantities that are never structural or manipulable. `key` needs a value set, not an index (9-2).

**9-7** (S3). The singular zero-flow form the engineer found comes from §2.1 making the outlet T a unit row (`rx_t`)
while saying "swaps `rx_energy` as `std.heater` does": the heater's T mode is a specification, so C5 swaps the
specification's row and `rx_energy` keeps Q. With the T (or β) state as a specification the unit has no owned T, no
point and no link row, uses the derived-target path W3-WO13 built, gets an adiabatic mode by a duty specification, and
all eight specified temperatures of the case go through one mechanism. The generator
`docs/derivations/scripts/w3_s1_zero_flow.py` (9 claims, `benchmarks/w3/zero_flow_forms.json`) shows each block square
and regular at every outlet pattern, §2.1's literal form non-square, the engineer's reading singular, and the engineer's default
regular.

**9-5, 9-6** (S4). ADR 0067 D6 keeps notices out of the certificate and forbids a data origin to change a verification
verdict. A duty computed on datum 0 satisfies its energy row; what is unsupported is reading it as a reaction heat, a
validation statement, so it belongs with the evidence. The notice channel exists (`run-evidence.json` `notices`, every v2
run); only the code and its emitter are new.

### Alternatives rejected

- **(b)** `stoich` as a carried-indexed integer parameter: reasons 1 to 4 above.
- Undeclared per-component instance parameters read by the builder (the engineer's rejection): an interface no manifest
  declares, ν hidden from the configuration source.
- Flat names `split_top:<c>`: outside D2's name alphabet; a manifest cannot declare per-component names.
- A list-valued `top_components` (perfect splits only): forecloses fractional splits (W3.1b and later) for no saving.
- The engineer's S3 default (owned `t_out`, tie row, link row, swap the link row): regular (claim R5), but one owned
  variable, one point and two rows more than the specification, a second T-mode mechanism beside the heater's, and no
  adiabatic mode.
- Taking a noticed duty out of the certificate: contradicts ADR 0067 D6 and Q9.A4.
- Refusing reaction uses of h without formation data, as v1 refuses a reacting unit off ADR 0011 D2's set
  (`reference_convention_not_reaction_consistent`): it would refuse W3.1a, whose flows and temperatures do not depend on
  the reactor duties; the registration's F2 chose the notice. Offered to the user as card option D.

### Affected requirements and exit tests

- **E-F6-2**: one invalid manifest fixture per new D2 rule, four: `reactions` declared iff a `reaction` index exists;
  the `values_from` form (structural, not manipulable, dimensionless, no `values`/`min`/`max`); `values_from` needs
  multiplicity 1; the `index: "carried"` form (not structural, not manipulable, a material port).
- **E-F6-17**: its stoichiometric clause becomes testable (reaction sets were refused on the route); one test is added.
- **E-F2-5** (vid injectivity): the ids `p[<name>][<c>]` and `xi[<r>]` join the generator.
- **E-F6-4, E-F6-9**: the two units enter through W3-WO2b and WO3b; E-F6-9 reproduces their forms, reactivation kinds
  and `t_seed` from W3 registration §2.1 and §2.2, and their block sizes and regularity from
  `benchmarks/w3/zero_flow_forms.json`.
- The v2 certificate checks (3) and (7) (9-5); ADR 0067 D6's notice list (9-6).
- F8-FR1's parity test (`tests/test_f8_fr1.py`): its fixtures keep their codes (a `power_law` set; `references` on a
  turbine); `HONOURED` gains the admitted reaction path.

### Schema and interface deltas (interfaces may be redesigned now; no shims)

- `schemas/model-manifest-v2.schema.json`: optional `reactions`; optional `parameters[].index` (enum `carried`);
  optional `parameters[].domain.values_from` (enum `reactants`).
- `schemas/process-revision-v2.schema.json`: the instance `parameters` value's third arm (9-3).
- `units_v2/types.py`: `UnitBinding.parameters: Mapping[str, float | str | Mapping[str, float]]`,
  `UnitBinding.reactions`, `BoundReaction`; the BUILDERS signature to match.
- `verify/v2_certificate.UnitTerms.reactions` (ξ id and ν by component, per reaction).
- `run/evidence.run_evidence(..., notices: Iterable[Coded] = ())`.
- Catalogue: `references_invalid` (refusal), `reaction_heat_datum` (notice).
- `docs/interfaces-frozen.md`, F2 paragraph: one sentence on the two new arms of ADR 0062 D11 (build lane).

### Migration impact

- Every v2 revision and manifest valid before is valid after and parses to the same objects. No `configuration_sha256`,
  `model_version`, `constants_sha256` or certificate value of an existing run moves: no indexed value and no admitted
  reaction set exists, and non-reacting balances are bitwise unchanged.
- Moves, each registered in its work order under the pre-1.0 policy: schema and registry digests (new optional
  members), the catalogue digest (two codes), the served digest if a changed schema is in it (`without_<pkg>`), and the
  built-in registry pin when the units register (W3-WO2b, WO3b).
- A refusal that disappears: a reaction set without kinetics referenced by a reacting instance. W3-WO2a reports the
  repository's count of such documents (expected 0).
- F0: no legacy byte moves; `scripts/corpus_identity.py --check` PASS in every work order.

### Acceptance evidence

`docs/derivations/scripts/w3_s1_zero_flow.py --check` (9 claims) and `docs/derivations/scripts/w3_vcm_reference.py
--check` (gains the A14 claim) at the head of this amendment; then the work orders below, each judged on its numbers.

### Work orders (on `wp/W3`; about 150k context each; none may move F0)

| # | WO | Files | Acceptance (judged on this) | After | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **W3-WO2a** reaction path and parameter grammar | the two schemas; `units_v2/manifest.py`, `units_v2/types.py`, `units_v2/binding.py`; `application/v2_compiled_run.py` (`_parameter_refusals`, `_parameter`, the binding's reactions, `_owned_variables`' binding); `compile/structure_v2.py`; the parameter-id renderer; `messages/catalogue/refusals.yaml`; `tests/f2/vid_parse.py`; 4 fixtures under `tests/f6/fixtures/manifest-v2/invalid/`; a test-only probe unit and `tests/w3/test_w3s1_grammar.py` | (1) the four fixtures refused at their pointers, every `std.*` manifest valid; (2) one test per refusal with exact code and params: `references_invalid` × 5 reasons, `parameter_quantity_invalid` × 4 (key a product, key no component, key a quantity, a map member naming no carried amount), `parameter_missing` × 2 (`split_top[VC]`; a scalar), `construct_unavailable(parameter_index:…, F6)` (two substreams); (3) `tests/test_f8_fr1.py` passes unchanged; (4) E-F6-17: a coefficient [−1, 1] → [−2, 1] moves `configuration_sha256` and `model_version`; a split value 1 → 0.5 moves only `constants_sha256`; a renamed map key and a changed `key` each move `configuration_sha256`; (5) the two new id shapes round-trip in `vid_parse`; (6) F0 PASS, surface suites, `tests/f6` and `tests/w3` no new failures, built-in identity and `registry_builtin.py --check` (re-pins logged) | now | Opus |
| 2 | **W3-WO2c** reacting units in the certificate and the evidence | `verify/v2_certificate.py` (9-5); the `UnitTerms` builder; `run/evidence.py`, `application/revision_run.py` (9-6); `messages/catalogue/notices.yaml`; `tests/w3/test_w3s1_certificate.py`, `tests/w3/test_w3s1_notice.py` | (1) check (3) at R-100's registered doubles (streams 1, 2 in, 3 out, ξ = 201.59660888888889 mol/s): all five values exactly 0.0; at F-100's (6 in, 7 out, same ξ): \|v\| ≤ 1e-12 mol/s (floor: three roundings of 336 mol/s, ≤ 2e-13); with the ν ξ term dropped (mutation) C2H4, Cl2, EDC miss by 201.59660888888889 mol/s; (2) every non-reacting check value bitwise unchanged (surface suites and F0 unchanged); (3) check (7): 0.0 at R-100's outlet; with Cl2 fed at 100.798304444444445 mol/s (key C2H4, X = 1) the value is 100.79830444444444 mol/s within 1e-12 relative and the check fails; (4) the notice rule on six cases with exact sets: W3 records + R-100 {C2H4, Cl2, EDC}; + F-100 {EDC, HCl, VC}; the same with a test-only `formation` entry on all three: {}; on EDC only: {C2H4, Cl2}; convention `PR-C1-ref-v1`: {}; `WILSON-IG-ref-v1`: all three; an inert component never; (5) `run-evidence.json` `notices` sorted and unique, no notice in the certificate, `r0_projection` unchanged | WO2a | Opus; `reviewer` (certificates) |
| 3 | **W3-WO3a** the βP state point | `material/model.py` (`SPECS` gains {beta, P} → PBETA, its derivative rows through `phase/multiphase.implicit_rows` as PH and PS); `units_v2/compile.py` and `units_v2/binding.py` (`_XP_SPECS["vapor_fraction"]`, the F5-WO1 refusal removed); `tests/f6/test_std_heater_modes.py`; `tests/w3/test_w3s1_beta_point.py` | (1) `test_f6s_a4_quality_b25` passes with its strict xfail removed (sheet F6S.A4, class R), the refusal test replaced by it; (2) on `cubic.pr-v1` with the W3 records: β = 0 at stream 12's amounts and 1215900 Pa gives T within 1e-8 relative of 366.72242697504479 K (VCM.A7); β = 1 at stream 7's amounts and 2634450 Pa gives T within 1e-8 relative of 428.83926215174357 K (`saturation_K.Tdew_z7_26atm`); (3) both points' derivative rows against Richardson central differences (relative step 1e-6, steps h and 2h, as `tests/f5/test_implicit_rows_w2c2.py`): worst relative error ≤ 1e-6, quoted; F5-W2c2's measured PBETA floor is 2.81e-9, so a worst above 1e-7 is reported before the margin is relied on; (4) the free-variable coupling mutation (`_Dropped`) gives a worst error > 1e-3; (5) F0, surface suites, `tests/f5`, `tests/f6`, `tests/w3` no new failures | now | Opus; `reviewer` (phase logic, derivatives) |
| 4 | **W3-WO2b** `std.conversion_reactor` | `std/conversion_reactor.py`; `registry/builtin/std.json`; `benchmarks/f6/coverage-bases.yaml` (`units` sub-entries with `reaction` and `key`, 9-8); `scripts/coverage_matrix.py` (the generated reaction set); `benchmarks/f6/coverage-matrix.json`; digest registration (`without_<pkg>`); `tests/w3/test_conversion_reactor.py` | (1) rows at the registered doubles: at R-100 every `rx_extent` and `mole[<c>]` residual exactly 0.0; at F-100 \|r\| ≤ 1e-12 × the row's largest \|term\| (sheet class R); `rx_p` exactly 0.0 at both; (2) unit solves VERIFIED: streams 1, 2 → R-100 (X = 1, key C2H4, p_spec 151987.5 Pa, `{derived: T}` 363.15 K on 3) → sink, and stream 6 → F-100 (X = 0.6, key EDC, p_spec 2634450 Pa, 773.15 K on 7) → sink; streams 3 and 7 within VCM.A1's 2.016e-7 mol/s per cell and VCM.A5's 1e-8 relative in T; whether the zero cells are bitwise 0.0 is recorded, not asserted; (3) the R-100 and F-100 runs' notices are exactly VCM.A14's three each; (4) zero flow: both feeds at n = 0 in T mode: `reactor_dormant` present, `S#xform` `not_applicable(zero_flow)`, ĥ_O bitwise stream 1's ĥ, VERIFIED, Q = 0 within τ_E; duty mode at 0 W: `rx_energy` swapped, VERIFIED; at 1000 W: `zero_flow_conflict(rx_energy)`; (5) E-F6-9 with the reactor: block sizes 10/10 (T) and 9/9 (duty), regular at both outlet patterns, equal to `benchmarks/w3/zero_flow_forms.json`; (6) E-F6-4 with X10G §5.4's rows (built on `composed.pr-c1-v1`, `composed.wilson-ig-v2`, `cubic.pr-v1`; `not_meaningful` on the two single-component methods), both mutation controls failing; coverage defaults X = 0.05, duty 0 W, p_spec ratio 1 of `feed.P` (A9-Q5); (7) F0, surface suites, pins re-pinned with reason, ruff and mypy clean | WO2a, WO2c, X10G-WO3 on `main` | Opus |
| 5 | **W3-WO3b** `std.component_separator`; the heaters' T mode at the case's states | `std/component_separator.py`; `registry/builtin/std.json`; bases `units` sub-entries (`split_top`, X10G §5.3 defaults); coverage matrix; digest registration; `tests/w3/test_component_separator.py`, `tests/w3/test_w3_heaters.py` | (1) at T-100's (10 in; 11, 12 out) and T-101's (13 in; 14, 15 out) registered doubles every `sep_top`, `sep_bot` and `sep_p_*` residual exactly 0.0 (ξ ∈ {0, 1}); (2) unit solves VERIFIED with `{derived: vapor_fraction}` 1 on the top and 0 on the bottom: T11, T14, T15 within 1e-8 relative of 246.71306226037426, 305.38521528149495, 416.39543335266112 K (VCM.A6), T12 of 366.72242697504479 K (VCM.A7), duties within 1e-8 relative + τ_E of 5581743.4465950364 W and 3697145.1844835822 W (VCM.A12); (3) zero flow: an inlet of EDC and VC only (top dormant under T-100's split): `top_dormant` present, the top's `S#xform` `not_applicable(zero_flow)`, ĥ_T bitwise ĥ_I, VERIFIED; a duty-plus-top configuration with the bottom dormant swaps `sep_energy`; (4) `split_top` without VC refused `parameter_missing(<instance>, split_top[VC])`; (5) heaters in T mode, unit solves VERIFIED at the registered inlets: E-101 (5 → 6, 515.15 K), V-100 (7 → 8, 443.15 K), E-103 (8 → 9, 279.15 K), E-108 (15 → 16, 363.15 K), duties within 1e-8 relative + τ_E of `duties_W` (VCM.A5, A12); (6) E-F6-9 block sizes 17/17 (two outlet specifications) and 16/16 (duty and one) as the JSON; E-F6-4 rows `built` on all five v2 methods; (7) F0, surface suites, pins | WO2a, WO3a, X09-WO2 and X10G-WO3 on `main` | Opus |

Order: WO2a and WO3a now (at most two agents); WO2c after WO2a; WO2b and WO3b after their "After" column. W3-WO6
(the case) follows WO2b and WO3b. Each acceptance includes the LINE07 surface suites and F0.

### Open questions (each with a default)

| id | question | kind | default | what settles it |
| --- | --- | --- | --- | --- |
| A9-Q1 | Reaction path (A), a `stoich` parameter (B), defer (C), or refuse datum-0 reaction uses of h (D)? | the user's preference | A | the card |
| A9-Q2 | At a dormant inlet, does the solve land ξ and n_O at exactly +0.0 when −ν_key is not a power of two? (W3's keys are −1; the premise is that of every unit's linear mole rows.) | needs a fact | no extra form; a measured miss becomes a finding for a settle of linear unit rows (the 7-9 pass) | W3-WO2b's dormant solve repeated with a test reaction of ν_key = −3: the bits of ξ and n_O |
| A9-Q3 | Does X09-WO2 (PBETA at C_active = 1) land before W3-WO3b? | needs a fact (order) | yes; WO3b waits for it (X09 registration decision 4: implemented once) | the LINE07 state file |
| A9-Q4 | Should check (3) gain `element_balance.<unit>.<element>` for reacting units (an element-unbalanced reaction set)? | the user's preference | no; the revision-level element balance (Q7.A3) is its own item | a later card |
| A9-Q5 | Do the reactor's coverage values (X = 0.05, duty 0 W, p ratio 1) keep every generated state inside each method's domain (Amendment 7-12)? | needs a fact | yes (estimated adiabatic rise below 10 K on `wilson-ig-v2`; datum-0 methods none) | W3-WO2b's matrix run; a miss is a DECISION in that WO |

### What this amendment does not establish

- Any reaction heat: W3.1a has no formation data (W3 registration Q3; VCM.A14).
- Kinetic, equilibrium or multi-reaction units: multiplicity `many` is grammar only; no unit declares it.
- Element balances of reaction sets (A9-Q4).
- Carried-indexed parameters on class-resolved or multi-substream layouts (refused typed).
- The βP point's correctness (W3-WO3a and its review) or PBETA at C_active = 1 (X09-WO2).
- That the two units converge inside the W3 flowsheet (W3-WO6, VCM.A16).

### Errata to Amendment 9 and Amendment 8 (Accepted 2026-12-19, card `ofs-line07-w3-accept` A; W3 rulings §17 to §21, W3 card batch items 1d to 1g, 3, 9)

- **Row 3 and 9-7** (W3 rulings §17.5, §17.6, §17.7): row 3 reads W3-WO3a-R and W3-WO3c (§17.6, §17.7), row 5's order
  gains WO3c, and 9-7's "built by W3-WO3a" reads "by W3-WO3a-R (W3 rulings §17)". Row 3's acceptance (3) as written
  asks for central differences in every column; at β* ∈ {0, 1} the β column has no other side, so it is one-sided
  (F5-W2c2-2 already measured it one-sided).
- **Row 5, step 0** (W3 rulings §18.5, W3-R5-WO): "row 5 (W3-WO3b) carries W3-R5-WO (W3 rulings §18) as its step 0,
  before its `{derived: vapor_fraction}` solves." No ADR text for the policy values; `F6-compiled-v1` is amended in place
  (Q-R5-1), the four re-pins MV1 to MV4 stand.
- **Row 5, step 0b** (W3 rulings §19.5, W3-F1-WO): "row 5 (W3-WO3b) carries W3-R5-WO and W3-F1-WO (W3 rulings §18,
  §19) as its steps 0 and 0b, before its `{derived: vapor_fraction}` solves."
- **Row 5, step 1b** (W3 rulings §20.6, W3-S2-WO): "row 5 (W3-WO3b) carries W3-S2-WO (W3 rulings §20) as its step 1b,
  before its VERIFIED items."
- **Row 5, item (6)** (W3 rulings §21.6): "row 5 item (6): E-F6-4 rows `built` on `cubic.pr-v1` and `limitation`
  (`capability_missing(flash:PBETA)`, X10G §6's move rule) on the four delegating v2 methods (W3 rulings §21)."
- **9-5, check (7)** (batch item 9, DECISION LINE07-W3-RV2-M1): "A miss grades the run UNVERIFIED" reads "A miss grades
  the run FAILED (`bounds_and_domain`, as the turbine's rows)". Code unchanged (`verify/verdict.py`).
- **Amendment 8 and X10G registration §6** (W3 rulings §21.6; F6GAP rulings §2.5, G1.11): "0.7.0 counts 56 / 5 / 17 / 52 /
  26 of 156 after the move rule (W3 rulings §21: the separator's two delegating mixture rows on `flash:PBETA`; its rows on
  `composed.iapws95-v1` and `composed.coolprop-heos-v1` `built` by ADR 0064 Amendment 9, from 54 / 5 / 19 / 52 / 26); the
  projection 58 / 5 / 15 / 52 / 26 stays X10G's."

## Amendment 10 (Accepted, 2026-12-20, F6WO6-S1): D17 on the `h_mass` seed, the v1 adapter's limit, `legacy_refused`

**Status: Accepted, 2026-12-20** (the user, Decision Desk `ofs-line07-adr0065-am10`, choice A, signed
2026-12-20T09:23:04Z; proposed 2026-12-20; design lane, `specifier`; text `docs/derivations/F6WO6-S1-ruling.md` §6 at
f4086100, with the ruling's defaults for OQ-1 to OQ-3 (§5) and the review's S1 limit; point (7) by Decision Desk
`ofs-line07-f6wo6-gap4`, choice A, signed 2026-12-20T09:22:26Z). Register R-1124, R-1125. Record: the
capability-contract trial on F6-WO6 (`docs/briefs/CAP-PILOT-F6WO6.md`, `docs/F6WO6_DECISIONS.md`).

(1) to (6): as `docs/derivations/F6WO6-S1-ruling.md` §6 (D17 step 1 on `h_mass` against the legacy units on `T`, a
**departure** from target-architecture §2.4 step 1; step 2 native against `ELEMENTAL-ref-v1` with the composition's
refusal on a basis where it does not compose; R1 and R2 of the ruling's §2.3; E-F6-21 as assertions 14 to 17 with the
bridge limit `AdapterLimitError`; the admission refusals `unit_coordinate_unsupported(<instance>, T)` and
`thermal_coordinate_mismatch(<definition>)`; D16's and sheet §4.8's T-form mentions read "if one is built; none is in
0.7"). Unchanged: Π, the comparison rule, the retirement rule (on step 1 as amended), the byte freeze, the catalogue.

(7) **`legacy_refused` (prospective).** A corpus case whose legacy leg ends in a registered typed refusal of the legacy
unit (for example S11.A81, `isentropic_state_two_phase`) is reported `legacy_refused` with both legs' outcomes; it
neither counts toward its family's parity (the unit's `compared` count) nor blocks it. The trial's registered A1
verdict is not changed: in `benchmarks/f6/equivalence.json` and manifest `evidence/F6WO6/bc83ec7a.../manifest.json`
GP-M2 stays `not_equivalent` and E-F6-5 holds on 4 of 9. The status applies to the parity table
(`scripts/f6_parity.py`, `benchmarks/f6/parity.json`) and to every later measurement.

*Alternatives rejected:* T-form `std.*` variants after CH07 (card am10 B: code only this proof uses, CH07 modules);
deferring E-F6-5, -6, -21 to 0.8 (am10 C: drops a 0.7 line item); GP-M2 blocking thermal parity until the legacy
turbine handles a two-phase outlet (gap4 B: the weaker leg would hold the retirement of the stronger).
*Affected:* R-929 (M2), E-F6-5, -6, -21, D17's parity. *Migration:* no released byte, no F0 measure.

## Amendment 11 (Accepted, 2026-12-23, LINE07-F6-SATB): D17's matrix triples, the map's tears, E-F6-10 (a)

**Status: Accepted, 2026-12-23** (the user, Decision Desk `ofs-line07-f6-adr`, choice A, signed
2026-12-23T08:32:32Z; text as written at 7e60dd712; proposed
2026-12-22). Register R-1129. Design lane (`specifier`), ruling `docs/derivations/F6-SAT-rulings.md` section 8
(ruling 2); the tear sentence is ruling 2.1's (`docs/F6_DECISIONS.md`, section F6-WO9a). Built on `wp/F6-INT`.

*D17, retirement*, gains: "Its matrix triples are the pairs of a unit of the family and a legacy provider it binds on,
read on the coverage row of its `std.*` counterpart and that provider's composed counterpart; a pair passes when a
compared corpus case holding the unit on it is equivalent. A family at parity may be closed; closing is a release
decision with its own card, taken with E-F6-6 met." This replaces "A family at parity is closed" and "Expected in 0.6:
`thermal` reaches parity". A pair whose only compared cases are `legacy_refused` neither counts nor blocks (Amendment 10
(7)).

*Amendment 10 (1), the equivalence map*, gains: "The map also declares a tear where the legacy route tears: an
`initialization_hint` on that connection, seeded by the legacy route's own tear-start rule (a dormant stream at the
`(T, P)` of the torn unit's first computed inlet) from document data, never from the legacy run's solution."

*E-F6-10 (a)*, reading: "route bitwise as legacy" means that each phase leaves by the same connection on both legs; the
amounts may differ in the last digits, since the legs solve in h and in T (TH-R1: 5 ulp).

*Consequence, measured* (`benchmarks/f6/parity.json`): `thermal` has 16 triples, 10 `equivalent`, 1 `legacy_refused`
(turbine on Wilson, GP-M2) and 5 without a compared case: the compressor on `iapws95-v1`; the flash, mixer, pump and
turbine on `coolprop-heos-v1`. It is not at parity; no family is, and `CLOSED_MODELS` stays empty: nothing closes in 0.7.

*Alternatives rejected:* a `VERIFIED` coverage row counts as a pass (it compares `std.*` with nothing); closing at
parity without a decision (closing refuses v2 revisions a working unit). *Affected:* E-F6-20, R-929. *Migration:* no
released byte, no F0 measure. *Acceptance evidence:* PAR.A1 to A3 (`tests/f6/test_parity.py`).

## Amendment 12 (Accepted, 2026-12-23, LINE07-F6-WO9): the build's rulings of F6's second half

**Status: Accepted, 2026-12-23** (the user, Decision Desk `ofs-line07-f6-adr`, choice A, signed
2026-12-23T08:32:32Z; text as written at 7e60dd712). Register
R-1130. Sources: `docs/reviews/F6-review.md` "ADR text owed", `docs/F6_DECISIONS.md` (F6-WO7e,
F6-FIX, SCALE-A). Built on `wp/F6-INT`. Text already Accepted (card
`ofs-line07-spec1` A: L07-SPEC1 sections 1.9, 3.5 and 6.4) is not repeated here.

### 1. D2, D10, D11, D12, D13, codes and check ids

- **D2, parameters and signal ports:** "`quantity_kind` may be `from_port` on a signal port, a parameter or a row of a unit without a
  material port: the kind and dimension are the connection's, bound at compile."
- **D2, `coverage`:** "`feed` is required of a unit with a material port and absent otherwise; such a unit is crossed with `mat-v1` only and
  its admitted triples carry `no_material_case` (D16)."
- **D2, validation:** "`out_min > out_max` is `parameter_quantity_invalid(<instance>, out_min)`. A second connection on a port of multiplicity
  1 is `port_multiplicity_unsupported(<c>, <port>)`." This holds for every port whose manifest says multiplicity 1, of any kind.
- **D10, probes:** "The verifier reads each probe itself: for every signal connection whose source is a probe, a required row
  `signal.<c>` (category `specification`) compares x[`<c>~s`] with the target as the revision writes it, a derived target by the
  verifier's own flash of the stream at `x` (less the X-form row's remainder at first order, when that remainder is at most 1e-6 K
  (1e-6 for a vapour fraction); a larger one fails the row), at the policy's residual tolerance of the signal's quantity kind; a
  probe it cannot read, a derived quantity of a dormant stream included, is `unsupported`." A `{derived}` specification is compared
  with the verifier's own value of the stream in the same way.
- **D10, sinks:** "For a parameter sink, a required row `sink.<c>` compares the unit's rows with those of a compile that pins the parameter at
  x[`<c>~s`]."
- **D10, controller:** "Integral action is the structural choice `law: pi`; `law: p` is `mode_unsupported(steady, proportional_only)`. Q5.R9's
  inequalities are read at the certificate tolerance of the signal each bounds. The verifier's row
  `phase_admissibility.<pid>.controller_regime` judges the claimed regime's equation and inequality from `x`. A `pv` on a derived quantity of a
  dormant stream is `inactive_phase_read`. Q5.R9's attempt count holds for one loop." A move of one controller clears the others' visited
  regimes; a repeated joint regime ends the search.
- **D11:** "`port` names an energy port. A connection with an end that declares no interval, and a `work-v1` connection, have no row.
  `zero_flow` is read before |Q| <= tau_Q. Curves exist for a `VERIFIED` run only."
- **D12 and the catalogue:** "names are bound by the use".
- **D13:** "`model.id` of a template instance is `template`. A template's convention, component set, thermal coordinate, phase-order keys and
  default method equal the outer revision's; its definitions and reaction sets are a subset, by id and body; else
  `construct_unavailable(template_<member>:<instance>)`. Depth above 8 is `construct_unavailable(template_depth:<instance>)`; a parameter not
  exposed is `parameter_unsupported`. `sources` holds one row per template instance. A flattened revision never lowers to v1. The
  certificate judges the flattened revision. A bundle embeds no template: a replay without it is `inspected`."
- **New codes and ids:** `expression_kind_mismatch`, `controller_regime_changed`, `controller_regime_open`, `controller_regime_unknown`,
  `controller_tolerance_missing`; check ids `signal`, `sink`, `controller_regime`.

### 2. D10, dormant probes (F6-FIX S4)

"A derived probe that reads a dormant stream is refused `inactive_phase_read`, whether it serves a `pv` or a parameter."

### 3. D10, sinks (F6-FIX-4)

"The rows compared for a connection are those of the unit it sinks into and of the units without a parameter sink."

### 4. The second start (SCALE-A)

"When the first solve of a v2-compiled run ends `STAGNATION`, `LINE_SEARCH_FAILED`, `BOUND_BLOCKED` or `BUDGET_EXHAUSTED` and its start
discarded an outlet state for a declared tear, the route makes one more pass of the same propagation, each tear at that discarded state, on a
fresh compile, and solves once with its own attempt budget. The second result is used only when it converged; otherwise, also when the pass
moves nothing or is refused, the run reports the first, unchanged. A run whose first solve converges is never touched. Phase decisions
(`ACTIVE_SET_CYCLING`, `ATTEMPTS_EXHAUSTED`) and refused evaluations get no second start. Limit in 0.7: no bundle, certificate or state member
says which start was used."

### 5. E-F6-15

E-F6-15 is met at slopes 0.564 (compile) and 1.261 (iteration) against 1.3 at c3f87cdc4, and 0.598 and 1.254 at the merged head
(a44509379); the margin is thin and rests on N = 100.

### The note beside Q5.R9

"The attempt count holds for one loop. With several, a move of one controller clears the others' visited regimes, and a repeated joint regime
ends the search `ACTIVE_SET_CYCLING`; each phase-set change also costs an attempt of the policy's budget (5)."

## Amendment 13: the dynamic members, as ADR 0066 Amendment 1 has them (2026-12-24)

**Status: Accepted, 2026-12-24** (the user, card `ofs-08-f7-adr-0066` A, signed 2026-12-24T14:27:40Z; ADR 0066 Amendment 1, A-3 and A-5; `docs/design/F7-refresh.md`
section 7). It changes no steady unit.

- **D1.** In dynamic mode a contribution has `differential_pairs`, `discrete_states`, `event_functionals` and `transfers`, all `()` by default. A non-empty
  `transfers` or `zero_holdup_forms` is refused `construct_unavailable(<construct>, X26)` until X26.
- **D2.** `state_points[].amounts` gains `{holdup: <cv>}`: the volume's `~N` columns in carried order; extensive outputs of such a point are contents (J, m3).
- **D7.** Zero-holdup forms are X26's, not TX's: F6's grammar stands, and a run in which a volume empties ends at its drain event.

## Amendment 14 (Accepted, 2026-12-24, LINE08-X13): points with a conserved basis, and the index `node`

**Status: Accepted, 2026-12-24** (the user, card `ofs-08-x13-adr-0082` A, no note, signed 2026-12-24T19:42:44Z; ADR 0082, which has the full text, the rejected alternatives and the
exit tests). It changes no result of an existing unit.

- **D2, D6** (ADR 0082 D1). `state_points[]` gains the optional member `basis: "elements" | "references"`; omitted, nothing changes and no manifest changes a byte. Such a point
  receives the connections of its inlet port one by one and sums them exactly.
- **D2, D4, D6** (ADR 0082 D3). The manifest gains `nodes: {parameter, per}` and the index `node`, with ids `[<k>]` and `#<point>.<k>`; `state_points[].amounts` gains
  `{reacted: {port, extent}}`, inlets plus stoichiometry times extents.
- **D7** (ADR 0082 D4). `labels[].field` admits `xi` and `x`, with `variable` and the label `zero` only.

### Notes to Amendment 14 (2026-12-25, D08-X13-R5; `docs/derivations/X13-rulings.md`)

**Status: Accepted, 2026-12-25** (the user, card `ofs-08-x13-amendment` A, text of 24447c857): 14-1 and 14-2.

- **14-1** (D7; R-1233, R-1255). A label determines a variable that dormancy leaves undetermined. A label `zero` on an owned variable `x` that a specification fixes is void in that
  specification set: the specification stays, and the row that the label would have replaced serves the unit's next label in declaration order, also in its next form. A label on `h` or `T`
  follows the rule C5 of D7 unchanged: there the specification's row leaves, and the unit's own row stays.
- **14-2** (E-F6-9; R-1234). Every pattern stays judged (7-2). A failure may stand only as a **registered exception**: named by unit, pattern, specification set and failing clause in the coverage test,
  which asserts exactly that failure; admitted only if (a) the unit's mole rows exclude the pattern at every solution, (b) the failing evaluation follows from 7-1 itself, so that no choice of
  trigger removes it, and (c) a test shows that a run presented with it ends in a refusal or a failed certificate. One is registered: outlet dormant and an inlet flowing, `std.gibbs_reactor`
  and `std.equilibrium_reactor`, clause "evaluations with a label input": the point's amounts are the inlets', and it reads the outlet's ĥ, which 7-1 labels.

## Amendment 15 (Accepted, 2027-01-02, X28F): the third start and the last start

**Status: Accepted, 2027-01-02** (Decision Desk `ofs-09-solver-core`, option A, signed by the user 2027-01-01; merged after CI 53295556572; X28F; `docs/design/X28F-bound.md` sections 4.1 to 4.4 and 8; R-1474, R-1475, R-1476). It changes no result of a run that converges at its first, its second or, with a `std.cstr`, its third start.
The repair X28F-F4 of the same package (R-1473) is not part of it and can: where the verifier's residual refuses a state, `certificate_id` and `target_state_sha256` name that state now, also for a converged solve whose certificate is `FAILED`.

*Item 4 of Amendment 12 continues:* "When the second start gave no converged result and the first start discarded the state of a tear, a third start follows, with the tears empty (X13-rulings 12), for every flowsheet.
A converged result of the third start has the notice `empty_start_used`, unless the flowsheet has a `std.cstr` (these had this start, without a notice, in 0.8.0). When the first solve ended `BOUND_BLOCKED` and no start converged, or when it was refused `reactivation_seed_unavailable`, one last start follows, with or without a tear: the first start's state on a fresh compile, with K03 5.3 (f) and (g) and the next rule.
A result is used only when it converged, and that of the last start then has the notice `last_start_used`; else the run reports the first, or its refusal, unchanged."

*D9 continues:* "In the last start the open assignment stands where it is of the held set, the flash of the routed point finds a proper part of that set, and the flash's least tm is below -1e-12 and within its tolerance (`near_threshold`, at most 1e-8 in size). The stability test at closure judges the set.
Where this is so at the end, the point's stability entry takes the flash's tm and `near_threshold`, so the certificate has that limitation; its status does not change."

- The outcomes that lead to a later start stay those of Amendment 12. `start_source` keeps its two values.
- The third start drops the values of the hint. A flowsheet with several steady states may end at another one than the hint meant; only a run that failed before can.
- The last start makes no propagation and keeps the hint. (f) and (g) are on in no other start. Card `ofs-09-solver-core`, signed A by the user on 2027-01-01, approves it (X28F-WO3).
- A first solve that is refused has the last start only, no second or third one, and only when `reactivation_seed_unavailable` is every refusal's code. The same card approves it, with the rule on D9 (X28F-WO4).
- Why the held set answers: tm < 0 says that the flash's smaller set is not stable, and that the phase it left out belongs there. The flash leaves it out because tm is within its tolerance. Nearer to 0 than 1e-12 the sign of tm is rounding. Where the flash is sure, adds a phase or finds another one, its own routing stays.
- Such a result can be `VERIFIED`, always with the limitation `near_threshold` on `phase_admissibility.<point>.stability`: the number of phases is decided within the tolerance (ADR 0007 D2.4).
