# X08 decisions index

Purpose: an index of the X08 work orders on `wp/X08`: for each order, the judged DECISION in
`docs/LINE07_DECISIONS.md` (on `main`; the line is where the entry stood at `main` 4b79d6b1, found by its
date and id), the `wp/X08` commit that closes it, and where its build DECISIONs live. Data only: it makes no
ruling. Append-only from now on: a new order or a corrected row is a new line at the end, never an edit.
Registration: `docs/derivations/X08-decanter-registration.md` (X08.A1 to A26; section 12 is the work-order table).
Evidence: `evidence/X08/829d1741af12396371bf05d6f8dcb897f7b9d1c7/manifest.json`.

F4 = `docs/F4_DECISIONS.md`, F5 = `docs/F5_DECISIONS.md`, F6 = `docs/F6_DECISIONS.md` (sections by heading).
A commit written `a..b` is the order's range; "-" means no commit or no section.

| Order | Judged DECISION (LINE07_DECISIONS) | wp/X08 commit | Build DECISIONs |
| --- | --- | --- | --- |
| Registration (specifier) | 2026-12-04 W2.1 X08 registration PASS (L1207) | c15a5a25 | the registration; DECISION X08-WO1 absorbed (below) |
| X08-WO1 (section 12 row 1) | absorbed: records into F4-WO5, MG and SL test methods into F5-W1 (L1207) | - | F4 "F4-WO5"; F5 "F5-W1" |
| F4-WO5 (row 2) | 2026-12-04 F4-WO5 PASS (L1226) | 7fc2e877..3f2d9f8a | F4 "F4-WO5" |
| F4-WO5b | 2026-12-04 F5-W1 PASS, F4-WO5b PASS (L1239) | 64072373 (merged 047bcf78) | F4 "F4-WO5b" |
| F4-WO5c | 2026-12-04 F4-WO5c PASS (L1272) | 196cf280..8c58d887 | F4 "F4-WO5c" |
| F5-W1 (row 3) | 2026-12-04 F5-W1 PASS (L1239, L1241) | 16ef739c..49efa2ca (merged 047bcf78) | F5 "F5-W1" |
| F5-W2a (row 4) | 2026-12-04 F5-W2a partial (L1285) | 48a051a4..e8d3360d | F5 "F5-W2a" |
| F5-W2a2 | 2026-12-04 F5-W2a2 judged PASS (L1315) | 721b5e0e..06ba07ce | F5 "F5-W2a2" |
| F5 restart ruling | 2026-12-04 F5 restart ruling received (L1326) | 9bd65d5c | F5 "F5-W2a3 ruling (restart)" |
| F5-W2a3 | 2026-12-05 F5-W2a3 judged PASS (L1337) | 17e027ae..aa86aa48 | F5 "F5-W2a3" |
| F5-W2a4 | 2026-12-05 F5-W2a4 judged PASS (L1356) | f4671b4c..f247c45d | F5 "F5-W2a4" |
| F5-W2a5 | 2026-12-05 F5-W2a5 judged PASS (L1373) | fb4d563e..de5a01f4 | F5 "F5-W2a5" |
| F5-W2b | 2026-12-05 F5-W2b judged PASS (L1389) | ca2408bd | F5 "F5-W2b" |
| F5-W2c | 2026-12-05 F5-W2c judged PASS (L1416) | 7e5b4f8c | F5 "F5-W2c" |
| F5-W2c2 | 2026-12-05 F5-W2c2 judged PASS (L1449) | 5bdfa971 | F5 "F5-W2c2" |
| F5-W2d | 2026-12-05 F5-W2d judged PASS (L1477) | 28e02927 | F5 "F5-W2d" |
| F5-W2d2 | 2026-12-05 F5-W2d2 judged PASS (L1504) | 3a3af463 | F5 "F5-W2d2" |
| F5-W4a (row 5) | 2026-12-05 F5-W4a judged PASS (L1531) | fe5006be | F5 "F5-W4a" |
| F5-W4b | 2026-12-05 F5-W4b judged PASS (L1578) | 504df764 | F5 "F5-W4b" |
| F6-W4b1 (row 6) | 2026-12-05 F6-W4b1 judged PASS (L1601) | 504df764..e9c1395f | F6 "F6-W4b1" |
| F6-W4b2 | 2026-12-05 F6-W4b2 judged PASS on probes (L1629) | e9c1395f..7552dc52 | F6 "F6-W4b2" |
| F6-W4b2b | 2026-12-05 F6-W4b2b judged, C2 open (L1654) | 7552dc52..1383c9ca | F6 "F6-W4b2b" |
| F6-W4b2c | 2026-12-05 F6-W4b2c judged PASS (L1671) | 1383c9ca..75bf3ef8 | F6 "F6-W4b2c" |
| F6-W4b3a | 2026-12-05 F6-W4b3a judged PASS (L1693) | 75bf3ef8..18ef493d | F6 "F6-W4b3a" |
| F6-W4b3b | 2026-12-05 F6-W4b3b judged MISS, ruling requested (L1715); ruling received (L1732) | 18ef493d..ef16d364 | F6 "F6-W4b3b" and "F6-W4b3b ruling (reactivation at restart openings)" |
| F6-W4b3c | 2026-12-05 F6-W4b3c judged (L1746) | ef16d364..5a990e1d | F6 "F6-W4b3c" and "F6-W4b3c close-out" |
| F6-W4b3d | 2026-12-05 F6-W4b3d judged (L1773) | 5a990e1d..ca59de2b | F6 "F6-W4b3d" |
| F6-W5b1 (row 7) | 2026-12-06 F6-W5b1 judged (L1808) | ca59de2b..9524c7b4 | F6 "F6-W5b1" |
| F6-W5b1b | 2026-12-06 F6-W5b1b judged PASS (L1828) | 9524c7b4..a5d7770e | F6 "F6-W5b1b" |
| F6-W5b1c | 2026-12-06 F6-W5b1c judged (L1840) | a5d7770e..e37ffc18 | F6 "F6-W5b1c" |
| F6-W5b2 | 2026-12-06 F6-W5b2 judged (L1866) | e37ffc18..8caaf801 | F6 "F6-W5b2" |
| F6-W5b2b | 2026-12-06 F6-W5b2b judged (L1898) | 8caaf801..772b0de5 | F6 "F6-W5b2b" |
| F6-CERT1 | 2026-12-06 F6-CERT1 judged (L1916); ruling LINE07-F6-cert (L1885) | 772b0de5..ac80496e | F6 "F6-CERT1" |
| F6-W5b3 | 2026-12-06 F6-W5b3 judged PASS (L1939) | ac80496e..2588d76a | F6 "F6-W5b3" |
| F6-W5b4a | 2026-12-06 F6-W5b4a judged (L1971) | 2588d76a..4bbfca63 | F6 "F6-W5b4a" |
| F6-W5b4a2 | 2026-12-06 F6-W5b4a2 judged PASS (L1983) | 4bbfca63..b7635ae6 | F6 "F6-W5b4a2" |
| F6-W5b4b (CERT-2) | 2026-12-06 F6-W5b4b judged PASS (L2004) | b7635ae6..e961d4d1 | F6 "F6-W5b4b" |
| F6-W5b5 | 2026-12-06 F6-W5b5 judged (L2027); DECISION LINE07-W5b5-Q2 (L2035) | e961d4d1..6dde4d56 | F6 "F6-W5b5", "F6-W5b5 Q2 adopted" |
| F6-W5b6a | 2026-12-06 F6-W5b6a judged (L2052) | 6dde4d56..a69c7e99 | F6 "F6-W5b6a" |
| F6-W5b6b | 2026-12-06 F6-W5b6b judged (L2074) | a69c7e99..77c724e8 | F6 "F6-W5b6b" |
| F6-W5b6c | 2026-12-07 F6-W5b6c judged PASS (L2116) | 77c724e8..148aef39 | F6 "F6-W5b6c" |
| X08 design batch | 2026-12-07 X08 design batch ruled; DECISION LINE07-X08-adopt (L2090, L2094) | - | ruling note `docs/derivations/F6-X08-batch-rulings.md` (on main; rounds 2 to 5: `F6-X08-round2..5-rulings.md`); F6 per order below |
| X08-R3 | 2026-12-07 X08-R3 judged (L2126); DECISION LINE07-X08-R3-S8 (L2136) | 148aef39..650e8ed5 | F6 "X08-R3" |
| X08-R1 | 2026-12-07 X08-R1 judged (L2165); DECISION LINE07-X08-R1-Q1 (L2152) | 650e8ed5..c707c87b | F6 "X08-R1" |
| X08-R9 | 2026-12-07 X08-R9 judged PASS (L2173) | c707c87b..3037e132 | F6 "X08-R9" |
| X08-R2 | 2026-12-07 X08-R2 judged PASS (L2191) | 3037e132..aae728dd | F6 "X08-R2" |
| X08-R4 | 2026-12-07 X08-R4 judged PASS (L2195); DECISION LINE07-X08-R4-park (L2196) | aae728dd..9b3fcd88 | F6 "X08-R4" |
| X08-R5 | 2026-12-07 X08-R5 judged PASS (L2199); DECISION LINE07-X08-R5-S1 (L2200) | 9b3fcd88..528ec6bb | F6 "X08-R5" |
| X08-R8 | 2026-12-07 X08-R8 judged PASS (L2201) | 528ec6bb..015276cd | F6 "X08-R8" |
| X08-R7 | 2026-12-07 X08-R7 judged PASS as C3b (L2203) | 015276cd..ce13b94b | F6 "X08-R7" |
| X08-R6 | 2026-12-07 X08-R6 judged PASS, no-LIQUID branch (L2206) | ce13b94b..4b2a4b50 | F6 "X08-R6" |
| X08-R13 | 2026-12-07 X08-R13 judged PASS, measurement only (L2212) | - (no commits; `~/.cache/line07/x08-r13-scratch/result.md`) | F6 "X08-R13" |
| X08-R10 | 2026-12-08 X08-R10 judged PASS (L2216) | 4b2a4b50..674961b9 | F6 "X08-R10" |
| X08-R12 | DECISION LINE07-X08-R12-judged (L2217) | 674961b9..a4593e89 | F6 "X08-R12" |
| X08-R11 (split) | DECISION LINE07-X08-R11-split (L2218) | - | split into R11a, R11b |
| X08-R11a | DECISION LINE07-X08-R11a-judged (L2219) | a4593e89..5ef1fc19 | F6 "X08-R11a" |
| X08-R11b | DECISION LINE07-X08-R11b-judged (L2230); design round 3 adopted (L2225) | 6b3683f9..8a1da71e | F6 "X08-R11b" |
| X08-WO2 (row 8) | DECISION LINE07-X08-WO2-judged (L2221); LINE07-X08-WO2-F1 (L2222) | 5ef1fc19..876a0877 | F6 "X08-WO2" |
| X08-WO2-D (diagnosis) | 2026-12-08 X08-WO2-D judged (L2224) | - (no commits; `docs/design/X08-WO2-F2-diagnosis.md`) | the note |
| X08-WO2b | DECISION LINE07-X08-WO2b-judged (L2226) | 876a0877..f3de015f | F6 "X08-WO2b" |
| X08-WO2c | DECISION LINE07-X08-WO2c-judged (L2228) | f3de015f..6b3683f9 | F6 "X08-WO2c" |
| X08-WO2c2 | DECISION LINE07-X08-WO2c2-judged (L2231); design round 4 adopted (L2229) | 8a1da71e..43c557bb | F6 "X08-WO2c2" |
| X08-WO2d | DECISION LINE07-X08-WO2d-judged (L2232) | 43c557bb..a952bdb5 | F6 "X08-WO2d" |
| X08-WO3 step 0 (STOP) | DECISION LINE07-X08-WO3-judged (L2233) | 6cf34660 | F6 "X08-WO3 (the decanter case on the public route; step 0 premise check: STOP)" |
| X08-WO3a | DECISION LINE07-X08-WO3a-judged (L2235); design round 5 adopted (L2234) | 929e6a84 | F6 "X08-WO3a" |
| X08-WO3a2 | DECISION LINE07-X08-WO3a2-judged (L2238); LINE07-X08-WO3a-ii (L2236) | a19903e2 | F6 "X08-WO3a2" |
| X08-WO3a3 | DECISION LINE07-X08-WO3a3-judged (L2239) | 8c33dcc0, 8227b2a8 | F6 "X08-WO3a3" |
| X08-WO3a3b (battery) | DECISION LINE07-X08-WO3a3b-judged (L2241); LINE07-X08-WO3a3-cat (L2240) | 18571326 | - |
| X08-WO3 (row 9, resumed) | DECISION LINE07-X08-WO3-judged (L2242) | 4fb98239..964e4e6b | F6 "X08-WO3 (resumed after X08-WO3a, a2, a3: the decanter case on the public route)" |
| X08-WO4 | DECISION LINE07-X08-WO4-judged (L2243); LINE07-X08-WO4-park (L2244) | 75908f5d | F6 "X08-WO4" |
| F5-WO2 (split) | DECISION LINE07-F5-WO2-split, -rows (L2245, L2246) | - | - |
| F5-WO2a (STOP) | DECISION LINE07-F5-WO2a-judged (L2248); LINE07-F5-WO2b-design (L2247) | 8ef29c1c | F5 "F5-WO2a" |
| F5-WO2a (re-run) | DECISION LINE07-F5-WO2a-judged2 (L2250); LINE07-F5-WO2b-adopt (L2249) | 652164de | F5 "F5-WO2a, second attempt" |
| F5-WO2b-1 | DECISION LINE07-F5-WO2b1-judged (L2251); -G2 (L2252) | 6ab05011 | F5 "F5-WO2b-1" |
| F5-WO2b-2 | DECISION LINE07-F5-WO2b2-judged (L2254); -R4 (L2253); -tm (L2255) | 577b7944 | F5 "F5-WO2b-2" |
| F5-WO2b-3a | DECISION LINE07-F5-WO2b3a-judged (L2257); -split (L2256) | 0482a069 | F5 "F5-WO2b-3a" |
| F5-WO2b-3b | DECISION LINE07-F5-WO2b3b-judged (L2258); -basis (L2259) | c8c15719 | F5 "F5-WO2b-3b" |
| F5-WO2b-4 | DECISION LINE07-F5-WO2b4-judged (L2262) | 78c6ebe7 | F5 "F5-WO2b-4" |
| F5-WO2b-4b | DECISION LINE07-F5-WO2b4b-judged (L2265); -F1, -F2 (L2263, L2264) | 6844eaa3 | F5 "F5-WO2b-4b" |
| F5-WO2b-5 | DECISION LINE07-F5-WO2b5-judged (L2266) | 829d1741 | F5 "F5-WO2b-5" |
| X08 close-out (row 10) | 2026-12-10 X08 close-out (L2267) | this order's commit | `evidence/X08/829d1741af12396371bf05d6f8dcb897f7b9d1c7/manifest.json` |
| X08-R (reviewer pass) | DECISION LINE07-X08-R-judged (L2270) | 39955c3f | `docs/reviews/X08-review.md` |
| X08-WO5 (review fix round: F-1, F-2, F-3, F-5..F-7) | DECISION LINE07-X08-WO5-judged (L2273) | ae18ec52 | F6 "X08-WO5" |
| X08-WO4-B (STOP after Part A) | DECISION LINE07-X08-WO4B-judged (L2274); LINE07-X08-WO4-Q4 (L2275) | 107e28ed | F6 "X08-WO4-B" |
| X08-WO4-C (Part B, Q4, F-B1..F-B3) | DECISION LINE07-X08-WO4C-judged (L2277) | 43fb642c | F6 "X08-WO4-C" |
| X08-WO6 (RR (C) pass test F-4; typed removed amount) | DECISION LINE07-X08-WO6-judged (L2280) | ff2b9b3a | F6 "X08-WO6" |
| X08 manifest refresh (M2) | 2026-12-11 X08 manifest refresh brief (L2282) | this order's commit | `evidence/X08/ff2b9b3af9175130dfc318880f57aea42b9a6960/manifest.json` |
| X08-DA (de-admit pr-c1 pump, flash, decanter; card ofs-line07-prc1-liquid-2, A) | brief `docs/briefs/LINE07-X08-DA.md` (on `main`) | base 1279f83a | X08 "X08-DA" (below) |
| X08 manifest refresh (M3) | brief `docs/briefs/LINE07-X08-M3.md` (on `main`) | this order's commit | `evidence/X08/95dcdb7d6499130dea4073e0f90ce507b98a1b68/manifest.json` |

