# X28F-DC: independent check of the rules for flows that reach zero

Object: `docs/design/X28F-bound.md` at 40eeb11b3. Brief: `docs/briefs/X28F-DC.md`. Scripts: `docs/design/prototypes/x28f/check/`. [D] derived here, [M] measured here, [R] read in the code named.

**Verdict: the rules can be built after the changes of "Before WO3 and WO4". No rule has to be redesigned.** Two statements of the note are wrong as written (4.2 "the merit cannot fall", section 7 "not a fault of the bound"), one is misattributed
(4.4, the tm), and WO3's acceptance does not test the rule's only safeguard.

| Claim | Verdict |
| --- | --- |
| 1 usable step | Correct on the v2 route; the K03 (f) text needs three conditions |
| 2 termination | Correct, with one condition: a flash that does not end is outside every budget |
| 3 no wrong answer | Correct with a condition: a loop multiplies what the row tolerance leaves open, and the certificate does not see it |
| 4 no-op (I1) | Correct |
| 5 cause 3 | Correct; the disagreement is reported nowhere, and the note's tm is not the closure's |
| 6 "not a fault of the bound" | **Wrong as a statement about all 125.** One far steady state in 125 of 125: right. 61 of the 125 reach it from the same start or end by another step rule |
| 7 empty start, another steady state | Undecided. No case found; a flowsheet with three states exists, but there the new start does not open |

## 1. The hold rule gives a usable step

**alpha_max > 0.** [D] alpha_max is 0 only for a component with d_i < 0 and x_i <= lo_i (or a ratio that underflows). `_check` refuses an opening below a bound [R, `phase_contract.py:313`], and a trial keeps x >= 0: for a component that does not land, alpha is below the rounded
ratio a/b by at least one ulp, so alpha b < a and the rounded difference is >= 0. So on the v2 route x_i >= lo_i always, and after the hold alpha_max > 0. In `solve_newton` by itself this is not so: from x = -0.5 under lo = 0 the patch ends blocked only because it has a guard
(`if alpha2 == 0.0`) that the note's text says is not needed [M, `hold_step.py below`].
**Upper bounds:** the core has none (`Problem.lower_bounds` only), and the v2 route bounds amounts only [R]. An upper limit acts as an invalid trial. No gap.
**Release and (c) to (e).** At a block nothing is released: `_release_step` returns the original d when a component outside Z* blocks [R, `newton.py`]. The roundoff on Z* is then partly in B (negative entries) and partly taken off by the second `_bound_aware_step`. That works, but (c) and (d) then read d':
- They call a column with x_j = 0 and d_j = 0 "exact step zero". For a held column the exact step is d_j < 0. So "row r alone fixes the step on k at -x_k" is false there. [M, `tie`] Two heaters behind two held flows, outlets 1 and 5 mol/s: alpha_max = 0.1, and (d) lands both on 0; the point x + alpha d' has 4.4.
  The merit test judges that trial, so no wrong answer follows, but the step is not the one the text states.
- The patch writes the raw d as `blocked_direction`; today `_blocked_direction` sets Z* to +0.0, and `_exact_blockers` depends on it (W3 rulings 24.4). A raw d can turn off the vanishing-slot restart.

**Descent.** [D] The slope of the merit along d' is -2 phi - sum_B (d phi / d x_i) d_i. It is not always negative. F = (a + 1, 10 a + b + 1) at (0, 0), a >= 0: d' = (0, 9), slope +9; no trial passes, the end is `BOUND_BLOCKED` at the same x [M, `ascent`].
**"When no state exists the merit cannot fall": wrong.** F = (a + 1, exp(b) - 1) from (0, 3): today blocked at b = 3; with the rule five held steps, blocked at b = 0.005 [M, `nothing`]. The *attempt's* end is then not today's, and the contract reads its restarts at another x. The *run* reports today's result
only because of 4.1 step 6. That suffices for I1, but the reason in 4.2 is not the right one.
**A lost restart.** [R] A held step whose trials all meet a phase wall ends `BOUND_BLOCKED`, not `LINE_SEARCH_FAILED`, so `_proposal`'s `phase_wall(stall)` is not asked. Cause 3's own run is saved by that restart (there after a step that was not held) [M]. No wrong end; the note should say that it is meant.

