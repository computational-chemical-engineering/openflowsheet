# X27 build decisions (append-only)

Design: `docs/design/X27-external-models.md` (e54be1d9f). ADR 0084, Accepted 2027-01-01.

- 2027-01-01 16:37Z **Defaults of U1 to U5 taken with the card `ofs-x27-external-models` A:** U1 `VERIFIED` with the limitation `external_model` in words; U2 `external add`, command line only; U3 WO1 to WO9 in one release, WO10 in it if it does not delay it, WO11 after; U4 adapters as packages in this repository; U5 a public pymrm reactor and a small model in plain Python.
- 2027-01-01 16:37Z **Addition by the orchestrator:** the card says that a flowsheet with both an external model and a flash is not tested. WO5's acceptance gets that case: an external reactor, a `std.flash` and a recycle with purge, by a registered reference. The register entry of this ADR waits for the merge of wp/POST080-BUILD (R-1466, R-1467 there; R-1468 is for ADR 0057 Amendment 4).

## WO1 (schemas, descriptor, manifest constructs, codes)

Each choice takes the reading that refuses more, where there is one; each can be changed in the commit named in the report.

- 2027-01-01 **Codes the note does not name**, for what a schema cannot say: `external_description_invalid`, `external_file_missing`, `external_path_outside_package`, `external_name_unknown`, `external_name_repeated`, `external_mass_conservation`, `external_formula_missing` (`elements` with a component without formula), `external_range_empty` (`min` above `max`), `external_nominal_missing`, `external_stream_unsupported` (named by the format check FIT).
- 2027-01-01 **R6 holds for every set of connected ports:** an optional outlet must return its pressure and an optional inlet must take one.
- 2027-01-01 **Shapes the note leaves open:** `nominal: {n_total: {<port>: x}, typical: {<input>: x}}`, `n_total` required for each material port; inputs are `<port>.n.<component>`, `.T`, `.P` (only where the pressure is given), `Q` and movable parameter names; a ratio's two flows are of one port; a reaction is `{<component>: nu}`, two entries or more; a range needs `min` and `max`; component names have no dot and no `@`; `files` is relative to the description's directory; digests are LF-normalised (ADR 0060 D3); a manifest trigger of several ports is `{ports: [...]}`.
- 2027-01-01 **Descriptor:** status `declared`, no factory, no rows, forms or internal variables (WO5); `semantic_roles: [other]` (the description has no role member); `approximate` and `none` derivatives are declared `finite_difference`; a parameter that does not move is `structural`. The file digests enter the identity through `self_sha256` over `implementation.modules`; `descriptor_sha256` sees the file names only.
- 2027-01-01 **Compiler:** `binding.admit` refuses `construct_unavailable(external_unit | optional_port | trigger_of_ports, X27-WO5)`.
- 2027-01-01 **Format check FIT, three sentences:** in the schema's descriptions. `external_stream_unsupported` is in `binding.external_stream_refusals`, on the compiler's admission (a description holds no stream). The admission has no component records, so its `mol` test acts only when WO5 passes the amount bases.
- 2027-01-01 **Readers of `multiplicity`:** changed: `units_v2/binding._single_ports` (`optional` takes one connection) and `_external_constructs`. Looked at, unchanged: `application/revision_binding` and `thermal_binding` (`== 1` on v1 signature ports, no v2 manifest), `application/inspection_service`, `application/replacement`, `models/__init__` (v1), `application/v2_instances._count_broken` (reactions), `units_v2/binding._facts` (does not read it).
- 2027-01-01 **Readers of `trigger`:** `std/{flash,decanter}` read `f["trigger"]["port"]` of their own manifests; `std/*` others declare their forms; `units_v2/compile._label_target`, `units_v2/forms.trigger_dormant` (raises for an unknown kind), `verify/v2_certificate._selected` (raises) and `verify/zero_flow` read the typed tuple or their own entries, which no `ports` trigger reaches while admission refuses it. `units_v2/manifest` checks no trigger port.
- 2027-01-01 **Open, not decided here:** "two or more constant sets without a default" (work order) cannot be a loader rule: section 4.1 has no `default` member and R8 forbids a silent default. A `default` member is refused (closed object); the rule that an instance names a set when there are two or more is WO5's.
- 2027-01-01 **Open:** section 9 says "the three numbers of 5.2" per call; the record holds one number each (`defect`, `correction`, `left_open`), not per row or component.
- 2027-01-01 **Record member `sha256`, not `description_sha256`,** in the unit line of `external-calls.schema.json`: every `sha256` name of a schema must be classified by the registered numerical policy (ADR 0025), `sha256` already is (exact), and a new name would change that policy.
- 2027-01-01 **X27-WO1-PIN:** `compiler_sha256` 70343f4a to d76c30c6 (`tests/f6/test_structure_v2.py`), its own commit: `units_v2/{binding,types}.py` are compiler modules; no computed bit moves (F0).
- 2027-01-01 **WO1 gates:** `tests/x27` 68 passed; the touched selection and the pin holders pass (three pins and two fixtures re-taken, as above and the catalogue digest of `message_entry`); F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); MSG check PASS; ruff and mypy clean; `codehealth diff` PASS, debt 3.00 to 3.00. The full suite was not run.

## X27-WO2: a unit's own block in the compiler, and a tolerance per row (2027-01-01)

Code: `units_v2/unit_blocks.py` (ids, names, joining, refusals, the sign of a connected port), `units_v2/compile.py` (`compile_units`), `units_v2/types.py` (`ContributionV2.block_inputs`, `RowSpecV2.tolerance`), `units_v2/energy.py` (`connected`), `units_v2/points.py` (`PointOutputs`), `application/v2_compiled_run.py` (`V2Problem._own_tolerances`, `_apply_rows`), `application/v2_dynamic.py` (`_compiled`), `compile/casadi_backend.py` (`_function_name`). Tests: `tests/x27/`.

**F6: every reader of blocks, block inputs, rows, row tolerance and row scale, when a unit brings a block or a tolerance.** Searched: `blocks`, `block_inputs`, `RowSpecV2`, `.rows[`, `row_tolerance`, `row_nominal`, `scaling.row`, `kind_tolerance`, `compile_units(`, `compile_problem(`, `compile_parametric_twin(` in `src/`.

