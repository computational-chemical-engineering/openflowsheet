# Check of the F7 rulings (controller law, watch function, drum outlets)

**By:** design lane, `derivation-checker`, work order LINE07-D08-F7-CHECK, 2026-12-24. **Object:** `docs/derivations/F7-rulings.md` at 2df1d5c93. The checker did not write it.
**Method:** each claim derived first, then compared; own scripts in `~/.cache/line07/d08f7c/` (not in the repository), no import of `f7_rulings.py` or `tx_reference.py`. The author's `watch` function was read after the own version was specified, and
the parameters of 3.2's cases were taken from it, because the document does not give them. Tags: [D] derived, [M] measured, [E] estimate.

## Verdicts

| # | Claim | Verdict |
| --- | --- | --- |
| 1 | 1.2, pv fixed by the differential columns | HOLDS WITH CONDITIONS (C1) |
| 2 | 1.2, pv depends on out | HOLDS WITH CONDITIONS (C2) |
| 3 | 1.3, rest points | HOLDS WITH CONDITIONS (C3) |
| 4 | 1.4 start rules; 1.6 S1 to S8 | S1 to S8 HOLD; 1.4 HOLDS WITH CONDITIONS (C4) |
| 5 | 2, rules 1 to 3 | **FALSE as written**: counterexamples W-a to W-f. The choice of c_p alone is not safe |
| 6 | 3.1 rank, reversal, content under a valve | HOLDS WITH CONDITIONS (C6) |
| 7 | 3.2 growth signs; level loop avoids the slide | the numbers HOLD; the two general sentences HOLD WITH CONDITIONS (C7) |
| 8 | 4, texts for other documents | Q5.R9 and 9.6: HOLD. **Q1.R10: FALSE** (T-1). Q1.A13 line: FALSE for case (e) (T-2) |

## Must-fix before the card

**R1's law needs no change: default 7 of the card can stand as it is.** Amendment 1 (A-11) and the card's action (note, section 7) also bring in section 4's clause of Q1.R10, which refers to R2; the four points below are errors in that clause or in the rules it refers to.

- **T-1. Section 4, the new clause of Q1.R10 has no exception for the crossing that has just fired.** The event is taken at the inadmissible end of the bracket, so a fired crossing is always in its band at t* with G slightly below zero. The clause as
  proposed ("neither fired nor masked; when it leaves the band in its direction the event is at the opening") then fires it again at t*, and Q1.R10's next sentence ends the run `event_chattering`. [M] G(t*) = -1e-14, slope -1: event at 0.0, "fell at once" (`c5.log`, I).
  Rule 3 in R2 has the exception; the text that goes into the rulings does not. *One line:* add "except the crossing that itself fired at t*, which stays masked until it is armed again (G above its band)".
- **W-a. Rule 3 calls "in the band at a halved length" proof that the function never rose. It is not.** [M] G = t (1/16 - t), h = 1, delta = 1e-8: G rises to 9.8e-4 (1e5 delta) and crosses at 0.0625; c_p is in the band, 1/2 to 1/8 are
  below, G(1/16) = 0 is in the band, so the event is put at the opening. G = t^2 (1/2 - t) does the same with an error of h/2. Roots at h/2^k fail in 8 of 13 cases (k = 1 to 13), log-uniform random roots in 1687 of 200000 by more than ten times the promised
  delta/|dG/dt|. For a condition the wrong set opens at t*, and the way back is a second firing at t*: `event_chattering`. W1 and W4 use 0.3, which no h/2^k meets; the cubics draw their roots at random. *One line:* halve on
  until a trial is above delta or the length is at or below c_p; only then is the event at the opening. [M] With it (and the repeat of W-b) all 3042 parabolas and 3426 flat starts with dyadic roots are right; the text misplaces 2166 and 3426 (`c5_fix.log`).
- **W-c. Rule 1 loses an event that jumps out of the band.** A crossing that was `in_band` before a group and is `below` after it was not `armed`, so it does not fire; rule 2 then says "from `below`, nothing", for ever. [D] Example: controller at rest at out = 0.5, declared
  event "out rises through 0.5", a setpoint step moves out to 0.9: G goes 0 to -0.4 and stays; no event. The same change made as a fast ramp fires by rule 3. Section 4's own clause would fire it. *One line:* "was armed, or in the band and not fired there".
- **W-d. The promise is false as a sufficient condition.** "A declared event is found when its function stays past zero to the end of a step": [M] falling crossing G = -0.5 + 4t(1 - t), h = 1, starts `below`, is positive from 0.146 to 0.854, crosses at 0.854 and stays below to h: not found
  (rule 2, "from `below`, nothing"). The same holds for a crossing that has fired and rises and falls within one step. Also "past zero" must read "past its band". *One line:* add "and it was armed or in its band, not fired there, at the opening of that step". F7-refresh section 6 says "only if", which is right.

## May follow in the build of F7 (before WO4 and WO6a start)

