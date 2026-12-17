# X17 build decisions (registration `docs/derivations/X17-registration.md`; append-only)

## X17-WO1 (kinds, vocab-v2, the `x17-transport-v1` parameter set, premise)

- **DECISION X17-WO1-1** (the registration states the kinds' dimensions and units, not their lower
  bounds): `dynamic_viscosity`, `thermal_conductivity` and `diffusivity` have `lower_bound_exclusive` 0.0
  (strictly positive, as `molar_mass` and `molar_volume`); `electric_dipole_moment` has none (zero by
  symmetry is a record value). Also registered in `units/__init__.py` (the Python table) and the
  `quantity.schema.json` kind enum, because `schemas/units.json` alone validates nothing (F2-WO1 changed
  the same three files). Alternative: no bounds. Reversible by: editing the three tables.
- **DECISION X17-WO1-2** (path of the record; "beside the Wilson set" has no file of its own, the Wilson
  set is built by the legacy importer from `benchmarks/s10/records.yaml`): the v2 record is
  `benchmarks/x17/x17-transport-v1.json`, beside the two reference JSONs, components matched by InChIKey
  (the l01 and m01 InChIKeys), keys the ten component ids, values the 17-digit values of
  `reference.json`. Alternative: `benchmarks/s10/`. Reversible by: moving the file (the tests read it
  through `tests/x17/conftest.py`).
- **DECISION X17-WO1-3** (`tests/x17/__init__.py`): the conftest the brief names would be imported as the
  top-level module `conftest` and replace `tests/conftest.py` for the lazy `from conftest import` of
  other tests; the package makes it `x17.conftest`. Reversible by: deleting the file (and the conftest).
- **DECISION X17-WO1-4** (rights; OPEN, pending the design lane): ADR 0061 D11 and test T08.A32 require
  the sources of a shipped real v2 record to be `permitted` in `records/rights-register.json`. Four
  whole-source rows (coolprop, nsrdsnbs10, symmetry, lucas1981) are added on the reading of the l01 and
  m01 seed rows (published numerical constants quoted with their citations). They break
  `tests/test_f3_lock_rights.py::test_d11_the_register_holds_one_seed_row_per_legacy_source_and_r880`
  (10 rows pinned, now 14), which is a pin and not re-pinned (STOP).
- **STOP X17-WO1-5** (identity): `VERSION` is `vocab-v2` and is written into the five built-in
  `methods.json` descriptors (`vocabulary.version`, via `scripts/registry_builtin.py`), so the built-in
  registry SHA moves (`registry_builtin.py --check`: 5 pointers; `tests/test_f1_builtin_identity.py`: 3
  failures, old `84ab0c02...`, new `88a980fc...`). `methods/vocabulary.py` is also in `COMPILER_MODULES`
  (every v2 `model_version` moves; F0 is not affected). No m01 or l01 record SHA moves
  (`tests/x17/test_x17_wo1.py::test_the_component_record_shas_...`). Not re-pinned.
- **Premise results.** Q4: `vocab:mu:0`, `vocab:lambda:0` and `vocab:D_ms:0` validate and normalise to
  the level-zero spelling; `VERSION` enters only the five descriptors above. Q1: the record's three polar
  dipole moments equal the registered Debye values (NH3 1.47, H2O 1.85, C3H8 0.084) times 1e-21/c; the
  NSRDS-NBS 10 table itself was not read (no access here), so Q1 is open as a fact.

## X17-WO1b (rulings LINE07-X17-WO1-R1..R5, 2026-12-17)

- **R1, R2 applied.** X17-WO1-1..3 accepted. X17-WO1-4: the four rows' `decided_by` is "orchestrator ruling
  LINE07-X17-WO1-R2 (F3 ruling round 1 reading); design-lane rights check at the X17 reviewer pass"; the D11 test
  keeps its seed, r880 and s07 assertions and adds the four X17 rows (ids and digests from the record, `permitted`,
  `decided_by`) and the total 14.
