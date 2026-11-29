# REL060 build decisions (append-only)

Build-lane choices made while implementing the 0.6.0 release's work orders, each with the
alternative and how to reverse it. The design authority is `docs/briefs/REL060-line-0.6.md`.

## LINE06-R-WV: `scripts/wheel_data_check.py --f2` (RC item `WHEEL-F2`, D-5 WV-1 to WV-6)

- **DECISION R-WV-1: the input assertions are their own check, `f2.inputs`.** D-5 ("Inputs")
  says the script asserts each raised document has `schema_version` 2 and N differs from its
  source only at `/materials/thermal_coordinate`, but gives that assertion no check id among WV-1
  to WV-5. Choice: a sixth check `f2.inputs` (after `wheel.built`), which must pass like the others
  for exit 0; it also carries the five document digests WV-6 asks for. Strictest reading: a wrong
  input fails the item by name instead of only through whatever the probes then do. "Differs only
  at" is read as "differs exactly there": N equal to its source (control (e)) fails `f2.inputs` as
  well as `f2.refusal`. Alternative: fold the clause into `f2.probes` (WV-2). Reversible by moving
  the `inputs_findings` clause into the `f2.probes` condition in `run_f2_checks`.
- **DECISION R-WV-2: WV-4's registry is read with `git show C:benchmarks/f0/corpus.json`**, not
  from the working tree, so that "at C" holds even if the checkout carried an uncommitted edit (the
  item already refuses a checkout whose HEAD is not C). Alternative: read the working-tree file, as
  `run_checks` reads `benchmarks/v03/registration.json`. Reversible in `run_f2_checks`.
- **DECISION R-WV-3: the probes record the thread variables they ran with**, and `f2.probes`
  requires each of `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` to be `"1"` on both
  sides, so WV-2's "both with ... = 1" is checked, not only arranged. Alternative: set them and not
  check them. Reversible by dropping the `threads` clause of `f2_findings`.
- **DECISION R-WV-4: a document's run in WV-3 also requires exactly one `run_manifest` output and
  every `artifacts` value to be 64-hex**; N's admission is a pass only as `{"admitted": ...}`, any
  other exception than `ApplicationError` is recorded as an error and fails WV-5. These make the
  check stricter than D-5's words without adding a value D-5 does not name.

## LINE06-R-FIX

- **DECISION R-FIX-1 (F-1): WV-5 records `{"admitted": bool(report.admitted)}` and requires `{"admitted": True}` for the base's v2.**
  An `AdmissionReport` with `admitted: false` is not an admission. Alternative: keep the type name. Reversible by
  reverting `ddf883ed`.
- **DECISION R-FIX-2 (F-2): the `junit-cases` tests build step 1's record with `step1_checks`, and `legs.junit` records
  `compared_with_step1` (the legs whose step-1 hash was found and compared).** Alternative: leave the silent skip.
  Reversible by reverting `d8e9fcab`.
- **DECISION R-FIX-3 (F-3, orchestrator: pin): `--case <file>::<test>=<N>` pins the matched count on every leg**
  (N a positive decimal integer, else exit 2); `legs.cases` fails on a leg whose count differs and records the counts.
  `F2-THREE-OS` pins 56 and 1 (measured on all four legs of run 46041020889). Alternative: four-leg equality only.
  Reversible by dropping `=N` from `release/lines/0.6.json` (the parser keeps the old form).
- **DECISION R-FIX-4 (N-1): controls for a push run not `completed` (fails exactly `legs.push_run`) and control (d)
  asserts `== {"legs.cases"}`.** Tests only. F-3 and N-1 share one commit (one test file).

## LINE06-K3 (2026-11-28): harvest `edbfde65`, K3 `92e1b20b43a011b5961b135d2b7c1ebfc80fd5d0`

