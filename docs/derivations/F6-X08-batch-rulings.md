# F6/F5 build questions of wp/X08: design-batch rulings (LINE07-X08)

Design lane (`architect`), 2026-12-07. Brief `docs/briefs/LINE07-X08-design-batch.md`; evidence read on `wp/X08`
77c724e8 (`docs/F6_DECISIONS.md`, `docs/F5_DECISIONS.md`, ADR 0065, ADR 0064, `docs/roadmap/foundation-rulings.md`,
sheet `docs/derivations/F6-std-seed.md`, the code paths cited per item). No production code here. ADR and sheet
replacement texts are proposed edits that ride on the ADR 0065/0064 amendment card: **7-1 to 7-9** (ADR 0065,
Amendment 7), **64-a** (ADR 0064), **S-1 to S-3** (the sheet). No item needs the `specifier` now; item 2 needs it only
on the stated failure branch.

Work orders are named `X08-R1` to `X08-R9`; their order is in section 13, the summary table in section 14.

---

## 1. ESCALATION F6-W4b3c-Q1: the singular warm start (blocks Q1.A9 (b) `SAME`, FB-04's warm case)

**Ruling.** Fix neither D8 nor the solver. The defect is the sheet's choice of trigger port. A form that labels a
connection's `h`/`T` triggers on **that connection's own port**. E-F6-9 then judges every dormancy pattern, including
patterns whose mole rows do not hold. The warm start opens regular, attempt 0 ends on the form flip at its first full
step, and the restart opening seeds S2 through the hook, which is the W4b3b ruling's G3 as written.

**Argument.**
- In every `h_mass` energy row the coefficient of ĥ_O is ṁ_O (sheet §5.1). ĥ_O's column loses rank exactly when the
  outlet's own amounts are `+0.0`, whatever the inlet does.
- Sheet §4.10 triggers the machines, the heater and the mixer on the inlet. §5.1 bridges inlet and outlet with "the
  mole rows make n_O = 0", which is true at a root and false at an opening. A warm start writes the feed's amounts and
  leaves the outlets at the root's `+0.0`. That is the pattern (inlet flowing, outlet dormant): no form is selected,
  and ĥ_O's column is −ṁ_O = −0.0. This is the measured rank 8 of 9.
- D7 already requires regularity at all 2^k patterns. `scripts/zero_flow_coverage.py` counts a pattern whose mole
  rows fail as `infeasible` and does not judge it. That narrowing hid the defect.
- The mirror pattern (inlet dormant, outlet flowing: a feed going 1 → 0) labels a *flowing* outlet under the inlet
  trigger, so a downstream point reads a label. With the outlet trigger, a field is labelled iff its connection is
  dormant, at every state.
- At a root the mole rows hold, and amounts are nonnegative (a sum of nonnegative doubles is `+0.0` only if every term
  is), so the outlet is dormant iff the inlets are. Every form selected at a root is therefore unchanged, and so is
  every converged result.
- Chains: the first full Newton step solves every linear mole row together, so each lagging outlet flows at the
  α = 1 candidate. The flipped forms change together (the screen evaluates no point, ruling R2), and the restart's
  `reopen` seeds them in plan order: one restart, not one per link.
- The flash is already conforming. ĥ_D's coefficient is the inlets' flow, so `inlet → FLS-energy` stays, and its
  outlet forms already trigger on their own ports.

**Rejected.** (a) Propagating amounts at a warm start: R1 rightly forbids the hook from writing amounts (they are not
labels), and a user-supplied start would stay singular. (b) A core fallback on a singular opening (a pseudo-inverse or
LM first step): it adds a globalization rule to shared F5 code, and it would mask real structural defects that a
singular opening correctly exposes. (c) Refusing an opening at a pattern whose mole rows fail: Q1.A9 (b) could then
never pass.

**The rider (`isen_s`).** With the outlet trigger, S2 stays labelled at x0 while `isen` (amounts n_I) is not dormant.
DECISION F6-W4b3c-2 tied the rider to S2's release (`reactivation._reader_flows`, `riders`), and that tie must go. D8's
last sentence is the rule (edit 7-3). An owned `{variable}` input is released at an opening where a point reading it is
not dormant while the variable still holds the value its tie row gave with every reading point dormant. Its seed is the
unit's `unit_code` `ReseedValue.owned` value, written before that point is opened or evaluated, whether or not the
outlet is released at that opening.