| Reader | What it does |
| --- | --- |
| `compile/spec.py` (`_check_block_wiring`), `compile/reference.py`, `compile/casadi_backend.py` (problem and twin) | works. CasADi takes no `#` or `/` in a callback's name: an id it does not take gets the nearest valid name; no id is read from it, and a valid id is its own name as before |
| `numerics/newton.py`, `phase/contract.py` | works, unchanged: they read `row_tolerance` and `scaling` of the problem |
| `V2Problem` (`v2_compiled_run.py`), zero-flow label rows and saturated controller rows (`_apply_rows`) | works: a replaced row takes its own tolerance and scale away with it, the row in its place has its kind's |
| Second and third start (`v2_repropagation.py`), pinned compile of a signal's sink (`v2_fresh_compile.py`) | works: they compile again, so `contribute` gives the block again. A value that a unit hands to its block outside the variables is not moved by a pin or a signal: this is why the design makes each movable parameter a variable |
| Certificate (`verify/v2_certificate.py`, `v2_sink.py`, `v2_signal.py`) | works: tolerance from `declared_tolerance` (the row's own), reference and rank screen from `declared_nominal` (the kind's); the fresh compile calls the block again |
| Replay with rerun (`revision_replay.py`), stream table from a bundle (`v2_reopen.py`, `stream_table_v2.py`) | works: they compile again and call the unit's block (tested: `MATCH`). Replay without the model is WO6 |
| Templates (`units_v2/templates.py`) | works: flattened before the compile; the block's id holds the instance's path. Read, not run with a block |
| Energy connections (`units_v2/energy.py`) | works: a block that reads a connected port's variable is fed the connection's, with its sign |
| Dynamic route (`v2_dynamic.py`), with `dynamic/operators.py`, `row_corrector.py`, `run_state.py`, `verify/trajectory_state.py` | refuses: `construct_unavailable(unit_block:<block>, X26)`, `construct_unavailable(row_tolerance:<row>, X26)`. Before this, `operators.py` would have given a differential row its kind's tolerance without a word |
| Optimiser (`studies/nlp/`), structure inspection, `application/trust_region_parent.py` | refuse every compiled version 2 revision by its route (`REVISION_UNBOUND`, a not-run reason, `not_revision_eo`), block or not |
| `studies/nlp/phase.py`, `studies/trust_region/{basis,projection,projection_checks}.py`, `studies/sensitivity.py`, `graph/trace.py`, `assessment/`, `orchestrator/` | not reached: version 1 problems only |
| The run report (`v2_run_report.py`, `resolution_notices`), `rate_beyond_resolution` (added in X27-FIX3) | works: it compares a reverse flow with the row's own tolerance |
| The work-sign check (`v2_certificate.py`, `work_sign`) (added in X27-FIX3) | works: it judges the sign of W at the tolerance of the unit's own row `mch_work`, which only an external unit can raise now |
| `application/v2_fresh_compile.py` (N5, added in X27-FIX3) | passes a form's trigger on; reads nothing of it |
| `units_v2/adapter_v1.py` | refuses a version 1 unit with property blocks, as before (`ValueError`) |

**Choices** (each reversible):
- **X27-WO2-1, the id.** `<instance>#<name>`, `ext` for the external unit; a unit may bring more than one. An instance id holds no `#`, so the id meets no other unit's and none of `statepoints<k>`. A name that is also a state point's of the unit is refused, since both are read by that name.
- **X27-WO2-2, the codes.** No new code: `construct_unavailable(unit_block:<block>:<reason>, X27)`, reasons `id_foreign`, `id_repeated`, `input_repeated:<id>`, `input_of_block:<id>`, `input_unknown:<id>`. These are faults of a unit's code, so a code of their own would say it better: `unit_block_invalid(<block>, <reason>, <input>)`, for the owner of the catalogue. `block_inputs` that does not name exactly the unit's blocks is a `ValueError`, as the other mismatches of a contribution.
- **X27-WO2-3, the sign of a connected duty.** Section 5.5 does not name it. With sigma = -1 the block is wrapped: its input is negated and its derivative's column too. Without it the block would read the wrong sign.
- **X27-WO2-4, the identity.** A row's tolerance and a block are in no identity document (as the raw reads): `model_version` covers them only through the unit's declaration. An external unit must therefore have ε, and all that decides its tolerances, in its description's digest. For WO5 and the design review.
- **X27-WO2-5, a run in time** refuses both, in the steady units of such a flowsheet too (ADR 0083 D8 stays as it is).
- **X27-WO2-PIN.** `COMPILER_SHA256_PIN` (`tests/f6/test_structure_v2.py`) 70343f4a -> 9e2ddf9f: the compiler's modules changed and `units_v2/unit_blocks.py` joins them. PERF-2's certificates of F1 (481d31d7) and F5D (2a21bfcf) follow (`tests/test_perf2_reconstruct.py`, `X27_WO2_MOVED`): with 70343f4a forced in this code all four samples keep the old pins, and the x digests are equal either way. No computed bit moves.

**Measured** (feed 1 mol/s, 90 % of the second outlet back; the expected flows from a scalar equation in the test): largest relative error of a flow 3.3e-16 alone, 2.9e-14 in the recycle, 2.8e-14 and 1.1e-15 for two units in the orders A B and B A; 1, 4, 4 and 5 Jacobians. Block with a noise of 1e-6: with the kind's tolerance (1e-9 mol/s in `F6-compiled-v1`, the run's policy; corrected in X27-FIX3, this line said 3.1e-8) `LINE_SEARCH_FAILED` after 9 Jacobians and 45 residuals; with 1e-5 mol/s `CONVERGED` and `VERIFIED` in 4 and 5, flows within 5.5e-7.