## 2. Termination

[D] An accepted step has phi_new <= (1 - 2 c alpha) phi, so within an attempt no state returns and hold, release, hold cannot cycle. Below alpha of about 5e-13 the factor rounds to 1; then the budget (50) and the stagnation rule (5) end it. A held step that is not accepted ends the attempt. Attempts: at most 5, a used signature once,
the recurrence of Amendment 11 only below the same budget and with progress [R, `decide`, `_recurrence`]. One last start and one empty start per run: at most two more solves. The routing rule of 4.4 only removes restarts.
Condition: a flash has no such budget. `_fallbacks` did not end in 40 s in the decisions file's option B; the new starts bring new states to the flash. Not met in any run here.

## 3. No wrong answer

[R] Convergence is tested at the next iterate by 5.2 whatever the step was; closure and certificate are unchanged. A phase cannot be lost this way: routed rows read the phase amounts of a solved equilibrium, and the set is judged by tm.
**What can be accepted:** [D] with f = 0 held and its row open by r <= tau, the true flow is r times the gain of the loop, 1/purge for a trace made in a loop. [M, `purge`] tau = 1e-9 mol/s (the v2 tolerance), purge 1e-3: accepted with the trace exactly 0, true 9.1e-7 mol/s. tau = 4e-7 (X27), purge 1e-2: 0 against 3.8e-5.
Today both end blocked. The certificate repeats the same row tolerance and a unit balance at 3.1e-8 [R], so it passes. The class is not new (any start with a zero flow can do it), but a full Newton step usually ends far below tau and a held one ends anywhere below it. Shown on three variables, not on a v2 flowsheet.

## 4. The no-op claim

[R] Order of 4.1 against `repropagated`, `run_v2_compiled`, `_Later.tried`:
- First solve converged: `result.outcome not in RETRY`, `None` before any new branch. Second or third start converged: returned before the new ones.
- New third start: reached only after `found is None` with a discarded tear and no `std.cstr`. Today that run reports its first failure.
- Refused first solve: today the exception leaves `run_v2_compiled`. No run that converges passes there.
- No tear and no `std.cstr`: today `None`. New: the last start, only after a first solve that is `BOUND_BLOCKED`. Step 4 must keep its test on a discarded tear when the guard at the top goes.
- The flag is off in today's starts; no module of `COMPILER_MODULES` is edited.

No counterexample. "Else it reports the same first result" holds for the exception types that `tried` catches, as for the second start today. I did not rerun the 208 runs, F0 or the suites.

## 5. Cause 3

[R] `_closed`: zero-flow agreement (it can only restart), then `_inadmissible` (each point's stability and the sign of its amounts), then the routing. So the set is judged first and unchanged.
[D] *Held set smaller than the flash's:* the flash adds a phase at tm < -1e-8, and the closure applies the same test to the same feed, so it refuses. *Held set larger:* its equilibrium is solved with all phases; an amount below 0 is refused, and with both above 0 that state is the exact one and the flash's is the one within tolerance. So the rule keeps the better
answer. *One phase against the other one* (one component, or near an azeotrope, at given T and P): both pass within 1e-8 and the whole stream changes port. This is the phase test's own tolerance; not run.
[M, `held_phase.py`] At 35554.664 and 35554.6637 W: accepted with {FLUID, FLUID.2}, vapour 4.31e-8 and 3.03e-8 mol/s, as the note says. But the closure's report of that set has **tm None, not -9.58e-9** (that is the flash's one-phase answer), no near-threshold flag at the point or the routing, and no failed check.
`UNVERIFIED` comes from the rank screen (`ILL_CONDITIONED`) alone. So nothing tells the user that the flash finds another set; a better conditioned flowsheet would be `VERIFIED` without a word.

