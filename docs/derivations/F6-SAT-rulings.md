# F6-SAT rulings: a unit inlet on a phase boundary (TH-R1 step 2), and D17's matrix triples

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6-SAT.md`, 2026-12-22, `wp/F6-SAT` at base
0d3f1b522. Ruling 1 fixes what the phase contract does when a unit's inlet is saturated by construction; ruling 2 fixes
how `scripts/f6_parity.py` reads "its matrix triples". Ruling 1 changes Accepted text (ADR 0064 D3, ADR 0005 D4 as v3
reads it) and a frozen literal (`cycle_rule`), so section 7 is **proposed text for a card**; an engineer may build on it
now, and the branch merges after acceptance. No file under `src/` is changed here.

Every number below was measured at the base. `docs/derivations/scripts/f6_sat_probe.py` holds the rule as a patch, the
registered cases and the claims: `--check` exits 1 when one fails; `--without tie|witness|recur` is the mutation control.
It reproduces SAT.A1 and SAT.A3 to A7. The other numbers (section 1's traces and base ensemble, the FP1 ensemble, the recycle
forms, SAT.A2, SAT.A11, section 6's comparison, section 8's counts) come from scratch scripts that are not committed; SAT.A2,
A11 and PAR.A1 re-measure theirs from the repository.

## 1. The mechanism

S6 leaves the drum as saturated liquid, so P#in, a PH point at S6's (n, ĥ, P), has ĥ = ĥ_L,σ(P) at the solution. That is
the boundary between LIQUID and VAPOR+LIQUID: β = (ĥ − ĥ_L,σ)/λ̂ = 0, and round-off gives its sign.

**(i) The LIQUID attempt cannot take a step.** Newton linearises ĥ_6 = ĥ_L,σ(P_D). TH-R1 starts at 5 bar and the drum goes
to 2 bar; the tangent lies above the concave curve, so every trial is superheated. Start 1 on `ELEMENTAL-ref-v1`: from
step length 2^-9 to 2^-20 the indicator ι_V goes from −4.914e-7 to −1.246e-13, a factor 4 per halving (the error is
quadratic in the step). All 21 trials are rejected.

**(ii) The VAPOR+LIQUID attempt lands on β = 0 to round-off, and the sign decides.**

| TH-R1 | n_V of P#in at the full step, mol/s | then | end |
| --- | --- | --- | --- |
| start 1, native | −4.586e-17 | rejected; two walls; LIQUID | `CONVERGED`, `VERIFIED`, 3 attempts |
| start 1, elemental | −1.835e-16 | rejected; two walls; LIQUID is in `used` | `ACTIVE_SET_CYCLING` |
| start 2, native | +4.586e-17 (β 4.2e-17) | accepted; converges as VAPOR+LIQUID | `CONVERGED`, `FAILED` |
| start 2, elemental | −3.669e-16 | rejected; two walls; LIQUID | `CONVERGED`, `VERIFIED`, 3 attempts |

**(iii) The two passes are luck.** In both, P#isen (also on the boundary at the start) opened as VAPOR+LIQUID by round-off, so
the last signature had not been used. Where P#isen opened as LIQUID, the same path is called a cycle.

**(iv) The failing row of start 2, native**, is `phase_admissibility.P.inlet`, `inadmissible_phase(inlet, VAPOR)`
(`verify/v2_certificate.py:1883`). It has no tolerance: it asks whether P#in's set holds VAPOR. The row is right. The set
is wrong: a phase of 4.6e-17 mol/s is not a phase (ADR 0064 D1).

**(v) A third symptom, found in the probe.** At 0 < β < 1e-12 the closure of a converged LIQUID attempt reports
`inadmissible(P#in, LIQUID)`: `phase/stability.py:144` takes a witness at tm < 0.0, while the verifier takes it at
tm < −τ_tm (ADR 0064 Amendment 6, decision 3).

**The recycle is not needed.** Feed, heater, valve, drum, pump, sinks, at the base:

| case | method, drum | base |
| --- | --- | --- |
| FP0 / FP0e | water, IAPWS-95, 2 bar, native / elemental | `VERIFIED` by (iii) / `ACTIVE_SET_CYCLING` |
| FP1 | ethanol 0.3, water 0.7 (Wilson), 1 bar | `ACTIVE_SET_CYCLING` |
| FP2 / FP2e | R134a, HEOS, 3.9 MPa (critical 4.06), native / elemental | `ACTIVE_SET_CYCLING` / the same |
| FP3 | ethanol 0.87, water 0.13 (Wilson; near the azeotrope, narrow-boiling), 1 bar | `ACTIVE_SET_CYCLING` |

Round-off ensemble, the duty times 1 + k·1e-13, k = −4 to 4, `VERIFIED` runs of 9 at the base: TH-R1 native 7, elemental 5;
FP0 5; FP0e 4; FP2 0. At C > 1 the kernel already drops a slot below τ_β (`phase/multiphase.py:958`), yet FP1 and FP3
fail, so the cycle rule is a cause of its own.

## 2. Ruling 1

**A slot below τ_β is not a slot, at one component as at several; and a signature may be opened again when the solve has
made progress.** Four items. Items 1 to 3 make the C = 1 route follow text that is already Accepted.

1. **Discovery** (`phase/flash.py:684`, `discover`). `amount == 0.0` becomes `amount < TAU_BETA * total`, total = Σ n, τ_β
   the 1e-12 of `phase/multiphase.py:207`. The point is the other phase alone (ADR 0064 D1, removal). PH and PS only: the
   βP point keeps its pair at every β in [0, 1] (Amendment 9). The record's text says `below tau_beta`; at exactly 0.0 it
   keeps today's text.
2. **The frozen set** (`material/model.py:1102`, `_evaluate_two_phase`). At a PH or PS point, an amount that `solve_fixed_set`
   returns below τ_β Σ n raises `SetChangedError` with the removed slots, as `_face_solve` does at C > 1 (`model.py:1786`).
   A negative or exactly zero amount never gets there: `solve_fixed_set` already refuses it (`fixed_set.py:198`), and that
   `DomainError` stays. The screen flags both errors `refused` (`contract.py:629`), so the sign of the round-off no longer decides.
3. **The scalar witness** (`phase/stability.py:144`). `tm < 0.0` becomes `tm < -TAU_TM`. `near_threshold` is unchanged.
4. **The cycle rule under `F5-phase-contract-v3`** (`phase/contract.py`, `solve` and `_restart_opening:1269`). When `decide` ends
   `ACTIVE_SET_CYCLING` on a conversion whose signature differs from the frozen one in `phase_set` entries only:
   - `run.exhausted` is tested first and still ends the solve (controllers: unchanged);
   - the attempt budget has already been checked by `decide`; `run.opening_check` runs; a refusal keeps `ACTIVE_SET_CYCLING`;
   - the restart is opened (`_reopen`), and r = ‖S_F⁻¹ F‖_∞ is evaluated there under the re-opened signature;
   - if r ≤ θ r₀, with θ = 0.1 and r₀ the same norm at the last opening of that signature, the attempt runs; otherwise
     `_restore` undoes the opening and the solve ends `ACTIVE_SET_CYCLING` with today's message.

   `orchestrator/phase_contract.py` (`decide`, shared with v1) is not edited. `max_attempts` stays 5.

**Why it is right in general.** A cycle is a return without progress. With a decrease by θ at each return and a finite
number of signatures the search ends, and `max_attempts` bounds it in any case. This is the usual termination argument of
active-set methods (Nocedal and Wright, *Numerical Optimization*, 2nd ed., section 16.5); the tolerance of items 1 to 3 is
the usual feasibility tolerance at a degenerate vertex (Gill, Murray, Saunders and Wright, *Math. Program.* 45, 1989). T03 §7
considered the same rule and rejected it because no registered case needed it. TH-R1 is that case. T03's PHS-05 stays
refused: its second opening has 1.352 against 0.659, a ratio of 2.05.

**θ.** The largest ratio measured is 3.3e-5 (TH-R1, start 1: 1.033e-4 against 3.200). θ lies 3.5 decades above it and 1.3
decades below PHS-05's.

**What it can wrongly accept.** Item 4: nothing, since it only allows an attempt; closure and certificate judge its end as they
judge any other. Items 1 to 3: a true vapour fraction below 1e-12 is reported as liquid. The certificate says so: the
`stability` row passes with `near_threshold`, which is listed as a limitation.

**How the certificate still catches a wrong set.** The verifier is not changed and imports nothing of this. A LIQUID claim at
vapour fraction β has tm* = −K β (section 3), so `phase_admissibility.<point>.stability` fails above β = τ_tm/K, 6.3e-10 for
water at 2 bar. A VAPOR+LIQUID claim at a pump inlet fails `phase_admissibility.P.inlet` at any β, as today.

**Rejected.** (a) alone, items 1 to 3 without 4: all four TH-R1 legs then cycle, because P#isen always opens as LIQUID.
Item 4 without 1 and 2: start 2, native, still fails. (b) A signature accepted when its violation is below the
certificate's tolerance: it needs an amount tolerance per method, and its bound in β varies with K. (c) Inheriting the
outlet's phase set: a heater of zero duty or a pipe between drum and pump breaks it, and the trials of (i) are still
two-phase. (d) A stated limit: every flash-pump case above fails, so 0.7 would not run a drum whose liquid is pumped.
A tolerance on `P.inlet`: the verifier would forgive a set the solver got wrong. A semismooth step across the boundary
(ĥ to T is continuous there) would save the first attempt; it changes ADR 0005's frozen attempts and is not for 0.7.

## 3. The closed form behind SAT.A6

At fixed P, one component, liquid superheated by ΔT with the enthalpy excess β λ: ΔT = β λ/c_p,L. From d(g_V − g_L)/dT =
−(s_V − s_L) = −λ/T at saturation, tm* = (g_V − g_L)/(R T) = −λ ΔT/(R T²), hence

    tm* = −K β,    K = λ²/(R T² c_p,L).

Water at 2 bar, λ = 39661.0909 J/mol: K = 15.9924. It holds to first order in ΔT, inside the two-phase range only.

## 4. Prototype results (`f6_sat_probe.py`, the four items patched)

| case | end | P#in by attempt | iterations |
| --- | --- | --- | --- |
| TH-R1, both starts, both conventions (4 runs) | `VERIFIED` | LIQUID, VAPOR+LIQUID, LIQUID | 2, 2, 1 in all four |
| FP0, FP0e | `VERIFIED` | the same | 2, 3, 0 |
| FP1 | `VERIFIED` | the same | 2, 3, 1 |
| FP2, FP2e | `VERIFIED` | the same | 3, 2, 0 |
| FP3 | `VERIFIED` | the same | 2, 3, 0 |

E-F6-6 on TH-R1: step 2 equivalent, both legs `VERIFIED`, largest ratio to D2.1's bound 6.9e-7, both controls fail as they
must; step 1 equivalent, largest ratio 1.05e-5. With TH-R1, **E-F6-6 is 4 of 4** once the engineer re-takes the record.

Round-off ensemble under the rule (duty times 1 + k·1e-13, k = −4 to 4):

| case | `VERIFIED`, rule | at the base |
| --- | --- | --- |
| TH-R1 start 1, native / elemental | 9 of 9 / 9 of 9 | 7 / 5 |
| FP0 / FP0e | 9 of 9 / 9 of 9 | 5 / 4 |
| FP2 / FP2e | 9 of 9 / 9 of 9 | 0 / not run |
| FP1 | **5 of 9** | not run; `ACTIVE_SET_CYCLING` at k = 0 |

**FP1's four failures are not the phase set.** All nine converge with P#in LIQUID by the same three attempts. The failing
row is `bounds_and_domain.P.work` (`v2_certificate.py:1835`), value 2.4e-11 to 5.6e-11 W against a tolerance of 0. The
liquid enthalpy of Wilson over ideal gas does not depend on pressure, so this pump's work is zero by the method, and the row
judges the sign of its round-off. The same pump with a subcooled inlet has W = 0.0 exactly, 9 of 9 `VERIFIED` at the base, so
the saturated path of this ruling brings the row into play. Ruling 1 therefore does **not** make FP1's outcome independent of
round-off: finding F6-SAT-F2, section 9.

FP1, FP2 and FP2e with TH-R1's recycle, S8 started from the once-through result: `VERIFIED` (3, 4 and 4 attempts). From a
dormant S8, FP1 and FP2 end `BOUND_BLOCKED` at iteration 0, with and without the rule: finding F6-SAT-F1, section 9.

## 5. Assertions

States and documents are those of `f6_sat_probe.py`. Sets, outcomes and attempt paths compare exactly.

- **SAT.A1** TH-R1 from both starts in both conventions: `CONVERGED`, `VERIFIED`; P#in LIQUID, VAPOR+LIQUID, LIQUID.
  The two starts and conventions put both signs of n_V at the landing (section 1 (ii)), which is why all four are listed.
- **SAT.A2** `f6_equivalence.py` on TH-R1: steps 1 and 2 equivalent, every ratio ≤ 1. Measured 1.05e-5 and 6.9e-7, so five
  decades of margin; both step-2 controls fail.
- **SAT.A3** FP0, FP0e, FP1, FP2, FP2e, FP3: as SAT.A1. FP1 is a mixture, FP3 narrow-boiling, FP2 near-critical (small λ, so
  small K); each but FP0 fails at the base, and FP0 passes by luck. FP1 and FP3 only: `bounds_and_domain.P.work` may fail while
  |W| ≤ 1e-8 W, until F6-SAT-F2 is ruled; no other row may. 1e-8 W is a factor 37 above the largest value here (FP3, 2.7e-10 W)
  and 8 decades below FP0's pump work (4.2 W).
- **SAT.A4** FP0, FP0e, FP2, FP2e with the duty times 1 + k·1e-13, k = −4 to 4: 36 of 36 `VERIFIED`, P#in LIQUID. The step is about
  450 ulp: far above round-off, far below any tolerance. FP1 is left out for F6-SAT-F2 and
  joins once that is ruled.
- **SAT.A5** Control: the valve feeds the pump, no drum, the duty set for a vapour fraction β. β = 0 and 1e-13: LIQUID, `VERIFIED`,
  `stability` near_threshold. β = 1e-11 and 1e-6: VAPOR+LIQUID, `FAILED`, the only failing row `phase_admissibility.P.inlet`.
  τ_β lies one decade from each neighbour; the lever rule's floor is about 1e-15.
- **SAT.A6** At β = 1e-13 the `stability` value is −K β within 5 %: measured −1.58979e-12 against −1.59924e-12 (0.6 %). The floor is
  2.2e-14, the value at β = 0, 1.4 %. A dropped factor of T or a witness of the wrong sign misses by far more.
- **SAT.A7** Mutation control, one item left out: without 1 and 2, TH-R1 start 2 native is `FAILED` (`P.inlet`); without 3,
  SAT.A5's β = 1e-13 is `ACTIVE_SET_CYCLING`; without 4, TH-R1 start 1 native is `ACTIVE_SET_CYCLING`. Measured, all three.
  *Erratum 2026-12-23 (orchestrator, CI 51264520546):* the first clause holds on x86-64 only. On macOS arm64 the round-off of
  section 1 (ii) has the other sign and TH-R1 start 2 is `VERIFIED` without items 1 and 2. The test takes SAT.A5's β = 1e-13
  instead, a planted amount about 100 times the lever rule's floor: without 1 and 2 it is `FAILED` (`P.inlet`), also at β = 5e-14 to 5e-13.
- **SAT.A8** Refused recurrence (unit test): openings with r = 1.352 against r₀ = 0.659, and with r = 0.11 r₀, end
  `ACTIVE_SET_CYCLING` with today's message; the model's openings, routings and `labelled` set equal those saved before.
  r = 0.09 r₀ opens the attempt.
- **SAT.A9** `tests/w3/test_w3_signals.py:544` and `:564` (controller cycles) pass unedited.
- **SAT.A10** A βP point of water at β = 1e-13 and at 0 and 1 keeps the pair VAPOR, LIQUID (items 1 and 2 exclude it).
- **SAT.A11** The 24 coverage cases on IAPWS-95 and HEOS: attempts, iterations and x bitwise as at the base (measured: 24 of 24).

## 6. What moves

**Item 4 moves no run that converges today:** it acts only where `decide` has already ended the solve `ACTIVE_SET_CYCLING`.
**Items 1 to 3** act only at C = 1 on a method without a phase-model face (IAPWS-95, HEOS), and only where a PH or PS point has
a slot amount below 1e-12 Σ n that the base kept, or tm* in [−1e-8, 0). A run that meets neither is bitwise the same. In
SAT.A11's 24 cases item 3 fired once and changed no result; items 1, 2 and 4 did not fire.

Measured on E-F6-6's corpus, base against the four items, iterations and x compared bitwise (13 runs): GP-C1, C2, C3, M1, M2 and
TH-C1, C2, V1 are the same in every convention run. TH-R1 is the one case that moves: native from iterations (0, 2, 1) to
(2, 2, 1), 12 of 33 coordinates, largest 1.2e-10 J/kg on ĥ and 2.5e-12 W on the pump work; elemental from
`ACTIVE_SET_CYCLING` to `VERIFIED`.

Registered moves:
- M1. TH-R1 step 1: iterations (0, 2, 1) to (2, 2, 1); x moves within D2.1 (ratios unchanged at 1.05e-5). Step 2: `FAILED` to
  `VERIFIED`. Re-take `benchmarks/f6/equivalence.json`, `heat-capacity.json` (its row says `ACTIVE_SET_CYCLING`) and
  `tests/f6/test_equivalence_run.py:228`.
- M2. `tests/f6/test_x08_r7_saturated_point.py` `TABLE`: every row that holds the pair becomes one phase, VAPOR at O1 and LIQUID
  at O2, since 16 ulp of ĥ is about 1e-15 in β. Eleven rows: HEOS O1 −16, O2 +1, +4, +16; water O1 −1, −4, −16, O2 0, +1, +4,
  +16. The test's text "the rule never fires" on water changes with them. (Two of the eleven were seen to move; the first
  failure stops each test. The other nine follow from the bound.)
