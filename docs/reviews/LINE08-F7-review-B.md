# LINE08-F7-REVIEW-B: independent review of F7, the run in time

Head f89093197. Reviewer: design lane, 2026-12-26. Probe scripts: `~/.cache/line07/f7revb.WWOy/` (not in the repository).

## Findings

**B1, must-fix. An event writes the value of a later instant.** `dynamic/regroup.py:223` (`_written`) reads the action's
expressions with `reader.outputs(state.x, state.t)`, which takes `problem.parameters`; those are the time inputs at the last
*solved* trial (`trials.py`, `_solved`: `self.inputs(t)`), not at the event. A second event located later in the same step
leaves them there, since the step to the first is then a cached trial. `_assign` writes them at `state.t`, but after `_written`.
Input: x' = 1, y' = d, `ramp` a line 1 + t, event a at x = 0.3 with `d := ramp`, h = 1 s, 0 to 2 s. Alone: d = 1.3, y(2) = 2.21
(exact 2.21). With a record-only event b at x = 0.7 added: d = 1.7, y(2) = 2.89, `end` is `None`. A bound document reaches it:
a program's `names.parameters` may be a timed specification (`v2_dynamic.py:444`).
Fix: `state.write_inputs(state.t)` as the first line of `_written` (or of `_Loop._accept`), with this case as its test.

**B2, should-fix. A small outlet that turns round is not seen.** `corrector.py:56`, `_REVERSED = 1e-6`, is in column scales, and the
scale of a molar flow is 3 mol/s for every connection: an outlet kept at 0 whose law asks for less than 3e-6 mol/s inward is
accepted at every step. The cooled drum of `test_drum_level.py::_cooled` with every extensive number times s: s = 1 to 1e-5
end `outlet_flow_reversal(drum, vapor)` at 15.8075 s; s = 1e-6 ends at 16 s with P 4.9 kPa under the back pressure and names the liquid port;
s = 1e-7 at 26 s, P = 2.97 bar; s = 1e-8 (4e-7 mol/s) runs to the horizon with `end = None`, P = 0.61 bar behind two open valves to 5 bar.
Both closures stay below 1e-15 of the throughput. A bleed valve of that capacity on a large vessel does the same.
Fix: judge the size against the outlet's own largest accepted flow (or its valve's capacity), with the present number as a floor
for rounding only; or refuse at binding a valve whose capacity is under 1e3 of the threshold.

**B3, should-fix. The index is judged at t0 only.** ADR 0066 D7 has the rank test "at every consistent (re-)initialisation", with
`dae_index_near_singular` carried by the run, and the matching "re-run per opening's active row set ... refused
`dae_index_unsupported` at that event". `IndexGuard` is called in `dynamic/opening.py:138` only; `regroup.py` never calls it, and
`BlockCondition.limitation()` (`index.py:90`) has no caller in `src` or `tests`. So a run whose block becomes near singular at an event
(a drum that floods to liquid alone) says nothing, and a deficient one ends `reinitialisation_failed`, not by its cause. No
`DECISION` narrows this (searched `docs/F7_DECISIONS.md` and the design note for limitation, re-init, per signature).
Fix: call the guard after `_held_solve` and put the notice in the `GroupRecord` and the result; or register the narrowing.

**B4, should-fix, before TX. A valid on/off cycle ends `event_chattering` when steps are long.** The slide guard (`regroup.py:211-221`)
counts firings "within 3 accepted steps", so it depends on the step length. x' = d, d := -1 at x = 1, d := +1 at x = 0, 40 s: h = 0.1,
0.5 and 1 s give 40 groups and `end = None`; h = 5 s ends `event_chattering(full)` at 8.5 s after 8 groups. The TX design keeps the guard and
names the opposite risk only. Fix: count a firing only if the accepted time since the last is also small, for instance below
`slide_steps` times the smallest length or 10 tau_ev; a slide has no such time between its firings.

