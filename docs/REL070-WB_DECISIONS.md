# REL070-WB decisions log (append-only)

Brief `docs/briefs/REL070-WB.md`; specification `docs/briefs/REL070-line-0.7.md` D-5, D-6 and section 9 (W-3 to W-5).

## 2026-12-23 W-3, W-4, W-5

- **DECISION WB-1 (W-3): where `std.turbine`'s state points are read.** From the registered manifest that the route
  resolves (`default_registry().resolve("unit_model", id, version)`, id and version from the revision), not from
  `std/machines.py`. The expectation is exact: `{"in": "method", "isen": "method"}`. The revision is searched at every
  depth. The planted `phase_assertion` and `phase_capability` are controls inside the test, so the file keeps the
  counts that `L07-TURBINE` registers.
- **DECISION WB-2 (W-4): "audited" means a certificate with at least one audit row.** A registered case whose
  certificate comes back without a row is FAIL. Alternative: count certificates only. A run with `--case` has no lower
  bound, as before.
- **DECISION WB-3 (W-5): `--check` is refused with `--case`, `--write` or `--summary`** (argparse, exit 2): it judges
  a full live run and writes nothing.
- **DECISION WB-4 (W-5, EQ-4): every basis of the nine frozen cases must have a control,** besides `fails: true` on
  each control. Otherwise an empty `controls` would pass. Today: Wilson, IAPWS-95, CoolProp.
- **DECISION WB-5 (W-5, EQ-1): "the frozen ones"** are `f6gap_reference.json`'s `trial` cases. Each frozen
  `document_sha256` must equal the corpus's and the case file's own digest, as `--summary` compares them. The two share
  `_digests`; the text `--summary` prints is unchanged.
- **Not judged by `--check`:** step 2's own `control_fails` and `non_vacuous`, which D-5 does not name (EQ-4 reads
  `controls`). In the committed record they hold for all four step-2 cases.