- M3. `compiler_sha256` (`phase/flash.py` is a compiler module) and `policy_sha256(F6_COMPILED_V1)`, 21cc1f66...; the latter is
  pinned in `tests/test_f8_route_policy.py` and two `project_summary` fixtures. v0.6.0 holds neither `F6-compiled-v1` nor
  `F5-phase-contract-v3` in `src/` or `schemas/`, so no released policy changes its meaning.

Anything else that moves is a defect in the change until shown otherwise.

**wp/F6-FIX** edits the same lines (`_restart_opening`, `run.exhausted`, `visited` per joint regime). The rules do not
interact: `run.exhausted` is tested before item 4. Build this after F6-FIX merges. F6-REVIEW S2 (Newton stalls where a cubic
loses a root) is another mechanism, inside one attempt; nothing here claims to cure it.

## 7. ADR text owed (yes): ADR 0064, Amendment 11, proposed (10 is taken on `main`)

> **D1 at one component.** The removal rule (a slot below τ_β n_tot is dropped) holds at C = 1 on a method without a phase-model
> face, in discovery and at a fixed set, at PH and PS points; the βP point keeps its pair (Amendment 9). The solver's scalar
> test there takes a witness iff tm* < −τ_tm, as the verifier's does (Amendment 6, decision 3).
>
> **D3, the cycle rule of `F5-phase-contract-v3`.** ADR 0005 D4's `no_repeated_signature` is replaced under v3 by
> `no_repeated_signature_without_progress`: a restart into a signature this solve has attempted, differing from the frozen one in
> `phase_set` entries only, opens iff the scaled residual norm at its opening is at most 0.1 times the norm at that signature's
> last opening; otherwise the solve ends `ACTIVE_SET_CYCLING`. The attempt budget, the opening checks, the controllers'
> exhaustion and every closure test are unchanged. Contracts v1 and v2 keep `no_repeated_signature`.
>
> **Policy.** `SolvePolicy.cycle_rule` and `schemas/solve-policy.schema.json` gain that second value (`const` becomes `enum`);
> `F6-compiled-v1` carries it. The default is unchanged, so every other policy keeps its bytes. A v3 run under a policy with
> `no_repeated_signature` keeps the old rule.

