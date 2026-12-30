# ADR 0083: TX, the transient integrator, the run kind `transient` and co-simulation

**Status:** Accepted, 2026-12-25 (the user, card `ofs-08-tx-integrator` A, text of 7e3b69fe5; proposed the same day by LINE08-D08-TX, D3 rewritten by LINE08-D08-TX-R2; design lane, `architect`). Reviewed the same day (`docs/reviews/LINE08-TX-review.md`); its findings are written in (LINE08-TX-FIX). The card (`docs/briefs/LINE08-TX-CARD.md`): D3 amends a signed clause, D5 a registered criterion, D8 revises ADR 0008 D2.3. Amendment 1 Accepted, 2026-12-26; Amendment 2 Accepted, 2026-12-30 (below).
**Design:** `docs/design/TX-design.md` ("the note"), with the measurements, the work orders and what was not verified. **Judged by:** `docs/derivations/TX-registration.md`.
**Amends:** ADR 0066 A-8 (D3 below) and A-10 (a trajectory row gains a member, D7); ADR 0008 D2.3 and Amendment 2 X11 (D8); `TX-registration.md` TX-A3 and line 318 (D5). **Builds on:** ADR 0066 with Amendments 1 and 2, ADR 0065 D10 and D14, ADR 0067 D8 and D10, R-923.
**Register:** R-1297 to R-1309.

## Context

F7 built the equation form, the events, the ledger and a step loop of fixed order without error control. The 0.8 line needs an integrator that users can call: a flash drum with a phase-change event and a PI level loop, a co-simulated unit, agreement with IDAS on the registered set. The method is published and
is not derived here. A probe of 200 lines met the registered band on all nine cases and showed that one signed rule of the ledger does not hold.

## Decisions

**D1. Integrator `bdf.variable` version 1.** Owned; BDF of order 1 to 5 with fixed leading coefficient, variable step and order (Brenan, Campbell and Petzold 1996; the selection rules of DASSL and IDA, Hindmarsh and others 2005). All coefficients, error estimates and the predictor are computed from the stored rows
`(s, x, X, q)` (s: D2; X: D3), at most 7. The rows, the order, the next length and the counters are the whole memory. At order 3 and above the length is doubled only after k + 1 steps since the last doubling, because rounding in the ledger grows by 3.9 to 33 per doubling otherwise. The Jacobian is evaluated and factorized once per attempted step and never kept for the next.
**The error norm** is the largest of the weighted mean-square norms taken per unit instance; the columns of a connection belong to the unit it leaves, so a feed is a block of its own. A problem without units is one block, as the registration has it. *Reason:* with one mean over all columns, 1000 quiet columns take E/rtol of the drum from 11 to 114, over the registered band of 100, and `rtol` would mean another accuracy in every flowsheet.
*Consequence:* a resumed run is bitwise equal to the uninterrupted one on the same build and platform, with nothing forced at a checkpoint beyond ADR 0066 A-9.

**D2. Restart.** Every breakpoint, exchange and event with an action restarts at order 1, with `X_c := x_c`. The history then has two rows: the state, and a row one step earlier on the tangent through it. The second is part of a checkpoint and never of a trajectory. "One row after a restart" (F7-refresh 3.6) is replaced.
**A row holds s, the time since the last restart;** the global time t_r of the restart stands beside the rows, and t = t_r + s serves inputs, stops, events and output only. *Reason:* the first step after an input jump can be shorter than one ulp of t (1e-18 s at t = 1 s, measured), and with t in the rows the run cannot go on. At a stop the new t_r is the stop itself; at an event it is t_r + s, rounded once per restart.
A checkpoint stores t_r and every s. A length below 2^-48 of the time since the restart ends the run `time_step_refused(step_too_short)`.

**D3. Amendment of ADR 0066 A-8.** These two sentences are replaced:

> The accepted holdup is taken from its own row, `x_c := (F_r(x_new) - psi_r) / a`. The two integrals then add up to the change of the column to roundoff, at every order and at every corrector tolerance.

by:

> The accepted holdup `x_c` is the corrector's value. Beside it every history row keeps the own value of the balance row, `X_c := (F_r(x_new) - psi_r) / a`, where `psi_r` combines the past values of `X_c`; nothing else reads `X_c`. A step is accepted only when `|x_c - X_c| <= 1e-11 (|x_c| + (|psi_r| + G_r) / a)`, with G_r the sum of
> |dF_r/dx_j x_j|. A restart sets `X_c := x_c`. The change of the column then differs from the sum of the two integrals by `x_c - X_c` of the present step, by one such difference for each restart passed, and by roundoff, at every order. This closure is checked at every accepted step against 1e-10 of gross, which is abs(start) + abs(end) + `throughput` of the column's ledger entry.

*Reason:* the own value has the error of the other columns times the stiffness of the row over a. Where a holdup is far smaller than what passes through it in one step, that error is larger than the holdup: on TX-6 (Robertson, rtol = 1e-6) the signed rule needs 1732 steps or does not end, IDAS 586, the new rule 444. The signed rule does not lose the closure; it loses the holdup.
With two values the own value serves the balance only, and the closure is a real measurement: 3.7e-12 at worst over all steps of the registered cases. *Consequence:* a flux that a kernel or a user expression computes is a column with its own row, not a term inside a balance row; a balance row that cannot close is refused by name. No noise is declared in 0.8.
The rule rests on the fact that no event of 0.8 changes a holdup; one that does (X26) books the change in q. F7's `bdf.fixed1` keeps the signed rule, where the two values are the same.

*Correction of the reason (2026-12-26, orchestrator, after TX-WO1b-17; the decision is unchanged).* "The signed rule needs 1732 steps or does not end" holds only with the corrector of the note's 2.3, which stops at 0.1 of the weights with one Jacobian per attempt. With F7's corrector (1e-13, a Jacobian per iteration) the signed rule makes TX-6 in the same steps.
Measured in the built loop, new rule against signed rule with F7's corrector: TX-6 at rtol = 1e-6, 436 and 436 steps, 451 and 1065 Jacobians, closure 3.5e-12 and 8.9e-14; at 1e-10, 1798 and 1927 steps, 1799 and 3850 Jacobians; chain with k_2 = 1e6 and noise 1e-10 in its rates, 198 and 2832 steps, 257 and 46547 Jacobians. So what D3 buys is half the matrices or fewer, and runs that a noisy rate does not stop; it is not that the signed rule cannot end. The user is told.

**D4. Tolerances and options.** The kind's option document has `rtol` (default 1e-6, 1e-10 to 1e-3), `atol` per quantity kind, `atol_columns` per variable, `max_order`, `h_max`, `h_initial`, `max_steps`, `checkpoint_every`. An absolute tolerance not given is rtol times the nominal of the kind in the policy. There is no scalar abstol.
The algebraic columns are in the error norm. The numbers of the corrector are in the policy document `TX-dynamic-v1` and so in the run's identity. So is `event_noise`: where R2 (`F7-rulings.md`, "Band") takes the corrector's tolerance, an event that reads algebraic columns takes max(1e-11, 6e-3 rtol^2) of the function's scale.

**D5. TX-A3 restated.** "At the end of the step that was solved to the located length, abs(g) <= 10 abs(dg/dt) tau_loc, tau_loc = c_loc (abs(t) + abs(h)), with the c_loc of the locator: 1e-14 for a function of t and differential columns, 1e-10 for every other; the event is not at the end of a normal step unless g is zero there."
*Reason:* the first text judges a location on an interpolant, which ADR 0066 A-10 withdrew, and its band is below the roundoff of a pressure that is solved again, as the registration itself notes. *What it costs:* the instant of an event may be off by 10 tau_loc, 4e-6 s at t = 4000 s, where the first text allowed 4e-10 s. TX-A2 allows at least 340 times more at rtol = 1e-8 for every event of the set (TX-4, `vapour_vanishes`). The test holds the numbers 1e-14 and 1e-10 itself and does not read them from the locator. *Also:* Q1.A11 (b) and Q1.A13 are re-run by TX;
Q1.A11 (a), (c) and Q1.A12 are X26's since ADR 0066 A-5.

