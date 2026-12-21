# CAP-PILOT-2 checkpoint (engineer 3, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§9 = A1, §10 = A2), decisions and STOPs `docs/F6GAP_DECISIONS.md`.


## STOP F6GAP-S4 RULED: A3 (f70b2297, 2026-12-21 03:46Z, orchestrator note)
A3 = rulings §11 (§9.2 item 5 and §10.4 step 3 amended in place). Next engineer, in order (§11.4-11.5): (1) identity
pin over the W5c table, 80/80, exactly two rows differ; (2) substitute the two W5c values with the comment; (3) edits
A3.a-A3.e and T10; (4) one commit, DECISIONs F6GAP-REPIN-2 and F6GAP-PIN-3; (5) rerun
`~/.cache/line07/f6gap-e3/consumers.sh`. Acceptance: `-k "a1_ or a2_ or a3_"` 11 passed; consumers 88 passed;
`registry_builtin --check` rc=0; surface 2464 passed 28 skipped; noncanonical 95 passed; perf2 32 passed 8 skipped;
no path under `src/`, `scripts/`, `benchmarks/` changed; ruff clean on the three test files. Then GAP-1.
Card v2 unchanged (A3 §11.2 item 5). B8 (2) on main amended (df2be9b3).
## OPEN STOP: F6GAP-S4 (the re-pin's consumers), details in `docs/F6GAP_DECISIONS.md`
After the re-pin commit ca3a6da2: (1) 3 f0 tests fail (`test_record_appends_one_repin_entry_only_after_a_re_pin[RE-PIN]`,
one of the 18; `test_a_phase_branch_leaf_that_appears_is_a_discrete_change`, `test_the_state_hashes_are_counted_per_artifact`,
new), because the registry now holds a `repins` entry and, for the first time, `state_hash_counts` (written by
`--record`); A2 §10.4 step 3 makes this a STOP. (2) Surface: `test_t07_w5c_signatures.py::test_binding_outcome_is_unchanged`
[S11:C-MW], [S11:GP-M1] moved; pass at ba10a9ae; the binding structure differs only in the wilson implementation term of
`label` (probe). Not through `registry_sha256`, so §9.2 item 5 stops. Proposals (test-only edits; pin registration) in the
STOP. Waits on the design lane. Re-pin commit stands as (g) ordered; `git revert ca3a6da2` if the ruling wants it undone.

## Done (engineer 3)
- a6578740 (F6GAP.A2.C): plan-id clause in `scripts/f0_diff.py` (`substitute_strings(label=...)`, `plan_labels`),
  docstrings and `corpus_identity.py`'s M3 row cite rulings A1 §9.2, A2 §10; tests F6GAP.A2.T7-T9 in
  `tests/test_f0_diff.py`. T7 failed at 1b8fecf6's tool (`assert 'STOP' == 'RE-PIN'`). `-k "a1_ or a2_"`: 10 passed.
  Three f0 files: 18 failed, 63 passed, the same 18 ids. ruff clean.
- `~/.cache/line07/f6gap-repin/repin.sh`: A2 reason, clean-P check, §10.3 pointer checks. Job `f6gap-repin-a2` at
  P = a6578740: SUMMARY PASS (a)-(f). (c) `F0 DIFF RE-PIN: 13 moved (M1 0/50, M2 5/61, M3 5/61, M4 0/61, M5 0/61,
  M6 2/131, M7 0/52, M8 0/105, M9 1/42)`; each M3 row's substituted hash = registered (6e6ab158, f7ab5873, aa3f4988,
  219d884e, 9a2e05d0), 6 pointers each, 0 pointer-check failures (OQ-9: yes). (e) report sha256 e649d0ca...
  (f) `F0 PASS` M1-M9.
- ca3a6da2: re-pin committed (two registry files, `evidence/F6GAP/f0-repin-A1/f0-diff.json`, DECISION F6GAP-REPIN-1).
- (g) consumers, job `f6gap-e3-consumers` (`~/.cache/line07/f6gap-e3/consumers.sh`): registry_builtin --check clean;
  consumers 3 failed / 84 passed; surface 2 failed / 2462 passed / 28 skipped; noncanonical (no xdist) 95 passed.

## Next steps, in order
1. On the S4 ruling: apply it (tests and/or the two binding pins), rerun `consumers.sh` through run.sh
   (`LINE07_CORES=8 LINE07_EXPECT=3600`, about 11 min) to all green.
2. GAP-1 (ruling §2; nothing built). Plan: `phase/fixed_set.py` `solve_fixed_set` two-phase branch gains PBETA (β
   given; amounts (β n, n − β n) to VAPOR/LIQUID by family; rows §2.2: T (+0.0, +0.0, τ'), n_V (β, n, +0.0), n_L
   (1.0 − β, 0.0 − n, +0.0); residual 0.0; no `achieved` loop); `phase/flash.py` `flash()` l.171 admits PBETA on a
   one-component non-native method answering `Tsat`; `discover` (l.577) returns the saturated pair for PBETA without
   the bracket search; β refusals (§2.3) before any provider call. Then `material/model.py` (`_beta_admitted`,
   `_beta_refusal`, E1/E2), `verify/phase_check.py` (§2.4 rows), registry `flash:PBETA`, `registry_builtin --write`,
   `coverage_matrix --write`, ADR 0062 D2 / ADR 0065 count errata in the matrix commit; tests G1.1-12 against
   `docs/derivations/scripts/f6gap_reference.json` `gap1`.
3. F2/F5 register entries, B3-B6 end measurement (§4.4), `docs/CAP2_ACCEPTANCE.md`, B7a-B9.

No job of engineer 3 is running; the scratch base worktree is removed. Venvs: main `.venv` (no xdist) for serial runs,
`.venv-testmap` for `-n 8`; pytest under xdist needs the `--basetemp` parent to exist.
