# F7 rulings: the controller law, a watch function at an event, the drum's outlets (SQ-F7-3, -4, -6)

**Status:** ruled 2026-12-22, design lane (`specifier`), work order LINE07-D08-S0; checked 2026-12-24 (`docs/reviews/F7-rulings-check.md`); corrected 2026-12-24
(LINE08-D08-F7-FIX; section 8 has every finding). R1's law was decided by the orchestrator and is the user's to sign on ADR 0066's card (default 7); this document fixes its form.
**State:** R1, R2 and R3 are done, each with its falsifier run. R1's law and R3's three outlet laws stand as ruled; rule 3 of R2 is new. Open: section 6 and the user's signature on R1. Next step: the card;
section 4's texts are applied at acceptance. Scripts: `docs/derivations/scripts/f7_rulings.py`, `tx_reference.py`, `tx_idas_probe.py`, each with `--check`.
**Authority:** settles SQ-F7-3 (R2), SQ-F7-4 (R1) and SQ-F7-6 (R3) of `docs/design/F7-refresh.md` section 6. Where that note or `TX-registration.md` differs, this document holds.
**Consistent with:** ADR 0066 with Amendment 1; ADR 0065 D10; ADR 0007 D2.2 to D2.4; foundation rulings Q1.R8, Q1.R10, Q5.R9, Q9.R8. It amends Q1.R10, Q5.R9 and
Q1.A13 (e); the texts are in section 4 and are **not applied** here.
**Values:** `docs/derivations/scripts/f7_rulings.py` -> `f7_rulings.json` (98 claims; refuses to emit when one fails; `--check` compares bytes; about 1 min; no OpenFlowsheet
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
output and the same rate, since the added term contains out_lim - u = 0. So out = clip(u) and dr/dt = e + (tau_i/tau_t)(clip(u) - u)/K are single-valued and Lipschitz in (r, pv). *Conditions:* the plant's right-hand side is Lipschitz in its
state and in out, and pv is a Lipschitz function of the state. Then the loop has exactly one solution (Picard-Lindelöf), and it does not slide, for as long as the conditions hold: the statement is local in
time. A `valve` outlet at a phase change breaks them (3.2). At a crossing du/dt is the same on both sides; where it is not zero, an output that crosses stays crossed for a time of at least
2 |du/dt| / max|d2u/dt2|, not for good. *Not claimed:* a bound on the number of crossings. The slide guard stays.

*pv depends on out at the same instant* (a flow controller on its own valve). *Condition:* pv is one continuous function of out on the whole interval, that is, one branch of the algebraic block. The map out -> clip(u(out)) is continuous from [out_min, out_max] into itself, so it has a fixed point: **a regime always
exists**. It is the only one when K dpv/dout > -1 on the interval, which negative feedback (K dpv/dout >= 0) satisfies; the condition is sufficient, not necessary. *Counterexample to uniqueness:* pv = out, K = -2, sp = 0.5, out_bias = 0.5, r = 0,
limits 0 and 1 give u = 2 out - 0.5, and out = 0, 0.5 and 1 all close. That is a controller with the wrong action. Rule: the contract keeps the
regime held before the event if it closes; if not, it takes `tracking` when that closes, else the saturated regime that does. That is always exactly one regime: when both saturated regimes close, `tracking` closes too. Where K dpv/dout < -1, `tracking` itself
may have several solutions; the rule then fixes the regime, not the state.

*A frozen integral has neither property.* At u = out_max its rates differ by K e/tau_i. Of 200000 random states at the limit, 24966 have no admissible regime (each sends the output into the other) and
25013 have two. Freezing only while the error pushes outward changes nothing at the first kind. On TX-7S a step loop switches 14, 116 and 1128 times at h = 0.1, 0.01 and 0.001 s; the law
above switches twice at each.

### 1.3 Its steady limit is Q5.R9

dr/dt = 0 gives, while tracking, e = 0 with out between its limits. While saturated it gives u = out_lim + (tau_t/tau_i) K e, so u >= out_max iff sigma e >= 0, and u <= out_min iff sigma e <= 0. These are
F6's three regimes, for every tau_t > 0. The rate row in `tracking` is `std.pid`'s steady row bitwise. r is determined in every regime (d(rate)/dr = -1/tau_t while saturated), so TXR-F2's
singular start is gone. 200000 random static plants with K dpv/dout > 0: one rest point each, Q5.R9's. The condition is strict: at
K dpv/dout = 0 with pv = sp every out is at rest.

The frozen integral fails Q5.R9 by itself: while u is beyond the limit and the plant is at rest, *every* r is a rest point, whatever the sign of e. TX-7's loop with F_in = 20 kg/s, pv = 0.4 and r = -60 s has u = 1.1: the valve
stays open for ever at a level below its setpoint. The law above releases it after 200 ln(4/3) = 57.536 s.

### 1.4 Start

`specified` with r_0: the regime is read from u(x_0); nothing is iterated and nothing is projected. A start in saturation is ordinary: TX-9B has r_0 = 0, u = 1.3, `saturated_high`, and
r = -62.5 (1 - exp(-t/500)) until its exit. `specified` with a start *output* strictly between the limits gives r_0 = tau_i ((out_0 - out_bias)/K - e_0). One at a limit (many r give it) or outside the limits (none does) is refused
`initial_state_undetermined(<r>)`. `steady_at_t0`: F6's closure decides the regime. Saturated, the rate row gives r_0 = tau_i (out_lim - out_bias)/K + (tau_t - tau_i) e_0. In `tracking` the rate row is e = 0 and does not contain r:
the output row gives r_0 = tau_i (out_0 - out_bias)/K.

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
| S3 | +1 | 1 | 1.6 | 10 | 0.1 | tracking | 0.1 | -0.6 | exactly at the limit; `saturated_low` gives the same out and rate, and is as right: in double precision, in the order the law is written, u is 8.3e-17 below 0.1 |
| S4 | +1 | 1 | 2 | 10 | -0.14 | saturated_low | 0.1 | 0.6 | the low limit; the rate has the sign opposite to e |
| S5 | -1 | 1 | 0.2 | 10 | -0.14 | saturated_low | 0.1 | -0.8 | S2 with `direct` |
| S6 | +1 | 1 | 0.2 | 40 | 0.94 | saturated_high | 0.9 | 11/15 | S2 with the default tau_t |
| S7 | +1 | 0 | 0.2 | 10 | 0.34 | tracking | 0.34 | -0.2 | S2 after a setpoint step |
| S8 | +1 | -0.6 | 0.2 | 10 | -0.02 | saturated_low | 0.1 | 0 | S2 after a larger one: limit to limit. The zero is exact and is registered for that |

## 2. R2: a watch function that is zero at an event (SQ-F7-3)

**Two kinds.** A *state condition* belongs to an implied coordinate (`phase_set`, `phase_routing`, `controller_regime`, an outlet's flow): the held set is right only while it holds. A *crossing* belongs to a
declared event: it fires when the function passes zero in its direction. Orient every function as G, positive before the event: for a condition G >= 0 is admissible; for a crossing G = -g (rising) or g (falling);
`both` is two functions.

**Not covered: functions without a value on both sides.** The one-sided ones (`slot leaves`, `empty`) never pass zero: beyond it the corrector refuses. The yes/no ones (`indicator_untracked`, `phase_routing`) have no value. They have no band
and no state; note 3.2's one-sided location and its bisection decide them, also in a step that opens at the threshold, and a "no" at an opening makes a further group there.

**Band.** delta = 10 phi. phi is the function's registered floor (ADR 0007 D2.2; F7 registers one per kind, D2.3 and Q9.R8). If the function reads algebraic columns, phi is at least s_g (the function's scale) times the larger of two tolerances, that of the
(re-)initialisation and that of the step corrector. In a run that starts `steady_at_t0` this holds for every function that reads a column, since there the solve fixes the differential ones too. A looser corrector so widens the band; without that, noise fires
a function at rest on its limit.

**State of a function** at every accepted state, t_0 and the state after a group included: `armed` (G > delta), `in_band` (|G| <= delta), `below` (G < -delta). **For a crossing `below` is remembered:** one that has fired, or that is below when it gets
its first value, is `below` until G > delta, whatever its value in between. If it fired in a group with a value G* > 0 (located within tau_ev after t*), it is `below` until G > G* + delta. The states are part of a checkpoint.

1. *At an opening* (t_0, after a group, or new in this group). G < -delta: a condition makes a further group at t*, whose set the contract or the kernel gives; a crossing that was `armed` or `in_band` before the group
   fires as a further group at t* (Q1.R10); a crossing that was `below`, or had no value before, does not fire and is `below`. `in_band`: no event, and nothing is masked for later: rule 3 decides. A condition whose new set could not be opened
   (note 3.2, "At the event", 4) counts as `in_band` whatever its value: it fires again in the next step, and the slide guard ends the run.
2. *At the end h of a step.* G >= -delta: the step holds no event of this function, and its state is the new one. G < -delta: from `armed`, the event is the zero of G between 0 and h; from `in_band`, rule 3; from `below`, nothing.
3. *From the band.* **The event is where G leaves its band:** the zero of G + delta between 0 and h. The two ends always have opposite signs (at the opening G + delta counts as at least 0). So nothing has to decide whether G fell at once or rose first, and no event
   is put back at the opening.

**Location, for both rules.** The two-sided location of note 3.2 for at most 12 trials, then bisection until the bracket is at most tau_loc; the event is at the end that is past the level. It ends within 12 + ceil(log2(h/tau_loc)) trials: 46 at c_loc = 1e-10, 59 at
1e-14. With the full step that is at most 60, note 3.2's cap. A trial the corrector refuses (a slot seeded at 1e-9 can fall under 1e-12 in a very short step) counts as not past the level, and the next trial is the middle of the bracket.

**The class for which this is right.** G is continuous in the step length and, *once it is past its band in a step, it stays past it to the end of the step*. Then there is one exit t_x, the bracket always holds it, and

    t_x <= t* <= t_x + tau_loc        (or t* <= the shortest length that can be solved + tau_loc, if that is longer than t_x)

Let t_z be the last zero of G before t_x, or the opening if there is none. The event is never before t_z, and it is late by the time G needs from 0 to -delta: delta/|dG/dt| where there is a slope; for G = delta - a t^2, 0.41 sqrt(delta/a). Time that G spends at zero or
just above it before it falls is no error: the event is where it falls (W12). If it idles between 0 and -delta, the event is late by as long as it idles: inside its band the function does not say when it crossed. From `armed` the event is at a zero of G, to tau_loc.

**Outside the class** G is past its band, comes back, and leaves again within one step. The event is still at an exit from the band, but it may be a later one (W15: exits at 0.2 and 0.7, found 0.7). The earlier excursion is lost, like any that begins and ends inside a step (next paragraph).

**A grazing contact** (dG/dt = 0 where G = 0). *Touch:* a step ends in the band and the function leaves it upward: no event; the record carries `near_threshold` for that function, since a perturbation could make it cross. *Shallow
excursion:* G is negative only strictly inside a step: it is not seen. Its depth is at most max|G''| h^2/8. The held set was then wrong for less than one step, and for a condition the error is
of the order of that depth. For a crossing the event is lost.

**The promise:** a declared event is found when its function is past its band (G < -delta) at the end of a step at whose opening it was `armed` or `in_band`. A function that is `below` at the opening and rises and falls within the step is not found (W16). The scenario's
step limit is the remedy. F7 does not search inside steps; TX decides whether its error-controlled steps do (Q-S0-1).

**Direction.** Only downward in G. The regime's functions are replaced at its event: after `saturated_high` opens, the watched function is u - out_max, new, in or just above the band, and admissible. R1 makes it rise.

**Two events in one step.** Every function that is past its band at h is located on its own; t* is the earliest. The step to t* is solved and checked like any step: a function that is past its band there, was not `below` at the opening and is not in the group, was missed at h; it
is located in (0, t*) and the check repeats. Then the group of Q1.R10: all located at t <= t* + tau_ev, ascending (priority, id), one re-initialisation with all prescribed coordinates at once. A function that
crosses later in the step is not applied: the state after t* is new, and the next step finds it or not. Two functions with the same zero, one `armed` and one `in_band`, are located delta/|dG/dt| apart and may so fall in two groups. If the corrector is refused at h, the
longest solvable length is found first and the functions are read there. The slide guard counts further groups at an opening as well.

**Falsifier.** *Registered:* W1 to W8 (band 1e-14, tau_loc 1e-12: rise then cross, fall at once, tangent start, a start one rounding below zero, a touch, an excursion at two step lengths), W9 to W15 (band 1e-8: section 5, FR-7) and W16 to W21 (states and groups).
*Random:* 16681 cubics with G(0) = 0 and an exact root, and the seven families below, all of functions that leave their band for good, with roots in closed form and exits from another root finder. delta = 1e-8, h = 1, tau_loc = 1e-12.
"First text" is this section as of 2026-12-22, kept in the generator as the mutation control: it gets W1 to W8 right and fails W9 to W14, W17a, W18a, W18b, W19 and W20a.

| Family (4000 draws; those that rise by 10 delta and end past the band) | functions | wrong, first text | wrong now | solves now: mean, most |
| --- | --- | --- | --- | --- |
| t (r - t), r random | 3187 | 7 | 0 | 52.2, 53 |
| t (r - t), r = 2^-k | 3042 | 2166 | 0 | 52.2, 53 |
| t^2 (r - t), r = 2^-k | 3426 | 3426 | 0 | 53, 53 |
| 10 t (t - r)(t - b), ends within 320 delta of zero | 4000 | 2605 | 0 | 36.8, 51 |
| the same, r = 2^-k | 4000 | 3661 | 0 | 40.3, 52 |
| idle in the band, then falls | 4000 | 3991 | 0 | 53, 53 |
| falls at once, straight to strongly bent | 4000 | 0 | 0 | 7.3, 13 |

*Price:* a function that rose or idled first costs the full bisection (W1 took 24 solves before, now 53; at c_loc = 1e-10 at most 47). It is paid only when a step opens with a function in its band. *Rejected:* the first text's trial at c_p, also with
its two repairs (712 of 4000 still wrong in the fourth family); the two-sided location without the change to bisection (200 trials do not end it where G idles at the edge of its band); the zero level once a trial is above the band (the answer would depend on which trials were made).

Q1.R10 read literally ("exactly zero is masked", then a sign change is needed) misses all 10084 cubics with an event. With the start value one rounding below zero it fires at once on 9961 cubics that do not fall there: the 3364 that rise and cross later and the 6597 that never cross.

## 3. R3: the drum's outlets and its level (SQ-F7-6)

### 3.1 Rows

F7-refresh 3.7's table is confirmed. Signs: flows F_q >= 0 leave the drum; feed amounts and duty Q > 0 enter. For outlet q, with R_q the phases routed to it, V_q their volume and P_q the port's pressure:

    F_q - u_q c_q f_q = 0        n_q,i - F_q X_q,i = 0        h_q - (enthalpy of R_q per kg) = 0        level - V_L/V = 0
    valve:  f = (P - P_q)/dp        valve_void:  f = (V_q/V) (P - P_q)/dp        pump:  f = 1        R_q empty:  F_q = 0

These three laws are the smallest set. TX-4 and TX-9 need `valve` (liquid) and `valve_void` (vapour), with c = 20 mol/s at dp = 1e5 Pa. A drain needs `pump`: when every outlet of the vessel is a valve, P_q > 0 and no feed is negative, the content tends to P_q V/(R T) > 0 and never
reaches zero. One `pump` on the vessel is enough to empty it. Q1.A11 (b)'s constant outflow is `pump`. TX-5's outflow F_p + k m is `pump` plus a valve against vacuum in one port, and a port at P = 0 has no state point: **TX-5 stays a problem-level case**, up to
its drain event.

**Zero flow and zero pressure difference: no regularisation.** The laws are linear, so dF/dP = u c/dp is finite at P = P_q. In the order (F_q, n_q,i, h_q) the outlet rows are unit lower triangular in their own columns: determinant 1 at every F_q, P
and u, F_q = 0 included. A closed valve with its phase present keeps its rows; its port is dormant by Q1.R11, and its composition is not a ratio of flows.
**Q1.R11 is an exact test, so the build assigns the zeros:** with u_q = 0 or R_q empty, F_q and every n_q,i are set to `+0.0` after the corrector. The rows alone do not give them: a scaled Newton step leaves an ulp in 9895 of 100000 random
(F_q, scale) (the check, C6).
A controller's out is assigned its limit in a saturated regime for the same reason: it is the u_q of the valve it moves. A square-root law has an infinite slope at P = P_q
and needs a regularisation; it is **not** in 0.8 (X26, with the check valve): `parameter_quantity_invalid(<instance>, <port>_outlet)`.

**Reverse flow** ends the run `outlet_flow_reversal(<unit>, <port>)`, trajectory kept. The watched condition is G = F_q, not P - P_q: a closed valve below its back pressure carries no flow and must not end a run. With u_q = 0, G is exactly zero and stays
in the band. If the valve opens while P < P_q, R2 finds it: by rule 1 in the group that opened the valve, by rule 3 when the opening is a ramp.

**Level.** The liquid's volume fraction, which is the height fraction of a vertical vessel of constant section: 0 without liquid (exactly), 1 when flooded. `horizontal` stays refused: d(volume)/d(height) = 0 at both ends.

### 3.2 Which law on which outlet

`valve_void` lets a flow start from zero with its phase. `valve` jumps. What the jump does depends on the vessel (new phase's growth in mol/s, in the two-phase set where its amount is zero):

| Case | `valve_void` | `valve` | `valve`, closed |
| --- | --- | --- | --- |
| vapour in TX-9's flooded drum | +1.41e-5 | +0.0518 | |
| liquid in a vapour-filled drum at its dew point (350 K, -20 kW) | +0.660 | **-1.84** | +0.660 |

- *Liquid forming in a dry drum under an open valve that draws more than condenses* has no admissible set: it slides, and the guard ends the run `event_chattering`. The case: TX-4's mixture in 1 m3, full of vapour at its dew point (350 K, 1.12503 bar,
  38.66 mol), 5 mol/s of vapour in and out, duty -20 kW, liquid outlet 20 mol/s at 1e5 Pa against 1 bar, fully open. The growth is linear in the draw and changes sign at an opening of 0.264; at 0.2 it is +0.159 mol/s and nothing slides.
- *A level loop* (`direct`, `out_min: 0`) avoids the slide whenever u <= out_min at level 0. At rest in `saturated_low` that is so: u = out_min + (tau_t/tau_i) K e, below the limit at every level under the setpoint. Off rest it is so, at the
  default tau_t = tau_i, when **gain x sp >= pv_span** (sp on a scale that is 0 at level 0) and K r/tau_i <= out_max - out_bias at the start. *Why:* where K r/tau_i = out_max - out_bias, u = out_max + K e, and the rate of K r is K e <= 0 in `tracking`, out_min - out_max < 0 in `saturated_low` and 0 in
  `saturated_high`. So the bound holds for ever, and at level 0 u <= out_max + K sp, which is <= out_min when -K sp >= out_max - out_min. With sp = 0.5 the bound is u = 0 at K = -2 (the example) and u = 0.5 at K = -1: that valve is still half open when the
  first liquid forms after a flood, and the run can slide.
- *Vapour forming in a flooded drum does not chatter under `valve`.* The vessel is rigid, so a larger draw lowers P and more liquid flashes. But TX-9 with `valve` on the vapour outlet gets 12 phase events in 2000 s, a cycle of about 287 s (the bubble vents,
  the drum floods, it boils again). It is the solution of those rows, not an artefact. This corrects the reason given in `TX-registration.md` 3.4.

*Default:* `vapor_outlet: valve_void` for a drum that can flood; `liquid_outlet: valve` under a level loop that meets this condition, `valve_void` otherwise. No refusal enforces it.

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

- **`foundation-rulings.md`, Q5.R9.** "the rest points of the integrator with clamping anti-windup" becomes "the rest points of a clamped integrator (state = out)": clamping is also a name for the frozen integral, whose rest points are others (1.3). Its last sentence becomes: "TX's dynamic
  `std.pid` must have these rest points, and at its limits its integral tracks the limit by back-calculation with tracking time tau_t > 0, default tau_i (SQ-F7-4, `docs/derivations/F7-rulings.md` R1); a law with another anti-windup, a frozen integral included, is another unit."
- **`foundation-rulings.md`, Q1.R10.** The two clauses "one that is exactly zero is masked until it is non-zero; one that crossed in its direction relative to its pre-group value fires as a further group at t*" become:
  "each is then `armed` (before its zero and outside its band), `in_band`, or `below` (past its band; a declared event's function that fired, the one that fired at t* included, or that was past its band at its first value, stays `below` until it has come back above its re-arm level; SQ-F7-3, `F7-rulings.md` R2). A declared event whose function the
  group moved from `armed` or `in_band` to past its band fires as a further group at t*, and so does an implied coordinate whose condition is past its band there. One `in_band` neither fires nor is masked: if a later step ends with it past its band, its event is where it left the band. One `below` does not fire;"
  The rest of the sentence ("an event fires at most once per t*, ...") stands.
- **`foundation-rulings.md`, Q1.A13 (e).** Add: "at a's group b may be in its band (delta_b >= 5e-13); its located time then has the tolerance tau_loc + delta_b". The two groups, the two `reinit`, the flag and every other case stand. In (c) and (d) b fires in the group at G = 5e-15 and 5e-14 and does not fire again (R2, the state after a group).
- **`target-architecture.md` 9.6,** "(integration frozen while saturated)" becomes "(back-calculation to the active limit, tracking time tau_t, default tau_i)".

## 5. Assertions

For the build of F7 (its order-1 harness) and of TX. An implementation without a feature reports its typed refusal and the assertion is **not met**.

| Id | Assertion | Tolerance | Floor below, error above |
| --- | --- | --- | --- |
| **FR-1** | S1 to S8: u, regime, out and dr/dt. At S3 `tracking` and `saturated_low` are both met, with the same out and dr/dt | 1e-14 absolute | a few ulp of 1; the sign of tau_i/tau_t's term moves S2 by 0.53 |
| **FR-2** | At u = out_lim both regimes give the same out, and rates equal | 1e-11 relative | measured 1e-12 over 200000 states; frozen differs by e |
| **FR-3** | The rate row in `tracking` and `std.pid`'s steady row are bitwise equal | exact | |
| **FR-4** | TX-7S at three step lengths a decade apart: 2 regime events each | exact | frozen: 14, 116, 1128 |
| **FR-5** | `steady_at_t0` in saturation is solved, r_0 = tau_i (out_lim - out_bias)/K at the default tau_t, not refused | 1e-10 s_r | frozen: singular |
| **FR-6** | The algebraic-loop counterexample of 1.2 opens in `tracking` with out = 0.5, and from a held `saturated_high` stays there | exact regime | |
| **FR-7** | W1 to W21 as step-loop tests, with the bands and steps of the JSON. W1 to W8: the event instants, `near_threshold` only on W6, no event on W3 and W7. W9, W10 (halving onto the root), W11 (ends near zero), W12, W13 (time in the band), W14 (refused short trials): the event is in [exit, exit + tau_loc]. W15 (outside the class): at one of its two exits. W16 to W21 (what a state remembers): fires or not, as registered. No location above 12 + ceil(log2(h/tau_loc)) trials | W1 to W8: 2 tau_loc. W9 to W15: tau_loc | below: delta/\|dG/dt\| <= 1.2e-13 on W1 to W8, tau_loc = 1e-12. Above: the first text is wrong by 1e-4 (W13) to 0.7 (W12), and gives the opposite answer on W17a, W18a, W18b, W19 and W20a |
| **FR-8** | An outlet's closed valve with P < P_q does not end the run. An event action that opens it ends it in a further group at the same t*; a ramp of the opening ends it where F_q passes -delta | the first exact, the second tau_loc | watching P - P_q ends it at once |
| **FR-9** | Outlet rows at F_q = 0 and at P = P_q: full rank, no divide. With u_q = 0 or R_q empty, F_q and the port's amounts are exactly `+0.0` in every accepted state, also after a step that closed the valve from F_q > 0 | exact | a solved zero is one ulp off in 10 % of random cases |
| **FR-10** | The example: both steady states of 3.3 | 1e-4 relative on P, 1e-3 on flows and valve | the rows hold to 1e-8; the spread between two IAPWS-95 codes is not measured here (amend with it if it is the cause of a miss); the feed step alone moves P by 1.6e-2 and the valve by 0.2 |
| **FR-11** | The example with the F7 harness (order 1, fixed h from t = 60 s): the level at 300 s is 0.536950, 0.537100 and 0.537176 at h = 4, 2 and 1 s | 1e-5 absolute | registered to 1e-6, own implicit Euler; its errors against 0.537251 are 3.0e-4, 1.5e-4 and 7.5e-5, so a wrong step formula shows. No accuracy claim |
| **FR-12** | TX-9B and TX-7B as `TX-registration.md` judges them | there | |
| **FR-13** | Parameter refusals of 1.1 and 3.1 | exact code and name | silence |
| **FR-14** | `f7_rulings.py --check` passes | bytes, one platform | |

## 6. Open questions

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| Q-S0-1 | Must TX's integrator search for excursions inside a step, those before a later exit included (sign of dG/dt at both ends, then a trial at the interpolated minimum)? | needs a fact: missed excursions of TX-4 and TX-9 at rtol 1e-4 | No search; the promise of R2 stands |
| Q-S0-2 | Is 10 phi wide enough for functions that read algebraic columns? | needs a fact: F7-WO6b's log of G right after each event | 10; amend if a function is seen past its band just after its own regime opened, or if one at rest on its limit fires |
| Q-S0-3 | R1's law | needs the user's signature (card, default 7) | as ruled; until then no `std.pid.dynamic` merges |
| Q-S0-4 | Q9.R8 calls a replay disagreement near threshold when \|g\| <= 10 floors at the recorded instant. An event from the band has \|g\| = delta there, just outside | needs a ruling in TX's registration of `forced_replay` (F8-WO7), not in F7: no dynamic run is replayed before TX | Measure \|g\| from the level the event was located at (0, or -delta) |

## 7. What this document does not establish

- No OpenFlowsheet code was run. The drum's rows were solved by one script with two fluids; its agreement with TX-9B verifies the rows against TX's registration, which has the same author lane.
- Water's numbers rest on one property package and one integrator setting. They are not plant data; the linear valve and perfect mixing are assumptions.
- No proof that the number of regime crossings is finite for a nonlinear plant, and none that a phase set exists at every state (3.2 has a counterexample).
- Not covered: derivative action, manual and automatic modes, cascade windup (an inner loop's limit seen by the outer loop), sampled controllers, sqrt and check valves, choked flow, horizontal vessels, two liquid phases on one port.
- R2 finds an event when its function is past its band at a step's end and was `armed` or in its band at that step's opening. It does not find every event, and outside the class of section 2 it may find a later exit than the first.
- The class is a property of the function on one step. Nothing here tests at run time that a function is in it.

## 8. Findings of the check (`docs/reviews/F7-rulings-check.md`) and how each is closed

| Finding | Closed by |
| --- | --- |
| T-1 fired crossing in Q1.R10 | section 4: a fired function stays `below` until it is back above its re-arm level, the one that fired at t* included; W19 |
| T-2 Q1.A13 (e) | section 4: tolerance tau_loc + delta_b on b's time; groups, `reinit` and flag stand |
| T-3 "clamping anti-windup" | section 4, first text; the card names the changes to 9.6, Q5.R9 and Q1.R10 |
| W-a halving onto a root | rule 3 replaced: no trial decides between "fell at once" and "rose first"; W9, W10, families 2 and 3 |
| W-b c_p near the end value | the same: c_p is gone. End values near delta are inside the class; W11, families 4 and 5 |
| W-c out of the band in a group | rule 1: "was `armed` or `in_band`"; W17a, W17b |
| W-d the promise | restated with the state at the opening and "past its band"; W16a, W16b; section 7 |
| W-e tolerance sentence | "The class": never early, late by the time from 0 to -delta; time idled in the band is no error; W12, W13 |
| W-f `below` with memory | "State of a function"; W18a, W18b |
| W-g missing branches | refused trial: "Location", W14. One-sided and yes/no functions: "Not covered". End and bound: 12 + bisection, within the cap of 60. Added: a condition whose new set is refused, W21 |
| W-h band and corrector tolerance | "Band". A grouped crossing whose value is above delta: the re-arm level G* + delta, W20a, W20b, instead of a demand on slope x tau_ev. Added: runs that start `steady_at_t0` |
| C1 conditions of the unique solution | 1.2: Lipschitz in the state, pv Lipschitz, local in time; how long a crossing persists |
| C2 algebraic loop | 1.2: one branch; sufficient only; the rule fixes the regime, not the state |
| C3 rest points | 1.3: strict sign; the frozen integral with the plant at rest |
| C4 start | 1.4: r_0 from the output row in `tracking`; a start output outside the limits refused |
| C6 rows and content under a valve | 3.1: conditions of "never reaches zero"; one `pump` breaks it |
| C7 slide and level loop | 3.2: parameters of the liquid case; "draws more than condenses", sign change at an opening of 0.264; the level loop's condition off rest, gain x sp >= pv_span, derived here and new |
| FR-1 at S3 | 1.6 and FR-1: both regimes are met. No tolerance in the closure: out and rate are equal, and R2 moves a wrong neighbour on |
| FR-9 exact zero | 3.1: the build assigns the zeros; FR-9. Added: a saturated controller's out is assigned its limit |
| "9961 of the others" | section 2, last paragraph: 3364 + 6597 |

None is rejected. One number of the check's own repair (712 of 4000) is quoted in section 2 as the reason not to take it.

*Values that moved in `f7_rulings.json`, all solve counts:* W1 24 to 53, W4 14 to 53, W5 24 to 53, the most in a step 36 to 53. The events of W1 to W8 and every number of R1, R3 and the example are unchanged. The random cubics are now judged by "late by at most delta/|dG/dt| + 1e-11" instead of
"within 1e-11", since the event is at the exit.