## X08-DA (ADR 0065 D5 amendment, card ofs-line07-prc1-liquid-2), 2026-12-11 (base 1279f83a)

Step 0 (premise): `std.pump`, `std.flash`, `std.decanter` with `composed.pr-c1-v1` appear only in the coverage matrix
(`benchmarks/f6/coverage-matrix.json`, `tests/f6/test_coverage_ci.py`) and the descriptor lists of
`scripts/registry_builtin.py` and `tests/test_f1_legacy_builtins.py`; no project, example or benchmark solves one.
`benchmarks/x08/*` use `std.decanter` on other methods; `examples/`, `benchmarks/m02`, `benchmarks/opt` use legacy units.

- **DECISION X08-DA-1 (the mechanism).** The method declares the restriction in its v2 payload, `liquid_excludes:
  [H2, N2, Ar, CH4]` (`scripts/registry_builtin.py` `LIQUID_EXCLUDES`; a `property_method` v2 payload has no schema,
  `registry/descriptor.py` `PAYLOAD_DEFS`). The unit's need is its existing ADR 0065 D16 `coverage.feed: liquid`
  (exactly std.pump, std.flash, std.decanter of the 11 std units). `admit()` step 0a, after the bindable check and
  before D5 step 1, returns `liquid_components_excluded({unit, method})`; `admit_sides` inherits it. One descriptor
  hash moves: composed.pr-c1-v1 94f81cc5 -> b81e38ee; no unit descriptor moves. Rejected: a unit payload marker (the
  `ModelManifest` v2 schema is closed: a schema change plus 3 unit hashes); a `requires`-side token (D5 step 2 would
  refuse it on every method that does not provide it, so every other mat-v1 method would have to provide it: 4 more
  method hashes, and the code would be `capability_missing`, not a new one). The legacy `pr-c1-v1` carries nothing:
  it provides `conn:nTP-v1` and the std units require `conn:mat-v1`. For the reviewer: admission now reads the D16
  coverage block; the alternative is an explicit marker at the cost of a manifest-schema change. Reversible by
  reverting the mechanism commit (and regenerating the registry, the matrix).