- **W-b. c_p.** `G(c_p) < -delta` proves "fell at once" only when nothing happened before c_p. When |G(h)| is below a few hundred delta, c_p is a sizeable part of h. [M] G = 10 t (t - 0.3)(t - 1 - 1e-8), h = 1: G(h) = -7 delta, c_p = h/2, event at the opening; G had risen to 0.19 and
  crosses at 0.3. In a family that ends within about 300 delta of zero, 2605 of 4000 are misplaced; repeating the rule on (0, c_p) while c_p is capped still leaves 712, so the author has to settle the test. It needs a coincidence of relative size delta. [E] rare in a run, reachable in a test. For a
  function whose end value is large against delta, the factor 10 is safe for a straight fall or one that is steepest at the start, and halving covers a slow start.
- **W-e. The tolerance sentence** ("at most delta/|dG/dt| early or late") fails for a function that stays in its band and then falls: the error is the time spent in the band. [M] flat to 0.7 h, then falling: placed at the opening, 0.7 h early. A tangent start G = delta - a t^2 is early by sqrt(delta/a), where
  dG/dt = 0 gives no bound. State the bound as "the time the function stays in its band".
- **W-f. `below` is defined by value, but "waits until it is armed" needs memory.** [M] G = -(t - 0.5)^2 - delta/2 with h = 0.25 never reaches zero; read by value it goes `below`, `in_band`, and rule 3 fires it. The falling twin of a `both` crossing whose action turns g around at t* does the same. Say: for a crossing, `below`
  lasts until G > delta, whatever made it `below`.
- **W-g. Cases the rules have no branch for** [D]: a trial at c_p that is refused (a slot seeded at 1e-9 is refused below 1e-12, F7-refresh 3.2, so a very short trial right after an appearance can fail); one-sided functions (`slot leaves`, `empty`), which are never `below`, so that at the "longest solvable length" rule 2 says "no
  event" where the note's one-sided locator says "event" (this document claims precedence over the note: exempt them by name); the yes/no functions; an end for the halving (the author's script stops at tau_loc, the text does not; the note's cap of 60 solves is not cited).
- **W-h. Band of a function that reads algebraic columns.** delta uses the tolerance of the (re-)initialisation, but rules 2 and 3 read states of the step corrector. If that is looser (the note ran 1e-6), a function at rest on its limit leaves a band of 10 phi by noise and fires. [D] Take the larger of the two tolerances. Q-S0-2 asks
  about the factor, not about this. Also needed: slope times tau_ev below delta, or a grouped crossing is still `armed` at t* and fires twice.
- **T-2. "None of its functions starts in a band except the function that has just fired"** (section 4, Q1.A13). Case (e): at a's group b has G = 5e-13 and has not fired; it is in the band for every delta above 5e-13. [M] R2 puts b's event at 0.95 + 0 instead of 0.95 + 5e-13, that is 46 tau_loc away. The two groups, two `reinit` and
  the flag (from the first location) stay; an assertion on the located time of b would miss.
- **T-3.** Q5.R9 keeps the words "the rest points of the integrator with clamping anti-windup". Clamping is a usual name for the frozen integral, which 1.3 shows to have other rest points. Replace by "of a clamped integrator (state = out)" in the same edit. The card names the changes to 9.6 and Q5.R9, not the one to Q1.R10.
- **C4.** 1.4 says for `steady_at_t0` "the rate row gives r_0". True while saturated. In `tracking` the rate row is e = 0 and does not contain r; r_0 comes from the output row. A start output *outside* the limits has no rule or refusal.
- **FR-1, S3.** In double precision, in the order the law is written, u = 0.1 - 8.3e-17 [M], so a strict test opens `saturated_low`, not the registered `tracking`. The closure needs the tolerance the steady contract has (F6-WO7b-1), or S3 accepts both regimes.
- **FR-9.** A closed valve's F_q is exactly zero in the row, not after a scaled Newton step: 9895 of 100000 random (F_q, scale) leave an ulp [M]. Q1.R11 is an exact test, so such a port is not dormant. The build must assign the zero.
- **Text.** Section 2, falsifier: "9961 of the others" cannot be: 16681 - 10084 = 6597. The JSON counts 3364 (rise, then cross) + 6597 (never) = 9961; the first group is part of the 10084.

## The derivations in brief

