# X10G-registration: X10 gaps, the meaningful-pair rule and "a complete coverage matrix"

Design lane, `specifier`, 2026-12-17. Branch `wp/X10G` (base 71cab3aa). Brief `docs/briefs/LINE07-X10G-spec.md`.
Reference: `docs/derivations/scripts/x10g_reference.json` from `docs/derivations/scripts/x10g_reference.py`
(`--check`). Assertion ids `X10G.C<n>` (completeness) and `X10G.M<n>` (mutation controls).

## 0. Authority and scope

This registration is the authority for the 0.7 roadmap item "X10 gaps: every physically meaningful unit × basis pair
built or refused with a reason" (`docs/roadmap/roadmap.md:92`; ADR 0056 row 9; card `ofs-line07-scope` B) and for the
line acceptance's "a complete coverage matrix", which had no numeric definition. It states which (unit, method,
definition) triples are physically meaningful, how every row of the coverage matrix is classified, what "complete"
means as a number and which check measures it, and the work orders. It is written before any implementation.

It is consistent with ADR 0065 (D5 and its amendment of card `ofs-line07-prc1-liquid-2`, D16, D17, E-F6-4), ADR 0060
D4/D5 (tokens, admission), ADR 0063 D2 (delegating methods), the W3 registration §2.1-2.2 (wp/W3), the X09
registration (wp/X09: no unit, no method, `liquid_components_excluded` stays), and the LINE07 rules (pre-1.0 policy,
fast lane, the user on speed). Where they are silent it decides and says so. Two changes to ADR 0065 are needed; they
are drafted in section 9 as a proposed amendment and are **not** written into the ADR.

**Axes (unchanged, D16).** A row is a triple: a registered v2 `unit_model` with `execution.class: native` × a
registered `property_method` × a definition the unit accepts. Every `std.*` unit names `conn:mat-v1`, so today the
definition axis is `mat-v1` only (`scripts/coverage_matrix.py:62`, `accepted_definitions`). Structural modes (the
pump's `work_model`, W3's heater T mode) are **not** an axis (section 2.5).

## 1. The base, measured

`scripts/coverage_matrix.py --check` at 71cab3aa (2026-12-17, TR09, through `.claude/skills/line07/run.sh`, log in the
scratchpad): **exit 0, "clean, 132 triples (11 v2 native units x 12 methods x accepted definitions; 50 admitted, 50
cases VERIFIED; 82 refused)"**. The 82 refusals: 77 `capability_missing(conn:mat-v1)` (the seven legacy methods × 11
units), 2 `capability_missing(vocab:s:1)` (`composed.pr-c1-v1` at `std.compressor`, `std.turbine`), 3
`liquid_components_excluded` (`composed.pr-c1-v1` at `std.decanter`, `std.flash`, `std.pump`).

