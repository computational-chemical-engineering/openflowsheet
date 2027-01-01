# X27 review 1: WO1 and WO2 (design lane, `reviewer`)

Brief `docs/briefs/X27-REVIEW1.md`; diff `ce0c6c65d..07c252ce2` on `wp/X27`; authority `docs/design/X27-external-models.md` ("the
note") and ADR 0084. 2027-01-01. Probes ran on a copy of the tree, one core, thread pins; no source or test was changed.

**Verdict: the join of the block is sound. 2 must-fix, 7 should-fix, 5 notes.** Without a unit that brings a block or a tolerance I
found no path that changes. Both must-fix items concern what a later `VERIFIED` rests on; neither touches a released result.

## Must fix

- **M1. `units_v2/types.py:291`, `application/v2_compiled_run.py:1104`: any unit can loosen its own check, without a word in the
  certificate.** `tolerance` has no upper limit and is not tied to `external_process`; the toy of the tests is an ordinary unit.
  Measured: the toy alone with `tolerance` 1.0 mol/s, the state moved along the row's own null space, graded by `certify`:
  `VERIFIED`, 0 limitations, flows 34 % wrong. At the kind's tolerance the same state is `FAILED`. Repair, both parts: (a) the
  compiler refuses a tolerance above the kind's from a unit whose manifest's class is not `external_process`; (b) the certificate has
  a limitation for each unit with a row above its kind's tolerance, with both numbers. Before a release holds WO2.
- **M2. `registry/external.py:95` (`read_description`): the model's own code may be missing from `files`.** Accepted today:
  `command: ["{python}", "model.py"]` with `files: ["fit.json"]`, and a `command` that names a file that does not exist. An edit of
  `model.py` then moves no digest, so `model_version` stays, and question 2 rests on that digest. Repair: refuse an argument of
  `command` that is a file of the package and is not in `files` (a code of its own), and one that looks like a package path and is
  absent. The kit (WO7) should say that modules which the command imports cannot be seen this way.

## Should fix

- **S1. The kind's tolerance is not 3.1e-8 mol/s on this route.** `F6-compiled-v1`, the public default, has 1e-9 mol/s, 1e-9 K and
  1e-6 Pa (`orchestrator/compiled_policy.py:37`). The log says "with the kind's tolerance (3.1e-8 mol/s)": the run was at 1e-9 (it
  fails at 3.1e-8 too, run here). The note (I3, 5.3) takes 3.1e-8, 1e-6 and 1e-2 from `verify/kind_tolerance.py`, and the prototype
  measured with those. The code follows the formula with the policy's numbers, so in the product a model row weighs 31 (flow), 1000
  (T) and 10000 (P) times less than in the prototype's runs. Correct the log and the note; keep the floors. G2 and G3 in the product
  are then the evidence for the scales, the prototype's tables are not.
- **S2. `schemas/external-unit.schema.json` (`conserves.reactions`): a reaction that creates mass is accepted.** `CO -> H2` with both
  formulas given is one of WO1's *valid* fixtures. The projection and the certificate would then close balances that allow it. A
  revision's own reaction set is refused `stoichiometry_not_mass_conserving`; use the same rule here when the formulas are known. For
  that the formula must be read: `"not a formula"` and `"Xx2"` are accepted now.
- **S3. The descriptor does not name the constant sets or any default** (`external.py:308`), so a revision has no place to choose
  one. See ruling 4a.
- **S4. `external-calls.schema.json:63`: three bare numbers.** See ruling 4b. The record also has no member for the pass-through of
  5.2 step 3 ("The record notes it").
- **S5. `external-unit.schema.json:180`: a component name must start with a letter,** so `1-butene` is refused, although the note
  does not ask for that and a revision's ids may start with a digit. Exclude only `.`, `/`, `@` and white space. `duty_input: false` in mode
  `temperature` (`:170`) is refused too; test the value, not the presence. The log says only "no dot and no `@`".
- **S6. The code for a faulty block:** ruling 5.
- **S7. Tests:** 11 of 16 mutants survive, ruling 6.

## Rulings on the six questions

1. **One function at one state: yes.** Rows and Jacobian read one callback at one x. The fresh compile calls `contribute` again and
   evaluates the block again. Replay with rerun gives `MATCH`, also with noise. **The sign rule is right:** port variable = sigma times
   the connection's, so the input and the derivative's column take sigma. The branch tests it on one block object only. I ran it in a
   whole flowsheet: two `std.heater`, patched so that a block reads the duty, joined both ways (sigma -1 on either end), against the plain
   units: same state, same Jacobian (entries -1 and +1), `VERIFIED`. Add that test.
   *For WO5 and WO6:* the verifier's compile asks the **same unit object** as the solver (`evidence_at` closes over `topology`;
   3 `contribute` calls on 1 object). With `ExternalUnit.calls` on that object, the verifier would get the solver's cached answer
   and not a fresh child's. `fresh_compile` and `pinned_compile` need units with their own `calls`, and a test that counts children.
