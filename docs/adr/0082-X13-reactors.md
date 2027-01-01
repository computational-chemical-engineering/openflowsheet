# ADR 0082: Interface additions for equilibrium and kinetic reactors (X13)

**Status:** **Accepted, 2026-12-24** (the user, card `ofs-08-x13-adr-0082` A, no note, signed 2026-12-24T19:42:44Z, with the defaults of X13-Q1 to Q3: `std.equilibrium_reactor` is in 0.8; heat capacities above
1000 K are not in 0.8; orders between 0 and 1 and negative orders are refused). Proposed 2026-12-24 (design lane, `specifier`, brief `docs/briefs/LINE08-X13-ADR.md`; decision
request `docs/briefs/LINE08-X13-CARD.md`). The work orders merge into `main` after their gates and review.
**Specification:** `docs/derivations/X13-spec.md` ("the spec"): equations, algorithm, registered values, assertions X13.A1 to A36.
This ADR fixes only the interfaces the spec's section 8 (F1 to F8) asks for. Where the two differ on an interface, this ADR holds.
**Amends** (amendments appended there on 2026-12-24; no earlier text is edited):
ADR 0061 D12 (Amendment X13-A1); ADR 0062 D1, D5, D13 (Amendment X13-A1); ADR 0064 D1, D8 (Amendment 12); ADR 0065 D2, D4, D6, D7 (Amendment 14).
**Scope:** steady units `std.gibbs_reactor`, `std.equilibrium_reactor`, `std.cstr`, `std.pfr` on `h_mass`. The spec's section 10 stays out.
Line numbers are those of `wp/X13` at 04790711e.

## Context

The kernel of the spec's 2.4 exists in `src/openflowsheet/reaction/` and nothing imports it. The route from a revision to a unit
cannot carry a reactor for six reasons, read in the code:

- a point reads one connection (`units_v2/compile.py:349-353`, `_one_connection`); a reactor has many inlets;
- a point's amounts are variable ids (`material/model.py:257`, `StateInputs.n`); a node of a plug flow has n_I + N ξ, which is no variable;
- `FlashBasis` (`phase/types.py`) has molar masses only. ADR 0064 D8 says R ≠ ∅ is refused; the code has no way to state R at all;
- rows, variables and points have no index of numbers (`schemas/model-manifest-v2.schema.json:229`, `:457`), and `x`, `xi` take one index (`material/vid.py:89`, `_OWNED_SHAPE`);
- a label row writes `h` or `T` only (`units_v2/types.py:145`);
- a reaction set with `kinetics` is refused whatever its kind (`units_v2/binding.py:298-307`), and no kinetics kind is registered.

## Decisions

### D1. A point's conserved basis (F1; ADR 0065 D2, D6)

- **Manifest.** `state_points[]` gains the optional member `basis: "elements" | "references"`. Omitted: A = I, R = ∅, as now. The member is
  never written for its default, so no existing manifest changes a byte.
- `"elements"`: A is the element matrix of the side's records, R = ker A. `"references"`: R is the span of the instance's reactions
  (`UnitBinding.reactions`, ADR 0065 Amendment 9-1), A any rational basis of its left null space.
- **Registration rules** (one invalid fixture each): `basis` needs `amounts: {port: <inlet port>}`, `inputs`, `candidates: "method"` and a
  spec of (T, P) or (h `specific`, P); `"references"` needs the manifest's `reactions` member.
- **Type.** `StatePointRequest` gains `basis: Literal["elements", "references"] | None = None`.
- **Amounts of a many port.** For a point with `basis`, or with D3's `reacted` amounts, `{port}` names all connections of the port, in the port's order. `StateInputs.n` is
  replaced by `inlets: tuple[tuple[str, ...], ...]`, one tuple of variable ids per connection in the substream's carried order, and
  `extents: tuple[Extent, ...] = ()` (D3). The point receives the inlets one by one and forms their sum itself, exactly for a `basis` point (spec 2.2).
  One connection and no extent is today's case, with the same block, ids and order. A many port on any other point stays refused as now.
