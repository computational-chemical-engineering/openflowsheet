# Review of the F7 refresh (ADR 0066, note `docs/design/F7-refresh.md` at 5af9ee53)

Independent `reviewer` pass, 2026-12-22 (LINE07-D08-F7-REVIEW). Probes on `wp/F6-WO7` at ab7760b0f, read-only, one core;
scripts and logs in `~/.cache/line07/d08f7r/` (named per finding). No code changed.

## Verdict

**Ready for the acceptance card after five must-fixes (M1 to M5).** All five are edits of the note and of the text of
Amendment 1; none reopens an architecture choice. The chosen structure is sound: holdups as owned columns, M a constant 0/1
selection, one signature per step, a phase change as a located event, one step loop, checkpoints of canonical inputs.

| Q | Ruling |
| --- | --- |
| 1 Claimed openings | Removal: accept. Appearance: **must-fix M1**; the fallback is not enough. Location: **must-fix M2, M3** |
| 2 BDF1 | Accept as F7's harness; not acceptable as the 0.8 integrator. The step operator leaves room for higher order; the ledger, the location and the checkpoint text do not: **must-fix M4** (with M3, S3) |
| 3 Dynamic units | Sound for one vessel; the level-loop drum cannot be written down: **must-fix M5** |
| 4 Events | Accept with S2, S5 |
| 5 PI | Accept with S4 |
| 6 Conservation | Accept after M4; S6 |
| 7 Identity | Steady x: accept. "One registered re-pin": wrong, S1. Resume: accept with S3 |
| 8 Work orders | Accept with the changes in "Work orders" |

## Must-fix

**M1. A phase of zero amount cannot be opened, and rule 3 does not rescue it (note §3.2, "At the event", rules 2 and 3;
largest risk 1).** Probe: the PH(n, h, P) point of `std.flash`'s drum at its bubble point, `cubic.pr-v1`, C = 3 and C = 1;
`std.flash` itself through the F6 route on the sheet method (`p1_run.py`, `p5_stdflash.py`), and a closed rigid vessel cooled
through its dew point (`p2_appear.py`).

| Claim at the event | Result |
| --- | --- |
| Incipient amount 0 | Refused: `DomainError root_absent` (cubic); an **untyped `ValueError: math domain error`** on `std.flash` with the sheet method |
| Incipient fraction 1e-14 | Accepted, then `SetChangedError` at every other input (the point removes a slot below `TAU_BETA` = 1e-12, `phase/multiphase.py:207`) |
| Fraction 1e-12 to 1e-6, solve at t* itself | Fails (`SetChangedError`), except where the claim already meets the residual tolerance: the exact amount there is zero, and the unknowns are ln n |
| Fraction 1e-12 to 1e-6, solve at t* + 1e-3 s and later | Works, 2 to 3 Newton iterations, the same state for every seed |
| Vapour removed, bulk alone | Accepted at C = 1 and C = 3; the held solve needs 0 iterations, the kernel agrees, no witness |

So a removal works and an appearance does not. The fallback fails too: the flash at the bubble point returns the pre-event
set, and rule 3 then says "keep the prescribed set", which is the set that could not be opened. `open_claimed` also never
refuses a wrong claim (a one-phase claim inside the envelope was accepted, and `discover` there returned the claim), so
"if the claim is refused" is not a test of the set. Last, `open_claimed` drops the tracked trial phase
(`material/model.py`, `_tracked.pop`): after it `indicators` returns nothing, so the watch function "slot appears" has no
value in the segment after a removal.

*Correction.* (a) At an appearance the re-initialisation at t* is solved in the **pre-event** set: both sets have the same
state there. The new set opens as the start of the next step, by a claim with the indicator's trial composition at a
registered seed fraction (1e-9 proposed), the bulk reduced by the same amount. The R0 record carries the new set at t*.
(b) After a removal, the held state is opened once by the unrestricted flash; if it returns the prescribed set, that opening
(which has tracking) is kept. (c) Whether the set is right is decided by the closure's stability test, not by a refused
claim. (d) §0's assumption is false: past disappearance the two-phase point raises, it does not return negative amounts
(C = 3 and C = 1 on a face). Correct §0 and the table's "two-sided if evaluable past zero".