Descriptor facts the rule reads (from the built-in registry at the base; all in the reference's `facts`):

| method | `conn:mat-v1` | vocab provided | phase models | other |
| --- | --- | --- | --- | --- |
| `composed.coolprop-heos-v1` | yes | h s v Z cp lnphi Psat Tsat | LIQUID, VAPOR | delegates to `coolprop-heos-v1`, rule `record` (one record) |
| `composed.iapws95-v1` | yes | h s v Z cp lnphi Psat Tsat | LIQUID, VAPOR | delegates to `iapws95-v1`, rule `identity` (one record) |
| `composed.pr-c1-v1` | yes | h v Z lnphi (no s) | LIQUID, VAPOR | delegates to `pr-c1-v1`, rule `file`; `liquid_excludes` H2 N2 Ar CH4 |
| `composed.wilson-ig-v2` | yes | h s lnphi (no v) | LIQUID, VAPOR | delegates to `wilson-ig-v2`, rule `file` |
| `cubic.pr-v1` | yes | h s v lnphi h_ig s_ig | FLUID | native |
| `coolprop-heos-v1`, `iapws95-v1`, `pr-c1-v1`, `wilson-ig-v2`, `syn001` | no (`conn:nTP-v1`) | `legacy:<id>` | | `selectable: true` |
| `pr-lib-v1` | no | `legacy:pr-lib-v1` | | `selectable: false`; phases VAPOR only, no flash |
| `wilson-ig-v1` | no | `legacy:wilson-ig-v1` | | `selectable: false`; superseded by `wilson-ig-v2` |

Units: `coverage.feed` is `liquid` for `std.decanter`, `std.flash`, `std.pump` and `vapour` for the other eight;
`std.compressor` and `std.turbine` require `vocab:s:1`; every unit requires `conn:mat-v1`; none declares `sides`.

## 2. The meaningful-pair rule (brief item 1)

### 2.1 The rule

A triple (U, M, D) whose method carries the definition (`conn:D` ∈ provides(M)) is **physically meaningful** iff the
unit can be operated on the method's model at all, even degenerately:

- **MP-1 (the inlet state exists).** The phase of U's D16 coverage feed is one M models, and a liquid feed can hold
  M's components. (a) `coverage.feed` `liquid` needs LIQUID or FLUID in M's `phase_models`, `vapour` needs VAPOR or
  FLUID, `two_phase` both, `supercritical` none; a method without `phase_models` (a legacy payload) is not judged by
  (a). (b) `coverage.feed: liquid` and a non-empty `liquid_excludes` violate MP-1: no all-liquid state of M's component
  set exists (ADR 0065 D5 amendment; card `ofs-line07-prc1-liquid-2`).
- **MP-2 (the equations can be posed on M's component set).** `U.coverage.min_components` (default 1) ≤
  `M.max_components` (default unbounded). A conversion reaction needs at least two distinct components: with one
  component, ν_key < 0 and Σ_c ν_c M_c = 0 cannot both hold, so no stoichiometry exists.

The rule is evaluated from declared descriptor facts only: `coverage.feed`, `coverage.min_components` (proposed,
section 9), `phase_models`, `liquid_excludes`, `max_components` (proposed). It needs no hand list.

### 2.2 The five classes

Every row is in exactly one class, decided by the first failing step in admission's own order (ADR 0060 D5 step 0,
ADR 0065 D5 step 0a, proposed step 0b, then steps 1, 2, 3), so the class and the refusal code name the same step:

| class | condition | refusal it must carry |
| --- | --- | --- |
| `built` | MP-1, MP-2 hold; every `requires` clause satisfied | none; the generated case `VERIFIED` (D16) |
| `not_meaningful` | MP-1 or MP-2 fails | (b) `liquid_components_excluded(U, M)`; MP-2 `too_few_components(U, M)` (new, section 9); (a) has no admission step yet: such a row always fails X10G.C4 until an amendment adds one |
| `limitation` | meaningful; a capability clause unsatisfied | `capability_missing(U, M, <clause>)`, and (method, capability) listed in `benchmarks/f6/coverage-limitations.yaml` (section 7) |
| `built_as` | M is a legacy method (`legacy:` token, no `conn:mat-v1`) whose physics a registered v2 method M′ carries: M′'s factory is a `Delegate` whose `adapter.provider_id` is M | `capability_missing(U, M, conn:mat-v1)`; the row (U, M′, D) exists |
| `internal` | M legacy, no M′, payload `selectable: false` | `capability_missing(U, M, conn:mat-v1)` |

A legacy method with no M′ that is selectable, or a v2 method without `conn:D`, is a `limitation` and needs a table
entry. A unit refused at step 0 (`bindable: false`, `model_unsupported`) has no class: its rows fail X10G.C4 (a v2
native unit at `implemented` is bindable). Precedence follows admission's order; no row today meets two conditions.

**Argument.** The rule separates three different reasons a row is not built: physics (the unit cannot run on the
model: `not_meaningful`), implementation (a property or route the model could have but does not: `limitation`, a
stated limitation with a remedy and an owner, which is what ADR 0056 row 9 asks for), and interface (the legacy method
ids are v1's names of physics that `composed.*` already carries into v2: `built_as`, or is not user-selectable even on
v1: `internal`). Only the first may be refused without a remedy. Tying the class to the step that refuses makes the
classification checkable against admission (X10G.C4) without a second source of truth, and a new unit or method lands
in a class automatically.

### 2.3 Rejected: "a decanter needs two liquid phases"

Not adopted. (i) The decanter's single-liquid operation is a registered valid state, not an error: its dormant outlet
follows D7's zero-flow forms, and D9 sends a liquid group of one phase to the first liquid port (one fluid phase by
Q4.R9; E-F6-10 (c)). (ii) Whether two liquids form
depends on the components and the state, which admission does not see (`registry/capability.py` docstring: admission
checks no component coverage or revision content). (iii) The methods that can never form two liquids are the
single-component ones and Wilson (the Wilson equation cannot represent liquid-liquid splitting); refusing them would
forbid valid flowsheets (a water knock-out drum on IAPWS-95). The same argument keeps `std.component_separator` on a
single-component method meaningful (both outlets saturated pure fluid). What a `built` decanter row does **not** show is
stated in section 12.