**Gates** (run x27w2b at 6b0de1917, 422 test files): `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`, 0 rows moved (G1). Tests: 9427 passed, 1 failed, 42 skipped, 48 deselected, 7 xfailed. The one failure was PERF-2's certificate pin above; its file passes after the re-take. `ruff` and `mypy` clean; `codehealth diff` against `wp/X27`: PASS, debt 67.20 -> 66.60. The NLP solver is not installed in this environment, so the optimiser's tests marked `nlp` were deselected (the repository's default) and did not run.

## X27-MRG-PIN: the merge of X27-WO2 into X27 (2027-01-01)

`compiler_sha256` fd2eb9eb (from d76c30c6 in WO1 and 9e2ddf9f in WO2); the certificate digests of F1 and F5D in PERF-2 follow. Control: with 9e2ddf9f forced, all four samples have WO2's digests again and the same `x_sha256`, so only the label moved.

## X27-FIX3: the repairs of review 1 (2027-01-01)

Input: `docs/reviews/X27-review1.md`, brief `docs/briefs/X27-FIX3.md`. One commit per item, each reversible alone.

- **M1.** `application/v2_row_tolerance.py`: the route refuses `row_tolerance_unsupported(<row>, <tolerance>, <kind's>)` where it has the policy, in `V2Problem`, since `compile_units` knows none; the class is read from the registered manifest, not from the unit's object. `verify/v2_row_tolerance.py`: the limitation `row_tolerance_raised {unit, quantity, tolerance, kind_tolerance}`, one per unit and kind of quantity with the largest tolerance, since one pair of numbers cannot speak for flows, T and P. With the floors of 5.3 every external unit will have it. The status stays `VERIFIED`, as the note's U1 has it for an external model.
- **Ruling 3.** A handed tolerance that is not the fresh compile's fails the row's check, `row_tolerance_differs`. The evidence has one new member, `kind_tolerance`. Without such a unit no check and no limitation is added.
- **M2.** `external_command_file_unlisted(<path>)`; an absent one is `external_file_missing`, one above the package `external_path_outside_package`. "Looks like a path": `./`, `../`, a suffix that starts with a letter, or a program with a `/`. Also seen: an option's value after `=`, the file of `-m <module>`, the `__main__.py` of a directory. Accepted: a program by an absolute path or by its bare name (the environment's), a module after `-m` that is not in the package, a URL. Not seen: what the program imports, and the files of a directory it is given.
- **S2. DECISION: which rule is "a revision's own"?** -> the exact element balance of `records/reactions.py` (ADR 0061 D7), code `reaction_element_imbalance`. Alternative: `stoichiometry_not_mass_conserving`, which the review names; it is version 1's, compares molar masses at 1e-9, and the repository has no table of atomic weights to form them from a formula. The balance of elements refuses more and implies the balance of mass. Because it is exact, a reaction with thirds is written with whole numbers. Formulas are read by `records.validate.formula_counts` (no brackets, no charge): `external_formula_invalid`. A reaction with a component without a formula is not judged. Reversible by: one commit.
- **S3, ruling 4a.** The choice parameter `constants`, for one set too. A parameter of that name beside `constant_sets` is `external_name_repeated`. A parameter's `default` stays in the description only: a manifest has no place for one and admission asks every instance for every parameter.
- **S4, ruling 4b.** `{at, value, limit}` or `null`; `passed_through: [{component, outlet}]`; without an answer all three are `null` and the list is empty.
- **S5.** A name is refused only for `.`, `/`, `@` and white space; `duty_input: false` passes in both modes.
- **S6, ruling 5.** `unit_block_invalid(<block>, <reason>, <input>)`; new reasons `inputs_missing` and `inputs_without_block`. It replaces the code of X27-WO2-2.
- **S7, ruling 6.** One test per surviving mutant; the table below. Ruling 1: two joined `std.heater` that read their duty through a block, each way round, against the plain units: equal state and Jacobian bit for bit, -1 and +1, `VERIFIED`.
- **Toys.** `x.toy_external` is `x.toy_sieve` with the class `external_process`; the tests that raise a tolerance use it, with admission's refusal (X27-WO5) patched out. WO5 removes the patch.
- N1, N2, N4 and the conditions of rulings 1 and 2 are acceptance lines in the note, section 13; not built.
- **Found by the pin's control and repaired:** the first form of ruling 3's comparison (5d028151d) copied the list of check (1) before `_regularity` adds the declared specifications to it, so every version 2 certificate lost its `specification.*` rows. The tests of `tests/x27` did not see it; with the old digest forced, F1 and F5D did not give their old digests back. The comparison now stands at the end of `compiled_checks`, and a test asks for the rows.
- **Layers.** `registry` may not read `records`, so `formula_counts` and `element_symbols` moved unchanged to `units/formula.py`.

**Mutants** (20, each in a copy of the tree against its file of `tests/x27`; all fail): the eleven of ruling 6 (the kind's scale in `_apply_rows`; `admit` without `_external_refusals`; a state point's name; an empty range of a parameter; an optional outlet with a given pressure; a link out of the package; the input P of a given outlet and of a returned inlet; `structural`; `analytic`; the limitation of `mass`); sigma left out of the input and of the derivative, by the whole flowsheet alone; and one for each of M1 (two), M2, S2, S3, S6 and ruling 3.

**X27-FIX3-PIN.** `compiler_sha256` fd2eb9eb -> 38e97f7b (`units_v2/unit_blocks.py`); PERF-2's certificates of F1 (eeecc17c) and F5D (b17a4e13) follow. Control: with fd2eb9eb forced in this code all four samples give their old digests and the same `x_sha256`.

**Gates.** Wide run x27fix3 at fca65b25e, all of `tests`, 946 files: `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`, 0 rows moved; 29805 passed, 2 failed, 123 skipped, 240 deselected, 30 xfailed. The two failures were lists of sites: `test_v03_semantic_roles` did not name `registry/external.py` among the files that declare `semantic_roles` (since X27-WO1, whose full suite was not run), and the register of global state did not hold the `@cache` of `units/formula.py`. Both entries were added; the two files then pass, the suite was not run again. The mutants were run again on that commit: 20 of 20 caught. `codehealth diff` against 5c1a50944: PASS, debt 48.30 -> 48.30. `ruff`, `mypy`, the message catalogue's and the pages' checks pass. Tests marked `nlp` were deselected and did not run.
- **Confirmed by the orchestrator (2027-01-02):** S2 by the exact element balance (`reaction_element_imbalance`), the rule that a revision's own reactions have; it is stricter than a mass balance. That every external unit will carry `row_tolerance_raised` once the floors of 5.3 are in: to be looked at in WO5, whether the limitation then still tells the user something.

## X27-WO3: the block of an external unit, with its projection (2027-01-02)

Code: `units_v2/external_block.py`. Tests: `tests/x27/test_external_{projection,block,newton}.py`, with the prototype's flowsheets in `tests/x27/external_sheets.py`, which drive the block itself (limits included), not the bare projection. Nothing released imports the file: no pin moves, and the compiler's digest does not cover it (WO5 must, section 13, (b)).

**What WO4 to WO6 find.** The model is a callable `(question, purpose) -> ExternalAnswer`, purpose `trial`, `difference` or `jacobian`. `ExternalCalls(model)` is the exact cache and keeps the distinct calls in order (`made`); the route makes one per unit and run, and another for the verifier (ruling 1). `ExternalBlock.checked(u)` gives an answer with its three tests, each `{at, value, limit}`, and what passed, also when it is refused; `data_left`, `refused_ranges` (for `external_range_limits`) and `replaced_columns` (step 3) are beside it. A refusal is `ExternalRefusal`, a `DomainError`, with its typed code; an answer that breaks the contract is `ExternalAnswerError`, which is no refused trial and has no code yet.

**Finding 1, a place where the note is wrong. Repaired by the rule of X27-DC3 (next entry).** Claim 1 has p > 0 only while |q_c| < F_c. The limit of a correction allows |q_c| up to m d Σf more, so a trace may get a correction larger than itself and a p below 0, while all three tests pass. It happens where a trace is the only component that can take the roundoff of the balances, about 1e-16 mol/s. *Measured:* a feed of 3 H2O, 1 CO2 and 1e-17 mol/s of H2, no reaction, ε = 1e-6, starts at the feed: p of H2 down to -4.3e-16 mol/s, 14 of 40 solves `BOUND_BLOCKED` by H2; with 1e-20 mol/s 12 of 40; with CO in place of H2 18 and 13 of 40. From 1e-15 mol/s on, and at 0, none. `fix2.py`'s `project` gives the same numbers (bit-identical). *Repair tried, in a copy:* w_c = 1 where |q_c| ≥ F_c, in the values and so in the derivative. All of these cases then converge, with at most 8.4e-15 mol/s left open, and every other test of WO3 passes unchanged. It is a change of step 1, so the design lane decides. Until then the case is `test_a_trace_that_alone_can_close_the_rows`, a strict expected failure.