- **X17-WO1-6 (R3 proof and re-take).** Head (vocab-v2, descriptors regenerated) against ec3569d7 in a detached
  worktree. F5 direct route cold, c1, c2: CONVERGED VERIFIED each; 19 of 19 state values (hex), 46 of 46 checks
  (id, result, value hex, reason) equal; of 1 779 dumped fields only `model_version` differs (1 each). PERF `fresh`
  (`benchmarks.perf.run --mode count --pilot --fixture F1 F4 F5D --kinds cold replay`): `x_sha256`, outcome,
  verification status, `checks_sha256`, refusal code equal in 4 of 4; flash (point, result) equal (F1 cold 6, F1
  replay 6, F4 0, F5D 8); F4 (legacy) digests unmoved. FB-04 (`fb04_run`): 9 of 9 `x` equal, r0 `ecc98906` equal.
  Moved, all with cause "X17-WO1 vocab-v2": built-in `registry_sha256` 84ab0c02 -> eb13fafa (`methods.json`
  `vocabulary.version` x5; `tables.sha256` methods df9c718c -> b3d75119); `COMPILER_SHA256_PIN` b85bace6 -> c088e230
  (`methods/vocabulary.py`, `units/__init__.py`); `PRIOR_REGISTRY_PIN` 1b705c14 -> f77abad1, `WITH_STAB1_REGISTRY_PIN`
  c3fd6c6f -> c62bbb66, `P0_SNAPSHOT_SHA256` 384910f3 -> b5d832cf (`methods.json`); F1 cold/replay certificate
  ad0e2180 -> a041a302 (canonical 99c570b8 -> 53449657, F1 cold structural 0197e7e1 -> fea59545), F5D 5ee0b9cf ->
  94a18b3a (canonical 7d632dae -> 889473a4) via `model_version` (`X17_MOVED`); FB-04: structure rows `compiler`,
  `data_lock` aececa47 -> 77ccf306, `unit` feed/sink/turbine (the sides' `method_set_sha256`), structural document
  `data_lock_sha256`, `composed.iapws95-v1` descriptor f1b63c05 -> af980ae1 and implementation 1b6c459e -> 6c7f424f,
  `model_version` (the f8 history tests undo them: `_data_lock_before_x17`, `FB04_IAPWS_BEFORE_X17`).
  The previous engineer's "88a980fc" was not reproduced: regenerating at the committed tree gives eb13fafa.
  The four capability fixtures (`scripts/t07_schema_fixtures.py --write`) follow the descriptors: `vocabulary.version`,
  the five methods' `descriptor_sha256` and `self_sha256` (iapws 90e6f088/f1b63c05 -> 2ef0fc96/af980ae1), the page's
  `registry_sha256` (e0d20b1a, stale and masked, -> eb13fafa); the generator also writes the package's
  `distribution_version` 0.7.0.dev0 over 0.6.0 (masked by `stable`, no cause of this WO).
- **DECISION X17-WO1-7 (R4: what in the served surface reads the kinds).** Measured on the head: the kind enum of
  `quantity.schema.json` reaches the served MCP tool list only in `list_models`' `outputSchema` (two places: the pins'
  and the choice options' `specifications[].kind`), and the resolved responses only in `list_models`
  (`model_registry_view`), as for F2's 14 kinds. The three vocab-v2 items and the version name reach no served schema
  and no resolved response (zero occurrences of `"mu"`, `"lambda"`, `D_ms`, `vocab` in the served list), so
  `without_x17` has nothing of theirs to strip; the c_18 test asserts their absence. With the four kinds stripped the
  served list is `46ab5311...` (SL-18d's `D_17`) exactly and `list_models` is `854fab33...` (`SNAPSHOT_F2`) exactly.
  The previous engineer's "de241b22 -> 7c5cdcb6" was the v17_c3 harness's `_before_f5` view (F8's 0.6 list with the
  X17 kinds still in it), not the served digest. Alternative: none. Reversible by: n/a (a measurement).
- **DECISION X17-WO1-8 (the kind enum's description).** It ended "The last 14 are ADR 0062 D1's (F2-WO1).", false
  once four kinds follow; one sentence is appended, " The 4 after them are R-1101's (X17-WO1).", which `without_x17`
  removes (F2's form). Served `D_18` = `e5c04710...` includes it (without it the served digest would be `90bcb012...`).
  Alternative: leave the description as it was. Reversible by: reverting the schema commit and re-measuring `D_18`
  and `SNAPSHOT_X17`.
- **DECISION X17-WO1-9 (R5).** `tests/test_t07_v17_c3_harness.py` at ec3569d7 (clean detached worktree): 42 passed.
  On the X17 tree before the link: 42 errors, all in the module fixture `served_at_c`, which strips the 0.7 layers by
  `test_t08_w2_surface_digest._before_f5` and found the X17 kinds still in `list_models`. Caused by this work; fixed by
  the chain link (`_before_f8_route` now starts from `_before_x17`). No numerics, no frozen interface.
- **Q1 (not established).** The NSRDS-NBS 10 table was not readable here; the registered Debye values (NH3 1.47, H2O
  1.85, C3H8 0.084) stand and match the record; the table check itself is listed open for the close-out manifest.
- **WO1b acceptance (head 25570b47).** Surface (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`, v17_c3 harness included): 2549 passed, 28 skipped. Touched (`tests/x17`,
  `tests/f4`, F1 builtin identity, F3 lock/rights, f6 structure, f8 v2 route, perf2 reconstruct, m02, m04, x06 MCP
  HTTP and solve policies, t08 b50): 345 passed, 8 skipped (perf2 pack absent), 1 deselected. F0 PASS 9/9.
  `registry_builtin.py --check` clean (eb13fafa). ruff clean on 19 touched files; `mypy` 517 files, no issues.
  `codehealth diff --base main`: DIFF PASS, 2 touched files, debt 15.00 -> 15.00, 0 failures.
