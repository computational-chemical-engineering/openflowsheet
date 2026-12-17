# F6/F5 build questions of wp/X08, round 2: rulings (LINE07-X08)

Design lane (`architect`), 2026-12-07. Brief `docs/briefs/LINE07-X08-design-round2.md`. The evidence was read on `wp/X08`
4b2a4b50: `docs/F6_DECISIONS.md` (X08-R4, R5, R6, R7, R8), ADR 0065 D6/D9/D16, ADR 0064 D1/D3,
`material/model.py` (`_evaluate_face`, C = 1 path), `material/point_eval.py`, `units_v2/points.py`, `std/feed.py`,
`phase/flash.py` `discover`, `phase/fixed_set.py` `solve_fixed_set`, `verify/v2_certificate.py:540-600`, and
`benchmarks/f6/coverage-bases.yaml`. No production code here. The precedent for form is `docs/derivations/F6-X08-batch-rulings.md`
("the batch note"). The ADR replacement texts ride on the ADR 0064/0065 acceptance card: **7-10**, **7-5 (replaced)**
and **7-11** for ADR 0065, **64-b** for ADR 0064. No item needs the `specifier`.

Work orders continue the batch's numbering: `X08-R10` to `X08-R13`. Their order is in section 5, the table in section 7.

---

## 1. X08-R4-Q1 (findings X08-R4-F1, F2): the full enthalpy flow of a `single` chain

**Ruling.** The full flow lives in the candidate slot's own named outputs. When a point holds two or more phases of one
family, the slot's per-phase outputs are the family's **pooled** values over those phases. With one phase of the family
they are that phase's own, bit for bit as today. The residuals stay as written. The certificate's routed reads switch
to the channel by slot, as the route's did in X08-R4.

**Argument.**
- A candidate slot is a phase model of the method. For a `single` method that is the fluid, however many fluid phases
  it splits into. D6 and sheet §1 define Ḣ^pt = Σ over candidate slots of `amount_weighted("h", slot)`. That identity
  holds exactly when each slot's named outputs carry its whole family. Today they carry the family's first phase only
  (`_evaluate_face`, `head = ordinal == 1`). Hence F2: −297 487.66 J/kg read instead of −734 614.78 J/kg. Hence also
  Σ_slots `amount(slot)` ≠ n_tot, the pump's Σ n·v (`std/machines.py:333, 395-404`) and every other reader in F2's list.
- Pooling, with n_f = Σ_k n_k and o_f = Σ_k n_k o_k / n_f, repairs every reader in one place (`material/`). It edits no
  unit and no manifest. It changes no bit wherever a family holds one phase, which is every path solved today except the
  chain cases. Each output in `PHASE_OUTPUTS` (h, s, v, Z, cp) is amount-weighted, so the pool is exact in exact
  arithmetic. Z pools as P·v_f/(RT), consistently. cp pools as the frozen heat capacity at fixed phase amounts.
- Rejected, **widening `point.slots` to the chain members**: this is ruling 5's rejected per-slot names. The compiled
  interface would change (`PHASE_OUTPUTS` names, point symbols, `units_v2/compile.py:365`'s candidates, D7's 2^k
  patterns, raw-read sets) for a chain whose length is known only at an opening.
- Rejected, **residuals reading the point-level `enthalpy_flow`**: every std manifest would request a new output
  (descriptor, registry and served digests move). Every v2 residual's rows would change form, so every solve moves.
  v and s would need mixture outputs of their own, and the `amount(slot)` mole reads would stay wrong.
- F1 is ruling 5's rule applied to the certificate. Routed reads take n_p and h_p by slot from the channel, and the
  guard of DECISION F6-W5b4b-3 then has nothing left to guard. The certificate's unit-residual grading reads the same
  pooled named outputs as the run, from its own fresh evaluation, so both sides describe one function.

**Identity.** `material/model.py` is in `COMPILER_MODULES`, so `compiler_sha256` moves (accepted on this branch,
LINE07-W5b6a-Q2 (a)). `registry_sha256`, served digests and F0 do not move. Every solve and certificate stays bitwise
except at a point whose family holds ≥ 2 phases. Expected there: E-F6-10 (e) through the route and its matrix twin
`std.flash`@`cubic.pr-v1`. A VERIFIED case that changes is a correction: it was graded on the same gap.

