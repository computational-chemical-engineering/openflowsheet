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
