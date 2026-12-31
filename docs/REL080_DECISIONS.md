# REL080 decisions and findings (append-only; grep it)

Release 0.8.0. Branch `wp/REL080`. Line file `release/lines/0.8.json`, its note `docs/briefs/REL080-line-0.8.md`.

## REL080-K3 (2026-12-31): K3 = `614eecf6fb3da96cb621540f7c6e3b764af61797`

- **Steps** (brief `docs/briefs/REL080-K3.md`, from 0c5755d22): `bb334fc31` harvest; `c213ee8a7` released message codes; `cf2091d45`
  CHANGELOG; `614eecf6f` version and envelope. Item 4 has no commit, because no inventory is stale. So K3 is `614eecf6f`.
- **Harvest.** REL071's manifest has 3 limitations and 0 non-pass checks, all classed P in the form of REL070's rows. `HARVEST_SIZE`
  (161, 1556, 212) -> (162, 1559, 212), measured; matrix 1768 -> 1771 items, 105 -> 106 manifests, P 1253 -> 1256; `--check` 0 problems.
- **DECISION K3-1 (`c213ee8a7`).** The brief does not name the freeze of the released message codes; the notes draft lists it as open. ->
  `msg_catalogue.py freeze` run before K3: 77 codes added, 615 of 615. The file is under `src/`, so after K3 it would need a new candidate; at 0.7.0
  it was forgotten (REL070 H-A-F1). A listed code is only deprecated, not removed or renamed. Alternative: leave it at 538 and say so in the
  notes. Reversible by that commit, which needs a new K3.
- **DECISION K3-2.** The CHANGELOG entry is the draft without its evidence comments, which stay in the draft (no earlier entry has any). The points of
  "Unreleased" are in the entry, so that section is now empty. Alternative: keep the comments. Reversible by one file outside D2.4.
- **DECISION K3-3.** Three `PENDING` stay in the entry for what only the candidate decides: release candidate, verdicts and date; V17; the gate
  table. The other five are filled: the reactor job (run 52908924634 at `af57e4089`, three legs `success`) and four digests, equal before and after the
  version: served `f47762139e9d…` (c_33 the last of 33 links, 35 chain rows hold), catalogue `cb38f58dbbfa…`, registry `749e29c1c4b4…`,
  compiler `70343f4aaf71…`.
- **DECISION K3-4 (README).** The claims paragraph now names what is judged on Windows and macOS and the limits of the 0.8 phrases; the row gains
  "New in 0.8.0" from the notes. Alternative: change the numbers only, which leaves "no kinetic reactor", now false.
- `RELEASED` is unchanged: it already holds 0.7.1, and 0.8.0 enters after the tag. The two digests of R-1135 pass with their pins unchanged.
  `tests/test_x07b_environments.py:406` keeps `0.8.0.dev0`: it sets a development version on purpose.
- **Inventories, in a clean detached worktree at K3.** `m03_ipopt_inventory.py --check` (NLP-1 and trsp-exe, G1 to G6 PASS each) and
  `environment_inventory.py --env --check` (179 loaded libraries) reproduce the committed records; `environments verify` says "as locked". No
  re-take. The records of Linux aarch64, macOS arm64 and Windows x86-64 pass `--check --recorded`, which judges the record against the packaged locks and does not
  build the environment. The CI job `environments` (item `X07B-ENV`) makes them again at C; until then a stale loaded library there is not excluded.
- **A-18 part (3).** Files of the scopes M02 N1 (`adapters/`, all of it), M03 N1 and the licences that differ from `a572b1d0e`: none.
- **Preconditions at K3.** P1 49 of 49 packages; P2 holds since 0.4.0 (not measured again); P3 49 of 49 ADRs, `adr_problems` empty (control: without
  ADR 0066 it reports it); P4 `RP.L01-L11: PASS`; P5 the defaults of RP 15 stand (not measured); P6 `ref-x86-64`. `evidence/REL080/` has no file.
- **Lapses at K3 against the line note, section 5.** As predicted: Claim set and X31 (c) stand; V14 (b) and M02 N1 lapse; M03 N1 and the licences
  cannot be evaluated (`scripts/build-m03-ipopt-env.sh`, `lca-pip.lock` gone). One differs in form: `V17 carry` reads "unsupported", because
  `rc/records.json` exists only after the RC job; the predicted lapse (21 links to 33) shows at C.
- **Static.** ruff check and format clean, mypy clean (718 files), node 105 pass, 0 fail; registry 129 descriptors, catalogue 615 entries,
  `doc_pages`, `coverage_matrix` (240 triples), support matrix: all clean.
- **Wheel at K3:** `wheel_data_check.py` PASS in its five modes: plain, `--f1-f3`, `--f2`, `--x17`, `--l08` with its controls.
- **`prepush.py` at K3:** 15 PASS, 0 FAIL, 1 UNMET of 16. In the UNMET step 115 generator checks pass, 0 fail, 9 had no prerequisite: the two inventories run
  above by hand, and seven **not checked here**: `c2_openidaes450_facts_v2`, `m06_w27_facts`, `m06_w27_acquire` (archive), `s05_crosscheck` (iapws),
  `s10_records_vetting`, `x13_records_vetting` (Cantera), `x17_oracle` (chemicals).
