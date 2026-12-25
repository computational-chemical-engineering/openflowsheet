# X13 rulings: questions raised by the four reactor units (D08-X13-R5)

**Authority and scope.** Design-lane rulings of 2026-12-25 on brief `docs/briefs/LINE08-D08-X13-R5.md` (six questions), the seventh question
X13-IGNITED-START, and one defect found on the way (ruling 8). The texts they change are already changed: X13-spec (sections 3.2 to 6.4, A16, A18, A24,
A42 to A47, log 13.6), ADR 0082 Amendment 1, ADR 0065 notes 14-1 and 14-2. Register R-1230 to R-1236. Code anchors are at 5308b9879.
Numbers marked [g] are claims of `docs/derivations/scripts/x13_ignition.py` (46 claims, 24 s, `--check`); the others were measured once
through the service with throwaway scripts and are quoted as such.

## 1. A16: the code for ν = (1, 1, 1) (R-1230)

**Decision.** `references_invalid(<instance>, one_sided)`, on every unit. The build lane's behaviour is right and A16's text was wrong.
**Reason.** ADR 0065 Amendment 9-1 gives this answer before binding, and it names the fault: the reaction has no reactant.
`reactions_not_conservative` answers two-sided sets that admit no positive mass, such as {CO = CO2, CO2 = 2 CO}.
**Work.** None in the code: `tests/x13/test_x13_unit_refusals.py:98-107` holds both. Remove the comment there that calls the question open.

## 2. A18: KC2 at 1e6 m³ (R-1231)

**Decision.** It need not be VERIFIED at 1e6 m³. No tolerance changes. The run says why, by a new notice `rate_beyond_resolution(<instance>, <r>)`.
**Reason.** The row is ξ − V(r_f − r_b), a difference of two terms of 3.2e5 mol/s. One ulp of ĥ moves it by 3.1e-9 mol/s at 1e6 m³ and by 3.1e-11 at
1e4 m³ [g]; its tolerance is 1e-9. So "passes" there is luck. Measured, feed about 1 mol/s:

| V, m³ | result |
| --- | --- |
| up to 2e5 | VERIFIED |
| 2.5e5, 3.5e5, 4e5, 1e6, 3e6 | converged, UNVERIFIED: `ILL_CONDITIONED`, `relative` (reciprocal condition 2.1e-3/V) |
| 3e5 | converged, FAILED: row 1.29e-9 |
| 5e5, 1e7, 1e8 | LINE_SEARCH_FAILED |
| 3e7 | V6 3.6e-8, above 3.1e-8 |

The norm of the inverse is 65 at every V: the state is well determined, and ξ is right within A18's tolerance. The control is far from this band:
a K 1 % off moves the row by 3.2e3 mol/s at 1e6 m³ [g].
**What a user does:** a tank this large is at equilibrium within 2e-7 mol/s; use `std.equilibrium_reactor`, or a smaller k_ref or V.
**Rejected.** (a) A wider tolerance: it passes wrong states of small tanks. (b) The row divided by D = 1 + V r_b/ṅ: it changes Newton's path in runs that
converge. (c) A tolerance and a row nominal that follow D in solver and verifier: sound for the extent, but shared solver code. It is the route if a real case needs it.
**Also seen, not decided.** An irreversible reaction at almost full conversion is UNVERIFIED for the relative number alone (KC1 from V = 1e6; 4 of the
51 tanks of ruling 7), with residuals of 1e-14. In a prototype that scales each rate row by its own largest entry in the regularity screen, all of these are
VERIFIED. **Needs a fact:** that a tank at a fold of KC3's curve is still flagged. **Default:** leave the screen as it is; a separate order
(X13-RATE-ROW-SCREEN), because it is certificate policy.
**Work.** W5 below.

## 3. V6 on a method without a phase face (R-1232)

**Decision.** V6 and V7 evaluate ln φ and v with the fresh provider at the claimed phase, `material/point_eval.py::evaluate_state`, as
`verify/plug_flow_check.py::_served` does for ĥ. The pair is not refused at binding.
**Reason.** What V6 lacks on `composed.pr-c1-v1` is a face, not the function. A prototype of this reading gives `rate.R.r1` = 9e-16 to 3e-13 mol/s, `pass`, for
KC4's reaction with fugacities and with concentrations, two and five components.
**What stays.** Every run on this method is UNVERIFIED, whatever the unit: `trial_search_refused` on every point, the feed's too, and
`stream_point_unsourced`. That is the method's limit (measured for each driving force), and no reactor ruling removes it.
**Work.** W1.

## 4. The label on a specified T_R (R-1233, affirms R-1180)

**Decision.** R-1180 stands. A label determines a variable that dormancy leaves undetermined. A specification already determines T_R, so the label is void, `iso` serves the label
of ĥ_O, `rx_energy` gives Q = 0, and T_R is reported at its specified value.
**Reason.** With both rows, T_R has two and ĥ_O none: the block is singular.
**Work.** None: `tests/x13/test_x13_pfr.py::test_a24_zero_flow[isothermal-T_R]` holds it.

