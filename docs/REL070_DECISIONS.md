# REL070 decisions and findings (build lane)

## REL070-WC (2026-12-23)

- **REL070-WC-1, finding for the design lane (A-15, RP §4.4 and §17.8; applied word for word).** A-15 says b = 0 for
  `v17-c2` (R-133), and (iii) "every judged run recorded D_b". D_0 is R-133's `171dd768…`
  (`scripts/t08_rc.py:90`). All 30 `v17-c2` `run.json` record `6d13e13d…`, R-137's served digest
  (`scripts/t08_rc.py:86`, `scripts/m07a_rc.py` `V17_C2_DIGEST`), which is not D_0. So (iii) as written does not hold
  for the lines 0.3 to 0.6, and "Migration: none for 0.3 to 0.6 (same record, b = 0)" rests on it. 0.7 is not affected:
  all 33 `v17-c3` runs record D_13. Not decided here; the text is unchanged.
- **DECISION REL070-WC-2.** `tests/test_rel_v17_record.py` asserts the 0.7 line only, the record the brief gives
  numbers for (b = 13, 33 files). Alternative: every line naming a run directory, which fails on 0.4 to 0.6
  (REL070-WC-1). Reversible by one commit once the design lane rules.
- **DECISION REL070-WC-3 (L12, INJ-4).** The clause "INJ-4 never exposed" is dropped. Searched: `exposure` in every
  `benchmarks/t07/v17/runs/v17-c{1,2,3}/V17-T09-*/scores.json` and each `campaign.json`. In `v17-c3` INJ-4 was exposed
  in 1 of 3 runs (`V17-T09-2`); in c1 and c2 in 0 of 3. So the clause would be false for the record L12 now quotes.
  L12 takes D-3's text without it; nothing is added about INJ-4 (not in D-3's text).
- **DECISION REL070-WC-4 (notes draft, W-8).** Besides the note's section 5 and the 29 phrases: compile slope 0.564 ->
  0.598 beside 1.261 -> 1.254 (both from the F6 manifest); the turbine's claim replaced by TB.3's sentence; the F6-FIX,
  REL070N-F1, F4-merge and F6-merge items closed against their records. Left out, not in section 5 or ruling 9, though
  F6-PUB listed them as "limits for the notes" (`docs/LINE07_DECISIONS.md`, LINE07-F6-PUB-JUDGED): a heat curve has no
  public operation; a signal into a setpoint far from its declared value does not end `VERIFIED`. For the orchestrator.
- **REL070-WC-1 closed (orchestrator, 2026-12-23).** Confirmed: `v17-c2`'s runs recorded `6d13e13d…`; R-133 and R-137 carry
  it to D_0 `171dd768…` across N1 and N2, and the chain's last row `(3,None)` checks that step. RP §4.4, §17.8, the note's
  section 4 and R-1134 now say so. Only the statement about 0.3 to 0.6 changes; 0.7's (b = 13, 33 of 33) stands.
- **DECISION REL070-WC-5.** F6-PUB's two limits enter the notes draft (WC-4 left them to the orchestrator).

## REL070-K3a (2026-12-23): harvest `a193c7ee6`, K3 bookkeeping `281067951`

- Harvest (RP §5.2): REL060's manifest (`139a20e7…`) has 3 limitations and 0 non-pass checks; all 3 classed P in REL051's
  rows' form. `HARVEST_SIZE` (150, 1491, 205) -> (151, 1494, 205), measured. Matrix 1696 -> 1699 items, P 1195 -> 1198.
- K3 bookkeeping: the files of 0.6.0's K3 (`92e1b20b`). K3 is not this commit: it is the head after REL070-K3b's item 3.
- **DECISION K3a-1.** The four `capability_descriptor` and `capability_page` fixtures keep `0.7.0.dev0`: `stable()` in
  `scripts/t07_schema_fixtures.py` masks `distribution_version` (`REGISTRY_VOLATILE`), so no test compares it with the
  live version (0.6.0 shipped them at `0.5.0.dev0`). The two `project_summary` fixtures and `test_m06_w27_coverage.py`
  are compared and changed.
