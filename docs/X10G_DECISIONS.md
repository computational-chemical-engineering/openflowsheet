# X10G: decisions and gate runs (append-only)

Grep, don't read whole. Newest at the bottom. Authority: `docs/derivations/X10G-registration.md`; work orders in
`docs/briefs/LINE07-X10G-WO*.md`.

## 2026-12-17: X10G-WO1 (classes and limitations; registration section 13 row 1)

Build lane, opus-engineer, worktree `.claude/worktrees/x10g`, base 887b40b8.

- DECISION X10G-WO1-1: `benchmarks/f6/coverage-limitations.yaml` carries `limitations_format:
  openflowsheet-coverage-limitations-v1` and a list `limitations` of `{method, capability, reason, remedy, owner,
  register}` (the registration names the fields, not the file's form; the format key follows `coverage-bases.yaml`'s
  `bases_format`). `register` names the register entry: syn001 R-1097 (section 3), pr-c1 `vocab:s:1` R-1096
  (section 4). Alternative: a mapping keyed by method. Reversible by: rewriting the file and `load_limitations`.
- DECISION X10G-WO1-2: the classifier (`coverage_matrix.predict`) has no MP-2 / step 0b branch; the brief puts step
  0b and `min_components` in X10G-WO3. Today no row would take it (no `max_components` is declared), so the classes
  are the same either way. Reversible by: WO3 adds the branch between MP-1 (b) and step 1.
- DECISION X10G-WO1-3: `counterpart` is a key of `built_as` rows only, as Amendment 8 (3) words it ("each row
  gaining `class` and, for `built_as`, `counterpart`"); other rows carry no such key. Alternative: `counterpart:
  null` on every row. Reversible by: one line in `classify` and `--write`.
- DECISION X10G-WO1-4: MP-1 (a) predicts refusal code `feed_phase_unmodelled` (the reference's), which admission
  never produces, so such a row always fails C4 as section 2.2 requires. A unit refused at step 0 has `class: null`
  and is reported `C3 unclassified(<unit>, <method>, <definition>)` (C4 is not reported for it separately).
- DECISION X10G-WO1-5: report form. Each problem is one summary item prefixed by its assertion (`C1` ... `C9`),
  named by triple or entry; the summary's parenthesis gains `; classes built N, not_meaningful N, limitation N,
  built_as N, internal N`; each log line gains a last field ` | class <c>` (appended last so the existing log
  assertions in `tests/f6/test_coverage_ci.py` hold unchanged).
- Consumers of `table_format` (`openflowsheet-coverage-matrix-v2` -> `-v3`): `tests/f6/test_coverage_cases.py`
  (the format pin) and `tests/f6/test_admission_sides.py` (the verdict-half comparison now drops `class` and
  `counterpart` beside `case`). No other reader of the format; `x10g_reference.py` reads `refusal`, `admitted` and
  `case` only (its `--check` PASS on the v3 table). The table is a D16 benchmark artifact, not a plan section 2.1 or
  2.2 frozen interface; v3 is Amendment 8 (3), proposed (card pending, so the branch merges only after it).
- Inert edit: `case_revision`'s template load is annotated `dict[str, Any]` (mypy `no-any-return`, present at the
  base); no behaviour change.
- Finding for WO2: M6 cannot be built with `Registry.build` on edited built-in tables: the legacy payload schema
  refuses `selectable: true` on `wilson-ig-v1` (`extension_invalid`, pointer `/payload/selectable`). The control was
  run on a registry view that replaces the one descriptor after the build (`dataclasses.replace` of its document);
  WO2's test can do the same.

### Gate (WO1)

- The v3 table equals the base table row for row once `class` and `counterpart` are dropped (every verdict and case
  member unchanged; only `table_format` and the two keys move). Per-row classes against
  `docs/derivations/scripts/x10g_reference.json`'s 132 base rows: 0 class mismatches, 0 counterpart mismatches.
- Mutations, each `coverage_matrix.run("check", ...)` exit 1: M1 (syn001 entry deleted) 11 `C7 ... matched by 0
  entries`; M2 (entry `cubic.pr-v1`, `vocab:s:1`) `C7 stale limitation cubic.pr-v1 (vocab:s:1)`; M3 (`admit`
  without step 0a) 3 `C4 disagreement` at pr-c1 x decanter, flash, pump plus `3 admitted cases not VERIFIED` and the
  table differs; M6 (`wilson-ig-v1` selectable) 11 `C7 ... matched by 0 entries` plus the table differs.
- `coverage_matrix --check` at the WO1 head: exit 0, "clean, 132 triples (11 v2 native units x 12 methods x accepted
  definitions; 50 admitted, 50 cases VERIFIED; 82 refused; classes built 50, not_meaningful 3, limitation 13, built_as
  44, internal 22)". `x10g_reference.py --check` PASS on the v3 table.
- `tests/f6`: base 887b40b8 588 passed, 1 xfailed (1108 s); the first branch run 1 failed, 587 passed, 1 xfailed:
  `test_e_f6_4_an_untyped_builtin_refusal_fails_the_check` (its mutation sets a refused row's `refusal` to `None`;
  C7 read `row["refusal"]["params"]` and raised). Fixed before the commit (`_capability` reads a missing refusal as
  no capability); the three touched files then 22 passed. F0 `corpus_identity.py --check` PASS (M1 50/50 ... M9
  42/42). Surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`): 2545 passed, 28 skipped.
