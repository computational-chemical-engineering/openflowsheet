# TX-REVIEW-C2: closing review of TX, second half (run kind `transient`, dynamic units, co-simulation, what a user reads)

Design lane, `reviewer`, 2026-12-29. Head f83c1f9ba, base bdce5583a (merge base with `main`). Brief `docs/briefs/LINE08-TX-REVIEW-C2.md`.
Scripts, logs and projects: `~/.cache/line07/txrevc2/` (`h.py` is the harness: `dispatch` on a project with the shipped registry; `q1a`, `q1b`, `sp`, `fill`, `f1`, `cert1`, `misc`, `last`, `qs`). "The example" is `examples/level-loop-*.json`. Every number below is from a run at this head unless it says "read".

## Verdict: may merge after the must-fixes

Five must-fixes. Two make an ordinary run in time with the shipped steam method end for a false reason or carry a false `FAILED`; one accepts a value that a unit declares impossible and calls the run `VERIFIED`; one lets a single refused request make the project's jobs unreadable; one is the text L-TX-3, whose advice does nothing. The equations of the two units are right. C-1 (no value of the trajectory can be read) does not hold up the merge and does hold up the release.

## Must-fix before the merge

**M1. A set-point step that shuts the valve ends the run `outlet_flow_reversal`.** Example, input on `lic.sp` at 60 s, `piecewise_constant`:

| step | out just after, unlimited (about) | result |
| --- | --- | --- |
| 0.5 to 0.7 | 0.10 | runs on, `VERIFIED` |
| 0.5 to 0.76, 0.8, 0.9, 1.5 | -0.02 to -1.5 | `end` = `outlet_flow_reversal(drum, liquid)` at 60 s, `VERIFIED` |
| 0.2 (steady start) to 0.5 | -0.10 | the same |
| 0.5 to 0.2 (upper limit) | 1.1 | `saturated_high` at 60 s, runs on |
| 0.5 to 0.9 as a ramp of 60 s | passes 0 slowly | `saturated_low` at 96.3 s, runs on |
| 0.5 to 0.76 with `out_min` 0.05 | 0.006 | `saturated_low` at 60 s, runs on |
| 0.5 to 0.9 with `out_min` 0.05 | -0.26 | `outlet_flow_reversal(drum, liquid)` at 60 s |

An event that sets `sp` to 0.9 ends the same way at 165.8 s. `F7-rulings.md` 1.1, "Setpoint step": "the regime at t+ is the one that admits the new u". Nothing flows backwards; the valve must shut and the run go on.
Read, not instrumented: `dynamic/regroup.py`, `_held_solve` solves first in the regime held before (`tracking`), whose output below 0 asks for a negative flow; the solve ends `BOUND_BLOCKED`, `_outward` names the liquid's amount and `state.reversal` is raised before any other regime is tried.
*Smallest correction:* on `BOUND_BLOCKED`, before `reversal`, read each loop's u at the returned state; where a `tracking` loop is outside its limits, open that saturated regime and solve once more. *Test:* the rows above through `submit_run`, and the event.

**M2. A run in which a second phase appears in steam is certified `FAILED`.** The example with a start by `fills` (H2O, r = 0) and no input, 1800 s. All six that ended reach the horizon with sensible events, and all six are `FAILED`, item `phase_sets`, subject `drum#contents`, value 1 of limit 0, at the instant of the appearance:

| fill | phase appears at, s | steps |
| --- | --- | --- |
| 440 K, 8.0 / 7.5 / 10 bar (liquid) | 70.33 / 70.29 / 70.45 | 219 / 219 / 186 |
| 420 K, 10 bar (liquid) | 167.58 | 181 |
| 440 K, 7.0 bar; 460 K, 10 bar (vapour) | 0.0148; 0.0744 | 233; 226 |

Taken apart (`cert1.py`, 7.0 bar): at t* the state solves the rows of the old set (worst 4.7e-4 of 1) but the stability test finds the new phase there; in the new set the rows are off by 7.7e10 (`drum.h_liquid`). `Checks._restarted` (`verify/trajectory_checks.py:254`) wants one set in which both hold. The registered cases pass with their test fluids; no test reads the certificate of a fill of `composed.iapws95-v1`, the method of the shipped example.
*Smallest correction:* at an appearance, accept the old set where its rows hold and the only phase the stability test finds is the one that the group records as appearing, within the band of the location. *Test:* two rows of the table, and a planted phase that is not recorded must still fail. The rule itself belongs with TX-REVIEW-C1's half.

