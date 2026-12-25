# TX build decisions (append-only)

Build-lane choices and measurements of package TX. Authority: ADR 0083 (Proposed) and `docs/design/TX-design.md` ("the
note"). Each `DECISION` is revertible on its own.

## TX-WO1a (one step of `bdf.variable` with imposed lengths and orders), 2026-12-25, base 2b44c7bc3

- **MEASURED TX-WO1a-1 (item 1, bit-equal).** Every `stepper.run` that `tests/f7` makes was recorded before and after `own`
  and the 7 rows: 120 runs in 96 tests, among them the drum cases and the level loop. All 120 are equal to the last bit
  (times, states, ledger integrals, throughput, groups, step and solve counts).
- **MEASURED TX-WO1a-2 (item 2, s for t).** The same 120 runs: 73 bit-equal; `tests/f7` passes unedited and no pin moved.
  Differences, each column over its largest value in the run:
  - 45 runs keep every step. States differ by at most 3e-11 on the way and 1.1e-11 at the end; instants by at most 6.4e-9 s
    (`test_a_step_that_floods_the_drum_at_second_order`, after 60 s; most are below 1e-12 s). One exception:
    `test_a_pressure_below_zero_ends_typed`, 1.7e-10 at the end: the run stops where P goes to 0 and T is steep in t.
  - 2 runs take other steps, because a refusal there hangs on the last digit. `test_a_component_is_washed_out`: one halved
    step is step 36 and not a quartered step 21 (402 steps both; end 6.3e-16).
    `test_a_pressure_does_not_go_below_zero`: the step that ends exactly at P = 0 is refused, so 4 steps for 3.
  - Causes: h is s_new - s_0 as stored, and t is t_r + s and no running sum.
- **DECISION TX-WO1a-3.** The rows handed out (`RunResult.rows`, `on_row`) are a new `TrajectoryRow(t, s, order, x, q)`; the
  note has t and s in a trajectory row and only s in a history row. X is not handed out. Reversible: one class.
- **DECISION TX-WO1a-4.** `RunState.time(s)` gives the stop's own time at the stop's s, and for any earlier s whose rounded
  t is not below the stop. A step ends at a breakpoint only when that is the *next* stop: after a restart t may still
  round to the breakpoint that is past, and the loop would else restart there again (found by `tests/tx/test_restart_time.py`).
- **DECISION TX-WO1a-5.** The note's member `rows` of `Integrator` (1 and 7) is `extra_rows` (0 and 1): the rows a formula
  reads beyond its order. `formula(h, ages)` has no order argument, so the number of ages must tell it: k for
  `bdf.fixed1` and F7's test integrators, k + 1 for `bdf.variable`. With 7 rows given it could not know k. The 7 are
  `ROWS_KEPT`, what the loop keeps for every integrator. Alternative: an argument `order`, which edits `tests/f7`.
- **DECISION TX-WO1a-6.** The control is an argument of `run`, since it has a state of its own; `StepSettings.h` stays for the
  default `FixedControl`. `ImposedControl` does not shorten a refused step: the run ends `time_step_refused`.
- **DECISION TX-WO1a-7.** Where 2.3 is silent: an update that a bound cut short gives no rate, so the next one is judged as a
  first one; the iterations after the second Jacobian also start without a rate. Without this a step that lands on a bound
  would count as diverging. An amount lost to underflow is outside the row test: at +0.0 its row asks for 1e-308.
- **DECISION TX-WO1a-8.** The corrector is chosen by the type of `StepSettings.corrector`: `RowCorrectorSettings` for
  `bdf.variable`, `CorrectorSettings` (a Jacobian per iteration, the signed rule) for `bdf.fixed1`. So the signed rule
  can be run on `bdf.variable`, which WO1b's control needs. `RowCorrectorSettings.tolerance` is the note's phi/s_g,
  max(1e-11, 6e-3 rtol^2), as the number behind an event's band; WO2 and WO3 make it the policy member `event_noise`.
- **DECISION TX-WO1a-9.** `balance_row_not_closed(<row>)` is a code of its own in the catalogue, and a run that ends on it is
  `time_step_refused` with the new optional parameter `row` (ADR 0083 D9). The counts (10 refusals, 1 in 20 steps) and
  h/4 are WO1b's. `docs-site/messages/refusals.md` also takes up older changes of the catalogue that were not generated.
- **DECISION TX-WO1a-10.** `weights.py`: the norm of 2.2 over one block, which is a problem without units. The blocks are WO1b's.
- **DECISION TX-WO1a-11.** Rule 4 (underflow clears every row) is in the loop and so holds for `bdf.fixed1` too. At order 1
  only the newest row is read, and it was 0 already.
- **MEASURED TX-WO1a-12 (exit).** Through the product's loop with `ImposedControl` (`tests/tx`):

| Exit | Band | Measured |
| --- | --- | --- |
| TX-A4, 15 entries | 1e-12 | worst 4.6e-14 (order 5, alternating) |
| the same with t_r = 6e5 s | same bits | same bits, 15 of 15 |
| variable leading coefficient, order 2 (3, 4, 5) | fails | 7.64e-5 (1.58e-5, 3.20e-6, 5.72e-7) |
| one row less, orders 2 to 5: at the start only; at every step | fails | at least 6.8e-9; at least 2.5e-7 |
| TX-A8, TX-3 from (1, 1) | 1e-10 | 0 in all three columns |
| TX-6, 277 steps to 1.7e11 s, Jacobian exact or 3 % off, rtol 1e-4, 1e-6, 1e-8: worst closure of any step | 1e-10 | 1.0e-11; X - x(0) - q at most 2.8e-14 |
| the same, B: smallest X_B/x_B | no refusal | -1433 (rtol 1e-4), x_B > 0 on its quasi-steady value |
| the same without the row test | fails | 1.2e-2, 6.9e-6, 9.1e-8 |
| the same with X replaced by x | fails | X - x(0) - q 1.8e-11, 700 times its rounding, but inside 1e-10; without the row test as well 6.9e-6 |
| balance row with noise 1e-9 | refused by name | `balance_row_not_closed(mass)`; without the row test accepted, closure 2.3e-10 |
| trace washed out at order 2 | X = x, then +0.0 | 2.5e-308 mol last, X/x - 1 at most 2.2e-16, +0.0 in all rows after |

- **FINDING TX-WO1a-13 (for WO1b).** (a) `Ledger.throughput` adds the sources of a row as one net number. For B of TX-6 that is
  far below what passes, and the closure over it is 1.7e-6 where it is 8e-12 over the registration's gross. WO1b's check at
  every step needs the fluxes one by one for TX-6 (the note 8.3 says so for reactors). (b) Rounding under doubling is as the note
  has it: four doublings at order 5 gave a closure of 2.3e-9, the starting phase to order 5 with one at most 1e-11.

## TX-WO1b (the integrator chooses its own steps), 2026-12-26, base 2941c68e4

- **MEASURED TX-WO1b-1 (the deciding number: met).** TX-6 to 4e10 s at rtol = 1e-6: **436 steps** (band 880), closure at most
  **3.5e-12** of gross over all accepted steps (band 1e-10), **E = 1.35e-6** (band 1e-4). Beside the probe (`p3.py`, run again):

| rtol | Steps (probe) | Rejected | E/rtol (probe) | Closure, worst | Steps at order 1 to 5 | Smallest h/s_0 |
| --- | --- | --- | --- | --- | --- | --- |
| 1e-4 | 243 (267) | 0 (0) | 1.56 (1.56) | 7.7e-12 | 22, 18, 43, 72, 88 | 6.6e-2 |
| 1e-6 | 436 (444) | 2 (2) | 1.35 (1.35) | 3.5e-12 | 30, 15, 35, 42, 314 | 3.1e-2 |
| 1e-8 | 869 (869) | 1 (1) | 3.19 (3.19) | 1.7e-13 | 18, 16, 36, 47, 752 | 1.5e-2 |
| 1e-4, no doubling rule | 215 (242) | 4 (4) | 0.772 (0.772) | **1.5e-9** | 24, 15, 40, 77, 59 | |

  Fewer steps than the probe at 1e-4 and 1e-6: there the corrector fails 13 and 5 times and the probe goes to h/4 each time. The
  built corrector starts a second time from the last accepted state (2.3, rule 1), and all 10 such attempts end.
- **DECISION TX-WO1b-2.** The control is `ErrorControl(ControlSettings)` in `control.py`; `Estimates` holds the formulas of 2.4. `StepControl`
  gains `sloped`, `restarted`, `judge` and `refused`; `ahead` is given s_0 and what is left to the stop. One call of the loop's `advance`
  is one *attempt*: a rejected one leaves no row.
- **DECISION TX-WO1b-3.** `slope.py` makes the slope row (2.5) when the control asks for it. It is laid anew for the length of every
  attempt until the first step is accepted. `FixedControl` and `ImposedControl` have none, as before.
- **DECISION TX-WO1b-4.** 2.4 lets the starting phase end at "the first failure". That is read as a failed error *test*: a step without a
  solution goes to h/4 and stays in the phase, as in the probe.
- **DECISION TX-WO1b-5.** After a refusal `not_converged`, `singular` or `balance_row_not_closed` the control tries h/4, down to 2^-30 of the first
  attempt. `domain` and `below_bound` stay with the search, since they may hold an event. The trial that the search then accepts
  is not error-tested yet: that is WO2's ("Which trials are tested").
- **DECISION TX-WO1b-6 (TX-WO1a-13 (a)).** `Balance.sources(x)`, optional: the source terms of a row one by one, for `throughput` only. With it
  the product's closure of B is the registration's.
- **DECISION TX-WO1b-7.** The registered scale of B in TX-6 is 3.65e-5; `tests/tx/cases.py` had 4e-5 and is corrected. No band of WO1a's tests moved.
- **DECISION TX-WO1b-8.** `step_too_short` and `step_limit` are reasons of `time_step_refused`. The catalogue's text for that code speaks of halving
  only; its variants for the two reasons go with WO3's codes.
- **MEASURED TX-WO1b-9 (part B, A1, A5, A6, A7).** `tests/tx/test_small_cases.py`; band: E/rtol 100, steps 5 times IDAS's and 1.5 times the probe's:

| Case | rtol | Steps (probe, IDAS) | E/rtol (probe) | Closure, worst | Steps at order 4, 5 | Smallest h/s_0 |
| --- | --- | --- | --- | --- | --- | --- |
| TX-1, break at 400 s | 1e-4 | 48 (54, 62) | 2.24 (1.12) | 5.7e-13 | 13, 1 | 9.7e-2 |
| | 1e-6 | 92 (99, 212) | 1.23 (0.43) | 3.4e-14 | 11, 39 | 4.1e-2 |
| | 1e-8 | 172 (171, 292) | 2.20 (3.54) | 1.3e-14 | 12, 99 | 1.6e-2 |
| TX-3 | 1e-4 | 34 (33, 35) | 4.81 (4.70) | 4.3e-14 | 5, 0 | 1.2e-2 |
| | 1e-6 | 64 (64, 74) | 7.45 (7.36) | 4.2e-15 | 26, 14 | 1.4e-2 |
| | 1e-8 | 121 (123, 220) | 5.78 (5.23) | 9.6e-14 | 7, 83 | 3.1e-3 |

  TX-6 is in TX-WO1b-1. The probe ran TX-1 without the algebraic start slope of 2.5, the loop has it.
- **MEASURED TX-WO1b-10 (controls that must fail, at rtol 1e-6).** Signed rule with the corrector of 2.3: 1670 steps and `step_too_short` at 2.4e10 s.
  psi from x and no row test: closure 8.0e-8 (8.1e-6 at 1e-4). No doubling rule at 1e-4: 1.5e-9. k3 1 % low: E = 2.285e-3 (registered 2.286e-3).
- **MEASURED TX-WO1b-11 (M1).** Chain with k_2 = 1e7, k_1 from 1 to 10 at 1 s, rtol 1e-10: ends in 1220 steps, closure 7.5e-13, first step after
  the jump 3.6e-18 s. With s going on from 1 s in the rows: `step_too_short` at t = 1 s.
- **MEASURED TX-WO1b-12 (M3).** TX-1 at 1e-6: 92 steps alone, the same 92 instants with 1000 quiet columns as a second block, 64 as one block.
- **MEASURED TX-WO1b-13 (the shortest step).** The smallest h/s_0 of any attempt in all runs that ended is 3.1e-3 (TX-3 at 1e-8), 9e11 times 2^-48.
  The bound was met only by the two controls above. Events (WO2) will make shorter steps.
- **DECISION TX-WO1b-14.** The blocks stand in `WeightedNorm.blocks`, beside `atol`, since both are one number per column and come from the same maker;
  `weights.blocks_of(columns, owner_of, leaves)` makes them from `units_v2.binding.owner_of`. Nothing in the product calls it yet: WO3 makes
  the weights of a run. Alternative: a member of `RunProblem`, which nobody would read before then.
- **DECISION TX-WO1b-15.** The count of 10 refusals `balance_row_not_closed` is per row over the whole run, not set back at a restart, and the refusal that
  completes it ends the run. An attempt that ends from its second start point is no refusal.
- **FINDING TX-WO1b-16 (noise in a balance row).** Section 3's table has "step limit" at noise 1e-10 in the chain with k_2 = 1e6. The built loop ends that run: 198
  steps, 2 refusals, closure 9.2e-12, inside TX-A7. Its corrector starts a second time and so draws other noise. The typed end that names the
  row comes at 3e-10 (t = 2.6e-5 s), 1e-9 and 3e-9, and at 1e-8 at the start. The test holds 1e-9. The rules of section 3 are unchanged.
- **FINDING TX-WO1b-17 (P1).** The signed rule fails with a corrector that stops at 0.1 weights, not with F7's (a Jacobian per iteration, 1e-13): that one makes
  TX-6 at 1e-6 in the same 436 steps, closure 8.9e-14, at its higher cost per step. So P1's "at every corrector tolerance" is what is false.
- **MEASURED TX-WO1b-18 (faults in the code, scratch copy).** Each is caught by `test_control.py`: accept test 100 times too lax (8 tests), order at most 3 (6), sigma without
  its factor j (10), M without alpha_{k+1} (8), a raise one step early (1), a doubling one step early (3). The registered cases alone miss four of the six.
- **MEASURED TX-WO1b-19 (`bdf.fixed1`).** The 120 runs that `tests/f7` makes were recorded on the base 2941c68e4 and on 9752d722e: all bit-equal (times, states,
  integrals, throughput, groups, step and solve counts). `tests/f7` unedited: 556 passed, 4 skipped; `tests/tx`: 169 passed.
