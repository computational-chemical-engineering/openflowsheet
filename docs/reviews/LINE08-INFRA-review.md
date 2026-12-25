# LINE08-INFRA review: the check list and the pre-push command

Independent review of `wp/INFRA-1` at b29eab581, brief `docs/briefs/LINE08-INFRA-REVIEW.md`, 2026-12-24. No code changed.
Faults were planted in scratch clones outside the repository.

**Verdict: not yet. It may merge after must-fixes M1 to M3; all three are small.** The runner itself is sound: exit codes, the
timeout, the tree watch and the core count hold. The false PASSes come from what is compared (M1) and what is selected (M2, M3).

**The run that shows it.** One commit with three faults, then
`python scripts/prepush.py --base HEAD~1 --workers 2`: `SUMMARY prepush: 10 PASS, 0 FAIL, 0 UNMET of 10 steps`, exit 0.
At that commit `f2_basis_reference --check` fails (M1), `t08_support_matrix --check` fails (M2) and
`test_every_script_with_a_check_flag_is_listed` fails (M3).

## Must-fix

- **M1. It judges the working tree; the push sends HEAD.** `scripts/prepush.py:172-188`, `scripts/generator_checks.py:173-178`.
  Input: commit a wrong `f2_basis_reference.json`, repair it without committing. The diff from the base to the working tree is
  then empty, the check is not even due, and the command passes. The everyday form is a forgotten `git add`: an untracked
  module is seen by every local step and is absent in CI. Nothing in the output says the tree is dirty.
  Correction: a first step that FAILs when `git status --porcelain --untracked-files=all` is not empty, repeated at the end,
  and the HEAD sha in the `SUMMARY` line.
- **M2. Five rows lack inputs whose change makes them fail or can move them** (method under Q3).
  | row | missing | shown by |
  |---|---|---|
  | `corpus_identity` (F0, a CI step) | `tests/**`, `schemas/*` (673 files read) | one digit in a bundle under `tests/fixtures/f0/`: F0 FAIL, M7 1/52; not selected |
  | `t08_support_matrix` | `tests/**`, `schemas/*` (212 files) | a cited test renamed: FAIL; not selected |
  | `e01_d04_inventory` | `assessment/**`, `src/openflowsheet/_data/assessment/**` | a new data file: FAIL "no D04 entry"; not selected |
  | `s07_reference` | `benchmarks/s07/published_checks.yaml` | its sha256 is in `s07_reference.json` (`s07_reference.py:1809`, `:1933`); an edit does not select the row. The check was not run (5595 s) |
  | `x10g_reference` | `benchmarks/{m01,x08}/components.yaml`, `benchmarks/s10/records.yaml` | read in the trace; no failing edit tried |

  In the F0 case another due row (`f8_v1_replay_reports`) happened to fail, so that run as a whole was not a false PASS.
  `records_legacy_index` also reads `scripts/generator_checks.yaml` (note only).
- **M3. The list's own test is not run.** `scripts/prepush.py:44-48`. Input: a new script with `"--check"` and no row. The
  command passes; CI fails. Correction: `tests/test_generator_checks.py` and `tests/test_generated_paths.py` in `COUNT_TESTS`
  (13 s together).

## Should-fix

- **S1. A changed file that no row matches is not mentioned.** 2405 of 8537 tracked files match no row (`wo_ledger`, always
  due, aside); most are documents, 135 are under `scripts/`. The same holds for a changed `tests/` helper or fixture that is
  no `test_*.py`. Correction: print the count and the non-document names.
- **S2. A changed row does not make its check due** (`generator_checks.py:191-195`). Input: `--real` misspelt in the row of
  `s10_reference_real`: not selected, exit 0. Correction: a row that differs from the base's list is due.
- **S3. A skipped test counts as a pass.** A changed test file whose only test is skipped: `PASS changed-tests`, exit 0. It has
  happened (`docs/LINE07_DECISIONS.md:5358`: skipped locally, would fail in CI). Correction: print the skip count, and set
  `OPENFLOWSHEET_REQUIRE_COOLPROP=1` as CI does.
- **S4. `PYTHONPATH=src` is relative** (`prepush.py:74`). A child process in another directory imports the main checkout
  through the editable install: from `/tmp` the package resolves to `/home/.../OpenFlowsheet/src`, not to this worktree. I found
  no test that this misleads today (an AST search of `tests/` for `subprocess` calls with another `cwd`; helpers that
  hide the call would escape it). Correction: the absolute path, as `generator_checks.environment` has.