**M3. An input or an event may set a parameter outside its declared range, silently.** `drum.vapor_opening` has the domain 0 to 1 (`std/flash_dynamic.py`). An input 0.5 to 1.7 at 60 s: `VERIFIED`, 70 steps, no notice. An event `set` to 1.7: `VERIFIED`. The guide (`generic-units.md`) says a quantity outside its range is refused `parameter_quantity_invalid`; that is checked for the revision and for `variant_parameters` only (`v2_scenario._range_refusals`). -0.3 ends `outlet_flow_reversal(drum, vapor)`, again a false reason.
*Smallest correction:* in `_TimedTargets`, compare every trajectory value and every numeric `set` value with the `domain` of its parameter; refuse `parameter_quantity_invalid` at `/inputs/<i>/trajectory/values/<k>` or `/events/<i>/actions/<k>/value`. A value from a program is only known in the run: say so in the guide.

**M4. L-TX-3 and the guide tell the user to do what has no effect.** "To repeat it, submit the same request again": the same request with its key returns the old job (`job-000001`, twice) and runs nothing. Write "submit it again with a new `idempotency_key`". Both places.

**M5. A refusal with many findings makes every job of the project unreadable.** The example with `std.flash` in place of `std.flash.dynamic`, `quasi_steady: ["drum"]`, no input: 13 refusals, whose joined message has 2294 characters; `api-error.schema.json` allows 2048. The error is stored with the job, and from then on `submit_run`, `get_job` **and `list_jobs`** raise an untyped `DocumentSchemaError` (`job_service.py:290`, `job_records.py:212`), which is an internal error over HTTP and MCP. Any request with about a dozen faults does it.
*Smallest correction:* the message of `DynamicRefusedError` is the first refusal and "and 12 more" (the list is in `refusals`), and what stores a job's error cuts a message to the schema's length. With S3 the text is shorter, but not bounded. *Test:* this request; then `list_jobs` answers.

## Should-fix (0.8.0)

- **S1. A run that drifts to a reversal can be `FAILED`** (two of three tried). Duty from 1.7 to -2 MW at 60 s: ends `outlet_flow_reversal(drum, vapor)` at 101.9 s, `algebraic_rows`, `drum.route_liquid_0`, 9217 of 1. Duty to 0 at 60 s: ends at 447.2 s, `VERIFIED`. Example, event at level 0.52 that sets `q_drum` to 0: at 552.5 s the pressure meets the back pressure, `end` = `outlet_flow_reversal(drum, liquid)`, certificate `FAILED`, `algebraic_rows`, `drum.route_liquid_0`, 7825 of 1. Horizons of 300 to 552 s are `VERIFIED`; 560 s is `FAILED` with 11384. The end is right and the certificate is not. Candidate for M2's commit. For C1's half.
- **S2. A set point that leaves the valve almost shut stops the run.** 0.5 to 0.7499: `time_step_refused(balance_row_not_closed, drum.u_hold)` at 64.07 s; 0.745 and 0.7501 run on. Cause not looked for. For C1's half.
- **S3. Refusals show Python.** `DynamicRefusedError` formats the `Coded` itself (`v2_scenario.py`, `f"...: {r.coded}"`), so a user reads "schema_invalid at scenario#/t_end: Coded(code='schema_invalid', params=mappingproxy({...}))". And the catalogue's entry of `schema_invalid` is the stub "Refused: schema invalid.".
- **S4. `time_step_refused` explains the wrong thing for three of its reasons.** "Here even the smallest length failed" (`refusals.yaml:3442`) is false for `step_limit` (`max_steps: 3` ends so at 0.42 s), `cosimulated_unit_failed` and `exchange_values_invalid`; `unit` and `detail` are declared and never shown. Give each a variant; for `step_limit` the action is "raise `max_steps`".
- **S7. `step_too_short` at the default `rtol`.** Example, at 60 s the vapour valve shut and the duty to 8 MW: the liquid is gone at 185.34 s and the run ends `time_step_refused(step_too_short)` at 185.43 s, with no breakpoint near. L-TX-6 says "at `rtol` 1e-8", "a breakpoint shortly before", "measured once". The text must be widened; the cause, and whether the state was still in the method's range, were not looked for.
- **S8. The `role` of a program's output is ignored.** An event whose function has the role `objective` runs as if it were `event`. Refuse it `functional_program_invalid` at the event's `function`.
- **S5. `inspect_structure` of the example says "the revision is not well formed".** It is; it has no steady structure. Same family as C-7.
- **S6. `generic-units.md`:** "`validate` of a flowsheet with such a unit answers `mode_unsupported`" holds for the task `simulation`; with `transient` it answers `READY_FOR_TRANSIENT`, as `runs-in-time.md` says.

