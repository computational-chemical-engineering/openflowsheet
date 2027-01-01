# X13 rulings: questions raised by the four reactor units (D08-X13-R5 to D08-X13-R9)

**Authority and scope.** Design-lane rulings of 2026-12-25 on brief `docs/briefs/LINE08-D08-X13-R5.md` (six questions), the seventh question
X13-IGNITED-START, and one defect found on the way (ruling 8). The texts they change are already changed: X13-spec (sections 3.2 to 6.4, A16, A18, A24,
A42 to A47, log 13.6), ADR 0082 Amendment 1, ADR 0065 notes 14-1 and 14-2. Register R-1230 to R-1236. Code anchors are at 5308b9879.
Rulings 11 and 12 (brief `LINE08-D08-X13-R6.md`, same day) were added after the build of ruling 7; their register rows are R-1250 to R-1252. Ruling 13 (brief `LINE08-D08-X13-R7.md`, 2026-12-26): R-1336 to R-1338; it replaces the numbers that rulings 11 and 12 give for A36, A49 and A50. Ruling 15 (brief `LINE08-D08-X13-R8.md`, same day): R-1346; it replaces what rulings 2 and 13 say of the tests of A18, A25 and A34.
Ruling 16 (brief `LINE08-D08-X13-R9.md`, 2026-12-28): R-1445; it adds a rule to V7 and limits what ruling 13 says of one reaction.
Numbers marked [g] are claims or values of `docs/derivations/scripts/x13_ignition.py` (99 claims, 60 s, `--check`); the others were measured once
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
| 5e5, 1e7, 1e8 | LINE_SEARCH_FAILED (one run each, on one machine: from 2.5e5 on, which end a run has is rounding's; ruling 15) |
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

## 11. PF5 and the rounding of `std.pfr` (X13-WO7 open 1; R-1250, R-1251; brief D08-X13-R6)

**Cause, measured** (N = 4, k_ref 0.13375, feed CO 1 and H2O 3 mol/s, `cubic.pr-v1`; anchors of rulings 11 and 12 at 8a563d15f). The rows are `colloc[r1][10]`, `[11]`, `[12]`, the
three of the ignited element: 2.0e-8, −1.8e-8, −4.1e-8 mol/s at the start and 6.6e-10, −1.7e-9, 4.6e-9 at the last state, tolerance 1e-9. All others stand below
2e-14. The state is at equilibrium at 747.6 K (not 930 K: 0.93 is the extent), where the forward and the reverse rate are 2.79e7 mol/(m³ s) each [g].

| What moves row 12 | by, mol/s |
| --- | --- |
| one ulp of H at node 12 (1.2e-10 W) | 4.7e-9 [g], measured 4.7e-9 |
| one ulp of the largest g°/(RT), 90.6, in Σ ν g° | 1.1e-8 [g] |
| scatter of the row over 601 neighbouring values of H, the slope removed | 8.7e-9 (standard deviation), 3.0e-8 (largest) |

So the last digit of ĥ is the smaller part; the rounding of the exponent of 1/K is the larger. Of the 601 neighbours at most 1 in 500 is within the tolerance in a given row, and three rows are needed at once.
**The falsifier:** the same reactor made smaller, feed and V times s. Each relative rounding stays, the absolute residual falls with s, and nothing else changes:

| s | 1 | 0.1 | 0.03 | 0.01 | 0.003 | 0.001 |
| --- | --- | --- | --- | --- | --- | --- |
| S, mol/s (below) | 7.0e6 | 7.0e5 | 2.1e5 | 7.0e4 | 2.1e4 | 7.0e3 |
| solve | LINE_SEARCH_FAILED | LINE_SEARCH_FAILED | converged | converged | converged | converged |

**Decision (what the user gets).** The failed run stays failed and carries the notice `rate_beyond_resolution(<instance>, <r>)`, converged or not, as for `std.cstr`. No tolerance changes.
**Its measure, per row.** Row i of element e holds (V/N) Σ_j a_ij r(e, j). With S_(e,i) = (V/N) Σ_j |a_ij| r_b(e, j), r_b the reverse rate at the node: the notice is given when
max S_(e,i) ≥ 2e13 times the tolerance of the `colloc` rows. The largest is the last stage, whose weights are positive with sum 1: S is **the reverse flow of one element**, not V r_b of the reactor.
**Its size.** One node moves a row by 1.13e-14 of its share (V/N) a_ij r_b (standard deviation; six rows of N = 4 and 8 agree to 3 %). Three independent nodes give 1.13e-14 · 0.645 S = 7.3e-15 S,
0.645 the 2-norm of (a_31, a_32, a_33). That is a fifth of the tolerance at S = 2.7e13 tolerances. The tank's 2e13 came from another case and another gain (KC2, ĥ alone); the two agree to 35 %, so
both units keep the one constant 2e13. Between 2e4 and about 2e5 mol/s a run can converge and carry the notice. Another law (200 kJ/mol, 540 K, N = 8) gives the same limits: converged at S = 1.3e5, failed at 1.3e6.
With `isothermal` the exponent does not scatter and the notice comes early: at S = 7.5e4 the rows stand at 5.7e-11. It is a notice, not a failure, so there is no second constant.
**What the user does** (the text for `std.pfr`): more `elements`, since S falls as 1/N and an ignition may lie closer to the outlet than the grid can tell; at equilibrium, `std.equilibrium_reactor`.
On PF5 the first advice is right: the scheme gives 0.93237 at N = 4, 8, 16, 0.13821 at 32 and 0.13849 at 256, the exact value (verifier's march, ideal gas). Through the service N = 32 converges, and V7 says: order 3.768, try 180.

**Rejected.** *The old refusal* `discretisation_unresolved(R, N)`: at the start PF5 and PF6 are the same thing, an element with an ignited solution only, and PF6 is right. Only finer grids tell them apart; that is V7's
work, on a converged state. *A wider tolerance or a row divided by its own scale:* ruling 2. *V7 on the last state of a failed run:* it would judge a state that is no solution.

**A36.** Its test calls `discretisation_check` with the verifier's own march of PF5; it did so before W3 too, when the service refused PF5 at the start. That proves the rule, not that the
service reaches it. At 1 mol/s it hardly can: ε falls as 1/S, so ε alone passes PF5's kind only for S above about 5.6e5 mol/s, where rounding stops the solve. **A49** closes the gap: PF5 on the service's method at s = 0.001 with
k_ref 0.13543, whose ignition lies 0.05 % beyond the outlet [g]. Measured: converged, worst `colloc` 1.2e-10, extent 0.93254 s against the exact 0.22826 s [g]; ε = 7.4e-11 passes its
limit 9.3e-10, the order −0.967 fails, and `discretisation.R` is the only failing check. A36 and A49 together are enough. (At k_ref 0.13375 the ignition on `cubic.pr-v1` is 1.3 % beyond, and N = 16 sees it.)

**W7** (Opus, after W5, which has the notice for `std.cstr`). `application/v2_run_report.py`: S from the node points of a `std.pfr` at the last state, with its own reader of r_b
(as `PointRates.at`, the reverse term alone); a dormant outlet has none. Catalogue: the text for `std.pfr`. About 60 lines. Tests: A48, A49. Expected S: 6.96e6 for A48, 7.05e3 for A49.
Controls: with V r_b of the reactor in place of S, A49 (2.8e4) gets the notice; with the order rule off, A49 is VERIFIED.

## 12. An ignited tank in a recycle (X13-WO7 open 2; R-1252)

**Cause.** Not "the split of the unmarched outlet": the tear holds the **whole** outlet. `std.splitter`'s start copies its inlet into both branches (`v2_compiled_run.py:1687`), so in the second pass
the tank marches on the feed and the recycle once more: 2.2 times the feed at a recycle of 0.2. Its first steady state is then the cold one: at 560 K an extent of 0.068 against 0.633 for the tank alone [g].
**The proposal as made does not work.** One more pass from that outlet: 560 K still fails at 0.2 (both hints) and at 0.5 (cold), the tear growing by a feed per pass; only 600 K is cured. With the split applied in the second pass, 560 K with a cold hint still fails.

**Decision: a third start, with the recycles empty.** A plant starts with its recycles empty; the ignited state then comes from the feed, and the recycle fills with it. Rule (X13-spec 3.2):
1. When: the first solve ended in an outcome of `RETRY`, the second start gave no converged result, the flowsheet has a `std.cstr`, and the first start discarded the state of a tear.
   *Proposed, 2027-01-01 (X28F, R-1470):* "the flowsheet has a `std.cstr`" goes: ADR 0065 Amendment 15 gives the start to every flowsheet with a declared tear. Nothing else in this rule changes.
2. One propagation with those tears at zero flow (amounts 0, their discarded ĥ and P); each tank marches as in the second start. Then each tear takes the state its source gave in this same pass.
3. One solve from there, used only if it converges. A refusal or a numerical failure in 2 or 3 ends it, and the run reports its first result.
4. The accepted result carries the attempts and counters of all three solves; `start_source` is `initializer_repropagated`.

*Work bound:* one propagation, one compilation and one solve with its own attempt budget more than today, and only for a run that fails today. *Unchanged:* a run that converges at the first or the second start ends before 1.

| KC6's tank, k_ref 4.2; hint = temperature of the recycle | as built | third start |
| --- | --- | --- |
| own outlet returned: 560 K, 0.2 (hints 560 and 900 K); 560 K, 0.5 (560 K) | not converged, `flowsheet` | VERIFIED, ξ 0.633018, 787.8308 K |
| own outlet: 600 K, 0.5 (600 K) | not converged, `flowsheet` | VERIFIED, ξ 0.668871, 834.6989 K |
| two tanks in the loop: 560 K, 0.2; 600 K, 0.5 | not converged, `flowsheet` for both | VERIFIED, ξ 0.615218 and 0.129767; 0.621597 and 0.107728 |
| 560 and 600 K, 0.5 (900 K); 600 K, 0.2; 640 K, 0.2 and 0.5; preheated 500 K; two tanks in series | VERIFIED | the same bytes |
| another composition (RC1 and nine more, below) | VERIFIED | the same bytes (five compared) |
| 560 K, 0.2, the tear being the mixed inlet of the tank (0.5 converges) | not converged, `flowsheet` | not converged: an empty tear leaves the tank without feed |

**A recycle of another composition.** A separator returns 0.3 of CO and H2O and 0.05 of CO2 and H2 at 570 K to KC6's tank fed at 570 K (RC1). `scipy` (`brentq` on the scalar balance) and 50 digits [g] give one state,
ξ 0.665843956, 765.5819 K; the service finds it at the second start, VERIFIED. With other splits and feeds from 560 to 640 K it finds the first state above ξ = 0 in all ten flowsheets tried, to 1e-8 mol/s.
None needed the third start, so that it helps such a recycle is not shown.

**Rejected.** *Splits in the start of `std.splitter`:* right in itself, but it moves the start of every flowsheet with a splitter and does not cure 560 K. *A second pass after the empty one:* tried on the seven failures of the table, it cures no more of them.
*The empty recycle in place of the second start:* it would change runs that converge now, and it drops what a hint says of a state that only the recycle sustains.
**For the guide:** give the hint on the recycle, not on the mixed feed of the reactor, with the flows and the temperature expected after the reaction.

**W8** (Opus). `application/v2_repropagation.py` (`repropagated`), `v2_compiled_run.py:2614`, the guide's recycle paragraph (`docs-site/guide/generic-units.md:115`). About 50 lines; `merged` twice. Tests: A50, A51, and
`test_a_flowsheet_that_fails_from_the_steady_tank_says_so`, which now converges: its place takes the mixed-inlet case of the table. Controls: tears at their discarded state instead of empty fail A50 at 560 K; for a run that converges at the second start a third
composition raises.

**Not verified in rulings 11 and 12.** Two reactions in one `std.pfr`. Machines other than TR09. A heat exchanger or a flash inside the loop with an empty
recycle: a refusal there falls back to rule 3. A third start after a *refused* second one was not run. The tables come from throwaway scripts; only [g] is reproducible.

## 13. What rounding decides in A36, A48, A49 and A50 (R-1336, R-1337; brief D08-X13-R7)

CI run 51882856708 was green on the reference machine and red on ubuntu, macOS, Windows and ARM. No wrong result was served. Each number that moved had been registered from one machine. One failure, on Windows, is a fault of the program: ruling 14.

**A36, A49: not the size of the rounding, but which solution (R-1336).** The outlet of a given solution scatters by 1e-14 mol/s, which moves the order by less than 1e-5. PF5's order had two values only, −0.970 and −1.192: 21 feeds one ulp apart gave
11 and 10 times on Haswell, 7 and 14 on Nehalem. The grids of N = 4 and 16 kept their outlets; N = 8 had 0.932372478425 or 0.932372539689. Both solve the element's equations.
*Derivation.* With W the inverse of the collocation matrix, x the extent at the element's beginning and D = ξ_eq − x: Σ_j W_ij (ξ_j − x) = h r(ξ_i). A stage is hot (at ξ_eq within 1e-6) or cold (below the extent from which h r exceeds 20 D). Stage 3 is hot at an ignited outlet; the others give four cases:

| Stages 1, 2 | Solutions | Why |
| --- | --- | --- |
| hot, hot | one; outlet below ξ_eq | h r_3 = 3 D (the row sum of W) |
| cold, hot | one; outlet above ξ_eq | 3.2247 (ξ_1 − x) + 0.9146 D = h r(ξ_1) has one cold root, and h r_3 = 5.5320 (ξ_1 − x) − 2.5320 D < 0; PF5, N = 8: ξ_1 = 0.161, −1.86 D |
| hot, cold | none | row 2: h r_2 = −2.51 D + 0.775 (ξ_2 − x) < 0 |
| cold, cold | none [g] | scan of row 2 on row 1 |

The outlet departs from ξ_eq by h r_3 / (h λ), λ = −r'(ξ_eq): as 1/h in each kind, with another factor and sign. Two outlets on each of three grids give eight ends (ε, order) [g]:

| Outlets of N, 2N, 4N (H: all hot; C: stage 1 cold) | HHH | HHC | HCH | HCC | CHH | CHC | CCH | CCC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PF5, order | −0.970 | −2.160 | −1.192 | 0.987 | 0.461 | −0.728 | −3.114 | −0.935 |
| PF7, order | −0.967 | −2.167 | −1.187 | 0.975 | 0.467 | −0.733 | −3.105 | −0.943 |

**The statement.** On every platform the check fails, ε passes, and (ε, order) is one of the eight. The nearest to 1 is 0.987. The two measured values are the ends HHH and HCH, to all four digits. A49 is of the same kind and gets the same form, as does the reverse flow S of A48 and A49: without a_31 it is 0.624 of the registered value.

**What this shows of V7 (X13-V7-TWO-OUTLETS, open).** The margin below 1 is PF5's, not the rule's. For k_ref 0.15488, 260 kJ/mol, N = 2, the end HCC has order 1.044 and ε 8.8e-7 below its limit 9.3e-7 [g]: V7 would pass an outlet that is wrong by more than 0.7. Of 84 marches of 260 to 350 kJ/mol, 26 have such an end (scan, not in the repository).
It was not met: 7 feeds one ulp apart gave HHH each time. *Needs a fact:* does the verifier's march ever take C on two grids at once? *Default:* no change in 0.8.0's X13, a work order in the build lane: `_March.element` takes the all-hot solution (Newton from the far state) where the cold start ended with stage 3 hot. Then two ends are left, and both fail for every such reactor:
HHH with order −1, and CHH with log2(1 + b/6), where h r_3 = −b D and b ≤ 2.532, so at most 0.51.
(closed, X13-WO13, 2026-12-28; R-1441.) Built as this default says, with one difference: Newton's steps start from the element's own stage 3, which is hot, not from the far state; the two give the same solution to 3e-15 mol/s. The scan is `benchmarks/x13/two_outlets.py`. It finds two ends left and no wrong outlet that passes; the largest orders where ε is below its limit are −0.962 (HHH) and 0.472 (CHH). Before, 9 of the 84 marches from 260 to 350 kJ/mol had an end HCC that passed, at 260 and 275 kJ/mol, order up to 1.037 (the "26 of 84" above is of another choice of k_ref, not in the repository).
**Two reactions: X13-V7-SLOW-SECOND (open, a design question).** A wrong outlet still passes, with every stage hot on every grid: part X13-WO13 of `docs/X13_DECISIONS.md`.

**A50, the mixed inlet (R-1337).** The loop has one steady state (a part of a tank's own outlet returned changes nothing; one crossing [g]), and a converged state is judged by V6 and the balances. So a run has two ends: VERIFIED at the state of 6.4, or FAILED with the notice. The brief's statement is right, and the test asserts it as an equivalence: notice if and only if failed.
What does hold on every kernel is the reason why the case is not covered: the third start has no feed to march on. There is one march, the second start's, on twice the feed, and it ends cold (0.070474 [g]).
*The guide* may promise: a failed run says so with the notice; a run that converges is at a steady state that the certificate checks. It may not promise that such a run fails, or that it converges.

**A50's control (R-1337).** The empty tear acts on the march, not on the solve. With empty tears the third march ends at 0.633018, the state of 6.4; with the discarded ones at 0.067951, as the second does. That is a difference of 0.565, on four kernels and five hints within 1e-6 K equal to 1e-8. What a solve makes of the cold start is rounding's: it is not asserted.
The same holds for "three solves": it said that the second solve fails. The test now counts the first two solves as failed, whatever they did, and asserts the third start by itself; the runs as served are asserted at their state only.

**The other registered numbers of 6.6 and 6.7.** **KC2 at 1e7 m³** (`test_the_notice_of_an_unresolved_rate_is_given_for_a_failed_run_too`) was registered to fail; on Windows it converged with a residual of 7.05e-10 against 1e-9. The statement: the notice is there in both cases and the run is not VERIFIED; the failed run is now failed by hand.
The others were read once, for a case that is registered to *fail* and for a digit near rounding. Tried means: one input moved by single ulps, on Haswell and Nehalem.

| Registered | Verdict |
| --- | --- |
| A42's control and `test_a_failed_second_solve_is_the_flowsheets` (BOUND_BLOCKED) | stay: Newton's first step from ξ near 0 points to a negative extent for k_ref above 1.997 (ruling 7), and 3 and 4.2 are far from it; not perturbed |
| A44 (KC8), and the tank told as `domain` | stay: no steady state exists in the domain |
| A46's control, `discretisation_unresolved(R, 8)` | tried, 9 feed temperatures: the same refusal each time. It is of A36's kind (Newton from a cold start), so it can move on another machine |
| A48, "not converged" | read as "stays: odds below 1e-7 by ruling 11, not a proof"; **it does converge now and then: open, ruling 15**; its S is repaired above |
| 6.6, the controls J2, J6, Q8−1e-9, M1, C1, and N3 and N1 (`xfail`, strict) | tried, 7 pressures each: the same end each time; **J2 not always: open, ruling 15** |
| A27, A31's control, A34, S7's control (typed exits) | read, not perturbed: A27 sets a limit that nothing can meet; A31's and S7's take a rule away, as those of 6.6. **A34 was read wrongly: 0 is met (ruling 15)** |
| A50 (b) and (c), "three solves", "two solves" | repaired: the earlier solves are counted as failed |
| A22, A30 (p̂ from grids 1e-10 apart, floor 1e-14) | stay: 1000 times above the scatter |
| A18 (KC2 at 1e6 m³) | **read as "stay", wrongly: the row was not asserted, but "converged" was (ruling 15)** |

Shown to move by the two means: the three of the brief and, with them, A49, S and KC2 at 1e7 m³ (20 values of k_ref one ulp apart on Haswell: 2 converge, none VERIFIED, the notice in all). At 1e6 m³ (A18) all 20 converge; 20 were too few (ruling 15).

**Not verified.** Windows and ARM. That no kernel takes stage 1 cold on N = 4 or 16. The four cases are complete for one reaction and a rate that rises to the right of x until it is beyond 20 D; for two reactions nothing is shown.

## 14. The third start stands where Newton's matrix is singular (X13-THIRD-START-SINGULAR; R-1338; work order W9)

**Seen.** On Windows two registered VERIFIED cases, A50 at 560 K with 0.2 and 0.5, end in STAGNATION. The assertion is right and stays; the program must change.
**Reproduced here**, the third solve alone, 41 variants each (scripts not in the repository). *Library:* `exp` and `log` of `math` and `numpy` moved in one result of four by one unit in the last place, fixed by the bits of the result. *Input:* feed temperature, k_ref and hint moved by up to 4 units in the last place.

| Third solves that fail, of 41 | 560 K, 0.2 | 560 K, 0.5 | 600 K, 0.5 |
| --- | --- | --- | --- |
| library, Haswell | 8 | 9 | 10 |
| library, Nehalem | 7 | 8 | 10 |
| input, Haswell | 17 | not run | not run |
| library, with the decision below | 0 (Haswell) | 0 (Nehalem) | 0 (Haswell) |

Most end in STAGNATION, 8 in LINEAR_SOLVE_FAILED. The commonest end is ξ = 0.136 with a rate residual of 1.38e-2 mol/s, tolerance 1e-9: a local minimum of the merit on the cold side, "5 consecutive merit ratios above 0.99". So it is neither the rounding floor of the rate row nor a cold start: the start holds the tank's state to 2e-10.

**Cause.** The start of `std.splitter` copies its inlet into both branches, so the recycle takes the tank's **whole** outlet. Let M_R and M_S be the mass flows of recycle and outlet; both have the enthalpy ĥ (per kg) of the outlet. In the tank's energy row, linearized, δĥ has the factor M_R − M_S (the splitter's rows give both streams the same δĥ).
With the whole outlet copied that factor is 0: the energy row is ĥ times the mass balance, and the matrix has rank n − 1. Measured, rows and columns scaled: least singular values 6e-17 and 0.058.
Newton's first step is then the solution plus a multiple of the null vector that rounding picks: ξ goes from 0.633 to 0.947 on Haswell, to 0.346 with another seed. The runs that converge take 4 to 11 iterations, by luck, on every platform.

**Decision.** In the propagation of the third start, and only there, `std.splitter` gives each branch its part: φ of the inlet's amounts, at the inlet's ĥ and P. The factor is then −(1 − φ) M_S, and the matrix is regular for φ < 1.
*For a loop that returns the tank's own outlet the first Newton step is exact:* the solution differs from the start in flows only. All balances are linear in the flows at a fixed ĥ; T and the fugacities are homogeneous of degree 0 in the amounts, so V r − ξ does not change along the step. Tried by changing the start by hand: one iteration in every variant, and the first step within 6e-15 of the solution (560 K, 0.2 and 0.5; 600 K, 0.5).
*Unchanged:* the first and the second start, and so every run that converges there. In the second start M_R − M_S is the feed, not 0.

**Rejected.** *The split in every start of `std.splitter`:* ruling 12's reason stands, it moves the start of every flowsheet with a splitter. *The recycle left empty for the solve:* regular too, but it opens the recycle's points dormant. *A regularized or damped Newton step at a singular matrix:* a change of the solver for a start that need not be singular. *A fourth solve:* another draw.

**W9** (Opus, build lane; before the merge of X13). `application/v2_compiled_run.py`: `_start(..., refill=True)` down to `_copied_states`; the fraction from the splitter's `split_fraction`. About 25 lines; the engineer first looks for other units whose start copies an inlet to several outlets and reports them. No metadata document and no `model_version` changes; pins that carry `compiler_sha256` are re-taken if the file counts in it.
Tests: **A52** (X13-spec 7), and A50 (a) and (b) on Windows in CI. Bitwise unchanged: A42, A50 (c), (d), A51. If A50 fails on Windows after W9, the run must log for each solve: `AttemptRecord.iterations` and `observations`, ξ and the rate row at each iterate, and the ends of the marches.

**Not verified.** Windows itself: the stagnation there is taken to be this one, since the same two solves fail; its log shows the first solve's residuals only. Two tanks in a loop and the preheated loop at the changed start. Loops with a separator already use its split.

## 15. A18, A25 and A34: a run that converges by rounding, and a limit of 0 (R-1346; brief D08-X13-R8)

The rehearsal (`scripts/platform_rehearsal.py`: `exp` and `log` moved by one unit in the last place) made three tests fail. No wrong result was served. Rulings 2 and 13 read A18 and A34 as "stay"; they are amended above. No file under `src/` changes.

**A18, KC2 at 1e6 m³.** The run ends CONVERGED or LINE_SEARCH_FAILED by rounding. The solver stops at 1e-9 on the row ξ − V(r_f − r_b), and one unit in the last place of ĥ moves the row by 3.1e-9 (ruling 2). Measured: 134 runs, of which 42 are the registered case under seeds 0 to 20 on Haswell and Nehalem, and 92 have k_ref moved by 1 to 4 units in the last place.

| End | Runs | Certificate | What the run still gives |
| --- | --- | --- | --- |
| CONVERGED | 124 | UNVERIFIED 72, FAILED 52 (the row `residual.R.rate[r1]` alone) | ξ, notice, regularity, the balances, **V6** |
| LINE_SEARCH_FAILED | 10 | FAILED (the same row; phase and stream checks `unsupported`) | ξ, notice, regularity, the balances; **no V6**: the outlet's phase is not claimed at a state that did not converge |

In all 134 ξ is within 3e-15 mol/s of the registered value, and none is VERIFIED: the reciprocal condition 2.1e-9 is a property of the tank, not of rounding.
*V6 "passes" is rounding's too.* Its row is the same difference with the verifier's own terms: at most 2.0e-8, root mean square 5.0e-9, against 3.1e-8. It passed in all 124, but a margin of 1.5 in 124 runs is how A18 was read before. Its sign test is not rounding's: the tank approaches from ξ < ξ_eq.
**The statement,** in both ends: ξ within 3.1e-8; the notice; `ILL_CONDITIONED`, `relative`; never VERIFIED; no check fails but the two rows of the rate, each at most 3.1e-7 (100 units in the last place of ĥ, 15 times the largest measured). Converged: V6 is given and its sign test passes. Failed: the outcome is LINE_SEARCH_FAILED and there is no V6.
*Not a widening.* A solver with a K 1 % off has ξ wrong by 7.1e-4, 2e4 times the limit, and in a converged run V6's row at 3.2e3, 1e10 times 3.1e-7. The new bound admits a relative error of K of 1e-12, no more. V6's own tolerance in the program stays 3.1e-8. The failed end is also made by hand, so that its branch runs on every platform.

**What a user sees** at such a volume: the right extent, with one of three verdicts, by rounding: "converged, UNVERIFIED", "converged, FAILED" or "LINE_SEARCH_FAILED". In every case the notice `rate_beyond_resolution` names the unit and the reaction, says that rounding decides, and advises `std.equilibrium_reactor` or a smaller k_ref or V. The program never says VERIFIED.
A failed run gives a second notice, `steady_state_not_found(R, flowsheet)`, which advises a better start of the other units. For this cause that is wrong advice. **X13-TWO-NOTICES** (open, build lane, *needs the user's preference* on wording only). *Default:* 0.8.0's X13 stays as it is; a small order leaves out the reason `flowsheet` for a tank that `rate_beyond_resolution` names, and L-X13-3 says that such a run can also fail. (closed, X13-WO13: both built.)

**A25 (K 1 % off) and A18's control: V = 1e3 m³ (JUDGED_AT).** Here the run must converge, or V6 has nothing to judge. Two limits, δ = 0.01 the error of K:
- *Above:* the scatter of the row is proportional to V: 2.0e-8 at 1e6, so 2e-11 at 1e3, 50 times below the solver's 1e-9. At 1e4 the factor would be 5.
- *Below:* V6's sign test must see the wrong sign. For the solver's K, ln(K'/Q) = −ln(1 − r/r_f) ≈ ξ/(V r_f), and V r_f = 3.2e5 mol/s at 1e6 m³; the verifier finds ln(K/Q) = ln(K'/Q) − δ. At 1e3 that is 2.9e-3 − 9.95e-3 = −7.1e-3, wrong in sign for V above about 290 m³.
- *V6's row* is V r_f δ = 3.2 mol/s against 3.1e-8: 1e8 times.

Measured at 1e3 m³, 24 runs each: K' = 1.01 K and 0.99 K converge; the rows are 3.1748 and 3.2293, the same to 3e-11; the sign test 7.0907e-3 against 1e-8, and 0; the solver's row at most 1.7e-10, which is where Newton stops. With the right K VERIFIED, V6's row at most 1.5e-10.
**The statement:** converged; V6 is all that fails, by row and sign (K too high) or by the row (too low); FAILED; with the right K VERIFIED. It is stronger than before, when the solver's row could fail beside V6.

**A34, the limits.** A limit of 0 is met wherever the potentials round to exact equality. **A limit of −1 is met by no state**: M, σ and |μ̄ − Bᵀλ| are not negative, and `Controls` admits it unchanged. That alone is not enough. With it the exit `newton` was found in 730 of 756 solves (nine states; seeds 0 to 40, 20 twice, on both kernels), and `steps` in 26.
*Why.* A full unresolved step contracts if M ≤ M₀/2 (2.4). At M = M₀ = 0 that is 0 ≤ 0, so a Newton step of exactly 0 is accepted for ever and the 400 steps end it. In the program this cannot happen, as M = 0 meets (i).
**The statement:** no state is returned; the exit is `steps` if the last two steps are exactly 0, else `newton`. It held in all 756. It now covers EQ3, EQ4, VL1 and IS1, which the test left out; the only two that gave `steps` are IS1 (24 of 84) and VL1 (2 of 84).
*Rejected:* only a negative limit with the exit `newton`: decided by rounding for IS1. "Either exit": it would pass a kernel that never counts a miss.

**Failures under the rehearsal,** seeds 0 to 20 on Haswell and Nehalem (42 runs). *Before:* 26 runs red: A34 in 17, A18's control in 9 (of 84), A18 in 2, A25 in 2 (of 84). *After:* 0 (the two files whole, 80 tests in each run)..
**Injected faults,** each shown once in a copy; the test named fails. A18: no notice; the verifier's ln K off by 1e-9 (V6's row, 3.2e-4); the solver's ln K off by 1e-6 (the extent, in both ends). A25 and A18's control: V6 without its row; V6 without its sign test (K too high). A34: misses not counted; a step below 1e-14 taken as contracting; the limit of (i) not below 1e-12; the 1e-10 of (ii) not read.

**The rows of ruling 13, read again** for these two forms (a case registered to converge or to fail near its tolerance; a limit thought impossible to meet), and run under the same 42 libraries: A42's control, A44, the tank told as `domain`, the failed second solve, A46's control, A48, A22, A30, set S7, all controls of 6.6 and the other rows of their files `test_x13_bubble.py` and `test_x13_boundary.py`; A27 and A31 with the changed files. All hold in all 42 but two. The order stopped at its token limit; the orchestrator then built both defaults (X13-WO14, 2026-12-26).
- **X13-A48-CONVERGES.** `test_a48_pf5_through_the_service_fails_and_says_why` asserts "not converged". Under seed 5, on both kernels, the run converges (residual 7.8e-10 against 1e-9). Ruling 11's odds below 1e-7 are wrong. No wrong result is served: the certificate is FAILED, by V7 (ε 1.08 mol/s against 1.2e-7, order −25.3) and three rows `residual.R.colloc[r1]`; the notice is there and the reverse flow is the registered one. *Statement (built):* the form of A18: in both ends FAILED, the notice, the reverse flow; converged: `discretisation.R` fails; not converged: `converged_states` is empty.
- **X13-J2-BY-LUCK.** 6.6's control J2 takes the rule `joint_reach` away and expects the typed `enthalpy` from at least one start. Under seed 18 on Nehalem all three starts reach the state. M wanders by rounding and can come to the first stop, M ≤ 1e-12, by itself. Measured on Nehalem, seeds 0 to 40, 123 starts: 119 end typed; the 4 others are exactly those where M came to 1e-12; in 1 seed of 41 no start fails. A limit of −1 instead of 0 changes none of these numbers. *Statement (built):* the form of A34: a start ends typed if and only if M is above 1e-12 at each of its steps, as recorded in the test.

A27 stays: EQ3 needs 6 balancing iterations and 7 steps, and gets 1 and 2.

**Not verified.** Windows, macOS and ARM themselves. That LINE_SEARCH_FAILED is the only failed end: of 124 single solves recorded at 1e6 m³ 40 failed, and all 40 ended so; STAGNATION needs five accepted steps in a row that lower the merit by less than 1 %, which a row of pure rounding does not give, but it is not excluded by proof.

## 16. Which rule makes V7 refuse a false ignition (X13-V7-SLOW-SECOND, X13-V7-NO-INTERMEDIATE; R-1445; brief D08-X13-R9)

**The rule** (X13-spec 3.3, item 3; order W10, not yet built [2026-12-28: built by X13-WO20]).
*What it does not close* (2026-12-28): FINDING X13-V7-BALANCE, a cooled reactor at the unstable balance of its heat; see item 5.
V7 keeps ε, its limit and the order rule. Where both pass and an element of the 4N march *jumps*, the check marches on from that element in steps that do not jump, to an outlet ξ*, and also needs (4/3) max|ξ_N − ξ*| ≤ 1e-6 max|ξ*|. The last step, from z = 1 − 1/1024, is made once: if it jumps, V7 fails.
A step of length h (in parts of the reactor) from x jumps if for some reaction r with max_i |ξ_i,r − x_r| > 1e-11 max_c n_I,c the misfit m_r = |l·ξ_r − x_r| / max_i |ξ_i,r − x_r| is above 0.01, where l = (1.5580782, −0.8914115, 1/3) are the Lagrange weights of the three stages at the step's beginning; or if Newton's steps from x (all stages at x) do not converge. A step that jumps is made again, shorter.
It is candidate (c) with three changes: "ignites" is measured, not read from cold and hot; the march goes on to the outlet; and it is judged there by ε's own limit.

**The claim to be checked.** *Assumptions:* V7's marches solve the collocation equations of 3.3 to rounding; along the reactor dξ/dz = V r(ξ, z), with r as V6 evaluates it; a growing extent starts from a trace of at least 1e-11 max_c n_I,c.
1. *(Algebra; any number of reactions.)* If each stage of r is within αD of x_r or of x_r + D, D ≠ 0, and not all three at x_r, then m_r ≥ (1/3 − 2.783 α)/(1 + α), above 0.01 for α ≤ 0.11: Σ l_i = 1, Σ|l_i| = 2.783, and the least |Σ l_i| over the seven sets of hot stages is 1/3 (stage 3 alone). So the ends H (m = 1) and C (m = 0.558) of ruling 13 both jump, in every extent that ignites.
2. *(Any number.)* Where ξ_r is smooth, m_r = h² |ξ_r'''| / (60 |ξ_r'|) to leading order (c₁c₂c₃ = 1/10): w²/60 for growth or decay as exp(±w z/h). It is of order 2 and bounds no error by itself.
3. *(One reaction, du/dt = (1 + u/p)^p with 1 ≤ p ≤ ∞, which is linear growth to an exponential, from any state, since the form is kept under a shift and a scaling of u.)* A step with m ≤ 0.01 has w = h r'(x) < 0.8, and the state at its end is one that the reactor passes at a time that differs from the step's by at most 3.7e-5 h (p = 1; 1.1e-5 for p = ∞).
   [2026-12-28, X13-WO20, by `docs/reviews/LINE08-X13-check3.md`: 3.8e-5 for 3.7e-5. It does not hold once the reactant runs out or an equilibrium is near: there m passes through 0, and a step with m ≤ 0.01 can be wrong by 0.08 of the ignition length (B = 7).]
4. *(From 3.)* The equation has no z in it, so these differences add: at most 3.7e-5 of the reactor's length, whatever the number of steps. The march can be on the wrong side only if the reactor ignites within 3.7e-5 of its outlet. It then jumps in the last step, which is 26 times longer. So for item 3's rates no false ignition passes, and none that the reactor has is denied outside the last 1/1024.
   [2026-12-28, X13-WO20, by `docs/reviews/LINE08-X13-check3.md`: for "So for item 3's rates no false ignition passes" read "For a rate of item 3's form up to the outlet, without a duty, no false ignition passes. Through an ignition with depletion this is measured, not proved: at most 9.3e-5 of the length in 193 800 marches."]
5. *(From 1 to 4.)* If no element of the 4N march jumps, it is itself such a march, and nothing is added.
   [2026-12-28, X13-WO20, by `docs/reviews/LINE08-X13-check3.md`: a march without a jump is not thereby right: X13-V7-BALANCE.]

Items 1 and 2 are proofs. Item 3 is a numerical maximum over w ≤ 12 and seven p (`--check`, 16 s). **For two or more reactions, for a duty, and for a rate not of item 3's form the rule is a check, not a proof**: the scans below.

**The numbers, and why no tolerance is new.** *0.01:* 33 times below the least misfit of a jump. At 0.03 the bound of item 3 is 6.2e-4, no longer small against 1/1024; at 0.003 it is 1.9e-6 and the steps are 1.6 to 1.8 times as many. Right reactors that do not ignite have at most 0.0087 (PF1, N = 1, which fails anyway) and 0.0014 where V7 passes. It decides which elements are looked at again, never the verdict by itself.
*1e-11:* Newton's steps stop at 1e-13 of the feed (3.3), and that over 0.01 is the least change whose shape can be read. At 1e-9 the march places the ignition of a trace of 1e-10 wrongly by 2.7e-2; at 1e-11 by 1.2e-5 at most, for 5 to 11 % more steps. *1/1024:* the shortest element of the finest grid of any revision (N ≤ 256): a jump there is one that no N resolves.

**The falsifier** (`benchmarks/x13/resolved_march.py`, `.json`; outside `src/`). The march of the rule against the reactor by LSODA (SciPy), or against the closed form (isothermal autocatalysis, a logistic curve). Only the rate function is shared.

| Part (N) | Marches | On the wrong side | Ignited / not / jumps in the last 1/1024 | Largest error |
| --- | --- | --- | --- | --- |
| all outlets that X13-WO13 calls wrong, one reaction, 120 to 350 kJ/mol (1, 2, 4) | 136 | 0 | none / 88 / 48 | 2.9e-4 mol/s against a quadrature, whose own table has 120 steps |
| the same, two reactions | 48 | 0 | 12 / 0 / 36 | see below |
| consecutive, methanation 3e-8 to 1, shift at 0.9 to 1.1 of its ignition (1, 2, 4, 8) | 120 | 0 | 40 / 40 / 40 | ignition 3.8e-6 of the length; outlet 1.3e-5 mol/s |
| parallel, the shift again at 60 kJ/mol, 1e-6 to 1e-2 (1, 2, 4, 8) | 72 | 0 | 44 / 16 / 12 | 3.7e-06; 1.3e-05 mol/s |
| cooled, duty −300 W, methanation 3e-8 (1, 2, 4, 8) | 20 | 0 | 8 / 12 / 0 | 3.9e-6; 2.8e-6 mol/s |
| isothermal autocatalysis, closed form, traces 1e-4 to 1e-10 (1, 2, 4, 8) | 60 | 0 | 28 / 32 / 0 | shift 1.2e-5 of the length (item 4: 3.7e-5) |
| adiabatic autocatalysis, 150 and 300 kJ/mol (1, 2, 4, 8) | 72 | 0 | 52 / 20 / 0 | 6.7e-5, which is LSODA's: its absolute tolerance is 1e-3 of the trace 1e-10 |

The smallest case and the four wrong ends jump in the last 1/1024 (the reactor ignites at 1.0010): V7 fails, for 1.6 to 2.2 s more. The third column counts the marches whose end is ignited where the reactor is not, or the reverse. The consecutive reactors at 0.99997 and 1.00003 of an ignition are all refused, on both sides, as item 4 asks.
*A correction to X13-WO13:* 12 of its 18 parallel outlets, those with k 1e-3 and 1e-2, are not wrong. The second reaction adds to the first, and LSODA has these reactors ignite at z = 0.963 to 0.9975. V7 refuses them today, for ε.

**A second wrong outlet that V7 passes now (X13-V7-PLACE).** The shift at 1.3 of its ignition (300 kJ/mol), methanation 0.01, N = 8. The reactor does ignite, at z = 0.76923 (LSODA; 1/1.3). The grids of 8, 16 and 32 all ignite at once from z = 0.75, a node of each. Behind the ignition methanation runs at 0.031 to 0.035 mol/s, so the outlet has 0.008326 mol/s of CH4 made instead of 0.007644. V7: ε 4.4e-4 of its limit, order 1.025. The rule: 1142 times the limit.
So nested grids agree on where an ignition is although each is wrong, by up to one element. No N ≤ 256 resolves such a reactor to 1e-6: the error is the rate behind the ignition times its misplacement.

**A false ignition with one reaction (X13-V7-AUTOCATALYTIC).** What 3.3 and R-1441 say of one reaction holds for the shift with orders in its reactants only. With order 1 in H2 as well, 1e-10 mol/s of H2 fed and k_ref 341.33 (300 kJ/mol, N = 1), H2 grows as exp(16 z) and the outlet is 9.2e-4. Each element of the grids of 1, 2 and 4 is longer than 3.64 growth lengths, the pole of the scheme's growth factor, so each grid ignites in its **first** element, and the hot elements behind it bring the outlets to one value within 1e-11.
V7 passes: ε 1.2e-5 of its limit, no order formed, outlet 0.932373. The rule: 1.3e9 times the limit.

**Why the others lose.**
- *(a), the last element ignites:* it passes X13-V7-PLACE, where the last grid ignites in element 25 of 32. It passes a false ignition too: see X13-V7-AUTOCATALYTIC below. It would also refuse a reactor that rightly ignites in its last element.
- *(b), the order by component:* there is no order in X13-V7-AUTOCATALYTIC. It passes the smallest case itself: the two extents have orders 1.627 and 1.000 there, with differences of 4.9e-8 and 4.6e-8 mol/s, both far above rounding. It passes X13-V7-PLACE too (1.025, 1.026).
- *(c) as worded* asks whether the element's end is cold. In X13-V7-PLACE it is hot, and rightly.
- *A step's comparison with its two halves* instead of m: both can ignite falsely and agree, which is the fault itself.

**What moves on the controls.** PF1 (N = 1 to 16), PF2 (2 to 16), PF3, PF4, PF5, PF7 and the served example: nothing, no added march. PF6: it jumps in element 11 of 32; the added march gives the same ratio, 3.641e-4, and VERIFIED stays. Time: 5.5 s to 9.2 s on PF6, nothing on the others (process time, one core). A V7 that fails now is not marched again and keeps its row bit for bit.

**What a right reactor is told.** One that ignites inside itself keeps its verdict if nothing slow goes on behind the ignition. One that ignites in its last 1/1024, or would just behind its outlet, fails with a reason of its own: 0.1 % of k_ref or volume turns its outlet from 0.2 to 0.93. None of these passed before with one reaction (order −1).

**The texts.** The code `discretisation_unresolved(<unit>, <N>)` carries both; its parameters do not change, so no schema does. The rows' reasons, after the code:
- `the profile jumps in element 23 of the 32 of the finest grid, and a march in shorter steps ends 0.00068 mol/s from the outlet (limit 6.9e-07): the elements do not place an ignition well enough, or ignite where the reactor does not`
  [2026-12-28, X13-WO20: built, the row says 0.00079. The rule takes the largest over the reactions, which is the first extent's; 0.00068 is the second's.]
- `the reactor ignites, or nearly does, in the last 1/1024 of its volume: no number of elements resolves its outlet`

An added march that fails gives `unsupported`, `the check's own march failed: …`, as today. The catalogue's *action* of the code gets the sentence: "If the reason says that the profile jumps, the reaction ignites near the outlet or a slower one continues behind the ignition; more elements may then not be enough (the largest number is 256), and a somewhat larger or smaller volume, or a higher or lower feed temperature, moves the ignition away from the outlet."
L-X13-4 gets: "Where the profile jumps the check follows it in shorter steps; a reactor that ignites in the last 1/1024 of its volume, or in which a slower reaction continues behind an ignition, can fail with every number of elements."
(2026-12-29; X13-WO21, on `docs/reviews/LINE08-X13-review2.md`, question 5.) The first reason and the action have other words now, because the distance is that of an extent and a jump in the first element need not be an ignition; the message of a failed added march names the element from which on it found no solution. The texts in force are those of `verify/plug_flow_check.py` and of the catalogue.

**Second question: X13-V7-NO-INTERMEDIATE.** Confirmed through the service: shift and methanation, CO 1, H2O 3 and nothing else, 600 K, 1 bar, 1 m³, N = 8: CONVERGED, right, and UNVERIFIED for V7 alone (`unsupported`). *The class:* any reaction with a reactant and a product that are both below about |ν| 1e-7 of the largest feed at the inlet, so every series whose intermediate and end product are not fed; a trace of 1e-12 does not help.
*Ruled: repair, in W10.* Where neither side is allowed, `_shifted` takes the upward difference at a feed in which every amount is raised by 2 size max|ν|, for both of its states. Only the slope of Newton's method moves, by 1e-6 or less; the residual, and so the solution, do not. [2026-12-28, X13-WO20, by `docs/reviews/LINE08-X13-check3.md`: "by 1e-6 or less" holds for orders of 1 and of 2 or more only.] Tried: the same reactor at N = 16 is VERIFIED (ε 1.79e-7, limit 7.85e-7); A → B → C → D from pure A, isothermal, N = 16: 0.52763344725, 0.24884081362, 0.04267466829 against the closed form 0.52763344726, 0.24884081344, 0.04267466828.
*Rejected:* cutting negative amounts off at 0 in the slope, which loses the coupling of the third reaction to the second and fails on that chain; the two extents moved together, which needs a direction for each set of reactions.

(2026-12-28: W10 is built by X13-WO20, with the review's strict `xfail` on X13-V7-BALANCE; `docs/X13_DECISIONS.md`.)

**W10** (one order, Opus, build lane, before 0.8.0; `verify/plug_flow_check.py`, about 60 lines). (1) The rule, from the prototype's `misfit` and `divided`; the 4N march notes its first jump and is not made twice; no `_spent` in the added march. (2) `_shifted`. (3) The two reasons, the catalogue's action, L-X13-4 with its derived files and the fixtures that carry the catalogue's hash. (4) A53 to A59 of X13-spec 7; the strict `xfail` becomes a test that passes; `two_outlets.py` follows the new call.
*Controls:* the rule taken out: A54 and A55 fail. The value, order and outcome of the 16 checks of X13-WO13 bit for bit. F0 passes: no corpus case has a `std.pfr` that jumps, or it is named.

**Not shown.** Two reactions beyond the scans; more than two, for the rule. An autocatalyst fed below 1e-11 of the largest feed, whose growth starts under the floor. A reaction whose whole extent is below that floor. A rate not of item 3's form, as one that stands still and then explodes. A wrong outlet with a VERIFIED certificate was looked for in 7 runs through the service with a slow second or an autocatalytic reaction, and not found. That the solver can place an ignition: it cannot, and V7 now says so. The added march at a T near the limit of the method's domain.
