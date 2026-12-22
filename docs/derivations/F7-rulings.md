# F7 rulings: the controller law, a watch function at an event, the drum's outlets (SQ-F7-3, -4, -6)

**Status:** ruled 2026-12-22, design lane (`specifier`), work order LINE07-D08-S0. **Not reviewed.** R1's law was decided by the orchestrator and is the
user's to sign on ADR 0066's card (default 7); this document fixes its form.
**State:** R1, R2 and R3 are done, each with its falsifier run. Open: section 6 and the user's signature on R1. Next step: the independent review of this document, then the card;
section 4's texts are applied at acceptance. Scripts: `docs/derivations/scripts/f7_rulings.py`, `tx_reference.py`, `tx_idas_probe.py`, each with `--check`.
**Authority:** settles SQ-F7-3 (R2), SQ-F7-4 (R1) and SQ-F7-6 (R3) of `docs/design/F7-refresh.md` section 6. Where that note or `TX-registration.md` differs, this document holds.
**Consistent with:** ADR 0066 with Amendment 1; ADR 0065 D10; ADR 0007 D2.2, D2.4; foundation rulings Q1.R8, Q1.R10, Q5.R9. It amends Q1.R10 and Q5.R9; the
texts are in section 4 and are **not applied** here.
**Values:** `docs/derivations/scripts/f7_rulings.py` -> `f7_rulings.json` (38 claims; refuses to emit when one fails; `--check` compares bytes; about 1 min; no OpenFlowsheet
code). The JSON is the expectation; the numbers below are rounded.

## 1. R1: the controller law (SQ-F7-4)

### 1.1 The law

Parameters: those of `std.pid`, and `tau_i` > 0 (s), `tau_t` > 0 (s, optional; absent means `tau_t = tau_i`, and the resolved value is recorded), `pv_span` > 0, `out_bias`. sigma = +1 for
`reverse`, -1 for `direct`.

    K = sigma gain (out_max - out_min) / pv_span          e = sp - pv          u = out_bias + K (e + r / tau_i)

| Regime | Admissible | Output row | Rate row |
| --- | --- | --- | --- |
| `tracking` | out_min <= u <= out_max | out - u = 0 | dr/dt = sp - pv |
| `saturated_high` | u >= out_max | out - out_max = 0 | dr/dt = (sp - pv) + (tau_i/tau_t) (out_max - u)/K |
| `saturated_low` | u <= out_min | out - out_min = 0 | dr/dt = (sp - pv) + (tau_i/tau_t) (out_min - u)/K |

r is a `state_rate` column (pv x time), never in the ledger. u is an expression, not a column. In out's units I = K r/tau_i this is the textbook form dI/dt = K e/tau_i + (out - u)/tau_t.
At the default the saturated rate is (out_lim - out_bias)/K - r/tau_i: the measurement drops out, and r relaxes to its rest value with time constant tau_i.

- **Reverse and direct.** `reverse` (K > 0): out falls when pv rises (a heater). `direct` (K < 0): out rises when pv rises (a level controller on the outlet valve). Both limits hold for both
  actions, since the regimes are defined on u.
