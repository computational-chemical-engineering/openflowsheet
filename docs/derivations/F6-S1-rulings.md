# F6-S1 rulings: configuration source, v2 identity in the backend, point inputs, specification rows

Design lane (`architect`), 2026-11-30, brief `docs/briefs/LINE07-F6-D1.md`, base `wp/F6` 4420c4f6. Rules the four open
points of `docs/F6_DECISIONS.md` F6-S1-2, F6-S1-5, F6-S1-6 and "Not built: specification rows", before SL-15.
Authority read: ADR 0065 (Proposed) D2, D3, D4, D6, D8, D16; ADR 0062 D7, D10, D11; ADR 0002 D2.5 (as quoted in
`compile/casadi_backend.py`); sheet `docs/derivations/F6-std-seed.md` §3 (C1, C3, C8), §4.1, §4.8; `wp/F5`
`docs/derivations/FB04-registration.md`; code `units_v2/{compile,points,types,manifest,binding}.py`,
`compile/{spec,structure_v2,casadi_backend}.py`, `material/{vid,model}.py`, `schemas/{model-manifest-v2,
process-revision-v2,specification-v2,quantity}.schema.json`.

## 0. The answer

1. **Unit and tolerance stay out** of the hashed `configuration` (F6-S1-2 as built). D3's text is amended to the exact
   drop list; a specification's tolerance never sets a scale.
2. **The inert override is rejected.** The `ProblemSpec` carries D3's `sources` (`structure_sources`, absent on every
   v1 spec) and the backend (and the parametric twin) compute the v2 `model_version` from the spec. Built at SL-17's
   start.