**M2. The one-sided locator never stops (note §3.2, "One-sided").** The point refuses below a phase fraction of 1e-12, so the
last valid step stays a finite time before the extrapolated root. Run literally on the vessel, heated until its liquid
disappears (`p3_leave.py`): 60 trials, `hs - h_best` = 6.5e-10 s against tau_loc = 2.1e-13 s, thus
`event_location_failed` on an ordinary event. Trying `hs - tau_loc/2` also makes nearly every second trial invalid, so the
amount only halves per two trials.
*Correction.* Stop also when the leaving amount is at most a registered fraction of the point's total (1e-10 proposed, above
`TAU_BETA`); try `hs - 0.01 (hs - h_best)`. Measured: 6 trials, fraction left 1.0e-11 (`p7_locator.py`). Each trial is a full
corrector solve, so at 0.1 to 3 s per residual the difference is minutes per event. The bisections (`phase_routing`, untracked
slots) have the same cost, about 47 solves to 1e-14: give locations that re-solve a step their own c_loc (Q1.R10 lets the
integrator register it), for example 1e-10.

**M3. A root on the linear interpolant is not at the event (note §3.2, "Two-sided"; ADR 0066 D16).** Between two accepted
states the interpolated algebraic columns do not satisfy the algebraic rows. Measured on the cooled vessel: the root of the
indicator on the interpolant is 7.6e-5 s early at h = 4 s; after the consistent re-solve the indicator is +1.8e-6, so the phase
is *not* there yet, and the prescribed two-phase set would need a negative amount. A regime has the same defect: its closure
test at t* can return the old regime and the event fires again. Q1.A11 to A13 cannot see it: their solutions are linear in t.
*Correction.* Evaluate every watch function at a consistent state: interpolate the differential columns only, then solve the
algebraic rows at the held opening (or re-solve the step). Add to WO6 a nonlinear case with |g| after re-initialisation within
its floor.

**M4. A-8 writes first order into the ADR (ledger).** "The total booked is `h F_r(x_new)`" holds for BDF1 only. For x' = cos t
on [0, 1] the closure error with that booking is 2.3e-3 (100 steps) and 2.3e-4 (1000 steps) with BDF2, against 0 with the
method's own quadrature (`p6_misc.py`); E-F7's bound is 1e-12. It is also wrong for a step cut at an interpolated root, where
the booked amount is theta h F_r at the step's end, not at the event.
*Correction.* "The booked integral of a row obeys the same recurrence as its column (the integrator's own quadrature); for
order 1 it is h F_r(x_new)."

**M5. The drum with a level loop, 0.8's line acceptance, has no input document (A-3, A-4; ADR 0066 D5's scenario).** What a
user would write is: revision `feed -> drum -> two valves`, a `std.pid` whose `pv` is the drum's level and whose `out` is the
liquid valve's opening, and a scenario naming the inflow step. Four pieces are missing:
1. *Variant parameters.* The dynamic drum needs V (and an area), the valve an opening or Cv, the PID `tau_i`, `pv_span`,
   `out_bias`. The scenario only has `variants: {instance: unit id}`, so they would have to sit in the revision. There a
   volume cannot be written at all: the kinds of `schemas/quantity.schema.json` have no volume, area, time, amount or
   energy, and `2.0 m3` on `std.flash` is refused `schema_invalid`. An undeclared parameter of a known kind is worse: the
   steady run accepts it, ignores it, and its `model_version` moves (`p8_param.py`; `_admitted`,
   `application/v2_compiled_run.py:443`). That silence is F6's and deserves its own ticket.
2. *The measurement.* No level quantity exists in any manifest, ADR or `std.*` unit. A probe target is resolved in the
   steady revision, which has no holdup.
3. *The actuator.* `std.valve` has only `p_spec`.
4. *The outlets of a separating drum.* §3.1's table closes one well-mixed vessel. In the steady `std.flash` an outlet's flow
   *is* its phase's amount (`route_<port>_<k>`); in a dynamic drum the flow is set by the valve and only the composition and
   enthalpy come from the phase. Those rows, their C - 1 rank, and the port's dormancy while its phase is absent are
   unit science nobody has written, and WO6's "two-phase drum" would make the engineer invent them.

*Correction.* Before acceptance: scenario member `variant_parameters: {<instance>: {<name>: <quantity>}}` (the envelope is
core); the quantity kinds `volume`, `area`, `time`, `amount` and `energy`, in WO1; one sentence that endpoints and parameters declared only by the dynamic variant bind under the scenario, and that
such a revision is refused typed as a steady simulation (D5's "one steady revision for every disturbance study" does not
cover level loops). Items 2 to 4 become a ruling SQ-F7-6 for the `specifier`, before WO6's drum and before TX's units.