## 5. The dormancy patterns that no balance allows (R-1234)

**Decision.** E-F6-9 covers all patterns; ADR 0065 Amendment 7-2 decided that. `std.pfr` gets a second form; the equilibrium units get one registered exception.
**Can they occur?** Not at a solution, and no reaction makes moles from nothing: with all inlets at zero, a kinetic unit's rates are swapped out and an
equilibrium unit has zero elements. But a start presents them: an `initialization_hint` on the reactor's outlet that is zero while the feed flows, or the reverse. Measured
(adiabatic and T specified; one and two inlets):

| hint | Gibbs, equilibrium | CSTR | PFR |
| --- | --- | --- | --- |
| outlet zero, feed flows | EVALUATION_ERROR, FAILED | Q: VERIFIED; T: CHECKPOINT_INCOMPATIBLE | refused, `reactivation_seed_unavailable` |
| outlet flows, feed zero | Q: VERIFIED; T: ruling 8b | Q: BOUND_BLOCKED; T: EVALUATION_ERROR | uniform flux as Gibbs; isothermal LINEAR_SOLVE_FAILED |

No wrong state was served, but a valid flowsheet fails for its hint.
**`std.pfr`.** Amendment 7-1: a label on a unit-owned variable triggers on the port whose amounts are those of the point. A node's amounts are the inlets' plus N ξ, so ξ and T_R go with the
inlet, ĥ_O with the outlet. This removes the label inputs read at outlet-only and the singular block at inlet-only.
**Equilibrium units.** Outlet-only evaluates the point (the inlets' amounts) at the outlet's ĥ, which 7-1 labels. No trigger removes that, so it is a named exception under
note 14-2 with its three conditions; condition (c) is the table above. The generator still judges the pattern, and the test asserts exactly this failure.
**Work.** W4.

## 6. X10G (R-1235)

**Decision.** The four units stay outside the projection. It is a dated statement about 0.7.0 (156 rows, pinned counts); its rule
is applied to later units by `LATER_UNITS` in `docs/derivations/scripts/x10g_reference.py:47-50`, and held for 48 of 48 rows, with controls. **Work.** None.

## 7. The start of `std.cstr` (X13-IGNITED-START; R-1236)

**Why the default fails.** With f(ξ) = V r(ξ) − ξ, Newton's first step from ξ = 0 is −f(0)/f'(0). When the tank heats itself faster than its flow cools it, f'(0) > 0 and the step
points to a negative extent. For the reported tank f'(0) changes sign at k_ref = 1.997 [g]; it verifies at 1.5 and fails from 2. This is the ordinary
ignited reactor, not a corner: of 110 random adiabatic tanks 51 fail, each with **exactly one** steady state.

**Decision.** The first solve stays as it is. If it ends in an outcome of `v2_repropagation.RETRY`, each `std.cstr` is started once more at the end of
the tank's own start-up, dξ/ds = f(ξ), from the first start's extents. The second solve is used only if it converges. The step rule and its constants are in X13-spec 3.2.
- *One reaction:* f(0) ≥ 0, so the march ends at the first root: the least converted state, as the default does now.
- *Several reactions:* the same march on the vector ξ. No bracket exists there; the march needs none. No proof that it always ends: hence the reports.
- *No converging run changes*, by construction (A45 holds it), and A19 stands: KC3's march from 0 and 0.49 ends at T₁, from 0.53 and 0.97 at T₃ [g].

**Evidence.** From the march's end all 51 converge: 47 VERIFIED, 4 UNVERIFIED (ruling 2, "also seen"). The other 59 converge by default at the first root, 31 of them with three states.
Of 150 random tanks the march ends at a steady state in 135 and leaves the method's range in 15, none silently [g]. KC7 (two reactions): the same state from 38 other starts [g].

**When no start is found:** notice `steady_state_not_found(<instance>, <reason>)`: `exhausted`, `domain`, `steps`, `flowsheet` (X13-spec 3.2). KC8 is a law without a steady
state. Now it ends BOUND_BLOCKED and says nothing of the cause.

**`std.pfr`.** An ignition inside one element is the same failure in another place, and today it is refused. Measured with a prototype of the element's second start (march to the state far downstream, then Newton):

| PFR, CO 1, H2O 3, 540 K, 1 bar | as built | with the second start |
| --- | --- | --- |
| PF6: 120 kJ/mol, V 20, N 8 | `discretisation_unresolved(R, 8)` | VERIFIED, ξ 0.91749296696 |
| the same, N 32 | VERIFIED, ξ 0.91749296721 | not run |
| 200 kJ/mol, V 400, N 8 | `discretisation_unresolved(R, 8)` | converged, ξ 0.91749296721, UNVERIFIED |

The exact extent is 0.917492967214901, by a quadrature that uses no scheme [g]. V7 is unchanged and judges the result.

**Rejected.** *Continuation in V:* it meets folds, and costs a flowsheet solve per step. *A bracketed search:* one reaction only. *The equilibrium state as second start:* it can end at the
most converted of several states, against the default's meaning. *The march as the first start:* it would change results that converge now.

## 8. Defects found (R-1236 covers 8a; 8b is not the reactors')

**8a. V6 and V2 read the wrong root.** `verify/rate_check.py:81,87` and `verify/reaction_check.py:221` index the phase face with the claim's root number. The solver's root and the fresh face's root can
have different numbers for the same state: at 490.6 and 496.2 K (A47's case) the claim says root 2, the face has root 0 only, ln φ is NaN, and `rate.R.r1` **fails a correct state**. At 500 K and
above it verifies. The phase check maps the number (`verify/audit.py:90`, `on_branches`); V6 and V2 must use it. Six of the 59 default runs of ruling 7 failed for this reason.
**8b. The phase report raises `ValueError`** ("stable reason 'zero_flow'") on a converged run whose feed is zero, whose T is specified and whose outlet has a flowing hint. `std.heater` does it too, so
it is older than X13. `application/v2_run_report.py:112` skips a point only if it was *opened* dormant; it must skip one whose closure reason is `zero_flow` as well.

## 9. The engineer's work

Order W1, W2, W3, W4, W5, W6; one Opus context for W1 to W3, one Sonnet context for W4 to W6 (W4 with the coverage test read first). No wide run is needed.

| | Files | Do | Test that catches its failure |
| --- | --- | --- | --- |
| W1 | `verify/rate_check.py`, `reaction_check.py`, `plug_flow_check.py`, `v2_certificate.py` | One reader of ln φ and v for V2, V6, V7: on a face by `audit.on_branches`; without one by `evaluate_state`. An unreadable root gives `unsupported` or `fail`, never `pass`. About 60 lines | A47 with its control. Every existing certificate of tests/x13 unchanged but the ones A47 names |
| W2 | `application/v2_reactor_start.py`, `v2_repropagation.py`, `v2_compiled_run.py:2012, 2569`, catalogue | The march of X13-spec 3.2 on a detached model; the second pass also for a problem with a `std.cstr` and no recycle; `steady_state_not_found`. About 180 lines. Do not import the reference script | A42, A43, A44, A45. A42's control: with the second start off, 3 and 4.2 end BOUND_BLOCKED |
| W3 | `application/v2_plug_flow_start.py:158-164` | The element's second start with W2's march. Do not import the verifier's `_spent` (`plug_flow_check.py:236`): the two stay independent. About 25 lines | A46 with its control; PF1 to PF5 bitwise unchanged; A16's `discretisation_unresolved(R, 1)` still refused |
| W4 | `std/pfr.py:318`, `tests/x13/test_x13_nodes.py:259-277`, `scripts/zero_flow_coverage.py` | Two forms (ADR 0082 Amendment 1-2); the exception list of note 14-2, read by the coverage gate | For `std.pfr` no failure at any pattern; for the equilibrium units exactly the registered one. Control: an exception with a wrong clause fails the test. A24 unchanged |
| W5 | `application/v2_run_report.py:99`, catalogue, `tests/x13/test_x13_cstr.py:111-125` | `rate_beyond_resolution`, on converged and failed runs; A18's test as the spec now has it | Present for KC2 at 1e6 and 1e7 m³, absent at 1e4 m³ and for KC1 at 1e6 m³ (no reverse term) |
| W6 | `application/v2_run_report.py:112` | 8b, two lines | `std.heater` and `std.gibbs_reactor`, zero feed, T 700 K, flowing outlet hint: VERIFIED, no entry for the point |

If the two forms of W4 leave a failure in the set "T specified", the engineer reports it and does not add an exception: note 14-2 admits none for `std.pfr`.

## 10. What this document does not establish

- That a steady state found is stable in time, or the only one. The march is a tool to find a start; its path is not the plant's transient (its holdup and heat capacity are not in it).
- That the march finds every steady state that exists. A state that lives on a recycle or a feed-effluent exchanger is outside it.
- Any statement about real reactors: the laws and constants of KC6 to KC8 and PF6 are made up.

**Not verified.** The two forms of `std.pfr` were not prototyped. The second start was tried through `initialization_hint` for one tank per flowsheet, not for two tanks in series or in a recycle.
The counts 110, 59, 51 and the tables of rulings 2, 5 and 7 come from scripts that are not in the repository. The gain 47.5 behind the notice's threshold is KC2's; another reaction can have a larger one, and then the notice comes late.
The search for other readers of a claimed root number covered `src/openflowsheet/verify` only.