**D6. Units.** `std.flash.dynamic` and `std.pid.dynamic`, version 1.0.0, as F7 designed them. No `std.tank` and no dynamic valve in 0.8. A steady unit with a material inlet and outlet in a dynamic run is quasi-steady and reported.

**D7. The run kind `transient`** (route `dae-bdf`, operation `submit_run`). A run that ends typed before its horizon is a completed job with a result. The certificate re-evaluates the stored trajectory: the algebraic rows and the phase set at t_0, after each event and at the end; the closure of the ledger, at most 1e-10 of gross; and **at every accepted step the balance rows in time**, with a and w computed by the verifier's own code from the stored s, order and x, to 1e-9 of
D3's bracket times a (note, section 7; one evaluation of the rows per step, no solve). For this a trajectory row is `t, s, order, x`, and a row of order 0 has the length of its slope row. Where the accepted steps are not stored, the certificate says that this was not checked and is not a clean `VERIFIED`.
It says in words that the global time error is not bounded, that an event inside one step is not seen, and that states between the steps are interpolated and not checked. No cold restart in 0.8. Decision records and `forced_replay` as ADR 0067 D8. The kind is `implemented` only after the registration has passed.

**D8. Co-simulation: revision of ADR 0008 D2.3 and X11.** Added to D2.3:

> A co-simulated unit (R-923) keeps its state outside x. It is declared `stateful`. Its values enter F only as pinned inputs that are constant between exchanges, so F stays a pure function of x and the inputs. The results of a run with such a unit are R3, and the exact cache is not used for it. `state_sha256` does not cover that state; the exchange record does, with the SHA of the child's snapshot. ADR 0001 D2.5 (one description of one function) holds: at every x and inputs there is one F, and nothing in the problem describes the child's state a second time.
> Model exchange stays the preferred form wherever a unit can expose its states (R-923).

X11 gains the form (c) "co-simulation" and loses its last exclusion. Exchange: at t_0 + n H, n = 0 to N - 1, N H the horizon, H given in the scenario member `exchanges`; inputs of a breakpoint at the same instant (to 1e-9 H) first, then a solve, the child, the mean flows, a solve; zero-order hold both ways; flows as means over the interval, so the energy that crosses the interface is the same on both sides to roundoff. The child advances once per interval. One such unit per run; the child
is an object in the run's process, **so 0.8 cannot connect an FMU or another external program.** The certificate names the unit, H and the hold, and says that the interior was not checked and that the splitting error is not controlled; it is never a clean `VERIFIED`.

**D9. Codes** (ADR 0058 C3): `cosimulation_state_not_exported(<unit>)` (notice while running, refusal at `resume_from`; closes TXR-F5), `exchange_step_missing(<instance>)`, `tolerance_target_unknown(<name>)` (refusals), `splitting_error_uncontrolled(<unit>, <step>, <hold>)` (limitation). The step limit is `time_step_refused(step_limit)`; a length that is too short `time_step_refused(step_too_short)`; a balance row that does not close ends the run `time_step_refused(balance_row_not_closed, <row>)`.

## Alternatives rejected

- *IDAS or another package as the integrator.* The events, prescribed phase sets, exact zeros, ledger and bitwise resume sit inside the loop; a wrapper hides them. IDAS stays the second judge.
- *Variable-coefficient BDF.* Equal at constant steps; the registered order table fails it at alternating ones by 7.6e-5 at order 2.
- *A carried difference table,* as in the published codes. It saves a few vector operations and makes the memory of a restart depend on the path.
- *A Jacobian kept across steps.* It would have to be stored or dropped at checkpoints. Open again if Jacobians and factorizations take more than half of a run.
- *A one-step method (Radau IIA, SDIRK).* Better after a restart, but several coupled solves per step, and each solve of a flowsheet is property calls. The registration's table and the ledger's recurrence are BDF's.
- *D3 by booking the row's defect as a source.* The closure would be 0 by construction and show nothing.
- *D3 by the corrector's value everywhere, one value per row.* The defects of all steps add up through the formula: 1.4e-9 of gross in one starting phase with defects of 1e-13, against 5.3e-12.
- *D3 by the own value where it is harmless* (up to a stiffness of 1e6, or up to 0.01 rtol). The first stops runs at rtol = 1e-8 and below; both have two regimes and add up defects.
- *D3 with X carried through a restart.* The error test then sees the old difference at every length: TX-6 with idle breakpoints collapses at rtol = 1e-10.
- *D3 with X computed from the integrals.* An error in the booking would steer the state.
- *No limit on doublings.* TX-6 at rtol = 1e-4 has a closure of 1.6e-9 at t = 0.005 s.
- *The error norm over all columns,* as in IDA. See D1.
- *Global time in the rows with a lower limit on the length.* The run then ends where the first step has to be shorter.
- *A certificate without the balance rows in time.* An integrator that runs 1 % slow passes it.
- *One scalar abstol.* Cannot serve mol, J, Pa and a fraction together (TXR-F3).
- *Keeping TX-A3's first text and locating on an interpolant.* A one-sided event has no state beyond it, and the step would then end at a state that satisfies no row.
- *Extrapolated or iterated exchange.* Second order or implicit, but it needs a child that can go back. No registered case needs it.

