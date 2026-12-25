# F7 rulings, round 3 (LINE08-D08-F7-R3): what the step loop and the drum need before WO7a, WO7b and TX

Design lane, 2026-12-25, at 43116f197. Stands beside `docs/design/F7-refresh.md` ("the note") and changes it where section 8 says so.
Register: R-1260 to R-1267. Scope: `src/openflowsheet/dynamic/`, `application/v2_dynamic*.py`, the drum's rows. Out of scope: the integrator of order 1 to 5 (TX), dormant volumes and check valves (X26), every steady route. **Unchanged by all of it:** no steady
document, `model_version`, digest or solve moves; `phase/contract.py` and `material/` are not edited.

"Measured" below means: run by this order in a scratch copy, one core. "Trial" is a trial change there, never in `src/`.

| Item | Ruling | Work |
| --- | --- | --- |
| 1 | An input on a linear segment with one end at 0 is never nearer to 0 than 1e-10 of its other end | WO6d |
| 2 | The route writes the drum's outlet rows and its level, from the phases' routing | WO6e |
| 3 | R-1210 stands. Limit for every function: 12 + ceil(log2(h/tau_loc)) solves. R-1221 stays, with another reason | note, WO6d |
| 4 | The reversal is located; one code for the drift and the jump | WO6d |
| 5 | Cause found: at a located appearance neither set passes the contract. A group of appearances only runs no contract | WO6d |
| 6 | The cause is not in `point_solve.py` but in the corrector: a Newton iterate passes the boundary. Halve the update | WO6d |

## 1. A flow that ramps to or from exactly 0 (R-1260)
**Facts.** At a flow of exactly 0 the feed's row `M n (h - h_spec)` fixes nothing. The label row that replaces it belongs to the form
`present`, and the step to the breakpoint is solved in the form of its start. From 0 it is the reverse, and the feed's point is open at the
set of a point without material. The brief's "a valve that closes gradually does not run" does **not** hold for the drum's own valve: a linear
ramp of `vapor_opening` 0.5 to 0, and one to 0 and back, run at the head commit (measured, 12 steps, 12 solves), because
the drum's outlet enthalpy is not multiplied by the flow. What fails is a flow into rows that are: a feed, and any unit downstream that has a zero-flow form.

**Decision.** In `TimeInput.value`, on a `piecewise_linear` segment of which exactly one end value is 0, with v the other end's value and s in
[0, 1] the distance from the zero end over the segment's length, the value is `v * max(s, 1e-10)`. Constant pieces (before the first and after
the last breakpoint, and a segment with 0 at both ends) stay exactly 0. The number is `c_loc_algebraic` of `F7-dynamic-v1`.
**Why.** The flow passes through 0 at an instant, and the loop knows an instant it finds to a relative 1e-10 only. The rule moves this one by 1e-10 of the segment's length, and changes the input by at most 1e-10 of its range at any time. The
step to the breakpoint then has a regular row. At the breakpoint the flow jumps from 1e-10 v to 0 (or the reverse), and jumps to and from 0 work. The value depends on
the document alone, not on h, so a resumed run is bit-equal. `steady_at_t0` is not touched: every breakpoint lies after t0, so the first piece is constant.

**Measured with the trial** (`tests/f7/drum_runs.py`, 0.2 m3, h = 1 s), one solve per step in every case, no bisection:

