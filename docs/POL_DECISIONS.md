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

## POL-fix (brief `docs/briefs/LINE07-POL-fix.md`, from 1f474f62; review `docs/reviews/POL-review.md`)

- Must-fix 1 (582d6951): a moved v1 structure term goes through `Row.discrete` ("structure document (ids, row
  accumulation)", D4.2(e)): INVESTIGATE, and still a STOP when no `src/` file is edited. Supersedes POL-1-3's
  "structure explained by any edited file under src/".
- DECISION POL-fix-2 (582d6951, must-fix 2): the implementation term is explained per run (`f0_diff.implementation`):
  the registered D4.4 members name the run's provider by the old 12-hex prefix (all 61 runs map to one of the 5
  providers), the new prefix must be that provider's `implementation_sha256` on this tree, and an edited file must be
  among its sources (M9's scan, `provider_sources`). The global `m9_explained` is gone. A run's key trail
  (`judge_trails`) is explained by its own moved M4 row or its own M2 row with `implementation_explained`; its own
  configuration or data lock moved gives INVESTIGATE; else STOP. Supersedes POL-1-3's implementation clause and
  POL-1-4's trail clause. Alternative: a per-run M9-file map (none exists; the provider map is registered).
- Must-fix 3 (0e507cd6): `--record` refuses unless the report's commit is HEAD, the report and the tree are clean, the
  report's `seam` (new field, schema too) is null and the process has no `OFS_F0_SEAM`; after `measure_all` every row
  must equal the registry's except the report's moved rows, which must equal `new`, and each moved M4 row's floats
  that differ from A0 must be its `moved_floats` bit for bit (`f0_diff.moved_floats`, shared with `judge_m4`).
  DECISION POL-fix-3: a re-pin measures the committed M6 sample instead of rewriting `m6-requests.json` from the runs'
  requests (D4.4: the input part never moves; a rewritten sample would carry keys no report judged); the first record
  still writes it. Alternative: rewrite it and require a second `--diff`.
- DECISION POL-fix-1 (39e5d714, should-fix 4, default taken): the edited set is measured from `f0_diff.base_commit`:
  `--base COMMIT`, else `git merge-base HEAD main` (`origin/main` in a checkout without the branch), recorded as the
  report's `base_commit` (was `registry_commit`). From the registry's commit 2a5f0322: 2094 files; from the merge base
  ad865028 on wp/POL: 10, none under `src/`, so the "edits no file under src/" STOP fires with the real set (tested).
  Supersedes POL-1-2. Reversible: revert 39e5d714.
- Should-fix 7, 8 (b2553c8b): the set of `phase_branch` leaves is a discrete result. The runs' raw fields carry the
  count of state hashes per artifact; `--record` stores them as the registry's `state_hash_counts` and `--diff`
  compares them in a moved M4 row. **Gap until the next `--record`:** the registry predates them, so only the total
  `n_state_hashes` is compared; the row's explanation says so.
- Should-fix 9 (4cb5b2f8, the reviewer's binding S11.A59 ruling): `s11-th/TH-C1` is NO ANCHOR (A59's 1e-7 is on the
  efficiency); TH-R1's `P.W` leaves its anchor (`S11_UNREGISTERED`; A61 registers flows and T only). `--refresh`
  changed only those two entries, A0 unchanged; NO ANCHOR 29 -> 30.
- Should-fix 6 (b3e90ff2 out, 2fcd1708 in): Amendment 1 is one commit, its tests in
  `tests/test_f0_diff_amendment1.py`. Scratch revert of 2fcd1708 at its head: no conflict, the tree equals b3e90ff2
  byte for byte, `test_f0_diff.py` + `test_f0_corpus_identity.py` 66 passed. POL-1-8's and POL-1b-2's revert clauses
  now read "git revert 2fcd1708". Without Amendment 1, D4.4 substitutes every explained member except the provider id
  (stricter than D4.4, review note 12) and `data_sha256` (INVESTIGATE).
- Should-fix 5 (in 2fcd1708): inside a moved M4 row a field that is zero in both with a different sign is a STOP
  (`sign_only_changes`), a superset of "signed patterns differ and unsigned agree".
- Readings recorded (notes 16, 17): SYN-001 variants' τ_A is an extension of T02 §6.4 (kept, cannot change a verdict,
  note 10); D4.2(c)'s "registered self-consistency checks" for NO ANCHOR runs rest on M5 kept exact.
- Fail before, pass after (each new test run at 1f474f62's code in a scratch worktree): items 1, 2 (4 tests: structure
  INVESTIGATE got RE-PIN, structure STOP had no discrete result, `judge_m2` other-provider got RE-PIN, trail demo got
  RE-PIN), item 3 (8 refusal cases all recorded, code 0), items 7, 8 (2 tests, RE-PIN), item 5 (INVESTIGATE). All pass
  at the head.
- Not done (notes, not fix items): note 10 (anchors' sha256 in the registry), 13 (the capture keeps the last raw
  tuple per digest), 14 (`inf` in the zero pattern).

## Gates at POL-fix's head (2fcd1708, 2026-12-15)