2. **Yes, it is enough, with conditions.** A row's equation has the same standing: only the unit's digest covers it. Measured: with the
   tolerance changed from 1e-5 to 1e-4, or the answer times 1.01, `model_version` and `constants_sha256` stay; the replay says
   `MISMATCH` (the certificate's checks differ). No new member in the structure document. WO5 must test that each of these moves
   `model_version` or `constants_sha256`:
   (a) one byte of the description and of each listed file (M2 first);
   (b) one byte of the core's `external_unit.py` and `external_block.py`. The descriptor's modules are the package's files only, and
   the compiler's set is the import closure of `units_v2/compile.py`, so today nothing would cover the projection or the formula of tau;
   (c) each setting. WO1 declares it `structural`; the configuration digest drops its value, and `std.declaration` writes
   `structural_parameters={}`, so the unit must fill that member;
   (d) the constant set. And (e): tau and the block's inputs are functions of (a) to (d) and the policy alone: two compiles are equal.
3. **Yes, it can (M1).** The verifier's number is the solver's: both read one dict, and a mutant that gives the verifier the kind's is
   caught. It is not checked against the fresh compile's own `RowSpecV2.tolerance`; one comparison would do that. Two readers that the
   F6 table does not name also take a row's own number: `v2_run_report.py:149` and the work-sign check, `v2_certificate.py:2103`.
4. R6 is exactly right: the added rule for optional ports is the same as R6 for every set of connected ports. R3, R4 and R7 are held as
   members; R1, R2 and R5 are not the loader's. Gaps: M2, S2, S5.
   **(a) Two or more sets without a default: the loader accepts them.** The descriptor then declares a choice parameter
   (`constants`, `domain.values` = the ids), a form that exists (`v2_instances._choice`). Admission already refuses a missing or an
   unknown choice (`parameter_missing`, `parameter_quantity_invalid`; read), and the configuration digest keeps the string. With one set
   the parameter is there too, so the choice is always visible. No new code, and no rule left for WO5.
   **(b) One entry per test, not one per row, but not a bare number.** Each of `defect`, `correction` and `left_open` becomes
   `{at, value, limit}` of the row or component with the largest value/limit, or `null`. u and y are recorded, so all rows can be
   formed again. The largest |q|/F alone misleads: for an exact splitter with an inert at 2e-13 of the flow it is 0.82, allowed by
   step 0's allowance, and it hides every real correction (run with `fix2.py`).
5. **A code of its own: `unit_block_invalid(<block>, <reason>, <input>)`.** `construct_unavailable` tells the reader to wait for
   "foundation X27", which is false for a fault in a plugin's code. Give the same code to `block_inputs` that do not name the blocks:
   that is a `ValueError` now, and the public solve answers `internal_error`, "the job runner raised ValueError". Keep
   `construct_unavailable(unit_block:<block>, X26)` for a run in time; there it is true.
6. **Mutants that survive** (16 made, each run against the file of `tests/x27` that covers it; each survivor needs one test):
   - `_apply_rows` gives every other row its kind's scale again when a form opens. The log's "works" for that reader is by reading only.
   - The line of `admit` that calls `_external_refusals` removed. Run here with a registered external unit: with the line
     `construct_unavailable(external_unit, X27-WO5)`, without it no refusal at all. The test calls the private function.
   - A block with the name of a state point of its unit.
   - Loader: an empty `call_range` of a parameter; an optional outlet with a given pressure; a link that leads out of the package; the
     inputs of a given outlet pressure and of a returned inlet pressure; `structural` of a setting; `analytic` for `exact`; the
     limitation of `mass`.
   Caught: the sign in the derivative, the reconnection, an input that is a block's output, the verifier's tolerance, `optional`.

## Notes

- N1. A required port without a connection: `validate` reports no refusal and `solve` ends `internal_error` (`KeyError`), run with the
  toy. This is older than X27, but `presence: required` means nothing until WO5 refuses it.
- N2. A block's exception other than `DomainError` leaves `values` as CasADi's own text (`casadi_backend.py`, `eval` and
  `_failure_message`; read). WO4's `external_timeout` and `external_crashed` need a typed way out.
- N3. `ExternalDescription.sha256` is LF-normalised. WO4's `hello` must use the same rule, or a CRLF checkout ends the run
  `external_environment_changed`. The docstring's "moves with one byte" has the same exception.
- N4. Accepted, and worth a refusal in the kit: a default outside `call_range`; a `data` range that does not meet `call`; one quantity
  with two ranges; a parameter limited both in `ranges` and in itself (the note allows both and does not say which holds: take both).
- N5. WO1's list of readers of `trigger` misses `application/v2_fresh_compile.py:36`; it only passes the trigger on.

## What was checked

About 85 of about 125 statements in the log and in the changed docstrings: some 35 by a run, 50 by reading the code they name. Wrong:
S1's number. Incomplete: S5's rule for names, the two reader lists (ruling 3, N5), N3's docstring. Confirmed by a run: the four digests
of the compiler, all flow errors and iteration counts under "Measured", CasADi's names, 94 tests of `tests/x27`, the pin test.
Not decided: the totals of the wide run, F0's counts, the code health numbers and PERF-2's controls (not run again). Not examined:
the texts of the message pages, templates with a block (the log says so itself), other platforms, CI.