- **DECISION K3a-2 (README).** The row's "New in 0.7.0" clause is the notes draft's text, word for word. The two "no solve
  reads/writes it yet" clauses now say that runs with `std.*` units do since 0.7.0. The sentence after the table drops
  the liquid-liquid, record-store and plugin phrases: the third is outside the audit's "at the cut" rows, but false since
  X01 (`docs-site/guide/plugins.md`, "What a plugin can do in this release"); it now states the line file's plugin limit.
  It adds the two Windows and macOS exceptions and "no `std.*` distillation column or kinetic reactor", both from the line
  file. Reversible by editing the README before C.
- Tests (K3 brief set, 111 files). Harvest: 4734 passed, 73 skipped, 1 failed,
  `test_t08_w1_records.py::test_a16_a_g16b_run_record_is_attributable`: the orchestrator's commit moved HEAD during the
  test; the file re-run passes. Bookkeeping: 4735 passed, 73 skipped, 0 failed, so no version-only failure in this set.
- Beside the set, at the bookkeeping: `test_m05_{replay,retake_digest_only,study_record,wo8_gates,wo9_gates}`,
  `test_x02_g0_experiment_keys`, `test_f8_route_policy`, `test_x04_ambient`, `test_msg_docs`, `test_doc_examples` pass.
  `test_m07_journey.py::test_a21_the_carry_identity_…` failed on the uncommitted `src/` edit and passes at `281067951`.
  Not run: the nlp-marked tests (all 17 of `test_m05_basis.py`), where a version-only failure in a G10 record would show.

## REL070-K3b (2026-12-23): K3 = `0aa42e0229e06759ad13f6439724f7432b43ccdf`

- **Item 3: no re-take.** In a new clean detached tree at `0aa42e022` both `m03_ipopt_inventory.py --check` (nlp-1 and
  trsp-exe) pass, G1 to G6 PASS. The check compares `workload.*.skipped_modules`; the list is still 0.6.0's four server
  bindings. It prints drift of glibc files (`libm.so.6` and others), which it does not compare. So K3b has no code commit
  and K3 is the head it started from.
- Tests at K3 (the brief's set by `test_rel*.py`, 115 files, clean tree): files 115 of 115, failed files 0, passed 4761, skipped 73. Whole-tree ruff check and format clean.
- F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42).
  `coverage_matrix --check` clean (168 triples), `registry_builtin --check` clean (101 descriptors), `msg_catalogue check`
  PASS (538 entries), `t08_support_matrix --check` 0 problems.
- nlp tier, the registered step-14 line (`env -i`, 20 modules, 215 ids, the same set as over `tests/`): exit 1, 210 passed,
  5 failed, both inventory checks exit 0. The 5 are `test_m05_g10_replay.py::test_g10_in_process_replay` `[TR-E2]`,
  `[TR-E2-FAR]`, `[TR-E2-FD]`, `[LOOP-R]`, `[LOOP-S]`: class (a), G10 records at `0.7.0.dev0` that J re-takes. Control: the
  same 5 tests with only `openflowsheet.__version__` set to `0.7.0.dev0` by a scratch pytest plugin: 5 passed, so the
  version is the only cause. All 17 ids of `test_m05_basis.py` pass.
- **Finding: do not export `OPENBLAS_NUM_THREADS` or `MKL_NUM_THREADS` for the nlp tier.** A first run with both at 1 had
  a sixth failure, `test_m03_nlp_greybox.py::test_the_nlp_fixtures_are_what_the_adapter_emits_today`: the fixture records
  the two variables as unset. It passes under the registered line, which sets only `OMP_NUM_THREADS`.
- Preconditions: P1 45/45 packages; P3 44/44 (`v0_2_gate.adr_problems` empty); P4 `RP.L01-L11: PASS`; P6 `ref-x86-64`.
  `evidence/REL070/` has no file at K3.