- **nlp tier at K3** (step 14's commands of `release_rc_local.py`, `env -i`): 221 passed, 5 failed; the M05 and M03 modules with every mark: 714 passed, 5
  failed (the same), 2 skipped; the trust-region study's REAL record `REPLAY PASS REAL differences=0`; the fixtures' comparison `recorded class`.
  The 5 are `test_m05_g10_replay.py::test_g10_in_process_replay`, first error lines "G10 TR-E2: 107 differences", "TR-E2-FAR: 185", "TR-E2-FD: 107",
  "LOOP-R: 147", "LOOP-S: 105": records at `0.8.0.dev0` that J re-takes. Control: with only `openflowsheet.__version__` set to `0.8.0.dev0` by a scratch
  plugin, 5 passed.
- **Tests per commit.** At `bb334fc31` the K3 set, 112 files: 4937 passed, 73 skipped, 0 failed. At `614eecf6f` before the commit, eight files on the version and the pins:
  520 passed, 10 skipped. `c213ee8a7` and `cf2091d45` had no test run of their own; the full suite at K3 covers them.
- **Full suite at K3, once**, clean detached worktree (clean and unmoved after), `wide.sh rel080-full tests`, 943 files, 2 parts: **1 failed, 29624 passed, 123
  skipped, 239 deselected, 30 xfailed**, 9671 s and 11948 s. F0 PASS beside it (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42).
- **STOP, for the orchestrator (RP 12; the brief: a failure that is not a record J re-takes).** `tests/test_t07_conformance.py::test_the_budget_of_the_scenario_runs`:
  "assert 200.16 <= 120.0" s wall for the six scenario runs (cli 46.4, http 23.7, mcp 19.4, mcp-http 18.4, the other two cut off in the message). No other test of the file failed. Expectation not edited.
  - It is no slowdown of the code: the file alone, alternating, K3 50.3 and 56.9 s, base 0c5755d22 52.9 and 56.4 s. It passed at `bb334fc31` in the K3 set.
  - **The cause is not established.** Two guesses were tried and neither gave the slow run: K3 in a 3-core job beside F0 and a second test process, 55.3 s
    (6 throttled periods); the first eight files of its shard in the same process and order, 50.1 s (680 passed). In the failing run it ran 07:12 to 07:16
    CET, after F0 (ended 06:53), beside the other shard, `prepush.py` and until 07:13 a one-core job of another session. The load then was not recorded.
  - Precedent: RULE CH07-VR-RULE-1 (`docs/CH07_DECISIONS.md`) takes this test as a wall-budget test when a comparison of base and head shows no slowdown. **Proposed:** apply it and
    keep K3; CI judges the test again at C. Alternative: one more full suite at K3 on a quiet host (about 3.3 h). Not chosen here.
- No G10 record fails in the default suite; the five fail in the nlp tier only (above).
- Not done: J, C, the RC job, any push, merge, tag or dispatch. The run worktrees are removed.

## REL080-J (2026-12-31): J `f09ced914c11f995ac44e52634a6bc2205a12a36`, proposed C `a354224b3a0dc8b7c708e932e176f161414eebd5`

- Brief `docs/briefs/REL080-J.md`. Host SMM-TR09, kernel 6.12.86+deb13-amd64. Outputs, drivers and logs `~/.cache/line07/rel080-cut/`; the drivers are
  0.7.1's with commits, trees, paths and versions retargeted. No stop. REAL and the journey ran once each.
- Tree `rc-k3-080` at K3 `614eecf6f`: `git status --porcelain --ignored` 0 lines before G10 and IDAES (13:01:56 local), and 0 again after it was
  removed and added anew for REAL (13:05:28). Old values read from the committed records: G10 version 0.8.0.dev0, host SMM-TR09, platform
  Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41.
- Proofs, all `PASS` with path=0 platform=0 other=0 environment=equal host=0 (changed-digests/digest/timing, version): TR-E2 41/146/20, 4; TR-E2-FAR
  79/320/35, 7; TR-E2-FD 70/215/20, 4; LOOP-R 91/285/26, 3; LOOP-S 37/124/20, 4; REAL 5/9/528, 0. IDAES `PASS differing= platform=0 inputs=0 other=0`,
  byte-identical, so not in the commit. The counts are 0.7.1's.
- **The rebuilt `.venv-nlp` changes no environment leaf:** the six sidecars are equal to the committed ones. Its 41 conda packages have the names, versions
  and builds of `.venv-nlp.before-0.8`, and its `*.dist-info` folders the same names. No environment difference had to be judged.
- Pre-check in a `run.sh` job with `LINE07_CORES=8`: `cpu.max` 800000/100000, `truths.fd_workers()` 7.
- **REAL**, 13:05:28: exit 0, 2139 s, DECISION_STABLE, T* 653.1500351610193, run_cold 32. 48 certificate walls are 0.91 to 1.07 times the committed ones,
  median 0.97. 3667 CPU-s, never throttled; load (1 min) 1.8 to 10.8, median 5.4.
- **J**: the same 42 paths as 0.7.1's J. At J: `test_m05_g10_replay` 5 passed (the five failures at K3 are cured); REAL `--replay` REPLAY PASS
  differences=0; retake and journey-record tests 244 passed, 9 deselected; step 14's line in the clean tree `rc-j-080`: exit 0, 226 passed, 225
  deselected, `recorded class`, both Ipopt inventories and the environment inventory passed, 251 s.
- **Journey**, `rc-j-080` added anew at J (0 lines), 13:48:21: exit 0, 4688 s, refined. R0 INDIFFERENT, R1 DECIDED, R2 SURROGATE_NOT_PROMOTABLE, R3
  DECISION_STABLE, T* 653.1500351610193, J* 0.4524965242483627 mol/s. Walls R0 4.83, R1 2173.3 (budget 5400), R3 2077.9 (budget 14400), re-solve 425.2,
  journey 4681.3 s (0.7.1: 4656.3). 6129 CPU-s, never throttled; load 1.6 to 13.6 (peak 14:41), median 4.0; it ended 15:06:29.
- **Proposed C**: J plus the 12 record files. `journey.json` against 0.7.1's `905fdb06`: 71 of 10794 leaves (wall_s 27, digest 41, m05_record 2, commit
  1), no other leaf, every number bitwise. Coupling 34/34/34/30, m05 study 15/446, ledger, store and environment 0; experiments 148/228 and 48/144, both
  NORM-EQUAL (`logs/compare.txt`).
