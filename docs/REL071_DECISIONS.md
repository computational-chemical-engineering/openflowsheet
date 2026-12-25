# REL071 decisions and findings (append-only; grep it)

Patch release 0.7.1. Card `ofs-08-patch-071` A (verified 2026-12-25). Brief: `docs/briefs/LINE08-REL071-K3.md` (on
`wp/D08-F7-CHECK`). Branch `wp/REL071` from v0.7.0 (`258705787`) with the repair `30bec9cc4`, `c02ea4a52`.

## REL071-K3 (2026-12-25): K3 = `ea2eab989`

- **Steps.** `b257e5f7e` RP amendment A-16 (R-1200); `ab968f11d` line file (R-1201); `9bfd97921` harvest; `7054f271b`,
  `3aaa22871` CHANGELOG; `ea2eab989` K3; `022dac835` A-16 corrected (docs only).
- **A-16.** No check in `scripts/` or `tests/` reads the branch: grep for `main`, `origin/main` and `refs/heads/main`; the
  one job bound to `main` is the documentation site's. So no code changed. Read through the GitHub API: environment
  `pypi` admits branch `main` and tags `v*`. Corrected after K3: `main` takes the README status, because
  `test_readme_current.py` wants the newest release named there (measured: `main`'s own README fails it once `RELEASED`
  holds 0.7.1, this branch's passes).
- **Trial merge into `main` (`git merge-tree`, main `2cb26d5f4`):** 11 files conflict, all version, envelope, harvest,
  CHANGELOG or register; none in `src/` but `__init__.py`.
- **Harvest.** REL070's manifest has 3 limitations and 0 non-pass checks, all classed P. `HARVEST_SIZE` (151, 1494, 205)
  -> (152, 1497, 205); matrix 1699 -> 1702 items, 97 -> 98 manifests, P 1198 -> 1201; `--check` 0 problems.
- **DECISION K3-1.** 0.7.0's CHANGELOG heading reads "released 2026-12-24", the text `main` has. Alternative: leave
  "unreleased". Reversible by one line.
- **DECISION K3-2.** The registered phrases stay 0.7.0's, "no W27 claim in 0.7.0" included, as 0.5.1 kept 0.5.0's. The
  0.7.1 notes must contain it word for word.
- **DECISION K3-3.** `main`'s fix of the manifest generator's temp root (`4e371dadc`, H-B-2) is not taken: it is not
  needed. H1's generator run must pass `--tmp` with a directory outside the repository.
- **Which releases have the error (runs on `git archive` trees of the tags).** `std.heater` revision, `p_spec` 2634450 K:
  v0.7.0 READY, CONVERGED, VERIFIED; here READY, then `solve` fails with `parameter_quantity_invalid(f5, p_spec)`. v0.6.0
  refuses every `std.*` document (`construct_unavailable`), v0.5.1 has no version 2 documents (`schema_invalid`). The
  Rankine example with a pump efficiency in K, as version 1 (all) and raised to version 2 (0.6.0, 0.7.0, here): refused by
  `validate`, `parameter_kind_unsupported(P.efficiency)`. So 0.7.0 only.
- **Surface.** `m07a_rc.py surface` at v0.7.0 and at K3: 26 of 26 each, 21 links, served digest `01991c15…` at both. The
  `V17 carry` fingerprint computed from both is `680bf0a9…3f26`, the recorded one: the scope is unchanged.
- **Preconditions at K3.** P1 45 of 45 packages; P2 holds since 0.4.0 (S15; the scripts are in the tree); P3 44 of 44 ADRs
  Accepted; P4 `RP.L01-L11: PASS`, `tree_problems` empty; P5 the defaults of RP §15 stand; P6 `ref-x86-64`.
  `evidence/REL071/` has no file.
- **A-16 control (i).** v0.7.0 is an ancestor of K3; `git diff v0.7.0 K3 -- src` is the repair's three files and
  `__init__.py`.
- Static: ruff check and format clean, mypy clean (574 files), node 105 pass, 0 fail. `coverage_matrix --check` clean (168),
  `registry_builtin --check` clean (101), `msg_catalogue check` PASS (538). The two digests of R-1135 pass at 0.7.1
  with their pins unchanged.
- **nlp tier at K3** (registered line, `env -i`, 20 modules, 215 ids, a clean clone): 208 passed, 7 failed; both inventory
  checks pass (G1 to G6), so no inventory is re-taken.
  - `test_m05_g10_replay.py::test_g10_in_process_replay` `[TR-E2]`, `[TR-E2-FAR]`, `[TR-E2-FD]`, `[LOOP-R]`, `[LOOP-S]`:
    the G10 records at version 0.7.0, which J re-takes. Control: with only `openflowsheet.__version__` set to `0.7.0` by a
    scratch pytest plugin, 5 passed.
  - `test_opt_cost_lca_nlp.py::test_g19_…` and `test_g20_…`: the clone had no `.venv` ("no interpreter with mpmath for
    the hand models"). With `.venv` linked in the same clone: 2 passed. A clone for the RC job needs it, or
    `OPENFLOWSHEET_HAND_PYTHON`; a worktree does not.
- **Full suite at K3, once**, clean clone at `ea2eab989` (clean and unmoved after), `wide.sh rel071-full tests`, 812 files, 2 parts:
  **1 failed, 26202 passed, 116 skipped, 227 deselected, 25 xfailed**, 6887 s and 7570 s; F0 PASS beside it (M1 50/50, M2
  61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42).
- **MISS against the acceptance.** The one failure is not a record that J re-takes: `tests/test_wo_ledger.py::test_live_ledger_passes`.
  `scripts/wo_ledger.py` judged the 0.7 ledger against every merge into `main`, so the 7 merges of the 0.8 line since v0.7.0
  have no row in it. Not caused by the version or the repair: same clone, branch `main` set to v0.7.0, 20 passed. CI has
  no local `main` on this branch, so there the test skips. This corrects "no code changed" and "no check reads the
  branch" above, and A-16's text.
- **DECISION K3-4** (`917467c1f`, after K3, no D2.4 path). The ledger's merges end at `v0.7.0` when that tag exists, as `main`
  already has it; its test and control are `main`'s. No merge of the 0.7 line leaves the check. After it: 20 + 1 passed, ledger
  problems 0. Alternative: leave it red locally. Reversible by that commit. The full suite was not run again.
- No G10 record fails in the default suite; the five fail in the nlp tier only (above).

## REL071-J (2026-12-25): J `905fdb06db1ed7da29df373cbb9966ac3cc93579`, proposed C `2944a87e01bf57dda23bac44a46f7e89058be474`

- Brief `docs/briefs/LINE08-REL071-J.md` (on `wp/D08-F7-CHECK`). Host SMM-TR09, kernel 6.12.86+deb13-amd64. Outputs, drivers and logs
  `~/.cache/line07/rel071-cut/`; the drivers are 0.7.0's with commits, trees and paths retargeted. No stop. No second run.
- Tree `rc-k3-071` at K3 `ea2eab989`: `git status --porcelain --ignored` 0 lines before G10 and IDAES (11:34:58 local), and 0 again
  after it was removed and added anew for REAL (11:38:31). Old values read from the committed records: version 0.7.0, host SMM-TR09.
- Proofs, all `PASS` with path=0 platform=0 other=0 environment=equal host=0 (changed-digests/digest/timing, version): TR-E2
  41/146/20, 4; TR-E2-FAR 79/320/35, 7; TR-E2-FD 70/215/20, 4; LOOP-R 91/285/26, 3; LOOP-S 37/124/20, 4; REAL 5/9/528, 0. IDAES
  `PASS differing= platform=0 inputs=0 other=0`, byte-identical, so not in the commit. The counts are 0.7.0's.
- Pre-check in a `run.sh` job with `LINE07_CORES=8`: `cpu.max` 800000/100000, `truths.fd_workers()` 7.
- **REAL**, 11:38:31, 12.6 cores idle: exit 0, 2070 s, DECISION_STABLE, T* 653.1500351610193, run_cold 32. 48 certificate walls are 0.88 to 1.02 times the committed ones, median 0.97.
  Mean 1.71 cores (3550 CPU-s), never throttled; load (1 min) 2.3 to 8.8, median 4.3.
- **J**: the same 42 paths as 0.7.0's J. At J: `test_m05_g10_replay` 5 passed; REAL `--replay` REPLAY PASS differences=0; retake and
  journey-record tests 227 passed, 8 deselected; step 14's line in the clean tree `rc-j-071`: exit 0, both inventory checks passed, 221 s.
- **Journey**, `rc-j-071` added anew at J (0 lines), 12:21:32: exit 0, 4659 s, refined. R0 INDIFFERENT, R1 DECIDED, R2
  SURROGATE_NOT_PROMOTABLE, R3 DECISION_STABLE, T* 653.1500351610193, J* 0.4524965242483627 mol/s. Walls R0 5.04, R1 2202.0 (budget
  5400), R3 2044.2 (budget 14400), re-solve 405.1, journey 4656.3 s (0.7.0: 4786.2). Mean 1.32 cores (6129 CPU-s), never throttled;
  load 2.1 to 8.1, median 4.0. It ended at 13:39:11, the last 8-core job of this work order.
- **Proposed C**: J plus the 12 record files. `journey.json` against 0.7.0's `b5a77800`: 71 of 10794 leaves (wall_s 27, digest 41,
  m05_record 2, commit 1), no other leaf, every number bitwise. Coupling 34/34/34/30, m05 study 15/446, ledger, store and environment 0;
  experiments 148/228 and 48/144, both NORM-EQUAL (`logs/compare.txt`).
- At C in clean `rc-c-071` (0 lines): `check` ACCEPT; replay bitwise with `PYTHONPATH=src` (27 s) and with step 15's environment (26 s);
  `journey_carry(J, C)` carried, differs=(); `test_m07_journey_record` 158 passed, 9 deselected.
- `git diff --name-only K3 C`: 42 `benchmarks/m05/records`, 12 `benchmarks/m07/journey/<J>`, 3 `docs/`, `scripts/wo_ledger.py` and its test.
- Driver changes besides the paths: REAL taken out of `retakes.sh` (it has its own job); `with_uptime3.sh` waits at most 10 min for idle
  cores, not 60. No register number was used: nothing was decided.
- Not done: no RC job, push, merge or tag; the full suite was not run at J or C. The run trees are removed.
