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

## X17-WO2 (S-KG `transport.kinetic-gas-v1`; brief `docs/briefs/LINE07-X17-WO2.md`)

- **DECISION X17-WO2-1 (where the descriptor lives).** The `property_source` descriptor is generated into
  `methods.json` (ADR 0063's table) from `scripts/registry_builtin.py`'s `SOURCES` (id, module, factory attribute),
  read from the module (`SOURCE_ID`, `ITEMS`, `PHASES`, `REQUIRES`, `QUANTUM_FORMULAS`). Payload is X17-A2's
  `{phases, requires, options}`: `phases` [VAPOR, FLUID]; `requires` one row per record id `{id, items, condition}`;
  `options` {}. `provides` the level-0 tokens `vocab:mu:0`, `vocab:lambda:0`, `vocab:D_ms:0`, no `conn:` token (a
  source is not a method); token-level `requires` []; factory `KineticGas`; status `implemented`; implementation set
  the import closure, `methods/transport/kinetic_gas.py` alone. Alternative: a new `transport.json` table (needs a
  discovery change). Reversible by: moving the rows to a new table.
- **DECISION X17-WO2-2 (which item needs which record parameter; §7 says "per item").** `REQUIRES`: T_c, P_c, M and
  `x17.critical_volume` (ρ_r) for every item; `x17.dipole_moment` and, for formula H2/D2/He, Q for μ and λ (λ_i is
  built on μ_i); ω and `ideal_gas_cp` for λ; ω for Đ. So NH3 without a dipole and H2 without Q refuse μ and λ and
  serve Đ (R3 tests). The first missing (component order, then `REQUIRES` order) is named. Alternative: dipole for
  every item (§7's "for every component" read as source-wide). Reversible by: editing `REQUIRES`.
- **DECISION X17-WO2-3 (domain per item).** ρ_r > 0.05 refuses every item (R1); T* outside [0.3, 100] refuses
  `D_ms` only (Lucas and Chung do not read T*; a pure phase has no pair), naming the first pair (i < j) outside, with
  its value and the bound it crosses. A non-finite ρ_r or T* reads as outside. Values are `repr(float)`, bounds
  `repr` of the constants ("0.05", "0.3", "100.0").
- **DECISION X17-WO2-4 (catalogue).** Three codes, the ones S-KG raises: `transport_phase_unsupported(source,
  family)` (not_supported), `transport_out_of_domain(source, variable, value, bound)` (input; the schema allows no
  `gap` on input), `record_parameter_missing(source, component, id)` (input). S-CP's two codes are WO3's. The
  existing `property_not_provided` has args (provider, property), not §7's (item, FAMILY): left to WO3/WO4.
- **DECISION X17-WO2-5 (layering).** `codehealth diff` flagged `methods.transport.kinetic_gas ->
  registry.tokens` (for `Coded`) as a new repo-layers violation. The module returns its own `Refusal(code, params)`;
  the WO3 router maps it to `Coded`. Its codes are in `REFUSAL_CODES` for the MSG G2 scan.
- **DECISION X17-WO2-6 (parameter-set matching).** A set's key matches every component whose InChIKey (or record
  SHA, through `record_shas`) its `match` names, so two components with one InChIKey both get the values (A4's N2
  split); one value stated twice for a component is a `ValueError`.
- **DECISION X17-WO2-7 (PERF-2 reconstruction, instead of a re-pin).** `test_perf2_reconstruct` leaves the new
  descriptor out (`X17_SOURCE`, beside STAB1's trial set, `without_perf2`'s `added`), so `PRIOR_REGISTRY_PIN`
  f77abad1, `WITH_STAB1_REGISTRY_PIN` c62bbb66 and `P0_SNAPSHOT_SHA256` b5d832cf hold unchanged. Alternative:
  re-pin the three (WO1's form). Reversible by: re-pinning.
- **Open (for the reviewer).** (i) Lucas's F_P is undefined for a polar component (μ_r ≥ 0.022) with Z_c > 0.292
  ((0.292 − Z_c)^1.72 of a negative base): NaN would be served; no registered component reaches it, no code was
  invented. (ii) A state whose fractions are all zero gives NaN with a RuntimeWarning (caller error, not checked).
- **WO2 acceptance (head c63fc477, code; this entry docs-only).** `tests/x17` 82 passed: A1 20 states, worst
  4.4e-16 relative (μ, λ); A2 μ_i, λ_i, μ, λ at MX1-MX4 and A3 26 pairs, worst 6.7e-16 (tolerance 1e-10); Đ_ij = Đ_ji
  bitwise (components reversed), Đ(2P) = Đ(P)/2 to 1e-15; A4 bitwise (y = e_1, a zero-fraction sixth component) and
  1e-15 (N2 split 0.3/0.7); A5 Ar 300 and 600 K to 1e-6; R1 ρ_r 0.18437870623 (1e-10) for μ, λ, Đ, NaN values; R2
  LIQUID and SOLID; R3 NH3 dipole, H2 Q (μ, λ refused, Đ bitwise served), CH4 c_p (λ refused, μ and Đ bitwise
  served); E4 Herning-Zipperer graded `failure` of A2 at MX1-MX4. B1 (not gated) `verified`: worst μ 7.388 %, λ
  nonpolar 8.248 %, λ polar 30.98 % (bands 8, 10, 35 %; registration C26 7.39, 8.25, 30.98). §9 speed (reported):
  MX4, 10⁴ states in one batch 15.8 ms median (1.58 µs per state); one state 0.66 ms (loaded host). Surface
  (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) 2549 passed, 28 skipped;
  touched (x17, f4, F1 builtin identity and legacy builtins, F3 lock rights, f6 structure, f8 v2 route, perf2
  reconstruct, m02, m04, x06 MCP HTTP and solve policies, t08 b50, msg engine, doc pages) 774 passed, 8 skipped
  (perf2 pack absent), 1 deselected. F0 PASS 9/9. `registry_builtin.py --check` clean, 96 descriptors, a3307b87.
  `msg_catalogue.py check` PASS (502 entries). ruff clean on touched files; `mypy` 519 files, no issues.
  `codehealth diff --base main`: DIFF PASS, 4 touched files, debt 15.00 -> 15.00, 0 failures.

## X17-WO3 (S-CP `transport.coolprop-v1`, per-(item, family) routing; brief `docs/briefs/LINE07-X17-WO3.md`)

- **DECISION X17-WO3-1 (`property_not_provided`, X17-WO2 question 2).** The catalogued code keeps its params
  (provider, property); an unrouted (item, family) is the cell `property_not_provided(<method id>,
  <item>@<FAMILY>)`, the property spelled as an `assign` key. No catalogue or frozen-interface change.
  Alternative: §7's (item, FAMILY) params (a change to an existing code's params: the brief's STOP). Reversible by:
  `compose._route`'s one line and R4's two tests.
- **DECISION X17-WO3-2 (history independence).** Each state is evaluated on a fresh `AbstractState("HEOS", fluid)`
  with the phase imposed, so a value never depends on what was evaluated before it (tested: a batch, the batch
  reversed and each state alone bitwise). Cost measured (NH3 liquid, CP3): 105 µs fresh against 15 µs reused.
  Alternative: one state per (fluid, family), reused. Reversible by: `CoolPropTransport._coolprop`.
- **DECISION X17-WO3-3 (one-component phase).** A state is one-component when exactly one fraction is nonzero, so a
  pure stream of a multi-component flowsheet is served (bitwise equal to the one-component list); two or more
  present is `transport_mixture_unsupported(source, FAMILY)`; none present is a `ValueError` (caller error).
- **DECISION X17-WO3-4 (CoolProp finds no state; OPEN for the reviewer).** §7 has no S-CP code for it. CoolProp
  raises for an imposed phase with no root (water VAPOR at 298.15 K, 1 atm; NH3 VAPOR at 239 K, 15 MPa; H2 VAPOR at
  10 K) and for a fluid without a model. The latter is `transport_component_unsupported` (the fluid JSON's
  `TRANSPORT` keys, per item: H2S and cyclohexane have μ but no λ); the former, or a non-finite value, is
  `transport_out_of_domain(source, state, "(T K, P Pa)", "the <FAMILY> branch of CoolProp <fluid>")`. No new code;
  the entry's `why` gains one sentence and an example. Alternative: a dedicated code. Reversible by: one helper.
- **DECISION X17-WO3-5 (`BUILT_SOURCES`).** The two source ids are named in `compose.py` as strings, not imported,
  so the transport modules stay out of the composed methods' implementation sets and `COMPILER_MODULES`.
- **DECISION X17-WO3-6 (a bare `assign` key).** `<item>` applies at each family where its source serves the item;
  elsewhere the family routes as unassigned. A key whose source serves the item at none of its families, an item no
  source provides, or a family the method has no phase of is a `ValueError`, checked before routing. Order: the
  vocabulary's items, then VAPOR, LIQUID, FLUID, SOLID; the families in play are the method's `phase_models`.
- **DECISION X17-WO3-7 (descriptor without `phases`; f4 test).** A source without `phases` serves every family of
  the method. `test_e_f4_6`'s conflict is now `h@VAPOR` (Amendment X17-A2's spelling), not F4-WO2-5's `h`.
- **DECISION X17-WO3-8 (shared results).** `Refusal` and `Served` moved to `methods/transport/results.py`
  (re-exported by `kinetic_gas`); S-KG's implementation set gains it. No numeric change (tests/x17 bitwise).
- **DECISION X17-WO3-9 (S-CP descriptor).** `pip_extra` `coolprop` (`OPTIONAL_DEPENDENCY`); payload `phases`
  [VAPOR, LIQUID, FLUID], `requires` [] (the fluid is named by CAS); the generator reads `QUANTUM_*` only where a
  module has them (S-KG's descriptor bytes unchanged). Construction raises `ImportError` without CoolProp and
  `RuntimeError` for a build other than 8.0.0 at gitrevision ae81610e (what the exposure does then is WO4's).
  `as_coded` maps a source `Refusal` to `Coded` (X17-WO2-5).
- **X17-WO3-10 (identity; proof and re-take).** `compose.py` is in `COMPILER_MODULES` and in the four composed
  methods' implementation sets. Head 62968c87 against 36658eab (detached worktree): F5 direct cold, c1, c2: of 1 779
  dumped fields (x hex, outcome, status, certificate) only `model_version` differs (1 each). PERF fresh: x_sha256,
  outcome, verification status, checks_sha256, refusal code equal in 4 of 4; flashes (point, result) equal (6, 6, 0,
  8); counts differ only in wall times; F4 unmoved. FB-04: 9 of 9 x, outcome, r0 equal; moved: compiler row, data
  lock, the sides' rows, composed.iapws95 implementation 6c7f424f -> 37a7c0f4, model_version, structural digest.
  Re-pinned with this cause: `COMPILER_SHA256_PIN` c088e230 -> 17feda87; registry a3307b87 -> 8fd8f647 (also the S-CP
  descriptor and S-KG's module list); PERF-2 reconstruction (both sources left out) `PRIOR_REGISTRY_PIN` f77abad1 ->
  4b11c9b9, `WITH_STAB1` c62bbb66 -> 3fda2e5b, P0 snapshot b5d832cf -> 83ac9871 (the composed methods'
  `self_sha256`); `X17_MOVED` F1 a041a302 -> a98b7f8e, F5D 94a18b3a -> ec5be9aa; message catalogue 8ece7c03 ->
  9e9fe651 (two S-CP codes); descriptor count 96 -> 97.
- **Open (not WO3's).** `ruff check .` reports 104 findings and `ruff format --check .` two files, all in
  `docs/derivations/scripts/x17_oracle.py` and `x17_reference.py` (specifier commit 692663e2); identical at
  36658eab; CI will fail on them until fixed. X17-WO2 question 1 (Lucas F_P) left to the reviewer.
- **WO3 acceptance (head 62968c87, code; this entry docs-only).** `tests/x17` 111 passed (A6: CP1-CP7 μ and λ worst
  relative 0.0, tolerance 1e-9; CP3/CP4 μ ratio 32.09; R2, R4, R5 codes exact). Touched (x17, f4, F1 builtin identity
  and legacy builtins, F3 lock rights, f6 structure, f8 v2 route, perf2 reconstruct, m02, m04, x06 MCP HTTP and solve
  policies, t08 b50, msg engine, doc pages): 803 passed, 8 skipped (perf2 pack absent), 1 deselected. Surface
  (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) 2549 passed, 28 skipped. F0
  PASS 9/9. `registry_builtin.py --check` clean, 97 descriptors, 8fd8f647. `msg_catalogue.py check` PASS (504
  entries). `mypy` 521 files, no issues. ruff clean on every touched file (tree: the open item above).
  `codehealth diff --base main`: DIFF PASS, 7 touched files, debt 33.00 -> 30.00 (compose.py 18 -> 15), 0 failures.

## X17-WO4 (exposure of the transport items; lint debt of the X17 scripts; brief `docs/briefs/LINE07-X17-WO4.md`)

- **DECISION X17-WO4-1 (lint debt, step 0).** `ruff format` on `x17_oracle.py` and `x17_reference.py`; B905
  `zip(..., strict=True)` (three); three long lines wrapped by hand (a docstring line, a comment, the claims
  f-string through a local `claims`); N803, N806, N817 waived for the two files by a per-file-ignores entry in the
  SYN-001 form (physical symbols T, P, M, Tc, FP, FQ, ...; CoolProp's module as `CP`), not renamed. Proof:
  `x17_reference.py --check` PASS (27 claims) and `x17_oracle.py --check` PASS (chemicals 1.5.2, scratch venv),
  before and after; `benchmarks/x17/*.json` sha256 unchanged (oracle-chemicals 689ea556..., oracle-inputs
  701e4259..., reference b15d54df..., x17-transport-v1 f0b3987c...). Whole tree: `ruff check .` and
  `ruff format --check .` clean. Alternative: rename to snake case. Reversible by: reverting fa0e5803.
- **DECISION X17-WO4-2 (which sources the stream table routes through; OPEN for the design lane).** A revision
  declares no `sources` or `assign` (ADR 0063 D5's method set has them; neither the v1 nor the v2 revision schema
  carries them yet), and decision 4 gives the request only a boolean. The table therefore routes by D3's rule over
  the fixed stack `(transport.coolprop-v1, transport.kinetic-gas-v1)` with `assign = {mu: S-CP, lambda: S-CP}`
  (bare keys, X17-WO3-6): μ, λ to S-CP at VAPOR, LIQUID, FLUID; Đ to S-KG at VAPOR, FLUID; Đ at LIQUID and every
  item at SOLID `property_not_provided(<provider>, <item>@<FAMILY>)`. Reason: reference correlations for the pure
  streams decision 1 names (steam, product NH3, N2, CO2) and a typed `transport_mixture_unsupported` for a gas
  mixture's μ, λ rather than S-KG's value; measured: TH-C1's steam is served by S-CP, while under R4's
  `{mu@VAPOR, lambda@VAPOR: S-KG}` it is refused (`record_parameter_missing(…, H2O, critical_temperature)`: the
  s05 water record has no critical constants). Cost: S-KG's μ and λ are not reachable from the table. Tested equal
  to `compose.route_items` on `composed.pr-c1-v1`. Alternative: R4's assignment (S-KG for VAPOR and FLUID), or a
  request member or revision `sources`/`assign` (an interface change: the design lane's). Reversible by:
  `stream_transport.ASSIGN` (one constant) and `test_the_routing_is_compose_route_items_with_the_stack_and_assignment`.
- **DECISION X17-WO4-3 (HTTP query boolean).** `GET /v1/jobs/{job_id}/stream-table?transport=true`: the HTTP
  binding read query values as JSON numbers under a numeric member and as strings otherwise, so `true` would be
  the string `"true"` and refused by the schema. A query value under a member the request schema declares
  `boolean` is now that boolean when its text is `true` or `false` (anything else stays a string for the schema to
  refuse). Inert for every other operation: no other GET operation has a boolean member (measured over
  `OPERATIONS`). Alternative: a string member `"true"`/`"false"` (not decision 4's `bool`). Reversible by: the
  HTTP commit (`bindings/http.py` `_query_value`).
- **DECISION X17-WO4-4 (a source that cannot be built).** Its cells are refused with existing registry codes:
  `dependency_missing(transport.coolprop-v1, coolprop)` without CoolProp, `factory_unavailable(property_source,
  transport.coolprop-v1)` for another CoolProp build (S-CP raises `RuntimeError`, X17-WO3-9). No new code. A phase
  whose properties are blocked (failed flash, refused `Tsat`) carries that same `absent` reason in every cell.
- **DECISION X17-WO4-5 (cell shapes and the printed forms).** `mu`, `lambda`: one cell; `D_ms`: a list of cells,
  one per pair i < j in the **declared** component order, each with `pair: [a, b]` (S-KG's value is symmetric,
  C5). A cell is `{value, unit, kind, source}` or `{refused, params}`. The text form prints one row per item (and
  pair) and phase family after `phases` (`mu[VAPOR] [Pa s]`), a refusal as `-` with its footnote; `json` carries the
  objects; `csv` keeps ST's fixed columns (a table without `transport` prints byte-identically in all three).
- **X17-WO4 open items (not this WO's to decide).** (1) ADR 0019 Amendment 20 says "The served MCP tool list does
  not move"; decision 4 and E2 say it moves by one input property, and it does (`e5c04710...` -> `0b168aaa...`):
  the amendment's sentence wants a design-lane correction. (2) The `x17-transport-v1` parameter set is not package
  data (`resources.PACKAGED`), so an installed wheel without the checkout refuses S-KG's cells
  `record_parameter_missing`; shipping it (symlink, `PACKAGED`, `pyproject` package-data, NOTICE for NSRDS-NBS 10)
  is close-out scope.
- **DECISION X17-WO4-6 (code health: a +0.10 rise over the touched files).** `codehealth diff --base main` at
  df97b21e: 17 touched files, debt 67.20 -> 67.30 (compose.py 18 -> 15 from WO3; contract.py 4 -> 5,
  local.py 4 -> 5, stream_table.py 4 -> 5, artifact_service.py 0.2 -> 0.3; stream_table_format.py and the new
  stream_transport.py at their base and 5 -> 0 after the split commit df97b21e). The rises are parameter counts:
  `Inspection.get_stream_table`/`LocalApplication.get_stream_table` 7 (the facade's convention, one keyword per
  request member, as `display_units` was added; decision 4 names the keyword) and `stream_table.build` 8 (the
  `transport` flag). Paydown item: a facade-wide request object for projection reads (an interface change: ADR,
  not this WO). Reversible by: n/a (forced by the frozen interface).
- **WO4 acceptance (head df97b21e; this entry docs-only).** Step 0: `x17_reference.py --check` PASS and
  `x17_oracle.py --check` PASS, JSON sha256s equal (X17-WO4-1); whole-tree `ruff check .` and
  `ruff format --check .` clean. Battery at 250f0864 (tests/x17, test_st_*, test_x04_stream_table,
  test_x06_mcp_http, test_m04_study_job, test_f1_builtin_identity, test_t07_*, test_t08_w2_*,
  test_m07a_surface_chain): 2842 passed, 31 skipped, 1 failed (`test_x17_link_c_18_is_x17s_strip_and_digest`:
  R-1101 lacked the new `D_18`; registered, then that file 51 passed). At df97b21e: tests/x17 + F1 builtin
  identity + surface digest + description reviews 146 passed; stream-table suites 69 passed, 2 skipped. E1
  (TH-C1, S-CP cells bitwise at the stored state, S4 VAPOR and LIQUID), E2 (TH-C1 `transport=False`
  `c8a8bfac…` = main's; served list moves only by `transport`, `without_x17` restores `46ab5311…`), E3 (bundle
  bytes, state, certificate unchanged) pass. Served digest `D_18` e5c04710 -> 0b168aaa (cause: the input property;
  no description text moved, description reviews green). F0 PASS (M1 50/50 ... M9 42/42). `registry_builtin.py
  --check` clean, 97 descriptors, 8fd8f647 (unmoved). mypy 522 files, no issues.

## X17-WO5 (close-out: the parameter set as package data, manifest, harvest; brief `docs/briefs/LINE07-X17-WO5.md`)

- **DECISION X17-WO5-1 (how the record ships; ruling LINE07-X17-WO5-R1).** As the Wilson and S05 sets ship: a link
  `src/openflowsheet/_data/benchmarks/x17/x17-transport-v1.json` to `benchmarks/x17/x17-transport-v1.json`, an entry
  in `resources.PACKAGED`, a `_data/...` line in `pyproject.toml` package-data. `stream_transport` already reads
  the set through `legacy.available_bytes` (packaged copy first, else the checkout), so no reader changed;
  `tests/x17/conftest.py` keeps reading `benchmarks/x17/`, the same bytes through the link. sha256 before and after
  `f0b3987c716028ee6a17359ad6226ae4c14915e6ec443bce1bba4c6c2122d7d0` (equal; `tests/x17/test_x17_wo5.py` pins it and
  checks the packaged read against the repository file). `tests/test_t08_w4_package_data.py` 17 -> 18 packaged
  files. NOTICE gains the section "Third-party data: the X17 transport parameter set" (CoolProp critical volumes,
  MIT, Bell et al. 2014; NSRDS-NBS 10, a US Government work; the zero dipole moments by symmetry; Lucas 1981 as given
  by Poling et al. 2001). The CoolProp string is written "the CoolProp library, version 8.0.0" because
  `test_v03_wilson_ship` requires "CoolProp 8.0.0" once in NOTICE. The wheel's file-by-file build check (T08.A43)
  was not run here (no wheel built); the installed-package route is the same `packaged()` read.
- **DECISION X17-WO5-2 (where `PACKAGED` enters `registry_sha256`; the registered re-pin).** `openflowsheet/resources.py`
  is in the import closure of the four composed methods (`composed.coolprop-heos-v1`, `composed.iapws95-v1`,
  `composed.pr-c1-v1`, `composed.wilson-ig-v2`), whose implementation set is that closure (ADR 0060 D3,
  `scripts/registry_builtin.py` `import_closure`), and in `structure_v2.COMPILER_MODULES`. Measured: building the
  registry at 62d63a0b and at the head, exactly those four entries' (descriptor, self) digests differ, of 97; the eight
  table digests (`tables.sha256`) and `methods.json` bytes are unchanged (the implementation hash is computed at
  load). Hence one edit of `resources.py` moves: `registry_sha256` 8fd8f647 -> bda5e3a2; `COMPILER_SHA256_PIN`
  17feda87 -> 20810088; `PRIOR_REGISTRY_PIN` 4b11c9b9 -> a95574e5, `WITH_STAB1_REGISTRY_PIN` 3fda2e5b -> f884e42b,
  `P0_SNAPSHOT_SHA256` 83ac9871 -> 26db03eb; `X17_MOVED` F1 a98b7f8e -> 338db23f, F5D ec5be9aa -> b8c84579. The earlier
  attempt's 6354d2eb was taken at a different text of `resources.py` (its comment lines; not reproduced); the digest
  hashes comments (ADR 0060 D3), so the value is a function of the final text of `resources.py`. Pre-1.0 policy
  re-pin, cause "X17-WO5 package data, resources.py PACKAGED". No other digest (F0, surface, records, certificate
  `x`) moved.
- **X17-WO5-3 (proof against 62d63a0b).** PERF count mode (`benchmarks/perf/run.py --mode count --pilot`) in a clean
  detached worktree at 62d63a0b and at the head: F1 cold, F1 replay, F4 cold, F5 cold, F5D cold, and the F5 warm
  process's base, c1, c2 solves (eight solves in all): `x_sha256`, outcome (CONVERGED or exact_replay:MATCH),
  `verification_status`, `checks_sha256`, `refusal_code`, `solve_path` and the Newton counters equal in every one;
  only `certificate_sha256`, `certificate_canonical_sha256` and `structural_sha256` differ (cause: the compiler row
  and the composed methods' implementation digests, `model_version`; F4 legacy unmoved). F0 PASS 9/9 at the head.
- **DECISION X17-WO5-4 (README).** README.md has no "current restrictions" section; its Status table and prose
  describe the released 0.6.0 and `tests/test_readme_current.py` pins them to the release, so an unreleased feature is
  not added there (REL060's K3 rewrites it at the release). The restrictions are in CHANGELOG "Unreleased" and in
  `docs-site/guide/limitations.md` ("Known limitations"). Alternative: a README sentence now. Reversible by: one
  paragraph.
- **DECISION X17-WO5-5 (manifest and harvest).** `evidence/X17/874acc1cb26b86586ecb3a60f927eae9fccd368d/manifest.json`,
  status `tested`, `review` pending; its eight limitations are classed P in `benchmarks/t08/support_envelope.yaml`
  (checks all pass, so no check rows), `HARVEST_SIZE` moves (132, 1346, 193) -> (133, 1354, 193), comment line citing 874acc1c, `docs/support-matrix.md`
  re-emitted.
- **X17-WO5-6 (surface acceptance; one test registered).** The surface suites (`tests/test_t07_*.py`,
  `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) at 0c347cb2: 2548 passed, 28 skipped, 1 failed:
  `tests/test_t08_w2_inventory.py::test_a32_no_third_party_data_in_the_sdist_or_the_wheel` found the new package-data
  file in the sdist and wheel as unattributed third-party data (it passed in two earlier selections of mine, at the
  commit before and after the NOTICE edit; why is not established, the `built` fixture may have reused artifacts
  built before the file existed). Registered at 874acc1c (test only): the file joins `ATTRIBUTED_DATA` with its sha256 and
  `X17_ATTRIBUTION` (four NOTICE citations), with the two controls the other attributed files have (the NOTICE before
  X17's section, 10187 bytes, and a changed byte); the test then passes (23 passed), as do the release-candidate,
  wheel and package-data tests that name packaged files (452 passed, 2 skipped). No check was relaxed. The evidence
  directory is 874acc1c; its sources equal 0c347cb2's, so F0, the registry digest and the PERF proof above stand.
- **Open items carried to the reviewer (not this WO's to decide).** ADR 0019 Amendment 20's sentence on the served list
  (X17-WO4 open item 1); X17-WO4-2 (routing: mu and lambda to S-CP in the stream table); Q1; the rights rows' design-lane
  check; the code-health +0.10 (X17-WO4-6). `codehealth diff --base main` at the head: 18 touched files, debt 67.20 ->
  67.30, the WO4 rise only (this WO touches no function: `resources.py` gains a tuple entry).

## X17-FIX (fix round after the review: M1, S1-S3, N1; brief `docs/briefs/LINE07-X17-FIX.md`, part 1)

Review `docs/reviews/X17-review.md` (883ab7bb). M2 (routing) and ruling 5 (ADR 0019 Amendment 20 sentence) wait
for the card `ofs-line07-x17-routing` (part 2). Commits bde22f3b (M1), 99d7fc2e (S1), 3694c2f0 (N1 and S1
catalogue), 589ec6fe and 09e4ef56 (S2).

- **DECISION X17-FIX-1 (M1, the refusal of an unavailable record file).** Outside a checkout `cells_for` gives
  every cell a source would serve `data_unavailable(<sha>)`, `<sha>` the committed legacy index's SHA of the
  first component's record (provider order) in the revision's record file: the record the importer gives in a
  checkout (the test checks it equals `import_file`'s `record_sha256`). An existing code whose `why` names the
  case ("Some of those come only with a source checkout, not with an installed package"); `property_not_provided`
  cells (no source serves the item) are unchanged. Rejected: `dependency_missing(<source>, records:<file>)` (its
  action tells the user to `pip install` an extra that does not exist), `record_parameter_missing` (one parameter,
  not a file), a new code (a catalogue change for a case an existing code covers), packaging the files (moves the
  inventory pins; the larger change). Affected record files: syn001, l01, s07, x08 and s10's verification records
  (not in `resources.PACKAGED`). Reversible by: the branch in `cells_for`.
- **DECISION X17-FIX-2 (S1, ruling 1).** As ruled: `_fp_undefined = polar & ~(z_c <= 0.292)`; for `mu` and `lambda`,
  after the missing-parameter check, `transport_out_of_domain(transport.kinetic-gas-v1, critical_compressibility,
  repr(Z_c), "0.292")` for the first such component at every fraction; `D_ms` unaffected. Beyond the ruling: such a
  component's F_P base is 0 instead of NaN (a negative base to 1.72 raised a RuntimeWarning at every build); it is
  refused, so no served value changes (`tests/x17` 122 passed, A1-A6 unchanged). Alternative: keep the NaN and the
  warning. Reversible by: one `np.where` mask. Re-pinned with cause (S-KG's descriptor hashes `kinetic_gas.py`):
  `registry_sha256` bda5e3a2 -> 43a889ee; no table moves.
- **DECISION X17-FIX-3 (catalogue).** N1's wording verbatim ("…or a state on the phase's own branch, or assign them
  to another source"); S1's `why` sentence and one example. Catalogue sha 9e9fe651 -> 37ac818f, re-pinned in the
  two `message_entry` fixtures (`t07_schema_fixtures.py --write`; every other fixture "same");
  `docs-site/messages/refusals.md` regenerated.
- **DECISION X17-FIX-4 (S2's bundle).** M02's registered C1 flash (`m01`, `pr-c1`) solved in the test at 10 bar with
  the flash at 240 K and the component set declared CH4, NH3, H2, Ar, N2 (provider order H2, N2, NH3, Ar, CH4): two
  vapour phases inside S-KG's domain, 20 valued Đ cells, pairs reversed between the orders; each Đ cell's column comes
  from `KineticGas.pairs`, not from `stream_transport`. μ and λ are compared with the source `routes()` names, so M2
  changes the routing, not the test's form. Falsifier: mapping pairs through the declared order fails it (the
  two-component test passes it). Not a registered corpus revision (that would move F0). Alternative: X09's let-down
  once merged. Reversible by: the fixture.
- **DECISION X17-FIX-5 (manifest, S3).** A new manifest at 09e4ef56 supersedes 874acc1c's (kept, as every package
  keeps its superseded manifests). B1's result is `not_applicable` with the outcome word `verified` (registration §9)
  in its text: the schema's enum (pass, fail, unsupported, not_applicable) has no `verified`, and B1 is reported, not
  gated. Alternative: an enum change (a schema ADR). E2 cites the unchanged ST suites; P1 claims the package data only,
  and the installed-package read is P2 (M1, checkout hidden), not an installed wheel run. Q1's limitation carries
  ruling 4's bound.
- **Identity.** No `COMPILER_MODULES` file is touched (the compiler digest does not move); F0 PASS at 589ec6fe (M1
  50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). Moved: `registry_sha256` (X17-FIX-2), the catalogue
  sha (X17-FIX-3), the harvest (X17-FIX-5).
- **Acceptance (589ec6fe; 09e4ef56 differs by one test annotation, `tests/x17` re-run there).** `tests/x17` 122
  passed; `tests/f4` 150 passed; `tests/test_f1_builtin_identity.py` 6 passed; `registry_builtin.py --check` clean,
  97 descriptors, 43a889ee; `doc_pages.py --check` up to date; `msg_catalogue.py check` PASS (504 entries); `test_msg_*`
  and `test_doc_pages` 206 passed, 3 xfailed (at 3694c2f0); `ruff check .` clean, `ruff format --check .` 1644 files;
  mypy on the four touched files: clean but `tests/x17/test_x17_exposure.py:34` import-untyped `corpus_identity`, as at
  883ab7bb. `codehealth diff --base main`: 18 touched files, debt 67.20 -> 67.30, the X17-WO4-6 rise only (neither
  `stream_transport.py` nor `kinetic_gas.py` rises).

## X17-FIX part 2 (M2 routing per card `ofs-line07-x17-routing` A; ruling 5; brief `docs/briefs/LINE07-X17-FIX2.md`)

Card A signed 2026-12-18T00:59:55Z (VERIFIED by the orchestrator). ADR text in 5f5272eb: ADR 0068 X17-A3 gains the
card's sentence verbatim; ADR 0019 Amendment 20's tool-list sentence is replaced by ruling 5's text verbatim
(registration decision 4's "(one input schema)", the same omission, is not in the card's action and is left).

- **DECISION X17-FIX-6 (M2, the table's default routing).** `stream_transport.route(item, family, present)`, with
  `present` the count of nonzero mole fractions of the phase (S-CP's own one-component rule, X17-WO3-3): Đ -> S-KG at
  VAPOR, FLUID, else no source; μ, λ of a VAPOR or FLUID phase with `present != 1` -> S-KG; otherwise S-CP at the
  families it serves (VAPOR, LIQUID, FLUID), SOLID no source. No fallback on a refusal: a pure fluid with no CoolProp
  CAS match is S-CP's `transport_component_unsupported` (tested with S-KG parameters available for it). The card's
  sentence is silent on a LIQUID mixture; read as the reviewer's "LIQUID and Đ stay as they are": it stays with S-CP
  and is refused `transport_mixture_unsupported` (no LIQUID cell changes). Alternative: `property_not_provided` for
  it. `ASSIGN`, `_SERVED` and the test holding `_route` equal to `compose.route_items` are removed (review N3: the
  rule is the table's own documented default, not D3's). Reversible by: `route()`.
- Cells moved (output only, no pinned digest): every μ, λ of a multi-component VAPOR or FLUID phase, from S-CP's
  `transport_mixture_unsupported` to S-KG's value or refusal. `registry_sha256` 43a889ee held (no descriptor hashes
  `stream_transport.py`); not in `COMPILER_MODULES`, so the compiler digest does not move.
- **DECISION X17-FIX-7 (manifest re-take).** A new manifest at 93f58df0 supersedes 09e4ef56's (kept). E1 names the
  routed sources (the m02 bundle's flash liquid is NH3 alone, so S-CP's); new check R7 (M2, card A); limitations 0, 3,
  4 and 7 rewritten (routing done; Amendment 20 corrected, registration decision 4's omission left; part 2 moves no
  pin). Harvest: eight limitation rows and the B1 row, class P; `HARVEST_SIZE` (134, 1362, 194) -> (135, 1370, 195).
- **Acceptance (93f58df0).** `tests/x17` 123 passed; `tests/f4` 150 passed; F0 PASS (M1 50/50, M2-M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin.py --check` clean, 43a889ee; `test_f1_builtin_identity`
  6 passed; `doc_pages.py --check` up to date; `test_doc_pages`, `test_m02_schemas`, `test_m04_study_job` 36 passed;
  `ruff check .` clean, `ruff format --check .` 1644 files; mypy (pyproject list) no issues in 522 files;
  `codehealth diff --base main`: 18 touched files, debt 67.20 -> 67.30 (X17-WO4-6 only).

## X17-mergemain (build lane, opus-engineer, 2026-12-21; wp/X17 59e389f7 + main 2d019182, base 1698d8b9)

Brief `docs/briefs/LINE07-X17-mergemain.md`. Merged `main` at 2d019182 (F6GAP merged; main's later f9fb6b75 only adds
the brief). 33 conflicted paths; generated and pinned values regenerated, never hand-merged.

- **DECISION X17-MM-1** Text conflicts are unions in append-only order, main's side first (PRISMA-MM-1's method):
  CHANGELOG (X11's restrictions, X09's and PrISMa's sections, then X17's), ADR 0019 (Amendment 19, X11, then
  Amendment 20, X17), ADR 0062 (PRISMA-A2 then X17-A1), ADR 0063 (PRISMA-A3 then X17-A2), the decision register
  (R-1105..R-1128 then R-1100..R-1104; no heading number twice, grep), `refusals.yaml` (main's entries then X17's four
  transport refusals), `support_envelope.yaml` rows, `pyproject.toml` per-file ignores (PrISMa's generator then X17's
  two). Quantity kinds (`units/__init__.py`'s three tables, `schemas/units.json`, `quantity.schema.json`'s kind enum):
  PrISMa's three then X17's four; the enum description keeps both sentences in that order
  (`... (PRISMA-WO3). The 4 after them are R-1101's (X17-WO1).`), so `without_x17` then `without_prisma` strip them as
  suffixes. Alternative: X17 first (breaks main's enum and every PrISMa pin). Reversible by: reordering text only.
- **DECISION X17-MM-2** Surface chain (R-1072's merge-order rule): X11 keeps c_18, PrISMa c_19, exactly as on main;
  X17's link becomes **c_20** (register label R-1101 kept) onto PrISMa's c_19. Measured on the merged tree: served
  `D_20` = 724a4809; minus `without_x17` 9724cb2a (= main's `D_19`); then minus `without_prisma` eff1f10a (= `D_18`);
  then minus `without_x11` 46ab5311 (= `D_17`). The strips do not commute here (PrISMa's and X17's kinds append to the
  same enum, so `without_prisma` on the served list leaves it unchanged); every `_before_*` helper and strip chain takes
  X17's additions out first (`test_t08_w2_surface_digest.py`, `test_m07a_surface_chain.py`, `test_x06_mcp_http.py`,
  `test_t07_w5e_application_results.py`, `test_m02_schemas.py`, `test_m04_study_job.py`, `scripts/m07a_rc.py`). The
  chain test's counts are each one more than main's (one more link); X17's link and control tests become
  `test_x17_link_c_20_*` and `test_x17_control_c_20_*` onto L18. `SNAPSHOT_X17` (`list_models`) re-taken over
  `SNAPSHOT_PRISMA`: c75074f7 -> c638b956; with X17's additions removed it is `SNAPSHOT_PRISMA`'s 7e52d1e4. R-1101's
  register entry gains one sentence recording c_20, `D_20` and `D_19` (the chain test reads both digests from it).
  ADR 0019 Amendment 20 keeps its accepted text ("c_18", `0b168aaa…`) verbatim; the renumber lives in R-1101, the
  chain and the tests. Alternative: amend Amendment 20's sentence (design lane; not in this brief). Reversible by: a
  one-sentence note in Amendment 20.
- **DECISION X17-MM-3** `test_f8_v2_route.py`: main's restore helpers (`FB04_DATA_LOCK_BEFORE_X10G`,
  `FB04_IAPWS_DESCRIPTOR_BEFORE_X10G`, `FB04_IAPWS_SELF_BEFORE_W3S3`) are kept; X17's `*_BEFORE_X17` constants held the
  same three base values (aececa47, f1b63c05, 1b6c459e), so restoring the pre-X10G values undoes both sides' moves; a
  comment names X17-WO1's. `test_f3_lock_rights.py`: 15 rows (main's 11, then X17's four whole-source rows at
  `rows[11:]`). `test_f1_legacy_builtins.py`: 99 descriptors (W3's 96, 97, then X17's 98, 99).
- **DECISION X17-MM-4** Derived values regenerated: `scripts/registry_builtin.py --write` (`methods` table a4994767,
  `registry_sha256` **7485945a**; b3c3d6be on main; every other table came out of git's merge as the generator writes
  it); `scripts/t07_schema_fixtures.py --write` (the four capability fixtures' descriptor and self digests, the two
  message fixtures' catalogue sha256 57a2a97d); `scripts/t08_support_matrix.py --emit` (`--check` 0 problems).
  `test_perf2_reconstruct.py`: `X17_SOURCES` joins W3's units in the left-out set; `PRIOR_REGISTRY_PIN`
  1134d5d6 (main) / a95574e5 (X17) -> 817b5dd0, `WITH_STAB1_REGISTRY_PIN` 47375d80 / f884e42b -> a8336435,
  `P0_SNAPSHOT_SHA256` 5f1ec715 / 26db03eb -> 50e24881 (each measured by the test; both parents' histories kept in
  the comments).
- **DECISION X17-MM-5** Ride-along (brief): registration decision 4's "(one input schema)" replaced by the full
  statement of the move, as ruling 5 replaced ADR 0019 Amendment 20's sentence (`docs/derivations/X17-registration.md`
  section 1, item 4); the review's line 114 and X17-FIX part 2's note stay as historical record.
- **DECISION X17-MM-6** Identity re-pin, once: `COMPILER_SHA256_PIN` 20810088 (wp/X17) and 4884c0fb (main) ->
  **76f2c644** (`tests/f6/test_structure_v2.py`, both parents' histories kept). Hashed modules X17 edited:
  `methods/compose.py`, `methods/vocabulary.py`, `resources.py`, `units/__init__.py`; main edited 24, of which only
  `units/__init__.py` is shared (both sides add kinds, unioned). `MERGE_X17_MOVED` (first in `CERTIFICATE_MOVED`, so
  each key resolves to the merged tree's value): F1 cold/replay **ab7e9675**, F5D **b74a4bc7**; X17's own `X17_MOVED`
  (338db23f, b8c84579) kept as history in the chain after `X10G_MOVED`.

### X17-MM identity

PERF count pilot (`benchmarks.perf.run --mode count --pilot`, thread pins 1) at main 2d019182 (detached worktree
`.claude/worktrees/x17-mm-main`) and on the merged tree, 43 samples each (logs `~/.cache/line07/x17mm-pilot-*.log`,
out `~/.cache/line07/x17mm/{main,merged}`). Leaf by leaf: 2006 equal, 830 timing/host/path leaves, 85 differing, all
digests: `certificate_sha256` (22), `certificate_canonical_sha256` (22), `bundle_certificate_sha256` (21),
`structural_sha256` (20). `x_sha256`, `checks_sha256` (values and reasons), outcome, verification status, solve path,
refusal code, route message, Newton counters and boundary calls equal in all 43 (559 key fields compared, 0 differ);
`--compare-counts`: "PASS count identity files=15 differing=-". Moved: F1 (cold, warm, replay) c9fa29e7 -> ab7e9675,
F1 c1 8b272a6c -> 16cd6d0c, c2 31ba915c -> c9c7307a; F5 31320d74 -> c3f3a0ce (c1, c2 likewise); F5D e3910dfe ->
b74a4bc7; S1-U10..U100 each. Unmoved: F2, F3, F4 (legacy_eo de76bd51). Cause of every move: `model_version`, through
`compiler_sha256` and the composed methods' descriptor and implementation digests (X17's `vocab-v2`, `compose.py`,
`resources.py`) over main's. No x, value, check, reason or outcome differs: no STOP. F0 PASS (M1 50/50, M2 61/61, M3
61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42), unmoved.

### X17-mergemain gates (merged tree, before the merge commit; serial, thread pins 1)

`HARVEST_SIZE` measured **(145, 1437, 198)** = main (142, 1413, 196) + X17's delta (3, 24, 2), as the brief predicted.
`tests/x17` 123 passed (123 before). `tests/x17 tests/x09 tests/x11 tests/prisma tests/w3` 757 passed, 1 xfailed.
`tests/f4 tests/f5 tests/f6` 1668 passed, 1 skipped, 14 xfailed (main's 13 + 1). Surface: `tests/test_t07_*.py
tests/test_t08_w2_*.py` 2507 passed, 28 skipped. Every conflicted test file with `test_m07a_surface_chain`,
`test_x06_mcp_http`, `test_doc_pages`, `test_f1_builtin_identity`, `test_t08_w2_support_envelope`, `test_msg_*`: 446
passed, 8 skipped, 3 xfailed. F0 PASS (as above). `registry_builtin.py --check` clean, 99 descriptors, 7485945a;
`doc_pages.py --check` up to date; `t08_support_matrix.py --check` 0 problems; `x17_reference`, `x10g_reference`,
`prisma_reference`, `x11_reference` `--check` PASS; whole-tree `ruff check .` clean, `ruff format --check .` 1744
files; `mypy` (pyproject list) no issues in 539 files. No conflict marker (`git grep -n '^<<<<<<<'` empty); no
register heading number twice.
- **Manifest at the merged head** `evidence/X17/29d23fc7d5d06ae3fbf12f3ab91697cc4ec4da19/manifest.json` (status `tested`; code equal to the
  merge commit f220d795; supersedes 93f58df0's): 8 limitations (0, 4, 6, 7 updated for the merge), 1 non-pass check
  (X17.B1, reported not gated). Its 9 harvest rows in `support_envelope.yaml` (93f58df0's classes and notes, new
  text sha256), `HARVEST_SIZE` (145, 1437, 198) -> **(146, 1445, 199)**, support matrix re-emitted (`--check` 0
  problems); `test_t08_w2_support_envelope`, `test_m07a_harvest`, `test_evidence_manifests`: 939 passed, 19
  skipped. Codehealth `diff --base main --head HEAD` at 29d23fc7d5d06ae3fbf12f3ab91697cc4ec4da19: 18 touched files, debt 71.20 -> 71.30 (X17's own
  X17-WO4-6 rise: `application/contract.py`, `local.py`, `stream_table.py` 1.0 each, `artifact_service.py` 0.1;
  `methods/compose.py` 18.0 -> 15.0); 17 doc anchors the merge shifted re-pointed (29d23fc7). One docs warning
  left: this file's reference to `docs/briefs/LINE07-X17-mergemain.md` resolves only once main's f9fb6b75 (the brief)
  is merged.