## 6. The 125 rough starts

Own method [D]: at a steady state the CO row gives the conversion as a function of the CO inlet s, the other inlets follow in closed form, and one explicit function of s is left (80 000 points, bisected). Its roots agree with all 275 converged solves to 2e-4. All 400 starts [M, `rough_roots.py`, `rough_leave.py`]:

| Question | Count |
| --- | --- |
| Failed, with one steady state only | 125 of 125; its CO inlet is 2.2 to 100 times the feed's |
| The same against the *start* (which has 1 to 3 feeds of CO) | 1.6 to 69 times; below 2 in 3 cases |
| Steady state below 1.5 feeds | 75, all converge |
| The same solve **without lower bounds** | 44 of the 125 converge, all to that state, no flow negative (over all 400: 266, against 275 with the rule) |
| A method that only lowers the merit and keeps every bound (least squares in the bounds), from the failed end | 23 of the 125 converge |
| Either of the two | **61 of 125** |
| That method ends at a least point of the merit inside the bounds | 94; the other 8 undecided |

So the far steady state is right and Newton's stall is right for most. "A method that only lowers the merit cannot leave it" is wrong for 23, and "not a fault of the bound" is not shown for 61. The six traced cases do not stand for all. This does not speak against the rule: 275 remains its result, and `least` was compared (283).

## 7. Another steady state than the hint's

[D] A loop that returns a part of one outlet of a flash, or of an equilibrium unit, to its inlet has the states of that unit on the feed alone (the returned part cancels in the balances; for a flash the recycled phase only gets another weight). For one such unit at given duty and pressure the state is unique. So cause 1's cases are safe.
Several states need a rate law: `std.cstr` has the empty start today; `std.pfr` gets it new.
[M, `two_states.py`] Adiabatic `std.pfr`, half returned, k 3, E_a 60 kJ/mol, feed 500 K: three steady states, 527, 699 and 811 K, reached by different hints. The empty start, run alone: in 4 flowsheets of other recycle parts (0.5, 0.35, 0.2, 0.1) it does not open (`R#node.1: outside the T box`), at 0.05 and 0.01 it is blocked. So for a
`std.pfr` in a loop it cost a solve and gave nothing, and I have no case of another state by the *new* start. Today's second start already changes the state: hint 600 K ends at 527 K, hint 640 K at 811 K. Not covered: two units in one loop, heat given from one unit to another.
**What the user sees:** the notice `steady_state_not_unique_checked` when a unit has a rate law, else nothing; no output says that the hint was dropped (the attempt record does, no bundle member).

## Gates that pass although the rule is wrong

- **WO3's acceptance passes with the merit test switched off for held steps** [M, `mutants.py`]: same alphas in the three steep cases, 400 of 400, BND-02, the stoichiometric reactor `VERIFIED`, H2O 0.9 failed. No case has a held step that the test must refuse. `ascent` has one: it must end blocked at merit 1; the wrong rule goes to 50.5.
- **G1 and G2** run with the flag off or behind a failure. They prove I1 and say nothing about the rule. G2 lists the runs that newly converge but asks no independent answer for them.
- **BND-02** has d = 0 outside B, so it never takes a held step. **H2O 0.9** passes by 4.1 step 6 whatever the rule does.
- **275 of 400** is a count: the same number with other starts converged would pass. Hold the list of seeds.
- **WO4's numbers** do not ask that the result says the flash disagreed.

## Before WO3 and WO4

1. K03 (f): say that alpha_max = 0 after the hold is `BOUND_BLOCKED`; say whether (c) and (d) apply in a held step (their premise fails there); `blocked_direction` is that of `_blocked_direction`, not the raw d.
2. 4.2: replace "when no state exists the merit cannot fall" by the true reason (4.1 step 6), and name the lost stall restart.
3. WO3: add `ascent` to the acceptance, and the seed list. G2: each newly converged run against an independent answer.
4. 4.4 and WO4: correct the tm sentence; tell the user that the flash's disagreement is not reported. 4.2 and the user's text: a trace in a nearly closed loop (claim 3).
5. Section 7: 64, not 125, without evidence against "not a fault of the bound".

