# F6 certificate at zero-flow forms and routed outlets: ruling LINE07-F6-cert (2026-12-06)

Design lane (`architect`), advice only. Brief `docs/briefs/LINE07-F6-cert-ruling.md`. Answers findings F6-W5b2-F1
(FEED-Z held by check (8)) and F6-W4b2b-F1 (routed rows fail check (1)). Code read at wp/X08 8caaf801:
`verify/v2_certificate.py`, `application/v2_compiled_run.py` (`V2Problem.open_forms`, `_routed`, `swapped_rows`,
`run_v2_compiled`), `units_v2/forms.py`, `units_v2/compile.py`, `phase/contract.py` (`Slot.entry`, `ContractResult`),
`material/model.py` (`discover`, `signature`, `_dormant_result`).

## 1. Scope

In scope: what checks (1) and (8) of D-S6 evaluate when forms are selected or outlets routed; how the verifier selects
them; swapped rows; agreement of the run's selection with the verifier's; the evidence fields this needs.

Out of scope: F6-W5b2-F2 (mixer pressure rows), the C > 1 refusal of routed units (DECISION F6-W5b1c-5),
reactivation (D8), `zero_holdup_forms` (TX), `heat_direction`, and any change to the solver, the contract or the
compiler.

## 2. Invariants

- No module of `COMPILER_MODULES` (the import closure of `units_v2/compile.py`, `material/*` included) changes.
  `compiler_sha256` stays `465ac10b…`, so no `model_version` moves. `phase/`, `std/` and `models/` are untouched, and
  F0 passes.
- A run with no form the verifier selects, no form the run claims `present` and no routed instance gets a certificate
  bitwise identical to today's: same check ids, order, values and regularity evidence, and an equal canonical-JSON
  SHA-256.
- No check category, quantity kind, tolerance or required-check entry is added, so `check_policy_sha256` does not move.
- New check ids and their order follow from the declaration and exact tests on `x`, so they are R0 (ADR 0007).
  Selecting a form is an exact test with no threshold. Routing carries D9's `near_threshold` flag (ADR 0007 D2.4).

## 3. Decision and rejected alternatives

The certificate judges **the opened system at x**. That system is the fresh compile's declared rows, with the forms D7
selects at `x` swapped for their label rows and the routed rows in the form D9 assigns at `x`. The verifier makes
both selections itself, from `x`, the fresh compile and the fresh model. It still checks every swapped row (ADR 0012
D4 (c)), and it fails a run whose reported selection differs from its own.

This is the v1 verifier's rule carried over. ADR 0012 D7 says:
- the regularity matrix at a zero-flow root is the zero-flow form with the label row;
- the label row's residual is checked;
- the reduction is chosen from the state.

D-S6 (8) names "the v1 regularity screen". `CompiledUnitsV2.row_ids` already defines the compiled rows as
`opened_rows` at the selected forms.

Rejected alternatives:
- **Declared system, with the rank loss accepted as a limitation.** Every dormant case with a form would stay
  `UNVERIFIED` forever. The rank loss belongs to the form-free rows at zero flow, not to the problem (ADR 0012 D7's
  own argument).
- **Replaying the run's selection** (`V2Problem._swap`, `_assignments` or its opened system handed over). The
  certificate would then certify the solver's choices, and a consistent forgery would pass (N3, N9). This also
  contradicts ADR 0063 D8.
- **Dropping swapped rows and dormant columns from the screen.** This hides real rank loss, and v1 uses label rows.
- **Not checking the swapped row's residual.** This reopens ADR 0012 D4 (c)'s finding: a nonzero `Q_spec` converges
  to a state that violates a declared row.
- **Judging `x` alone, with no agreement check.** A run whose report misdescribes its state could pass (N2). Check (2)
  already fails on a signature mismatch (E-F4-8).
- **Putting triggers or a shared routed-row helper into `units_v2`.** This moves `compiler_sha256` and every v2
  `model_version` for no new information.

## 4. Rules (each: rule, basis, negative control)

