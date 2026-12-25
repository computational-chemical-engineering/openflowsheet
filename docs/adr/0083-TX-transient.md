# ADR 0083: TX, the transient integrator, the run kind `transient` and co-simulation

**Status:** Proposed, 2026-12-25 (LINE08-D08-TX, design lane, `architect`). Needs the user's card: D3 amends a signed clause, D5 a registered criterion, D8 revises ADR 0008 D2.3. Not reviewed.
**Design:** `docs/design/TX-design.md` ("the note"), with the measurements, the work orders and what was not verified. **Judged by:** `docs/derivations/TX-registration.md`.
**Amends:** ADR 0066 A-8 (D3 below); ADR 0008 D2.3 and Amendment 2 X11 (D8); `TX-registration.md` TX-A3 and line 318 (D5). **Builds on:** ADR 0066 with Amendments 1 and 2, ADR 0065 D10 and D14, ADR 0067 D8 and D10, R-923.
**Register:** R-1297 to R-1309.

## Context

F7 built the equation form, the events, the ledger and a step loop of fixed order without error control. The 0.8 line needs an integrator that users can call: a flash drum with a phase-change event and a PI level loop, a co-simulated unit, agreement with IDAS on the registered set. The method is published and
is not derived here. A probe of 200 lines met the registered band on all nine cases and showed that one signed rule of the ledger does not hold.

## Decisions

**D1. Integrator `bdf.variable` version 1.** Owned; BDF of order 1 to 5 with fixed leading coefficient, variable step and order (Brenan, Campbell and Petzold 1996; the selection rules of DASSL and IDA, Hindmarsh and others 2005). All coefficients, error estimates and the predictor are computed from the stored rows
`(t, x, q)`, at most 7. The rows, the order, the next length and two counters are the whole memory. The Jacobian is evaluated and factorized once per attempted step and never kept for the next.
*Consequence:* a resumed run is bitwise equal to the uninterrupted one on the same build and platform, with nothing forced at a checkpoint beyond ADR 0066 A-9.

**D2. Restart.** Every breakpoint, exchange and event with an action restarts at order 1. The history then has two rows: the state, and a row one step earlier on the tangent through it. The second is part of a checkpoint and never of a trajectory. "One row after a restart" (F7-refresh 3.6) is replaced.

**D3. Amendment of ADR 0066 A-8.** The sentences from "The accepted holdup is taken from its own row" to "at every corrector tolerance" are replaced by:

> A step is accepted only when every differential row holds: `|F_r(x) - (a x_c + psi_r)| / a <= 1e-13 (|x_c| + G_r / a)`, with G_r the sum of |dF_r/dx_j x_j|. The accepted holdup is then taken from its own row, `x_c := (F_r(x) - psi_r) / a`, where `G_r / a <= 1e6 |x_c|` or the column is at its bound; elsewhere the
> corrector's value stands. The two integrals add up to the change of the column to roundoff in the first case and to the row test in the second, at every order.

*Reason:* the own-row value has the error of the other columns times the stiffness of the row over a. On TX-6 (Robertson) the signed rule gives a closure of 0.13 and twice IDAS's steps; the amended one 6.4e-15 and 0.75 times IDAS's (rtol = 1e-6). F7's results do not change: `bdf.fixed1` keeps the signed rule.

**D4. Tolerances and options.** The kind's option document has `rtol` (default 1e-6, 1e-10 to 1e-3), `atol` per quantity kind, `atol_columns` per variable, `max_order`, `h_max`, `h_initial`, `max_steps`, `checkpoint_every`. An absolute tolerance not given is rtol times the nominal of the kind in the policy. There is no scalar abstol.
The algebraic columns are in the error norm. The numbers of the corrector are in the policy document `TX-dynamic-v1` and so in the run's identity.

**D5. TX-A3 restated.** "At the end of the step that was solved to the located length, abs(g) <= 10 abs(dg/dt) tau_loc, tau_loc = c_loc (abs(t) + abs(h)), with the c_loc of the locator: 1e-14 for a function of t and differential columns, 1e-10 for every other; the event is not at the end of a normal step unless g is zero there."
*Reason:* the first text judges a location on an interpolant, which ADR 0066 A-10 withdrew, and its band is below the roundoff of a pressure that is solved again, as the registration itself notes. *What it costs:* at most 4e-7 s in an event time, 5000 times less than TX-A2 allows at rtol = 1e-8. *Also:* Q1.A11 (b) and Q1.A13 are re-run by TX;
Q1.A11 (a), (c) and Q1.A12 are X26's since ADR 0066 A-5.

**D6. Units.** `std.flash.dynamic` and `std.pid.dynamic`, version 1.0.0, as F7 designed them. No `std.tank` and no dynamic valve in 0.8. A steady unit with a material inlet and outlet in a dynamic run is quasi-steady and reported.

