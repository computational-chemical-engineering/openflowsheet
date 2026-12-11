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
