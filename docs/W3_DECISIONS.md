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
