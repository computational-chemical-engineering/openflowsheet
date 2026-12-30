# LINE08-TX-REVIEW: the transient integrator's design and ADR 0083, before the first code

2026-12-25, `reviewer`, on wp/D08-TX2 at 744880737. Read: `docs/design/TX-design.md` ("the note"), ADR 0083, the registration, ADR 0066 A-1 to A-13 and its defaults, the clauses of ADR 0008 that D8 touches, R-923, `dynamic/{formula,corrector,trials,stepper,ledger,run_state,inputs}.py`, parts of `reader.py` and `watch.py`.
Tags: [m] measured here, [d] derived here, [r] read at the place named. Scripts and logs: `~/.cache/line07/txrev.uiop` (`rev.py`: the checker's step `bdf.py`, rule `two`, with a loop of my own for the doubling rule, restarts and jumping inputs; `a.py` to `e.py`; `c.py` is the architect's `p3.py` with a padded norm, an order limit and a factor on the error test).

**Verdicts. The ledger rule of section 3 is sound; I could not break it. WO1 may start after M1 to M3 are written into the note (text only, no new design round). The card may not go to the user before M4 and M5 are written.**

## Must fix

**M1 (before WO1). No rule for a step shorter than the resolution of t.** Section 2.5 sets h_0 = 0.5/norm(slope) with no lower limit, and 2.1 computes all lengths from stored global times. The smallest length "2^-30 of the attempted one" (2.4) does not help: the attempted one is already too small.
*Case* [m] (`b.py S`): chain A -> B -> C, k_2 = 1e7 1/s, k_1 jumps from 1 to 10 at t = 1 s. At rtol = 1e-10, h_0 is about 1e-18 s, t + h = t, and the run cannot leave t = 1 s. The same at rtol = 1e-6 with k_2 = 1e11. For the drum the note itself has h_0 = 1e-10 s at t = 2400 s; one ulp of t is 1.2e-10 s at 6e5 s, so an event a week into a run at rtol = 1e-10 has the same end [d].
In code by the text the ages are then equal and the Lagrange weights divide by zero. Both probes have a guard (`p3.py`: `assert h>1e-14*max(1,t)`; `bdf.py` likewise) that the note does not mention.
*Smallest change:* a history row holds the time since the last restart; global t is used for inputs, stops and output only. It belongs to `HistoryRow`, which WO1 changes anyway, and to the checkpoint. [m] (`d.py`) With that change all 8 repeated cases of this kind end, closure at most 8.6e-12.

**M2 (before WO1). WO1 as cut cannot produce its own exit numbers.** Its content is "sections 2.1 to 2.4 and 3, without events" and its files leave out `stepper.py`, but every run needs the start of 2.5 (slope row, h_0), which is WO2's; TX-1 (A1, A5, A6) has an input break at 400 s, a restart, also WO2's; and the deciding number needs the largest closure over the steps kept in the run state.
*Smallest change:* WO1 gets 2.5 at t_0, the loop's part of `stepper.py`, and the running closure; TX-1 moves to WO2, or WO1 gets breakpoints.

**M3 (before WO1). The error norm weakens with every column that does not move.** Section 2.2 takes the mean over all columns of the problem. A flowsheet with a quiet remainder gets a looser error test on its drum.
[m] (`c.py D`), E/rtol when constant columns are added:

| Constant columns added | 0 | 60 | 1000 | 10000 |
| --- | --- | --- | --- | --- |
| TX-4, rtol 1e-8 | 11.4 | 28 | **114** | **390** |
| TX-9B, rtol 1e-8 | 7.3 | 22 | **110** | **250** |
| TX-9B, rtol 1e-6 | 4.5 | 9.5 | 51 | **125** |

So the band C = 100 fails at 1000 quiet columns, "rtol = 1e-6" on the user's card means another accuracy in every flowsheet, and WO5's numbers cannot be set beside the probe's. IDA has the same property; here it is ours to choose, and later it changes every pinned number of `bdf.variable` version 1.
*Smallest change:* the norm is the largest of the mean-square norms taken per unit instance (a problem without units is one block, so all registered and probe numbers stand). Section 8 item 4 already asks that nothing counts the columns of a volume.