**X08-R10 (Opus; `material/model.py`, `verify/v2_certificate.py`, tests; design-lane `reviewer` at the package pass;
before X08-WO2).**
- `_evaluate_face`: for each family, list its members k in the solved slots, in signature order. If there is one
  member, the code path is unchanged. If there are ≥ 2, evaluate the family's requested items at every member (today
  only at the head). Each member's value y_k and row r_k come from `output_partials`, exactly as the head's do. n_k is
  the member's `<family>.n` value; its row is r_n,k. Then, with every sum taken from +0.0 in signature order:
  n_f = Σ n_k and r_n,f = Σ r_n,k. For each other item o: A = Σ n_k o_k, r_A = Σ (o_k r_n,k + n_k r_o,k),
  o_f = A / n_f, and r_o,f = (r_A − o_f r_n,f) / n_f. The channels (`phase_amounts`, `phase_enthalpies` and their
  rows) stay per member, unchanged.
- `v2_certificate.py`: delete the `unread` guard (556-568). The energy rows (594-605) take n_p = Σ_c
  `phase_amounts[slot][c]`, dn_p = Σ_c `phase_amount_rows[slot][c]`, h_p = `phase_enthalpies[slot]` and
  dh_p = `phase_enthalpy_rows[slot]`. Use `V2Problem._routed`'s `fls_h` expression, operand order and summation order.