**B5, should-fix, before TX. A component that enters while the loop has a row before ends a right run.** `trials.py:92-97` takes the start
that the entry gives (`beyond`) only when the history is one row; else it takes the extrapolated state, which the new set refuses.
`_entering` makes no restart, so the history can have two rows, also at order 1 (it keeps order + 1). Input: the runs of
`test_a_gas_that_enters_a_liquid_opens_a_bubble` (N2 at 1e-7 and 1e-6 mol/s into liquid NH3), with one more row in the history, the same
state one second earlier: both end `reinitialisation_failed(EVALUATION_ERROR)` at 0 s with 0 steps; with one row both pass. The same
place in a flowsheet: a second vessel behind the first, which the gas reaches one step later (by reading; I did not run two vessels).
Fix: try `beyond` first whenever it is set (not run).

**B6, note.** `Recorder._solved` (`record.py:105`) returns the held solve's state without `zeros_passed`, so an `interval_s` record can hold
1e-28 mol/s behind a stopped feed where every accepted row has 0. By reading. Fix: the same call as in `regroup.py:290`.

**B7, note.** `stepper.py:209`: an event within tau_ev of a breakpoint is not in the breakpoint's group (`at_break` needs equality of the
instant). Two groups, both right in all runs below; the order of their records is that of the instants.

## The questions

**1. A wrong run that ends as if right.** B1 (value of an action) and B2 (small outlets) are two. No event was lost, doubled or put
elsewhere in 300 random runs (`fuzz.py`): one to four events on x or t, falling, rising or either, with or without an action, 0 or 1e-15 to
1e-3 s from each other and from 0 to 2 breakpoints, h from 0.05 to 5 s, order 1 to 3. Each fired once, at most 1.1e-7 s late (the band of
kind `time`), and y(3 s) agrees with the closed form within 3e-6, which is that lateness. No action value there read a timed parameter: B1 is outside it.
Absent components: 8 steps with HCl at 0 give 0 throughout. An event that comes and goes inside a step is not seen, as the ADR says.

**2. Residual and Jacobian: the same function.** Scaled differences, central or one-sided at a bound, of the operator itself at the accepted state:
69 step and held solves. The largest difference is 1.7e-6, a constant entry 1 in a row of 1e6 W (rounding of the difference); 1.1e-5 in the column of
HCl entering at 1e-12 mol/s; the others at most 5e-8. Covered: the step after a breakpoint, after a phase that opened (both a drum's vapour
and a C5 liquid at the seed), after a regime, at zero flow, order 1 to 3. Not judged: 15 columns at two states on a phase boundary, where the
neighbouring state refuses. `held_back` columns are the exception by design: their rows do not hold (B2).

**3. The ledger's closure is true by construction**, not a test of the balance: `sources` is the row less `net_inflow` (`ledger.py:95`), and
the content comes from the same row. It does see a content written outside the row (a jump at a restart) and a wrong recurrence (order 2
with h f). It does not see an outlet booked as an inlet: C5 vessel, order 2, closure 3.3e-16 of the throughput; nor one left out, 1.5e-15.
`sources` sees both, 0.5 of the throughput against 0.0, and `test_the_connections_are_all_that_changes_the_amounts` asserts that for one
vessel. Should-fix (**B8**): judge `sources` of an `amount` balance against 0 in the run itself, for every unit that declares no
reaction or transfer, and say in the schema's text that `closure` is an identity.

## 4. The four points

**(a) F7-FIX-B-7: accept as built.** The check exists to refuse an exchange, and with one pair of its kind there is nothing to exchange: the
bijection already forces that row to that column. A unit of two volumes, the one way to a second candidate, is refused (R-1198). When X26 lets
two volumes in, the count must be per volume and kind; write that at `_misindexed`. Renaming the drum's row would move a digest for no check gained.

**(b) F7-FIX-B-5: adopt the proposal.** Three heaters, eight feeds that stop (`zero.py`): as built 2 of 8 end `time_step_refused(singular)` at
5 s (ramp from 37 mol/s, step from 1e-6); with the proposal 8 of 8 run in 20 steps and 20 solves with all flows +0.0 after 5 s. It judges no size: the
specification says 0 and its row holds exactly. Setting the flow before the solve in every case also gives 8 of 8, but changes the start of
runs that are right now; the proposal touches only a run with a remainder. Text: at the end of a held solve, and of a specified start, each
column that a specification fixes at exactly 0 *now* (timed, written by an event or constant) is +0.0, then `zeros_passed`. It is a
must-fix in effect: a right run ends typed.