- **`law: p`.** No r, no rate row, no `tau_i` or `tau_t`; u = out_bias + K e; the same regimes and output rows. Its `steady_at_t0` is regular and has an offset, so F6's refusal `mode_unsupported(steady,
  proportional_only)` stays with the steady unit only.
- **Setpoint step or any jump of pv.** r is held. u jumps by K times the jump of e, and the regime at t+ is the one that admits the new u. A jump from one limit to the other is allowed
  and is one event.
- **Refused** at binding, `parameter_quantity_invalid(<instance>, <name>)`: `gain`, `tau_i`, `tau_t` or `pv_span` <= 0, and **out_min >= out_max** (`std.pid` admits equality; here K = 0 and the rate has no value).

### 1.2 A regime exists at every state

*pv fixed by the differential columns* (a level, a vessel's pressure). u is then a number, and the three intervals cover the line and overlap only at the two limits. There both regimes have the same
output and the same rate, since the added term contains out_lim - u = 0. So out = clip(u) and dr/dt = e + (tau_i/tau_t)(clip(u) - u)/K are single-valued and Lipschitz in (r, pv): a plant that is Lipschitz
in out has exactly one solution (Picard-Lindelöf), and it never slides. At a crossing du/dt is the same on both sides, so an output that crosses stays crossed.
*Not claimed:* a bound on the number of crossings. The slide guard stays.

*pv depends on out at the same instant* (a flow controller on its own valve). The map out -> clip(u(out)) is continuous from [out_min, out_max] into itself, so it has a fixed point: **a regime always
exists**. It is the only one when K dpv/dout > -1 on the interval, which negative feedback (K dpv/dout >= 0) satisfies. *Counterexample to uniqueness:* pv = out, K = -2, sp = 0.5, out_bias = 0.5, r = 0,
limits 0 and 1 give u = 2 out - 0.5, and out = 0, 0.5 and 1 all close. That is a controller with the wrong action. Rule: the contract keeps the
regime held before the event if it closes; if not, it takes `tracking` when that closes, else the saturated regime that does.

*A frozen integral has neither property.* At u = out_max its rates differ by K e/tau_i. Of 200000 random states at the limit, 24966 have no admissible regime (each sends the output into the other) and
25013 have two. Freezing only while the error pushes outward changes nothing at the first kind. On TX-7S a step loop switches 14, 116 and 1128 times at h = 0.1, 0.01 and 0.001 s; the law
above switches twice at each.

### 1.3 Its steady limit is Q5.R9

dr/dt = 0 gives, while tracking, e = 0 with out between its limits. While saturated it gives u = out_lim + (tau_t/tau_i) K e, so u >= out_max iff sigma e >= 0, and u <= out_min iff sigma e <= 0. These are
F6's three regimes, for every tau_t > 0. The rate row in `tracking` is `std.pid`'s steady row bitwise. r is determined in every regime (d(rate)/dr = -1/tau_t while saturated), so TXR-F2's
singular start is gone. 200000 random static plants with negative feedback: one rest point each, Q5.R9's.

The frozen integral fails Q5.R9 by itself: while u is beyond the limit *every* state is a rest point, whatever the sign of e. TX-7's loop with F_in = 20 kg/s, pv = 0.4 and r = -60 s has u = 1.1: the valve
stays open for ever at a level below its setpoint. The law above releases it after 200 ln(4/3) = 57.536 s.

### 1.4 Start

`specified` with r_0: the regime is read from u(x_0); nothing is iterated and nothing is projected. A start in saturation is ordinary: TX-9B has r_0 = 0, u = 1.3, `saturated_high`, and
r = -62.5 (1 - exp(-t/500)) until its exit. `specified` with a start *output* strictly between the limits gives r_0 = tau_i ((out_0 - out_bias)/K - e_0); one at a limit does not determine r and is refused
`initial_state_undetermined(<r>)`. `steady_at_t0`: F6's closure decides the regime, the rate row gives r_0.

### 1.5 Choice of the default, and what was rejected

tau_t = tau_i: the saturated rate row then does not read pv; it is the value of TX-7B and TX-9B; and it adds no number a user must choose. tau_t -> 0 pins u to the limit (the
sliding solution, stiff); tau_t -> infinity is no anti-windup. *Rejected:* the frozen and the conditionally frozen integral (1.2); out as the state (loses the proportional part); one rate row
(out - out_bias)/K - r/tau_i for all regimes (correct at tau_t = tau_i only, and not bitwise the steady row). *Price, as measured in F7-refresh 3.3:* an overshoot of 0.02 to 0.03 on a step of 2.

### 1.6 Registered states

Limits 0.1 and 0.9, gain 1.5, pv_span 2, out_bias 0.4, tau_i 40 s, r = 4 s, so |K| = 0.6. Hand-computed fractions; the generator checks them.

| State | sigma | sp | pv | tau_t | u | regime | out | dr/dt | why |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | +1 | 1 | 0.8 | 10 | 0.58 | tracking | 0.58 | 0.2 | every term of u non-zero |
| S2 | +1 | 1 | 0.2 | 10 | 0.94 | saturated_high | 0.9 | 8/15 | tau_i/tau_t = 4 |
| S3 | +1 | 1 | 1.6 | 10 | 0.1 | tracking | 0.1 | -0.6 | exactly at the limit; `saturated_low` must give the same out and rate |
| S4 | +1 | 1 | 2 | 10 | -0.14 | saturated_low | 0.1 | 0.6 | the low limit; the rate has the sign opposite to e |
| S5 | -1 | 1 | 0.2 | 10 | -0.14 | saturated_low | 0.1 | -0.8 | S2 with `direct` |
| S6 | +1 | 1 | 0.2 | 40 | 0.94 | saturated_high | 0.9 | 11/15 | S2 with the default tau_t |
| S7 | +1 | 0 | 0.2 | 10 | 0.34 | tracking | 0.34 | -0.2 | S2 after a setpoint step |
| S8 | +1 | -0.6 | 0.2 | 10 | -0.02 | saturated_low | 0.1 | 0 | S2 after a larger one: limit to limit. The zero is exact and is registered for that |

## 2. R2: a watch function that is zero at an event (SQ-F7-3)

**Two kinds.** A *state condition* belongs to an implied coordinate (`phase_set`, `phase_routing`, `controller_regime`, an outlet's flow): the held set is right only while it holds. A *crossing* belongs to a
declared event: it fires when the function passes zero in its direction. Orient every function as G, positive before the event: for a condition G >= 0 is admissible; for a crossing G = -g (rising) or g (falling);
`both` is two functions.

**Band.** delta = 10 phi. phi is the function's ADR 0007 D2.2 floor; if it reads algebraic columns, the larger of that floor and s_g times the tolerance of the (re-)initialisation.

**State of a function** at every accepted state, t_0 and the state after a group included: `armed` (G > delta), `in_band` (|G| <= delta), `below` (G < -delta).

1. *At an opening* (t_0, after a group, or new in this group). `below`: a condition makes a further group at t*, whose set the contract or the kernel gives; a crossing that had a value before the group and was
   armed fires as a further group at t* (Q1.R10); a crossing without a value before the group does not fire, and waits until it is armed. `in_band`: no event, and nothing is masked for later: rule 3 decides.
2. *At the end h of a step.* `armed` or `in_band`: the step holds no event of this function; that is its new state. `below`: from `armed`, locate between 0 and h (note 3.2); from `in_band`, rule 3; from `below`, nothing
   (a crossing that has fired; a condition cannot be there).
3. *It left the band downward.* The question is whether it fell at once or rose first. Solve one trial at c_p = min(max(tau_loc, 10 delta h/|G(h)|), h/2). If G(c_p) < -delta it fell at once: **the event is at the
   opening of the step**; the step is discarded, and the actions apply to the accepted state there. If G(c_p) > delta it rose first: locate between c_p and h. Otherwise halve from h until a trial is above delta
   (locate between it and the last length tried) or no longer below -delta (the event is at the opening).
   *Exception:* the crossing that itself fired at the opening is `below` from then on, until it is armed again.

**Direction.** Only downward in G. The regime's functions are replaced at its event: after `saturated_high` opens, the watched function is u - out_max, new, in or just above the band, and admissible. R1 makes it rise.

**Tolerance.** An event placed at an opening is at most delta/|dG/dt| early or late. The location tolerances of note 3.2 are unchanged.

**A grazing contact** (dG/dt = 0 where G = 0). *Touch:* a step ends in the band and the function leaves it upward: no event; the record carries `near_threshold` for that function, since a perturbation could make it cross. *Shallow
excursion:* G is negative only strictly inside a step: it is not seen. Its depth is at most max|G''| h^2/8. The held set was then wrong for less than one step, and for a condition the error is
of the order of that depth. For a crossing the event is lost, so the promise is: **a declared event is found when its function stays past zero to the end of a step.** The scenario's step limit is the remedy. F7 does
not search inside steps; TX decides whether its error-controlled steps do (Q-S0-1).

**Two events in one step.** Every function that is `below` at h is located on its own; t* is the earliest. The step to t* is solved and checked like any step: a function that is `below` there, and is not in the group, was missed at h; it
is located in (0, t*) and the check repeats. Then the group of Q1.R10: all located at t <= t* + tau_ev, ascending (priority, id), one re-initialisation with all prescribed coordinates at once. A function that
crosses later in the step is not applied: the state after t* is new, and the next step finds it or not. If the corrector is refused at h, the longest solvable length is found first
and the functions are read there. The slide guard counts events placed at an opening as well.

**Falsifier.** Eight registered functions (`watch.registered`, W1 to W8: rise then cross, fall at once, tangent start, a start one rounding below zero, a touch, an excursion at two step lengths), and 16681 random cubics with
G(0) = 0 and an exact root: every event as in closed form, in at most 36 evaluations. Q1.R10 read literally ("exactly zero is masked", then a sign change is needed) misses all 10084 events that start from zero; with
the start value one rounding below zero it fires falsely in 9961 of the others.

## 3. R3: the drum's outlets and its level (SQ-F7-6)

### 3.1 Rows

F7-refresh 3.7's table is confirmed. Signs: flows F_q >= 0 leave the drum; feed amounts and duty Q > 0 enter. For outlet q, with R_q the phases routed to it, V_q their volume and P_q the port's pressure:

    F_q - u_q c_q f_q = 0        n_q,i - F_q X_q,i = 0        h_q - (enthalpy of R_q per kg) = 0        level - V_L/V = 0
    valve:  f = (P - P_q)/dp        valve_void:  f = (V_q/V) (P - P_q)/dp        pump:  f = 1        R_q empty:  F_q = 0

These three laws are the smallest set. TX-4 and TX-9 need `valve` (liquid) and `valve_void` (vapour), with c = 20 mol/s at dp = 1e5 Pa. A drain needs `pump`: under a valve the content tends to P_q V/(R T) > 0 and never reaches
zero. Q1.A11 (b)'s constant outflow is `pump`. TX-5's outflow F_p + k m is `pump` plus a valve against vacuum in one port, and a port at P = 0 has no state point: **TX-5 stays a problem-level case**, up to
its drain event.

**Zero flow and zero pressure difference: no regularisation.** The laws are linear, so dF/dP = u c/dp is finite at P = P_q. In the order (F_q, n_q,i, h_q) the outlet rows are unit lower triangular in their own columns: determinant 1 at every F_q, P
and u, F_q = 0 included. A closed valve with its phase present keeps its rows: the port's amounts are exactly zero, it is dormant by Q1.R11, and its composition is not a ratio of flows. A square-root law has an infinite slope at P = P_q
and needs a regularisation; it is **not** in 0.8 (X26, with the check valve): `parameter_quantity_invalid(<instance>, <port>_outlet)`.

**Reverse flow** ends the run `outlet_flow_reversal(<unit>, <port>)`, trajectory kept. The watched condition is G = F_q, not P - P_q: a closed valve below its back pressure carries no flow and must not end a run. With u_q = 0, G is exactly zero and stays
in the band; if the valve opens while P < P_q, G falls at once and R2 rule 3 places the event at the opening.

**Level.** The liquid's volume fraction, which is the height fraction of a vertical vessel of constant section: 0 without liquid (exactly), 1 when flooded. `horizontal` stays refused: d(volume)/d(height) = 0 at both ends.

### 3.2 Which law on which outlet

`valve_void` lets a flow start from zero with its phase. `valve` jumps. What the jump does depends on the vessel (new phase's growth in mol/s, in the two-phase set where its amount is zero):

| Case | `valve_void` | `valve` | `valve`, closed |
| --- | --- | --- | --- |
| vapour in TX-9's flooded drum | +1.41e-5 | +0.0518 | |
| liquid in a vapour-filled drum at its dew point (350 K, -20 kW) | +0.660 | **-1.84** | +0.660 |

- *Liquid forming in a dry drum under an open valve* has no admissible set: it slides, and the guard ends the run `event_chattering`. A level loop avoids this: at rest in `saturated_low` u = out_min + (tau_t/tau_i) K e, below the limit at every level under the
  setpoint. That needs `out_min: 0`.
- *Vapour forming in a flooded drum does not chatter under `valve`.* The vessel is rigid, so a larger draw lowers P and more liquid flashes. But TX-9 with `valve` on the vapour outlet gets 12 phase events in 2000 s, a cycle of about 287 s (the bubble vents,
  the drum floods, it boils again). It is the solution of those rows, not an artefact. This corrects the reason given in `TX-registration.md` 3.4.

*Default:* `vapor_outlet: valve_void` for a drum that can flood; `liquid_outlet: valve` under a level loop, `valve_void` without one. No refusal enforces it.

### 3.3 The rows, solved

**TX-9** written as this drum (own code, SciPy Radau, rtol 1e-10): TX-9B's four events in its order, each within 3e-9 s; E = 1.8e-11 in the held columns on all 21 grid times. With tau_i = 100 s, where the frozen
integral has no solution, it has the same four events, the exit at 644.154 s.

**The example of F7-refresh 3.7** (water, CoolProp 8.0.0, IAPWS-95). The two steady states come from the balances alone (level = sp, one equation in P); the rows hold there to 1e-8, and the run settles on the second one to 2e-9.

| t, s | P, bar | T, K | level | liquid valve | vapour, mol/s | liquid, mol/s |
| --- | --- | --- | --- | --- | --- | --- |
| 60 (steady, 100 mol/s) | 9.97058 | 452.900 | 0.500000 | 0.504933 | 39.7646 | 60.2354 |
| 120 | 9.87427 | 452.479 | 0.511777 | 0.532048 | 38.9941 | 62.2403 |
| 300 | 9.82112 | 452.245 | 0.537251 | 0.629954 | 38.5689 | 72.8899 |
| 600 | 9.80867 | 452.190 | 0.538698 | 0.757963 | 38.4694 | 87.4751 |
| 1800 | 9.81284 | 452.209 | 0.493398 | 0.679889 | 38.5027 | 78.5327 |
| steady, 120 mol/s | 9.81102 | 452.201 | 0.5 | 0.705947 | 38.4882 | 81.5118 |

r starts at -0.493251 s and ends at -20.5947 s. The level stays in 0.486 to 0.544 and the valve in 0.505 to 0.788. **The example has no phase, regime or reversal event**: it shows that the document is complete and its rows are
right, and nothing about events. It is not a substitute for TX-9 as a flowsheet (O-TX5).

## 4. Texts for other documents (applied at acceptance, not here)

- **`foundation-rulings.md`, Q5.R9, last sentence:** "TX's dynamic `std.pid` must have these rest points, and at its limits its integral tracks the limit by back-calculation with tracking time tau_t > 0, default tau_i (SQ-F7-4,
  `docs/derivations/F7-rulings.md` R1); a law with another anti-windup, a frozen integral included, is another unit."
- **`foundation-rulings.md`, Q1.R10,** "one that is exactly zero is masked until it is non-zero" becomes: "one within its band of zero is neither fired nor masked; when it leaves the band in its direction the event is at the
  opening where it was last in the band, unless it rose first (SQ-F7-3, `F7-rulings.md` R2)".
- **`target-architecture.md` 9.6,** "(integration frozen while saturated)" becomes "(back-calculation to the active limit, tracking time tau_t, default tau_i)".
- **Q1.A13:** no case changes; none of its functions starts in a band except the function that has just fired.

## 5. Assertions

For the build of F7 (its order-1 harness) and of TX. An implementation without a feature reports its typed refusal and the assertion is **not met**.

| Id | Assertion | Tolerance | Floor below, error above |
| --- | --- | --- | --- |
| **FR-1** | S1 to S8: u, regime, out and dr/dt; at S3 also under `saturated_low` | 1e-14 absolute | a few ulp of 1; the sign of tau_i/tau_t's term moves S2 by 0.53 |
| **FR-2** | At u = out_lim both regimes give the same out, and rates equal | 1e-11 relative | measured 1e-12 over 200000 states; frozen differs by e |
| **FR-3** | The rate row in `tracking` and `std.pid`'s steady row are bitwise equal | exact | |
| **FR-4** | TX-7S at three step lengths a decade apart: 2 regime events each | exact | frozen: 14, 116, 1128 |
| **FR-5** | `steady_at_t0` in saturation is solved, r_0 = tau_i (out_lim - out_bias)/K at the default tau_t, not refused | 1e-10 s_r | frozen: singular |
| **FR-6** | The algebraic-loop counterexample of 1.2 opens in `tracking` with out = 0.5, and from a held `saturated_high` stays there | exact regime | |
| **FR-7** | W1 to W8 as step-loop tests: the event instants, `near_threshold` only on W6, no event on W3 and W7 | tau_loc | falls-at-once missed: no event at all |
| **FR-8** | An outlet's closed valve with P < P_q does not end the run; opening it does, at the opening | tau_loc | watching P - P_q ends it at once |
| **FR-9** | Outlet rows at F_q = 0 and at P = P_q: full rank, port amounts exactly `+0.0`, no divide | exact | |
| **FR-10** | The example: both steady states of 3.3 | 1e-4 relative on P, 1e-3 on flows and valve | the rows hold to 1e-8; the spread between two IAPWS-95 codes is not measured here (amend with it if it is the cause of a miss); the feed step alone moves P by 1.6e-2 and the valve by 0.2 |
| **FR-11** | The example with the F7 harness (order 1, fixed h from t = 60 s): the level at 300 s is 0.536950, 0.537100 and 0.537176 at h = 4, 2 and 1 s | 1e-5 absolute | registered to 1e-6, own implicit Euler; its errors against 0.537251 are 3.0e-4, 1.5e-4 and 7.5e-5, so a wrong step formula shows. No accuracy claim |
| **FR-12** | TX-9B and TX-7B as `TX-registration.md` judges them | there | |
| **FR-13** | Parameter refusals of 1.1 and 3.1 | exact code and name | silence |
| **FR-14** | `f7_rulings.py --check` passes | bytes, one platform | |

## 6. Open questions

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| Q-S0-1 | Must TX's integrator search for excursions inside a step (sign of dG/dt at both ends, then a trial at the interpolated minimum)? | needs a fact: missed excursions of TX-4 and TX-9 at rtol 1e-4 | No search; the promise of R2 stands |
| Q-S0-2 | Is 10 phi wide enough for functions that read algebraic columns? | needs a fact: F7-WO6b's log of G right after each event | 10; amend if a function is seen `below` just after its own regime opened |
| Q-S0-3 | R1's law | needs the user's signature (card, default 7) | as ruled; until then no `std.pid.dynamic` merges |

## 7. What this document does not establish

- No OpenFlowsheet code was run. The drum's rows were solved by one script with two fluids; its agreement with TX-9B verifies the rows against TX's registration, which has the same author lane.
- Water's numbers rest on one property package and one integrator setting. They are not plant data; the linear valve and perfect mixing are assumptions.
- No proof that the number of regime crossings is finite for a nonlinear plant, and none that a phase set exists at every state (3.2 has a counterexample).
- Not covered: derivative action, manual and automatic modes, cascade windup (an inner loop's limit seen by the outer loop), sampled controllers, sqrt and check valves, choked flow, horizontal vessels, two liquid phases on one port.
- R2 finds events whose function stays past zero to a step's end. It does not find every event.
