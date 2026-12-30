# TX: the transient integrator, the dynamic units, co-simulation and the run kind `transient`

**Status:** design, 2026-12-25, work order LINE08-D08-TX (`architect`); section 3 in its second version (LINE08-D08-TX-R2) after `docs/reviews/LINE08-D08-TX-check.md`. Base: `wp/F7` at 4d70df1fa. **Reviewed** 2026-12-25 (`docs/reviews/LINE08-TX-review.md`, "the review"); its findings M1 to M5 and S1 to S9 are written in and marked (LINE08-TX-FIX). **Accepted with ADR 0083.**
**Amended 2026-12-26 after the first run with a property kernel (LINE08-D08-TX-R3, marked R3; corrected the same day after its check, LINE08-D08-TX-R4, marked R4):** the start step (2.5), the scale of a global error (2.2), the band's scale (2.6), the floor of a closure (section 3), the rows and checks that follow (7), order WO2c (9). What differs from an accepted text is **Proposed** (ADR 0083, Proposed Amendment 1). Section 13 lists the rulings.
**Judged by** `docs/derivations/TX-registration.md` ("the registration": cases TX-1 to TX-9B, TX-A1 to A18, C = 100). **Stands on** ADR 0066 with Amendments 1 and 2,
ADR 0065 D10, ADR 0067 D8 and D10, `F7-refresh.md` ("the note") section 3, `F7-rulings.md` R1 to R3, `F7-rulings-R3.md` ("R3"). Register R-1297 to R-1309. Work orders: section 9.

**In scope.** A BDF integrator of order 1 to 5 with error control inside F7's step loop; its options; `std.flash.dynamic` and `std.pid.dynamic`; one form of co-simulation; the run kind
`transient` with result, certificate, checkpoint and resume; decision records and `forced_replay`.
**Out of scope.** Emptied vessels that stay in the run, refill, wall and rotor holdups (X26); vented tanks (X25); reactors with holdup (X13 and later); delays; iterated or extrapolated co-simulation;
a co-simulated child in another process; a bound on the global time error.

## 1. Premises judged

A probe was written for this note: the integrator of section 2 in 200 lines, dense, on the rows of `tx_cases.py`, all nine cases (`~/.cache/line07/d08tx.nbUJ/probe.py`, `table.py`, `tx8.py`; scratch, not to be merged,
and not to be copied: TX takes its rows from the registration). It holds no property kernel. Its numbers are quoted as "probe".

| # | Premise | Finding |
| --- | --- | --- |
| **P1** | ADR 0066 A-8 (`0066:467-472`): "The accepted holdup is taken from its own row ... to roundoff, at every order and at every corrector tolerance". Built at `corrector.py:171`, `:243` | **Fails, on the holdup and not on the closure.** `x_c := (F_r(x) - psi_r)/a` multiplies the error of the other columns by abs(dF_r/dx)/a, about h times the row's rate. On TX-6 (h up to 1e10 s) the radical B is lost and the run crawls or stops: 1732 steps at rtol = 1e-6 in the checker's integrator, no end after 2070 steps in the probe, against IDAS's 586. The closure of the runs that end stays below 3e-13 (the 0.13 of this note's first version could not be reproduced). With the corrector's value alone: 429 steps, but closure 5.0e-8, above the band of 1e-10. Section 3 has the repair. A-8 is signed, so the repair is an amendment (ADR 0083 D3) **Corrected 2026-12-26 (TX-WO1b-17):** false is "at every corrector tolerance"; with F7's corrector at 1e-13 the signed rule ends in the same 436 steps with 2.4 times the Jacobians (ADR 0083, correction under D3). |
| **P2** | TX-A3 (`TX-registration.md:300`) judges location at tau_loc = 1e-14 (abs(t) + abs(h)) "on the step's own interpolant". Built: the step is solved again at the trial length (A-10, `0066:482`) and `c_loc_algebraic` = 1e-10 (`dynamic_policy.py:59`) | **Contradiction.** The registration itself says that a P solved again breaks this band (`:72`). Probe at 1e-14: abs(g) is 1 to 21 times abs(dg/dt) tau_loc, band 10; at 1e-10 it is 0.27 times. ADR 0083 D5 restates TX-A3 with the locator's own tau_loc. It allows 10 tau_loc: 4e-6 s at t = 4000 s, where the first text allowed 4e-10 s. TX-A2's band at rtol = 1e-8 is at least 340 times that over the set's events (TX-4, `vapour_vanishes`; 3.4e3 times one tau_loc) (S6) |
| P3 | "Q1.A11, A12 and A13 are re-run on TX's integrator" (`TX-registration.md:318`) | A-5 (`0066:454`) moved Q1.A11 (a), (c) and the wall of Q1.A12 to X26. TX runs Q1.A11 (b) and Q1.A13 |
| P4 | A formula of order k reads k rows (`formula.py:53`, `trials.py:85`, `stepper.py:171`) | A fixed leading coefficient reads k + 1 rows from order 2 on, and order selection k + 2. Interfaces change, no schema: the note already allows 7 rows (`F7-refresh.md:405`) |
| P5 | TX-A7's gross is abs(initial) + abs(final) + the sum of abs(integral of each flux) (`TX-registration.md:258`) | `Ledger.throughput` (`ledger.py:96`) adds h abs(f) per connection and the net of all terms that are no connection. The product uses its own number, the tests the registration's: section 3, "Gross". The product's ledger does not change |
| P6 | Co-simulation is "consistent with ADR 0008 Amendment 1" | Amendment 2 X11 excludes it (`0008:788`). The user reversed that (R-923) and left the revision of D2.3 to TX's ADR: ADR 0083 D8 |

**What the probe gives with sections 2 and 3** (second version; `~/.cache/line07/txr2.95P6/p3.py`; E/rtol; accepted steps; IDAS's steps from the registration; band 100; closure: the worst over all accepted steps):

| Case | rtol 1e-4 | 1e-6 | 1e-8 | IDAS steps | Closure, worst |
| --- | --- | --- | --- | --- | --- |
| TX-1 | 1.12; 54 | 0.43; 99 | 3.54; 171 | 62, 212, 292 | 1.2e-13 |
| TX-2 | 1.92; 66 | 2.03; 126 | 10.8; 225 | 77, 153, 233 | |
| TX-3 | 4.70; 33 | 7.36; 64 | 5.23; 123 | 35, 74, 220 | |
| TX-4 | 2.64; 149 | 5.54; 290 | 11.4; 534 | 174, 411, 752 | 8.3e-13 |
| TX-5 | 1.03; 22 | 3.76; 38 | 3.98; 67 | 42, 60, 104 | 0 |
| TX-6 | 1.56; 267 | 1.35; 444 | 3.19; 869 | 257, 586, 1144 | 3.7e-12 |
| TX-7B | 1.61; 119 | 1.11; 217 | 8.04; 363 | 117, 207, 382 | |
| TX-8, with 100 restarts | 0.004; 1000 | 0.30; 1262 | 5.61; 2135 | 1100, 1362, 2105 | |
| TX-9B | 5.36; 168 | 4.47; 332 | 7.29; 624 | 179, 418, 854 | 2.8e-13 |

At rtol = 1e-10: TX-4 31.6 with 1011 steps, TX-6 7.61 with 1798, TX-9B 31.1 with 1110; closure at most 7.8e-13.
*Remark of 2026-12-29 (TX-WO8d):* since then psi is summed by the differences to the newest row (section 16.1, (e)). It moves the last digits of every row of `bdf.variable`, and with them some step counts by up to 6. The closures quoted in this document before section 16 are of the plain sum; those of now are in part TX-WO8d of `docs/TX_DECISIONS.md`.
TX-1, 2, 5, 7B and 8 were run without the algebraic start slope of 2.5, the others with it. The order table (TX-A4) is met at 6e-14 or better in all 15 entries, band 1e-12. Event times: at most 1.7 rtol tau_e, 7.6 at rtol = 1e-10, band 100.
So **C = 100 stands** (O-TX2) and TX-A4's band stands (O-TX4). What the probe does not show: the noise of property kernels, phase sets by kernel, documents.

## 2. The integrator, `bdf.variable` version 1

Method: the fixed-leading-coefficient BDF of Brenan, Campbell and Petzold (1996, chapter 5) with the order and step rules of DASSL and IDA (Hindmarsh and others 2005). Cited, not derived.
What is ours is the form: **everything is computed from the stored rows `(s, x, X, q)`** (s: the time since the last restart, 2.1; X: section 3), never from a carried difference table. So the rows are the whole memory, and a restart from them is bitwise.
Cost: a few combinations of at most 7 vectors per step, nothing beside a property evaluation.

### 2.1 Formula and predictor

Rows j = 0 (newest), 1, ..; s_new = s_0 + h; psi_i = s_new - s_{i-1} for i >= 1, so psi_1 = h; alpha_i = h/psi_i.
Let l_j be the Lagrange polynomials over the newest k + 1 rows.

    predictor     x^P = sum_{j=0..k} l_j(s_new) x_j
    a = gamma_k / h,   gamma_k = sum_{j=1..k} 1/j
    w_j = l_j'(s_new) - a l_j(s_new),  j = 0..k;       at k = 1 exactly w = (-1/h), one row

These are the `a` and `w` of `StepFormula`, `a + sum w = 0`; the ledger uses them unchanged. `StepFormula` stays; `HistoryRow` gains `own` (X, one value per differential column) and `s` in place of `t`. `Integrator.formula(h, ages)` is given up to `rows` rows, a new member of `Integrator`: 1 for `bdf.fixed1`, 7 here.
The loop keeps at most 7 rows. The formula of a step of any length c reads the same rows, as event location needs.

**Time since the restart (M1).** A row holds s, the time since the last restart; `RunState` holds `t_r`, the global time of that restart. Every length, age, weight and the floor of 2.4 is formed from s. The global time t = t_r + s is formed afresh for each use, and only for time inputs, for the instants of stops and events, and for output.
*Why:* after a jump of an input h_0 can be far below one ulp of t. Chain A, B, C with k_2 = 1e7 1/s, k_1 jumping at t = 1 s, rtol = 1e-10: h_0 is about 1e-18 s, t + h = t, the ages are equal and the Lagrange weights divide by zero (the review, `b.py`; also k_2 = 1e11 at rtol = 1e-6). With s in the rows its 8 repeated cases end, closure at most 8.6e-12.

- *Restart at a stop T* (breakpoint, exchange). The stop is met at s = T - t_r, and the new t_r is T itself, not a sum. The next stop is the first one above t_r, looked up once per segment and never by comparing a rounded t.
- *Restart at an event* at s*. The new t_r is t_r + s*, **rounded once per restart**, at most half an ulp of t: 5.8e-11 s at t = 6e5 s; 1e5 such events in a week add at most 6e-6 s. Steps, breakpoints and exchanges add nothing. The error moves later time inputs against the state by that much; it touches neither the formula nor the closure.
  If the rounded sum is not below the next stop, the event is at the stop, in one group with it. Two restarts may have the same rounded t: the order of the rows decides, not t.
- *The h of the formula is s_new - s_0 as stored,* not the number that was asked for, so ages and weights belong to the rows exactly. The slope row (2.5) has s = -h_0.
- *The checkpoint* stores t_r and the s of every row as two numbers, never their sum. A trajectory row has both t and s (section 7).
- *`bdf.fixed1`* uses the same rows. Its formula does not read an age, but a step that ends at a stop may change in its last digits. So WO1a makes this change in a commit of its own, after the commit that is bit-equal, and logs the largest difference in F7's numbers; F7's tests pass unedited.

### 2.2 Weights and norm

    w_q     = rtol abs(x_q) + atol_q,   x the last accepted state; atol_q: section 4
    norm(e) = max over the blocks b of  sqrt( mean over the columns q of b of (e_q/w_q)^2 )

Algebraic columns are included. This one norm serves 2.3, 2.4 and 2.5.

**Blocks (M3).** A block is a unit instance: its own columns and those of every connection that *leaves* it. `owner_of(<variable id>)` (`units_v2/binding.py:624`) gives the instance or the connection; for a connection the block is that of the instance at its outlet end.
*Feeds:* a feed is an instance, so the columns of the stream it sends out are its block and not the block of the unit it feeds. A constant feed has the norm 0 and dilutes nothing; a ramped one is tested by itself. A connection has no block, and neither has an instance without columns, such as a sink. An instance inside a template is a block of its own. Columns with neither owner form one block.
**A problem without units is one block:** that is the registration's weighted RMS norm, and all registered and probe numbers stand. The run problem carries one block index per column.
*Why not the mean over all columns:* a flowsheet with a quiet remainder gets a looser test on its drum. Measured (the review, `c.py D`), E/rtol when constant columns are added, band 100:

| Constant columns added | 0 | 60 | 1000 | 10000 |
| --- | --- | --- | --- | --- |
| TX-4, rtol 1e-8 | 11.4 | 28 | 114 | 390 |
| TX-9B, rtol 1e-8 | 7.3 | 22 | 110 | 250 |
| TX-9B, rtol 1e-6 | 4.5 | 9.5 | 51 | 125 |

**The scale of a global error (R3; TX-WO2b-4).** The test keeps the error that step n makes in column q near or below w_q = rtol (abs(x_q) + s_q), s_q = atol_q/rtol, with the x_q of that step. The global error is the sum of these, each carried on by the problem.
A column that forgets nothing (a holdup, an integral) still has what was made when it was largest; a column that forgets has less. So the unit in which `rtol` says something about column q at time t is the largest weight so far, over rtol:

    S_q(t) = s_q + max_{t' <= t} abs(y*_q(t')),      E_S = max over the grid times and the columns of abs(y_q - y*_q)/S_q      y*: the reference

**A run of a flowsheet without registered scales is judged by E_S <= 100 rtol.** The cases of the registration, TX-4 and TX-9B as flowsheets included, keep their `scales`. In words S_q is the *usual size* of a quantity: its nominal plus the largest value it has had.

| at rtol = 1e-6, over rtol | over s_q alone | E_S |
| --- | --- | --- |
| cubic drum, against its run at 1e-10 (rtol 1e-4; **1e-6**; 1e-8) | 37; **177**; 77 | 1.4; **6.6**; 2.9 |
| the eight registered cases without TX-8, largest (1e-6; 1e-8) | 8.0; 14.7 (registered scales) | 5.8; 5.1 |
| the registered mutations, smallest of 12 (TX-6) | 2.3e3 | **1.5e3**, 15 times the band |
| drum, duty 0.1 % off; valve capacity 0.1 % off | 2.8e3; 1.5e4 | 248; 510 |
| drum, order 1 only; error test 100 times too lax; 10 times | 4.5e3; 7.1e3; 1.2e3 | 152; 246; 46 (passes) |

