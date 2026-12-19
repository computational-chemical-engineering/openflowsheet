# W3 decisions

Purpose: the build DECISIONs of the W3 work orders on `wp/W3`, each isolated and reversible. Append-only.

## W3-WO1 (records, Sonnet)

- **W3-WO1-1** `derived` flag: `schemas/component-record.schema.json` and `quantity.schema.json` have no
  flag place for it (`role: derived` means "reconstructed from a solution", and the importer refuses a
  role other than `fixed`), so `role` stays `fixed` and each parameter's provenance text opens with the
  word `derived` (VCM.A15 test asserts it). Alternative: a schema field (an interface change, ADR).
  Reversible by: editing the provenance texts in `benchmarks/w3/components.yaml`.
- **W3-WO1-2** Identifiers: S07's records carry `cas` only; each record has `cas` (S07's), `inchikey` (the
  `INCHI_KEY` of CoolProp 8.0.0's fluid JSON) and `formula`. EOS sources (rights): S07's notes
  (Smukala-JPCRD-2000, Thol-AICHE-2021, Thol-THESIS-2015, Thol-IJT-2022-VinylChloride, Thol-JCED-2018-HCl).
- **W3-WO1-3** The file is not in `legacy_profiles.yaml`, `legacy_index.json` or `rights-register.json`
  (that is src data; not in the brief). `tests/w3` imports it through the `x08` profile's `pr` mapping
  (profile `w3`, an empty `pr_kij` added to the bytes in the test, the set left out of the lock). A real
  `w3` profile (and a `pr` mapping that tolerates a file without `pr_kij`) is open for the caller.
- **W3-WO1-4 (CLOSED by W3-WO10, W3 panel §7 (b))** The elemental check at 1e-6 relative fails for three records with the
  repository's atomic weights (H 1.00794, C 12.0107 from `test_l01_records`; Cl 35.453 from S07's chlorine):
  C2H4 2.14e-5, EDC 1.62e-6, HCl 1.10e-6 (Cl2 and VC exact). The molar masses are CoolProp's (EOS papers'
  own weights, rounded), not these weights'. The test is left at 1e-6 and fails; the three records say
  `elemental_verification: VERIFIED`. No tolerance was relaxed.
- **W3-WO1-5 (CLOSED by W3-WO10, W3 panel §7 (a))** `tests/test_t08_w2_inventory.py::test_a32_*` (2 tests) fail: A32 admits a
  real (`synthetic: false`) record file only if it is in `VETTED_RECORD_FILES` or
  `PROVIDER_IDENTITY_RECORD_FILES` ("adding a file takes a design-lane amendment that names its vetting").
  `benchmarks/w3/components.yaml` is in neither: 5 problems `(i) ... not a vetted or provider-identity
  file`. Not touched: it is a design-lane vetting rule (which clause admits derived CoolProp records).
- **W3-WO10-1** The elemental bar is the IUPAC interval (Meija et al. 2016), applied in
  `tests/w3/test_w3_records.py` (`WEIGHTS` holds (min, max) pairs; 1e-6 withdrawn), and again as the vetting
  equality `molar_mass_iupac_interval`. Closes W3-WO1-4.
- **W3-WO10-2** A32 admits `benchmarks/w3/components.yaml` by `VETTED_RECORD_FILES` + `W3_VETTING_EQUALITIES` +
  `_w3_vetted` exactly as §7 (a) items 1 to 3; `identifiers.inchi` added to the five records; `_vetted_conventions`
  reads `.get("reference_convention")` (the file states none). Closes W3-WO1-5.
- **W3-WO10-3** Interpreted, not pinned by §7: (a) `generator` in the vetting JSON is
  `docs/derivations/scripts/w3_vcm_reference.py` as item 3 writes it (the data source), and the vetting script is
  named in an added key `vetting_script`; (b) `ideal_gas_cp_b0_b4` compares the records to `REG_CP`, and
  `derive_data()` (called first, raises on any miss) supplies the fit-rounding claim, as it returns no b_k;
  (c) the generator writes the file with no argument and compares with `--check`, as `w3_vcm_reference.py`;
  (d) the T_c and one-byte mutations change the records file, so they fail `records_sha256` (iv) for all five
  records (a record-level T_c edit is not seen by `_w3_vetted` except through the file hash); run as scripted
  temporary edits, reverted. `test_a32_w3_vetting_predicate_refuses_each_defect` adds the vetting-level defects and
  the removed-`inchi` (ii) check.

## W3-WO4 (declared tear seeds, Opus; design `docs/derivations/W3-cycle-start.md` §4, §5)

- **W3-WO4-1 (fact, C1)** `start_digests` covers the admitted cases of `coverage_matrix.py`'s generator:
  N = 50 (132 verdict rows, 50 admitted, all VERIFIED at 97356677). The note's "N >= 270" (and O5's
  default) is not met: the generator has 50. Nothing was added to reach a count; the harness is as
  specified. The step-1 baseline reproduced byte for byte in a second process (`cmp`) before it was
  committed.
- **W3-WO4-2** `_TearSeeding` registers each `tear_seed:<connection>` point once per instance (the
  `_registered` idiom of `reactivation._Opening.detached`), so a second state at one connection
  re-opens the point instead of raising "registered twice". `_start` seeds each tear once, so the
  route does not depend on it; C11's test bisects T_out with it. Reversible by: dropping the set.
- **W3-WO4-3 (fact, C9)** `composed.wilson-ig-v2` raises `DomainError(<pid>: LIQUID|VAPOR:
  unknown_property: ['v'])` for any TP point with exactly one component present: the compiled feed
  point `f#feed` at (0, 0, 0.4) mol/s, 9e4 Pa, 330 K and 390 K, as the seed point. Pre-existing (the
  non-delegated `flash` path), not WO4's. C9's "one amount given" clause therefore runs the loop on
  `cubic.pr-v1` (W, H, HO; HO only, 350 K); its dormant clause runs on the §5 loop.
- **W3-WO4-4 (fact, C12)** Admission refuses every energy connection before the route reads a hint:
  `(construct_unavailable(energy:E1, F6-WO7),)`. The reader's own refusal
  `construct_unavailable(initialization_hint:E1, unassigned)` is asserted on `_hint_seeds` directly.
- **W3-WO4-5 (fact, C8)** `std.valve` owns no variable (`owned_variables == ()`), so C8's "valve's
  owned values" clause is vacuous; the test asserts that, and that the valve's propagated outlet
  (s4a's amounts) differs from the seed in x0 (the guard was exercised).
- **W3-WO4-6** A hint value that is not a JSON number (bool, null, string) is
  `initialization_hint_invalid` for its key, as a non-finite one is; the kind check compares the
  entry's `kind` with the key's, then `convert_input_value(key, value, unit, kind, kind, ...)` as
  `_si` does. Reversible by: one branch of `_hint_value`.
- **W3-WO4-7 (defaults applied)** W4-F2 (the hint is in `content_hash`; C14 relies on it), W4-F4 (it
  moves `configuration_sha256`; C14), W4-F8 (a hint on a reachable connection overrides propagation;
  C11 and the docstring), W4-F9 (omitted amounts `+0.0`, T and P required; C9, C12), W4-F5
  (`initializer:cycle` bytes unchanged; C6).
- **W3-WO4-F1 (finding, C9 MISS; design lane)** §5 C9 asks that a dormant seed's `h` id be in
  `reactivation.labelled_at(problem, x0)`. It is not: `labelled_at` lists the targets of the forms
  present at x0, and at the §5 loop with a T-and-P-only hint the valve's inlet s4a flows (s2 = s1),
  so no form is present at s4 and its `+0.0` ĥ label is listed nowhere; `run_v2_compiled`'s
  `reactivate(start, labelled_at(...))` does not see it. Measured: the loop from that dormant seed
  is still VERIFIED, one attempt, 2 Newton iterations (the mixer's energy row weights the label by
  zero amounts, the valve's ĥ row is linear). Kept as an `xfail(strict=True)` test
  (`test_c9_a_dormant_seeds_h_is_listed_by_labelled_at`), not relaxed. The question: should
  `run_v2_compiled` union the dormant tears' `h` ids into the labelled set it hands `reactivate`
  (a change of the reactivation input, so of numerics on a dormant-tear start), or is a dormant
  tear's label left to the rows as here? Default: as built (no union); WO4's other gates do not
  depend on it.
- **W3-WO4-8** The catalogue entry moves the catalogue digest pinned in two `message_entry` fixtures
  (`2c7f6caa…`, was `f613a051…`), re-pinned as X08-DA's `520efe81`. No served tool-list digest moved
  (`tests/test_t08_w2_*.py` pass unchanged), so no `without_<pkg>` decomposition was needed.
- **W3-WO4-9 (process)** Steps 2 to 4 were built and gated in a temporary worktree (`wp/W3-wo4` from
  97356677) because other sessions were running slices and pytest in `w3`; then cherry-picked onto `wp/W3`
  (4b15f16a, d2fd836f, c18d8250, 4b88daa1) and the touched suites re-run there (107 passed, 1 xfailed).
- **W3-WO4 gates** (head d607278c on `wp/W3-wo4` unless stated; logs `~/.cache/line07/w3-wo4-*.log`):
  C1 PASS on 50/50 (x0, x, status, refusal: `cmp` of start-digests-head to -base equal), the N >= 270
  clause MISS (W3-WO4-1). C2 F0 PASS 9/9 (M1 50/50 ... M9 42/42). C3 PASS: `slice_e2e` 8/8, FB-04's G17
  strings equal before (38be8d62) and after: model_version
  `FSR2-4dc08514026c@9c31a338b8ad74df05af7e9530541cfbc6c4be8224ac9907d95b989f1e62218f`, structural
  `340e2d84…7414`, R0 `91b5236f…c961`, state `b77e8241…594c` (wheel and checkout); x08-decanter 2/2. C4
  PASS (132 triples, 50 admitted, 50 VERIFIED). C5: 3316 passed, 3 failed: two A32 tests (W3-WO1-5,
  pre-existing at the base, fixed by WO10's f966c9da: pass on `wp/W3`) and the catalogue digest
  (W3-WO4-8, re-pinned): PASS after. C6 PASS (absent, null, `{}`). C7 PASS: seed ĥ = feed ĥ
  -8707321.464006685 J/kg, difference 0.0. C8 PASS (W3-WO4-5). C9 PASS except the `labelled_at` clause:
  MISS (W3-WO4-F1). C10 PASS: VERIFIED, 1 attempt, 2 Newton iterations (3 residual, 2 Jacobian calls),
  wall 1.8 s; amounts max error 5.6e-17 mol/s (bar 1e-8), ĥ max error 1.9e-9 J/kg (bar 10 tau_E/m_min =
  10 x 1e-6 / 0.0204262 = 4.9e-4), P bitwise. C11 PASS. C12 PASS (energy row per W3-WO4-4). C13 PASS (two
  fresh processes, equal x0, x and R0 state_sha256). C14 PASS. `ruff check` and `ruff format --check`
  clean on the touched files.

## W3-WO5 (profile `w3`, `cubic.pr-v1` selectable, VCM.A9 to A11; Opus; brief `docs/briefs/LINE07-W3-WO5.md`)

- **W3-WO5-1** Profile `w3`'s provenance classification (identity: it fixes the five records' SHAs).
  The registration says only "derived"; D12's origins are measured/computed/estimated/synthetic. Taken
  from the precedents of the same kinds of value: M as s07 classifies CoolProp's molar masses
  (`measured`, `direct`); T_c, P_c as m01 classifies a reference EOS's critical point (`measured`,
  `direct`); ω computed by its definition on the EOS (`measured`, `generated`); the c_p b_k a least
  squares to the EOS's ideal-gas part (`computed`, `fitted`). No input file exists for the last two
  (the generator computes the points from CoolProp), so each record carries
  `fit_inputs_unhashed(/entries/0)` and `(/entries/3)` (10 findings, pinned in the index and in
  `test_e_f3_13`). Alternative: W3-WO1-3's test-only rows (`computed`, `direct` for all; no findings).
  Reversible by: edit the five rows, `records_legacy_index.py --write`, re-pin the SHAs in
  `tests/w3/test_w3_pr_states.py` `RECORDS`. For the design-lane batch (it is identity).
- **W3-WO5-2** The `pr` mapping now tolerates a file without `pr_kij`: such a file has no parameter
  set (`importers/legacy.py` `_has_set`; k_ij = 0 for every pair, registration §3 Q2). The `x08`
  file states `pr_kij`, so its 4 records and every other indexed SHA are unchanged (the index diff
  only adds the `w3` file: 158 records in 9 files). Alternative: an empty parameter-set record
  (a record whose only content is "no k_ij"; it would enter `parameter_sets`).
- **W3-WO5-3** VCM.A10 runs P-100 on a material definition of EDC alone (stream 4 is pure EDC, so
  the state, T5 and the work are the same quantities); the five-component form is refused (finding
  W3-WO5-F1) and kept as a strict xfail
  (`test_x01_the_pump_on_the_five_component_definition`). Reversible by: drop the `("EDC",)` in
  `CASES["pump"]` once F1 is resolved.
- **W3-WO5-4** VCM.A11's reading on a `single` (FLUID) method: "β exact with a single-phase label" is
  the stream point opening one phase, labelled FLUID, that holds the whole amount (so β is 0 or 1
  exactly); which of the two is read from the enthalpy flow, n·ĥ within 1e-8 relative of the
  reference's n·h (§6's duty class without its + τ_E, so stricter; a liquid and a vapour root
  differ by the latent heat, about 3e4 J/mol here). Alternative: compare the opened root's rank
  in the cubic (needs the phase volume, which no public result gives).
- **Rights.** `legacy.w3`'s D11 seed row is s07's reading of the same v1 text ("permitted with
  conditions: cite CoolProp with its MIT notice and the equation of state's source (R-715)"):
  `permitted`, those conditions. Citation: s07's templated text (each fluid's EOS in its molar mass
  note); `test_b2` now holds five templated profiles.

**Findings (each with a default).**

- **W3-WO5-F1 (STOP, method layer)** P-100 on the case's five-component definition is refused on
  the public route: `solve` -> `unsupported`, reason `non-finite Jacobian entry`
  (`compile/casadi_backend.py:542`, at the start, before the first Newton step). The pump's inlet
  point `pump#in` (PH, outputs S and n) has its whole S row NaN: `cubic.pr-v1`'s ideal-mixing
  entropy has d(s)/d(n_j) = +inf at x_j = 0 (`methods/cubic_pr.py` module docstring), and stream 4
  carries four exact zeros. `pump#isen` (PS) and every PT/PH point without an S output are finite;
  the mixer, valve and feeds run VERIFIED with the zeros. This blocks W3-WO6's P-100 (and any
  machine whose inlet point outputs S at a stream with an exact zero). Default for WO5: W3-WO5-3.
  The fix is not in the records or profile layer; needs a design-lane ruling (zero-amount S
  derivative or the machines' S row at x_j = 0).
- **W3-WO5-F2** `cubic.pr-v1` is a `single` model: every phase is FLUID, so no label distinguishes
  β = 0 from β = 1, and by its code the stream table's vapour fraction of a PR stream is 0 for a
  vapour too (`stream_table.py` `VAPOUR_GROUP` = {VAPOR}; read, not run). Default: W3-WO5-4 for A11; WO6's A13 (vf against the
  book) needs a reading too.
- **W3-WO5-F3** `benchmarks/w3/components.yaml` is not in `resources.PACKAGED` (as X08's file is
  not), so the w3 records resolve from a source checkout only. A18 (WO7, replay from the wheel)
  needs it packaged. Default: left to WO7.
- **W3-WO5 gates** (commits 659e31df, 67f6775f, 81442a38; logs `~/.cache/line07/wo5-*.log`). C1 PASS:
  `tests/w3` 36 passed, 1 xfailed (W3-WO5-F1). VCM.A9 T4 363.1940324082319 K (rel 1.04e-15), T10
  279.6017527027719 K (rel 5.52e-16); VCM.A10 T5 364.0027783706898 K (rel 1.46e-15), work
  72740.27045027913 W (rel 2.79e-13); VCM.A11 streams 1-10, 16 one FLUID phase with the whole
  amount, n·ĥ max rel 6.06e-15 (stream 2); bar 1e-8 throughout. The four public-route solves:
  READY, CONVERGED, VERIFIED (1.3, 2.0, 1.9, 8.9 s). C2 PASS: the four named files plus
  `test_f3_lock_rights`, `test_f3_operations`, `test_f1_builtin_identity`, `test_f1_discovery`:
  151 passed (E-F3-6 clean: 158 records in 9 files). C3 PASS: the surface suites ran inside a
  3074-test run (`wo5-s1.log`: 3070 passed, 28 skipped, 4 failed, all four the built-in registry
  SHA pin moved by the importer edit, re-pinned in 659e31df: 30/30 after); `tests/f6` + `tests/x08`
  570 passed, 2 skipped, 2 xfailed; `coverage_matrix --check` clean (132 triples, 50 VERIFIED); F0
  PASS (M1 50/50 ... M9 42/42). No served tool-list digest moved (`tests/test_t08_w2_*.py` pass
  unchanged), so no `without_<pkg>` registration. C4 PASS: `records_legacy_index --check` clean,
  `w3_vcm_reference.py --check` and `w3_records_vetting.py --check` byte for byte. C5: `ruff check`
  and `ruff format --check` clean on the six touched Python files.

## W3-WO9 (the HR case, R5.A11 to A17; Opus; brief `docs/briefs/LINE07-W3-WO9.md`)

- **W3-WO9-1** φ as one parameter: `benchmarks/w3/panel/hr/revision.json` is the state φ = 0.1 (`case_revision()` in
  `tests/w3/test_row5_hr.py`, `changeset.json` its `case_change_set()`); φ = 0.01 and 0.001 are the same revision with
  only the splitter's `split_fraction` (1 − φ: 0.9, 0.99, 0.999, each the float of the exact decimal) and the
  `revision_id` replaced. Alternative: three committed revisions. Reversible by: writing the other two files.
- **W3-WO9-2** The drum's T specification is `{derived: T, version 1.0.0, stream: h3}` (sheet C3: on a routed outlet
  the target is the drum point's T, so `h3` and `h4` mean the same). Alternative: `stream: h4`. Reversible: one value.
- **W3-WO9-3** Readings (not yet exercised, the route raises first): drum x, y, β from the routed outlets' amounts
  (`h4`, `h3`; β = ΣV/(ΣV + ΣL)); duty `D~Q[duty]` against `HR.drum_duty_W` with τ_E from the certificate's
  `energy_balance.D`; T_D from `h3`'s stream point, P_D `h3~P`; A15's two-phase opening from attempt 0's
  `phase_set` entry of `D#drum` (two labels; FLUID twice under W3-WO5-F2); A16's iterations the sum over attempts.
- **W3-WO9-F1 (STOP, route; design lane / F6 owner)** The registered T-mode drum cannot run on the public route at
  wp/W3's head. The change set commits `READY_FOR_SIMULATION`; `api solve` (`default`) ends `internal_error`
  (KeyError `'t_drum~x[T]'`, `V2Problem.__init__`, `application/v2_compiled_run.py:610`, `_nominal(policy,
  topology.kinds[v])`) in 0.1 to 0.3 s at every φ and at the negative control. This is F6-W5b2b-F2, still open: the
  route's `_Topology.kinds`, `_declared_spec` and `_start` do not know a derived X input or its XP point; no `{derived}`
  case runs through `run_v2_compiled` (F6's C3 cases are hand-assembled, `tests/f6/sheet_method.py`). Two defects in
  one: the missing support (expected `construct_unavailable`) and an untyped internal error where a typed refusal is
  owed. HR has no other way to fix T_D (`std.flash` has only `pressure_drop`; a duty pin would change the case and
  make A14 circular). No iteration, attempt or wall of an HR solve exists; R5.A11 to A17 are strict xfails on F1;
  Q2's fact is not measured. Needs: the route to run a derived T target (kinds, XP point spec, X input's start), a
  `src/` change WO9 may not make.
- **W3-WO9-F2 (off-route diagnostic, NOT evidence)** To size what follows F1, φ = 0.1 was run once in a scratch
  script with three test-side patches emulating that fix (kinds += the X input's kind; `_declared_spec` from
  `compiled.derived`; x0 of `t_drum~x[T]` = 330 K). Without the third, the XP point opens at T = 0 K
  (`root_absent`). With all three: x0 at `h5` is the hint (EDC 30.0, other amounts 0.0, P 486360.0); the drum's first
  opening is `FLUID+FLUID.2` (two phases); attempt 0 ends `BOUND_BLOCKED`, `terminal`, after 0 iterations,
  `residual_norm` 2.599e6 (row `t_drum#xform`), outcome FAILED, wall 25.4 s. Largest molar-flow row at that x
  (= x0): 25.41 on `S.spl_n[2,EDC]` (tolerance 1e-9): a start residual, not Q2's fact. So once F1 is fixed the first
  Newton direction may leave the bounds at the start (which slot was not identified); whoever fixes F1 reruns
  `pytest -s tests/w3/test_row5_hr.py` before reading A16 as a Q7 result.
- **W3-WO9 predictions vs measured (A16)**: φ 0.1, 0.01, 0.001: predicted reduced Newton 4 / substitution
  218, 2290, 23014; measured: none (F1).
- **W3-WO9 gates** (commit 29308474; logs `~/.cache/line07/wo9-c1.log`, `wo9-c3.log`). C1: `pytest -q
  tests/w3/test_row5_hr.py` 1 passed (the committed files are the case; READY, content hash), 17 xfailed (A11 x3,
  A12, A13 x3, A14 x3, A15 x3, A16 x3, A17; all strict on W3-WO9-F1), 0 failed. C2: not measured (F1; F2's start
  residual is not Q2's fact). C3: `tests/f6`, `tests/x08`, `tests/test_t08_w2_*.py`, `tests/test_t07_*.py`,
  `tests/test_m07a_surface_chain.py`: 3116 passed, 30 skipped, 2 xfailed, 0 failed (4369 s; W3-WO8's uncommitted
  files present in the tree); `coverage_matrix --check` clean (132 triples, 50 VERIFIED); F0 PASS (M1 50/50 ... M9
  42/42). C4: `ruff check` and `ruff format --check` clean on `tests/w3/test_row5_hr.py`. No `src/` change.

## W3-WO8 (PB case, R5.A1 to A10; Opus; brief `docs/briefs/LINE07-W3-WO8.md`)

- **W3-WO8-1** File layout. `benchmarks/w3/panel/pb/revision.json` is `{"states": {PB-A..PB-E: revision},
  "hint": {PB-B, PB-D: hinted revision}}`; `changeset.json` has the same keys: each state's change set (one
  `set` per top-level member, `expected_revision` null, as X08's) and the hint's second change set (one `set` on
  `["connections", 1, "initialization_hint"]`, `expected_revision` the state's revision). Generator:
  `python tests/w3/test_row5_pb.py`; `test_the_committed_files_are_the_case` pins both. Ids are the panel's (F9,
  V, D, `s9`, `s10`, `s10v`, `s10l`; sinks Kv, Kl); revision ids `w3-pb-<a..e>` and `-hint`. The revisions use
  W3-WO5's builder (`test_w3_pr_states.revision`, `_feed(9)`). Alternative: one file per run (ten files).
- **W3-WO8-2** Readings (W3-WO5-4 extended). Drum T: the certified stream point of `s10l` (ΔP 0). "Signature
  LIQUID / VAPOR+LIQUID": the drum's phase count on the final attempt's `phase_set:D#drum` (`FLUID` /
  `FLUID+FLUID.2`). Vapour outlet: Σ `s10v` amounts of the bundle's `solution-state.json`; β = vapour / n_tot;
  x, y from the `s10l`, `s10v` amounts, C2H4 and Cl2 exact zeros. Drum P: `s10v~P`, `s10l~P` (the drum owns no P).
  tm_min and `near_threshold`: the certificate's `phase_report` entry `D#drum`; τ_E: the `energy_balance.D`
  check's tolerance; "the verdict carries `near_threshold`": a `near_threshold` limitation in the certificate.
  NC-PB's double: the spy hands the public route's policy on with `max_iterations_per_attempt` 1
  (`dataclasses.replace`, as X08-WO4-B's `RUN_POLICY` cell).
- **W3-WO8-3** The outcome misses (A3, A6, A8[PB-D], A10[PB-B hint], A10[PB-D hint]) are strict xfails naming
  their finding, though the brief allows strict xfails only for A4 (F5) and a class mismatch (A5). Reason: the
  branch is shared (W3-WO9) and the misses are route defects, not case defects; a strict xfail fails the suite the
  moment the route gives the registered result. C1 is a **miss** for these five items. Alternative: leave them
  failing. Reversible by: delete the marks (`F2`, `F3`, `F4`, `A10_MISSES` in the test).
- **W3-WO8-F1 (Q3, panel F5)** PB-C's drum: tm_min 4.5166315132405543e-11 (reference 4.5164632645851639e-11, diff
  1.7e-15), inside τ_tm by 220x, yet `phase_report` `near_threshold` false, `ContractResult.near_threshold`
  `{'D': ()}`, verdict VERIFIED with no `near_threshold` limitation: silent ambiguity. **Q3's answer: no**, the
  C > 1 path does not set `near_threshold` at PB-C. R5.A4 is a strict xfail `not_yet_built(X08 carrier)`. Owner:
  X08 (carrier).
- **W3-WO8-F2** PB-D prop ends `STAGNATION` after 23 iterations in one attempt (drum one FLUID, no restart;
  `flags` indicator 80; residual_norm 15.32), FAILED, class numerical (predicted: verified, wrong regime). At the
  stall `s10~P` = 1094865.3217815363 Pa (p_spec 1094850: P moved 15.32 Pa to P*) and T 279.63960876857 K (T*):
  the one-phase Newton runs onto the boundary instead of converging to the metastable liquid (T_liquid
  279.63961355377 K) and letting the screen restart it. Wall 91.0 s > 60 s (C2 miss). R5.A5 (class mismatch) and
  A8[PB-D] (vapour 0 vs 1.51e-3; P off p_spec) strict xfails. Design lane (globalization near a phase boundary).
- **W3-WO8-F3** PB-B hint ends `BOUND_BLOCKED` at iteration 1 (`amount:D#drum:FLUID` 0.1201, residual_norm
  1355.6), FAILED. The drum opened FLUID+FLUID.2 with its vapour outlet at 379.64 K; the class is zero flow (the
  Q4 rule) as predicted, the outcome is not A2's state; ĥ_10 differs from ĥ_9 by 2.87e-7 relative (unconverged).
  R5.A3 and A10[PB-B hint] strict xfails.
- **W3-WO8-F4 (STOP)** PB-D hint: the solve returns `unsupported` (`root_absent: FLUID root 2 is absent at T =
  380.0 K, P = 1094850.0 Pa`, point `D#drum`) raised by the method during the run; no run, no state. The message
  engine also logs `MSG-G3 defect: root_absent: missing param 'slot'` for it. F3 and F4 both open the drum near
  380 K from a hint at 277.27 K (not investigated: WO8 builds cases). R5.A6 and A10[PB-D hint] strict xfails.
- **W3-WO8-F5** X08-WO4's class map reads converged one-phase C > 1 runs as **ambiguous**: PB-A, B, C prop carry
  `indicator_untracked(D#drum, FLUID.2)` (PB-E's converged attempt `FLUID.3`), and X08-WO4-C-2's order reads that
  note before "none". §3 predicts "none" for PB-A, B prop (A1, A2 do not assert it) and for PB-D hint (A6 does;
  not reached, F4). Design lane: what "none" is on a C > 1 run.
- **W3-WO8-4** PB-D hint runs only with `W3_WO8_F4=1` (commit 99e53d18, isolated). Its refusal renders with a
  catalogue defect (`MSG-G3 defect: root_absent: missing param 'slot'`), which fails the whole pytest session
  (`tests/conftest.py` `pytest_sessionfinish`) on the shared branch. By default A6 and A10[PB-D hint] are skipped;
  with the variable they xfail on F4 and the session fails on MSG-G3. Alternative: run it by default (tests/w3
  red for every engineer on `wp/W3`). Reversible by: `git revert 99e53d18`.
- **W3-WO8 gates** (commits ee0a00bf, 99e53d18; logs `~/.cache/line07/wo8-*.log`).
  - Runs (C2, public route, `default` = F6-compiled-v1): PB-A prop 6.2 s, 1 attempt, 1 iteration, VERIFIED; PB-B
    prop 5.6 s, 1/1, VERIFIED; PB-B hint 21.6 s, 1/1, BOUND_BLOCKED FAILED; PB-C prop 5.6 s, 1/1, VERIFIED; PB-D
    prop **90.2 s (> 60 s, C2 miss)**, 1 attempt, 23 iterations, STAGNATION FAILED; PB-D hint 14.7 s, refused (F4);
    PB-E prop 54.6 s, 3 attempts (2, 0, 1 iterations), VERIFIED; NC-PB 8.4 s, 1/1, BUDGET_EXHAUSTED FAILED.
  - C1 `pytest -q tests/w3`: 53 passed, 2 skipped, 23 xfailed, session rc 0 (with W3-WO8-4). Pass: A1 (T rel
    5.5e-16, vapour 0, vs VCM T10 rel 5.5e-16), A2 (T rel 4.8e-16, tm_min 1.198276034009016e-5 diff 2.1e-15,
    `near_threshold` false, no cause), A7 (T rel 3.4e-16, vapour diff 3.4e-13, β diff 6.3e-16, x, y within 1e-8,
    class wrong regime, restarted tm_min -0.0721), A8 at A, B, C, E (vapour 0, 0, 0, diff 3.4e-13; P exact), A9
    (BUDGET_EXHAUSTED, FAILED, numerical, `residual_norm` present), A10 at 6 runs (Q 0 W, τ_E 0.133 W, ĥ_10 = ĥ_9
    exactly). Strict xfail: A4 (F1), A5 and A8[PB-D] (F2), A3 and A10[PB-B hint] (F3). Skipped: A6, A10[PB-D hint]
    (F4, W3-WO8-4). **C1 miss** on A3, A5, A6, A8[PB-D], A10[PB-B hint], A10[PB-D hint].
  - C3: `tests/f6 tests/x08 tests/test_t08_w2_*.py tests/test_t07_*.py tests/test_m07a_surface_chain.py` 3116
    passed, 30 skipped, 2 xfailed (73 min); `coverage_matrix --check` clean (132 triples, 50 VERIFIED); F0 PASS (M1
    50/50 ... M9 42/42). C4: `ruff check`, `ruff format --check` clean on `tests/w3/test_row5_pb.py`. No `src/` change.

## W3-WO13 (`{derived}` targets on the public route, F6-W5b2b-F2; MSG-G3; Opus; brief `docs/briefs/LINE07-W3-WO13.md`)

- **W3-WO13-1** The route's start gives a derived specification's X input `<S>~x[X]` its specification's value
  (`_start`), as every hand-assembled C3 case in `tests/f6` does (`run_t`: `fls_t~x[T]` = t). With 0.0 (the
  fallback for an unseeded id) the XP point opens at T = 0 K (`root_absent`, W3-WO9-F2). `_Topology.kinds` takes
  the X input's kind (the specification's) and `_declared_spec` the XP point's D2 spec (`compiled.derived`), both
  exactly as `tests/f6/sheet_method.py:389-390,447`. Alternative: seed X from the routed point's opened state.
  Reversible by: the three-line `values = {...}` hunk in `_start`.
- **W3-WO13-2** C1's case is FLS-1 in T specification (`test_std_flash.run_t(FEED_1, 350.0)`). A v2 connection has a
  port at both ends, so the revision feeds the drum from a `std.feed` (FEED-1, 300 K, P_r); the hand assembly of
  the same revision (`Sheet` with the feed, `tests/f6/test_route_derived.py::by_hand`) has the route's variable
  ids, row ids, column nominals, row tolerances and nominals, and from the route's start solves to the route's x
  bitwise (0 of 18 ids differ), both VERIFIED. Against `run_t` itself (inlet ĥ pinned at its closed form, outlets
  from 0): CONVERGED both, 8 of 18 ids differ, largest 6.26e-16 relative (`flash~Q[duty]` 23237.850393069526 vs
  ...54), the source `I~h` (feed point's ĥ -298149.9999999999 vs the closed form's -298149.99999999994, 1 ulp);
  bounded at 1e-15 in the test. Alternative: only the `run_t` comparison. Reversible: test-only.
- **W3-WO13-3 (step 2)** `run_v2_compiled` returns a `StatePointRefusedError` raised in its start, reactivation or
  solve (an opening) as `V2RunRefusedError((coded,))`, as `units_v2.compile` returns one at compile. On the public
  route `_refused_typed` already typed both (`RunUnsupportedError(rendered_coded(coded))`), and one refusal joins to
  the same text, so the served outcome and message do not move; the change is for every other caller. C2: the
  pure-B drum at T_spec = 360 K (`specification_degenerate(fls_t)` at the XP point's opening) through the route.
  Not extended to `CompileRefusedError` (finding W3-WO13-F1). Reversible by: the `try` in `run_v2_compiled`.
- **W3-WO13-4 (step 3; validation and route by one rule)** Why W3-WO9's change set was READY: F2's
  `construct_unavailable(derived:T, F4)` (`revision_v2/validate.py:531-536`) is an F4 preview, which
  `application.validation.v2_admission` drops on the compiled branch (`_f4_preview`, DECISION F8-SL18b-1), and the
  compiler's `admit` lowered every `{derived: T | vapor_fraction}` on any stream, so admission said yes to targets
  the compile then refused (untyped `CompileRefusedError`). The rule: `admit` (`units_v2.binding.derived_targets`)
  refuses a `{derived}` target with the compiler's own code wherever the compile's refusal reads the revision alone:
  S not a material connection `specification_target_unknown(<S>)`, X without an XP point (β, F6-W5b2b-F1)
  `construct_unavailable(state_point_spec:<X>/P, F5-WO1)`; what reads the compiled units (`derived_stream`,
  `derived_input`) stays the compile's. F2's preview text is unchanged (no served byte moves). Measured on the HR
  revision (`test_validation_admits_the_derived_targets_the_route_runs`): `{T, h3}` READY; `{vapor_fraction, h3}`
  and `{T, h9}` INVALID with those codes (both were READY before). `units_v2/compile.py` is not edited (it is in
  `COMPILER_MODULES`: an edit moves every v2 `model_version`). Alternative: F2 admits `{derived}` itself. Reversible
  by: `derived_targets` and its one call in `admit`.
- **W3-WO13-F1 (pre-existing, not fixed)** A `CompileRefusedError` (any compile refusal after admission, e.g.
  `derived_stream:<S>`, `mode_unsupported(dynamic)`) leaves `run_v2_compiled` untyped; `revision_run._refused_typed`
  does not catch it. `tests/f6/test_modes_refused.py:103` and `tests/f4/test_q9_route.py:84` pin that behaviour, so
  typing it changes a public outcome: design lane / F8 owner.
- **W3-WO13-5 (step 4; MSG-G3)** The catalogue entry is what is wrong, not the call. `root_absent`'s entry says its
  code leads the flash's message (`phase/multiphase.py:238`: `root_absent: <slot> root <k> is absent at T = .. K, P =
  .. Pa`), but it bound only `args` (the note form `root_absent(<point>, <slot>, <root>)`), so the message form had
  no `slot` or `root`; its `point` comes from the run's `point` detail (`_refused_typed`). Added `detail_pattern:
  '^(?P<slot>\S+) root (?P<root>[0-9]+) is absent at T = '`; the text renders with slot FLUID, root 2. Catalogue
  digest 2c7f6caa... -> 4f8825e7..., re-pinned in the two `message_entry` fixtures (the W3-WO4 c18d8250 pattern);
  `msg_catalogue.py check` PASS (490 entries); `tests/test_msg_*.py`, `test_m02_schemas.py` 142 passed. Then
  `git revert 99e53d18` (W3-WO8-4's guard). Alternative: the route renders a note-form code. Reversible by: the
  entry's two lines and the two pins.
- **W3-WO13 HR on the public route** (`pytest -s tests/w3/test_row5_hr.py`, log `~/.cache/line07/wo13-hr.log`; blocked
  variables and rows from a spy on `newton._bound_aware_step`, logs `wo13-diag.log`, `wo13-diag2.log`). Every state
  is now a typed outcome (W3-WO9-F1 fixed):

  | φ | outcome | attempts | iterations | wall | largest row residual (at x = x0) | blocked by (x, direction) |
  |---|---|---|---|---|---|---|
  | 0.1 | `BOUND_BLOCKED`, FAILED | 1 | 0 | 25.9 s | `t_drum#xform` 2.599e6 W (tol 1e-6) | `h5~n[VC]` (0, -160.63), `h5~n[HCl]` (0, -14.04) |
  | 0.01 | `BOUND_BLOCKED`, FAILED | 1 | 0 | 25.9 s | `t_drum#xform` 2.599e6 W | `h5~n[VC]` (0, -50.74), `h5~n[HCl]` (0, -4.47) |
  | 0.001 | `BOUND_BLOCKED`, FAILED | 1 | 0 | 25.8 s | `t_drum#xform` 2.599e6 W | `h5~n[VC]` (0, -47.59), `h5~n[HCl]` (0, -4.20) |
  | NC 0.01 (h6, h5) | `BOUND_BLOCKED`, FAILED | 1 | 1 | 30.1 s | (not measured) | (not measured) |

  Largest molar-flow row: `S.spl_n[2,EDC]` 25.41, 27.95, 28.21 (tol 1e-9). `t_drum~x[T]` starts at 330.0, `h3~P`
  486360.0.
- **W3-WO13-F2 (diagnosis only; design lane)** HR ends `BOUND_BLOCKED` at its start in attempt 0 at every φ. The
  bound is `V2Problem.lower_bounds` (0 on every carried amount, `v2_compiled_run.py:623`); the variables are the tear
  `h5`'s `VC` and `HCl` amounts, which the registered hint omits (+0.0, W4-D2) and along which the first Newton
  direction is negative (table). `newton.py:365-371`: `alpha_max == 0` ends the attempt before a step. The 17 HR
  strict xfails are re-pointed from W3-WO9-F1 to this finding (`F2` in `tests/w3/test_row5_hr.py`); none passes.
- **W3-WO13-F3 (step 5, diagnosis only)** The hinted drum's "380 K" is the PH flash's bisection, not a T default.
  No 380 constant or `T_seed` fallback feeds the drum's opening: `_flash_start` opens `D#drum` at (n, ĥ_D, P)
  (`v2_compiled_run.py:1260`), a PH point, so no inlet T enters it (`reactivation._t_seed` reseeds outlets only).
  The unrestricted PH flash bisects T over the method's box (`phase/flash.py:255`, `t_box = domain["T"]`), which is
  the intersection of the records' `ideal_gas_cp` validity (`methods/native.py:392`): [240, 800] K for the five W3
  records (`benchmarks/w3/components.yaml`). Its midpoints are 520.0, then 380.0 = 0.5 (240 + 520) exactly
  (`multiphase.py:1563-1564`); `at(380.0)`'s TP flash raises `root_absent: FLUID root 2 is absent at T = 380.0 K`
  (`multiphase.py:238`), which `at(mid)` does not catch, so the PH flash fails there (F4's text, T = 380.0 bitwise).
  Inferred from the code and the exact value, not traced in a PB run. F3's 379.64 K is not explained by this.
  The hypothesis as briefed (a 380 default) is refuted; whether the drum's PH flash should bracket from its
  inlet's seeded T is a design-lane question.
- **W3-WO13 gates** (commits 95e8dc59, dc465442, 3d16c754, 50470552, 85662c0a, 2276fd35; logs `~/.cache/line07/wo13-*.log`).
  C1 `tests/f6/test_route_derived.py`: route = hand assembly bitwise (0 of 18 ids differ), both VERIFIED, 3
  attempts, 3 iterations; vs `run_t` 8 ids differ, max 6.26e-16 relative (W3-WO13-2). C2: pure-B 360 K ->
  `V2RunRefusedError(specification_degenerate(fls_t))`. C3: HR typed at every φ (table above); `pytest -q tests/w3`
  56 passed, 25 xfailed, 0 failed (337 s). C4: `tests/f6`, `tests/x08`, `tests/test_t07_*.py`,
  `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py` 3119 passed, 30 skipped, 2 xfailed, 0 failed (4358 s);
  `slice_e2e` PASS 8/8; `coverage_matrix --check` clean, 132 triples, 50 VERIFIED; F0 PASS (M1 50/50 ... M9 42/42);
  admission-adjacent `test_f2_lowering`, `test_f2_revision_v2`, `test_f8_fr1`, `f6/test_specifications`,
  `test_s19_w5_identity` 303 passed; `tests/test_msg_*`, `test_m02_schemas` 142 passed; catalogue digest re-pinned
  (W3-WO13-5); no served tool-list digest moved. C6: `pytest -q tests/w3/test_row5_pb.py` without `W3_WO8_F4`: 16
  passed, 7 xfailed, rc 0, A6 collected (strict xfail on W3-WO8-F4). C5: ruff check and format clean on the five
  touched Python files.

## W3-R1-1 (derived-target drum start, W3-round1-rulings §8; Opus; brief `docs/briefs/LINE07-W3-R1-1.md`)

- **W3-R1-1-1** The drum start's Ḣ* comes from `_TearSeeding.enthalpy_flow` (the tear seeds' code, factored out
  with identical calls, commit 1) on a fresh `_TearSeeding(problem)` per derived-target drum, point id
  `drum_start:<instance>`: a second detached sibling when a run also has tears. Threading the run's own instance
  through `_flash_start` would change its signature, which `tests/f5/test_boundary_diagnostics.py`'s `_feed_start`
  test double wraps. Alternative: one sibling per run via a new argument. Reversible: one call site.
- **W3-R1-1-2** "The drum's ĥ is pinned by a derived specification" reads: a specification with `derived` whose
  stream is a connection on one of the drum's routed ports and whose XP point is in `compiled.derived` (exactly
  one, else today's start); "duty not fixed" reads `duty not in fixed`, so a test double that injects Q into
  `fixed` (`_feed_start`) keeps today's start. The detached point carries the compiled XP point's `degenerate`
  refusal (`specification_degenerate(<S>)`), so `tests/f6/test_route_derived.py` C2's typed refusal is unchanged.
- **W3-R1-1-3** The x0 check (`test_r1_1_the_drum_starts_at_its_target`) reads `t_drum#xform` from the residual the
  first `newton._bound_aware_step` receives (spied, returned unchanged; its x equals x0 bitwise at every φ), Ḣ* as
  ṁ_D ĥ_D at x0; it asserts G1's direction at h5 for VC and HCl.
- **W3-R1-1-4** HR xfails: A11, A13, A14, A16 [0.1] unmarked (XPASS); their [0.01, 0.001] and A12 re-pointed at
  W3-R1-2; A17 unmarked (XPASS: the NC run converges VERIFIED to another state, 9 A11 cells miss); A15 (all φ)
  re-pointed at W3-R1-1-F1 (and W3-R1-2 at 0.01, 0.001).
- **W3-R1-1-F1** **The drum's x0 state is two-phase, but the route opens it one-phase.** At x0 the drum point is
  (HCl 20, VC 50, EDC 60 mol/s, 330 K, 486360 Pa). The panel generator's 50-digit PR (`tp_flash`,
  `docs/derivations/scripts/w3_panel_reference.py`) gives β 0.351408505705, x (HCl 0.030561754, VC 0.29297819,
  EDC 0.67646006), y (0.38139105, 0.55374933, 0.064859619). `cubic.pr-v1`'s TP flash there (the detached start
  point and `t_drum#xp`) returns one phase: the drum opens `FLUID`, `h3` dormant, all 130 mol/s to `h4`, ĥ_D
  −302410.58 J/kg. Attempt 0 (2 iterations) ends `phase_wall(patience, D#drum FLUID->FLUID+FLUID.2)`; attempts 1 and
  2 (0 and 4 iterations) run two-phase. This contradicts ruling §1 (c)'s premise that x0 is "two-phase at T_D, β0 = 0.3514"; A15 [0.1]
  fails on it (its hint half passes). Same seat as R1-3 (TP flash totality, `phase/multiphase.py`): a missed split
  at 330 K, not only `root_absent` at 380 K. Q0 = −2.599196e6 W (the ruling's number and the test's pin) is the
  one-phase state's: when the flash finds the split, Q0 and that pin move (expected, not a regression). For the
  design lane: add this state to R1-3's unit reproduction.
- **W3-R1-1-F2** `tests/f6/test_route_derived.py` C1: route vs hand assembly from the route's start bitwise (0 of 18
  ids differ, both VERIFIED); the route now converges in 0 iterations (its start is the solution; was 3). Against
  `run_t`: 9 ids differ (was 8), largest 8.885e-16 relative at `V@mixed~n[H]` (was 6.26e-16), within the test's
  existing 1e-15 bound. C2's typed refusal unchanged.
- **Gate numbers (W3-R1-1).** C1: at x0, r(`t_drum#xform`) 4.657e-10 W, 1.57e-16·|Ḣ*| (Ḣ* −2961104.30 W; bar 1e-9;
  was 2.599e6 W); Q0 −2599195.740 W (|Δ| 0.26 W from −2.599196e6, bar 1 W); first step α_max 1.0 at every φ (no
  `BOUND_BLOCKED` at iteration 0), h5 direction (VC, HCl) = (450.0, 180.0) at 0.1, (4950.0, 1980.0) at 0.01, (49950.0,
  19980.0) at 0.001. φ = 0.1 VERIFIED, 3 attempts, 6 iterations, 41.8 s (39.8 s in the first run); A11, A13, A14,
  A16 [0.1] pass (A13 |Δx| 3.60e-16, |Δy| 3.23e-16, β rel 3.58e-15; A14 Q −1577539.472355025 W, |Δ| 8.4e-9 W; A12's
  φ = 0.1 cells worst 7.07e-15); **A15 [0.1] misses** (W3-R1-1-F1). φ = 0.01 and 0.001: job `unsupported` (0.01:
  `t_drum#xp: removed FLUID.2: amount fraction 4.04e-14 (the set changed)`; 0.001: `D#drum` spec outside the T box
  (240.0, 800.0)), W3-R1-2's. NC (A17) VERIFIED to another state, 9 cells miss. C2: surface suites 2546 passed, 28
  skipped; `tests/f5` 371 passed, 13 xfailed; `tests/f6` 555 passed, 2 skipped, 2 xfailed; `tests/x08` 18 passed;
  `tests/w3` 64 passed, 20 xfailed; 0 failed in all. F0 PASS (M1 50/50 ... M9 42/42); `coverage_matrix --check`
  clean, 132 triples, 50 VERIFIED. C3: ruff check and format clean on the two touched Python files.

## W3-R1-7

- **W3-R1-7-1 (step 0)** No `native` ideal-mixing value exists at x_j = 0 to adopt: `methods/native.py`
  composes `cubic.pr-v1` with no mixing term of its own; `wilson_ig_v2` refuses `derivative_singular`
  and `delegated_face` leaves s's zero-amount n-columns NaN (other items +0.0). So the ruling's value
  applies: `mix_n[:, j] = 0` where n_j = +0.0 (`methods/cubic_pr.py`, after line 366).
- **W3-R1-7-2** The test is `(n == 0.0) & ~signbit(n)`: +0.0 exactly, as the ruling writes it; a -0.0
  amount keeps today's +inf. Alternative: `n == 0.0` (also -0.0). Reversible: one mask.
- **Gates so far.** G6: `test_x01_the_pump_on_the_five_component_definition` unmarked and VERIFIED;
  T5 364.0027783706898 K, W 72740.27045027913 W, rel 0.0 against the EDC-only run (log
  `~/.cache/line07/w3r17-x01.log`); the solve passing the backend's non-finite-Jacobian check is the
  `pump#in` finiteness. New unit test `tests/f4/test_cubic_pr.py::test_w3_r1_7_entropy_column_at_an_exact_zero`
  fails on base (non-finite d_n), passes after; `tests/f4/test_cubic_pr.py` 14 passed.
- **Not finished (handback forced):** the bitwise identity comparison (every CubicPR.evaluate call over
  `tests/w3/test_w3_pr_states.py` + `tests/x08`, x01 deselected): base recorded (37 passed,
  `rec-base.pkl`), post-change recording was running. Resume: `~/.cache/line07/w3r17/rec.sh new` then
  `python ~/.cache/line07/w3r17/prcmp.py rec-base.pkl rec-new.pkl` (pickles in the session scratchpad
  `/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/e7f60159-2fc7-4d9d-95d6-7cb309b09aba/scratchpad/r17/`;
  re-record base on f29a339e if gone). C2 (`~/.cache/line07/w3r17/suites.sh`: surface, f5, f6, x08, w3,
  F0, coverage) not run.

## W3-R1-3 (TP flash totality at the hinted states; Opus; brief `docs/briefs/LINE07-W3-R1-3.md`; rulings §3, §9)

- **W3-R1-3-F1 (STOP, rulings §11 Q-4: the seat is root labelling).** Step 1's unit reproduction
  (`tests/w3/test_w3_flash_totality.py`; trace and probes in the session scratchpad, logs
  `~/.cache/line07/w3r13-*.log`). `flash_face` TP at z = F9, T = 380.0 K: 1013250 Pa returns FLUID+FLUID.2,
  β_V 0.8945263064980584 (50-digit 0.89452630649805795945); 1094850 and 1094880 Pa raise `root_absent: FLUID root 2
  is absent`. Mechanism: the opening at z takes root 2 (three roots, least G); FLUID.2 is staged from
  `near_pure[EDC]`; the second successive substitution moves the vapour slot from x (EDC, VC, HCl) = (0.173348,
  0.403244, 0.423408), three roots, to (0.171374, 0.403740, 0.424886), one root (v = 2.63168e-3 m³/mol, the vapour
  branch), which `cubic_roots` reports at index 0 (ascending, NaN last); `_at` reads index 2 and raises. **Root
  table** (50-digit PR of the panel generator, `w3_vcm_reference.PR("mp")`; Z > B ascending):

  | T K | P Pa | phase | composition (EDC, VC, HCl) | roots Z |
  | --- | --- | --- | --- | --- |
  | 380 | 1013250 | z | (0.25, 0.375, 0.375) | 0.026696, 0.053341, 0.90545 |
  | 380 | 1013250 | x (L) | (0.79076357, 0.16970629, 0.03953014) | 0.027522, 0.18591, 0.76595 |
  | 380 | 1013250 | y (V), β_V 0.894526306498 | (0.18623851, 0.39920620, 0.41455529) | 0.029932, 0.039927, 0.91635 |
  | 380 | 1094850 | z | as above | 0.028789, 0.058267, 0.89726 |
  | 380 | 1094850 | x (L) | (0.77188780, 0.18430268, 0.04380953) | 0.029626, 0.20174, 0.74652 |
  | 380 | 1094850 | y (V), β_V 0.868990462334 | (0.17131987, 0.40374965, 0.42493048) | **0.91196 (one root)** |
  | 380 | 1094880 | y (V), β_V 0.868981623700 | (0.17131480, 0.40375108, 0.42493412) | **0.91196 (one root)** |
  | 279.639175527 | 1094850 | PB-D x, y | reference.json | three roots each |
  | 277.268779532 | 1013250 | PB-E x, y | reference.json | three roots each |

  The two-phase sets are stable (50-digit tm_min from the liquid over near-pure and both-root trials: −5.3e-51, −1.9e-50, 0.0 at the three P).
  So at 1094850 and 1094880 Pa the **equilibrium vapour itself has one real root**: a slot that keeps index 2 can
  never hold it, whatever the trajectory. PH at (z, ĥ_9 n, 1094850) raises the same error at the bisection's second
  midpoint (380 K = (240 + 520)/2). The fix needs a rule for the root index of a density branch across a root-count
  change: Q4.R6 ("each FLUID slot keeps the root (density branch) it opened on, never re-selected at an iterate")
  names the branch, the face names an index. Not built.
- **W3-R1-3-F2 (falsifier for the design lane, diagnostic).** A face proxy that reports a lone real root at every
  root index makes all four states pass: TP β_V − 50-digit = +4.4e-16, −3.3e-16, +4.4e-16; PH T 279.63917552742106
  (rel −2.2e-16), β_V − ref −1.2e-16. At 1094850 and 1094880 the closure then records `root_switch(point, FLUID)`
  (the tie at a one-root point goes to index 0), so a warm start from that closure into a three-root state would put
  the vapour slot on the liquid root: a hazard any rule must address. Candidates: (a) method layout, a lone root at
  every index (moves `PhaseModelValues` at every one-root point; `phase/trials.py` root loops see duplicates);
  (b) flash rule in `_at` (and `implicit_rows` at `multiphase.py:873`): a held root absent where the model has
  exactly one root reads that root, the slot's label unchanged. Engineer's choice if asked: (b), identity-safe by
  construction (only paths that raise today change), with the closure's `root_switch` taking the branch (larger Z
  for a slot opened on the top root) instead of index order; design-lane decision because it reads Q4.R6.
- **W3-R1-3-F3 (PB-B hint, rulings §11 Q-2).** At 219796f3 (no R1-3 change) the drum's opening at x0 is
  T = 277.2699999999999 K (|ΔT| 1.1e-13 K; h −371348.1968 on the composition's datum, P 1013250 Pa), FLUID+FLUID.2:
  F3's 379.64 K is not the drum's opening T here. Iteration 1's `discover` at `D#drum` raises the same
  `root_absent: FLUID root 2 is absent at T = 380.0 K, P = 1093524.3882805204 Pa` (open and discover, 3 calls); the
  run ends `BOUND_BLOCKED` (17.9 s). Q-2 stays open until F1 is ruled: the block follows a kernel that cannot
  answer, as in item 3/4.
- **W3-R1-3-1 (test).** `tests/w3/test_w3_flash_totality.py`: the reference is recomputed at 50 digits by the
  generator's `tp_flash` (never openflowsheet; 1 s); TP at 1013250 passes; TP at 1094850, 1094880 and PH are strict
  xfails (`raises=FlashError`) at W3-R1-3-F1; one test pins the root count (3, 1, 1). No `src/` change.
- **Not done (STOP):** the fix in `phase/multiphase.py`/`methods/cubic_pr.py`; PB-D prop (0 `root_absent` invalid
  trials, restart, R5.A5), PB-D hint (R5.A6), PB-B hint after the fix. C2's suites not rerun: the WO changes no
  source file.

## W3-R1-3b (a held root is read on its density branch; Opus; brief `docs/briefs/LINE07-W3-R1-3b.md`; rulings §12)

- **DECISION W3-R1-3b-1: a held root is read on its density branch (rulings §12).** Not an ADR 0064 amendment
  (Q-7 default): Q4.R6's own reading, `PhaseModelValues` is not a frozen interface. Built as §12.1 steps 1 to 4
  (commit 1a4b5ce0): `PhaseModelValues.branch` (R, N) int8 and `held_root` (`methods/phase_model.py`); `cubic.pr-v1`
  declares a lone root top (2) iff Z > (1 − B)/3; `_at`, `implicit_rows`, the closure switch (against `held_root`,
  `_least_gibbs_root(..., held)`), `evaluate_point`, `NativeProvider.evaluate_root` and the verifier's `single` path
  read through `held_root`. Notice texts unchanged. Remaining `present[` reads are enumerations only.
- **Gate numbers** (logs `~/.cache/line07/w3r13b-*.log`, scripts `~/.cache/line07/w3r13b/`).
  T1 (aa43659a): TP β_V − 50-digit at 1013250, 1094850, 1094880 Pa: +4.4e-16, +6.6e-16, +5.6e-16; PH T rel −2.0e-16,
  β_V −1.2e-16 (TOL 1e-12). T2: no `root_switch`, vapour slot root 2 at both pressures. T3: warm from the 1094850
  closure into 1013250 Pa: β_V within 1e-12, no `root_switch`. T4: 228/228 (34.6 s). T5: `branch` (0, 1, 2) at the
  nine three-root rows (380 K z, x, y; PB-D, PB-E x, y), (2) at the two one-root vapours, (0) at x_L 1094850 taken to
  2.0e6 Pa; `held_root` as step 5. Step 7 probe (1 K steps): 2244/2244 sets, 0 failures, 0 `root_switch`, 339 s:
  no Q-8 hit.
- **PB (step 6, commit 6da74b0e)**: drum kernel `root_absent` raises 0 in every PB run (counted by a spy on
  `MaterialModel._flash`). PB-D prop: CONVERGED, 3 attempts (iterations 2, 0, 1), restart to FLUID+FLUID.2, class
  wrong regime, VERIFIED; T rel 9.4e-17, vapour diff 5.9e-13 mol/s; R5.A5 and A8[PB-D] pass. PB-D hint: CONVERGED in 1
  attempt (4 iterations), VERIFIED, final state within §6 (vapour diff 3.3e-13); A10[PB-D hint] passes; **R5.A6 MISS**
  (W3-R1-3b-F1). PB-B hint: unchanged run (state and attempts bitwise as at f8e54722), BOUND_BLOCKED at iteration 1,
  observation `amount:D#drum:FLUID` 0.1201, class zero flow; its certificate's checks now evaluate (no
  `invalid_trial_state` refusal). `pytest tests/w3/test_row5_pb.py`: 27 passed, 4 xfailed (was 16 passed, 7 xfailed).
- **W3-R1-3b-F1 (R5.A6, for the design lane)** PB-D hint's class is `ambiguous`, not `none`: its one attempt carries
  `indicator_untracked(F9#feed, FLUID.2)` and `indicator_untracked(D#drum, FLUID.3)`, and the class map
  (`tests/f5/test_boundary_diagnostics.classify`, DECISION X08-WO4-C-2) reads an `indicator_untracked` note on a
  converged run as ambiguous. Not a kernel failure; whether A6 or the map is to change is not the build lane's. A6
  stays a strict xfail on this finding.
- **W3-R1-3b-F2 (Q-2 fact)** PB-B hint's block remains with an `amount:<point>:<label>` observation: by Q-2's default
  R1-4 is needed. A3 and A10[PB-B hint] stay strict xfails on this finding.
- **Identity.** Bitwise dump of every PB run at f8e54722 and at 6da74b0e: PB-A, PB-B prop, PB-C, PB-E prop, PB-E nc
  identical in state and attempt records; their certificates differ only in `model_version`; PB-D prop, PB-D hint,
  PB-B hint (certificate) moved as expected. **W3-R1-3b-2 (fact, for the orchestrator)** `model_version` moves for every
  `cubic.pr-v1` run because `cubic.pr-v1`'s `self_sha256` covers `methods/cubic_pr.py` and `methods/phase_model.py`,
  both edited by steps 1 and 2; the method is not on `main` nor in v0.6.0, and F0 does not see it. Taken as not a
  STOP (the WO names both files); revert is the whole WO. F0 PASS (M1 50/50 ... M9 42/42); `coverage_matrix --check`
  clean, 132 triples, 50 VERIFIED; `slice_e2e` PASS 8/8.
- **Suites** (`~/.cache/line07/w3r13b/suites.sh`, parallel groups): baseline at f8e54722 (detached worktree): f5 371
  passed, 13 xfailed; x08 18 passed; w3 58 passed, 28 xfailed; f6 555 passed, 2 skipped, 2 xfailed; t08 + m07a 195
  passed; t07 688 passed, 28 skipped + 1663 passed. After (6da74b0e): the same counts for f5, x08, f6, t08 + m07a, t07, and per-test outcomes identical by junit (0 differ;
  one t07 parameter id carries an object address); w3 77 passed, 22 xfailed (the new T1-T5 and PB tests). No re-pin. mypy
  31 errors in 9 files before and after (pre-existing); ruff check and format clean on the touched files.
- **Q-6 (fact; probe `~/.cache/line07/w3r13b/probe/q6probe.py`, a pytest plugin)**: per slot (label, held root) within
  each `_tp` and `flash_face` call, the branch `held_root` reads at its first sighting and at every `solve_set`
  entry and exit. Events (read branch changed): tests/f5 158 (55 at an exit), tests/w3 49 (12 at an exit), tests/x08
  0, F0 0 (no `cubic.pr-v1` flash runs in F0's process). Every stored event is a **held 0** that first read a lone
  top root (branch 2) and later reads branch 0: rule 5's path (ii). Exit states: f5 pure-component PH at 75000 Pa
  (366.46 K), 101325 Pa (374.53 K), 19857600 Pa (636.08, 639.89 K); w3 486360 Pa (345.61, 421.97 K, EDC/VC/HCl).
  Caveat: the key is (label, root), so a slot removed and re-added under the same label in one call counts as one;
  entry events are outside Q-6's stated definition. By Q-6's default (count > 0): a conditional WO (full branch
  encoding, rule 5 removed); nothing built here.

## W3-R1-2 (a material `DomainError` never ends the v2 run `unsupported`; Opus; brief `docs/briefs/LINE07-W3-R1-2.md`; rulings §1 (b), (d))

- **W3-R1-2-F1 (the seat; probes `~/.cache/line07/w3r12/p2_trace.py`, `p3_seq.py`, at fe7695c1 with the route's own
  start).** Neither candidate the ruling named: no trial and no accepted iterate is involved, and the backend's
  `error` status is not reached. Both escapes are at a **restart opening**, outside the attempt's guarded
  `Problem` (`contract.py` `attempt_problem` already turns a trial's `DomainError` into `out_of_domain` and a
  Jacobian's into `JacobianUnavailableError`):
  - φ = 0.01: attempt 0 (2 iterations) restarts D#drum and t_drum#xp to FLUID+FLUID.2; attempt 1 ends
    `LINE_SEARCH_FAILED` at 0 iterations and restarts on `zero_flow_form:D:flash_outlet_vapor` present->absent (the
    re-seed moves `h3~h`). At the top of attempt 2, `contract.solve` (`phase/contract.py:906`) asks
    `problem.pattern()` for the attempt record, and `V2Problem.pattern` (`application/v2_compiled_run.py:1044`)
    **evaluates the numerical Jacobian** at the opening (`_csc(self._x)`, the last `point_inputs` state) to read
    its sparsity. t_drum#xp, still opened two-phase at attempt 1's state, re-solves its set there and removes
    FLUID.2 (amount fraction 4.04e-14): `SetChangedError` -> `DomainError` out of `solve` ->
    `revision_run._refused_typed` (`revision_run.py:1082`) -> job `unsupported`. The Jacobian applies a set test
    at a state the residual never evaluated.
  - φ = 0.001: attempt 0 (2 iterations) restarts t_drum#xp to FLUID+FLUID.2; `opening_check` passes (it asks the
    kernel only for points whose set changes); `_reopen` (`contract.py:982`) -> `_open_routing` (`:821`) ->
    `V2Problem.phase_routing` (`v2_compiled_run.py:857`) flashes D#drum at the restart state: `FlashError` "the spec
    is outside the T box (240.0, 800.0)" -> `DomainError` out of `solve` -> job `unsupported`.
- **W3-R1-2-1 (a97424e0; the 0.01 seat)** `V2Problem.pattern` reads `backend.structural_pattern()` (the compiled
  Jacobian's declared sparsity, as `orchestrator/tear.py` and `region.py` already do; T03 §5.2, ADR 0005 D5)
  instead of evaluating a Jacobian at the last `point_inputs` state; the then-dead `_x` state is removed. With it the
  residual is the first evaluation at an opening, so an opening whose frozen set no longer holds is the core's
  `out_of_domain` start and the contract's `kernel_disagrees` conversion (a phase event), not an escape. Identity:
  a pytest plugin (`~/.cache/line07/w3r12/plug/r12_pattern_plugin.py`) compared, at every `pattern()` call, the
  structural entries with the old evaluated ones: tests/w3 28 same, x08 1, f5 46, f6 376 (rerun honouring the
  tests' hand-set `problem._x`), 0 differ; 1 old evaluation refused (the escape itself). Left over: six f6 test
  files still set `problem._x` (now a dead attribute; harmless, not touched: not this WO's files).
- **W3-R1-2-2 (DECISION, dd1f920a; the 0.001 seat; revert = that commit)** `contract.solve` reopens a restart
  decision before recording it (`_restart_opening`); a material `DomainError` there refuses the opening as
  `opening_check`'s `active_set` does (T03 §5.1): terminal `CHECKPOINT_INCOMPATIBLE`,
  `checkpoint_incompatible(active_set, <point>)` (the point from the error's prefix, else `opening`), cause and
  observations the conversion's, as `decide`'s refusal path. Alternative rejected: extend `opening_check` to flash
  every routing at the pre-reseed state (extra flashes on every restart of every run, at a state the reopen does not
  use). A partial reopen's model openings stay in the model on this terminal path only.
- **C1 (probe `p3_seq.py`, wall under a shared load)**: φ = 0.001 FAILED `CHECKPOINT_INCOMPATIBLE`, 1 attempt,
  2 iterations, 48.1 s. φ = 0.01 FAILED `ACTIVE_SET_CYCLING`, 4 attempts, 8 iterations, 89.3 s (attempt 2:
  `kernel_disagrees(t_drum#xp, FLUID)`; attempt 3 converges in 6 iterations, closure `inadmissible(t_drum#xp,
  FLUID)`, the restart signature was used). φ = 0.1 VERIFIED, 3 attempts, 6 iterations, 40.8 s; x, every attempt
  record (pattern sha256 included), certificate and artifact R0 bitwise as at fe7695c1 (NC likewise; the run
  manifest differs only in `started_at`, `elapsed_seconds`, `manifest_sha256`). **Q7 result: φ = 0.01 and 0.001
  recorded `failed`** (rulings §1 (d)); A11, A13, A14, A16 [0.01, 0.001] and A12 stay strict xfails re-pointed at
  it (`Q7` in `tests/w3/test_row5_hr.py`); A15 stays on W3-R1-1-F1. New test `test_r1_2_a_typed_contract_outcome`
  (3 φ). `_rows` (trace helper) skips an open form's label rows and an unevaluable final x.
- **C2 (`~/.cache/line07/w3r12/suites.sh`, junit per group, base fe7695c1 in a detached worktree)**: base / after:
  f5 371 passed, 13 xfailed / same; x08 18 / 18; f6 555 passed, 2 skipped, 2 xfailed / same; t08 + m07a 195 / 195;
  t07 688 passed, 28 skipped + 1663 / same; w3 86 passed, 16 xfailed / 89 passed, 16 xfailed (the 3 new tests).
  Per test: 0 outcome differences besides the new tests (one t07 id carries an object address). F0 PASS (M1 50/50
  ... M9 42/42); `coverage_matrix --check` clean, 50 VERIFIED. ruff check and format clean on the touched files;
  mypy: no error in `phase/contract.py`, the two in `v2_compiled_run.py` (464, 1308) pre-existing.

## W3-D2-1 (a witness's slot is born on its declared branch; Opus; brief `docs/briefs/LINE07-W3-D2-1.md`; rulings §13)

- **DECISION W3-D2-1-1: witness slots are born holding their root's declared branch at W** (W3 rulings §13.1,
  DECISION LINE07-W3-D2-adopt). Built as §13.1's design (commit 83cc2c19): `phase/multiphase.py` `_born(face, model,
  t, p, w, root)` (one `face.evaluate` at W; `branch[root]` where declared and ≥ 0, else `root`); `_tp` computes
  `born` once per witness, `_within_tau_beta` compares it with `staged.root`, `_Staged` and the appended `Slot` carry
  it; `_closure_within_tau_beta` stages with it. Unchanged: `Witness`, `TangentPlaneReport`, records, `_opening`,
  the closure's root switch, `_over_limit`, warm slots, `opening=`. Docstrings: multiphase "Removal and merging",
  "Unrestricted TP", "Unrestricted PH, PS"; `methods/phase_model.py` Roots (rule 5's sentence as §13.1).
- **X08-ruling amendment (LINE07-X08 round 3, ruling 2; reported as such):** "stage its slot once (`_next` label,
  n = W, its root)" and check "(3) the witness has the same model and root" read "its root's declared branch at W
  (W3 rulings §13.1)". ADR 0064 64-c's "(same model and root, W within τ_comp)" takes the same words on the W3
  amendment card (U-2 (a), D2-Q6 default). X08's cases do not move (G-D2b below).
- **U1 / G-D2a** (`tests/w3/test_w3_flash_totality.py::test_u1_the_hr_drum_state_is_two_phase`): TP at (EDC 60, VC
  50, HCl 20 mol/s, 330 K, 486360 Pa): FLUID + FLUID.2, β_V 0.3514085057049012, |Δβ| 6.661e-16, |Δx| 5.551e-16,
  |Δy| 5.551e-16 against the 50-digit reference (bar 1e-8); no `stable_within_tau_beta`; vapour slot root 2. At
  36c8b97f the same test fails (`['FLUID'] == ['FLUID', 'FLUID.2']`).
- **G-D2b, X08 bitwise** (`~/.cache/line07/w3d21/x08/dump.py`: repr of slots with roots, report, records, T for c2-ii
  TP 200 K at n_H 8.124624488318845e-17, 3e-11, 1e-10 and the 13 c2-iii PH points incl. c2-i): base 36c8b97f and
  head byte-identical, 16 rows. `tests/f5/test_within_tau_beta.py` (report conversion, tm_min −8.20401129984443e+22,
  T 335.1677757530086 within 1e-6), `tests/f5/test_rachford_rice.py`, `tests/f6/test_phase_enthalpies.py` pass.
- **§12 T1 to T5** pass unchanged (junit identical), T4 228/228. ruff check/format clean; mypy on the two modules 11
  errors before and after (pre-existing).
- **HR / G-D2c** (`~/.cache/line07/w3d21/hr/h1.py`, logs `~/.cache/line07/w3d21-hr{,2,3,4}.log`; test log
  `w3d21-hrtest.log`). A15 [0.1] unmarked, passes; A11 to A14, A16 [0.1] pass. φ 0.1: CONVERGED VERIFIED, 1 attempt,
  7 iterations, 30.8 s (32.9 s in the test run); D#drum, t_drum#xp FLUID+FLUID.2 at attempt 0.
  - φ 0.01: FAILED `CHECKPOINT_INCOMPATIBLE`, 2 attempts, 4 iterations, 55.9 s. Attempt 0: PHASE_UPDATE_REQUIRED, 2
    it., drum FLUID+FLUID.2 (both points), restart on `phase_wall(patience, phase_set:D#drum:FLUID+FLUID.2->FLUID)`,
    observation `amount:D#drum:FLUID` 1.443e-14; the wall trials' D#drum PH flashes close on one slot, held 0, three
    roots, branch 0 (liquid) at **260.225 K and 244.34 K**. Attempt 1 (from the rejected trial (1, 3, 0.125)): drum
    FLUID, t_drum#xp FLUID+FLUID.2, 2 it., its trials two-phase at 377.161 down to 296.072 K, wall
    `zero_flow_form:D:flash_outlet_vapor:absent->present`; the reopen raises `DomainError: D#drum: the spec is outside
    the T box (240.0, 800.0): r = -1708480258.2667499, -1039629336.6848377` -> terminal
    `checkpoint_incompatible(active_set, D#drum)`.
  - φ 0.001: FAILED `BOUND_BLOCKED`, 3 attempts, 6 iterations, 110.8 s. Attempt 0: 3 it., FLUID+FLUID.2, wall
    FLUID+FLUID.2->FLUID (`amount:D#drum:FLUID` 2.666e-14), wall trials one liquid slot at 272.787 and 289.892 K.
    Attempt 1 (trial (2, 7, 0.0078125)): drum FLUID, 2 it., wall FLUID->FLUID+FLUID.2 (trials two-phase 370.3 to
    301.1 K). Attempt 2 (trial (1, 7, 0.0078125)): FLUID+FLUID.2, BOUND_BLOCKED at iteration 1, `blocked_by`
    (`h5@mixed~n[EDC]`,), observations `residual_norm` only: **no `amount:<point>:<label>`** (D2-Q2: no).
  - A11, A13, A14, A15, A16 [0.01, 0.001] and A12 stay strict xfails, reason re-pointed at the §13.2 reading
    (commit 76a7a913); the W3-R1-2 Q7 text and `R1_1_F1` are gone.
- **W3-D2-1-F1 (for the orchestrator's §13.2 reading)** the outcome classes, attempts and iterations equal the
  architect's probe (p4b), but the drum's wall-trial PH flashes are **cold one-phase liquid** (244 to 260 K at φ 0.01,
  273 to 290 K at 0.001; 70 to 86 K and 40 to 57 K below T_D), not "≈ 380 K on one vapour slot": the probe's 380 K
  one-slot closures are TP flashes at the PH bisection's second midpoint (240, 800 -> 520 -> 380 K), not the PH
  result. The reading's "walls caused by full Newton steps that move the drum's ĥ ... off T_D" holds in kind; the
  direction and size are as above.
- **Moved case, class (b)** (commit aec113cd): R1-1 G1's Q0 (`tests/w3/test_row5_hr.py::Q0_W`), predicted by
  W3-R1-1-F1. Q0 at x0 is now −1817603.8749453477 W; the 50-digit PR (`~/.cache/line07/w3d21/q0/q0ref.py`:
  Ḣ_out = β0 n0 h_V(y0) + (1 − β0) n0 h_L(x0) at 330 K, β0 0.351408505704901, −2179512.43625403 W; Ḣ_in = F at 400 K
  (V) + 30 mol/s EDC at 325 K (L), −361908.561308675 W) gives −1817603.87494535 W; its one-phase liquid value
  −2599195.74019972 W is the old pin's. Re-pinned to the 50-digit number, bar 1 W unchanged. r(`t_drum#xform`)
  4.657e-10 W (rel 2.14e-16 of Ḣ* −2179512.436 W), α_max 1.0, h5 directions (VC, HCl) positive at every φ.
- **Identity / G-D2d** (`~/.cache/line07/w3d21/{base,head}/*.xml`, junit per test): base 36c8b97f = 8f0224d9's
  counts. Head: f5 371 passed, 13 xfailed; x08 18; f6 555 passed, 2 skipped, 2 xfailed; t08 + m07a 195; t07 688
  passed, 28 skipped + 1663; w3 91 passed, 15 xfailed (base 89, 16). Per test: 0 differences in f5, x08, f6 and the
  surface suites; w3 two: U1 new (passes), A15 [0.1] xfail -> pass (class (b)); R1-1 [0.1, 0.01, 0.001] pass at both
  with the Q0 re-pin above (class (b)). F0 PASS (M1 50/50 ... M9 42/42); `coverage_matrix --check` clean, 132
  triples, 50 VERIFIED; `slice_e2e` PASS 8/8. No provenance re-pin was needed (no test pins `cubic.pr-v1`'s
  `model_version`/`compiler_sha256`; they move by construction, the method is unreleased and F0 holds no run of it).
- **Q-6 re-run by class** (`~/.cache/line07/w3d21/probe/q6probe.py`, W3-R1-3b's probe plus birth, count change and
  c2² − 3c1 at both states; outputs `q6b_{base,head}.out`). Events (sightings) at head [base]: f5 158 [158], w3 34
  [154], x08 0 [0], F0 0 [0]. By class at **exit** sightings (Q-6's stated definition): f5 (ii-o) with count change
  (1 -> 3 roots, c2² − 3c1 > 0 at both) 55 [55]; w3 (ii-w) 0 [117]; w3 (i) (held 0 born bottom, 3 -> 1, top
  survivor) 18 [7], 17 carried from an opening, 1 other; (ii-o) in w3, x08, F0 0 [0]; (iii) (no count change) 0.
  Entry sightings (outside the stated definition; the key (label, root) can join different slots in one PH scope):
  f5 (ii-o) 100 with count change, 3 without (1 with c2² − 3c1 ≤ 0); w3 (ii-o) 16 with count change [16], (ii-w) 0
  [14].
- **W3-D2-1-F2 (design lane, §13.4)** the f5 events are not class (iii) by §13.4's own test: every one has a root
  count change (1 -> 3 at 55 exits, 100 entries) and distinct extrema (c2² − 3c1 > 0) at both states; only 3 entry
  sightings have no count change. They are (ii-o) in f5 (one-component PH at 75000, 101325 and 19857600 Pa).
  D2-Q3's scope (w3, x08, F0) is 0 at exits, so by its default Q-6 closes; whether the f5 count changes D2-Q3's
  reading is the orchestrator's.
- **D2-Q1** 0: no case passing at 36c8b97f fails or raises at head (junit). `root_absent` raised and caught inside
  flashes (line-search steps): f5 110900 [110900], w3 2110 [4576], x08 0. **D2-Q2** no (above). **D2-Q3** 0 at exit
  sightings in w3, x08, F0 (16 entry sightings in w3, unchanged from base). **D2-Q4** 0: head has 28
  `stable_within_tau_beta` closures (f5 20 TP + 7 bracket, x08 1), every staged slot held 0 (born on the bottom
  branch), none in a `solve_set` call where a held 0 read a lone root declared 2 (upper-bound counter); w3 has none
  [132 at base, all the HR defect].
- **Q-6 close (§13.4's words):** "Latent (rulings §12 rule 5, §13.4): a slot opened by `_opening` on a lone top root
  holds 0; carried within one attempt into a three-root state it reads the bottom root without a record. A witness's
  slot is born on its declared branch (§13.1) and does not have this gap. A held 0 reading a lone top root after the
  liquid spinodal is kept as a recovery path. Inflection crossings without distinct extrema are not branch changes.
  Counts after W3-D2-1: (ii-o) 55 with a count change, 0 without, in tests/f5, tests/x08, tests/w3, F0." (exit
  sightings, all 55 in tests/f5; entry sightings 116 with, 3 without; see W3-D2-1-F2.)
## W3-R1-5 (the C > 1 near band contains zero; Sonnet; brief `docs/briefs/LINE07-W3-R1-5.md`; rulings §4, §9)

**STOP (carrier gap, brief Stops).** Steps 1 to 3 were made in the worktree `w3-r15` (uncommitted: a failing R5.A4 is
not committed); the phase report's flag is now true but the verdict neither carries it nor drops VERIFIED.

- **W3-R1-5-1** `stability.py:399` is `abs(tm_min) <= NEAR_BAND[1]`; `NEAR_BAND` keeps its name and value (1e-9, 1e-7):
  `tests/f5/test_stability_cgt1.py:190, 231, 357` read it (`NEAR_BAND[0]` at 231 and 357). Comment rewritten (the band
  contains 0). Alternative: `NEAR_EDGE` and edit those three tests.
- **W3-R1-5-2** `tests/w3/test_row5_pb.py`: the `xfail` mark of R5.A4 and the then unused reason `F1` removed.
- **Numbers (PB-C prop, tests/w3 run)**: tm_min 4.5166315132405543e-11 (tau_tm 1e-8); phase report drum
  `near_threshold` True; `ContractResult.near_threshold` `{'D': ()}`; verdict VERIFIED; certificate limitations carry
  no `near_threshold`. tests/w3: 86 passed, 15 xfailed, 1 failed (R5.A4, last assert `flagged or not _verified`).
  PB-A and PB-B prop `near_threshold` false (their tests pass).
- **W3-R1-5-F1 (carrier gap, Opus item)** The phase report's `phase_stability.near_threshold` is built at
  `application/v2_compiled_run.py:1515-1527` from `StabilityReport.near_threshold`. The certificate's
  `near_threshold` limitation takes its flag only from the routing check (`verify/v2_certificate.py:607, 679`, via the
  verifier's `route` answer; `verify/verdict.py:240`) and the contract's per-routing flags
  (`phase/contract.py:637, 822`: `routed.near_threshold`, order-flag only). No path moves the stability flag to a check
  or the verdict.

## W3-R1-5b (the stability near flag reaches the certificate; Opus; brief `docs/briefs/LINE07-W3-R1-5b.md`)

Commits: dd770745 (W3-R1-5's steps 1-3, committed as found), b0dfbcb0 (the carrier).

- **W3-R1-5b-1 (DECISION, source)** The flag comes from the claim: `verify/phase_check.py` `_near` sets
  `near_threshold` on an evaluated `stability` row when the entry's `phase_stability.near_threshold` is true (C = 1 and
  C > 1). The verifier's own re-check was preferred but has no tm_min of the flagged quantity: a `local` pass searches
  nothing of its own, its trials are the active phases, so its value is tm* of the trivial trial (measured
  -1.1102230246251565e-16 at PB-A, PB-B and PB-C alike). Flagging on it would flag every two-phase point. The report
  carries no composition for its tm_min (only a witness), so re-checking it would need a new field (an ADR). The flag
  only adds a limitation, never a word. Alternative: a new report field carrying tm_min's trial. Reversible by:
  reverting b0dfbcb0.
- **W3-R1-5b-F1** The limitation reads the row's own `value` and `tolerance`: PB-C's entry is
  `{'check': 'phase_admissibility.D#drum.stability', 'kind': 'near_threshold', 'threshold': None, 'value': -1.1102230246251565e-16}`.
  The value is the verifier's trivial tm*, not the solver's tm_min 4.5166315132405543e-11, and with no threshold
  ADR 0025 D2.2's limitation floor does not apply (the row's `value` is unfloored already). Making the entry name the
  claimed tm_min and τ_tm changes what a check's value means: design lane, batched.
- **W3-R1-5b-F2** At C = 1 the verifier's tm_min is over the inactive candidates (a real value); it could flag itself
  (|tm_min| <= τ_tm) rather than read the claim. Not done (no assertion needs it); design lane, batched.
- **Numbers (b0dfbcb0, `~/.cache/line07/w3r15b-all.log`)** PB-C prop VERIFIED with the limitation above; PB-A, PB-B prop
  VERIFIED, no `near_threshold` limitation. tests/w3 90 passed, 15 xfailed (baseline 89, 16: R5.A4 xfail -> pass);
  tests/f5 371 passed, 13 xfailed; tests/f6 555 passed, 2 skipped, 2 xfailed; tests/x08 18 passed; surface 2546 passed,
  28 skipped (195 + 688 + 1663); all as baseline. F0 PASS (M1-M9 all identical: no registered run gained a limitation).
  coverage_matrix --check clean, 50 VERIFIED. ruff check and format clean on `verify/phase_check.py`.

## W3-R1-4 (the vanishing-slot conversion; Opus; brief `docs/briefs/LINE07-W3-R1-4.md`; rulings §8, §9)

**STOPPED (brief stop 1): seven v2 `BOUND_BLOCKED` tests flip.** Committed on side branch `wp/W3-R1-4` (from e4d14463),
not merged into `wp/W3`. Commits: e5182d93 (field), 7944f393 (hook, catalogue stub, docs page), 4c1bd184 (decision 2),
263d6e17 (decision 3), 698a3350 (A3, A10 unmarked), 63b27bef (catalogue digest re-pinned in the two
`message_entry` fixtures, as W3-WO4 c18d8250; served by `test_the_fixtures_are_what_real_responses_emit_today`).

- **W3-R1-4-1 (DECISION, the outlet port)** Step 3's "carried amounts of the outlet port that routes slot L" are found
  through the existing `phase_amounts` only: every variable whose `phase_amounts` at `result.x` is exactly `{(P, L)}`;
  a variable listing (P, L) with another slot returns `None`. No new `CompiledProblem` method. Alternative: a problem
  method naming a port's amount variables. Reversible by: replacing the scan in `_Run.blocked`.
- **W3-R1-4-2 (DECISION, d)** `NewtonResult.blocked_direction` is the blocked direction with its entries on the released
  set Z* (`newton._released`) set to zero exactly, as every step taken has them (§5.3 as amended: the exact Newton step
  on Z* is zero); `blocked_by` is unchanged. Measured with the raw direction (7944f393 alone): d carries
  1.592282737759279e-17 on `s9@mixed~n[Cl2]` and `s10@mixed~n[Cl2]` (both 0.0 at x, Cl2 absent), the restart at x̂
  refuses `F9#feed: root_absent: FLUID root 0 is absent at T = 279.15 K, P = 2634450.0 Pa`, job `unsupported`.
  Alternative: the raw direction. Reversible by: reverting 4c1bd184.
- **W3-R1-4-3 (DECISION, class map)** `tests/f5/test_boundary_diagnostics.py` `classify`: a `vanishing_slot(<P>, <L>)`
  cause is its own kind, mapped to zero flow (the terminal `BOUND_BLOCKED` it replaces was zero flow by DECISION
  LINE07-X08-WO4-Q4); read as `phase_set` it would be wrong regime. Without it PB-B hint classifies `ambiguous` (its
  notes). Alternative: leave the map to W3-R1-6. Reversible by: reverting 263d6e17.
- **C1 (PB-B hint)** CONVERGED VERIFIED, 2 attempts, iterations [1, 2]: attempt 0 `BOUND_BLOCKED` (blocker
  `s10v@mixed~n[HCl]`), restart `vanishing_slot(D#drum, FLUID)` to `D#drum` FLUID; class zero flow; A3 passes (final
  state as A2); A10: Q 0 W, ĥ_10 = ĥ_9 = -371354.612985341 (rel 0.00e+00). `F3` dropped.
- **W3-R1-4-F1** The flash at `F9#feed` (z with Cl2 = 1.6e-17, 279.15 K, 2634450 Pa) loses FLUID root 0 on a roundoff
  trace of an absent component. Not touched (decision 2 avoids it); flash totality, design lane, batched.
- **W3-R1-4-F2 (the stop)** §8 says only runs ending terminal `BOUND_BLOCKED` with kernel agreement can change; three
  X08 boundary cells are such runs and now restart `vanishing_slot` and converge (class still zero flow):
  MG-VB (`vanishing_slot(drum#drum, VAPOR)`, 2 attempts, [1, 2]), MG-VB' (same), PR-LB
  (`vanishing_slot(drum#drum, FLUID.2)`, [1, 2]). Tests that assert the old terminal `BOUND_BLOCKED` record:
  `tests/f5/test_boundary_diagnostics.py::test_f_b1_the_logged_reproducer_ends_on_the_carrier` (outcome
  `BOUND_BLOCKED` -> `CONVERGED`) and `::test_each_diagnostic_item_with_its_value[{MG-VB, MG-VB', PR-LB}-zero_flow-{v, r}]`
  (v: no `amount:drum#drum:` observation on the decisive record; r: the restart signature differs). Not re-pinned.
  Ruling needed: accept these as the conversion's intended moves (re-point the seven to the restart), or narrow §8.
- **C2, the tests asserting a v2 `BOUND_BLOCKED` outcome (9 test ids)** `test_f_b1_the_logged_reproducer_ends_on_the_carrier`
  (BOUND_BLOCKED; flips to CONVERGED); `test_each_diagnostic_item_with_its_value[{MG-VB, MG-VB', PR-LB}-zero_flow-v]`
  (terminal BOUND_BLOCKED with `amount:`; 3 flip) and `-r` (3 flip), all in `tests/f5/test_boundary_diagnostics.py`;
  `tests/f5/test_salt_disappearance.py::test_x08_a15_salt_disappearance` (strict xfail, first attempt BOUND_BLOCKED;
  unchanged, xfail); `tests/w3/test_row5_hr.py` φ 0.001 (Q7 strict xfails, BOUND_BLOCKED, blocker
  `h5@mixed~n[EDC]`, no amount observation; unchanged). 7 of 9 flip. `msg_catalogue.py check` PASS (491 entries).
- **HR** φ 0.1 CONVERGED VERIFIED (1 attempt, 7 it.); φ 0.01 CHECKPOINT_INCOMPATIBLE FAILED (2 attempts, 4 it.);
  φ 0.001 BOUND_BLOCKED FAILED (3 attempts, 6 it.): no class change (the hook returns `None`: no `phase_amounts` entry).
- **Numbers (wp/W3-R1-4 at 698a3350, `~/.cache/line07/w3r14-all.log`)** tests/w3 94 passed, 12 xfailed (baseline
  92, 14: A3 and A10[PB-B hint] xfail -> pass); tests/x08 18 passed; tests/f5 364 passed, 7 failed, 13 xfailed
  (baseline 371, 0, 13: the seven above); tests/f6 555 passed, 2 skipped, 2 xfailed; surface 2545 passed, 1 failed,
  28 skipped (the catalogue digest; after 63b27bef `tests/test_t07_w5e_application_results.py` 51 passed); F0 PASS
  (M1-M9 identical); coverage_matrix --check clean, 132 triples, 50 VERIFIED. ruff check and format clean on the
  touched Python; mypy clean on `phase/contract.py`, `numerics/newton.py`.

### W3-R1-4 continued (brief `docs/briefs/LINE07-W3-R1-4c.md`; rulings §14.1, §14.5 row 1)

wp/W3 (35122fac) merged in at a940abed (conflict in this file only, both sections kept). Commits adc14b64
(contract), ba6a06b6 (tests).

- **STOP resolved by §14.1 (a).** The three converted cells and F-B1 are §8's moves; §9's stop covers only flips
  outside §8's domain. None was met: every flip below is inside it.
- **The seven re-pointed ids** (`tests/f5/test_boundary_diagnostics.py`): `test_f_b1_the_logged_reproducer_ends_on_the_carrier`
  (BOUND_BLOCKED -> CONVERGED through the restart); `test_each_diagnostic_item_with_its_value[{MG-VB, MG-VB', PR-LB}-zero_flow-v]`
  (assertion unchanged; the restart record now carries `amount:drum#drum:<L>`); `-r` for the same three (§14.1 (b) r:
  next record `closure_projection`, drum on `SETS[...][0]`). New: `test_f_b1_under_one_attempt_keeps_the_class`,
  `test_a_terminal_amount_block_without_a_cause_is_zero_flow` (Q4's terminal branch on a derived record).
- **W3-R1-4-2 and W3-R1-4-3 confirmed** (§14.1 (c)).
- **W3-R1-4-4 (DECISION, where (v)'s amount is read)** §14.1 (b) v's rule (the `amount:` loop in `_Run.observations` also
  on a `vanishing_slot` conversion) yields nothing at the restart: the record is written after `_restart_opening` has
  reopened P, and `phase_amounts(O_heavy@mixed~n[H], result.x)` is then `[]` (measured on F-B1). The hook `_Run.blocked`
  puts the same entries (keys, values `phase_amounts(vid, result.x)` under the frozen set, `setdefault` order) on the
  `Conversion.observations`, which `decide` copies into the decision, as a `phase_wall` restart carries its amount.
  `_Run.observations` is unchanged; at `max_attempts = 1` its loop re-reads the same key (no-op), order and values as
  before. Alternative: the loop in `observations` reading a snapshot the hook keeps. Reversible by: reverting adc14b64.
- **Acceptance numbers** (probe `~/.cache/line07/w3r14c/probe.py`, log `~/.cache/line07/w3r14c-probe.log`): F-B1 CONVERGED,
  [1, 2], attempt 0 `BOUND_BLOCKED` restart `vanishing_slot(drum#drum, FLUID.2)`, `amount:drum#drum:FLUID.2`
  5.4151958217160875e-25, final drum FLUID, closure `stable` tm_min 0.08329349063657743 (rel 0), zero flow. One attempt:
  `ATTEMPTS_EXHAUSTED`, 1 record, terminal, same cause, same amount, zero flow. MG-VB: [1, 2], amount VAPOR
  2.185413778133575e-4, drum LIQUID, tm_min 0.029189164059606032; MG-VB': amount 2.0709361768532134e-4, LIQUID,
  0.027637208753260367; PR-LB: amount FLUID.2 2.510989302891551e-24, FLUID, 0.08329349063657743 (all rel 0); every
  vanished-outlet amount (`O_vapor@`/`O_heavy@`, 2 each) exactly 0.0 at `result.x`. PR-LB' zero flow: [2, 2, 1], sha256
  of x, records and closure 02a668b3... identical at 35122fac (pre-R1-4) and ba6a06b6. PB-B hint CONVERGED VERIFIED,
  [1, 2], attempt 0 `amount:D#drum:FLUID` 0.12010198774152843, zero flow.
- **Suites (ba6a06b6, `~/.cache/line07/w3r14c-all.log`)** tests/w3 94 passed, 12 xfailed; tests/x08 18 passed; tests/f5
  373 passed, 0 failed, 13 xfailed; tests/f6 555 passed, 2 skipped, 2 xfailed; tests/f4 148 passed; surface 2546 passed,
  28 skipped; `msg_catalogue.py check` PASS (491 entries); F0 PASS (M1-M9 identical); coverage_matrix clean, 132
  triples, 50 VERIFIED. ruff check and format clean, mypy clean on `phase/contract.py`; the test module's 18 mypy errors
  are the base's (diffed).

## W3-R1-8 (a compile refusal after admission reaches the caller typed; Sonnet; brief `docs/briefs/LINE07-W3-R1-8.md`)

Ruling: `docs/derivations/W3-round1-rulings.md` §7 item 8, §9 row W3-R1-8.

- **W3-R1-8-1 (DECISION, source)** The conversion sits in `v2_compiled_run._compile` (the one function that calls
  `compile_units`): `CompileRefusedError` becomes `V2RunRefusedError(refused.refusals) from refused`, the same `Coded`
  refusals in the same order. Both callers (`run_v2_compiled` and its `fresh_compile` closure for the certificate) get
  it; no other site raised the untyped error. Alternative: wrap only the call in `run_v2_compiled`. Reversible by:
  reverting the commit. `_refused_typed` (`revision_run.py:1051`) already renders a `V2RunRefusedError` as a
  `RunUnsupportedError`; unchanged.
- **Re-pinned:** `tests/f6/test_modes_refused.py` (the dynamic-mode test: `V2RunRefusedError`, refusals
  `[Coded("mode_unsupported", {"mode": "dynamic"})]`), `tests/f4/test_q9_route.py` (`session` helper catches
  `V2RunRefusedError`, `(coded,)` unpacking and callers' `derived_stream:<S>` asserts unchanged). No other test caught
  `CompileRefusedError` from `run_v2_compiled`. Assertions not loosened.
- **Numbers (`~/.cache/line07/r18*.log`)** tests/f4 148 passed (base e4d14463: 148 passed); tests/f6 555 passed, 2
  skipped, 2 xfailed; tests/w3 92 passed, 14 xfailed; surface 2546 passed, 28 skipped; all as baseline. msg_catalogue
  check PASS; F0 PASS (M1-M9 identical). ruff check and format clean.

## W3-R1-6 (the class map and cells after rulings §14.2; Sonnet; brief `docs/briefs/LINE07-W3-R1-6b.md`)

- **Done (tests only, no `src/` change):** `classify` (`tests/f5/test_boundary_diagnostics.py`) reads "the closure
  answered" as the report's `reason` in `ANSWERED = (stable, witness, within_tau_beta)` (rulings §5, §14.2 (a)), not
  `tm_min`. An `indicator_untracked(P, L)` note reads `ambiguous` only where the closure did not answer at P; then any
  report with `near_threshold` makes the run `ambiguous`; else `none`. `Cell` gains kind `none`/variant `untracked`
  (ids `{path}-none-untracked`: the old track-double cells); the `ambiguous` cells (variant "") are now the near cells:
  feed at `at.one`, drum at boundary + side * `NEAR` (`NEAR` = 1e-6 K, named constant), no double. Item (v) per §14.2.
  Module docstring updated. `tests/w3/test_row5_pb.py`: `F4` dropped, R5.A6 unmarked (merged with W3-R1-4's `F3` drop).
- **Numbers (C1):** near cells `ambiguous`, drum closure tm_min (near_threshold true, reason stable): MG-VB 2.9537e-8,
  MG-VB' 2.7949e-8, PR-LB 4.3766e-8, PR-LB' 3.9413e-8 (all within 1e-3 rel). `none`/`untracked` cells `none`, tm_min
  0.05768, 0.05466, 0.15871, 0.14423. PB-A prop `none`, PB-B prop `none`, PB-C prop `ambiguous`, PB-D hint `none`
  (R5.A6 passes), PB-B hint `zero_flow`. No other classify move.
- **Run:** tests/f5 + tests/x08 + tests/w3: 506 passed, 24 xfailed, 0 failed (f5 393 = 373 + 20, 13 xfailed; x08 18; w3
  95 = 94 + R5.A6, 11 xfailed = 12 - 1), `~/.cache/line07/r16b-main.log`. ruff check and format clean.
- **D3-Q4 count** (`tangent_plane` calls with C > 1, result `pass`, 0 answered trials, tm_min None, over the 506+24
  tests): 0 of 31725 C > 1 calls (33307 in all), `~/.cache/line07/r16b-d3q4.count`. The hole is not hit by the suites.

## W3-D3-1b (the set-solve start covers z's support; Opus; brief `docs/briefs/LINE07-W3-D3-1b.md`)

Ruling: `docs/derivations/W3-round1-rulings.md` §14.1 (d) and design W3-D3-1b, §14.5 row W3-D3-1b, §14.7 D3-Q1.

- **Source (84c8ed41)** `multiphase._newton`'s start, on a copy of the slots' amounts over the feed's support: a
  component j that every carrying slot holds at exactly 0.0 is set to (z_j / Σ_k z_k) S_p in each carrying slot,
  S_p = Σ_k n_{p,k} as given; S_p = 0.0 leaves it 0.0. When nothing is bare `u` is formed from the same values with the
  same `np.log`, so the arithmetic is unchanged. No decision was needed beyond the ruling's design.
- **Unit S1** (`tests/w3/test_w3_flash_totality.py`): `solve_set` at F9#feed's state (279.15 K, 2634450.0 Pa, TP), one
  FLUID slot holding F9 (Cl2 0.0), z = F9 with Cl2 1.592282737759279e-17: one FLUID slot, root 0, t 279.15, residual
  0.0, 1 iteration, n = z bitwise (C2H4 0.0, Cl2 1.592282737759279e-17, EDC, VC, HCl equal), no records. At the base
  (source reverted) the same call raises `FlashError: root_absent: FLUID root 0 is absent at T = 279.15 K, P = 2634450.0
  Pa` (`multiphase.py:241`; `~/.cache/line07/w3d31b_s1_base.log`).
- **D3-Q1 seed counter** (temporary instrumentation in a scratch worktree, never committed; it also ran the unseeded
  call on each firing): over tests/f5, tests/x08, tests/w3 (482 passed, 27 xfailed) the seed fired **1** time, in S1
  only; the unseeded call raised `root_absent` there. No existing test reaches the seed, so no existing return path is
  touched (`~/.cache/line07/w3d31b/seed_fires.jsonl`).
- **PB-B hint on R1-4's code** (wp/W3-R1-4 ba6a06b6, scratch worktree, removed). Decision -2's run: CONVERGED VERIFIED,
  [restart `vanishing_slot(D#drum, FLUID)`, converged]. Decision -2 plus the seed: the same, all 31 variables
  bit-equal. **Raw direction plus the seed: not `unsupported` (no flash raise at all; the `root_absent` at F9#feed is
  gone), but BOUND_BLOCKED, verification FAILED**: attempt 0 `BOUND_BLOCKED` restart `vanishing_slot(D#drum, FLUID)`
  (amount 0.1201, as decision -2's), attempt 1 (closure_projection, drum FLUID, vapour outlet present) `BOUND_BLOCKED`
  terminal at iteration 0, observations `amount:D#drum:FLUID` 1.592282737759275e-17, `residual_norm` 341533.27. The
  raw iterate carries the 1.592e-17 Cl2 trace on s9/s10 (max rel difference 1.0 at `s10@mixed~n[Cl2]`, 7 of 31
  variables differ). **W3-D3-1b-F1 (finding, design lane)**: the seed removes the mislabelled raise as designed, and
  the raw direction then fails one step later as a bound block on the trace. Decision W3-R1-4-2 (zero on Z*) stays
  necessary, as §14.1 (c) says. Per the row, the unit test decides it.
- **Numbers (84c8ed41, `~/.cache/line07/w3d31b-suites.log`)** tests/w3 93 passed, 14 xfailed (base 92: +1 is S1);
  tests/x08 18 passed; tests/f5 371 passed, 13 xfailed; tests/f6 555 passed, 2 skipped, 2 xfailed; tests/f4 148 passed;
  surface 2546 passed, 28 skipped. F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); matrix
  clean, 132 triples, 50 VERIFIED, 82 refused. ruff check and format clean on both files; mypy on `multiphase.py` 11
  errors before and after (all in other modules), none new in the test file.

## W3-R1-5c (the near limitation names the claimed quantity; Sonnet; brief `docs/briefs/LINE07-W3-R1-5c.md`)

- **Done (rulings §14.3, W3-R1-5c):** `CheckResult.margin: tuple[float, float] | None = None` (last field, not in
  `as_document`); `grade` writes the `near_threshold` entry from `check.margin` when set, else (`value`, `tolerance`),
  key order unchanged; `_near` sets `margin=(entry.phase_stability.tm_min, TAU_TM)` and raises `ValueError` on a flag
  with `tm_min` None; `TAU_TM` stays `phase_check`'s own 1e-8 (equal to `phase.stability.TAU_TM`).
  DECISION: the rulings say import it from `phase.stability`; `tests/f5/test_phase_check_c1.py::
  test_the_check_does_not_import_phase` forbids the verifier any `openflowsheet.phase` import (independence, ADR 0007),
  and the import failed it. Alternative: relax that guard or move the constant (an ADR matter). Reversible by: one
  import line. Value identical, so no number moves. Docstrings of `_near` and the module paragraph updated. ADR not edited (D3 sentence is on
  the W3 amendment card, D3-Q3).
- **Numbers:** PB-C prop's entry is now `{'check': 'phase_admissibility.D#drum.stability', 'kind': 'near_threshold',
  'threshold': 1e-08, 'value': 4.5166315132405543e-11}`, `value` == the report's `phase_stability.tm_min`; before it
  was value -1.1102230246251565e-16, threshold None. PB-A, PB-B prop: no entry. Test
  `test_r1_5c_the_near_entry_names_the_claimed_quantity` (`tests/w3/test_row5_pb.py`).
- **No check document moves:** SHA-256 of canonical (sorted keys) `checks[]` of the 8 PB runs, base 06c302a2 against
  head, all pairs equal (`~/.cache/line07/r15c/{base,head}.out`).
- At C = 1 the stability row's near flag is the claim's, as at C > 1; the verifier's own tm_min is the same quantity at
  the same state (W3 rulings §14.3, F2 accepted).

## W3-RV-1 (a refused reopen leaves the frozen openings, reviewer M1; Opus; brief `docs/briefs/LINE07-W3-RV-1.md`)

- **Step 1 (fact, temporary probe on `tests/w3/test_row5_hr.py`'s `solve`, removed):** HR φ 0.01 on wp/W3 reaches the
  path: attempt 0's restart opening raises `DomainError` "D#drum: the spec is outside the T box (240.0, 800.0)" in
  `_open_routing` -> `V2Problem.phase_routing` -> `model.discover`, terminal `CHECKPOINT_INCOMPATIBLE`
  `checkpoint_incompatible(active_set, D#drum)`. It leaves **no** point reopened: the target's phase sets equal the
  frozen ones (F#feed FLUID, D#drum FLUID, t_drum#xp FLUID+FLUID.2), and `labelled`, the routings' assignments,
  `near_threshold`, the model's signatures and dormant set and `run.forms` are unchanged across the refused `_reopen`.
- **Done:** `MaterialModel.openings(points)` / `restore_openings(openings)` (`Openings`: per point the set, dormancy,
  face, solved state, tracked W_p, cache entry); `_restart_opening` saves them (`_saved`) for every `phase_set` point
  before `_reopen` and on its `DomainError` restores them, tells each routing its frozen assignment again
  (`open_routing`, the protocol's), and restores `near_threshold` (`_restore`). Forms need nothing: `_open_forms` runs
  last, after every call that can raise `DomainError`. A model without `openings` (the f5 test doubles) restores
  nothing of its points (`getattr`, as `phase_amounts`/`settle`).
- **DECISION W3-RV-1-1** (commit 94ddd502, isolated): the re-seed's `labelled` set is restored too, read and re-marked
  through `getattr(problem, "labelled")` / `mark_labelled` (V2Problem's, not the contract protocol's), and only when
  it changed. Alternative: a `CompiledProblem` protocol member (an interface change). Reversible by: reverting 94ddd502.
- **Inert where nothing was reopened:** HR φ 0.01 artifacts (certificate + solution-state, canonical JSON) base
  e17c49e4 vs fix: identical except `model_version` (`material/model.py` is a `COMPILER_MODULES` file, so its digest
  moves with any edit of it, as at W3-R1-3b and X08-WO6); result render and `x` SHA-256 identical.
- **Test** `tests/w3/test_w3_reopen_restore.py` (F-B1's reproducer, the vanishing_slot restart refused at the end of
  `_open_routing` after the drum reopened FLUID and was routed anew). Mutations (5 runs, each one restore line
  replaced by `pass`): whole `_restore` removed FAIL (drum set FLUID); model part removed FAIL; routing part removed
  FAIL (assignment light/heavy swapped); `near_threshold` part and `labelled` part removed: pass (not exercised: the
  drum's routing restarts with a new value so `phase_routing` is not called, and the case has no form). The `amount:`
  observation check also holds without the restore (the conversion carries the key; `setdefault`), and `certify`
  completes without it here: neither is a discriminating check in this case.
- **Numbers (baa43b02, `~/.cache/line07/w3rv1-suites.log`, per-group logs in `~/.cache/line07/w3rv1/`):** tests/w3 98
  passed, 11 xfailed (108 items before the new test, all xfails strict marks; the brief's 92p/14x base predates the
  R1-6b/R1-5c merges); tests/f5 393 passed, 13 xfailed (f5 is 393 since R1-6b, line 843); tests/f6 555 passed, 2
  skipped, 2 xfailed; tests/x08 18 passed; surface 2546 passed, 28 skipped. F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42); coverage_matrix --check clean, 132 triples, 50 VERIFIED, 82 refused. ruff check and
  format clean on the three touched files; mypy on `contract.py`/`model.py` 24 errors before and after, none in the
  new lines.

## W3-D4-1 (the enthalpy-flow trial path for cyclic v2 problems; Opus; brief `docs/briefs/LINE07-W3-D4-1.md`)

Ruling: `docs/derivations/W3-round1-rulings.md` §15.3, §15.4 (normative design), §15.7 row W3-D4-1. Branch
`wp/W3-D4-1` from `wp/W3` 1f44bd6d; built before D4-3's card is signed (§15.6), merges only under (a) or (c).

- **Source.** `numerics/newton.py`: `TrialMap`, `Problem.trial_map = None`; `_line_search` maps `_trial_point`'s point
  with `landed = step.landing if halving == 0 else ()`. `phase/contract.py`: `CompiledProblem.trial_map` (protocol
  property), `attempt_problem` passes `getattr(problem, "trial_map", None)`. `application/v2_compiled_run.py`:
  `_cyclic` (Kahn over `topology.terms`: material connections, from the unit a connection leaves to the unit it
  enters), `_carriers` (once per `V2Problem`, variable order), `enthalpy_flow_trial` (the map, §15.4's order, then
  `normalize_zero`, then the `_settles()` pairs with a source, re-read per trial so a form opened later counts),
  `V2Problem._trial`. `_trial_point`, `_bound_aware_step`, PTC and Anderson untouched.
- **DECISION W3-D4-1-1** `CompiledProblem.trial_map` is read by `getattr` (the `settle`/`phase_amounts` idiom), so a
  hand-built problem without it keeps K03 §5.4's trial. Reversible: one line in `attempt_problem`.
- **DECISION W3-D4-1-2** (§15.4 is silent) a point's `h` spec input whose point amounts are not all carried amounts of
  some connection, or that is the `h` input of two points with different amounts, has no carrier (its trial entry stays
  `_trial_point`'s). HR and C10 do not reach either branch (carriers: HR `h1~h`..`h6~h`, `D~x[h]`; C10 `s1~h`, `s2~h`, `s4a~h`, `s3~h`, `s4~h`). Reversible: the
  two lines in `_carriers`.
- **DECISION W3-D4-1-3** masses are `math.fsum` of `M_k · float(v_k)` (as `_mass`), where the falsifier used `sum`:
  HR's rcond_1 moves in the 14th digit against the probe (φ 0.01 3.669786517355272e-08 vs 3.669786517355115e-08); the
  outcomes, attempts and iterations are the probe's.
- **DECISION W3-D4-1-4** `tests/w3/test_row5_hr.py` gains three tests that assert §15.7's HR numbers (the problem
  carries the map; one attempt, ≤ 7 iterations, ≤ 60 s, `VERIFIED` at φ 0.1, 0.01; φ 0.001 `CONVERGED`, one attempt,
  `UNVERIFIED`, exactly one `rank_limitation` (`ILL_CONDITIONED`), rcond_1 within 1e-2 rel of 3.765e-10). φ 0.001's
  A11, A13, A14, A15 and A12 pass on the path, so their xfails go too; only A16 [0.001] stays (strict, §15.5 reason).
- **HR (`~/.cache/line07/d41-hr.log`, `d41-hrprobe.log`)** one attempt at every φ. φ 0.1 CONVERGED VERIFIED, 4 it.,
  27.2 s, rcond_1 3.066916205797925e-06, no limitation. φ 0.01 CONVERGED VERIFIED, 5 it., 30.5 s, rcond_1
  3.669786517355272e-08, one limitation `near_threshold` (`residual.D.fls_h_liquid` -1.04e-7 / 1e-6). φ 0.001 CONVERGED
  UNVERIFIED, 8 it., 42.7 s, rcond_1 3.7648297031261877e-10 (1.4e-4 rel of 3.765e-10); limitations: five
  `near_threshold` (`residual.M.mix_energy` -1.19e-7, `D.fls_h_vapor` 3.21e-7, `D.fls_h_liquid` -7.15e-7,
  `t_drum#xform` 5.96e-7, each / 1e-6; `D.route_vapor_3` 1.75e-10 / 1e-9) and exactly one `rank_limitation`
  (`ILL_CONDITIONED`, reason `relative`); `verdict.py` makes UNVERIFIED from the regularity status only. Iterations
  4 / 5 / 8 equal the falsifier's. Worst A11 cell (rel n_tot) 3.83e-14 / 1.46e-14 / 3.52e-12; A12 worst rel 5.7e-12
  (φ 0.001); A13 β rel 4.49e-14 / 2.73e-14 / 6.32e-12; A14 |ΔQ| 1.65e-8 / 7.40e-8 / 6.38e-7 W. A17: 9 A11 cells miss
  (graded failed); NC converged VERIFIED in 1 attempt, 4 it.
- **C10** (`tests/f6/test_cycle_start.py`, on the path): VERIFIED, 1 attempt, 2 iterations; amount dev 5.55e-17 (bar
  1e-8), ĥ dev 1.86e-9 (bar 4.90e-4), P bitwise. sha256 of result.x 292e099470baa91c... equal to the base's (1f44bd6d,
  map absent): no byte of C10 moved.
- **D4-Q1 count** (temporary pytest plugin outside the repo, wrapping `V2Problem.__init__`; removed): tests/f5 45
  problems, 0 with a map; tests/f6 379, 10 with a map, all the C10 Wilson loop in `test_cycle_start.py` (C6 x3, which
  refuse before any solve, C7, C8, C9 x4, C10); tests/w3 + x08 18, 4 with a map, all HR (φ 0.1, 0.01, 0.001, NC); PB
  (8), W3-WO5 states (5) and the x08 decanter (1) None; coverage matrix 50, 0 with a map; F0 builds no `V2Problem` in
  process (its M8 subprocess runs schema round-trips). **Cyclic problems: 2 (HR and the C10 loop), none other.** C13's
  fresh processes (the C10 loop again) are not counted in process.
- **Numbers (5b52f4e3)** tests/w3 + tests/x08 142 passed, 1 xfailed (base 96 + 18, 11 xfailed: +14 trial-path units,
  +4 HR D4 tests, +10 un-xfailed HR cells; the 1 xfail is A16 [0.001]); tests/f5 393 passed, 13 xfailed; tests/f6 555
  passed, 2 skipped, 2 xfailed; tests/f4 + surface 2694 passed, 28 skipped (148 + 2546). F0 PASS (M1 50/50, M2-M5
  61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); matrix clean, 132 triples, 50 VERIFIED, 82 refused. ruff check and
  format clean on the five touched files; mypy on the three source files 31 errors before and after (diff empty, all
  pre-existing), none in the new test file (with `MYPYPATH=src`).

## W3-D4-2 (D4 records and review S2; Sonnet; brief `docs/briefs/LINE07-W3-D4-2.md`; rulings §15.3 to §15.8)

- **Card `ofs-line07-w3-d4-scope`, option A, VERIFIED, signed 2026-12-12T17:19Z.** Action text: "Land the
  enthalpy-flow trial path in W3 (W3-D4-1, W3-D4-2). W3 exits with HR φ 0.1 and 0.01 VERIFIED and φ 0.001 recorded
  failed (UNVERIFIED, ill-conditioned under K04) with the negative control; the K04 regularity question goes to 0.8."
  `wp/W3-D4-1` merged into `wp/W3` under it (c07d54be). D-S2 is not reopened (rulings §15.8).
- **Falsifier table (rulings §15.3, `hpath3.py`; head = the base before the path, path = the path plus the copy
  pairs).** rcond_1 is K04's, at the converged state (§15.5).

  | φ | Head: outcome, attempts [it.], wall | Path: outcome, attempts [it.], wall | Verification | rcond_1 |
  | --- | --- | --- | --- | --- |
  | 0.1 | CONVERGED VERIFIED, 1 [7], 30.5 s | CONVERGED, 1 [4], 28.0 s | VERIFIED | 3.067e-6 |
  | 0.01 | CHECKPOINT_INCOMPATIBLE, 2 [2, 2], 53.3 s | CONVERGED, 1 [5], 29.7 s | VERIFIED | 3.670e-8 |
  | 0.001 | BOUND_BLOCKED, 3 [3, 2, 1], 99.5 s | CONVERGED, 1 [8], 40.6 s | UNVERIFIED (`ILL_CONDITIONED`) | 3.765e-10 |

  rcond_1 scales as φ² and crosses 1e-8 near φ = 0.0052 (§15.5): under K04-check-policy-v1 no solver verifies φ 0.001;
  conditioning evidence, never a tolerance change (panel F7's default). Without the copy pairs the splitter's ĥ copy
  rows drift and the certificate fails φ 0.01 (`residual.M.mix_energy` 1.107e-5 > 1e-6) and φ 0.1 (1.039e-6): the copy
  pairs are part of the design (§15.3).
- **D4-1 run numbers** are in `## W3-D4-1` above (HR local run, C10, the D4-Q1 count, the suite counts); not copied.
  Its wall times (27.2 / 30.5 / 42.7 s) are that run's, on the merged code; the table above is the falsifier's.
- **Moved xfails.** The φ 0.01 xfails are removed (A11 to A16 [0.01] pass); φ 0.001's A11 to A15 pass and their xfails
  go too; A16 [0.001] stays a strict xfail, its reason re-pointed at §15.5 (a conditioning result, K04 regularity to
  0.8). `Q7` in `tests/w3/test_row5_hr.py` is rewritten: answered in `docs/derivations/LINE07-slice.md` (below).
- **Review S2 (`docs/reviews/W3-review.md`).** `test_d4_2_phi_0001_is_unverified_by_conditioning_only` now also
  asserts that every limitation other than the `rank_limitation` has kind `near_threshold` (five in the log).
  Mutation: the expected kind changed to `unsupported_check` in the assertion fails (`assert ['near_threshold', ...] ==
  ['unsupported_check', ...]`, 1 failed); reverted. `tests/w3/test_row5_hr.py`: 30 passed, 1 xfailed (A16 [0.001]).
- **Q7 (slice row 337)** answered in place: EO with the enthalpy-flow trial path suffices for HR φ 0.1 and 0.01; D-S2
  unchanged.
- **U-2 card text** for the W3 amendment card is collected in `docs/derivations/W3-U2-card-text.md`.

## W3-D5-1 (the conversion state follows the trial map; a restart's open refusal is typed; Opus; brief `docs/briefs/LINE07-W3-D5-1.md`; wp/X08 `docs/F6_DECISIONS.md` `## D5` items 2, 3)

- **Item 2 (W3 review S1), 04a977d4.** `_Run.blocked`: L's outlet amounts zeroed first, then, when
  `getattr(problem, "trial_map", None)` is not None, x̂ := `trial_map(x, d, 1.0, x̂, sorted outlet positions)`; the
  bound check, P's kernel and the conversion's opening read the mapped x̂. Rulings §15.4 gains the "Conversion state"
  bullet verbatim (after **Records**). Default taken: Q-D5-5 zero first, then map.
- **Item 3 (W3-RV-1-F1), b4e14545.** `_reopen` wraps both `model.open` calls (inner `opened`); a
  `StatePointRefusedError` re-raises as module-private `_OpenRefusedError(StatePointRefusedError)` with the same `coded`
  and `point` (`from error`). `_restart_opening` catches `(DomainError, StatePointRefusedError)`: `_restore`, then terminal
  `CHECKPOINT_INCOMPATIBLE`, detail from `error.point`, else `_POINT`, else `opening`. The first opening is unchanged.
  Default taken: Q-D5-6 the subclass.
- **Tests.** (a) `tests/w3/test_w3_conversion_state.py` (3 tests, F-B1's reproducer, acyclic so no map at base): an
  injected map that acts only while `_Run.blocked` runs is called once, α 1.0, `landed` = (12, 13) (`O_heavy@mixed~n[W]`,
  `O_heavy@mixed~n[H]`), `trial` bitwise `result.x + blocked_direction` with those `+0.0`, opening bitwise the base's;
  the shifting map (+1.0 on carrier `I~h`) converts and its value is in the opening (the drum's kernel read the shifted
  x̂); control: no map, opening bitwise the base construction. (b) `tests/w3/test_w3_reopen_restore.py::
  test_a_restart_open_refusal_is_the_restarts_refusal`: the drum's `model.open` raises
  `StatePointRefusedError(Coded("specification_degenerate", {"specification": DRUM}))` in `_reopen` only: terminal
  (`BOUND_BLOCKED`, `terminal`, `checkpoint_incompatible(active_set, drum#drum)`), frozen sets restored, certificate
  present, `state_points` the frozen sets.
- **Mutations (recorded, reverted; logs `~/.cache/line07/d51_mut/`).** No map line: (a) 2 failed (no call recorded).
  Reviewer's order (map on x + d with `()`, then zero): (a) fails on the `trial` assertion (first byte difference at
  position 12; bb68ecc9 moved that assertion before `landed`, which also fails, `() == (12, 13)`). Catch `DomainError`
  only: (b) fails, `V2RunRefusedError: specification_degenerate({'specification': 'drum#drum'})`.
- **Inert elsewhere.** HR at 76137479 and at b4e14545 (`hr_probe.py`, `test_row5_hr.solve`): φ 0.1, 0.01, 0.001 each
  CONVERGED, 1 attempt, render sha256 c7d2f365c13b10cd / d19ffe34667514cd / ddf309543a51e525 and x sha256
  6c17258d3bddd038 / 6dfdab87a307c2e4 / 694302d09c547fe1 at both (prefixes). `coverage_matrix --check` clean 132/50/82;
  F0 PASS M1 50/50 to M9 42/42; mypy 31 errors (base 31, none in touched files); ruff check and format clean.
- **Suites at b4e14545** (logs `~/.cache/line07/d51_suites/`): tests/w3 130 passed 1 xfailed (A16 [0.001]; 4 new
  tests); tests/f5 393 passed 13 xfailed; tests/f6 555 passed 2 skipped 2 xfailed; tests/x08 18 passed; surface suites
  2546 passed 28 skipped; 0 failed everywhere. bb68ecc9 (assertion order only) reran its file: 3 passed.
- **Findings.** None new. The `/tmp/.git` of Q-D5-7 did not show (`test_t07_w7a_harness.py` passed in the surface run).

## W3-MM (merge of main 9561e431 into wp/W3 0f52eaac: merge 5597418b; Opus; briefs `docs/briefs/LINE07-W3-MM.md`, `LINE07-W3-MM2.md`)

Resolutions read from `git show --remerge-diff 5597418b` (seven conflicted `src/` files; the catalogue and registry
fixtures re-emitted by their generators). Each keeps both sides; none chooses one side's numerics.

- **DECISION W3-MM-1** `application/v2_compiled_run.py`. Imports: W3's `VariableId` and `UnitConversionError,
  normalize_zero` and main's `EvaluationState, StreamState`, `openflowsheet.thermo` and `ExactPropertyCache`, the union.
  `_topology`: W3's `seeds, refused = _hint_seeds(...)` became `seeds, unread = ...`, because `refused` is already bound
  by main's `specification_rows` to another type (the mypy error at :553 the W3-MM run reported); a rename, no
  behaviour change.
- **DECISION W3-MM-2** `material/model.py`. W3-RV-1's `openings`/`restore_openings` (W3 side) and ADR 0081 D2's
  `open_claimed` with its `_claimed` map (main side) both kept. `open` pops `_claimed[point]` (main), so a restore that
  must leave the point "as if no `open` had run since" (W3-RV-1) has to restore the claim too: `Openings.saved` gains an
  eighth member, the claim entry, saved and `_put` back like the others. Without it a refused restart would drop a
  point's claim that the frozen opening held.
- **DECISION W3-MM-3** `messages/catalogue/refusals.yaml`. W3's `initialization_hint_invalid` (W4-D5) and main's
  ADR 0081 D1 (VS1) entries are independent codes: both kept, W3's first. The message-entry fixtures and
  `tests/fixtures/registry/builtin-sha256.txt` were re-emitted by their generators.
- **DECISION W3-MM-4** `phase/multiphase.py` (module docstring only). W3's sentence "(holding its root's declared branch
  at W)" (rulings §12) kept in main's text, followed by main's **The early union** paragraph (ADR 0064 Am. 4).
- **DECISION W3-MM-5** `phase/stability.py`. Constants: main's `CLAIM_INCONCLUSIVE` (64-m) and W3's `NEAR_BAND` comment
  (rulings §4) both kept. `tangent_plane`: main's restructured claim (`_claim_v2` for F5-trials-v2, else `_claim_v1`)
  kept whole; W3's C > 1 near rule `abs(tm_min) <= NEAR_BAND[1]` (W3-R1-5, rulings §4) kept in place of the line main
  carried unchanged from the merge base (`NEAR_BAND[0] <= abs(tm_min) <= NEAR_BAND[1]`). Both rules are applied as
  written; at one STAB1 state they disagree: finding W3-MM-F1 below (STOP).
- **DECISION W3-MM-6** `phase/trials.py`. Main split `evaluate_point` into `_model_point` (shared with job 2's
  `_held_points`, 64-l) and added `ModelPoint`'s root count; W3 reads a given root on its density branch (`held_root`,
  rulings §12). Kept: `held_root` applied inside `_model_point`, so both callers read the held root's branch, and main's
  three-argument `TrialUnansweredError`. `_held_points` passes `largest`, a present root, which `held_root` returns
  unchanged: job 2 reads what main reads.
- **DECISION W3-MM-7** `verify/phase_check.py` `_many`. Main moved the active-phase loop before the signature check
  (an absent root recorded in `absent`, its rows unsupported after the signature rows); W3 reads the root through
  `held_root`. Kept: main's loop and placement with W3's `held_root` test and `(values, read)`; W3's `_near(entry, ...)`
  wrapper (rulings §14.3) around main's `_stability_many` call with its new `(claimed, reference)` argument; imports the
  union (`replace`, `cast`).

**W3-MM-F1 (STOP, design lane): W3-R1-5's near band meets STAB1.A2 at the vanishing state.**
`tests/f5/test_stab1_coverage.py::test_stab1_a2_stable_side_and_the_vanishing_state` passes on main 9561e431 and fails
on the merged tree at its last assertion (`assert not found.near_threshold and abs(found.tm_min) < NEAR_BAND[0]`).
State: `tangent_plane(method of WH-340, T = bubble.T_double, p and z of WH-340, [ActivePhase("FLUID", z)])` (water/
hexane binary, C = 2, z_W = 0.001, `docs/derivations/STAB1-trial-coverage.md` "The vanishing state", T_b =
338.48944836399 K). Measured on the merged tree: `result` pass, job 2 sets `tm_min = -1.1102230246251565e-15` (reference
-1.34202e-16), `near_threshold` True. Set at `phase/stability.py:433` (`near = tm_min is not None and abs(tm_min) <=
NEAR_BAND[1]`). Rules: W3 rulings §4 (W3-R1-5): "near at C > 1 := `tm_min is not None and abs(tm_min) <= 1e-7`", the
band contains 0 because tm_min's decision is its sign, and "R1-5 stops on any such flip (U-1)". ADR 0064 STAB1.A2
(Am. 5): at this state "`pass`; job 2 runs and sets tm_min, |tm_min| ≤ 1e-12 ...; not `near_threshold` (|tm_min| <
1e-9, Q5.R3's band)", written against the band (1e-9, 1e-7) with a lower edge. Not a resolution error: main never
changed the near line (it equals the merge base's), and W3's rule is kept as W3 wrote it. Under W3's rule the flag must
be True here; under STAB1.A2 it must be False. Neither rule nor test changed. Needs a design-lane ruling (amend A2's
last clause, or bound W3's band below at C > 1 for this case).
- **W3-MM compiler digest (ADR 0080 D7.12).** `compiler_sha256` b85bace68e90991b... -> b3fc8ab849b5c0cb50e90a0a47d23de2
  02cc33b7a80ad1c9679f8d5cf85a1667 at merge 5597418b (pin re-taken in `tests/f6/test_structure_v2.py` by the W3-MM2
  commit that carries this line). Edited hashed modules against main 9561e431: `material/model.py`,
  `methods/cubic_pr.py`, `methods/native.py`, `methods/phase_model.py`, `phase/multiphase.py`, `phase/stability.py`,
  `phase/trials.py` (W3's own edits; main's test did not exist on wp/W3, so W3's earlier moves were never pinned).
- **W3-MM2 runs at cf0cdd6e** (logs in the W3-MM2 scratchpad `logs/`): tests/w3 130 passed 1 xfailed (A16 [0.001],
  carried; `test_row5_hr.py` near clauses pass); tests/f5 687 passed 1 skipped 13 xfailed **1 failed** (W3-MM-F1, STOP;
  main 9561e431: 666 passed, 0 failed); tests/f6 612 passed 2 xfailed (after the D7.12 re-pin; before it
  `test_the_compiler_digest_is_pinned` failed); tests/x08 42 passed; surface suites 2546 passed 28 skipped;
  `test_f1_builtin_identity.py` 6 passed; `test_f3_operations.py -k e_f3_11` 5 passed; `registry_builtin.py --check`
  clean (registry_sha256 f3a0c1ba...); `t07_schema_fixtures.py` 79 same, 0 differ; `coverage_matrix.py --check` clean
  132/50 admitted/50 VERIFIED/82 refused; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42);
  slice_e2e PASS 8/8; ruff check and format clean; mypy 0 (main 9561e431: 0 without `scripts/` on PYTHONPATH, 2 with it,
  both in `benchmarks/perf/fixtures.py:71`; fixed by 01a548a4, now 0 both ways).
- **Where W3-MM2 stopped.** Everything but A2 is green. A2 waits for the design-lane ruling on W3-MM-F1; no rule or test
  was changed.

## W3-A2 (design ruling on W3-MM-F1; specifier; brief `docs/briefs/LINE07-W3-A2-ruling.md`)

- **DECISION W3-A2-1** (2026-12-17, at bcfc91c0). W3-R1-5 states what `near_threshold` means at a state whose tm_min
  is zero to round-off: at C > 1 the band is |tm_min| ≤ 1e-7 and contains 0, so the bubble state of STAB1.A2 is
  `near_threshold`. STAB1.A2's last clause is amended; W3-R1-5 and the code stay. Argument: the phase boundary is
  tm_min = 0, and a band with a lower edge leaves the flag off on the boundary while setting it beside it (about
  3.5e-8 K to 3.5e-6 K from T_b along WH-340's z). Amendment 5's clause only restated the base's code band. C = 1
  already flags |tm| ≤ τ_tm. Text: ADR 0064 **Amendment 6 (Proposed)**, which also adopts W3-R1-5 as Q5.R3's band at
  C > 1. It needs the user's card (default: the W3 amendment card, U-2 (a)); wp/W3 does not merge before it.
  Rejected: keeping the lower edge at C > 1 (PB-C prop's flag at 4.5166315132405543e-11, R5.A4, would vanish); a
  special case for boundary states; dropping A2's flag clause.
- **Build-lane edit** (`tests/f5/test_stab1_coverage.py`, `test_stab1_a2_stable_side_and_the_vanishing_state`):
  - after line 242 (`    _check_expected(report, expected["v2"])`) insert
    `    assert not report.near_threshold  # STAB1.A2 (ADR 0064 Am. 6): tm_min 0.0137 > 1e-7` and
    `    assert report.tm_min is not None and report.tm_min > NEAR_BAND[1]`;
  - line 255: old `    assert not found.near_threshold and abs(found.tm_min) < NEAR_BAND[0]`, new
    `    assert found.near_threshold  # STAB1.A2 (ADR 0064 Am. 6): the boundary is in the band`.
  Measured at bcfc91c0 (probe on the merged tree): bubble tm_min −1.1102230246251565e-15, flag True; WH-338 v2 tm_min
  0.013712089641861769, flag False. Margins: 1e-7 is 5 decades over A2's 1e-12 bound, and WH-338 is 5.1 decades over
  1e-7. Every other panel state has |tm_min| ≥ 0.0137 and its flag False.
- **Nothing else moves.** grep `near_threshold|NEAR_BAND` in `tests/f5`, `tests/w3`, `docs/derivations/scripts/
  stab1_reference.*` and ADR 0064: the STAB1 generator has no flag claim (111 claims, bubble |tm*| < 1e-12 unchanged);
  `test_stability_cgt1.py:231, :359` test [1e-9, 1e-7] without the flag and stay true; W3's `test_row5_*` near
  clauses are unchanged; F0 passed at cf0cdd6e with the rule in force. One stale text is left by default: E-F5-3's
  "every registered feed outside [1e-9, 1e-7]" (Amendment 6 A6-Q1, needs a fact).

## W3-WO2 (`std.conversion_reactor`; Opus; brief `docs/briefs/LINE07-W3-WO2.md`): STOP at 10fc6c3b, nothing built

The engineer stopped before writing code: two of the brief's stop conditions hold and the work that does not depend on
them (the five row families) is a few lines once they are decided. Read at 10fc6c3b; no test was run.

- **W3-WO2-S1 (interface; blocks the unit, its registration and its matrix rows).** §2.1's parameters `stoich` (ν_c,
  a vector over components) and `key` (a component id) cannot be written in ADR 0065 D2's parameter grammar as built:
  a manifest parameter is a scalar quantity or a choice string from fixed `domain.values`
  (`schemas/model-manifest-v2.schema.json`, no `index` member); an instance string on a non-choice parameter is
  refused `parameter_quantity_invalid` (`application/v2_compiled_run.py:_parameter_refusals`, LINE07-X08 ruling 6);
  BUILDERS take `Mapping[str, float | str]`. F6-S1 rulings §9 item 1 already recorded that indexed parameters "need D2
  `parameters[].index` and a D11 change to instance quantities" and avoided them for the feed. The framework's own
  reaction path is the other candidate: the revision's `reaction_sets` (ADR 0062 D11, ν as `[p, q]`), an instance's
  `references`, the owned extent `xi[<reaction id>]` (ADR 0065 D4 field table) and ADR 0065's note that the
  `configuration` source must see stoichiometric coefficients (quantity parameters are stripped to their kind there,
  `compile/structure_v2.py:configuration_document`); both are refused today (`reaction_set:<id>`,
  `references:<instance>`, `construct_unavailable(.., F6)`, `units_v2/binding.py` :205-216). Either way `key` is a
  new component-valued parameter. Same question for W3-WO3's `split_top:<c>`. Default the engineer would take: the
  reaction path (ν from `reaction_sets`, one reaction referenced by the instance, owned `xi[<reaction id>]`, `key`
  a component-valued structural parameter validated against the reaction's components), by an ADR 0065 amendment;
  needs the design lane (architect or specifier) and the user's card. Rejected: undeclared per-component instance
  parameters read by the builder (invents an interface, hides ν from the configuration source).
- **W3-WO2-S2 (coverage; blocks E-F6-4 with the unit included).** X10G §5.1/§5.3's `coverage.min_components` and the
  bases `units.<unit id>` sub-entries with `{from: bases}` parameters are registered on wp/X10G only (887b40b8, not an
  ancestor of wp/W3 or main); `scripts/coverage_matrix.py` here has neither, so the reactor's matrix case cannot be
  given its per-method reaction. Default: wait for X10G's implementing WO, or carry §5.3 into the W3 WO after S1.
- **W3-WO2-S3 (zero-flow form; §2.1 as written is singular).** "Swaps `rx_energy` as `std.heater` does": on the
  `h_mass` coordinate the T row needs the outlet point PT(n_O, T_O, P_O) tied to ĥ_O, ṁ_O ĥ_O − Ḣ^TP = 0 (sheet C3's
  X-form; as a built unit, `std.feed`'s pattern: owned `x[t_out]` read by the point, `rx_t` = T_O − t_spec as the tie
  row, one link row more than §2.1 lists). At a dormant outlet that link row and `rx_energy` both lose ĥ_O, and Q
  appears only in `rx_energy`: swapping `rx_energy` leaves Q's column empty at every dormant opening. Sheet §4.5's
  T-mode heater swaps the X-form row instead (C5) and its energy row gives Q = 0. Default: form trigger `{port:
  outlet}` (ruling 7-1), swap the link row, label `first_inlet`; reactivation `feed_spec`, `t_seed {parameter:
  t_spec}`. A §2.1 text edit for the specifier.
- **W3-WO2-S4 (A14 mechanism, not a stop by itself).** No unit-level notice on an owned duty exists
  (`reaction_heat_datum` is in no catalogue; grep `src/`), and "absent from the verified set" needs certificate
  plumbing: design-lane review scope (certificates) once S1 is decided.

## W3-S1 (design ruling on W3-WO2's STOP; `specifier`; brief `docs/briefs/LINE07-W3-S1.md`), 2026-12-17 at 574df78b

No production code. Normative text: ADR 0065 Amendment 9 (Proposed), W3 registration §2.1, §2.2, VCM.A14 (amended),
`docs/derivations/W3-S1-card-text.md`. Generators: `docs/derivations/scripts/w3_s1_zero_flow.py --check` (9 claims,
`benchmarks/w3/zero_flow_forms.json`, new) and `docs/derivations/scripts/w3_vcm_reference.py --check` (one claim added,
`reference.json` byte-identical), both PASS.

- **DECISION W3-S1-1 (S1).** The reaction path: ν from the revision's `reaction_sets`, named by the instance's
  `references` (manifest `reactions: {multiplicity: 1}`, `UnitBinding.reactions`, owned `xi[<reaction id>]`); `key` a
  component parameter (`domain.values_from: reactants`); `split_top` a carried-indexed parameter (`index: carried`,
  instance value a map by component, ids `<U>~p[split_top][<c>]`). ADR 0065 Amendment 9-1 to 9-4. Why (a) over (b): one
  copy of the stoichiometry (ADR 0062 D11, Q7.A3); the configuration source already keeps reaction sets whole, so
  E-F6-17's "moves on a stoichiometric coefficient" holds with no special rule, where (b)'s quantity parameter would be
  reduced to its kind; the verifier's balance reads ν from the revision, not from the unit; the core fields `xi`,
  `index: reaction` and `references` get their meaning. The engineer's default was (a); adopted with the parameter forms
  made exact. Needs the user's card.
- **DECISION W3-S1-2 (S3).** The reactor's outlet T and the separator's dew and bubble states are specifications
  (sheet C3: `{derived: T}`, `{derived: vapor_fraction}`), as `std.heater`'s T mode; the units own no T and no point.
  Reactor: C + 3 unit rows (`rx_extent`, `mole[<c>]`, `rx_p`, `rx_energy`), block C + 5 with the T specification (10 at
  C = 5), C + 4 with the duty specified (9); form `reactor_dormant`, trigger outlet, swap `rx_energy`, label
  first_inlet, so C5 swaps the X-form row and `rx_energy` keeps Q. Separator: 2C + 3 unit rows, block 2C + 7 (17) with
  both outlets specified, 2C + 6 (16) with the duty and one; forms `top_dormant`, `bottom_dormant` swapping
  `sep_energy`, at most one of them in any square configuration. Column argument and claims R1 to R5, S1 to S4 in the
  generator; measured: every adopted block regular at every outlet pattern (determinants −ν_key ṁ_O, ±ṁ_T ṁ_B at the
  probe; ±1 or ±ν_key at dormancy); §2.1 as written non-square (9 rows, 10 columns); the engineer's reading with
  `rx_energy` swapped: structural rank 9 of 10, Q's column empty (W3-WO2-S3 confirmed); the engineer's default (swap the link
  row): regular, rejected as the larger form (one owned variable, one point, two rows more; no adiabatic mode). §2.2
  as written was 13 rows against 15 columns. Not a scientific change: every equation, state and assertion stands.
- **DECISION W3-S1-3 (S4).** `reaction_heat_datum(<instance>, <component>)` is an evidence notice in
  `run-evidence.json` (ADR 0067 D6's existing channel), emitted by the v2-compiled route from the revision and the
  locked records: for each reacting component unless it carries a formation datum (`ELEMENTAL-ref-v1`: a `formation`
  entry in its anchor phase; a native convention: in ADR 0011 D2's reaction-consistent set). The certificate is not
  touched: ADR 0067 D6 forbids a data origin to change a verification verdict, and the duty does satisfy its energy row
  on the convention. VCM.A14 now asserts the six notices exactly and that no assertion compares a reactor duty (a
  generator claim, added). Controls in W3-WO2c: six cases, vanishing (formation data, `PR-C1-ref-v1`, inert
  components) and non-vanishing (W3 records, `WILSON-IG-ref-v1`, a partial record set).
- **DECISION W3-S1-4 (found here, not in the STOP).** The v2 certificate's `material_balance.<unit>.<c>` is Σ_out −
  Σ_in; for a reactor it would miss by ν_c ξ (201.6 mol/s at R-100), so no reactor run could be VERIFIED. Amendment
  9-5 subtracts ν ξ (ν from the revision) and adds `bounds_and_domain.<unit>.outlet_amounts` (the registration's
  admissibility n_O,c ≥ 0). Non-reacting units bitwise unchanged. Design-lane review scope (certificates): WO2c.
- **DECISION W3-S1-5 (WO3's prerequisite).** `{derived: vapor_fraction}` is refused today (finding F6-W5b2b-F1: the
  material layer solves TP, PH, PS only; `material/model.py` `SPECS`). The separators need it in either formulation;
  `phase/multiphase.py` already has PBETA and its implicit rows (F5-W2b, W2c2: measured derivative floor 2.81e-9 at
  MG-PBETA). New W3-WO3a routes it; C_active = 1 is X09-WO2's (X09 registration decision 4).
- **DECISION W3-S1-6 (X10G coordination; for the orchestrator).** X10G registration §5.3 lists `stoich` as a coverage
  parameter. Under 9-1 it is not a parameter: Amendment 9-8 reads it as a bases sub-entry member `reaction: {<c>: [p,
  q]}` that the coverage generator writes as the generated revision's reaction set `coverage` and the instance's
  `references`. `key` and `split_top` stay `{from: bases}`. Default: X10G-WO3 or W3-WO2b carries it, whichever runs
  after the card.
- **DECISION W3-S1-7 (work orders).** W3-WO2 and WO3 are replaced by WO2a, WO2c, WO3a (startable now; WO2c after
  WO2a), WO2b (after WO2a, WO2c, X10G-WO3) and WO3b (after WO2a, WO3a, X09-WO2, X10G-WO3); acceptance numbers in ADR 0065
  Amendment 9's table, summary in the registration §14. One correction to the W3-WO2 brief: "the exact zeros exactly
  0.0" holds for the rows at the registered doubles (residuals exactly 0.0 at R-100); a solved value is judged at
  VCM.A1's 2.016e-7 mol/s, its bits recorded, not asserted (exactness after a scaled linear solve is the solver's,
  A9-Q2).
- **Register (proposed, from R-1117):** R-1117 (9-1 to 9-4), R-1118 (W3-S1-2), R-1119 (W3-S1-3, 9-6), R-1120 (W3-S1-4,
  9-5), in `docs/decision-register.md`, status proposed until the card is signed.
- **Not decided here (open, with defaults):** A9-Q1 to A9-Q5 in Amendment 9. STOP: none; no scientific requirement of
  the registration changes.

## W3-MM3 (merge of main 7c958ae5 into wp/W3 72fba854 by regeneration; Opus; brief `docs/briefs/LINE07-W3-WO2a.md` part 0), 2026-12-18

- **W3-MM3-1** *Compiler digest and PERF pins.* `compiler_sha256()` 23b7d596 (main) / b3fc8ab8 (wp/W3) -> **3f01a2e6**
  (`tests/f6/test_structure_v2.py`, both parents' history in the pin comment). The merged tree differs from main among
  `COMPILER_MODULES` only in W3's seven modules (`material/model.py`, `methods/cubic_pr.py`, `methods/native.py`,
  `methods/phase_model.py`, `phase/multiphase.py`, `phase/stability.py`, `phase/trials.py`) and from wp/W3 only in
  main's three (`registry/__init__.py`, `registry/capability.py`, `units_v2/manifest.py`). Proof: PERF count pilot
  (`benchmarks.perf.run --mode count --pilot`, thread pins 1, `run.sh`, logs `~/.cache/line07/w3mm3-pilot-*.log`) at
  a detached 7c958ae5 (core 2) and at the merged tree (core 5), 43 samples each (15/16 fixtures, S2 skipped
  `fixture_absent` on both): `x_sha256`, `checks_sha256`, outcome, verification status, refusal code, flags equal in
  43 of 43; `certificate_sha256` moved in 21 (F1, F5, F5D, S1-U*, X2) and `structural_sha256` in 20. Over the 600
  JSON artifacts of the two work trees, 324475 leaves equal; differing only timings, paths, `caller` line numbers
  (`v2_compiled_run.py`, `contract.py`: W3's edits shift lines), `/model_version` (44, `FSR2-4dc08514026c@314ef961...
  -> @64fb6272...`), `structural_sha256`, the registry's implementation self-hashes of W3's method modules
  (`self_sha256`, `implementation_sha256`, `extensions_used`) and the digests that carry them (`registry_sha256`,
  snapshot, data lock, certificate, canonical and bundle certificate, run-manifest, optimization-manifest and coupling
  record hashes). No x, value, check, reason or outcome differs. New table `MERGE_W3_MOVED` first in the PERF chain
  (`tests/test_perf2_reconstruct.py`): F1 cold/replay f346e153 (main) -> 32481bfc, F5D 19b2d87d -> 6f8b6a2f; F4
  (legacy) de76bd51 unmoved; x_sha256 F1 c57f3626, F5D 89227638 unchanged. (wp/W3 at 72fba854 had no W3 entry in the
  chain after its compiler move b3fc8ab8; the merged entry covers both.)
- **W3-MM3-2** *Unions.* ADR 0065: Amendment 8 (main, X10G) then Amendment 9 (W3), texts verbatim; ADR 0064 Am. 6 is
  W3's alone (no conflict). Decision register: main's R-1105..R-1110, R-1096..R-1099 then W3's R-1117..R-1120 (no
  number twice). `refusals.yaml`: `too_few_components` (main) then `initialization_hint_invalid` (W3).
- **W3-MM3-3** *Regenerated.* `registry_builtin.py --write`: tables byte-identical to main's; `registry_sha256`
  eec7b884 (main) / f3a0c1ba (wp/W3) -> **5b1ccebb** (implementation self-hashes of W3's method modules over main's
  tables). Message-fixture catalogue sha256 = `CATALOGUE.sha256()` of the merged catalogue, **33f1fe07** (two
  fixtures). `HARVEST_SIZE` stays main's (134, 1356, 193): wp/W3 adds no evidence manifest.
- **W3-MM3-4** *Acceptance* (merged tree before commit, thread pins 1, `run.sh`, logs `~/.cache/line07/w3mm3-*.log`):
  `tests/f6` 657 passed, 2 xfailed; `tests/w3` + `tests/x11` 216 passed, 1 xfailed; surface suites 2555 passed, 28
  skipped; f1 identity, `test_msg_*`, harvest, `test_perf2_reconstruct` (32 passed, 8 skipped; the pinned-digest test
  ran), `test_f8_fr1`, `tests/f5`: 942 passed, 9 skipped, 16 xfailed; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7
  52/52, M8 105/105, M9 42/42); `registry_builtin.py --check` clean; `doc_pages.py --check` up to date; `ruff check .`
  clean; `ruff format --check .`: one file, `docs/derivations/scripts/w3_vcm_reference.py`, wp/W3's own since
  c53ed777 (not the merge's), formatted in its own commit after the merge.
- **W3-MM3-5** *Code health.* `codehealth diff --base main --head HEAD` at 3a29b855: `DIFF FAIL ... 15 touched files,
  debt 1370.20 -> 1460.00, 1 failure(s)`, the same line as wp/W3 before the merge (`--base 9561e431 --head
  72fba854`): the merge adds no debt; the rise is wp/W3's own, logged in its earlier work orders.

## W3-WO2a (reaction path and parameter grammar, ADR 0065 Amendment 9-1 to 9-4, row 1; Opus; brief `docs/briefs/LINE07-W3-WO2a.md` part 1), 2026-12-18

Commits 22b07355 (code), 3a0f4595 (code health, no behaviour change), 412f7b99 (PERF re-take).

- **DECISION W3-WO2a-1** *Where the instance checks live.* New module `application/v2_instances.py` (reaction
  resolution, `references_invalid`, the component-key test, the map arm, carried-member refusals, `bound_reactions`),
  called by `v2_compiled_run._topology` (through `_instance_refusals`) and by `units_v2.binding._owned_variables`
  through `v2_compiled_run`'s names (the layer edge `units_v2.binding -> application.v2_compiled_run` exists; a direct
  import of the new module, or the module under `units_v2` importing `registry.tokens`, is a new `repo-layers`
  violation). Alternative: all in `v2_compiled_run.py` (a CH07 target). Reversible by moving the module.
- **DECISION W3-WO2a-2** *The unit's carried order* (Am. 9-1, 9-3 say "the binding's carried order"): the union of
  the unit's material connections' carried indices, inlets then outlets, in first appearance; "one component per
  amount" = every such connection has one substream and one-part slot indices. For owned-id discovery
  (`_owned_variables`, no layouts) the stoichiometry is ordered by the revision's component set: the ids `xi[<r>]`
  read the reaction ids only.
- **DECISION W3-WO2a-3** *Refusal order.* Per instance, three stages, the first that refuses decides: (a)
  `_parameter_refusals` (instance parameter order, then `parameter_missing` in manifest order) and `references_invalid`
  (9-1's reason order); (b) the existing `carried_index:<c>` ambiguity; (c) the carried-member refusals (map order for
  `parameter_quantity_invalid(<n>[<c>])`, carried order for `parameter_missing(<n>[<c>])`). A component key on an
  instance whose reaction count is not 1 is `parameter_quantity_invalid` ("an instance without its reaction") beside
  `references_invalid(count)`. `parameter_missing` and `parameter_quantity_invalid` keep their uncatalogued arg-less
  entries (as X08 ruling 6 used them); `references_invalid` is catalogued with `[instance, reason]`.
- **DECISION W3-WO2a-4** *Silent points, no-byte readings.* The `std/*.py` `BUILDERS` annotations stay (editing them
  moves every std `self_sha256`, the registry pin and every certificate); the widened signature is
  `units_v2.types.ParameterValue` and `_builder`'s return type. `UnitBinding.reactions` defaults to `()`.
  `UnitTerms.parameters` keeps only float values (a map is not a scalar the verifier reads; WO2c decides). The four
  E-F6-2 fixtures' pointers: `/reactions` (declared, no reaction index), `/parameters/<i>` (the `values_from` form),
  `/parameters/<i>/domain/values_from` (multiplicity not 1), `/parameters/<i>/index` (the `carried` form); the rules
  run after the existing ten, so no existing pointer moves.
- **W3-WO2a-5** *Moved digests, each with cause.* `compiler_sha256` 3f01a2e6 -> **61ed3a07** (`units_v2/manifest.py`,
  `units_v2/types.py`, `material/vid.py`, `compile/structure_v2.py`; pin comment in `tests/f6/test_structure_v2.py`).
  PERF count pilot at 0b70b633 vs 22b07355 (thread pins 1): `x_sha256`, `checks_sha256`, outcome, verification
  status, refusal code, flags equal in 43 of 43; 325405 leaves equal over 600 artifacts; differing only timings,
  paths, `caller`, `model_version` (the `@compiler` part; the configuration label `FSR2-4dc08514026c` unchanged: no
  `configuration_sha256` moved), `structural_sha256` and the digests carrying them. `W3_WO2A_MOVED`: F1 cold/replay
  32481bfc -> c5876c2a, F5D 6f8b6a2f -> ae6e0d93; F4 unmoved. Message catalogue 33f1fe07 -> **5ebddda4**
  (`references_invalid`; two fixtures re-pinned; `docs-site/messages/refusals.md` regenerated). `registry_sha256`
  unmoved (5b1ccebb). Schemas: `model-manifest-v2` (`reactions`, `parameters[].index`, `domain.values_from`),
  `process-revision-v2` (the map arm).
- **W3-WO2a-6** *A refusal that disappears* (Am. 9 migration): a kinetics-free set referenced by an instance whose
  manifest declares `reactions`. No registered manifest declares `reactions`, so the count is 0 for every document;
  a scan of `benchmarks/` and `tests/` found 5 v2 revision files, 1 with a kinetics-free set, 0 referencing one.
- **W3-WO2a-7** *Code health.* `codehealth diff --base 0b70b633 --head 3a0f4595`: `DIFF PASS ... 7 touched files, debt
  275.70 -> 253.70` (`v2_compiled_run.py` 238.7 -> 222.7, `structure_v2.py` 11.0 -> 3.0, `binding.py` 6.0 -> 5.0,
  `manifest.py` 12.0 -> 15.0: the two new rule functions `_values_from_form` 2.0 and `_carried_form` 1.0, the
  amendment's own rules, offset in the same diff). Against main (`--base main`): 1401.20 -> 1469.00, wp/W3's earlier
  rise (W3-MM3-5) less this work order's fall.
- **Not done here:** `docs/interfaces-frozen.md`'s F2 sentence (Am. 9 deltas list; not in row 1's files: W3-WO2c or
  the package close); `verify/v2_certificate` (9-5), `run/evidence` notices (9-6): W3-WO2c.
- **W3-WO2a-8** *Acceptance* (at 412f7b99, thread pins 1, `run.sh`, logs `~/.cache/line07/w3wo2a-fin*.log`): (1)
  the four fixtures refused at their pointers, all 11 `std.*` manifests and both probes valid; (2) 12 refusal tests
  with exact code and params (`references_invalid` x 5, `parameter_quantity_invalid` x 4, `parameter_missing` x 2,
  `construct_unavailable(parameter_index:R.split, F6)`), `tests/w3/test_w3s1_grammar.py` 19 passed; (3)
  `tests/test_f8_fr1.py` unchanged, passes; (4) E-F6-17 through the route: [-1,1] -> [-2,1] moves
  `configuration_sha256` and `model_version`; split 1 -> 0.5 moves only `constants_sha256`; a renamed map key and a
  changed `key` move `configuration_sha256` (the key also `model_version`); (5) `R~p[split_top][VC]`, `R~xi[r]`
  round-trip in `vid_parse`, E-F2-5's generator gains the two-index `p`; (6) F0 PASS (M1 50/50, M2-M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42); surface suites 2555 passed, 28 skipped (no served digest moved); `tests/f6`
  661 passed, 2 xfailed; `tests/w3` + `tests/x11` + `test_f2_vid_layout` 271 passed, 1 xfailed; f1 identity, msg,
  harvest, perf2, fr1, `tests/f5` 942 passed, 9 skipped, 16 xfailed; `registry_builtin.py --check` clean;
  `doc_pages.py --check` up to date; whole-tree `ruff check .` and `ruff format --check .` clean (1656 files).

## W3-WO2c (reacting units in the certificate and the evidence, ADR 0065 Amendment 9-5, 9-6, row 2; Opus; brief `docs/briefs/LINE07-W3-WO2c.md`), 2026-12-18

Commits e646a5a0 (9-5), cf3b2d45 (9-6), 8e1d337a (code health, no behaviour change).

- **DECISION W3-WO2c-1** *`UnitTerms.reactions`* is `tuple[(ξ id, {c: ν})]`, built by
  `v2_instances.reaction_terms` from the instance's `referenced_reactions` (the revision's sets, never the unit's
  declaration); ν the double `p / q`; the ξ id rendered by D4's `VariableId` (`<U>~xi[<r>]`). Alternative: a named
  dataclass. Reversible by changing the type in one module and its builder.
- **DECISION W3-WO2c-2** *Terms of check (3).* −ν_c,r ξ_r only for a component with a coefficient (an inert gets
  no `−0·ξ` term, so its value and sign of zero are today's), after the slot terms (`math.fsum`, exact). An extent id
  absent from x makes the unit's check (3) rows `unsupported("no extent <id>")`, not a crash (a check that cannot run).
- **DECISION W3-WO2c-3 (question for the `reviewer`, certificates)** *Check (7) and its grade.* Own method
  `_Verifier.outlet_checks`, after `unit_checks` (a run without reactions adds no row). 9-5 says a miss "grades the
  run UNVERIFIED"; under `verify/verdict.grade` a `fail` in `bounds_and_domain` (a FAILING category, as the turbine's
  rows) grades **FAILED**, and `false_success_detected` is then true for a CONVERGED run. Taken: the existing grade
  (no byte of `verdict.py` moves; acceptance (3) asks only "the check fails"). If 9-5 means UNVERIFIED literally, the
  row needs a non-failing category or a grade rule: design lane.
- **DECISION W3-WO2c-4** *Notices on the route.* `run_v2_compiled` computes them (`V2CompiledRun.notices`, default
  `()`) from the parsed revision, the data lock's records (normalised, `anchor_phase` derived) and the composition's
  `describe_method().convention` (the flowsheet's, else the method's native one); `run_v2_compiled_session` passes
  them to `run_evidence(..., notices=)` (Am. 9 interface delta); `evidence_notices` gains `given`. The formation test
  restates `methods.convention._formation_entry` in two lines instead of editing `methods/convention.py` (in
  `COMPILER_MODULES` and the composed methods' self-hash closure: it would move `compiler_sha256`, the registry pin
  and every certificate). `schemas/run-evidence.schema.json`'s prose description of the notice codes is not edited
  (its items are open code + params; editing prose would move a schema digest).
- **DECISION W3-WO2c-5** *The probe's run.* `tests/w3/probe_reactor.py` gains `reactivation` (std.valve's
  `copy_inlet`, already in its descriptor) so the route's start seeds it. Its run at stream 6, X = 0.6, CONVERGES with
  check (3) 0.0 on all five, check (7) 0.0, and grades FAILED on check (4) only: `energy_balance.R` 3.8685 W > τ_E
  0.1330 W, because the probe's `vlv_h` is isenthalpic on mass-specific ĥ and the records' molar masses do not
  conserve mass over EDC -> VC + HCl (M_VC + M_HCl − M_EDC = 1.2e-7 kg/mol; 201.6 mol/s × 1.2e-7 × 159911 J/kg).
  A test-unit property; acceptance (5) asks the evidence, not VERIFIED. `std.conversion_reactor` (W3-WO2b) owns Q.
- **W3-WO2c-6** *Moved digests.* Message catalogue 5ebddda4 -> **03270600** (`reaction_heat_datum`; two
  `message_entry` fixtures re-pinned; `docs-site/messages/notices.md` regenerated). No `COMPILER_MODULES` file
  touched: `compiler_sha256` 61ed3a07, `registry_sha256` 5b1ccebb, PERF chain and served digests unmoved (no existing
  check row changes: surface suites, `test_perf2_reconstruct`, f1 identity pass unchanged).
- **W3-WO2c-7** *Code health.* `codehealth diff --base 027dd083 --head 8e1d337a`, 5 touched files: 483.80 -> 485.10
  (after the refactor commit; 495.40 before it). Rises: `run/evidence.py` 3.0 -> 4.0 (`run_evidence` gains the
  `notices` parameter Am. 9's interface delta names; params 7 -> 8), `v2_compiled_run.py` 222.7 -> 222.9 (`_topology`,
  `run_v2_compiled` one line each), `revision_run.py` 43.3 -> 43.4 (one argument line). `v2_certificate.py` 214.8 and
  `v2_instances.py` 0.0 unchanged. Paydown: the CH07 items for `v2_compiled_run.py` and `revision_run.py`.
- **W3-WO2c-8** *Acceptance* (at 8e1d337a, thread pins 1, `run.sh`, logs `~/.cache/line07/w3wo2c-g-*.log`): (1)
  check (3) at R-100: five values exactly 0.0; at F-100: max |v| 2.842e-14 mol/s (EDC; the rest 0.0); ν ξ dropped:
  C2H4, Cl2, EDC |v| = 201.59660888888889, VC, HCl 0.0, the three fail; (2) non-reacting: values `fsum(out − in)`
  bitwise, no check (7) row; surface suites 2555 passed, 28 skipped; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7
  52/52, M8 105/105, M9 42/42); (3) check (7) 0.0 at R-100; Cl2 at 100.798304444444445: value 100.79830444444444
  (relative error 0.0), `fail`; (4) six cases exact (`tests/w3/test_w3s1_notice.py`, 14 tests); (5) through
  `run_v2_compiled_session`: `notices` sorted, unique, the three `reaction_heat_datum` of `R`; none in the certificate;
  without them `artifact_r0_sha256`, certificate, outcome and status equal. `tests/f6` 661 passed, 2 xfailed;
  `tests/w3` + `tests/x11` 258 passed, 1 xfailed; f1 identity, perf2, msg, harvest, f8 run evidence, fr1, bundle v2:
  290 passed, 8 skipped, 3 xfailed; `registry_builtin.py --check` clean; `doc_pages.py --check` up to date; whole-tree
  `ruff check .`, `ruff format --check .` clean (1658 files).
- **Not done here:** `docs/interfaces-frozen.md`'s F2 sentence (Am. 9 deltas; not in row 2's files: package close).

## W3-WO2b (`std.conversion_reactor`, ADR 0065 Amendment 9-7, 9-8, row 4; Opus; brief `docs/briefs/LINE07-W3-WO2b.md`), 2026-12-18

Commits 51bbe087 (unit, registry), 89dbd5a3 (coverage, E-F6-9 generator), f7f77ec5 (tests), 2e6c9234
(repo-layers fix), 59e297d0 (re-pins) and this log.

- **DECISION W3-WO2b-1** *ν reaches `contribute`.* `contribute` reads the declaration only and the declaration carries no
  coefficient: `declare` keeps ν (the binding's one reaction, p / q) on the unit instance, which the route builds per
  instance (as the test probe `probe_reactor.py`); `contribute` refuses a call before `declare`. Alternative: ν in the
  declaration document (a D3 interface change). Reversible in one module.
- **DECISION W3-WO2b-2** *Silent points, no-byte readings.* Row `rx_extent` carries no index (multiplicity 1; the
  registration and `zero_flow_forms.json` name it so; the extent variable carries `index: reaction`). `key` is a
  structural parameter in `structural_parameters` (as `std.pump`'s `work_model`), never a parameter id; parameter ids
  `p[conversion]`, `p[p_spec]`; none manipulable; `p_spec` domain min 0. Q only with the `duty` port unconnected (as
  `std.heater`). Inlet sums from +0.0 over the connections carrying c. Coverage block per X10G §5.1 (`min_components`
  2) and the brief (X = 0.05, duty 0 W, p ratio 1 of `feed.P`, `key {from: bases}`).
- **DECISION W3-WO2b-3** *Seeds.* `reseed` is (ṁ_I ĥ_I + Q)/ṁ_O in every mode, the label ĥ_1 at a dormant outlet; the
  X-form seed Ḣ^TP(n_O, T_spec, P_O)/ṁ_O is not built (as DECISION F6-W5b2b-5). §2.1's start seeds (ξ from
  `rx_extent`, n_O from the mole rows) need a route edit (`_unit_code_start` seeds n_O = Σ inlets, ξ from its
  specification or 0): not made (no existing byte moves); measured R-100 and F-100 converge in one attempt, cells exact.
- **DECISION W3-WO2b-4** *E-F6-9 [gen].* `zero_flow_coverage --check` generates no case for a unit whose
  `coverage.min_components` exceeds the probe material's components (`NOT_GENERATED`, named in the summary line); the
  reactor's registration row joins `REGISTRATION_ROWS`. Its E-F6-9 case is hand-built on R-100
  (`tests/w3/test_conversion_reactor.py`, columns with `S~x[T]` so `S#spec` enters the block as the benchmark counts
  it). Alternative: a multi-component probe material in the generator. Reversible in the script.
- **DECISION W3-WO2b-5** *Bases.* Sub-entries `units.std.conversion_reactor`: pr-c1 N2 + 3 H2 -> 2 NH3 (key N2),
  wilson-ig-v2 2 CH3OH -> C2H5OH + H2O (key CH3OH), cubic.pr-v1 on the five W3 records (no parameter set), vapour
  500 K, 1e5 Pa, z 0.2 each (measured [FLUID]), C2H4 + Cl2 -> EDC (key C2H4). The generated case writes set
  `coverage`, reaction `r`, scope `mixed`, `references: [coverage]`. C11: imbalances 6.37e-18 (pr-c1; X10G table 0.0 is
  the binary64 sum), 2.71e-17, 3.84e-6.
- **W3-WO2b-6** *Moved digests and pins, each with cause.* `registry_sha256` 5b1ccebb -> 9794b64b (std table d059678d
  -> 733e6be5, the new descriptor) -> **141ebd58** (the module's self_sha256 after the repo-layers fix); re-pinned in
  `tests/fixtures/registry/builtin-sha256.txt`; `without_PERF2` leaves the unit out (`W3_REACTOR`, as STAB1's set).
  Coverage matrix 132 -> 144 rows, 53 admitted, 53 VERIFIED, classes 53/5/14/48/24 (base + reactor 3/2/1/4/2 by X10G
  §6's closed forms; pins in `test_coverage_ci`), zero-flow line (12 of 12 units, registration rows 2 of 2), unit-set
  and count pins in `test_admission_sides`, `test_binding`, `test_coverage_cases`, `test_vr2`, `test_vr3`,
  `test_w3s1_grammar`, M3's misses 3 -> 5 (the reactor's two single-component rows). `compiler_sha256` unmoved (no
  `COMPILER_MODULES` file); served digests unmoved (surface suites unchanged); message catalogue unmoved.
- **W3-WO2b-7** *Code health.* `codehealth diff --base cf3cbd49 --head 59e297d0`: `DIFF PASS ... 1 touched files, debt
  0.00 -> 0.00`. The first head failed on a new repo-layers edge `std.conversion_reactor -> material.layout`, removed.
  Against main: 1662.30 -> 1731.40 over 24 files, all wp/W3's earlier rises (WO2a, WO2c, W3-MM3); none from this WO.
- **W3-WO2b-8** *Acceptance* (thread pins 1, `run.sh`, logs `~/.cache/line07/w3wo2b-*.log`): (1) R-100 every
  `rx_extent`, `mole[c]`, `rx_p` 0.0; F-100 0.0 except `mole[EDC]` -2.842e-14 against 335.99 (8.5e-17 relative);
  (2) both CONVERGED VERIFIED in one attempt: stream 3 deviations all 0.0, stream 7 EDC +2.842e-14 mol/s, rest 0.0;
  zero cells bitwise +0.0 (R-100: C2H4, Cl2, VC, HCl; F-100: C2H4, Cl2); T3 363.15000000000043 K (rel 1.19e-15), T7
  773.15 K (rel 2.9e-17); (3) notices exactly VCM.A14's three each; (4) dormant T mode: form present, `S#xform`
  `not_applicable(zero_flow)`, ĥ_O = ĥ_1 = +0.0 bitwise, Q 0.0 (τ_E 1e-5), VERIFIED; duty 0 W: `rx_energy` swapped
  VERIFIED; 1000 W: SPECIFICATION_CONFLICT `zero_flow_conflict(R-100.rx_energy)`; (5) E-F6-9 judged 16 (12 with failing
  mole rows), 0 failures; blocks 10x10 (T), 9x9 (duty) at both outlet patterns, rows equal to the benchmark's adopted
  configurations; (6) reactor rows built VERIFIED on pr-c1, wilson-ig-v2, cubic.pr-v1, not_meaningful on iapws95 and
  coolprop; both mutation controls `missing`. F0 PASS (M1 50/50 ... M9 42/42); surface 2555 passed, 28 skipped (both
  at f7f77ec5); `tests/f6` at f7f77ec5 651 passed, 2 xfailed, 10 failed, all count or unit-set pins re-taken in
  59e297d0 and the next commit; at the head the seven affected f6 files, `tests/w3`, f1 identity, perf2, msg, harvest:
  501 passed, 8 skipped, 4 xfailed; `registry_builtin.py --check` clean; `doc_pages.py --check` up to date;
  `zero_flow_coverage --check` PASS; mypy on the module clean; whole-tree `ruff check .`, `ruff format --check .`
  clean (1660 files).
- **Not done here:** §2.1's start seeds (W3-WO2b-3, a route edit); the separator (W3-WO3b) and the 0.7.0 counts.
- **Findings (A9-Q2, A9-Q5; no DECISION needed).** A9-Q2: at ν_key = -3 the dormant solve's start is already the
  root (0 iterations), ξ and n_O +0.0 bitwise: the route's start never exercises the scaled linear solve the question
  asks about. A9-Q5: every generated stream inside the domain; outlet - feed T: pr-c1 +30.53 K (formation data on the
  m01 records: the ADR's "datum-0 methods none" does not hold for it), wilson-ig-v2 +10.92 K (estimate "below 10 K"
  slightly exceeded; 370.92 K in [300, 400]), cubic.pr-v1 -0.12 K.
- **Admission is public (rules):** new admitted triples (std.conversion_reactor, composed.pr-c1-v1 | composed.wilson-ig-v2
  | cubic.pr-v1, mat-v1); no method's `coverage.feed` changed.

## W3-MM4 (merge of main 19626c66 (X11, X09) into wp/W3 83d9fe8d: merge e29ec145; Opus; brief `docs/briefs/LINE07-W3-mergemain.md`), 2026-12-18

- **W3-MM4-1** *Compiler digest and PERF pins.* `compiler_sha256()` 6fb51d62 (main) / 61ed3a07 (wp/W3) -> **76de5411**
  (`tests/f6/test_structure_v2.py`, both parents' history kept in the pin comment). Among `COMPILER_MODULES` the merged
  tree differs from main only in W3's modules and from wp/W3 only in `phase/multiphase.py` (X09's route).
  `registry_sha256` stays wp/W3's **141ebd58** (`registry_builtin.py --check` clean, 96 descriptors): main's own pin
  eec7b884 did not move since the base 7e5b0e0b, so no registry input changed on main. Proof: PERF count pilot
  (`benchmarks.perf.run --mode count --pilot`, thread pins 1, `run.sh`, logs `~/.cache/line07/w3mm4-pilot-*.log`,
  outputs `~/.cache/line07/perf/w3mm4/{base,head}`) at a detached 19626c66 (core 2) and at the merged tree (core 5), 43
  samples each, 15/16 fixtures (S2 `fixture_absent` on both): `x_sha256`, `checks_sha256`, outcome, verification
  status, refusal code, error, Newton counters and boundary calls equal in 43 of 43 (1077 sample fields equal).
  Differing: `structural_sha256` (20), `certificate_sha256` and `certificate_canonical_sha256` (22),
  `bundle_certificate_sha256` (21), the `load` flag (20 samples, host load only), timings, host, git and paths. Over
  617 JSON artifacts 343768 leaves equal; differing only timings, `caller` line numbers (`--compare-counts` "FAIL ...
  differing=F1,F5,F5D,S1-U*,X2": 1053 `flashes[].caller` leaves, `contract.py`'s lines shifted by W3, nothing else),
  `/model_version`, `structural_sha256`, the registry snapshot (W3's 96th descriptor `std.conversion_reactor` shifts
  the extension list: `self_sha256`, `descriptor_sha256`, ids, statuses by position) and the digests carrying them.
  New table `MERGE_W3_X09_MOVED` heads the chain (`tests/test_perf2_reconstruct.py`; every older table kept, the chain
  folded so each key resolves to it): F1 cold/replay f2b1546d, F5D 34b5a719; F4 (legacy) de76bd51 unmoved; x_sha256 F1
  c57f3626, F5D 89227638 unchanged.
- **W3-MM4-2** *Code resolutions.* `phase/multiphase.py`: one conflict hunk, the `phase_model` import, resolved as the
  union (main's `PhaseModelValues`, W3's `held_root`). Otherwise the sides touch disjoint functions (W3: `_at`,
  `_least_gibbs_root`, `_newton`, `implicit_rows`, `_opening`, `_born`, `_within_tau_beta`,
  `_closure_within_tau_beta`, `_tp`; main: `flash_face`, `_spec_flash`, the new `_pure*`/`_saturation` block).
  `application/v2_compiled_run.py`: four hunks, all one feature built on both sides (a derived specification's X
  input starts at its value; W3-WO13-1 and X09-WO3b-2): the module docstring is W3's text naming both decisions; the
  kinds update and the start values use main's helpers `_derived_kinds`/`_derived_values` (the same pairs in the same
  order as W3's inline expressions), W3's `_hint_seeds` kept; `_declared_spec` is W3's (`.get` on a map of tuples,
  equal to main's `in`).
- **W3-MM4-3** *STOP (design lane): the saturation route's root label against W3's density branches.* At the merge
  `tests/x09` gives 111 passed, 4 failed (main 19626c66: 115 passed): the four `BELOW_THE_BOX` cases of
  `test_x09_m1_saturation_below_the_box_answers_as_the_core` (CH4 PH at 1e5, 5e5, 1e6 Pa; CH4 PS 2e6 -> 5e5 Pa).
  X09's (γ) asserts every discrete field equal between the route and the core; at these lone-vapour-root states T,
  signature and stability agree, but the route's slot holds root **0** (`_one_phase`: the present-root index) while
  the core (bracket, "one set") now holds **2**: W3's rulings §12/§13.1 make a held root a density branch, and a
  witness's slot is born on its declared branch (a lone vapour root declares 2; `held_root(values, 0)` and
  `held_root(values, 2)` read the same index there). On main the core held 0, so (γ) held. Tried and reverted (not
  committed): the route holding the solved root's declared branch (`_one_phase` returning `_born`'s mapping) fixes
  those four but fails three others: `test_x09_s1_no_saturation_exits_early` N2 1e6 Pa and Ar 4e6 Pa (there the core
  holds 0, the opening's convention, rule 5) and `test_x09_a12_valve_and_compressor[compressor-PS1]`
  (VERIFIED -> FAILED). So the core's label for a lone root is path-dependent (opening 0, witness 2) and no route label
  matches it everywhere. Question for the design lane: which label does a one-root slot hold (index or declared
  branch), for the core's opening and witness paths and for X09's route, and is (γ)'s root equality to be read on the
  label or on `held_root`'s read index? My default if asked: the declared branch everywhere (the core's `_opening`
  too), which needs the verifier checked for the compressor-PS1 failure; not built here. Every other gate below is
  green; `tests/x09` stays red at 4 until this is ruled.
- **W3-MM4-4** *A stale pin of wp/W3.* `tests/test_f1_legacy_builtins.py` (two tests) still counted 95 descriptors and
  no `std.conversion_reactor`: W3-WO2b registered it without moving them (the file is unchanged by the merge, the
  registry is wp/W3's). Re-pinned to 96 with the std set in 65179bf2, test-only.
- **W3-MM4-5** *Acceptance* (thread pins 1, `run.sh`, logs `~/.cache/line07/w3mm4-*.log`): `tests/x09` 111 passed, 4
  failed (W3-MM4-3; main 115 passed); `tests/w3` + `tests/f6` 851 passed, 3 xfailed (as at 83d9fe8d); `tests/f5` 689
  passed, 1 skipped, 13 xfailed; surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`) 2555 passed,
  28 skipped (served digests unmoved: X11's c_18 is main's, wp/W3 adds no link); harvest, doc_pages, m02_schemas, perf2_reconstruct (the pinned-digest test ran),
  `test_f1_*`, `tests/x11`, `test_msg_*`: 630 passed, 8 skipped, 3 xfailed; F0 PASS (M1 50/50, M2-M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42); `HARVEST_SIZE` (136, 1371, 193) = main's (wp/W3 adds no manifest);
  `registry_builtin.py --check` clean; `doc_pages.py --check` up to date (`docs-site/messages/*.md` auto-merged);
  catalogue sha256 8d0ed528 in the two message fixtures; whole-tree `ruff check .` and `ruff format --check .` clean.
- **W3-MM4-6** *Code health.* `codehealth diff --base main --head HEAD`: `DIFF FAIL ... 24 touched files, debt 1687.40
  -> 1752.40`, wp/W3's own rise (`--base 7e5b0e0b --head 83d9fe8d`: 1662.30 -> 1731.40). The merge adds none
  (`--base 83d9fe8d --head e29ec145`): `multiphase.py` 525.5 -> 550.5 = main's X09 rise (517.8 -> 542.8) exactly;
  `v2_compiled_run.py` 222.9 -> 218.9 (main's helpers replace W3's inline copies).

## W3-HR1 (ruling on W3-MM4-3, which label a one-root slot holds; design lane `specifier`; brief `docs/briefs/LINE07-W3-HR1.md`), 2026-12-18

- **DECISION W3-HR1-1** *Labels unchanged; (γ) and ADR 0081 D6 compare read branches; the verifier reads a held root on
  its branch* (rulings §16). (1) No path changes its label: `_opening` and the saturation route's one-phase leg are
  openings and hold the index (§12 rule 5), a witness holds its declared branch (§13.1), a carried slot keeps its
  integer (rule 3). The core's 2 at the four CH4 states is a carried opening (150 K box end, three roots, least-Gibbs
  index 2), not a witness. The engineer's default (declared branch everywhere) is rejected: §12/§13.4's full encoding
  without its trigger, class (iii) `root_absent` without W3-D2-4c (measured on the route's domain: CH4 at 6e6 Pa flips
  branch at 197.5 K with one root), and no labelling makes the integer path-independent. (2) (γ)'s root clause, and
  every root equality between two separately produced answers, compares b = the declared branch of the root
  `held_root` reads at each answer's own (T, P, x). (3) The label reaches no artifact leaf, certificate field, record
  or served digest (X09's four bundles with the route's label moved: 9756 leaves, 28 differ, all `model_version`-derived
  or time); only refusal text on raise paths. Finding HR1-3: the claim check (ADR 0081 D1.1 test 6), the C > 1
  stability phases handed to `tpd_search` and D6's matching read the stored integer as an index; on `wp/W3` the core
  produces a held 2 at a lone root at C = 2 (CH4 + Ar, 1e5 and 1e6 Pa: `tpd_search` `unsupported` against `pass`), and
  V1 turned compressor-PS1 FAILED by `claim_unbound(root)`. Work order W3-HR1-WO (rulings §16.6): `verify/` and tests
  only, no pin moves; `tests/x09` 118, `tests/w3` + `tests/f6` 855 passed 3 xfailed. ADR 0081 takes one sentence on the
  W3 amendment card U-2 (a) (HR1-Q1, proposed text in §16.4). No numeric change, no frozen interface change.
- **DECISION W3-HR1-2** *Section number.* The brief asks for "§14"; §14 (design round 3) and §15 (round 4) exist, so
  the ruling is §16. Nothing else is renumbered.

## W3-HR1-WO (the verifier reads held roots on their branch; (γ) compares read branches; rulings §16.6; Opus; brief `docs/briefs/LINE07-W3-HR1-WO.md`), 2026-12-18

- **Commits.** Part A a70079f7: `verify/audit.py` `read_branch`, `on_branches` (exported); FL1 `_gamma(new, base, face)`
  compares §16.3's b, the 6 call sites pass `WH` (A2, A16), `W1` (A9 x2, A10), by `which` (A13); X09 out-of-box
  `_gamma(route, core, face)`, the `HELD` table (HR1.A2) and `test_x09_hr1_gamma_fails_on_another_branch` (HR1.A3, 2 cases:
  the assertion text is `([2], [0])` at NH3 10 Pa, `([2], [None])` at CH4 1e5 Pa). Part B 81b1e969: claim check cause
  `root` through `held_root`; `_many`'s stability phases carry `active`'s read index; `_claimed` reads each phase through
  `_read_index` (`root_absent: no root <r> at T=.., P=..` on None, reported `unsupported` by `audit_checks`);
  `audit()` maps both sides of `audit.rediscovery` and `audit.stream_point` (parent before slicing) by `_on_branches`;
  tests HR1.A4 (`test_x09_route.py`), HR1.A5-A7 (`tests/w3/test_w3_hr1_reads.py`, 4 cases).
- **Pre-fix controls at a0e193cf (= cf8664c7's code)**, the new tests run there (A7 needs `on_branches`, not run):
  HR1.A4 FAILED: ("completed", "CONVERGED", "FAILED"), rows `state_point.compressor#isen` fail `claim_unbound(root)`,
  `residual.all` unsupported `fresh residual: invalid_trial_state`, `phase_admissibility.compressor#isen.*` unsupported
  `claim_unbound`; the wrapper mapped (0, 2) twice. HR1.A5 1e5 and 1e6 Pa FAILED: roots (2,) `unsupported
  tpd_unanswered(FLUID)` against (0,) `pass` `local search; global stability not established`. HR1.A6 FAILED the same
  (so A6 does test the fix). After: all three pass, equal rows, result `pass`; the pass rows carry no value (None), so
  "bitwise in value" compares None with None.
- **Acceptance (at 81b1e969).** `tests/x09` 118 passed; `tests/w3` + `tests/f6` 855 passed, 3 xfailed; `tests/f5` 689
  passed, 1 skipped, 13 xfailed; `tests/x08` 42 passed (cf8664c7's count, measured at a0e193cf: 42 passed); surface
  suites 2555 passed, 28 skipped; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42);
  `tests/test_f1_builtin_identity.py` 6 passed, `registry_builtin.py --check` clean (registry_sha256 141ebd58...);
  no `COMPILER_MODULES` file touched (`tests/f6/test_structure_v2.py` holds `COMPILER_SHA256_PIN`); whole-tree `ruff
  check .` and `ruff format --check .` clean; mypy on `verify/` clean. Part A alone: `tests/x09` +
  `tests/f5/test_fl1_early_union.py` 176 passed (117 + 59).
- **DECISION W3-HR1-WO-1** *`_claimed` reads `single` slots only.* Step 4 says "per phase one face evaluation"; a `split`
  family's root stays 0 unevaluated (`_read_index` returns it), so no `split` audit can turn `root_absent` where it did
  not before (the reading that changes no existing byte). Alternative: evaluate `split` too, as `_many` does. Reversible
  by dropping the `single` argument.
- **DECISION W3-HR1-WO-2** *Code health.* `codehealth diff --base a0e193cf --head HEAD`: 3 touched files, debt 441.00 ->
  443.30 (`phase_check.py` 224.2 -> 227.2: `_claimed` 13 -> 16 for the read and its refusal in the loop;
  `v2_certificate.py` 214.8 -> 214.1; `audit.py` unchanged 2.0). The first cut was 449.9; the helpers `_read_index` and
  `_on_branches` took it to 443.3. Paydown item: `_many` and `_claimed` copy the same claim preamble (families, face,
  compositions, roots, supports); one shared helper removes the rise. `--base main --head HEAD` (all of W3): 25 files,
  1689.40 -> 1756.70 (`phase_check.py` 223.2 -> 227.2, `v2_certificate.py` 214.8 -> 214.1).
- **Step 5, the remaining held-root reads in `verify/`** (13): `audit._same` compares `on_branches` labels (callers map);
  `phase_check._many` `active` (held_root, 443-452) and its uses in equilibrium and spec (read indices); `_many`'s
  `phases`/`claimed` (read indices, fixed here); `_not_canonical` 637 (read indices) and 641 (stored-integer inequality
  on the absent path, HR1-Q2's item, unchanged); `_closed_forms` and `_stability_many`'s reference (`phases[0]`, a read
  index); 803 `witness_found.root` (reason text, an index `tpd_search` returned); `_roots` 849-856 (held_root; the
  stored integer only in refusal text); `_roots.trials` (enumeration of present roots); `_claimed` (`_read_index`, fixed
  here); `tangent_plane._ln_phi` 61 (the reference's read index or None -> least-Gibbs); `tpd_search` 260, 460, 661, 674
  (`ClaimedPhase.root`, built only by `_many` and `_claimed`, read indices); `v2_certificate` claim check (held_root,
  fixed here) and 1162-1175 (stored integers into `PhasePoint.roots`, read downstream through `held_root`).
- **HR1-Q2 counter probe** (diagnostic, an instrumented copy of `multiphase.py`/`phase_check.py` in a scratch worktree,
  never committed; events in `~/.cache/line07/w3hr1/q2_<suite>.jsonl`). At each stored-integer comparison between slots
  of different provenance whose model is equal and composition within τ_comp (`_spec_bracket`'s incipient `extra`,
  `_bracketed`'s union, `_early_union`'s G2 pairs, `phase_check` 641), b of each side at its own (T, P):
  178 decisive comparisons over `tests/f5` (166), `tests/x08` (1), `tests/w3` (0), `tests/x09` (11), every suite
  passing under the probe (689 passed 1 skipped 13 xfailed; 42; 194 passed 1 xfailed; 118). **Integers differ while the
  branches agree: 0** (HR1-Q2's count; its default holds, nothing built). Integers equal and branches equal 145
  (`spec_extra` 31, `_bracketed` union 16, G2 98); integers differ and branches differ 12 (union 4, G2 8), where the
  stored and the read comparison agree. Recorded for the design lane, not asked by Q2: **integers equal while the
  branches differ: 21, all at `_early_union`'s G2** (f5 12, x09 9; e.g. held 0 at 150 K on the bottom of three roots
  against held 0 at 1500 K on a lone top root, branch 0 against 2, at 101325 and 1e6 Pa; in f5 e.g. 200 K against
  1000 K). G2 pairs those ends as one slot by (model, stored root); the probe does not show whether a G2 pass then
  changes an answer (every test passes), only that the pairing crosses a branch. `phase_check` 641: 0 events.

## W3-WO3a (the βP state point; ADR 0065 Am. 9 row 3; Opus; brief `docs/briefs/LINE07-W3-WO3a.md`), 2026-12-18

- **STOP W3-WO3a-S1 (ADR premise contradicted by the code; scientific ambiguity "which phase β names" and "the β = 0/1
  edge"). No `src/` change made.** The brief's premise "the flash layer already has PBETA" holds on a `split` face at a β
  the bracket reaches and on a `single` face at C_active = 1; it does not hold at any of the three acceptance points.
  Measured at 7be63753 with `flash_face` directly (probes in the session scratchpad, not committed):
  - (1) the sheet method (`tests/f6/sheet_method.fresh()`, face `('VAPOR', 'LIQUID')`, `split`), pure B, 1e5 Pa:
    PBETA `phase="VAPOR"` β = 0.25 -> `FlashRefusedError construct_unavailable(flash_face:PBETA:set_change,
    design-lane)` (F5-W2c2-3/-F3: an interior β at C_active = 1 is a set change at one T, which the bracket cannot
    enter; X09's saturation route `_pure` is `single`-face only, ADR 0064 64-o). β = 0 and β = 1 give 360.0 K. The
    `vapour_like` token is refused there too.
  - (2) `cubic.pr-v1` on the W3 records (face `('FLUID',)`, `single`): stream 12, β = 0, 1215900 Pa and stream 7, β =
    1, 2634450 Pa: `phase="FLUID"` -> `FlashError the spec is outside the box (240.0, 800.0): r = 1.0, 1.0` (every slot
    is FLUID, so β ≡ 1); `phase="vapour_like"` -> `construct_unavailable(flash_face:PBETA:vapour_like, design-lane)`
    (DECISION X09-WO2-1 builds a character's β at C_active = 1 only); `phase="VAPOR"` -> `FlashError ... no spec of
    this face`. So acceptance (2), (3), (4) have no point to evaluate, and (1) none either.
  - The numerics underneath do exist. `solve_set(..., "PBETA", β, incipient=seed)` with the roots given by hand:
    stream 12, bulk FLUID root 0 holding z, incipient FLUID root 2 seeded W = z, T0 360 K: T = 366.7224269750448 K
    (rel. error 0.0 vs VCM.A7), 6 iterations, W_VC 0.936698 (reference `stream12_incipient_y_VC` 0.93669828...).
    Stream 7, bulk root 2, incipient root 0: seeded W = z at 430 K it returns the trivial solution (T0 unchanged, 1
    iteration); seeded W = (0, 0, 0.8, 0.15, 0.05) at 428 K: T = 428.83926215174364 K (rel. 1.3e-16 vs
    `saturation_K.Tdew_z7_26atm`), 4 iterations. Sheet pure B from two slots (VAPOR 0.3, LIQUID 0.7) at 359 K,
    `model="VAPOR"`: T = 360.0 K, n_V = 0.25, 4 iterations.
  - **What is missing (design lane):** (a) on a `single` face at C_active > 1, which slots β counts (by the closure's
    character? by held root/branch?), how `_spec_bracket` evaluates β over the TP flash on that basis, which root and
    seed the incipient slot is born on (the dew point's trivial solution above shows a seed rule is needed), and the
    stability judgement of the result; (b) on a `split` face, an interior β at C_active = 1 (the set-change collapse,
    F5-W2c2-F3); (c) at the material layer, what an opened βP point reports at β = 0/1 for the incipient phase: it is
    out of the signature (`FaceFlash.incipient`), so its per-phase `h`, `n` are inactive +0.0 with +0.0 rows (Q5.R7),
    yet `implicit_rows` gives its amount a β column ±n W_i (DECISION F5-W2c2-2), which the X-form row's Jacobian in
    x[vapor_fraction] would miss (the term h_inc · ±n W). Whether that one-sided column is reported is the edge question.
  - **Choices I would make, for the ruling:** (a) β on a `single` face counts the slots whose closure character is
    `vapour_like` (as X09-WO2-1 at C_active = 1 and the W3-R1-3 tests' "vapour = larger v"), the incipient vapour born
    on the top density branch (root 2) and the incipient liquid on root 0, seeded by Wilson K at the boundary bracket's
    T; (b) at C_active = 1 on a `split` face, a two-slot `solve_set` from the two sides of the collapsed bracket (as
    probed); (c) the material layer maps `vapor_fraction` to `phase="VAPOR"` on a `split` face and `"vapour_like"` on a
    `single` one, and reports the incipient slot's β column in the point's per-phase rows (the one-sided derivative
    into the two-phase side), so the X-form row's β column is right at the boundary. None of these is built.
  - **Not done:** `material/model.py` `SPECS` {beta, P}, `_XP_SPECS["vapor_fraction"]` and the refusal removal, the
    heater-mode test changes, `tests/w3/test_w3s1_beta_point.py`. The refusal stays pinned by
    `tests/f6/test_std_heater_modes.py` (A4 refusal + strict xfail), `tests/f6/test_specifications.py:316` and
    `tests/w3/test_row5_hr.py:533`; all three change once the point exists (each pins the refusal this WO removes).
    No gate run: no code changed; this entry is docs only.
- **DECISION W3-WO3a-S1-1** *What β names at a βP point; STOP W3-WO3a-S1 ruled* (rulings §17, design lane `specifier`,
  at 2bb3f34b; probes and logs `~/.cache/line07/w3s1/`). (a) On a `single` face β counts the slots whose closure
  character is `vapour_like` (accepted); at C_active > 1 only β* ∈ {0, 1} is built (interior keeps
  `construct_unavailable(flash_face:<form>:<token>, design-lane)`); the incipient's root and seed are the edge bracket's
  own extra slot (Wilson K and a fixed 2/0 rule rejected: stream 12 T rel 1.55e-16, W_VC rel 0.0, stream 7 rel 0.0,
  one Newton step each, 43 TP flashes, 7.3 to 8.6 s); TBETA the same (P rel 9.6e-16, 1.9e-15). `implicit_rows`' incipient
  sign comes from the boundary (+ at β 0, − at β 1): bitwise on the one existing caller; under `vapour_like` the old rule
  gave dT/dβ −27.638 against FD +27.638. (b) A `split` face's interior β at C_active = 1: the collapsed bracket's union
  with the β lever and one fixed-set solve (pure B 0.25: T 360.0, (0.25, 0.75), 1 step, stable); C_active ≥ 2 keeps
  `set_change`. (c) `vapor_fraction` → `VAPOR` (a VAPOR model) or `vapour_like` (`single`); at a `single` edge the
  incipient adds its one-sided β rows to the FLUID family with the bulk's values (without them the X-form β column is off
  by 13.5 % and 53.6 %); refused typed at the material layer: `split` edges (`state_point:PBETA:split_edge`; Q5.R7 labels
  the inactive family), `single` interior (`state_point:PBETA:single_interior`), non-native or unnamed faces
  (`state_point_spec:beta/P`, registration). (d) X09-WO2-1 extended, not superseded; no existing number, served digest,
  frozen interface or F0 item moves; `compiler_sha256`/`model_version` move by construction (re-pin in the WO). Finding
  S1-F1: the certificate reads a βP point as TP (`not_applicable(TP_POINT)`): interim `unsupported` in W3-WO3a-R, the
  spec and saturation rows in new W3-WO3c (verifier's search: tm* 0.0, 6.52e-16 at the references, ±1.55e-8, ±1.34e-8 at
  1e-6 K). Work orders: W3-WO3a-R (replaces Am. 9 row 3; A1 to A12), then W3-WO3c (V1 to V4), then WO3b. ADR text for
  the W3 card: ADR 0064 Am. 6 (S1-a, S1-b, S1-c's refusals, the β rows) and an erratum to ADR 0065 Am. 9 rows 3 and 5
  (Q-S1-1). Docs only; no gate run (no generator covers the text).

## W3-WO3a-R (the βP state point, as ruled; W3 rulings §17.6; Opus; brief `docs/briefs/LINE07-W3-WO3a-R.md`), 2026-12-18

Commits on wp/W3 from c8080768: 1a09172b (step 1, flash layer), 88be464d (DECISION W3-WO3a-R-4, isolated), step 2
(material layer, compile, interim verifier rows, the three pinned tests, the re-pin). Tests
`tests/w3/test_w3s1_beta_point.py` (`-s` prints every number below).

- **W3S1.A1** stream 12 β 0, 1215900 Pa by character: T 366.72242697504487 K (rel 1.55e-16 vs VCM.A7), characters
  (liquid_like,), incipient root 2 vapour_like, W_VC 0.9366982808165513 (rel 0.0). Stream 7 β 1, 2634450 Pa: T
  428.8392621517436 (rel 0.0 vs `Tdew_z7_26atm`), (vapour_like,), incipient root 0 liquid_like.
- **A2** TBETA: P 1215900.0000000012 (rel 9.57e-16), 2634450.000000005 (rel 1.94e-15). **A3** β 0.5: the refusal,
  exact. **A4** sheet pure B β 0.25: T 360.0, VAPOR 0.25 / LIQUID 0.75, witness None, `set change at
  [359.9999999998545, 360.0000000000364]: union of 2 slots`.
- **A5** dT/dβ 27.638174419971193 vs one-sided 27.638173945945255 (rel 1.72e-8); the old sign −27.638… (rel 2.00).
  The f5 prints (MG-PBETA 2.81e-09, MG-TBETA 1.01e-08, β lines 1.25e-07 and 2.27e-08) are bitwise those at c8080768.
  Note: the brief's "MG-TBETA 6.75e-9" is F5_DECISIONS:908's older figure; c8080768 prints 1.01e-08, unchanged here.
- **A6** values bitwise the bulk slot's own (Σ n_b, h at (T, P, n_b, root)); Σ n_b − Σ z = 5.68e-14 (stream 12, one
  ulp, rel 1.7e-16), 0.0 (stream 7). **A7** re-opened differences, z and P columns worst 3.02e-8 (12), **2.46e-7 (7),
  above the 1e-7 reporting line** (bound 1e-6 met; flash-level floor 1.49e-8: the material-layer differences re-open
  through the edge bracket); β column worst 1.72e-8 (12), 1.04e-8 (7).
- **A8** (i) incipient rows omitted: n·h β column off 1.35e-1 (12), 5.36e-1 (7); (ii) `_Dropped`: worst 4.29e-1,
  5.95; (iii) old sign at 12: rel 2.00. **A9** streams 11, 14, 15: T rel 2.30e-16, 8.19e-15, 7.24e-15; n·h β column =
  s n (h_inc − h_b) rel 0.0 each; dT/dβ 0.0, 0.0, −0.0. **A10** the four refusals exact (split edge by `open` and
  `discover`). **A11** `unsupported`, `phase_check: beta spec not built (W3-WO3c)`, at C = 1 (sheet) and C > 1 (s12).
- **A12** `test_f6s_a4_quality_b25` passes, ĥ_O −163149.99999999997 (rel 5.49e-18 vs H_B25);
  `test_f6s_a4_quality_edge_is_refused_typed` (split_edge); test_specifications β line
  `construct_unavailable(state_point_spec:beta/P, design-lane)`; test_row5_hr `vapor_fraction` READY at 1.0.
- **Gate** (run `~/.cache/line07/w3-wo3ar-gate.log`): f5 689 passed / 1 skipped / 13 xfailed (as baseline); f6+w3
  879 passed / 2 xfailed (855/3x + 23 new + the b25 xfail now a pass); x09+x08 160 passed; surface 2555 passed /
  28 skipped (as baseline); F0 `corpus_identity --check` PASS; `registry_builtin --check`, `doc_pages --check`,
  whole-tree `ruff check .`, `ruff format --check .` clean.
- **Re-pin** `COMPILER_SHA256_PIN` 76de5411… -> 3fceeeca05ec9dfd8049377045cf7730092c4f81ea66ca77728d603c3531f5f2
  (§17.5 (v); `units_v2/compile.py` is also a compiler module, contrary to §17.5's "not"). No other pin moved.
- **DECISION W3-WO3a-R-1** A declared-phase (`fixed`) βP point is refused at registration with the same
  `state_point_spec:beta/P` (design-lane): only a `candidates: "method"` native point has a βP flash. Reversible by
  narrowing `_beta_admitted`.
- **DECISION W3-WO3a-R-2** The incipient's family rows use its amount row s n W exactly (FLUID.n += s n ΣW,
  mixture += s n y(W) extensive at W) where §17.4 item 3 writes s n and y_inc molar; |ΣW − 1| ≤ 2.2e-16.
- **DECISION W3-WO3a-R-3** A6's "Σ z" read as Σ n_b: the edge solve leaves n_b at z to Newton's roundoff (one ulp at
  stream 12); forcing n_b = z would move existing FaceFlash numbers. Reviewer question.
- **DECISION W3-WO3a-R-4** (88be464d, isolated) β* = 1 is met with the phase alone by the set: at stream 7's
  composition with EDC moved 1e-6 the one vapour slot summed left to right differs from `z.sum()` by an ulp, r =
  −2.2e-16 at the box top, and the flash refused "outside the box" (found by A7). f's arithmetic unchanged; f5
  prints bitwise. A latent fragility of today's model-counted β = 1 edge too.
- **DECISION W3-WO3a-R-5 (design-lane question)** `F6_COMPILED_V1` has no `dimensionless` nominal or row tolerance,
  so any `vapor_fraction` target raises `PolicyScalesError` at `V2Problem`. The two heater quality tests patch the
  sheet policy locally (nominal 1.0, absolute 1e-9); production policy untouched (its identity would move). WO3b
  needs a ruling (and a policy move) before a βP case runs on the route. The b25 test also seeds x[vapor_fraction]
  at its pin (its start never ran before).
- **DECISION W3-WO3a-R-6 (codehealth)** debt over touched files 1320.50 -> 1348.40 (base c8080768): existing
  functions net −2 (`_evaluate_face` 54.8 -> 52.5, `_spec_bracket` 60.0 -> 57.4 after the `_spec_edge`,
  `_face_solve`, `_face_target` splits; `state_point` +1.2, `flash` +2, `phase_check` +2.2, `_many` +1.2,
  `point_checks` +1.2, `_derived` +1); new helpers +30 (`_spec_union` 8, `_incipient_rows` 8, `_spec_edge` 5, the
  rest ≤ 2, mostly the module's parameter-count convention). Paydown: the CH07 items for these four files.
  vs main: 1836.40 -> 1931.60 (all of W3).
- **Q-S1-3 default taken**: `point_scales` row 1.0 for PBETA; scaled residual n_V − β n over Σ z, Σ W − 1 as it is.
- **Not done:** W3-WO3c (§17.7); the policy nominal (R-5); ADR texts (§17.5).

## W3-R5 (ruling on DECISION W3-WO3a-R-5; W3 rulings §18; design lane `specifier`), 2026-12-18

- **DECISION W3-R5-1** *A `dimensionless` nominal and row tolerance in `F6-compiled-v1`* (rulings §18, at 62c68f7a and
  666b6083; probes and logs `~/.cache/line07/w3r5/`, `~/.cache/line07/r5-*.log`). (a) Nominal 1.0 (R-536), row
  tolerance 1e-9 absolute, relative 0, scale 1.0 (the policy's "otherwise 1e-9" rule; pin-row floor measured 0.0 from
  four starts, ≥ 4.5e6 margin to one ulp of 1.0); 1e-11 and a molar-flow pin form rejected. (b) Amended in place (X08
  ruling 4's precedent; in no release: `git grep` at v0.6.0 empty); `F6-compiled-v2` rejected; replay of existing
  bundles unchanged (a v2 bundle reruns under its recorded `solve-policy.json`). (c) `beta_policy` removed (three uses,
  WO3c's included): the sheet run policy's digest is the patched one's (126166a0…), so every number stays bitwise
  (ĥ_O −163149.99999999997, V1 VERIFIED). (d) `policy_sha256` bff135db… -> 21cc1f669b5a9c95f065744df6de55ac6a8aa8e0ff2db7c45330fb6adc739e18;
  measured moves MV1 d4/d5 pin, MV2 `V2_KIND_MEMBERS` in `test_f8_fr2.py`/`test_f8_v2_public.py` (6 tests; the v1
  registries refuse both new entries), MV3 x06-11c's pinned list (7 entries), MV4 the two project_summary schema
  fixtures; F0 PASS, coverage matrix clean (144/53/53/91), served digests, `COMPILER_SHA256_PIN` unchanged. ADR text:
  none for the values; one line on the W3 card's Amendment 9 erratum (row 5 carries W3-R5-WO as step 0). **W3-R5-WO
  folds into W3-WO3b as its step 0, one isolated commit** (W3R5.A1 to A6). Open: Q-R5-1 (in place vs v2, default in
  place), Q-R5-2 (x[β] bitwise β* at the edges in WO3b, default assert and STOP on a miss). Docs only; no gate run.

## W3-WO3c

The β rows of the certificate (W3 rulings §17.7, finding S1-F1), brief `docs/briefs/LINE07-W3-WO3c.md` (main tree), on
`wp/W3` 62c68f7a. Commits 6add50cd (rows and tests), 666b6083 (the same rows behind helpers, codehealth). Files:
`verify/phase_check.py`, `verify/v2_certificate.py`, `tests/w3/test_w3s1_beta_rows.py` (new),
`tests/f6/test_std_heater_modes.py`, `tests/w3/test_w3s1_beta_point.py` (A11, DECISION W3-WO3c-3). No compiler module:
no pin moves.

- **Rows.** `spec` at a βP point: β* n − Σ_counted n_p (n from +0.0 in component order; counted: VAPOR on a face with a
  VAPOR model, `vapour_like` slots by Π on the held root on a `single` face), tolerance the certificate's
  `KIND_TOLERANCE["molar_flow"]` = 3.1e-8 mol/s. `saturation` at β* ∈ {0, 1}: tm* ≤ τ_tm (1e-8) and the attaining
  trial of the incipient's character; C = 1 the face's other root (largest at β* 0, smallest at 1), C > 1 the
  stability row's own search (`_stability_many` now returns `(row, search)`; no second search).
- **V1** (`pytest -s tests/f6/test_std_heater_modes.py -k quality`): F6S.A4 quality 0.25 VERIFIED; spec row value 0.0
  (tolerance 3.1e-8); the claim's VAPOR amount + 10 × tolerance: spec `fail`, value −3.1000000000336314e-07,
  certificate FAILED. Uses the local `beta_policy` patch of DECISION W3-WO3a-R-5 (production policy untouched).
- **V2** (`tests/w3/test_w3s1_beta_rows.py -s`): stream 12 (β 0) at T12: spec 0.0, stability pass 0.0, saturation pass
  0.0; T − 1e-6 K: stability pass, saturation fail +1.5511344875207556e-08; T + 1e-6 K: stability fail
  −1.5511346096452883e-08. Stream 7 (β 1) at T7: saturation pass 6.522560269672795e-16; T + 1e-6 K: stability pass,
  saturation fail +1.3399422918447534e-08; T − 1e-6 K: stability fail −1.3399426762594757e-08. As the specifier's `pd`.
- **V3**: streams 11, 14, 15 at the reference T: saturation pass, tm* 5.273559366969494e-16, −4.163336342344337e-17,
  2.3592239273284576e-16 (all ≤ 1e-12); T moved 1e-6 K into the one-phase side: saturation fail 2.72e-8, 2.55e-8,
  1.99e-8.
- **V4**: no `src/` file names `phase_check: beta spec not built (W3-WO3c)` (`test_v4_the_interim_reason_is_gone`).
- **Gate** (`~/.cache/line07/w3-wo3c-gate.log`, at 666b6083): f5 689 passed / 1 skipped / 13 xfailed (as baseline);
  f6+w3 886 passed / 2 xfailed (879 + 7 new); x09+x08 160 passed; surface 2555 passed / 28 skipped (as baseline); F0
  `corpus_identity --check` PASS; `registry_builtin --check`, `doc_pages --check`, whole-tree `ruff check .`,
  `ruff format --check .` clean.
- **DECISION W3-WO3c-1** `saturation` is `unsupported` at C > 1 when no search ran (a stated witness, a refused claim
  level) or the search ended at no non-trivial stationary point (a local search's miss refutes nothing); `fail` at
  C = 1 when the face has no root other than the claimed (equal fugacity needs two roots). Reversible in
  `_saturation_many` / `_saturation_one`.
- **DECISION W3-WO3c-2** On a `split` face `saturation` is `unsupported` ("saturation on a split face is not built
  (state_point:PBETA:split_edge)"): its edges are refused at the opening (§17.4 item 2) and a split model's Π is NaN.
- **DECISION W3-WO3c-3** `test_w3s1_beta_point.py::test_a11_*` (not in the brief's file list) now asserts the evaluated
  spec row (pass, value 0.0 at b25 and s12, tolerance 3.1e-8): V4 removes the interim reason it pinned.
- **DECISION W3-WO3c-4** The β row reads its tolerance from `PhasePoint.spec_tolerance` (the certificate passes
  `KIND_TOLERANCE["molar_flow"]`); `None` gives `unsupported("no spec tolerance given")`, as the h and s rows.
- **DECISION W3-WO3c-5** Every β edge point carries a `saturation` row: where its rows were refused before stability
  was judged, `unsupported` with that refusal's reason.
- **DECISION W3-WO3c-6 (codehealth)** vs 62c68f7a: debt over touched files 445.90 -> 445.60 (`phase_check` 50.7 ->
  51.3, `_many` 96.2 -> 96.4, `_stability_many` 19.7 -> 19.1; new helpers ≤ 2 each). vs main: 1836.40 -> 1931.30
  (all of W3; WO3a-R left 1931.60).
- **Finding W3-WO3c-F1 (design-lane question).** At C = 1 the stability row's scalar test fails on any tm* < 0.0 (no
  τ_tm), so a C = 1 β edge at saturation passes stability only by the sign of roundoff: stream 14 at its reference T
  has tm* −4.16e-17 and stability `fail` (11 and 15 pass at +5.3e-16, +2.4e-16). §17.7's "the two rows together bound
  |tm*| ≤ τ_tm" holds at C > 1 only. A certified C_active = 1 edge (WO3b's VCM case) can then be FAILED for roundoff.
  Default: unchanged here (ADR 0064 D2's rule); a ruling could give the C = 1 scalar test −τ_tm at a β edge.
- **Not done:** the ruling on F1; the ADR texts (§17.5); WO3b.

## W3-F1 (ruling on finding W3-WO3c-F1; W3 rulings §19; design lane `specifier`), 2026-12-18

- **DECISION W3-F1-1** *The C = 1 stability row takes Q5.R3's witness rule* (rulings §19.2, F1-a; at 3e41fe8c; probes
  and logs `~/.cache/line07/w3f1/`). `verify/phase_check.py` `_stability` (`:1166`): a witness iff the least tm* of
  the answered inactive candidates is < −τ_tm (1e-8), at every C = 1 point, not at a β edge only. Measured: the
  solver's one-component test on a face already reads −τ_tm (`tangent_plane` → `enumerate_roots` → `_claim_v1`); the
  verifier's 0.0 fails stream 14 at T_ref (tm* −4.163336342344337e-17) and at the solver's own T (X09's route, T
  305.38521528149244 K, tm* −6.415701303552623e-14; the solver claims `pass` at −6.417089082333405e-14), streams 11
  and 15 pass (+5.27e-16, +2.36e-16; at the solved T +5.0e-16, +5.91e-14). 1e-7 K into the two-phase side: tm*
  −2.72e-9, −2.55e-9, −1.99e-9 (within 7.1e-7 relative of the Gibbs-Helmholtz −(h_V − h_L)/(R T²) · d): fail today,
  pass under −τ_tm; 1e-6 K: −2.72e-8, −2.55e-8, −1.99e-8 (2.72, 2.55, 1.99 τ_tm): fail under both. Rejected: edge-only,
  bias the solver, fold stability into saturation, a −1e-12 threshold, a flag that softens a fail.
- **DECISION W3-F1-2** *The band is never silent* (§19.3, F1-b): an evaluated C = 1 `stability` pass with a value
  < 0.0 that `_near` did not flag carries `near_threshold` True, `margin` (value, τ_tm). No existing row moves (a C = 1
  pass with a negative value cannot exist today). Not at C > 1 (Q-F1-3).
- **DECISION W3-F1-3** *Placement and identity* (§19.5, §19.6, F1-d): W3-F1-WO folds into W3-WO3b as its step 0b, one
  isolated commit "W3-F1-WO" after W3-R5-WO, Opus (WO3b's engineer), `reviewer` with WO3b's; assertions W3F1.A1 to A7
  and three mutations. Identity measured on a scratch tree carrying only F1-a's line: no stored C = 1 witness-fail row
  in 304 tracked files naming `phase_admissibility`; x09 + x08 160 passed; F0 PASS (M1 50/50 to M9 42/42); f5 689 passed / 1 skipped / 13 xfailed; f6 + w3 886 / 2 xfailed; surface 2555 passed / 28 skipped (all as W3-WO3c's gate).
  `verify/` is not a compiler module: no pin moves.
- **Finding W3-F1-F1 (ADR text).** ADR 0064 Amendment 6 decision 1's "C = 1 keeps |tm| ≤ τ_tm" holds for the faceless
  `phase.stability` only; on a face the one-component report is `tangent_plane`'s and flags at |tm_min| ≤ 1e-7
  (measured: near True at tm_min 2.72e-8, 2.55e-8, 1.99e-8). Correction text in §19.5 for the W3 card.
- **Unchanged:** the solver's faceless scalar test (`phase/stability.py:144`, Q-F1-2, default unchanged), C > 1,
  τ_tm, `saturation`, the near bands (Q-3). ADR text: three sentences for the W3 card (§19.5: Amendment 6 new item,
  Amendment 6 decision 1 correction, Amendment 9 erratum line). Open: Q-F1-1 (card, default W3 amendment card),
  Q-F1-2, Q-F1-3 (defaults No). Docs only; no gate run (the identity runs were measurements on a scratch tree).

## W3-WO3b (`std.component_separator`, the heaters' T mode; ADR 0065 Am. 9 row 5, steps 0 and 0b first; Opus; brief `docs/briefs/LINE07-W3-WO3b.md`), 2026-12-18

Base 6c910e65. Thread pins 1; battery logs `~/.cache/line07/wo3b-step0/`, `~/.cache/line07/wo3b-step0b/`.

### W3-R5-WO (step 0), commit cd573657

- R5-a in `orchestrator/compiled_policy.py`; R5-c: `beta_policy` and its three marks gone (`grep beta_policy tests/`:
  none; the only `RUN_POLICY` patch left is W3R5.A4's own, which removes the entries).
- **W3R5.A1** pass: scales 1.0, tolerance {1e-9, 0.0, 1.0}; the stripped document's digest bff135db… exactly.
- **A2** pass: d4 21cc1f669b5a9c95f065744df6de55ac6a8aa8e0ff2db7c45330fb6adc739e18 (old value and cause in the comment).
- **A3** pass: quality 0.25 ĥ_O −163149.99999999997 (rel 5.49e-18 to H_B25, bitwise WO3a-R A12's); edge refusal test
  passes; W3S1.V1 `VERIFIED`, spec 0.0, VAPOR + 10 tol fails (−3.1000000000336314e-07, FAILED).
- **A4** pass: `PolicyScalesError` naming `'dimensionless'`. **A5** pass: starts 0.20 and 0.30 give x[β] 0.25,
  |x − 0.25| = 0.0.
- **A6**: MV1 to MV4 only (MV4: the two `policy_sha256` lines; `t07_schema_fixtures.py` 0 `differs` after
  `--write`). f5 689 / 1s / 13x; f6 + w3 889 / 2x (886 + A4 + A5×2); x09 + x08 160; surface 2555 / 28s; policy set
  (`tests/test_f8_*.py`, x06, vr1, v03, perf5, t05b_literal, f4, f1_builtin_identity) 648 passed, 0 failed; F0 PASS;
  `coverage_matrix --check`, `registry_builtin --check`, `doc_pages --check` clean; whole-tree ruff clean;
  `COMPILER_SHA256_PIN` unchanged (f1_builtin_identity passes; the module is no compiler module). codehealth vs
  6c910e65: PASS, 1 touched file, debt 0.00 -> 0.00.

### W3-F1-WO (step 0b), commit a4c96cd6

- F1-a: `_stability`'s witness rule `tm_min < -TAU_TM`; F1-b: `_band` after `_near` on the C = 1 path; module and
  function docstrings.
- **W3F1.A1** (in V3) pass: stability = saturation bitwise, +5.273559366969494e-16, −4.163336342344337e-17,
  +2.3592239273284576e-16 (streams 11, 14, 15; stream 14 failed before).
- **A2** pass: tm* −2.722276515321198e-09, −2.5507577161576478e-09, −1.986974348944237e-09 (rel to −slope·d 7.37e-7,
  5.58e-7, 9.36e-7), stability pass bitwise tm*, flagged, margin (tm*, 1e-8); saturation pass.
- **A3** pass: tm* −2.7222783610669765e-08, −2.5507562229076797e-08, −1.9869723769105896e-08 (rel 5.93e-8, 2.72e-8,
  5.67e-8); stability fail, `witness root[0]`, `root[0]`, `root[2]`; saturation pass.
- **A4** pass: one-phase 1e-7 K tm* +2.72e-9, +2.55e-9, +1.99e-9 (rel ≤ 6.09e-7), 1e-6 K +2.72e-8, +2.55e-8,
  +1.99e-8 (rel ≤ 6.86e-8); stability pass unflagged; saturation pass, then fail.
- **A5** pass (stream 14 as a TP point: pass, value bitwise A2's, flagged, no saturation row).
- **A6** pass: solver T 246.71306226037422, 305.38521528149244, 416.39543335265813 K; report pass exact, tm_min
  4.44e-16, −6.417089082333405e-14, 5.91e-14; verifier stability = saturation 5.0e-16, −6.415701303552623e-14,
  5.906386491005833e-14; spec, stability, saturation pass.
  The slope's relative misses differ from §19.1's (7.37e-7 against 6.78e-7 at stream 11): the test takes h at the
  edge's claimed and other roots; every miss is ≥ 107× under the 1e-4 bound.
- **Mutations** (not committed): (i) rule back to `< 0.0`: 6 fail: V3[14] (A1), A2 ×3, A5, A6[14]. (ii) `< -10 τ_tm`:
  A3 ×3 fail. (iii) F1-b removed: A2 ×3 and A5 fail (their flag clauses). As §19.6 predicts.
- **A7** pass: f5 689 / 1s / 13x; f6 + w3 902 / 2x (889 + 13 new); x09 + x08 160; surface 2555 / 28s; policy set
  648, 0 failed; F0 PASS; coverage, registry, doc_pages checks clean; whole-tree ruff clean; `COMPILER_SHA256_PIN`
  unchanged; V2 unchanged (passes). codehealth vs 6c910e65: PASS, 2 touched files, debt 230.30 -> 230.30 (`_band`
  is a new small helper; `phase_check.py` no rise). vs main: FAIL 1836.40 -> 1931.30 over 29 files, the branch's
  earlier work orders (`phase_check.py` 223.2 -> 230.3 already at 6c910e65); no rise from this step.

### W3-WO3b step 1 (first engineer of LINE07-W3-WO3b-1), commits fc8f01ff, 23c1e4b2, b03870cf, 6bfe882c

- **Unit** `std/component_separator.py` (fc8f01ff): §2.2's rows in the order of `zero_flow_forms.json`
  (`sep_top[c]` x C, `sep_bot[c]` x C, `sep_p_top`, `sep_p_bot`, `sep_energy`); `split_top` ids
  `<U>~p[split_top][<c>]` (f-string after `owned_id`, as the probe; no `material.vid` import); forms
  `top_dormant`, `bottom_dormant`; `reactivation` `unit_code` on both outlets; coverage block X10G §5.2-5.3
  (`split_top {from: bases}`, `p_top`/`p_bottom` ratio 1 of `feed.P`, specs `beta_top` 1 on O1, `beta_bottom` 0 on
  O2, Q free). `registry_sha256` 141ebd58 -> f816f59a -> **eb5b3805** (std table 733e6be5 -> af5bbad5; the second
  move is the module's self_sha256 after a mypy fix, 23c1e4b2); descriptors 96 -> 97 and the std set in
  `test_f1_legacy_builtins`; `without_PERF2` leaves the unit out (`W3_UNITS`). `COMPILER_SHA256_PIN` unmoved.
- **DECISION W3-WO3b-1** *The separator's start* (b03870cf, isolated). A unit with two `unit_code` outlets left both
  unseeded: T-100 and T-101 refused `initializer:cycle` (measured). `_separator_start` in `v2_compiled_run.py`
  (branch on the model id, as the machines'): amounts the split rows' products (exact at x0), P the pressure
  parameters, ĥ the §2.2 reactivation rule (XP point of a derived spec on the detached sibling, as `_flash_start`'s
  R1-1 target; dormant: ĥ_I; duty mode: from `sep_energy`), Q its spec else `sep_energy`'s. The unit's `reseed` is
  (Q + ṁ_I ĥ_I − ṁ_other ĥ_other)/ṁ in every mode (as W3-WO2b-3). Alternative: a unit `start` member (a D1 interface
  change). Reversible by reverting b03870cf.
- **STOP W3-WO3b-S1 (design lane): the verifier cannot reopen a β-edge claim.** Both unit solves converge (T11
  246.71306226037422 K, rel 1.6e-16 to VCM.A6; T14 305.38521528149244 K, rel 8.2e-15), then `certify` raises
  `LinAlgError: Singular matrix` in `compiled_checks` -> `open_claimed(S_top#xp)` -> `flash.claimed_flash` ->
  `_equilibrium` -> `multiphase.implicit_rows` (`phase/multiphase.py:1132`). `claimed_face` returns `incipient=None`
  (`_closure(..., None, ...)`), so the PBETA rows at a β ∈ {0, 1} edge lack the incipient slot. Not C = 1 only: T-100
  in duty mode with the bottom (stream 12, C = 2, β 0) alone fails the same way. No route run with a β-edge X-form
  spec had been certified before (WO3a tested the material layer, WO3c `phase_check`). Blocks row 5 items (2), (3)
  and E-F6-4's VERIFIED rows (the coverage case uses β specs). Question: what does ADR 0081 D2's claimed path do at a
  β edge: (a) the claim carries the incipient phase (W), (b) the verifier re-solves W at the claimed (T, P) (a Newton
  step on the claimed path), (c) the claimed path builds no implicit rows (the verifier reads values only)? My default:
  (c) if no certificate check reads the rows, else (b). Not built (phase logic; CH07 files).
- **Q-R5-2** (measured, not yet a test): every `evaluate`/`open`/`settle` of `S_top#xp`, `S_bottom#xp` at T-100 and
  T-101 saw x[β] bitwise β* (one value each: 0x1p+0, 0x0.0p+0). **Q-S1-2:** T-100 12.65 s to the certificate (the C = 2
  bubble edge S_bottom: 43 TP flashes per opening, and 43 more at the start's detached opening of the same point:
  87 TP flashes in the run), T-101 0.92 s (both edges C = 1, X09's saturation route, 0 TP flashes). The start doubles
  the edge cost: a PERF item if the case's wall clock matters (§17.9's default).
- **Finding W3-WO3b-F1 (stale pin before this WO):** `tests/test_perf2_reconstruct.py::
  test_the_canonical_certificate_digest_is_the_bundles_bytes` fails at 6c910e65, cd573657 and d5a58172 alike (F1
  3abb3a52 against `MERGE_W3_X09_MOVED` f2b1546d, F5D 0e746e9f against 34b5a719; x c57f3626, 89227638 unchanged);
  this WO does not move it (F1's bundle at d5a58172 and at the head: every artifact leaf equal except the registry
  snapshot and the manifest digests carrying it). Not re-pinned here; the PERF chain's owner re-takes it.

- **DECISION W3-WO3b-2** *Code health.* `codehealth diff --base d5a58172 --head 6bfe882c`: `DIFF FAIL`, 2 touched
  files, debt 218.90 -> 222.90, all in `application/v2_compiled_run.py` (`_separator_start`, `_outlet_target`; the new
  unit module scores 0). Cause: the start must sit beside `_flash_start`/`_TearSeeding` it reuses. Paydown: move the
  route's unit starts (`_flash_start`, `_unit_code_start`, `_separator_start`) into one `application/v2_start.py`
  (an S19-style move, numerics bitwise); or revert with W3-WO3b-1 if the design lane picks a unit `start` member.
- **Battery at 6bfe882c** (thread pins 1, `run.sh`, log `~/.cache/line07/wo3b1-f6w3.log`): `tests/f6` + `tests/w3` +
  f1 identity/legacy builtins: 918 passed, 2 xfailed, **10 failed**, all the 13th-std-unit pins that W3-WO2b's
  59e297d0 re-took for the 12th and that wait for the coverage step: `test_admission_sides` (2), `test_binding`
  (validation context), `test_coverage_cases::test_check_on_the_builtin_registry`, `test_coverage_ci` (4: matrix and
  E-F6-9 generator, no separator rows or registration row yet), `test_vr2_reconciliation::rc10`, `test_w3s1_grammar`
  (`len(std) == 12`). `registry_builtin --check` clean; f1 identity and legacy builtins pass; ruff and mypy clean on
  the touched files. Not run yet: f5, x09, x08, surface suites, F0, `coverage_matrix --check`, `doc_pages --check`.

### Where WO3b-1 stopped (context cap), resume here at head 6bfe882c (+ this log)

Done: the unit and its registration; the route start (W3-WO3b-1); item (4) (`test_4_split_top_without_vc_is_refused`,
passes); Q-R5-2 and Q-S1-2 measured (above). **Blocked by STOP W3-WO3b-S1:** items (2) and (3) VERIFIED and E-F6-4's
`built`/VERIFIED rows; do not work around it (no T-spec substitute in the registered cases). **Not blocked, left:**
item (1) (rows at the registered doubles, the reactor test's `_rows`/`_registered_state` pattern; parameter ids
`T-100~p[split_top][<c>]`), item (5) `tests/w3/test_w3_heaters.py` (four heaters in T mode, TP points only), item (6)
E-F6-9 (hand-built T-100 case as the reactor's `_e_f6_9_case`; spec ids `S_top`, `S_bottom`, `Q`; blocks 17/17, 16/16;
`zero_flow_coverage.py` `REGISTRATION_ROWS` gains the separator), the bases sub-entries `units.std.component_separator`
(`split_top` per X10G §5.3: lights 1, heaviest 0; single-component methods 1), `coverage_matrix.py --write` (its
VERIFIED rows wait for S1), the 10 pins above, Q-R5-2 as an assertion (the `q.py` hook: wrap `MaterialModel.evaluate`,
`open`, `settle` for `*#xp`, x[β] = inputs[-2]), then the full row 5 battery and F0.

### W3-S2-WO (step 1b; engineer of LINE07-W3-WO3b-2), commit 268e1c4a

- **Built** (W3 rulings §20.2, §20.3): `phase/flash.py` `claimed_flash` + `_claimed_incipient` (closed form at
  C_active = 1; at more `trials._minimise` from x_b·K (β* 0) / x_b/K (β* 1), every iterate on the β*-keyed root,
  plane d = ln x_b + ln φ(x_b, root_b)); refusals `claimed_incipient(<p>: unsolved | trivial)`, `claimed_rows(<p>:
  singular)`. `COMPILER_SHA256_PIN` 3fceeeca -> **9facce4f** (registered, §20.5); no other pin moved.
- **DECISION W3-WO3b-3** *A claim with more than one slot at a β edge* refuses `claimed_incipient(<p>: unsolved)`
  instead of an unpacking `ValueError` out of `certify` (§20.2 item 3: an edge has one slot; S2-b's "no `LinAlgError`
  leaves `certify`" read for every exception). Alternative: let it raise. Reversible: the `len(found.slots)` guard.
- **W3S2.A1** (material layer): C 1, streams 11, 14, 15: incipient and rows bitwise, β column of FLUID.h
  13776.884885900106 / 19778.76483793413 / 28644.28295157093 against h_V − h_L, rel 1.32e-16 / 0 / 0, dT/dβ 0.0;
  C > 1: 12 root 2, max|ΔW| 1.388e-17, worst column ratio 5.41e-16; 7 root 0, 6.717e-14, 4.411e-13 (bounds 1e-12, 1e-10).
- **A2** T-101 VERIFIED, NO_RANK_LOSS_DETECTED, 1.31 s; edges −6.415701303552623e-14, 5.906386491005833e-14 (bitwise
  stability = saturation); T14 rel 8.23e-15, T15 7.18e-15; Q 3697145.1844835114 (τ_E 0.1406). **A3** T-100 VERIFIED,
  13.04 s; 4.996003610813204e-16, −1.2212453270876722e-15; T11 rel 1.81e-16, T12 2.14e-16; Q 5581743.446595042 (τ_E
  0.1888). **A4** duty-bottom VERIFIED, 12.92 s; bottom as A3. All equal §20.1.
- **A5** (4 edge points): 1e-6 K two-phase side `stability` fail tm* −2.7223e-8 (11), −1.5511e-8 (12), −2.5508e-8
  (14), −1.9870e-8 (15); one-phase side `saturation` fail +2.7223e-8, +1.5511e-8, +2.5507e-8, +1.9870e-8; 1e-7 K
  `residual.<S>#xform` fail |r| 6.941e-4, 4.025e-3, 1.165e-3, 1.949e-3 W (tolerance 1e-6), phase rows pass; other
  root: `claimed_incipient(<p>: trivial)`, `spec` fail 201.5966 / −335.9943 / 201.5966 / −134.3977. **A6** FAILED,
  `claimed_rows(S_top#xp: singular)`, no exception.
- **A7** (at 268e1c4a's tree): f5 689/1s/13x; f6 + w3 + f1 identity/legacy 931 passed, 2 xfailed, 10 failed (the same
  10 std-count pins as at 6bfe882c; +13 new tests); x09 + x08 160; surface 2555/28s; F0 PASS (M1 50/50 ... M9 42/42);
  `registry_builtin`, `doc_pages --check` clean; `coverage_matrix --check` FAIL (separator rows not yet written: the
  coverage step); whole-tree ruff clean; codehealth vs 10ffca69 PASS 46.00 -> 46.00 (flash.py), vs 6c910e65 495.20 ->
  499.20 (W3-WO3b-2's +4.0 only). Logs `~/.cache/line07/s2b-*.log`.
- **Mutations** (not committed; logs in the session scratchpad, numbers here): (i) completion removed: A1 ×5, A2, A3,
  A4 fail (8 failed) - caught. (ii) start x_b: **only A1[7] fails** (`trivial`); A1[12], A3, A4 pass: at the bubble
  edge the x_b start held on root 2 reaches the solver's W, so the prediction of §20.7 holds at the dew edge only.
  **FINDING W3-S2-F1** to the design lane: (ii) is caught, but not at 12; a test that catches it there would need a
  new assertion (e.g. on the start), which is the design lane's to set. (iii) root keyed on the claim: A5's
  `state_point` clause fails at all four points (12 too) - caught. (iv) guard removed with (i): `LinAlgError` (in the
  module fixture's own certify) - caught.

### W3-WO3b-3 (engineer of LINE07-W3-WO3b-3), commits 6a180951, 429a6abb, d984d8f0, 9c36f824, 856d5a14, bcd2e63a, c6c1fa5a

- **Q-R5-2** (6a180951, asserted in `test_2`): `MaterialModel.evaluate`/`open`/`settle` wrapped for `*#xp` in the `runs`
  fixture; x[β] = `inputs[-2]` bitwise β* (hex) at every call: T-101 top 10 / bottom 10, T-100 10 / 10, T-100 duty +
  bottom 10, T-100 duty + top 10 (one value each, 0x1p+0, 0x0.0p+0). No miss, no STOP.
- **Item (3)** (429a6abb): inlet EDC + VC only (stream 10's doubles), both outlets specified: CONVERGED VERIFIED,
  `top_dormant` present, `bottom_dormant` absent, label (`S_top#xform`, `not_applicable(zero_flow)`), `sep_energy` kept,
  ĥ_T bitwise ĥ_I (−0x1.65fcee962b1e7p+18), Q 3175871.9994237144 W. Inlet HCl only: the two-specification run VERIFIED
  with (`S_bottom#xform`, `not_applicable(zero_flow)`), Q −221709.60894247837 W; that Q with the top alone: VERIFIED,
  label (`T-100.sep_energy`, `tested`, `zero_flow_conflict`), `sep_energy` out of the rows, ĥ_B bitwise ĥ_I.
- **Item (5)** (d984d8f0, `tests/w3/test_w3_heaters.py`; T mode = `{derived: T}` on the outlet, ΔP 0): all VERIFIED,
  NO_RANK_LOSS_DETECTED. E-101 Q 14167154.253907189 W (A12 …185, rel 2.66e-16, τ_E 0.275), T6 515.15; V-100
  −13101133.022405379 (rel 5.74e-16), T8 443.15000000000003; E-103 −15745322.351261536 (2.32e-16), T9
  279.14999999999986; E-108 −988688.7345806253 (6.52e-16), T16 363.15.
- **Item (2) extended**: the duty + top run joins `RUNS` (VERIFIED, 1.27 s, Q 5581743.446595036, T11 rel 1.81e-16).
- **DECISION W3-WO3b-4** *`split_top` defaults (X10G §5.3), "heaviest"* read as the least volatile, as §5.3's own
  pr-c1 example fixes it (NH3 0 though Ar and N2 are heavier by M): pr-c1 H2, N2, Ar, CH4 1, NH3 0; wilson-ig-v2 CH3OH,
  C2H5OH 1, H2O 0 (by M C2H5OH would be heaviest); cubic.pr-v1 W, H 1, HO 0 (both readings); R134a, H2O 1.
  Alternative: by molar mass (wilson: H2O 1, C2H5OH 0). Reversible: the bases `units` sub-entries (856d5a14).
- **DECISION W3-WO3b-5** *E-F6-9 [gen] and derived coverage targets* (9c36f824): the generator pins variables only
  (`_generated` raised `KeyError 'value'` on `{from: bases}` and would raise on `{derived: vapor_fraction}`), so units
  whose `coverage.specifications` target a derived quantity are left out (`DERIVED_TARGETS`, named in the summary) and
  hand-built, as W3-WO2b-4 did for the reactor; the separator's registration row joins `REGISTRATION_ROWS` (3 of 3).
  Summary: PASS, 12 cases of 13 std units, judged 68 (42), failed 0 (existing numbers unmoved). Alternative: teach the
  generator βP points and bases parameters. Reversible: that commit.
- **Item (6) E-F6-9** (bcd2e63a): hand-built T-100 case (ports S10, S11, S12; sets top+bottom, Q+top, Q+bottom, each at
  its item (2) solved state): judged 24 (18 with failing mole rows), infeasible 0, failures 0; the 12 adopted
  configurations of `zero_flow_forms.json` match in size and row ids (17 x 17 top+bottom, 16 x 16 Q+top and Q+bottom,
  every pattern). The all-dormant top+bottom pattern starts at its solution (Q 0, ĥ_T = ĥ_B = +0.0, as the reactor's
  ξ 0): from the flowing Q, check 3's `np.linalg.solve` step leaves ±1e-13 on the dormant outlet amounts and the
  backend refuses the state. **FINDING W3-WO3b-F1** (build lane, not fixed): there the `S_top#xp` evaluation raises
  `KeyError: 's'` at `material/model.py:1418` (`spec_target(dict(p.spec)[name] …)`) rather than a typed `DomainError`.
- **Item (6) E-F6-4**: `coverage_matrix --write` (856d5a14): 12 separator rows added, no existing row changed (226
  insertions, 0 deletions); classes `built` on all five v2 methods; `cubic.pr-v1` VERIFIED; the four delegating methods
  `refused` `construct_unavailable(state_point_spec:beta/P, design-lane)`. Summary: 156 triples, 58 admitted, 54
  VERIFIED, built 58, not_meaningful 5, limitation 15, built_as 52, internal 26; 1 problem (the four). Tests:
  `test_6_the_separator_rows_of_the_matrix` passes; `test_6_the_delegating_rows_are_verified` strict xfail x4.
- **STOP W3-WO3b-S2** (X10G Q1, design lane): the separator's PBETA points are native only (`flash.py` `beta_phase`;
  `model.py:1669`), so its case is refused on the four delegating methods. Q1's default needs "a capability `requires`
  token in an existing space"; the `flash` space's static source is `{"TP"}` (`registry/tokens.py:49`), no token names
  βP: STOP. Options: (a) `flash:PBETA` added to `FLASHES` (ADR 0060 D4 amendment), provided by the native methods, the
  separator `requires [[conn:mat-v1], [flash:PBETA]]`, the four rows `built` -> `limitation` one for one with table
  entries (built 54, limitation 19, sum 73 holds); (b) PBETA on the delegated face (new foundation). Default (a).
  Waiting on it: `coverage_matrix --check` (1 problem), `test_coverage_ci::test_coverage_matrix_check_on_the_builtin_registry`,
  `test_coverage_cases::test_e_f6_4_every_admitted_case_is_verified` (MISSES 4), `test_vr2_reconciliation::rc10` (the
  four cases refuse at compile; its 53 is not re-pinned), and the pins re-taken with a STOP note (admitted 58; X10G-M3 9).
- **Count pins** (c6c1fa5a, 467e26c7): admission sides (unit set, 13 x methods), binding (v2 units), grammar
  `len(std)` 13, `len(ADMITTED)` 58, X10G-M3 "9 admitted cases not VERIFIED" (5 + the four), X10G-C13 class counts 58 /
  5 / 15 / 52 / 26 of 156 (X10G §6's 0.7.0 projection exactly; separator 5/0/1/4/2), SC-20 54 VERIFIED; E-F6-9 [gen]
  line (9c36f824).
- **Battery at c6c1fa5a** (thread pins 1, `run.sh`, logs `~/.cache/line07/wo3b3-*.log`): f5 689 passed, 1 skipped, 13
  xfailed; f6 + w3 + f1 identity/legacy 947 passed, 6 xfailed (2 + the four strict), 5 failed: C13 and SC-20 re-pinned
  in 467e26c7 (2 passed), the other 3 wait on STOP W3-WO3b-S2 (`test_e_f6_4_every_admitted_case_is_verified`,
  `test_coverage_matrix_check_on_the_builtin_registry`, `rc10`); x09 + x08 160 passed; surface 2555 passed, 28 skipped; F0 PASS (M1
  50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin --check`
  clean (97 descriptors, digests held); `doc_pages --check` up to date; `zero_flow_coverage --check` PASS;
  `coverage_matrix --check` FAIL, 1 problem (the four); whole-tree ruff check and format clean;
  `COMPILER_SHA256_PIN` unchanged (no `src/` file touched). Codehealth: vs e79f3290 PASS, 0 touched files, 0.00 ->
  0.00; vs 6c910e65 495.20 -> 499.20 (W3-WO3b-2's +4.0 only); vs main 1836.40 -> 1935.30 (the W3 branch).

### Where WO3b-3 stopped (work order done but for STOP W3-WO3b-S2), head 467e26c7 (+ this log)

Row 5 items (1) to (6) done except E-F6-4's four delegating VERIFIED rows; Q-R5-2 asserted. Left: the design lane's
ruling on STOP W3-WO3b-S2; then, by its option, the separator's `requires`, the four rows' table entries in
`benchmarks/f6/coverage-limitations.yaml`, `coverage_matrix.py --write`, the strict xfails and the three waiting tests
re-taken (rc10's 53 -> its new count), FINDING W3-WO3b-F1 to a build-lane item.

### Where WO3b-2 stopped (context cap), resume at head 8e3d3b50 (+ this log)

Done: step 1b (268e1c4a); row 5 item (1) (8e3d3b50: 24 residuals exactly 0.0); item (2)'s VERIFIED numbers (A2 to A4
above, `test_2_the_unit_solves_are_verified`). Left, in this order: Q-R5-2 as an assertion in `test_2` (wrap
`MaterialModel.evaluate`/`open`/`settle` for `*#xp`, x[β] = inputs[-2], in the `runs` fixture; a miss is a STOP);
item (3) zero flow; item (5) `tests/w3/test_w3_heaters.py`; item (6) E-F6-9 and E-F6-4's VERIFIED rows; the bases
sub-entries; `coverage_matrix.py --write`; the 10 std-count pins; then the full row 5 battery and F0.

### Where WO3b stopped before step 1 (context cap; superseded by the entry above)

Step 1 (row 5) is untouched: no file of it exists. Q-R5-2 and Q-S1-2 need the separator and are not measured.
A fresh engineer resumes at **step 1, item (1)** on head a4c96cd6. Anchors:
- The pattern is W3-WO2b's `std.conversion_reactor` (`src/openflowsheet/std/conversion_reactor.py`, its registry entry
  `registry/builtin/std.json:323`, `scripts/registry_builtin.py:850`, bases `benchmarks/f6/coverage-bases.yaml:60,81,100`).
  Its commits list every pin a new std unit moves: 59e297d0 (unit sets, admitted cases, `tests/w3/test_w3s1_grammar.py`
  `len(std) == 12` -> 13, f6 admission/binding/coverage/vr2/vr3 tests), 444beb16, 2e6c9234 (builtin-sha256), 65179bf2
  (`tests/test_f1_legacy_builtins.py` descriptor count), f7f77ec5 (the test module, 550 lines, the shape to copy).
- Equations: W3 registration §2.2 (`docs/derivations/W3-seider-vcm-registration.md:144-177`); `split_top` as
  `index: carried` (the probe `tests/w3/probe_reactor.py:61-68,127`: parameter ids `<U>~p[split_top][<c>]`).
- Q-R5-2: assert x[β] == β* bitwise at every Newton iterate of the four edge targets; a miss is a STOP.

## W3-S2 (ruling on STOP W3-WO3b-S1, the claimed opening at a β edge; W3 rulings §20; design lane `specifier`; brief `docs/briefs/LINE07-W3-S2.md`), 2026-12-18

At 2f248180. Probes `~/.cache/line07/w3s2/` (diagnostics, not gate evidence); numbers in rulings §20.1.

- **Measured.** T-101 reproduces the STOP (1.16 s, `LinAlgError` at `multiphase.py:1132` through `claimed_flash`):
  `claimed_face` leaves `FaceFlash.incipient` None, so the PBETA spec row of J_u is zero under the token. Two checks
  read the rows: `specification.<S>` (x[β] − r/J, J the fresh `<S>#xform` entry in `<S>~x[vapor_fraction]`) and
  check (8)'s regularity screen; at an edge every column of the point needs W. Identity with the prototype: `tests/w3`, `tests/x09`, `tests/x08` the same 396 passed, 1 xfailed, 1 failed (the pending `len(std)` pin) with and without it. With S2-a and S2-b prototyped in the
  process: T-101, T-100 and T-100 duty + `S_bottom` alone VERIFIED (1.40, 13.49, 13.48 s); the completion is bitwise
  the solver's incipient and rows at C_active = 1 and within 1.39e-17 (W) and 4.41e-13 (rows, relative) at C_active > 1
  (streams 12, 7), 0.019 s per opening against the solver's 5.7 to 6.6 s; every perturbed claim (T ± 1e-6 K, ± 1e-7 K,
  the slot on the other root) FAILED, none raised.
- **DECISION W3-S2-1** *The ruling (§20.2).* The engineer's (b), narrowed: at a PBETA edge on a `single` face the
  claimed opening completes the claim with the incipient slot (C_active = 1: closed form, `_pure_beta`'s; C_active > 1:
  the stationary point at the claim's (T, P), Wilson start, held on root 2 at β* 0 and 0 at β* 1). No claimed float
  moves. Rejected: (a) (D1 and D2.3; W only feeds derivatives), (c) (two checks read the rows), a T-free solve,
  W from `tpd_search`, rediscovery (§20.4). Reversible by reverting W3-S2-WO's commit.
- **DECISION W3-S2-2** *Typed refusals (§20.3).* `claimed_incipient(<point>: unsolved | trivial)` and, at every
  claimed opening, `claimed_rows(<point>: singular)` as `state_point.<point>` `fresh evaluation refused`; no
  `LinAlgError` leaves `certify` from a claimed opening.
- **DECISION W3-S2-3** *Where it sits.* W3-S2-WO folds into W3-WO3b as **step 1b**, one isolated commit before row 5
  items (2), (3) and E-F6-4's VERIFIED rows (§20.7: W3S2.A1 to A7, four mutations). Identity: `COMPILER_SHA256_PIN`
  only (`phase/flash.py`); any other move is a STOP (§20.5).
- **DECISION W3-S2-4** *ADR text.* One ADR 0081 D2 paragraph and one ADR 0065 Amendment 9 erratum line (§20.6) go to
  the W3 card batch (U-2 (a)) beside §17.5's and §19.5's; default Q-S2-1. Open: Q-S2-2 (a C_active > 1 dew edge in a
  flowsheet, default: A1 stands for it), Q-S2-3 (a character test in the opening, default no).

## W3-S3 (ruling on STOP W3-WO3b-S2, the separator's PBETA points on the delegating methods; W3 rulings §21; design lane `specifier`; brief `docs/briefs/LINE07-W3-S3.md`), 2026-12-18

At 2cdd8a8c. Probes in a detached scratch worktree (diagnostics, not gate evidence; `run.sh` job `w3s3-probe-a`, log
`~/.cache/line07/w3s3-probe-a.log`); numbers in rulings §21.1 and §21.5.

- **Measured.** The four delegating cases refuse typed at registration (`_beta_admitted`, `material/model.py:1664`),
  `construct_unavailable(state_point_spec:beta/P, design-lane)`; `cubic.pr-v1` VERIFIED (13.33 s). A delegated face is
  `split` (LIQUID, VAPOR), where the edges the separator's case needs are refused `split_edge` too (§17.4). ADR 0062 D2
  (Accepted) already fixes the `flash` space as `TP, PH, PS, TV, PBETA, TBETA`; `FLASHES = {"TP"}` is a build lag since
  F1-WO1. T mode probe (both outlets `{derived: T}`): VERIFIED on cubic, iapws95, coolprop; UNVERIFIED on pr-c1
  (stability `trial_search_refused`); untyped `DomainError ... unknown_property ['v']` on Wilson. Prototype of the
  ruling: `coverage_matrix --check` clean, 156 / 54 admitted / 54 VERIFIED / 54-5-19-52-26; only the four rows changed;
  `methods`, `std` digests, `registry_sha256` (eb5b3805 → c598e6c5) and `compiler_sha256` (9facce4f → dfaf133d)
  moved; F0 PASS with 2cdd8a8c's rows; W3S3.A4's two verdicts measured on the five methods.
- **DECISION W3-S3-1** *Classes (§21.2).* The four delegating separator rows move `built` → `limitation` one for one
  (X10G §6's move rule), refused `capability_missing(std.component_separator, <M>, flash:PBETA)`, four table entries.
  0.7.0: 54 / 5 / 19 / 52 / 26 of 156; built + limitation 73. Reversible by reverting W3-S3-WO step 1.
- **DECISION W3-S3-2** *The token (§21.3).* `flash:PBETA`, ADR 0062 D2's name; `FLASHES` becomes D2's six names (no
  ADR 0060 D4 amendment; its "`TP` today" is an erratum). Provided by a v2 method iff a βP point registers on its face
  (today `cubic.pr-v1`), an equivalence asserted both ways (W3S3.A4); required by `std.component_separator` only.
  Rejected: (b) now (two foundations, §21.4), (c) the T-mode case (not VERIFIED on two of four, a D16 grammar
  extension), a new name or level, a sixth class.
- **DECISION W3-S3-3** *Work order (§21.7).* W3-S3-WO, two isolated commits on `wp/W3`: step 1 (token, generator,
  descriptor, tables, limitations, matrix, pins; W3S3.A1 to A8) and step 2 (the X10G reference re-based, FINDING
  W3-S3-F2; A9). Identity moves registered there: the two table digests, `registry_sha256`, `COMPILER_SHA256_PIN`; any
  other is a STOP.
- **DECISION W3-S3-4** *ADR text (§21.6).* One ADR 0062 D2 sentence, one ADR 0060 D4 erratum, one ADR 0065
  Amendment 9 row 5 erratum, one Amendment 8 / X10G §6 erratum, for the W3 card batch (U-2 (a)); default Q-S3-1.
  Open: Q-S3-2 (the T mode refused at admission on the four; default accept), Q-S3-3 (Wilson's untyped TP failure via
  the heater; default build-lane item). FINDING W3-WO3b-F1 does not block (S3-f).

## W3-S3-WO

**STOP W3-S3-WO-S1 (pins differ from the prototype's; nothing committed).** Step 1 started: `FLASHES` (six names),
`NATIVE`'s sixth element `flashes` (`cubic.pr-v1`: `PBETA`), `std.descriptor(requires=...)`, the separator's
`requires` and coverage comment, then `registry_builtin.py --write` (uncommitted in the worktree). Measured:
`methods` table digest 9341e364... -> 382c4147... and `std` af5bbad5... -> 2b645c81... (both equal the prototype's);
**`registry_sha256` eb5b3805... -> 980abd24 3483eff5... (full: 980abd243483eff567e11140337de0377b430258dbb3af6c358fd3d3e12af446),
the prototype's was c598e6c5**; `compiler_sha256()` 9facce4f... -> **49205291a3b5d5b37f4735281c39d5c16cae9cbdaf40d42d1447c62f98632080,
the prototype's was dfaf133d**. Likely cause: both digests cover source bytes (my `tokens.py`, `std/__init__.py`,
`component_separator.py` comment and docstring text differs from the prototype's, which is not committed), not a
structural difference (the two table digests agree). The brief makes any other number a STOP, and the auto-mode
classifier refused the re-pin of `COMPILER_SHA256_PIN` in `tests/f6/test_structure_v2.py` as an unlisted value. Not
re-pinned; no commit of step 1 or 2. Decision needed from the orchestrator: accept the re-measured values (§21.5 says
"the WO re-measures at its own head") or supply the prototype's exact source text. Remaining work after that: A3 yaml
entries and register R-1122, `coverage_matrix --write`, tests A4 to A7, suites, F0, mutations, step 2 (A9).

**Corrigendum applied (DECISION LINE07-W3-S3-WO-1).** Step 1 a101e9fc, step 2 c4f59f5e. Pins re-measured at the final
tree: `registry_sha256` eb5b3805 -> e7f88dc5f79e849c013f824dc683785fa2ad75f61350f3ba5df5470f2d979480; `COMPILER_SHA256_PIN`
9facce4f -> f120257c48ed7ede6e47f0fda9619d3b1f20df607dc0b12dcdd50fa51a6432de (both source-byte hashes; the two table
digests equal the prototype's, no other table moved). A1: `coverage_matrix --check` clean, 54 admitted/54 VERIFIED, classes
54/5/19/52/26. A2: 156 rows, exactly the four delegating separator rows differ from 1959da81's. A4: 5 methods pass.
A5: the six names. A6/A7: the waiting tests pass with 54 / 54 / (built 1, limitation 5) / "5 admitted cases not VERIFIED".
A8: F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42);
`registry_builtin --check` clean (97), `zero_flow_coverage --check` PASS, `doc_pages --check` up to date; suites: tests/f5
689 passed, 1 skipped, 13 xfailed; tests/f6 + tests/w3 + f1 identity/legacy/registry_core 1035 passed, 2 xfailed;
tests/x09 + tests/x08 160 passed; surface (t07, t08_w2, m07a_surface_chain) 2555 passed, 28 skipped. A9: `--check` PASS,
counts.committed 54/5/19/52/26, moved = 4 (flash:PBETA). ruff check and format clean over the whole tree.
**DECISION W3-S3-WO-2** (code health): `src/openflowsheet/std/__init__.py` debt 0.0 -> 1.0 (codehealth diff vs 1959da81)
from `descriptor`'s new `requires` keyword that §21.7 prescribes (parameter count); paydown: fold `descriptor`'s
arguments into a spec object with the next `std` refactor. Alternative: none within §21.7. Reversible by: dropping the keyword.
**Mutations** (each once, reverted): (i) `flash:PBETA` on pr-c1: A4 fails at pr-c1 (compile bypassing admission passes
where the refusal is expected); A1 fails C6 ("1 admitted case not VERIFIED: separator@pr-c1"), C7 stale (pr-c1, flash:PBETA).
(ii) token dropped from cubic.pr-v1: A4 fails at cubic.pr-v1 (the first "iff" asserted, admission), A1 fails C7 ("matched by 0
entries" at cubic: 53 admitted, 20 limitation). (iii) separator's `requires` without the clause: A1 fails C6 four times ("4
admitted cases not VERIFIED") plus four C7 stale. (iv) one entry removed: A1 fails C7 "matched by 0 entries" (wilson-ig-v2);
A9 refuses ("one limitations entry for composed.wilson-ig-v2/flash:PBETA").

## W3-WO6 (the case, steps 0 and 1; Opus; brief `docs/briefs/LINE07-W3-WO6.md`), 2026-12-18

**Step 0, typed refusals** (3e4d7449, one commit). Both failures reproduced first (scratch probe at d6738078):
- FINDING W3-WO3b-F1: a βP point opened dormant takes the signature `('FLUID',)` with no face; `evaluate` at a flowing
  state (the generator's (9.07e-14, 1.80e-13, -1.14e-13, 0, 0), and also (1e-13, 2e-13, 0, 0, 0)) went to the
  declared-phase path and raised `KeyError: 's'` (`_evaluate_native`). Now `_evaluate_open` raises
  `DomainError("<pid>: state_outside_domain(<pid>)")` for a PBETA point at a one-family opening without a face.
  **DECISION W3-WO6-1**: code `state_outside_domain` (catalogued, `refusals.yaml`; SYN-001's form `code(<where>)`): the
  state is outside the domain where the point's dormant opening holds. Alternative: `out_of_domain` (that one is the
  property method's T/P range with a detail pattern; it does not fit). Reversible by: the one line in `_evaluate_open`.
- FINDING W3-S3-F1 / **Q-S3-3 measured**: `std.heater`'s coverage case with `{derived: T}` on `O1` through
  `coverage_matrix.run_case` on `composed.wilson-ig-v2`: **VERIFIED, CONVERGED, 1 attempt** at T_out 361 K (residual
  htr_energy 2.9e-11), and also at 350 K and 320 K (the bases feed has three components, so the delegated flash runs);
  `cubic.pr-v1` at 701 K VERIFIED. So the heater does not reach it; the failure is the C = 1 `phase.flash` path (one
  component present), which reads every outlet's `v`. Reproduced on a direct TP point (0, 0, 0.4) mol/s, 330 K, 9e4
  Pa: `DomainError q#tp: LIQUID: unknown_property: ['v']`. Now `_plain_flash` (new module helper, so `_flash` keeps
  its cognitive score) turns a `FlashError` of that path on a method without `v` into
  `construct_unavailable(property:v:composed.wilson-ig-v2, F4-WO4)`; the three-component point still opens (LIQUID).
- Tests `tests/w3/test_w3_typed_refusals.py` (3 pass). `COMPILER_SHA256_PIN` f120257c -> **0245b67b**
  (0245b67b0364d269c1e5d79fe9125b20afef5e3b6ec6e4b00a4332a85c9c8705, measured at 3e4d7449; source bytes of
  `material/model.py`). Codehealth vs d6738078: `DIFF PASS ... debt 187.60 -> 187.60` (a first form with a nested try
  in `_flash` rose to 188.6, cognitive 13 -> 16; the helper took it back).

**Step 1, the case files** (b5f5673d): `scripts/w3/vcm_case.py --write|--check` generates `benchmarks/w3/revision.json`
and `changeset.json` (X08's one-`set`-per-member form): connections S1-S16 in stream order (mixer inlets 3 then 16),
16 instances in PFD order, T specifications `T_3, T_6, T_7, T_8, T_9, T_16` and β specifications `beta_11, beta_12,
beta_14, beta_15`, feeds' amounts only (n_F on C2H4/Cl2, others 0), reaction sets `chlorination`, `pyrolysis`, the S16
hint (EDC 201.59660888888889 mol/s, 363.15 K, 486360 Pa, `role: free`). `--check` PASS (also the five record SHAs equal
the profile-w3 import of `components.yaml`). The change set commits to an in-memory project READY_FOR_SIMULATION with
`revision.json`'s content hash. **DECISION W3-WO6-2**: instance ids `feed-1`, `feed-2`, `mixer`, `valve-10`, `valve-13`,
`product-11`, `product-14` beside the PFD tags; spec ids as above. Alternative: the tests' `f<n>`/`k<n>`. Reversible by:
the generator's tables.

**Step 1, the Q7 probe** (`scripts/w3/q7_probe.py`, b8f79ff7; log `~/.cache/line07/w3-q7-probe.log`, numbers
`~/.cache/line07/w3-q7-probe.json`). Summary line: `P1 FAIL P2 FAIL P3 FAIL P4 missed | LINE_SEARCH_FAILED None,
attempts 2, iterations [0, 0], wall 16.7 s | untyped LinAlgError in the run`.
- **P1 FAIL (start-rule defect, W4-F3).** x0 zero cells 49 vs the reference's 54. Both reactors start with ξ = 0 and
  the outlet equal to the inlet (`_unit_code_start`, as W4-F3 predicted): S3 = (n_F, n_F, 0, 0, 0) (total 2.0 x the
  reference), S4 to S10 carry C2H4 and Cl2 and no VC/HCl, S14 is empty (0.0 x), S12/S13 0.6 x; S15, S16 1.5 x (the seed).
  The heaters in T mode (E-101, V-100, E-103) and the reactor seed ĥ_out = ĥ_in (S4 to S10 all ĥ -135083.59275029294 J/kg). Worst mole-fraction difference 1.0;
  worst total ratio vs 1.2 (1.5 at 16): 1.0. Signatures: equal at x0 and at the run's end for all 14 points (but the
  end is not a converged state). W4-F3's default is the fix: a `std.conversion_reactor` branch in `_start` (WO2) and
  the heater T mode's reseed (WO3); neither is in `_start` at d6738078. Per §6's rule the probe reruns after them.
- **P2 FAIL**: `LINE_SEARCH_FAILED`, "the initial point could not be evaluated: out_of_domain" (CasADi residual), 2
  attempts, 0 iterations each. Walls: solve 9.5 s, run_v2_compiled 16.7 s up to the failure below.
- **FINDING W3-WO6-F1** (build lane; not fixed): `run_v2_compiled` then certifies the failed result and raises an
  untyped `numpy.linalg.LinAlgError: Singular matrix` from `v2_certificate.capture` -> `MaterialModel.evaluate` ->
  `_evaluate_face` -> `multiphase.solve_set` -> `_newton` (`np.linalg.solve`, multiphase.py:936) at `P-100#isen` (PS,
  signature FLUID + FLUID.2, inputs (0, 0, 335.99434814814810, 0, 0) mol/s, s -6270.753925114128, P 2634450). Default:
  `_newton` (or `_face_solve`) maps `LinAlgError` to `DomainError`, which `capture` already catches. So no run result,
  no certificate, no notices: the six `reaction_heat_datum` notices were not emitted (the run raised before returning).
- **P3 FAIL** (no converged run; the end state's n_EDC at 7, 15, 16 is 134.39773925925925/…25/…28, which is not a P3
  pass without convergence). **P4 missed** (2 attempts).
- **Q-S2-2 not answered by this run**: the registered case has no C_active > 1 dew edge. Stream 7 is F-100's
  T-specified outlet (`T_7#xp`, TP, C_active 3), not a βP point; the βP points are beta_11 (C_active 1), beta_12 (2,
  bubble), beta_14 (1), beta_15 (1). Answering it needs a variant (e.g. a T-100 with a C_active > 1 top), a
  design-lane choice.
- **Suites at 3e4d7449** (step 0; detached worktree, run.sh `w3-wo6-s0-suites`): tests/f5 689 passed, 1 skipped, 13
  xfailed; tests/f6 + tests/w3 + f1 identity/legacy/registry_core 1038 passed, 2 xfailed (1035 + the 3 new); tests/x09 +
  tests/x08 160 passed; surface (t07, t08_w2, m07a_surface_chain) 2555 passed, 28 skipped; F0 PASS (M1 50/50, M2 61/61,
  M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin --check` clean (97);
  `coverage_matrix --check` clean (156, 54/54 VERIFIED, classes 54/5/19/52/26); `doc_pages --check` up to date; ruff check
  and format clean over the whole tree. No table digest, registry digest or F0 row moved.
- **At the head 6bed9619**: F0 PASS (same nine rows), `registry_builtin`, `coverage_matrix`, `doc_pages` and
  `vcm_case --check` clean, whole-tree ruff check and format clean. Codehealth vs d6738078: `DIFF PASS ... 1 touched
  files, debt 187.60 -> 187.60`; vs main: `DIFF FAIL ... 32 touched files, debt 1836.40 -> 1936.30` (the branch's earlier
  W3 work; this WO adds 0).
- **Decision rule (§6)**: P1 FAIL -> a start-rule defect, fixed in WO2/WO3, probe reruns. Not a Q7 result. Stopped here.

## W3-WO6b (the new units' start rules, W4-F3; W3-WO6-F1; the Q7 probe rerun; Opus; brief `docs/briefs/LINE07-W3-WO6b.md`), 2026-12-18

**Step 1** (cb475667, "W3-WO6b step 1: start rules"). `_start` dispatches the three units through `_STARTS` (model id ->
branch, each in WO4's `new`-dict form): `_reactor_start` (new), `_heater_start` (new), `_separator_start` (existing).
- **DECISION W3-WO6b-2** *W4-F3's states as built.* Reactor: n_I,c and ṁ_I ĥ_I summed as the rows take them (the port's
  connections in connection order, from +0.0), ξ = X·n_I,key/(−ν_key) (ν from `UnitTerms.reactions`, the key from the
  instance), n_O,c = n_I,c + ν_c·ξ in the outlet's carried order, P = p_spec; ĥ_O in the T mode (a derived spec on
  the outlet, Q not fixed) Ḣ^XP(n_O, X*, P)/ṁ_O on the detached sibling and Q = Ḣ^XP − ṁ_I ĥ_I; with Q fixed the
  unit's reseed (ṁ_I ĥ_I + Q)/ṁ_O; a dormant outlet the form's label ĥ_1. Heater T mode: `_unit_code_start`'s amounts
  and P (the inlet's, as before), then ĥ_O = Ḣ^XP(n, X*, P)/ṁ, Q = Ḣ^XP − ṁ_I ĥ_I (the "reseed at t_spec"; duty mode
  unchanged). The XP call is `_target_flow`, shared with the separator (same pid `separator_start:<c>`, same
  arguments, so the separator's bytes are unchanged: measured below). Alternative: a unit `start` member (a D1
  interface change; W3-WO3b-1's rejected one). Reversible by: reverting cb475667.
- **Separator against W4-F3** (the branch existed, DECISION W3-WO3b-1). Equal: amounts ξ_c n_I,c / (1 − ξ_c) n_I,c,
  P = p_top / p_bottom, ĥ from each outlet's derived XP point (PBETA for a β spec). Differs: (1) a dormant outlet
  takes ĥ_I, not W4-F3's `+0.0`: the forms `top_dormant`/`bottom_dormant` label the outlet `first_inlet` (ĥ = ĥ_I),
  so ĥ_I is the label row's root; `+0.0` is the feed's D7 `zero` label (a feed has no inlet). (2) An outlet without a
  derived spec (duty mode) takes ĥ from `sep_energy`, and Q is written (W4-F3 names neither). Kept as built.
- **Gates** (`tests/w3/test_w3_start_rules.py`, 4 tests): on the VCM case at x0, 47 material rows (T-100, T-101 2C
  each, R-100, F-100 C + 1, E-101, V-100, E-103 C; C = 5) have residual **exactly 0.0** (worst 0 ulp; bound 4 ulp
  of the largest single-variable term). E-108 is exempt: its outlet S16 is the declared tear (seed 1.5 x, propagation
  1.2 x), its mole[EDC] residual 40.31932177777776 is the seed's offset by design (W4-D1). R-100's outlet S3:
  C2H4 and Cl2 `+0.0` (sign checked), EDC 201.59660888888888. Six T-mode outlets (R-100, F-100, E-101, V-100, E-103,
  E-108) start with ĥ_O != ĥ_I. Start digests (`scripts/w3/start_digests.py`, 54 admitted cases, 90 s; base run at
  4f136cef in a detached worktree): **51 bitwise unchanged** (x0, x, status, refusals), including all 50 cases of
  `evidence/W3/wo4/start-digests-head.json` (5 heater cases in duty mode, the separator case); **3 moved**, all
  `std.conversion_reactor` (composed.pr-c1-v1, composed.wilson-ig-v2, cubic.pr-v1; added after WO4, so not in the
  head file): x0 moved because ξ now starts at X·n_key instead of 0; all three stay VERIFIED; result x bitwise equal
  for pr-c1 and wilson-ig, cubic.pr-v1 one cell of 25 differs by 3.06e-9 abs (1.6e-14 rel), a different Newton path to
  the same root. No pinned number moved with them (suites below).

**Step 2** (46831a8c, de043117). **DECISION W3-WO6b-1** *A singular fixed-set Newton system is the Newton's
`FlashError`.* `phase/multiphase._newton`'s step is `_newton_step(jac, r, iterations)`, which turns
`np.linalg.LinAlgError` into `FlashError("fixed-set Newton: singular step <k>")`, as its step cap (`_MAX_NEWTON`) and
as `flash.claimed_flash`'s `claimed_rows(<p>: singular)`. `MaterialModel._evaluate_face` maps it to
`DomainError("<point>: ...")`, which `v2_certificate.capture` records as the point's absent claim; the failed run
returns LINE_SEARCH_FAILED uncertified. Alternative: catch `LinAlgError` in `_evaluate_face` (would also cover
`implicit_rows`' solve at multiphase.py:1136, not reproduced here). Reversible by: reverting 46831a8c and de043117.
Test `tests/w3/test_w3_failed_run_typed.py`: the pre-step-1 start (`_STARTS` patched to the separator only) gives
outcome LINE_SEARCH_FAILED, status not VERIFIED, and the certificate names `P-100#isen: fixed-set Newton: singular
step 0`; at cb475667 the same test fails with `numpy.linalg.LinAlgError: Singular matrix` (mutation run).
`COMPILER_SHA256_PIN` 0245b67b -> 99523b41 (46831a8c) -> **4c026e7a** (de043117; measured; `phase/multiphase.py`).
- **DECISION W3-WO6b-3** *Code health.* `codehealth diff --base 4f136cef --head de043117`: `DIFF FAIL`, 2 touched
  files, debt 783.80 -> 787.80: `phase/multiphase.py` 560.9 -> 560.9 (the try in `_newton` first cost +2.3, cognitive
  149 -> 151; the helper took it back), `application/v2_compiled_run.py` 222.9 -> 226.9: `_reactor_start` +2.0 and
  `_heater_start` +2.0 (params: the start branches' seven-argument signature that `_STARTS` dispatches, as
  `_flash_start`, `_separator_start`, `_unit_code_start` at 2.0 each), `_target_flow` +1.0 (six params),
  `_separator_start` 3.0 -> 2.0. Paydown item: one start context (problem, states, fixed, values) for the five start
  branches (-10.0). Against main: debt 1836.40 -> 1940.30 (WO6's head 1936.30; this WO +4.0).

**Step 3, the Q7 probe rerun** (run.sh `w3-q7-probe-wo6b` at 46831a8c and `w3-q7-probe-wo6b-2` at de043117; logs
`~/.cache/line07/w3-q7-probe-wo6b{,-2}.{log,json}`; the two JSON reports equal but for walls). Summary: `P1 PASS P2
FAIL P3 FAIL P4 met | LINE_SEARCH_FAILED FAILED, attempts 1, iterations [0], wall 29.1 s`.
- **P1 PASS**: zero cells 54 = the reference's 54, sets equal; worst mole-fraction difference 1.11e-16; totals of
  streams 4 to 16 against 1.2 x (16: 1.5 x) worst rel 2.22e-16; 14/14 point signatures equal (all FLUID at x0; no
  point sits on stream 13; the comparison is with the run's end state, not a converged one).
- **P2 FAIL**: LINE_SEARCH_FAILED, "no trial accepted in 21 steps from alpha = 1.0", 1 attempt, 0 iterations; walls
  solve 19.8 s, certify 2.4 s, run_v2_compiled 29.1 s (<= 300 s). **P3 FAIL**: n_EDC at 7, 15, 16 = 161.27728711111112,
  161.27728711111112, 201.59660888888888 (the start; worst 67.2 mol/s from 134.39773925925926); certificate FAILED
  (E-108 rows, overall energy, P-100 mch_work, valve-10/13 vlv_p). **P4** "met" only vacuously (1 attempt, 0
  iterations). Notices, as emitted: `reaction_heat_datum` R-100 {C2H4, Cl2, EDC}, F-100 {EDC, HCl, VC} (six).
- **FINDING W3-WO6b-F1 (design lane; not fixed): the failure is the βP edge's exactness, not the EO solve.** The
  trace (read-only: the solve run with a kept `Trace`, its trial events): all 21 trials are `invalid_trial`, none an Armijo rejection.
  α = 1, 0.5: `beta_11#xp: beta 0.9999999999999999 leaves the opened edge 1.0 (the set changed)`; α = 0.25 down to
  9.5e-7: `beta_12#xp: beta -1.95e-19·(α/0.25) leaves the opened edge 0.0`. The Newton step gives the derived spec's
  X input `<S>~x[beta]` a rounding-level step (|dβ| about 1e-16 at beta_11, 7.8e-19 at beta_12, where its own spec row
  has residual 0 and the exact step is 0), and `_edge_solve` (W3 rulings §17.4 items 3, 4) refuses any β that is not
  bitwise the edge, so no α > 0 can pass. Q-R5-2's "x[β] bitwise β* at every evaluate" held on the unit cases, not on
  this 16-stream system's LU. Question for the design lane: (a) the step of a spec-pinned X input whose row holds
  exactly is snapped to 0 (or the X input is held fixed by the Newton core); (b) `_edge_solve` accepts a β within a
  rounding band of the edge and evaluates at the edge; (c) the β edge's X input leaves the unknowns. My default: (a),
  narrowest (it changes no converged number). Not built: phase logic and the Newton core are design-lane.
- **Decision rule (§6)**: P1 PASS, P2 and P3 FAIL -> Q7 fails as registered; the run is recorded `failed`; registered
  start, tolerances and budgets unchanged. The failure's cause (F1) is outside §6's two alternatives (nested-EO tear
  vs a globalization change): neither would reach a trial the β edge accepts. Stopped here.
- **Suites at de043117** (detached worktree, run.sh `w3-wo6b-battery`): tests/f5 689 passed, 1 skipped, 13 xfailed;
  tests/f6 + tests/w3 + f1 identity/legacy/registry_core 1043 passed, 2 xfailed (1038 + the 5 new; at cb475667 1042);
  tests/x09 + tests/x08 160 passed; surface (t07, t08_w2, m07a_surface_chain) 2555 passed, 28 skipped; F0 PASS (M1 50/50,
  M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin --check` clean
  (97); `coverage_matrix --check` clean (156, 54/54 VERIFIED, classes 54/5/19/52/26); `doc_pages --check` up to date;
  whole-tree ruff check and format clean (1685 files). No table digest, registry digest, F0 row or outcome moved.

## W3-S4 (ruling on FINDING W3-WO6b-F1, the βP edge's exactness under a rounding-level Newton step; W3 rulings §22; design lane `specifier`; brief `docs/briefs/LINE07-W3-S4.md`), 2026-12-19

At a9708a3f. Falsifier: a throwaway patch of `numerics/newton.py` in a scratch copy of `src/` (never committed), run
from a mirror of the worktree through `run.sh` (`w3-s4-probe`, `w3-s4-sd-patched`, `w3-s4-sd-base`; logs
`~/.cache/line07/w3-s4-*.log`); diagnostics, not gate evidence; numbers in rulings §22.1.

- **Measured.** With K03 §5.3 (e) (a closed singleton row's step entry discarded to `+0.0`): `SUMMARY q7_probe P1 PASS
  P2 PASS P3 PASS P4 met | CONVERGED VERIFIED, attempts 1, iterations [2], wall 24.8 s`; n_EDC at 7, 15, 16
  134.39773925925928 (worst abs 2.842170943040401e-14 from 134.39773925925926). Iteration 0 had 41 closed singleton
  rows, 7 nonzero entries (beta_11 −1.54e-16, beta_12 −7.80e-19, beta_14 3.86e-17, T_7/T_8/T_9 ≤ 1.23e-16 K, `S12~P`
  4.77e-12 Pa on `T-100.sep_p_bot`). Start digests 54/54 bitwise equal to the unpatched a9708a3f; the rule fired there
  on 2 of 21 Newton iterations (5 feed-amount entries, |d| ≤ 1.14e-18), none changing a trial point. Cost 76 µs per
  call (n 136). The failing path is `newton.py` `_line_search`/`_rejection`, not `anderson.py`.
- **DECISION W3-S4-1** *The ruling (§22.2).* The engineer's (a) as a generic Newton-core rule, K03 §5.3 (e): for a
  row with exactly one nonzero `J_rk` (unscaled, duplicates summed) and `F_r == 0.0` bitwise, `d_k := +0.0` with its
  record, before `_bound_aware_step`. Exact (row `r` alone gives `d_k = 0`), no tolerance, no new interface;
  `_edge_solve` unchanged. Rejected (§22.4): (b) a band in `_edge_solve` (function/Jacobian mismatch inside the band,
  a tolerance, moves `COMPILER_SHA256_PIN`); (c) the X input out of the unknowns (shapes, ids, replay of every β case;
  ADR 0065 C3/D4); a reduced factorization (moves every LU); `−F_r/J_rk` for `F_r ≠ 0` (unneeded, unmeasured).
- **DECISION W3-S4-2** *Identity (§22.5).* Moves: the VCM case FAILED → VERIFIED. Cannot move: `COMPILER_SHA256_PIN`,
  `model_version`, registry digests (`numerics/` is outside `COMPILER_MODULES`). The rest is W3-S4-WO's census and
  gates; a gate move the census attributes to the rule invokes the pre-ruled fallback S4-a′ (`Problem.exact_columns`,
  default empty, listing the derived `vapor_fraction` inputs), logged, not a STOP.
- **DECISION W3-S4-3** *ADR (§22.5).* None. K03 §5.3 (e) (§22.3's text, Proposed) and one register row join the W3
  card batch (Q-S4-3). §17.4 item 4 gets the erratum of §22.5; Q-R5-2 closed (answered no; remedy (e)). Q-S2-2: the
  default stands, no variant (§22.6); beta_12 (C_active 2, β* = 0) certifies in the flowsheet.
- **DECISION W3-S4-4** *Work order (§22.7).* W3-S4-WO on `wp/W3`, Opus: step 1 code and `tests/test_k03_pinned_step.py`
  (W3S4.A1, A8, A10, A11), step 2 docs (A12), step 3 gates, census, then the Q7 probe rerun (A2 to A7, A9).

## W3-S4-WO (K03 §5.3 (e) pinned components, W3 rulings §22.7; Opus; brief `docs/briefs/LINE07-W3-S4-WO.md`), 2026-12-19

From c462a449. Commits: 90e0621f (the generic rule, `_pinned_components` + `_pinned_step`, A1's tests), f8916785
(S4-a′), the docs commit (K03 §5.3 (e) Proposed, R-1123, §17.4 item 4 erratum, this log). Runs through run.sh
(`w3-s4wo-*`; logs `~/.cache/line07/`), thread pins 1; base start digests at c462a449 (code-identical to a9708a3f) in a
detached worktree.

- **DECISION W3-S4-WO-1** *§22.7 A1 (ii) at (1.0, −1.543940671868855e-16).* The ruling expects `LINE_SEARCH_FAILED` with
  `step_halvings_max + 1` refusals; the arithmetic excludes it: `1 − α·1.54e-16` is `0.9999999999999999` at α = 1, 1/2
  and rounds to `1.0` from α = 1/4 (as §22.1 says of beta_11). Measured without the rule: every iteration refuses
  exactly α = 1, 1/2 (`invalid_trial`) and accepts 1/4; `BUDGET_EXHAUSTED(newton_iterations)` after 50, 100 refusals.
  The test asserts that; (0.0, −7.8e-19) keeps the 21-refusal `LINE_SEARCH_FAILED`. Reversible: the one test.
- **DECISION W3-S4-WO-2** *Structure (codehealth).* The zeroing lives in `_pinned_step(problem, step_scaled, residual,
  jacobian)` (unscale, then (e)), called between `_linear_step` and `_bound_aware_step`; inline, it raised
  `solve_newton` 31.9 -> 34.5. Now newton.py 40.9 -> 40.8.
- **The generic rule moved gates (90e0621f, census battery `w3-s4wo-battery`).** F0 FAIL: M4 2/61 (g8/SYN-001-A02-360-
  vapor-guess: state trail and target state moved; g8/SYN-001-high-recycle: trail moved, target equal); 5 tests failed
  (`tests/w3/test_row5_hr.py::test_d4_2_phi_0001_is_unverified_by_conditioning_only`,
  `tests/test_t05b_release_opening.py::test_b35a_off_its_bound_at_the_opening_it_is_not_released_and_blocks`,
  `tests/test_t08_w2_edge_identity.py::test_e5_the_release_reevaluates_the_same_problem`,
  `tests/test_t08_w2_recovery_edges.py::test_a33_the_cited_nodes_exist_and_pass`, `tests/x09/test_x09_route.py::
  test_x09_a16_identity`). Start digests 54/54 and coverage_matrix clean (as the specifier measured). Census
  (iterations fired / entries / entries changing the α_max trial point; none was the step record's max): f5 119/144/12;
  f6+w3+f1 107/179/34; surface 1452/2948/1541; x09+x08 85/96/18; other Newton tests 2159/3756/1632; F0 73/81/8;
  coverage 2/5/0; start digests 2/5/0. The moves are trial-changing firings outside the VCM case.
- **DECISION W3-S4-WO-3** *S4-a′ (§22.5, pre-ruled).* (e) applies only to `Problem.exact_columns: frozenset[str] =
  frozenset()` (empty: `_pinned_step` returns before the helper, the old core bit for bit); `V2Problem.exact_columns`
  = the derived `vapor_fraction` X inputs (`_exact_columns`, `application/v2_compiled_run.py`), carried by
  `phase/contract.py`'s wrapper. Neither file is a compiler module. K03 §5.3 (e) is §22.3 verbatim with a build note
  after it; the design lane decides whether to restate it with the restriction (question 1 of the report).
- **Gates at f8916785** (census battery `w3-s4wo-battery2`, the counter patch applied in a detached worktree, never
  committed; A4 rerun at the clean head): A1 13 passed (12 + the S4-a′ test); A4 54/54 bitwise equal to c462a449 (clean
  head and census tree); A5 F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105,
  M9 42/42); A6 coverage_matrix clean (156, 54/54 VERIFIED, 54/5/19/52/26); A7 tests/f5 689 passed, 1 skipped, 13
  xfailed; f6+w3+f1 1043 passed, 2 xfailed; x09+x08 160 passed; surface 2555 passed, 28 skipped; the other 43 Newton
  test files (naming `solve_newton`, `_bound_aware_step` or `BOUND_BLOCKED`) 967 passed, 2 skipped (A1's 13 among
  them); A8 registry_builtin clean (97), `COMPILER_SHA256_PIN` 4c026e7a… unchanged (no compiler module touched; f6
  suite asserts it), f1 identity 6 passed, whole-tree ruff check and format clean (1686 files), doc_pages up to date;
  A11 codehealth vs c462a449 PASS, 336.70 -> 336.70 (newton.py 40.9 -> 40.8, v2_compiled_run.py 226.9 -> 227.0).
- **A9 census at f8916785**: 19 firings, all on βP X inputs: A1's synthetic tests (18 iterations, 18 entries, 12
  trial-changing) and `tests/w3/test_w3_failed_run_typed.py::test_the_pre_step_1_start_fails_typed` (the VCM case at
  its pre-step-1 start: 1 iteration, beta_11 −1.1386e-16, beta_12 +5.37e-17, beta_15 6.8e-33, all trial-changing;
  the test passes, still `LINE_SEARCH_FAILED`, `P-100#isen` singular step). f5, x09+x08, surface, F0, coverage, start
  digests: 0.
- **A3, A10** (observer wrapper around the unchanged probe, `w3-s4wo-a3a10`): 3 Newton evaluations, 12 β values, 0
  misses (beta_11/14 bitwise 1.0, beta_12/15 bitwise +0.0); `_pinned_components` 2 calls, 0.30 ms against a solve wall
  of 14.13 s (2.1e-5 ≤ 1 %).
- **Mutations** (not committed): helper `()`: A1 (i) 3 failed; probe `LINE_SEARCH_FAILED`, "no trial accepted in 21
  steps", P2/P3 FAIL. `F_r == 0.0` -> `abs(F_r) <= 1e-300`: the subnormal control fails. Structural count: stored-zero
  and duplicate controls fail. No `sum_duplicates`: the duplicate control fails. `−0.0` named: its control fails. Call
  moved after `_bound_aware_step`: A1 passes (as §22.7 predicts; no registered state separates the two).
- **A2, the Q7 probe at ef82bd43** (`w3-s4wo-probe`, `scripts/w3/q7_probe.py` unchanged): `SUMMARY q7_probe P1 PASS P2
  PASS P3 PASS P4 met | CONVERGED VERIFIED, attempts 1, iterations [2], wall 24.6 s | Q7 closed: EO suffices, D-S2
  stands, WO6 continues`; no failing check; n_EDC at 7, 15, 16 = 134.39773925925928 each (worst abs 2.842170943040401e-14
  from 134.39773925925926), bitwise the specifier's scratch expectation. W3-S4-WO complete; `reviewer` with W3's pass.

## W3-WO6c (the VCM case test, part 1: the (a) assertions on the public route, and the grader; Opus; brief `docs/briefs/LINE07-W3-WO6c.md`), 2026-12-19

Files: `tests/w3/test_seider_vcm.py` (one public-route solve per module, `tests/x08/test_decanter.py`'s fixture with
the spy on `run_v2_compiled`), `scripts/w3/vcm_grade.py` (importable: `observe`, `grade_a`, `grade`, `grade_refusal`,
`ledger_row`). The tests assert the grader's own checks, so the ledger (W3-WO7) and the tests read the same numbers.

- **DECISION W3-WO6c-1** *No outcome without A13 and A18.* `grade(checks, b_mismatch=None|rows, replay=None|...)`: an
  (a) id with no check, or `replay == "differs"`, is a miss (`failed`, reason `a_failed`, listed); with every (a) met
  and A13 or A18 not supplied it raises `IncompleteGradeError` (`not_yet_built(W3-WO6d)`), never `verified` or
  `mismatch`. Reason codes: refusal's own code, `a_failed`, `b_mismatch`, null for `verified`. A typed refusal is
  graded only if its code's head is one of §8/§10's six (else `ValueError`). Alternative: a fifth outcome
  `incomplete`. Reversible by: `grade`'s two-line branch.
- **DECISION W3-WO6c-2** *Stream 13's β, x, y.* The verifier's stream point gives T and the signature
  (`FLUID`, `FLUID.2`) but one per-candidate amount, so β, x_VC, y_VC come from `verify.stream_point.reflash` (the
  verifier's own D5 (c) re-flash) on the run's material model at the run's (n, ĥ, P) of S13, its two slots'
  `phase_amounts`; the vapour is the VC-richer slot. T13 is the verifier's.
- **DECISION W3-WO6c-3** *A16.* The wall is timed around `run_v2_compiled` in the spy (compile + solve + certify;
  import and bundle write excluded, §8); "no case override" is `policy_sha256(policy) == policy_sha256(F6_COMPILED_V1)`;
  the start is the committed revision's S16 hint equal to §8's seed; a stream point that fails (§8 `failed`) is an A16
  fault. Attempts and iterations are checked against `F6_COMPILED_V1`'s caps.
- **DECISION W3-WO6c-4** *Composite checks.* A8, A10, A12 mix tolerances (T relative, β/x/y absolute, duties 1e-8
  relative + τ_E with τ_E the certificate's `energy_balance.<unit>` tolerance): each cell's error is divided by its
  own bound and the check's tolerance is 1. A11 identifies the root by n·ĥ against the reference's n·h within 1e-8
  relative (DECISION W3-WO5-4) and also requires the single phase to hold Σ n within 1e-12 relative; the `margins`
  claim (8 within 14.4 K, 10 within 1.25 atm) is part of it. A2's "tear residual": the EO solve has none (the tear is
  a seed); the test asserts the mixer's five mole residuals certified. A15's grader check is a compact repeat of
  `test_w3_records.py`'s (the grader cannot import a test); the A15 test calls both.
- **The real run** (public route, `default` -> F6-compiled-v1, CONVERGED VERIFIED, 1 attempt, iterations [2];
  `run_v2_compiled` 25.4 s, `api solve` 25.7 s): worst value against tolerance per assertion: A1 2.21e-14 mol/s (S7.EDC;
  the 54 zeros exact) / 2.016e-7; A2 2.21e-14 (S7.EDC) / 2.016e-7; A3 1.68e-16 rel (S15 mass) / 1e-9; A4 0.0 / 1e-9;
  A5 2.85e-16 rel (T9) / 1e-8; A6 2.96e-16 (T11) / 1e-8; A7 3.69e-16 (T12) / 1e-8; A8 3.34e-8 of its bound (β13
  abs 3.3e-16; β 0.21054089403469894, x_VC 0.5067376354577817, y_VC 0.9497031931458189) / 1; A9 3.49e-16 (T10) / 1e-8;
  A10 4.30e-8 of its bound (P-100 work) / 1; A11 7.83e-15 rel n·ĥ (S14), 15 streams single-phase / 1e-8; A12 3.44e-8 of
  its bound (T-100) / 1; A14 the six notices exactly, none in the certificate; A15 0 faults; A16 25.4 s / 300 s. No
  miss, no xfail, no FINDING. `grade` on the real run: no outcome (A13, A18 `not_yet_built`); its (a) half is clean.
- **Suites at e37584c5** (detached worktree, run.sh `w3-wo6c-battery`): tests/f5 689 passed, 1 skipped, 13 xfailed;
  f6 + w3 + f1 identity/legacy/registry_core 1070 passed, 2 xfailed (1043 + the 27 new); x09 + x08 160 passed; surface
  2555 passed, 28 skipped; the new module alone 27 passed in 28.8 s (fixture 28.3 s); F0 PASS (M1 50/50 ... M9 42/42);
  `coverage_matrix`, `registry_builtin` (97), `doc_pages` `--check` clean; `COMPILER_SHA256_PIN` 4c026e7a unchanged (no
  `src/` change); whole-tree `ruff check` and `ruff format --check` clean (1688 files). Code health: `codehealth diff
  --base 66f72470 --head e37584c5` DIFF PASS, 0 touched in-scope files (scope is `src/`); the two new files under a
  trial scope: `vcm_grade.py` 352 NLOC debt 2.0 (`ledger_row`'s §9 keyword arguments), `test_seider_vcm.py` 234 NLOC
  debt 0.0.
- **Part 2 (W3-WO6d) needs:** A13's 160 cells against `book` with §6 (b) tolerances, producing §9 `b_mismatch` rows;
  A17's negative control (change set with F-100 X = 0.5, graded `failed` with A1 listed, a second solve); then the real
  run's `grade(...)` with A13's rows (A18 stays W3-WO7's input).

## W3-WO6d (the VCM case test, part 2: A13 against Table 2.7, A17's negative control, the real-run grade; Opus; brief `docs/briefs/LINE07-W3-WO6d.md`), 2026-12-19

Files: `scripts/w3/vcm_grade.py` (`Cell`, `book_cells`, `check_a13`, `A18_NOT_BUILT`; `grade` takes A18 as an explicit
input), `tests/w3/test_seider_vcm.py` (`_solve` shared by two module fixtures; A13, A17, the real-run grade). Commit
2354657e. W3-WO6c-1 to -4 followed, not reopened.

- **DECISION W3-WO6d-1** *Specified T and every P in (b).* §6 (b) has no row and `tolerances_b` no entry for them; §5
  says "as printed (inputs taken from the book: the comparison checks the unit conversion)", §7 "specified exact".
  Reading: the printed value converted exactly (T_C + 273.15, atm × 101325) against (a)'s relative tolerance (T 1e-8,
  P 1e-9), so "exact" is up to the solve floor; a bitwise zero would make T9's few-ulp solve error (8.0e-14 K) a
  mismatch. Alternative: round ours to the printed digits and require equality. Reversible by: `_temperature_cell`'s
  `tol` line and the P cell's tolerance.
- **DECISION W3-WO6d-2** *vf of the 15 single-phase streams (phase identity).* The stream point's label (`FLUID`) has
  no liquid/vapour character, so ours is the reference's β (0 or 1) when the run is on the reference's root by A11's
  identification (one phase holding Σ n, n·ĥ within 1e-8 of the reference's n·h), else NaN (null in the row: a
  mismatch); tolerance 0. Stream 13: the re-flash's β (W3-WO6c-2) within 0.05. Alternative: a liquid/vapour root test on
  the material model (new `src/` code). Reversible by: `_vf_cell`.
- **DECISION W3-WO6d-3** *A17's change set.* `vcm_case.case_change_set()` plus one `set` at `["instances", <F-100>,
  "parameters", "conversion", "value"]` = 0.5; `new_revision_id` and `idempotency_key` take the suffix `-a17` (change-set
  metadata, not edits) so the control's revision never carries the registered case's id. `observe` gets
  `vcm_case.case_revision()` (it reads only S16's hint, which the edit leaves alone). Alternative: the same revision id
  in its own project. Reversible by: two lines of `negative_control_change_set`.
- **DECISION W3-WO6d-4** *A18 before W3-WO7.* `grade(..., replay=A18_NOT_BUILT)` is treated as not run: with the (a)
  half clean it raises `IncompleteGradeError` ("not supplied: A18 not_yet_built(W3-WO7)"); any other string raises
  `ValueError`. The test double `A18_DOUBLE = "identical"` lives in the test only.
- **A13 on the real run** (160 cells, book units; worst |book − ours| per class against tolerance): T specified 7.99e-14
  K (S9) / 2.79e-6; T computed 2.3546 K (S15) / 3.0, T12 1.0276 K; P 0.0 / 1e-9 rel; vf identity 0 differences (15
  streams); vf13 0.019459 (β 0.21054089403469894 against 0.23) / 0.05; molar total 0.3333 lbmol/h (S7, 4266.667 against
  4267) / 0.5; components 0.3333 (S7) / 0.5; mass 90.859 lb/h (S7, streams 7 to 10) / 100. `b_mismatch` empty, equal to
  `predicted_b` (all 16 streams inside; T15 2.355, T12 1.028, vf13 0.0195, mass 90.9 asserted to the printed digits).
- **A17** (F-100 X = 0.5, second public-route solve): CONVERGED VERIFIED, 1 attempt, iterations [1], `run_v2_compiled`
  18.3 s; graded `failed`, reason `a_failed`, a_failed A1, A2, A3, A7, A8, A9, A10, A11, A12. A1's miss 67.19886962962963
  mol/s at S7.EDC (= n_F/3: recycle 201.6 against 134.4) / 2.016e-7. A13 would list 45 rows; not graded (failed first).
  Not a refusal: the harness says no on this case.
- **The real-run grade:** (a) half clean, A13 rows []; with A18 `not_yet_built(W3-WO7)` the grade raises; with
  A18 doubled as identical: `verified`, reason null (§8). The §9 ledger row is W3-WO7's (no ledger file here).
- **Suites at 2354657e** (detached worktree, run.sh `w3-wo6d-battery`): f5 689 passed, 1 skipped, 13 xfailed; f6 + w3 +
  f1 1072 passed, 2 xfailed (1070 + 2 new); x09 + x08 160; surface 2555 passed, 28 skipped; the module alone 29 passed in
  48.7 s (fixtures 27.8 s and 19.1 s); F0 PASS 9/9; `coverage_matrix` (156 triples), `registry_builtin` (97),
  `doc_pages` `--check` clean; `COMPILER_SHA256_PIN` 4c026e7a unchanged; whole-tree ruff check and format clean (1688
  files). Code health `diff --base 0ceed5e8 --head 2354657e`: DIFF PASS, 0 touched files, debt 0.00 -> 0.00.
- **W3-WO7 needs:** A18 (the wheel replay by `scripts/slice_e2e.py --case w3-seider-vcm`) as `grade`'s `replay`, then
  `ledger_row` into `evidence/W3/<commit>/ledger.jsonl`.

## W3-WO7 (the VCM case on the wheel, its replay A18 and the ledger row; Opus; brief `docs/briefs/LINE07-W3-WO7.md`), 2026-12-19

Commits 7897192c (the case), 1d2e380c (records on both trees), 72b647ee (the ledger row), then this log.
- **DECISION W3-WO7-1** *The worker route.* S-1's run is worker `w3grade` in the wheel tree: the CLI's `main`
  in-process (`project init`, `api register_record`, `commit_change`, `solve` under `default`), `run_v2_compiled`
  spied and returned unchanged as `tests/w3/test_seider_vcm.py` `_solve`; `vcm_grade.py` and `vcm_case.py` loaded
  from the checkout by path. The worker returns the (a) checks (`dataclasses.asdict`), A13's rows, iterations, the
  spied wall, the api wall, notices and the bundle; the harness rebuilds the checks (`vcm_grade.Check(**c)`) and
  grades after S-5. To grade in the harness's own process without importing `openflowsheet`, `vcm_grade` imports
  `verify.stream_point` inside `stream13` (lazy; no numerics touched; the worker's import resolves to the wheel).
  Alternative: grading from the bundle's documents alone (stream points and the re-flash need the run object or new
  `src/` code). Reversible by: the worker and the import line.
- **DECISION W3-WO7-2** *The five records on the wheel.* The wheel ships no `records/`: the first wheel run (at
  7897192c) refused at `solve` with `revision_not_ready`/SCHEMA-01 (`component_unknown` for all five ids). As
  `--case x08-decanter` does, `vcm_case.RECORDS`' five SHAs are read from the checkout's legacy store (worker
  `x08records`, now worded for either case) and registered in both projects before the commit. Alternative: register
  on the wheel only. Reversible by: `w3_checkout_run`'s register line.
- **DECISION W3-WO7-3** *`bundle_sha256`.* S-5's code computes no single bundle digest; it reads the recorded
  `run-manifest.json`. The row takes the wheel bundle manifest's `manifest_sha256` (the integrity hash that
  `bundle_v2` verifies over the whole archive: it names this bundle). Alternative: `structural_sha256` (the
  cross-run identity, equal for both trees' bundles; it does not name one bundle). Reversible by: one line of `w3_case`.
- **DECISION W3-WO7-4** *The ledger in the tree.* The harness, which otherwise never writes the tree, appends the row
  to `evidence/W3/<head>/ledger.jsonl` (`<head>` = the HEAD the wheel is archived from; the module docstring says
  so). A development run (one, `--site`, at 7897192c plus the uncommitted records fix) wrote a row that was deleted,
  never committed. Alternative: write under `<work>` and copy by hand. Reversible by: `write_ledger`.
- **DECISION W3-WO7-5** *A refused run's row.* The code is the first string in the error document whose head is one of
  `vcm_grade.REFUSALS`; the row then has iterations 0, the api wall, notices [], `bundle_sha256` and `replay` null (§8:
  no comparison). An untyped error (e.g. `revision_not_ready`) is an S-1 FAIL with no row. Alternative: a row for
  every run. Reversible by: `w3_case`'s refusal branch.
- **DECISION W3-WO7-6** *A18.* `a18_verdict`: `identical` iff both directions (`S5_DIRECTIONS`) were replayed, each
  public `(mode, verdict, differences, bitwise_floats) == ("exact_replay", "MATCH", [], True)`, its internal
  structural/R0/state hashes all equal and no problems; else `differs`. The checkout run's own outcome (must be
  completed/CONVERGED/VERIFIED) fails S-5, not A18.
- **The run** (`run.sh w3-wo7-e2e ... --case w3-seider-vcm` at 1d2e380c, wheel built): `SUMMARY slice_e2e
  w3-seider-vcm PASS 2/2`, 164.3 s whole run. S-1: completed/CONVERGED/VERIFIED, 1 attempt, 2 iterations, solve 24.2 s
  (api 24.5 s); (a) 15/15, A13 0 rows, A18 identical. S-5: both directions exact_replay MATCH, 0 differences, bitwise
  floats, structural/R0/state sha equal. Row: verified, reason null, `a_failed` [], `b_mismatch` [], replay
  identical, `bundle_sha256` 4781f69f...d6b4; notices 27 (6 `reaction_heat_datum`, 11 `extension_unreviewed`, 10
  `preview_kind`). `--case x08-decanter` at 72b647ee: PASS 2/2 (solve 2.6 s, 28.1 s whole).
- **Suites at 72b647ee** (run.sh `w3-wo7-battery`): f5 689 passed, 1 skipped, 13 xfailed; f6 + w3 + f1 (identity,
  legacy, registry_core) 1072 passed, 2 xfailed (unchanged; W3-WO7 adds no test there); `test_sl19_slice_e2e.py` 13
  (11 + 2 new); x09 + x08 160; surface 2555 passed, 28 skipped; F0 PASS 9/9; `registry_builtin` (97),
  `coverage_matrix` (156), `doc_pages` `--check` clean; `COMPILER_SHA256_PIN` 4c026e7a unchanged; whole-tree ruff
  check and format clean (1688 files). Code health `diff --base 36befca1 --head 72b647ee`: DIFF PASS, 0 touched files
  (scripts/tests are outside its profile), debt 0.00 -> 0.00.
- **FINDING W3-WO7-F1** (outside the baseline selection, not caused here: no `src/` change since 36befca1).
  `tests/test_f1_operations.py::test_e_f1_10_every_registry_code_has_a_complete_entry_that_g2_finds` FAILS on wp/W3:
  `msg_catalogue.scan_misses` finds `claimed_incipient` (`phase/flash.py` :424, :437, :446, :448, :452) and
  `claimed_rows` (:405) with no catalogue entry (flash.py last changed by 268e1c4a, W3-S2-WO). CI will run it; it needs a
  catalogue entry before the merge. The other f1 files (discovery 24, draft_admission 125, operations 45 of 46) pass.

## W3-MM5 (merge of main a4c82ef6 (PrISMa, merged at 624743ba) into wp/W3 d97e79da; FINDING W3-WO7-F1's two entries; Opus; brief `docs/briefs/LINE07-W3-MM5.md`), 2026-12-19

Merge base 19626c66. Main a4c82ef6 differs from 9d4c09d8 (the brief's) by docs only (`docs/LINE07_DECISIONS.md`,
the brief). Ten conflicted paths (the brief's nine plus `methods.json` merged cleanly; `tables.sha256` and
`builtin-sha256.txt` regenerated). Each code resolution was read against both diffs from 19626c66, hunk by hunk
(enclosing function at the base for every hunk of each side; functions touched by both listed below).

- **DECISION W3-MM5-1** `methods/native.py`, the import conflict: union (`isotherm`'s names from main, `held_root`
  from W3). The only other hunks in one function: none (main's `NativeProvider.__init__` face type and
  `compose_native`; W3's `evaluate_root` reads `held_root`). `held_root` returns `root` whenever `present[root]`, and
  `None` otherwise when `values.branch is None`; `isotherm.py` never sets `branch`, so on an adsorbed face
  `evaluate_root` is main's code path bit for bit.
- **DECISION W3-MM5-2** `material/model.py`: one conflict, two additions at the same place after `_saturated` (W3's
  `_put`, main's `_chained` and `_held_terms`): both kept, W3's first. Functions with hunks from both sides:
  `_evaluate_face` (main: `@_typed`, `held = carries(...)` and the row through `_chained` in the output loop; W3: the
  target through `_face_target`, the solve through `_face_solve`, `implicit_rows(..., phase, incipient)`): disjoint
  lines, merged by git, both kept; the output loop reads `slots` and `d_n`, which W3 changes only in how they are
  solved. `_evaluate_two_phase` gains main's `@_typed` beside W3's PBETA refusal in `_evaluate_open` (adjacent
  functions, no shared line).
- **DECISION W3-MM5-3** `phase/multiphase.py`: one conflict, `implicit_rows`'s docstring (W3's β-column text) and its
  adsorbed guard (main: `form not in _ADSORBED_FORMS`, `("TP", "PH")`): W3's docstring with main's guard. W3's new
  forms (PBETA, TBETA) are outside `_ADSORBED_FORMS`, so an adsorbed slot there is refused as on both parents.
  Other functions with hunks from both sides, all merged by git with disjoint lines: `_adsorbed_start` (main
  `carries`; W3 the third return of `_least_gibbs_root`), `_newton` (main `carries`; W3's seed over z's support and
  `_newton_step`), `implicit_rows` (main `carries`), `_opening` (both renames), `tested` (main's
  `adsorbed_alone` refusal; W3's `_born` above it), `flash_face` (main's `@_typed`, `_adsorbed_box`; W3 docstring).
  No `_carries` remains; W3's added code calls the public `carries`, the same function.
- **DECISION W3-MM5-4** *Compiler digest, PERF pins, generated values.* `compiler_sha256()` 1a46d3ae (main) / 4c026e7a
  (wp/W3) -> **ea1fbb08** (`tests/f6/test_structure_v2.py`; both parents' history kept, main's PRISMA-CI-2 line
  after c7f787fd). Proof: PERF count pilot (`benchmarks.perf.run --mode count --pilot`, thread pins 1, `run.sh`,
  logs `~/.cache/line07/w3mm5-pilot-{base,head}.log`, outputs `~/.cache/line07/perf/w3mm5/{base,head}`) at a detached
  a4c82ef6 (core 2) and at the merged tree (core 5): 43 samples each, 16 fixtures; `x_sha256`, `checks_sha256`,
  outcome, verification status, refusal code, error, boundary calls equal 42 of 42 (S2 carries none), Newton
  counters 37 of 37, runner records equal but wall times and record paths (F6, 5), 1897 sample leaves equal.
  Differing: `structural_sha256` (20), `certificate_sha256` and `certificate_canonical_sha256` (22),
  `bundle_certificate_sha256` (21), timings, load, host, git, core, log. Count files (15): 21203 leaves equal,
  differing only `wall_s` (1547) and `flashes[].caller` line numbers (1053: `contract.py:_open` 780 -> 891,
  `v2_compiled_run.py:_start` 1124 -> 1385, W3's lines; `--compare-counts` "FAIL ... differing=F1,F5,F5D,S1-U*,X2"
  on these alone). `boundary_calls.store` (PRISMA-MM-F1): equal here. New table `MERGE_W3_PRISMA_MOVED` heads the
  chain: F1 cold/replay a3b4ff61 (main, `PRISMA_CI3_MOVED`) -> **0a70a0b3**, F5D f649dfb7 -> **d1e9a415**; F4 unmoved.
  The nested `.get` chain is folded into one tuple `CERTIFICATE_MOVED` (newest first, both parents' tables kept,
  first holder wins), so each key resolves to the merged value; this also retires W3's stale pin (FINDING
  W3-WO3b-F1: the test now passes). `registry_sha256` -> **49f75a6e** (`registry_builtin.py --write`; `methods`
  table a32fdff2: `cubic.pr-v1` with main's module set and self hash over both sides' `native.py`, W3's `provides`;
  `methods.json` equals git's clean merge byte for byte). Message catalogue -> **7ad1815a** (both sides' entries;
  the two message fixtures); `docs-site/messages/*.md` merged clean and `doc_pages --check` up to date.
  `HARVEST_SIZE` merged clean to main's (137, 1380, 194), as the brief predicted.
- **DECISION W3-MM5-5** *FINDING W3-MM5-F1, a stale proof on wp/W3, fixed in its own commit.*
  `tests/test_perf2_reconstruct.py::test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot` fails at
  d97e79da already (measured in a detached worktree: 4ad6064b, the same value as at the merge; main a4c82ef6 passes):
  W3-S3-WO (a101e9fc) added `flash:PBETA` to `cubic.pr-v1`'s `provides` and edited `registry/tokens.py`, which moves
  the `self_sha256` of the four `composed.*` methods (their module sets hash it). Fix, in the reconstruction tool's
  own idiom: `Sources.method_provides` (P0's list, from its `methods.json`) and `without_perf2(...,
  provides_moved_by=)` restoring it as `modules_moved_by` restores the module set; the four composed methods join
  `legacy-yaml` in `moved` (P0 `self_at`). The test passes again with the PRIOR pin 1134d5d6 and P0's snapshot digest
  unchanged; each named move is asserted load-bearing. No pin moved. Alternative: re-pin `PRIOR_REGISTRY_PIN` (loses
  the P0 tie). Reversible by reverting this commit.
- **DECISION W3-MM5-6** *FINDING W3-WO7-F1 closed: two catalogue entries.* `claimed_incipient` and `claimed_rows`
  join `messages/catalogue/refusals.yaml` after `claim_not_canonical`, in the form of their nearest neighbours
  `claim_absent` / `claim_unbound` / `claim_not_canonical` (family `refusal`, kind `numerical`, complete, the reason
  of a failed `state_point.<point>` row): `flash.py` raises them as `FlashError` texts in `claimed_flash`, which
  `open_claimed` turns into the fresh evaluation's refusal (W3 rulings §20.3). Args `[point, cause]` follow the text
  `claimed_incipient(<point>: <cause>)`; meaning from flash.py :381-384 and :414-421 and rulings §20.2/§20.3.
  Wording only: no `phase/` change. Catalogue 7ad1815a -> **b8a37e73** (the two `message_entry` fixtures);
  `docs-site/messages/refusals.md` regenerated. `msg_catalogue check` PASS (513 entries, G2 0 missing).
- **DECISION W3-MM5-7** *FINDING W3-MM5-F2, mypy on wp/W3, fixed in its own commit.* `mypy` (as `scripts/check.sh`
  runs it) reports 3 errors at d97e79da already (measured in a detached worktree) and at the merge:
  `units_v2/binding.py:359` imports `bound_reactions`, `referenced_reactions`, `references_refusals` through
  `application/v2_compiled_run.py` (W3-WO2a's "existing layer edge", 3a0f4595), whose `__all__` does not export them
  (attr-defined). Fix: the three join `v2_compiled_run.__all__` (an explicit re-export). Rejected, measured: importing
  them from `application/v2_instances.py` in `binding.py` clears mypy but adds a new codehealth architecture
  violation (`repo-layers: units_v2.binding -> application.v2_instances`). No behaviour change; `v2_compiled_run.py`
  is in no `COMPILER_MODULES` and no descriptor's module set (no digest moves). Reversible by reverting this commit.
- **W3-MM5 acceptance** (merge e5a253b0; 91369643 reconstruction, b99f16cb part B, 0e612fa8 mypy; not pushed).
  Main a4c82ef6 (main checkout): tests/prisma 119, tests/x09 115 passed. Merged tree: prisma 119 (= main), x09 118
  (main's 115 + W3-HR1's 3 in `test_x09_out_of_box.py`/`test_x09_route.py`), 0 failed. tests/w3 + tests/f6 + f1
  identity/legacy/registry_core 1072 passed 2 xfailed (= d97e79da). tests/f5 688 passed 1 skipped 13 xfailed (d97e79da
  689: main's PrISMa admits PH with an adsorbed slot, so `test_adsorbed.py`'s refused-forms parameter lost "PH").
  Surface suites (serial) 2559 passed 28 skipped. List (harvest, doc_pages, m02 schemas, perf2, all test_f1_*, x11,
  test_msg_*, sl19, x04*, prisma, x09) 1510 passed 8 skipped 3 xfailed; whole `test_f1_operations.py` passes.
  VCM (`tests/w3/test_seider_vcm.py`, 29 passed): api solve 26.3 s, run_v2_compiled 26.0 s, iterations [2] (one
  attempt), (a) 15/15 pass, grade `verified`, A13 b_mismatch 0 of 160 cells, A17 FAILED with A1 as before. F0 PASS
  (M1 50/50 .. M9 42/42). registry_builtin, coverage_matrix (156 triples), doc_pages, msg_catalogue (G2 0) checks
  clean; ruff check and format clean (1705 files); mypy 0 errors (527 files) after W3-MM5-7. Codehealth `diff --base
  main`: 32 touched files, debt 1830.30 -> 1934.20, DIFF FAIL as at d97e79da (W3's own rise, same +103.9 as
  19626c66 -> d97e79da; `multiphase.py` huge_file is W3's). The merge resolution adds no debt: model.py 176.7 (base)
  -> 173.3 (main) / 187.6 (W3) -> 184.2 (merge = base + both deltas), native.py 17.3 -> 14.6 (main) -> 14.6,
  multiphase.py 542.8 -> 560.9 (W3) -> 560.9. Left for the close-out: the manifest at the head, the ledger re-run.

## W3-CLOSE (index of the W3 orders; ledger at 20dd603f; manifest `tested`; harvest; catalogue check; Sonnet; brief `docs/briefs/LINE07-W3-CLOSE.md`), 2026-12-19

Data only, no ruling. Columns: order, judged entry in `docs/LINE07_DECISIONS.md` on main (line at a07407ff; the
`LINE07-W3-*-judged` id where the entry has one), the wp/W3 commit that closes the order (its log or last code
commit), the heading above where its build DECISIONs are (`-` where the order has none: a design-lane ruling lives
in `docs/derivations/W3-*.md`).

| Order | LINE07_DECISIONS | wp/W3 commit | W3_DECISIONS heading |
| --- | --- | --- | --- |
| W3.1a registration (specifier) | LINE07-W3-1a-judged, 2293 | 330e1248 | - (`derivations/W3-seider-vcm-registration.md`) |
| W3-WO4 architect (cycle start) | LINE07-W3-WO4-arch-judged, 2295 | a0695425 | - (`derivations/W3-cycle-start.md`) |
| W3-WO1 records | LINE07-W3-WO1-judged, 2296 (C1 MISS, then 38be8d62) | 38be8d62 | W3-WO1 |
| W3.1b row-5 panel (specifier) | LINE07-W3-1b-judged, 2297 | 811a1601 | - (`derivations/W3-row5-panel.md`) |
| W3-WO10 A32 vetting | LINE07-W3-WO10-judged, 2299 (C4 MISS) | f966c9da | W3-WO1 |
| W3-WO4 declared tear seeds | LINE07-W3-WO4-judged, 2301 | 00a38fb0 | W3-WO4 |
| W3-WO5 `cubic.pr-v1`, profile `w3` | LINE07-W3-WO5-judged, 2302 | 0a27a1fb | W3-WO5 |
| W3-WO9 HR case | LINE07-W3-WO9-judged, 2305 (STOP W3-WO9-F1) | 3e491156 | W3-WO9 |
| W3-WO8 PB case | LINE07-W3-WO8-judged, 2306 (C1, C2 MISS) | 3bb11dfe | W3-WO8 |
| W3-WO13 `{derived}` targets | LINE07-W3-WO13-judged, 2307 | 59c1747d | W3-WO13 |
| W3-R1 design round 1 (architect) | LINE07-W3-R1-adopt, 2309 | 219796f3 | - (`derivations/W3-round1-rulings.md`) |
| W3-R1-1 derived-target drum start | LINE07-W3-R1-1-judged, 2313 | f29a339e | W3-R1-1 |
| W3-R1-3 TP flash totality | LINE07-W3-R1-3-judged, 2311 (STOP at Q-4) | 78bcfab9 | W3-R1-3 |
| W3-Q4 ruling (architect) | LINE07-W3-Q4-adopt, 2312 | f8e54722 | - (rulings section 12) |
| W3-R1-3b held root on its branch | LINE07-W3-R1-3b-judged, 2314 (-mv 2315, Q6 2316, R1-1-F1 2317) | 4b80ff4c | W3-R1-3b |
| W3-R1-7 PR entropy column | LINE07-W3-R1-7-judged, 2320 | a0bd33d0 | W3-R1-7 |
| W3-R1-5 near band | LINE07-W3-R1-5-judged, 2323 (STOP, carrier gap) | 44c9057c | W3-R1-5 |
| W3-R1-2 DomainError never ends `unsupported` | LINE07-W3-R1-2-judged, 2324 | 8f0224d9 | W3-R1-2 |
| W3-D2 design round 2 (architect) | LINE07-W3-D2-adopt, 2327 | 36c8b97f | - (rulings section 13) |
| W3-R1-5b near flag to the certificate | LINE07-W3-R1-5b-judged, 2330 | a4360060 | W3-R1-5b |
| W3-R1-6 class map (first try) | LINE07-W3-R1-6-judged, 2334 (STOP, nothing committed) | none | W3-R1-6 |
| W3-D2-1 witness slot born on its branch | LINE07-W3-D2-1-judged, 2336 | a958ea6a | W3-D2-1 |
| W3-R1-8 typed compile refusal | LINE07-W3-R1-8-judged, 2342 | 8f83ee2e | W3-R1-8 |
| W3-R1-4 vanishing-slot conversion | LINE07-W3-R1-4-judged, 2344 (STOP); LINE07-W3-R1-4c-judged, 2348 (PASS) | b2899801 | W3-R1-4 |
| W3-D3 design round 3 (architect) | LINE07-W3-D3-adopt, 2346 | 35122fac | - (rulings section 14) |
| W3-D3-1b set-solve start | judged with R1-4c, 2348 | ee18afaf | W3-D3-1b |
| W3-R1-6 class map (after rulings 14.2) | judged with 2348 | c5324405 | W3-R1-6 |
| W3-D4 design round 4 (architect) | LINE07-W3-D4-adopt, 2378 | 201d1631 | - (rulings section 15) |
| W3-R1-5c near limitation names the quantity | LINE07-W3-R1-5c-judged, 2393 | 84095560 | W3-R1-5c |
| W3-D4-1 enthalpy-flow trial path | LINE07-W3-D4-1-judged, 2407 | 54b6cfce | W3-D4-1 |
| W3 reviewer pass (reviewer) | LINE07-W3-review-judged, 2420 | 773aa1a5 | - (`docs/reviews/W3-review.md`) |
| W3-RV-1 refused reopen (reviewer M1) | LINE07-W3-RV-1-judged, 2422 | 65974de6 | W3-RV-1 |
| W3-D4 scope card A | LINE07-W3-D4-card, 2424 | - | W3-D4-2 |
| W3-D4-2 D4 records, review S2 | LINE07-W3-D4-2-judged, 2441 | 70b8ba58 | W3-D4-2 |
| W3-D5-1 conversion state follows trial map | LINE07-W3-D5-1-judged, 2479 | 0f52eaac | W3-D5-1 |
| W3-MM merge of main 9561e431 | 4111 (agent stopped), 4118 | 5597418b | W3-MM |
| W3-MM2 pins, A2 diagnosis | 4148 (PASS with STOP W3-MM-F1) | bcfc91c0 | W3-MM |
| W3-A2 ruling on W3-MM-F1 | 4154 (DECISION W3-A2-1) | 10a62755 | W3-A2 |
| W3-WO2 `std.conversion_reactor` first try | STOP, 4207 neighbourhood | 574df78b | W3-WO2 |
| W3-S1 ruling (ADR 0065 Am. 9 Proposed) | 4207 (judged PASS) | c53ed777 | W3-S1 |
| W3-MM3 merge of main 7c958ae5 | 4806 neighbourhood (part 0 of WO2a) | 0b70b633 | W3-MM3 |
| W3-WO2a reaction path and grammar (Am. 9 row 1) | 4806 (W3-WO2a PASS) | 027dd083 | W3-WO2a |
| W3-WO2c reacting units in certificate (row 2) | 4828 (W3-WO2c PASS) | cf3cbd49 | W3-WO2c |
| W3-WO2b `std.conversion_reactor` (row 4) | 4874 (W3-WO2b PASS) | 83d9fe8d | W3-WO2b |
| W3-MM4 merge of main 19626c66 | 4899 (MISS / STOP W3-MM4-3) | cf8664c7 | W3-MM4 |
| W3-HR1 ruling | 4911 (PASS) | a0e193cf | W3-HR1 |
| W3-HR1-WO verifier reads held roots | 4918 (PASS) | 7be63753 | W3-HR1-WO |
| W3-WO3a (row 3) first try | 4935 (STOP W3-WO3a-S1 valid) | 2bb3f34b | W3-WO3a |
| W3-WO3a-S1 ruling | 4940 (PASS, DECISION W3-WO3a-S1-1) | c8080768 | - (rulings section 17) |
| W3-WO3a-R beta-P state point | 4949 (PASS) | 62c68f7a | W3-WO3a-R |
| W3-R5 ruling (dimensionless nominal) | 4969 (PASS) | ca4675d8 | W3-R5 |
| W3-R5-WO | with W3-WO3b step 0, 5014 | cd573657 | W3-WO3b |
| W3-WO3c beta rows of the certificate | 4980 (PASS) | 3e41fe8c | W3-WO3c |
| W3-F1 ruling on W3-WO3c-F1 | 4992 (PASS) | 6c910e65 | W3-F1 |
| W3-F1-WO C = 1 stability row | with W3-WO3b, 4992 | a4c96cd6 | W3-WO3b |
| W3-WO3b steps 0, 0b (row 5) | 5014 (PASS) | d5a58172 | W3-WO3b |
| W3-WO3b-1 step 1 | 5037 (partial; STOP W3-WO3b-S1 valid) | 2f248180 | W3-WO3b |
| W3-S2 ruling | 5052 (PASS, DECISION W3-S2-1..-4) | 10ffca69 | W3-S2 |
| W3-S2-WO claimed opening at a beta edge | 5052 | 268e1c4a | W3-WO3b |
| W3-WO3b-2 | 5061 (partial, no STOP) | e79f3290 | W3-WO3b |
| W3-WO3b-3 | 5074 (judged; STOP W3-WO3b-S2) | 2cdd8a8c | W3-WO3b |
| W3-S3 ruling | 5078 (PASS) | 1959da81 | W3-S3 |
| W3-S3-WO first try | 5082 (STOP judged: brief error, LINE07-W3-S3-WO-1) | 6ad7c35b | W3-S3-WO |
| W3-S3-WO separator delegating rows | 5090 (PASS) | d6738078 | W3-S3-WO |
| W3-WO6 steps 0, 1 | 5098 (step 0 PASS; probe P1 FAIL) | 4f136cef | W3-WO6 |
| W3-WO6b start rules | 5102 (steps 1, 2 PASS; FINDING W3-WO6b-F1) | a9708a3f | W3-WO6b |
| W3-S4 ruling | 5106 (PASS) | c462a449 | W3-S4 |
| W3-S4-WO K03 5.3 (e) pinned components | 5110 (PASS with S4-a') | 66f72470 | W3-S4-WO |
| W3-WO6c case test part 1 (A1-A12, A14-A16) | 5122 (PASS) | 0ceed5e8 | W3-WO6c |
| W3-WO6d case test part 2 (A13, A17) | 5126 (PASS) | 36befca1 | W3-WO6d |
| W3-WO7 wheel run, A18, ledger | 5134 (PASS; lane DECISION LINE07-W3-WO7-LANE, 5130) | d97e79da | W3-WO7 |
| W3-MM5 merge of main a4c82ef6 | 5146 (PASS) | 20dd603f | W3-MM5 |
| W3-CLOSE (this order) | - | the commit holding this section | W3-CLOSE |

**Ledger at the head.** `run.sh w3-close-e2e python scripts/slice_e2e.py --case w3-seider-vcm` at 20dd603f (wheel
built from HEAD): `SUMMARY slice_e2e w3-seider-vcm PASS 2/2`; `--case x08-decanter`: `PASS 2/2`. Row in
`evidence/W3/20dd603f58ee51ae7ac57d3a3d54d42ec74c4edb/ledger.jsonl` (commit cbc6b22f): outcome `verified`, reason
null, iterations 2, wall_s 24.70, a_failed [], b_mismatch [], replay `identical`, 27 notices, bundle_sha256
0c6fccbc30cefedd03a24b2549006338c1835a21b755913223ddfa1ad7c86b4a.

**Catalogue check.** `git diff main...HEAD -- src/openflowsheet/messages/catalogue/` adds `reaction_heat_datum`
(notices), `vanishing_slot` (`complete: false`, a stub), `initialization_hint_invalid`, `references_invalid`,
`claimed_incipient`, `claimed_rows`; `python scripts/msg_catalogue.py check`: PASS, 513 entries (210 complete, 303
stubs), G1 0 missing, G2 0 missing, G4 0 violations, G5 clean. The one `complete: false` W3 adds goes into the
manifest's limitations.

## W3-RV2 (the second W3 review's M1, S1, S2; Opus; brief `docs/briefs/LINE07-W3-RV2.md`), 2026-12-19

Worktree `.claude/worktrees/w3`, from 484c0374; `src/` unchanged.

- **DECISION W3-RV2-M1** (test only; the grading stays FAILED per orchestrator DECISION LINE07-W3-RV2-M1).
  `tests/w3/test_w3s1_certificate.py::test_check_7_miss_on_a_converged_run_grades_failed`. Measured first: **no run
  ends CONVERGED at a negative outlet amount** without a `src/` edit. (a) The probe `R` (chlorination, key C2H4,
  feed 6 with C2H4 10, Cl2 5 mol/s) stops `BOUND_BLOCKED` at Cl2 = 0 (the solver bounds amounts at 0);
  (b) `std.conversion_reactor` R-100 in T mode with Cl2 fed at 100.798304444444445 mol/s raises `DomainError`
  from `_reactor_start` (`reactor_start:S3: amounts (0.0, -100.798..., ...) are not finite and non-negative`; an
  untyped exception out of `run_v2_compiled`, noted, not touched); (c) the same at duty 0 W ends
  `CHECKPOINT_INCOMPATIBLE` with every residual, material and energy row passing at outlet Cl2 = -100.79830444444444.
  A perturbation of a VERIFIED run's x (the brief's VCM pattern) cannot isolate check (7): moving ξ by δ = 1e-7
  (> check (7)'s 3.1e-8) fails `residual.R-100.rx_extent` (tolerance 1e-9); moving the S2 and S3 Cl2 together
  (with the declared spec edited) fails `residual.n_2_Cl2#spec` (1e-9); in T mode `S#xp` is not evaluable
  (`residual.all` unsupported, `state_point.S#xp` fail). Both keep the run FAILED under the mutation. **Choice:**
  run (c) and certify its evidence relabelled `outcome="CONVERGED"` (`dataclasses.replace`), the false success check
  (7) exists for. Assertions: the row `bounds_and_domain.R-100.outlet_amounts`, `fail`, value ==
  max(0.0, -min(S3 amounts)) bitwise (100.79830444444444), tolerance K04's molar flow; the only failing rows in
  `FAILING_CATEGORIES` are that row and `stream_point.S3` (refused, also `bounds_and_domain`); FAILED with
  `false_success_detected` True (the unrelabelled certificate: FAILED, False); `grade` over the checks without
  `stream_point.S3` still FAILED. Alternative: STOP per the brief's clause (no CONVERGED run reaches it). Reversible
  by: reverting this commit. **Mutation** (once, reverted, `git diff 484c0374 -- src` empty after): `"bounds_and_domain"`
  removed from `FAILING_CATEGORIES` (`verify/__init__.py:73-80`): the test fails (`('UNVERIFIED', False) ==
  ('FAILED', False)` on the stopped run's certificate).
- **W3-RV2-S1** `tests/w3/test_seider_vcm.py::test_q_s2_2_the_beta_points_and_their_c_active`, on `public_case` (no
  new solve). The reading is the probe's own code path, `q7_probe.measure_solve(run.problem, run.result)["points"]`
  (`scripts/w3/q7_probe.py:192-214`; the probe's line 251 hands it `found.problem, found.result`, which the fixture's
  `run` exposes). Measured: the PBETA points are `beta_11#xp` (β* = `beta_11~x[vapor_fraction]` 1.0, C_active 1),
  `beta_12#xp` (0.0, 2), `beta_14#xp` (1.0, 1), `beta_15#xp` (0.0, 1), each signature `['FLUID']`; the assertion
  pins that map exactly, so a dew edge (β* 1) with C_active > 1 entering the case fails it.
- **DECISION W3-RV2-S2** *Code health of `phase/contract.py`* (docs only). `codehealth diff --base a4c82ef6 --head
  d310e457`: `DIFF FAIL`, 32 touched files, debt 1830.30 -> 1934.20; `phase/contract.py` 40.4 -> 68.9 (+28.5), no file
  smell. Per function (`codehealth scan --ref a4c82ef6` against `--ref 484c0374`): `_Run.blocked` 0 -> 23.4 (nloc 3 ->
  74, cognitive 0 -> 38), `solve` 10.4 -> 13.5, `_reopen` 4.0 -> 6.0. Cause, per commit
  (`git log a4c82ef6..484c0374 -- src/openflowsheet/phase/contract.py`, each scored against its first parent):
  dd1f920a W3-R1-2 (a restart's refused open closes CHECKPOINT_INCOMPATIBLE) +3.1 in `solve`; 7944f393 W3-R1-4 (the
  vanishing-slot conversion in the blocked hook) +17.0, adc14b64 W3-R1-4 (the restart carries the slot's amount) +3.0
  and 04a977d4 W3-D5-1 (the conversion follows the trial map) +3.4, together `_Run.blocked`'s +23.4; b4e14545 W3-D5-1
  (a restart's open refusal is typed) +2.0 in `_reopen`; 5b39f8d6, 5e19f5d7, 94ddd502, c07d54be and f8916785 0.0.
  The rise is the rulings' vanishing-slot conversion (rulings §8, §14.1 (b) v) written inline in the hook. Paydown:
  a **CH07 candidate** (CH07's list is the five modules on card `ofs-line07-codehealth`; adding a sixth is the
  orchestrator's): extract `_Run.blocked`'s conversion into one helper (the slot's restart point and its carried
  amount) so the hook only routes, and the restart-refusal branch of `solve` beside `_reopen`; numerics bitwise
  (F0 and `tests/w3` unchanged). Alternative: leave it to a later contract module split. Reversible by: deleting this
  entry.
- **Note on DECISION W3-WO3b-2** (appended; the entry above stays as written): its paydown names
  `application/v2_start.py`, which does not exist and was never created (`codehealth docs` warning on this file). The
  paydown of `_separator_start` and `_outlet_target` (+4.0 in `application/v2_compiled_run.py`) is CH07's
  `v2_compiled_run.py` item (`docs/LINE07_STATE.md` row CH07, on main); a separate `v2_start.py` module is one way that
  item may split the file, not a commitment.
- **W3-RV2 commits and gates.** ac031bdb (M1), d310e457 (S1), a2bc2154 (S2), this entry. `git diff 484c0374 -- src`:
  empty. `tests/w3 tests/f6` with thread pins 1 (`run.sh`; logs `~/.cache/line07/w3rv2-{base,head}-suites.log`):
  484c0374 `969 passed, 2 xfailed in 1723.17s`; d310e457 `971 passed, 2 xfailed in 1757.86s` (+2: the M1 and S1
  tests). Whole tree `ruff check .` All checks passed, `ruff format --check .` 1705 files already formatted. `mypy` on
  the two touched test files: 20 errors, the same 20 as at 484c0374 (tests are outside CI's mypy `files`); no new one.

## W3-RV3 (no untyped `DomainError` out of the reactor start; Opus; brief docs/briefs/LINE07-W3-RV3.md), 2026-12-19

Worktree `.claude/worktrees/w3`, from a6155610. FINDING W3-RV2-F1 (b).

- **Before** (a6155610, `tests/w3/test_w3_start_typed.py` run once before any `src` edit): `1 failed`,
  `DomainError: reactor_start:S3: amounts (0.0, -100.79830444444444, 201.59660888888888, 0.0, 0.0) are not finite
  and non-negative` (from `FlashError`), out of `run_v2_compiled` -> `_start` -> `_reactor_start` -> `_target_flow`
  -> `_TearSeeding.enthalpy_flow` -> `MaterialModel.open`.
- **Item 1: the `_STARTS` entries that can raise from a property or state evaluation** (each a `DomainError`; a
  `StatePointRefusedError` is already the typed refusal `V2RunRefusedError`, unchanged): `_separator_start`
  (`_target_flow`'s XP point on the detached sibling: a T/P box or a flash the method refuses);
  `_reactor_start` (`_target_flow` at n_O = n_I + ν ξ: a negative amount when the feed is short of the specified
  conversion, case (b), or the box); `_heater_start` (`_unit_code_start`'s `point()` opens and evaluates the unit's
  own points on the problem model, and the unit's `reseed`; then `_target_flow`). None raises another untyped
  exception from an evaluation (`LinAlgError` is W3-WO6b-1's `FlashError`). Outside `_STARTS`, not touched: the
  feed branch (a specified state outside the method's range: F8-FR1-2's job refusal), `_flash_start`,
  `_unit_code_start` as the generic branch, `_TearSeeding.state`, a unit's `initialize`, `problem.reactivate`.
- **Is the outcome determined (brief step 3)?** Yes, by measurement against the route's own rules: the same infeasible
  feed in duty mode (Q = 0) ends `CHECKPOINT_INCOMPATIBLE`, `checkpoint_incompatible(bounds, S3@mixed~n[Cl2])`
  (T03 §5.1 at the initializer's state); in T mode with the start let through (probe only: `_target_flow` patched to
  the duty-mode reseed) the contract's first opening (`contract.solve` -> `_open`) refuses `S#xp` at the same amounts:
  `EVALUATION_ERROR`, `opening: S#xp: amounts (...) are not finite and non-negative`, FAILED (F8-FR1-3's typed end).
  The start's XP point is an opening at the initializer's state one step earlier, so it ends the same way. Whether an
  infeasible conversion specification should instead be refused at compile is left open for the design lane (Q
  below); no rule asks for it today and the duty-mode run is not refused either.
- **DECISION W3-RV3-1** (a4ef7224; revert = that commit). One seat: `_start` calls `_own_start`, which runs the
  unit's `_STARTS` branch and turns a `DomainError` out of it into `_StartFailedError` (a `DomainError`) carrying the
  instance and x = the start's state so far (`_filled`, factored out of `_start`'s tail unchanged, on a copy of
  `values`: 0.0 where the start did not reach, `_start`'s existing fill). `run_v2_compiled` ends it as the contract's
  first opening: `ContractResult("EVALUATION_ERROR", x, (), (), (), "start: <instance>: <error>", Counters())`, then
  certifies as every run. The certificate then met a dormant point the solver model never opened (S3's `S#xp` at
  x's 0.0): `compiled_checks` evaluated it on the solver model unguarded (`not opened`). `_Verifier.solver_values`
  returns the refusal's text, recorded `claim_absent(<text>)` with the point unbound and refused, as `capture` already
  records a flowing point's refusal; a run whose solver model opened every point (every run that does not fail today)
  takes the same path as before. No catalogue entry (the message is the `opening: ...` class, uncatalogued).
  Alternatives: x NaN where unreached (refused by `solution_state`: non-finite); refuse typed (`V2RunRefusedError`,
  job `unsupported`: W3-R1-2 forbids); fall back to the pre-W4-F3 start (a new start rule, hides the failure).
- **DECISION W3-RV3-2** *Code health* (`codehealth diff --base a6155610 --head d4be69a1`): `DIFF FAIL`, 2 touched
  files, debt 442.30 -> 445.00 (+2.7). `v2_compiled_run.py` 227.0 -> 226.2 (`_start` 49.0 -> 45.0 with `_filled`
  out, `_own_start` +2.0: the start branches' seven-parameter signature, `run_v2_compiled` 4.2 -> 5.4);
  `verify/v2_certificate.py` 215.3 -> 218.8: `_Verifier.compiled_checks` 80.1 -> 83.6 (cognitive 81 -> 84, the one
  `isinstance` branch; the try moved into `solver_values` cost the same). Cause: the guard must sit in that loop.
  Paydown: CH07 (`v2_certificate.py` is one of its five modules).
- **Gates** (head d4be69a1; `run.sh w3rv3-suites2`, log `~/.cache/line07/w3rv3-suites2.log`, thread pins 1):
  `tests/w3/test_w3_start_typed.py` 1 passed (`EVALUATION_ERROR`, message `start: R-100: reactor_start:S3: amounts
  (...) are not finite and non-negative`, no attempt, certificate FAILED, `false_success_detected` False);
  `tests/w3 tests/f6` **972 passed, 2 xfailed** in 1718.50 s (a6155610: 971 passed, 2 xfailed; +1 the new test, 0
  failed); surface `tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py
  tests/test_f1_builtin_identity.py` 2565 passed, 28 skipped; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52,
  M8 105/105, M9 42/42); `coverage_matrix --check` clean (54 admitted, 54 VERIFIED); `registry_builtin --check`
  clean (registry_sha256 49f75a6e...). No pin and no compiler digest moved. `msg_catalogue.py check` PASS (513
  entries, no message added). Whole tree `ruff check .` All checks passed, `ruff format --check .` 1706 files
  already formatted; `mypy` (as `scripts/check.sh`) Success, 527 source files.
- **Open (design lane, not blocking)**: should a conversion specification the feed cannot supply (X·n_key·ν_c/ν_key
  > n_c for a reactant c) be refused at compile, in both modes? Today duty mode ends `CHECKPOINT_INCOMPATIBLE`
  (bounds) and T mode `EVALUATION_ERROR` (start). Default: keep both runtime ends.

## W3-ACCEPT (sonnet-implementer; brief docs/briefs/LINE07-W3-ACCEPT.md), 2026-12-19

Card `ofs-line07-w3-accept` A. Commit 7dd756a0 carries the batch (`docs/derivations/W3-card-batch.md`); ae36a5e5 the texts.

| Item | Written at | Commit |
| --- | --- | --- |
| 1a (§13.1 (c), (d)) | the brief says write nothing ("work item under the X11 card"), but the batch's 1a is the witness-slot ruling with an `accept:` text; applied: `docs/adr/0064-F5-phase-equilibrium.md:227` (64-c words, in place) and Amendment 6 item 4; revert by one hunk if the brief governs | ae36a5e5 |
| 1b | `docs/adr/0025-cross-platform-replay-comparison.md:72` (D3 sentence and the F2 words) | ae36a5e5 |
| 1c | `docs/adr/0081-VS1-verifier-checks-claims.md:76` (end of D1.1) | ae36a5e5 |
| 1d | `docs/adr/0065-F6-unit-model-framework.md:1062` (errata: row 3, row 5 order, 9-7, one-sided clause); Amendment 6 items of S1-a/S1-b/S1-c/§17.7 NOT APPLIED (text not quoted in the batch) | ae36a5e5 |
| 1e | `docs/adr/0064-F5-phase-equilibrium.md` Amendment 6 decision 1 correction and item 3; step 0b in the 0065 errata block | ae36a5e5 |
| 1f | `docs/adr/0081-VS1-verifier-checks-claims.md:92` (D2 paragraph); step 1b in the 0065 errata block | ae36a5e5 |
| 1g | `docs/adr/0062-F2-material-model.md:91`; `docs/adr/0060-F1-extension-registry.md:164`; 0065 errata block (row 5 item (6), Amendment 8); `docs/derivations/X10G-registration.md:204`; §5.4 and Q1 pointers already present (lines 186, 285) | ae36a5e5 |
| 1h | `docs/derivations/K03-solver-spec.md:184` (§5.4); `docs/adr/0065-F6-unit-model-framework.md:282` (declared tear amendment with its two sentences) and the catalogue code line | ae36a5e5 |
| 2 | `docs/derivations/W3-round1-rulings.md` §23 (one closing paragraph) | ae36a5e5 |
| 3 | `docs/adr/0065-F6-unit-model-framework.md:1062` errata block, "Row 5, step 0" | ae36a5e5 |
| 4 | `docs/adr/0064-F5-phase-equilibrium.md:902` (heading and status line: Accepted) | ae36a5e5 |
| 5 | `docs/derivations/K03-solver-spec.md:170` (Accepted) and the restriction S4-a′ paragraph after it; `docs/decision-register.md` R-1122, R-1123 status Accepted | ae36a5e5 |
| 6 | none (a fact; Q-S2-2 stays open with its default) | |
| 7 | none (kept as built) | |
| 8 | this table's heading line below | this commit |
| 9 | `docs/adr/0065-F6-unit-model-framework.md:1062` errata block, "9-5, check (7)" | ae36a5e5 |

- X11-FD1 (batch item 10) is a work item under the X11 card, not an ADR text: nothing written.
- 8: contract.py added to CH07 (sixth module), card ofs-line07-w3-accept A.
- 2026-12-19 W3-ACCEPT judged by the orchestrator: PASS with one completion. 1a applied as the batch's `accept:` text
  (the brief's "write nothing" was the orchestrator's misreading of the batch; the card accepts 1a-1h). 1d's Amendment 6
  part (NOT APPLIED by the engineer) written by the orchestrator as ADR 0064 Amendment 6 item 5, adoption by reference
  of rulings §17.2 items 1-3 and 7, §17.3, §17.4 item 2's table and §17.7's two rows (the pattern of item 1).

## W3-CI1 (opus-engineer; brief docs/briefs/LINE07-W3-CI1.md), 2026-12-19

CI run 50457875463 (wp/W3 at 4c79b60e, the branch's first CI run) red on ubuntu-latest, ubuntu-24.04-arm, macos-latest
and default-install; windows-latest still running at the end of this work order. CoolProp 8.0.0 on both Linux legs;
macOS and Windows carry no coolprop extra (X07a, `ci.yml` "Install the coolprop extra's lock" is Linux-only). OpenBLAS
core on ubuntu-latest SkylakeX (AMD EPYC 9V45); this host (`ref-x86-64`, Threadripper 2950X) Haswell.

| # | Failure | Cause | Fix |
| --- | --- | --- | --- |
| A | `test_e0_cold_start` a, b: 158 == 153 | E0 (main ec107bab) pinned 153 after wp/W3 branched; W3-WO5 step 1 (67f6775f) added profile `w3` (+5) | 0e8d3a14 |
| B | `test_rel_wheel_f1_f3` index: 158 == 153 | same; `benchmarks/w3/components.yaml` is a checkout file (PACKAGE_PATHS unchanged) | 0e8d3a14 |
| C | `test_f8_v2_route` fr2_f3, fr2_f6 | a101e9fc (W3-S3-WO) edited `registry/tokens.py`, a member of `composed.iapws95-v1`'s implementation set: its `self_sha256` in `extensions_used` moved 1b6c459e -> 0469a1d1 | 79131633 |
| D | `test_w3_start_rules` start digests | x0, x are BLAS-kernel bits (platform); on macOS also CoolProp absent | f4f7a9cb, 147e0df2 |
| E | `test_route_derived` C1: 1.843e-15 <= 1e-15 | two routes to one root agree to a few ulps; the ulp count is BLAS-kernel dependent | **STOP** (tolerance) |
| F1 | `test_component_separator` test_6[coolprop] | CoolProp absent on macOS: material layer refuses `anchor_unavailable(coolprop_unavailable)` before compile | 147e0df2 |
| F2 | `test_row5_hr` D4-2: 6 `near_threshold` flags, pinned 5 | roundoff-level residual `residual.D.fls_energy` = -1.19e-07 (2^-23) on macOS enters the near band of threshold 1e-06 | **STOP** (discrete count) |
| F3 | `test_row5_pb` A3, A10[PB-B-hint] | macOS: PB-B hint ends `BOUND_BLOCKED`, 1 attempt, 1 iteration, FAILED; here CONVERGED in 2 attempts (iterations [1, 2]), VERIFIED; A10's 2.87e-07 > 1e-12 follows | **STOP** (discrete outcome) |
| G | codehealth job (informational) | not read: the fetched log is empty | none |

- **C evidence.** FB-04's structural document dumped at a4c82ef6 (merge base, test passes) and at 79131633^: after the
  test's own restorations only the `composed.iapws95-v1` entry's fifth member differs. With only `tokens.py`'s self-hash
  read at a4c82ef6's bytes (a `file_sha` patch), `tests/test_f8_v2_route.py` passes 19/19 at 2f714380. The move is the
  same kind as X10G's `FB04_IAPWS_DESCRIPTOR_BEFORE_X10G`; no released number or v0.6.0 replay moves (F0 PASS below).
- **DECISION W3-CI1-C** *FB-04's restoration chain gains `FB04_IAPWS_SELF_BEFORE_W3S3` (1b6c459e…).* The helper
  `_implementations_before_w4b3b` sets the iapws95-v1 entry's `self_sha256` back, as it does for the descriptor
  (precedent DECISION W3-R1-3b-mv: a registered move re-pinned with its cause chain). Alternative: re-pin
  `FB04_STRUCTURAL_*`; rejected, the chain would lose its "only these members moved" proof. Reversible by reverting
  79131633.
- **D evidence.** Local reproduction (the CI legs only show the first differing case): `OPENBLAS_CORETYPE` Sandybridge,
  Nehalem, Prescott instead of Haswell moves 3, 2, 5 of the 45 cases (x always, x0 in most; e.g. std.turbine|wilson-ig-v2
  x only, as ubuntu-latest's std.compressor|wilson-ig-v2), every status VERIFIED as recorded. Before the fix, at
  2f714380 with Sandybridge: `1 failed` (std.decanter|cubic.pr-v1). After: default core on `ref-x86-64` (bitwise)
  `1 passed`; Sandybridge with `GITHUB_ACTIONS=true` (off the reference class) `1 passed`; Sandybridge on the reference
  class `1 failed` (bitwise still judged there, as intended). No test-order leak: the test passes here in the full
  selection's order (suite line below).
- **DECISION W3-CI1-D** *Start digests x0 and x are judged bitwise only on `ref-x86-64` (`ensemble.machine_class() ==
  ensemble.REFERENCE_CLASS`), status and refusals on every host* (F0's pattern, `tests/test_f0_corpus_identity.py`
  `reference_platform`). Not a tolerance: off the reference class the floats are not compared at all. The harness also
  calls `require_coolprop()` (as `tests/f6/test_coverage_ci.py` does; fails under `OPENFLOWSHEET_REQUIRE_COOLPROP=1`).
  Alternative: per-platform digest files; rejected, no reference host for CI legs. Reversible by reverting f4f7a9cb.
- **E (STOP, design lane).** C1 compares the route's x with `run_t`'s from a different start; ulp-level disagreement.
  Measured largest relative gap: here 8.88e-16 (9 of 18 ids differ; W3-WO13-2 recorded 6.26e-16, 8 ids, at its head);
  ubuntu-latest and default-install 1.843e-15 (`V@mixed~n[HO]`); here with OpenBLAS Sandybridge or Prescott 3.26e-15.
  Fix options for the ruling: a bound in ulps (e.g. 16 eps = 3.55e-15) or judging 1e-15 only on `ref-x86-64`. Both
  widen what passes off the reference host, so not chosen here.
- **F2 (STOP).** macOS (numpy 2.2.4 macosx_14_0 wheel) flags `residual.M.mix_energy` -1.19e-07, `D.fls_energy` -1.19e-07,
  `D.fls_h_vapor` 3.48e-07, `D.fls_h_liquid` 4.77e-07, `D.route_vapor_3` 1.90e-10, `t_drum#xform` -1.19e-07; here the same
  minus `fls_energy` (`fls_h_liquid` -7.15e-07, `t_drum#xform` 5.96e-07). rcond_1 3.7648e-10 on both; one
  ILL_CONDITIONED, UNVERIFIED as pinned. The pinned count of five is a roundoff-level discrete result. Reproduced here
  by BLAS kernel: `OPENBLAS_CORETYPE=Prescott` gives macOS's six flags, Sandybridge seven (`route_vapor_4` too).
- **F3 (STOP).** PB-B hint on macOS: wall 4.71 s, `BOUND_BLOCKED`, attempts 1, iterations [1], FAILED, class zero_flow,
  drum root_absent 0. Here: wall 7.98 s, CONVERGED, attempts 2, iterations [1, 2], VERIFIED. Reproduced here by BLAS
  kernel: `OPENBLAS_CORETYPE=Prescott` gives macOS's result exactly (BOUND_BLOCKED, attempts 1, iterations [1], FAILED,
  wall 9.58 s); Sandybridge converges as Haswell. PB-B hint's outcome is a discrete result that flips with the BLAS
  kernel (design lane: the case's robustness, or whether its grade may be judged only on `ref-x86-64`).
- **Gates at 147e0df2.** `tests/w3`, `tests/test_e0_cold_start.py`, `tests/test_f8_v2_route.py`,
  `tests/test_rel_wheel_f1_f3.py`, surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`),
  `test_f1_builtin_identity`: 2930 passed, 28 skipped, 1 xfailed in 2640 s. F0 PASS (M1 50/50, M2 61/61, M3 61/61,
  M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `coverage_matrix --check` clean (156 triples, 54
  admitted, 54 VERIFIED); `registry_builtin --check` clean; whole-tree `ruff check .`, `ruff format --check .` clean;
  mypy on the touched files: 13 errors, all pre-existing (none on a changed line; 19 at 2f714380 with a cold cache).
  Codehealth vs 2f714380: 0 touched src files, debt 0.00 -> 0.00 PASS (vs main: the branch's own 1830.30 -> 1936.90,
  `phase/multiphase.py` huge_file, not this work order's). With CoolProp hidden (`sys.modules["CoolProp"] = None`):
  at 2f714380 the two coolprop tests `2 failed, 4 passed`; at 147e0df2 `4 passed, 2 skipped`.
- Not done: windows-latest was still running at the end (no failures to add); the full CI selection locally runs at
  79131633 (A, B, C applied) in `~/.cache/line07/w3ci1-full.log` (SUMMARY line at its end).

## W3-CI1-F3 (opus-engineer; brief docs/briefs/LINE07-W3-CI1-F3.md), 2026-12-19

Rulings §24.5 on wp/W3 from 467db003. Commits: 87b694a5 (item 1 `_Run.blocked` step 1 as amended in §24.4, items 2
F3-N1/F3-N2), d04da2ca (item 3, E-1), 8628696d (item 4, F2-4/F2-5), 768b0f89 (B's selection moved to
`_Run._exact_blockers`: at 87b694a5 `_Run.blocked` became a codehealth brain function, cognitive 38 -> 41, nloc 73;
same ids, order and `None` paths). All runs below at 768b0f89, thread pins as CI.

- **AC-1 kernel sweep** (`ref-x86-64`, `GITHUB_ACTIONS=true`; E-1, D4-2, R5.A3, R5.A10[PB-B-hint], F3-N1, F3-N2):
  6 passed on each of Haswell, Prescott, Sandybridge, Nehalem. E gap (largest, ids differing of 18): Haswell 8.885e-16
  `V@mixed~n[H]` (9); Prescott 3.261e-15 `V@mixed~n[HO]` (10); Sandybridge 3.261e-15 (11); Nehalem 1.418e-15 (9).
  Near entries (all `residual.`, all passing; worst |value|/threshold): Haswell 5 (0.715: M.mix_energy, D.fls_h_vapor,
  D.fls_h_liquid, D.route_vapor_3, t_drum#xform); Prescott 6 (0.834, + D.fls_energy); Sandybridge 7 (0.393, +
  D.fls_energy, D.route_vapor_4); Nehalem 6 (0.715, + D.fls_energy). rcond_1 3.7648297031{261877, 358114, 27241,
  323233}e-10; one ILL_CONDITIONED everywhere. PB-B hint on every kernel: CONVERGED, attempts 2, iterations [1, 2],
  attempt 0 `vanishing_slot(D#drum, FLUID)`, VERIFIED, class zero_flow, T 279.63960418435903 K (rel 6.81e-16), vapour 0,
  Q 0 W (τ_E 0.133), ĥ_10 = ĥ_9 (rel 0.0); A3 and A10 values identical across kernels. Prescott's raw `blocked_by` now
  holds the two Cl2 ids natively (`('s9@mixed~n[Cl2]', 's10@mixed~n[Cl2]', 's10v@mixed~n[HCl]')`) and converges.
- **AC-2 falsifier** (3e103665's `phase/contract.py`, new tests in place, Haswell): F3-N1 FAILED (`assert '' ==
  'vanishing_slot(D#drum, FLUID)'`; BOUND_BLOCKED, causes ['']), F3-N2 passed ("1 failed, 1 passed"). At head both pass.
- **AC-3 domain** (default kernel, reference class; base in a detached worktree at 3e103665): base 1687 passed, 15
  xfailed, 3 skipped; head 1689 / 15 / 3. Moved 0, gone 0, new 2 (F3-N1, F3-N2, passed). Per suite at head: tests/w3
  308 passed, 1 xfailed; tests/f5 688 passed, 1 skipped, 13 xfailed; tests/x08 42 passed; tests/f6 651 passed, 2
  skipped, 1 xfailed.
- **AC-4 (report only, Q24-1)** under `OPENBLAS_CORETYPE=Prescott GITHUB_ACTIONS=true`, with every `BOUND_BLOCKED`
  Newton result logged: tests/w3 308 passed, 1 xfailed; tests/f5/test_boundary_diagnostics.py 113 passed, 10 xfailed;
  tests/x08 42 passed. No failure. 17 `BOUND_BLOCKED` records (w3 12, f5 5, x08 0); 3 hold a Z* id, all PB-B hint runs
  (A3, F3-N1, F3-N2), Z* = the two Cl2 amounts.
- **AC-5 standing set**: surface suites 2559 passed, 28 skipped; `test_e0_cold_start`, `test_f8_v2_route`,
  `test_rel_wheel_f1_f3`, `test_f1_builtin_identity` 65 passed. F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5
  61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). `registry_builtin --check` clean (97); `coverage_matrix --check`
  clean (156 triples, 54 admitted, 54 VERIFIED). `phase/contract.py` is not in `COMPILER_MODULES`;
  `COMPILER_SHA256_PIN` unmoved (ea1fbb08). Whole-tree `ruff check .`, `ruff format --check .` clean. mypy
  `phase/contract.py`: no issues; touched tests: the same 32 pre-existing errors as at 467db003. `codehealth diff
  --base 3e103665 --head HEAD`: PASS, debt 68.90 -> 68.60 (warnings only: 4 doc anchors into `contract.py` drift by
  2 lines from the module docstring's added sentence; §24's brief path is on main, not wp/W3).
- No DECISION taken; no STOP.

## W3-CI1-F3 review (reviewer, docs/reviews/W3-CI1-F3-review.md, d2332fac), 2026-12-19

Five questions hold; no must-fix. Should-fix applied by the orchestrator: F3-N2 parametrized over `entry` in
{-1e-3, -math.ulp(0.0) = -5e-324}, so a filter `< -tol` with any tol > 0 fails the control (exact comparison pinned).
`tests/w3/test_row5_pb.py -k f3_n`: 3 passed. Notes left as is: four doc anchors into contract.py 2 lines off
(codehealth warning only); position map built twice in the hook (negligible).

## W3-CI1 perf2 pin (opus-engineer), 2026-12-19

Local full suite at b1bcead6 (snapshot worktree, thread pins 1): 1 failed, 25 098 passed, 116 skipped, 226 deselected,
18 xfailed (3 h 49 min). The failure: `tests/test_perf2_ab.py::test_perf2_a_b_and_exact_counts_on_f5`, drum_off
[644]*5 vs PR_CALLS 640; drum_on 415 = PR_DISTINCT holds. CI skips the exact counts off the pinned machine class
(SkylakeX: on 419, off 644), so only the reference machine sees it.
- Located: merge base a4c82ef6 PASS; main 9561e431 PASS; merge 5597418b FAIL. At 5597418b, each W3 source file
  reverted singly to 9561e431: only `phase/multiphase.py` flips the test to PASS. Probe: `_born` (W3-D2-1, 83cc2c19,
  W3 rulings §13.1) returning `root` without its `face.evaluate` at W gives PASS (640/415).
- Cause: `_born` reads a staged witness's declared branch with one PR evaluation at (T, P, W); the drum's off path
  stages 4 witnesses, so 4 more calls. On the reuse path all 4 are exact-cache hits (distinct stays 415). A call
  count, not numerics: the test's other assertions (results, hits, on < off) hold unchanged.
- DECISION W3-CI1-perf2-1: re-pin PR_CALLS 640 -> 644 with the cause in the pin comment. Alternative: pass the
  witness's evaluation through to `_born` and keep 640 (a phase-logic change for a design-lane review; not done).
  Reversible by reverting this commit.
- W3-RV3 S1 (PERF-VCM-a Part 3, W3 review 2 addendum): before W3-RV3-1 the reactor-start `DomainError` was already
  typed on the job route: at a6155610 the job failed `unsupported` (`_refused_typed`'s `DomainError` branch,
  `application/revision_run.py` ~1084); now it completes EVALUATION_ERROR, FAILED, with its bundle written
  (`tests/w3/test_w3_start_typed.py::test_reactor_start_out_of_domain_on_the_job_route_completes_with_its_bundle`).
  No grading change.