**Count.** 49 of about 75 factual statements of the note checked: 45 hold (some under the conditions above), 4 do not ("cannot fall", the tm, "cannot leave it", "not a fault of the bound"). Undecided or not looked at: the ledger of 208 runs, F4 and F5, the hot recycle, the splits 0.2 and 0.8, the 36 tank runs, the gate times.

# Revision 2 (X28F-DC2)

Object: b3ba7d1f7, only the [R2] text of 4.2 step 6, 4.4 and section 8. Brief: `docs/briefs/X28F-DC2.md`. Scripts: `check/last_loops.py`, `last_mutants.py`, `last_round.py`, `left_phase.py`, `enthalpy.py`, `near_critical.py`, `one_phase.py`, `trace_today.py`.

| Point | Verdict |
| --- | --- |
| 1 rule (g) | **Confirmed under added assumptions:** it bounds the state it judges, not the next one, and on the v2 route no temperature. It refuses no right state for ever |
| 2 the zeros | **Confirmed** for a flow that the last step held at 0. Counted whatever the last step was: 22 of 98 refused states of one form are still wrong one step later, and 1 state of another form landed on 0 by a cut step |
| 3 `VERIFIED` with `near_threshold` | **Confirmed**, except where the flash's tm is rounding (about -4e-16) near a critical point; "the exact answer" is too strong |
| 4 WO3's acceptance | Four wrong versions of (g) pass it |
| 5 today | A trace in a `VERIFIED` result is off by up to 7.4e-7 mol/s, or by up to 8 % of itself |

**1. The bound** [D]. Let e = x* - x for a root x* inside the bounds, and measure each entry in its tau_j. With omega the size of J(x)^-1 (J(y) - J(x)) per unit of y - x: |e - d| <= omega |e|^2 / 2. For j outside B, |e_j| <= 1 + omega |e|^2 / 2. For j in B, e_j >= 0 > d_j, so
|e_j| <= omega |e|^2 / 2 as well. Hence **|e_j| <= 2 tau_j for every j, if a root lies within 1/omega**. This also shows why (g) may leave d_B out. Assumptions the note does not state: J not singular; a root in the bounds that near (else there may be none, and x is only a state within the row tolerance); every variable judged.
- *Singular J:* the attempt ends `LINEAR_SOLVE_FAILED`, so nothing is accepted. *Badly conditioned:* the solve's error is relative to d, which is small here; the rounding of the rows is not seen by any rule.
- *Near a fold* [D]: at a double root the step is at least half the error, so the factor 2 is reached and not passed. Just past a fold (no root) the step is at least the square root of the miss.
- *For ever or in a cycle:* no. Each step lowers the merit. After a refusal with B empty the next state closes by 5.2. A right state could only be lost where rounding leaves no trial that lowers the merit: not met in 1800 loops of up to 1e7 mol/s [M, `last_round.py`]. Flows that are 0 pass: the reactors (6 states), and
  a drum whose liquid left at 340 to 400 kW, with every state after the first held step judged (4 of 4) [M, `left_phase.py`].
- **"Every variable is judged" is wrong on the v2 route** [R, M]. A stream there carries n, h and P; h is a `specific_enthalpy`, which `KIND_TOLERANCE` does not have. So no stream temperature is judged. In the judged reactor states the entry left out is at most 1e-7 J/kg [M, `enthalpy.py`]: no wrong answer found, but the text promises more.

**2. Own loops** [M, `last_loops.py`; 2000 draws a form, answers in 60 digits; my own (g) from the text gives the counts of `last.py` in all]. The author's 177, 177, 326 to 0 repeat exactly.