- *Acceptance.* (i) The X08-R4 C1 paths that hold one phase per family: every named output and row is bitwise as
  before. (ii) At PR-LL W/H, 300 K, 5 bar (two FLUID phases): `FLUID.n` and `FLUID.h` are bitwise the pooled formulas
  evaluated on the channel's values. ṁ⁻¹·`FLUID.n`·`FLUID.h` = −734 614.78 J/kg to 1e-9 relative. The rows agree with
  central differences (F6-W4b2b-2's steps) to ≤ 1e-6 relative on the columns the quotient resolves; the amount columns
  are judged against the rounding floor (DECISION X08-R4-2). In `tests/f6/test_phase_enthalpies.py`, the head-equals-
  name assertion at this state is replaced by (ii) above, which is just as bitwise. The change follows from the ruled
  semantics and is not a relaxation. (iii) E-F6-10 (e) through the route is CONVERGED and VERIFIED, with the strict
  xfail removed. Analytic expectation (an adiabatic flash at the feed's own P of a stream already at equilibrium):
  |T_drum − 300 K| ≤ 1e-6 K, two phases, phase amounts within 1e-6 relative of the feed point's (0.50020, 0.49980).
  (iv) Logs over `tests/f5 tests/f6`, before and after, of every solve (X08-R4's harness) and every certificate row
  (`repr`, X08-R8's dump pattern). Everything is bitwise except at points whose family holds ≥ 2 phases. Each such case
  is listed with its old and new Ḣ. Any other change is a STOP. (v) `std.flash`@`cubic.pr-v1` is VERIFIED. FINDINGS
  drops X08-R4-F1 and F2. The matrix regenerates (+1). F0 passes, the surface suites pass, and the `compiler_sha256`
  move is registered.
- **7-10** (ADR 0065 D6, a new paragraph after "…Q5.A8's seam (labels set to 1.0) is the test of this design."):
  "**Families of more than one phase (LINE07-X08 round 2, ruling 1).** A candidate slot is a phase model of the
  method, named by its family's first phase (`FLUID`, `LIQUID`). When the point's evaluation holds k ≥ 2 phases of
  that family (`FLUID`, `FLUID.2`, …), the slot's per-phase outputs are the family's pooled values over those phases,
  sums from +0.0 in signature order: `<slot>.n` = Σ_k n_k, and for every other per-phase output o, `<slot>.o` =
  (Σ_k n_k o_k) / Σ_k n_k (cp: the frozen value at fixed phase amounts), with derivative rows by the same formulas; at
  k = 1 they are that phase's own. Σ over slots of `amount_weighted(o, slot)` is then the point's total over every
  phase it holds. Each phase's own amounts and molar enthalpy are read by slot index from the point's channels (D9). A
  per-phase output enters `PHASE_OUTPUTS` only with its pooled form stated here."
- **7-5 (replaced; ADR 0065 D9, same place)**: "Routed reads, the run's and the certificate's alike, take each assigned
  phase's amounts and molar enthalpy by slot, in the point's signature order, from the point's evaluation
  (`phase_amounts`, `phase_enthalpies` and their derivative rows), never by output name; a `single` method's chain
  (`FLUID`, `FLUID.2`, …) is routed like split families (LINE07-X08 ruling 5; round 2, ruling 1)."

---

## 2. X08-R5-F1: the pump's coverage p_spec outside coolprop-heos's domain

**Ruling.** Lower the pump's coverage `p_spec` to **2.0e6 Pa** for every method. D16 then requires that every pressure
in a coverage block lies inside each admitted method's declared domain, and `--check` enforces it. The triple stays
admitted.

**Argument.** The block is the unit's, and its parameters are one set by D16, so per-method parameters would be the
per-method fallback that ruling 7 (text 7-8) excluded. Recording the triple as out of domain would refuse a pump that
the method runs correctly below 5e6 Pa, which hides a capability and contradicts "the case must reach `VERIFIED`". The
defect is the choice of number. The liquid feeds in the bases are at 1e5 Pa (iapws95, wilson-ig-v2, cubic.pr-v1) and
5e5 Pa (coolprop-heos), so p_spec must lie in (5e5, 5e6]. 2e6 is a factor 4 above the highest feed and 2.5 below
coolprop-heos's bound. Δp stays measurable: about 46 W for water at 350 K and about 160 W for R134a at 280 K
(V̇ΔP/η). The pre-check turns the next such conflict into a named CI failure, not an `EVALUATION_ERROR`.

**X08-R11 (Sonnet; `std/machines.py`, `scripts/coverage_matrix.py`, the matrix JSON, the registry).**
- The pump `coverage` sets `p_spec` to 2000000.0 Pa.
- `--check` gains a pre-check over every admitted triple: each coverage parameter of quantity kind `pressure` lies in
  the method's `describe().domain["P"]`. A violation is named `coverage_parameter_out_of_domain(<unit>, <method>,
  <parameter>)`.
- *Acceptance.* coolprop-heos × `std.pump` and iapws95 × `std.pump` are VERIFIED. wilson-ig-v2 and cubic.pr-v1 are
  unchanged (`construct_unavailable`, F5-WO2). The pre-check passes on all 50 admitted triples. Any failure, including
  for an already VERIFIED triple, is a STOP that reports the domains. The std table and `registry_sha256` moves are
  registered in the same commit, and the served digests are checked (X08-R5 moved none). The matrix shows +1. F0 and
  the surface suites pass.
- **7-11** (ADR 0065 D16, directly after 7-8's inserted text): "the block's parameters are one set for every method
  (no per-method parameters), and every pressure among them lies inside each admitted method's declared domain
  (`--check` verifies it; a parameter outside is a defect of the block, not a refusal; LINE07-X08 round 2, ruling 2);"

---

## 3. X08-R7-Q1: the lever amount that rounds to zero at a saturated pure-fluid point

**Ruling.** Option (b), stated as a discovery rule of the C = 1 lever path. When `discover` would admit two phases but a
lever amount, computed exactly as the fixed-set solve computes it, is exactly 0.0, that phase is absent and the point is
the other phase alone. At a fixed set nothing changes. τ_β does not apply at C = 1. Nothing changes at C > 1.

**Argument.**
- `discover` already settles the boundary as single-phase: a spec residual of exactly 0.0 (`r_below >= 0`,
  `r_above <= 0`) admits one phase. That is why iapws95 passes. The defect is that the set is decided on r, while the
  amounts come from the lever rule. In exact arithmetic the two agree. In floating point they disagree within one ulp
  of the target, and the provider then sees a phase of amount +0.0, which ADR 0001 D3.1 defines as dormant. (b) states
  the existing tie rule in the quantity the set is made of, so it is neither a band nor a tolerance.
- It changes only points that are refused today: every provider refuses n = (0.0,), and a refusal is the only possible
  outcome. Every certificate that exists therefore stays bitwise by construction. The probe confirms it: the case
  VERIFIED, iapws95 unchanged, the rule fired once.
- Only the second lever slot can be 0.0. With f_2 < target < f_1, both differences are nonzero, rounding is monotone,
  and so 0 < β ≤ 1, first = β·total > 0 and second = total − first ≥ +0.0. The test is `amount == 0.0`, which also
  matches −0.0.
- Rejected, (a): it moves the bits of every C = 1 two-phase amount and breaks Σ n_p = n bitwise. Rejected, (c): it
  needs a new convention for an active phase of zero amount, and ĥ_p would be 0/0 in `output_partials`. Rejected,
  ADR 0064 D1's τ_β at C = 1: the closed-form lever has no conditioning reason for it, and it would reclassify points
  that evaluate today (O1 at −16 ulp, 1 − β = 4.4e-16).
- C > 1: the native multiphase solver already removes a slot with β ≤ τ_β·n (`phase/multiphase.py:456, 638`), and an
  exact zero falls inside that. When the delegating C > 1 route (F5-WO2) is built, it takes D1's τ_β, not this rule.
- At a fixed set (an opened point during the outer solve), a zero lever amount means the set no longer fits the
  iterate. That stays the refusal it is today, with the same message, and the attempt controller handles it.

**X08-R12 (Opus; `phase/flash.py`, `phase/fixed_set.py`, tests; `reviewer` (phase logic); before X08-WO2).**
- Extract the C = 1 lever block of `solve_fixed_set` (from the saturation evaluation through
  `amounts = (first, total - first)`) into one helper. `solve_fixed_set` calls the helper, as a pure refactor, proved
  bitwise by the solve log.
- In `discover`'s C = 1 branch, after the two sign tests admit two phases, call the helper with
  `active = canonical((below, above))`. If an amount is 0.0, return `_admitted((other,), candidates)` with the record
  `lever amount of <phase> is 0.0: <other> alone`. `solve_fixed_set`'s one-phase branch then solves the point, as the
  probe did.
- `discover` derives its Tsat from `below.family`, `solve_fixed_set` from `active[0].family`, and the two must be
  bitwise equal. Check this by instrumentation. Do not edit either call. A mismatch is a STOP.
- *Acceptance.* (i) In `tests/f6/test_x08_r7_saturated_point.py` (keep `bitwise_baseline`), O1 at k = 0, −1, −4
  passes as VAPOR, with T reported. Every other row of the X08-R7 table (O1 at +1, +4, +16, −16, and all O2 rows) keeps
  its phase set and the bits of its T. iapws95's 14 points are bitwise unchanged. (ii) coolprop-heos × `std.flash` is
  VERIFIED, with largest residual `residual.unit.fls_h_vapor` ≈ −1.137e-13 against 1e-6 (the probe). F6-W5b6a-F3
  leaves FINDINGS. (iii) An instrumented run over `tests/f5 tests/f6` and the matrix reports the number of times the
  rule fires. Each firing is at a point whose baseline evaluation was refused `dormant_state`. At every two-phase C = 1
  discovery, the helper's amounts in `discover` are bitwise equal to `solve_fixed_set`'s. (iv) The solve and
  certificate logs are bitwise except the coolprop flash triple. The matrix shows +1. F0 and the surface suites pass.
  `compiler_sha256` does not move (`phase/` is not in `COMPILER_MODULES`); register a move if one shows up.
- **64-b** (ADR 0064 D1, in the "π = C + 1" bullet, after "Both phases are then evaluated at saturation, inside the
  legacy guard."): "At discovery the two-phase set is admitted only if both lever-rule amounts, computed as the
  fixed-set solve computes them, are nonzero; a lever amount of exactly 0.0 (the spec target within rounding of one
  phase's saturated flow) leaves that phase out, and the point is the other phase alone, solved as a one-phase point
  (the tie rule of a spec residual of exactly 0.0, stated in the amounts). τ_β's removal does not apply at C = 1. At a
  fixed set a zero lever amount is refused as before (LINE07-X08 round 2, ruling 3)."

---

## 4. X08-R6 and batch open question 6: pr-c1 has no liquid

**Ruling.** The two-phase result comes from the method's own flash, not from PR thermodynamics. Ruling 7's continuity
argument was wrong for this method. The pair offered in open question 6 is not the right default. The default is a
third option: the NL triples wait for F5-WO2, as their 23 multicomponent neighbours do. The pair stays the fallback.

**Argument.**
- Ruling 7 assumed a liquid that can hold every component. This flash keeps H2, N2, Ar and CH4 out of its liquid (the
  bases' `omitted` reason). Each light must then go to a vapour, so at any z_light > 0 the liquid-only region shrinks
  to the single point z_light = 0, and continuity in z yields nothing.
- The measurement fits exclusion quantitatively. With insoluble lights, β_V ≈ Σz_light / (1 − y_NH3) and
  y_NH3 ≈ P_σ/P ≈ 1e5/5e6. At z_light = 1e-4 that gives 4.08e-4, against 4.1e-4 measured. A PR liquid with finite Henry
  constants (order 1e9 to 1e10 Pa) has a bubble pressure of about P_σ + Σ z_i H_i ≈ 1e5 + 400 Pa at z_light = 1e-8.
  That is single-phase at 5e6 Pa, which contradicts all 33 measured two-phase points.
- Whether this is a defect is a question for F5-WO2's design. Q5.R5 (ADR 0064 D3) keeps the provider's own TP flash
  for openings at two-candidate points of a split delegating method, so F5-WO2 may still find no liquid. Its
  certificate must also judge equilibrium for components that are absent from one phase but not from the point. That
  problem already covers every pr-c1 multicomponent triple. The NL pair is one corollary of it.
- (A) and (B) each change a rule (D5 admission, or 7-8's z > 0) to turn two triples green before the route they depend
  on exists. (B) would also test a C = 1 NH3 pump that iapws95 and coolprop-heos already cover (ruling 7). Waiting
  changes nothing now, and F5-WO2 comes before the X08 close-out (LINE07_STATE).
- One constraint follows from ruling 2. A pr-c1 `liquid` state must sit below the pump's p_spec of 2e6 Pa, so the
  re-measure grid moves to P ∈ {5e5, 1e6, 1.5e6} Pa at T ∈ {240, 260} K. Both temperatures are above P_σ(NH3), about
  1.0e5 and 2.6e5 Pa.

**X08-R13 (Sonnet; measurement only; any time).**
- At z_light = 1e-8 and 1e-5, 240 K, 5e6 Pa, record from the method's TP flash β_V, the liquid's light mole fractions
  and y_NH3, in the decisions file.
- *Acceptance (falsifier):* every x_light,L is exactly 0.0, and β_V lies within 10 % of Σz_light/(1 − y_NH3). Either
  failure returns this item to the design lane.
- Extend the `omitted` reason by those numbers. In `test_coverage_ci.FINDINGS`, name the two NL triples under F5-WO2.
  At F5-WO2's merge, re-run the grid with z_light ∈ {1e-5 … 1e-8} and the P and T above, in ruling 7's order of
  precedence.

**Card for the user** (to hub as a DECISION-REQUEST; no personal data):
- *Title:* pr-c1 has no liquid feed state for the coverage matrix.
- *Question:* The method composed.pr-c1-v1 keeps H2, N2, Ar and CH4 out of its liquid. With z > 0, no liquid-only
  state exists on the 36-point grid. The pump and flash triples on its `liquid` state (2 of 50 admitted) stay misses.
  What should happen to them?
- *Option 1 (default): wait for F5-WO2.* Action: "Keep `liquid` omitted for composed.pr-c1-v1; name the two triples
  under F5-WO2 in the coverage findings beside its 23 multicomponent misses; at F5-WO2's merge re-measure the grid
  (z_light 1e-5 to 1e-8, P 5e5 to 1.5e6 Pa, T 240 and 260 K) with F5-WO2's flash and register the first liquid state;
  if none, return this card with options 2 and 3."
- *Option 2: de-admit.* Action: "Amend ADR 0065 D5 so that std.pump and std.flash refuse composed.pr-c1-v1 at
  admission with a new catalogued code (the method's liquid cannot hold its light components); the admitted set goes
  from 50 to 48; the bases' omission becomes the refusal's documented reason."
- *Option 3: a liquid with the lights at zero.* Action: "Amend 7-8 (ADR 0065 D16) to allow, for composed.pr-c1-v1
  only, a `liquid` state of pure NH3 with H2, N2, Ar and CH4 at z = 0 (240 K, 5e5 Pa); register it and run the two
  triples on ruling 9's degenerate support (expected VERIFIED as single-component cases)."

---

## 5. Order of the work orders

At most two agents run at a time. R10, R11 and R12 each regenerate `coverage-matrix.json`, so they run one after
another.

1. **X08-R10** (ruling 1) runs first. It is the largest unblock: E-F6-10 (e) and the decanter on PR.
2. **X08-R12** (ruling 3). X08-WO2 waits on R10 and R12.
3. **X08-R11** (ruling 2), before WO2, so that its registry move is not mixed into WO2's digest registration.
4. **X08-R13** (ruling 4, measurement) runs beside any one of R10 to R12. It writes only the decisions file, the bases'
   reason text and FINDINGS. File the user's card now, with Option 1 as the default.
5. **X08-WO2** (`std.decanter`), then X08-WO3, as registered (§12 of the decanter registration).
6. After WO2: F5-WO2. At its merge, the R13 re-measure runs and the card closes or returns. Then the X08 close-out.

Expected matrix after R10 to R12: 23 of 50 VERIFIED (20 + flash@cubic.pr-v1 + pump@coolprop-heos +
flash@coolprop-heos).

## 6. Open questions (each with a default)

1. *Fact:* does R10's log change any VERIFIED case other than E-F6-10 (e) and its twin, meaning one graded on the gap?
   Default: each such case counts as a correction, is listed with old and new Ḣ, and is re-judged. A change at a point
   whose family holds one phase is a STOP.
2. *Fact:* is Tsat from `discover` bitwise equal to Tsat from `solve_fixed_set` at every C = 1 two-phase point?
   Default: yes, judging by the probe. On a mismatch, STOP. Do not change either call.
3. *Fact:* do the declared P domains of wilson-ig-v2, cubic.pr-v1 and pr-c1 contain 2e6 Pa? Default: R11's pre-check
   measures it. A conflict is a STOP that reports the domains.
4. *Fact, for F5-WO2's design pass:* which flash opens a C > 1 point of a delegating split method whose provider
   restricts a phase's support, and how does its certificate judge equilibrium for a component absent from one phase?
   Default: Q5.R5 as written, with the question put to F5-WO2's design pass.
5. *The user's preference:* the item 4 card. Default: Option 1.
6. *Fact:* does any unit read the pooled cp at a family of two phases? Default: none (no std unit reads cp today).
   R10 checks with grep and reports.

## 7. Summary

| Item | Ruling | WO | Blocks | ADR text |
| --- | --- | --- | --- | --- |
| 1 X08-R4-Q1 (F1, F2) | a family's named outputs pooled over its phases (one phase: bitwise as today); certificate's routed reads by slot from the channel | X08-R10, Opus, reviewer | E-F6-10 (e); X08-WO2 on PR; E-F6-4 (+1) | yes: 7-10, 7-5 replaced |
| 2 X08-R5-F1 | pump coverage p_spec 2e6 Pa for every method; pressures inside every admitted domain, checked | X08-R11, Sonnet | E-F6-4 (+1) | yes: 7-11 |
| 3 X08-R7-Q1 | (b): at C = 1 discovery, a lever amount of exactly 0.0 leaves that phase out; fixed sets unchanged; τ_β not at C = 1; C > 1 unchanged | X08-R12, Opus, reviewer | coolprop × `std.flash`; X08-WO2; E-F6-4 (+1) | yes: 64-b |
| 4 X08-R6, OQ6 | a property of the method's flash (liquid excludes the lights); ruling 7's argument withdrawn for it; default: wait for F5-WO2; card to the user | X08-R13, Sonnet (falsifier, then re-measure at F5-WO2) | E-F6-4's NL pair (2); nothing before WO2 | no (Options 2 and 3 would need text) |