- At C in clean `rc-c-080` (0 lines): `check` ACCEPT; replay bitwise with `src` (29 s) and with `src:<nlp-test-tools>` (29 s); a control with
  `OMP_NUM_THREADS=2` is refused, exit 2; `journey_carry(J, C)` carried, differs=(); `test_m07_journey_record` 175 passed, 10 deselected.
- `git diff --name-only K3 C`: 42 `benchmarks/m05/records`, 12 `benchmarks/m07/journey/<J>`, 6 `docs/`.
- Driver changes besides the values: PYTHONPATH absolute; the tests at J and step 14's line side by side (`post_j_par.sh`); `with_uptime3.sh` waits
  at most 60 min for idle cores, as the brief says. Nothing was decided.
- Not done: no RC job, push, merge, tag or dispatch; the full suite was not run at J or C; the budget test of T07 (REL080-K3's stop) was not run again.
  The run trees are removed; the outputs are kept.

## REL080-C2 (2026-12-31): a test's own setup fails on Windows; proposed new C, same K3 and J

- **STOP at C `a354224b3` (RP 12): push run 52979533177 (attempt 1), `check (windows-latest, 1/2)` failure**: 3 failed and 52 errors, all in `tests/test_rel_wheel_l08.py`; nothing else in that part. Nothing was run again.
- **Cause, from the junit file of that job:** in the environment that the test builds, the probe answers "No module named 'pywintypes'" for the list of tools, so `data_files` fails and with it every test on a clean
  pair. The environment names the dependencies' folder in a `.pth` file. Python reads no `.pth` file in a folder that a `.pth` file adds, so `pywin32.pth` is not read, and `pywin32`'s folders and its DLL step are missing. An environment made by pip
  has `pywin32.pth` in its own folder. The product is not the cause. The test is of 12-31 (`df15628dd`) and had not run on Windows before C.
- **Change:** `tests/test_rel_wheel_l08.py`, `_environment`: on Windows only, the two folders and the import that `pywin32.pth` names are written in the same file. No expectation, check or product file changes. On Linux: 58 passed;
  a stand-in with a nested `.pth` file shows the same error before and none after.
- No D2.4 path changes, so K3 and J stand if `journey_carry(J, C2)` holds.
- **Lesson:** a test that is new after the last CI run of `main` first meets Windows and macOS at C. One CI run of the branch at K3, before J, would have found it.

## REL080-C3 (2026-12-31): the same test without the `server` extra; proposed new C, same K3 and J

- **Second fault of push run 52979533177, `default-install` failure**: 3 failed and 52 errors, all in `tests/test_rel_wheel_l08.py`; part 2/2 passed. C2 had not been pushed: it waited for this job. All other legs of that run succeeded
  (macOS, Linux x86 and arm, Windows 2/2, codehealth, identity).
- **Cause:** that job installs no `server` extra (T07 11.1: tests that need it skip). WL-7 reads the MCP binding's tools, so the probe answers "No module named 'anyio'" and `data_files` fails. The product is not the cause.
- **Change:** the fixture `probes` begins with `pytest.importorskip("mcp")`, as `tests/test_f3_operations.py` and the other tests of the binding do. No expectation, check or product file changes.
- **Measured** in a new environment with the `dev` extra only at the lock's versions: before, 3 failed, 3 passed, 52 errors (the CI job's figures); after, 3 passed, 55 skipped. With the extra: 58 passed, none skipped.
- The Windows change of C2 passed on a Windows runner: trial run 53002088792, 58 passed.
- No D2.4 path changes, so K3 and J stand if `journey_carry(J, C3)` holds.