**R1 The system.** Checks (1) and (8) evaluate `S(x)`. Start from the fresh backend's declared rows in
`spec.equation_ids` order. Replace each row that a verifier-selected form swaps (`LabelRow.swapped`, from
`fresh.compiled.labels`) in place by its label row. Replace each routed row (`fresh.compiled.routed`) in place by its
R3 form. The run's problem object is never read.
*Basis:* D-S6 (1) and (8); ADR 0012 D7; ADR 0065 D7 (label rows belong to the attempt's system and are never compiled)
and D9; ADR 0063 D8. *Control:* N6.

**R2 Form selection from x.** Go through the keys of `fresh.compiled.forms` in order. Ignore its values, which are
the compile's defaults. Each form's declared trigger is in `FreshCompile.triggers` (§5).
- *Port trigger.* Take the port's connections from `UnitDeclaration.ports` in `fresh.compiled.declarations`, in order.
  Concatenate each connection's `StreamSlots.amounts` and read their values from `x`. The form is **present** iff
  `_dormant(values)`.
- `_dormant(values)` is true iff `values` is non-empty and every value is `== 0.0`. So `-0.0` counts as dormant and
  NaN never does. It is one module-level function of `v2_certificate`. Check (5) switches to it as a bitwise no-op.
- *`phase_inactive` trigger (point `p`, slot `s`).* The form is present iff the fresh signature of `<instance>#<p>` is
  not `None` and does not hold `s`. Read that signature after check (2) has opened the point at `x`. This is the run's
  reading (see O1). If the fresh opening was refused, the selection is undetermined. Its R7 check is then
  `unsupported`, and (8) is `_unscreened("selection_undetermined")`.
*Basis:* ADR 0065 D7 and D6 (C4); ADR 0062 D4. *Controls:* N1, N3, N5.

**R3 Routing from x (CERT-2).** Treat each routed instance in `fresh.compiled.routed` order as follows. If the point's
amounts in `x` are `_dormant`, apply R10 instead.
- Call `fresh_model.discover(point, inputs)`. Turn each discovered phase into `Phase(p.phase.render(),
  p.phase.family, p.character, p.q, 1.0 / p.v)`, keeping the result's order.
- `units_v2.routing.route(routed.routing, phases)` gives the assignment and its `near_threshold` flags.
- Row `<instance>.route_<port>_<k>` takes the value `x[port_k] − Σ_{p in assignment.port(port)} n_{p,k}`. Sum from
  `+0.0` in assignment order.
- Take `n_{p,k}` from `phase_amounts[slot(p)][k]` of the point's fresh evaluation in check (2). Store that evaluation;
  do not evaluate the point a second time. `slot(p)` is `p`'s index in the fresh signature.
- The row's Jacobian entries, in this insertion order: first `(port_k, +1.0)`. Then, for each phase in assignment
  order and each `v_j` in `(*amounts, *spec_inputs)`, the entry `(v_j, −phase_amount_rows[slot][k][j])`.
- If the assignment names a phase the fresh signature does not hold, every routed row of the instance is `_failed`
  with reason `routing_phase_not_open(<phase>)`. Check (8) is then `_unscreened("routing_undetermined")`.
- A refused `discover` is handled the same way, with reason `fresh routing refused: <error>`.
*Basis:* ADR 0065 D9 (Q4.R13; closure checks groups and order at the converged state). *Controls:* N7, N9, N10.

**R4 Swapped rows in check (1).** Every declared row keeps its check `residual.<row>` at its position.
- A row swapped with `LabelRow.tested` true is evaluated as declared: the fresh value, the declared tolerance and the
  declared nominal (the dicts of F6-W5b1c-4). This is ADR 0012 D4 (c)'s closure test. A failing check carries
  `reason = "zero_flow_conflict(<row>)"`.
- A C5 specification row (`tested` false) is recorded as `dormant(id="residual.<row>", category="residual")`, which
  is `not_applicable`, `ZERO_FLOW`. It is not evaluated. It vanishes identically at dormancy (ṁ_S = 0, and Ḣ^XP is the
  C4 label), so only its result word can be asserted (CF-6).
- A routed row carries its R3 value at the declared tolerance.
*Basis:* ADR 0012 D4 (c); ADR 0065 D7 (C5); `LabelRow.report`. *Control:* N4.

**R5 Label rows in check (1).** Each label row of a selected form gets its own check `residual.<label row>`, placed
immediately after the check of the row it swaps.
- The value is `x[target] − x[source]`, or `x[target] − 0.0` for a `zero` label.
- The tolerance is `label_tolerance[row]` and the reference is `label_nominal[row]` (§5). The row is judged at
  tolerance, not bitwise.
- If either value is missing, the check is `unsupported` with reason `label_tolerance_missing(<kind>)`, and (8) is
  `_unscreened("label_row_unscaled")`.
*Basis:* ADR 0012 D7 ("`residual.<U>:zero-flow-label` is checked"). *Control:* N1.

**R6 The matrix of check (8).** Start from the fresh declared Jacobian at `x` and change only these rows:
- At a swapped position, drop the row's entries and insert the label row's: `(target, +1.0)`, and `(source, −1.0)`
  unless the label is `zero`.
- At a routed position, drop the row's entries and insert R3's. Duplicates are summed in insertion order.
- Row scaling is 1/nominal of the row now at that position: `label_nominal` at a swapped position, the declared
  nominal everywhere else. Routed rows keep their declared nominal.
- Column scaling is unchanged. The scaled residual is the same R3, R4 or R5 value divided by that nominal.
- Call `regularity.screen` exactly as now.

The system is square by construction. Label rows are screened like any other row. Dormant columns keep their C4 zero
derivatives. Any rank the forms do not restore is reported as it is found, never excluded.
*Basis:* ADR 0012 D7; ADR 0065 D7 (E-F6-9 proves the block regular after the swap). *Controls:* N6, CF-7.

**R7 Agreement of selections.** `V2Evidence.claimed` holds the run's last-attempt entries for the `zero_flow_form`
and `phase_routing` coordinates, rendered as `ContractResult.signature` renders them.
- *Form check* `phase_admissibility.<instance>.zero_flow_form.<form>`, subject `<instance>:<form>`. Written iff the
  verifier selects `present` or the claim says `present`. A form the run does not claim counts as `absent`.
- *Routing check* `phase_admissibility.<instance>.phase_routing`, subject `<instance>`. Written for every routed
  instance.
- Each check is `evaluated` at tolerance `0.0`. Its value is `0.0` when the claimed rendering equals the verifier's
  (`present`/`absent`, or `Assignment.render()`), else `1.0`.
- A failing check carries the reason `selection_mismatch(run=<claimed|unclaimed>, state=<verifier's>)`.
- A claimed subject that the fresh compile does not declare gets a check of its own: value `1.0`, reason
  `undeclared_coordinate`.
- Order: directly after check (2), with forms in R2 order, then routed instances, then undeclared claims.
- The category is required, so any mismatch grades the run `FAILED`.
*Basis:* ADR 0065 D7 (closure requires agreement both ways) and D9; check (2) and E-F4-8 as precedent. *Controls:*
N2, N3, N8, N9.

**R8 Near threshold.** The routing check carries `near_threshold = True` when the verifier's own `route` flags the
instance. Form checks never carry it, because their test is exact.
*Basis:* ADR 0065 D9; ADR 0007 D2.4. *Control:* CR-7.

**R9 Independence.**
- The verifier reads: `x`; `evidence.{streams, units, points}`; the fresh compile (`labels`, `routed`, `declarations`,
  and the key order of `forms`); `FreshCompile.triggers`; the fresh models.
- It never reads: `V2Problem` (`_swap`, `_assignments`, `labelled`, `row_ids`); the values of `compiled.forms`;
  `ContractResult.near_threshold`. It reads the solver model only for check (2)'s existing comparison. `claimed` is
  used by R7 only.
- `verify/v2_certificate.py` imports nothing from `openflowsheet.application` or `openflowsheet.phase`.
- It reuses `units_v2.routing.route`, which is D9's rule itself. E-F6-10's registered vectors check that function
  independently, and the module docstring states the shared code as a limitation.
*Controls:* N3, N9 (consistent forgeries).

**R10 Dormant routed point.** When the point's amounts in `x` are `_dormant`:
- Nothing is discovered or evaluated (C4), so the Q1.A9 counter stays 0.
- Every port is empty. Each routed row is `x[port_k] − 0.0`, with the single Jacobian entry `(port_k, +1.0)`.
- The routing check is `dormant(category="phase_admissibility")`, which is `ZERO_FLOW`.
*Basis:* ADR 0065 D6 (C4) and D9; sheet §4.7 ("with the drum dormant every form is selected"). *Control:* CR-6.

## 5. Evidence and interfaces (exact)

`V2Evidence` gains three fields:
- `claimed: tuple[tuple[str, str, str], ...]`, required, with no default. A state that no contract solved passes `()`.
- `label_tolerance: Mapping[str, float]` and `label_nominal: Mapping[str, float]`. They hold every label row in
  `compiled.labels` whose kind the policy carries, computed with the run's `_tolerance` and `_nominal`. A missing kind
  is left out and never causes a refusal.
- `row_tolerance` and `row_nominal` stay the declared rows' dicts (F6-W5b1c-4).

`FreshCompile` gains `triggers: Mapping[tuple[str, str], tuple[str, ...]]`. `run_v2_compiled`'s `fresh_compile` closure
fills it as `{key: f.trigger for key, f in topology.forms.items()}`. `topology` is the parsed revision, which the
closure already reads, and it holds no solver state.

`run_v2_compiled` sets `claimed = tuple(e for e in result.signature if e[0] in (ZERO_FLOW_FORM, PHASE_ROUTING))`.
`tests/f6/sheet_method.py` supplies the same three items from its own solve.

Cost: forms need no extra point evaluation. Routing adds one `discover` per routed point that is not dormant.
Rebuilding the matrix is O(nnz).

## 6. Work orders

| WO | Lane, size | Lands | Files | Acceptance |
| --- | --- | --- | --- | --- |
| CERT-1 forms | Opus, ~120k | now, wp/X08 | `verify/v2_certificate.py` (R1, R2, R4–R7 forms, R9, `_dormant`); `application/v2_compiled_run.py` (§5); `tests/f6/sheet_method.py`; new `tests/f6/test_v2_certificate_forms.py`; `test_std_feed.py` (F6-W5b2-F1's strict xfail removed) | CF-1 to CF-8 |
| CERT-2 routing | Opus, ~100k | first task of W5b-4 (`std.flash`), after CERT-1 is on wp/X08 | `verify/v2_certificate.py` (R3, R6 routed rows, R7 routing, R8, R10); tests through `sheet_method` on `std.flash` | CR-1 to CR-8 |

Log every choice this note leaves open as a DECISION in `docs/F6_DECISIONS.md`.

## 7. Verification gates (criteria fixed before the run)

- **CF-1 FEED-Z, through the route.** `VERIFIED`. `residual.feed.feed_h` and `residual.feed.h_label` pass at `0.0`,
  with the target bitwise `+0.0`. `phase_admissibility.feed.zero_flow_form.feed_dormant` passes at `0.0`. Regularity
  is `REGULAR` and not near threshold; if it is near threshold, stop and report. `test_f6s_a1_feed_z_certifies`
  passes without its xfail.
- **CF-2 other dormant cases.** `VERIFIED`, with each label row bitwise `0.0`:
  `test_f6s_a2_all_inlets_dormant_label_is_bitwise_the_first`, `test_f6s_a4_dormant_inlet_label_is_bitwise_the_inlet`,
  and FB-04 with feed amount `0.0` through the route. For FB-04, a refusal or non-convergence outside the certificate
  is a finding, not a miss.
- **CF-3 (N4).** Heater, dormant inlet, Q_spec = 23 237.850 393 069 45 W (W5b2 C3's final `x`). Grade `FAILED`.
  - The failing ids are exactly {`residual.<heater>.htr_energy`}, with value bitwise Q_spec and reason
    `zero_flow_conflict(…)`.
  - The label row passes.
  - Mutation: a verifier that skips swapped rows does not grade `FAILED`.
- **CF-4 (N1).** FEED-Z's `x` with ĥ_out = 1e3 · `label_tolerance[feed.h_label]`. `FAILED`, with failing ids exactly
  {`residual.feed.h_label`}. Today's certificate grades the same state `UNVERIFIED` with no failing check; record
  both. On the all-dormant mixer with ĥ_O = ĥ_1 + 1e3 τ, the failing ids are exactly {`residual.<mixer>.h_label`};
  with δ = 0.5 τ the case passes.
- **CF-5 (N2, N3).**
  - *N2:* FEED-1's `x` with claim `("zero_flow_form", "feed:feed_dormant", "present")`. `FAILED`, with failing ids
    exactly {`phase_admissibility.feed.zero_flow_form.feed_dormant`}.
  - *N3:* CF-4's `x` with `claimed = ()`. `FAILED`, with failing ids exactly that check plus `residual.feed.h_label`.
    A verifier that replays the claim would grade this `UNVERIFIED`.
- **CF-6 (C5).** Heater T specification with a dormant inlet. The spec row is `not_applicable` `ZERO_FLOW`;
  `htr_energy` passes (Q = 0); the label row passes; `VERIFIED`. Strict xfail naming W5b-2b's heater X-form swap until
  that lands.
- **CF-7 (construction, N5, N6).**
  - At the CF-1 and CF-2 cases, the verifier's opened residual vector and Jacobian (CSC data, indices, indptr) are
    bitwise those of `V2Problem.residual(x)` and `V2Problem.jacobian(x)` at the run's final opening.
  - Its selections equal `V2Problem.zero_flow_form(instance, x)`.
  - *N5:* `_dormant` is true on `(+0.0, +0.0)` and `(-0.0,)`, false on `(5e-324,)`, `(nan,)` and `()`, and agrees with
    `forms.port_dormant` and `material.model._dormant` on each.
  - *N6 (mutations):* screening the declared system gives FEED-Z `UNVERIFIED` with `RANK_DEFICIENT`; dropping the
    label row's entries also gives `RANK_DEFICIENT`.
- **CF-8 identity.** Canonical-JSON SHA-256 is unchanged for the certificates of FEED-1, FEED 350 K two-phase, VLV-2,
  FB-04 S-2, MIX-1, MIX-Z, HTR-Q and HTR-L6000/L3000/L0. `compiler_sha256` is `465ac10b…`.
  `git diff <base> -- src/openflowsheet/{units_v2,phase,material,std,models}/` is 0 lines. F0 passes. The surface
  suites pass unchanged. `tests/f5 tests/f6` pass with exactly one xfail fewer.
- **CR-1.** FLS-B75 (pure B at P_r, ĥ_D = −13 149.999 999 999 977 J/kg) through `sheet_method`: `VERIFIED`, with
  `vapor` {VAPOR}, `liquid` {LIQUID}, and the routing check and every routed row passing.
- **CR-2 subcooled drum** (FEED-1, Q = 0). The `vapor` port is empty, `flash-outlet-vapor` is present, its label row is
  bitwise `0.0`, and the run is `VERIFIED`.
- **CR-3 (N7).** At CR-1, exchange the full states (amounts, ĥ, P) of the two outlets. `FAILED`, with failing ids
  exactly the routed rows whose sides differ plus both `FLS-h:<port>` rows. The balances and the routing check pass.
- **CR-4 (N8, N9).**
  - *N8:* CR-1's `x` with the claim's port lists exchanged. `FAILED`, with failing ids exactly
    {`phase_admissibility.<flash>.phase_routing`}.
  - *N9:* CR-3's `x` plus N8's claim. The routed rows and the routing check all fail.
- **CR-5 (N10).** Routing by slot ordinal in the verifier sends B75's vapour to `liquid` (sheet §4.7), so CR-1 fails
  on its routed rows.
- **CR-6 dormant drum.** `VERIFIED`. The routing check is `not_applicable` `ZERO_FLOW`, the Q1.A9 counter stays 0
  through certification, and the routed rows pass.
- **CR-7.** CF-7's bitwise check, extended to routed rows. An entry where two or more phases sum into one column may
  differ by ≤ 2 ulp, and the difference is logged (O3). If a near-threshold routed case reaches the certificate, it
  carries the flag; otherwise record "not exercised".
- **CR-8.** CF-8 holds, and CERT-1's certificates are bitwise unchanged.

## 8. Open questions, each with a default

- **O1 (fact).** `_dormant_result` gives a dormant point the first candidate's signature, so a `phase_inactive`
  trigger on another slot fires there. D6 calls every slot of a dormant point inactive for the no-read rule. The run
  and the verifier agree by construction, and no `std.*` unit declares such a trigger. *Default:* keep signature
  membership. This becomes a design-lane question when a unit declares one.
- **O2 (fact).** Is any v2 certificate with a present form pinned in a served digest? *Default:* CF-8 and the surface
  suites decide. A move is a stop, not a re-pin.
- **O3 (fact).** The summation order of duplicate routed Jacobian entries. *Default:* ≤ 2 ulp on those entries only,
  logged; everything else bitwise.
- **O4 (preference, decided here).** A mismatch grades `FAILED`, as check (2) does, not `UNVERIFIED`. *Reversible by*
  making the R7 check `unsupported`.
- **O5 (preference, decided here).** A form check is not written when both sides are `absent`. That keeps CF-8's
  identity. Writing it always would move the certificate of every run with a form.

## 9. ADR text (the orchestrator files it; nothing here needs the user)

**ADR 0065 D11, append:**

"**The certificate at forms and routing (ruling LINE07-F6-cert).** Checks (1) and (8) of the v2 certificate (D-S6)
evaluate the opened system at `x`. That system is the fresh compile's declared rows, changed in two ways:
- the forms D7 selects at `x` are swapped for their label rows (the verifier reads each trigger from `x`, and
  `phase_inactive` from the fresh opening);
- the routed rows follow the assignment Q4.R13 gives at `x` on the fresh model.

Check (1) also checks each swapped row: a unit's row at its tolerance (ADR 0012 D4 (c), `zero_flow_conflict(<row>)`),
and a specification's row as `not_applicable(zero_flow)` (C5). Check (8) screens the opened system, label rows
included (ADR 0012 D7). A run whose last attempt's `zero_flow_form` or `phase_routing` entry differs from the
verifier's fails `phase_admissibility.<instance>.zero_flow_form.<form>` or `.phase_routing`. No category, kind,
tolerance or required-check entry is added."

**LINE07-slice D-S6:** after "(8) the v1 regularity screen", add "(on the opened system at x, ADR 0065 D11)".

This is a reading consistent with ADR 0012 D7, not a change of requirement. It rides on ADR 0065's acceptance card.
