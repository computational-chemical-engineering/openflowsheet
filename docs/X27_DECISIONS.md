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
| `units_v2/adapter_v1.py` | refuses a version 1 unit with property blocks, as before (`ValueError`) |

**Choices** (each reversible):
- **X27-WO2-1, the id.** `<instance>#<name>`, `ext` for the external unit; a unit may bring more than one. An instance id holds no `#`, so the id meets no other unit's and none of `statepoints<k>`. A name that is also a state point's of the unit is refused, since both are read by that name.
- **X27-WO2-2, the codes.** No new code: `construct_unavailable(unit_block:<block>:<reason>, X27)`, reasons `id_foreign`, `id_repeated`, `input_repeated:<id>`, `input_of_block:<id>`, `input_unknown:<id>`. These are faults of a unit's code, so a code of their own would say it better: `unit_block_invalid(<block>, <reason>, <input>)`, for the owner of the catalogue. `block_inputs` that does not name exactly the unit's blocks is a `ValueError`, as the other mismatches of a contribution.
- **X27-WO2-3, the sign of a connected duty.** Section 5.5 does not name it. With sigma = -1 the block is wrapped: its input is negated and its derivative's column too. Without it the block would read the wrong sign.
- **X27-WO2-4, the identity.** A row's tolerance and a block are in no identity document (as the raw reads): `model_version` covers them only through the unit's declaration. An external unit must therefore have ε, and all that decides its tolerances, in its description's digest. For WO5 and the design review.
- **X27-WO2-5, a run in time** refuses both, in the steady units of such a flowsheet too (ADR 0083 D8 stays as it is).
- **X27-WO2-PIN.** `COMPILER_SHA256_PIN` (`tests/f6/test_structure_v2.py`) 70343f4a -> 9e2ddf9f: the compiler's modules changed and `units_v2/unit_blocks.py` joins them. PERF-2's certificates of F1 (481d31d7) and F5D (2a21bfcf) follow (`tests/test_perf2_reconstruct.py`, `X27_WO2_MOVED`): with 70343f4a forced in this code all four samples keep the old pins, and the x digests are equal either way. No computed bit moves.

**Measured** (feed 1 mol/s, 90 % of the second outlet back; the expected flows from a scalar equation in the test): largest relative error of a flow 3.3e-16 alone, 2.9e-14 in the recycle, 2.8e-14 and 1.1e-15 for two units in the orders A B and B A; 1, 4, 4 and 5 Jacobians. Block with a noise of 1e-6: with the kind's tolerance (3.1e-8 mol/s) `LINE_SEARCH_FAILED` after 9 Jacobians and 45 residuals; with 1e-5 mol/s `CONVERGED` and `VERIFIED` in 4 and 5, flows within 5.5e-7.

**Gates** (run x27w2b at 6b0de1917, 422 test files): `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`, 0 rows moved (G1). Tests: 9427 passed, 1 failed, 42 skipped, 48 deselected, 7 xfailed. The one failure was PERF-2's certificate pin above; its file passes after the re-take. `ruff` and `mypy` clean; `codehealth diff` against `wp/X27`: PASS, debt 67.20 -> 66.60. The NLP solver is not installed in this environment, so the optimiser's tests marked `nlp` were deselected (the repository's default) and did not run.

## X27-MRG-PIN: the merge of X27-WO2 into X27 (2027-01-01)

`compiler_sha256` fd2eb9eb (from d76c30c6 in WO1 and 9e2ddf9f in WO2); the certificate digests of F1 and F5D in PERF-2 follow. Control: with 9e2ddf9f forced, all four samples have WO2's digests again and the same `x_sha256`, so only the label moved.