- Harvest (RP §5.2): REL051's manifest (`ee934680…`) has 3 limitations and 0 non-pass checks; all 3 classed P in
  REL050's rows' form (no scientific judgement needed). `HARVEST_EXCLUDED = ("evidence/REL060/",)`. `HARVEST_SIZE`
  (111, 1188, 154) -> (112, 1191, 154), measured. Matrix 1342 -> 1345 items, P 841 -> 844; `--check` 0 problems.
  `evidence/REL060/` does not exist.
- K3: 0.6.0 in `pyproject.toml`, `__init__.py`, the two project_summary fixtures, `test_m06_w27_coverage.py`;
  envelope `v0.6-envelope-1` / `0.6.0` plus one header line; `ENVELOPE_ID`; `A10_PINS_0_6_0` (test_m07 sum and
  docstring, test_m07a loop, test_v03 `RELEASE_PINS`, swap control and a `pre_0_6_0` control). `RELEASED` in
  `test_v02_main_version.py` already holds 0.5.1; 0.6.0 enters after the tag, so nothing there at K3.
  `tests/fixtures/x06/pre_x06_policy_surface.json` keeps `0.6.0.dev0`: a snapshot taken at `aa5822ac`, and its test
  substitutes `__version__`.
- **DECISION K3-README: the status row's "New in 0.6.0" clause names F2 (material model, v2 specification and
  revision, lowered to the same solve), F8 WO1-WO3 as the bundle v2 format "no solve writes it yet" (WO6 wiring is
  0.7; `bundle_v2` is reached only by the CLI reader), X06's four capabilities, and "job resume is not in 0.6.0".**
  Evidence classes (F8-WO4) and per-platform records (WO5 has no real record yet) are left out. Alternative: a bare
  "Released in 0.6.0" row without a clause. Reversible by editing the README row (docs only, a D2.4 path: before C).
- Tests (K3 brief set plus the surface suites `test_t07_*`, `test_m07a_surface_chain`): 4284 passed, 73 skipped at
  the harvest and again at K3; no failure at K3. F0 at K3: PASS (M1 50/50 ... M9 42/42). Ruff check and format clean.
- Preconditions at K3: P1 all 28 packages have a `tested` manifest at an ancestor of K3; P3 36 of 36 required ADRs
  Accepted; P4 `RP.L01-L11: PASS`; P6 `ref-x86-64`.

## LINE06-J (2026-11-28): J `2eef9bafe986d10f21e4da61fb3ba266c4c614a0`, proposed C `c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f`

- Re-takes from clean `rc-k3-060` at K3 92e1b20b (`git status --porcelain --ignored`: 0 lines, 18:04:43; kernel
  6.12.86+deb13-amd64; load 0.35), recipe of 0.5.1's J' (`run_case` + `write_files`; scripts under
  `~/.cache/line06/rel060-cut/bin/`): five G10 4-7 s, IDAES 8 s, REAL 2011 s (DECISION_STABLE, T* 653.1500351610193,
  run_cold 32), all exit 0, file sets equal (51 files). Old version and host read from the committed records:
  `0.6.0.dev0` (G10, re-taken by 0252f93f), sidecars `SMM-TR09`, platform
  `Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41`.
- Proofs: five G10 PASS with counts equal to 0.5.1's (TR-E2 41/146/20, TR-E2-FAR 79/320/35, TR-E2-FD 70/215/20,
  LOOP-R 91/285/26, LOOP-S 37/124/20; path=0 platform=0 other=0 environment=equal host=0); REAL PASS changed-digests=5
  digest=9 timing=528 path=0 version=0 platform=0 other=0 environment=equal host=0; IDAES PASS differing= platform=0
  inputs=0 other=0 (byte-identical, not changed).
- **J = 2eef9bafe986d10f21e4da61fb3ba266c4c614a0** (42 files, on f1d3e40f). At J: `-m nlp test_m05_g10_replay` 5
  passed; REAL `--replay` REPLAY PASS differences=0 (7 s); retake and journey-record tests 193 passed, 6 deselected.
