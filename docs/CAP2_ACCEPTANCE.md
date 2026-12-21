# CAP-PILOT-2 acceptance record (B1-B9; B10-B12 the orchestrator's)

Brief `docs/briefs/CAP-PILOT-2.md` (main checkout) §4-§5; rulings `docs/derivations/F6GAP-rulings.md` (G1 §2.7 as
amended by A4 §12 and A5 §13; G2 §3.4 as amended by A1); decisions `docs/F6GAP_DECISIONS.md`. Filled by engineer 10,
2026-12-21.

**Candidate SHA 088519610a85cfab4bde3591f21660427b921ec8** (wp/F6GAP, clean). Pinned base ba10a9ae. Runs:
`~/.cache/line07/f6gap-e10/cand.sh` through `.claude/skills/line07/run.sh` (job `f6gap-e10-candb`, 08:15Z to 09:35Z,
log `~/.cache/line07/f6gap-e10-candb.log`, outputs `~/.cache/line07/f6gap-e10/cand-b/`), thread pins 1, serial main
`.venv` for B1, B2, F0 and B3, `.venv-testmap -n 8` for the suites. A first candidate 31f1cadf failed B8 (2) on two
stale consumers of the named moves (DECISION F6GAP-11); 08851961 is 31f1cadf plus that one commit (no `src/`,
`scripts/` or `benchmarks/` byte differs), and every row below was re-run at 08851961. Exclusions: none.