## Notes

- N1. `runs-in-time.md` gives for the start "`steady_at_t0`, or the fills"; it omits `values`, which a `specified` start of a controller needs for its integral (`lic~r[i]`).
- N2. `runs-in-time.md`, "A second program reads the stored trajectory": it is a second part of the same program, in the same job.
- N3. `generic-units.md`, "At a limit the integral moves ... to the value that gives the limit": it moves to u = limit + (tau_t/tau_i) K e, which is the limit only at e = 0 (question 2). The conclusion drawn from it holds.
- N4. A wrong `policy_id` and every fault of the scenario alone (t_end before t0, times out of order) give a failed job, not a refusal at submission. See C-5.
- N5. `v2_controllers.py`, module text: "No public run kind does so yet" is out of date.
- N6. An example that stops before 100 accepted steps leaves no checkpoint: the example itself has 86 steps (TX-WO9b), so `resume_from` has nothing to take unless `checkpoint_every` is given. See question 5.

## Question 0: the client's trial

**C-1 confirmed, on every surface.** Names: none of the 35 files of a job with six checkpoints holds the list of its columns (searched for `drum~x[level]`, `drum~x[p]`, `L~P`, `lic~r[i]`; `result.json` has the names of the ledger's columns only). The manifest has `variable_ids_sha256` and `variable_count` 21.
MCP: `get_artifact` decodes the chunk as text. HTTP and the command line: `artifact_bytes` gives the right bytes, big-endian doubles, without names. Python: the same, and `TrajectoryReader(manifest, variable_ids, read).column(...)`, which needs the ids from `bind_dynamic(...).problem.variable_ids`; no text says so. HTTP and the command line were read in the code and the help, not run. So today a user gets the level against time only by binding the problem again in Python.

| # | When | The change | Card? |
| --- | --- | --- | --- |
| C-1 | **0.8.0, blocks the release** | (a) The trajectory's manifest gets `variables: [{id, kind, unit}]` in column order; the hash stays. (b) A new read operation `get_trajectory`, not a projection in `get_artifact`, which serves stored documents and has no variable or time: `{job_id, variables, t_from, t_to, max_rows (200, at most 2000), cursor}` gives `{variables, fields, rows, summary, returned, stored, next_cursor}`. Without `variables` it lists them. Every number is a stored row, never interpolated. With more rows than `max_rows` it thins, says so, and keeps the first and last row, both rows at each restart and each variable's extremes; `every: true` pages through all. `summary` has first, last, least and greatest value with their times over all stored rows, so "the highest level" is one call. Same row of `OPERATIONS` for all four surfaces | **yes:** the served list of tools, and the manifest of ADR 0066 D13 |
| C-2 | 0.8.0, with C-1 | `get_trajectory` with `t_from` = `t_to` = the end and all variables is the state at the end. The refusal of `get_stream_table` names it. A stream table of a run in time: later | in C-1's |
| C-3 | 0.8.0 | Only a tool's *input* schema must have no recursion (`mcp.self_contained` inlines). A schema given as a *result* may keep its `$ref`. So: `document_kind` of the role `dynamic_scenario` in `runs.json` becomes the schema's `$id` (the default of TX-design 14.4), and `get_artifact` serves the published schemas under reserved ids `schema:<name>`, paged as any document: `dynamic-scenario`, `functional-program`, `expression`, `transient-options`, `transient-result`. The scenario's schema gets one `examples` entry with an input and an event (14.2's). The pattern of `artifact_id` admits the prefix | **yes:** `get_artifact`'s text, and `submit_run`'s, which has 1498 of 1500 characters |
| C-4 | 0.8.0 | In `schema_check`, for a failed `oneOf` or `anyOf` descend into the branch that fits best and give its pointer, and name the branches: "`/inputs/0/target`: `{instance, parameter}` or `{specification}`" | no |
| C-5 | 0.8.0 | `schema_invalid` gets a parameter `rule` ("one value more than times: 1 time, 1 value"), and the rules that need the scenario only (`t_end`, order and count of a trajectory, times inside the horizon) are judged in `run_documents.given`, so no job is made | no |
| C-6 | 0.8.0 the first half, the rest later | All members missing from one object in one refusal. The rest falls away with C-3 | no |
| C-7 | 0.8.0 | Where all findings of `SCHEMA-01` are `mode_unsupported(steady, ...)`, the message adds "it runs in time: `submit_run`, run kind `transient`; `validate` with the task `transient`". `explain` has the advice already; the answer does not show it | no |