So the band of 100 on E_S still refuses a fault of 0.1 % and a test that is 100 times too lax. *Rejected:* s_q alone, as WO2b read it: a loop at 100 bar with a nominal of 1 bar could not pass at an accuracy that the weights never promised, while U of the drum (nominal 1e7 J, at most 4.5e5 J held) passes with 22 times its own error.
*An enthalpy or an energy (R4)* has a zero that is chosen, and its size includes the distance to it. The weights include it as well, so this is what a run promises, and it is **kept**; but such a column cannot refuse a fault by itself. Drum, duty 0.1 % off: h of the drum has 248 rtol, and 4.7 when its reference state is moved by 1.6e7 J/kg (water's enthalpy of formation); the pressure (103) and the duty (123) still refuse it.
**So a run that is judged by E_S is judged also on the temperature of every opened point,** with s_T = 300 K: a temperature has a zero that nobody chooses. It is no sharper on this fault (0.034 K, 45 rtol, which passes), but it closes the hole: 100 rtol of h with the far reference are 1600 J/kg, about 1.6 K here, and 100 rtol of T are 0.08 K. Sound run: 1.2e-3 K, 1.7 rtol. *Rejected:* the size of the change since the start for h and U: the weights do not control it, so a sound run with a far reference could fail; another weight for energies: it changes D1 (signed) and every registered number.
The value at t in place of the largest so far: a vessel that drains at a constant rate keeps its error while its content goes to 0. The value without s_q: the level of the drum 0.4 s after the liquid appears has 802 rtol of itself, and no weight controls that.

The largest block mean is never below the mean over all columns, so the test is never looser than the registration's, and `rtol` means the same in every flowsheet. *Rejected:* the largest single column (no probe number would stand), and the mean over all columns as in IDA.

### 2.3 Corrector

1. Start at x^P, clipped to the lower bounds (as today); after an event beyond which only the new set evaluates, at `RunState.beyond`. If it fails there, once more from the last accepted state (as today).
2. The step operator's Jacobian is evaluated **once per attempt**, at the start, and factorized once (ADR 0004 options). Newton uses that factor for the attempt. **No matrix is kept across attempts or steps.**
3. Iterate at most 4 times. `d_m` = norm of update m, `rho = d_m/d_{m-1}`. Converged when `d_m min(1, rho/(1-rho)) <= 0.1` (from the second update; the factor is 1 for rho >= 0.5), or `d_m <= 1e-5` at the first update, **and** the row test of section 3 holds. `rho > 0.9` with d_m > 0.1: not converged.
   Not converged after 4: one new Jacobian at the present iterate and 4 more iterations; then the refusal `not_converged`, or `balance_row_not_closed` when only the row test failed at the last iterate.
   *The limit 0.1, not 1e-4:* an update between the two that no longer shrinks is rounding. With 1e-4 the first steps after an event at rtol = 1e-10 (1e-10 s at t = 2400 s, row residuals 1e-17) were refused until the length collapsed: that, and no ledger rule, stopped TX-9B at t = 2417.9 s and TX-4 at 2490.8 s. With 0.1 both end.
   *An algebraic row over its own tolerance, that of a held solve, counts as not settled (R-1453, 2026-12-29):* the state gets a further update; an update that does not halve the excess asks for the other Jacobian of the attempt, and where that one does not halve it either, what is left is rounding and the state is taken.
4. Bounds, blocked columns, flushed traces and `held_back` stay as built (`_moved`, `_closed`, `_flushed`, `_held_back`): a step that was shortened at a bound is never the last one.

*Why no matrix across steps.* TX-A12 asks a bitwise resume. A kept matrix would have to be stored, or dropped in the running job at every checkpoint, so that the checkpoint cadence would move the trajectory more than it does now. The probe needs 1.0 to 1.4 Jacobians
and about 2 updates per step, against at least 3 Jacobians per step of the built corrector. *Rejected:* IDA's rule (keep until a changes by 25 %). It can come later as version 2 of the integrator, if a profile shows that Jacobian plus factorization
take more than half of a run; WO2 logs that share. *Rejected:* a new Jacobian per iteration (today): twice the cost for no digit.

### 2.4 Error test, order and step

With D_m = x_new - (polynomial through the newest m past rows at s_new), so D_{k+1} = x_new - x^P:

    test       M norm(D_{k+1}) <= 1,   M = max(alpha_{k+1}, abs(alpha_{k+1} + sum_{i=1..k} alpha_i - gamma_k))
    T(j)     = (j+1) sigma_{j+1} norm(D_{j+1}),   sigma_{j+1} = j! prod_{i=1..j+1} alpha_i,      j = k, k-1, k-2
    T(k+1)   = norm(D_{k+2})

*Lower order*, looked at before the test: k > 2 and max(T(k-1), T(k-2)) <= T(k); or k = 2 and T(1) <= T(2)/2.
*Test failed:* first time at this step: the lower order if indicated, h times clamp(0.9 (2 e + 1e-4)^(-1/(k+1)), 0.25, 0.9), e = T(k)/(k+1) at the order taken; second time h/4; from the third on order 1 and h/4. A refusal `not_converged` or `singular`: h/4, same order.
*After an accepted step.* Starting phase (after every restart, until the first failure, lowering, or k = 5): order + 1 and 2 h each step. Else: lower if indicated; raise only when k < 5, the last k + 1 steps had this k and h, and k + 2 past rows exist:
at k = 1 if T(2) < T(1)/2; else lower if T(k-1) <= min(T(k), T(k+1)), raise if T(k+1) < T(k). Then with e = T(j)/(j+1) at the new order j and r = (2 e + 1e-4)^(-1/(j+1)): r >= 2 gives 2 h, r <= 1 gives h clamp(r, 0.5, 0.9), else h stays.
*k + 1 equal steps before a raise is kept.* The review recalls, without looking it up, that DASSL and IDA wait for k + 2; the probe's and the review's numbers stand on k + 1.
*Doubling rule.* At a new order j >= 3, r >= 2 gives 2 h only when at least j + 1 steps were accepted since the last doubling; else h stays. The starting phase is exempt (its growth, 7e3 times rounding, comes once per restart). Reason: section 3, "Rounding".
*Limits.* `h <= h_max`. A stop (breakpoint, exchange, horizon) nearer than h is met exactly; nearer than 2 h, h is half the way. After refusals the smallest length stays 2^-30 of the attempted one.
**Too short (M1):** a length below 2^-48 s_0 (16 to 32 ulp of s_0, so that s_0 + h holds h to 3 %) or below 1e-300 s is not attempted; the run ends `time_step_refused(step_too_short)`. Directly after a restart s_0 = 0 and only the second number counts. The first number is derived, not measured: WO1b logs the smallest h/s_0 of every run.
**The state stands (R-1433, 2026-12-28).** A step with s_0 > 0 that was made of a longer one which the model refused (`domain`, `below_bound`), that holds no event, and whose x is bit for bit that of the row before, is not accepted: the run ends `time_step_refused(step_too_short)`. Every longer length from there starts from the same state and is refused again, while s goes on by lengths that can be above 2^-48 s_0. Not for the first step after a restart (s_0 = 0): the slope row is laid for its length, so the next attempt has another history. Not after the error test or `not_converged`: a shorter length can pass those at a state that does not move.
More than `max_steps` accepted steps end the run `time_step_refused(step_limit)`.

**Which trials are tested.** The full step, before its watch functions are read; and the longest valid trial that `_refused` accepts without a complete step behind it. A step that ends at a located event inside a step that has passed is not tested again: it is shorter, at the same order and history.

### 2.5 Start and restart

A restart follows t_0, a breakpoint, an exchange and every group with an action. At the state x_0, in the set in which it was solved (when the next step is made in another set: "Start step" below comes first):

1. Slope of the differential columns: `F_r(x_0)`, evaluated when x_0 was solved and kept with it (R3: at t_0 there is no step that ended there, and a component that enters then ended the run with an untyped `DomainError`).
   **The state x_0 of a held solve (R7; TX-FIX-A-11).** K03 ends a held solve on the residual, 1e-10 of the row, and the steps end on the update. In a vessel full of liquid a residual r of the volume's row is a pressure error of r/kappa: 5.6e-11 left over was 19 weights of P at rtol = 1e-8, the first test read that jump at every length, and the run ended `step_too_short`. *The rule:*
   under `bdf.variable`, at t_0 (specified or steady start) and after every held solve, one Newton update is made from the solved state with the held operator's own matrix there (the differential columns stay, bit for bit). If its norm (2.2) is at most the corrector's limit, 0.1, it is dropped and the state stays as it was, bit for bit. Else the updates go on, a new matrix each, until one is at most 0.1, at most 4; a bound that cuts one short, or a state that does not evaluate, ends them at the last whole iterate.
   The slope, the index check, the readings and the row in the trajectory are of the state after it. *Measured, TX-9B at 43 tolerances* (21 within 1 % of 1e-8, 11 around 1e-9, 11 around 1e-7): without it 3, 6 and 0 end `step_too_short`; with it none, and one update more was enough every time. *Rejected:* a start step after a declared event (the cause is no jump of the model's: it would leave the wrong P in the trajectory as the solved state); a tighter tolerance of K03's residual (other rows cannot reach it, and it is one policy for all run kinds).
2. Slope of the algebraic columns: one solve with the *held* operator's Jacobian, right side the slopes on the differential rows and 0 elsewhere. Refused or singular: 0. It serves the predictor only, so an input's own rate is left out.
   Probe: with it 1 to 3 rejected steps per run of TX-4 and TX-9B, without it 10 to 13.
3. `h_0 = 1e-3 (next stop - t_r)`, or `0.5/norm(slope)` if that is less, or the option `h_initial`.
4. The history is two rows: x_0, and the **slope row** `(-h_0, x_0 - h_0 x', q_0 - h_0 q')` beside x_0 at s = 0, q' the two ledger rates. Order 1. If the first step is refused the slope row is made again with the new h_0.
   Both rows have X = x (section 3, rule 5). The row enters the formula from order 2 on. It satisfies the ledger's invariant (x - q is the same in every row), so closure is not touched. It is in a checkpoint like any row and never in the trajectory.

**Start step (R3; TX-WO2b-2, -3).** The set of the next step can differ from the set in which x_0 was solved: a phase appears and gets no held solve (R-1265); a set opens just past the event because the held solve went back to the old one (`Regroup._opened_past`); the kernel names another set after the first step; a component enters. Columns of the new or lost phase then jump at the instant
(the enthalpy of an outlet, a valve's flow), and the test of the first step reads the jump at every length: the run ends `step_too_short`, `not_converged` or `domain`. *The rule:*

a. `RunState` keeps with x_0 the value of every `phase_set` and `phase_routing` in which it was solved, and `F_r(x_0)` there. **The criterion is that these differ from the ones now open,** not that a phase is new. Where they are equal nothing changes, bit for bit. Regimes and zero forms are not in it: their groups are solved.
b. (R4) h_a is the h_0 of rule 3 from the slope at x_0. **One step of order 1 and length delta = 1e-3 h_a is solved from x_0 in the open set.** Refused for any reason, delta is doubled, up to and with delta_max = min(left/4, h_max/2), left: the time to the next stop. If none is solved, x_0 stays and the first step goes as before: its refusal takes the slot back, asks the kernel, or ends the run typed.
c. (R4) With x_d the solution at delta and x' the slope there (rule 1 and 2, in the open set, where they always evaluate), the restart state at s = 0 is

        x_0                  in the differential columns, with X_c = x_c and q of the restart
        x_d - delta x'       in the algebraic columns

   and the slope row is made with x'. So the line on which the first step is predicted and judged goes, in an algebraic column, through the solved point (delta, x_d).
d. (R4) h_0 follows from rule 3 with x', and is **at least 2 delta**. While no step from x_0 is accepted, no attempt is shorter than 2 delta: where the error test or the corrector asks for h < 2 delta, the start step is made again from x_0, with delta from 1e-3 h by doubling up to h/2; if none is solved, the run ends `time_step_refused(step_too_short)`. The search's own halving of a refused length stops at 2 delta.
   (R5) Each halving of the first step, to a length c, lays the slope row anew at s = -c, as rule 4 has it for every refused first step.
   A step to an event may end earlier: the full step was tested before its events were looked for. The second guess of these solves is x_d; the restart state is no solved state and need not evaluate.
e. The start step is not an accepted step: nothing is booked, no event is looked for in it (the first step begins at s = 0 and covers it), it does not count in `max_steps`, it is not in the history. Its solves count as solves. Its row in the trajectory: section 7.
   **An event before delta (R5; D08-TX-CHECK5).** Between s = 0 and the shortest length that is solved the run has no state, and a refused trial says nothing about the event's function. So where the location ends with a refused trial as its lower bracket, the event is **not located**: no instant is given out as if it were found. The bracket is (time of the last solved state before it, time of the shortest solved trial past it).
   Without an action the event gets a notice with these two times; two events with the same bracket are not put in an order. With an action the run ends typed, with the bracket: an action at an unknown instant changes all that follows. As R4 had it, N2 at 1e-7 mol/s with 1 kW recorded P0 + 300 Pa at 1.25 s where it is due at 0.28 s. The codes are those that WO2c registers.
   **Which event is located (R7, in place of "where the location ends with a refused trial as its lower bracket" as built; TX-FIX-A-3).** The search of an event (`two_sided`) ends with two lengths at most tau_loc apart: past at the upper one, and the lower one either solved and not past, or refused. **The event is located exactly where the lower one is a solved length (0, the last accepted state, counts as solved).** Nothing else is asked: not the other events' trials, not a refused length that this search met and passed. So the answer for an event does not depend on which other events are declared.
   As built, "the longest length tried below it is refused" was asked over all trials of the step, and the solved length of the first event made the second one "located", up to 0.24 s late, its action included.
   *The report* is unchanged: over all trials of the step, (the longest solved length below the next, the shortest solved length at which the event is past). It always holds the instant. An event that is not located belongs to the step **at whose end it is past**, also where that step was shortened for another event or for an outlet's flow that turns round, and it is reported once. With an action the run ends `event_location_failed`, and the run's record has the same two times (`unlocated`).
   *Rejected:* TX-FIX-A's proposal, "no refused length in the event's own bracket". It is right for one gap at the start of the step, but not for a refused range in the middle of one: the trial of another event can put the bracket's upper end below that range, and then the event is called located at the length where its own search ended, above it. With random refused ranges and 1 to 4 events it gave 911 wrong instants of 93919 (as built 3472; the rule 0; `r1.py`). A search on, inside the bracket, below a refused range: more instants, but only for refusals that no model has shown.
f. When a slot is taken back (`rejected`) and the set of x_0's solve is open again, x_0 and its own slope come back.

*What bounds the lag (R4).* Let z be an algebraic column, smooth in the new set. The restart state misses z(0) by e = delta^2 z''/2, or by delta z' where the slope solve was refused and x' is 0. The first step, of length h, is compared with the same line: D_2 = (h - delta)^2 z''/2, or (h - delta) z'. Hence

        abs(e) <= r abs(D_2),  r = delta/(h - delta) <= 1,        and norm(D_2) <= 2 in an accepted first step (M = 1/2)

So the bound does not rest on 1e-3, on h_a or on an unchanged slope: a lag that matters shows in the first test, and that test refuses. With z'' constant over the step, as every estimate of 2.4 assumes. **The exception (R5):** a column with a kink between 0 and delta, and straight after it, has D_2 = 0 and a lag that nothing bounds. Only the predictor reads the lag, so it costs iterations or a refused step and no digit of a solved state; nothing is built for it. At delta = 1e-3 h it is 2e-6 weights.
*What the first test sees.* In a differential column D_2 = h (y'(h) - y'(delta)) = (1 - delta/h) h^2 y'': at least half of what a normal restart shows, 0.999 of it at delta = 1e-3 h, and never 0 by construction, since h = delta cannot occur. The factor is not corrected: it is a factor of 2 in one step at worst.

*Measured (R4),* rtol = 1e-6, 1 m3 of liquid NH3 at 30 bar and 300 K, N2 enters at t = 0, horizon 5 s; P in weights:

| N2, mol/s; duty | delta (refused before it) | x_d late | left after c. | norm(D_2) of the first step | end |
| --- | --- | --- | --- | --- | --- |
| 1e-6; 0 | 0.020 s (12) | 8.1e-3 | 1.3e-6 | 7.8e-7 | 5 s, 7 steps |
| **1e-6; 1 kW** (R3 and as built: ends at 0 s) | 0.041 s (13) | **14** | **5.3e-7** | 3.9e-3 | **5 s**, none rejected; 30.0521 bar, `bdf.fixed1` at 1 s 30.0519 |
| 1e-6; 100 kW | 0.020 s (12) | 707 | 4.4e-4 | 0.10 | 5 s, 1 rejected |
| 1e-7; 1 kW | 0.66 s (17) | 225 | 5.7e-5 | 0.98 | 5 s, none rejected |
| 1e-7; 0 | none up to 1.25 s | | | | typed, `reinitialisation_failed`. R3's "to 5 s" was one step over the whole horizon that nothing tested |
| 1e-7; 100 kW | 1.25 s | | | refused | typed, `step_too_short` |

(R5) The two typed ends depend on which lengths delta are tried: for 1e-7 mol/s without duty one between 0.19 and 0.86 s is solvable. They are logged and are **no pass criteria**; the rows that reach 5 s are.
The refused start steps cost 0.02 s each. Without x_d as second guess the first of these runs needs 16 steps with 4 refusals in place of 7 with none.

**Correction (2026-12-27, TX-FIX-A).** These runs had the factorization's rounding of absent components in them, 3e-24 mol, and steps were refused by it (R-1391). What is the model's: the flash drops a bubble of 1e-12 of the contents or less, so no step is solved below 1.87e-8 mol of N2 over the feed (0.0187 s at 1e-6 mol/s, 0.187 s at 1e-7, 1.87 s at 1e-8), and every longer one is. The table without the rounding:

| N2, mol/s; duty | delta (refused before it) | x_d late | left after c. | norm(D_2) of the first step | end |
| --- | --- | --- | --- | --- | --- |
| 1e-6; 0 | 0.020 s (12) | 8.1e-3 | 6.1e-7 | 1.5e-6 | 5 s, 8 steps |
| 1e-6; 1 kW | 0.020 s (12) | 7.1 | 9.7e-7 | 9.8e-4 | 5 s, 7 steps |
| 1e-6; 100 kW | 0.020 s (12) | 707 | 4.4e-4 | 0.098 | 5 s, 1 rejected |
| 1e-7; 1 kW | 0.33 s (16) | 113 | 1.3e-5 | 0.25 | 5 s, none rejected |
| 1e-7; 0 | 0.33 s (16) | 0.013 | 9.3e-8 | 2.8e-5 | **5 s**, 4 steps |
| 1e-7; 100 kW | 0.33 s (16) | | | 25, refused | typed, `step_too_short` |
| 3e-8; 1 kW | 0.66 s (17) | 225 | 4.9e-5 | 0.98 | 5 s, none rejected |

What no longer holds in the text above: that 1e-7 mol/s without duty ends typed, and that its end depends on the lengths tried (it ran at one between 0.19 and 0.86 s because of the edge at 0.187 s, and was refused above it by the rounding); that the second guess x_d saves 9 steps and 4 refusals (without it the first two runs are the same). The typed end at 1e-7 mol/s and 100 kW is the model's: the first test asks for a step shorter than the edge allows. 1e-8 mol/s ends typed at a horizon of 5 s, since the edge is past a quarter of it, and runs at 20 s.
In e., N2 at 1e-7 mol/s and 1 kW has its event at 0.281 s, located, since the edge is before it; the rule for an event before delta has its case at 3e-8 mol/s (due at 0.29 s, bracket 0 to 0.622 s). The drums, the boiling water and the heater did not move: their refused lengths are the same with the rounding and without it (`docs/TX_DECISIONS.md`, TX-FIX-A).

*Rejected (R4).* R3's rule, x_d itself as the restart state: P 17 weights late, and at h_0 = delta the first step repeats the start step. Ending the run where delta is lengthened: that ends runs that are sound (the table). A solve at 2 delta besides, to extrapolate: one more solve per change of set for what the slope gives. The start step as an accepted step that is booked: no lag at all and no row of its own, but then it needs an error test of its own, since the line through x_0 has the jump in it. Lengthening by 10: delta up to 10 times above the shortest that is solved, and the error of the first step 100 times.

*Why not a held solve (R-1265).* At the instant the new phase has amount 0 and the old set is past its stability band, so neither set passes: the solve cycled. The start step is that solve with M/delta in place of the hold, so the balance rows bring the contents off the boundary. *Why not only for a phase that appears,* as WO2b's trial had it: the jump is as large where a phase leaves. F7's own cases under `bdf.variable`, rtol = 1e-6:

| Case (`tests/f7`) | as built | with the start step (R3; R4 ends where R3 does, with as many steps or up to 5 fewer; the 1 m3 drum with 200 steps and 1 rejection for 376 and 178) |
| --- | --- | --- |
| water boils and collapses | ends `not_converged` at 7.4735 s | to 15 s, 0 rejected |
| drum of 1 m3 floods (vapour leaves) | ends `not_converged` at 361.52 s | to 400 s; `V~n` had jumped 9.2e5 weights |
| drum of 0.5 m3 floods, vapour comes back | ends `domain` at 181.34 s | to 240 s, three changes of set |
| `std.heater` on the liquid outlet of a drum, liquid appears | ends `step_too_short` at 1.1844 s | to 6 s, 1 rejected |
| cubic drum, liquid valve registered `void` | ends `step_too_short` at 11.0817 s | to 80 s, 0 rejected |
| cubic drum, liquid valve wide open (a slide, F7-WO6c item 5) | `event_chattering` | the same, as registered |

The other F7 cases of appearing and leaving phases, a routing that turns over and components that enter ran in both ways, and differ by at most 5 steps in 90.

*What it could hide.* A jump of the contents themselves: at a phase boundary h and P of the point are continuous, so a jump there means that the event was found late or that the wrong set opened. The start step would pass it silently, where the run as built stopped. So the group's record gets `jump` (R4): **for h and P of each point whose set changed, abs(restart state of c - x_0) in weights,** written when the first step is accepted.
The lag is not in it: what is left of the lag is at most abs(D_2) in that column, and one column of a block of n has at most sqrt(n) norm(D_2) <= 2 sqrt(n). So **above 10 + 2 sqrt(n) weights** (20 in a block of 25 columns; E's band is 100) the result has the notice `state_jump(<point>)` with the time, and no lag can cause it. The run goes on: what is wrong then is an instant, not a balance.
Measured: N2 into NH3, where nothing jumps, at most 4.4e-4 with 707 weights of lag taken off; cubic drum at most 6.7e-7 at rtol = 1e-6; flooded water drum 0.79. **One case is a jump:** the last bubble of F7's boiling water collapses at 7.4735 s in a full vessel, and P moves by 1.9e4 weights (0.11 bar, h by 5 weights), with the lag or without it. The event is found when a bubble is still there; this is what the notice is for (section 11). *Corrected 2026-12-29 (R-1453):* that jump was the corrector's: it took states with the volume row 5e4 tolerances open, so the old set had a state up to 2.5 ms past the collapse. With the row closed the collapse is at 7.47105 s at rtol from 1e-4 to 1e-8, P jumps by 4.8 weights at 1e-6 (0.08 at 1e-4, 337 at 1e-8, where a weight is 100 times smaller), and every one of these runs reaches 15 s.
**The limit stays (R7; TX-WO5-C).** What the location leaves is a fixed part of the contents (`leaving_fraction`, 1e-10 of the amount), and in a full vessel that is a pressure of its volume over kappa, whatever rtol is: TX-4 at rtol = 1e-6 has 2.2, 5.0 and 23 weights for kappa = 1e-9, 4.5e-10 and 1e-10 /Pa, and at 1e-8 453 weights, 0.5 Pa. So at a small rtol the notice is given on a run that meets its reference. It is still true: the pressure did change by many times the accuracy asked for. It is a fact of the run's record and no limitation of the certificate (section 7). WO6 gives with it the time, the point and the size in the quantity's own unit beside the weights; its words say that the run went on from the new state and that no balance is concerned. Its test: TX-4 as a document has none at 1e-6 and exactly one at 1e-8, `state_jump(drum#contents)` at 2490.82 s. *Rejected:* no notice (the 0.11 bar of the boiling water would go unsaid); a smaller `leaving_fraction` (it would have to be 4e-12, beside the flash's smallest bubble of 1e-12); the weights of rtol = 1e-6 at a smaller rtol (it contradicts A1-4; section 11).
*Events at such an instant* need no rule of their own; run on the cubic drum with the start step: an event with an action at the instant of the appearance is one group with it (held solve in the old set, then the seed, then the start step); an event on the column that jumps (`L~h` below 0) is located within tau_loc after the instant, about 1e-9 s, and its held solve in the new set converges; both with no rejected step. So the functions' memory stays the one of x_0.
*Resume (WO7).* Between such a group and the first accepted step the run also carries seeds, `past`, `beyond` and `unproven`. **A checkpoint that is due there is written after the next accepted step.** Then nothing of the start step has to be stored. A checkpoint at an exchange is taken before the group (section 6) and stays there.

*Rejected.* Leaving the enthalpy of a stream without amounts out of the norm: it covers one kind of column; a valve's flow that jumps is not covered. Leaving all algebraic columns out of the first test: the predictor reads x_0 for k + 2 steps more, and the pressure of a flooded drum would go unjudged. Accepting the first step untested: the same, and it hides a set that is wrong.

This removes the special case "one row". `StepSearch._check_empty`, which reads the line through two rows, gets the true slope.
**First step out of an empty volume (TXR-F4)** does not occur in 0.8, since the run ends at the drain (A-5). For X26: the T row's pivot is the content, so step 2 gives 0 and halving makes it worse; X26 passes `h_initial` at that restart so that the inflow brings more than `leaving_fraction` of
the smallest content the kernel accepts. A component that enters an existing volume (`_entering`) keeps its route, but (R3) looks further: with error control h_0 is 1e-3 of the segment or less, and what enters in it can be below the flash's reach, so no set is named and the run ends `domain`. It asks the kernel at h, 10 h, .. up to the next stop, and opens the first other set that is named; the start step then finds its own length. The iteration of that start step begins at x_0 with delta times the rate in the columns that enter. `tests/f7/test_composed_events.py` has the case of the table above; as built it ended `domain` at 0 s. 1e-8 mol/s ends typed, as with `bdf.fixed1`.

### 2.6 What stays, changes, goes

| Module | Verdict |
| --- | --- |
| `formula.py` | `Integrator` gains `rows`, `HistoryRow` gains `own` and holds s in place of t; `BDF_VARIABLE` beside `BDF_FIXED1`, which stays as the harness of F7's tests, bit-equal but for the one commit that puts s in the rows (2.1) |
| new `control.py` | `StepControl`: order, h, the counters (steps at this k and h, steps since the last doubling, starting flag, failures); `judge(trial)` gives accepted or not and the next (k, h). `ImposedControl` takes a list of (h, k) from a decision record. `FixedControl` is F7's normal length |
| `corrector.py` | sections 2.3 and 3; bounds and refusals stay; psi is formed from `own`. `bdf.fixed1` keeps x_c = X_c, the signed rule. The per-iteration Jacobian stays reachable for `bdf.fixed1` as a setting, so that F7's pinned numbers do not move |
| `trials.py` | rows by `Integrator.rows`; the guess is the predictor; a trial carries x^P |
| `stepper.py` | `StepSettings.h` becomes a control; `_restarted` builds the slope row; a rejected step loops without a row |
| `search.py` | asks the control before the events; `below_bound` at order > 1 repeats at order 1 as built; the rest stays |
| `run_state.py` | holds t_r and the next stop, the restart's rates, the largest closure per column; R3: x_0 as solved, its rates and the set in which it was solved; R4: delta and x_d until the first step is accepted |
| `reader.py` | which columns an event reads, and which events are linear in them, from the structure; the band of a linear one at each state: see "Band" below (WO2d); `location.py`: `Memory` gets the band with the value |
| `regroup.py`, `watch.py`, `ledger.py`, `events.py`, `inputs.py`, `operators.py`, `index.py`, `opening.py` | stay, but for the lines that read a row's t |

**Band of an event that reads algebraic columns (S1).** R2 (`F7-rulings.md`, "Band") has delta = 10 phi, phi at least s_g (the function's scale) times the larger of the re-initialisation's and the corrector's tolerance; `reader.py:60, :84-92` takes the corrector's 1e-13. The corrector of 2.3 stops on 0.1 weights and has no such number. In its place stands the policy member `event_noise`, the band's number:

    phi / s_g = max(1e-11, 6e-3 rtol^2)          1e-11 up to rtol = 4e-5; 6e-11 at 1e-4; 6e-9 at 1e-3

Measured noise of the event functions on the drums (the review, `c.py N`): at most 2.6e-12 at rtol = 1e-6 and 1e-8, 5.8e-11 at 1e-4, 4.6e-9 at 1e-3. So phi covers the noise at each rtol measured on the drums, and R2's factor 10 is the margin above it. **Between them it need not (R5): 2.1e-8 of the size at rtol = 3e-5 in a water vessel at 138 bar,** see the end of "Band" below. No property kernel was in these runs: WO2 and WO5 log the noise again.
`bdf.fixed1` keeps its corrector and its 1e-13.
**The scale in the band (R5, in place of R3's and R4's; TX-WO2b-5).** The noise of a solved column is a part of its size, not of its nominal (table below). Above about 10 bar at rtol = 1e-4 the noise of a pressure can be larger than a band of 6e-10 bar. Only a function that is linear in the algebraic columns gets a scale that follows this:

    linear:   S_g(x) = max( s_g, sum_j abs(c_j) (abs(x_j) + s_j) )     j: the algebraic columns that g reads, c_j = dg/dx_j, s_j their nominals, x the state at which g is read
    other:    S_g = s_g                                                the band as signed (D4)
    phi = max( floor of the kind, event_noise S_g ),   band delta = 10 phi

**Linear** means (R6): the function is a sum of constants of the problem times algebraic columns, plus a part that reads no algebraic column. So c_j reads no column (a differential one neither), not the time and no parameter. In: P - 24.5 bar and any multiple, P1 - P2, level - a, sums of them, P - f(n), P less a set-point that is a parameter or moves in time.
**Out:** a holdup as coefficient (n level - a); a parameter as coefficient (k P - a: time inputs and discrete states are parameters, and the rule does not ask which of them move); abs(P1 - P2) - a and the larger of two pressures, although their second derivatives are 0 almost everywhere; powers, logarithms, quotients.
*Why this is sound where R4's rule was not.* For constant c_j, abs(g)/S_g is exactly the smallest change of the columns, each as a part of its abs(x_j) + s_j, that brings g to 0; not only to first order. (R6) Two conditions: the sum is at least s_g (below that abs(g)/S_g is smaller than the change and the band only wider), and the differential columns, the parameters and the time count as exact.
And delta moves with each column by at most e = 10 event_noise of what g moves with it: d(g + delta)/dx_j = c_j (1 +- e), e = 1e-10, 6e-10 at 1e-4, 6e-8 at 1e-3. (R6) **Along a run g + delta need not have the roots of g:** the parts of dg/dt can cancel while those of d(delta)/dt do not. What holds is weaker and is enough: where g + delta < 0, g is below 0 by more than its accuracy; and a root of g + delta without a zero of g lies where abs(g) = delta, so within e S_g or ten times the floor of its kind. What follows from it stands below, "What the band does not decide".
For the logarithm of a level c_j itself runs over ten decades, delta follows it and not g: R4's rule missed its falling events and fired at 11.08 and 83.80 s, where nothing passes.
*In the functions' memory* (`location.py`, `Memory`) the band is no longer kept. It holds the state and the value counted at the last firing (`rearm` = band at the state read + that value); `past`, `stepped` and `grouped` get the value **and the band of the same state**; from `in_band` the event is where g(x) + delta(x) = 0, both read at the trial. With a band that does not change every comparison is the one of today, bit for bit.
*How the structure is read:* from the twin of the event functions, J(x, p) = dg/dx, before any value. (1) J's sparsity says which columns an output reads: this replaces the derivative at the opening that `_algebraic_readers` takes. (2) J's own dependency pattern on x and on p (CasADi: `J.jac_sparsity(0, 0)` and `(0, 1)`; p has the time) says which entries of J are constants; an output is linear if all its entries in algebraic columns are.
(3) The constants are read once from one raw call of J, without `CasadiTwin`'s check for finite entries. A constant that is not finite makes that function "other". The expression document is not read: the outputs of units are functions and have none.
*What the pattern cannot see (R6): a jump.* The derivative of sign, floor, fmod and of a comparison is a constant in the structure, so P1 - 3 - (P2 > 25) passes for linear. By the definition above it is not. The grammar of expressions (add, mul, sub, div, pow, neg, exp, log, sqrt) cannot write one; a unit's own `event_functionals` are Python and can; no unit has one. **Nothing is built for it:** the accuracy of a function at its jump is not a matter of any band, and S_g is never below s_g, so the class can only widen the band of such a function. The rule for whoever writes a unit: an event function has no jump; what switches is a discrete state with an event of its own.
*A derivative that is not finite at the opening* (sqrt(level) - 0.01 of an empty drum) thus concerns nobody: no derivative is evaluated in a run. As built it ends the whole run with an untyped `TwinEvaluationError`. It is decided per function: one such event does not change the band of another.
*Who uses it:* the row corrector, `bdf.variable`. `bdf.fixed1` hands no nominals to the reader and keeps its band and its bits. *Resume:* nothing is stored; the state has it. *Cost:* one short sum per linear event per read, no gradient.

*What stays undecided, and is said.* An event whose memory is `in_band` at the last state gets the notice `event_in_band(<event>)`: "its function ended within the accuracy to which it is known; whether it happened cannot be said". It is still needed: 1e-12 (P - 24.5 bar)/bar is below what its kind can show, under every rule, and without the notice nothing tells the user. A contact that leaves the band upward has its record already (R2, "Touch").
*One criterion (R6): the memory is `in_band` at the last state, as built.* That is: the function ends inside its band, and the event has not fired since the function was last clear of the band, or since the opening. Then, and only then, an event is in doubt. A function that rests in its band after its event has fired, such as a pressure that a controller holds at the threshold, gets no notice: the event is in the record. *Rejected:* "inside its band at the last state, whether or not it has fired": it would say of a recorded event that it cannot be said whether it happened.
No notice either, and the guide says so: a crossing inside the band before the end of the run; a function that lay below its band until the band grew over it.

*What the band does not decide (R6; the check of 2026-12-26, `docs/reviews/LINE08-TX-check6.md`, sections 2 and 3). Accepted: each is within the accuracy to which the function is known.* The numbers are for P1 - P2 with both pressures between 160 and 91 bar at rtol = 1e-4, delta = 1.93e-7 to 1.10e-7 bar.
- **A crossing not deeper than the band is not counted.** Ten passes of +-1.5e-7 bar at 160 bar: no event.
- **A function that opens in its band can be counted once without passing zero,** when the noise or the band moves over it. At rest at -1.5e-7 bar while both pressures fall: one event. Every later event, and a first one of a function that opened clear of its band, has a true change of sign behind it if the noise is at most delta. This holds for any band, the signed one included, which has the same case at its own smaller width.
- **The order of two events is certain only if their zeros lie further apart than the larger delta/abs(dg/dt):** 1.2e-7 s at 1 bar/s and 1.2e-3 s at 1e-4 bar/s; six times less at the default rtol.
- *With an action* the first two are the same, and the action follows the event: a run that opens at the threshold of a relief valve can open the valve at once or not. No rule of its own, and no message at the opening: a function that opens in its band and then truly falls is the common case (the table's row "equal at the opening"), its event is right, and it is recorded with its group. The guide says to open a run clear of the threshold, or to give the action as a change at a set time.
*The limit of the other functions, for the guide:* "Write the condition of an event linear in the quantity: P - 24.5 bar, not (P/bar)^3 less a number. For a linear condition the program knows the accuracy, 1e-10 of the sizes of all quantities it reads (6e-10 at rtol 1e-4, 6e-8 at 1e-3), or ten times the floor of its kind if that is larger. For any other it takes that part of the nominal value of the condition's kind. At rtol 1e-5 or more and a pressure above about 5 to 10 bar a condition that comes to rest near zero can be counted on rounding, **once or more often and without a message**; five times in a row end the run (`event_chattering`).
A pure number is resolved to 1e-8: a level that rests at 0 and passes 1e-8 is not seen a second time. A multiple of the condition (1e6 level - 1) is resolved to 1e-10 of the level's size."

Cubic drum, liquid between 11.08173186 s and 57.10341739 s and again from 83.79836458 s; events recorded, rtol = 1e-6 (first line) and 1e-4 (second). For P - 24.5 bar, level - 1e-4 and level - 1e-6 the stored rows have as many crossings as there are events; no function has a false one:

| g | Band | Rising at, s | Falling at, s |
| --- | --- | --- | --- |
| P - 24.5 bar; the same times 1e6; times 1e-6; P less the outlet's pressure less 14.5 bar | linear | 44.868376683; 44.875707056 | 9.438971147 and 98.704296949; 9.409989018 and 98.660841567 |
| P less the feed's pressure, equal at the opening | linear | 52.990469641; 52.977808538 | 2.6e-8 and 81.236072192; 1.6e-7 and 81.236262890 |
| level - 1e-4 | linear | 11.393188595 and 84.089300099; 11.381403340 and 84.077175767 | 56.920480317; 56.923929379 |
| level - 1e-6; the same times 1e6 | linear | 11.084842910 and 83.801269663; 11.073022880 and 83.789166860 | 57.101589246; 57.104936015 |
| 1e12 (level - 1e-8) | linear | 11.081762969 and 83.798393634; 11.069942615 and 83.786291051 | 57.103399113; 57.106744805 |
| level - 1e-8, inside the floor of a pure number | linear | once, 3e-5 s late; the second is missed | missed |
| log10(level + 1e-12) + 4; sqrt(level) - 0.01 | signed | as level - 1e-4, to 1.1e-8 s | the same |
| level/(level + 1e-6) - 0.5 | signed | as level - 1e-6, to 2e-9 s | the same |
| cube root and cube of (P - 24.5 bar)/bar; tanh of 1e6 times it | signed | as P - 24.5 bar, to 6e-9 s | the same |
| 1e-12 (P - 24.5 bar)/bar | linear | none, `in_band` at the end | none, `in_band` |

With the signed band for all, one of these runs (1e-4, rising, 1.0e4 W in place of 1.4e4) gave the same table digit for digit. Events with an action at the instant of the appearance (P at its value there, `L~h` below 0, level - 1e-6) come once each with no rejected step.
*Two vessels at one pressure* (emulated: g is the pressure as the corrector leaves it less that of the same step solved out, in the water vessel that falls from 160 to 91 bar and rises again; S_g counts both pressures). Every event is false:

| rtol | largest noise | signed band; events | linear rule's band at 100 bar; events |
| --- | --- | --- | --- |
| 1e-4 | 5.3e-9 bar | 6e-10 bar; 1 | 1.2e-7 bar; **0** |
| 1e-3 | 9.3e-8 bar | 6e-8 bar; 1 | 1.2e-5 bar; **0** |
| **3e-5** | **2.9e-6 bar** | 1e-10 bar; 2 | 2.0e-8 bar; **1** |

**At rtol = 3e-5 neither band is enough, and this is not the scale but the number `event_noise`.** The corrector stops below 0.1 weights; what it leaves is what its last iteration happened to gain. Largest noise of an accepted state over its size in this vessel: 7.6e-15 at 1e-6, 6.6e-15 at 3e-6, **2.1e-8 at 3e-5** (138 bar, 2.384 s; phi/S is 1e-11), 1.4e-11 at 6e-5. So a law in rtol that is fitted to a few tolerances bounds nothing between them, and S1's table must not be read so.
One more iteration on the same state leaves at most 9.3e-15 at each of these four (R6: with a new matrix, TX-WO2e). At the default 1e-6 the number holds.
**One more update is built (R6; WO2d, `row_corrector.py`).** Where a declared event reads an algebraic column, each settled solve of `bdf.variable` gets one more update with the matrix it has; the state after it is judged again and is the one that is stored, booked and read. An update that is cut short, refused or does not pass is dropped, and the settled state stands.
It takes the largest noise of the pressure in the water vessel at 1e-4 from 5.3e-11 to 3.4e-14 of the size, and with it the signed band has no false event in the pair at eight of nine tolerances (TX-WO2e-2). **It is no promise in rtol:** at 3e-5 it leaves 9.2e-11, 9 times phi/S, and the signed band one false event. What an update leaves is a part of the error before it (1/230 there), so nothing bounds it between the tolerances that were run.
S_g's band there is 1e-10 of the size, just above the 9.2e-11: no margin is left. MEASURED (TX-WO2d-6): with S_g and the update together the pair has no event at any of the nine tolerances, 3e-5 among them; there the noise is under the band by a factor 1.09 only.
*What it changes for a run:* with such an event the digits are others than without it, within the accuracy, and steps may differ (solves -2.4 to +1.4 %, time -8 to +23 % over seven cases, TX-WO2d-10; one event time at 1e-4 moves by 4.9e-3 s, TX-WO2d-7). A run without one keeps its bits. *Rejected:* a new matrix at each state (+11 to +67 % time, TX-WO2e-5), or only near zero of an event (over the limits of cost, TX-WO2f-1). Section 11 has the question; the rule of scale is the same whatever the number is.
**The signed band does not end such a run: it counts one or two false events and goes on.** This corrects R3 and R4, which had `event_chattering`; no run of R5 met that end. In the same vessel at 1e-4, 24 thresholds from 94 to 137 bar, each with an action, falling and rising: 48 events, each once, with the signed band and with S_g. A threshold within 3e-8 bar of a turning point of the pressure is a touch with S_g and two events with the signed band; at 5.5e-8 bar of accuracy neither is wrong.

The noise, over the column's own abs(x) + s, the pressure and the worst algebraic column (as in TX-WO2-4: the accepted solution less the same step solved out):

| Vessel; pressure where the noise is largest | 1e-3 | 1e-4 | 1e-5 | 1e-6 | 1e-8 |
| --- | --- | --- | --- | --- | --- |
| cubic drum, two phases, 26 bar | | 6.1e-12 | | 1.0e-15 | 4.9e-13 |
| water, two phases, 2 to 5 bar | 7.6e-11 | 9.7e-12 | 1.1e-14 | 2.1e-15 | 2.0e-15 |
| **water, two phases, 58 to 92 bar** | **1.0e-8** | 3.1e-11 | 5.9e-14 | 3.6e-15 | 3.2e-15 |
| **water, two phases, 92 to 138 bar** | 4.9e-10 | **5.3e-11** | 1.8e-13 | 1.3e-14 | 6.6e-15 |
| cubic gas, one phase, 26, 120 and 250 bar | at most 1.5e-15 at every rtol | | | | |
| water, liquid only, 6 bar and 420 K; 150 bar | 5.1e-12; 3.0e-13 | 3.5e-12; 3.0e-13 | 7.5e-12; 3.6e-13 | 3.9e-12; 1.9e-13 | 7.1e-12; 2.5e-13 |
| **water, liquid only, 1.2 bar and 300 K** | 7.3e-11 | 9.9e-11 | 9.5e-11 | 1.5e-10 | **1.8e-10** |
| phi/S_g | 6e-9 | 6e-11 | 1e-11 | 1e-11 | 1e-11 |

*Two sources.* Up to rtol = 1e-4 it is what the corrector leaves. It follows the size: at 100 bar and 1e-4 it is 5.3e-9 bar, 9 times the band that the nominal gives, and under phi with S_g (by 1.1). At 1e-3 one run is 1.7 times over phi, inside the band by 6. All of this is for a linear function; any other has the nominal's band.
In a vessel **without vapour** it is the rounding of the contents times the stiffness of the liquid: about 5e-11 bar at 6 and at 150 bar, 4e-10 bar at 1.2 bar and 300 K, whatever rtol and P are. S_g covers it from about 5 bar up. **Below that it does not:** at 1.2 bar the band is 2.2e-10 bar. (R6) So it is at every rtol, the default included: 1.5e-10 of the size at 1e-6 is 3.3e-10 bar, and the band of a function that is not linear is 1e-10 bar there. No update takes rounding away. An event on the pressure of a full, cold vessel near 1 bar that comes to rest at its threshold can be counted on noise, and (R5) not always with a typed end. Section 11 has the question.

*Rejected.* R4's S_g at the state for every function (above). The derivative's change over x +- 1e-10 (abs(x) + s) as the test for "linear enough": section 11. A linear function with a parameter as coefficient let in when that parameter never moves: one more list to keep right, for a form that the user can write with a number. R3's S_g, taken once at the opening: at level 0 it is 4.3e11 for the logarithm, and the event is missed; P1 - P2 opened at 1 bar has 4 bar for good. The band of the last accepted state for the whole step: the first step out of level 0 would still have a band of 43. A cap on S_g, or S_g over the run's largest: a number that no function shares. The derivative at the event only: it is not known before the event is found, and arming needs one before. A larger number for all (2.5 times is enough at 26 bar and not at 100); leaving it (R2's factor 10 is the margin above phi, not a part of it).

**Cost limits of R3 section 3.** The limit 12 + ceil(log2(h/tau_loc)) does not depend on the order: a trial is one solve of the same formula at another length. h is the attempted length (200 s at t = 4000 s: 41). When tau_loc >= h, as in the first steps after a restart at a large t, the event is at the end of the step and no trial is made. Probe: 4 to 7 solves per event at c_loc = 1e-10; share of all solves 5 % in TX-9B, 3 % in TX-4, under the 20 % of R3;
TX-5 at rtol = 1e-4 reaches 21 % of 29 solves, which is noted and needs nothing. **The slide guard** (5 firings, each within 3 accepted steps) stays, but steps after a restart are short, so a slow cycle can escape it; `max_steps` is the backstop.
**Q-S0-1**: no search inside steps; TX-A2 passes on the whole set at rtol = 1e-4 in the probe. `h_max` is the user's remedy.

## 3. Holdups and ledger under a variable step and order

**The rule.** Every history row holds two values of a differential column c with balance row r: `x_c`, the corrector's value, and `X_c`, the row's own value. With a and w of the step (2.1), F_r at the last iterate x, G_r = sum_j abs(dF_r/dx_j x_j) from the attempt's Jacobian (without -a M):

    psi_r = sum_i w_i X_c,i                       the only place where X is read
    rho_r = F_r(x) - a x_c - psi_r
    X_c   = (F_r(x) - psi_r) / a + 0.0            so x_c - X_c = -rho_r / a
    q_new = (f - psi^q) / a                       both quadratures, from the same x (`Ledger.booked`, unchanged)

1. **State.** x_c is the last iterate and is not changed after it. The state, the predictor, D_m, the weights, the other rows, the watch functions, the output and the ledger's `end` use x_c. Algebraic columns have no X.
2. **At the bound first.** x_c on its lower bound: with the update still pointing below and rho_r not 0, the step is refused `below_bound` (repeated at order 1); with rho_r not exactly 0.0 otherwise, one more iteration; with rho_r = 0.0, X_c = +0.0. This is `F7-absent.md` section 3 rule 4 as built. X_c < 0 beside x_c > 0 is no refusal.
3. **Row test,** part of convergence: `abs(rho_r)/a <= 1e-11 (abs(x_c) + (abs(psi_r) + G_r)/a)` for every differential row.
4. **Underflow.** When an amount is assigned +0.0 (`amount_underflow`), x_c and X_c of that column become +0.0 in every history row. Else a formula of order 2 reads 1e-307 from an older row and asks for an amount that cannot be held (measured: stop).
5. **Restart** (2.5: t_0, breakpoint, exchange, event with an action): X_c := x_c in both rows; q goes on (R10: the integral of an interface begins at 0 instead, 16.3). The start step (2.5) moves neither x_c nor X nor q. A lowering of order or length is no restart and leaves X alone.
   This rests on the fact that **no event of 0.8 changes a holdup**: a group solves with the differential columns held (`regroup.py:263`), and `transfers` are refused (ADR 0066 A-5). An event that does change one (X26) must book the change in q at that instant. Else the closure keeps the whole amount for good: 1e-6 moved from A to C at t = 1 s gives 7.9e-7 (S5; the review, `b.py`).
6. **Checkpoint:** X is stored for every row, as x and s are. An omitted X changes a digit.

*Why it closes.* `a X_new + sum w_i X_i = F_r` and, summed over its parts, `a q_new + sum w_i q_i = F_r`. So X - x(0) - q obeys the formula's recurrence for y' = 0 and only rounding feeds it. Hence

    closure = x_c - x_c(0) - q = (x_c - X_c of this step) + (one such difference per restart passed) + rounding.

No defect is carried through the formula. For a row that is linear in flux columns, or in products of two of them (m h), abs(psi_r)/a <= abs(x_c) + abs(F_r)/a and G_r/a is at most twice what passes in the step, so the bracket of rule 3 is at most about 3 gross
and one difference is at most 3e-11 of gross. That is the reason for **1e-11**: the largest power of ten that keeps one step inside the band of 1e-10; the floor of the test is a few 1e-16, so rows with noise up to 1e-12 pass. The bound is per restart: 100 restarts with the worst defect of one sign would miss the band, so closure stays a check of the run
(measured with 100 restarts, a Jacobian 3 % off or noise 1e-12: at most 6.5e-12).

*Why x_c is right.* X_c may be off by more than x_c, even negative (TX-6: X_B/x_B down to -2.7e3 in 5 steps of 420): it enters the next step through psi_r only, where a stiff row divides it by 1 + abs(J_cc)/a. For a trace G_r is proportional to x_c, so rule 3 is a relative test: a trace washed out at order 2 from 1e-6 to 2.5e-308 mol kept X_c = x_c to the last bit there, and an exact 0 stayed 0.

*Why X does not pass a restart.* As h goes to 0 the new step starts from X_c and the predictor from x_c, so the error test sees abs(X_c - x_c)/w_c at every length. Measured, TX-6 with breakpoints at 1e2, 1e4, .., 1e10 s, rtol = 1e-10, Jacobian 3 % off or noise 1e-12: with X carried over, the length collapses at 1e4 s; with rule 5, 1845 and 1847 steps.
In a running history the same did not occur (k2 or k3 changed 100 to 10000 times within 1e-6 to 1e-2 s, rtol down to 1e-10).

**Rounding.** The recurrence for y' = 0 with a fixed leading coefficient is not stable under repeated doubling: growth per doubling 3.9, 12, 33 at order 3, 4, 5; with j + 1 equal steps between two doublings 0.19, 0.49, 1.62. The error test does not see it, since X and q carry the same error. Worst closure over the steps of TX-6 at rtol = 1e-4: **1.6e-9 without the doubling rule of 2.4 (at t = 0.005 s, step 36), 3.7e-12 with it.**
*Remark of 2026-12-29 (TX-WO8d):* with psi by differences (section 16.1, (e)) the loop has 4.2e-11 without the rule and 2.1e-12 with it over the first second, and 7.7e-12 with it over the whole run. The growth is the formula's and the rule stays, but on this case its absence no longer passes 1e-10.
Its price: TX-6 267 against 242 steps at rtol 1e-4, 444 against 432 at 1e-6, 869 against 859 at 1e-8; TX-4 and TX-9B 3 to 4 % at 1e-4 and 1e-6. One equal step between doublings costs less and closes as well there (8.3e-12, in a second integrator), but grows 6 and 25 per doubling at order 4 and 5.
**TX-A7 is therefore judged at every accepted step,** at 1e-10 of gross up to that step, not at the end only, where gross has grown and hides it. The loop keeps the largest value per column in the run state; it is in the checkpoint and is written as the new ledger member `closure_worst` (WO6; absent for `bdf.fixed1`). The certificate judges it and the end value.

**Gross (S3).** The product (the loop, `closure_worst`, the certificate) judges a holdup column against `abs(start) + abs(end) + throughput`, three members its ledger entry already has (`ledger.py:115-120`). TX-A7 in the tests uses the registration's measure (`TX-registration.md:258`) with the test's own integrals. They differ in two places:
(a) the product adds the rest of the row as one net number, which is smaller, hence stricter; (b) it adds h abs(f) step by step where the registration has abs(integral of f), which is larger for a flux that changes its sign. In 0.8 only an energy flux can do that (a duty that turns from heating to cooling, an enthalpy that passes its zero); a connection that reverses ends the run.
No booking error that TX-A7 sees is hidden by (b) in practice: an error of relative size d in one flux gives a closure d abs(integral of f), and the product passes it only if that integral is below 1e-10/d of the column's gross, 1e-4 for d = 1e-6. The registered cases lose nothing, since their tests keep the registration's measure.

**Floor of gross (R3; TX-WO2-14).** A column that holds and passes rounding only has a closure of rounding over rounding, up to 1.0 on TX-7B's r before its pulse, and a certificate at 1e-10 would refuse a sound run. So wherever a closure is judged, in the loop, in `closure_worst` and in the certificate, **gross is not taken below s_q = atol_q/rtol** (2.2), and in item 4 of the certificate the bracket not below a s_q.
Measured on TX-7B at rtol 1e-4, 1e-6, 1e-8 and at rest for 1e5 and 1e7 s: r's closure 1.0 without the floor and at most 5.6e-15 with it; item 4's defect over what it allows 1e9 without and at most 8.9e-7 with it. The holdups are far above the floor and keep their numbers.
*The smallest real defect that it lets through: 1e-10 s_q,* that is 3e-8 mol of a component (s = 300 mol) and 1e-3 J (1e7 J) by the policy's nominals. That is never more than atol_q, since rtol >= 1e-10.
*What closure and item 4 of the certificate let through together (R4).* (1) A loss that the ledger does not carry: at most 1e-10 s_q **in all**, however many steps; the closure sums it (5e-11 s_q per step is over the limit at the third step). (2) An error that x and the ledger share, as a wrong a and w would give: the closure is blind to it, and item 4 allows 1e-9 s_q **per step**. Steps of one sign add up: 1e-6 s_q in 1000 steps, 1e-4 s_q in 1e5 steps, which at rtol = 1e-6 is atol_q and 100 atol_q.
So "less than the error that the user allowed" holds for (1) always and for (2) up to 1000 rtol/1e-6 steps. The same holds above the floor with the bracket in place of s_q. In sound runs the worst step has 5.9e-11 of the bracket (section 7), and it does not keep its sign. For a column of which less than s_q was ever held or passed, the relative test is weaker: of 1e-6 mol in all, 3 % may go unseen.
There the integrator itself promises only 3e-4 mol at rtol = 1e-6. Whoever needs the trace gives its `atol`, and the floor follows. The ledger entry says `floored: true` and the certificate names the columns that were judged on the floor (WO6), so that the weaker test is never silent.
*Rejected:* a smaller floor, 1e-3 s_q: it would be one more number without a meaning for the user, while s_q is where the weights themselves stop to be relative; leaving out columns below a size: a loss there would not be looked at; the sum of the row's terms one by one (`Balance.sources`) in the product: right for r, but it needs every unit to declare them.

**Noise and differences: a flux has a column.** A balance row is linear in the columns that carry its fluxes, or a product of two (m h). What a kernel or a user expression computes (a rate, a valve flow, a heat duty) is an algebraic column with a row of its own; it does not stand inside the balance row. Two failures follow otherwise, both measured (chain A, B, C with k2 = 1e6; two volumes exchanging K (x1 - x2)):

| | in the balance row | as a column |
| --- | --- | --- |
| rate with noise 1e-12, 1e-10, 1e-8 | 194 steps; step limit; no start | 198, 203, 209 steps; closure at most 2.4e-13 |
| exchange K = 1e6, 1e8 per s, h to 1e2 s | closure 2.8e-11, **2.3e-9** | 7.2e-14, 6.9e-13 |

The connections and duties of 0.8's units are columns already. There is **no declared noise** in 0.8: a row that cannot close refuses with `balance_row_not_closed(<row>)` and h/4. When a run has at least 10 such refusals of one row, and more than one per 20 accepted steps, it ends `time_step_refused(balance_row_not_closed, <row>)`, and the message says that the row's fluxes need columns.
(Measured: 13 and 47 per 100 steps at noise 1e-10, 1 in 183 at 1e-12.) Both counts are in the checkpoint.

*Rejected.*
- The signed rule (P1).
- The first version of this section (row test at 1e-13, own value where G_r/a <= 1e6 abs(x_c)): the defects add up through the formula; the switch stops runs at rtol = 1e-8 and below when the Jacobian is 3 % off (776 steps against 360; no end at 1e-10); its reason, that traces need own values, was not true.
- The checker's rule (own value where it moves x_c by at most 0.01 rtol, else row test): the same step counts, but two regimes and still a sum of defects.
- The corrector's value with the row test and psi from x: closes without noise; defects of 1e-13 give 1.4e-9 in one starting phase, against 5.3e-12 here.
- X_c computed as x_c(0) + q, which needs no memory: an error in the booking would then steer the state, and the closure would show one step of it only. The ledger never feeds the state.
- Changes since the start instead of values, which removes most of the rounding: a washed-out trace loses its digits.
- The row's defect booked as a source: closure 0 by construction, which checks nothing.

What TX-A7 then shows is that the balance rows were solved and booked with one formula. It does not show that a term is missing from a row; TX-A1's mutations do.

## 4. Tolerances and options

The run option document of kind `transient` (`schemas/transient-options.schema.json`, closed, preview):

| Member | Default | Range | Meaning |
| --- | --- | --- | --- |
| `rtol` | 1e-6 | 1e-10 to 1e-3 | |
| `atol` | `{}` | `{<kind>: value > 0}` | absolute tolerance in the kind's SI unit. A kind not named has rtol times its nominal in the dynamic policy (the note 3.5); a rate state is `integral(<kind>)` |
| `atol_columns` | `{}` | `{<variable id>: value > 0}` | wins over `atol` (TXR-F3) |
| `max_order` | 5 | 1 to 5 | |
| `h_max`, `h_initial` | null | > 0, s | null: the horizon; section 2.5 |
| `max_steps` | 100000 | >= 1 | |
| `checkpoint_every` | 100 | >= 1 | accepted steps |

*Default 1e-6:* the probe's worst E is 4.5e-6 to 5.5e-6 of a scale on the drum there, at half the steps of 1e-8. At 1e-4 the registration calls the band blind.
Refusals: a value out of range or an unknown member is `schema_invalid`; an `atol` kind no column of the problem has, or an unknown column, is the new `tolerance_target_unknown(<name>)`. The corrector's 0.1, the row test's 1e-11, the doubling rule, the limits 10 and 1/20 on refused rows, the 4 iterations, the 2^-48 of 2.4, `event_noise` (2.6; a part of S_g at the state), the start step's 1e-3 and its factor 2 (2.5), the 10 + 2 sqrt(n) weights of `state_jump` and the certificate's 1e-9 (section 7) are no options: they stand in the policy document
`TX-dynamic-v1`, which is `F7-dynamic-v1` plus the members `integrator`, `event_noise` and `certificate`, so they are in the run's identity. **Test problems** without policy scales give `atol_q = rtol s_q` with the registered s_q.

**What a user is told (R3),** in the guide, the option's description and the certificate's words: "`rtol` = 1e-6 keeps the estimated error of each unit in each step to a millionth of the size of its quantities. The errors of a run add up: in nine test runs the results were at most 7 millionths of the usual size of a quantity off, and 100 millionths is the limit for passing a test. This is measured, not guaranteed. The usual size is the nominal of the quantity plus the largest value it has had; for an enthalpy or an energy that value counts from its reference state, so the temperature says more.
A quantity that stays far below its nominal (300 mol of a component held, 10 MJ, 1 bar, 3 mol/s) is known to that part of the nominal only; if it matters, give its `atol`." This is what card `ofs-08-tx-integrator` said with "100 millionths of their usual size"; new is only what usual size means. On the cubic drum U was 21 millionths of its own largest value off, and 0.9 of its nominal.

## 5. Dynamic units

**Decision: two units, `std.flash.dynamic` 1.0.0 and `std.pid.dynamic` 1.0.0.** Rows, parameters and the complete example document are in the note, 3.3 and 3.7, with the outlet rows written by the route (`separated_contents`, R3 section 2). TX adds no row and no parameter.
A version 2 revision names them directly, or a scenario selects them with `variants` and `variant_parameters` (A-3b). `std.pid.dynamic` merges only after the user's signature on R1 (standing rule).

- **Tank:** no `std.tank`. A closed vessel with liquid and vapour is this drum; two tanks are two drums, the second with `inlet_pressure: vessel`. TX-1, 2 and 7B are pressureless tanks, which U-H.8 and default 5 of ADR 0066 refuse; they stay problem-level.
- **Valve:** no dynamic valve. The outlet valves are the drum's. `std.valve` between two units has no holdup, stays algebraic and is reported `quasi_steady_unit`.
- **The two probe units** (`tests/f7/drum_units.py`) move to `std/flash_dynamic.py` and `std/pid_dynamic.py` in one commit that leaves every number of the F7 suite unchanged; the test module then re-exports them for one work order and is deleted.
  `std.flash` and `std.pid` keep their bytes. The registry digest and the served surface move; their pins are re-taken in their own commit.

**The acceptance flowsheet (O-TX5: yes).** `std.feed` -> `std.flash.dynamic` -> two `std.sink`, with `std.pid.dynamic` on `drum~x[level]`. The mapping of TX-9B: V = 1 m3; `vapor_outlet: valve_void`, `liquid_outlet: valve`, 20 mol/s at 1e5 Pa; `inlet_pressure: upstream`; controller `direct`, `pi`, gain 4,
pv_span 1, limits 0 and 1, bias 0.5, sp 0.8, tau_i 500 s; the duty a `piecewise_constant` input with its break at 2000 s; start by `fills` at 320 K and 1.5 bar, r = 0. Vapour capacity and all else from the JSON. The lower limit is new against TX-9B; the run must show no `saturated_low`.
The fluid is a test method `tx.synthetic-drum`, registered in the test's own registry: ideal vapour, liquid v = v_0 (1 - kappa (P - P_r)), enthalpies and K of the registration 3.4, with analytic derivatives. Judged by TX-A1, A2 and A7 with the same table as the problem-level run; the feed's and the controller's columns are not in the table.

## 6. Co-simulation (TX-8, TX-A14, TX-A15)

**What it is.** A unit of `execution.class: cosimulation`, `stateful: true`, `modes: [dynamic]` (ADR 0065 D14). Its child integrates itself over [t_n, t_n + H]. In 0.8 the child is a Python object made by the unit's registered factory, in the process of the run. *Rejected for 0.8:* a long-lived child process: no user yet, and
ADR 0033's protocol is one child per attempt. The interface below is what such an adapter would implement.
**What that leaves out (M5):** R-923 admits co-simulation because external tools (FMUs, vendor simulators) offer only this form. With a child that is a Python object in the process, **0.8 cannot connect such a tool**; it can connect a unit written in Python. The user guide and the card say so.
**Model exchange stays the preferred form (S7, R-923):** a unit that can expose its states does so, as columns of x (ADR 0008 X11 (b)), because the certificate then reaches them. The unit's page says why it is co-simulated.

    start(t0, received) ; advance(t, H, received) -> Given(mean: {flow: value}, end: {output: value})
    export_state() -> bytes | None ; restore(bytes) ; close()

- **Scenario member** `exchanges: {<instance>: {step: H}}`, required for each co-simulated instance (`exchange_step_missing(<instance>)`), optional in the schema, absent otherwise. H is numerics of a run, not a property of the plant. N = round(horizon/H) must be at least 1 and abs(horizon - N H) <= 1e-9 H, else `schema_invalid`.
- **Exchanges n = 0 .. N - 1 at t_n = t0 + n H,** computed by multiplication and not by adding up; t_N is the horizon's end itself and no exchange, so the child is called N times (S4 b). Interval n has the length H_n = t_{n+1} - t_n. Child first, zero-order hold both ways: (1) the owner's values at t_n go to the child; (2) the child advances by H_n with them held and gives the *mean* flows over the interval;
  (3) these are written as pinned inputs of the twin and held to t_{n+1}; (4) the owner's algebraic columns are solved with them, and the integrator restarts. It is a generated, restarting time event `exchange:<instance>` with action `set`.
- **A breakpoint or an event at the same instant (S4 a, c).** The order is: input values and event actions, held solve, then (1) child, (2), (3) mean flows, (4) held solve: two groups at one instant, the exchange always last. The first solve is needed because a received algebraic value can jump with the input (a controller's output at a set-point step). At t_0 the opening is that first solve.
  A breakpoint within 1e-9 H of an exchange is at that exchange, and its time becomes t_n: 3 x 0.1 is not 0.3 in double precision, and the child would otherwise hold the values from before the break for a whole H.
- **The child advances once per interval.** Rejected steps, location trials and events of the owner inside the interval never call it again. If the run ends inside an interval, the child is ahead; the result says to which time.
- **Interface energy.** The received flow is constant over the interval, so the ledger's quadrature is exact. New ledger member `interfaces: [{unit, flow, given, received, closure}]`: `given` is the sum of mean times H_n as reported by the child, `received` the owner's own quadrature of that term (one `ConnectionTerm`). TX-A14: relative difference <= 1e-12.
- **Certificate.** Limitations, always: `not_rechecked(<unit>, cosimulated_interior)`; `splitting_error_uncontrolled(<unit>, H, zero_order)`. The outcome is never a clean `VERIFIED`; the class is R3; the exact cache is bypassed and says so (`cache_bypassed(<unit>)`). The report calls the result the solution of the co-simulated system, not of the coupled equations.
- **State.** A checkpoint is taken only at an exchange, before (1), and holds the SHA of the child's bytes as an artifact. **TXR-F5:** `export_state()` = None gives the code **`cosimulation_state_not_exported(<unit>)`**: no checkpoint is written, the run goes on with that notice, `resume_from` for such a run is refused with the same code.
- **Exchange record** (ADR 0067 D10): times, values both ways, snapshot SHAs; `reproduce` serves the child's recorded values after comparing the requests exactly.

One co-simulated unit per run in 0.8; a second is refused `construct_unavailable(cosimulation, <reason>)`.

## 7. The run kind `transient`

**Operation.** `submit_run` with `run_kind: {id: transient}`, documents `revision` and `scenario`, `policy_id: TX-dynamic-v1`, `options` of section 4, `resume_from`. Route `dae-bdf` 1.0.0 (`certificate_class: trajectory`, `decision_records: true`). Its status changes from `declared` to `implemented` in the last work order, after the acceptance has passed, and not before.
`validate(revision, transient)` binds without a scenario and gives `READY_FOR_TRANSIENT`; the units' refusals are those of the note 3.7.

**Result** `schemas/transient-result.schema.json`: `{result_format, t_reached, end: null | coded, events: [{seq, t, id, from, to}], statistics: {steps, rejected: {<reason>: n}, solves, jacobians, location_solves, order_histogram}, trajectory, ledger, certificate, checkpoints: [ref], notices}`. A typed end is a completed job with a result, not a failed job:
the trajectory up to it is valid. R0 are the event ids with their assignments and `end`; times and counts are not.

**Trajectory row:** `t, s, order, x` (ADR 0066 A-10 has `t, order, x`; s is 2.1's time since the restart). A row of order 0, the state after a restart, has s = 0 and `slope_length`, the h_0 of its slope row. **A row of order 0 with s > 0 is a start step (R4, 2.5):** t = t_r + delta, s = delta, x the whole solution x_d there, differential columns included, and `slope_length` the h_0 of the slope row that was made with its rates (the row it starts from has 0.0).
*When it is stored:* **together with the first accepted step and directly before it, and only if that step is longer than delta.** It is at least 2 delta unless it ends at an event. If it ends at or before delta (an event on the column that jumps: 2.8e-10 s, delta = 3.4e-7 s), the start step leaves no row and nothing needs it: that step has order 1, which reads no slope row, and a restart follows. A start step that is made again or taken back leaves no row.
So s increases strictly from restart to restart and t never decreases; at a restart two rows have the same t, as today (and the start row the same t as the row before it where delta is below an ulp of t).
*To interpolate* between the restart (s = 0) and the first accepted step: a differential column through the rows as they are; an algebraic column on the line through the start row and the next row, down to s = 0, since its value in the row at s = 0 belongs to the old set. Where there is no start row, the value of the next row. The loop itself, for `record: {interval_s}`, has the restart state of 2.5 and uses that.
**The start row is no past row of any formula.** The first step's past row is the one at s = 0. The certificate needs both numbers; t alone cannot give the length of a step of 1e-18 s.

**Certificate** (class `trajectory`; Q-5 of the note, all its items). It re-evaluates, from the stored trajectory and not from the run's memory:

1. the algebraic rows at t_0, after each event and at the end, and since R-1454 at every accepted step, within the policy's row tolerances;
2. the phase set there by the stability test (after an appearance the old set at t* and the new one at the first accepted step); **a start step's row (R4)** is a solved state of the new set: its algebraic rows within the same tolerances, the stability test at it, its balance rows by item 4 with k = 1 and h = delta from the row at s = 0, and delta at most half of the next row's s unless an event ends that step. `state_jump(<point>)` and `event_in_band(<event>)` are facts of the run's record (2.5, 2.6); the certificate repeats them;
3. the ledger's closure, <= 1e-10 of gross with its floor (section 3), and the holdup differences against the ledger;
4. **the balance rows in time at every accepted step (M4).** Without this an integrator whose a and w are 1 % too large solves x' = F/1.01 and passes 1 to 3, since X and q obey one recurrence. For a stored step of order k from s_0 to s_new, h = s_new - s_0, p the polynomial through the newest k + 1 past rows of the differential column c, and gamma_k of 2.1:

        a = gamma_k / h ;   psi_r = p'(s_new) - a p(s_new) ;   at k = 1:  psi_r = -x_c(s_0) / h
        abs(a x_c(s_new) + psi_r - F_r(x_new)) <= 1e-9 (a abs(x_c(s_new)) + abs(psi_r) + P_r)

   The verifier computes p and p' from divided differences of the stored rows with code of its own; it imports nothing from `formula.py`. Only the corrector's x is read, not X. The slope row is made again: s = -slope_length, x_0 - slope_length F_r(x_0) in the set in which x_0 was solved, or, where there is a start row, -slope_length of that row and x_0 - slope_length F_r(x_d), F_r read at the start row (2.5). The bracket is at least a s_q (section 3, "Floor").
   Inputs are the scenario's at t and, for a co-simulated unit, the values of the exchange record. In a column stored as +0.0 the older rows count as +0.0 too (section 3, rule 4).
   The right side is rule 3's bracket times a, with P_r = sum of abs(connection terms) + abs(rest of the row) at x_new in place of G_r: the same evaluation gives it (`Ledger.passed` forms the same number) and no derivative is needed. For a row with one source it lies between G_r/2 and G_r.
   *Why 1e-9:* measured with G_r on TX-6 at rtol = 1e-3, 1e-4 and 1e-6, the worst step has 5.9e-11 (the review, `e.py`); P_r at most doubles that. *What passes unseen:* 1000 steps with the worst defect, all of one sign, add up to 1e-6 of the bracket.
   *Cost:* **one evaluation of the rows per accepted step, no solve and no matrix.** The solve of one step takes at least 3 evaluations (at the start and after each of about 2 updates), 1.0 to 1.4 Jacobians and a factorization; so this is less than a third of a step's solve. In time: at the 8 ms per evaluation of the F7 review (Q-6 of the note) about 3 s for the 332 steps of TX-9B at rtol = 1e-6. Not measured in a run; WO6 logs its share.

5. **the instants** (R-1454): the restarts of the rows are the groups of the record, and the last row stands at `t_reached`, which is the scenario's `horizon` unless the run has an `end`;
6. **the breakpoints**: every time of `spec.time_inputs` in the run is a restart, and a group is called a breakpoint only at one. A breakpoint within the resolution of time of another stop is that stop;
7. **the values of events**: after a group each parameter that a declared event writes has the value of the document's action, evaluated at the state before it;
8. **the declared events with an action**: each event function is evaluated at every accepted state with the direction, the arming and the band of D4 and Amendment 1 (A1-2), in code of its own (`verify/trajectory_events.py`). A crossing that no group has fails, and so does a recorded event whose function is not near its level at its instant. The limit in time is 100 times the loop's own `tau_loc` in the event's slope;
9. **the error estimate**: M abs(D_(k+1)) of every step whose order has enough rows since the restart, in the norm of the options, from divided differences of the stored rows of the balance columns. **The limit is 100 times the tolerance.** Measured on 20 sound runs at rtol from 1e-3 to 1e-8: at most 2.25 (TX-4 at 1e-4), so the margin is 44. The size of an event's jump is no part of it: no difference reaches over a restart.

Items 1 and 4 are done at every accepted step, 2 only where it says. Items 7 to 9 read the documents and the rows and never the run's memory.

**Without the accepted steps** (`record: {interval_s}`) item 4 cannot be done. The certificate then has the limitation `not_rechecked(balance_rows, steps_not_stored)`, says "whether the balances hold from step to step in time was not checked", and is not a clean `VERIFIED`.
Other limitations: rcond_1 below tau_idx (`dae_index_near_singular`), section 6's, `cold_restart`.
**Words that every certificate has (S9):** the local error was controlled at rtol; **the global time error is not bounded**; the phase sets were checked at the start, after events and at the end, not at every step; the regime of a controller was taken as recorded; the start state was not compared with the initial condition; what the check shares with the integrator (binding, rows, kernels, inputs, programs of events) is not tested by it; an event that comes and goes inside one step is not seen (ADR 0066, default 10; `h_max` is the remedy); states between the accepted steps are interpolated and not checked.

**Checkpoint** (the note 3.4, unchanged). TX fills `integrator`: `ints` = {order, steps_at_this_order_and_h, starting, accepted}, `floats` = {h_next}. `t_r`, and up to 7 rows `{s, x, X, q}`; the slope row among them is the one with s < 0. Written only at accepted steps, so the failure count is 0 there; after a step that ended in a group, only once the next step is accepted (R3, 2.5). The band of an event needs nothing in the body (R4, 2.6). No matrix is stored and none is kept, so nothing need be forced.
**Cold restart** (TX-A13) is not offered in 0.8: a checkpoint that does not fit is refused. TX-A13 is conditional ("if offered") and is then reported as not applicable.

**Decision records and `forced_replay`** (ADR 0067 D8): entries as designed there; the control writes `step` and `step_rejected`, the regroup `event`, `segment`, `reinit`. A replay runs with `ImposedControl`, whose steps are not tested. Q-S0-4: near threshold is measured from the level the event was located at, 0 or -delta.

**What TX needs from F7** (not built yet; if it is built otherwise, WO6 or WO7 adapts there and not here):

| From | Interface |
| --- | --- |
| WO7b | the route descriptor's factory is called as `execute(request, context) -> outcome`: `request` has the documents by role as bytes with SHA, policy id, checked options, the resolved `resume_from`; `context` has `progress(time_s, time_end_s, segment)`, `emit(kind, path)`, `cancelled()`; `outcome` has the result document and `verification_status`. The options are validated against the schema the kind's payload names |
| WO7b | operation `run` in the job worker with process isolation as for `solve`; a typed end is `completed` |
| WO8 | `TrajectoryWriter.append(row)`, `.close_chunk()`, `.manifest(complete)`; a reader by variable id and time. Rows as above: `s` beside `t`, and `slope_length` at order 0 (absent for `bdf.fixed1`, which has no slope row). **R4: a row of order 0 may have s > 0,** the start step; `wp/F7` has it since e9a717a2c, and **nothing in it must change**: the writer takes the rows in the order in which the loop gives them, and it is the loop (WO6) that holds a row of order 0 back until its `slope_length` is known, at the first accepted step |
| WO8 | `write_checkpoint(state, ints, floats)` that takes the names above as data; `history` of 1 to 7 rows `{s, x, X, q}`, one of which may have s < 0, and `t_r` beside it; `resume(body)` that re-opens every point |
| WO8 | at `record: {interval_s}` the polynomial through the new state and the **k newest past rows** (not the k + 1 of the formula). Probe: held solve at the interpolated holdups and interpolated algebraic columns give the same E on both drums |

**Rulings on F7's loop (R3; F7-FIX-A-4, -5, -8).** They hold for every integrator and are built on `wp/F7` (order F7-FIX-B, section 9).

- **A singular algebraic block (F7-FIX-A-5).** `check_algebraic` refuses `dae_index_unsupported` when the estimate is `None` **or below 1e-15**. In 1200 blocks of the tests' runs (4 to 37 rows) one row was replaced by a combination of up to three others and rounded: 995 have no estimate, the others at most 3.1e-17; F7's own singular matrices give at most 7.0e-18. The smallest estimate of a sound start is 6.1e-7 (a unit; 107 estimates of ten test files), 1.0e-10 in the registered vessels, 5.0e-5 in the flooded drum of TX.
  So the limit is 30 times above the largest singular one and 1e5 times below the smallest sound one. Between it and 1e-8 the notice stays. *Rejected:* the unit roundoff, 2.2e-16: 7 times from the singular ones, which grow with the number of rows; a new scaling before the verdict: the step's solves use the same scaling and would have no digit either.
- **A unit downstream turns its zero form back (F7-FIX-A-8): a fault, to be repaired.** The form reads the heater's *outlet*, which is solved from outlet = inlet and gets rounding: 7.6e-29 mol/s (ramp of 100 mol/s) and 3.0e-28 (0.01 mol/s) while the feed is exactly 0. The heater then runs its flow form with a pivot of 1e-28, and the run records changes of form that did not happen, at instants that rounding decides; they are R0 facts, which a replay compares.
  *Rule:* at the end of every converged step and held solve, before anything reads the state, each unit whose zero form is present and whose inlet amounts are all exactly 0 gets +0.0 in all its outlet amounts, in plan order, so that the zero passes down a chain. A unit whose inlet has an amount, however small, is not touched and wakes as today. Tried on that flowsheet: one change of form at 5 s instead of 3 and 4, 20 solves for 20 steps instead of 81 and 111.
  *Rejected:* a threshold on the form's trigger: ADR 0065 D7 has an exact zero, and a real flow can be 1e-14 mol/s (R-1260); harmless: see the record.
- **Two attributes exchanged (F7-FIX-A-4): refused,** `differential_map_invalid(column_index, <instance>, <row>)`. For every pair of kind `holdup` the index of the column's `VariableId` must be the text in the brackets of its row's id (`a_hold[<k>]` holds `~A[<k>]`; without brackets no index). The exchange gives a run that closes its ledger and is wrong, so nothing later finds it. `volume_amounts` stays. *What it leaves:* the same index in two volumes of one unit; 0.8 has no unit with two volumes, and the package that brings one (X13 or X26) adds the volume to the check.

## 8. The reactor (X13): what TX must not block

1. Not a dynamic unit in 0.8: a steady reactor in a dynamic revision is quasi-steady and is reported so; its closures go through the same step operator as any algebraic row.
2. A holdup per node will need `N` and `U` with a node index (ADR 0082, "Beside F7"). Nothing in TX may count the columns of a volume: weights, row test and ledger work per column, by kind. The one mean, the norm of 2.2, is per instance: a bed is one block, so a finer grid does not change the test, but a front in a few of its nodes is diluted by the quiet ones. Whether a bed needs smaller blocks is X13's to rule.
3. Fast kinetics will make holdups like TX-6's B, so TX-6 stays in every regression. **A reactor with holdup needs its rates (or extents) as columns** (section 3, "a flux has a column"): inside the balance row, noise of 1e-10 stops the run and a fast reversible rate breaks the closure. Then `Ledger.throughput`, which adds the sources of a row as one net number, must add them one by one, else gross is far too small for a stiff species (section 3, "Gross" (a)).
4. A long bed means 1e3 to 1e4 columns: the Jacobian stays sparse throughout, `control.py` and `formula.py` use vector operations only, and no dense matrix appears.
5. `{reacted: ..}` points and `{holdup: ..}` points are both evaluated inside a step; the anchor call of the loop must go through the model's interface for either.

## 9. Work orders (branch `wp/TX`, from `wp/F7` after WO8)

**First: WO1a and WO1b, the smallest piece that can fail.** The formula, the control and the changed corrector on problems without material points and without events. As one order it would be about 330k, over the 280k at which it is split (M2). **The cut is between one step and the choice of steps:** WO1a builds the step (rows, formula, predictor, corrector, row test) and runs it with imposed lengths and orders; WO1b builds the start, the control and the loop. The split costs about 50k of second reading.
**Deciding number, at the end of WO1b: TX-6 at rtol = 1e-6: at most 880 steps (1.5 times IDAS's), closure <= 1e-10 of gross at every accepted step, E <= 1e-4.** The signed rule needs 1732 steps or does not end; the probe gives 444 steps and 3.4e-12. If the built loop misses it, sections 2 and 3 come back here.

| Id | Content | Files | Exit ids | Tests, with a control that must fail | Size | Needs |
| --- | --- | --- | --- | --- | --- | --- |
| **WO1a** Opus | One step: 2.1 with the time since the restart, 2.3, section 3; imposed lengths and orders; the registration's rows written anew as `SpecProblem` cases. Two commits for the rows: `own` and up to 7 rows (`bdf.fixed1` bit-equal), then s for t (2.1) | `dynamic/{formula,corrector,trials,run_state}.py`, new `dynamic/control.py` (`FixedControl`, `ImposedControl`), the lines of `stepper`, `search`, `regroup`, `ledger` that read a row's t; `tests/tx/{cases,test_order_table,test_row_test}.py` | A4; A8 (TX-3) | variable leading coefficient at order 2: 7.6e-5, fails A4; one row less in the history fails A4; the order table with t_r = 6e5 s has the same bits as with t_r = 0 (its right side does not read t); F7's tests pass unedited | 170k | section 3 (its rule is checked by two integrators); may start before WO7b and WO8 |
| **WO1b** Opus | The choice of steps: 2.2 with its blocks, 2.4, 2.5 at t_0 **and at an input breakpoint**, the loop's part of `stepper.py`, the error test of the full step, the running closure per column, `step_too_short` | `dynamic/{control,stepper,run_state}.py`, `dynamic/search.py` (the full step's test only), `tests/tx/{test_control,test_small_cases}.py` | A1, A5, A6 on TX-1 (its break at 400 s is a restart), TX-3, TX-6; A7 on TX-1 and TX-6 | `test_control.py` (S2): D_m, T(j) and M against exact rational values on a monomial history s^m with unequal steps, orders 1 to 5; a step with M norm(D_{k+1}) = 1 - 1e-6 is accepted and one with 1 + 1e-6 refused. The signed rule on TX-6 at 1e-6: more than 880 steps; psi from x and no row test: closure 5e-8, fails A7; no doubling rule, TX-6 at 1e-4: closure over 1e-10 near t = 0.005 s; a rate with noise 1e-10 in its balance row ends typed and names the row; k3 1 % low: 2.3e-3. **M1:** chain A, B, C with k_2 = 1e7, k_1 from 1 to 10 at t = 1 s, rtol 1e-10, ends; with t in the rows it cannot leave t = 1 s. **M3:** TX-1 with 1000 constant columns as a second block takes the same steps as without; as one block it takes fewer (64 against 92 at 1e-6) | 210k | WO1a |
| **WO2** Opus | Events with variable steps: location, restart after an event, which trials are tested, the band of 2.6 (S1); all problem-level cases; comparison with IDAS; the log of Jacobian and location shares and of the noise of the event functions | `dynamic/{search,regroup,reader,run_state}.py`, `tests/tx/test_registered.py`, `tests/tx/test_idas.py` | A1, A2, A3, A5 to A11, A16, A17, A18 on TX-1 to 7B, 7S, 9B | the 13 mutations of registration section 7 without TX-8's and the refill's; an `h_initial` of 100 s on TX-4 gives rejections and the same events; TX-6 with idle breakpoints at 1e2, 1e4, .., 1e10 s at rtol 1e-10 and a Jacobian 3 % off ends, and collapses at 1e4 s when X is carried over; TX-4 and TX-9B end at rtol 1e-10; a trace washed out below 2.2e-308 mol at order 2. **A3's test holds 1e-14 and 1e-10 as its own numbers** and does not read the locator's (S6); the same step solved to a length 100 tau_loc longer must fail it. TX-9B with 1000 constant columns as one block at 1e-8: E = 110 rtol, fails A1; as a second block it passes | 250k | WO1b |
| **WO2b** Opus | The early warning for WO5 (S8): F7's cubic drum under variable steps; Q1.A11 (b), Q1.A13 | `tests/tx/{test_cubic_drum,test_q1}.py`; repairs in `dynamic/` only with a logged cause | Q1.A11 (b), Q1.A13 | the cubic drum at rtol 1e-4 and 1e-6 against its own 1e-8 run, E <= 100 rtol; its event noise against phi of 2.6 | 100k | WO2; beside WO3 |
| **WO2c** Opus (R3, R4; R5: without the band, which is WO2d) | The repair after WO2b: the start step, the event before delta and the longer look at an entering component (2.5), the floor of gross in the loop and in `closure_worst` (section 3), `GroupRecord.jump`; the treatment in the test goes | `dynamic/{stepper,run_state,slope,search,trials,ledger,regroup}.py`, `tests/tx/{test_cubic_drum,test_start_step}.py` | the drum of WO2b by E_S; F7's cases of the table in 2.5 | **Pass:** the cubic drum *as built* to 80 s at 1e-4, 1e-6, 1e-8, none rejected, E_S <= 100 rtol against its 1e-10 run (expected 1.4, 6.6, 2.9); the two flooding water drums and the boiling water to their ends at 1e-6 (the boiling water does not end at 1e-4 and 1e-8, section 11); the heater on a drum's liquid outlet to 6 s; **the table of N2 into NH3 in 2.5: 1e-6 mol/s with 0, 1 and 100 kW and 1e-7 with 1 kW to 5 s, P of the restart state within 0.01 weights of x_0's; where 1e-7 without duty, 1e-7 with 100 kW and 1e-8 end is logged and judged by nothing (R5); no first step shorter than 2 delta but at an event; an event before delta gives its bracket, with an action a typed end (R5: 1e-7 with 1 kW, P0 + 300 Pa); `state_jump` on the boiling water's collapse and on no other case;** the start row (delta, x_d) is given out before a longer first step and not with an event on `L~h`; an event with an action at the instant of the appearance and one on `L~h`; TX-7B's r closes below 1e-10. **Must fail:** the criterion "a phase is new" instead of "the set differs" (the two water cases where a phase leaves end); x_0 kept (drum ends at 11.08 s); duty 0.1 % off (E_S 248 rtol); **x_d itself as the restart state (N2 with 1 kW: over 10 weights late); h_0 = delta allowed (D_2 is 0 in every differential column);** a loss of 2e-10 s_q booked in one step. **No change:** `tests/f7` unedited and bit-equal under `bdf.fixed1`; steps and digits of the registered cases equal | 200k | WO2b; before WO5; beside WO3 (other files) |
| **WO2d** Opus (R5) | The band of 2.6. Three commits: (1) what an event reads, and which events are linear, from the structure (`FunctionalProblem`), no derivative at the opening; (2) `Memory` with state and counted value, the band as an argument, bands unchanged; (3) S_g for the linear events under `bdf.variable`, the notice `event_in_band`, the guide's words | `dynamic/{functional,reader,location,search,regroup,stepper}.py`, `compile/casadi_backend.py` (the twin gives its pattern and its constant entries), `messages/catalogue`, the guide's page on events, `tests/tx/test_event_band.py` | S1 | **Pass:** the table of 2.6 on the cubic drum at 1e-4 and 1e-6, rising and falling, duties -1.4e4, 1.4e4, -1.4e4 W with breaks at 40 and 70 s, 100 s: each time to 1e-7 s, as many events as the stored rows have crossings; the group "linear" is exactly the one of 2.6 on the functions of its table and on its examples of "In" and "Out"; the emulated pair of vessels: 0 events at 1e-4 and 1e-3; the water vessel at 1e-4 with 24 thresholds and an action: 48 events, each once; the noise at the nine tolerances of section 11 and the cost of one more iteration are logged; sqrt(level) - 0.01 opens, and an event beside it keeps its band; 1e-12 (P - 24.5 bar)/bar gives `event_in_band` and no event. **Must fail:** the signed band for the pair (1 false event at 1e-4); S_g for every function (log10(level + 1e-12) + 4 missed or false at 11.08 and 83.80 s); linear by the *values* of the second derivatives at the opening (abs(P1 - P2) - a gets in); a band kept from the opening (P1 - P2 opened at 1 bar). **No change:** commits 1 and 2 bit-equal in `tests/tx` and `tests/f7`; `tests/f7` unedited after 3 | 100k | WO2c; before WO5; beside WO3's merge |
| **F7-FIX-B** Opus (R3) | The three rulings on F7's loop at the end of section 7, on `wp/F7` | `dynamic/{index,corrector,regroup}.py` or one new module, `units_v2/holdups.py`, `tests/f7/{test_index,test_compiled_events,test_dynamic_compile}.py` | | a block with a dependent row is refused, the vessel at 1.0e-10 keeps the notice; feed, `std.heater`, drum with ramps of 100 and 0.01 mol/s to 0: one change of form each, 20 solves; two attributes exchanged are refused and every built-in unit binds; without each repair its test fails; all other numbers of `tests/f7` bit-equal | 120k | F7-WO8; before F7's closing review |
| **WO3** Opus | Section 4: options, policy `TX-dynamic-v1` with the numbers WO1a to WO2 pass as settings, codes | `orchestrator/dynamic_policy.py`, new `dynamic/options.py`, schema, catalogue | TXR-F3 | a scalar atol of 1e-6 on TX-4 (mol, J, Pa alike) changes the step count by more than 2 or misses A1; each refusal; F7's policy bytes equal | 130k | WO1b |
| **WO4** Opus | Section 5: the two units in `std/`, manifests, docs, pins | `std/{flash_dynamic,pid_dynamic,__init__}.py`, `tests/f7/drum_units.py`, registry pins | F7's numbers on the drum; steady documents byte-equal | example of the note 3.7: 9.81284 bar, 0.679875, 0.493377 at 1800 s with `bdf.fixed1`; frozen integral variant fails A10 | 170k | wp/F7. No signature is missing: ADR 0066 with A-11 (R1's controller law) is Accepted, 2026-12-24 |
| **WO5** Opus | The acceptance flowsheet: the synthetic method, TX-4 and TX-9B as documents | `tests/tx/{synthetic_method,documents,test_flowsheet}.py`; repairs in `dynamic/` only with a logged cause | A1, A2, A6, A7, A17 on both, as flowsheets; O-TX5 | U closed as an enthalpy: 6.5e-3; frozen integral: 4.1e-1; first check: point values against the registration's grid states to 1e-10 | 280k | WO2, **WO2c**, WO3, WO4 |
| **WO6** Opus | Section 7: route `dae-bdf`, result, certificate, validation task, cancel and progress; Python, CLI, HTTP and MCP through `submit_run` | new `runs/transient.py`, `verify/trajectory.py`, schemas, surface pins | registration run through `submit_run` equals the direct run bit for bit | a trajectory with one holdup altered by 1e-6 relative fails the certificate; **a trajectory made with a and all w 1 % too large fails item 4 of the certificate, and passes items 1 to 3** (M4; the test's own integrator makes it); one stored s moved by 1 % of its step fails; with `record: {interval_s}` the limitation and its words are there; a typed end is a completed job; the kind stays `declared`; **R4:** an altered algebraic column in a start row fails; every trajectory has s increasing between restarts, the drum with an event on `L~h` included, which has no start row there; a loss of 2e-10 s_q in a column judged on the floor fails, and the certificate names that column | 295k; if it runs over, HTTP and MCP are the part to hand on | WO7b, WO8, WO3 |
| **WO7** Opus | Checkpoint names, resume, decision records, `forced_replay` | `dynamic/{checkpoint,control}.py`, new `dynamic/decisions.py`, replay modules | A12 (four places), ADR 0067 D8 | dropping one history row, X (resume with X = x), a counter, or `starting` changes a digit; **R3:** on the cubic drum a checkpoint due at the appearance is written one accepted step later and resumes bit for bit, with an event on the pressure armed; a record with one step altered gives `forced_replay_divergence` | 260k | WO2, WO8 |
| **WO8a** Opus | Co-simulation in the loop: exchange, interface ledger, child protocol | new `dynamic/exchange.py`, `dynamic/ledger.py` (new member), `tests/tx/test_exchange.py` | A1, A5's exception, A6, A14 on TX-8; H, H/2, H/4: 1.396e-3, 6.917e-4, 3.442e-4 | flux sampled at the start of the interval: 2.4e-3 and A14 at 1.2e-2; a child called again in a rejected step is caught by its call count (100); a set-point step at an exchange: the child gets the value after the step; a breakpoint at 0.3 s with H = 0.1 s is exchange 3; a horizon of 10 H with H = 0.1 s gives 10 calls | 190k | WO2 |
| **WO8b** Opus | Co-simulation as a unit: class admitted, scenario member, certificate words, R3, cache bypass, state export, exchange record | `units_v2/manifest.py`, `application/v2_dynamic.py`, scenario schema, `runs/transient.py`, catalogue | A15; A12 at a TX-8 exchange | a child without export: the code, no checkpoint, resume refused; a clean `VERIFIED` fails | 220k | WO6, WO7, WO8a |
| **WO9** Sonnet | Close-out: evidence manifest, support matrix, user guide page, `transient` set `implemented` | docs, evidence, registry seed | A1 to A18 listed as met, missed or not applicable | no pin stale; CI four legs | 150k | all, TX-WO6B and TX-WO6C (R8) too, and the card for ADR 0066's Amendment 3; then one `reviewer` pass |

**Correction to row WO4 (2026-12-29, LINE08-TX-WO9).** The numbers 9.81284 bar, 0.679875 and 0.493377 at 1800 s are not of `bdf.fixed1`. `docs/TX_DECISIONS.md`, part TX-WO4: "FINDING TX-WO4-A: the acceptance numbers 9.81284 bar, 0.679875 and 0.493377 are not of `bdf.fixed1`, as TX-design section 9 and the brief have it. F7-WO6b took them at **order 2**, h = 10 s". With `bdf.fixed1` and h = 10 s the same part measures 9.81263 bar, 0.682514, 0.493458.

**TX-FIX-B** (Opus, one order, about 170k; R7; on `wp/TX-WO5`, before WO6, never beside an order that touches `dynamic/`). Three commits, each with its tests; reference for "equal" is the run hash plugin of TX-WO4 at fced87ad7.

| Commit | Files | Tests: what must fail without the rule | Pass |
| --- | --- | --- | --- |
| B1, which event is located (2.5 e) | `dynamic/{location,search,trials,found,stepper}.py`, the text of `event_location_failed` in the catalogue; `tests/tx/{test_start_step,test_location}.py` | (1) `test_two_events_there_have_one_bracket` without its `xfail`. (2) N2 at 1e-6 mol/s and 1 kW, events at P0 + 5, 10, 15, 19, 19.6 and 40 Pa: declared together, in reverse order and each alone the answers are the same, five between 0 and 0.018672 s, 40 at 0.0373237 s (as built four, or one, of the five get 0.018672 s). (3) 3e-8 mol/s, P0 + 400 Pa with an action beside P0 + 300 without one: `event_location_failed(p400)`, and `unlocated` has (0, 0.62248 s) (as built it acts at 0.62248 s). (4) `two_sided` over random refused ranges, 1 to 4 events, a fixed seed, 3000 cases a shape ("gap", "islands", "both" of `r1.py`): no event called located is further than tau from its instant, and each true instant lies in the bracket that is reported. As built and with TX-FIX-A's proposal (4) fails. (5) planted: an event without an instant, past at the end of a step that ends at another event or at a reversal shorter than its own search's end, is reported once, in that step; not past there, it is not reported in it | (1) to (5); every other run of `tests/tx` and all of `tests/f7` equal by hash. `refused_below` goes, it has no caller left |
| B2, the state of a held solve (2.5, rule 1) | new `dynamic/held_state.py` (one function), its calls in `dynamic/regroup.py` (`_held_solve`) and `dynamic/stepper.py` (the start); `tests/tx/test_held_state.py` | (1) TX-9B, `chosen(drum_with_loop(), 4000, rtol)`, rtol = 1e-8 (1 + j/1000), j = -10 to 10, and 1e-9 (1 + j/1000), j = -5 to 5: all reach 4000 s with at most 5 rejections (as built 3 and 6 of them end `step_too_short`). In the suite: the nine that fail as built on the default kernel (j = -10, -8, 7 and j = -5, -4, -3, -1, 2, 3) and j = 0 of both. (2) A held solve whose first update is at most 0.1 gives the same bits. (3) A start at t_0 whose P is moved by 0.05 Pa (5e-11/kappa) at rtol 1e-8 runs, and its first row has P within 0.1 weights of the state without the move (not run by the design lane). (4) `test_a_quiet_remainder_beside_the_drum[True]` with `OPENBLAS_CORETYPE=Nehalem` | (1) to (4); every run of `tests/f7` (`bdf.fixed1` never calls it) and every run of `tests/tx` without an update over 0.1 equal by hash; those that move are listed with their first update, and meet their own tests unedited |
| B3, entries that are rounding (F7 rulings R4, 1.4) | `dynamic/index.py`; `tests/f7/test_index.py`, `tests/tx/test_flowsheet.py` | (1) `tx.synthetic-rigid`, TX-4: `dae_index_unsupported(drum.volume_state)` at t_0 (as built the run starts and ends coded at 2490.8 s); TX-9B ends typed at t_0 too; R-1398's test is replaced. (2) kappa = 1e-9, 1e-11 and 1e-14 /Pa open. (3) R4-1's chain at 1e-14 and R4-6's drum at 1e-12 mol/s open. (4) A block with one entry at 1e-14 of its row's terms and one at 1e-12, both on the only matching: the first is refused, the second not | (1) to (4); no other verdict of `tests/f7` and `tests/tx` changes |

*Besides, logged and judged by nothing:* a feed of three components, `std.splitter` and `std.mixer` behind a feed that stops, with and without `zeros_passed` (section 11). *Not in it:* the code of the notices (WO6).
Exit for the package: the two acceptance flowsheets at rtol 1e-8 (1 + j/1000), j = -2 to 2, run to 4000 s and meet A1.

**TX-WO10 and TX-WO11** (R9, section 15). *Order on the line:* WO10 at any time; TX-WO6B, then WO11, then WO6C, then WO8b: WO11 changes `runs/` and `verify/trajectory*.py`, which WO6C moves and splits, and takes code out of `Checks` that WO6C would otherwise split. TX-WO9 needs both and the card `ofs-08-resumed-run`.

**TX-WO10** (Opus, about 100k): the screen of a held solve (15.1; ADR 0064, Amendment 13).

| Files | Tests: what must fail without the rule | Pass |
| --- | --- | --- |
| `phase/contract.py` (`solve(..., kernel_once=False)`, `_Run`), `dynamic/regroup.py` (`_held_solve`, the first solve and the one from `_off_bounds`), new `tests/tx/test_held_screen.py`; the docstring of the contract names the rule | (1) TX-4 and TX-9B at 1e-6 with a counter on `MaterialModel.discover`: at most 4 questions from the screens in the solve at the last event of TX-9B (as built 22). (2) A hash over the rows (t, s, order, x), equal with the keyword on and off, for TX-4, TX-9B, the cubic drum, the flooding drum. (3) The scan of 15.1 at five values of d, both sides of the change of set: outcome, set and bits equal. **Controls:** the refusal without a question from 0 down in place of from -tau fails (2) or (3) on TX-9B, where the kernel answers S at -9.1e-9; no question between -tau and 0 fails (2) on the flooding drum; the candidate kept from one line search to the next fails (4); a point read twice in a trial is caught by (4), which counts the reads; it moves no bit in (2) (corrected, TX-WO10-A). (4) A contract test with a stub kernel: its first answer is not adjacent, so the second trial asks; a second line search asks again. (5) A stub kernel that answers S at iota = -3e-8 after an adjacent candidate: the rule refuses without a question, as built the trial is accepted; this fixes the named exception of 15.1 | (1) to (5); the hash per run of `tests/f7` and `tests/tx` equal to the base; every steady suite of `phase/contract.py` unedited; F0; no pin moves (`phase/contract.py` is not among `COMPILER_MODULES`); the time of TX-9B logged, expected about half |

*Beside:* TX-WO6B, TX-WO6C, TX-WO8a, TX-WO11.

**TX-WO11** (Opus, about 220k): a resumed run is certified as a whole (15.2, 15.3; ADR 0066 Amendment 4, ADR 0067 Amendment 1).

| Commit | Files | Tests: what must fail without the rule | Pass |
| --- | --- | --- | --- |
| 1, the envelope | `schemas/run-checkpoint.schema.json`, `dynamic/checkpoint.py`, `runs/transient.py` (`_envelope`, role `program`), the F7 route's envelope, the catalogue text of `checkpoint_incompatible`, `control.recall` | (1) For each role one changed input: the refusal names that role; as built all say `inputs_sha256`. (2) An unknown and a missing name in `ints` and in `floats`: `integrator`. **Control:** two roles changed: the first in the order | no other code or pointer moves |
| 2, the record and the pins | `schemas/decision-record.schema.json`, `dynamic/decisions.py`, `runs/time_files.py` | (1) Entry `group` for a breakpoint without an event, a recorded event, a located one, a set changed at the same history: read back they give what `GroupRecord` has, on TX-4, TX-9B and the cubic drum. (2) Before any step: an earlier chunk, manifest, part or index removed, and one byte changed in each: `trajectory` or `decisions`. The missing index passes in silence as built. **Control:** the number of solves at the refusal is 0 | `forced_replay` keeps its bits; its divergence test stands |
| 3, the certificate | `verify/{trajectory,trajectory_checks,trajectory_steps}.py`, `runs/transient.py`, the catalogue text of `not_rechecked`, `tests/tx/{test_resumed,test_resumed_job,test_certificate}.py` | (1) TX-4, TX-9B and the cubic drum, stopped after their last event and in the middle, resumed: `VERIFIED`, and the certificate's document equals that of the run with the same cadence that was not stopped, but for the one statement. (2) The same after two resumes. **Controls,** with every hash made again so that only the certificate can see it: a holdup of an earlier row 1e-6 off, an earlier `group` with its events taken out, a written value changed: `FAILED`, each naming its column, point or row | (1), (2); the code named in 15.2 is gone |
| 4, the result | `schemas/transient-result.schema.json`, `runs/transient_result.py`, `verify/trajectory.py` | (1) The same request twice, with checkpoints: `result.json` byte-equal (as built it differs). (2) A stored row changed so that an item has no finite value: the job ends completed, `FAILED`, `value: null`, `reason: not_finite`; as built `internal_error` | surface pins only where a schema is served, in their own commit |

Exit: commits 1 to 4; `codehealth diff` not worse than the base. *Beside:* TX-WO10, TX-WO8a. *Not beside:* TX-WO6B, TX-WO6C, TX-WO8b.

**TX-WO6B and TX-WO6C** (R8, section 14; on `wp/TX`'s line after TX-WO7 has landed, since both touch files that WO7 changes). WO6B first or WO6C first, not beside each other: both change `application/v2_dynamic.py`. TX-WO9 needs both.

**TX-WO6B** (Opus, about 150k): a scenario in the request, and its conditions in the scenario (14.1, 14.2; ADR 0066, Amendment 3).

| Commit | Files | Tests: what must fail without the rule | Pass |
| --- | --- | --- | --- |
| 1, conditions (C-2, C-3) | `schemas/{dynamic-scenario,functional-program}.schema.json`; `dynamic/functional.py`, `application/v2_dynamic.py`; `tests/f7/{test_dynamic_document,test_events_inputs_functionals}.py`, `tests/f7/fixtures/dynamic-refusals.json` (the program goes into the scenario; no expected code changes, its pointer does where 14.2 says so) | (1) The drum of `examples/level-loop-*.json` with the event of 14.2 at 9.9 bar, falling, through `submit_run`: today `functional_program_invalid`. **Control:** the same event at 9.85 bar comes later, and without `programs` the refusal is today's. (2) A limit as `{kind, value}` and as a parameter of the problem with that value: the same events at the same instants, to the locator's tolerance. (3) A limit of kind `temperature` against a pressure: `expression_dimension_mismatch` at `/programs/<name>/...`. (4) An unknown variable id, an unknown kind, a program that no event names and that is wrong: each its code and pointer. (5) The condition `P - limit` is in the group "linear" of 2.6 | (1) to (5); the runs of `tests/f7` and `tests/tx` without a scenario event bit-equal (run hash plugin) |
| 2, the document in the request (C-1, C-4) | new `application/run_documents.py`; `application/{job_service,validation_service,operations,local}.py` (the docstring of `local.submit_run` still names `{sha256}`); one line of the route for `default`; `docs/interfaces-frozen.md`; `tests/tx/test_submit_run*.py`, `tests/test_f7_submit_run.py`, `tests/test_t07_w5a_operations.py` | (1) TX-4 to 60 s with `{document}` and with the `{artifact_id}` it became: `result.json` byte-equal, on Python, CLI, HTTP and MCP. (2) The same key in both forms: one job. **Control:** one number of the document changed under that key: `idempotency_key_reused`. (3) A scenario of 500 kB (inputs with 25,000 values): `get_job` answers below 20 kB. **Control:** the answer with the document in the request is above 500 kB. (4) Nothing is stored (rows of kind `dynamic_scenario` counted before and after) by: a capability with `read`, a document that breaks its schema, a revision that is not there, a budget above the ceiling, a used key. (5) The same document twice under two keys, and from two threads at once: one row, two jobs. (6) The refusals of the table in 14.1, code and pointer. (7) A stored file that was changed on disk: `invalid_request`, today's text. (8) `policy_id` left out runs with `TX-dynamic-v1` | (1) to (8); `stored_scenario` in `tests/tx/transient_support.py` goes, the tests use the public door |
| 3, the pin | `scripts/m07a_rc.py`, `tests/test_m07a_surface_chain.py`, `tests/test_t08_w2_surface_digest.py`, a support module for the decomposition | the link takes the new member out and gives the list before it exactly; with nothing taken out it fails | one tool moves, `submit_run`, in `inputSchema` only. **Not in this order:** its description (TX-WO9, after the card) |

**TX-WO6C** (Sonnet, about 150k; Opus if WO7 changed `Checks._segment` in its structure): the moves of 14.3. Mechanical: no value, message, refusal or order of evaluation changes. The names that move keep their text. A trial of commits 1 to 4 is `~/.cache/line07/d08tx8/moves.patch`, against 1eca90be6: to read, not to merge.

| Commit | What | Names |
| --- | --- | --- |
| 1, the contract, alone | `.codehealth/config.toml`: the entry `openflowsheet.dynamic`, with its comment made true, goes directly below `openflowsheet.verify`; the forbid rule of 14.3, `from` the four `verify.trajectory*`, `to` `dynamic.{formula,control,corrector,row_corrector,slope,start,trials,search,location,held_state,entering,run_rows,zero_crossing}`. Alone and first, because `codehealth diff` reads the contract of its base | none |
| 2, `rcond_1` | new `numerics/conditioning.py`: `TAU_ILL`, `SVD_DIMENSION_CAP`, `ONENORMEST_SEED`, `inverse_one_norm_estimate` from `verify/regularity.py`; `one_norm(matrix)`; `conditioning(matrix) -> Conditioning(inverse_one_norm, rcond_1, u_diagonal_ratio)`, `None` for an exactly singular matrix, the lines of `_measure` from `factorize` to `rcond`. Called by `_measure`, `solution_error_bound` and `dynamic/index.py: _estimate`, which loses its argument `scales` | importers of the four names take them from `numerics.conditioning`, tests and scripts too |
| 3, the route | `git mv` of `runs/transient.py` and `runs/transient_result.py` to `application/v2_time_route.py` and `application/v2_time_result.py`; the module's name in `scripts/registry_builtin.py`; `--write`; the comments in `messages/catalogue/notices.yaml` | `ROUTES`, `route`, `result_document`, `notices_of`, `Jumps` keep their names; `tests/tx/test_submit_run.py` imports the module |
| 4, the cycle | from `application/validation.py`: `compiled_errors`, `_compiled_findings`, `_judged_target`, `_f4_preview` to `application/v2_findings.py`; `revision_context`, `_ATTRIBUTE_FIELDS` to `application/revision_context.py`. From `units_v2/binding.py`: `validation_context` to `v2_findings.py`; its loop over the units stays behind as `unit_facts(registry)`. `v2_compiled_run.py` reads `revision_context(revision).attribute_kinds`, the same value, since `validation_context` replaces `models` only. **`revision_context.py` must not import `units_v2.binding`:** that module imports `v2_compiled_run`, and the first trial had a new cycle by it | `compiled_findings` and `f4_preview` lose their underscore; 3 test files import `validation_context` from `v2_findings` |
| 5, two functions | `verify/trajectory_steps.py: segments` into the split of the rows and the matching of the groups (its two loops); `verify/trajectory_checks.py: Checks._segment` into what holds after the restart (its lines to `return held`) and the steps (the loop over `part.rows`), with one helper for "the set after a group", written four times today | private |

*Check of WO6C.* (a) A hash per run of `tests/f7` and `tests/tx`, before and after: all equal, and the certificate documents in them byte-equal. (b) `tests/test_k04_regularity.py`, `test_t06_w3_regularity.py`, `test_t06_w14_identity.py`, `test_t06_w6_ensemble.py`, `tests/f6/test_binding.py`, `tests/f4/test_bnd_plumbing.py`, `tests/prisma/test_isotherm_admission.py`, the run-kind and surface suites; F0 with M1 to M9: rcond_1 and every certificate byte-equal. (c) `mypy`, `ruff`, `registry_builtin.py --check`, `generator_checks.py --affected`.
(d) `codehealth diff` with commit 1 as the base: no new edge against the layers, no new edge in a cycle, the debt not higher. (e) *Controls:* an import of `dynamic.formula` put into `verify/trajectory_steps.py` fails the test of 14.3 and the contract; an import of `dynamic.regroup` at run time fails the test. (f) **Pins that move:** `runs.json`, `tables.sha256`, `builtin-sha256.txt`, by the module's name of a route that is `declared`. No compiler hash (none of the files is among the 84 of `COMPILER_MODULES`), no served surface, no `model_version`.
*Beside:* nothing that changes `runs/`, `application/validation.py`, `application/v2_dynamic.py`, `units_v2/binding.py`, `verify/regularity.py` or `verify/trajectory*.py`: not WO6B, not WO7, not WO8b. WO8a may run beside either.

**Side by side** (two at a time; WO2d after WO2c, never beside WO5): WO1a and WO1b beside WO4 or F7-WO7b; WO3 beside WO2 or WO2b; WO8a beside WO5; WO6 beside WO7 only if WO7 leaves `runs/` alone. WO5, WO2 and WO2b share `dynamic/` and never run together. Critical path: WO1a, WO1b, WO2, WO2b, WO5, WO6, WO8b, WO9.
**Riskiest: WO5.** Deciding number: **E <= 1e-6 at rtol = 1e-8 for TX-9B as a flowsheet**, with its four events in order (the problem-level probe has 7.3e-8). There the noise of the kernel's solves (in the flooded drum a relative error of n is 1e4 times larger in P) meets the error test for the first time.
WO2b's cubic drum is the early warning: if its E at rtol = 1e-6 is above 100 rtol, WO5 does not start and the cause comes here. *It did (2026-12-26): R3's rulings are the answer, and WO5 starts when WO2c has passed.* (R5: WO2d too, since WO5's pressure events use its band; if WO2d is late, WO5 may start on the signed band, which moved no event of the drum.)

## 10. Verification gates

G1, after WO1b: A4 at 1e-12 in 15 entries; TX-6's deciding number; `tests/f7` passes unedited. G2, after WO2: A1 to A11, A16, A17 at rtol 1e-6 **and** 1e-8, with E and steps logged beside section 1's table; a value of E/rtol more than 5 times the probe's is explained before the gate closes, although it passes.
**Also in G2 (S2),** because the registered bands alone pass a wrong control (the review, `c.py Q`: an accept test 100 times too lax gives E/rtol 75, an order never above 3 gives 97 and 2.1 times IDAS's steps, and A1, A2, A5, A6 pass both): in every case the steps are at most 1.5 times the probe's in section 1's table, and at rtol = 1e-8 the order histogram has steps of order 4 and of order 5.
The probe's share of order 5 at 1e-8 is 30 % (TX-5) to 87 % (TX-6), with 7 to 55 steps of order 4, in the eight cases without TX-8; TX-8 is capped by H and is exempt from the histogram.
**G2b, after WO2c (R3):** its pass line in section 9, E_S as defined in 2.2; G2 is repeated, and a registered number that moved by more than the event bands explain is a stop. G3, after WO5: the same on the flowsheets; E on the registered scales. G4, after WO7: bitwise, one build, one platform (O-TX3: nothing promised across platforms). G5, before WO9: all, plus the wall time per accepted step of TX-9B as a flowsheet and its split into property calls, factorization and Python.
Steady results: F0 and the compiled pins unchanged in every order; only pins that carry `compiler_sha256`, the registry digest or the surface move.

## 11. Open questions, each with a default

| Question | Needs | Default |
| --- | --- | --- |
| Amend ADR 0066 A-8 as in section 3 (P1) | **the user** (the clause is signed) | build on it as Proposed |
| Restate TX-A3 with the locator's tau_loc (P2): the instant of an event to 4e-6 s at 4000 s in place of 4e-10 s | **the user**, on ADR 0083's card, since it changes a registered criterion | as ADR 0083 D5; until then WO2 reports both numbers and the first text as not met |
| Default rtol 1e-6 | the user's taste; a fact: WO5's wall time | 1e-6 |
| Is the child in-process enough for "a co-simulated unit"? 0.8 can then connect no FMU and no other external program (M5) | **the user** (scope) | yes; the process adapter comes with its first user |
| The row test's 1e-11 and the limits 10 and 1/20 | fact: WO1b and WO5 log the largest abs(rho_r)/a over its bracket, per row, and the refusals | as written |
| The doubling rule at j + 1 steps | fact: WO2's steps with and without it at rtol 1e-6; the worst closure over the steps | as written; one equal step if it costs more than 5 % and closure stays below 1e-11 |
| X13's rates as columns | a ruling in X13's ADR, before a reactor with holdup | columns |
| Keep the Jacobian across steps | fact: WO2's share, G5 | no, below a share of one half |
| Search for excursions inside a step (Q-S0-1) | fact: WO2 at rtol = 1e-4 | no |
| `event_noise` (S1): 1e-11, and 6e-3 rtol^2 above rtol = 4e-5 | fact: the noise of kernel solves, WO2b and WO5 log it | as written; the number rises if the noise on a kernel exceeds phi |
| The shortest step, 2^-48 of the time since the restart (M1) | fact: WO1b logs the smallest h/s_0 | as written |
| The certificate's 1e-9 per step (M4) | fact: WO6 logs the worst step and the check's share of the time on TX-9B as a flowsheet | as written |
| R-1289, a small feed that ramps to 0 ends `singular` | closed by R-1317 | |
| **R3, R4 (answered: accepted 2026-12-26, R-1379):** Amendment 1 of ADR 0083 (start step, band of a linear event (R5), floor, size of a quantity, their rows in the certificate) | **the user** (D2, D3, D4 and D7 are signed) | build on it as Proposed; it merges after the card |
| **R3, R4:** the 10 + 2 sqrt(n) weights of `state_jump` | fact: WO5 and WO6 log the largest `jump` | as written; it is a notice, so a wrong limit stops nothing |
| **R7 (closes the row above):** `state_jump` in a nearly rigid vessel says something true that is far below what most users care for: at rtol 1e-8 0.5 Pa | the user's taste, no hurry | as signed (A1-4). The other way: the weights of rtol = 1e-6 where rtol is smaller; that changes the signed sentence and needs an amendment of one line |
| **R7:** the start step looks a quarter of the way to the next stop (TX-FIX-A-7): a trace of 1e-8 mol/s ends typed at a horizon of 5 s and runs at 20 s | nothing | keep. Any limit has such a horizon; half the way at most is possible (the first step is at least 2 delta), and then one step over all the rest carries the change with nothing after it to test it. The end is typed. The guide says: "a gas that enters a full liquid too slowly for a bubble within a quarter of the time to the next change: lengthen the run or start with the gas in it" |
| **R7:** two rules without a case of the model's (TX-FIX-A-4) | fact for the second: TX-FIX-B's three flowsheets | the bracket in later steps: keep; it is the same line of code for every step, and leaving it out would need one more. `zeros_passed`: keep; if TX-FIX-B's runs are equal without it, the closing review may take it out |
| **R4:** the last bubble in a full vessel is found gone when P still moves by 0.11 bar (F7's boiling water, 1.9e4 weights at rtol = 1e-6). **At the other tolerances this case still does not reach 15 s with R4's start step:** `domain` at 7.6758 s at 1e-4, `not_converged` at 7.4711 s at 1e-8 (whether R3's or the built loop does was not run) | fact: WO2c logs `jump` there at rtol 1e-4 and 1e-8, and the bubble's part of the volume at the event | leave the locator; at 1e-6 the run ends and has the notice. WO2c takes the case at 1e-6 only, logs the refusals at 1e-4 and 1e-8, and does not repair them. If the jump does not shrink with rtol, the volume fraction at which a slot counts as gone (FINDING F7-WO4-3) is a question for F7's rulings, not for TX |
| **R4:** item 4 lets an error that x and the ledger share add up, 1e-9 of the bracket per step | the user's taste, on the card; the remedy is one sum per column: the signed defects over a, summed over the steps, at most 1e-9 of gross with its floor. In a sound run the sum telescopes at order 1; at order 2 to 5 this was not run | as written, with the sentence of section 3; WO6 logs the sum, and it becomes a limit when it is below 1e-11 in the registered cases |
| **R4:** the noise of the pressure in a vessel full of cold liquid near 1 bar, 4e-10 bar, is above the band of 2.2e-10 bar (2.6) | fact: WO5 logs it in the flooded segment | as written; the guide names it. (R5: the failure can be one false event without a message.) If a flowsheet needs such an event, S_g gets for each column the rounding of the contents through the held matrix, one back substitution per accepted step |
| **R3:** a vessel full of water takes short steps of order 1: 280 steps and 178 rejections for the last 38 s of the flooding drum, all on the liquid outlet's flow | fact: WO5 logs steps and rejections in the flooded segment | leave it. (R4: with the new restart state the 1 m3 drum has 1 rejection in 200 steps; the 0.5 m3 drum still 344 in 581. Why was not looked into.) Every doubled length is refused with 1.6 times the allowed error. This is consistent with a flow that only the change of the density fixes: at order 1 it lags by h/2, so a new length shows as an error, and the order cannot rise because no two steps are equal. A wait of k + 1 steps after a refused doubling gives 64 rejections and 490 solves instead of 178 and 594, and moves no registered case by more than 3 steps; worth its own order only if WO5's flooded segment has more than one rejection per four steps |

| **R5:** a function that is not linear keeps the signed band and can be counted on noise above about 10 bar at rtol 1e-5 and more | fact: a flowsheet that needs one | the guide's words. The way to go, not built: the check's test of whether g is linear *enough where it is read*: the change of g over x +- 1e-10 (abs(x) + s), column by column, taken as the band. No third rule is tried before a case asks for it |
| **R5: `event_noise` is no bound between the tolerances at which it was measured** (2.1e-8 of the size at 3e-5 against phi/S = 1e-11): events can be false there with every band | fact: WO2d logs the noise at 1e-6, 3e-6, 1e-5, 2e-5, 3e-5, 6e-5, 1e-4, 3e-4 and 1e-3 on the drum and the water vessel, and the cost in solves of **one more iteration of the corrector on every state at which an event with algebraic columns is read** (with it: at most 9.3e-15 at the four run) | as written, since the default rtol 1e-6 is measured sound; the guide names 1e-5 and up. If the iteration costs less than 10 % of the solves, it is the better cure and goes to the orchestrator: with it the signed band covers every function, linear or not, and S_g is needed only if that fails. **(R6) Answered: it failed** at 3e-5 with the matrix at hand (TX-WO2e-1), and with a new matrix near zero it costs too much (TX-WO2f-1). Both are built, S_g and the update; 2.6 |
| **R5:** a pure number has the floor 1e-9 of its kind, so a level is resolved to 1e-8, 100 times coarser than a level written as a multiple | the user's taste, no hurry | leave the floor (it is signed for all run kinds); the guide says how to go below it |

## 12. Not verified

No OpenFlowsheet code was run. The probe has dense matrices, no bounds, no phase kernel, bands of zero width in its events, and reads the same rows as the references. TX-7S, the counterexamples, the decision record, resume, and rows of more than 8 columns were not run.
Of section 3: no property kernel, so no measured noise of a real row; that the rows of 0.8's units are linear in flux columns or products m h is read from `ConnectionTerm`, not from every unit. The restart rule was tried with breakpoints on TX-6, 100 restarts of the chain and TX-8, not with an event that moves amounts between columns, which 0.8 does not have (rule 5).
Written in after the review and not run by anyone: the norm per instance on a real flowsheet, the certificate's bracket with P_r in place of G_r, the certificate on a trajectory with events, the floor 2^-48, the exchange with a breakpoint at the same instant. The order histogram in G2 is from a run of the probe (LINE08-TX-FIX); the other numbers marked "the review" are quoted from it.
The bound "3 gross" is derived for a flux that keeps its size over a step. Growth 1.62 per doubling at order 5 is not bounded; no run came near it. The checkpoint with X was not run.
**Of R3 and R4.** The start step, the look at an entering component, E_S, the floor and the band at the state were run in trial copies (R4: `~/.cache/line07/d08txr4.kg7b`, `t/`; not to be merged). Not run: the start row in a stored trajectory, the certificate's checks of it, the two notices, the start step made again for a shorter h with a success (it occurred once, and ended typed). The bound on the lag assumes a constant z'' over the first step. E_T on the drum was read at 27 times.
Not run: a start step at a resumed run, two units whose sets open at one instant, a component that enters a two-phase volume, X07b's or X13's units. No reference exists for the water drums that flood, so for them only the end and the closure were checked. The pass of the repair on the heater was tried for one flowsheet, with the zero written by hand.

**Of R5.** Run in a trial copy (`~/.cache/line07/d08txr5.sVQp`, `t/`; not to be merged). The pair of vessels is emulated from one, no flowsheet with two was run. The reading of the structure was tried on 19 functions outside the code, abs, max and a condition among them. No run ended `event_chattering` with either band, so the guide's words on it rest on the slide guard's text. Not run: a linear event over columns of two units, an event with a resume in its band, the notice, X07b's or X13's functions; the event before delta and its two ends are the check's numbers and WO2c's to build.

## 13. The rulings of LINE08-D08-TX-R3, -R4, -R5 and -R6 (2026-12-26)

`derivation-checker` (D08-TX-CHECK4) did not confirm R3's rulings 1 and 3; the rows below are R4's. D08-TX-CHECK5 confirmed R4's 1 with changes and refuted its 3; rows 1c and 3 are R5's.

| Question | Ruling | The number | Closed by |
| --- | --- | --- | --- |
| 1. Restart where a column jumps | Start step wherever the open set is not the one of x_0's solve; the restart state is its solution less delta times its slope, the first step at least 2 delta; 2.5 | lag at most abs(D_2) of the first test; the checker's case: 14 weights to 5e-7, 5 s in place of 0 s | the user (Amendment 1), default: build |
| 1b. Its row | At s = delta, stored with the first accepted step and only before a longer one; section 7 | 2.8e-10 s after 3.4e-7 s cannot occur; nothing changes in F7-WO8 | the same card |
| 1c. An event before delta (R5) | Not located: a notice with its bracket, a typed end if it has an action; 2.5 | as R4 had it 1.25 s in place of 0.28 s | the same card |
| 2. The scale of the error | E_S over nominal plus largest value so far; registered cases keep theirs; an enthalpy counts from its reference, so the temperature is judged too; 2.2, words in 4 | 6.6 rtol; smallest mutation 15 times the band; 1.6 K against 0.08 K | the user, on the same card |
| 3. phi with a kernel (R5) | Scale it by S_g at the state that is read **only for a function whose derivatives by the algebraic columns are constants of the problem**; all others keep the signed band; `event_in_band` stays; 2.6 | a pair of vessels at 100 bar: at 1e-4 1 false event with the signed band, none with S_g; at 3e-5 2 and 1, because of `event_noise` (section 11); the drum's events all found, both ways | the user (D4's text), default: build |
| 3b. The text of 3 after its check (R6; D08-TX-CHECK6) | "Linear" is defined by the function; a jump in a unit's Python function is a stated limit, no code; one event of a function that opens in its band, and the order of two near events, are accepted; the notice only where the memory is `in_band`; 2.6 | delta 1.2e-7 bar for two pressures at 100 bar and 1e-4 | the same card |
| 3c. The further update (R6) | Part of the amendment (A1-6), no promise in rtol; 2.6 | noise at 3e-5 2.1e-8 without it, 9.2e-11 with it, band 1e-10 | the same card |
| 4. Closure of rounding | Gross not below s_q, named in the certificate; section 3 | an unbooked loss: 1e-10 s_q in all, 3e-8 mol, never more than atol; an error that the ledger shares: 1e-9 s_q per step | the user (D3's text), default: build |
| 5a. Singular block | Refuse below 1e-15; section 7 | singular at most 3.1e-17, sound at least 1.0e-10 | the orchestrator |
| 5b. Downstream zero form | A fault; the zero is passed on; section 7 | 20 solves instead of 81 | the orchestrator |
| 5c. Exchanged attributes | Refused by the index; section 7 | | the orchestrator |

**R7 (2026-12-27), after WO5 and TX-FIX-A.** No sentence of ADR 0083 or its Amendment 1 changes: with rows 1 and 2 the two sentences of A1-1 that TX-FIX-A-8 names hold for every event, and A1-4's limit stays. Scripts: `~/.cache/line07/txr7`; numbers: `docs/TX_DECISIONS.md`, "D08-TX-R7". Register: R-1405, R-1406.

| Question | Ruling | The number | For 0.8.0 |
| --- | --- | --- | --- |
| 1. Two events in one gap | An event is located exactly where its own search ended on a solved length; 2.5 e | wrong instants in 288010 random events: 0 (as built 15620, TX-FIX-A's proposal 1537) | needed: a wrong run without a word |
| 2. The restart after a declared event | Not a jump of the model's: the held solve stopped with P 19 weights off. Newton's updates go on until one is at most 0.1 weights; 2.5 rule 1 | 9 of 43 tolerances end early without it, 0 with it | needed: an acceptance case |
| 3. A derivative that is rounding | An entry that moves its row, over the whole size of its column, by less than 1e-13 of the row's terms is zero for the refusal; F7 rulings R4, 1.4 | rounding at most 1.1e-15, the smallest entry on a needed matching 1e-3 in the tests, 7.5e-10 in the drum with kappa = 1e-14 /Pa | needed, small: it turns an end at 2490 s into a refusal at the start |
| 4. `state_jump` | The signed limit stays; it is a fact of the record with its size in the unit, no limitation; 2.5 | 2.2 weights at rtol 1e-6; 453 at 1e-8, which are 0.5 Pa | no build; WO6's words |
| 5. The margin in a flooded vessel | Accepted, with the product's scales | rcond_1 = 498 bar kappa: the notice (1e-8) begins at kappa = 2.0e-11 /Pa, water has 4.5e-10; TX-A17's 1e-7 at 2.0e-10 | no build |
| 6. Horizon; rules without a case | Keep all three; section 11 | | no build |

## 14. The rulings of LINE08-D08-TX-R8 (2026-12-27)

Three questions that TX-WO6 left (`docs/TX_DECISIONS.md`, findings TX-WO6-A and -B, "MISS, code health"). 14.1 and 14.2 change ADR 0066 (its Amendment 3); 14.3 changes no text that is accepted.
Work orders: TX-WO6B (14.1, 14.2) and TX-WO6C (14.3) in section 9. Registers R-1419 to R-1421. "The trial": scratch copies of 1eca90be6, removed; the scripts, the logs and the patch of 14.3 (`moves.patch`) are in `~/.cache/line07/d08tx8` on TR09. The patch of 14.2 was not kept.

### 14.1 How a user gives a scenario (TX-WO6-A; R-1419)

**Ruling.** `submit_run` takes the scenario in the request, `documents.dynamic_scenario = {"document": {...}}`. **Submission stores it and puts its artifact id in its place before a job exists.** The job, its request, its hash, the worker, a checkpoint and a resume see `{"artifact_id": "dynamic-scenario:<sha>"}` only; `<sha>` is the SHA-256 of the document's canonical bytes, its `document_sha256`.

*The schema.* Only the request schema of `submit_run` changes (`application/operations.py`, `SUBMIT_RUN_REQUEST`): `documents` becomes

    {"type": "object",
     "properties": {"dynamic_scenario": {
        "type": "object", "additionalProperties": false, "minProperties": 1, "maxProperties": 1,
        "properties": {"artifact_id": {"$ref": "job.schema.json#/$defs/artifact_id"},
                       "document": {"type": "object"}}}},
     "additionalProperties": {"$ref": "job.schema.json#/$defs/run_body/properties/documents/additionalProperties"}}

**`job.schema.json` does not change**: `run_body`, and with it `submit_job`, keeps the two forms of B-5. No `oneOf` for the new member, because `schema_check` gives an error below a `oneOf` the pointer and the text of the whole member. Every other role, `revision` first, has no form `{document}`: a revision comes in through `commit_change`, which validates and audits it. A later kind with a document of its own adds its role here, by its own amendment.

*The steps,* in `JobControl.submit_run`, after the right, the canonical form and the request schema are judged as today:

1. `given(request)`, new module `application/run_documents.py`. If `documents.dynamic_scenario` is an object with the one member `document`: validate it against `dynamic-scenario.schema.json`; make the bytes with `canonical_json`; return the request with the reference in its place, and the record `{artifact_id, sha256, bytes}`. Else the request as it is, and `None`; `run_body`'s schema then judges it, also for a caller of the Python class, who does not pass `dispatch`.
2. `job_request` and `JobRequest.from_document` on that request, unchanged. So the request's hash is that of the request with the reference.
3. `_submit`: the ledger first, as today. A known key ends here and stores nothing.
4. `admit`, with the new argument `held`, the artifact ids whose content the caller has: `_check_document` does not look these up. A refused admission stores nothing.
5. `register(store, files_root, record)`: `atomic_write_bytes` to `run-documents/<sha>.json`, then in one write transaction the row, unless the id is there (`artifact_in`). The row: `job_id` null, kind `dynamic_scenario`, name `<sha>.json`. The form is the one of a registered policy (`solve_policy_registry.py`, ADR 0078 D4.4).
6. `accept_job`, unchanged. If it refuses (the limit of active jobs, by a race), the stored document stays and does no harm.

*What follows from it.*

| | |
| --- | --- |
| Idempotency | The same key with the same document gives the same job, whether it is sent as `{document}` or as the `{artifact_id}` it became. One changed number under the key is `idempotency_key_reused` |
| Hash | `request_sha256` has the content through the id |
| What a job returns | The reference, 81 characters. `get_job`, `wait_job`, `list_jobs` and `cancel_job` give the whole request back at each call; an inline document would come back each time |
| A second run, a resume | Send `documents` as the first job's `request.body.documents` has them. A resume compares `document_sha256` of the documents (TX-WO7's envelope), so the full document serves as well |
| Bundle | A replay bundle of a run in time holds the document itself, `artifacts/dynamic-scenario.json`, never only the id: a bundle is read in another project |
| Size | The limit is that of a request: HTTP and MCP over HTTP refuse a body above 1 MiB (`invalid_request`, `limit_bytes`); Python, the CLI and MCP over stdio have none. No second limit. 1 MiB is about 50,000 numbers in the inputs |
| Rights | `execute`, as for every job. A capability with `read` only is refused before step 1, so nothing is stored; it can read a stored scenario with `get_artifact`, as every artifact. No capability has a limit on documents, and none is added: `max_active_jobs` bounds what a client can store |
| Validation | `validate(revision, transient)` stays without a scenario |

*Refusals.* All before a job exists, on every surface:

| What | Code | Pointer |
| --- | --- | --- |
| `document` and `artifact_id` together, or neither | `invalid_request` | `/documents/dynamic_scenario` |
| the document breaks its schema | `invalid_request` | `/documents/dynamic_scenario/document` and the member's own pointer |
| `{document}` for another role | `invalid_request` | `/documents/<role>` |
| a kind that has no scenario | `invalid_request` (today's) | `/documents/dynamic_scenario` |
| an id that is not stored | `not_found` (today's) | `/documents/dynamic_scenario` |

What needs the revision (another `content_hash`, unknown instances, a start) stays with the binder, in the job, with the pointer `/documents/dynamic_scenario` and the member's own pointer in the document.

*`policy_id`.* The route also takes the reserved `default`, for its kind's one policy `TX-dynamic-v1`. Today `submit_run` fills in `default` when the member is left out, and the route refuses it `not_found`.

**Pins that move:** the served list of tools in one tool, `submit_run`: its `inputSchema` in TX-WO6B and its description in TX-WO9, each one link of the chain in `scripts/m07a_rc.py` with its decomposition, as F7-FIX-D did (c_27, c_28). The list has 476,564 characters today, and `job.schema.json` stands in the answer of each job tool with about 34,000.

**Rejected.**
- *The engineer's form, the document kept in the job's request and stored by the job.* It changes `job.schema.json`, so every job tool moves; the document stands in the jobs table and as an artifact; every look at the job returns it, up to 1 MiB, and `list_jobs` once per job; and one scenario has two hashes, inline and by id.
- *An operation that stores a document* (the 42nd). A second call before each first run, with a key, a ledger entry, a right, four bindings and a reviewed text of its own, for one kind of document.
- *`{document}` for every role.* It lets a revision in past `commit_change`.
- *The scenario's schema in the tool's schema.* 13,700 characters in every session's list of tools, and with 14.2 it cannot be served at all: the grammar of an expression is recursive, which `mcp.self_contained` refuses. `check_admission` serves its `revision` as an object too. The description has the smallest valid scenario instead, and a refusal names the member.

### 14.2 Where a condition of the scenario comes from (TX-WO6-B; R-1420)

**The finding holds, by a run.** The steam drum of `examples/level-loop-*.json` with one scenario event, through `submit_run` at 1eca90be6: the job is `failed`, `unsupported`, `functional_program_invalid` at `/documents/dynamic_scenario/events/0/function`; a member `programs` in the scenario is `schema_invalid`.
**A second gap (D08-TX-R8-1), met in the same run:** given its program, `P - 9.95e5` is refused `expression_dimension_mismatch`. A constant of the grammar has no unit, and `names.parameters` takes ids of the problem only, so "pressure less 24.5 bar", which the guide tells the user to write, cannot be written unless the flowsheet has a parameter with that value.

**Ruling. The scenario holds its conditions.** Three changes of two schemas, no role, no new kind of document:

1. `dynamic-scenario.schema.json` gets the optional member `programs`: `{<name>: <functional program>}`, `<name>` of the schema's `name`. Absent is empty. `program_output.program`, in `function` and in an action's `value`, is **a name in `programs`**, no longer a SHA-256.
2. `functional-program.schema.json`: `outputs[].expression` is **the expression document itself** or `{"builtin": "time"}`, no longer a SHA-256.
3. `names.parameters.<name>` is a parameter id, or **a value with its kind**, `{"kind": "pressure", "value": 2450000.0}`, in the SI unit of the kind, as every other value of a scenario.

An event then reads:

    "programs": {"limits": {"program_format": "openflowsheet-functional-v1",
       "names": {"variables": {"P": "drum~x[p]"}, "parameters": {"high": {"kind": "pressure", "value": 2450000.0}}},
       "outputs": [{"id": "over", "role": "event", "quantity_kind": "pressure", "expression":
          {"expression_format": "openflowsheet-expression-v1", "quantity_kind": "pressure",
           "body": {"op": "sub", "args": [{"v": "P"}, {"p": "high"}]}}}],
       "parameters_from": []}},
    "events": [{"id": "trip", "function": {"program": "limits", "output": "over"}, "direction": "rising",
       "priority": 1, "actions": [{"set": {"specification": "q_drum"}, "value": 0.0}]}]

*The binder.* `bind_dynamic` loses `programs` and `expressions` and reads `scenario["programs"]`; `program_outputs(document, variables, parameters)` loses `expressions`. The id of an output stays `<program SHA-256>:<output id>`, so nothing that records it changes its form; the hash now covers the expression. A value with a kind has the internal id `constant:<name>` in the row's names and is put into the parameters that the built row reads; it is no parameter of the problem, no time input can set it and it has no derivative, so the rule of 2.6 for a linear condition holds unchanged.
Every program is bound, also one that no event names. *Refusals,* with the document `scenario`: an event that names no program or no output, `functional_program_invalid` at the event's `function` or `value` (today's); a fault inside a program, today's codes at `/programs/<name>` and the pointer in the program (today: `/events`); an unregistered kind of a value, `functional_program_invalid` at `/programs/<name>/names/parameters/<name>`.
*Identity.* The scenario's hash covers all of it: one input in the checkpoint's envelope, one file in the bundle, one artifact.

*The trial* (changes 1 to 3 in the scratch copy, through `submit_run`, 600 s, every step): without an event the run is VERIFIED in 63 steps. With `P - limit` falling, the run is VERIFIED and the event is at 96.747 s for a limit of 9.90 bar and at 156.411 s for 9.85 bar (79 and 78 steps), so the limit in the scenario is what is read.
An event that names no program is `functional_program_invalid` at `/documents/dynamic_scenario/events/0/function`. A limit of kind `temperature` is `expression_dimension_mismatch`, and an unknown variable is `functional_program_invalid`; both still have today's pointer `/events`, which TX-WO6B makes exact.

**Rejected.**
- *A role for programs.* An event would then need two or more documents beside the scenario (each expression is one more), in a form that names one document per role.
- *The lists beside the events, with the references by SHA-256 kept.* The least change in code. But whoever writes a condition would have to make the canonical form of ADR 0002 and hash it, first the expression, then the program with that hash in it. A client of the MCP tools alone cannot do that.
- *Records of the revision.* A revision v2 has no functional records, and D5 keeps a scenario out of the model, so that one revision serves every scenario.
- *Refuse such events in 0.8.* Left would be time inputs, control loops and the units' own events. A user could not trip a feed at a level or a duty at a pressure, nor get the instant at which a value is passed. The binder, the location and the certificate for it are built and tested; only the door is missing.
- *A constant with a unit in the expression grammar.* It would change a document that kinetics use too, for one use.

The form by SHA-256 can come back beside these when something stores expressions; that is additive (as B-5 says of `{sha256}`).

### 14.3 Where the route and the certificate stand (R-1421)

Measured, `codehealth diff` of 1eca90be6 against 0b6358c98: 16 failures, 8 of them edges against the layers, 7 edges in cycles, 1 the sum of the debt (18.70 to 48.90). The new files themselves score 9.4 to 10.0. **Ruling: four moves, one of them with a changed order of two layers.**

| What | From | To | Why there |
| --- | --- | --- | --- |
| The route of a run in time and its result document | `runs/transient.py`, `runs/transient_result.py` | `application/v2_time_route.py`, `application/v2_time_result.py` | A route binds a revision, and the binder is in `application`, as the steady routes are (`v2_compiled_run`, `revision_routes`). `runs/` keeps what a run kind is to those above it: lookups, the request, the protocol of a route, the files of a run (`time_files.py`, which reads nothing above) |
| F2's findings that the compiled route keeps, with F2's context of a revision and its units; F2's context without the units | `application/validation.py`; `units_v2/binding.py` (`validation_context`) | `application/v2_findings.py`; `application/revision_context.py` | The binder needs them and `validate` needs the binder. In modules of their own, below both, there is no cycle, and the old upward edge `units_v2.binding -> application.validation` goes too |
| The estimate of `rcond_1` | `verify/regularity.py` | `numerics/conditioning.py` | It is the one thing that `dynamic` takes from `verify` |
| The order of `dynamic` and `verify` | `dynamic` above `verify` | **`verify` above `dynamic`** | The order was wrong, see below |

**Why the order was wrong.** The certificate reads what the calculation left behind, so the judge stands above the maker, as `verify` stands above `run`, `orchestrator` and `models`. `dynamic` was put above `verify` for one number, the estimate of `rcond_1` (DECISION F7-WO3-7), before there was a certificate of a run in time. With the estimate in `numerics`, where both may read it, no module of `dynamic` needs `verify`.

**Independence (section 7, item 4).** Until now a test holds that `verify/` does not import `dynamic/formula.py`. The new order would allow more, so it is made stricter: the four modules `verify/trajectory*.py` import at run time **`dynamic.inputs` and `dynamic.reopening` and nothing else of `dynamic`**. The first is the scenario's inputs at a time, the second opens rows in a recorded set; neither imports another module of `dynamic`, so neither reaches the formula, the control, the corrector or the search. *Added by R-1454:* `dynamic.functional`, which evaluates the program of an event or an action of a document at a state; it too imports nothing of the integrator. A test holds it as a list of what is allowed, so that a new module of `dynamic` is refused too; a rule `trajectory-certificate-not-through-the-integrator` in `.codehealth/config.toml` names the solving modules.

**Rejected.**
- *`runs` above `application` in the contract.* Five modules of `application` import the lookups, the request or the protocol from `runs`; that is a cycle, not an order.
- *The binder below `runs`.* It stands on `v2_compiled_run`, which imports 13 more modules of `application`: the calculation engine, which belongs in a layer of its own below `application`. That is right in the long run and is a campaign, not a repair before 0.8 (question in 14.4).
- *The host gives the route its binder.* The edge is then hidden, not gone.
- *The four modules of the certificate in `dynamic`, or above both as entries of their own.* The first puts the judge into what it judges; the second leaves `verify` split by an exception for one number.
- *A folder for the eight modules of a run in time.* It removes no edge and changes every importer; it comes with the engine's own layer.

*The trial* (`moves.patch`, against a base that differs from 1eca90be6 by the contract alone): `codehealth diff` PASS, no failure. 8 edges against the layers are gone and 10 edges in cycles, the seven of TX-WO6 and three older ones; no new one. The debt stays 56.20: what is left is in single functions, 14.0 in `Checks._segment` and 8.0 in `segments`, which commit 5 of TX-WO6C splits.
`mypy` on all of `src` is clean, and 136 tests pass (`tests/tx/test_submit_run.py` and `test_certificate.py`, `tests/f7/test_index.py`, `test_k04_regularity.py`, `tests/f6/test_binding.py`, `tests/f4/test_bnd_plumbing.py`). A first cut had `validation_context` in `revision_context.py` and made a new cycle through `v2_compiled_run`; the table has the second.

### 14.4 Not decided, and not verified

| Question | Needs | Default |
| --- | --- | --- |
| `budgets` in `submit_run`. A run in time can take longer than a capability's default of 300 s; today a budget is stated by `submit_job` with the `{artifact_id}` form, or the run goes on from its checkpoint | the user's taste, no hurry; it is additive | not in 0.8 |
| A layer of its own for the calculation engine, below `application` | the user (scope): a campaign over about 40 modules | after 0.8 |
| Does an MCP client without the documentation write a scenario from the smallest one and the refusals? | a fact: one session with a model that has the tools only, in TX-WO9 | the text as it stands; if it fails, `list_capabilities` gives the schema's id in the kind's `document_kind`, which is null now |
| `_Vessel.start` (`v2_time_start.py`), 5.0 of the debt in a file of 9.5 | nothing | leave it |

**Not verified.** 14.1 was not built, not in the trial either: its steps and refusals are read from the code. That `document_sha256` is the SHA-256 of `canonical_json` was run. The trial of 14.3 ran the 136 tests named there, not the suites, not F0, not a hash per run, and it has no test or rule tried against a planted import. In the trial of 14.2 only the events were tried, not an action's value from a program. TX-WO7 changes `runs/transient.py`, `runs/time_files.py` and `verify/trajectory_checks.py` at this moment; the moves were tried without that.

## 15. The rulings of LINE08-D08-TX-R9 (2026-12-27)

*Authority and scope.* Design lane (`specifier`), for the 0.8 line, at 5cf7b2c4e. It rules the phase screen of a held solve (15.1), what a resumed run may claim (15.2) and five smaller points (15.3). Where 15 differs from section 7 or from an accepted ADR, the difference is **Proposed**: ADR 0064 Amendment 13, ADR 0066 Amendment 4, ADR 0067 Amendment 1; one card, `docs/briefs/TX-R9-card.md`.
Work orders TX-WO10 and TX-WO11 in section 9. Registers R-1428 to R-1431. Scripts and raw numbers: `~/.cache/line07/d08tx9/` on TR09 (`variant.py` has the rules, `bat.py` the runs, `scan.py` and `scan2.py` the case made to break them).

### 15.1 The screen of a held solve (R-1428)

**What happens.** TX-9B at rtol = 1e-6, the vapour that leaves a drum full of liquid at 2417.896 s. The held solve opens in the set LIQUID on the boundary. The liquid must fill what the last vapour left, P falls by a little, and LIQUID's own root there has iota = -2.32e-6: it is not stable, and the right answer is the old set. As built the screen finds that out by asking.
Every trial with iota < 0 asks the kernel, one cold PH flash of 0.4 to 0.7 s. On a line search from the boundary iota is linear in alpha, so the trial is refused until 2^-j abs(iota_1) is within the room that is left to -tau, tau = 1e-8:

    first line search:   room 1.0e-8,            j = ceil(log2(2.324e-6 / 1.0e-8)) = 8:     9 questions (measured 9)
    second, from -9.09e-9: room 9.1e-10,         j = ceil(log2(2.324e-6 / 9.1e-10)) = 12:  13 questions (measured 13)

After two line searches at the wall (`phase_wall_patience`) the solve restarts in the kernel's set at the first refused trial. So it is **one** held solve with 22 questions and 12 s, not two solves, and the halvings cannot succeed: they measure tau.

**Three facts.**
1. *The question has two parts:* is the frozen set S the kernel's set there, and which set is. The closure refuses S where a stationary composition W of a tested model has tm(W) < -tau (`phase.trials.TAU_TM`). So does the kernel, with the exceptions named under "Why no digit moves".
2. *Below -tau iota answers the first part.* It is tm at the tracked W, defined only where W has converged, is not trivial and is a minimum (ADR 0064 D5). So iota < -tau **is** a witness against S, the one the closure would name.
   *Between -tau and 0 it answers nothing.* There the closure accepts S, and the kernel need not: on TX-9B it answers S at iota = -9.1e-9, on F7's flooding drum two phases at every value from -9.3e-9 to -1.9e-11, since a PH flash also weighs the enthalpy and keeps any slot above 1e-12. "The kernel's own 1e-8" (TX-PROF) is that of its stability test only.
3. *The second part is read once.* The contract reads the reported sets only through `select_restart`: the first trial of the last line search whose signature is adjacent to S. Once a line search has such a trial, no later signature of it is read by the restart, the counts or the run in time. The trace's `trial` events and `ContractResult.flags` do differ, which matters before the keyword is ever offered to a steady solve.

**Ruling.** `contract.solve` gets a keyword, off by default, that `Regroup._held_solve` sets. With it:
- (a) when the present line search already has a refused trial whose signature is adjacent to S, a later trial of it whose least iota, or the witness of the search that stands in for an untracked slot, is **below -tau** is refused **without asking**, and reports that signature. A line search begins at each Jacobian and at the opening of an attempt;
- (b) all else is as built. The flag is raised below 0; a trial between -tau and 0 asks, each time; the flags `amount` and `refused` ask; without an adjacent candidate each flagged trial asks. Every point is read once per trial, in order: the tracked W moves on with each read, so a missing read changes digits. A second read of every point once a candidate is there moves no bit of the four runs; the contract test of (4) catches it by its count (corrected, TX-WO10-A). Closure, restart, opening check, patience and cycle rule are untouched.

**Why no digit moves.** By facts 1 and 2 a trial is refused under (a) where the question would have refused it, and by fact 3 the restart is the same. So the accepted iterates, the restart state and the set are the same floating-point numbers. **Exceptions** (corrected after the check, `docs/reviews/LINE08-TX-CHECK7.md`): the kernel's flash answers S all the same where its search misses W; the new phase would hold less than tau_beta = 1e-12 of the matter (ADR 0064 D1, `within_tau_beta`), which needs a dissolved trace with K above about 1e4, or a heavy trace in a vapour with K below about 1e-4; its answer is a set of the same name at another T; or it is a delegating method, whose answer does not rest on tau.
There a trial is halved that would have been accepted: the digits after it can move, and a solve can end otherwise than as built (with a stand-in kernel 6 of 1500 solves). No state is accepted that the closure refuses. "Bits equal" is therefore measured for the cases below and is no property of the rule; gases such as N2 or H2 dissolved in water near 1 bar are in the range of K.
**What stays.** A converged state is judged by the closure, which is unchanged: it is a state of the recorded set by the kernel's own test. No phase is missed that is found today, since no trial is accepted that is refused today. R2's bands, the watch functions and the event's location do not read this screen.

**Measured** (one thread; the tests' fluid with `pure_evaluate`; time of the run without its certificate, s):

| Case, rtol | as built | ruling | E, both | Bits, instants, groups |
| --- | --- | --- | --- | --- |
| TX-4, 1e-4 | 20.3 | 8.9 | 6.66e-04, 6.7 rtol | equal |
| TX-4, 1e-6 | 22.1 | 11.4 | 4.16e-06, 4.2 rtol | equal |
| TX-4, 1e-8 | 28.2 | 16.4 | 4.94e-08, 4.9 rtol | equal |
| TX-9B, 1e-4 | 25.0 | 10.0 | 1.22e-04, 1.2 rtol | equal |
| TX-9B, 1e-6 | 24.5 | 13.7 | 2.26e-06, 2.3 rtol | equal |
| TX-9B, 1e-8 | 30.1 | 18.5 | 3.20e-08, 3.2 rtol | equal |
| cubic drum, 1e-4 | 15.9 | 15.8 | 1.41e-04, 1.4 rtol | equal |
| cubic drum, 1e-6 | 22.4 | 22.2 | 6.52e-06, 6.5 rtol | equal |
| flooding drum, 1e-6 | 12.2 | 12.3 | no reference | equal |
| trace of N2 in liquid NH3, 1e-6 | 2.8 | 2.8 | no reference | equal |
| F7's vessel, C = 5, fixed step | 20.2 | 20.1 | no reference | equal |
| F7's vessel, C = 3, the bubble of F7-WO4-3, fixed step | 19.2 | 19.2 | no reference | equal |
| F7's vessel, C = 1, fixed step | 3.6 | 3.6 | no reference | equal |
| TX-1, -2, -3, -5, -6, -7B, 1e-6 | 0.3 to 1.1 | the same | 1.2, 3.5, 7.4, 3.8, 1.3, 2.3 rtol | equal: no phase point |

The rules side by side, TX-9B at 1e-6: as built 24.5 s; **ruling 13.7 s, bits equal**; no question between -tau and 0 either 12.4 s, bits equal here; band 1e-7 17.9 s, bits move; band 1e-5 11.7 s, bits move; no screen at all, the closure alone 11.7 s, bits move. In all of them E = 2.265e-6 and no instant moves.

**The case made to break it.** The held solve at the last event is repeated with its held energy moved by a part d of its size, so that its root goes from one set to the other and comes to lie just inside -tau.
*TX-9B* (rtol = 1e-4), d = 0 and +-1e-7 to +-1e-3: 11 of 11 solves have the same outcome, set and bits, the last one in LIQUID and the others in two phases; at most 8 flashes in place of 34 to 43.
*The flooding drum* (rtol = 1e-6), 54 values of d between -5e-6 and 5e-6, twelve of them between 2.5e-10 and 1e-9, where the set changes: outcome, set and bits equal in all; at d = 0 18 flashes in place of 23, since most of its trials lie between -tau and 0. Without the questions there the bits move at d = 2e-10 and below, with a band of 1e-5 at -5e-10 and below; and where the solve fails, both fail at another state.
**FINDING TX-R9-1 (as built, under every rule).** For d from 3.5e-10 to 7e-10 this held solve ends `ATTEMPTS_EXHAUSTED` after 5 attempts: near the last bubble neither set closes. In a run it would be `reinitialisation_failed`. The located event is not in that window (d = 0 is 3e-10 away), and no run met it. Not repaired here.

**Rejected.**
- *No question between -tau and 0* (a band of tau, this ruling's first draft). It rests on the kernel's answer being S there, and the flooding drum refutes that: its bits move and it takes 208 steps for 207. For 1.2 s it would let a solve end in S where the kernel names two phases.
- *A band.* The width would have to cover iota_1, and nothing in the kernel, in R2 or in the row tolerances gives that: iota_1 is about dP/P with dP = (volume fraction that left)/kappa, so it grows as the liquid gets stiffer. 1e-7 still halves; 1e-5 is 1000 times tau and fits this drum. Both let Newton go on to a root that the closure must refuse, restart from another state, and move digits, for 2 s of 24.5.
- *Accept the iterate and let the closure judge.* Same objection, without a width. In a solve whose input jumps it is also the rule that ADR 0005 gave up: a one-phase attempt can converge outside the domain and cycle. No case here showed that.
- *Ask once per solve.* The second line search starts elsewhere, and the restart needs the set at its own trial: `opening_check` ends the solve `CHECKPOINT_INCOMPATIBLE` where the set is not the kernel's.
- *A warm bracket for the kernel's temperature.* The flash is a function of its inputs alone (F5-W2a3 R2), and certificates rest on it. After this ruling the screens of the solve above ask 4 times in place of 22; the gain that is left is in the certificate. If it is wanted, it is a ruling of its own.
- *A memory of the flashes of one held solve.* 2 of 25 are repeats, 0.2 s: not worth a store.

**Steady solves keep every bit:** the keyword is off, and nothing else in them changes. The argument holds for them too, but their counts of flagged trials and of property evaluations are in records and pins. *Open, needs a fact:* how many questions of F5's and F6's steady cases stand behind an adjacent candidate. Default: leave it.

**FINDING F7-WO4-3 is closed by this:** its first option (the volume fraction) was built, its second (a band) is not needed.

### 15.2 The certificate of a resumed run (R-1429)

**Ruling: the resumed job reads the earlier jobs' rows and decisions, checks their hashes, and certifies the whole run. The status can be `VERIFIED`.** In place of DECISION TX-WO7-2.

**Why that is true.** The certificate is a function of the documents, the stored rows, the groups, the ledger, the notices and the end. It never uses the memory of the run, and it does not ask who wrote a row: each is judged by a new evaluation, with a formula of its own (R-1413). A resumed run has every row, group, ledger entry and count of the uninterrupted one bit for bit (TX-A12, measured in TX-WO7). So the function gets the same arguments and gives the same items.
The record of the earlier events is no source of trust. It says where the sets and the parameters change, and the rows are judged against that: an event left out, a wrong set or a wrong value makes `segments` refuse the rows, or fails the algebraic rows, the stability test or the balance rows. A false record can cost the status and cannot win it.
*Corrected 2026-12-29 (R-1454, finding 1 of `docs/reviews/LINE08-TX-review-C1.md`):* that is so of a record that differs from its own rows. It is not so where the run and its record have the same fault: a run that never met a breakpoint, missed an event or gave a parameter another value had consistent rows and was `VERIFIED`. The check now compares the record with the documents (section 7, items 5 to 9). What it takes from the record and cannot tell is said in the certificate: the regime of a controller, and events without an action.
One of the certificate's sentences is about how the run was made and not about its rows: "the local error of each step was controlled at rtol". It holds for the earlier rows because the checkpoint pins the program, the options and the policy (15.3 B).

**What the checkpoint pins.** Its envelope gets `files`: `{"trajectory": <SHA-256>, "decisions": <SHA-256>}`, of the bytes of the manifest and of the index of the decision record that stand beside it; `null` for a kind without a trajectory. The chain is then closed: `resume_from` has the checkpoint's SHA-256, the checkpoint those two, the manifest every chunk's, the index every part's. Both files exist before the checkpoint is written (`TimeFiles._checkpoint`).
TX-WO8b adds a third member for the exchange record.

**What the decision record must say.** As built it lacks what a `GroupRecord` has beside its events: a breakpoint without an event has no entry, and a located event, one that is only recorded, and a set changed at the same history look alike. New entry kind **`group`**, one per group, directly before its `event` entries: `r0` = `{instant, breakpoint, located, recorded}`, the last three true or false (`located` = `GroupRecord.solves` is not empty), `numeric` = `{t}`.
The certificate reads of a group only `t`, `events`, `changes`, `breakpoint`, `located`, `recorded`; `StoredRun.groups` takes that, from this job's memory and from the record alike. `signature` is that of the first `reinit` entry.

**When something is missing.** All of it is read and hashed **before the first step**, not at the end of the run as today:

| At the resume | Answer |
| --- | --- |
| The manifest or a chunk of an earlier job is gone, or its hash differs | refused, `checkpoint_incompatible(trajectory)` |
| The index or a part of the decision record likewise. As built a missing index gives a result without the earlier events, in silence | refused, `checkpoint_incompatible(decisions)` |
| Written by another version of the program | refused, `checkpoint_incompatible(program)` (15.3 B) |

A run that goes on without its earlier files is not offered: its result promises the whole trajectory and all events, and could give neither.

**What the certificate says.** Items, limitations and status as for a run that was never stopped. One statement more: "The run went on from a checkpoint at t = {t:g} s. The rows before it were made in earlier jobs with the same program and inputs; they were read from their files and checked like the others."
`not_rechecked(rows_before_checkpoint, resumed)` goes, with its words in the catalogue, and with it `_covered`, `Checks.from_checkpoint`, `_joined` and `_rates`. `record: {interval_s}` stays `UNVERIFIED`, resumed or not.
*Cost:* the certificate of the whole run, 7.7 s for the 384 steps of TX-9B.

**Rejected.** *The groups in the checkpoint's body:* each checkpoint has all groups before it, and one is written after each group, so the size grows with the square of their number (10 000 events of 200 bytes: 10 GB). *A certificate of the first part, made at the interruption and joined later:* the job may have been killed, and two certificates do not say that the parts fit. *`VERIFIED` for the second part alone, with a limitation:* a user reads the word and not the limitation.

### 15.3 The smaller rulings

**A. The names of the control's memory (R-1430): accepted as built.** `ints`: `order`, `steps_at_this_order_and_h`, `starting`, `accepted`, `rejected`, `unsolved`, `steps_since_doubling` (absent: none yet), `balance_row_not_closed:<row>`. `floats`: `h_next`, `h_last`, `shortest_part`. They replace the list in section 7. A name that is missing, or that the control does not know, refuses `checkpoint_incompatible(integrator)`; as built an unknown one is dropped in silence. No signature: the body is the kind's own (D14).

**B. Which input differs (R-1430): amend.** The envelope has `inputs`, `{<role>: <SHA-256>}`, in place of `inputs_sha256`. Compared in the order revision, dynamic_scenario, options, policy, data_lock, program, time_files, before `model_version`; the first that differs or is missing is named: `checkpoint_incompatible(options)`. No hash of the hashes beside it: it would say nothing more.
**The role `program` is new for this route:** `program_sha256()`. `model_version` has the compiler's hash and not that of the step control, the integrator or the certificate's modules (`dynamic/` and `runs/` are not in `COMPILER_MODULES`); TX-A12's bit equality and the sentence on the local error need it. *What it costs a user:* after an update of the program a stopped run starts from the beginning. The platform is not pinned: a run resumed on another machine is a valid run, with other last digits.

**TX-WO7-3, references in the result (R-1430): names in place of references.** `checkpoints: [{name, t, accepted_steps}]`, the name as in the job's outputs (`checkpoints/checkpoint-000003.json`). Then the same request gives the same bytes again (DECISION TX-WO6-3). Nothing is lost: the reference with id and hash is in the list of the job's outputs, and that is where a user must take it from in any case, since the job that one resumes was stopped and has no result.
*Rejected:* the SHA-256 beside the name: the checkpoint pins the manifest, which has the job's id, so it differs from job to job. No signature: no accepted text names this member.

**C. `forced_replay` (R-1431): the library function stays, the replay of a stored run does not come in 0.8.** Built and tested: the decision record, written with every run, and `dynamic/forced_replay.py`, which repeats a bound run from its record bit for bit on one platform.
Not built: a replay bundle of a `run` job, the choice of the mode in `run/replay_v2.py`, Q9.R8's judgement near a threshold and E-F8-9. They go together: the mode exists for a bundle that is replayed on another platform, and no bundle has a run in time in it. They become one package after 0.8, with E-F8-9 and Q9.A9 as its exits, unchanged.
*What 0.8 says plainly* (guide, support matrix, WO9): "A run in time cannot be packed into a replay bundle in this version. Its job keeps the trajectory and the record of its decisions. To repeat it, submit the same request again: on the same machine with the same version the result is the same." The mode stays refused, `construct_unavailable(forced_replay, <package>)`, with the new package's id in place of `TX`, and the route's descriptor keeps `decision_records: true`, which is true.
ADR 0067 D8 says "TX builds": the user must agree.

**TX-WO6A-3, a slot of 9.3e-13 at the kernel's edge: leave it.** The state is a solved one by either reading, the certificate finds the opening from which it holds, and a wrong state misses by 1.9e3 tolerances from every opening. A longer delta changes every run with a start step. *Reopens if* a sound run ends `FAILED` on such a slot.

**2026-12-29 (LINE08-TX-WO14, R-1449): reopened by its own condition.** Such runs were found (a stop soon after the event; the drum with the jacket). The delta stays, and so does the kernel. The certificate now also opens the phase from the restart, as the run did.

**TX-WO7-E, an infinite value in a certificate item (R-1431): `value: null` with `outcome: fail`,** `subject` and `t` as they are, and `reason: not_finite`. A job whose certificate fails must end with a `FAILED` certificate and not with `internal_error`. The value that is an `np.float64` (TX-PROF, section 6) is another matter: `float()` where the item is made, in TX-WO6B as assigned.

### 15.4 Open, and not established

| Question | Needs | Default |
| --- | --- | --- |
| The same screen in steady solves | a fact: the count named in 15.1 | off |
| Must an update of the program end every stopped run? | the user's preference, on the card | yes; the other way is a list of modules that count, which nobody would keep right |
| The certificate's flashes: a store by exact key (TX-PROF row 5, 3.3 s of 15.5) | nothing: no text, no bit | in TX-WO11, if it is one dictionary |

**Not established.** The ruling of 15.1 was tried by replacing functions at run time, not as a change of the source; of the controls named for TX-WO10 only the one on the flooding drum was run; starts far from the event's state were tried by the check (16 on TX-9B: 8 equal, 8 do not open under either rule); no case had two vessels at a wall in one line search, a solid, or a flash that misses the tracked W. The time of a run with a compiled kernel was not measured. 15.2 was not run: that the certificate of a resumed run is that of the whole follows from the equality of its inputs, which TX-WO7 measured on three cases.
The synthetic fluid's cases show that rules agree with each other and with a reference solution; they validate no plant.

## 16. The rulings of LINE08-D08-TX-R10 (2026-12-28)

*Authority and scope.* Design lane (`specifier`), for the 0.8 line, at f9bbb6ed2. It rules the running integrals of a run with many restarts (FINDING TX-WO8c-A) and four proposals of the build lane. It amends rule 5 of section 3 ("q goes on") for the interfaces. No accepted ADR and no frozen schema member changes. Register R-1448. Script: `benchmarks/tx/restart_rounding.py [--check]`; runs and raw numbers: `~/.cache/line07/txr10/` on TR09.
### 16.1 Claim R10-1: what a restart costs

*Assumptions.* IEEE double, u = 2^-53, no overflow or underflow. Between two restarts a step reads rows of that interval only, the slope row included. Lengths and orders do not depend on q. a and w are the *stored* numbers of a step; theta = 1 + sum_j w_j/a, 0 in real arithmetic (section 2.1) and up to 91 u as stored. W = sum_j abs(w_j)/a. The stored a and w are off by at most 3 (k + 4) W a u in sum (checked by the script on its 14 intervals). Phi(N,n) carries a change of row n to the last row N by z_n = -sum_j (w_j/a) z_(n-j). C = sum_n abs(Phi(N,n)) (k_n + 4) W_n of an interval.
*Statement.*
- (a) An integral that is c at a restart has at the end of the interval the error `-c g u + r`, with g = sum_n Phi(N,n) theta_n / u and abs(r) <= C u max abs(q). g depends on the lengths and orders only, not on c or on the flow.
- (b) *Running over the run:* intervals of equal length have the same g, so the errors have one sign. After R of them, at a constant flow, the closure is abs(g) u R/2 of what passed; in general it is at most 4 u sum_i C_i Q_i, Q_i the largest abs(q) in interval i.
- (c) *Beginning at 0 after each restart,* the parts added with a compensated sum: at most (4 max_i C_i + 2) u of what passed, in first order of u. R is not in it, nor the number of steps but through the one interval with the largest C.
- (d) *Balances.* X, `net_inflow` and `sources` go through the same formula, and X - q is x(0) at every restart. So their g cancels but for x(0): the closure gets g u x(0) per restart, below abs(g) u R/2 of gross. If q began at 0 it would get g u X instead: as much, and more where x(0) is small. Only the r of the two integrals would go (the fourth run below).
- (e) With psi^q = -a q_0 + sum_(j>=1) w_j (q_j - q_0), the same sum by a + sum w = 0, theta drops out: a constant costs at most 2 u in each step.

*Proof.* Put q = c + p + d, p the recurrence begun at 0. The formula gives d_n = -sum (w_j/a) d_(n-j) - c theta_n + rounding, and d = 0 in both first rows; that is (a). (b) sums it with c_i = i Q/R. In (c) c = 0 and abs(p) <= what passes in the interval (a constant flow is integrated exactly by every order); two-sums lose 2 u. (d): Z = X - q1 - q2 obeys the recurrence for y' = 0 from Z = x(0).
### 16.2 Numbers

*The formula alone,* the steps that follow a restart when nothing happens (`restart_rounding.py`): abs(g) = 325 to 861 at 10 of 14 lengths H from 0.1 to 700 s, 1 to 6 at the others; with (e) at most 0.6. C = 1532, so the bound of (c) is 6.8e-13, below the limit 1e-12 at every R. Interface at H = 1 s after 1e2, 1e3, 1e4, 1e5 restarts: running 4.7e-12, 4.8e-11, 4.8e-10, 4.8e-9; from 0: 7.9e-16 in all; running with (e): 3.7e-14, 1.3e-13, 1.1e-12, 9.7e-12.
*The loop,* rtol 1e-6, both ledgers in one run (`restarts.py`), largest value at any step. "Balance": `closure_worst`, limit **1e-10** (`verify/trajectory.py:42`; the 1e-12 of `ledger.py` is that of `unexplained` only).

| Run | Restarts | Interface: running, from 0 (limit 1e-12) | Balance: as built, from 0 |
| --- | --- | --- | --- |
| drum with the jacket, H = 0.2 s | 100; 200; 1000 | 6.5e-13, 1.2e-16; 1.4e-12, 1.3e-16; **2.7e-11**, 1.3e-16 | 6.7e-13, 6.9e-13; 1.3e-12, 1.4e-12; 1.7e-11, 1.7e-11 |
| TX-8, H = 1 s (x(0) = 0) | 100; 3000; 10 000 | **3.4e-12**; **1.4e-10**; **3.7e-10**; from 0 7.2e-16 in all | 2.7e-16, 5.7e-14; 2.1e-13, 3.2e-11; 2.7e-13, 4.2e-11 |
| tank, residence time 500 s, feed steps every 1 s | 1000; 10 000 | none | 1.6e-11, 1.6e-11; 2.3e-11, 2.3e-11 |
| tank, level between two switches, about 10 s | 1000; 10 000 | none | 2.9e-13, 1.2e-13; 1.8e-12, 1.2e-13 |
| **tank, residence time 1e4 s, feed steps every 1 s** | 1000; 3000; 4000 | none | 4.4e-11; **1.11e-10**; **1.37e-10** (mass and energy; from 0 the same); with (e) at most 1.8e-13 |

`unexplained`: 0 in every run but a tank with three feeds, 5.8e-17 of the throughput after 10 000 restarts, limit 1e-12. By (a) it rounds at its own size, which is that of the rounding of the rows, so restarts do not raise it. No sound run ends by it.
### 16.3 Rulings

**1a. Yes, for the interfaces.** At *every* restart (exchange, breakpoint, event with an action) the interface's integral goes into the ledger's compensated sum and begins again at 0; `given` is kept with the same sum (a plain one is off by up to R u: 1.9e-12 for 1e5 times 0.1).

| Where | What it holds |
| --- | --- |
| `HistoryRow.q`, the interfaces' columns | the integral since the last restart; row 1 stays 0. The balances' columns as built |
| `Ledger` | `received` and `given`, each (sum, correction) per interface; the whole is sum + (correction + q) |
| `TrajectoryRow.q` | the whole integral, so `document(start, end)` and every reader of a run stay as they are |
| Checkpoint body | `history[].q` as above; `ledger.given` and the new `ledger.received`: sum, then correction, of every interface. Optional in the schema, absent without a unit; with a unit a body that lacks one is refused `checkpoint_incompatible(body)`. All four numbers are needed for TX-A12's bits |
| Ledger document, certificate | the same members, the same limit 1e-12 |

*What moves:* of runs with a co-simulated unit `given`, `received`, `closure`, the item `interface_closure` and with it the status; the checkpoint's two members. No row, step or balance of any run; nothing of a run without a unit.

**1b. A sound run can be `FAILED` by `ledger_closure`, and the repair of 1a does not help.** The tank of the last row, sound, its feed stepped once a second for 67 minutes, is over the limit at 4000 restarts. By (d) a content through which little passes meets it after 2e-10/(abs(g) u) restarts: about 2100 at abs(g) = 861, and the drum of TX-WO8c, extrapolated, after some 6000 exchanges. At 1000 restarts the largest value seen is 4.4e-11 (the same tank), a margin of 2.3.
At rtol 1e-8 and H = 50 s one tank gained 6900 u per restart over its first 40 and then stopped at 1.5e-11: had it gone on, 260 restarts would do. So there is no number of restarts that is safe at every rtol. The limit is right: the state itself gains that amount, since X carries it.
The cure is (e) in `StepFormula.past`, for X and q alike. **It moves the last digits of every row of every run of `bdf.variable`, so it is not ruled here: STOP by the brief.** Measured from outside: TX-1, 2, 3, 5, 6 and 7B at 1e-4, 1e-6, 1e-8 have the same ends and rejections, at most 4 steps more or fewer, E within 1.3 times; TX-2's closure falls from 5e-14 to 2e-15. 18 test files of `tests/tx`, unedited: 17 pass; the other is named in 16.5.
At order 1 it is the same operation, so `bdf.fixed1` keeps its bits. No accepted text changes (ADR 0083 D3 and section 2.1 say a + sum w = 0). No run of `bdf.variable` is pinned by its bytes in `benchmarks/`, `evidence/` or the fixtures.
**2a. Accepted:** both reasons with `unit` and `detail`. A replay that differs gets its own reason, `exchange_differs_from_record`, same parameters: no unit ran, so "correct the unit's program" would send the user the wrong way.
**2b. Accepted:** `detail`, optional, on `cosimulation_state_not_exported`: type and words of what the unit raised, or the type of what it gave in place of bytes, cut at `_SAID`; absent after `None`. It does not change whether the run goes on.
**2c. Confirmed.** *An exchange is not an event group in the sense of F7-refresh 3.4: its restart makes no checkpoint due. Due are `checkpoint_every` accepted steps and the restart of an event or a breakpoint, and the checkpoint is then taken at the next exchange.*
**2d. Confirmed for 0.8.0.** For the guide: *"A unit that integrates itself can give energy only, a heat duty or a power, and no material stream. A unit that must give material hands its states to the flowsheet's solver instead."*
### 16.4 Assertions

| | Assertion | Expected, tolerance and why |
| --- | --- | --- |
| R10-A1 | TX-8, H = 1 s, rtol 1e-6, 1000 exchanges: closure against the exact sum (`Fraction`) of the record, at every exchange | 0 within 1e-14: 14 times the measured 7.2e-16, 1/100 of the limit; as built 4.4e-11 |
| R10-A2 | The same with a breakpoint and an event with an action inside an interval; `TrajectoryRow.q` before and after each restart | equal within 2 u of its size; a part dropped or taken twice misses by a whole interval |
| R10-A3 | The compensated sum, 1e5 times 0.1 | the exact sum within 2 u; the plain sum misses by 1.9e-12 |
| R10-A4 | TX-A12 at an exchange where both corrections are not 0 (assert that first) | bits equal; must fail with a correction set to 0, and be refused `(body)` without `ledger.received` |
| R10-A5 | The drum with the jacket, 200 exchanges of 0.2 s, as a job | `interface_closure` passes, at most 1e-14; as built 1.4e-12 and `FAILED` |
| R10-A6 | Every run without a unit in `tests/tx`, `tests/f7` | equal by hash |
| R10-A7 (part B) | `past` of rows that all are c, orders 2 to 5, unequal ages | `-a c`, bit for bit; as built it differs |
| R10-A8 (part B) | A tank with a residence time of 1e5 s, feed steps, 40 restarts, H = 15, 50 and 100 s (`scan.py`) | closure at most 4e-13: 3 times the measured 1.3e-13; as built 1.1e-12 to 1.5e-12 |
### 16.5 Build order TX-WO8d, and what is open

**Part A, to build now** (with a test that runs the script's `--check`). `dynamic/{ledger,stepper,formula,resume}.py`, `schemas/transient-checkpoint.schema.json`, the catalogue (2a, 2b; two message fixtures move), `forced_replay.py`, `exchange.py`, `plugins.md` (2d), F7-refresh 3.4 (2c). A resumed ledger is filled *before* the loop makes its first `TrajectoryRow`. Acceptance: R10-A1 to A6. Controls, each seen to fail: no return to 0; the return at exchanges only; a plain sum in A3; A4's two.
**Part B, only after the orchestrator's word: `StepFormula.past` by (e).** Acceptance: R10-A7, A8, TX-A1 to A12 unedited. To re-take: `test_doubling_without_a_wait_loses_the_closure`, whose planted fault then gives 4.2e-11 in place of 1.5e-9 and needs a new number below that (the rule of 2.4 stays); the numbers of this document that quote a closure.

**Open, needs the orchestrator's word: may the rows move (part B)?** Default: yes, and before TX is merged, since after 0.8.0 it moves released results. If not, the guide says: after about a thousand restarts `ledger_closure` alone can fail a sound run.
*2026-12-29:* the word is yes, and part B is built (TX-WO8d; brief `LINE08-TX-WO8d`). FINDING TX-R10-1 is repaired in the comment of `_CLOSED`.
**Not established.** C is evaluated for the ten steps of a quiet interval; an interval with more steps or higher orders has another, and its closure is a measurement only. abs(g) up to 861 (and 6900 for a while) is what was met, not a maximum. The two repairs were tried by replacing functions at run time. No property kernel ran more than 1000 restarts.