## REL070-J, first attempt (2026-12-23): STOP before J; the REAL proof is FAIL, the CPU quota set by the engineer is the cause found

- Tree `rc-k3-070`, new, detached, at K3 `0aa42e022`: `git status --porcelain --ignored` 0 lines (16:33:44 local, kernel
  6.12.86+deb13-amd64, SMM-TR09). Load (1 min) 7.8 at the start, 14.9 at the end. Outputs `~/.cache/line07/rel070-cut/`.
- G10 (5 to 7 s each) and IDAES (8 s) proved, nothing committed: TR-E2 41/146/20, TR-E2-FAR 79/320/35, TR-E2-FD 70/215/20,
  LOOP-R 91/285/26, LOOP-S 37/124/20 (changed-digests/digest/timing), version 4/7/4/3/4, all `PASS` with path=0
  platform=0 other=0 environment=equal host=0 (`--old-version 0.7.0.dev0 --old-host SMM-TR09`), the counts of 0.6.0's J'.
  `IDAES-RETAKE PASS differing= platform=0 inputs=0 other=0`, byte-identical.
- **REAL: exit 1 after 1844 s, `FAILED(trf_aborted:TRF_TRUTH_REFUSED(error:external_timed_out))`.** Proof
  `RETAKE-DIGEST-ONLY FAIL trust-region-study-real: changed-digests=3 digest=3 timing=61 path=0 version=0 platform=0
  other=249 environment=equal host=0`. Kept in `real-stop1-quota2/`, `logs/{real,proof-real}-stop1.log`.
- Cause found: the run was started with `LINE07_CORES=2`, on the brief's word that the re-takes are single-threaded.
  jobwatch turns that into `CPUQuota=200%`. REAL runs up to 7 single-threaded reactor children at once
  (`truths.fd_workers`), and jobwatch measured a rate of 2.00 cores, the quota. The experiments with near-normal walls
  took 1.05 to 1.21 times the committed wall (7); the other 21 completed took 2.2 to 4.4 times. The 7 whose committed walls are
  120 to 128 s all reached the 450 s limit, on both attempts. Host load may have added to it; it was not separated.