## Question 2: first order, in numbers

Measured on four model problems, error-controlled steps, global error over the horizon relative to scale; `*` = extrapolated
at the measured slope 1 (`q2_steps.py`). Entries are steps / residual evaluations, without Jacobians.

| Case | Method | 1e-3 | 1e-4 | 1e-5 | 1e-6 |
| --- | --- | --- | --- | --- | --- |
| Level loop, inflow step, 1500 s | BDF1 | 77 / 170 | 740 / 1500* | 7 400 / 15 000* | 74 000 / 150 000* |
| | BDF 1 to 5 | 17 / 36 | 30 / 61 | 49 / 99 | 73 / 150 |
| Drum, boiling onset (stiff), 900 s | BDF1 | 510 / 1400 | 5 000 / 14 000* | 50 000 / 140 000* | 500 000 / 1.4e6* |
| | BDF 1 to 5 | 54 / 170 | 78 / 220 | 110 / 300 | 170 / 470 |
| Exothermic batch, stiff intermediate | BDF1 | 800 / 1800 | 8 000 / 16 000* | 80 000 / 160 000* | 800 000 / 1.6e6* |
| | BDF 1 to 5 | 39 / 87 | 56 / 120 | 89 / 190 | 130 / 280 |
| Co-simulation, 100 exchanges | BDF1 | 7 400 / 15 000 | 72 000 / 140 000* | 720 000 / 1.4e6* | 7e6 / 1.4e7* |
| | BDF 1 to 5 | 730 / 1700 | 1 200 / 2 500 | 1 700 / 3 900 | 2 400 / 5 000 |
| | TR-BDF2 (one-step, order 2) | at most 714 steps | 890 / 3 600 | 2 100 / 8 200 | 5 800 / 23 000 |

At 0.1 s per residual the drum at 1e-4 costs 23 minutes with BDF1 and 22 s with variable order; at 3 s, 11 hours and 11
minutes. At 1e-6 BDF1 needs 1.6 days at 0.1 s and 48 days at 3 s. The models are surrogates: read the ratios, not the seconds.

**Ruling.**
- BDF1 is right for F7: the hard parts are order-free, and it is unreachable. It cannot meet 0.8's line, so `transient` must stay
  `declared` until TX's order 1 to 5 loop (target architecture §2.5.4) is in. A-10 should say so. "Agrees with IDAS on the
  registered set" is TX's gate, with TX's tolerances; F7 only shows first-order convergence towards IDAS (WO6).
- **Does the core leave room?** Yes in D4 and A-2: `F_r(x) - (a x_c + psi_r)` is every BDF order and also every stage of a
  diagonally implicit one-step method (a = 1/(gamma h)). No in A-8 (M4), the linear interpolant (M3) and the checkpoint body
  (S3). "TX replaces one function, `next_step`" is too optimistic: predictor, psi, dense output, booking and history change too.
- A second-order one-step method is not needed in 0.8. Where restarts dominate (co-simulation) it only matches BDF at 1e-3 to
  1e-4. Keep the text method-neutral and decide from TX's profile.
- The corrector's stop (1e-13, a fresh Jacobian per iteration) is a harness setting. Kept in TX it forbids Jacobian reuse (S6).

## Should-fix

- **S1. Identity (A-1, WO9).** "One registered re-pin at F7's merge" contradicts ADR 0080 D7.12 (pin re-taken in the *same
  commit*). `tests/f6/test_structure_v2.py:312` pins `compiler_sha256()`, and `compiled.py` is in `COMPILER_MODULES`, so
  WO1's first commit turns it red; WO2 and WO4 move it again. The registry digest (WO1, WO7a) and the served surface (WO7)
  move too. Say: each commit re-takes the pins it moves. The claim that steady x stays bit-identical is sound by design.
- **S2. Sliding.** `event_chattering` fires only for two firings at one t*. A mode that slides fires at t*, t* + tiny, and so on
  without end. Likely case: an empty drum whose liquid forms more slowly than its open valve drains it. Add a guard:
  more than n groups of one coordinate within m accepted steps ends the run `event_chattering`.