- ruff check and format clean on the touched files; mypy clean on `scripts/coverage_matrix.py` (the project's mypy
  `files` are `src` and `benchmarks`; the two test files keep their base errors on untouched lines).
- At the code commit fb74be32: `--check` exit 0 (counts as above); M1, M2, M3, M6 each exit 1 again with the same
  problems; `tests/f6` 588 passed, 1 xfailed (1076 s), equal to the base. Mutation scripts (not committed; WO2 writes
  the tests): the scratchpad's `x10g_mutations.py` (M1-M3) and `x10g_m6.py` (M6, registry view).

## X10G-WO2 (coverage CI tests; registration §13 row 2)

- DECISION X10G-WO2-1: C13-C15 and M1-M6 are in `tests/f6/test_coverage_ci.py` (new tests, existing ones kept).
  C13 pins `class_counts` 50/3/13/44/22 (and 132 rows); C14 checks the 50 reference rows `class: built`,
  `projected: false` are `built` in the committed table by triple; C15 poses `std.pump` with `work_model:
  incompressible` on `composed.wilson-ig-v2` by replacing the unit's `coverage.parameters.work_model` on a
  descriptor copy and calling `run_case`: `refused`, `construct_unavailable`, `params.construct`
  `property:v:composed.wilson-ig-v2` (also `foundation: F4-WO4`, not asserted).
- DECISION X10G-WO2-2: M1, M2, M3, M6 run `cm.run("check", ...)` with the mutation (tmp limitations file,
  monkeypatched `admission.admit`, a registry view swapping `wilson-ig-v1` to `selectable: true`), exit 1 and the
  summary names the entry (M1 `C7 limitation std.pump, syn001, ...matched by 0 entries`; M2 `C7 stale limitation
  cubic.pr-v1 (vocab:s:1)`; M3 `C4 disagreement(std.pump, composed.pr-c1-v1, mat-v1)` plus 3 cases not VERIFIED; M6
  `C7 limitation std.pump, wilson-ig-v1, ...`).
- DECISION X10G-WO2-3: M4 (C10, `max_components`) and M5 (MP-1 (a) admission step) are `xfail(strict=True)` with
  reason "X10G-WO3: ..."; neither mechanic exists on this head (`max_components` appears nowhere in `src`). WO3 turns
  them into real tests.
- Numbers: `test_coverage_ci.py` 13 passed, 2 xfailed (313 s); `tests/f6` 595 passed, 3 xfailed (1155 s);
  `coverage_matrix.py --check` exit 0; F0 PASS (M1 50/50 ... M9 42/42); ruff clean on the test file.