**M4 (before the card). The certificate does not check that the trajectory obeys the balances in time.** Section 7 and D7 re-evaluate the algebraic rows at t_0, after events and at the end, and the ledger's closure. F7-refresh Q-5 (line 739) also lists "corrector residuals per step"; the note cites Q-5 and drops that item without a word.
*Case* [d]: an integrator with `a` and all `w` 1 % too large solves x' = F/1.01. Its algebraic rows hold, X and q obey one recurrence so the closure is rounding, holdups and ledger agree: the certificate passes a trajectory that runs 1 % slow. A step accepted by mistake inside the run is not seen either. "Verified" would then say more than was checked.
*Smallest change:* for every accepted step the certificate forms `a x_new + sum w_i x_i - F(x_new)` from the stored t, order and x (the slope row is made again from F at the restart), with coefficients computed by the verifier, and asks at most 1e-9 of rule 3's bracket times a. One evaluation per step, no solve, X not needed.
[m] (`e.py`) On TX-6 at rtol 1e-3, 1e-4 and 1e-6 the worst defect is 5.9e-11 of the bracket. With `record: {interval_s}` the accepted steps are not stored (F7-refresh line 445): then it is done during the run or the certificate says that it was not done.

**M5 (before the card). The card's list leaves out a rule that changes and does not say what the user gets.** ADR 0083's status line says that D8 needs the card; the list of defaults has only "the child runs in the same process". Missing:
(a) ADR 0008 D2.3, accepted by the user, changes: part of the state of a run is then outside the solver's variables. (b) Results with such a unit are never fully verified, and the error of the exchange is not controlled; smaller exchange steps are the only remedy.
(c) R-923 admits co-simulation because external tools (FMUs, vendor simulators) offer only that form. With a child that is a Python object in the process, **0.8 cannot connect such a tool**; item 3 does not say so.
*Smallest change:* one item, for example: "A unit may bring its own time integration. It exchanges mean flows with the flowsheet at fixed times that you give. Its inside is not checked and the error of the exchange is not controlled, so such a result is never marked fully verified. In 0.8 this works for a unit written in Python inside the program; an external program (an FMU, another simulator) cannot be connected yet."

## Should fix

- **S1 (before WO2). R2's band loses its number.** `reader.py:60, :84-92` make the band of an event that reads algebraic columns from the corrector's tolerance (1e-13), as `F7-rulings.md` "Band" demands. The new corrector stops on 0.1 weights; the note's table says `reader.py` and `watch.py` stay. Taken literally the band becomes about rtol times the scale; left alone it rests on a number that no longer exists.
  [m] Noise of the event functions on the drums: at most 2.6e-12 at rtol 1e-6 and 1e-8, 5.8e-11 at 1e-4, 4.6e-9 at 1e-3. Name the number (a policy member, 1e-11 covers rtol <= 1e-6) and what holds above it.