| # | Command (at the candidate) | Observed | Verdict |
| --- | --- | --- | --- |
| B1 | `pytest -s -rxXs tests/f5/test_f6gap_gap1.py`; G1.11, G1.12 and A4.5/A4.6 in the suites (B8 (2)); `f6gap_reference.py --check` | 102 passed, 0 xfailed, skipped or xpassed (114 s); reference PASS (38 claims); table below | met |
| B2 | `pytest -s -rxXs tests/f5/test_f6gap_gap2.py tests/test_s11_wilson_v2.py`; G2.9 probe `~/.cache/line07/f6gap-e10/probe/g2_9.py` | 39 passed (7 s); G2.9 hard assertion: GP-M1 std VERIFIED, S1 and S2 `n[C2H5OH]` repr 0.0, hex 0x0.0p+0, sign +1; GP-M2 std VERIFIED (not refused `flash:PS:zero_amount`); table below | met |
| B3 | `f6_equivalence.py --write`; `f6_parity.py --write`, `--check`; `f6_equivalence.py --summary` | all rc 0; record sha256 65fedc99... (byte-equal to 5bab4d67's; tree clean after the write). (a) ids frozen 9 observed 9, missing, extra, duplicates, skipped all []; 9 `document_sha256` equal frozen = corpus = file (GP-C1 9c0c7514, GP-C2 12d71ee7, GP-C3 f277f3ac, GP-M1 22e7ec7b, GP-M2 646b1978, TH-C1 fb3ae2f2, TH-C2 3605a359, TH-R1 04cede07, TH-V1 87343607). (b) no `state_point_spec:beta/P` or `flash:PS:zero_amount` refusal: TH-C1, TH-C2 equivalent, GP-M1 equivalent, GP-M2 std VERIFIED. (c) GP-C1, GP-C2, GP-C3, TH-V1 equivalent. Count 7 of 9 (GP-C1, GP-C2, GP-C3, GP-M1, TH-C1, TH-C2, TH-V1) against the prediction 7, held. Denominators: corpus 87, compared 9, pending 78, skipped 0 | (a) met (b) met (c) met |
| B4 | the same run, step 2 | (a) 4 ids TH-C1, TH-C2, TH-R1, TH-V1; Wilson's 5 refused: GP-C1, GP-C2, GP-C3, GP-M1, GP-M2, each `anchor_unavailable(composed.wilson-ig-v2, CH3OH, ig, out_of_domain)`. (b) TH-C1, TH-C2 equivalent. (c) TH-V1 equivalent. Count 3 of 4 against 3, held | (a) met (b) met (c) met |
| B5 | the same run | GAP-3 TH-R1: step 1 not_equivalent REFUSED/VERIFIED `construct_unavailable(initializer:cycle, F6-WO5)`; step 2 REFUSED/REFUSED, the same refusal on both legs | met |
| B6 | the same run | GAP-4 GP-M2: step 1 std VERIFIED, legacy INITIALIZATION_FAILED `initializer_failed(M): isentropic_state_two_phase(M)`; `parity.json` `legacy_refused`; parity closes nothing (`f6_parity --check` PASS, 3 families, closed []) | met |
| B7a | `scripts/corpus_identity.py --check` | F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 | met |
| B8 | items (1)-(7) below | (1)-(6) clean; (7) existing manifests valid, F6GAP manifest not yet written | met for (1)-(6); (7) pending |
| B9 | `codehealth diff --base ba10a9ae --head 08851961` | DIFF FAIL, 8 touched files, debt 160.30 -> 179.90; shape functions 240 -> 253, cognitive 1381 -> 1469, params 656 -> 697, function nloc 4382 -> 4564. Every rise logged with its reason (DECISION F6GAP-B9) and read and accepted by the orchestrator (LINE07-F6GAP-B9); paydown (2) done (6b7b70a7: `phase_check.py` nloc 1024 -> 986, `large_file` cleared; MEASURED F6GAP-B9-2) | met (logged, read) |

## B8 items

| Item | Observed at 08851961 |
| --- | --- |
| (1) `~/.cache/line07/gensweep.sh` | 127 scripts, 37 nonzero. All 37 standing: the same 37 scripts run on main 25b46005 in the same environment (detached tree `~/.cache/line07/f6gap-e10/main-tree`, `cand/gensweep-main.tsv`) give the same rc and the same last line, three of them differing only in the tree's path (`c2_openidaes450_facts_v2.py`, `m03_ipopt_inventory.py`, `m06_w27_acquire.py`: archive or environment absent). The 37 are usage rows (no plain `--check`), absent archives or environments, `s05_crosscheck.py` (no `iapws` module), `s11_w27_s4.py`, `t07_reference.py` (72 of 73, the same on main). Zero rows include `coverage_matrix` (156 triples, 56 VERIFIED), `registry_builtin` (97 descriptors), `f6_parity`, `f6gap_reference`, `x10g_reference` (after F6GAP-11), F0 |
| (2) moved pins and consumers | `.venv-testmap -n 8`: tests/f6, tests/f5, tests/w3, test_evidence_manifests, test_f1_builtin_identity, test_perf2_reconstruct, test_perf3_verifier_bookkeeping, test_s11_wilson_v2, test_m07a_harvest, test_m07a_surface_chain, tests/test_t07_*, tests/test_t08_w2_*: 5202 passed, 57 skipped, 15 xfailed (standing findings), 0 failed (1054 s); `test_t07_w2d_noncanonical.py` serial (its parameter ids are not stable across xdist workers): 95 passed; tests/x08, tests/x09: 160 passed. Pins: `COMPILER_SHA256_PIN` and registry (test_f1_builtin_identity, `registry_builtin --check`), the 13-row F0 re-pin (F0 PASS), W5c binding pins and PERF-2 (test_perf2_reconstruct), matrix (coverage_matrix, SC20 after F6GAP-10), x10g reference and capability fixtures (F6GAP-11) |
| (3) whole-tree lint | `ruff check .` All checks passed; `ruff format --check .` 1729 files already formatted |
| (4) mypy | Success: no issues found in 534 source files |
| (5) merge with main | not merged into the branch (engineer rule). `git merge-tree --write-tree 31f1cadf main` (main 25b46005) clean; main moved since the merge base in 11 `docs/` files only, so the merged tree's non-docs bytes equal the candidate's and the suites of (2) stand for it. CH07 (77fbdfcf) is not yet in main: the merge after CH07 and the suites there are the orchestrator's (brief §3) |
| (6) POSIX paths | the 10 non-`.py` generated files the branch changes since ba10a9ae (F0 corpus and m6 identity, coverage limitations and matrix, equivalence and parity, the f0-repin diff, registry methods and tables, builtin pin): 0 backslashes each. The 21 tracked JSON files that hold a backslash are older, untouched by the branch (JSON escapes and schema patterns) |
| (7) manifest schema | `tests/test_evidence_manifests.py` passes over every existing manifest; `evidence/F6GAP/<commit>/manifest.json` is written after the build judgment (brief §7 item 5): pending |

## B1: GAP-1 (G1.1-12, A4.1-A4.6, A5.1-A5.3)

Node ids are `tests/f5/test_f6gap_gap1.py::<test>` unless stated; counts are collected parameters, all passed.

| Assertion | Test (ids) | Numbers quoted |
| --- | --- | --- |
| G1.1 | `test_g1_1_beta_p_registers_on_the_delegating_pure_fluids` (2), `test_g1_1_a_mixture_method_keeps_the_registration_refusal` (2) | discrete |
| G1.2 | `test_g1_2_t_is_the_methods_own_tsat_and_its_row_is_tau` (10) | asserted bitwise Tsat, 1e-12 rel |
| G1.3 | `test_g1_3_g1_5_the_saturated_pair_its_lever_and_rows` (4), `test_g1_3_the_empty_edge_slot_is_positive_zero` (2) | bitwise |
| G1.4 | `test_g1_4_values_at_w450` (3) | asserted 1e-12 rel |
| G1.5 (A4.1) | `test_g1_5_an_intensive_outputs_n_and_beta_columns_are_positive_zero` (1), with G1.3's | bitwise +0.0 |
| G1.6 | `test_g1_6_the_edge_column_is_the_latent` (3) | asserted 1e-12 rel |
| G1.7 (A5.1-A5.3) | `test_g1_7_p_columns_against_central_differences` (30 ids, 55 pairs; the id list equals a724106c's) | A5.1 worst 4.679e-9 (cp_L, TH-C1/C), next 1.542e-10, non-cp <= 5.971e-11, Hdot <= 1.080e-11, all <= 1e-6; A5.2 mutation min 3.657e-2 (Z_L, TH-C2/E), Hdot's 0.9994 to 1.415; A5.3 none xfailed, xpassed or skipped. Fact 5 reproduced to 3 digits |
| G1.8 | `test_g1_8_the_material_layer_reads_the_flash_layer` (10) | bitwise |
| G1.9 | `test_g1_9_a_beta_outside_the_unit_interval_is_invalid_spec` (4), `..._a_pressure_outside_the_tsat_domain_serves_no_value` (4), `..._r134a_above_its_tsat_domain_serves_no_value` (1), `..._negative_zero_beta_is_the_positive_edge` (1) | exact strings |
| G1.10 | `test_g1_10_the_edge_certificate` (11), `test_g1_10_an_interior_beta_claims_both_slots` (2), `test_g1_10_the_claims_t_moved_fails_the_saturation_row` (8) | saturation at the 11 edges: W-101325 ±1.024e-14, W-1.0e6 ±4.094e-15, W-450 ±2.123e-15, R-327353 ±6.800e-16, TH-C1/C 4.761e-14, TH-C2/C -1.332e-15, TH-C2/E -2.137e-15 (max 4.76e-14 <= 1e-8); T ±1e-5 K: W-450 2.167e-7, R-327353 3.155e-7 (all fail, > 1e-8) |
| G1.11 | `tests/w3/test_component_separator.py::test_6_the_separator_rows_of_the_matrix`; `coverage_matrix --check` (156 triples, 56 VERIFIED); `registry_builtin --check` clean; SC20 (56) | counts 56 / 5 / 17 / 52 / 26 (x10g reference committed block, F6GAP-11) |
| G1.12 | `tests/f5/test_delegated_route.py` (PINS) and tests/f5, tests/f6, tests/w3 in B8 (2), 0 failed; tests/x08 and tests/x09 (`.venv-testmap -n 8`, job `f6gap-e10-x89`): 160 passed | no changed outcome |
| A4.2 | engineer 8's before/after record (DECISION F6GAP-S5-A4); its result is pinned by G1.5 and G1.3's tests above | not re-run as a record at the candidate |
| A4.3 | `test_a4_3_off_claim_skips_only_the_re_created_empty_slot` (2) | exact counts |
| A4.4 | `test_a4_4_the_empty_slots_amount_weighted_factors` (2) | asserted 1e-12 rel |
| A4.5 | `tests/f6/test_equivalence_run.py::test_a4_5_th_c1_pi_at_s5_is_the_runs_own_point`; record: TH-C1 step 1 equivalent, failures, r1, r1_near, r2_differ [], own_pi holds `S5 <- C.outlet_vapor_fraction#xp`, own_points [5, 0] | discrete |
| A4.6 | record: step 1 equivalent GP-C1 [3, 0], GP-C2 [2, 0], GP-C3 [3, 0], GP-M1 [2, 0], TH-C2 [4, 0], TH-V1 [2, 0]; largest max_ratio 0.0113 (GP-C2) <= 1; controls Wilson GP-C1, IAPWS-95 TH-C1, CoolProp TH-C2 all `fails: true` | 3 fails |

## B2: GAP-2 (G2.1-9)

| Assertion | Test (ids) | Numbers quoted |
| --- | --- | --- |
| G2.1, G2.2 | `tests/test_s11_wilson_v2.py::test_a78_n_derivative_of_s_wrt_a_zero_amount_is_refused` (2), `::test_a78_v1s_refusals_are_returned_labelled_v2` (2); the rest of the S11 wilson module | discrete |
| G2.3 | `tests/f5/test_f6gap_gap2.py::test_g2_3_ps_round_trip` (2) | Z1 T rel 1.50e-16, amounts worst 0.0 mol/s; Z2 T rel 0.0, amounts worst 1.21e-17 mol/s (<= 1e-12) |
| G2.4 | `::test_g2_4_exactness` (2), `::test_g2_4_a_trace_takes_part` (4), `::test_g2_4_the_trace_identity` (2) | Z1: c(1e-300) -54243.51347775614, s 9.40653023642286; c(1e-12) -2378.8197835846327, s 9.40653023636429; difference -5513.690212075472 rel 9.0e-14. Z2: c(1e-300) -640.3574295119026, s 0.10749266966436648; c(1e-12) -47.67614891369962, s 0.10749266966466116; difference -5513.690212075977 rel 1.8e-13 (expected -5513.690212074977, bound 1e-10) |
| G2.5 | `::test_g2_5_rows_against_central_differences` (2) | Z1 worst dT 7.10e-11, dn_p 5.95e-12; Z2 worst dT 9.88e-9, dn_p 6.35e-12 (<= 1e-6) |
| G2.6 | `::test_g2_6_a_delegate_that_cannot_answer_is_refused` (2) | exact refusal |
| G2.7 | F0 PASS (B7a) after the 13-row re-pin; the S11 GP suites and `test_delegated_route.py` PINS in B8 (2) | M1-M9 |
| G2.8 | `::test_g2_8_certificate` (1) | VERIFIED; balance fails at +1e-6 mol/s |
| G2.9 | the G2.9 probe and the B3 record | GP-M1 std VERIFIED, S2 C2H5OH +0.0 bitwise (0x0.0p+0, sign +1), S1 too; GP-M2 std VERIFIED |

## Re-measure at e23a708b (the merge of `main` into wp/F6GAP)

**Candidate SHA e23a708b2bd55d0d9332fdfeb242d6b0886392c4**: merge of local `main` 907ca69d (c0290e9d plus one
`docs/LINE07_STATE.md` commit; includes the CH07 merge 7754d2e3) into wp/F6GAP 9175f733, engineer LINE07-F6GAP-MERGE,
2026-12-21. Conflicts and their resolution: DECISION F6GAP-MERGE-1 in `docs/F6GAP_DECISIONS.md`. The merge moves 4
`src/` files against 08851961 (CH07's `application/v2_compiled_run.py`, `phase/contract.py`, `verify/phase_check.py`,
`verify/phase_check_reads.py`; ruff clean, no further edit). Run: `~/.cache/line07/f6gap-merge/m.sh` through
`.claude/skills/line07/run.sh` (job `f6gap-merge-m`, 09:45Z to 11:13Z, log `~/.cache/line07/f6gap-merge-m.log`,
outputs `~/.cache/line07/f6gap-merge/out/`), thread pins 1, the same environments and commands as at 08851961. Deltas
from 08851961 only; the table above is not changed.

| # | Observed at e23a708b | Delta from 08851961 | Verdict |
| --- | --- | --- | --- |
| B1 | `test_f6gap_gap1.py` 102 passed (115 s); `f6gap_reference.py --check` output byte-identical | none | met |
| B2 | 39 passed (7 s); G2.9 probe output byte-identical (4 C2H5OH amounts 0x0.0p+0 sign +1, 2 std VERIFIED) | none | met |
| B3 | all rc 0; record sha256 65fedc99... unchanged (tree clean after `--write`); `--summary` output identical but for its SHA line: step 1 7 of 9 | none | met |
| B4 | the same `--summary`: step 2 3 of 4, Wilson's 5 refused as before | none | met |
| B5 | the same record (byte-equal): GAP-3 TH-R1 as before | none | met |
| B6 | the same record; `f6_parity --check` output byte-identical (3 families, closed []) | none | met |
| B7a | F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 | none | met |
| B8 (1) | gensweep 127 scripts, 37 nonzero; against 08851961's rows the only difference is the F0 line's log path. The 37 run on `main` 907ca69d (detached tree, removed after): 37 nonzero, same rc, last lines equal after path normalisation (2 rows differ only by the 160-character cut of a longer path) | none | met |
| B8 (2) | the B8 (2) suites: 5208 passed, 57 skipped, 15 xfailed, 0 failed (1045 s); noncanonical serial 95 passed; tests/x08, tests/x09 160 passed; CH07-touched suites (tests/f4, tests/prisma, test_f8_fr1, test_f8_v2_public, test_f8_v2_route, test_perf2_ab, test_perf5_property_cache, test_perf_protocol, test_s05_iapws95, test_s07_coolprop, test_t05_certificates, test_t05_w12_table, test_t05b_literal, test_vr1_replay_manifest) 952 passed; test_f1_builtin_identity 6 passed, `registry_builtin --check` clean (97 descriptors, registry_sha256 b3c3d6be...) | +6 passed (CH07's tests from `main`), 0 failed | met |
| B8 (3) | `ruff check .` all passed; `ruff format --check .` 1729 files formatted | none | met |
| B8 (4) | mypy: no issues in 534 source files | none | met |
| B8 (5) | merged: e23a708b is the merge; the suites of (2) ran on it | was a `merge-tree` probe | met |
| B8 (6) | 16 non-`.py` json/yaml/tsv files changed since ba10a9ae, 0 hold a backslash | wider filter than 08851961's 10 generated files (every json/yaml/tsv changed since ba10a9ae, CH07's included); 0 backslashes either way | met |
| B8 (7) | `tests/test_evidence_manifests.py` passes over every manifest (CH07's included) with the merged pattern `...\|F6WO6\|F6GAP\|CH07)$`; the F6GAP manifest still follows the judgment | pending as before | (7) pending |
| B9 | `--base ba10a9ae --head e23a708b`: DIFF PASS, 11 touched files, debt 459.10 -> 253.70 (CH07's paydown after 77fbdfcf lies in this range: `v2_compiled_run.py` 226.2 -> 49.4, `phase/contract.py` 68.6 -> 20.4). `--base main --head e23a708b` (F6GAP's own diff after the merge): DIFF FAIL, 8 touched files, debt 160.30 -> 179.90, shape functions 240 -> 253, cognitive 1381 -> 1469, params 656 -> 697, nloc 4382 -> 4564; per file `material/model.py` 22.0 -> 30.0, `phase/fixed_set.py` 36.8 -> 39.0, `phase/flash.py` 46.0 -> 55.4, `thermo/wilson_ig_v2.py` 38.0 -> 36.0, `verify/phase_check.py` 8.0 -> 10.0. `phase/multiphase.py` is touched by neither range (CH07 moved it before ba10a9ae, at 77fbdfcf). Each rise is DECISION F6GAP-B9's, unchanged | F6GAP's own rises identical to 08851961's; no new rise | met (logged, read) |

## After the fix round at 4b5d8084

**Head 4b5d80844f0c5d947c9327c3d0454be7dd0eb2a9** (wp/F6GAP, clean): e23a708b plus the B10 review (18596dd0) and the
fix round, fix-round engineer, 2026-12-21: 613d6840 should-fix 1 (DECISION F6GAP-B9-BL, backlog ids
LINE07-CH-BL-SATBETA, LINE07-CH-BL-TWOPHASE), 85b1bc16 should-fix 2 (G1.3 with `active` reversed, 4 cases; a
temporary positional split over `active` fails all 4 while the 6 older G1.3 cases pass, reverted), f40c695c should-fix
3 (`_saturation_pair` docstring), 4b5d8084 the manifest `evidence/F6GAP/f40c695c.../manifest.json` (tested) with its
harvest rows and `HARVEST_SIZE` (141, 1409, 196) -> (142, 1413, 196). No pin moved: `compiler_sha256` 4884c0fb before
and after; registry_sha256 b3c3d6be. Run: `~/.cache/line07/f6gap-fix/b8.sh` through `.claude/skills/line07/run.sh`
(job `f6gap-fix-b8`, 11:35Z to 13:00Z, log `~/.cache/line07/f6gap-fix-b8.log`, outputs `~/.cache/line07/f6gap-fix/out/`),
thread pins 1, the same environments and commands as at e23a708b. B3 was not re-written (`--write`); its record,
parity and summary were read at the head.

| # | Observed at 4b5d8084 | Delta from e23a708b | Verdict |
| --- | --- | --- | --- |
| B1 | `test_f6gap_gap1.py` 106 passed (118 s); `f6gap_reference.py --check` output byte-identical | +4 passed (should-fix 2) | met |
| B2 | 39 passed (7 s); G2.9 probe output byte-identical | none | met |
| B3-B5 | `f6_equivalence.py --summary` identical but for its SHA line (record sha256 65fedc99... unchanged): step 1 7 of 9, step 2 3 of 4, TH-R1 as before | none | met |
| B6 | `f6_parity --check` output byte-identical (3 families, closed []) | none | met |
| B7a / F0 | F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 | none | met |
| B8 (1) | gensweep 127 scripts, 37 nonzero; against e23a708b's rows the only difference is the F0 line's log path. The 37 run on `main` 907ca69d (detached tree, removed after): 37 nonzero, same rc, last lines equal after path normalisation but for 2 rows cut at 160 characters inside a longer path (`c2_openidaes450_facts_v2.py`, `m06_w27_acquire.py`: archive absent) | none | met |
| B8 (2) | pins: none moved by the fix round (compiler_sha256, registry, F0 unchanged); `HARVEST_SIZE` moved with its consumers below. Suites: 5218 passed, 57 skipped, 15 xfailed, 0 failed (864 s); noncanonical serial 95 passed; tests/x08, tests/x09 160 passed; CH07-touched suites 952 passed; test_f1_builtin_identity 6 passed, `registry_builtin --check` clean (97 descriptors) | +10 passed (4 G1.3 cases, 6 from the harvest rows' parametrisation), 0 failed | met |
| B8 (3) | `ruff check .` all passed; `ruff format --check .` 1729 files formatted | none | met |
| B8 (4) | mypy: no issues in 534 source files | none | met |
| B8 (5) | touched suites: `test_f6gap_gap1.py` 106 passed; `test_m07a_harvest.py`, `test_t08_w2_support_envelope.py`, `test_evidence_manifests.py` 915 passed, 19 skipped | gap1 +4 | met |
| B8 (6) | 17 non-`.py` json/yaml/tsv files changed since ba10a9ae (the manifest is the 17th), 0 hold a backslash | +1 file | met |
| B8 (7) | `tests/test_evidence_manifests.py` validates every manifest, the F6GAP manifest included | was pending | met |
| B9 | `codehealth diff --base main`: DIFF FAIL, 8 touched files, debt 160.30 -> 179.90 (as at e23a708b); `--base e23a708b`: DIFF PASS, 1 touched file, debt 0.00 -> 0.00 | no new rise | met (logged, read) |

## B11: CI attempts

| Attempt | Run, head | Result | Failures by category (every leg read) |
| --- | --- | --- | --- |
| CI1 | 50806480342 at 5cf48f1a, 13:02Z-16:29Z | red | (1) GP-C1 F0 pin consumer stale (`test_rel_wheel_f2.py`): ubuntu, arm, macos, windows, default-install. (2) CoolProp guard after the `provided` branch (`test_component_separator.py` test_6 coolprop): default-install, macos, windows. (3) bitwise T at W-450 (`test_f6gap_gap1.py` G1.4 x3): macos. (4) CoolProp last digits on aarch64: G1.9 R134a bounds, TH-C2 live record: arm. identity: consequence (no artifacts). codehealth: informational. Fixes F6GAP_DECISIONS CI1-1..5 |
| CI2 | 50847992927 at a9de9cc8, 16:36Z-19:09Z | green | check ubuntu, ubuntu-arm, macos, windows: success; default-install, identity: success; codehealth: failure, informational (`continue-on-error`; debt over the range as measured, 8.81 vs main 8.82). B11 MET. Merged into main 221aea96 (19:14Z), card `ofs-line07-f6gap-m3-reading` A re-verified before the merge |