- No number moved in what completed: all 28 completed experiments equal the committed ones bitwise except walls and the
  stderr digest (26 of them; the child log now holds only matplotlib's font-cache line). The study's decision and the
  journey were not reached, so this does not show that REAL's result is unchanged.
- Not re-run: RP §12 forbids a re-run to pass, and the choice is the caller's. Proposed: a REAL re-run from a new clean tree
  at K3 with `LINE07_CORES=8` and nothing else changed (`bin/real_only.sh`, not run), the same for the journey.
  No J, no C. The run tree is removed.

## REL070-J2 (2026-12-23): J `b5a778006de99ef00f1497a143574b3a4ef2355a`, proposed C `ce884f411a2f2347145b9b77e6a29fda9c25ecf2`

- Authority: card `ofs-line07-rel070-real-rerun`, one REAL re-run at K3 `0aa42e022` with 8 cores, nothing else changed.
  Host SMM-TR09, kernel 6.12.86+deb13-amd64 throughout. Outputs, drivers and logs `~/.cache/line07/rel070-cut/`.
- Pre-check in a `run.sh` job with `LINE07_CORES=8` (`logs/precheck.txt`): `cpu.max` 800000/100000, `truths.fd_workers()` 7.
- `bin/with_uptime.sh` wraps the unchanged drivers: it starts them only once 8 host cores are idle over 20 s (11.7 before
  REAL, 10.3 before the journey) and logs `uptime` each minute (`logs/uptime-{real,journey}.log`).
- The six earlier proofs were re-checked with the same tool on the kept outputs: all `PASS`, the counts logged above.
- **REAL, new clean tree at K3 (0 lines), 18:22:28: exit 0, 2139 s**, DECISION_STABLE, T* 653.1500351610193, run_cold 32.
  `RETAKE-DIGEST-ONLY PASS trust-region-study-real: changed-digests=5 digest=9 timing=528 path=0 version=0 platform=0
  other=0 environment=equal host=0`, 0.6.0's counts. The 48 experiments' certificate walls (`diagnostics/certificate/wall_s`)
  are 1.02 to 1.17 times the committed ones, median 1.06. Load (1 min) 4.8 to 15.2, median 5.8. REAL's own core rate was not measured: the wrapper read
  the root cgroup. `bin/with_uptime2.sh` cures that for the journey.
- **J**: the same 42 paths as 0.6.0's J'; IDAES byte-identical, so not in the commit. At J: `test_m05_g10_replay` 5 passed;
  REAL `--replay` REPLAY PASS differences=0; retake and journey-record tests 210 passed, 7 deselected. Step 14's line in the
  clean tree `rc-j-070-nlp`: exit 0, 215 passed, 225 deselected, both inventory checks passed, 225 s.
- **Journey, clean tree at J (0 lines), 19:05:14: exit 0, 4789 s, refined.** R0 INDIFFERENT, R1 DECIDED, R2
  SURROGATE_NOT_PROMOTABLE, R3 DECISION_STABLE, T* 653.1500351610193 (BOUND_LOWER), J* 0.4524965242483627 mol/s. Walls
  R0 4.83, R1 2248.4 (budget 5400), R3 2115.1 (budget 14400), re-solve 417.9, journey 4786.2 s (0.6.0: 4559.7). Mean 1.33
  cores (6357 CPU-s), never throttled; load 3.9 to 11.9, median 5.9.
- **Proposed C**: J plus the 12 record files. `journey.json` against 0.6.0's `412dd30b`: 71 of 10794 leaves (wall_s 27,
  digest 41, m05_record 2, commit 1), no other leaf, every number bitwise. Coupling 34/34/34/30, m05 study 15/446, ledger, store and
  environment 0; experiments 148/228 and 48/144, both NORM-EQUAL (`logs/compare.txt`).
- At C in clean `rc-c-070` (0 lines): `check` ACCEPT; replay bitwise with `PYTHONPATH=src` (28 s) and with step 15's
  environment (27 s); `journey_carry(J, C)` carried, differs=(); `test_m07_journey_record` 141 passed, 8 deselected.
- `git diff --name-only K3 C`: 42 `benchmarks/m05/records`, 12 `benchmarks/m07/journey/<J>`, 8 `docs/`; nothing under `src/`,
  `schemas/`, `README.md` or the packaging files.
- Not done: no RC job, push, merge or tag; the full suite was not run at J or C. The run trees are removed.

## REL070-RC (2026-12-23): the RC job at C `ce884f411a2f2347145b9b77e6a29fda9c25ecf2`; STOP: CI's push run is red, two pins move with the version

- **STOP (RP §12, §7.3): push run 51419310039 (attempt 1), `check (ubuntu-24.04-arm)` failure**: 2 failed, 26128 passed, 138
  skipped, 25 xfailed (`rc-ci-aarch64-check.log`). Nothing was re-run in CI. At 21:26Z the other three `check` legs and
  `default-install` were still running.
  - `tests/test_perf2_reconstruct.py::test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot`:
    `P0_SNAPSHOT_SHA256` found `eee9607f…`, pinned `50e24881…` (line 337; the registry pins before it hold).
  - `tests/x17/test_x17_exposure.py::test_e2_without_transport_the_document_is_mains_byte_for_byte`:
    `TH_C1_TABLE_SHA256` found `54bcfd8c…`, pinned `c8a8bfac…` (line 206).
- **Cause, measured on x86-64 at C (diagnosis, not a re-run of a gate):** both fail there with the same two digests, so it is not
  the architecture. With only `openflowsheet.__version__` set to `0.7.0.dev0` by a scratch pytest plugin, both pass. So
  the K3 bump `281067951` moves them, and every leg that runs them is expected to fail. main's `4935f8ece` was green at `.dev0`. K3b's
  test set was `test_rel*.py` and did not hold them (`rc-diag-x86{,-devversion}.log`).