**D7. The run kind `transient`** (route `dae-bdf`, operation `submit_run`). A run that ends typed before its horizon is a completed job with a result. The certificate re-evaluates the stored trajectory: the algebraic rows and the phase set at t_0, after each event and at the end; the closure of the ledger, at most 1e-10 of gross; it says in words that the
global time error is not bounded. No cold restart in 0.8. Decision records and `forced_replay` as ADR 0067 D8. The kind is `implemented` only after the registration has passed.

**D8. Co-simulation: revision of ADR 0008 D2.3 and X11.** Added to D2.3:

> A co-simulated unit (R-923) keeps its state outside x. It is declared `stateful`. Its values enter F only as pinned inputs that are constant between exchanges, so F stays a pure function of x and the inputs. The results of a run with such a unit are R3, and the exact cache is not used for it.

X11 gains the form (c) "co-simulation" and loses its last exclusion. Exchange: at t_0 + n H, H given in the scenario member `exchanges`; child first; zero-order hold both ways; flows as means over the interval, so the energy that crosses the interface is the same on both sides to roundoff. The child advances once per interval. One such unit per run; the child
is an object in the run's process. The certificate names the unit, H and the hold, and says that the interior was not checked and that the splitting error is not controlled; it is never a clean `VERIFIED`.

**D9. Codes** (ADR 0058 C3): `cosimulation_state_not_exported(<unit>)` (notice while running, refusal at `resume_from`; closes TXR-F5), `exchange_step_missing(<instance>)`, `tolerance_target_unknown(<name>)` (refusals), `splitting_error_uncontrolled(<unit>, <step>, <hold>)` (limitation). The step limit is `time_step_refused(step_limit)`.

## Alternatives rejected

- *IDAS or another package as the integrator.* The events, prescribed phase sets, exact zeros, ledger and bitwise resume sit inside the loop; a wrapper hides them. IDAS stays the second judge.
- *Variable-coefficient BDF.* Equal at constant steps; the registered order table fails it at alternating ones by 7.6e-5 at order 2.
- *A carried difference table,* as in the published codes. It saves a few vector operations and makes the memory of a restart depend on the path.
- *A Jacobian kept across steps.* It would have to be stored or dropped at checkpoints. Open again if Jacobians and factorizations take more than half of a run.
- *A one-step method (Radau IIA, SDIRK).* Better after a restart, but several coupled solves per step, and each solve of a flowsheet is property calls. The registration's table and the ledger's recurrence are BDF's.
- *D3 by booking the row's defect as a source.* The closure would be 0 by construction and show nothing.
- *D3 by the corrector's value everywhere.* Closes as well; gives up the relative accuracy of traces that F7-absent needs.
- *One scalar abstol.* Cannot serve mol, J, Pa and a fraction together (TXR-F3).
- *Keeping TX-A3's first text and locating on an interpolant.* A one-sided event has no state beyond it, and the step would then end at a state that satisfies no row.
- *Extrapolated or iterated exchange.* Second order or implicit, but it needs a child that can go back. No registered case needs it.

## Exit tests

- **E-TX-1** TX-A4 at 1e-12, orders 1 to 5; a variable leading coefficient fails.
- **E-TX-2** TX-A1, A2, A3 (D5), A5 to A11, A16, A17 on the nine cases at rtol = 1e-6 and 1e-8; every mutation of the registration's section 7 that 0.8 can state fails A1.
- **E-TX-3** TX-6: closure <= 1e-10 at the three rtol; with the signed A-8 rule the test fails.
- **E-TX-4** TX-9B and TX-4 as documents of `std.*` units through `submit_run`: the same bands; four events in order; no `saturated_low`.
- **E-TX-5** TX-A12 at its four places; one history row less changes a digit.
- **E-TX-6** TX-8: TX-A14 and TX-A15; splitting errors 1.396e-3, 6.917e-4, 3.442e-4 at H, H/2, H/4, each within C rtol.
- **E-TX-7** `forced_replay` of TX-9B on the same platform: equal; with one altered step, `forced_replay_divergence`.
- **E-TX-8** A trajectory with one holdup altered by 1e-6 relative is not certified. Each refusal of D4, D8 and D9 has a fixture.
- **E-TX-9** F0 PASS; steady metadata, `model_version` and results byte-equal; `tests/f7` with `bdf.fixed1` unchanged.

## Migration

Nothing released changes. The kind `transient` was `declared` and refused; `std.*.dynamic` were in tests only. New schemas: `transient-options`, `transient-result`, `decision-record`. New optional members: `exchanges` in the scenario, `interfaces` in the balance ledger, both absent where unused. The registry digest and the served
surface move; their pins are re-taken in commits of their own. Option and checkpoint-body schemas are preview until the 0.9 rehearsal.

## Defaults on the card (the user's to change)

1. The ledger rule changes as in D3. If refused, TX-6 and any fast kinetics are outside the integrator's promise.
2. TX-A3 reads as in D5. If refused, it is recorded as not met.
3. The co-simulated child runs in the same process in 0.8; a separate process comes with its first user.
4. The default accuracy is 1e-6.
5. An emptied vessel ends the run, tanks open to the air are refused, and there is no separate tank or valve unit, as the card on ADR 0066 has it.
