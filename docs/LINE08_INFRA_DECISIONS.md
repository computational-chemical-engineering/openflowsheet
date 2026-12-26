# LINE08-INFRA-1 decisions: the generator checks

Brief `docs/briefs/LINE08-INFRA-1.md`. Files: `scripts/generator_checks.{yaml,py}`, `tests/test_generator_checks.py`,
`tests/test_generated_paths.py`. No generator and no generated file changed.

## Measured (TR09, 2026-12-24, list of 115 checks and 29 `not_a_check` rows)

| run | result | wall |
|---|---|---|
| `--all --workers 4` (`LINE07_CORES=4`) | 105 PASS, 2 FAIL, 8 UNMET | 2898 s |
| `--all --workers 1` (`LINE07_CORES=1`) | the same result for every check | 10643 s |

- **The 1800 s limit is missed.** The work is 10 643 s on one core: `s07_reference` alone takes 5399 (1363 s on four cores of
  its own), so four cores need at least 2660 s. The 753 s of the 2026-12-21 sweep was `s07` with its default of one
  process per host core; the estimate of 890 s took that for one core.
- Two ways to get under it, neither taken here: more cores (`s07` at `--jobs 4` sets a floor of about 1400 s), or `gmpy2`
  in the environment, which `mpmath` picks up by itself: one S07 fluid (Propane) went from 53 to about 32 s and
  `s08_reference.json` stayed byte-identical. That is a dependency change and needs its own decision.
- The tree is clean after both runs; no check writes into it.

## Failures at `main` (28aba08c2), both real

- `t07_reference`, claim GC-19 `effect_classes.rows_equal_operations`: 478a1e7a6 (X11-WO2) added the operation
  `fit_record` (right `draft`), and the frozen v17-c3 registration has no effect class for it. The script stops there, so
  GC-20 and the byte comparison of its six JSON files have not run since. **Design-lane question:** compare the
  registration with `operations.py` at the campaign's commit, or add an amendment as F8-1 did.
- `x10g_reference`, `KeyError: 'feed'`: 12f9ebd88 (F6-WO7b1) registered `std.pid`, whose descriptor has no
  `coverage.feed`; the parent 78d99c176 passes. The script needs to leave out units without a material port, or X10G
  needs a class for them.

## What the checks do not compare

Twelve generators re-derive their claims under `--check` but never read the file they emit: `k03`, `k04`, `k04f9`, `p02`,
`syn001`, `t01` to `t06`, `t05b` (`benchmarks/<id>/reference_values.yaml`). They are listed with `outputs: []`, so an edit
of those files by hand is not caught here. Emitted to a scratch file, eight are byte-identical to the committed ones
today (`k03`, `k04`, `p02`, `syn001`, `t01`, `t02`, `t03`, `t05`); `k04f9`, `t04`, `t05b` and `t06` were not tried.

## Choices

- **DECISION INFRA-1.** `s07_reference` runs with `--jobs 4`, not its default of one process per host core, so that its load
  does not depend on the host. Its output does not depend on `--jobs` (S07 spec §16.15). Alternative: `--jobs 1`, which
  makes it about 5400 s long.
- **DECISION INFRA-2.** `f6_sat_probe` runs with `--no-patch`: its ruling 1 is in `src/`, and its docstring names that
  as the check from then on. Both forms pass.
- **DECISION INFRA-3.** Checks beyond the bare `--check` that guard other committed files are entries of their own:
  `s05_reference --fb04`, `s10_reference --real`, `m06_w27_registration facts`, the second `m03_ipopt_inventory`
  workload, and `msg_catalogue check`.
- **DECISION INFRA-4.** `inputs` come from a trace of every file each check opened or directory it listed, widened to
  directories; `src/openflowsheet/**` where it read more than a dozen modules. Entries whose run stopped early were
  completed by hand (`t07`, `x10g`, `s07` and those with an absent prerequisite). Only `wo_ledger` has `null`: it reads the merges.
  `common_inputs` (`pyproject.toml`, the two lock files) make every check due.
- **DECISION INFRA-5.** With several workers a change of the tree can belong to any check then running. The suspects run again
  alone; if none repeats the change, all of them fail. Alternative: a worktree per worker, which loses uncommitted work
  and the ignored archives.
- **DECISION INFRA-6.** The runner also has `--id` (one check), `--logs` and `--root`, not in the brief; `--affected`
  counts untracked files. An UNMET check does not change the exit code, as the brief says, so read the count.

- **DECISION INFRA-7.** `cost_s` is from the one-worker run on one core; for the checks UNMET there, from the linked worktree or,
  for the three below, from the run that stopped at the missing package. It orders the run and sets the time limit (ten
  times the cost, at least 900 s).

## Not run on this machine

`s05_crosscheck` (iapws), `s10_records_vetting` (Cantera) and `x17_oracle` (chemicals). The other five UNMET checks (the W27
archive, `.venv-nlp`) pass in a temporary worktree linked to the main checkout's copies.

## INFRA-2 (2026-12-24)