**Choices** (each reversible; 1 and 2 in commits of their own):
- **X27-WO3-1, `null` for the T of an outlet without flow.** Accepted: the value is the T of the first inlet with flow, derivative 1. `null` for a stream that flows is a fault. Alternative: refuse `null`, so every model must invent a temperature.
- **X27-WO3-2, a difference that starts a stream** (an inlet at rest, whose T is the label 0): the model gets the typical T, moved into the `call` range of that T. Where the `call` range admits no flow as small, the model has no derivative there and the column is 0; the projection closes it. Alternative: refuse the derivative, which would end a run with a zero sweep.
- **Step back.** A difference turns round for a range and for an answer that is not `ok`. When both directions are refused the derivative is refused, with the first reason.
- **Ranges.** Ends included. A ratio is compared as a against limit times b, so b = 0 is no division. T and composition of a stream without flow are not judged. A `call` range of an outlet's quantity can only be judged on the answer, and is then refused the same way. A parameter's own `call_range` counts beside `ranges`.
- **The order of the refusals:** negative flow, defect, correction, left open. All values are in mol/s.
- **The question is the key:** the T of a stream without flow is not part of it, and -0.0 is 0.0.
- **All inlets at zero:** P is the first given pressure of u, the first inlet's when that is given.
- **A parameter without a typical value above 0** (default `null` or 0, and a `call_range` of no width) is a `ValueError` of the interface.
- **Not in the block:** the option `workers` and the budget of distinct calls (WO4, WO6).

**Open:** the record (`external-calls.schema.json`) has no member for the columns that step 3 replaced, which 5.2 wants noted (WO6).

**Measured**
| Gate | Result |
| --- | --- |
| G4, against 60 digits (this test's own algebra, two inlets, T, P and a volume, an inert of 0.02 and of 1e-9 mol/s) | largest scaled error 4.4e-16 and 6.7e-16 (limit 1e-9); values 5.7e-16. With differences at ε = 1e-8: 6.0e-5 |
| G4, claim 2 for random df, 161528 flow columns | open by at most 9.1e-12 mol/s per mol/s (limit 1e-11); at most 9 of 20460 above 1e-12 (limit 0.1 %); no entry of an input above 0 in the row of a flow 0 |
| G4, an absent inert | 1 to 1e-12 |
| Claim 1 against rationals | 196 cases: values 5.3e-15, derivative 1.1e-14 |
| Claim 3 | 2314 cases, largest gap to the quotient 1.8e-5 (limit 2e-5). DC2's 3a against rationals at traces of 1, 1e-4, 1e-8: 1.1e-5, 7.3e-6, 7.3e-6; **at 1e-12: 2.4e-4**, where DC2 had 2.2e-4. The limit 2e-5 of section 13 is that of `one_sided`, which has no traces; the test at 1e-12 asks for 3e-4 |
| G19 | inert: 960 of 960 `CONVERGED`, balance ≤ 2.9e-15 mol/s. 600 random recycles: 598 `CONVERGED`, 2 `BOUND_BLOCKED`, both by a flow that the model gives above 0; balance ≤ 5.3e-14 mol/s |
| G20 | 10000 exact splitters and 10000 exact reactors: 0 refused, 0 notices. 5a, the wrong models and the lines of F7: each as in `measured.txt` |
| Others | DC2's 3b (10 × 40), 3c (4), equal and empty outlets (120), DC1's ten (400, the permeate truly first): all converged |
| Against `fix2.py` | 3110 random cases: values, derivative, tests and notices bit-identical |
| Time, 17 inputs, one core | 0.36 ms values, 0.55 ms derivative, 0.05 ms from the cache |

The margin of claim 2 is small: 9.1e-12 against 1e-11, set by the threshold of step 3. Another BLAS may give another last digit; if a CI leg exceeds it, that is this line, not a new fault.

**Mutants** (30, each in a copy of the tree; all fail). Step 0: no cleaning; df of a cleaned flow kept; no flow may enter; any input lets one enter; nothing passes; no κ; df of a passed component 0; always outlet 1. Steps 1 to 3: weights F for √F; one pass; w left out of ρ and of dp; an entering component weighs 0; shared evenly; step 3 left out; without its zero. Limits: E_e, q⁰ and m d Σf left out; defect over the inlets only; defect after step 0; 0.1 to 1; 1e-3 to 1e-2; the third test left out; a negative flow cleaned. Block: cache on rounded inputs; sign of a backward difference; T of a stream without flow sent; typical without the nominal flow; T of the last inlet at zero feed. A 31st is equivalent and was replaced: df for |df| in the share h of an entering component, since step 0 (b) lets only a positive df enter.

**Gates.** F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). `tests/x27`, `test_t07_global_state`, `test_v03_semantic_roles`, `test_generator_checks`, `f6/test_structure_v2`: 398 passed, 1 xfailed. `codehealth diff` PASS, debt 0.00 to 0.00. `ruff` and `mypy` clean. The full suite was not run.

## X27-DC3 and its rule (2027-01-02)

The remedy of finding 1, w = 1 where |q| >= F, was refuted by `docs/reviews/X27-DC3.md`: from about 130 mol/s on it refuses exact models, and it still blocked 14 of 960. Built instead, as the check words it: the right-hand side as A (n - F); w = 1 only where q <= -F; the limit of "Left open" with the correction of those components. The strict expected failure is now a plain test, with the trace at the feed and at its steady flow, and DC3's exact models G1 and G2 are tests.
Four wrong versions each fail a test: both signs (5 tests), A n - A F (4), no allowance (3), no rule (5). The bit-identity with `fix2.py` of WO3 no longer holds: step 1 differs from it in the roundoff.

## X27-WO4: the session with an external model, the template and the example (2027-01-02)

Code: `adapters/external/session.py` (`ExternalSession`, `SessionLimits`, `CallBudget`), `unit_messages.py` (what is written and what is believed of an answer), `unit_program.py` (the command line), `package_child.py` (the bootstrap of a Python model); `compile/spec.py` (`BlockFailedError`) and `compile/casadi_backend.py`; `units_v2/external_block.py` (`ExternalFault`). Examples: `examples/external/{template,shift_reactor}/`. Tests: `tests/x27/test_external_{session,messages,examples}.py`, `test_block_failure.py`.

**What WO5 and WO6 find.**
- `ExternalSession(unit, ExternalProgram(description, package, python, environment_root), Opening(...), directory, limits)` is the model that `ExternalCalls` takes. It starts at once (`hello`, `open`), is a context manager, and has `fingerprint`, `seconds` (one per answered call, in the order of `ExternalCalls.made`) and `fault`. One `CallBudget` in the `SessionLimits` of every session of a run. The verifier gets a session and an `ExternalCalls` of its own.
- **The route does not catch an `ExternalFault` yet.** It leaves `run_v2_compiled` as it is, and a job then ends `internal_error`. The outcome `EVALUATION_ERROR` with the code is WO5's: a clause in `run_v2_compiled` alone is not enough, since the certificate that follows evaluates the same dead block and raises again. `verify/` and the start of a unit can raise it too.
- The purpose `start` and `verifier` of the record are not purposes of `ExternalCalls`.