**(c) E-F7-11.** *Integer states: record as a miss and move to X26.* A-4 (Accepted) keeps them, A-5's list for X26 does not name them, and no
unit of 0.8 has one, so building now means row selection without a user. That narrows an accepted exit, so it needs the user's card:
"ADR 0066 A-4, A-5 and E-F7-11: a unit's integer states (mode, valve, recipe segment) are refused in 0.8,
`construct_unavailable(discrete_state, X26)`, and come with X26, their first user. Real-valued states and their events stay. Alternative: build
them in F7 with a probe unit." *`constants_sha256`: test it.* `constants_sha256(problem.parameters, parameter_ids)` at each segment of a constant
trajectory: another value per segment, one `model_version`, one compile. No code. For a line it changes at every step; the exit should say "constant".

**(d) E-F7-5.** *The mutation control: test it.* I ran it: the drained vessel without its volume watch ends
`time_step_refused(below_bound)` at 100 s (99.99999999814 s, 1.9e-11 kg), so it cannot pass t_d, as Q1.A11 asks. Four lines in `test_stepper.py`.
*"No state point reads a label": record with A-5, no test.* Labels belong to a dormant volume, and a run ends at the drain event, so in F7 the
count is 0 for want of a dormant volume; a test would assert nothing. It moves with (a) and (c) of Q1.A11, which A-5 already gives to X26; one
line in the exit table, no card of its own, but name it on the card of (c).

## 6. For TX: what holds at order 1 only

`stepper`, `ledger`, `formula` and `location` are written for any order: psi^q uses the column's weights, the fallback at a bound books
with the weights of order 1, the history is cut at each restart, the locators know no order. The random runs of question 1 and the C5 vessel ran
at orders 1 to 3. Four places depend on the order, the step or the tolerance:
- `trials.py:92-97`, the start after an entry (B5): needs one row of history. TX's longer history meets it more often.
- `regroup.py:211-221`, the slide guard (B4): counts steps, so long steps end a right cycle.
- `reader.py`, `_event_band`: an event on differential columns has a band without the corrector's tolerance, right at 1e-13 only. The TX design has it (2.6).
- `search.py`, `_first_gone` and `_check_empty` propose by a straight line. That is only a proposal; each is confirmed by a solve. Nothing to do.

## 5. Do the tests test? Three of six faults done

One fault at a time in a clone, the first test that fails: the outlet's sign in the ledger (`test_the_ledger_closes`); history kept across a restart
(`test_the_connections_are_all_that_changes_the_amounts[2]`); a step that reads its inputs at its start (`test_a_feed_that_ramps_to_or_from_nothing`).
All three are noticed. **Not done** (no core before the stop): the stability test after a prescribed set left out, `_check_direction` left out, the slide guard
off, a record-only event past the group recorded at once, `near_threshold` never set. They are ready: `all.sh` and `faults.py` in the probe folder.
Missing tests, from the findings: B1, B2 (a small drum), B4, B5, and (d)'s control.

## What was not examined or not decided

Not run: the fixes of B1 and B5 (`fix1.py`, `enter2.py` are ready), two vessels in series, a recycle. Not read: `v2_separation.py`, `v2_controllers.py`, the binder
(`v2_dynamic.py`, `v2_scenario.py`) beyond the lines cited, `units_v2` beyond `holdups.py`'s index rule, the design note beyond `grep`.
Statements of sources checked against their text: 14, of about 40 in the docstrings of the loop's modules (ADR 0066 D5 to D7, D15, A-2 to A-10;
Q1.A11; the exits). One is not met (B3). Undecided: whether the comment in `record.py` on interpolated times reaches a user.

## Verdict

Sound in its core: events, restarts, order-general ledger, operators. **Not ready to merge:** B1 (wrong value, no sign) and 4(b) (a right run ends
typed) first. B2, B3, B4, B5 and B8 should be repaired or registered before TX builds on the loop; B6 and B7 are notes.
