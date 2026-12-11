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
- **W3-WO1-4 (OPEN, escalated)** The elemental check at 1e-6 relative fails for three records with the
  repository's atomic weights (H 1.00794, C 12.0107 from `test_l01_records`; Cl 35.453 from S07's chlorine):
  C2H4 2.14e-5, EDC 1.62e-6, HCl 1.10e-6 (Cl2 and VC exact). The molar masses are CoolProp's (EOS papers'
  own weights, rounded), not these weights'. The test is left at 1e-6 and fails; the three records say
  `elemental_verification: VERIFIED`. No tolerance was relaxed.
- **W3-WO1-5 (OPEN, escalated)** `tests/test_t08_w2_inventory.py::test_a32_*` (2 tests) fail: A32 admits a
  real (`synthetic: false`) record file only if it is in `VETTED_RECORD_FILES` or
  `PROVIDER_IDENTITY_RECORD_FILES` ("adding a file takes a design-lane amendment that names its vetting").
  `benchmarks/w3/components.yaml` is in neither: 5 problems `(i) ... not a vetted or provider-identity
  file`. Not touched: it is a design-lane vetting rule (which clause admits derived CoolProp records).