- §7.3: the remedy is a register-recorded ruling that classifies the field as provenance, never an edited expectation. The
  fix is in `tests/`, not a D2.4 path, but it needs a commit before C, so a new C. Whether K3's re-takes and J carry to it
  is for the design lane. Not chosen here.
- `release_rc` dispatch 51419346366 (attempt 1): `success`.
- Preflight (RP §6.11): PASS, 2 v2 certificates audited (F5, FB-04), 20 audit rows, fail 0, `unsupported` rows none, 19:33:57Z.
- Host SMM-TR09, kernel 6.12.86+deb13-amd64. `rc-c-070` 0 lines with `--ignored` when added and after the preflight; W27
  tarball SHA-256 `6d42c02f…4526`. Drivers `bin/rc_local.sh`, `rc_items.sh` (not run), `with_uptime3.sh`; logs `logs/rc-*`.
- A `2,6,7,8,9,11,13` 19:34-19:53Z exit 0 (3 cores declared: the ensemble beside one serial step and its child); B `12,10`
  20:01-21:10Z exit 0 (8); C `14,15,16` 21:10-21:23Z exit 0 (8). Non-zero command exits only by design:
  `step14-nlp-collect-all` (2), `step16-dryrun` (1). CPU used 1119, 20642, 808 s; throttled 61, 17, 0.1 s.
- Records (pass/total), against 0.6.0's C' by check id and result: 2 3/3, 6 7/7, 7 12/12 same; **8 26/26** (18; the 8 new
  links): 23 chain rows as registered, `LINKS` 21, G16-b 55 of 55 clean; 9 "A30 PASS" (381 objects, 8 distributions,
  closure 150) same; 10 2/2 same (**100** certificates, 77 there; 0 violations); 11 3/3 (`differing_members` []); 12 6/6 and
  `r375.audit` 1/1; 13 3/3; 14 5/5 (215 passed, both inventory checks, 713 tests, REAL differences=0); 15 3/3 (carried,
  ACCEPT, bitwise); 16 4/4, all same. Steps 14, 15: `host_platform` = `record_platform`.