| Feed, mol/s | Today | Trial |
| --- | --- | --- |
| 100 to 0 over 1 to 5 s, then 0 | `time_step_refused(singular)` | t = 12 s, 12 steps, 12 solves; the form changes at 5 s |
| 0 to 50 over 1 to 5 s, liquid | `time_step_refused(domain)` | t = 12 s, 12 steps, 12 solves; the form changes at 1 s |
| the same, steam at 500 K | runs, the form found by bisection | t = 8 s, 8 steps, 8 solves |
| 100 to 0 at 5 s, to 60 at 7 s | not run | t = 12 s, 12 steps, 12 solves; no form change |
**Rejected.** (a) Solve the step with the forms and sets of its end (the engineer's proposal): right, but a trial inside that step, for an event,
needs the forms of its start, so each trial would choose its forms; much more code for the same result. (b) Give a null row and a null column a zero step in the corrector: a
point at zero material may refuse, and a downstream amount reaches 0 only to rounding. (c) A table of kinds for which the rule holds: a duty of 1e-10 of its other end changes nothing.

**Not covered, and why it can wait.** A flow that starts from 0 through the *state*: a liquid that appears in a `valve_void` drum whose liquid outlet feeds
a unit with a point (a heater). Its form is bisected, and its point is open at the first candidate's set. No case of TX's registration has a unit behind the
drum. Default: WO6d writes this case as a test (drum, heater, sink) and records what it does; if it ends typed, it is TX's to repair. It was not run here.
**Also.** A point without material changes its "set" in the event record (`phase_set:LIQUID>VAPOR` of `feed#feed` at 10 s, first case). That is no fact of the run. `GroupRecord.changes` leaves out a
`phase_set` change of a point that is `opened_dormant` after the group.

## 2. Who writes the outlet rows (R-1261)

**Decision: the route.** A unit reads a phase by a slot, and which phase has the slot is known at an opening only. The steady flash has the
same problem and the same answer (`V2Problem._routed`, ADR 0065 D9): the unit declares the rows with their ids, kinds and nominals, and the route writes
value and derivatives per opening. The drum's rows are those of `tests/f7/drum_problem.py`, with one change: the phases go to the outlets by the unit's `phase_routing`, as in `std.flash`.

**The declaration.** `std.flash.dynamic` keeps `phase_routing` of `std.flash`, for the point `contents`. The manifest gains one optional member, absent in every steady manifest (so their bytes stay):

```
separated_contents: {point: contents, volume: <parameter>, dp_nominal: <parameter>, pressure: x[p], level: {column: x[level], row: level_state},
  outlets: {vapor: {law: vapor_outlet, capacity: vapor_capacity, opening: vapor_opening, flow: x[flow_vapor], flow_row: flow_vapor, enthalpy_row: h_vapor}, liquid: {...}}}
```

The amount rows are the compiler's `route_<port>_<k>` rows (`RoutedPoint.ports`), as in the steady flash. In the unit's own contributions the listed rows are declared with the
value `column - 0`, so that ids, kinds and nominals exist.

**The rows.** R_q: the phases that the held assignment sends to outlet q; S, H, V_q, N_i: their amount, enthalpy, volume and component amounts, summed in
routing order from +0.0; M_i the molar masses; u the opening, from its parameter or its signal's column.

| Row | R_q not empty | valve shut | R_q empty |
| --- | --- | --- | --- |
| `level_state` | level - V_liquid / V | same | level |
| `flow_q` | F - u c f; f = (P - P_q)/dp, V_q/V times that, or 1 | F | F |
| `route_q[i]` | n_i - F N_i / S | n_i | n_i |
| `h_q` | h_q - H / (sum of N_i M_i) | same | h_q - h_inlet |

*Shut* means: the opening is a parameter equal to 0.0, or a signal whose controller is held at a limit of 0.0. A row with one entry is then solved exactly (R-1193), so a closed valve's
flow is +0.0. This closes F7-WO6b-D; the test that allows rounding goes back to exact 0.

**Which phase leaves where.** The assignment is part of the signature: it is taken from `problem.phase_routing(<drum>, x)` at each (re-)initialisation and at each new opening of the point, held in between, and
watched by the existing `phase_routing` function. The constant 3e-4 m3/mol of the test goes. One phase alone is sent by the same rule (family, character, density) as in the steady flash.
**Where.** New `application/v2_separation.py`, one class with `rows(x) -> {row index: (value, entries)}` and `pattern()`; `TimedProblem.residual`, `jacobian` and `pattern` take its rows in the
place of the declared ones. `v2_compiled_run.py` (2757 lines) is not edited. One evaluation of the point per call serves all rows.
**Rejected.** Per-phase component amounts as outputs a unit may read: on a one-family method the unit still cannot tell the phases apart, and an absent slot has no value. A rule in the compiler: which rows are there would depend on the opening.

## 3. Event location (R-1262, R-1263)

**R-1210 stands.** After a refused one-sided trial a retry at ten times the margin leaves a tenth of the slot, a midpoint half of it: 20 solves in place of 36.

**A limit on solves.** What a location must give is an instant within tau_loc at a solved state. The number of solves is its cost, and the 12 came from one cubic vessel. The method bounds itself: 12 secant trials, then bisection.
**Ruled:** for *every* function a location takes at most `12 + ceil(log2(h / tau_loc))` solves, the full step counted (h = 10 s at t = 300 s: 41). `max_solves` = 60 stays the stop. Every count reported so far is within it: 13 under
`valve_void`, 10 to 19 and 27 to 28 in 1 to 2 m3 of water, 31 for C = 1, 40 of 46. **WO6a's miss against 12 stays recorded as a miss.** The new limit judges later work orders. Counts stay in
`GroupRecord.solves`. If locations take more than 20 % of a TX case's solves, their number is looked at again, as a matter of speed.
**R-1221 stands, with another reason.** The register gives F7-WO6c-B as the reason. That finding falls (section 6): the kernel answers one phase to within 1e-9 of the latent heat on both sides of saturation, at ten pressures from 4 to 25 bar
(measured). What is left is that 1e-3 of a step can be less than the extrapolation's own error in a large volume. The search costs at most four flashes per phase that leaves. WO6d tries it with the first distance alone after the repair of section 6; if both flooding cases of WO6b pass, the search is taken out.

## 4. `outlet_flow_reversal` (R-1264)

**Decision: locate it, and one code for both cases.** The corrector already gives a signed flow on both sides of 0: the outlet amount over its scale, less what `Solved.held_back` says its row still asks for. That is continuous, so the
existing `two_sided` finds its zero; no new kind of watch function, band or memory.

- *Drift.* In `StepSearch.step`, after the events: a trial without a hit whose `held_back` has a column of more than 1e-6 is located on that signed flow, from its value at the opening, with tau_loc of an algebraic function. The step to the inadmissible
  end is accepted like any other (rows, ledger, trajectory), then the run ends `outlet_flow_reversal(unit, port)`. At that end the held-back part is the slope times tau_loc, far below 1e-6. A column that is not an outlet's keeps `time_step_refused(below_bound)`. With a hit in the
  same step nothing changes: the event comes first.
- *Jump.* When the re-initialisation ends `BOUND_BLOCKED` the second time, take one Newton direction of the held operator at the state it returns (`corrector._update`). If a column on its bound with a negative direction is an outlet amount, the code
  is `outlet_flow_reversal(unit, port)`; else `reinitialisation_failed(BOUND_BLOCKED)` as today. The step to the event is already accepted, so the run ends at the event itself.

**Why locate.** Today the run ends up to one step early. At h = 10 s that is a small loss, but TX's steps grow to minutes. **Why one code:** the cause and the remedy (a check valve, X26) are the same for the user.
**Rejected.** Refuse such a trial and halve: 30 accepted steps instead of about 10 solves.
**Measured with the trial.** Drum of 0.5 m3, duty from its steady value to -2 MW at 5 s: ends at 16.6217 s (h = 4 s, 9 solves) and 15.8075 s (h = 1 s, 7 solves) with P equal to the back pressure of 5 bar within 1e-8 Pa and the flow 0. Back pressure from 5 to 20 bar at 5 s: the
direction at the returned state names `V@mixed~n[H2O]`, an outlet amount, and no other column.

## 5. `ACTIVE_SET_CYCLING` when vapour comes back in a flooded water drum (R-1265)

**Cause, found on the shortest case** (`drum(0.5, [feed([5], [100, 200])], 400)`, h = 10 s, ends at 218.8286 s; reproduced). The hit is the tracked function `+VAPOR` after 28 solves, *from its band*: iota = -1.003e-8, just past
the band of 1e-8, and the contents' enthalpy is 1.2e-9 of the latent heat above saturation. Then, in the contract:

1. Attempt 0 has the prescribed set LIQUID. It converges in 0 iterations: the step's end already satisfies every row. The closure's stability test refuses it (`tm_min` = -1.003e-8, its floor is 1e-9): `inadmissible`.
2. Attempt 1 has VAPOR+LIQUID. In a rigid volume full of liquid the vapour that belongs to this state is 8e-14 of the contents, since vapour takes over 100 times the liquid's volume. That is below the least phase fraction, 1e-12. The
   vapour is removed, LIQUID has been visited, and the solve ends `ACTIVE_SET_CYCLING`.

So at this instant no set passes both tests. Whether a run meets this depends on whether the vapour amount falls below or above 1e-12, hence "in some runs". It is not a defect of the contract, which was asked a question without an answer.

**Decision.** A group that holds only phases that appear changes nothing at the instant itself: the step's end state solves every row in the old set, and the note already says that only that set can be solved there. So such a group runs **no**
held solve. In `Regroup._group`: if no declared event and no breakpoint is in the group, and every hit is a located `phase_set` hit whose name does not start with `-`, then the state is kept (one row of order 0, `attempts = 0`), the
controllers' readings are taken, the points are marked `unproven`, the functions that fired are not read as firing again (from the band they are still past it: without this the first trial cycled as before), and the new set opens as today: `_opened_past` for a kernel's set, `_seeded` for a tracked slot. The first step in the new set is the judge, as before: a slot that it does not bear is taken back.
A function that fires at an opening (`_again`, length 0) and every mixed group keep the held solve.
**Consequence for R-1213.** An event from the band is then seeded like any other; no held solve finds the set first, so no third phase arises. The check "held differs from before" stays for the mixed groups.
**Rejected.** A wider stability floor in the contract, or a smaller least phase fraction: both are shared with every steady solve. A narrower band of iota: it only moves the gap.
**Not covered.** A breakpoint or a declared event at the very instant of such an appearance still runs the contract and can still end so, typed.
**Measured with the trial.** The shortest case runs to its end at 400 s; vapour comes back at 218.829, 296.966 and 375.117 s and leaves at 268.401 and 346.550 s, 26 to 30 solves each. `tests/f7/test_vessel_events.py` then fails where it asserts `attempts == 1` (now 0); WO6d changes that number. Its later assertions were not reached.

## 6. The phase that appears early on `composed.iapws95-v1` (R-1266)

**F7-WO6c-B names the wrong place.** Measured on WO6c's two vessels: of 84 one-phase temperature solves that gave up (`not converged in 100 iterations`), **none** was on the stable side; the nearest is 4.3e-8 of the latent heat *past* saturation. The kernel
and an opened point both answer one phase at 1e-9 of the latent heat before saturation, at ten pressures from 4 to 25 bar, on both sides. So the solve in `material/point_solve.py` is right to give up.

**Cause.** The corrector takes full Newton updates. Near saturation an *iterate* of the step passes the boundary although the step's solution does not. A method that answers stable states only refuses the iterate, the trial counts as refused, and the bisection
on "the step can be solved" ends too early, 5.09e-6 of the latent heat in the steam case.
**Decision.** In `Corrector._solve`: when the evaluation at an iterate raises `DomainError` or `FlashError`, and not `SetChangedError`, the iterate becomes the middle between itself and the last iterate that evaluated, at most 8 times in one solve; a halving
does not count as an iteration. Only a whole update can converge, as now, so what is accepted does not change. The refusal's reason stays `domain`.

**Measured with the trial, sections 5 and 6 together.**

| Run | Appears at, distance from saturation over the latent heat | Solves of it | Whole run |
| --- | --- | --- | --- |
| steam condenses | 0.0851388 s, 5.1e-6, now 0.0852158 s, 4.5e-10 | 38, now 36 | 8.5 s, now 66 s |
| water boils | 0.0311323 s, 7.2e-7, now 0.0311344 s, 7.8e-10 | 40, now 36 | 7.4 s, now 48 s |
| section 5's case | 218.8286 s, now 218.8393 s | 28, now 30 | 112 s and 492 solves, now 195 s and 291 |

With section 6 alone the second run ends `ACTIVE_SET_CYCLING`: the exact place is where no set passes both tests. **So section 5 goes in first.** The events that leave are as before.

**The price** is a refused trial near the boundary: up to 8 more evaluations, each a temperature solve that gives up after 100 iterations, and twice, since a second guess is tried. WO6d therefore (a) tries no second guess after a solve that used all its halvings, and (b) counts property
evaluations. If the steam run still needs more than three times today's, the limit becomes 4, provided both events stay within 1e-7. `MAX_ITERATIONS` of the shared solve is not touched: it could move steady refusals.
**Rejected.** A documented band of 5e-6: it hides an error of the loop, and it differs per run. A start of each trial from the nearest valid trial alone: it helps near the boundary only.

## 7. The short ones (R-1267)

- **`tau_t`** (F7-WO6b-C). A-11 gives it the default tau_i, so it must be optional. A manifest parameter gains one optional member `default_from: <parameter id>` (same kind, same unit's); an absent parameter takes that one's value at admission. No steady manifest has it. WO6e.
- **A closed valve's 2.5e-27 mol/s** (F7-WO6b-D): closed by section 2, exact 0. Until then the test's allowance stands.
- **The point's id** (F7-WO5-A). The rule (volume ids and point ids are disjoint) stays; the note says `contents` for the point and `cv` for the volume.
- **An event's `value` from an output of another kind** (F7-WO5b-A): refused `quantity_kind_mismatch` at the bind. The output's kind must be the target's: a specification's own, a parameter's or an `assign` target's from its manifest or state declaration. Bare numbers stay in the target's kind. WO6e.
- **C = 1 in the tables of 3.2:** one-phase set past an appearance: with a face it evaluates, but has no tracked trial phase, so the stability test's yes/no answer is bisected; without a face it refuses, and "the step can be solved" is bisected.
- **The cooled cubic vessel** (F7-WO6b-E): no work before E-F7-8, which runs no transient. It goes to TX's list as a matter of speed, with a profile of one refused trial as the first step.

## 8. Edits of the note made with this file

`F7-refresh.md`: 3.2 (boundary table at C = 1, refused iterates, the one-sided retry, the limit, appearances, reversal), 3.7 (point `contents`, who writes the rows, reverse flow), 4 (6d, 6e, 7a, 7b), 6 (Q-8 closed).

## 9. Proposed Amendment 2 of ADR 0066 (needs a card)

> **Amendment 2 (Proposed 2026-12-25): the step loop as built.** Design: `docs/design/F7-rulings-R3.md`.
>
> **B-1 (A-4). Linear inputs near 0.** On a `piecewise_linear` segment with exactly one end value 0, the input's value is the other end's value times max(s, 1e-10), s the distance from the zero end over the segment's length. It is exactly 0
> only on constant pieces.
>
> **B-2 (A-2). Which openings run the contract.** "Every (re-)initialisation runs the attempt contract" gains one exception: a group of events that holds only phases that appear keeps the state at which the step ended, which satisfies every row
> in the set before, and opens the new set from it. The stability test at the end of the first step in the new set judges it.
>
> **B-3 (A-3; ADR 0065 D9). Routed contents.** The route writes the rows of a dynamic unit that separates the phases of a volume (outlet flows, amounts, enthalpies, level) at each opening, by the unit's `phase_routing`, as it writes the
> steady flash's routed rows. The manifest gains the optional member `separated_contents`, and a manifest parameter the optional member `default_from`. A manifest without them keeps its bytes.

Sections 3, 4, 6 and the rest of 7 are notes, no decisions of the ADR. By the campaign's rule work goes on with the amendment as Proposed; nothing of it merges into `main` before the signed card.
**If a clause is refused:** B-1: section 1 (a). B-2: the cycling stays a typed end. B-3: no drum with more than one component.

## 10. The plan

**Order: WO6d, WO6e, then WO7a, WO7b; WO7a may run beside WO6d** (no file in common). WO7b waits for WO6e only because both move the surface pins.

| Order | Work, in this order, one commit each | Acceptance (each test fails without its change) | Size |
| --- | --- | --- | --- |
| **WO6d**, Opus | (1) `dynamic/inputs.py`: section 1; the record of a point without material | the four feeds of section 1 with 12, 12, 8, 12 solves (no bisection); `test_a_ramp_to_or_from_no_flow_ends_typed` replaced; the value at s = 0, 1e-11, 0.5, 1 | 15 lines |
| | (2) `dynamic/regroup.py`: section 5 | the shortest case passes 218.83 s; with the three long ones (160, 170, 200 mol/s) no `ACTIVE_SET_CYCLING`; the cubic drum's two instants unchanged to 1e-9 s; mutation: held solve back, the shortest case fails | 35 lines |
| | (3) `dynamic/corrector.py`: section 6 | both events that appear in `test_composed_events.py` within 1e-8 of the latent heat (1e-5 today); evaluations at most three times today's, or the rule of section 6; the AB rules' tests unchanged | 20 lines |
| | (4) `search.py`, `stepper.py`, `regroup.py`: section 4 | cooled drum: last state has the outlet flow within 1e-6 of a scale of 0, and its instant changes at first order in h; jump of the back pressure: the same code, at the jump's instant | 50 lines |
| | (5) R-1221 with one distance; the case drum, heater, sink of section 1 as a test of what it does | both flooding cases of WO6b; the counts of all events against 12 + ceil(log2(h/tau_loc)) | tests |
| | | F0; no pin moves; health at 9.0 | **200k** |
| **WO6e**, Opus | (1) manifest members `separated_contents`, `default_from` and their checks; (2) `application/v2_separation.py`, `TimedProblem`; (3) `drum_units.py` declares them, `drum_problem.py` is deleted; (4) the event value's kind | C = 1: rows and Jacobian equal to today's compiled ones bit for bit; C = 5: 11.35218 and 62.15253 s (order 1), 11.15192 and 62.24489 s (order 2); level loop at 1800 s: 9.81284 bar, 0.679875, 0.493377; a closed valve's flow is +0.0; Jacobian against differences <= 1e-6; steady manifests and `model_version` byte-equal | 350 lines; **250k** |
| **WO7a**, Sonnet | as in the note: run-kind and route registries, `job` and `validation-report` schemas, catalogue | 8 kinds listed; `transient` is `declared`; each declared kind refused `run_kind_unavailable` at `submit_run`'s registry function and at `validate` | 110k |
| **WO7b**, Opus | `runs/{registry,submit}.py`, operation `run`, the resume member, Amendment 11 of ADR 0019 | E-F7-8 on 10 revisions, stored `optimize` requests keep their SHA | 180k |

**What E-F7-8 still needs:** WO7a and WO7b, nothing of the dynamics. It compares `submit_run(simulation)` with `solve` and refuses declared kinds.
Neither exposes a dynamic unit or a scenario. WO8 (trajectory, checkpoint) needs WO6d first: it stores the memory and the inputs' segments that WO6d touches.
**What TX receives.** The loop with sections 1 to 6; the unit `std.flash.dynamic` with its rows from the route, to move from `tests/f7/drum_units.py` to `std/`; `std.pid.dynamic` with its default; the case "a dormant unit downstream" with its recorded behaviour; the
speed of refused trials (cubic vessel cooled without feed; more than 7 minutes without a step); the limit of section 3 as a logged number per case.

## 11. Open questions, with defaults

| Question | Needs | Default |
| --- | --- | --- |
| Amendment 2, B-1 to B-3 | the user, one card | build on it as Proposed |
| How many halvings of a refused update (section 6) | a fact: evaluations counted in WO6d | 8 |
| Whether R-1221's search is still needed | a fact: WO6d (5) | keep |
| A unit with a point behind a drum outlet that starts from 0 | a fact: WO6d (5); then a design question for TX | typed end |

## 12. Not verified

The routed rows of section 2 (design only, from `drum_problem.py` and `_routed`); a ramp for C > 1; the long flooding runs at 160, 170 and 200 mol/s; order 2 with any of the trials; R-1221 with one distance; the rest of the F7 tests with the trials; whether section 4's instant falls at first order.
Trial code: `~/.cache/line07/d08f7r3.UPSU` (1, 5, 6) and `.UPSU.r4` (4), scratch, not to be merged.
