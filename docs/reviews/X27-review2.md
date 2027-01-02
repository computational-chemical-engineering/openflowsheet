# X27 review 2: WO3 (the projection block) and WO4 (the session), with the rulings for WO5

Reviewer, 2027-01-02, at commit `4dd16431b`. Brief: `docs/briefs/X27-REVIEW2.md`. No code was changed. "Run" = run here; "read" = the code named.

## Verdict

**WO3 is sound.** The code is what DC3 says: the right-hand side from the differences n - F, w = 1 only where q <= -F, the same w in step 2, and
the allowance sum |A_ec q_c| in "Left open" (`external_block.py:197-218`, `257`, `317`, `329`; read; its tests pass).
**WO4 is sound after one must-fix (M1):** a failure of the session that is not an `ExternalFault` becomes a refused trial. The rest of the
process design holds: no shell, no path from an answer, each text of the child escaped and cut, the first fault stays, and the clock never steers.
The unchanged tree passes 257 tests of the seven files (run).

## Must fix

**M1. A crash can still become a refused trial** (`session.py:235-249`, `:342`, `:243`). Only an `ExternalFault` passes the backend. Any other
exception of the session is CasADi's "error", and `V2Problem._declared_residual` makes that a `DomainError`. Run: a model empties its working
directory (its `TMPDIR`) and ends with code 3. `_last_words` raises `FileNotFoundError`, `residual` gives status `error`, `fault` stays `None`, and
each later question raises `RuntimeError("the session ... has ended")`, a refused trial again. Without the deletion: `external_crashed`.
*Correction:* in `__call__`, `except ExternalFault: raise`, then `except Exception as error`: `_fail("external_crashed", ...)`. `_last_words` gives ""
on an `OSError`. A question to an ended session (after `close` or an interrupt) is a fault as well, no `RuntimeError`. One test for each.

## Should fix

- **S1. Ctrl-C while a model computes is swallowed** (the two `except BlockFailedError as failure` of `casadi_backend.py`). `KeyboardInterrupt` leaves the callback as CasADi's text. Run,
  with the toy in the recycle: outcome `LINE_SEARCH_FAILED`, certificate `FAILED`, where `jobs/executor.py:164` intends `cancelled`. It is older than WO4, but
  a call of 60 s makes it ordinary. *Correction:* both callbacks keep a `KeyboardInterrupt` as they keep a `BlockFailedError`, and `_evaluated` raises it. Moves the compiler's pin.
- **S2. The solver's answer can reach the verifier through the directory** (`session.py:177`, `exist_ok=True`). Run: two sessions with one directory; the
  second model read the file that the first had written. *Correction:* the session makes its directory and refuses one that exists and is not empty.
- **S3. The error output has no limit.** Run: 2.6 GB in a call of 1 s; the default limit is 60 s. *Correction:* compare the size of `child.stderr` with a
  limit (64 MB) at each poll and after each answer; beyond it `external_answer_invalid(<unit>, stderr_size)`.
- **S4. Numbers of numpy end the run** (`ofs_unit.py:261`, `:311`). Run: a report `np.int64(1)`, a `np.float32` or an array of one number gives
  `external_crashed`, "Object of type int64 is not JSON serializable". *Correction:* `checked` returns `float(value)` for each.
- **S5. A program that the model starts inherits the message channel** (POSIX). Run: `subprocess.run` of a program that reads its standard input waits for ever:
  `external_timeout`. `windows_child.py` moves descriptor 0 away; the template does so for the output only. *Correction:* `private_input()` beside
  `private_output()`: duplicate 0, put the null device in its place, read the duplicate.
- **S6. The template's text**, question 4 below: one sentence is wrong, and six things must be guessed.
- **S7. Seven mutants survive**, question 5. `error_exit_leaves_child` is the important one.
- **S8. A refused derivative is read as a matrix of zeros** (`v2_certificate.py:841`, `1036`; WO5). Nobody looks at `jac.status`. Run: residual fine, fresh Jacobian
  refused: regularity `RANK_DEFICIENT`, a false statement (the status is `UNVERIFIED`). With differences an external unit can do this. Repair in ruling (a).

## Notes

- N1. The y of `linearize` is not compared with that of `calculate` (run: 50 % off, accepted). It costs iterations, no wrong flow. For the kit (WO7).
- N2. `null` for the derivative of the T of an outlet that flows becomes 0 without a word (`external_block.py:882-884`; run). It should be `j_not_finite` there.
- N3. A second Ctrl-C within `_end` can leave a child that ignores TERM: `_ended` is set before the kill chain (read).
- N4. The reason in X27-WO4-7 is wrong: a misspelt `J` does not pass, `_matrix` faults "without J" (`unit_messages.py:205`). Only `reports` would pass.
- N5. A T or P of 0 or less is accepted by the block (run: -50 K); only the flowsheet's own points refuse it.