**X08-R1 (Opus; touches forms and reactivation, so the package's `reviewer` pass covers it).**
0. *Falsifier first, before any change.* Run the generator with the mole-row skip disabled, on every `std.*` unit with
   today's triggers. Prediction: failures exactly at the patterns with an inlet connection flowing and the outlet
   dormant, for pump, compressor and turbine (`zero_flow_form_missing(<unit>, mch_energy)`), heater in duty mode
   (`htr_energy`), heater in X-form mode (the no-read refusal, or the X-form row named), and mixer (`mix_energy`). No
   failures for feed, sink, valve, splitter or flash. Record the table. **A different failure set stops the order.**
1. Change `trigger` to `{port: "outlet"}` in `src/openflowsheet/std/{machines,heater,mixer}.py`. Regenerate
   `registry/builtin/std.json` and its fixture. Update `SHEET_4_10` in the generator to sheet edit S-1.
2. Generator: checks 1, 2 and 4 at **every** pattern for registered units. Check 3 (label bitwise after the block
   solve) stays on patterns whose mole rows hold. New check 1′ per connection: a label on a connection's field is
   present iff the connection is dormant; a failure names the form, and the message is a CI message with no catalogue
   entry. The probe units in `tests/f6/probe_units.py` are exempt by name: they exercise the contract's swap mechanics,
   their swap rows carry no ṁ, and they keep today's rule set in `test_zero_flow_coverage.py`.
3. `units_v2/reactivation.py`: release riders by their reading point's dormancy, as above. Remove the `_reader_flows`
   start-seed coupling. Keep G6's mutation hook so the rider release can still be disabled.
4. Tests: un-xfail `test_c3_warm_root_same_as_cold`. Rewrite C2 to W4b3b's G3: S1 is seeded causally at x0, S2 is not
   seeded at x0 (it is dormant and labelled), and S2 at attempt 1's opening is bitwise `Turbine.reseed` at that x.

*Acceptance.* Step 0's prediction is met exactly. E-F6-9 passes at every pattern × specification set for every
`std.*` unit. Q1.A9 (b) on FB-04's store has `LABEL_INPUTS.count == 0`, also per site (screen, opening, reopen,
residual, closure). The expected attempt count is 2; another count is reported, not failed by itself. The final
signature equals the cold start's, with max |Δx|/max(1,|x|) ≤ 1e-9. G6 (rider release disabled) gives count ≥ 1 and
names `turbine#isen`. FB-04's warm case (W4b3's C4) is re-run and its outcome recorded. A before/after solve log over
`tests/f5 tests/f6` (outcome, attempts, sha256 of x) registers every move with its cause; only warm-start and coverage
tests are expected to move. Q1.A9 (a) and (c) and `test_fb04_verified` stay bitwise. F0 PASS. Surface suites pass.
`compiler_sha256` and `registry_sha256` moves are registered.

**ADR and sheet text.**
- **7-1** (ADR 0065 D7, inserted after "…or the slot inactive)."): "**A port trigger is the labelled quantity's own
  port** (LINE07-X08 ruling 1): a form whose label targets a connection's `h` or `T` triggers on that connection's
  port; one whose label targets a unit-owned ĥ triggers on the port whose amounts are the amounts of the state point
  that ĥ defines (`std.flash`'s ĥ_D: the inlet). A connection's field is then labelled exactly when the connection is
  dormant, at every state, a start included."
- **7-2** (ADR 0065 D7, coverage sentence): replace "for every dormancy pattern of a unit's material ports (all 2^k
  patterns, k ≤ 6; larger k sampled with a fixed seed)" with "for every dormancy pattern of a unit's material ports
  (all 2^k patterns, k ≤ 6; larger k sampled with a fixed seed), whether or not the unit's mole rows hold at it (an
  opening may present such a pattern: a warm start writes a feed's amounts while the outlets keep the root's)". After
  "…and fails CI." add: "At every pattern each connection's field is labelled iff the connection is dormant."
