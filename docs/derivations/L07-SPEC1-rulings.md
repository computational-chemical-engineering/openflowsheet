# L07-SPEC1: batched design-lane rulings for the 0.7 line

**Authority.** Design lane (`specifier`), brief `docs/briefs/LINE07-L07-SPEC1.md`, standing rules
`docs/LINE07_RULES.md`. Written 2026-12-22 on `wp/L07-SPEC1` from `main` ee293d12. Read against ADR 0001 (D1.3, D4),
ADR 0062 (D9, D13), ADR 0065 (D4, D10, D12, D13, D19, catalogue list, Amendment 10 (7)) as they stand on `main`, and
`docs/roadmap/foundation-rulings.md` Q5.R10 and Q5.A12, which ADR 0065's header adopts verbatim. No ADR is edited here:
where a ruling needs ADR text, the text is given under "Proposed amendment" with the ADR, section and line it replaces;
the orchestrator files one acceptance card for all of them (section 7).

**Scope.** Six questions: S1 (sign of an energy connection; blocks F6-WO7c), GAP-4 (line item L07-6), the preview
freeze (line item L07-7), the textbook turbine (line item L07-3), the X11 wall-clock budget on CI, and F6-WO3-3
(expression constants and kind rules). Each section gives the question, the facts with anchors, the options, the ruling
and why, what it changes (files, pins, identity), numbered assertions a build work order is judged on, and whether it
needs a card.

**Machine-readable reference.** S1's new states (sign table, CR-1, SP-1, PR-1, HD-a's rejected reading) are in
`docs/derivations/scripts/l07_spec1_reference.json`, written by `docs/derivations/scripts/l07_spec1_reference.py`
(`python3 -I ... --check` byte-compares; 29 claims, the script refuses to emit when one fails). HD-a to HD-c are the
existing `docs/derivations/scripts/f6_std_seed_reference.json` cases (unchanged; its `--check` passes). This is two
files beyond the brief's one: rule 1 of the design lane requires every expected number to come from a committed
generator, and the phase claims of CR-1 (330 K below the bubble point, 400 K and 430 K above the dew point) are claims
about numbers.