**Finding 1, the seam to the run.** Section 9 wants `EVALUATION_ERROR`. But a status `error` of the backend is no way there: `V2Problem._declared_residual` and `_csc` turn every status but `ok` into a `DomainError`, so a crash would be a refused trial. Hence an exception of its own that no layer between the block and the route catches (tested at the first evaluation, within Newton's iteration and in a Jacobian).

**Choices** (each reversible):
- **X27-WO4-1, the form of a request.** Section 4.2 names the messages but not the member that carries the name: `{"message": "calculate", ...}`.
- **X27-WO4-2, codes.** New: `external_answer_invalid(<unit>, <reason>)` (NaN, other text on stdout, a wrong length, an unknown member, the names of `open`), `external_start_failed(<unit>, <reason>)`, `external_open_refused(<unit>, <problem>)`, `external_call_limit(<unit>, <limit>)`. An unreadable answer ends the child, since what follows it may answer anything. `ExternalAnswerError` of WO3 has the first code and is no `ValueError` any more.
- **X27-WO4-3, the files at the start.** `hello` compares the description only. The host also compares the digest of each listed file before it starts the child: `external_environment_changed`. Own commit. Alternative: leave it to the registration.
- **X27-WO4-4, the module path of a Python model.** The launcher's `-I` hides the files beside a script, so a model could not import its own `ofs_unit.py`. `package_child.py` puts the package, and nothing else, in front; on Windows it runs under `windows_child.py`, whose bytes do not change (the reactor's fingerprint holds them). The working directory is the private one; an argument of `command` that is a file of the package becomes its absolute path. An option of the interpreter other than `-m` is refused.
- **X27-WO4-5, the start's 120 s** hold for `hello` and `open` together. `close` gives the child 2 s (K6), then the kill chain.
- **X27-WO4-6, the budget** counts the questions that reach a session, for all units of a run and for values and derivatives alike. Whether the verifier's calls count is the route's choice.
- **X27-WO4-7, unknown members** of an answer, and reports that the description does not name, are faults: a misspelt `reports` would else pass in silence (corrected by review 2, N4: a misspelt `J` would not, `_matrix` faults "without J"). Alternative: ignore them, which lets a later protocol add members.

**Measured** (TR09, shared)
| Gate | Result |
| --- | --- |
| G8, 24 inputs, 1000 calls of a model that only copies, the template's loop included | median 0.127 ms, 95 % 0.144 ms (limit 1 ms); the test judges the tenth percentile, which load does not move |
| G8, children | one for two compiles of a run with values and derivatives, one more for the verifier |
| G9, crash, abort, NaN, text on stdout, wrong length, negative flow, defect 10 δ | each its code within 2 ms |
| G9, hang in a call with a limit of 2 s; in `hello` and in `open` with 3 s | `external_timeout` after 2.005 s; within 3.1 s |
| G9, children left | 0 after every test of the file, those that ignore `close` and TERM included |
| Start to the end of `open`, and the orderly end | 35 ms, 7 ms |
| The shift reactor against the prototype, 100 states | values 1e-13 and derivatives 1e-10, scaled (limits of the test) |

Run on Linux x86-64 only. The tests have no mark for a platform; macOS and Windows are CI's.

**Mutants**, 32 of 32 caught by the four test files of this work order, in a copy of the tree whose unchanged state passes (99 tests). An earlier run is void: its copy failed without a mutant.
| Mutant | First test that fails |
| --- | --- |
| the limit of a call 10 s later | `test_g9_a_call_that_hangs` |
| the start has the limit of a call | `test_g9_a_start_that_hangs` |
| the description's limit is not read | `test_the_limit_is_the_descriptions` |
| the digest is not compared | `test_g9_a_fault_at_the_start` |
| the protocol is not compared | `test_g9_a_fault_at_the_start` |
| the child hashes CR LF as it stands | `test_a_checkout_with_crlf_has_the_same_digest` |
| a file that changed is accepted | `test_a_file_that_changed_since_the_registration` |
| the first fault does not stay | `test_g9_a_call_that_hangs` |
| a fault leaves the child running | `test_g9_a_call_that_hangs` |
| a fault at the start leaves the child running | `test_g9_a_fault_at_the_start` |
| `close` does not ask, it only waits | `test_a_refused_trial_goes_on` |
| no KILL after TERM | `test_a_child_that_ignores_close_and_term_is_killed` |
| calls are not counted | `test_the_budget_is_of_the_run` |
| one call more than the limit | `test_the_budget_is_of_the_run` |
| the whole environment is inherited | `test_the_child_sees_the_allowlist_and_a_private_directory` |
| a dead child is not noticed while its output is open | `test_a_crash_is_seen_although_a_process_holds_the_output` |
| no cooperative check while waiting | `test_an_interrupt_ends_the_child` |
| no cooperative check before a question | `test_an_interrupt_ends_the_child` |
| NaN is read | `test_g9_a_fault_ends_the_run_with_its_code` |
| infinity is accepted | `test_g9_a_fault_ends_the_run_with_its_code` |
| an answer to another question | `test_g9_a_fault_ends_the_run_with_its_code` |
| the length of y is not compared | `test_g9_a_fault_ends_the_run_with_its_code` |
| the names of `open` are not compared | `test_g9_a_fault_at_the_start` |
| a text is shown as it is | `test_a_refused_trial_goes_on` |
| half a line is an answer | `test_g9_a_fault_ends_the_run_with_its_code` |
| the length of a line is not judged | `test_a_line_without_end_is_not_read_to_its_end` |
| the template calculates on when it is left alone | `test_the_child_goes_when_the_program_is_killed` |
| other text reaches the template's channel | `test_a_refused_trial_goes_on` |
| bytecode is written in the package | `test_the_child_sees_the_allowlist_and_a_private_directory` |
| the platform is not asked | `test_an_unregistered_platform` |
| the backend keeps the failure to itself | `test_g9_the_fault_leaves_the_compiled_problem_typed` |
| the failure of a derivative is not caught | `test_the_failure_leaves_the_backend_as_it_is` |

**Found by the wider run.** Importing the prototype `recycle.py` in a test replaced the Newton core for every later test of the process (ten failures elsewhere); it now runs in a process of its own. `except BaseException` is not allowed outside `application/` (`tests/test_t07_interrupt.py`), so the session cleans up in `finally`.

**Not covered:** on POSIX a process that the model itself starts is not in the kill chain, as with the launcher; the session notices the model's own end although such a process holds its output. On Windows the job ends it.

**X27-WO4-PIN.** `compiler_sha256` 38e97f7b -> 195809d9 (`compile/spec.py`, `compile/casadi_backend.py`); PERF-2's certificates of F1 (c16da654) and F5D (d4352360) follow. Control: with 38e97f7b forced in this code all four samples give their old digests and the same `x_sha256`.