- **7-3** (ADR 0065 D8, last sentence, replaced): "An owned variable that is a state point's `{variable}` input is
  re-seeded at an opening where a point reading it is not dormant while the variable still holds the value its tie row
  gave with every reading point dormant: the seed is the value its tie row gives at the opening (the unit's
  `unit_code` seed's `ReseedValue.owned`), written before that point is opened or evaluated, whether or not the unit's
  outlet is released at that opening (sheet C6; Amendment 6; LINE07-X08 ruling 1)."
- **S-1** (sheet §4.10, Forms column): mixer "all inlets → `MIX-energy`" becomes "outlet → `MIX-energy`"; heater
  "inlet → `HTR-energy`, or the X-form spec (C5)" becomes "outlet → `HTR-energy`, or the X-form spec (C5)"; pump,
  compressor, turbine "inlet → `MCH-energy`" becomes "outlet → `MCH-energy`". The flash row is unchanged.
- **S-2** (sheet §5.1, replace "When the trigger port is dormant the mole rows make n_O = 0, the row's ĥ_O entry
  vanishes, and"): "The trigger is the port whose amounts are the coefficient of the labelled ĥ: the outlet for ĥ_O,
  the inlets for the flash's ĥ_D (ADR 0065 D7, LINE07-X08 ruling 1). When it is dormant the row's ĥ_O entry vanishes
  whether or not the mole rows hold (a start need not satisfy them); at a root, where they hold,".

---

## 2. Finding F6-W4b3c-F1: Q1.A9 (b)'s 1.3e7 J/kg floor

**Ruling.** The floor stands and the case is what is wrong. Q1.A9 (b) runs on a water record that carries Δf h°, the
premise the floor cites, composed on `ELEMENTAL-ref-v1` without `anchor_defaulted`. FB-04's s05 store (datum 0) keeps
its (b) tests as a second leg, without the floor.

**Argument.** ADR 0063 D4 step 4: Δ = Δf h°_c − h^m_c when the record has a formation entry, else datum 0.
`FB04-registration.md` (Convention row) states that the s05 record has no formation data (anchor `ig`, datum 0). So
ĥ_l(300 K) = −2.435e6 J/kg on that store is correct, and |Δf h°(H2O, g)|/M ≈ 1.342e7 J/kg cannot appear there: the
W4b3b premise "the ELEMENTAL-ref-v1 store" meant a store with formation data. The floor has two purposes:
discrimination (any nonzero gap suffices for the bitwise check) and making the label-kept mutation fail loudly. On a
formation store, ĥ = +0.0 lies 1.34e7 J/kg above the ideal gas at 298.15 K, thousands of kelvin for water vapour,
outside the method's box: "refused out of domain". On datum 0, ĥ = +0.0 at 101 325 Pa is a legitimate two-phase state
(about 373 K, quality about 0.94). There the label-kept defect is silent, which is why the counter, not the domain, is
the general detector. Changing the store keeps every registered number. The expected seed on the formation store is
about −1.586e7 J/kg (liquid at 300 K); the measured value is recorded.

**X08-R2 (Opus; tests and a test-only fixture; after R1).** The store: reuse an iapws95 water record with
`standard_formation_enthalpy` if F4's tests already compose one. Otherwise build a test-only record: s05's record plus
the s10 water record's `standard_formation_enthalpy` −241 824.621 625 364 96 J/mol (and its s° for the S shift, copied
verbatim), `anchor_phase: ig`, provenance stated, committed with its SHA-256, registered only in test registries (the
`test.syn001-elemental` precedent). In `tests/f6/test_reactivation.py`, on that store: |ĥ_S1| > 1.3e7 J/kg at the warm
opening and bitwise its causal evaluation; count 0; `SAME` as cold (≤ 1e-9, signature equal). The label-kept mutation
gives count ≥ 1 and the opening refused out of domain (EVALUATION_ERROR with the DomainError text recorded); this
un-xfails `test_c2_mutation_keeping_the_label_is_refused_out_of_domain`. The FB-04 leg runs the same assertions minus
the floor and minus the domain refusal; its mutation asserts count ≥ 1. **If the formation store does not compose**
(any `anchor_*` refusal): stop that half, keep the strict xfails, record the refusal. *Specifier needed* only then, to
re-register (b)'s floor and mutation for a datum-0 store.

**ADR text:** edit 7-4, with item 3.

---

## 3. Finding F6-W5b5-F1: Q1.A9 (c)'s mutation control

**Ruling.** Q1.A9's mutation control is registered for (b) only. For (c), the control that applies is that keeping the
label makes (c)'s own bitwise opening assertion fail. That is met, so the counted form leaves the E-F6-7 table.

**Argument.** Q1.A9 reads: "Mutation control: keeping the label instead, (b) evaluates ĥ = +0.0 J/kg (count ≥ 1),
refused out of domain". It names (b) only. A mutation control proves that an acceptance check detects the defect it
guards. For (c) that defect (the label kept at a restart) is detected by (c)'s bitwise assertion
(`test_q1_a9_c_mutation_keeping_the_label_fails_the_bitwise_seed`, passing). Requiring the counter to see it needs a
downstream reader of V, which is a different flowsheet that tests the counter, not (c). Retiring a criterion that
Q1.A9 never registered is a reading of the criterion, not a relaxation of it.

**Build consequence (in X08-R2, Sonnet-sized).** Delete the strict xfail
`test_q1_a9_c_mutation_keeping_the_label_counts_or_is_refused` and cite this ruling in the E-F6-7 table. Optional,
non-blocking quality: a variant (c-r) with V → `std.heater` → sink, whose label-kept mutation must count ≥ 1 at the
`reopen` site, proving the counter on the restart path. Build it if that case solves, and record the reason if it is
not built.

- **7-4** (ADR 0065 Exit tests, E-F6-7 replaced): "**E-F6-7** Q1.A9 (a)–(c). The mutation control is Q1.A9's, on (b):
  keeping the label counts ≥ 1 and the opening is refused out of domain. (b) runs on a store whose water record carries
  `standard_formation_enthalpy`, the premise of its 1.3e7 J/kg floor (a datum-0 store is an extra leg without the
  floor). For (c), keeping the label at the restart fails (c)'s bitwise opening check (LINE07-X08 rulings 2, 3)."

---

## 4. Finding F6-W4b1-F2: no `specific_enthalpy` row tolerance in `F6-compiled-v1`

**Ruling.** Amend `F6-compiled-v1` in place (it is on `main` but not in v0.6.0): row tolerance `specific_enthalpy` =
**1e-6 J/kg absolute, relative 0**, with scale the existing nominal 2.0e5 J/kg.

**Argument.** The rows of this kind are label rows and copy rows (ĥ_out − ĥ_source, unit coefficient). Their floor is
a few ulp of |ĥ|. On formation-data conventions |ĥ| reaches about 1.6e7 J/kg (liquid water) and about 4e7 J/kg (hot
H2): ulp 1.86e-9 and 7.45e-9 J/kg, so 1e-6 is 130 to 540 ulp and reachable. The table's "otherwise 1e-9" is below one
ulp for |ĥ| ≥ 2^23 ≈ 8.4e6 J/kg and would make label rows unconvergeable on formation stores, so it is rejected. As a
check: 1e-6/2e5 = 5e-12 matches pressure's and heat rate's 1e-11 class; 1e-6 J/kg × 1 kg/s = 1e-6 W, the heat-rate
tolerance; and it is ×10 below FB-04's ĥ comparison tolerance (1e-5 J/kg). The probe policy's 1e-9 + 1e-12 × 1e6 =
1.001e-6 is the same number to 0.1 %. Relative 0 keeps the table uniform. One value serves the solve and the
certificate (F6-CERT1-F2 is the same gap).

**X08-R3 (Sonnet).** In `src/openflowsheet/orchestrator/compiled_policy.py`, set `_ROW_TOLERANCES["specific_enthalpy"]
= 1e-6`. Re-pin `policy_sha256(F6_COMPILED_V1)` (`tests/test_f8_route_policy.py`) and every served digest it moves, in
the same commit with the cause (the `without_<pkg>` pattern for a surface digest). Un-xfail
`test_cf2_fb04_at_zero_feed_under_f6_compiled_v1`. Re-run the 4 POL triples (valve, splitter × coolprop-heos,
iapws95): no `PolicyScalesError`, and each is `VERIFIED` or a named miss. The probe policy is unchanged. Acceptance:
the f5/f6/f8 solves are bitwise (only the policy document's sha moves); F0 PASS; surface suites pass. **ADR text:**
none; ADR 0065 names the policy, not its values.

---

## 5. Finding F6-W5b4b-F1 = F5-W2a2-3: per-slot outputs of a `single` chain

**Ruling.** Add a value channel beside `phase_amounts`, not output names: `PointEvaluation.phase_enthalpies` (per slot
in signature order, molar h_p in J/mol, the quantity `<label>.h` carries) and `phase_enthalpy_rows` (dh_p/d(inputs),
in `phase_amount_rows`' layout), both `repr=False, compare=False`. Every routed read takes per-slot n and h by slot
index from these two channels, never by output name. That covers the route's `_flash_start`, `V2Problem._routed`'s
amount and `fls_h` rows, and the `phase_outlet` seed.

**Argument.** Routing assigns slots (signature order) to ports, so reading by slot index is what routing means. That
read is the same for split families (VAPOR, LIQUID) and for `single` chains (FLUID, FLUID.2). Per-slot output names
(F5-W2a2-3's alternative) would change the compiled interface (`PHASE_OUTPUTS`, the point's outputs and symbols), and
they would leave two read mechanisms: amounts by channel (F6-W4b2b-2) and h by name. The channel moves no repr,
equality or output byte. Filled from the same arrays as the named outputs, it is bitwise equal to them by
construction. With one source per slot, Ḣ_p = n_p h_p stays consistent with the routed amount rows. Identity:
`material/model.py` is in `COMPILER_MODULES`, so `compiler_sha256` moves (accepted on this branch, LINE07-W5b6a-Q2
(a)); v1 never reads these fields, so F0 is untouched.

**X08-R4 (Opus; `material/` and the route; `reviewer`; before X08-WO2).** Fill the channel wherever `phase_amounts` is
filled (face path, composed π = 1 path, C = 1 two-phase path). Switch the readers listed above. Acceptance:
(i) on every existing named-output path (iapws95 TP and PH two-phase, coolprop-heos, the sheet method at C = 3, cubic
PR face), `phase_enthalpies[k]` and its row are bitwise `<label_k>.h` and its derivative row; (ii) at the E-F6-10 (e)
PR two-liquid state (X08-pr-synthetic-v1, W/H/HO), the rows against central differences with F6-W4b2b-2's steps
(1e-6 mol/s, 1e-3 K, 1 Pa) agree to a worst relative difference ≤ 1e-6 (amounts measured 1.76e-8); (iii)
`test_e_f6_10_e_through_the_route` un-xfailed, `std.flash` on the two-liquid PR drum through the route `VERIFIED` or a
named miss beyond the channel; (iv) a before/after log over `tests/f5 tests/f6` shows every solve bitwise; (v) F0
PASS, surface suites pass, `compiler_sha256` move registered.

- **7-5** (ADR 0065 D9, inserted after "…Q4.R9, R13)."): "Routed reads take each assigned phase's amounts and molar
  enthalpy by slot, in the point's signature order, from the point's evaluation (`phase_amounts`, `phase_enthalpies`
  and their derivative rows), never by output name; a `single` method's chain (`FLUID`, `FLUID.2`, …) is routed like
  split families (LINE07-X08 ruling 5)."

---

## 6. ESCALATION F6-W5b6b-Q1: a text structural parameter (`work_model`)

**Ruling.** Option (a). A **choice parameter** is carried in the v2 revision as a JSON string, by an additive
amendment of ADR 0062 D11 and ADR 0065 D2. `std.pump`'s `coverage` gives `work_model` the value `"isentropic"`.

**Argument.** D2's grammar already declares string domains (`domain.values`) for structural parameters: `std.pump`'s
`work_model` today, and `std.pid`'s `action: direct | reverse` (D10) when it is built. So the defect is in the instance
schema, which types every value as a quantity, not in the unit. (b) would encode a name as an index into a list whose
order is not identity-bearing: unreadable, and silently wrong after a reorder. (c) would multiply unit ids per choice
(pump ×2, pid ×2, and every later choice), reverse F6-W5b3-3's union manifest, and contradict D16's text. The user
allows outward interfaces to be redesigned now, by ADR and without shims. The schema change is additive: every v2
document valid before stays valid and parses to the same objects, and v1 is untouched.

**X08-R5 (Opus).**
- `schemas/process-revision-v2.schema.json`: the `parameters` map's value becomes `oneOf: [quantity $ref, {type:
  string, minLength: 1}]`.
- `revision_v2/parse.py` passes strings through, and the route's `_si` leaves them unconverted.
- Validation against the manifest: a string only on a choice parameter (`structural: true`, `manipulable: false`,
  `domain.values` all strings) and only a member of `values`. A quantity on a choice parameter, a string on any other
  parameter, or a string outside `values` is refused with the existing catalogue code `parameter_quantity_invalid`
  (no new code).
- `std/machines.py`: the pump's `coverage` names `work_model: "isentropic"`. This file is shared with R1, so run R5
  after R1.
- Registry and served-digest moves are registered in the same commit.

*Acceptance:* every committed v2 revision fixture (`tests/`, `benchmarks/`) validates and parses to the same
canonical bytes (a sha256 list before and after, identical). PMP-W built from a revision document with `"work_model":
"incompressible"`, without the `_builder` patch, reproduces F6S.A8's numbers bitwise. Three refusal tests (string
outside `values`, string on `p_spec`, quantity on `work_model`) each give `parameter_quantity_invalid`. The 4 WM
triples run (`VERIFIED` or a named miss). F0 PASS; surface suites pass. The branch merges only after 7-6 and 7-7 are
accepted.

- **7-6** (ADR 0065 header, **Amends** list, new item): "- ADR 0062 D11 (LINE07-X08 ruling 6): an instance's
  `parameters` value is a quantity or, for a choice parameter (D2), a string; additive (every v2 document valid before
  is valid after and parses to the same objects; v1 untouched)."
- **7-7** (ADR 0065 D2, `parameters` row, replace "`domain: {min?, max?, values?, integer: bool}`"): "`domain: {min?,
  max?, values?, integer: bool}` (`values` are numbers, or strings for a **choice** parameter: `structural: true`,
  `manipulable: false`, `quantity_kind` `dimensionless`, whose instance value is a string from `values`; any other
  value, or a string on a non-choice parameter, is refused `parameter_quantity_invalid`)".

---

## 7. ESCALATION F6-W5b6a-Q1 and finding F2: pr-c1 has no liquid with z > 0

**Ruling.** Read D16 as written. A unit names one state, and every admitted method's bases entry carries it with every
component at z > 0. There is no per-method fallback and no z = 0 component. pr-c1's `liquid` is a measurement still to
be made, not a question of reading.

**Argument.** A fallback changes what a case tests. A pump on vapour is refused by the verifier's own check (7) (a pump
inlet with VAPOR active), so it can never be `VERIFIED`; a flash on vapour by cooling is a different case. z = 0 lights
make a degenerate support (item 9). They also dodge F1: with one component at z > 0 the delegating phase service
admits the point, so the triple would pass by not testing what F5-WO2 must make work. A trace-light liquid is the real
use case (liquid ammonia product with dissolved H2, N2, Ar, CH4), and it exists for any EOS: at P strictly above
P_σ(NH3) (about 1.0e5 Pa at 240 K) pure liquid NH3 is strictly stable, stability is continuous in z, so small enough
z_light is single-phase. The measured two-phase at z_light = 1e-4 each and 3e7 Pa only shows that PR-C1's Henry
constants are large.

**X08-R6 (Sonnet; low priority, the triples stay behind F1/F5-WO2 anyway).** Grid search with the method's own TP
flash (`coverage_matrix.measure`): z_light ∈ {1e-5, 1e-6, 1e-7, 1e-8} each (four lights equal, NH3 the rest), P ∈
{5e6, 1e7, 3e7} Pa, T ∈ {240, 300, 350} K, taken in that order of precedence (largest z_light first, then lowest P,
then lowest T). Register the first `[LIQUID]` state in `benchmarks/f6/coverage-bases.yaml` (`--check` re-measures it).
Record the whole grid in the decisions file. If no state qualifies, `liquid` stays omitted and the two NL triples stay
honest CI failures (open question 6).

- **7-8** (ADR 0065 D16, after "…and the manifest's `coverage` block, whose `feed` names one state;"): "every admitted
  method's entry carries that state with every component at z > 0 (no per-method fallback; LINE07-X08 ruling 7);".

---

## 8. Finding F6-W5b6a-F3: `stream_point_refused(O1)` at a saturated pure-fluid outlet (coolprop-heos)

**Ruling.** The verifier is right to fail on a refusal, and the case is a correct case. A pure fluid's two-phase flash
always has saturated outlets, so the defect is in the method's PH evaluation at its own saturation boundary, pending
the reproducer. No band, tolerance or solver phase hint enters the verifier.

**Argument.** For C = 1 below T_c, (P, ĥ) with ĥ ∈ [ĥ_L,σ(P), ĥ_V,σ(P)] fixes the state uniquely (T = T_σ(P), β from
the lever rule). At ĥ = ĥ_V,σ the PH problem is well posed: T is continuous, and only dT/dĥ jumps. The flash produced
O1's ĥ from the method's own saturation, so O1 is inside the method's domain by construction, and iapws95 verifies the
same case. If coolprop-heos refuses in a band around saturation, then no pure-fluid flash on it can ever be
`VERIFIED`, and an admitted triple that cannot pass faults the method, not the check. Accepting the solver's phase set
or a tolerance would make the verifier depend on the solver (ADR 0064 D7, Q5.A3). **Missing fact:** the exact refusal
text and the layer it comes from (CoolProp, the adapter's `_guard`/`domain_refusal`, or the phase service's C = 1
path).

**X08-R7 (Opus; diagnosis first).** Write a reproducer test: the verifier's fresh composition, `stream_point` at O1's
(n, ĥ, P) from the converged run, plus ĥ ± k ulp (k = 1, 4, 16), and the same for the liquid outlet. Record the
refusal text and layer. Fix only a defect that needs no new numerical rule. If the fix needs a band, a tolerance or a
boundary-classification rule, stop and return to the design lane with the numbers. If fixed: the coolprop-heos ×
`std.flash` triple is `VERIFIED`, the iapws95 case and every existing certificate stay bitwise, F0 PASS. Until then the
triple stays a recorded FAILED. **ADR text:** none.

---

## 9. Finding F6-W5b2b-F4: stability on a degenerate (zero-amount) support

**Ruling.** Stability on a degenerate support is the stability of the support's reduced system, exactly. The verifier
dispatches by the method, not by the support's size. A method with a phase-model face is judged on its face at every
support size ≥ 1, restricted to the support. A faceless method keeps the C = 1 frozen-protocol path.

**Argument.** For n_i = +0.0, d_i(z) = ln z_i + ln φ_i(z) = −∞, so the tangent-plane distance of any trial phase with
w_i > 0 is +∞. Trial phases containing absent components never destabilize, and the minimum of tm lies on the
support's face. This is exact, and physical: no phase can hold a component the system lacks. ADR 0064's equilibrium
already takes unknowns only "for each component i of its support with z_i > 0", and the verifier must judge that same
problem. At a one-component support the reduced test is the scalar test, tm* = ln φ_trial − ln φ_ref per inactive
candidate. The failure is a dispatch defect: `phase_check` sends a one-component support to the C = 1 path, which asks
`evaluate_phase` for `lnphi_<c>`, and native compositions do not serve that item (`SERVED = (h, s, v)`), while `_many`
already evaluates on the face. Rejected: serving `lnphi_<c>` from native compositions, which would be a second ln φ
path in F4's provider. The support test is `amount == 0.0` after signed-zero normalisation (D7's dormancy test), with
no threshold.

**X08-R8 (Opus; `verify/`, so `reviewer`).** In `verify/phase_check.py`: a method with a face goes to `_many`, with
absent components excluded from trial phases, residuals and sums (no ln 0 evaluated). A method without a face takes
the C = 1 path at support size 1 and stays `unsupported` otherwise, as today. *Acceptance:* pure B at 359 K (sheet
method, F6-W5b2b-F4's case) passes `equilibrium`, `spec` and `stability` with claim `exact` and grades `VERIFIED`; tm*
is recorded. A 2-of-3 support case passes. Mutation: the pure-B state claimed LIQUID above B's saturation temperature
at that P gives stability `fail`. A before/after of every check result over `tests/f5 tests/f6` is bitwise for full
supports. `tests/f5/test_phase_check_c1.py`'s independence pin holds. F0 PASS.

- **64-a** (ADR 0064 D7, after "…with a fresh composition (Q5.A3)."): "The verifier judges the point's support, the
  components with n_i ≠ 0.0 after signed-zero normalisation, as the solver does: absent components are excluded from
  trial phases and from every residual and sum. A method with a phase-model face is judged on its face at every support
  size; the frozen-protocol C = 1 path serves only methods without a face (LINE07-X08 ruling 9)."

---

## 10. Finding F6-W5b2b-F1: no βP point (the heater's quality mode)

**Deferred to F5-WO1, with reason.** The XP point is ADR 0064's PBETA specification (D1 lists "T for PH, PS and
PBETA"; F5-W2a2-2 keeps TV, PBETA, TBETA as `flash_spec:<names>` for F5-WO1). It is a new numeric in `phase/`, owned by
F5. The compile's typed refusal `construct_unavailable(state_point_spec:vapor_fraction/P, F5-WO1)` is the honest
answer until then, and the strict xfail `test_f6s_a4_quality_b25` stays. No WO now. Whether F6 may merge with this
half blocked is open question 5.

---

## 11. Findings F6-W5b1b-F1 and F6-W5b2b-F3: a solved copy lands ±1 ulp off its label

**Ruling.** Option (A), an exact final pass ("settle"). (B) is rejected: reading "bitwise" as "within one ulp" relaxes
a registered claim (sheet §5.2, Q1.A9 (a), F6S.A3/A5, D7's dormant label).

**Design.** An optional protocol member `CompiledProblem.settle(x) -> x`. The contract calls it on the x of an attempt
whose Newton outcome is CONVERGED, before any closure test reads x; the settled x is what closure reads and what
`ContractResult` returns. A problem that does not implement it is never called, which covers every F5 problem.
`V2Problem.settle` sets x[target] := x[source] exactly (`+0.0` for a `zero` label) for every present label row and
every copy row of a `copy_inlet` unit (splitter branches, valve outlet), in plan order. It returns `x` itself (`is`)
when nothing changes. These rows have unit coefficients and no ṁ, and Newton leaves them within one ulp (measured), so
x moves by at most one ulp, at copy targets only. Readers of a copy target see ṁ = +0.0 (dormant), or a downstream
copy settled after it in plan order, or a point whose inputs move by one ulp (residual change at rounding level,
re-checked by the certificate). Replay recomputes the settle.

**X08-R9 (Opus; last, after R1; touches `phase/contract.py`).** *Acceptance:* `test_q1_a9_a_the_root_from_the_probes_
cold_start` and `test_f6s_a4_c5_dormant_from_a_far_start_is_bitwise` pass; F6S.A3/A5 and Q1.A9 (a) are bitwise from
every measured start (0.0, −1e5, 1e6, 2.9e6, 1.5 ĥ_I). F5 solves are bitwise and `settle` is never called on them. The
before/after log shows moves only at copy targets, each ≤ 1 ulp and listed. E-F6-9 is unchanged. F0 PASS.

- **7-9** (ADR 0065 D7, appended to the paragraph on carrying the coordinate): "At a converged attempt the problem
  settles each present label row and each `copy_inlet` unit's copy row exactly, in plan order (the target takes its
  source's value, or `+0.0`), before closure: the bitwise label (Q1.R4) and the bitwise copy (sheet §5.2) are
  properties of the root, not of the start (LINE07-X08 ruling 11)."
- **S-3** (sheet §5.2, after "…returns the label bitwise"): "at the root, by the settle pass of ADR 0065 D7 (a Newton
  update alone is bitwise only from favourable starts, finding F6-W5b1b-F1)".

---

## 12. DECISION F6-W5b3-5: the `single` exemption from the machines' character test

**Deferred, with reason.** A check stricter than the sheet can only turn a `VERIFIED` into a `FAILED`, never the
reverse, and no admitted case exercises it today: the cubic machines are behind F1/F5-WO2. "The verifier does not see
split/single" is a plumbing gap, not a limitation, because the method description carries `fluid_model`
(`phase_check.py` already reads `description.fluid_model`). The work order that first runs a `single` method through a
machine case builds the exemption from that field, with one case per branch. No WO now.

---

## 13. Work-order order, overlaps and gates

Order (the LINE07 rule allows at most two agents at a time):
1. **R3** (Sonnet, independent).
2. **R1** (Opus; the core; step 0 first).
3. **R2** (after R1).
4. **R4** (independent; before X08-WO2).
5. **R5** (after R1; shares `std/machines.py`).
6. **R8** (independent).
7. **R7** (independent; diagnosis).
8. **R6** (Sonnet, any time).
9. **R9** (last; `phase/contract.py`).

The orchestrator applies 7-1 to 7-9, 64-a and S-1 to S-3 as one docs-only commit when the card carries them; engineers
do not edit the ADRs or the sheet. Every order also runs the LINE07 surface suites and F0 and registers each digest
move in its own commit.

**Exit projection, not a gate.** E-F6-7: all rows passing after R1 and R2 (the (c) counted row retired by ruling 3).
E-F6-4 case half: 15/50 now. Adding POL 4 (R3), WM 4 (R5), F6-W5b4b-F1 1 (R4) and F3 1 (R7, if fixed) gives at most
25/50 before F5-WO2. NL 2 stays behind F1 whatever R6 finds.

## Open questions (each with a default)

1. (fact) R1 step 0's failure set may differ from the prediction. **Default:** stop R1 at step 0 and report; no
   trigger changes without the predicted set.
2. (preference) The user's three-source rule for a load-bearing derivation. **Default:** R1 step 0 is the numerical
   falsifier. A `derivation-checker` pass on ruling 1's rank argument before 7-1 and S-2 are applied is recommended, at
   the orchestrator's discretion.
3. (fact) D7's dormancy relies on solved amounts landing on exact `+0.0`. The outlet trigger reads the same connection
   a downstream inlet trigger already reads, so there is no new exposure. **Default:** none; a converged root with a
   1e-17 amount would be a D7 finding.
4. (preference) The matrix covers the pump's `isentropic` model only (one case per triple, D16). **Default:** yes;
   `incompressible` is covered by PMP-W (F6S.A8).
5. (preference, the user) May F6 merge with F6S.A4's quality half blocked on F5-WO1, refused typed? **Default:** yes,
   recorded `blocked` in the manifest; asked at the merge card.
6. (fact, then the user) The pr-c1 grid may give no liquid. **Default:** the NL triples stay failing. If so, the user
   decides between de-admitting liquid units on pr-c1 and accepting a z = 0 liquid (which then depends on R8).
7. (fact) The cause of the coolprop refusal is unknown. **Default:** R7 diagnoses only; a fix that needs a band
   returns here.
8. (fact) The generator's routing `infeasible` (a routed port flowing with no phase routed to it) is not judged by this
   ruling. **Default:** unchanged; revisit with X08-WO2 (`std.decanter`).
9. (fact) R9's one-ulp move at a flowing copy could in principle flip a downstream phase set at closure. **Default:**
   accept; closure handles it as any disagreement (a restart), and the log names it.

## 14. Summary table

| Item | Ruling | WO | Blocks | ADR/sheet text |
|---|---|---|---|---|
| 1 W4b3c-Q1 warm singular | trigger on the labelled connection's own port; coverage at every pattern; riders by reading-point dormancy | R1 (Opus) | E-F6-7 (b) `SAME`; FB-04 warm case | yes: 7-1, 7-2, 7-3, S-1, S-2 |
| 2 W4b3c-F1 floor | floor stands; (b) on a Δf h° water record; datum-0 leg without floor | R2 (Opus) | E-F6-7 (b) floor and mutation | yes: 7-4 |
| 3 W5b5-F1 (c) control | bitwise check is (c)'s control; counted form retired | in R2 | E-F6-7 (c) | yes: 7-4 |
| 4 W4b1-F2 h tolerance | `specific_enthalpy` 1e-6 J/kg abs, rel 0, in place | R3 (Sonnet) | E-F6-4 (POL 4); CF-2 | no |
| 5 W5b4b-F1 per-slot | `phase_enthalpies` channel; routed reads by slot | R4 (Opus) | X08-WO2; E-F6-4 (1); E-F6-10 (e) route | yes: 7-5 |
| 6 W5b6b-Q1 text param | (a): choice parameter as a string; pump coverage `isentropic` | R5 (Opus) | E-F6-4 (WM 4) | yes: 7-6, 7-7 |
| 7 W5b6a-Q1 pr-c1 liquid | D16 as written, z > 0; trace-light grid | R6 (Sonnet) | E-F6-4 (NL 2, also behind F1) | yes: 7-8 |
| 8 W5b6a-F3 stream point | verifier and case right; method defect pending reproducer | R7 (Opus) | E-F6-4 (F3 1) | no |
| 9 W5b2b-F4 degenerate support | reduced-support stability; dispatch by face | R8 (Opus) | CERT-2 CR-1 pure-B `VERIFIED` | yes: 64-a |
| 10 W5b2b-F1 βP | deferred to F5-WO1 (PBETA) | none | F6S.A4 quality half | no |
| 11 W5b1b-F1/W5b2b-F3 ulp | exact settle pass (A); (B) rejected | R9 (Opus) | F6S.A3/A5, Q1.A9 (a) extra starts | yes: 7-9, S-3 |
| 12 W5b3-5 `single` exemption | deferred to the first `single` machine case | none | none now | no |