### 2.4 Rejected alternatives for the rule

A hand list of meaningful pairs (rots, and the brief excludes it); a new token space for physical needs (an ADR 0060 D4
change for what two payload fields say); refusing at case time instead of admission (D16 makes an admitted
non-`VERIFIED` case a CI failure, the reason X08-DA moved pr-c1's liquid refusals to admission).

### 2.5 Structural modes are not an axis (decided; see Q3)

The matrix runs one configuration per unit (its `coverage` block). The pump's `work_model: incompressible` reads `v`;
`composed.wilson-ig-v2` provides none. **Measured 2026-12-17** (generator's `run_case` with the pump's coverage
`work_model` replaced): incompressible on `composed.wilson-ig-v2` is refused at run time, typed,
`construct_unavailable(property:v:composed.wilson-ig-v2, F4-WO4)`; incompressible on `composed.iapws95-v1`,
`composed.coolprop-heos-v1`, `cubic.pr-v1` VERIFIED (CONVERGED, 1 attempt); isentropic on all four VERIFIED. The
unsupported mode is therefore a typed result, not silence; X10G.C15 pins it.

## 3. The 77 legacy rows (brief item 2), per method

All 77 stay refused `capability_missing(conn:mat-v1)`; none is a gap to build in 0.7. ADR 0065 D17's v1 adapter wraps
legacy **units** for v2-compiled revisions on `nTP-v1` ports; it never makes a legacy **method** serve `mat-v1`, so it
is not a path for these rows. Giving the released legacy descriptors `conn:mat-v1` would move frozen legacy bytes
(D17 byte freeze) to duplicate what ADR 0063 D2's delegating methods already do. No new refusal code: the existing one
is accurate and typed, and a new code would move served `check_admission` responses for no information the table's
`counterpart` field does not give.

| method | class | counterpart / reason | rows (base / 0.7.0) |
| --- | --- | --- | --- |
| `coolprop-heos-v1` | `built_as` | `composed.coolprop-heos-v1` | 11 / 13 |
| `iapws95-v1` | `built_as` | `composed.iapws95-v1` | 11 / 13 |
| `pr-c1-v1` | `built_as` | `composed.pr-c1-v1` | 11 / 13 |
| `wilson-ig-v2` | `built_as` | `composed.wilson-ig-v2` | 11 / 13 |
| `pr-lib-v1` | `internal` | not selectable on v1 either; vapour only, no flash; PR physics on v2 is `cubic.pr-v1` | 11 / 13 |
| `wilson-ig-v1` | `internal` | not selectable; superseded by `wilson-ig-v2` | 11 / 13 |
| `syn001` | `limitation` | selectable; no delegating composition. ADR 0065 D17 A4-a: `composed.syn001-v1` is a later additive ADR 0063 amendment (a specifier mapping of `lnK` onto `lnphi`) in the package that retires `syn001`; not 0.7 scope (LINE07 rules: nothing else enters 0.7 without the user). The v1 route keeps serving it. | 11 / 13 |

## 4. The `vocab:s:1` and `liquid_components_excluded` rows; E-F6-4's standing miss (brief item 4)

- **`composed.pr-c1-v1` × `std.compressor`, `std.turbine`: `limitation`.** An isentropic machine on an ammonia-loop
  gas is physically meaningful (the loop has a recycle compressor); the delegate `pr-c1-v1` computes h, Z, v, lnphi
  and no entropy. Remedy: `cubic.pr-v1` on the m01 records, which provides `s` (X09-WO1 binds those records for
  `cubic.pr-v1`); entropy for the composed method would be new science and is not planned. One table entry.
- **`composed.pr-c1-v1` × `std.pump`, `std.flash`, `std.decanter`: `not_meaningful`** by MP-1 (b), exactly the signed
  card's reason; unchanged (X09 R-1092 keeps it).
- **E-F6-4's "standing miss"** (`docs/F6_DECISIONS.md:2984`, `:3039`, `:3123`, `:3408`: 26/55 VERIFIED under a strict
  xfail) was the **case half**, and it closed at X08-DA (DECISION X08-DA-3; LINE07-X08-DA-judged 2026-12-11): 50
  admitted, 50 `VERIFIED`, no xfail (`tests/f6/test_coverage_ci.py:162`, `tests/f6/test_coverage_cases.py:74`). What
  stayed open is the word "complete". **E-F6-4 is closed when X10G.C1-C15 pass at the release head and X10G.M1-M6 each
  fail the check as registered.** The four decision-log lines are history and are not edited; X10G-WO4 logs the
  closure in `docs/F6_DECISIONS.md`.