## X27-FIX5: the repairs of review 2 (2027-01-02)

Input: `docs/reviews/X27-review2.md`, whose labels are used. Each item is a commit of its own.

- **M1.** `_typed` in `session.py`: what leaves `__call__` is an `ExternalFault`, a `KeyboardInterrupt`, a `SystemExit`, **or the job's `JobInterrupted`**, which the brief's list leaves out: it is the cooperative cancellation, a `BaseException`, and WO4's tests hold it. The test lets each of seven steps of a question fail with four exceptions (28 cases). At the start the same holds with `external_start_failed`.
- **N3** came with it: `_end` kills a child that a second Ctrl-C has left between TERM and KILL, and `close` ends the child when Ctrl-C ends its wait.
- **S1 moves no pin.** The review and the brief expect one, and X27-WO4-PIN names `compile/casadi_backend.py`, but that file is not in `COMPILER_MODULES`: `compiler_sha256` is 195809d9 before and after, and PERF-2's certificates hold. WO4's pin moved by `compile/spec.py` alone. So no control was needed. A `JobInterrupted` still leaves a callback as CasADi's text; the solver's next event raises it, as before.
- **S2.** A directory that is not empty is `external_start_failed`, with a reason; an empty one is taken.
- **S3.** The size is asked of the open file, so a model that removes the file does not escape the limit. 64 MiB for a run, not for a call.
  *Incident:* at 03:25 a model of this item's own test filled the shared `/tmp` with 48 GB. It was the mutant "no limit while waiting", not the product: the test's model wrote without end, so without the check nothing stopped it before the call's 60 s (48 GB is 0.8 GB/s), and from that mutant on every run failed in its first test. This is inferred from the order of the runs; the folder is gone. The test's model now writes 4 MB and no more, with a limit of 1 MB. The mutants after that point and the wide run beside it were void and were run again.
  *How far beyond the limit a model can come:* the size is looked at every 0.2 s (`POLL_S`), and a model here writes 1.8 to 2.8 GB/s (measured, 150 MB each), so some 0.5 GB; one that ignores TERM has 2 s more, some 5 GB. **Not limited:** what is written between two questions, until the next one, and what a program that the model left behind writes after the end (POSIX).
  *`RLIMIT_FSIZE` is not taken:* it holds for every file of the model and its programs, so 64 MiB would forbid an ordinary result file of a detailed model; Windows has none; and it would change `child_process.py`. A hard limit for the error output alone is a pipe that the host drains into the file up to the limit. That is a change of the exchange, for the design lane: proposed for WO5.
- **S4.** `checked` uses `item()`, not `float(value)` alone: NumPy has announced that `float` of an array of one number will be an error. A text is still no number.
- **S5.** `private_input` copies the descriptor of `sys.stdin`, not 0: on Windows `windows_child.py` has moved it already.
- **Ruling (d).** "Gone within 1 s after the fault" is tested as it stands. After the host is killed the template first waits its `LEFT_ALONE_S` of 1 s, as for its own calculation, so the program of the model goes after 1 s, not within it. Left: a TERM in the moment between the start of the program and its entry in the list. The tests are not marked POSIX: on Windows the job must give the same result.
- **S7.** The seventh mutant, the typical duty, does not make a step too small, as the review says: `_difference` takes max(|u|, typical) itself. It changes only a weight of the projection, so the test asks `_typical` directly.

**X27-FIX5-KINDS, stopped: each of `length`, `area` and `mass` needs more than its entry.** The list is in `quantity.schema.json`, which `list_models` serves, so a kind moves the served tool list (f4776213 -> 36b10752; without the kinds and their sentence it is f4776213 again). `tests/test_rel_v17_record.py::test_no_link_follows_the_carry_of_the_newest_line` forbids a link after c_33: the signed card `ofs-08-rel080-v17-carry` names c_14 to c_33, and a link more leaves the V17 record of 0.8. That is the user's to decide, not a build choice. No nominal and no policy is needed for a parameter; a row or a column of such a kind would need both. *Ready on the local branch `wp/X27-KINDS` (f672c2c60):* the entries in `units`, `units.json` and the quantity schema, X04's reference, and the strip `tests/x27_schema_support.py`. *Still to do there:* the link c_34 with its register entry; the strip in `test_m02_schemas`, `test_m04_study_job`, `test_t07_w5e_application_results`, `test_t08_w2_surface_digest`, `test_m07a_surface_chain` and `test_x06_mcp_http` (152 of its tests fail until then); `compiler_sha256` 195809d9 -> 0f02bd7f with the control and PERF-2's certificates; the carry of the 0.9 line. My choice: one link for all three, with the next change of the served list that the 0.9 line makes anyway. Until then the template's page tells an author to take `dimensionless` and to put the unit in the name, `tube_length_m`; `test_the_page_of_the_template_says_what_there_is` fails when the kinds arrive.

**WO5 takes from review 2:** ruling (a), with S8; ruling (c); N1 (for the kit, WO7); N5; section 6, items 1 to 7.

**Gates.** At 062c9ebc6: `tests/x27`, the backend, interrupt, pin, message and generator checks: 1726 passed, 9 skipped, 1 deselected, 3 xfailed. `ruff` and `mypy` clean; `codehealth diff` against wp/X27 PASS, debt 8.20 to 8.00. F0 PASS at 28c17ca83 (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); after it only a test changed. Mutants: 22 of 22 caught, each by the test of its item: the seven survivors of review 2, and fifteen of the repairs. Linux only; macOS and Windows are CI's.

## X27-WO5a: the external unit in a flowsheet, the ordinary run (2027-01-02)

Brief: `docs/briefs/X27-WO5a.md`. New: `units_v2/external_unit.py` (the unit) and `application/v2_external.py` (the sessions of a run, the start, the refusals). Dispatch is on the class `external_process` of a registered model without a factory of its own; no model id and no tool's name stands in the code.

**Choices.** Each names its alternative; a choice can be undone in the named function.