- **Refusals at binding:** `elements_unknown`, `charged_reaction_unsupported`, `reactions_dependent`, `reactions_not_conservative`,
  `condensed_phase_unsupported`, `component_not_reaction_consistent` (spec section 5), before any evaluation.

### D2. The conserved-basis slot of the phase service (F2; ADR 0064 D1, D8)

- `FlashBasis` gains `reacting: ReactingSystem | None = None` (`openflowsheet.reaction.structure`). `None` is today's service, bit for bit.
- With it set, `flash` and the opened-point route take TP and PH only and answer by the spec's 2.2 to 2.6; the derivatives are those of (2.4). Any other spec,
  and any method without `h_ig`, `s_ig`, `lnphi`, is refused `capability_missing(<unit>, <method>, conserved_basis)` or with the missing `vocab:` clause.
- **Slot limits** (D1's bullet, for such a point): at most E phases at TP and E + 1 otherwise, E the rank of the basis over S+. They limit the result, not the search.
- **Signature, phase ids, screens, closure:** unchanged; `rx` is an ordinary `phase_set` coordinate of `F5-phase-contract-v3`.
- **No answer is typed:** `reaction_equilibrium_not_converged(<instance>, <stage>)`, no state returned.
- D8's sentence "refuses R ≠ ∅ until X13" is replaced by this decision.

### D3. The index kind `node` (F3; ADR 0065 D2, D4, D6)

- **Declaration.** The manifest gains the optional member `nodes: {parameter: <name>, per: <integer ≥ 1>}`. The parameter is `structural`, `integer`
  and has `min ≥ 1`. The length of the index is K = `per` × its value; for `std.pfr` `{parameter: "elements", per: 3}`. One node index per manifest.
- **Use.** `internal_variables[].index` and `rows[].index` admit `"node"` and the pair `["reaction", "node"]`; `state_points[]` gains `index: "node"`.
  A manifest uses `node` iff it has `nodes`. `field: x` admits `node`; `field: xi` admits `reaction` and the pair; no other field takes `node`.
- **Ids.** k is a decimal from 1 to K without leading zeros: `<U>~xi[<r>][<k>]`, `<U>~x[<name>][<k>]`, rows `<U>.<row>[<k>]` and `<U>.<row>[<r>][<k>]`,
  points `<U>#<point>.<k>`. A manifest name has no dot, so `node.7` cannot be a declared point. `x` and `xi` take one or two indices in `vid.py`; the test-only parser of E-F2-5
  proves the rendering injective with them. Order: reactions in the instance's order, k fastest.
- **Amounts of a node.** `state_points[].amounts` gains the form `{reacted: {port: <inlet port>, extent: <internal variable>}}`: n_c = Σ_k n_k,c + Σ_r ν_cr ξ_r, with ξ_r at the point's own
  node when the variable has the pair index. In the request: `("reacted", (<port>, <variable>))`; in `StateInputs`: `extents`, each `Extent(vid: str, stoichiometry: tuple[tuple[int, int, int], ...])`,
  (component position, p, q) for ν = p/q. The map is linear with constant coefficients and the compiler applies it to the value and the derivative, so residual and Jacobian describe one function. A negative n_c is an invalid trial state, never clipped.
- **Inputs of a node.** `inputs: {variable: <name>}` may name a variable with index `node` iff the point has it; the point then reads its own node.
- **Beside F7.** `{reacted: …}` is one more alternative next to F7's `{holdup: …}`; F7's `HoldupDecl`, `differential_pairs` and `TransferDecl` name rendered ids and need no change. A holdup per node (TX, X22) needs
  `N` and `U` with the node index: that is an amendment of theirs on this declaration, not made here.

### D4. Label rows on owned variables (F4; ADR 0065 D7)

- `zero_flow_forms[].labels[].field` admits `"xi"` and `"x"` next to `"h"` and `"T"`; with either, `variable: <internal variable>` is required and the only label is `"zero"`. `ZeroFlowFormInstance.labels` entries become
  `Label(row, field, label, variable: str | None = None)`, one target per label.
- An indexed swap row pairs with a label on a variable of the same index; each member is swapped for its own: `<label row>[<r>][<k>]`: ξ_r,k − 0 = 0. A label row stays out of the declaration and of `model_version`.
- `std.cstr` swaps `rate`; `std.pfr` swaps `colloc`, and in `isothermal` also **`iso` for a zero label on T_R**. The spec does not say the last: at zero flow `iso` reads 0 = 0 and leaves T_R undetermined, so the block would be singular.
  T_R is then reported null with `zero_flow`. `node_h` stays: it is linear and gives H_k = 0 with Q = 0. The equilibrium units need `reactor_dormant` as it is.

### D5. Quantity kind `volumetric_reaction_rate` (F5; ADR 0062 D1)

- X13 adds one kind: `volumetric_reaction_rate`, `mol/(m3 s)`, dimension (−3, 0, −1, 0, 1, 0, 0). It is not summed with any other kind. Admitted input units: `mol/(m3 s)` and `kmol/(m3 h)`, the exact factor 5/18.
- `volume` comes from F7 (`wp/F7`, `units/__init__.py`: `volume`, `time`, `amount`, `energy`). **Merge order: F7-WO1 before X13-WO5.** `wp/F7` is merged into `wp/X13` before WO5 starts. If F7 does not land in 0.8, WO5 takes F7-WO1's one line for `volume` unchanged.

### D6. Kinetics kind `power_law` 1.0.0 (F6; ADR 0062 D5, D13)

- **Descriptor.** F1 kind `kinetics_kind`, id `power_law`, version `1.0.0`, payload `{writes: "source_terms", indices: "any_carried"}`; the payload schema does not change.
- **Body.** New closed schema `schemas/kinetics-power-law-v1.schema.json` for the set's `kinetics` object: `{kind, version, driving: "partial_pressure" | "fugacity" | "concentration", rates: {<r>: {k_ref, T_ref, E_a: Quantity, orders: {<c>: number}, reversible: bool}}}`.
  Kinds: `k_ref` `volumetric_reaction_rate`, `T_ref` `temperature`, `E_a` `molar_enthalpy`. `rates` has exactly the reactions of the set; an order not listed is 0. All members are required.
- **Preview.** ADR 0062 D13's "kinetics bodies" leaves the preview list for `power_law` 1.0.0 only. `expression` bodies stay refused `construct_unavailable(expression:<id>, F6-WO3)`.
- **Binding.** `BoundReaction` gains `kinetics: BoundRate | None = None` (SI values, orders in carried order). The manifest's `reactions` member gains `kinetics?: "required"`; `std.cstr` and `std.pfr` declare it.
- **Refusals.** An unregistered kind or version, and a set with `kinetics` referenced by a unit that does not declare it: `construct_unavailable(reaction_set:<id>, F6)`, as now; kinetics are never silently ignored. A unit that requires kinetics and gets a set without:
  `references_invalid`. Orders: `rate_order_unsupported`; `reversible` without `fugacity`: `rate_equilibrium_inconsistent`.
- `tests/test_f8_fr1.py:175` uses `power_law` as its refused example. It becomes the unregistered kind `probe_unregistered`; the refusal it expects stays the same.

### D7. Absolute entropy in an import mapping (F7; ADR 0061 D12)

- The legacy importer gains the parameter name `standard_entropy` (`J/(mol K)`, `molar_entropy`, at 298.15 K and 1 bar, ideal gas), mapped to `formation[].s`. It is read only for a new profile `x13` (file `benchmarks/x13/components.yaml`, source id `legacy.x13`, 9 records).
- Every other profile that carries the parameter is refused as an unmapped parameter, as today (`records/importers/legacy.py:417`, `:448`), and writes `s: null`. No existing record file, record SHA or lock changes.

### D8. Codes and evidence (F8; ADR 0058 C3, ADR 0064 D7)

- **Thirteen new codes**, with the parameters of the spec's section 5. Refusals: `elements_unknown`, `charged_reaction_unsupported`, `reactions_dependent`, `reactions_not_conservative`, `condensed_phase_unsupported`, `rate_order_unsupported`,
  `rate_equilibrium_inconsistent`, `reaction_phase_ambiguous`, `reaction_equilibrium_not_converged`; check and refusal: `discretisation_unresolved`; notices: `trace_underflow`, `reaction_at_rest`, `steady_state_not_unique_checked` (the last on every kinetic result).
- **Evidence.** A point with `basis` gets in `phase_report.points[]` the member `reaction_equilibrium: {basis_species: [<c>…], accuracy: <σ of 2.4>, near_threshold: bool}`. Other points do not have the member. The flag's meaning is the spec's 2.4;
  it is **not** `phase_stability.near_threshold` of the same point, which speaks of tm (ADR 0064 D7), hence the nesting.
- **Check ids** of the spec's section 4: `conserved_balance.<unit>.<row>`, `reaction_equilibrium.<unit>.<k>`, `rate.<unit>.<r>`, `discretisation.<unit>`.

## What moves and what does not

**Does not move:** residuals, Jacobians, states, verdicts and declaration documents of every existing unit; every record SHA; the metadata documents of v1-compiled problems. The proof is F7-WO2a's: with the source hashes and the module set of the base, all v2 cases are equal in every member.
**Schemas** change by addition only: `model-manifest-v2`, `units`, `quantity`, `solution-certificate` (it holds `phase_report`), one new kinetics schema.

| Work order | Edited, of the pinned sets | Pins it moves |
| --- | --- | --- |
| WO1 | `records/importers/legacy.py` (module of `legacy-yaml`) | built-in `registry_sha256`; the served surface if it lists the profile |
| WO3 | `phase/{flash,types}.py`, `material/{model,point_eval,point_solve}.py`, `units_v2/{types,manifest,compile}.py`; `reaction/*.py` **join `COMPILER_MODULES`**, which is the import closure of `units_v2/compile.py` | `compiler_sha256`; PERF-2 F1 (cold, replay) and F5D certificates |
| WO4 | `registry/builtin/std.json`, catalogue, `units_v2/binding.py`; coverage rows | `registry_sha256`, descriptor count, served tool list and response snapshots. No `compiler_sha256` unless a listed module is touched |
| WO5 | `units/__init__.py`, `schemas/units.json`; `units_v2/{types,manifest,forms}.py` (D4, D6); descriptors | `compiler_sha256`; F1 and F5D certificates; `registry_sha256`, count, served surface; `x04_reference.json` by its own `--emit` |
| WO6 | `material/vid.py`, `units_v2/{types,manifest,forms,compile}.py`; one descriptor | as WO5, without `x04_reference.json` |

FB-04's `BASE_MODEL_VERSION` moves only with a `composed.*` method's module set, not with `compiler_sha256` (measured: F7-WO1 moved it, F7-WO2a did not). Those sets hold `compiled.py`, `material/{phase_id,state}.py` and registry modules, **so no X13 work order edits these files**; if one must, it says so first.
Each re-take is its own commit with the cause (`docs/LINE08_RULES.md`). WO2c (ln φ alone in `cubic.pr-v1`) moves that method's identity and is not part of this ADR.

## Alternatives rejected

- **A sum row per component before the point** (F1), as a mixer would write it: no new form of input, but the sum is made in binary64 and loses the excess that decides the state (ST9, ST10).
- **A separate reaction service** beside `phase.flash` (F2): two routes for signature, opening, closure and evidence. ADR 0064 D8 reserved the slot for this.
- **Owned amounts at every node with tie rows** (F3): C more rows per node (96 nodes and 9 components: 864) for a linear map with constant coefficients.
- **`amounts: {rows}`** for nodes: declared in ADR 0065 D2 and refused in the code (`compile.py:350`); a row is an equation, not a value, and the form says nothing about its derivative.
- **The plug flow as one opaque block:** hides 3N points from the property batch and gives the Jacobian a second path.
- **Node ids with a separator inside one index** (`xi[r1.7]`): a reaction id may hold a dot, so it is not injective.
- **`first_inlet` for T_R** (D4): `mat-v1` carries no T; the label would need a flash at zero flow.
- **Registering `volume` in X13 as well** (F5): the same kind on two branches is a merge conflict in a hashed table.
- **Free `kinetics` bodies checked in code only** (F6): a body that no schema closes enters `content_hash` with its misspellings.
- **Adding s° to the `m01` or `l01` records** (F7): moves the identity of shipped records.

## Exit tests

F0 PASS is implied on each. Values, tolerances and their arguments are the spec's.

| Id | Decision | Test |
| --- | --- | --- |
| E-X13-1 | D1 | One invalid fixture per registration rule; ST9 and ST10 with their inlets as two connections of one port through a compiled point: A26's amounts. Control: one connection with the binary64 sum fails |
| E-X13-2 | D1 | The manifest documents and descriptor SHAs of all shipped `std.*` units are byte-identical |
| E-X13-3 | D2 | A10, A11, A13 (kernel part), A28, A32, A33 (H1, H2); PS, TV and PBETA with `reacting` set: `capability_missing(…, conserved_basis)`; `reacting=None` bit-identical on F5's registered flashes |
| E-X13-4 | D2 | A8's three phases and A31's TP3 within the limit E; a fixed set of E + 1 slots at TP is refused |
| E-X13-5 | D3 | Injective parse of `xi[r][k]`, `x[name][k]`, `#node.k` with K = 768 and reaction ids that hold dots and digits; order of rows and columns; invalid fixtures (`node` without `nodes`, a non-structural parameter, `per` 0) |
| E-X13-6 | D3 | Jacobian of `colloc` at PF1 against central differences, with the measured floor quoted; control: ν dropped from the chain rule fails. A20, A21, A23, A30 |
| E-X13-7 | D4 | A24 for all four units, `isothermal` and `uniform_flux`; E-F6-9's generator over all dormancy patterns. Control: without the label on T_R the isothermal block is singular |
| E-X13-8 | D5 | The kind in `units.json`, `units/__init__.py` and the display table agree; 18 `kmol/(m3 h)` reads as 5 `mol/(m3 s)`, bitwise |
| E-X13-9 | D6 | A16 (its kinetic codes), A17 to A19, A29; `probe_unregistered` refused with today's code; `std.conversion_reactor` with a `power_law` set refused; a misspelled body member refused by the schema |
| E-X13-10 | D7 | `x13_reference.json` `records` reproduced; every existing record SHA equal; `standard_entropy` in any other profile refused; A15 (JANAF) |
| E-X13-11 | D8 | A16 for every code; A34 on the served `accuracy`; `reaction_equilibrium` present on `basis` points and on no other |
| E-X13-12 | all | A7, A12, A14, A22, A25, A36; the v2 cases equal under the base's source hashes |

## Register entries (in the register since 2026-12-24)

- **R-1144:** a reactor's inlets reach its equilibrium point one by one and are summed exactly; no sum row (D1, D2).
- **R-1145:** a node index has a declared length `per` × a structural integer parameter, ids `[<k>]` and `#<point>.<k>`; a node's amounts are inlets plus stoichiometry times extents, not owned variables (D3).
- **R-1146:** kinetics bodies are closed by a schema per registered kind; a unit that does not declare kinetics refuses a set that has them (D6).
- **R-1147:** the unresolved full Newton step passes by halving or by the share test (spec 2.4, X13-WO2-SHRINK).

## Open questions

| Id | Question | Kind | Default |
| --- | --- | --- | --- |
| X13-Q1 to Q3 | the spec's section 11, on the card | **answered** 2026-12-24 | in; not in 0.8; refused |
| X13-Q6 | Cost of 96 more points per iteration, and of 96 entries in the phase report | needs a fact: WO6's time per iteration at N = 32 | accept |
| X13-Q8 | The band of typed failures `phases` at some phase boundaries (spec 2.4, last paragraph) | needs a fact: the rule proposed there, tried in WO3 on its registered state | build it in WO3 |

## What this ADR does not establish

That the members suffice for X22 or TX: neither was designed against them. That a flowsheet with a recycle converges. Any number: those are the spec's, and the tests above are not run. That readers of `phase_report` outside this repository accept a new member.

## Amendment 1 (2026-12-25, D08-X13-R5): start of a kinetic unit, two notices, the void label

**Status: Accepted, 2026-12-25** (the user, card `ofs-08-x13-amendment` A, text of 24447c857), 1-1 to 1-9.

Reasons, measurements and the engineer's work: `docs/derivations/X13-rulings.md`. The decisions above are not rewritten; no result that converges now changes.

- **1-1** (D4, last bullet; R-1233). "T_R is then reported null with `zero_flow`" holds when T_R is not specified. When a specification fixes T_R, its label is void
  (ADR 0065 Amendment 14 note 14-1): T_R is reported at the specified value, `iso` serves the label of ĥ_O, and `rx_energy` gives Q = 0.
- **1-2** (D4; R-1234). `std.pfr` has two forms, by ADR 0065 Amendment 7-1: `reactor_at_rest`, trigger the inlet, swaps `colloc` for the labels on ξ and, `isothermal`, `iso` for the
  label on T_R; `reactor_dormant`, trigger the outlet, swaps `rx_energy` for the label on ĥ_O. `std.cstr` and the equilibrium units keep one form.
  A row freed by a void label passes to the unit's next label in declaration order, also when that label stands in the unit's next form, and whichever forms are selected
  (DECISION LINE08-X13-FREED-ROW, R-1255): with T_R specified, `iso` serves the label of ĥ_O and `rx_energy` gives Q. This is right for `std.pfr` by its rows: with T_R fixed
  `iso` determines ĥ_O, the variable of the next label, and `rx_energy` then determines Q. It does not follow from the declaration order for another unit: E-F6-9's generator must judge
  every unit with a label on `x` in a specification set that fixes the variable.
- **1-3** (D8; R-1231, R-1236). Two more codes, both notices: `rate_beyond_resolution(<instance>, <r>)` and `steady_state_not_found(<instance>, <reason>)`, the reason one of `exhausted`, `domain`,
  `steps`, `flowsheet`. Fifteen new codes in all.
- **1-4** (D3, D6; R-1236). `std.cstr` has a second start after a first solve that ended in `STAGNATION`, `LINE_SEARCH_FAILED`, `BOUND_BLOCKED` or `BUDGET_EXHAUSTED`
  (`v2_repropagation.RETRY`; not after `EVALUATION_ERROR` or a failure of the phase decisions), and an element of `std.pfr` a second start of its Newton iteration (spec 3.2, 3.3).
  `start_source` keeps its two values.
- **1-5** (exit test E-X13-7; R-1234). Read "E-F6-9's generator over all dormancy patterns" with ADR 0065 note 14-2: the one registered exception is the outlet-only pattern of the equilibrium units.
- **1-6** (exit tests; R-1236). **E-X13-13:** X13.A42 to A47.
- **1-7** (D8; R-1250, R-1251; D08-X13-R6). `rate_beyond_resolution` is also `std.pfr`'s, by the reverse flow of one element, on converged and on failed runs. No new code.
- **1-8** (D6; R-1252; D08-X13-R6). A flowsheet with a `std.cstr` and a declared tear has a third start after a failed second one, with the tears empty (spec 3.2). `start_source` keeps its two values.
  *Proposed, 2027-01-01 (X28F, R-1470):* the condition "with a `std.cstr`" goes: ADR 0065 Amendment 15 gives this start to every flowsheet with a declared tear. **E-X13-14:** X13.A48 to A51.
- **1-9** (D8, check ids; R-1290; X13-REVIEW M1). One more check: `isothermal.<unit>` for an `isothermal` `std.pfr`. It passes iff |H(ξ_N, T_R) − (Ḣ_I + Q)| is within the unit's energy tolerance, H from
  the verifier's own march. V7 takes T_R from the state and the energy balance closes for any T_R, because Q is free; without this row nothing ties T_R to the outlet.