## Exit tests

- **E-TX-1** TX-A4 at 1e-12, orders 1 to 5; a variable leading coefficient fails. The same bits with t_r = 6e5 s.
- **E-TX-2** TX-A1, A2, A3 (D5), A5 to A11, A16, A17 on the nine cases at rtol = 1e-6 and 1e-8; every mutation of the registration's section 7 that 0.8 can state fails A1. Steps at most 1.5 times the probe's (note, section 1) in every case; steps of order 4 and of order 5 in every case but TX-8 at rtol = 1e-8. The control's D_m, T(j) and M equal exact values on unequal steps.
- **E-TX-3** TX-6: closure <= 1e-10 of gross at every accepted step at rtol = 1e-4, 1e-6 and 1e-8, and at most 880 steps at 1e-6. Controls: the signed A-8 rule needs more than 880 steps; one value per row without the row test gives a closure of 5e-8; without the doubling rule the closure at rtol = 1e-4 exceeds 1e-10 near t = 0.005 s.
  *Remark of 2026-12-29 (LINE08-TX-WO8d; R-1448):* psi is now summed by the differences to the newest row, the same sum by a + sum w = 0. Without the doubling rule the closure is then 4.2e-11, below 1e-10, with it 2.1e-12 (first second, rtol = 1e-4); so the last control sees the missing rule at 2e-11 and no longer at 1e-10. The rule stays.
- **E-TX-3b** A chain with k_2 = 1e7 1/s and an input jump at t = 1 s ends at rtol = 1e-10. TX-9B at 1e-8 with 1000 constant columns passes A1 as two blocks and fails as one.
- **E-TX-4** TX-9B and TX-4 as documents of `std.*` units through `submit_run`: the same bands; four events in order; no `saturated_low`.
- **E-TX-5** TX-A12 at its four places; one history row less, or X replaced by x, changes a digit.
- **E-TX-6** TX-8: TX-A14 and TX-A15; splitting errors 1.396e-3, 6.917e-4, 3.442e-4 at H, H/2, H/4, each within C rtol.
- **E-TX-7** `forced_replay` of TX-9B on the same platform: equal; with one altered step, `forced_replay_divergence`.
- **E-TX-8** A trajectory with one holdup altered by 1e-6 relative is not certified, and neither is one made with a and all w 1 % too large. Each refusal of D4, D8 and D9 has a fixture.
- **E-TX-9** F0 PASS; steady metadata, `model_version` and results byte-equal; `tests/f7` with `bdf.fixed1` passes unedited.

## Migration

Nothing released changes. The kind `transient` was `declared` and refused; `std.*.dynamic` were in tests only. New schemas: `transient-options`, `transient-result`, `decision-record`. New optional members: `exchanges` in the scenario, `interfaces` and `closure_worst` in the balance ledger, all absent where unused. The registry digest and the served
surface move; their pins are re-taken in commits of their own. Option and checkpoint-body schemas are preview until the 0.9 rehearsal.

## Amendment 1 (2026-12-26, LINE08-D08-TX-R3, -R4, -R5 and -R6)