- **S2 (WO1, WO2). The registered bands pass a wrong control.** [m] (`c.py Q`, eight cases without TX-8, rtol 1e-4 to 1e-8): with the accept test **100 times too lax** A1, A2, A5 and A6 all pass (worst E/rtol 75); with the order **never above 3** they pass too (97; at most 2.1 times IDAS's steps). Order at most 2 fails. TX-A4 judges coefficients only.
  Add to `test_control.py`: D_m, T(j) and M against exact values on a monomial history with unequal steps; a step just above and just below the limit. Add to G2: steps at most 1.5 times the probe's, and orders 4 and 5 in the histogram at rtol 1e-8.
- **S3. "Gross" of the product is not defined.** P5 says the product's `throughput` differs from TX-A7's gross. D3 and D7 judge a run at 1e-10 of gross. Say which one the certificate and `closure_worst` use.
- **S4. The exchange.** (a) With a breakpoint at the same instant, received algebraic values can jump with the input (a controller's output at a set-point step): the order must be inputs, solve, child, mean flows, solve. The note has "input values applied before (1)" and one group. (b) Exchanges are n = 0 to N - 1, N = round(horizon/H); by the text t_0 + N H may fall just below t_end and call the child once more.
  (c) 3 x 0.1 is not 0.3 in double precision: a breakpoint within 1e-9 H of an exchange is the same instant, else the child gets the values before the break for a whole H.
- **S5. Rule 5 is wrong for an event that changes a holdup.** "Whatever the event did to the columns; q goes on": [m] 1e-6 moved from A to C at t = 1 s gives a closure of 7.9e-7 for good. Not reachable in 0.8, since a group solves with the differential columns held (`regroup.py:263`) and transfers are refused (A-5). Say that, and that such a change is booked in q; X26 will read this rule.
- **S6. D5's price is stated for the wrong event.** "At most 4e-7 s, 5000 times less than TX-A2 allows" takes the largest tau_e of the set, and the restated band allows 10 tau_loc. Over the set's events the smallest ratio is 3.4e3 at one tau_loc and 340 at ten (TX-4, `vapour_vanishes`) [d]. The restatement stands. Its test must hold the numbers 1e-14 and 1e-10 itself, not read them from the locator.
- **S7. D8 against its sources.** R-923 asks that model exchange "stays the preferred form"; I do not find it in D8 or section 6. D2.3 says a state outside x violates "D2 and ADR 0001 D2.5"; D8 does not say what becomes of the second.
- **S8. WO2 is planned at 300k, the limit,** with restart, all cases, IDAS, 13 mutations and the cubic drum. Split off the cubic drum with Q1.A11 (b) and Q1.A13: it is WO5's early warning and can run beside WO3.
- **S9. The certificate's words** name the global error only. Add that an event that comes and goes inside one step is not seen (ADR 0066 default 10), and that states between steps are interpolated and not checked.

## Notes

- **Doubling rule** [m]: growth per doubling at order 5 with 5 equal steps between is 1.63 (note: 1.62), with 6 it is 1.17; one cut of the length between doublings does not make it worse (1.65). x' = -x^2 to 1e15 s and x' = -x^3 to 1e20 s, up to 76 doublings at order 5: closure at most 5.2e-12. The control does not hold the spacing that would grow.
- **Restarts** [m]: 100, 1000, 5000 and 20000 restarts give 3.7e-13, 6.1e-12, 2.2e-11 and 4.2e-11. It is rounding of the starting phases (a matrix 3 % off changes nothing). 1e5 exchanges would come near the band; `max_steps` stops earlier by default.
- Rule 4 breaks the invariant for that column (X is set to 0 in old rows, q is not), by amounts near 1e-300. Harmless.
- From memory of DASSL and IDA, not looked up: they raise the order after k + 2 equal steps, the note after k + 1. All else in 2.1 and 2.4 (a, w, M, sigma, T, the three failure rules, the rule for the next length) agrees with them as I know them.
- Tried without a finding: algebraic residual at accepted steps (2.0e-9 scaled at worst, at rtol 1e-3); negative amounts in the output polynomial (0 of 13 700 points, TX-6 and a stiff washout).

## The seven questions

1. *The four changes.* Right, all four. "Closure = this step's difference, one per restart, and rounding" is right for events that leave the holdups alone (S5). Radicals off their manifold at 61 restarts, 0.01 to 30 time constants apart: closure at most 8.6e-12.
2. *The integrator.* Formula, constants, order choice, start and error test on algebraic columns are consistent. Missing: M1; the norm M3; S1. Dense output of degree k over the k newest past rows is right and never touches the slope row; it serves output only.
3. *Bands.* All can be met. S2 names what would pass. A3 as restated can be judged. A1 on TX-1 is in the wrong order (M2).
4. *Certificate.* Honest about the global error, not about the equations in time (M4) nor between steps (S9).
5. *Co-simulation.* Sound: child once per interval, mean flows, bypassed cache, never a clean `VERIFIED`. S4, S7, M5.
6. *Work orders.* M2, S8. Every order has a deciding number or an exact control. WO1 must also decide M1 and M3; nothing else is open there.
7. *Card.* Item 1 is true and says what a refusal costs. Item 2 is only a reference to D5: before it goes out it must say in words what changes (the instant of an event is found to 4e-6 s at worst, not to 1e-11 s). Items 4 and 5 are fine, item 4 after M3. Item 3: M5.

## Coverage

About 60 of some 150 statements checked. Not decided: kernel noise (none was run), the sizes of WO3 to WO9, bitwise resume, the raise condition above. Not examined: section 5's mapping against F7-refresh 3.7, the F7 interface table of section 7, the register rows' texts, schemas, TX-8 and TX-7S by a run of my own.
