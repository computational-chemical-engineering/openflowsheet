# F4 build decisions (ADR 0063; append-only)

## F4-WO1 (vocabulary `vocab-v1`, legacy adapters, the `vocab` validator)

- **DECISION F4-WO1-1** (D1 is silent on the following fields; no byte depends on them): `Psat` and
  `Tsat` have `index: none` (legacy names carry no component); `phase_specific` is false for `Psat`,
  `Tsat`, `h_ig`, `s_ig` and true for the rest; `derivatives` (max order) are T1 P1 n1 for `h s g v Z cp
  lnphi`, T1 for `Psat`, P1 for `Tsat`, T1 n1 for `h_ig`, T1 P1 n1 for `s_ig`; kinds of the items outside
  D1's table: `Z`, `lnphi` dimensionless, `Psat` pressure, `Tsat` temperature (same on every basis); `g`
  takes `h`'s kinds (the table's row). Alternative: other orders or indices. Reversible by: editing
  `methods/vocabulary.py` (nothing reads these fields yet).
- **DECISION F4-WO1-2:** the `vocab` token name of `lnphi[c]` is `lnphi` (the token grammar has no
  brackets); `vocab:lnphi_NH3` is `capability_unknown`.
- The three kinds D1 adds to ADR 0062 D1's table (`segment_molar_heat_capacity`, `segment_molar_volume`,
  `specific_heat_capacity`) were already in `units/__init__.py` and ADR 0062's table (F2); nothing to add.
- Two F1 tests that used `vocab:h` as the unknown example now use `vocab:lnK` (not a `vocab-v1` item).