## 5. W3's units in the matrix (they land in 0.7)

W3-WO2 and W3-WO3 (W3 registration §14) build `std.conversion_reactor` and `std.component_separator` with "manifest;
coverage-bases; matrix". For their rows to classify, they declare (normative here; the equations stay W3's §2.1-2.2):

5.1 **`std.conversion_reactor`**: `requires: [[conn:mat-v1]]`, `coverage.feed: vapour`, `coverage.min_components: 2`.
5.2 **`std.component_separator`**: `requires: [[conn:mat-v1]]`, `coverage.feed: vapour`, no `min_components`.
5.3 **Component-indexed coverage parameters** (`stoich`, `key`, `split_top`) differ per method because each method's
bases entry has its own components. A method entry in `benchmarks/f6/coverage-bases.yaml` gains an optional `units`
member: `units.<unit id>` with `parameters` (the component-indexed values) and optionally its own `components`,
`parameter_sets`, `total_flow` and `states` (same schema as a method entry), used for that unit only. A coverage
parameter given as `{from: bases}` takes `units.<unit id>.parameters.<name>`; absent, the case is `missing` (a
failure, D16). The phase sets of a sub-entry's states are re-measured like the entry's. The base file is unchanged
(no entry has `units`), so `bases_format` stays `openflowsheet-coverage-bases-v1`. Defaults for the reactor:

| method | reaction (key first) | components | Σν·M (kg/mol), relative |
| --- | --- | --- | --- |
| `composed.pr-c1-v1` | N2 + 3 H2 → 2 NH3 | the entry's (m01 records) | 0.0, 0.0 |
| `composed.wilson-ig-v2` | 2 CH3OH → C2H5OH + H2O | the entry's (s10 records) | −3.47e-18, 2.71e-17 |
| `cubic.pr-v1` | C2H4 + Cl2 → EDC | a `units` sub-entry on W3's records (W3-WO1) | −7.60e-7, 3.84e-6 (record rounding of EDC's M) |
| `composed.iapws95-v1`, `composed.coolprop-heos-v1` | none: `not_meaningful` by MP-2 | | |

The x08 components W, H, HO of `cubic.pr-v1`'s entry admit no mass-conserving reaction: over every integer ν with
|ν_c| ≤ 6 and both signs present the smallest relative imbalance is 9.16e-4, above X10G.C11's 1e-4. Separator defaults:
`split_top` 1 for every component lighter than the entry's heaviest and 0 for the heaviest (pr-c1: the four lights 1,
NH3 0, so the bottom is pure NH3 at its bubble point, X09's saturation route at C = 1); single-component methods: 1.

