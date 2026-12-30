# LINE08-TX-REVIEW-C1: closing review of TX, first half (integrator, events, ledger, certificate)

2026-12-29, design lane, `reviewer`, at f83c1f9ba (branch `wp/TX-REVC1`). Brief `docs/briefs/LINE08-TX-REVIEW-C1.md`. Scripts and logs: `~/.cache/line07/txrevc1/`; kept script: `benchmarks/tx/certificate_faults.py`.

## Verdict

**May merge after must-fixes 1 and 2.** The integrator does what the accepted text says, and no wrong run by the built loop was found. The certificate is weaker than its words: eight planted faults out of eight give a wrong or false record that it calls `VERIFIED` without a limitation (finding 1). At rtol = 1e-3, which a user may choose, a sound run is `FAILED` (finding 2).

## Findings

### 1. Must-fix: a wrong run is `VERIFIED` (`verify/trajectory_checks.py`, `verify/trajectory_state.py:97-107`, `verify/trajectory.py:158`)

Each fault is one patch of the loop at run time; the certificate is the built one, with the problem bound anew from the sound documents. "Off" is the end state against the sound run, over nominal plus size.

| Planted fault | Case | Off | Certificate |
| --- | --- | --- | --- |
| a breakpoint of an input is never met: the feed stays at 100 mol/s for 200 | F7's drum, 60 s | 0.49 | `VERIFIED`, clean |
| a ramp is read up to a tenth of its length early (104.13 for 106.60 mol/s at 6.32 s), right at both ends | the same, ramp 5 to 25 s | 9.5e-3 | `VERIFIED`, clean |
| a declared event with an action is missed for the rest of the run (due at 7.184 s) | cubic drum, 12 s | 2.3e-3 | `VERIFIED`, clean |
| the same event is located 1.51 s late, at its step's end | the same | 8.6e-4 | `VERIFIED`, clean |
| the same event writes 0.9 of the value in the documents | the same | 0.76 | `VERIFIED`, clean |
| the run stops at 30 s of 60 s, without a typed end | F7's drum | 0.20 | `VERIFIED`, clean |
| one stored `t` moved by half a step, `s` as it was | F7's drum | a false record | `VERIFIED`, clean |
| the error test and the choice of length see 1e-8 of the error | F7's drum | 4.1e-3 (4100 rtol) | `VERIFIED`, clean |

Why: the certificate takes from the run's own record which breakpoints were met, which events fired, when, and what they wrote. It looks at a new parameter's name (`trajectory_state.py:103`) and not at its value; it never reads `spec.events`, `spec.functionals`, `horizon.t_end` or `initial_condition` (searched by name in `verify/trajectory*.py`). TX-design 15.2 says "an event left out, a wrong set or a wrong value makes `segments` refuse the rows, or fails ..."; that is true of a record that differs from its rows, and not of a run and a record with the same fault. FINDING TX-WO11-A was of this kind.
The words do not cover it either: "an event that comes and goes inside one step is not seen" lets a reader think that one that stays is seen, and "the local error of each step was controlled" is said and not checked.

*What it does find,* seen here: a breakpoint met 1 s late (`algebraic_rows`), a phase's event located at the step's end (`phase_sets`). With the tests of TX-WO6A and TX-WO11 (read, not run again): a changed holdup, a and w 1 % off, a moved `s`, a value changed in the record alone, a group left out of the record alone.
*What it shares with the integrator:* the binding (`run_problem`), the kernel, the rows, `dynamic/inputs.py`, `dynamic/reopening.py`. A fault there is a fault of both, and no text says so.

*Minimal repair,* no solve and no further evaluation of the rows:

1. every breakpoint of `spec.time_inputs` before the last row has its group at that time, and no other group is a breakpoint;
2. the first row is at t0, and without a typed end the last one is at `t_end`;
3. `row.t` is `t_r + row.s`: the difference is exactly 0 in all rows of five sound runs (the step to a stop has the stop's own time);
4. a number that an event assigns is the one that its action declares;
5. each declared event with an action is read at the accepted states: past its level only where its group is, and within its band or location tolerance at the group's row;
6. the algebraic rows are judged at every accepted step. `_step` has `found.worst` already and drops it. In five sound runs at rtol = 1e-6 (1041 steps) the worst is 0.011 of the tolerance. At a loose rtol this needs finding 2.

1 to 4 are a few lines each. 5 is more work; if it does not fit, the certificate must say "that every declared event was found was not checked". The error estimate (last row of the table) can be made from the stored rows with the verifier's own polynomials: **should-fix**, or the sentence on the local error says "by the integrator; not checked again". Acceptance: `benchmarks/tx/certificate_faults.py --check`.

### 2. Must-fix: a sound run is `FAILED` at a loose rtol (`dynamic/row_corrector.py:_iterated`, `verify/trajectory_checks.py:_solved`)

F7's drum of 1 m3 (feed 100 to 200 mol/s at 5 s, vapour gone at 361.5 s), to 400 s at rtol = 1e-3, an option that ADR 0083 D4 allows: `FAILED`, `algebraic_rows`, `drum.energy_state` at 29.3 times its tolerance at the last row. The run is sound: its end state is 0.71 rtol from that at 1e-6.
*Cause.* A step ends when its update is at most 0.1 weights, which grow with rtol; the certificate judges the last row, an accepted step, with the absolute tolerance of a held solve. The corrector tests the balance rows and no algebraic row. Largest algebraic row at any accepted step, over its tolerance, six sound runs per rtol (loose rtol) and five (1e-6):

| rtol | 1e-3 | 1e-4 | 1e-5 | 1e-6 |
| --- | --- | --- | --- | --- |
| largest | 2.1e3 (`drum.volume_state`, TX-4, 359.2 s) | 2.1 | 0.023 | 0.011 |
| steps over 1 | 8, 8, 11, 0, 44, 34 | 0, 0, 2, 0, 1, 1 | 0 | 0 |
| `FAILED` | 1 of 6 | 0 of 6 | 0 of 6 | 0 of 5 |

So it is decided by where the horizon falls: at 1e-3 44 of the 123 steps of TX-4 are over. At 1e-4 a step can be over as well (3 of 6 runs), but no `FAILED` was met there (11 runs).
*Repair, tried from outside (`rowtest.py`):* an algebraic row over its tolerance counts as not settled in `RowCorrector._judged`, so the step gets one more update. The drum at 1e-3 is then `VERIFIED` with the same 77 steps, 100 solves and 124 Jacobians, the largest row 0.39; the drum at 1e-4 0.82; TX-4 to 4000 s at 1e-3 0.79. F7's drum at 1e-6 keeps every bit. It then lets the certificate judge the rows at every step (finding 1, item 6).
It moves the rows of runs at rtol of about 1e-4 and more, so it is **needs a decision** (orchestrator): I would take it, before the merge, since after 0.8.0 it moves released results. It adds a sentence to TX-design 2.3; no accepted text says otherwise. Not taken: a wider tolerance at the last row, which would hide a real defect of the size of an error in 1e-3.
Not tried: every case of `tests/tx` with it, and a row whose rounding is near its tolerance (a stiff liquid's volume row).

### 3. Should-fix: `step_too_short` straight after a phase disappears (FINDING TX-WO14-A), reproduced

TX-4 as a document to 2495 s, its own duty and one idle breakpoint. At rtol = 1e-8 with the breakpoint at 2490.7246 s and at 2490.75 s the run ends `time_step_refused(step_too_short)` at 2490.82458 and 2490.82460 s. Without a breakpoint, and with one at 2400, 2480, 2489, 2490.0, 2490.3, 2490.6, 2490.8 and 2490.82 s, it reaches the horizon; so do 3 runs with a breakpoint at 1e-6, 2 at 1e-7 and 1 at 1e-9.
In both the vapour's event is found, the restart row is stored and no first step after it is accepted. The event is located 2.2e-5 s and 1e-5 s before that of the other runs (2490.824606 s), after steps of order 1, so more vapour is left to condense at once in a full vessel. That this is the cause is my reading; it was not tested.
*For a user:* rtol of about 1e-8 and a stop 0.07 to 0.1 s before a disappearance in a vessel that is then full of liquid. The end is typed and the certificate of the rows before it holds, so nothing wrong is given out. **A stated limit for 0.8.0,** with 2490.7246 s as a strict `xfail`; repair after the merge.

### 4. Should-fix: exits without an assertion or a runner

TX-A17 and TX-A16 on TX-8, and the 1.5 times the probe's steps of E-TX-2 on TX-8, have no assertion (question 4). TX-A18's two scripts stand in `generator_checks.yaml` and, by the table, no CI job runs them: an exit that nobody re-runs is met on the day of its measurement only.

### 5. Notes

- `search.py:_stands` asks for a step without `hits`; one with an event that is only recorded also "holds an event" (2.4). At an x that did not move, only a function of time can have that. No case known.
- `_AT_AN_EVENT` (`trajectory_checks.py:46`) is a second list of the ends that an event gives. A code that is added to the loop and not here calls a sound run `FAILED` by `start_steps`. A test that compares the two would hold it.
- The start state is not compared with the scenario's initial condition (a start with 2 % less held is `VERIFIED`; the harness, not a scenario, gave that start, so this is no fault shown through a job).

## The questions

**1. Can a wrong run be `VERIFIED`? Yes:** finding 1. By the integrator as built none was found.

**2. Can a sound run be `FAILED`, or end without cause? Yes,** at a loose rtol: finding 2.

| Item | How likely for a user | Before the merge? |
| --- | --- | --- |
| TX-WO14-A | rare: 2 of 10 breakpoints tried at 1e-8 (of the 5 within 0.25 s of the event 2), none of 6 at other rtol | stated limit; finding 3 |
| TX-WO6A-3 | was met by a stop soon after an appearance; repaired by TX-WO14's opening from the restart | no; the slot itself stays a limit |
| R-1433, a state that stands | only where the refusal comes from the time alone while no column moves (a parameter that no column carries, at zero flow). In 0.8 a time input sets a specification, whose column moves with it. By argument, not by a run | no |
| R-1391, exact step of 0 | no harm seen; it is the solution of the matrix's own system. Read, not run | no |
| `zeros_passed` | no run needs it (288 runs of TX-FIX-A). Harmless; a splitter and a mixer behind a stopped feed are still not run | no; keep |

**3. Does the code do what the text says? Yes, but for the notes.** Compared by reading: slope and history row of a restart, h_0, the least length 2 delta and the relaying of the slope row, the start step's back-extrapolation and which columns keep x_0, the refinement of a held solve, M, T(j), the order rules, the three failures, the raise after k + 1 equal steps, halving before a stop, both limits of "too short", the row test with G_r, X_c := x_c, psi by differences, the interfaces' compensated sum and the restart at 0, gross and its floor, the located event of R7, the bracket of one that is not located. Differences: note 1; and the certificate's words against its checks (finding 1).
Not a difference, but unsaid in the text: the corrector has a row test for the balance rows and none for the algebraic ones (finding 2).

**4. The exits.** I read the assertions of TX-A2, A3, A4, A5, A7, A8, A9, A10, A11, A14 and A17: each asserts the registered quantity at the registered tolerance. A control is seen to fail for A1 (14 mutations), A3 (100 tau_loc later), A4 (variable leading coefficient), A7 (one value per row), A9 (full steps only), A10 (the frozen integral's 655.956 kg is outside), A12 (a changed body), A14 (flux from the interval's start). I found none for A6 and A8. A1, A6, A12, A13 and A18 I took from the table.
**TX-A17 on TX-8: not needed before the merge, needed before 0.8.0.** The value is 2e-3 against 1e-7, and the test is one line in `test_exchange`; the exit says "no case". The same for TX-A16.

## Rulings (question 5)

- **TX-WO8d-1: ADR 0083 needs an amendment,** since an accepted exit names a control that no longer fails; the remark of 2026-12-29 does not change the criterion. Words, for the user's card: "*E-TX-3, last control, in place of 'without the doubling rule the closure at rtol = 1e-4 exceeds 1e-10 near t = 0.005 s':* without the doubling rule the largest closure of the first second at rtol = 1e-4 is at least 10 times that with it (measured 4.2e-11 and 2.1e-12). The rule of D1 stays: the growth is the formula's, and other lengths and orders have less margin than this case." The test then asserts the ratio. It does not hold up the merge; it goes on 0.8.0's card.
- **TX-R10-3: closed.** `StepFormula.past` (`formula.py:61`) is form (e) of design 16.1; the verifier's formula is its own. The log entry still says "STOP, open" and needs its closing line.
- **TX-WO10-1: accepted.** A refuted point refuses the trial whatever the others say, so asking before all are read can only cost an attempt.
- **TX-R9-1: a stated limit, no repair for 0.8.0.** The end is typed (`reinitialisation_failed`), no run met it.
- **"The state stands":** the same amendment gets, added to D2: "A step after the first of a restart that was made of a longer one which the model refused (`domain`, `below_bound`), that holds no event and leaves every column bit for bit as it was, is not accepted: the run ends `time_step_refused(step_too_short)`." D2 now gives that code for one reason only.
- **The layers: PROPOSAL TX-WO16-A accepted,** `std` then `units_v2` directly above `revision_v2`, in a commit of its own on `main` after the merge. The lowest place that reaches 78 is the strictest.

**6. The debt of TX-WO16.** Better structure: `_Vessel._leaving`, `_component_facts`, `_unrecorded`, `Checks.run` with the typed end in place of two flags, the certificate's call with the norm. Lines moved: `write_checkpoint` takes all of `StepSettings` to read two members (`resume.py`), which lowers the count of arguments and widens what it depends on. Acceptable; no change of result seen in the diff.

## Not checked

The kernels and `phase/` but for their callers; `numerics/conditioning.py`; `regroup.py`, `trials.py`, `corrector.py`, `index.py`, `reader.py`, `exchange.py`, `forced_replay.py` and `decisions.py`, which were not read beyond what the questions touch; the released set of R-1391 by a run; a wrong run through a job and through a resume (the faults are at the library, the resumed certificate rests on TX-WO11's tests); a co-simulated run with a planted fault; the test files were not run as a whole; CI. Faults 1 to 8 are of two flowsheets.
Statements checked: about 75 (34 rules of design 2.3 to 2.5, 3 and 16; 16 exits, 11 of them in the test's text; 8 sentences of the certificate and of 15.2; 17 numbers and claims of the log) of about 200 in this half. Undecided: 3 (the cause of finding 3; that no sound run meets R-1433; that `zeros_passed` has no case).