- F0 `--check` PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42), 42 s.
  `--diff` PASS, 0 moved (M6 0/131), 41 s, `base_commit` ad865028, `seam` null. `f0_anchors.py --check` PASS byte for
  byte (61 runs), `m6-identity.json` re-keys 70. `tests/test_f0_corpus_identity.py test_f0_diff.py
  test_f0_diff_amendment1.py test_s11_thermal_solve.py` 88 passed; surface suites 2545 passed, 28 skipped (1702 s).
  ruff and format clean on touched files; project mypy clean (507 files). Left: the reviewer's check of this round.

## POLE0-CI1: wp/E0 green in CI (2026-12-17, brief `docs/briefs/LINE07-POLE0-CI1.md`)

CI 49955846580 (push of 5bcb0a60): `check (ubuntu-24.04-arm)` and `default-install` (x86, not ref-x86-64) failed the
same 9 tests: 6 in `test_f0_diff.py` and 1 in `test_f0_diff_amendment1.py` (all through the `diff()` helper), plus
the two that also failed locally.

- DECISION POLE0-CI1-1 (fc7247d5): `scripts/f0_anchors.py` `_a0_registry` runs `git show <rev>:<path> --` (X07a rule,
  `tests/test_x07a_git_show_separator.py`). No behaviour change. Not done: `scripts/m07_journey.py:1710` has the same
  form without `--`; the x07a test does not flag it (out of this brief). Reversible by reverting fc7247d5.
- DECISION POLE0-CI1-2 (f5b91700): `test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot` restored
  34a8c7cb instead of PRIOR 1b705c14. Cause confirmed by measurement: the head registry differs from the P0 sources
  (8e405f27) in exactly two `self_sha256`s, `cubic.pr-v1` (PERF-2) and `legacy-yaml` (E0's `legacy.py`, DECISION
  E0-3; 87b84e4a and f1082a4d are after P0). `benchmarks/perf/reconstruct.py` gains `self_at(into, keys)` (a
  descriptor's `self_sha256` from a SHA's extracted sources and built-in tables) and `without_perf2(..., moved=)`
  (restores those descriptors with the method's), the same pattern as `added` for STAB1's trial set. With `legacy-yaml`
  restored the three pins hold unchanged: PRIOR 1b705c14, WITH_STAB1 c3fd6c6f, head 84ab0c02 (no pin re-derived); the
  test also asserts that without the restore the result is not PRIOR. Alternative: exclude `legacy-yaml` with `added`
  (wrong: it is not new, its hash moved). Reversible by reverting f5b91700.
- DECISION POLE0-CI1-3 (06f0dda1): hypothesis confirmed. In both CI logs the no-fault run moves
  `k05/SYN-001-nominal` M4 (run trail) and M6 (drift ratios 1.44e-8 `x/U-FLASH.Q`, 2.87e-8 `x/S5.N`, discrete results
  all equal); seeded tests then see M4+M5+M6 or M4+M6+M9 rows where one row is asserted. The registry's M4 and M6
  trails are measured on `ref-x86-64` only (X07a), and `corpus_identity.diff` itself returns 2 ("--diff refused on
  <platform>") before `judge` off the reference platform, so `judge` is never reached there on a real run: no
  mis-classification for the design lane. The `diff()` test helper now skips when `reference_class()` is not the
  registry's `reference_platform` (ADR 0080 D4.5, X07a reference-only rule); the other 37 tests of the two files
  (synthetic measures, `_judge_rows`, `_judge_m6`, anchors, record) keep running everywhere. CI runs only
  `corpus_identity.py --check` (ci.yml:249), never `--diff`. Alternative: register per-platform M4/M6 values (a
  design-lane change to the registry). Reversible by reverting 06f0dda1.
- Gates at 06f0dda1 (TR09, ref-x86-64, threads pinned to 1): the four brief files 77 passed, 8 skipped (PERF-2b pack
  absent); with `corpus_identity.reference_class` forced to `ref-arm64` (pytest plugin `-p offref` setting it) 70
  passed, 15 skipped: the 7 `diff()` tests by name plus the same 8. F0 `--check` PASS (M1 50/50, M2 61/61, M3 61/61,
  M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin.py --check` clean (84ab0c02).
  `test_f1_builtin_identity.py` 6 passed, `test_f3_operations.py -k e_f3_11` 5 passed, surface suites 2545 passed,
  28 skipped: each equal to 5bcb0a60 run alongside in a detached worktree. ruff, format clean; mypy clean on
  `benchmarks/perf/reconstruct.py` (scripts and tests are outside the project mypy `files`).
- DECISION POLE0-CI1-4 (orchestrator, 2026-12-17): the old run 49955846580's Windows leg failed one more test than the
  other legs, `tests/test_f0_diff.py::test_record_appends_one_repin_entry_only_after_a_re_pin[RE-PIN]`: the re-pin
  path wrote `m6-identity.json` with CRLF (`Path.write_text` translates "\n" on Windows), so its bytes differ from the
  committed LF file. Every writer of a committed byte-identity file in `scripts/corpus_identity.py` (M6 identity, M6
  sample, registry, report) and `scripts/f0_anchors.py` (anchors, two sites) now passes `newline="\n"`. No change on
  Linux or macOS (bytes identical). Alternative: a `.gitattributes` eol rule (does not fix the bytes the script
  writes). Reversible by reverting the commit. Checks: the four F0 test files 72 passed; F0 --check at the head.