**Status:** Accepted, 2026-12-26 (the user, card `ofs-08-tx-amendment-1` A, signed 2026-12-26T18:59:00Z, text of a9021940c). It adds to D2, D3, D4 and D7 what its items say.

The first run with a property kernel (TX-WO2b) ended where the liquid appears. Reasons, numbers and rejected alternatives: `docs/design/TX-design.md` 2.5, 2.6, section 3 ("Floor of gross"), 7 and 13. The accepted text above is unchanged.

- **A1-1, added to D2 (R4).** Where the phase set or the routing of the next step is not the one in which the state was solved, one step of order 1 and of 1e-3 of the first length (doubled while refused, at most a quarter of the time to the next stop) is solved from that state in the new set, and then dropped. The restart keeps the differential columns, X_c and the ledger's integrals. Its algebraic columns are those of that step less its length times their slope there, and the slope is the one there. The first step is at least twice as long as that step, so its error test measures what is left of the lag. (R5, R6) An event below whose instant no length of the step could be solved is not located, in any step, and a controller's limit neither: it is reported with the two times between which it lies, and the run ends typed if the event has an action. *Built: WO2c, with the two times as data; the code of the report of an event without an action is not registered yet and goes with WO6.*
- **A1-2, in D4 (R6, in place of R5's text).** *A linear event* is one whose function is a sum of constants times algebraic columns, plus a part that reads no algebraic column. For it "of the function's scale" reads: of the larger of the function's nominal and the sum of abs(constant) (abs(value) + nominal) over the algebraic columns it reads, at the state at which the function is read. The columns of the holdups, the parameters and the time count as exact. **For every other event the accepted text stands.**
  *What the band does not decide:* a crossing not deeper than the band is not counted. A function that starts inside its band can be counted once, with its action, without passing zero. The order of two events is known to the time their functions need to cross their bands.
  *Rounding:* an event of either kind can be counted on rounding, without a message, at an rtol between those measured (seen at 3e-5 with this band alone and with the update of A1-6 alone; with both the noise there is up to 0.9 of the band) and, in a vessel full of cold liquid near 1 bar, at every rtol. Any event that is not linear also above about 5 to 10 bar at rtol of 1e-5 and more. The guide says so and says to write conditions linear.
  *The notice* `event_in_band(<event>)` is given where the function ends the run inside its band and the event has not fired since the function was last clear of it, or since the start. *A unit's own event function must have no jump;* the program does not test it. *Built: WO2d, commits 1 to 3.*
- **A1-3, added to D3 and D7 (R4).** Gross is not taken below atol_q/rtol of the column, nor the certificate's bracket below that times a. The certificate names the columns that were judged so. A loss that is not booked passes up to 1e-10 atol_q/rtol in all, never more than atol_q. An error that state and ledger share passes up to 1e-9 atol_q/rtol per step: in 1e5 steps of one sign 100 atol_q at rtol = 1e-6. *Built in the loop: WO2c; the certificate: WO6.*
- **A1-4, added to D7 (R4).** A row of order 0 with s > 0 is the step of A1-1, whole, at its own time. It is stored directly before the first accepted step and only when that step is longer; so s increases between restarts. The certificate checks it as a solved state and as a step. The notice `state_jump(<point>)` is given where the enthalpy or the pressure of a point differs between the state and the restart by more than 10 + 2 sqrt(n) weights, n the columns of its block; the lag cannot reach that. A checkpoint is not written between a group and the next accepted step. *The step's row and the size of the jump are recorded: WO2c. Row in the trajectory, code of the notice, and check: WO6; checkpoint: WO7.*
- **A1-5, the measure of a run without registered scales (R4).** "Usual size" of a quantity is its nominal plus the largest value it has had. For an enthalpy or an energy that value counts from the reference state, so the temperature of every opened point is judged as well. The limit stays 100 rtol. This is ruling 2 of D08-TX-R3. It judges the project's tests; no run of a user is judged by it. *Built in the test of the cubic drum: WO2c. The registered cases keep their own scales.*
- **A1-6, added to D4 (R6).** Where a declared event reads an algebraic column, every solve of a step gets one more update with the matrix it has. The state after it is judged again, and it is the state that is stored, booked and read; an update that does not pass is dropped. So a run with such an event has other digits than the same run without it, within the accuracy. It lowers the noise and is not a promise in rtol: at 3e-5 it leaves 9.2e-11 of the size of a pressure, where `event_noise` says 1e-11. *Built: WO2d, commit 4.*

*Exit test:* of the note, section 9: WO2c (A1-1, A1-3, A1-5), WO2d (A1-2, A1-6; its fourth commit stands in `docs/briefs/LINE08-TX-WO2d.md`), and in WO6 and WO7 what is marked R4 and R3 (A1-3, A1-4).

## Amendment 2 (2026-12-29, LINE08-TX-REVIEW-C1; written by LINE08-TX-FIX-C)

**Status:** Accepted, 2026-12-30 (the user, card `ofs-08-tx-amendment-2` A, signed 2026-12-30T08:04:29Z, text of 4efdcdd7f). It changes the sentences above that its items name. The texts are the closing review's (`docs/reviews/LINE08-TX-review-C1.md`).

- **A2-1, E-TX-3, the last control.** In place of "without the doubling rule the closure at rtol = 1e-4 exceeds 1e-10 near t = 0.005 s": "without the doubling rule the largest closure of the first second at rtol = 1e-4 is at least 10 times that with it (measured 4.2e-11 and 2.1e-12)." The rule of D1 stays: the growth is the formula's, and other lengths and orders have less margin than this case.
- **A2-2, added to D2.** "A step after the first of a restart that was made of a longer one which the model refused (`domain`, `below_bound`), that holds no event and leaves every column bit for bit as it was, is not accepted: the run ends `time_step_refused(step_too_short)`."

- **A2-3, E-TX-9, the last clause.** In place of "`tests/f7` with `bdf.fixed1` passes unedited": "the runs of `tests/f7` with `bdf.fixed1` are bit-equal to those before TX, but for the runs that end at or pass the reversal of an outlet's flow: their end moves by at most 1e-8 s, and one step more is allowed (R-1455; measured on nine runs, at most 5.6e-9 s). Two tests of refusals have new values, since a value outside its parameter's domain is now refused first (R-1457)." The ruling is TX-REVIEW-C2's, question 7, which had "equal hashes"; the exception is TX-FIX-D's, made after it.
- **A2-4, E-TX-2 on TX-8.** The comparison with IDAS (TX-A16) does not hold for TX-8: the exchange with a unit that integrates itself is no part of IDAS. The other clauses hold for TX-8 (TX-REVIEW-C2, question 7).

*Exit test:* `test_small_cases::test_doubling_without_a_wait_loses_the_closure` (A2-1) and `test_short_steps` (A2-2); both rules are built.

## Defaults on the card (the user's to change)

1. The ledger rule changes (D3). "The rule you signed keeps the balance exact, but it can spoil the amount of a substance of which very little is present while much passes through, and then the run crawls or stops. New rule: the amount is the one the solver finds. The result of the balance itself is kept beside it and is used only to carry the balance to the next step.
   A step counts only when the two agree to 1e-11 of what is held plus what flows through. The ledger is then no longer exact by construction: it shows the real mismatch, and every step is checked against 1e-10 of all that was held or passed." If refused, fast chemistry (TX-6) is outside the integrator's promise.
2. TX-A3 reads as in D5: the instant of an event is found to 4e-6 s at 4000 s into a run, not to 4e-10 s. If refused, it is recorded as not met.
3. A unit may bring its own time integration (D8, which changes ADR 0008 D2.3: part of the state of a run is then outside the solver's variables). It exchanges mean flows with the flowsheet at fixed times that the user gives. Its inside is not checked and the error of the exchange is not controlled, so such a result is never marked fully verified; shorter intervals are the only remedy.
   In 0.8 this works for a unit written in Python inside the program; an external program (an FMU, another simulator) cannot be connected yet. A separate process comes with its first user.
4. The default accuracy is 1e-6, per unit (D1).
5. An emptied vessel ends the run, tanks open to the air are refused, and there is no separate tank or valve unit, as the card on ADR 0066 has it.