## Questions 1 and 2

**Hang, child left.** Every wait has a limit: the start, a call, `close` (2 s), TERM to KILL (2 s). One theoretical hang: a request above the pipe's 64 kB (some 3000
inputs) to a model that does not read, while a process of its own holds the pipe. **Left behind:** only a process that the model started, on POSIX (run; ruling (d)).
**The clock.** An answer up to 0.2 s (`POLL_S`) late may be accepted, and one just in time may be missed. Either the run goes on with the same number or it ends; no third path
exists, since the fault stays and the child is gone. A late answer cannot meet a later question: the numbers differ, and there is none.
**Cache.** No: the answers live in the `ExternalCalls` and the `ExternalBlock` objects, and no module keeps any (searched: module-level state and `lru_cache` in
`adapters/external/` and `external_block.py`). The file system is the only way: S2, or a model that writes in its own package, which nothing prevents.

## Question 3: rulings

**(a) `BlockFailedError` in the route.** 1. `coded` moves up to `BlockFailedError`. The route opens the solver's sessions after `compile_v2` and before `_start`; `ExternalCalls` gets its
model then. A fault there is a refusal without a bundle: `V2RunRefusedError((failed.coded,))`. 2. One `try` holds `_start`, `_solved_from` **and** `repropagated` (today outside it).
`except BlockFailedError as failed`: `EVALUATION_ERROR`, message `str(failed)`. x is the start vector, or the start's state so far as `_StartFailedError` has it, without attempts; if a later start failed, x,
attempts and counters of the first result. 3. `notices` gets `failed.coded`, since no artifact holds the message. 4. The certificate is made, without a second child: the verifier's model raises the same fault.
`_Verifier` catches it at `v2_certificate.py:819` (the existing `residual.all` unsupported, reason `fresh residual: external_timeout(R1)`), at 841 (rows kept, `_unscreened("fresh_jacobian_unavailable")`, also for a
`jac.status` other than `ok`) and at 1115 (`None`). If only the verifier's child fails: outcome `CONVERGED`, status `UNVERIFIED`, `false_success` false. 5. Test, a recycle: exit and hang at call 1, at call 4,
in a Jacobian, in the second start, in the verifier: outcome, code in `notices`, bundle written, status never `VERIFIED`, no child left, and one child in all when the solver's failed.

**(b) Unknown members: a fault, as built.** The version is settled in `hello`: a model for a later protocol reads the host's `protocol` and sends the members of that version only. Ignoring
would hide a misspelt `reports`, and a later member that changes the meaning of y. *One change:* `hello` itself must be readable across versions. `read_hello` takes `protocol` first; if it
differs, `external_environment_changed` with both names, whatever else is there; only then the closed members. Today a later `hello` with one member more gives `external_answer_invalid(R1, members)` (run).
Test: protocol `ofs-unit-v2` with a member `features`. The specification says: "Answer in the protocol that `hello` names, or give your own name and expect the end."

**(c) The verifier's calls do not count in the run's budget.** They get a `CallBudget()` of their own, of the same size, made by the route. Otherwise a solve that converged at call 1999 would have no certificate, for a
reason that says nothing about the solution. Their number is bounded without it: per unit one value, one `linearize`, at most two per input. The route passes one budget explicitly to all
sessions of the solver: a `SessionLimits()` of its own gives each session 2000. Test: the run's budget is used up exactly at convergence, and the certificate is `VERIFIED`.