- **X27-WO5-1.** A component of the flowsheet is a component of the model when the two have the same name. The instance of a revision is closed and frozen and has no `component_map`, which the text of `external_component_unknown` named; the text is corrected. Alternative: the member in the revision's schema, for the design lane. (`binding._unknown_components`)
- **X27-WO5-2.** A movable parameter of a kind that the default policy does not scale (a volume) is a variable and a row of kind `dimensionless` with the number in SI units. Alternative: a nominal and a tolerance per kind in the policy, which changes its digest. (`registry.external.parameter_kind`)
- **X27-WO5-3.** The nominal pressure of the pressure rows' tolerance is the typical pressure of the description, else the largest upper limit of a `call` range of a pressure, else 1e5 Pa. (`external_unit._nominal_pressure`)
- **X27-WO5-4.** `{python}` is the interpreter of OpenFlowsheet until a registration can name another (WO7). (`v2_external._program`)
- **X27-WO5-5.** The flow tolerance rests on the sum of the nominal flows of the connected inlets, so an absent sweep does not loosen it. (`external_unit.tolerances`)
- **X27-WO5-6.** The manifest always has one energy port: `duty`, or the description's own name for it. A second one is refused (`external_description_invalid`), and a material port named `duty` beside it too (`external_name_repeated`).
- **X27-WO5-7.** A range that names an optional port without a stream or a component that is not carried is not judged. A setting is judged once, at admission: new code `external_parameter_out_of_range`.
- **X27-WO5-8.** The certificate's check (3) gets the balances of an external unit now: per conserved row, Σ out - Σ in within the flow tolerance 3.1e-8 mol/s (`material_balance.<unit>.<row>`). The design gives this check to WO6, with the verifier's own projection, but without it check (3) tests each component, and every reactor fails. WO6 may replace `v2_certificate._external_balances`.
- **X27-WO5-9.** The temperatures that the unit's points read are written again with their own values when an outlet is seeded (`reseed`). Without it an empty outlet was refused, `reactivation_seed_unavailable(PER)`, as no seed freed them.
- **X27-WO5-10.** The example model `shift_reactor` no longer asks for N2 and H2S: no record of H2S is in the repository, and the two only pass through. Its description, and so its digest in the README, is unchanged. The tests use argon as the trace.
- **X27-WO5-11.** A model with the class and a factory of its own (the tests' toy) keeps that factory, and its bundle can be opened: nothing runs outside the process.
- **X27-WO5-12.** A registration for the example is a package with an entry point, installed with `pip install -e examples/external`: the public way, without the command of WO7.

**Lines of `application/v2_compiled_run.py` for the merge with wp/X28F.** Each is one call; the functions are new.

| Where | Change |
| --- | --- |
| `_builder` | `if is_external(entry): return external_builder(registry, entry)` |
| `_outlet_states`, the branch of `_STARTS` | `or isinstance(unit.model, ExternalUnit)` |
| `_own_start` | the call of `external_start`; `except BlockFailedError` -> `_StartBlockedError` |
| `compile_v2` | `_refuse_unconventional(topology, material)`; `_notices` now uses `_locked_records` too |
| `evidence_at` | `checking = _for_verifier(topology)`, used by the two fresh compiles; `units=with_balances(...)` |
| `run_v2_compiled` | its body after `compile_v2` is now `_run_compiled`, called within `with _sessions(...)` |
| `_run_compiled` | `except BlockFailedError` at the first solve and around `repropagated`; `notices += distinct(...)` |

`_solved_from` and `repropagated` themselves are untouched.

**Left for later, seen here.**

- *WO5b:* from a poor start the first Newton step of the recycle at purge 0.005 goes out of the feasible set (`BOUND_BLOCKED`, one iteration); see G2. A port that starts to flow again has T = 0 from its form at rest, so "feed back to 1" needs the reactivation of T_in as well as of h.
- *WO6:* a bundle with an external unit is refused (`construct_unavailable(external_record, X27-WO6)`) for a reopening, a stream table and a rerun. So a user has no stream table of such a run: the example reads `solution-state.json`. The notices of the data ranges, of a large shift and of a correction are WO6's too.
- *Not done:* the orchestrator's addition, an external reactor with `std.flash` and a recycle with purge against a registered reference.

The choices above are not each a commit of their own, as the brief asks: they came in the commits of their files. X27-WO5-10 and -12 are 2a2f727ed.

**`row_tolerance_raised`, item 6.** Measured on the recycle at purge 0.05, tolerance used against the largest residual of these rows in the certificate:

| Repeatability | Flow, mol/s | T, K | P, Pa |
| --- | --- | --- | --- |
| 1e-10 | 4.1e-7; 8.9e-16 | 1e-4; 1.1e-13 | 0.5; 0 |
| 1e-6 | 4.1e-5; 6.8e-7 | 0.01; 3.6e-4 | 50; 2.7 |

For every external unit it appears three times, also for an exact model, as the least tolerance of 5.3 (a share of 1e-7) is above the policy's 1e-9. There it tells the user nothing that he can act on. At a stated repeatability above 1e-8 the numbers are the model's own and do. *Proposed rule, not built:* give it for an external unit only when 10 times the stated repeatability, not the least share, sets the tolerance; the numbers of the others can go into the limitation `external_model` of WO6. Nothing is removed here.

**X27-WO5a-PIN.** `compiler_sha256` 195809d9 -> 7247c239 (`compile/spec.py`, `registry/__init__.py`, `units_v2/compile.py`, `forms.py`, `types.py`); PERF-2's certificates of F1 (add5e197) and F5D (a4b963c4) follow. Control: with 195809d9 forced in this code all four samples give their old digests and the same `x_sha256`.

**Gates.** All runs on the public function `run_v2_compiled` with `F6-compiled-v1`; `tests/x27/external_gates.py` makes G2, G3 and G16.

| Gate | Result |
| --- | --- |
| G1 | F0 PASS, 0 rows move; no pin but X27-WO5a-PIN |
| G2 | **Missed from the prototype's own start** (two passes round the loop): purge 0.5 in 4 and 0.05 in 8 iterations, purge 0.005 `BOUND_BLOCKED` after 1. From a hint of 20 passes met at all three: 2, 4 and 5 iterations, flows within 3.5e-11 |
| G3 | **Missed from the prototype's start:** 160 of 240, all 80 at purge 0.005 `BOUND_BLOCKED`. From 20 passes 240 of 240 `CONVERGED` and `VERIFIED`, element balance at most 3.6e-15 mol/s and 4.2e-16 relative |
| G5, without "feed back to 1" | met: no sweep, zero sweep, all feeds zero; the first two have different `model_version` |
| G6 | met: Q 7263.36 W to 1e-6 relative; θ -44.5915 K, 8e-13 K from the hand calculation, \|Q\| at most 1e-6 W. The model's heat of reaction is its own 41.2 kJ/mol at a constant heat capacity, so some 8 % off, not 5 % |
| G16 | 240 of 240, each absent flow exactly 0.0, the empty outlet in `permeate_dormant` |

*The start of G2 and G3.* The criteria name none, so the verdict is the orchestrator's. From one pass purge 0.005 is blocked too; from three it takes 13 iterations in three attempts, from five 11, from ten 6. Cause, as far as measured at purge 0.05 from one pass: the Jacobian agrees with differences, and the full Newton step asks for a negative CO flow. That it is the coordinate h per mass, which the prototype did not have, is a guess.

*G16's feeds* are CO 0.3 to 1, water 1 to 2 and the rest 0.3 to 3 times the prototype's. A first set, all 0.3 to 3, was wrong for this law: water could run out below 0 and outlets pass 1000 K, where the records end. Its runs failed `stream_point_refused`, and it was replaced before the gate's run.

**Checks.** The directly affected files of f6, f7, schema, message, registry, bundle and generator tests: 3160 passed, 68 skipped, 4 xfailed, 6 failed (the two pins, the generated page; repaired since and run again). `tests/x27` with those: 560 passed, 8 skipped, 1 failed, a test that built the example model without its constructor; repaired, 98 passed in its file and the example's. Not run: the rest of f4 to f7 (some 3 hours on one core), macOS, Windows; for CI. `ruff`, `mypy` clean; `codehealth diff` against wp/X27-WO4 PASS, debt 93.60 to 93.60. Mutants: 20 of 20 caught; the same tests pass in the copy without a mutant (112).

## X27-WO5b: openings, the closed ring, reactivation, the error output (2027-01-02)

Brief: `docs/briefs/X27-WO5b.md`. New: `units_v2/external_order.py` (flow order, rings) and `adapters/external/error_output.py`. No change in `numerics/newton.py`, in `phase/` or in the order of the starts.

**Choices.** As in WO5a they came in the commits of their files, so undoing one is an edit of the named function.

- **X27-WO5b-1.** The opening rule also writes the unit's own temperatures, inlets and outlets, the latter with the shift of the mode `duty`: the block reads T, and a stored value may belong to another state. Q is left: the first step gives it. (`v2_external.opened_units`)
- **X27-WO5b-2.** Where the model refuses the state of an opening, this unit and those after it stay as they are, and the first residual gives the model's words. Alternative: a refusal of the start with a code of its own. (`opened_units`)
- **X27-WO5b-3.** The closing rule runs once, after all starts. Its solve gets a fresh problem and the opening rule, and its attempts follow the others under their own `opening_source`. It replaces the result only when it converges; else the first result stands, open, and the certificate refuses it. No new notice. (`v2_compiled_run._closed`)
- **X27-WO5b-4.** Reactivation: a unit with the method `reopened` gives all its values at one opening, T of each inlet from its stream, T of each outlet from the model, h from that T. It takes the place of `reseed` (X27-WO5-9) and of the riders for such a unit. A temperature of a port that flowed before is kept. (`units_v2/reactivation.py`, `ExternalUnit.reopened`)
- **X27-WO5b-5.** `external_ring` comes once per ring, for its first unit in the revision, and names only connections within the ring. It is judged on the class `external_process`, so the toy with a factory of its own counts too. (`binding._ring_refusals`)
- **X27-WO5b-6.** A model that passes the limit of its error output still ends the run as `external_answer_invalid(stderr_size)`. The file never passes the limit; the rest is read and thrown away, also from a process that the model left behind. (`error_output.ErrorOutput`)
- **X27-WO5b-7.** Item 6 was a real defect: when the model failed in the verifier the certificate had `target_state_sha256: ""`. It is now computed from the state. (`v2_certificate.compiled_checks`)

**The last start of X28F.** It takes the first start's vector from before the opening. The opening rule then gives the same state, bit for bit, from answers that the run already has, so it costs no call. X28F's note 4.1 proposes `last_start=True` from the first start for external units; not done, as it changes the starts.

**`row_tolerance_raised`:** rule unchanged; WO5a's proposal stands.

**Gates** (`tests/x27/external_gates.py <gate>`, public route, default policy).

| Gate | Result |
| --- | --- |
| G2 | 21 of 21 `VERIFIED`, flows within 3.5e-11. **The limit of 8 iterations is missed** at purge 0.005 from 2, 3 and 5 passes, as before: table below |
| G3 | 240 of 240 `CONVERGED` and `VERIFIED` from 20 passes, element balance at most 3.6e-15 mol/s and 4.2e-16 relative |
| G3 from two passes | 240 of 240, at most 11 iterations, element balance at most 3.6e-15 mol/s |
| G5 | met, whole: no sweep, zero sweep, all feeds zero, and the feed back from the state without flow, with and without sweep; the sweep alone too. Before this work order the last ended `CHECKPOINT_INCOMPATIBLE` and `LINE_SEARCH_FAILED` |
| G16 | 240 of 240 |
| G17 | 240 of 240, CO exactly 0.0 from exp(-48) on and without CO in the feed; at most 12 iterations. Without CO a run takes up to 40 s, in the stability tests of nearly pure steam at 20 bar |
| G18 | Changed feed: 100 of 100 (80 changed feeds and their 20 stored states), element balance at most 2.8e-15 mol/s. Components that enter, derivative wrong by 10 %: 40 of 40, at most 6.7e-15 mol/s. Ring without a mixer: `external_ring` |
| G21, open point F9 | 3 of 3 `CONVERGED` and `VERIFIED`, each by X28F's last start after a first solve that ends `BOUND_BLOCKED`. Expected was a failure; the test therefore asks for success and is not marked as failing |

G2, iterations by the start's number of passes, before and after the same:

| Purge | 1 | 2 | 3 | 5 | 10 | 20 | 50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.5 | 5 | 4 | 3 | 3 | 2 | 2 | 2 |
| 0.05 | 8 | 8 | 7 | 5 | 5 | 4 | 3 |
| 0.005 | 8 | **10** | **13** | **11** | 6 | 5 | 5 |

*G18 as measured.* "After the first full step" is measured more strictly: the element balance at every state of which a residual is asked, trials included. In the one case looked at, the first accepted step was not a full one (0.023).

*G18's ring.* The first two flowsheets for it were wrong and were replaced: one had no way out of the ring (singular, all 10 runs `LINEAR_SOLVE_FAILED`), one had no fresh sweep gas. The second converged but stayed `UNVERIFIED`, `ILL_CONDITIONED` with rcond 1.4e-9, and was sensitive to its hint: a hint with CO and water, which nothing in the ring can make, took two starts of 50 iterations (`BUDGET_EXHAUSTED`) before the last one converged. The gate's ring has nitrogen as sweep gas and a splitter.

**Found, not changed.** A stored state *with* flow whose feed is then set to 0 ends `BOUND_BLOCKED` after one iteration; the cold start at zero feed works. That is the core's, and the gate does not ask for it.

**Mutants.** 20 of my own, all killed, no one able to write without end. Two lived at first: T of the inlets not written by the opening, and a label kept on an outlet that the opening woke. Each has a test now.

**Checks.** F0 PASS, 0 rows move. X28F's ledger over 37 files of f5, f6, w3 and x13 before (4a1c2522c) and after: 262 runs, every line equal, digests included. `tests/x27`, `tests/f6`, `test_x28f_last_start.py` and the certificate, message, schema, admission and generator tests, 127 files besides those: 3238 passed, 11 skipped, 3 xfailed, 2 failed. The two were an error in this work order's own new assertion, which also gave mutant 18 a false death; repaired, 4 passed, and the mutant dies for its own reason. No pin moved. `ruff`, `mypy` clean; `codehealth diff` PASS, debt 50.30 before and after. Not run: macOS, Windows, the rest of f4, f5 and f7; for CI.

**For the design review.** X27-WO5b-1 to -7; G2's limit, which names no start; whether F9 is closed by X28F's last start.

**What WO6 finds.** The closing solve leaves no notice: the attempts of the record show it. `v2_external.open_balance` forms the balance as check (3) does. A bundle with an external unit is still refused (`construct_unavailable`), and the notices of ranges, shift and correction are still open.