None of the seven must hold up the merge: all are additive.

## Question 1: what is accepted and ignored

About 105 trials (`q1a`, `q1b`, `last`, `qs`; four of `q1b` were void by a mistake of my harness and were repeated): every member of the options (8), of the scenario (13) and of the request (6), wrong and, but for `parameters_from` and `exchanges`, with a value that matters. **A member that is accepted, has no effect and says nothing: one, the `role` of a program's output (S8). A wrong value that is accepted: M3's.** The 12 wrong starts are all refused at their member. Unknown members are refused at every level. `atol` of `temperature` is accepted and changes nothing (no column of that kind has an error above it, or none exists: not decided).
`quasi_steady: ["feed"]` is accepted without effect, which is what it says. `rtol`, `max_order`, `h_max`, `h_initial`, `max_steps`, `checkpoint_every` each change the run. A wrong name in `atol`, `atol_columns`, `quasi_steady`, `variants`, `exchanges` and an unused name in a program are refused at the member. `variants` on a committed `std.flash` runs.
An event may have the id `exchange:drum`, that of a generated one; harmless here, not tried with a co-simulated unit. The untyped `ValueError` of a unit's own `set` was not looked at again.

## Question 2: the two units

Derived again. Rigid closed volume, no work, kinetic and potential energy left out: dN/dt = n_in - n_v - n_l; dU/dt = sum of m h in less out, + Q; U = sum H_p - P V; V = sum V_p. The rows are these, with these signs.
Controller: u = b + K(e + r/tau_i). Put into dr/dt = e + (tau_i/tau_t)(lim - u)/K it gives dr/dt = (1 - tau_i/tau_t) e + (tau_i/tau_t)(lim - b)/K - r/tau_t, which is `RateRow` with `kept`, `offset` and the entry -1/tau_t of the matrix. The law is F7-rulings 1.1's. **Verdict: the equations are right; the regime after a jump is not (M1).**

## Question 3: co-simulation

TX-A15 and the resume of such a run: `test_cosimulated_unit` and `test_resumed_cosimulation` pass here. TX-A14's `test_exchange` was not run. No co-simulated run of my own. Rulings:

- **FINDING TX-WO8a-A:** the delay of one H is accepted as part of the zero-order hold, for an event that the state sets off. TX-design 6 says otherwise ("an event at the same instant" comes first), so the note gets a remark; the guide and L-TX-2 already say it. A test is owed (question 6).
- **-B:** accepted: the closure does not verify the interface, and the certificate says so. **-C:** accepted as built: `given` to the end of the interval, `received` to the last state.
- **DECISION TX-WO8b-3** (energy only): accepted for 0.8; L-TX-2 says it. **-4** (signal connections to a co-simulated unit): accepted; the shipped registry has no such unit, so no shipped document binds otherwise.
- **-6** (two reasons, `unit`, `detail`): accepted as codes; the text must follow (S4).
- **For the reviewer:** (1) 1e-12 stays; TX-WO8d has a test of 1000 exchanges. (2) Reading `drum~x[h]` is accepted; say it on the page of `plugins.md`. (3) Done by TX-WO9, but for S6.