*Finding on a frozen interface.* `docs/interfaces-frozen.md` §2.2 says a later second policy is "a new value a reader can see
rather than a silent change of meaning". A v3 run that opened a signature twice under a policy saying `no_repeated_signature`
would be that silent change. So the value is part of the ruling, and it needs the amendment. *Affected:* E-F6-6, L07-6, ADR 0005 D4
under v3. *Acceptance evidence:* SAT.A1 to A11.

**Size.** About 60 lines in `src/` (`flash.py` 3, `model.py` 8, `stability.py` 1, `contract.py` about 40, `solve_record.py` and
`compiled_policy.py` 3, docstrings), one schema line, about 150 lines of tests, three re-takes. One Opus work order.
Cost at run time: no added evaluation except at a recurrence (one residual).

## 8. Ruling 2: D17's matrix triples

**(a) Which triples.** For a family F, `T(F)` = {(u, b)}: u a model of F with a map entry, b a legacy provider that
`application.revision_binding.MODEL_BASES[u]` admits, with a composed counterpart M' (`coverage_matrix.counterparts`), and the
row (`std(u)`, `mat-v1`, M') of `coverage-matrix.json` of class `built`. A row whose method has no legacy counterpart
(`cubic.pr-v1`), or which the legacy unit refuses, is not the family's: there is nothing to compare with.

**How the script reads one**, from the committed records only, no run:
- `equivalent`: the row's case is `VERIFIED` and at least one `compared` corpus case holding u on M' has `case_status`
  `equivalent`;
- `legacy_refused`: its only such cases are `legacy_refused`. It neither counts nor blocks (Amendment 10 (7));
- otherwise it blocks: `triple(<u>, <b>): no_case`, or the row's or the case's status.

A `VERIFIED` coverage row alone does not count: it compares `std.*` with nothing. "Passes step 1" is a comparison.

`thermal`, at the base: 16 triples, 10 `equivalent`, 1 `legacy_refused` (turbine on Wilson, GP-M2), **5 block**, each `no_case`:
compressor on `iapws95-v1`; flash, mixer, pump and turbine on `coolprop-heos-v1`. So `thermal` is `parity: false` with five named
blockers, and the stop goes. `matrix_triples` becomes the list with each status, for every family, also when an earlier leg
blocks; `ParityReadingError` is removed; `MODEL_BASES` and `coverage-matrix.json` join `inputs`. `syn001` (14 triples, 2 `no_case`) and `c1`
(5, all `no_case`) stay false on their earlier legs.

**(b) Closing.** By D17's text parity is on step 1, so E-F6-6 is not a leg of it. But `thermal` **does not close in 0.7**: it is not at
parity by (a). It should not have been closed while E-F6-6 was open either: closing refuses v2 revisions a working unit, and
until ruling 1 is built `std.*` fails a drum feeding a pump that the legacy units solve. Closing removes a public capability,
so I recommend that parity be computed and closing be decided. Text for ADR 0065 D17 (its next amendment, 11):

> Its matrix triples are the pairs of a unit of the family and a legacy provider it binds on, read on the coverage row of its
> `std.*` counterpart and that provider's composed counterpart; a pair passes when a compared corpus case holding the unit on it is
> equivalent. A family at parity may be closed; closing is a release decision with its own card, taken with E-F6-6 met.

Until that is accepted: `CLOSED_MODELS` stays empty because no family is at parity. Assertions:
- **PAR.A1** `--write` then `--check` pass; `thermal`: `parity: false`, `blocking` exactly the five above, in model and provider order.
- **PAR.A2** With a planted `equivalent` case for each of the five, `thermal` is at parity; with any one of them left out it is
  not (five sub-cases, so a dropped pair shows).
- **PAR.A3** A planted `VERIFIED` coverage row without a compared case still blocks.

## 9. Open questions

| id | question | kind | default |
| --- | --- | --- | --- |
| SAT-Q1 | Is closing a legacy family a card of its own? | the user's preference | Yes; nothing closes in 0.7. |
| SAT-Q2 | The outer row of ĥ_6 converges to 1e-6 J/kg, which is β = 1e-6/λ̂: above τ_β for every λ̂ below 1e6 J/kg. Can a converged pump inlet end with β in between? | needs a fact: β of P#in at convergence over an ensemble near the critical point | Leave it. Newton's last step lands at round-off in all runs here. If it happens the run fails closed on `P.inlet`. |
| F6-SAT-F1 | FP1 and FP2 with a recycle and a dormant S8: the first Newton direction of S8 is negative (FP2 −0.0779 mol/s), `BOUND_BLOCKED`. FP2e converges from the same start. Why does the convention matter there? | needs a fact: the first direction and the opening signature in both conventions | A finding for the start of a declared tear, not for this rule. Remedy for a user: a non-zero hint. |
| F6-SAT-F2 | `bounds_and_domain.<unit>.work` judges the sign of W at tolerance 0. Where the method makes W zero (a pump on a liquid whose enthalpy ignores P), round-off decides `VERIFIED` or `FAILED` (FP1, 4 of 9). | needs a fact: which other units and methods have a work that is zero by the method; then a design-lane ruling, since it changes a certificate tolerance | A separate small ruling before 0.7 closes: the row's tolerance becomes that of the unit's own work row (`residual.P.mch_work`, 1e-6 W on FP1, where its residual is itself −2.4e-11), because a sign below the accuracy of W carries no information. Not done here. It fails closed until then. |

## 10. What this does not establish

- That a flash-pump case on Wilson is `VERIFIED` whatever the round-off: it is not (F6-SAT-F2).
- That every saturated inlet converges. Ten documents were run, on three methods; compressors at a dew point, decanter
  outlets, three phases and a native cubic (`cubic.pr-v1`) were not.
- That five attempts are enough when other points change set as well. A flowsheet with several boundary points may end
  `ATTEMPTS_EXHAUSTED`; that is a typed failure, not a wrong answer.
- That the implementation equals the prototype. The prototype patches module functions and evaluates one extra residual per
  attempt.
- That M2's nine unseen rows move as stated, or that no test outside those named moves. No wide suite was run.
- Any claim of validation. The cases compare the solver with a drum's definition and with the legacy units, not with data.