| Form | Wrong after a held last step, without (g) | With (g) | Wrong after a refusal | Wrong after a full step, no refusal (today's fault) |
| --- | --- | --- | --- | --- |
| `nested`, two loops in each other | 202 | 0 | 0 | 98 |
| `pair`, two traces, two temperatures | 147 | 0 | 0 | 17 |
| `heat`, the trace heats or cools its source | 0 | 0 | 0 | 963; 1 more after a step cut at the bound, its flow at 0, 46 tolerances off |
| `sink`, a unit takes the trace up (Langmuir) | 98 | 0 | **22**, worst 2.7e-4 mol/s | 343 |

The 22: (g) refuses the 0, the next step is full and not held, and its state closes by 5.2 alone, still far off because the uptake is not linear. If the state after a refusal is judged as well, 0 of the 22 stay, for 32 more judgements that refuse (`after` in the script).

**3. Which set is right** [D]. The routed points (flash, decanter) are at given h and P. There the amounts of one component, or of an azeotrope, are fixed by h, so the case I feared in claim 5 above cannot occur. [M, `one_phase.py`] One component, 14 duties around both ends of the two-phase range: today's route and the last start agree with the
drum on the feed alone. At 1e-6 mol/s of VC in 10 of EDC, a vapour of 3e-8 to 1e-6 mol/s ends `ACTIVE_SET_CYCLING` today and with the rule: not repaired, and not in section 7. [M, `near_critical.py`] A liquid pair with a known split near its critical point, 114 comparisons where the three conditions hold: the held set is nearer in 109. The flash is nearer in 5,
all at tm of -2e-16 to -4e-16: for a true second phase of 1e-8 mol/s the held set gives 1.4e-7 and 1.8e-6 off. The held set is as exact as its own solve, and near a critical point that solve is not exact: 2e-3 mol/s off at worst. Smallest correction: ask tm below -1e-12, not below 0. The ruling stands: same flag, same meaning of D2.4 [R], and the flash's answer can be off by 5 of 10 mol/s in the same band.

**4. Wrong (g) that pass WO3's small cases** [M, `last_mutants.py`; the v2 reactor and X27's seeds not run with them]: judging flows only; the Jacobian from before the held step (what the note rejects in ADR 0018); judging B too; not judging a second time in one solve. Tolerances times 3 or 10 fail. To add: a case where only a temperature is off, and `sink` with its expected count.

**5. Today, public route** [M, `trace_today.py`; no patch]. `std.cstr` with its outlet returned but for the purge, a trace reactant, hand balance (runs that end in two steps or more agree to 2e-11; one rate and hint, whose first step was cut, 3e-9 and 3.1e-8). Purge 1e-3: up to 6.6e-8 mol/s, or 8 % of a trace of 6e-7. Purge 1e-4: up to 7.4e-7 (0.5 %). 44 of 108 runs whose main flow starts too low are off by more than 3.1e-8, and 2 of 100 random ones.
All are `VERIFIED`; these 46 all came from the second start and one full step. The limit is about 1e-9 mol/s over the purge for each open row [D]: 1e-6 and 1e-5. Nothing in the certificate says so. Where no row is nonlinear in the trace the answer is exact.

**Before the user is asked.** WO4: ready, with "exact" corrected and the limit on tm. WO3: not as it stands. (a) 4.2 and (g) must say that a refused state's successor is not judged, or judge it; (b) "every variable" and "bounds the error itself" need the conditions above, and the temperature must be named as not judged on the v2 route; (c) the two added tests. No redesign.

**Count.** About 28 of about 40 statements marked [R2] in 4.2, 4.4, 8 and WO3 checked: 24 hold, 4 do not as written ("every variable", "bounds the error itself", "the exact answer", the four kinds "in `KIND_TOLERANCE`", which has a fifth). Not looked at: X27's 400 steps and seeds (its directory was not opened), 34 of the 64 reactor runs, the certificate code.
