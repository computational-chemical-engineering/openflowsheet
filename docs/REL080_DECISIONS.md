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

## REL080-RC (2026-12-31): the RC job at C `98d31112676514219dce7cabbb192b019e14a1b2`: every step and item passes; `V14 (b)`, `V17 carry`, `M02 N1` lapse, `M03 N1` and the licences are `unsupported`

- Part 1 (runs) by the orchestrator, part 2 (records) by a fresh engineer (`docs/briefs/REL080-RC.md`, on `wp/D08-F7-CHECK`). No stop. Nothing was re-run;
  no value comes from the stopped candidate `a354224b3` or from 0.7.1's records.
- CI at C: push run 53012390204 `success`, attempt 1, `codehealth` too; dispatch 53012389189 `success`, attempt 1. `ci/job-logs/identity.log` was missing from
  the fetched set and was downloaded by hand (`gh api --allow-escape-sequences .../actions/jobs/164218239986/logs`, 35807 bytes; "G05: R0 structural identity
  equal across 4 platforms"). It is a download, not a run.
- Local on SMM-TR09, kernel 6.12.86+deb13-amd64: preflight PASS 17:57Z (2 certificates, 20 audit rows, fail 0); A `2,6,7,8,9,11,13` 17:57-18:17Z, B `12,10`
  19:45-20:51Z, C `14,15,16` 20:52-21:06Z, step 1 and `ci` 21:08Z, D `17` 21:08-21:20Z; every invocation exit 0; 0 porcelain lines at the end. Non-zero command
  exits only by design: `step14-nlp-collect-all` (2; 226 collected, 15 errors, all "No module named 'mpmath'"), `step16-dryrun` (1; `iapws95-v1`, W27-R63).
  Peak 1-min load 18.66 (invocation A).
- **Outside the job, at C** (read by this engineer in the orchestrator's logs, not run): full suite in four parts 29642 passed, 123 skipped, 0 failed (6335 +
  6344 + 9569 + 7394); V17-T10 7 of 7 (`rc/step8/t10.json`, a supplement of RP A-18 (iv), not a check of step 8).
  `test_the_budget_of_the_scenario_runs`, K3's recorded miss, passes by name in the push-run junit on the four check legs (step 1 and `step17/L08-LINE/`); the
  full suite writes no junit: its module is in part `s1`, which has no failure and no skip in that module.
- **Steps (pass/total), compared with REL071-RC (0.7.1's `2944a87e0`) by check id and result:** all 70 records of 0.7.1's committed set that carry a check list
  are present; 67 have the same ids and results. 1 4/4; 2 3/3; 3 8/8; 4 10/10 (x86-64) and 9/9 (aarch64), lock and X05 records as there; 5 8/8 on each leg
  (`N_b` 52); 6 7/7; 7 12/12; **8 38/38** (`LINKS` 33, G16-b 55 of 55 clean); 9 "A30 PASS" (381 objects, 8 distributions, closure 150); 10 2/2 (100
  certificates, 0 violations); 11 3/3; 12 6/6 and `r375.audit` 1/1; 13 3/3 (11943 claims); 14 5/5 (226 passed, 721 tests of which 2 skipped, REAL
  differences=0); 15 3/3 (J `f09ced91` carried, ACCEPT, bitwise); 16 4/4. Steps 14, 15: `host_platform` = `record_platform`.
- **Items, 21 of 21 pass, 1/1 each.** The 18 of 0.7.1 as there; new: `L08-LINE` (126 cases, 23 names, on each of four legs, none skipped), `X07B-ENV`
  (`environments` `success` on three legs, the eight reports of each leg PASS), `WHEEL-L08` ("wheel data check (L08): PASS").
- **Differences from 0.7.1, each with its cause.**
  - The three surface records of step 8: 26 -> 38 checks. `a37.item1.c_21_f5a11` gone; `a37.item1.c_33_r1461` and `a37.item2.c_22_f7a1` ... `c_33_r1461`
    (12 ids) new. Cause: the chain grew from 21 to 33 links with 0.8.
  - Four new records with a check list: the three new items and `step17/L08-LINE/junit-cases.json` (5/5). Cause: the line file `release/lines/0.8.json`.
  - Step 3: sdist members 700 -> 858, wheel 694 -> 852 (package files 573 -> 719: 0.8's new modules and data); `requires_dist` 20 -> 18: `packaging` and
    `pyomo` left the `nlp` extra (X07B-3a, `1be128aed`). Version 0.8.0.
  - Step 1's push run: each `check` leg's suite now runs in two parts. x86-64 26201 passed, 136 skipped -> 29617, 149; aarch64 26167, 138 -> 29587, 148.
    Cause: 0.8's tests; **not attributed per file** (0.7.1's junit is not on this disk).
  - Step 12's M02 junit 575 -> 634 tests: the `tests/test_m02_*.py` changed since 0.7.1 (mostly `kill_chain` and `reactor_platform`, X07b); not counted per file.
  - Step 13's M04 junit 1225 -> 1285: 10 new evidence manifests, 6 tests each in `tests/test_evidence_manifests.py`.
  - Step 14: nlp 215 -> 226 (20 -> 21 modules: `tests/test_f7_optimize_resume_nlp.py`, 1 test; the other 10 **not attributed per file**), M03/M05 all tiers
    713 -> 721 (changed `tests/test_m03_nlp_*.py`, `test_m05_*.py`). Collect errors 12 -> 15, as designed; which 3 modules are new was not determined.
  - Step 14 and `E01-G6-nlp`: `m03_nlp_check.sh` now verifies the environment, names its fixture comparison and runs `environment_inventory.py --check` (179
    libraries). Step 14 says `recorded class`; `E01-G6-nlp` says `none`, because `test_m03_nlp_greybox.py` is not among its modules. Its `pytest -m nlp` 27 -> 28.
  - Dispatch: 14 artifact directories and 13 job logs -> 17 and 16 (the three `environments` legs). `codehealth` is green (red at 0.7.1).
- `records` exit 0: 179 cited (0.7.1's 148 unchanged, 31 added: `L08-LINE` 3, `WHEEL-L08` 2, `X07B-ENV` 25, `t10.json` 1), 6 gzip.
  `docs/REL080-rc-record.md` 82 rows: 68 PASS, 2 success, 11 without a result (a hyphen, not the dash of 0.7.1's form; the second commit of the record), 1 supplement. SHA-256: `rc/records.json` bf482970..., RC record 10d25bf9...,
  `release/rc-trees/<C>.json` e1f050ee... (exit 0), `acceptance-lapses.txt` bc6ed3a3... (exit 0, stderr empty), `tools/cited.txt` da33d49a...,
  `tools/make_record.py.txt` b9aca9be....
- **Lapse report, taken after the records' commit (`dca11879b`): 2 stand** (X31 (c), Claim set), **3 lapsed** (`V14 (b)` on `src/`; `V17 carry` on
  `extract:links; extract:served_digest`; `M02 N1` on `adapters/external/child_process.py`, `launcher.py`, `windows_child.py`), **2 unsupported** (`M03 N1`:
  `scripts/build-m03-ipopt-env.sh` matches no tracked file; coolprop and lca licences: `benchmarks/e01/brightway/lca-pip.lock` matches no tracked file). This is
  the prediction of `docs/briefs/REL080-line-0.8.md` section 5 ("cannot be evaluated" is the tool's `unsupported`). `release/acceptances.md` was not edited.
- Artifacts copied to `artifacts/rc/` in `rel080` (git-ignored; `diff -rq` against `rc-c2-080` equal at the copy; `identity.log` and `step8/t10.json` added
  here). `rc-c2-080` is left standing for the orchestrator to remove; `~/.cache/line07/rel080-rc2/` is kept.

## REL080-H part B, item 0 (2027-01-01): the RC record's form

The bare dash of the gate's grammar (`scripts/v0_1_gate.py`) is back in the 11 supporting rows' Result cells (233982372 had replaced it), and row `8 (supplement)` is
a sentence under the per-step table with the same text, record path and sha256. Regenerated by `tools/make_record.py.txt`; no result, number or record changed
(179 cited as before; `rc/records.json` untouched). New SHA-256: `docs/REL080-rc-record.md` 7ac660a5..., `tools/make_record.py.txt` cb3688a5... (they replace
10d25bf9... and b9aca9be... above).

## REL080-H part B (2027-01-01): notes finished, H1, H2, step 18 at H2 (RP §9.2 steps 4-7; build lane, brief `docs/briefs/REL080-H.md`)

- **Item 0** 05fa8c87f (entry above). Step 18 then gave one reason, the missing manifest.
- **Notes** 4e5e0494f: the one `PENDING(F1)` is 2026-12-31 (card `ofs-08-080-release` A); the `--markdown` table was printed again, and one row differs (V14, its
  accepted clause); the heading reads "## v0.8.0 — released 2027-01-01". 42 test files that name CHANGELOG, README, the line file or the ledger: 1492 passed,
  5 skipped, 3 xfailed; F0 PASS.
- **DECISION H-B-1:** the heading is dated before the tag, as the brief says. Note: 0.7.1 reversed the same choice (f6c4e32d9: "unreleased" until the
  publication). Alternative: "## v0.8.0 — unreleased" until then. Reversible by: one line, before the tag (H1 and step 18 would be taken again).
- **H1 = b837e9fef** at G = 4e5e0494f (clean): `release_evidence_manifest.py --line 0.8 --commit C --k3 614eecf6f --ci-run 53012390204 --ci-run 53012389189
  --tmp ~/.cache/line07/rel080-h1tmp`: `REL080 tested 98d31112: 43 checks, 43 pass, 0 fail, 0 unsupported; not pass: none`. SHA-256
  ec0fc07c5a96f076c8373b520e49a65ad4f7603c3a3af1c86e1df96e9e045552.
- **H2: nothing to mark** (RP.S16: 49 required ADRs, `problems` [], `manifest_adrs` []). H2 = H1.
- **Step 18 at H2** (HEAD b837e9fef, clean): `release_gate.py --line 0.8 --rc C`, exit 0, last line **`v0.8.0 tag may be proposed: YES`**; log
  `evidence/REL080/<C>/artifacts/step18-H2.log` (git-ignored, 50 lines), SHA-256
  15d52454ea3906c6ed8a210782aa5904bc2dbea7634d9421251e4e8ec228cd65.
- After H1: 55 test files (the 42 above with the manifest, acceptance, harvest, envelope and gate files): 2957 passed, 66 skipped, 3 xfailed; F0 PASS.
- D2.4: no such path in `git diff --name-only C HEAD`. Nothing pushed.

## Publication (orchestrator, 2027-01-01)

- **CI at fb2aa630f, run 53064461546, two attempts.** Attempt 1 was red on `check (macos-latest)` by its upload step only: "Failed to CreateArtifact: Unable to make request: ENOTFOUND". Every check of that leg had passed (26269 passed, 0 failed), and `identity` compared three platforms.
  Attempt 2 ran that job again, nothing changed: `success` at 08:31Z, 26269 passed, `identity` "R0 structural identity equal across 4 platforms".
- Dry run 53064459813 `success`; step 18 at fb2aa630f YES. Card `ofs-08-080-release` A, verified again before the tag.
- **Tag v0.8.0** on fb2aa630f, pushed 08:33Z. Release run **53113741597** from the tag: gate, tag, build `success`; the user approved the upload; `pypi` `success` 13:41:50Z; GitHub release published 13:41:58Z.
- The files on PyPI and on the GitHub release have the same SHA-256: wheel e799a8aa28d3c000528623b2f49c711cf0e8c01e288ab06bad422b4642b03e99, sdist aa514716b78918045fc0fa91b7f21bcf71fe22491bbe1924f83bdb43cd91baa9.
- The heading in `CHANGELOG.md` has its date from this commit; the tag holds "unreleased", as at 0.3.0 to 0.7.1.