**(d) Accept at the host and say so; the template ends what it starts.** A group of its own for the child would end its helpers at a time limit, but takes both out of the worker's forced kill (R-221, `worker.py:13`): a
child that does not read its input then outlives the worker. Accepting has the risk that a hung helper computes on after `external_timeout` (run: alive after the session's end). So: no change in `child_process.py`; one
sentence in `session.py` and in the specification; and `ofs_unit.run(command, **options)`: `Popen` with the null device as input, kept in a list; while it waits, a handler of SIGTERM kills it and exits; `read_messages` kills
it before `os._exit`. What stays: a model that is killed (-9), crashes, or starts programs without `run`. Test (POSIX): a helper that sleeps, limit 2 s; gone within 1 s after the fault, and after the host is killed.

## Question 4: the template, as someone who knows only Python

README and digest are right: the lines pasted from it give its answers, character for character (run). **Wrong:** step 3, "a dictionary of outputs goes out". `calculate` returns two values; with y alone each
call is `failed`, "too many values to unpack" (run). I would have to guess:
1. **How it will be run.** `python model.py` works by hand, but the program starts it isolated: no `PYTHONPATH`, no packages of `pip install --user`, `PATH=/usr/bin:/bin`, a new `HOME`, one thread
   (run). Packages must be in the registered interpreter; a program of one's own needs its full path.
2. **Names.** Ports, parameters and reports are lower case letters, digits and `_`; a component has no `.`, `/`, `@` or space. Not said.
3. **`quantity_kind`.** No list is given. The loader knows 39, and **no length, area or mass** (run), so a tube length or a catalyst mass has no kind. *Needs a decision:* I would add the three.
4. `OutOfRange`, `NotConverged` and `BadSetting`: that they come from `ofs_unit`, and that `opened` has more than `settings`. The docstring says it, of a file that the reader is told to leave alone.
5. The form of `linearize` (`slopes[input][output]`), `"all"` for its inputs, `null` for `feed.T` of a stream without flow.
6. Members without a word: `duty_input` with the input `Q`, `nominal.typical`, `constant_sets`, `data_range`, `default: null`, `{"reactions": ...}` and `mass`; and that a stream has no phase: flows are totals.

## Question 5: sixteen mutants, seven survive

Each in a copy of the tree, against six files (203 tests, `test_external_newton.py` left out).
| Survives | What no test holds |
| --- | --- |
| `__exit__` with an error does not end the child (`session.py:320`) | an exception of the route within `with` leaves a child |
| `hello` and `open` each get the whole start limit (`:228`) | X27-WO4-5, "together" |
| `constants` sent as `null`; `molar_masses` sent empty (`unit_messages.py:68`, `:70`), two mutants | the model computes with another set, or none |
| `--name=value` is not made absolute (`unit_program.py:79`) | a model finds no data file |
| `environment_root` is not used (`session.py:202`) | each run compiles Numba code again |
| the typical duty ignores Q (`external_block.py:852`) | a step that is too small at a large duty |

Caught: no refusal of a port without flow; the `call` range of an outlet; `data` ranges of the inlets only; T of an inlet at rest; an undefined derivative kept; J `null` as zeros; `problems`
with `ok`; a fault that leaves the child; a typical T outside the range.

## Question 6: what WO5 must know beyond the note

1. **The start has no place for it.** `_STARTS` is looked up by model id, and each external model has its own; `_unit_code_start` takes one outlet and copies the inlets' amounts. Dispatch on the class
   `external_process`, through `_own_start`: a refusal inside `initialize` (`v2_compiled_run.py:1711`) is not wrapped and ends the run without a bundle.
2. **The opening rule belongs in `_solved_from`,** after `reactivate` and before `solve`, so that the second and third start get it. Those compile again: one `ExternalCalls` per unit for all of them.
3. **A feed that starts to flow with the label T = 0** is asked at 0 K and refused (run: "b.T = 0 is outside the call range"). Only the differences replace the label. Reactivation must set T_in
   before the first evaluation; G5's "feed back to 1" must hold this.
4. **The block takes only what it is given.** `data_range` of a movable parameter must be added to `data` (only `call_range` is taken from `Movable`). Ranges of a setting are for validation, before a child starts.
   The unit's names in u, y and the messages are the model's: `component_map` must turn them back in each message.
5. **Opening a bundle compiles and evaluates again** (WO2's log: stream table, rerun). Without recorded calls `contribute` raises, or a child starts, against I5. Until WO6: a typed refusal.
6. **The verifier's session** starts after the solve, in a directory of its own, and has the purpose `verifier` in the record, which `Purpose` does not know.
7. `data_left`, `refused_ranges` and `replaced_columns` belong to one block object: the route adds them up over the starts.

## What was checked

About 95 of about 160 statements (the log's sections WO3, DC3 and WO4, the docstrings of the changed modules, the template's README): some 40 by a run, 55 by reading the code they name. Wrong:
"every fault ... is an `ExternalFault`, no refused trial" and "private to the session" (`session.py`), N4's reason, the README's step 3. Measured again: G8, median 0.101 ms, 95 % 0.136 ms.
**Not decided:** the numbers of G4, G19 and G20 (their tests pass; the numbers were not read), the log's 62 mutants, F0, code health, the pins' controls. **Not examined:** the projection's algebra (by the brief), Windows
and macOS, CI, the shift reactor's equations, the message pages beyond their text, a long `open`, memory.
