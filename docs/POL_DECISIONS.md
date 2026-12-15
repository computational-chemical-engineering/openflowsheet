# POL decisions (LINE07 work order POL-1: combined lean WO-POL-1, ADR 0080 D4 with WO-POL-2's anchors)

Branch `wp/POL` from `main` ad865028. Brief `docs/briefs/LINE07-POL-1.md`. Append-only.

## Decisions

- DECISION POL-1-1 (2026-12-15): raw M4 fields come from a capture seam, not the artifacts. -> `corpus_identity.captured_states`
  wraps `canonical.state_sha256` (in `canonical` and every loaded module that bound it; all restored on exit) and keeps
  `(order, values)` per digest before zero normalization. Reason: K05 bundles carry no `solution-state.json` and canonical
  JSON writes -0.0 as 0, so neither the K05 target state nor any sign of zero is in the artifacts. `--check` does not enter
  the seam (`runs(raw=None)` is the old path). Alternative: write raw values into bundles (changes artifacts).
- DECISION POL-1-2: "the commit's own edits" (D4.3) = every file differing between the commit that last wrote
  `benchmarks/f0/corpus.json` and the working tree, plus untracked files. Alternative: `HEAD^` only. Reversible in
  `f0_diff.edited_files`.
- DECISION POL-1-3: D4.3 M2 terms of a v1 `model_version` `<configuration>-<impl12>-<data12>@<structure>`: implementation
  explained only by an explained M9 move; configuration, data lock and `constants_sha256` moves are data changes
  (INVESTIGATE, D4.6); structure explained by any edited file under `src/openflowsheet/` (coarse). A form that does not
  parse is unexplained (STOP).
- DECISION POL-1-4: D4.4 is not implementable on the current registry: it holds no `_identity` members (implementation
  sha256 is only a 12-hex prefix in `model_version`). A moved M6 sample key is therefore a STOP. M6 run trails (OQ-4):
  a count change is a discrete difference (INVESTIGATE); a digest move is explained by its run's M4 move or an explained
  M9 move, else STOP. Follow-up: `--record` stores the identity members so D4.4 works after the next re-pin.
- DECISION POL-1-5: anchors. A run is anchored where `benchmarks/registry.yaml` registers its case
  `verified_at_reference` (corpus `expected`, or a case's own `reference_key`) and the tested T06 comparator
  `tests/test_t06_w5_corpus.expected_root` maps it to state columns; tau_A is T02 §6.4's allowance (3.1e-7 mol/s, 1e-5 K,
  0.1 Pa, 1e-2 W; `tests/t06_support.ALLOWANCE`). 22 runs anchored. No new reference-to-column mapping was invented.
- DECISION POL-1-6: `f0_anchors.py --check` rebuilds from the anchor sources and the committed A0 values (re-validated
  by hash against the registry at `a0_commit`), without solving, so it keeps passing after a re-pin (A0 never moves,
  D4.2(f)). `--emit --at COMMIT` solves and refuses unless the tree equals COMMIT in `src/`, `tests/`, `benchmarks/`.
- DECISION POL-1-7: `--record` once the registry exists needs `--report f0-diff.json` with verdict RE-PIN, a reason and
  `registry_sha256` equal to the registry's bytes; it appends `{parent: report.commit, reason, report_sha256}`.

## Findings

- F-1 (OQ-2): no registered independent reference found for `s11-gp` (S11.A69-A71 are self-consistency) or `m02` C1:
  NO ANCHOR, as the ADR's default.
- F-2: anchors registered but not mapped to columns by any tested comparator, so NO ANCHOR in this WO (regression only):
  `s11-th` x3 (thermal_reference.yaml; column maps live in `tests/test_s11_thermal_solve.py`), SYN-001 once-through,
  high-recycle, all-liquid-310K, all-vapor-420K (k05 and g8), the A02 family (t02/t03/t04 references, outside D4.2(c)'s
  table), T06 REF01-07, PC2, STA03-degC/-kgs (no registration of their own). Four runs end without a certificate
  (UL-C3X, A02-352-vapor-guess-410, A02-360-no-guess, GP-M2): no M4 float.
- F-3: field kinds outside ADR 0025 D5's table, compared relative only (D4.2(d) default): `*.sat.V`, `*.sat.L` (9 each),
  `*.W` (7), `*.xi` (4) in A0.
- F-4: `phase_branch` flows come from canonical JSON, so their sign of zero is not observable; the signed-zero check
  covers the target state only. A0 holds no negative zero.
- DECISION POL-1-8: ADR 0080 Amendment 1's two WO-POL-1 items (card `ofs-line07-adr0080-am1`, open) are one separate
  commit that reverts alone: (i) `f0_diff.sign_rows`, the raw zero and sign masks of every final state against A0 also
  when the hashes agree, a sign-only change a STOP (test `test_a_sign_only_change_is_a_stop`); (ii) `SCALES`
  `molar_flow_squared` 93 (s_f of the 9.3e-8 floor). No state variable has that kind, so (ii) moves no current verdict.
  Item 4's "a relative difference alone never decides RE-PIN" is D4.2(d) as signed and is in the base commit.

## Gates at the branch head (527f3d02, 2026-12-15)

- F0 `--check` PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (as at
  ad865028), wall 40 s. `--diff` PASS, 0 moved (M6 compares 131 rows: the 85 judged plus the empty trails), wall 41 s
  (43 s at the base tree). `f0_anchors.py --check` PASS byte for byte. `tests/test_f0_corpus_identity.py` and
  `tests/test_f0_diff.py` 44 passed; surface suites 2545 passed, 28 skipped. ruff clean, mypy clean on touched files.