3. **Point inputs are named explicitly** (new optional `inputs` member of a D2 state point): each spec value comes
   from `{port}` (a slot of a port of the point's side) or `{variable}` (a unit-owned `x[<name>]`). A value that is
   not a slot (another point's output, a parameter, a specification value) reaches a point only through an owned
   `x` variable and a tie row. D4's id rule is unchanged (`<instance>~x[<name>]`). The turbine's `isen` takes
   `[{variable: isen_s}, {port: outlet}]` with the row `tie_isen_s`: x[isen_s] - Ṡ(in) = 0.
4. **Specification value `<S>~p`** (field `p` without an index, owner the specification id), **row `<S>#spec`**:
   target - `<S>~p` = 0. Only `{variable}` targets with `role: fixed` and a `value` are lowered now; every other form
   is refused typed. **Premise correction:** FB-04's P_out is the turbine *parameter* (sheet §4.8, FB-04 case table),
   not a specification. Specification rows are still on SL-15's path, for another reason: the feed's amount n_H2O
   (sheet §4.1 `n_spec` "per amount index") has no representation as a D2 parameter (parameters are scalar, D11
   instance quantities are scalar), so it is a fixed specification on the feed outlet's `n` slot.

## 1. Problem and scope

In scope: the four rulings, the ADR 0065 amendment text they need (§5), what SL-15's brief must say (§6), work orders
(§7) and gates (§8). Out of scope: C3's derived-target rows and their XP points (W5b), energy and signal targets and
the specification sink (F6-WO7), dynamic specifications (ADR 0066), the v2 certificate's design (SL-17, D-S6), the
registered v2 solve policy (SL-18), inequality specifications and objectives (F7, 0.8).

## 2. Constraints and invariants

- **Identity.** No released number, hash or replay moves; F0 passes on every commit. v1 specs and the v1 path stay
  bit-identical (`model_version`, `constants_sha256`, every v1 module's behaviour). Moves of v2-only or unreleased
  digests (the v2 compiler self-hash, a served digest) are registered in the same work order.
- **`model_version` is structure.** It keys warm starts and sparsity reuse (D3's departure note); it moves on a
  change of rows, ids or what selects them, never on a pinned value (that is `constants_sha256`). ADR 0002 D2.5: the
  compiler assigns it *from the spec*, so a structural change cannot leave the identity behind.
- **Ids are opaque** (R-019): production renders ids and never parses them; consumers classify a row by the compiler's
  row map or `EquationSpec.origin`, never by splitting its id.
- **Point inputs are variables.** `ProblemSpec.validate` (`compile/spec.py:188`) admits only variable ids as block
  inputs, and every standalone point evaluation (F5's attempt loop, D6's dormancy test, the verifier) reads point
  inputs from the state vector x.
- **Dormancy.** A point is dormant iff its input *amounts* are all `+0.0` (D6, C4); a row that reads a dormant point
  through `point_output` or `amount_weighted` gets `+0.0` labels with derivative `+0.0`. C8: the isentropic point takes
  the extensive (Ṡ, P), no Ṡ/ṁ quotient.
- **Sign convention** of every pinning row: the pinned quantity minus its value (as FEED-P, MCH-P).

## 3. Rulings

### R1 (F6-S1-2): `unit` and `tolerance` out of the configuration source

**Decision.** Keep F6-S1-2's rule unchanged: the configuration document drops `revision_id`, `parent_revision`,
`content_hash`, `title`, `description`, `provenance`; reduces each instance parameter to its `kind`; drops each
specification's `value`, `bounds`, `unit`, `tolerance`, `provenance`, `notes` (its `id`, `target`, `kind`, `role`
stay). Additional invariant: in a v2-compiled problem a specification's `tolerance` (including `scale`) sets no row or
column scale; scales come from the registered policy by kind (ADR 0063 D6), and the tolerance is read only by the
verifier.

**Reason.** v1's rule (`models/revision_flowsheet.py` `configuration_sha256`) keeps only what selects rows or ids; a
v1 specification contributes nothing but its routing. The `unit` only expresses the value, which enters
`constants_sha256` in SI after ADR 0016 D5's reader; with `kind` kept, the unit selects nothing. The tolerance is an
acceptance criterion of the verifier, not an input of any residual; its identity is the revision's `content_hash`,
which the run manifest references. Keeping either would move `model_version` on an edit that leaves the compiled
problem identical (re-expressing 75 kPa as 75000 Pa, tightening a tolerance) and so break warm starts and sparsity
reuse for nothing. The instance-parameter rule already drops `unit`; keeping it for specifications would be
inconsistent. The `scale` invariant is what makes "tolerance out" sound: were `scale` a row scale, a tolerance edit
would change the numerical problem without moving any identity but the revision's.

**Rejected.** Keep both (D3's literal "every pinned numeric value removed" keeps `tolerance`, being not pinned, and
also keeps `content_hash` and `revision_id`, which move on every edit). Keep `tolerance` only (no consumer of
`model_version` needs it). D3's text is amended to the exact rule (§5, 6-2); its anchor `revision_flowsheet.py:925-945`
is stale (the function is at :1042) and is replaced by the function name.

### R2 (F6-S1-5): the spec carries the v2 sources; no override

**Decision.** `ProblemSpec` (`compile/spec.py`) gains `structure_sources: tuple[tuple[str, str, str], ...] | None =
None`. The v2 compiler sets it to its sorted `sources` (and `label` as today). `CasadiCompiledProblem` and the
parametric twin (`casadi_backend.py:347`, `:741`) keep their v1 lines untouched and add one branch: when
`spec.structure_sources is not None`, `model_version = model_version(spec.label,
document_sha256(structure_document_v2(spec.variable_ids, spec.equation_ids, spec.parameter_ids,
spec.row_accumulation, spec.structure_sources)))` through one helper in `compile/structure_v2.py` that both call.
`ProblemSpec.validate` refuses (ValueError) a spec with sources whose `label` is not `FSR2-` + the `configuration`
source's sha[:12], or that lacks exactly one `compiler`, one `configuration` and one `data_lock` source.
`CompiledUnitsV2.sources` is removed (one place of truth: `spec.structure_sources`); `CompiledUnitsV2.model_version`
stays, and must equal the backend's.

**Reason.** The identity stays computed from the spec's own ids (ADR 0002 D2.5), so a permuted or edited id list
cannot keep a stale version; the twin, built from the same spec, agrees with the base by construction; no call site
(route, studies, reopen attempts) threads an extra argument. v1 specs have no sources, so their branch, digest and
bytes are unchanged.

**Rejected.** (a) The default, an optional inert `model_version` argument of `compile_problem`: a caller-supplied
string is unchecked against the spec; at a reopen (S-3, two or more attempts, one compile each) passing the previous
attempt's version is a silent identity error, and `_check_context` would then accept a context pinned to the wrong
problem; the twin computes its own version "exactly as the base", so the override would have to be threaded into
every study call site or base and twin disagree. (b) The backend computing the sources itself: it would import the
v2 compiler, the registry and the revision (layering). (c) Replacing `metadata` after construction: two identities of
one problem exist in the process.

### R3 (F6-S1-6): explicit point inputs; non-slot values through owned `x` variables

**Decision.** A D2 state point may declare `inputs: [source, source]`, parallel to `spec`; `inputs[i]` supplies
`spec[i]`. A source is `{port: <name>}` (that material port's one connection's single-valued slot for the quantity:
`T`, `P` or `h`) or `{variable: <name>}` (a declared internal variable). Omitted means `[{port: a}, {port: a}]` with
`a` the `amounts` port: exactly F6-S1-6's binding, so every existing manifest is unchanged. Any value that is not a
slot reaches a point only through an owned `x` variable pinned by a tie row of the unit. D4 is unchanged: the
variable is `<instance>~x[<name>]`; the std seed names it `<point>_<quantity>` and its tie row `tie_<variable>` (a
convention: the compiler binds by the explicit name, never by the pattern).

The turbine (and in W5b the pump and compressor): `isen` = PS with `inputs: [{variable: isen_s}, {port: outlet}]`;
`x[isen_s]` (kind `entropy_flow`, W/K); row `tie_isen_s`: x[isen_s] - Ṡ(in) = 0, where Ṡ(in) is the `in` point's
`point_output("entropy_flow")` (readable at any slot; `+0.0` at dormancy, so x[isen_s] = `+0.0` and the row stays
regular). The feed under `thermal_spec: T`: point `feed` = TP with `inputs: [{variable: feed_t}, {port: outlet}]`;
`x[feed_t]` (kind `temperature`); row `tie_feed_t`: x[feed_t] - p[t_spec] = 0.

**Reason.** Block inputs must be variables, and every consumer that evaluates a point outside the backend reads its
inputs from x; an owned variable keeps all of them unchanged (`StateInputs` holds variable ids only). The
explicit source makes the outlet pressure of `isen` a declared fact: under the brief's implicit default, a missing or
misspelt variable would fall back to the amounts port, i.e. P_I, putting the isentrope through the inlet state and
giving W = 0, the dead turbine that FB04.A5 warns satisfies the energy check exactly. `{port: outlet}` needs no extra
variable because the outlet's P slot already is one. The tie row is linear and well scaled; its cost is one variable
and one row per machine.

**Rejected.** (a) The brief's default with both inputs as owned variables (`x[isen_s]`, `x[isen_p]`): the P tie buys
nothing. (b) Implicit binding by the name pattern `x[<point>_<quantity>]`: silent fallback, above. (c) A point output
as another point's input (block composition): `StateInputs` are variable ids; the attempt loop, the dormancy test and
the verifier would each have to evaluate `in` before `isen`, a change across F4, F5 and verify. (d) Parameters as
block inputs (`{parameter}` source): the same consumers would need the parameter values beside x; the tie variable
costs less. (e) The classic TP isentropic row (owned T_s, row Ṡ(T_s, P_O) - Ṡ_in = 0): at C = 1 TP does not fix a
two-phase state, and FB-04's isentropic state is wet (β_V = 0.886). (f) An intensive ŝ tie: the quotient Ṡ/ṁ, or
the row ṁ ŝ - Ṡ, loses rank at dormancy (C8, edit B-6).

### R4 (specification rows): `<S>~p`, `<S>#spec`, `{variable}` targets only

**Decision.** A specification `S` with `role: fixed`, a `value` and a `{variable: <vid>}` target compiles to:
parameter `<S>~p` = the value in SI (ADR 0016 D5's reader); row `<S>#spec` with residual `x[<vid>] - <S>~p`, the
specification's `kind`, algebraic accumulation, empty raw-read set, origin `specification#variable`. Specification
rows follow every unit row, and specification parameters every unit parameter, both in the revision's
`specifications` order. Checks at compile, refusals collected with the others: `<vid>` not a variable of the problem
`specification_target_unknown`; kind not the variable's (connection slot kind from the layout, owned kind from
`OwnedVariable`) `quantity_kind_mismatch`; a second fixed specification on the same vid `specification_conflict`
(catalogued args, naming both). Refused at admission (`units_v2.binding`) until their work orders: `role` other than
`fixed` `specification_role_unsupported(S)`; `bounds` `construct_unavailable(specification_bounds:<S>, F7)`;
`{derived}` `construct_unavailable(derived:<id>, F6-WO5)` (sheet C3); `{energy}`, `{signal}`
`construct_unavailable(energy:<c> | signal:<c>, F6-WO7)`; v1's target form
`construct_unavailable(specification_target:legacy, F6-WO6)`; a `unit` whose conversion needs a molecular weight
`specification_unit_unsupported` (a `{variable}` target names no component, and the vid is never parsed).

**Ids.** `p` with one index is a unit parameter (`<U>~p[<name>]`); without an index it is a specification's value,
owned by the specification id, as `Q` and `W` without an index are a connection's and with one a unit's. Revision ids
are unique per kind only (`revision_v2/validate.py:164`), so an instance and a specification may share an id; the
index count keeps `<U>~p[x]` and `<S>~p` distinct strings. A row `<S>#spec` cannot equal a unit row `<instance>.<row>`
(an instance path and a row name hold no `#`). A specification sink (D10, WO7) later replaces `<S>~p` by the signal's
`~s`; C3's XP point and its X input reserve the shapes `<S>#xp` and `<S>~x` (W5b rules them).

**Reason.** A pinned value is a parameter (in `constants_sha256`, available to sensitivities); its owner is the
specification, which is a revision object, not a unit. Index-count classification follows D7's own precedent and
needs no new field token.

**Rejected.** The F6-S1 default `p[<S>]` "owned by the revision": there is no revision owner uid, and any reserved
owner token is a legal instance id, so `<reserved>~p[<S>]` can equal an instance's parameter id. `<S>~p[value]`: an
instance with the specification's id and a parameter named `value` collides. A bare row id `<S>`, or `spec:<S>`:
both can equal `<instance>.<row>` because the uid alphabet holds `.` and `:`. Routing each specification to a unit as
v1 does (R5 pins): couples revision objects to unit builders that v2 units no longer have.

## 4. FB-04 under these rulings (the counts SL-15 checks)

Variables (9): the two connections' slots `n[H2O]`, `h`, `P` (6); `feed~x[feed_t]`; `turbine~x[isen_s]`;
`turbine~W[work]` (the `work` port is unconnected, D4). Rows (9): feed `feed_p` (FEED-P), `feed_h` (FEED-h, T-form),
`tie_feed_t`; the amount specification `<S>#spec`; turbine mole (one, C = 1), `mch_p` (P_O - p[p_spec]),
`mch_energy`, `mch_work` (turbine form W - η (Ḣ^isen - ṁ_I ĥ_I)), `tie_isen_s`. Parameters (5 = 4 unit + 1
specification): `feed~p[t_spec]` = 623.15 K, `feed~p[p_spec]` = 3.0e6 Pa, `turbine~p[p_spec]` = 7.5e4 Pa,
`turbine~p[eta]` = 0.85, `<S>~p` = 100 mol/s. Points: `feed` (TP), `in` (PH), `isen` (PS). Row names here are the
manifest spellings this ruling fixes for SL-15 (the sheet's labels FEED-P etc. are not in the name alphabet).

## 5. ADR 0065 Amendment 6 (ready to paste; the ADR stays Proposed)

**Header, "Amends" list, add:** "- `compile/spec.py` `ProblemSpec`: optional `structure_sources` (Amendment 6, D3);
absent on every v1 spec, whose `model_version` is computed as before."

**6-1, D2.** Replace the `state_points` row's content cell by: "`[{id, side, amounts: {port} \| {rows}, spec:
[[quantity, kind], [quantity, kind]] (quantities from {T, P, h, s, v, beta}, kind `molar`, `specific` or
`extensive`; `extensive` is the quantity at the point's amounts, e.g. (Ṡ, P), sheet C8), inputs?: [source, source],
candidates: "method", outputs: [vocabulary item…], formulation: "procedural"}]`; `inputs[i]` supplies `spec[i]`:
`{port: <name>}` (that port's one connection's single-valued slot of the quantity, whose quantity kind must equal the
spec entry's) or `{variable: <name>}` (a declared internal variable); omitted = `{port: <amounts port>}` twice. A
value that is not a slot (a point output, a parameter, a specification value) reaches a point only through an owned
`x` variable and a tie row (Amendment 6)." Append to "Validation": "`inputs` has two entries; a `{port}` source
names a material port of the point's side and a quantity in {T, P, h}; a `{variable}` source names an internal
variable with `field: x` and no `index` whose `quantity_kind` is the spec entry's (T `temperature`, P `pressure`;
h and s with `specific`, `molar`, `extensive`: `specific_enthalpy`, `molar_enthalpy`, `enthalpy_flow`,
`specific_entropy`, `molar_entropy`, `entropy_flow`; v and beta take no `{variable}` source); a point with `amounts:
{rows}` declares `inputs`. The compiler checks a `{port}` slot's kind against the spec entry's and refuses a mismatch
`construct_unavailable(state_point_spec:<q>/<k>, F6-WO5)`."

**6-2, D3.** Replace "sha = `document_sha256` of the v2 revision with every pinned numeric value removed: v1's rule,
`revision_flowsheet.py:925–945`, applied to v2" by: "sha = `document_sha256` of `structure_v2.configuration_document`:
v1's rule (`models/revision_flowsheet.py` `configuration_sha256`: what selects rows or ids, never a pinned value)
applied to v2: `revision_id`, `parent_revision`, `content_hash`, `title`, `description`, `provenance` dropped; each
instance parameter reduced to its `kind`; each specification without `value`, `bounds`, `unit`, `tolerance`,
`provenance`, `notes`. A specification's `tolerance` sets no scale of a v2-compiled problem; it is the verifier's
input, identified by the revision's `content_hash`." After the `model_version` sentence add: "The compiler puts the
sorted `sources` in the `ProblemSpec` (`structure_sources`); the backend and the parametric twin compute
`model_version` from the spec by this formula when they are present, so `compile_problem(spec).metadata.model_version`
equals the compiler's. `ProblemSpec.validate` refuses sources whose label is not `FSR2-<configuration sha[:12]>` or
that lack exactly one `compiler`, `configuration` and `data_lock` source."

**6-3, D4.** After the parameter sentence add: "A `fixed` specification `S` with a `value` has the parameter `S~p`
(field `p` without an index, owner the specification id; with one index `p` is a unit parameter), its value in SI by
ADR 0016 D5's reader, and the row `S#spec`: target − `S~p` = 0, of the specification's kind, algebraic, origin
`specification#<target form>`; specification rows and parameters follow the units' in `specifications` order. A
`{variable: <vid>}` target is lowered so (`specification_target_unknown`, `quantity_kind_mismatch`,
`specification_conflict` at compile). Until their work orders: role other than `fixed`
`specification_role_unsupported`; `bounds` `construct_unavailable(specification_bounds:<S>, F7)`; `{derived}`
`construct_unavailable(derived:<id>, F6-WO5)`; `{energy}`, `{signal}` `construct_unavailable(<kind>:<c>, F6-WO7)`;
v1's target `construct_unavailable(specification_target:legacy, F6-WO6)`; a unit needing a molecular weight
`specification_unit_unsupported`. `S#xp` and `S~x` are reserved for C3. A specification sink (D10) replaces `S~p`."

**6-4, D8.** Append: "An owned variable that is a state point's `{variable}` input is re-seeded at a reactivation from
the value its tie row gives at the opening, before the point that reads it (sheet C6)."

**6-5, D16 (sheet notes; no registered number moves).** "§4.8: the isentropic machines own `x[isen_s]`
(`entropy_flow`) with row `tie_isen_s`: x[isen_s] − Ṡ(in) = 0, and `isen` takes `inputs: [{variable: isen_s}, {port:
outlet}]`; C8 unchanged. §4.1: D2 parameters are scalar, so `n_spec` is not a feed parameter: the feed's amounts are
fixed by `fixed` `{variable}` specifications on its outlet's `n` slots, whose rows are FEED-n:<c> verbatim (C1); the
T-form point `feed` takes `inputs: [{variable: feed_t}, {port: outlet}]` with row `tie_feed_t`: x[feed_t] − p[t_spec]
= 0."

**6-6, exits.** E-F6-2: "and one invalid fixture per `inputs` rule of D2." E-F6-17: "`compile_problem(spec)`'s and the
parametric twin's `model_version` equal the compiler's; neither `model_version` nor `constants_sha256` moves on a
specification's `tolerance`, or on its `unit` with the value re-expressed to the same SI double; `constants_sha256`
moves on its value."

**Review table row:** "| Amendment 6 (2026-11-30) | 6-1 (D2 `inputs`), 6-2 (D3 configuration rule; sources in the
spec), 6-3 (D4 specification value and row), 6-4 (D8), 6-5 (D16 sheet notes), 6-6 (E-F6-2, E-F6-17); ruling note
`docs/derivations/F6-S1-rulings.md`. |"

## 6. What SL-15's brief must say

1. Split: **SL-15a** (framework, Opus, about 80k): R3's `inputs` (schema, manifest validation, compiler resolution
   with the slot-kind check) and R4 (vid `p` without index, `tests/f2/vid_parse.py` and E-F2-5's generator extended,
   `SpecificationRow` resolution and refusals in `units_v2/binding.py`, lowering in `compile_units(...,
   specifications=())`). Then **SL-15** (`std.feed`, `std.sink`, `std.turbine`, FB-04) as planned.
2. `SpecificationRow(id, target, kind, value)` (value in SI) lives in `units_v2/types.py`; `binding.py` builds them
   (it is outside `COMPILER_MODULES`, so importing the ADR 0016 D5 reader there moves no compiler hash).
3. Manifests per §3 R3 and §4: names in the alphabet `^[a-z][a-z0-9_]*$` (`p_spec`, `t_spec`, `eta`, `feed_t`,
   `isen_s`, rows as in §4); `in`'s outputs include `entropy_flow`; P's spec kind spelled `specific` as in
   `tests/f6/probe_units.py`.
4. `benchmarks/f5/fb04/revision.json`: the feed's T and P and the turbine's P_out and η as instance parameters; one
   specification `{variable: <feed outlet n[H2O] vid, as its layout renders it>}`, `molar_flow`, `mol/s`, 100,
   `tolerance: {absolute: 1e-9}`, `role: fixed`. No other specification.
5. Seeds: the turbine's `initialize` returns `x[isen_s]` = Ṡ at the inlet state, the feed's `x[feed_t]` = t_spec; with
   S-3's start P_O = P_I, `isen` then sits at the inlet state ({VAPOR}), as FB04.A7 expects.
6. Kind `entropy_flow` (W/K, dimension (2, 1, -3, -1, 0, 0, 0)): a manifest string only; not added to
   `quantity.schema.json`. If a consumer on SL-15's path refuses it, add it beside `enthalpy_flow` in that consumer's
   table in one isolated commit (F0 PASS). Column and row nominal for SL-15's solve: `scales["heat_rate"] /
   scales["temperature"]` = 1.0e3 W/K.
7. Do not assert `compile_problem(spec).metadata.model_version` in SL-15 (R2 lands in SL-17).
8. Gates G1, G3, G4 below, besides SL-15's row (FB04.A1 to A4 at SL-01's tolerances) and the rules' surface suites.

## 7. Work orders (dependency order)

| WO | Where | Content | Acceptance |
| --- | --- | --- | --- |
| R0 | orchestrator, docs | Paste §5 into ADR 0065; DECISION entries in `docs/F6_DECISIONS.md` (F6-S1-2 confirmed, F6-S1-5 superseded, F6-S1-6 and spec rows ruled) | none (docs) |
| R1 | SL-15a | `inputs`: `schemas/model-manifest-v2.schema.json` (closed source objects), `units_v2/manifest.py` rules, `compile._point_inputs` per entry with the kind check | G3 (a), (g); `tests/f6` passes; probe-unit problems keep every variable, equation and parameter id and every block input (only the `compiler` source moves); a served-digest move registered |
| R4 | SL-15a | Specifications: `material/vid.py` `p` shape (0 or 1 index), vid_parse, binding resolution and refusals, `compile_units` lowering | G1, G4 |
| R3 | SL-15 | `std/{feed,sink,machines}.py`, manifests, bases entry, `revision.json` | G3 (b) to (f); SL-15's row |
| R2 | SL-17, first commit | `structure_sources` in spec, backend and twin branch, validate, `CompiledUnitsV2.sources` removed | G2 |
| R5 | W4b | D8 re-seed of owned point inputs | a dormant-to-flowing reopen of the turbine re-seeds `x[isen_s]` before `isen` is evaluated; F6S.A11 |

## 8. Verification gates

- **G1 (R1).** On the FB-04 revision, `configuration_sha256` is hex-equal after (i) the specification's tolerance
  changes to `{absolute: 1e-6, relative: 1e-8, scale: 50}`, (ii) its unit and value are re-expressed so the reader
  returns the same SI double (the test asserts the double first), (iii) an instance parameter's unit is re-expressed
  likewise; it differs after (iv) the specification's kind and target change, (v) its role changes, (vi) its id
  changes. Under (i) and (ii) `model_version` and `constants_sha256` are also unchanged.
- **G2 (R2).** FB-04: `compile_problem(c.spec).metadata.model_version == c.model_version`, and the parametric twin's
  equals the base's (string equality). A v2 spec with two variable ids swapped gives a different backend version. A
  spec with sources and label `"x"` is refused by `validate`. Every v1 spec has `structure_sources is None`; F0 PASS
  (nine checks) and the backend and compiler suites pass unchanged.
- **G3 (R3).** (a) E-F6-2: one invalid fixture per new D2 rule (five), each refused at registration. (b) FB-04
  compiles to 9 variables and 9 rows (§4); `isen`'s block inputs are exactly (inlet `n[H2O]`, `turbine~x[isen_s]`,
  outlet `P`). (c) Every row at the registered closed-form state, including both tie rows: |r| ≤ 1e-12 x the largest
  |term| (class R). (d) After the solve: FB04.A1 (β within 1e-10), A2 (ĥ_O within 1e-5 J/kg), A4 (W within 1e-9
  relative, W < 0). (e) Mutation `isen` inputs `[{variable: isen_s}, {port: inlet}]`: W = 0 within (S) and A4 fails.
  (f) S-3's perturbed start solves as SL-15's row states. (g) A `{port}` source with (h, molar) on an `h_mass` port is
  refused `state_point_spec:h/molar`.
- **G4 (R4).** FB-04's specification gives row `<S>#spec` and parameter `<S>~p` = 100.0; solved n within 1e-12 x 100
  of it. Value 100 → 120 mol/s: `model_version` unchanged, `constants_sha256` changed. One test per refusal code of
  §3 R4. vid_parse: `<S>~p` round-trips as (owner S, field p, no index); E-F2-5's injectivity holds with
  specification-value ids in the generator, including an instance and a specification sharing an id.

## 9. Risks and open questions (each with a default)

1. **Feed amounts as specifications, not indexed parameters** (user preference; the sheet's author may prefer
   indexed parameters, which need D2 `parameters[].index` and a D11 change to instance quantities). Default: as ruled
   (6-5); FEED-n's mathematics and F6S.A1's numbers are unchanged.
2. **Consumers of `entropy_flow`** (fact: the run report's SI-unit table, the v2 certificate's row tolerance).
   Default: add the kind where refused (§6 item 6); D-S6's row tolerance for that kind τ_E / `scales["temperature"]`.
3. **Served digest** (fact: whether `model-manifest-v2.schema.json` is in D_15). Default: register the move by the
   `without_<pkg>` pattern in R1.
4. **Legacy targets in v2-compiled revisions** (preference: refuse for good once the v1 adapter maps them to
   `{variable}`/`{derived}`, or lower them). Default: refused until F6-WO6 rules.
5. **Non-square v2 problems** (fact: a missing or surplus specification now reaches the compiler). Default: SL-17's
   route compares counts before the backend and refuses `specification_missing` naming the variables a maximum
   matching of the structural pattern leaves unmatched, or `specification_conflict` when rows exceed variables
   (DECISION in SL-17).
6. **C3's ids** (`<S>#xp`, `<S>~x`) are reserved, not ruled (W5b).
7. **The SL-15 split** (preference, budget). Default: split as §6 item 1.