| § | Question | Ruling in one line | Card | Identity | Feeds |
| --- | --- | --- | --- | --- | --- |
| 1 | S1 | (A): value = flow from `from` to `to`; each unit reads it as sigma times the value in its port's convention; `port_direction_conflict` waived for energy only | yes: ADR 0065 D4, D10; ADR 0062 D9 | no builtin-sha256; `model_version` by the compiler self-hash only; F0 unchanged | F6-WO7c |
| 2 | GAP-4 | `legacy_refused` stays in E-F6-5's denominator of 9 and satisfies "proved" only with a typed legacy refusal and a VERIFIED std leg; L07-6 met at 8 + 1 of 9 and 4 of 4 | no (reading within Am. 10 (7)) | none | F6-WO9, GAP-3, REL070 line file |
| 3 | Freeze | per slot: overrides per instance and templates frozen (each confirmed at its WO's judgment), the rest preview into 0.8 with typed refusals | yes: ADR 0065 D19, ADR 0062 D13 | none from the ruling; schema description edits register their digest | F4-WO4d, F6-WO8, F6-WO9 |
| 4 | Turbine | L07-3 met on FB-04 (E-F6-16, S-2), against an independent IAPWS-95 reference, not a textbook | no | none | REL070 line file |
| 5 | X11 | the 2 s budget is a reference-host bound; every leg asserts a size-scaling guard; the 50 ms and 1 s budgets stay on every leg | no (registration amendment) | none | X11-T1 (Sonnet), before REL070 |
| 6 | F6-WO3-3 | constants stay dimensionless; ADR 0001 D1.3's two temperature operations refuse with a new `expression_kind_mismatch`; `expression_invalid` is authorised | yes: ADR 0065 catalogue list | catalogue sha re-pin | F6-WO3b (small) |

---

## 1. S1: sign and port direction of an energy connection

### 1.1 Question

STOP F6-WO7-S1 (`git show a0f25db6:docs/F6_DECISIONS.md | sed -n 4333,4365p`; judgment
`docs/LINE07_DECISIONS.md:5669-5683`):
two `std.heater`s joined by `heat-v1` are refused `port_direction_conflict(Q1, E-101.duty)`, and two readings of the
sign of the shared `~Q` disagree on that case. Which sign, and which validation?

### 1.2 Facts

- Every `std.*` energy port is `direction: inlet`: `std/heater.py:65`, `std/component_separator.py:97`,
  `std/conversion_reactor.py:84`, `std/decanter.py:75`, `std/flash.py:69`, `std/machines.py:150` (the machines' `work`).
- `revision_v2/validate.py:410-413` refuses any connection whose `from` is not on an outlet port or whose `to` is not on
  an inlet port, for every kind. Its module docstring (:1-12) says the code is v1's catalogue code taken for "a
  structural fault [ADR 0062] names no code for"; v1's rule is `models/revision_flowsheet.py:551`. ADR 0062 states no
  direction rule for energy connections (grep `direction` in ADR 0062: only the `ports` field, :96).
- ADR 0062 D9 (:219-220): "Value = energy flow from `from` to `to`; an inlet energy port reads energy into the unit
  (ADR 0001 D4.1), an outlet port energy out; an unconnected energy port leaves the duty a unit variable."
- ADR 0065 D10 (:322-323): "an energy connection's `~Q`/`~W` is the variable both endpoint units read with ADR 0001
  D4.1's sign (inlet port: into the unit)". D19 (:490) freezes "D10's endpoint semantics" as core.
- ADR 0065 D4 (:183-184): `Q[<energy port>]` is "heat through that port when unconnected (connected: the
  connection's `~Q`)"; `W` likewise.
- ADR 0065 D11 (:346-347) and Q5.R10 (`foundation-rulings.md:896-903`, adopted by ADR 0065's header): "Q its variable,
  positive from endpoint A into B"; `heat_direction` takes the direction from the sign of Q.
- Q5.A12 (`foundation-rulings.md:987-995`, adopted; E-F6-18's method): "two `std.heater`s joined by `heat-v1` ... the
  connection from donor to receiver; Q = 300 W/K (T_d,in - T_d,out)", and case (f): "(b) with the connection declared
  from receiver to donor (Q < 0 in its variable)". Both heaters' duty ports are inlet ports, so Q5.A12 is not
  admissible under `validate.py:410`; it is admissible and consistent under the by-end reading, and only under it.
- ADR 0001 D4.1-D4.3: Q and W positive into the unit; a heater's and a flash's duty has either sign. A heat path has
  no physical direction fixed in advance; a material flow does (n >= 0, D2.3).
- F2's test context already carries a boundary unit with an outlet energy port, `std.heat_source`
  (`tests/fixtures/schemas/v2/context.yaml:47-48`), used by `process_revision/valid/crystallizer.yaml:90`
  (`util.q` outlet -> `cryst.heat` inlet). No registered `std.*` unit has an outlet energy port.
- Today every energy connection on the compiled route is refused `construct_unavailable(energy:<c>, F6-WO7)`
  (`units_v2/binding.py:303-304`): no admitted revision, released or in F0, compiles one.

### 1.3 Options

- **(A) By end.** `~Q` is the flow from `from` to `to`; each unit reads it through its port's convention; the direction
  rule is waived for energy connections.
- **(B) By port, F2 kept.** Units that may give heat away gain an outlet energy port.
- **(C) Move acceptance** to a condenser-reboiler with an outlet heat port.

### 1.4 Ruling: (A), stated exactly

- **S1-R1 (value).** An energy connection's variable (`~Q` for `heat-v1`, `~W` for `work-v1`) is the energy flow from
  the `from` unit to the `to` unit (ADR 0062 D9, first clause; Q5.R10).
- **S1-R2 (reading).** Each endpoint unit reads, in place of its unconnected port variable `Q[port]` or `W[port]`, the
  port quantity q = sigma * `~Q`, in the port's own convention (inlet: into the unit, ADR 0001 D4.1; outlet: out of the
  unit, ADR 0062 D9). sigma = +1 when the port's positive direction is the connection's (end `to` on an inlet port, end
  `from` on an outlet port), sigma = -1 otherwise (end `from` on an inlet port, end `to` on an outlet port). The unit
  owns no `Q[port]` variable while the port is connected (ADR 0065 D4), and no coupling row is added: the row reads
  `~Q` or its IEEE negation. One function computes sigma; compile, starts and any report use it.
- **S1-R3 (validation).** `port_direction_conflict` is not raised for an energy connection; it stays for material and
  signal connections. An energy port's `direction` is its sign convention only. Unchanged for energy connections:
  `connection_kind_unsupported`, `definition_incompatible` (for example `work-v1` on a heat port), multiplicity, and the
  endpoint kinds of ADR 0062 D9 (an energy connection joins two `{instance, port}` endpoints).
- **S1-R4 (conservation, a consequence).** For any of the four port-direction spellings the `from` unit's D4.1 heat
  input is -`~Q` and the `to` unit's +`~Q`; their sum is exactly +0.0 in IEEE arithmetic. The generator checks the four
  spellings (`l07_spec1_reference.json` `sigma`, claims "sigma: from ..., to ...").
- **S1-R5 (targets).** A `{energy: c}` specification target and a `{probe: {energy: c}}` signal source read `~Q` itself
  (the flow from `from` to `to`), whatever the port directions.
- **S1-R6 (the boundary).** An unconnected energy port is the boundary to the surroundings: its unit variable `Q[port]`
  keeps the port's convention (unchanged). A `{variable: <unit>~Q[<port>]}` target on a connected port names no variable
  and is refused `specification_target_unknown(<specification>)` (existing code); the remedy is `{energy: <c>}`.

**Why (A).** It is what the authority already says on every point but one sentence: ADR 0062 D9's "Value = energy flow
from `from` to `to`", Q5.R10's "positive from endpoint A into B", and Q5.A12's two `std.heater`s with Q > 0 from donor
to receiver and Q < 0 when declared the other way. Q5.A12 cannot be built under `validate.py:410` with the registered
units, so the direction rule was never meant for energy: it is v1's material rule (a flow n >= 0 has a direction; a duty
of either sign, ADR 0001 D4.2-D4.3, does not). (A) conserves energy on every connection by construction (S1-R4). D10's
parenthesis "(inlet port: into the unit)" is the port convention of S1-R2, not a claim that both ends read +`~Q`: on
every connection F2 admits today (outlet to inlet) the two readings coincide, and the case where they differ was never
admitted, so no released or F0 result moves.

**Why not (B).** Every unit with a duty "may give heat away" (D4.2-D4.3), so (B) gives every such unit two energy ports
for one heat path. The same flowsheet then has two spellings, and the choice between them only fixes a sign. It moves
every `std.*` descriptor, every `builtin-sha256` and every v2 `model_version`, and an unconnected unit gains a degree of
freedom unless one port is pinned. **Why not (C).** No registered unit has an outlet heat port (adding one is part of
(B)), and Q5.A12's adopted acceptance (two heaters) stays unbuildable; (C) postpones the semantics without deciding
them.

### 1.5 What it changes

- `revision_v2/validate.py` (`port`, :410): skip the direction test when `connection["kind"] == "energy"`. Not in
  `COMPILER_MODULES` (`compile/structure_v2.py:86-...`), so no `model_version` moves by it.
- WO7c's energy compile path (`units_v2/compile.py`, `units_v2/binding.py` `_unbuilt` :303-304, the start rules that
  read
  duty-role owned variables, `application/v2_compiled_run.py:244`): one sigma function, the connected port quantity
  read as sigma * `~Q`. `units_v2/compile.py` is in `COMPILER_MODULES`, so the compiler self-hash and every v2-compiled
  `model_version` move: a registered re-pin with reason (pre-1.0 policy), as for F6-WO7s. That move is the energy
  path's,
  not the sign's: (B) would move it too, plus every builtin.
- No manifest, no `builtin-sha256`, no catalogue code added or removed. F0 unchanged (S1.11).
- Tests that pin today's refusal of an energy connection (`construct_unavailable(energy:...)` on the compiled route)
  move with WO7c; no test pins `port_direction_conflict` on an energy connection (`grep -rln port_direction_conflict
  tests` gives only `tests/test_t05_w1b_revision.py`, a v1 material case).

### 1.6 Registered states (each for a reason)

All on the sheet method `test.syn001-elemental`, `h_mass`, P = P_r = 1e5 Pa, (1, 1, 1) mol/s of (A, B, C) per side,
heaters at `pressure_drop` 0, outlet temperatures specified as `{derived: T, stream: S}`.

| State | What | Why it is registered |
| --- | --- | --- |
| HD-a | Q5.A12 (a): donor 340 -> 320 K (T specified), receiver fed 300 K; Q1 from donor to receiver | the two-inlet-port case of the STOP; the by-port reading gives a VERIFIED-looking wrong answer (receiver 280 K, D4.1 inputs summing to -12000 W), so the assertion must catch a silent error, not a crash |
| HD-a-rev | Q5.A12 (f)'s spelling of HD-a: Q1 from receiver to donor | the only state where the value's sign, not the units' states, changes |
| CR-1 | condenser C: vapour 430 K -> liquid 330 K (T specified); reboiler R: liquid 300 K -> vapour; Q1 from C to R | latent heat on both sides and a 120 kW path; the by-port reading has no in-domain state for R (-100 K as a liquid), so the mutation shows as a refusal rather than a number |
| SP-1 | HD-a with the donor's T specification replaced by `{energy: Q1}` = 6000 W | S1-R5 for a specification target |
| PR-1 | SP-1 plus E-103 (liquid 300 K, duty port unconnected, duty specification bound to a signal from `{probe: {energy: Q1}}`) | S1-R5 for a probe and S1-R6 for an unconnected boundary port in one run |
| sigma | the four (end, direction) rows | the outlet rows have no registered unit to reach them on the compiled route; the table is the only executable check of them in 0.7 |

Values (JSON, 25 digits): HD-a Q = 6000 W, receiver 320 K, value -40 K (`f6_std_seed_reference.json`); HD-a by-port Q
= -6000 W, receiver 280 K; CR-1 Q = 120000 W exactly, T_R,out = 400 K exactly, condenser duty -120000 W, reboiler
+120000 W, h (J/kg) condenser 131850.0000000000154 -> -268149.99999999996238, reboiler -298149.99999999996071 ->
101850.0000000000171, `heat_direction` value -130 K; SP-1 both outlets 320 K, the reversed spelling needs -6000 W; PR-1
E-103 at 320 K, 280 K under a negated probe.

### 1.7 Tolerances

- T: 3.4e-6 K, i.e. tau_E/(m-dot c_p) = 1.001e-3 W / 300 W/K = 3.34e-6 K rounded up (tau_E = `ENERGY_TOLERANCE` =
  1e-5 + 1e-8 * 1e5 W, `models/syn001/__init__.py:40`; Q5.A12 uses the same 3.4e-6 K).
- `~Q`, duties, signal: 1.31e-3 W = tau_E + m-dot c_p tau_T = 1.001e-3 + 300 * 1e-6 W (the energy row's bound plus the
  T specification row's bound mapped through m-dot c_p).
- Overall balance of a closed pair: 2.002e-3 W = 2 tau_E (two unit energy rows, the connection terms cancel exactly).
- h: tau_E/m-dot = 1.001e-3 / 0.3 = 3.34e-3 J/kg.
- Floor and margin: at registered states the achieved residuals sit >= 7 decades below the certificate's bounds (sheet
  class (S), `F6-std-seed.md:93-95`; ADR 0007 D2.4), about 1e-10 W; the roundoff of an enthalpy-flow difference at
  |H-dot| <= 1.2e5 W is a few ulps, <= 1e-10 W. The tolerances sit about 7 decades above that floor and >= 5 decades
  below the smallest error they must catch (a sign error: 12000 W on HD-a, 240000 W on CR-1; a dropped latent term:
  90000 W; T: 40 K).
- Jacobian entries and the IEEE negation: exact (bitwise). Negation is exact, and the derivative of an affine term with
  coefficient c with respect to sigma * x is sigma * c exactly in forward or reverse mode.

### 1.8 Assertions (F6-WO7c is judged on these)

- **S1.1** sigma is one function of (end, port direction); a unit test over its four rows equals
  `l07_spec1_reference.json` `cases.sigma` exactly. Mutation: swapping any one row fails.
- **S1.2** Validation in F2's test context: an energy connection is admitted in all four spellings (inlet to inlet
  between two `heat` ports, outlet to inlet `util.q` -> `cryst.heat` as today, inlet to outlet `cryst.heat` -> `util.q`,
  outlet to outlet between two `std.heat_source`s): no `port_direction_conflict`. A material connection whose `from` is
  an inlet port is still refused `port_direction_conflict`. Mutation: the waiver applied to every kind fails the
  material clause.