- Left: D4.4 substitution (POL-1-4), column maps for the F-2 anchors, `phase_branch` signs (F-4), reviewer pass.

## POL-1b (brief `docs/briefs/LINE07-POL-1b.md`, from 9b2cf8a1)

- DECISION POL-1b-1 (2026-12-15): D4.4's registered members live in a sibling file,
  `benchmarks/f0/m6-identity.json` (`members`: per committed sample entry the full `cache._identity` dict, 8 members;
  `sample_sha256` of `m6-requests.json`). Not in `anchors.json`: A0 never moves, the members move with every re-pin.
  `f0_anchors.py --emit-identity` writes it without a re-pin and refuses unless each entry re-keyed from the stored
  members gives its registered `sample/<id>` key bitwise (same guard as A0's `state_sha256`); `--check` re-verifies
  that; `corpus_identity.py --record` refreshes it with the registry. Emitted at 9b2cf8a1, whose `src/` equals the A0
  commit ad865028 byte for byte (`git diff ad865028 -- src` empty), so the members are A0's: 70 keys re-keyed.
  Re-keying reuses the cache's own key code: the members are bound on the cache instance (`m6_sample(identities=)`).
- DECISION POL-1b-2: D4.4 judging (`f0_diff.judge_m6_sample`). Members a substitution may put back:
  `implementation_sha256` only, explained when the change edits a file that feeds it, found by M9's own scan
  (`_hashed_files`) of the module defining the provider's class (`corpus_identity.provider_sources`); unexplained is a
  STOP. `data_sha256` moved: INVESTIGATE (a data change, D4.6, as POL-1-3's data lock). Any other member (provider id,
  components, reference convention, state definition, accuracy policy, phase signature): STOP (Amendment 1 item 1, as
  the brief binds). No member moved but the key moved (input part or key code): STOP. Then the key re-computed with the
  registered values of the moved members must equal the registered key. If card `ofs-line07-adr0080-am1` is declined,
  the revert is widening `M6_SUBSTITUTED` (signed D4.4 substitutes any explained member). Supersedes POL-1-4's STOP.
- F-5: RR1b's edit to `src/openflowsheet/phase/multiphase.py` feeds no sample provider's `implementation_sha256` (M9's
  scan holds no `phase/` file; `methods/native.py`'s method hashes are not F0 sample identities), so it cannot move an
  M6 sample key through D4.4. If it moves a run's key trail without moving that run's M4 state or an M9 file, POL-1-4's
  trail rule still says STOP: that rule is unchanged here.
- DECISION POL-1b-3: column maps for F-2's anchors, from tested comparators only. SYN-001 once-through, high-recycle,
  all-liquid-310K, all-vapor-420K (k05 and g8): `tests/test_k02_flowsheet.reference_state` (lays any of the five
  variants of `benchmarks/syn001/reference_values.yaml` over the K02 variable vector; tested at all five), stream
  columns only (`column.startswith("S")`, as `test_t06_w5_corpus._nominal_root` takes the nominal), 45 fields; τ_A
  T02 §6.4 by kind (`test_t06_w5_corpus._allowance`; §6.4 registers that agreement with P01's 20-digit values, as
  POL-1-5 uses for the nominal). The g8 duty ids (`heater.Q`, `flash.Q`) differ from K02's `U-HEAT.Q`: no id mapping
  invented, the stream filter leaves duties out on both run sets. `s11-th/TH-C1` and `TH-R1`: their comparators'
  inline maps moved verbatim into `tests/test_s11_thermal_solve.th_c1_expected` and `th_r1_expected` (same bounds, same
  arithmetic; the tests now loop over them) and read by `f0_anchors.py`; τ_A the bound as an absolute value (relative
  bounds times |reference|). TH-C1's 1e-7 relative is registered by S11.A59 on the efficiency; the test applies it per
  column (`P.W`, `B.Q`, `T.W`), and the anchor takes the test's columns: for the reviewer. `s11-th/TH-V1` stays NO
  ANCHOR: `thermal_reference.yaml` holds no TH-V1 entry and its comparator is the units' own sequential evaluation.
- DECISION POL-1b-4: `f0_anchors.py --refresh` rewrites `anchors.json` from the committed A0 and the anchor sources,
  without solving, under `--check`'s refusals. Needed because `--emit --at ad865028` refuses a tree whose `tests/`
  differ from A0's commit (the s11 test refactor). A0 bytes, `a0_commit` and the 22 POL-1 anchors are unchanged
  (compared entry by entry).
- Gate (c): NO ANCHOR 39 -> 29 (10 runs anchored, each passing its anchor at A0; worst error/τ_A: SYN-001 runs
  1.1e-8 to 2.8e-7, TH-C1 9.6e-5, TH-R1 2.3e-4).

## Gates at POL-1b's head (eb666ef2, 2026-12-15)

- F0 `--check` PASS (M1 50/50 ... M6 85/85 ... M9 42/42), 41 s. `--diff` PASS, 0 moved (M6 0/131), 43 s.
  `f0_anchors.py --check` PASS byte for byte (61 runs) and `m6-identity.json` re-keys 70 sample keys.
  `tests/test_f0_corpus_identity.py test_f0_diff.py test_s11_thermal_solve.py test_k02_flowsheet.py
  test_t06_w5_corpus.py` 169 passed; surface suites 2545 passed, 28 skipped. ruff clean on touched files; project
  mypy clean (507 files). Left: reviewer pass; F-4 (`phase_branch` signs); F-5 (run key trails under RR1b).