- Journey from clean `rc-j-060` at J (0 lines, 18:39:48), PYTHONPATH=src: exit 0, 4557 s, refined, R3
  DECISION_STABLE, T* 653.1500351610193.
- **C (proposed) = c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f**, the record under `benchmarks/m07/journey/2eef9baf.../`
  (12 files, file set equal to 0.5.1's). Against 0.5.1's record (6cf18bb1): journey.json 71 of 10794 leaves differ,
  the same classes and counts as 0.5.1 against 0.5.0: wall_s 27 (R0/R1 grid 9+9, budgets R0/R1/R3, accounting
  R0/R1/R3/journey/t_star_resolve, R3 t_star_resolve), digests 39 (coupling_sha256 R0/R1 grid and artifacts 9 each,
  R3 candidate coupling_record_sha256, parent_checks R3/journey run_sha256), `commit`, R3's `m05_record` 4 (path,
  sha256, offered.sha256, offered.anchor). Every number bitwise equal. The other files' counts equal the 0.5.0 to
  0.5.1 pair's (experiments 148/228, coupling 34/34/34/30, m05 experiments 48/144, m05 study 15/446: timing, digests,
  `run_commit`); both experiment stores equal after dropping timing and digest leaves.
- At C in clean `rc-c-060` (0 lines, 19:57:21): `check` ACCEPT; replay bitwise 26 s (PYTHONPATH=src) and 25 s
  (src:<nlp-test-tools>, step 15's line), tree clean after; OMP_NUM_THREADS=2 exit 2 (refused, as designed);
  `journey_carry(J, C)` carried, differs=(); `tests/test_m07_journey_record.py` 124 passed, 7 deselected.
  `git diff --name-only K3 C`: 42 m05 records, 12 journey files, 1 docs file (this log, before this entry).
- Load at the samples: 0.35 to 1.31 (1-min). No stop. Run worktrees removed; outputs kept in
  `~/.cache/line06/rel060-cut/`.

## 2026-11-28: the RC job at C (build lane, work order LINE06-RC); STOP: step 14 and E01-G6-nlp fail

- Host SMM-TR09, kernel 6.12.86+deb13-amd64 at every start. RC tree `git worktree add --detach
  .claude/worktrees/rc-c-060 c9380cac`; `git status --porcelain --ignored` 0 lines at 2026-11-28T20:01:53+01:00. W27
  tarball SHA-256 `6d42c02fdc7e8e4c81c861d77fd5b546198a2bfd7d9c87212c97149e50ea4526` (= the registered `6d42c02f…4526`).
  gh 2.105.0 (`/usr/bin/gh`, has `--json attempt`).
- Drivers `~/.cache/line06/rel060-cut/bin/rc_local.sh` and `rc_items.sh` (logs `~/.cache/line06/rel060-cut/logs/rc-*`,
  runner work `~/.cache/line06/rel060-cut/rc/`): `release_rc.py local --line 0.6` by `$R/.venv/bin/python -B` with
  `PYTHONPATH=src`, inputs as the work order, `--ci-run 46178795650`. A `2,6,7,8,9,11,13` 19:02-19:17Z exit 0; B `12,10`
  19:17-20:24Z exit 0; C `14,15,16` 20:24-20:36Z exit 1 (`record-step14`); after CI: `step1` exit 0, `ci` exit 0 (14
  artifacts, 13 job logs), D `local --steps 17` 21:44-21:48Z exit 1 (`step17-items`).
- DECISION: step 17 in its own `local --steps 17` after step 1 and `ci`, not inside C. F2-THREE-OS reads step 1's
  record and needs the push run completed; `local` builds cpvenv and venv-lca as RP names them. Alternative: `items`
  by hand with `local`'s argv. Reversible by: re-running step 17 that way.
- DECISION: the heavy-start wait is "1-min load < 12, at most 60 min" (0.5.1's was < 8, 2 h), since the orchestrator's
  gate ran beside this job and the rule bounds this job's threads, not the host's. No invocation waited.
- Records (pass/total): 1 4/4 (push 46178787013 `success`, attempt 1); 2 3/3; 6 7/7; 7 12/12; 8 18/18 (c_13 to c_1 as
  registered, G16-b 40/40); 9 "A30 PASS" (381 objects, 8 distributions, closure 150); 10 2/2 (77 certificates, 0
  violations); 11 3/3 (`differing_members` []); 12 6/6 and `r375.audit` 1/1; 13 3/3 (11943 claims); **14 4/5 FAIL**;
  15 3/3 (carried, ACCEPT, bitwise); 16 4/4. Steps 14 and 15: `host_platform` = `record_platform` =
  `Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41`.
- Items: WHEEL-F2 pass (wheel.built, f2.inputs, f2.probes, f2.v2_runs_as_v1, f2.r0_registered, f2.refusal);
  F2-THREE-OS pass (legs.push_run, junit, cases 56 and 1 on x86_64/aarch64/Windows-X64/macOS-ARM64, passed, same_set);
  E01-A48, S07-F8, MR12-coolprop, MR12-lca, E01-G5-lca, WHEEL-DATA, WHEEL-F1-F3, PTC-R1 pass; **E01-G6-nlp fail**.
- **Stop (RP §12): step 14 `a60.w24.nlp_tier_and_inventory` and item E01-G6-nlp fail with one cause.** Both run
  `scripts/m03_nlp_check.sh`: its `pytest -m nlp` passes (215; 27 for the item), then `m03_ipopt_inventory.py --env
  .venv-nlp --check` prints `--check FAILED: …/benchmarks/m03/ipopt-inventory-x86_64.json differs in workload` (exit 1);
  the trsp-exe check passes. Diagnosis (one re-take to scratch from the runner's clean nlp-wt at C, not a step
  re-run): the only difference is `workload.{nlp-first,project-first}.skipped_modules`, which now also lists
  `openflowsheet.application.bindings.mcp_http` (added by X06-WO1 4e1116eb, 2026-11-26); the committed inventory was
  last taken 2026-10-17 (33b03b63). Deterministic, not load. A fix touches `benchmarks/` (D2.4), so a new C; not chosen
  here.
- CI at C: push run 46178787013 `success` (attempt 1; check on 4 OS, default-install, identity, codehealth);
  dispatch 46178795650 `success` (attempt 1). `ci/job-logs/identity.log` by `gh api --allow-escape-sequences
  .../actions/jobs/141127617746/logs` (28331 bytes, raw form; "G05: R0 structural identity equal across 4 platforms").
- `records` (131 cited: REL051's 126 + WHEEL-F2's and F2-THREE-OS's record and log + `F2-THREE-OS/junit-cases.json`;
  `tools/cited.txt` 0924a45f…; 6 gzip) exit 0. `rc/records.json` 31927216e78a95652a52bd39dda8975ee06d4fae9b2b0d510b192c5e28d95cae;
  `docs/REL060-rc-record.md` fdf66667d1124f03f48a236718be6cd93d2a92f4561272a41d89db76f60f6443 (71 rows, 2 FAIL);
  `release/rc-trees/<C>.json` 55c91c2f7823e8a63860de34e4ebe036e7c6d04c85fa3fd284d98e5e1fff3af9 (exit 0);
  `acceptance-lapses.txt` 3ccb31c21bdf2d171805b1de7a6f13df9df3bfc39abeff94debce8fcd9c4a6e3 (`--lapses` exit 0, stderr
  empty; stdout committed as the file). Commits 74e4bf96, 0d01e5d6, 7ae666b6. No D2.4 path after C.
- Lapse report: 5 stand (X31 (c), Claim set, M02 N1, M03 N1, coolprop and lca licences), 2 lapsed (V14 (b) on 93
  `src/` paths; V17 carry `extract:links; extract:served_digest`), 0 unsupported; verbatim in the file.
- Peak 1-min load 19.23 at 19:36Z (invocation B, G11's pool beside the orchestrator's gate and other sessions); during
  step 1/ci/items 1.26. Artifacts (`<rc>`) copied to `rel060`'s `evidence/REL060/<C>/artifacts/rc/` (git-ignored, `diff
  -rq` equal) before `rc-c-060`, `nlp-wt` and `idaes-wt` were removed. `~/.cache/line06/rel060-cut/` kept.

## 2026-11-29: J' and C' (build lane, work order LINE06-J2): J' `412dd30b41bcacb1b90b7fa7294b32cff0347d2f`, proposed C' `139a20e774ee45c506a7577414f01231e12b5b42`

- Host SMM-TR09, kernel 6.12.86+deb13-amd64 at every start; `t08_rc.machine_class()` `ref-x86-64`. Drivers
  `~/.cache/line06/rel060-cut2/bin/` (the J drivers retargeted, plus `nlp_check*.sh`, `precond.py`, `vs_j.sh`,
  `compare.sh`, `classify.py`); logs `~/.cache/line06/rel060-cut2/logs/`.
- Preconditions at K3' `8583730c` (measured, nothing changed): P1 28/28 packages with a `tested`/`reviewed` manifest
  at an ancestor; P3 36/36 required ADRs Accepted; P4 `RP.L01-L11: PASS`; P6 `ref-x86-64`.
- **Premise correction: the committed G10/REAL/IDAES records at K3' are K3's, not J's.** K3' descends from f1d3e40f,
  not from J 2eef9baf, so the five G10 coupling records carry `openflowsheet_version` `0.6.0.dev0` (read from the
  files); sidecars `SMM-TR09`; IDAES platform `Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41`. The proofs therefore
  used `--old-version 0.6.0.dev0` as J did, and G10 shows `version` 4/7/4/3/4 (not 0); REAL `version=0`.
- Step 14's line (`env -i HOME PATH LANG bash scripts/m03_nlp_check.sh .venv-nlp .reference-downloads/m03-ipopt --
  -o junit_family=xunit1 --junitxml=… --basetemp=… <the 20 mark.nlp modules>`), each time in its own clean detached
  tree (0 lines), junit and basetemp outside it. **At K3': exit 1**: both inventory `--check` passed (the stop's
  cure holds), but `pytest -m nlp` 5 failed, 210 passed: `test_m05_g10_replay` x5, the `0.6.0.dev0` vs `0.6.0`
  version cascade that J' cures (as at K3). **At J': exit 0**, `pytest -m nlp` 215 passed, both inventory checks
  passed, `=== m03_nlp_check.sh: PASSED ===` (213 s).
- DECISION: the step-14 line ran in a second clean tree (`rc-k3-060b-nlp`, later `rc-j-060b-nlp`) instead of the
  re-take tree, so the re-take tree stayed clean (RP §7.1) and pytest's caches never entered it; the RC runner
  likewise uses its own clean nlp tree. Alternative: run it in `rc-k3-060b` after the re-takes. Reversible by
  re-running the line there.
- Re-takes from clean `rc-k3-060b` at K3' (0 lines, 2026-11-28T23:02:00+01:00, load 0.54): five G10 4-7 s, IDAES 7 s,
  REAL 2011 s (DECISION_STABLE, T* 653.1500351610193, run_cold 32), all exit 0, file sets equal (51 files).
- Proofs, counts equal to J's: TR-E2 41/146/20, TR-E2-FAR 79/320/35, TR-E2-FD 70/215/20, LOOP-R 91/285/26, LOOP-S
  37/124/20 (changed-digests/digest/timing; path=0 platform=0 other=0 environment=equal host=0); REAL PASS
  changed-digests=5 digest=9 timing=528 path=0 version=0 platform=0 other=0 environment=equal host=0; IDAES PASS
  differing= platform=0 inputs=0 other=0 (byte-identical, not changed). Cross-check against J's records (2eef9baf,
  no relabel): all six PASS with version=0 platform=0 other=0; IDAES byte-identical to J's.
- **J' = 412dd30b41bcacb1b90b7fa7294b32cff0347d2f** (the same 42 paths as J's commit, on e38542ce). At J':
  `-m nlp test_m05_g10_replay` 5 passed; REAL `--replay` REPLAY PASS differences=0 (6 s); retake and journey-record
  tests 193 passed, 6 deselected.
- Journey from clean `rc-j-060b` at J' (0 lines, 23:36:33), PYTHONPATH=src: exit 0, 4562 s, refined, R0 INDIFFERENT,
  R1 DECIDED, R2 SURROGATE_NOT_PROMOTABLE, R3 DECISION_STABLE, T* 653.1500351610193 (BOUND_LOWER), J*
  0.4524965242483627 mol/s; walls R0 4.54, R1 2141.7, R3 2011.7, R3 re-solve 401.7, journey 4559.7 s.
- **C' (proposed) = 139a20e774ee45c506a7577414f01231e12b5b42**, 12 files, file set equal to J's and 0.5.1's records.
  journey.json against J's (2eef9baf, read from c9380cac) and against 0.5.1's (6cf18bb1): 71 of 10794 leaves each,
  all in allowed classes (wall_s 27; digests and `m05_record` 43, i.e. J's 39 + 4 counted by key; `commit` 1); no
  other leaf; every number bitwise. Other files: coupling 34/34/34/30, m05 experiments 48/144, m05 study 15/446,
  ledger, store and environment 0; journey experiments 58/174 vs J, 148/228 vs 0.5.1; both experiment stores
  NORM-EQUAL against both. journey.md differs only in digests and walls.
- At C' in clean `rc-c-060b` (0 lines, 00:53:28): `check` ACCEPT; replay bitwise 26 s (PYTHONPATH=src) and 26 s
  (src:<nlp-test-tools>, step 15's line), tree clean after; OMP_NUM_THREADS=2 exit 2 (refused, as designed);
  `journey_carry(J', C')` carried, differs=(); `tests/test_m07_journey_record.py` 124 passed, 7 deselected.
  `git diff --name-only K3' C'`: 42 m05 records, 12 journey files, 1 docs file (this log, before this entry).
- Load (1-min) 0.54 to 3.74 at the samples. No stop. Run worktrees removed; outputs kept in
  `~/.cache/line06/rel060-cut2/`.

## 2026-11-29: the RC job at C' (build lane, work order LINE06-RC2): every step and item passes; M03 N1 lapses

- Host SMM-TR09, kernel 6.12.86+deb13-amd64 at every start. RC tree `git worktree add --detach
  .claude/worktrees/rc-c-060b 139a20e7`; `git status --porcelain --ignored` 0 lines at 2026-11-29T00:56:47+01:00 (and 0
  at the start and end of step 17). W27 tarball SHA-256 `6d42c02fdc7e8e4c81c861d77fd5b546198a2bfd7d9c87212c97149e50ea4526`.
  gh 2.105.0. CI runs were created 2026-11-28T23:55:37Z (the brief's "~01:25" is not the run's time).
- Drivers `~/.cache/line06/rel060-cut2/bin/rc_local.sh`, `rc_items.sh` (the first attempt's, retargeted to C', J'
  `412dd30b`, `--ci-run 46203912943`, work `~/.cache/line06/rel060-cut2/rc/`; logs `…/rel060-cut2/logs/rc-*`). The two
  DECISIONs of the RC job at C apply unchanged. A `2,6,7,8,9,11,13` 23:57-00:12Z exit 0; B `12,10` 00:12-01:20Z exit 0;
  C `14,15,16` 01:20-01:32Z exit 0; after CI: `step1` exit 0, `ci` exit 0 (14 artifacts, 13 job logs), D `local --steps
  17` 02:55-02:59Z exit 0. No heavy start waited. Non-zero command exits only by design: `step14-nlp-collect-all` (2),
  `step16-dryrun` (1).
- Records (pass/total): 1 4/4 (push 46203913060 `success`, attempt 1); 2 3/3; 6 7/7 (worst 0.0968, 25 of 25 MATCH); 7
  12/12; 8 18/18 (chain as registered, G16-b 40/40); 9 "A30 PASS" (381 objects, 8 distributions, closure 150); 10 2/2
  (77 certificates, 0 violations); 11 3/3; 12 6/6 and `r375.audit` 1/1; 13 3/3 (11943 claims); **14 5/5** (`pytest -m
  nlp` 215 passed, both inventory `--check` passed, `=== m03_nlp_check.sh: PASSED ===`; M03/M05 713 tests; REAL
  differences=0); 15 3/3 (J' journey carried, ACCEPT, bitwise); 16 4/4. Steps 14, 15: `host_platform` =
  `record_platform` = `Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41`.
- Items, all pass: WHEEL-F2 (wheel.built, f2.inputs, f2.probes, f2.v2_runs_as_v1, f2.r0_registered, f2.refusal);
  F2-THREE-OS (legs.push_run, junit, cases 56 and 1 on x86_64/aarch64/Windows-X64/macOS-ARM64, passed, same_set);
  E01-A48, S07-F8, MR12-coolprop, MR12-lca, E01-G5-lca, **E01-G6-nlp** (27 passed, both inventory checks passed),
  WHEEL-DATA, WHEEL-F1-F3, PTC-R1.
- Against the first attempt: step 14 4/5 -> 5/5 and E01-G6-nlp fail -> pass (the K3' re-take cures the stop); every
  other step and item has the same result and check count; the RC artifact file set equals the first's up to hashed
  experiment directory names.
- CI at C': push run 46203913060 `success` (attempt 1; check on 4 OS, default-install, identity, codehealth); dispatch
  46203912943 `success` (attempt 1). `ci/job-logs/identity.log` by `gh api --allow-escape-sequences
  .../actions/jobs/141204875815/logs` (28332 bytes; "G05: R0 structural identity equal across 4 platforms").
- `records` (131 cited, the first attempt's list, `tools/cited.txt` 0924a45f…; 6 gzip) exit 0. `rc/records.json`
  e43b16b4f3f6bad890a431cb989ed874b0290834100b75737f5bbc444ba85555; `docs/REL060-rc-record.md`
  cae47e93d30cba1dc37d4414a1bcbfe2d2bd09cb3b3ece47416aed4140f58c1d (71 rows: 58 PASS, 2 success, 11 —; by
  `tools/make_record.py.txt`); `release/rc-trees/<C'>.json`
  06d741964d2b7fd42723d8ba92c8396b0ee54eebd296641def2a4505c0425e86 (exit 0); `acceptance-lapses.txt`
  5f98b8b95c863be0241d5250dc72bdb6fa2e0798025dfa0180818e3203d44835 (`--lapses` exit 0, stderr empty). Commits
  7ac3de31, 9a01c49e, c9e35754. No D2.4 path after C'.
- **Lapse report: 4 stand (X31 (c), Claim set, M02 N1, coolprop and lca licences), 3 lapsed, 0 unsupported.** V14 (b)
  on 93 `src/` paths and V17 carry `extract:links; extract:served_digest`, as at C. **New: `M03 N1: lapsed
  (benchmarks/m03/ipopt-inventory-x86_64.json)`** (stood at C). M03 N1 (the user's acceptance of the `nlp` extra's
  licences, 2026-10-30) hashes `paths:…,benchmarks/m03/ipopt-inventory-*.json,…`; K3' re-took that inventory (the
  stop's cure), so the row lapses by construction. It is a `frank_items` row and W24's re-judgement waits on it
  (`release/lines/0.6.json` `rejudge_waits`): it belongs in the user's first message (RP §8.5). Not a stop under
  LINE06-RC; reported for the orchestrator.
- Peak 1-min load 19.96 at 00:28Z (invocation B, G11 beside the orchestrator's gate); during step 1/ci/items 3.26.
  Artifacts copied to `rel060`'s `evidence/REL060/<C'>/artifacts/rc/` (git-ignored, `diff -rq` equal) before
  `rc-c-060b`, `nlp-wt` and `idaes-wt` were removed. `~/.cache/line06/rel060-cut2/` kept.

## 2026-11-29: ledger, notes, H1, H2, step 18 at H2 (RP §9.2 steps 3-7; build lane, work order LINE06-H)

- Ledger 9735c5fa (RP.S17): 0.6.0 notes on V14 (the user's row 44d3874f), V17 (the `V17 carry` row renewed at C',
  thirteen links) and X31; no verdict moves against 0.5.1's released ledger. `tests/test_rel060_ledger.py` (baseline
  v0.5.1 ca65ec1a, line 0.6, REL060): 7 passed; control (V14 to PASS) 2 failed
  (`test_the_claimed_verdicts_are_the_documents`, `test_the_ledger_moves_only_what_the_document_moves`). Ledger tests
  (`tests/test_*ledger*.py`) 71 passed, 1 skipped.
- Notes a29df9a1 (RP §10, verdict F-3, F-4): `## v0.6.0 — unreleased` (house form, 0.5.1 F-9) with F2 (ADR 0062) and
  F8 WO1-WO3, WO5 (ADR 0067) entries added, X06 moved from Unreleased (ADR 0019 Amendment 18 now "accepted"), the
  `--markdown` table, the RP.S10 lines (V14 (b) 2026-11-29, X31 (c) 2026-10-30), W26's G14 sentence with 0.6.0, L46
  verbatim, the seven rows, the 26 phrases once each (measured with `changelog_section.section`: 0 not once; both
  failure lines once). Notes tests (every `tests/*.py` that names CHANGELOG) 350 passed, 2 skipped. README untouched
  (F-5 to F-7 deferred to 0.6.1).
- **H1 = 775bca32** at G = a29df9a1 (clean): `release_evidence_manifest.py --line 0.6 --commit C' --k3 8583730c
  --ci-run 46203913060 --ci-run 46203912943` (PYTHONPATH=src:.), exit 0, first run: `REL060 tested 139a20e7: 33
  checks, 33 pass, 0 fail, 0 unsupported; not pass: none`. Manifest SHA-256
  c45b5c9fcaf49311aa31e5fadcd6149aff5312c2113c07fbb2064a66de6a6c14. No record cell needed a fix.
- H2: nothing to mark (RP.S16: 36 required ADRs, problems [], manifest_adrs []). H2 = H1.
- **Step 18 at H2** (HEAD 775bca32, clean): `release_gate.py --line 0.6 --rc 139a20e7...` exit 0, last line
  **`v0.6.0 tag may be proposed: YES`**; log `evidence/REL060/<C'>/artifacts/step18-H2.log` (git-ignored, 50 lines),
  SHA-256 d3a95eed93e3eea6b756cf16920075fde8ded3a8a8b98ec10cfa2e2f5ce004b8. RP.S08 grammar: first line `v0.6 gates
  (v0.6-gate-v1) at C = 139a20e7...; candidate 775bca32...`; 17 claimed rows plus W27 `not claimed`; non-PASS rows
  V14 FAIL and X31 FAIL; tree check equal to C; all seven standing acceptances, scope unchanged.
- D2.4: `git diff --name-only C' HEAD` touches none of the D2.4 paths (checked before each commit).