- **S1.3** Public route: the revision of HD-a (two registered `std.heater`s, `Q1: E-101.duty -> E-102.duty`) is
  admitted by `v2_admission` with no `port_direction_conflict` and no `construct_unavailable(energy:Q1, ...)`.
- **S1.4** Structure: the compiled HD-a problem has one column `Q1~Q` and no column `E-101~Q[duty]` or
  `E-102~Q[duty]`. In the residual Jacobian before row and column scaling, every unit row's entry in column `Q1~Q`
  equals, bitwise, sigma times that row's entry in the column `<unit>~Q[duty]` of the comparison revision (Q1 removed,
  a `{variable: E-102~Q[duty]}` specification added so that it compiles square; specification rows are not compared),
  evaluated at the same state (`<unit>~Q[duty]` set to sigma * `Q1~Q`): -1.0 times the heater energy row's
  coefficient for
  E-101, +1.0 times it for E-102; with the reversed spelling the signs swap. The same holds for `work-v1` on a
  `std.turbine.work -> std.compressor.work` pair (compile only; both `mch_energy` and `mch_work` rows).
- **S1.5** HD-a solved: VERIFIED; `Q1~Q` = 6000 W within 1.31e-3 W; receiver outlet 320 K within 3.4e-6 K; the two
  units' D4.1 heat inputs, wherever the run reports them, are IEEE negatives of each other (`struct.pack('>d', a) ==
  struct.pack('>d', -b)`), the donor's negative; |sum of product H-dot - sum of feed H-dot| <= 2.002e-3 W. The rejected
  reading would give receiver 280 K and a sum of -12000 W (JSON `HD-a-by-port`): both clauses fail it.
- **S1.6** HD-a-rev: VERIFIED; `Q1~Q` = -6000 W within 1.31e-3 W; both outlets as in S1.5 within 3.4e-6 K.
- **S1.7** CR-1: VERIFIED; `Q1~Q` = 120000 W within 1.31e-3 W; reboiler outlet T 400 K within 3.4e-6 K and h within
  3.34e-3 J/kg of the JSON; overall balance within 2.002e-3 W; reversed spelling: `Q1~Q` = -120000 W, same states.
  Once WO7c builds `heat_direction`, it passes on CR-1 with value -130 K within 3.4e-6 K, not flagged.
- **S1.8** Boundary: (a) a heater with an unconnected duty port owns `<unit>~Q[duty]` and its sheet cases (HTR-*) and
  the
  coverage matrix's heater rows give bitwise the results they gave before WO7c; (b) on HD-a, a specification with
  target `{variable: E-101~Q[duty]}` is refused `specification_target_unknown(<spec>)`.
- **S1.9** SP-1: VERIFIED; both outlets 320 K within 3.4e-6 K; with Q1 reversed the same states need the value -6000 W.
  Mutation: a target that reads a unit's port quantity instead of `~Q` fails one of the two spellings.
- **S1.10** PR-1: VERIFIED; the signal equals `Q1~Q` within 1.31e-3 W; E-103's outlet 320 K within 3.4e-6 K (280 K under
  a negated probe). Needs F6-WO7s's probe and specification sink.
- **S1.11** Identity: F0 (`scripts/corpus_identity.py --check`) passes with the validation change alone (a moved case is
  a STOP); `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py --check` unchanged; the only pinned
  moves are the compiler self-hash and the v2 `model_version`s it feeds, registered with reason.
- **S1.12** One sigma source: the reviewer checks that compile, starts and reports call the one function of S1.1.

Not required in 0.7 (open question O-S1-1): a compiled run through an outlet energy port.

### 1.9 Proposed amendment (card item 1)

- **ADR 0065 D10, lines 322-323**, replace "an energy connection's `~Q`/`~W` is the variable both endpoint units read
  with ADR 0001 D4.1's sign (inlet port: into the unit)." by: "an energy connection's `~Q`/`~W` is one variable, the
  energy flow from the `from` unit to the `to` unit (ADR 0062 D9). Each endpoint unit reads sigma * `~Q` in place of its
  port variable, in the port's own convention (an inlet port: into the unit, ADR 0001 D4.1; an outlet port: out of
  it), with sigma = +1 for the `to` end on an inlet port or the `from` end on an outlet port and -1 otherwise; so the
  `from` unit's D4.1 input is -`~Q` and the `to` unit's +`~Q` on every connection. An energy port's direction is its
  sign convention and constrains no connection (no `port_direction_conflict`). A `{energy: c}` target or probe reads
  `~Q`."
- **ADR 0065 D4, lines 183-184**, replace "(connected: the connection's `~Q`)" by "(connected: sigma * the connection's
  `~Q`, D10; no `Q` variable then)", and the same for `W`.
- **ADR 0062 D9, line 219**, after "an outlet port energy out;" insert "an energy connection may join energy ports of
  either direction at either end (the port's direction is its sign convention; ADR 0065 D10); material and signal
  connections keep `from` on an outlet port and `to` on an inlet port (`port_direction_conflict`);".

Card: **yes** (frozen core text: ADR 0065 D19 "D10's endpoint semantics", D4's fields; ADR 0062 D13 "D9's endpoint kinds
and codes"). Default while the card is pending: F6-WO7c builds on this ruling; F6's single merge waits for the card.

---

## 2. GAP-4: does `legacy_refused` satisfy "proved" for L07-6?

### 2.1 Facts

- Line item (`docs/roadmap/roadmap.md:100-103`): "`std.*` proved equivalent to the legacy units".
- E-F6-5 (ADR 0065 :528-529): "Equivalence step 1 on every covered corpus case ...; the `equivalence_pending` list is
  printed and committed". E-F6-6 (:530): "Equivalence step 2 at every non-degenerate corpus state".
- Amendment 10 (7) (:1099-1104): a case whose legacy leg ends in a registered typed refusal of the legacy unit is
  `legacy_refused`, reported with both outcomes, "neither counts toward its family's parity ... nor blocks it", for
  "the parity table ... and every later measurement".
- F6GAP rulings §4.1-4.3 (`docs/derivations/F6GAP-rulings.md:270-300`): 9 frozen compared ids (corpus 87, compared 9,
  pending 78); "denominators unchanged: E-F6-5 over 9; E-F6-6 over 4"; GP-M2 "in E-F6-5's 9, never equivalent"; "a
  prediction that fails is ... never a reason to change a denominator".
- Measured (`docs/CAP2_ACCEPTANCE.md` B3, B4, B6): E-F6-5 7 of 9 equivalent; GP-M2 std VERIFIED, legacy
  `INITIALIZATION_FAILED` with `initializer_failed(M): isentropic_state_two_phase(M)` (S11.A81), `legacy_refused`;
  TH-R1 refused on both legs (GAP-3); E-F6-6 3 of 4 (TH-R1 open), Wilson's 5 `anchor_unavailable` counted refused
  (F6WO6-S1.13).

### 2.2 Options

(a) count `legacy_refused` as equivalent; (b) exclude it from the denominator with a reason; (c) keep it in the
denominator as its own status that does not fail the exit, under stated conditions; (d) require alternative evidence
for the std leg (an independent oracle for GP-M2's outlet).

### 2.3 Ruling: (c)

Equivalence is a relation between two results; where the legacy unit refuses with a registered typed refusal there is
no relation to prove, and Amendment 10 (7) already says such a case neither counts nor blocks. So "proved" for L07-6
reads: **every frozen compared case is either `equivalent` or a qualified `legacy_refused`, and none is
`not_equivalent` or `refused`**, with the denominator of 9 printed unchanged (F6GAP §4.1). (a) would claim a relation
never measured. (b) hides the case from the count a reader sees. (d) is not required for "equivalent": the std leg's
VERIFIED is the verifier's certificate (numerical verification), and the release notes claim nothing more for GP-M2.
A `legacy_refused` case qualifies only if (i) the legacy leg's outcome carries a catalogue code of a typed refusal of
the legacy unit (GP-M2: `isentropic_state_two_phase`), (ii) the std leg is VERIFIED, (iii) the case was registered or
predicted `legacy_refused` before the measurement (F6GAP §4.2's table). A case failing (ii) is `refused`. The 78
pending cases are outside "proved": the line item is met on the covered cases, and the release notes say so.

### 2.4 Assertions (F6-WO9 records E-F6-5 and E-F6-6 on these; the REL070 line file judges L07-6 on G4.5)

- **G4.1** At the candidate SHA, `scripts/f6_equivalence.py --write` over the 9 frozen ids (corpus sha256 7dd98273...,
  each `document_sha256` as frozen) gives each case exactly one of `equivalent`, `not_equivalent`, `refused`,
  `legacy_refused`, and prints corpus 87, compared 9, pending 78, skipped 0.
- **G4.2** Every `legacy_refused` case meets (i) to (iii) of 2.3; a case whose legacy leg fails without a catalogued
  typed refusal code, or whose std leg is not VERIFIED, is not `legacy_refused` (a test with a mutated record shows
  both).
- **G4.3** E-F6-5 met iff `not_equivalent` = 0 and `refused` = 0 (so equivalent + legacy_refused = 9) and the
  `equivalence_pending` list is committed. Today: 7 + 1 + 1 `refused` (TH-R1): **not met**; met at 8 + 1 when GAP-3
  closes TH-R1 as equivalent.
- **G4.4** E-F6-6 met iff 4 of 4 (TH-C1, TH-C2, TH-R1, TH-V1) equivalent, Wilson's 5 refusals reported as F6WO6-S1.13
  (unchanged). Today 3 of 4: **not met**.
- **G4.5** L07-6 met iff G4.3 and G4.4 are met at the RC head. Claim allowed: "`std.*` is equivalent to the legacy units
  on every compared corpus case (8 of 9; on GP-M2 the legacy turbine refuses a two-phase isentropic outlet, S11.A81,
  and `std.turbine` solves it VERIFIED); 78 corpus cases are `equivalence_pending` (the `syn001` leg and units outside
  the seed)." Not allowed: "equivalent on the corpus", "on 9 of 9", or any accuracy claim for GP-M2's std result.
- **G4.6** If GAP-3 is not closed before the RC cut, L07-6 is not met; moving it to 0.8 is the user's decision (card),
  never a denominator change.

Card: **none** (a reading within Amendment 10 (7) and F6GAP §4.1). The REL070 line file quotes G4.5. Identity: none.

---

## 3. Freeze: the preview parts of the v2 schema (L07-7)

### 3.1 Facts

- Preview lists: ADR 0065 D19 (:492-494): templates (D13), per-side method overrides, phase assertions in
  `candidates`, declared port maps, expression uses, `equipment` and `equipment_class`, sizing and costing hooks.
  ADR 0062 D13 (:312-313): `property_methods`, `phase_assertion`, `template`, kinetics bodies, the derived-quantity
  `expression`, the content of any section namespace. Both say "to the end of 0.6"; R-1070 moved F4 to F6 into 0.7.
- `docs/roadmap/target-architecture.md:1132-1135`: preview slots are frozen "after the line acceptance has exercised
  them".
- The pre-1.0 policy (card `ofs-line07-pre10-policy` A; `docs/briefs/LINE07-POL-card.md` "## The policy") defers
  "schema and certificate freezes" to a 0.9 rehearsal; published 0.6 commitments are "preserved or explicitly amended
  and disclosed in the 0.7 release notes".
- Built state: `units_v2/binding.py:295-306` refuses `template:<i>` (F6-WO8), `phase_assertion:<c>` (F5),
  `section:<ns>` (F6), `expression:<rs>` for an `expression` kinetics body, and a reaction set with kinetics, as
  `construct_unavailable`. The v2 schema leaves `instances[].template` and `connections[].phase_assertion` open
  (description only); `property_methods.overrides[]` is `{instance, side?, method_set: any}`; manifest
  `state_points[].candidates` is `const "method"`; the manifest `ports` item is closed (no map member); no builtin
  descriptor of kind `equipment_class` exists and no `std.*` manifest declares `equipment`.
- F4-BND-D (`docs/derivations/F4-BND-design.md` on `wp/F4-WO4b` e3e550d6, §0 D1 and §4.1): `overrides` admitted per
  instance with `method_set` a registered method id; `side` refused `construct_unavailable(property_methods:side, F4)`;
  the MethodSet object form refused `construct_unavailable(property_methods, F4)`; built by F4-WO4c/d (not yet run).
- F6-WO3 (`wp/F6-WO3` 396ac540, judged PASS) built D12's document layer (format, node set, validation, compile,
  evaluate); D19 already freezes that layer as core. No use of an expression is admitted.
- F6-WO8 (E-F6-11 templates, E-F6-15 column template scaling) has not run.

### 3.2 Reading of "frozen" for 0.7

Under the signed pre-1.0 policy, "frozen" at 0.7.0 means **registered**: the ADR states the slot's admitted shape, a
committed fixture test pins it, and it changes only by ADR amendment; the byte-level schema freeze and its cross-version
reader promise are the 0.9 rehearsal's. A slot that 0.7 has not exercised is kept preview with a reason and a typed
refusal fixture, which satisfies target-architecture's "exercised before frozen". This reading is disclosed in the 0.7
release notes (open question O-FR-1 asks the user to confirm it).

### 3.3 Registration (per slot)

| # | Slot | ADR | 0.7.0 status | Frozen shape or reason | Check |
| --- | --- | --- | --- | --- | --- |
| 1 | `property_methods.default` | 0062 D11, D13 | frozen with stated shape | a string, a registered `property_method` id | existing admitted corpus; a fixture with an object `default` refused `construct_unavailable(property_methods, F4)` |
| 2 | `property_methods.overrides[]` per instance | 0062 D13; 0065 D19 | frozen with stated shape, **confirm at F4-WO4d's judgment** | `{instance: <instance id>, method_set: <registered method id>}`, at most one per instance | F4-BND §4.1 rules 1 to 4 and `id_duplicate` as fixtures; Q1.A6 and Q2.A9 (a) runs PASS at F4-WO4d |
| 3 | `overrides[].side` (per-side method overrides) | 0065 D5, D19 | preview into 0.8 | no case runs a side with its own method set | fixture: `side` present -> `construct_unavailable(property_methods:side, F4)` |
| 4 | MethodSet object form of `method_set` | 0063; 0062 D13 | preview into 0.8 | unexercised | fixture: object -> `construct_unavailable(property_methods, F4)` (the existing `construct_unavailable_property_methods.yaml`) |
| 5 | `connections[].phase_assertion` | 0062 D11, D13; 0064 | preview into 0.8 | ADR 0064 D4's closure check of a v2 assertion is not built (`binding.py` docstring :22-23); L07-3 is explicitly "no declared phases" | fixture: -> `construct_unavailable(phase_assertion:<c>, F5)` |
| 6 | phase assertions in manifest `candidates` and derived-quantity `auxiliary_points[].candidates` lists | 0065 D2, D19; 0062 D5 | preview into 0.8 | as 5 | manifest schema `const "method"` (a list is `schema_invalid`); a derived-quantity descriptor with a list refused at registration (the WO locates or adds the check: O-FR-2) |
| 7 | `instances[].template` (D13) | 0062 D13; 0065 D13, D19 | frozen as D13, **confirm at F6-WO8's judgment**; else preview into 0.8 | `{revision: <content_hash>, ports: {<exposed>: "<inner>.<port>"}, parameters: {<exposed>: "<inner>.<parameter>"}}`, flattening and refusals as D13 | E-F6-11 fixtures; the v2 schema states the closed shape (F6-WO8 registers the schema digest move); E-F6-15's column template is built from it. If not confirmed: fixture -> `construct_unavailable(template:<i>, F6-WO8)` |
| 8 | declared port maps | 0065 D2, D19; 0062 D11 | preview into 0.8 | unbuilt | manifest `ports` item closed: a map member is `schema_invalid` |
| 9 | expression uses (declarative units, controller laws, `expression` kinetics, TX events and inputs, recipe conditions, report quantities) | 0065 D12, D19 | preview into 0.8 | none built; the document layer is core already | fixture: an `expression` kinetics body -> `construct_unavailable(expression:<rs>, ...)` |
| 10 | kinetics bodies | 0062 D5, D13 | preview into 0.8 | no unit reads kinetics in 0.7 | fixture: a reaction set with kinetics -> the lowering's `reaction_set:<rs>` code |
| 11 | derived-quantity `expression` | 0062 D5, D13 | preview into 0.8 | only `builtin` is admitted | a non-`builtin` value refused (O-FR-2) |
| 12 | `equipment`, `equipment_class`, sizing and costing hooks | 0065 D2, D15, D19 | preview into 0.8 | no seed, no consumer (X12, X16, X23) | a test: no builtin `equipment_class` descriptor and no `std.*` manifest with `equipment` (fails if one appears unregistered) |
| 13 | content of a section namespace | 0062 D13 | preview into 0.8 | no reader | fixture: -> `construct_unavailable(section:<ns>, F6)` |

The "confirm at" rows are frozen only if their WO is judged PASS on the named criterion before the 0.7 RC cut;
otherwise they fall to "preview into 0.8" with their existing refusal, and the release notes say so. *(Note, card `ofs-08-x11-rest` A, 2026-12-30: the preview rows other than kinetics bodies are not in 0.8 and have no line yet.)* F6-WO8 shapes only
row 7; F4-WO4d only row 2. The schema's stale descriptions ("Preview (ADR-F4). In 0.5 and 0.6 ...") are corrected by
the WO that already edits that schema, else at the 0.9 rehearsal (O-FR-3); a description edit is a registered digest
move.

### 3.4 Assertions

- **FR.1** Each frozen row's check passes at the RC head (rows 1, 2, 7 if confirmed).
- **FR.2** Each preview row's refusal fixture passes at the RC head, with the code and construct named in the table; no
  preview slot is admitted silently (a fixture that admits one fails).
- **FR.3** F4-WO4d's judgment records row 2's criterion; F6-WO8's judgment records row 7's (E-F6-11 met; the column
  template of E-F6-15 flattened with the D13 shape unchanged; E-F6-15's slope verdict is E-F6-15's own, not the
  freeze's).
- **FR.4** L07-7 met iff the card (3.5) is signed and FR.1 and FR.2 pass at the RC head; the release notes list the
  frozen shapes, the preview-into-0.8 slots with reasons, and the 0.9 deferral of the byte-level freeze.

### 3.5 Proposed amendment (card item 2)

- **ADR 0065 D19, lines 492-494**, replace "**Preview (to the end of 0.6, R-929):** templates (D13), per-side method
  overrides, phase assertions in `candidates`, declared port maps, expression *uses*, `equipment` and
  `equipment_class`, sizing and costing hooks." by "**Registered at 0.7.0** (L07-SPEC1 §3; the byte-level schema
  freeze is the 0.9 rehearsal's, pre-1.0 policy): templates as D13 [if F6-WO8 confirmed; else in the preview list];
  per-instance method overrides `{instance, method_set: <method id>}`. **Preview into 0.8:** per-side method overrides,
  the MethodSet object form, phase assertions in `candidates`, declared port maps, expression *uses*, `equipment` and
  `equipment_class`, sizing and costing hooks; each refused typed (L07-SPEC1 §3.3)."
- **ADR 0062 D13, lines 312-313**, replace "**Preview (to the end of 0.6, R-929):** `property_methods`,
  `phase_assertion`, `template`, kinetics bodies, the derived-quantity `expression`, the content of any section
  namespace." by "**Registered at 0.7.0** (L07-SPEC1 §3): `property_methods.default` (a method id) and per-instance
  `overrides`; `template` as ADR 0065 D13 [if confirmed]. **Preview into 0.8:** `overrides[].side`, the MethodSet object
  form, `phase_assertion`, kinetics bodies, the derived-quantity `expression`, the content of any section namespace."

Card: **yes** (both lists are ADR text). Identity: none from the ruling; F6-WO8's schema shape for `template` and any
schema description edit register their digest moves in their own WOs.

---

## 4. The textbook turbine (L07-3)

### 4.1 Facts

- Line item: "the textbook turbine with no declared phases" (`roadmap.md:102`); R-839's one declared phase per stream
  fails it (`docs/roadmap/brief-architect-1-target-architecture.md:158-160`).
- The case is FB-04 (`docs/derivations/FB04-registration.md`, FB04.A1-A10): water, 100 mol/s, 623.15 K, 3.0 MPa ->
  75 kPa, eta 0.85; isentropic quality 0.886141 (wet), actual 0.933094, W = -1.0918803 MW. Its source is synthetic:
  the states coincide with a common textbook ideal-Rankine example whose edition and page were not checked (O1, :178);
  no expectation comes from a textbook. Three sources agree (`docs/LINE07_DECISIONS.md:372-375`): the 50-digit S05
  IAPWS-95 route, the legacy double kernels (worst error/tolerance 7.37e-5), hand steam tables.
- `evidence/F6/ab11af66...` F6.E-F6-16 `pass`: VERIFIED through the v2-compiled route, 0 checks failed or unsupported,
  outlet |d beta| 4.0e-16, h 5.7e-15 rel, |dT| 1.24e-13 K, W 7.1e-16 rel; six mutations fail their checks.
  `evidence/F8/eca9f965...` F8.S-2 `pass`: the public solve, VERIFIED, 39 checks none failing.
- `benchmarks/f5/fb04/revision.json`: `std.feed`, `std.turbine`, `std.sink`, `h_mass`; zero `phase_assertion` or
  `phase_capability`; the turbine's isentropic point has `candidates: "method"` (ADR 0065 D16).
- LINE07-W3-RV2-M1 (`docs/LINE07_DECISIONS.md:5173`): the turbine's `bounds_and_domain` rows are the precedent that a
  converged run at an out-of-bounds state grades FAILED; the FB-04 run passes every such row.

### 4.2 Ruling: met

L07-3 is **met**, judged against FB04.A1-A10's independent reference (numerical verification against an independent
closed-form route), not against a textbook and not against measurement. The evidence is historical (wp/F6 ab11af66,
wp/F8 eca9f965); `main` has moved since (W3, X08, F6GAP's registered 13-row F0 re-pin), so the judgment holds at the RC
head only with TB.1.

### 4.3 Assertions (REL070 line file)

- **TB.1** At the REL070 candidate, main's push CI is green with `tests/f6/test_fb04_verified.py` passed (not skipped)
  on all four legs.
- **TB.2** `benchmarks/f5/fb04/revision.json` has no `phase_assertion` and no `phase_capability`, and `std.turbine`'s
  state points declare `candidates: "method"` (a test reads both).
- **TB.3** Claim allowed: "0.7 solves a steam-turbine expansion whose isentropic state is wet (water, IAPWS-95;
  3.0 MPa, 623.15 K to 75 kPa, eta 0.85) with no declared phases; the run is VERIFIED and its outlet quality and
  enthalpy agree with an independent 50-digit IAPWS-95 reference (|d beta| 4e-16, h 6e-15 relative)." Not allowed: a
  textbook citation or "matches the textbook" (O1 is open), validation against measured data, or generality beyond one
  case, one fluid, one method (`composed.iapws95-v1`) and the `h_mass` coordinate.

Card: **none**. Identity: none.

---

## 5. X11: wall-clock budget of a test on shared CI runners

### 5.1 Facts

- `tests/x11/test_x11_fit.py:39-41`: `FIT_BUDGET` 0.050 s (best of 3 per registered fit), `REFUSAL_BUDGET` 1.0 s (R6,
  one call), `LARGE_FIT_BUDGET` 2.0 s (one call, `:440-449`). Registration (`docs/derivations/X11-registration.md:115`,
  `:430`): "a 10000-point fit <= 2 s (measured 0.51 s)" on TR09.
- CI failures: 2.393 s on ubuntu-latest (main 1655ebea, `docs/LINE07_DECISIONS.md:5595-5601`); 2.231 s on macOS (X09,
  `:4856-4861`). The other two budgets have not failed.
- Measured here, 2026-12-22, SMM-TR09 (`benchmarks.t06.ensemble.machine_class()` prints `ref-x86-64`), load average
  0.5, BLAS threads pinned to 1, best of 3 (wall; CPU time within 0.5% of wall):

  | points | 1000 | 2000 | 5000 | 10000 |
  | --- | --- | --- | --- | --- |
  | wall, s | 0.0918 | 0.1793 | 0.4350 | 0.8852 |

  t(10000)/t(1000) = 9.64 (linear). The test's own runs: registered fits 1.31 to 4.02 ms, R6 refusal 2.01 ms, the
  10000-point fit 0.888 s. Margins on the reference host: 50/4.02 = 12.4x, 1000/2.01 = 497x, 2.0/0.888 = 2.25x. The CI
  legs ran 2.5x to 2.7x slower than this host.
- `machine_class()` (`benchmarks/t06/ensemble.py:355-370`) returns `ref-x86-64` only off CI on a listed CPU; CI legs
  are other classes. The RC full gate (`scripts/gate.sh`) runs on TR09.

### 5.2 Options

Budget on CI legs (a looser number is a relaxed check, and any number is a property of an unregistered host); CPU time
(measured equal to wall time here: the CI excess is a slower or shared CPU, which CPU time does not remove); a ratio
to a
calibration workload (a ratio of the fit to itself at two sizes is the calibration that needs no second kernel);
reference host only.

### 5.3 Ruling

- **X11-R1.** A wall-clock budget registered from a reference-host measurement is asserted on every leg only if its
  margin over that measurement is at least 10x (about 3.7x above the worst slowdown measured on a CI leg, 2.7x);
  otherwise it is a **reference-host bound**: asserted when `machine_class() == REFERENCE_CLASS`, and elsewhere reported
  as an explicit pytest skip whose reason names the class (`-rsfE` prints it). The reason for not asserting it on CI: a
  wall-clock number is a property of (code, host), and the CI classes have no measured floor.
- **X11-R2.** By X11-R1, `FIT_BUDGET` (12.4x) and `REFUSAL_BUDGET` (497x) stay asserted on every leg, unchanged.
  `LARGE_FIT_BUDGET` (2.25x) becomes a reference-host bound, 2.0 s unchanged, measured best of 3 (`_best_time`), so a
  transient on the reference host does not fail it.
- **X11-R3 (what the CI legs assert instead).** On every class: the 10000-point fit's record is built (as now), and a
  scaling guard t_best(10000)/t_best(1000) <= 30, the two sizes interleaved (1000, 10000, three times) so that one slow
  period hits both. Expected 9.6 to 10 for the linear algorithm; a quadratic one gives about 100; 30 leaves a 3x
  allowance for a transient that hits only one size. It catches a complexity regression on every leg without asserting
  a host-specific number.

### 5.4 Assertions (X11-T1, a Sonnet WO; must reach `main` before REL070)

- **X11.1** `test_x11_a_10000_point_fit_within_two_seconds` asserts best-of-3 <= 2.0 s iff `machine_class()` is
  `ref-x86-64`, else skips with reason `wall-clock budget registered for ref-x86-64; this host is <class>`; it prints
  the time in both cases.
- **X11.2** A new test asserts the scaling guard of X11-R3 on every class and prints both times and the ratio. Mutation:
  an O(N^2) step inserted in the fit (for example re-summing the prefix for each point) fails it.
- **X11.3** The 50 ms and 1 s budgets are unchanged and asserted on every leg.
- **X11.4** On TR09 the X11 tests pass with the budget asserted (not skipped), and the WO's CI run shows the skip on the
  other legs and the guard passing on all four, with each leg's ratio recorded in the decisions log.
- **X11.5** The registration is amended as 5.5 in the same WO.

### 5.5 Proposed amendment (registration, not an ADR; applied by X11-T1)

`docs/derivations/X11-registration.md:430`, replace "a 10000-point fit <= 2 s (measured 0.51 s)" by "a 10000-point fit
<= 2 s best of 3 on `ref-x86-64` only (measured 0.51 s at registration, 0.885 s on 2026-12-22; L07-SPEC1 §5), and
t(10000)/t(1000) <= 30 on every class (measured 9.64)". `:115`: append "(0.885 s on 2026-12-22, best of 3)".

Card: **none**. Identity: none (tests and a derivation document only).

---

## 6. F6-WO3-3: constants with units; kind rules beyond dimensions; `expression_invalid`

### 6.1 Facts

- D12 (ADR 0065 :358-372): `expr := {c: <finite float>} | ...`; "Validation infers each node's quantity kind and
  dimension ... and refuses `expression_dimension_mismatch`". D19 freezes "D12's document format and node set
  (additions by amendment)".
- DECISION F6-WO3-3 (`git show 396ac540:docs/F6_DECISIONS.md | sed -n 4282,4300p`): a constant is dimensionless; a
  dimensioned constant is a parameter (`std.heater`'s molar masses became `M[c]`, kind `molar_mass`, the same floats);
  kinds are inferred but refuse nothing, so `temperature + temperature` passes (kind `None`).
- ADR 0001 D1.3: "`temperature + temperature` is a validation error"; `temperature - temperature ->
  temperature_difference`;
  `temperature +- temperature_difference -> temperature`; the other kinds "add no arithmetic rules beyond dimension
  checks".
- `units.combine_kinds` (`src/openflowsheet/units/__init__.py:237-275`) raises on `temperature + temperature`, on
  `temperature_difference - temperature`, and also on two distinct kinds sharing a dimension (`heat_rate + power`);
  `expressions/dimensions.py` (396ac540, `_combined` :173-180) turns every such raise into kind `None`; `neg` keeps its
  argument's kind (:154-155).
- E-F6-17: a parameter's value moves `constants_sha256`, not `model_version`; an expression document's SHA enters the
  structure (`model_version`).
- ADR 0065 "New catalogue codes" (:583-588) lists `expression_invalid` and `expression_dimension_mismatch`.

### 6.2 Rulings

- **EX-R1 (constants): the strict reading stands, no WO.** A constant stays a plain dimensionless double. A unit on a
  constant would change D12's frozen node set, bring a unit conversion into document reading (ADR 0001 D1.1: internal
  SI, display units are metadata), and put physical data into `document_sha256`, so a changed value would move
  `model_version` where E-F6-17 has a parameter move only `constants_sha256`. A dimensioned number is a parameter.
- **EX-R2 (kinds): refuse exactly ADR 0001 D1.3's two undefined temperature operations.** `temperature + temperature`
  (an `add` whose running kind and next operand are both `temperature`) and `temperature_difference - temperature` are
  refused. Every other pair of known kinds with equal dimension passes, as ADR 0001 D1.3 says ("no arithmetic rules
  beyond dimension checks"), so `combine_kinds`' distinct-kind refusal (`heat_rate + power`) is not applied: an energy
  row adds Q and W. `neg(temperature)` has no kind (an absolute temperature negated is not one), `neg` of any other kind
  keeps it. The body is compared with the document's `quantity_kind` on dimension only, unchanged: a residual row
  `T_out - T_spec` declared `temperature` (the row-scale kind, ADR 0065 D2) stays admitted.
- **EX-R3 (code).** The refusal is a new code `expression_kind_mismatch(pointer, expected, found)` (`expected` and
  `found` are kind words, e.g. `temperature_difference`, `temperature`). Neither existing code fits:
  `expression_dimension_mismatch`
  says the dimensions differ, which they do not, and `expression_invalid`'s text is about grammar and binding.
- **EX-R4 (`expression_invalid`).** Authorised: ADR 0065's catalogue list (:586) names it; D12's text not naming it is
  not a gap. No change.

### 6.3 Assertions (F6-WO3b: `expressions/dimensions.py`, the catalogue entry, `tests/f6/test_expressions.py`)

- **EX.1** Refused `expression_kind_mismatch(<pointer>, temperature_difference, temperature)`: `add(T1, T2)`;
  `add(T1, dT, T2)` (left to right: `T1 + dT` is `temperature`, then `+ T2`); `sub(dT, T1)`. The pointer is the
  offending operand's.
- **EX.2** Admitted, with inferred kind: `sub(T1, T2)` -> `temperature_difference`; `add(T1, dT)`, `add(dT, T1)`,
  `sub(T1, dT)` -> `temperature`; `add(dT, dT)` -> `temperature_difference`; `add(Q, W)` (`heat_rate`, `power`) ->
  admitted, kind `None`; `add(T1, neg(T2))` -> admitted, kind `None`.
- **EX.3** E-F6-12's three fixtures, the heater `htr_energy` and pump `mch_work` mirrors and the every-operator row are
  admitted unchanged; their `document_sha256` values and the value/Jacobian bitwise checks are unchanged.
- **EX.4** The catalogue gains exactly one code; the catalogue sha re-pin is registered with reason in the same commit.
- **EX.5** A constant with a unit member (`{c: 1.0, unit: "K"}`) stays a schema refusal, unchanged.

### 6.4 Proposed amendment (card item 3)

**ADR 0065 "New catalogue codes", line 586**, after "`expression_dimension_mismatch`," insert
"`expression_kind_mismatch` (ADR 0001 D1.3's `temperature + temperature` and `temperature_difference - temperature`
in an expression; L07-SPEC1 §6),". And D12, line 370, after "refuses `expression_dimension_mismatch`" insert "and, for
ADR 0001 D1.3's two undefined temperature operations, `expression_kind_mismatch`".

Card: **yes** (item 3). Default if the card is refused: the strict reading stands (no kind refusal) and the conflict
with ADR 0001 D1.3 is listed as a known limitation in the 0.7 release notes.

---

## 7. The card (one, three items) and the work orders

| Item | ADR text | Section | Needed before |
| --- | --- | --- | --- |
| 1 | ADR 0065 D10 :322-323, D4 :183-184; ADR 0062 D9 :219 | 1.9 | F6's merge into `main` |
| 2 | ADR 0065 D19 :492-494; ADR 0062 D13 :312-313 | 3.5 | REL070 line acceptance (L07-7) |
| 3 | ADR 0065 catalogue list :586, D12 :370 | 6.4 | F6's merge |

Work orders fed: **F6-WO7c** (S1.1 to S1.12; stacks on F6-WO7s), **F6-WO3b** (EX.1 to EX.5; small, Opus or Sonnet,
on the F6 stack), **X11-T1** (X11.1 to X11.5; Sonnet; lands on `main` before REL070), **F4-WO4d** and **F6-WO8**
(confirm rows 2 and 7), **F6-WO9** (G4.1 to G4.4 recorded; FR.2's preview fixtures and the equipment test), **GAP-3**
(closes TH-R1), and the **REL070 line file** (G4.5, FR.4, TB.1 to TB.3).

## 8. Open questions (each with a default)

- **O-S1-1** *(needs a fact)* Does a v2 unit with no material port and one outlet energy port compile on the v2 route
  (a test-only `test.heat_source`)? Measured by a WO7c probe. Default: not required in 0.7; the outlet rows of sigma are
  checked by S1.1 and S1.2 only; revisit when a `std.*` unit gains an outlet energy port.
- **O-FR-1** *(needs the user's preference)* Is "frozen" for L07-7 read as "registered" (3.2), given the pre-1.0
  policy's deferral of schema freezes to 0.9? Default: yes, disclosed in the 0.7 release notes. Alternative: drop L07-7
  from 0.7 by card.
- **O-FR-2** *(needs a fact)* Where a derived-quantity descriptor's non-`builtin` `expression` or `candidates` list is
  refused today (registry validation or nowhere). Measured by F6-WO9 with one fixture each. Default: if nowhere, F6-WO9
  adds the registration refusal `construct_unavailable(derived_quantity:expression, F6)`.
- **O-FR-3** *(needs the user's preference)* Correct the stale "Preview ... in 0.5 and 0.6" schema descriptions in 0.7
  (a registered digest move) or at the 0.9 rehearsal. Default: only where a 0.7 WO already edits that schema.
- **O-X11-1** *(needs a fact)* The 10000-point fit measured 0.51 s at registration and 0.885 s today on the same host
  class. Measured by X11-T1: the fit at X11's tested SHA and at `main`'s head, back to back on a quiet TR09. Default: if
  the ratio exceeds 1.3, a FINDING for X11's owner; the 2.0 s budget is not moved either way.
- **O-G4-1** *(needs the user's preference)* If GAP-3 is not closed before the RC cut: L07-6 stays open, or moves to 0.8
  by card. Default: ask on the REL070 line card; no denominator change.

## 9. What this document does not establish

- It establishes no numerical result of any build: CR-1, SP-1 and PR-1 are closed forms on the sheet method, an
  analytic expectation for a test, not evidence that WO7c works, and none of them is validation against data.
- S1 decides signs and validation for energy connections only; it does not decide initialisation order for connected
  duties, `heat_curve`, the D11 interval rule, or a `std.*` unit with an outlet energy port.
- GAP-4's reading gives no accuracy claim for GP-M2's std result and nothing about the 78 pending cases or a
  `composed.syn001-v1` leg.
- The freeze registration does not freeze schema bytes or promise cross-version readers (0.9 rehearsal), and does not
  decide the shapes of the preview-into-0.8 slots.
- The turbine judgment is for one case, one fluid, one method and the `h_mass` coordinate; it cites no textbook.
- X11-R1's 10x rule is calibrated on two CI failures and one host; it is a default for new wall-clock tests, not a
  measured property of the CI classes.
- EX-R2 does not change `units.combine_kinds`, which refuses distinct kinds sharing a dimension more strictly than ADR
  0001 D1.3's text; whether that is intended elsewhere is not ruled here (noted for the F6 reviewer).