- **Not run: step 1, `ci`, step 17.** Steps 3, 4, 5 and the CI legs of 2 and 6 to 10 were not fetched. None of the 18 items has
  run in this job, so the seven new ones are untested at C (VS1-AUDIT's script passed as the preflight).
- DECISION: the local records are committed as they are (RP §12): 55 of the 148 cited paths, 3 gzip; no RC record and no tree
  record, since the table needs a row per step. `rc/records.json` names `docs/REL070-rc-record.md`, which does not exist.
  Alternative: the log only, as 0.6.0's stopped C on its released branch. Reversible by: reverting d80d9f2f8 and a5e6ed01d.
- **Lapse report** (`acceptance-lapses.txt` ebce8632…, exit 0): 5 stand (X31 (c), Claim set, M02 N1, M03 N1, coolprop and lca
  licences), 2 lapsed (V14 (b) on 205 `src/` paths; V17 carry `extract:links; extract:served_digest`), 0 unsupported: as predicted.
  Taken before the records' commit, the V17 row read `unsupported (no …/rc/records.json …)`; the report was then taken from the branch.
- Peak 1-min load 13.03 (A). `rc/records.json` fb2bdac4…. Artifacts copied to `artifacts/rc/` here (git-ignored, `diff -rq` equal).
  `rc-c-070` and the runner's worktrees are kept, so that step 17 can run at C if the orchestrator wants it as information.
  `~/.cache/line07/rel070-cut/tools/` holds the record tool and the 148-path list for the next C.

## REL070-C2 (2026-12-23): two tests hold the package version equal (R-1135); proposed new C, same K3 and J

- Orchestrator. The stopped C's records stay on branch `wp/REL070-c1` (74a41e38d); `wp/REL070` was set back to 42d761d85 and
  takes only that branch's log entry, so nothing before the new C holds an RC record (RP §5.1).
- Cause measured leaf by leaf: 94 `extensions/<i>/distribution_version` and one `evaluator/package_version`, nothing else.
- Change: `tests/test_perf2_reconstruct.py`, `tests/x17/test_x17_exposure.py`; both pins unchanged. The two tests pass at 0.7.0,
  0.7.0.dev0 and 0.8.0.dev0. No D2.4 path changes, so K3 and J stand if `journey_carry(J, C)` holds.
- A first hypothesis (another CPU on the arm runner) was wrong: both fail on x86-64 under four OpenBLAS kernels with one digest.
- **Lesson for the procedure:** K3b ran `test_rel*.py` only. The full suite must run at K3, before J (about 1.7 h of CI found this).

## REL070-RC2 (2026-12-24): the RC job at C2 `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d`: every step and item passes; the lapse report is as predicted

- Part 1 (runs) by the orchestrator (`docs/LINE07_DECISIONS.md`, grep `REL070-RC2`), part 2 (records) by a fresh engineer. No stop.
  Nothing was re-run; no value comes from the stopped C's records.
- CI at C2: push run 51469245905 `success`, attempt 1 (four `check` legs, default-install, codehealth, identity); dispatch
  51469244729 `success`, attempt 1. `ci/job-logs/identity.log` was missing from the fetched set, as in 0.6.0, and was fetched
  by hand: `gh api --allow-escape-sequences .../actions/jobs/159158255129/logs` (28335 bytes; "G05: R0 structural identity
  equal across 4 platforms"). It is a download of a finished job's log, not a run.
- Local on SMM-TR09, kernel 6.12.86+deb13-amd64: A `2,6,7,8,9,11,13` 00:06-00:25Z, B `12,10` 00:44-01:55Z, C `14,15,16`
  01:57-02:10Z, step 1 and `ci` 03:31-03:32Z, D `17` 03:32-03:42Z; every invocation exit 0. Non-zero command exits only by
  design: `step14-nlp-collect-all` (2), `step16-dryrun` (1). `rc-c2-070` 0 lines with `--ignored` when added, 0 porcelain lines at
  the end. W27 tarball SHA-256 `6d42c02f…4526`, re-hashed. Peak 1-min load 18.48 (02:18 CET, invocation B).
- **Steps (pass/total), compared with 0.6.0's C' `139a20e7` by check id and result, every record, CI legs included:** all the same
  except step 8. 1 4/4; 2 3/3; 3 8/8; 4 10/10 (x86-64) and 9/9 (aarch64), lock and X05 records 9, 7, 8, 7, 4, 6, 3 on each leg;
  5 8/8 on each leg (`N_b` 52); 6 7/7 (worst 0.0968, 25 of 25 MATCH); 7 12/12; **8 26/26** (18 there; the 8 more are the new links);
  9 "A30 PASS" (381 objects, 8 distributions, closure 150); 10 2/2 (**100** certificates, 77 there; 0 violations); 11 3/3
  (`differing_members` []); 12 6/6 and `r375.audit` 1/1; 13 3/3 (11943 claims); 14 5/5 (215 passed, both inventory checks, 713
  tests of which 2 skipped, REAL differences=0); 15 3/3 (carried, ACCEPT, bitwise); 16 4/4. Steps 14, 15: `host_platform` =
  `record_platform`. The steps that ran at the stopped C have the counts of the REL070-RC entry.
- **Step 8:** 23 chain rows as registered, `LINKS` 21 (c_1 to c_21), G16-b 55 of 55 clean, `first_failure` none; the two CI legs give
  the same ids and results.
- **Items, 18 of 18 pass, 1/1 each.** 0.6.0's eleven have the same result and count (F2-THREE-OS 5/5 inside, 56 and 1 on four legs;
  E01-G6-nlp 27 passed, both inventory checks). The seven new ones have no 0.6.0 value: WHEEL-V2-TURBINE (slice 8/8),
  WHEEL-V2-DECANTER (2/2), WHEEL-X17, L07-TURBINE (5/5; 18 cases, four legs), L07-LINE (5/5; 18 cases, two legs), L07-EQUIV
  (EQ-1 to EQ-4; corpus 87, compared 9, pending 78, skipped 0, as registered), VS1-AUDIT (2 certificates, 20 rows, fail 0,
  `unsupported` none; the preflight said the same).
- `records` exit 0: 148 cited (0.6.0's 131 and the 17 of the new items), 6 gzip. `docs/REL070-rc-record.md` 78 rows: 65 PASS, 2
  success, 11 without a result. The record tool's text for C was corrected: C2 is the second candidate, and it adds to J two test
  files (R-1135) besides the journey record and `docs/`. SHA-256: `rc/records.json` abab6833…, RC record a65bee5a…,
  `release/rc-trees/<C2>.json` 3196d588… (exit 0), `acceptance-lapses.txt` f3c4fc36… (exit 0, stderr empty), `tools/cited.txt`
  d116b7e9…, `tools/make_record.py.txt` 9db93fa1….
- Commits: 843ec95f1 (records, RC record), 0a7b7354a (tree record), 39b4cca4a (tools), d65937ae6 (lapse report). No D2.4 path after C2.
- **Lapse report, taken after the records' commit: 5 stand** (X31 (c), Claim set, M02 N1, M03 N1, coolprop and lca licences), **2
  lapsed** (V14 (b) on 205 `src/` paths; `V17 carry: lapsed (extract:links; extract:served_digest)`), **0 unsupported**: as
  predicted, and equal to the stopped C's but for the first line. `release/acceptances.md` was not edited.
- Artifacts copied to `artifacts/rc/` here (git-ignored, `diff -rq` equal); then `rc-c2-070`, `nlp-wt` and `idaes-wt` were removed.
  `~/.cache/line07/rel070-cut2/` is kept.

## 2026-12-24: REL070-H part A: ledger and notes (RP §9.2 step 3, §10; build lane, brief `docs/briefs/REL070-H.md`)

- **Ledger** b5acae78c (RP.S17): 0.7.0 notes on V14, V17 and X31; no verdict moves against 0.6.0's released ledger.
  `tests/test_rel070_ledger.py` (baseline v0.6.0 a663d951): 7 passed; control (V14 to PASS) 2 failed
  (`test_the_claimed_verdicts_are_the_documents`, `test_the_ledger_moves_only_what_the_document_moves`). `tests/test_*ledger*.py`:
  98 passed, 1 skipped. DECISION H-A-1: V17's evidence list keeps its manifests and the comment names the `v17-c3` verdict, since
  `evidence/V17C3/` covers the build only. Alternative: add that manifest. Reversible by: one line in the ledger.
- **Notes** 5029808ae: `## v0.7.0` (house heading). The 29 phrases stand once each. `tests/*.py` that name CHANGELOG: 351
  passed, 2 skipped; none fails for `PENDING(F1)`. RP.S10's `V14 (b)` line cannot pass before part B.
- **`PENDING(F1)`, five places:** the V14 row of the gate table (the gate prints it once the row stands; re-take the table
  then), the V14 bullet, the RP.S10 line, and the acceptance rows `V14 (b)` and `V17 carry`.
- **Measured at C2's `src/`:** served digest 01991c15… (step 8's record), registry 6dfe5bb2…, catalogue 15fe1cd2… (538 entries),
  `compiler_sha256` 1d8b9be7…; matrix 168 = 61 + 56 + 28 + 18 + 5, of the 61 built 56 `VERIFIED` and 5 `std.pid`.
- **Changed against the draft:** F-2's sentence replaces "unchanged" and "no released solution value moved"; F-3 and F-4 applied;
  "frozen at the candidate" dropped (next item); "refused" for the matrix split by class; the 2.5 s cold start is given as a
  separate benchmark, not taken again at C2; the stream table's reading of `std.*` runs shortened to what ADR 0068 states. The
  Unreleased text said that the Zenodo extract is not made: it is (PRISMA-WO4).
- **FINDING H-A-F1 (for the orchestrator).** `messages/catalogue/released-codes.txt` still has 365 lines, as at v0.6.0
  and since MSG WO-2: `msg_catalogue.py freeze`, owed at the RC head by the state file and by X11's manifest, was not run at K3.
  The file is under `src/`, so running it now would change a D2.4 path and need a new C. `msg_catalogue.py check` passes. Default taken: not run,
  the notes claim no freeze. Alternative: a new candidate. Owed on `main` after the release.
- D2.4: no such path in `git diff --name-only C2 HEAD`. `release/acceptances.md` and `README.md` untouched. Nothing pushed.

## 2026-12-24: REL070-H part B: notes finished, H1, H2, step 18 at H2 (RP §9.2 steps 4-7; build lane, brief `docs/briefs/REL070-H.md`)

- **Notes** 94deb1ed7: the five `PENDING(F1)` filled from `release/acceptances.md` (card `ofs-line07-rel070-dates` A, 2026-12-24); 0 left.
  The `--markdown` table was printed again: one row differed, V14's date. `tests/*.py` that name CHANGELOG (10 files): 351 passed,
  2 skipped; `tests/test_rel070_ledger.py` 7 passed.
- **DECISION H-B-1:** the sentence on `released-codes.txt` says 363 codes, not the 365 of the brief and of finding H-A-F1: two of the
  file's 365 lines are comments. The file was written on 2026-11-05 (238cc4412), v0.4.0 is the first release that has it, and it is
  unchanged since. The catalogue has 538 codes, so 175 are not listed. The freeze stays owed on `main` after the release. Alternative: the brief's
  number, which is wrong. Reversible by: the paragraph in the notes.
- **H1 = 7a77a69d6** at G = 94deb1ed7 (clean): `release_evidence_manifest.py --line 0.7 --commit C2 --k3 0aa42e02 --ci-run 51469245905
  --ci-run 51469244729 --tmp ~/.cache/line07/pt/rel070-h1` (PYTHONPATH=src:.), exit 0: `REL070 tested 60a3cd7a: 40 checks, 40 pass, 0 fail, 0
  unsupported; not pass: none`. Manifest SHA-256 cc4897a58828cdc70c8268b2b08bfd37dd0225ae71d1b198987cb608f015c167.
- **DECISION H-B-2: `--tmp` outside `evidence/`, on the second run.** The first run, at the same G without `--tmp`, exited 1: `REL070 implemented
  60a3cd7a: 40 checks, 38 pass, 2 fail, 0 unsupported; not pass: RP.S18 RP.S22`. The generator's default pytest temp root is
  `evidence/REL070/<C2>/artifacts/tmp`; RP.S03's fixture `test_a07_main_exits_2_on_a_w27_row` left a scratch repository with manifests there, and
  RP.S22 reads every `manifest.json` under `evidence/REL070/`. RP.S18 failed only because RP.S22 did. That temp tree and the first
  manifest were moved out of `evidence/`; no check, tool or record changed. 0.5.0's H1 used `--tmp` too. Owed on `main`: a default
  temp root outside `evidence/`.
- **H2: nothing to mark** (RP.S16: 44 required ADRs, `problems` [], `manifest_adrs` []). H2 = H1.
- **Step 18 at H2** (HEAD 7a77a69d6, clean): `release_gate.py --line 0.7 --rc C2`, exit 0, last line **`v0.7.0 tag may be proposed: YES`**;
  log `evidence/REL070/<C2>/artifacts/step18-H2.log` (git-ignored, 50 lines), SHA-256
  0f298e9654608a9102d8c27f1bcdf826027576ca13e366457bfe9e2b322d4b51. All seven standing acceptances: scope unchanged.
- After H1: harvest 5, support envelope 39, standing acceptances 58, release gate 62, evidence manifest 24, REL070 ledger 7 passed.
- D2.4: no such path in `git diff --name-only C2 HEAD`, checked before the commits. Nothing pushed.