## Question 4: stop, resume, replay

A checkpoint of another run, a cancelled job (also with a co-simulated unit) and `forced_replay`: `test_resumed_job`, `test_resumed_cosimulation` and `test_forced_replay` pass here (with question 3's file, 66 tests, 469 s, `pytest.log`); nothing was repeated by hand. **Packing:** a transient job has no bundle and no operation offers to make one: `get_stream_table` says "has no replay bundle", an id `<job>:bundle` is `not_found`. The user gets no reason that names runs in time; L-TX-3 is the only place. Enough for 0.8.0 with M4's text.

## Question 5: what a user reads

`submit_run.md`, design-lane review: **approve with changes.** Its statements on the request, the smallest scenario, the used key, `end` and "completed" were tried and hold. Changes: "options and policy" must read "options, policy and program version"; the four options it does not name are `atol_columns`, `max_order`, `h_initial`, `checkpoint_every`. Of these the last is missed: without it a short run leaves no checkpoint (N6). Put `checkpoint_every` in place of `atol`. The text is signed, so this goes on the card with C-3. Proposed entry: status `changes_requested` until then.
The guide's advice "lengthen the run, or start with the gas in it" and L-TX-6 were not tried.

## Question 6: missing tests

Before the merge: those of M1 to M3 and M5. For 0.8.0: an event of the state exactly at an exchange (it fixes a stated limit); a transient job that is asked for a bundle; a typed end from `submit_run` with its explanation (S4). Not needed: `step_too_short` (L-TX-6 says it has no test and why).

## Question 7: the exits

Judged on the table of TX-WO9b; of its tests only the four files of questions 3 and 4 were run. IDAS is a check in the test environment, by `test_idas` and `tx_idas_probe.py --check`; the table says so, and that is enough.

| Open clause | Ruling |
| --- | --- |
| TX-A16, TX-A17, E-TX-2 on TX-8 | tests, 0.8.0: the condition number and the 1.5 times the steps can be asserted now (measured 2e-3; 1000, 1167, 1896 against 1000, 1262, 2135). IDAS on TX-8: an amendment, since the exchange is no part of IDAS |
| E-TX-3, the doubling rule | an amendment: 2e-11 in place of 1e-10, as the remark of 2026-12-29 explains |
| E-TX-4 | a test, 0.8.0: the bands and four events on the result of `submit_run`. It would not have found M1 or M2, which need the shipped steam method; their own tests are the ones before the merge |
| E-TX-7 | accept: the altered step on TX-4 shows the same code |
| E-TX-9 | an amendment of the wording: "with `bdf.fixed1` gives equal hashes", which was measured |

## Question 8: steady documents

`v2_separation.py` is not in the diff; `v2_controllers.py` has three lines of text. In the binder the set of `built` signal models is the controllers as before unless the registry has a co-simulated unit, and the shipped one has none; `steady_refusals` refuses only units without a steady mode. So no steady document that ran is changed (read). F0 covers revisions, compiled problems, runs, caches and replays of its corpus. It does not cover refusals (their codes, order and pointers), the reports of `commit_change` and `validate`, `inspect_structure`, or a plug-in with signal ports.

## Statements checked

Of about 75 statements in `submit_run.md`, `runs-in-time.md`, the new part of `generic-units.md`, the example's README and L-TX-1 to -8, about 45 were compared with a run or the code. Wrong or too narrow: M3, M4, S6, S7, N1 to N3. Not decided: "lengthen the run, or start with the gas in it" (L-TX-5), the counting on rounding (L-TX-8), the delay of one H (L-TX-2; taken from FINDING A), the README's command lines (its documents were run, not its commands).

## Not reviewed

The new messages one by one, `plugins.md` and `events.md`, `ci.yml`, the schemas beyond the scenario, options and result; `cosimulation.py` and `differential.py` line by line; HTTP and MCP by a live call; resume and replay by hand; any co-simulated run of my own; the cause of M1, S2 and S7 in the step loop.