**C1.** out = clip(u) and dr/dt = e + (tau_i/tau_t)(clip(u) - u)/K are single-valued, since the added term vanishes at the limits, and piecewise linear in (r, pv), for both signs of K and every tau_t > 0 [D]. Rates of both regimes at the limit agree to 1.6e-14 (scaled) over 200000 states [M]. *Conditions, two of them
unstated:* existence and uniqueness need the plant Lipschitz in its **state** as well as in out, and pv a Lipschitz function of the state (a `valve` outlet at a phase change is neither: 3.2's own counterexample); the statement is local in time. "Stays crossed" needs du/dt not zero at the crossing, and holds for a time of about
2|du/dt|/max|d2u/dt2|, not for good. The document's "not claimed" line covers the number of crossings.

**C2.** f(out) = u(out) - out. A regime closes iff f has a root (`tracking`), f(out_max) >= 0 or f(out_min) <= 0; if both end conditions fail, f changes sign, so one always closes. K dpv/dout > -1 makes f strictly decreasing: exactly one. If both saturated regimes close, f(out_min) <= 0 <= f(out_max) gives a root, so
`tracking` closes too: the tie rule always returns exactly one **regime**. [M] 60000 random piecewise linear plants: no state without a regime, no tie of the two saturated regimes, no failure of uniqueness under the condition. *Conditions:* pv is one continuous function of out on the whole interval (one branch of the
algebraic block). The condition is sufficient, not necessary (15056 plants violate it and are unique), and the text says no more. Outside it `tracking` may have several roots (16625 plants): the rule fixes the regime, not the state. The counterexample (0, 0.5, 1) is right.

**C3.** Saturated rest: u = out_lim + (tau_t/tau_i) K e, so u >= out_max iff sigma e >= 0; r is unique in each regime (-1/tau_t) [D]. This is Q5.R9 for every tau_t > 0. One rest point per plant in 100000 of 100000 with K dpv/dout > 0 [M]. *Condition:* strict. 1.2 calls K dpv/dout >= 0 negative feedback; at 0 with pv = sp every out is a rest point.
Frozen integral: every r beyond the limit is at rest whatever e is, provided the plant is at rest. u = 1.1 and release at 57.5364 s reproduced; frozen at the limit: 24960 without and 24921 with two regimes of 200000 (own sample; 1/8 each). TX-7S under the law: crossings at 58.7976 and 204.5879 s, two [M].

**C4.** S1 to S8 are exact in rational arithmetic, the `direct` row and the signs of the saturated rate included (0 mismatches) [M]. r_e = -62.5 and the r_0 formula hold [D].

**C6.** In (F_q, n_q,i, h_q) the block is [[1,0,0],[-X,I,0],[0,0,1]]: determinant 1; P, u and P_q occur only outside it, so F_q = 0, P = P_q, u = 0 change nothing; with R_q empty it is the identity [D]. F_q is the right watched quantity: with u = 0 it is zero at any P - P_q. "Never reaches zero": all outlets of the vessel are valves,
P_q > 0, no negative feed; the content tends to P_q V/(R T) [D, M]. One `pump` on the same vessel breaks it.

**C7.** Own state from TX-registration 3.4 (bubble point at 357.8571 s) and own linearised closures, without `f7_rulings.py`'s flash:

| Case | `valve_void` | `valve` | closed |
| --- | --- | --- | --- |
| vapour, flooded drum | +1.407e-5 | +0.05176 | |
| liquid, dew point 350 K (1.12503 bar, 38.66 mol) | +0.6596 | -1.8414 | +0.6596 |

All as in the document. In the dry drum the one-phase set is left too (d(sum x_i)/dt = +0.143 1/s), so neither set is admissible. *Condition 1:* "liquid forming under an open valve has no admissible set" holds only when the valve draws more than condenses. The growth is linear in the draw and changes sign at opening times capacity =
5.27 of 20 mol/s; at an opening of 0.2 it is +0.159. *Condition 2:* the level loop avoids the slide "at rest", as written, or whenever u <= out_min at level 0. Off rest it does not: water, 2 m3, sp = 0.5, tau_i = 200 s, K = -1, r still at its `saturated_high` value: u = +0.5 at level 0, and the liquid is gone in the first step (own
step loop, CoolProp); K = -2 (the example) gives u = 0 and grows [M]. The document should give the parameters of its liquid case (TX-4's mixture, 1 m3, liquid outlet 20 mol/s at 1e5 Pa against 1 bar, vapour in equal to vapour out).

## Coverage

- **Statements:** about 95 of about 105 in sections 1, 2, 3.1, 3.2 and 4. Section 3.3 is outside the brief; its two steady states were recomputed and agree (P 9.97058 and 9.81102 bar, valve 0.504933 and 0.705946).
- **Quotes:** the sentences replaced in Q5.R9, Q1.R10 and `target-architecture.md` 9.6 read as quoted. Cited originals agree (Q1.R8, Q1.R11, Q1.A11 (b), TX-5, TX-7B, TX-9B, the overshoot of F7-refresh 3.3). D2.2 has no floor for event functions; Q9.R8 gives F7 the task to register one per kind (D2.3): cite it with D2.2.
- **Not decided:** the frozen switch counts 14, 116, 1128 (depend on the author's loop); the 12 phase events and the 287 s cycle; the 36 evaluations.
- **Not checked:** section 3.3's transient table, sections 5 to 7 except FR-1, FR-7 (W1 to W8 pass in the own version) and FR-9; bitwise equality of the tracking row (only that `std/pid.py` declares sp - pv); a run on repository code; claim 2's uniqueness in time with a controller inside an algebraic loop, which the document does not claim.
- **Logs:** `~/.cache/line07/d08f7c/`: `c1.log` (claims 1 to 4), `c5.log`, `c5_fix.log` (5, 8), `c6.log` (6), `c7.log`, `c7_slide.log` (7), `c9.log` (W1 to W8, steady states); each beside its script.