- **S5. Cheap CI failures it would still pass**, see Q2.
- **S6. `t07_reference` is red at `main`**, and due for any change in `src/openflowsheet/application/` or
  `docs/derivations/*.md`. The command then always exits 1, and a new T07 fault hides behind GC-19, where the script
  stops. Close D08-T07-GC19 before the command becomes a gate.
- **S7. `UNMET` exits 0, needs a decision.** It is documented (INFRA-6), but `prepush.py && git push` pushes. I would return 3
  from `prepush.py` when nothing failed and something was UNMET. In a linked worktree five of the eight UNMET rows are met
  in the main checkout.

## Notes

- **N1.** After a timeout the check's own child processes keep running and can still write to the tree (tried with a pool of 2: the
  row is FAIL, and a file appeared up to 8 s later). A process group that is killed as a whole ends that.
- **N2.** `outputs` says "the committed files the check compares". One digit changed in each of 91 outputs (rows up to 12 s, at
  most six per row): 87 caught, 4 not: `docs-site/messages/index.md`, `W27-registration-v2.md`, `e01-lca-licences.json`,
  `e01-data-licences.json`. Either the file is not generated or only a part of it is judged; I did not settle which.
- **N3.** The tree watch does not see ignored files, and the children inherit variables such as `PYTEST_ADDOPTS`.

## The questions

1. **False PASS.** Yes: M1 to M3, S1 to S3. These hold, each tried: a deleted script is due and FAILs; a renamed input makes its
   rows due (both names count); an unknown base exits 1 in both programs; a timeout is FAIL. By reading: a wrong list exits
   2, which `prepush.py` shows as FAIL; a stale `origin/main` only selects more. `--affected main` while on `main` selects
   nothing but `wo_ledger` and exits 0; the default base of `prepush.py` avoids that.
2. **Coverage.** I read the CI entries of `LINE07_DECISIONS.md` that a grep for red, failed or missed returned (about 30 runs)
   and the one red run in `REL070_DECISIONS.md` (124-140). Now caught: ruff, mypy, the registry pin, harvest counts, ledger, generated
   pages and routes, display reference, support envelope (once M2 is in). Still passing:

   | failure in 0.7 (line) | cheap addition | time |
   |---|---|---|
   | surface snapshots (1126, 4685) | `test_m02_schemas`, `test_m04_study_job` | 7 s |
   | schema fixtures, git separator (3980, 4173) | `test_t07_w5e_application_results`, `test_x07a_git_show_separator` | 15 s |
   | wheel record counts (1126, 2333, 5190) | `test_rel_wheel_f1_f3`, `_f2`, `_x17` | 41 s |
   | import error at collection (1118) | `pytest --collect-only -q` | 61 s |
   | a pin that moves with the version (REL070:131-133) | `tests/x17/test_x17_exposure.py`; its partner is in `PIN_TESTS` | 8 s |
   | CoolProp or `mcp` absent (2333, 6234, 6287) | the changed tests again with both hidden | their own time |
   | none seen, but free | all of `tests/web/*.test.mjs`, not only changed ones | 0.3 s |

   Not to be had here: Windows, macOS and ARM (3626, 2849), another CPU's last digits (3875, 3967), wall-clock limits (4856), and
   an ordinary test broken by a source change (2866), which needs the suite.
3. **The selection.** I traced every file opened, symlinks resolved, for 97 of 115 rows instead of five: 91 complete, 5 incomplete
   (M2 and the note under it), `wo_ledger` is always due. Not traced: the 8 UNMET rows and 10 long ones (`f6_sat_probe`, `k04f9`, `s02`,
   `s03`, `s05`, `s05 --fb04`, `s06`, `s07`, `t04`, `t05b`); of these I read only `s07` in full for its paths, and found its
   miss that way. `t07` stops at GC-19, so its trace is of the part that runs. Files read by a child `git` are not in the trace.
4. **Cores and the dirty tree.** No deadlock, by reading: a check takes its cores once, never more than exist, and gives them
   back in a `finally`. With fewer than 4 workers `s07` still starts 4 processes, so the default of 2 is exceeded. No wrong
   PASS from the charging rule: a change is charged to the check that ran alone, or to those that repeat it, or to all of them.
   An edit by a person during the run is charged to a check, as the docstring warns.
5. **x10g.** For the 156 rows, as strong as before: a dropped row and a changed class both fail. A second unit without a material
   port fails by name. For `std.pid` the claim is weaker: a dropped row and a row with a case fail, but a changed admission,
   a changed class and a duplicated row pass. `coverage_matrix --check` catches the changed class (tried), so nothing is lost while
   both rows run; both are due on that table.