- **S3. Checkpoint (§3.4).** (a) A checkpoint inside a trajectory chunk loses the rows since the last closed chunk, so
  "chunks byte-equal" cannot hold: a checkpoint closes its chunk. (b) "Also written after every event group" collides with the
  write rule (after a phase event the state is on the boundary): say "at the first accepted step after a group whose
  re-opening agrees". (c) The body needs the past step sizes, and the algebraic columns if TX predicts or tests them.
- **S4. PI (§3.3).** The law is right. Probed in a closed loop with both actions, both limits, setpoint steps up and down: each
  saturation is entered and left once, the final error is below 1e-9, and at a saturated rest `u - u_lim = K e` with the sign
  Q5.R9 requires (`p6_misc.py`). Overshoot is 0.02 to 0.03 of a step of 2, against 0.00 to 0.01 with a frozen integral: an
  acceptable price. But Q5.R9 ends "a law with another anti-windup is another unit", so SQ-F7-4 must amend that sentence, not
  only confirm. Simpler, for the `specifier`: `r' = (out - out_bias)/K - r/tau_i` is one row for all regimes (it equals `sp - pv`
  when tracking); it swaps no differential row but loses the bitwise steady row.
- **S5. An event at t0.** The commonest scenario is a steady start and a step at t = 0. The note does not say whether
  `steady_at_t0` sees the value before or after the step; if after, nothing happens. Say: the start uses the first segment's
  value, and a breakpoint at t0 is refused.
- **S6. Ledger and corrector tolerance.** Closure at 1e-12 comes from converging the differential rows to roundoff. Setting the
  accepted holdup from its own row (`x_c := (F_r(x) - psi_r)/a`) closes the ledger at any corrector tolerance and leaves the
  error in the algebraic rows. Settle it for TX.

## Notes

- *Conservation and O-10.* The drain and temperature tolerances are reachable: the probes are linear in t, and an ideal gas
  has no 1e-12 floor before empty. Over a phase event nothing is booked, since N and U are held.
- *Certificate.* "F7 emits none" is honest. Q-5's default (algebraic block at t0, after each event and at t_end, ledger
  closure, corrector residuals per step) must state what it does not claim: no bound on the global time error. After an
  appearance, certify the pre-event set at t* and the new set at the first accepted step (M1).
- *Cost of the stability test (Q-6).* On the PH point: evaluation 8 ms, evaluation with the full test 163 ms. "Test every
  accepted step" is about 20 evaluations per point per step, which is why M1 (b) matters.
- *Zero flow, templates, energy and signal connections:* no conflict found by reading.

## Work orders

- WO1 is executable as written once S1's line and M5's quantity kinds are added. Its anchors exist (`compiled.py:35`, `serialize.py:43`, `:106`, `:167`,
  `numerics/ptc.py:90`, `units_v2/manifest.py:93`).
- S0 gains SQ-F7-6 (M5) and stays before WO4; WO6's drum and controller probes wait for it.
- WO4 starts from M1's table; its first item becomes "the pre-event set at t*, the seeded claim for the next step".
- WO2, WO4 and WO6 are at the 150k cap: split WO6 (loop, ledger and closed-form probes; then drum and PI).
- What can leave 0.8 is listed below; nothing in the line acceptance needs it.

## Questions for the user

1. **Scope:** move holdup dormancy (Q1.R8, A-5, E-F7-5) and the wall and rotor holdups (Q1.R9, E-F7-6) from F7 to X26, their
   first user, and keep the typed refusal `holdup_dormancy_unsupported`? I would. It removes SQ-F7-5 and part of WO6.
2. **Scope:** does resume of `optimization` jobs stay in F7? ADR 0078 Q1's signed card put job resume here, so only the user can
   move it. I would keep it: it does not depend on the integrator.
3. The note's Q-1 (no mid-solve resume of `simulation`): I agree with the default.

## Not examined

ADR 0066 D9 to D13 beyond consistency with the code named above; `forced_replay`; the IDAS plugin (the author's measurement is
taken as stated); a dynamic unit through `compile_units` (none exists); routing changes; a full run across an event with
the corrected rules (the pieces were probed one at a time). The TR-BDF2 and BDF1 loops are quick test code: at loose
tolerances (1e-2, 1e-3) TR-BDF2 failed, so its 1e-3 entry is only the bound from its first valid run (error 2e-4).