- **DECISION X08-DA-2 (the code).** `liquid_components_excluded`, params `unit`, `method`, kind `not_supported`,
  catalogued in `refusals.yaml` as the brief names (the card's reason sentence is its summary; example std.pump on
  composed.pr-c1-v1); `docs-site/messages/refusals.md` regenerated. Alternative: `registry.yaml`, where the other
  admission codes (`capability_missing`, `capability_unknown`) live; moving it is one entry.
- **DECISION X08-DA-3 (E-F6-4 and the pins).** Both strict xfails of E-F6-4's case half go, since both would XPASS:
  `tests/f6/test_coverage_ci.py::test_coverage_matrix_check_on_the_builtin_registry` (now asserts no miss and no
  finding, `FINDINGS = ""`) and `tests/f6/test_coverage_cases.py::test_e_f6_4_every_admitted_case_is_verified`;
  `len(ADMITTED)` 53 -> 50. The battery's xfailed count is therefore 16 -> 14, not 15 as the brief expected.
- **Matrix.** `coverage_matrix.py --write` twice, byte-identical (`cmp` 0); `--check` exit 0: 132 triples, 50
  admitted, 50 VERIFIED, 82 refused. Exactly three rows differ from 1279f83a (pr-c1 x pump, flash, decanter, now
  refused `liquid_components_excluded`); compressor and turbine keep `capability_missing(vocab:s:1)`. The pr-c1
  `liquid` omission reason in `coverage-bases.yaml` now cites the refusal.
- **Battery** (`~/.cache/line07/x08-da.sh`, log `~/.cache/line07/x08-da.log`, at 53635949 plus the log commit): GATE
  registry=0 records=0 matrix=0 zeroflow=0 verified_rows=0 ruff=0 format=0 docpages=0 slice=0 (8/8) x08dec=0 (2/2)
  f0=0 (PASS); pytest 2 failed, 5884 passed, 47 skipped, 1 deselected, 14 xfailed. Failure 1,
  `test_t07_w5e_application_results.py::test_the_fixtures_are_what_real_responses_emit_today`: the catalogue digest
  pinned in two `message_entry` fixtures, re-pinned a50daf98 -> f613a051 (as X08-WO2d, WO3a3, WO4-C did); passes
  after. Failure 2, `test_t08_w2_support_envelope.py::test_a21_every_item_is_classified_once_and_resolves` (23
  `evidence/X08/ff2b9b3a.../manifest.json checks[i]: unmapped`): fails at base 1279f83a too (the M2 manifest),
  not this order's; left for the caller. registry_sha256 26ea37e9 -> 1f5d1fe6; compiler_sha256 a9e7a8a6 -> c90e4c92
  (`registry/capability.py` is in `COMPILER_MODULES`).