5.4 **Projected rows** (the reference's `projected: true`): reactor `built` on `composed.pr-c1-v1`,
`composed.wilson-ig-v2`, `cubic.pr-v1` and `not_meaningful` on the two single-component methods; separator `built` on
all five v2 methods; both `built_as` / `internal` / `limitation` on the legacy methods as in section 3. Whether every
projected `built` row reaches `VERIFIED` is Q1 (needs a fact).
(Pointer, 2026-12-18: Q1 is settled by W3 rulings §21; the separator is `built` on `cubic.pr-v1` and `limitation` on
the four delegating methods.)

## 6. "Complete" (brief item 3)

**Definition.** The coverage matrix is complete iff `scripts/coverage_matrix.py --check` exits 0 with X10G.C1-C15 all
holding. In words: every row is classified in exactly one of the five classes; every class agrees with the admission
verdict; every `built` row is `VERIFIED`; every refusal is catalogued; every `limitation` row is a stated limitation
with a remedy and an owner; no stated limitation is stale; nothing built at the base is lost.

**The number.** Unclassified rows = 0 and rule-admission disagreements = 0, over N = Σ_U |M|·|defs(U)| rows:
**N = 132 at the base, N = 156 at 0.7.0** (13 units × 12 methods × `mat-v1`, with W3's two units). Class counts:

| | built | not_meaningful | limitation | built_as | internal | N |
| --- | --- | --- | --- | --- | --- | --- |
| base 71cab3aa (measured against the committed table) | 50 | 3 | 13 | 44 | 22 | 132 |
| 0.7.0 (projected) | 58 | 5 | 15 | 52 | 26 | 156 |

*Erratum 2026-12-19 (Accepted, card `ofs-line07-w3-accept` A; W3 rulings §21.6):* "0.7.0 counts 54 / 5 / 19 / 52 / 26 of 156 after the move rule (W3 rulings §21: the separator's four delegating rows on `flash:PBETA`); the projection 58 / 5 / 15 / 52 / 26 stays X10G's."

Closed forms (the reference asserts them; |U| units, 12 methods of which 7 legacy): `built_as` = 4|U|; `internal` =
2|U|; `limitation` = |U| (syn001) + |{U requiring `vocab:s:1`}| (on pr-c1); `not_meaningful` = |{U with liquid feed}|
(on pr-c1) + 2·|{U with min_components ≥ 2}|; `built` = N − the rest. **Move rule:** at 0.7.0 a projected W3 row may move
`built` → `limitation` only one for one, in the same commit, with a table entry and its reason (Q1); built + limitation
stays 73. Any other change to the 0.7.0 counts is a STOP to the design lane.

## 7. Assertions

Exact integers unless stated; each is a problem line in the generator's summary (named by triple), never a skip.

| id | assertion | expected | why it is chosen so |
| --- | --- | --- | --- |
| C1 | rows = Σ_U \|M\|·\|defs(U)\| | 132 base, 156 at 0.7.0 | a unit or method dropped from enumeration changes it |
| C2 | every row's definition is `mat-v1`; a v2 native unit accepting `nTP-v1` is `definition_without_case(<unit>)` | 0 problems | the generated case is `mat-v1` only (`case_revision` writes template `mat-v1`), so an `nTP-v1` row could not be judged |
| C3 | every row has exactly one class | unclassified 0 | completeness itself |
| C4 | the rule's predicted (admitted, code, capability) equals `admit_sides`' verdict at every row | disagreements 0 | ties class to admission; catches a dropped step 0a/0b or a mis-declared payload |
| C5 | every refusal code in the catalogue | untyped 0 | D16, kept |
| C6 | every `built` row `VERIFIED` | misses 0 | D16, kept |
| C7 | every `limitation` row matched by exactly one entry (method, capability); every entry matches ≥ 1 row; `reason`, `remedy`, `owner`, `register` non-empty | 0 unmatched, 0 stale | a limitation is "refused with a reason" only if stated; a stale entry hides a change |
| C8 | each `built_as` row's M′ is registered, provides `conn:mat-v1`, and (U, M′, D) is a row | 0 problems | "built" must be true of the counterpart |
| C9 | each `internal` row's method has `selectable: false` and no M′ | 0 problems | keeps `internal` from absorbing a selectable method |
| C10 | a delegating method with rule `record` or `identity` declares `max_components: 1`; no other method declares it | 0 problems | MP-2's fact is a payload field; this keeps it equal to the composition rule |
| C11 | each coverage reaction: \|Σ ν_c M_c\| / Σ \|ν_c\| M_c ≤ 1e-4 | ≤ 1e-4 | floor: 3.84e-6 (EDC's rounded M, the largest of the three reactions; the others 0 and 2.71e-17), 26× below; the smallest error worth catching is one H atom, 5.09e-3, 51× above; W, H, HO's best is 9.16e-4 |
| C12 | component-indexed coverage parameters name exactly the (sub-)entry's components (`split_top`: every carried component, W3 §2.2) | 0 problems | a permuted or missing component id changes it |
| C13 | class counts | base 50/3/13/44/22; 0.7.0 58/5/15/52/26 (move rule, section 6) | pinned in `tests/f6/test_coverage_ci.py`; moves only by a registered change |
| C14 | the 50 base-`built` triples (reference rows `class: built`, `projected: false`) are `built` | 50/50 | no regression hides behind a count |
| C15 | `std.pump` with `work_model: incompressible` on `composed.wilson-ig-v2` | refused, code `construct_unavailable`, `params.construct` `property:v:composed.wilson-ig-v2` | rule 5: the unsupported mode is a checkable result; a `VERIFIED` or untyped outcome fails |

C1-C12 are generator problems; C13-C15 are tests. C4 at the base is already executed by the reference (all 132 rows).

**Mutation controls** (each must make `--check` exit 1, naming the row or entry): **M1** delete the syn001 table
entry (13 unmatched at 0.7.0, 11 at the base); **M2** add an entry for (`cubic.pr-v1`, `vocab:s:1`) (stale);
**M3** drop step 0a from a monkeypatched `admit` (3 disagreements plus 3 cases not `VERIFIED`); **M4** delete
`max_components` from `composed.iapws95-v1` in a test registry (C10; at 0.7.0 also C6, the reactor case `missing`); **M5** give a test unit
`coverage.feed: liquid` on a test method with `phase_models: [VAPOR]` (C4: MP-1 (a) has no admission step);
**M6** set `selectable: true` on `wilson-ig-v1` in a test registry (C7: a selectable legacy method without M′ needs an
entry). E-F6-4's own controls (deleted bases entry, untyped refusal) stay.

## 8. What an implementation reports when it cannot do something

A row the generator cannot classify is `unclassified(<unit>, <method>, <definition>)` in the summary and fails C3; it
never defaults to a class. A case that cannot be built is `missing` with its reason (D16). A unit whose
component-indexed parameter has no `units` entry for a method is `missing`, never skipped. The reference script
refuses to emit (exit 1, `claim failed`) when any of its stated claims stops holding.

## 9. Proposed ADR 0065 Amendment 8 (brief item 5). Status: Proposed

Not written into the ADR; text for the card (one card; the orchestrator files it through hub).

> **Amendment 8 (X10G; Status: Proposed).** (1) **D5, step 0b** after step 0a: a unit whose D16 `coverage` declares
> `min_components: k` is refused on a method whose payload declares `max_components: m` with m < k, as
> `too_few_components(<unit>, <method>)` (catalogued, ADR 0058 C3). `max_components` is declared by a method whose
> composition admits a bounded component count: `composed.iapws95-v1` and `composed.coolprop-heos-v1`, 1 (ADR 0063 D2
> rules `identity`, `record`). (2) **D2**: the manifest's `coverage` block gains optional `min_components` (integer ≥
> 1, default 1); a coverage parameter may be `{from: bases}`. (3) **D16**: a bases method entry gains optional `units`
> (per-unit parameters and optional own component set and states); the table becomes
> `openflowsheet-coverage-matrix-v3`, each row gaining `class` and, for `built_as`, `counterpart`; "complete" in
> E-F6-4 is X10G-registration section 6 (C1-C15, M1-M6). (4) The legacy methods stay refused
> `capability_missing(conn:mat-v1)` on `std.*`; D17's adapter is not their path. No legacy byte moves; the registry
> and catalogue digests move by (1) and are re-pinned in the same commit (pre-1.0 policy).

Alternatives rejected: deriving `max_components` inside `admit` from the factory (admission reads three descriptors
and nothing else, ADR 0060 D5); a token for "multicomponent" (would read as a buildable limitation).

## 10. Findings (each with a default; nothing here amends an ADR)

- **F1** `accepted_definitions` yields `nTP-v1` rows for a v2 unit that names no `conn:` token, but the generator only
  builds `mat-v1` cases. *Default:* C2 reports such a unit; D16's `nTP-v1` case is not built in 0.7.
- **F2** ADR 0056 row 9's legacy concerns: the pump on Wilson is `built` on v2 (isentropic); the incompressible pump
  is a typed run refusal (C15); the column has no `std.*` unit (outside the seed). *Default:* legacy units keep X10's
  measured inventory (`benchmarks/x10/inventory.json`), frozen by D17; their pairs close through `std.*` rows.
- **F3** `docs/F6_DECISIONS.md`'s "standing miss" lines read as open. *Default:* X10G-WO4 appends one closing line.

## 11. Open questions (each with a default)

- **Q1** (*needs a fact*) Does every projected `built` W3 row reach `VERIFIED`, in particular the separator's PBETA
  points on the delegating methods and at C = 1? Settled by W3-WO2/WO3's matrix run. *Default:* a row that cannot is
  given a capability `requires` token in an existing space and a table entry (move rule); if no token names the
  missing capability, STOP to the design lane.
  *Settled 2026-12-18 (W3 rulings §21, STOP W3-WO3b-S2):* the separator's four delegating rows refuse the βP
  point and move `built` → `limitation` on `flash:PBETA` (ADR 0062 D2's name) by the move rule; 0.7.0 counts
  54 / 5 / 19 / 52 / 26; the projection in section 6 stays as written.
- **Q2** (*the user's preference*) Amendment 8 on its own card or folded into W3's next ADR card? *Default:* its own
  card, filed when X10G-WO3 is ready; X10G-WO1/WO2 do not depend on it.
- **Q3** (*the user's preference*) Structural modes as a matrix axis (pump `work_model`, heater T mode)? *Default:* not
  in 0.7; C15 pins the one measured unsupported mode.
- **Q4** (*the user's preference*) `composed.syn001-v1` in 0.7? *Default:* no (D17 A4-a's package, not 0.7 scope).

## 12. What this does not establish

Not that a `built` row's physics is right: a `VERIFIED` coverage case shows one solvable, self-consistent run at one
state, not validation (no `built` decanter row shows a liquid-liquid split; that is E-F6-10 and X08). Not the
structural modes (section 2.5). Not legacy units' pairs (frozen, D17; X10's inventory). Not `nTP-v1` rows (F1). Not
templates or signal-only units (no material rows). Not that the W3 rows reach `VERIFIED` (Q1). The base agreement
(C4 over 132 rows) is the reference's restatement against today's admission, not an independent physical oracle: it
proves the classes and admission say the same thing, not that the rule is the only defensible one.

## 13. Work orders (X10G; none may move F0)

| # | WO | Files | Assertions | Acceptance number | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **X10G-WO1** classes and limitations | `scripts/coverage_matrix.py` (classifier per section 2.2 in admission order, table v3, summary line with class counts), `benchmarks/f6/coverage-limitations.yaml` (two entries: syn001 `conn:mat-v1`, pr-c1 `vocab:s:1`), `benchmarks/f6/coverage-matrix.json` (`--write`), consumers of `table_format` | C1-C9, C13 (base), C14 | `--check` exit 0 with 50/3/13/44/22; per-row classes equal `x10g_reference.json`'s 132 base rows; M1-M3, M6 fail | Opus |
| 2 | **X10G-WO2** tests and C15 | `tests/f6/test_coverage_ci.py` (M1-M6, C13 pins, C14 from the reference), a test for C15 | C13-C15, M1-M6 | all pass; surface suites; F0 PASS | Sonnet |
| 3 | **X10G-WO3** step 0b and bases `units` (after the Amendment 8 card) | `registry/capability.py`, `units_v2/manifest.py` + `schemas/model-manifest-v2.schema.json` (`min_components`), the two delegating methods' payloads (`max_components: 1`), `messages/catalogue/refusals.yaml` (`too_few_components`), `scripts/coverage_matrix.py` (`{from: bases}`, `units` sub-entries, C10-C12), digest re-pins | C4, C10-C12, M4, M5 | base counts unchanged (50/3/13/44/22); a test unit with `min_components: 2` refused on both single-component methods; registry/catalogue digests re-pinned with reason | Opus; `reviewer` (admission) |
| 4 | **X10G close-out** | `evidence/X10G/<commit>/manifest.json`, support-envelope rows, `HARVEST_SIZE`, `docs/support-matrix.md`, `docs/X10G_DECISIONS.md`, the F3 line | all | manifest `tested` | Sonnet |
| W3 | **W3-WO2/WO3** (on wp/W3, after X10G-WO3 is on main) | their coverage blocks per section 5.1-5.2; `units` sub-entries per 5.3 | C1, C11-C13 at 0.7.0 | 156 rows, 58/5/15/52/26 or a registered move | as W3 §14 |

Each acceptance includes the LINE07 surface suites and F0. WO1 first; WO2 after WO1; WO3 after the card; W3-WO2/WO3
after WO3.

## 14. Register entries proposed

R-1096 (the rule and the classes, sections 2, 4), R-1097 (the legacy rows, section 3), R-1098 ("complete", sections
6-7, E-F6-4's closure), R-1099 (Amendment 8 proposed, section 9); text in `docs/decision-register.md`, status proposed.

## 15. Reproduce

    PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts python docs/derivations/scripts/x10g_reference.py --check   # about 1 s
    PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts python scripts/coverage_matrix.py --check                  # base: clean, 132/50/82