- **DECISION INFRA-8.** `prepush.py` also runs changed `tests/web/*.test.mjs` with `node --test`. Alternative: pytest
  files only. A step is `UNMET` when nothing in it failed and a generator check was UNMET. `prepush.py` is a
  `not_a_check` row of `generator_checks.yaml` (it names other scripts' `--check`).
- **OPEN, design of x10g.** With the std.pid unit left out, `x10g_reference --check` still refuses: the claim "the
  committed triples are exactly the 156" sees 168, the 12 extra rows being std.pid's in `coverage-matrix.json`. In a
  scratch copy, restricting `committed` to units other than std.pid passes with identical bytes. Not applied: it
  narrows a registered claim.
- **Full set, missed.** 1942 s at 7 workers (limit 1800 s), load average 3.2 before and 1.8 after; 105 PASS, 2 FAIL
  (`t07`, `x10g`), 8 UNMET. `s07_reference` alone took the whole 1942 s (1412 s in the 2-worker pre-push run).
- **Pre-push time.** 164 s without the generator step. With it, 2811 s against `main`, where all 115 checks are due.
- **RULING on the open x10g point (orchestrator, 2026-12-24).** `std.pid`'s 12 rows are not filtered out. The claim now
  says the table holds exactly the 156 rows and one row per method for `std.pid`, each without a case
  (`no_material_case` where the method is admitted). Controls: a dropped row and a row with a case both fail. The
  emitted bytes are unchanged.
- **DECISION INFRA-9 (orchestrator).** `s07_reference` starts 4 processes and counted as one worker, so 7 workers put 10
  processes on 7 cores. A check now takes as many workers as its `--jobs` says (`Cores`), at most all of them.
  Alternative: `--jobs 1`, which takes 5595 s. Reversible by: `processes` returning 1.

## INFRA-3 (2026-12-25): the review's must-fixes and should-fixes

- **M1.** Steps `clean-tree` and `clean-tree-end`. The SUMMARY's sha is HEAD at the start of the run.
- **S1.** The line counts changed files that no row with `inputs` matches, `wo_ledger` aside.
- **S2.** A row differs when one of the fields the runner reads differs. A base whose list cannot be read counts as a base
  without one, so every row is due. A change of `common_inputs` or `requires` alone makes no row due.
- **S3.** `OPENFLOWSHEET_REQUIRE_COOLPROP=1` as `ci.yml` sets it: on Linux, and unset elsewhere.
- **S5.** New steps `collect-tests`, `surface-tests` and `web-tests` (all of `tests/web`, so `changed-web-tests` is gone).
  **Left:** the changed tests run again with CoolProp and `mcp` hidden.
- **N1.** A check's own group gets no signal from the terminal, so an interrupted run ends each group, and the runner as a
  program takes SIGTERM and SIGHUP as an interrupt. On Windows only the check's own process is ended.
- **Not done:** S6 (D08-T07-GC19), N2, N3.

Measured (TR09, scratch clones, 2 workers):

| run | exit | total | without generators |
|---|---|---|---|
| the review's three faults in one commit | 1, all three named | 438 s | 379 s |
| one line of a document | 0 | 375 s | 374 s |
| one comment in `adapters/experiments/request.py` | 0 | 638 s | 373 s |

The three tried faults of M2 each select their check and FAIL (`corpus_identity` M7 1/52; `t08_support_matrix`;
`e01_d04_inventory` "no D04 entry", for a new file under `src/openflowsheet/_data/assessment/`). `corpus_identity`,
`t08_support_matrix`, `e01_d04_inventory` and `x10g_reference` pass. `s07_reference` (5595 s) was not run.

## D08-T07-GC19 (2026-12-25): the T07 reference check judges again

- **RULING (design lane, R-1295; T07 spec Note A8-1).** Option (b): the frozen `effect_classes` of `v17-c3` plus the list
  `OPERATIONS_SINCE_C3` in `t07_reference.py` must equal the live non-`read` operations. Rejected: `operations.py` at the
  campaign's commit (CI clones hold no history, and it could never fail again); a new reference document (no expected
  value changes).
- **DECISION T07-1.** One list. `tests/test_t07_v17_c3.py` reads it from the script's source and its own `POST_C3_WRITES`
  is gone: X11-FIX extended that copy on 2026-12-17 and nobody saw that the script still failed. Alternative: two lists.
  Reversible by: the literal in the test.
- **DECISION T07-2.** The new claims are a group of their own, GC-21, counted in no document. A claim added to GC-19 or
  GC-20 changes `generator_claims`, so the bytes of `t07_reference_c3.json` or `t07_reference_f8.json`.
- **What had not run.** GC-20: 11 of 11. The six JSON files: all byte-identical, `t07_reference_c3.json` at `b839c85e...`
  and `t07_reference_f8.json` at `2e1dccec...`. No second failure was hidden, and no reference value changed.
- **Found: a missing input.** GC-20 reads `docs/decision-register.md`. The `inputs` of the row `t07_reference` were traced
  on a run that stopped before GC-20, so they lacked it, and an edit of the register did not make the check due. Added.
  `x10g_reference`, the other check that failed at that time, was traced again: its row is complete.
- **Not in reach of the check.** A listed commit is checked for its form only. `_source_rows` sees rows written as
  `_row("name", "right", ...)`; the test compares the imported `OPERATIONS`, so a row written another way fails there.

Controls, tried: `operations.py` with an unlisted `execute` operation (one problem, named); the list with `fit_record`
renamed and with its right changed (the test fails). GC-21 holds eight more in the script. The F7, TX, SCALE and X13 branches
add no non-`read` operation today (15 on each, `fit_record` included).
