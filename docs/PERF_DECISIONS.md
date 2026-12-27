# PERF build decisions (LINE07 PERF)

Design: `docs/derivations/PERF-plan.md` with §0.1 A1-A5. Card `ofs-line07-perf-gate` VERIFIED A. Each
DECISION is isolated in the commit that introduces it and revertible there.

## PERF-1

Work order `docs/briefs/LINE07-PERF-1.md`; branch `wp/PERF` from `main` b0ededd3; protocol
`benchmarks/perf/protocol.json` (first commit 89c6a026, before any sample); runner `benchmarks/perf/run.py`;
fixtures `benchmarks/perf/fixtures.py`; tests `tests/test_perf_protocol.py`, `tests/test_perf_runner.py`.

- **DECISION PERF-1-1 (cold sample).** A cold sample is one new process running the cli's `api solve`
  (`{revision_id, policy_id: default}`) on a fresh copy of the fixture's template project; the template is made
  once per runner invocation, untimed, by `project init` and the change set's `commit_change`. For F2 that is the
  quickstart's third command, the first two being the setup. Alternative: the quickstart's five commands as one
  sample. Reversible by: a `plan` in the child that runs the five commands.
- **DECISION PERF-1-2 (X2 public route, A2).** CF-3 on the public route is `scripts/coverage_matrix.py`'s
  `std.heater` coverage case on FB-04's method `composed.iapws95-v1` with every feed amount set to 0.0
  (`fixtures.x2_change_set`). Confirmed before the freeze: `api solve` completes on `v2_compiled` with
  `SPECIFICATION_CONFLICT`, `FAILED`, message `zero_flow_conflict(unit.htr_energy)` (the instance is `unit`, not
  `heater` as in `tests/f6/test_std_heater.py:165`, whose sheet method is test-only). Alternative: the row labelled
  solver-only. Reversible by: `X2_METHOD` and the protocol row.
- **DECISION PERF-1-3 (warm process).** One process per fixture: c1 and c2 committed once (each `set
  ['specifications']` from the base revision's values), one discarded solve, then per index `warm, c1, warm-sep, c2`;
  `warm-sep` is the unchanged solve between c1 and c2, kept and outside every statistic, so each changed sample
  follows a warm one and every row has N samples. Alternative: 2N warm samples. Reversible by: `WARM_ORDER`.
- **DECISION PERF-1-4 (boundary amendment before any sample).** A smoke run outside the evidence tree (F1, F3, X1)
  showed `other` at 6.7 % (F1 cold), 14 % (F1 warm) and 12.6 % (X1 cold) of the total: the application layer above
  the route (job service, validation, admission outside `select_solve_route`, job records), the cli's project open,
  the process registry's lazy build (about 80 ms: `importlib.metadata` entry points) and the refusal's message
  formatting. Added to both routes: `open` (`LocalApplication.open`), `job` (`JobService.solve`, exclusive),
  `registry` (`discovery.checked_builtin_tables`, `discovery.entry_points`, `Registry.build`), `respond` (the cli's
  `_print_document`, `_print_refusal`); `import` ends after the boundary installation (its imports were in
  `other`). After: `other` 0.4-0.7 % on F1-F4 and X2 cold, 4.5 % (46 ms) on X1 cold, 0.7-2.4 % warm. Recorded in
  `protocol.json` `amendments`. Alternative: keep §3.3's list and fail gate P0 (3). Reversible by: the commit.
- **DECISION PERF-1-5 (count and profile scope).** Count mode takes one sample per fixture and kind (counts are
  deterministic); profile mode takes the cold kind of F1-F5 and F5D. Count and profile children may run on another
  core (`--core`, recorded per sample): pinning matters for timing only. Alternative: profile every kind.
- **DECISION PERF-1-6 (profile groups).** `profile/<fixture>.json` gives the four groups twice: `groups_by_file`
  (numpy and scipy self time in the Newton/linear-algebra group, as the brief lists it) and `groups_attributed` (the
  self time of every function outside `openflowsheet`, numpy ufuncs included, charged to its callers' groups in
  proportion to the time each caller spent in it, up to five levels), since most numpy time on F5 is called from
  `cubic_pr.py`. Alternative: one partition. Reversible by: `profile_report`.
- **DECISION PERF-1-7 (S1, S2).** S1 is FB-04 duplicated U times in one revision (instances `feed_k`, `turbine_k`,
  `sink_k`, connections `S1_k`, `S2_k`, specification `n_feed_k`) through the public route; probed at U = 10:
  CONVERGED, VERIFIED on `v2_compiled`. S2 is skipped `fixture_absent(E-F6-15)` (F6-WO8 not built; OQ-7's default).
- **DECISION PERF-1-8 (identity digests).** v2: `x` = SHA-256 of `result.x`'s float64 bytes and the certificate
  digest = SHA-256 of `json.dumps(certificate.as_document(), sort_keys=True, default=str)` (the PERF-0 pilot's
  definitions), both taken from `run_v2_compiled`'s return. Legacy: `x` = SHA-256 over the sorted (name, float64
  bits) of `execute_plan`'s state; the certificate is `verify_revision`/`verify_bound`'s return. Only F5D carries an
  existing pin (§4); every other fixture's pilot records its digests and later modes must equal them.
- **DECISION PERF-1-9 (F6, F7).** Both environments are present on TR09 (`.venv-nlp` imports pyomo; `pymrm.env
  verify --variant pymrm-6089593-g2-nz800-s123-v1` prints `verified`), so both are piloted, not skipped. F6 runs
  `performance.run_case('C-MW', ...)` only (the plan names C-MW; the script's `main` runs all three cases); F7 runs
  `g12_real_loop.py` whole (solve, reproduce, live rerun) as its runner records it.
- **DECISION PERF-1-10 (F5D).** F5D (the direct `run_v2_compiled` row of A1) is a count and profile row only; a
  timing run records it as `mode_not_in_row(count,profile)`. Its counts are used only if its drum flash input digest
  equals F5's.
- **DECISION PERF-1-11 (work-package id).** `schemas/evidence-manifest.schema.json` refused `PERF` as a
  `work_package`, so `evidence/PERF/<commit>/manifest.json` could not pass `tests/test_evidence_manifests.py`. Applied
  ADR 0059 D3 as Amendment 1 did for `V17C3`: Amendment 2 appends `|PERF` (additive; `PER`, `PERF1`, `perf` stay
  refused), one isolated commit. For the orchestrator to confirm (an ADR amendment from the build lane). Alternative:
  file the manifest under an admitted id. Reversible by: that commit.

### PERF-1 results (P0 SHA 8e405f27; evidence `evidence/PERF/8e405f27aebd7578f06943946667dde21b50897f/`)

Commits: 89c6a026 protocol (alone, before any sample); 2c746adf boundary amendment (PERF-1-4); cd256614 runner;
f271f59e work-package id (PERF-1-11); 2d3ba70b `--identity`; 28d73723 pilot evidence; 45f28ca2 F6/F7 `runner`
frame (the pilot left their runner time in `other`); 8e405f27 frozen N table (the P0 SHA); 9b095696 profile pstats
name fix (profile-run1 at 8e405f27 ended `child_error` on every row after its solves, kept; profile-run2 ran at
9b095696, which differs from 8e405f27 in `benchmarks/perf/run.py` only).

- **Pilot** (`evidence/PERF/cd25661405d87b939a4a1d84e69dd4631e8ba695/`, git cd256614, load > 2 on most samples from
  a concurrent job: outside the statistic). Totals s: F1 cold 2.19, warm 0.34, c1 0.35, c2 0.33, replay 2.14
  (`exact_replay:MATCH`); F2 2.52/1.39/1.37/1.37; F3 1.53/0.59/0.54/0.54; F4 1.87/0.88; F5 cold 395.45, warm 396.18,
  c1 545.03, **c2 7908.82**; F6 38.66 (C-MW, both starts KKT_POINT_VERIFIED); F7 344.55 (CONVERGED VERIFIED, live
  rerun bitwise); S1 U10..U100 3.68/5.37/8.87/13.98/19.19; X1 cold 1.03, warm 0.02 (`revision_not_ready`); X2 cold
  2.03, warm 0.19 (`SPECIFICATION_CONFLICT`, `zero_flow_conflict(unit.htr_energy)`). Every outcome as expected;
  `other >= 0` in every sample. N: 3 for F5 (all kinds) and F7, else 5.
- **Count identity (gate P0 (6))**: `run.py --compare-counts count-run1 count-run2`: PASS, 15 files, no difference.
- **F5 vs PERF-plan §4 (gate P0 (7))**: reproduced at 8e405f27 on the public route (A1): 17 native flashes, 8 drum
  flashes at input digest `3d70215a6caeb150`, one result digest `ea8629f35e1aae77`; per PH flash 14 937 PR calls,
  5 628 distinct, 44 `_tp`, 219 `solve_set`, 40 closures; PR calls by face 75 129 + 30 003 + 21 880 = 127 012.
  F5D (direct) has the same drum input digest, so its row is usable (A1).
- **F5 c1 and c2** (new): c1 per drum flash 20 493 PR calls (5 519 distinct); **c2 289 449 (5 383 distinct, 98.1 %
  repeats)**: the 7 909 s of c2 (20x cold) is PR-call repetition inside the flash (P1-2's item), with `_tp`,
  `solve_set` and closures unchanged.
- **Identity (gate P0 (5))**: `run.py --identity` over pilot, timing smoke, both count runs and profile-run2: PASS,
  31 rows, one `x` and one certificate digest per fixture and kind. F5D equals §4's pins (x `e83e571c6401`,
  certificate `11543719d3cf`). F5 (public) has x `e83e571c6401` too; its certificate `f678f5f48957` differs from
  F5D's because the public revision differs (A1's generator difference); F1 x `c57f36264727`, certificate
  `5102c56239d2` (no earlier pin; P0 sets it).
- **S1**: `_Verifier.mass_flow` calls 420, 1 640, 6 480, 19 740, 40 200 for U = 10, 20, 40, 70, 100 (calls(100)/
  calls(10) = 95.7: quadratic, codex §1.4); `unit_tolerance` 2U, `energy_units` 2U + 1.
- **Peak RSS** (count mode): F5 cold 156 MB, c2 159 MB; F5D 174 MB.
- **Profile** (`profile-run2/profile/<row>.json`; cold, cProfile): self-time shares by file / attributed. F5: PR
  0.406 / 0.530, flash search 0.219 / 0.465, Newton + linear algebra 0.338 / 0.000, other 0.037 / 0.006 (F5D within
  0.005). F1-F4 are not PR cases: other 0.978-0.999; by module, F1 stdlib 55 % (the record store load), builtins 22 %,
  `canonical.py` 10 %, `thermo/iapws95.py` 9 %; F2 `thermo/iapws95.py` 60 %; F3, F4 builtins 40 %, `canonical.py`
  21-24 %, stdlib 23-27 %. Profiled totals: F1 4.1, F2 4.2, F3 2.3, F4 3.1, F5 531.6, F5D 526.3 s (inflation factor
  against the timing median when it exists).
- **Timing baseline (step 5, not run here)**: on a quiet host, no other job of the session:
  `cd .claude/worktrees/perf && .claude/skills/line07/run.sh perf-p0-timing env PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmarks/perf/run.py --mode timing --out evidence/PERF/8e405f27aebd7578f06943946667dde21b50897f/timing-run1 --tag run1`
  Expected: one SUMMARY line, `sampled=14/16 skipped=S2:fixture_absent(E-F6-15)` (F5D is a count and profile row). Duration about 9-10 h, most of
  it F5's warm process (discard + 3 x (warm 400 s, c1 545 s, sep 400 s, c2 7 900 s)) plus any rerun the load or
  dispersion rules trigger. Smoke at 8e405f27 (`timing-smoke/`, F1, N = 1): all kinds as expected.

### P0 timing baseline (timing-run1) and gate P0, judged by the orchestrator 2026-12-14

Run: `run.sh perf-p0-timing` at git 6fe861b6 (clean; differs from the P0 SHA 8e405f27 in `benchmarks/perf/run.py`
and evidence only), protocol cd3391579666, 2026-12-13 20:28Z to 2026-12-14 05:14Z (wall 31 573 s). SUMMARY
`sampled=14/16 skipped=S2:fixture_absent(E-F6-15) noisy=1 partition=OK identity=OK` (the runner's `partition=OK` is
`other >= 0` only; the upper bound is judged here). Evidence `evidence/PERF/8e405f27.../timing-run1/`.

Medians, s (min, max; N): F1 cold 2.183 (2.170, 2.199; 5), warm 0.323, c1 0.338, c2 0.327, replay 2.121
(`exact_replay:MATCH`); F2 cold 2.438, warm 1.319, c1 1.323, c2 1.326; F3 cold 1.480, warm 0.559, c1 0.555, c2
0.552; F4 cold 1.835, warm 0.873; **F5 cold 398.082 (391.084, 398.948; 4, one load rerun), warm 393.009, c1 537.676,
c2 7 887.291 (3)**; F6 36.659; F7 333.914 (3); S1 U10/20/40/70/100 3.624/5.294/8.682/13.766/18.968; X1 cold 1.016,
warm 0.023; X2 cold 1.943, warm 0.156. Load before <= 1.67 on every admitted sample except F5 cold's rerun (2.31).

Gate P0:
1. Protocol before the first sample (89c6a026) and digest cd3391579666 on every sample: **met**.
2. Every fixture sampled or skipped with a reason; F1-F5 sampled on TR09: **met** (S2 `fixture_absent(E-F6-15)`;
   F5D is a count and profile row by the protocol).
3. Partition: `other >= 0` in every sample: met. `other <= max(10 ms, 5 % of total)`: **missed on two rows**:
   F1 replay, 5 of 5 samples, other 0.153-0.178 s (7.3-8.4 %); F3 warm, warm-sep, c1, c2, 8 of 20 samples, other
   0.0276-0.0577 s (5.0-10.2 %; one F3 warm sample has `glue` 0.057 s, which counts in other). Every other row is
   within the bound (S1-U100 other 0.32 s = 1.7 %). Per the gate: the boundary list is amended by a logged DECISION
   and those rows re-measured (PERF-2 Task 0).
4. Dispersion: **met**, with X1 warm flagged noisy (one rerun used, `set2`; n 10, median 0.023 s, max 0.057 s,
   spread 155 %: a 22 ms refusal path, so the card shows it noisy). F5 warm 6.0 %, F3 warm 5.6 %, the rest below 5 %.
5. Identity across modes: `run.py --identity` over the pilot, timing-smoke, count-run1, count-run2, profile-run2 and
   timing-run1: **PASS, rows=31, differing none**. F1 x c57f36264727, certificate 5102c56239d2; F5 x e83e571c6401,
   certificate f678f5f48957, as in PERF-1.
6. Count identity: met (PERF-1). 7. F5 vs §4: met (PERF-1).

Verdict: gate P0 **missed on (3)** for F1 replay and the F3 warm-process rows, met otherwise. The miss is a
measurement-boundary gap (unattributed time), not a solve difference; it does not block PERF-2's P1 work, which is
judged on identity. Re-measure only those rows after the amendment, on a quiet host.

Corrections (codex PERF-P0-2, 2026-12-14 04:17Z; checked against the raw samples by the orchestrator):
- F5 cold: N 3 admitted of 4 attempts, min 394.654, median 398.082, max 398.948 s. 391.084 s (load 2.31) is the
  excluded `load_rerun` sample; its replacement is 398.082 s (load 1.70). The table above wrongly put 391.084 as min.
- X1 warm is judged on set2: N 5 of 10, median 22.2025 ms, dispersion 158.71 %, noisy.
- F3: the misses are 6 of 15 admitted samples (two of the 8 are discarded warm-sep samples). In every F3 warm-process
  sample other is glue plus 0.36-0.40 ms: the unattributed time is the glue itself.
- Both X1 warm-discard samples have other 40.39 and 41.28 ms (> 10 ms). Setup diagnostics (discarded, warm-up) are
  separated from judged samples consistently: they are logged here and not called within the bound; if the gate
  covers discarded rows, X1 warm joins the boundary repair.
- Re-measure (codex): pre-P1 solver, in isolation, quiet host, no K0c or other test job. F1 `--kinds replay` (it
  generates its own discarded cold warm-up and source bundle, `run.py:1305-1326`); F3 `--kinds warm c1 c2`, the
  whole warm process with discard and separators, all N. If a new wrapper changes a shared path, re-measure every
  affected row (F3 cold, F4, ...) or scope the instrumentation narrowly. Name the measured operations, exclusive,
  residual counted once; do not just rename glue. Archive the original misses, the amendment, both protocol hashes
  and a per-row supersession record. Recheck both partition bounds, identity and dispersion before P0 is declared
  passed. The runner should report the upper bound beside `other >= 0`.

## PERF-2

Work order `docs/briefs/LINE07-PERF-2.md`; branch `wp/PERF` from c705a882. Task 0 (this DECISION) precedes every
P1 commit.

- **DECISION PERF-2-1 (gate P0 (3) partition amendment; codex PERF-P0-2).** Protocol cd3391579666 ->
  cc0fead2e9ca (full: cd3391579666491e0e4434b656eca893fcd30aa20f3822ad49bc27afff3b2076 ->
  cc0fead2e9cafb40d71a39b1a162196f1be8b8465c1809418757ee2777a448cd), recorded as the `amendments` entry
  PERF-2-1. Located by a profile-mode run of F1 replay, F3 warm and X1 warm outside evidence (cProfile callees
  of `solve_route`, `reproduce`, `_dispatch_solve`) and one timing smoke with a temporary collector probe (not
  committed; it showed the collector's pauses already fall inside named boundaries, so no `gc` boundary).
  Named, measured, exclusive operations (the residual is counted once, as before):
  - F1 replay (v2 route): `job` += `JobService.reproduce` (the replay's job layer: submit, executor);
    `bundle` += `revision_run:run_v2_compiled_session` (the module attribute `revision_replay._reproduce_v2`
    calls: the fresh session, minus `run_v2_compiled`); new `replay` = `jobs.runner:reproduce_bundle` (bundle
    read, recorded policies, `replay_v2`'s comparison, stage events). In timing-run1 these were in other.
  - F3 warm process (legacy route): new `stage` = `jobs.runner:_Body.at`, counted only when its innermost
    enclosing frame is `glue` (`only_directly_inside`, a new runner option; elsewhere it passes through): the
    stage events `solve_route` emits at plan, solve and verify (cancellation check and a progress event, store
    writes). `glue` keeps `solve_route`'s own statements (0.1 ms in the smoke) and still counts in other.
  - X1 warm discard (other 40-41 ms): the refusal's projected message (`operations.project_error`, the message
    catalogue's lazy YAML load on a process's first refusal), added to the legacy route's `respond`.
  - Runner: `summary.json` gets per row `other_max_s`, `upper_n`, `upper_misses` and a `partition_upper` block;
    the SUMMARY line gets `upper=OK|FAIL(<misses>/<n>)` (admitted samples, timing mode; `n/a` otherwise) and
    `setup_upper=<over>/<n>` (cold warm-up, warm discard, warm-sep, a replay row's discarded cold: reported, not
    judged). `partition=` keeps its meaning (`other >= 0`). The exit code is unchanged.
  - Affected rows (a new target is entered): F1 replay; F2, F3, F4 every kind (`stage`); X1 cold and warm
    (`respond`). F1 cold/warm/c1/c2, F5, F5D, S1, X2, F6, F7 enter no new target (their partition is unchanged).
  Alternative: rename `glue`'s time or widen `job` over the stage events (rejected by codex: name the operation).
  Reversible by: reverting this commit (protocol back to cd3391579666).
  Re-measure (orchestrator, quiet host, no other job; not run here):
  ```
  git -C /home/eajfpeters/Code/OpenFlowsheet worktree add --detach /home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf-p0b d735a8983659c04e5e4d1afda1c6791103c63328
  cd /home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf-p0b && /home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh perf-p0b-timing env PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmarks/perf/run.py --mode timing --fixture F1 --kinds replay --out evidence/PERF/d735a8983659/timing-run2 --tag run2-f1
  ... same with --fixture F2 F3 F4 X1 --kinds cold warm c1 c2 --tag run2-legacy (whole warm processes with discard and separators, all N)
  ```
  Expected: `upper=OK`, `partition=OK`, `identity=OK`; F1 replay `exact_replay:MATCH`; then `run.py --identity`
  over timing-run1 and timing-run2 PASS; copy `evidence/` back to the perf worktree. Supersession record (to
  write with the result): timing-run2's F1:replay, F2:*, F3:*, F4:*, X1:* rows supersede timing-run1's same rows
  for gate P0 (3) and the card; timing-run1's other rows stand; timing-run1's samples are kept unchanged.
  Smoke (timing `--smoke`, N = 1, at d735a898, outside evidence in the session scratchpad; load 0.97-1.39 with
  K0c's tests running: not evidence): `partition=OK upper=OK setup_upper=0/13 identity=OK`, 30 samples, every
  outcome as expected. other, s: F1 replay 0.0064 (`replay` 0.029, total 2.023); F3 warm/c1/c2 0.0004 (`stage`
  0.0027, `glue` 0.0001); F3 cold 0.0061; F2 warm/c1/c2 0.0004, cold 0.0060; F4 warm 0.0005, cold 0.0061; X1 cold
  0.0056 (`respond` 0.0417), warm 0.0003, warm discard 0.0004 (`respond` 0.0405; was 40-41 ms of other). The
  smoke's `stage` is 2.7 ms where timing-run1's F3 `glue` was 26-57 ms: the store writes ran slower in timing-run1;
  the re-measure shows which.
- **DECISION PERF-2-2 (P2-0a capture; codex PERF-1-RES).** No existing artifact holds the bits (the count
  files keep 16-hex digests of the inputs and results), so a capture hook `benchmarks/perf/capture.py`,
  installed by the runner's child from outside when `run.py --capture-points <point suffix ...>` is given (no
  `src` edit; installed before the count wrappers, so the counts' frames stay the solver's). Per measured call
  an index `p2-0a-capture/<row>-<label>.json`: per captured `_flash` its `seq` (equal to the counts' seq), model
  tag, inputs as float64 hex and their digest, the configuration identity (point spec, form, phase, outputs,
  masses hex, candidates, composition method, provider type and `describe().data_sha256`, sha256 of the point's
  key prefix), the result and face digests (`run.digest`, as the count runs) and the sha256 of its exact
  encoding `artifacts/count-<tag>/p2-0a-capture/<row>-<label>-<seq>.json.gz` (every float64 by its bits;
  `digest_encoded` re-proves the digest from the encoding alone, checked per record as `result_reencoded`).
  Run once, count mode, F5 `--kinds warm c1 c2` (the whole warm process: discard, warm, c1, warm-sep, c2; no
  cold, which the warm process's base solves cover), `--capture-points decanter#drum` (the 8 drum flashes per
  solve, M2's `verify:decanter#drum` included), from a detached worktree at this commit, whose `src/` equals the
  amendment commit d735a898's and the P0 SHA's (pre-P1). Alternative: a pickle of the result (rejected: it ties
  the capture to class import paths that P1 code may move). Reversible by: deleting `capture.py` and the flag.
- **DECISION PERF-2-3 (commits A 39cd628e, B d8a2026f, C 3e5620f1; I4).** As §5 P1-2, P1-1, P1-5. The P2-0a
  capture's code (8d59fc11) precedes commit A; its evidence commit follows C because the c2 solve takes about
  2.2 h (the capture ran from the detached worktree at 8d59fc11, so no P1 code reached it). `compiler_sha256`
  d0028d83ed1d7d1d03ee30dedbdc7bafaae8bb91084f4ec3eacb9926c947412f (c705a882) -> 196b65d05dcc... (A) ->
  8746d30f1b835287f10ee8cab1698876a02858662cbb1bf1654a2f34fa8f13e4 (B, the head); `model_version` moves with it
  by construction; `test_fr2_f6_*` (tests/test_f8_v2_route.py) pass: only the compiler row moved. The
  re-registered-point falsifier swaps in an equal copy of the `_Point` (`state_point` refuses a second
  registration on one model; identity, not equality, decides). Test-only switch: `pytest --exact-reuse-off`
  (tests/conftest.py) sets `EXACT_REUSE` off for the session's main thread (module fixtures included; a job's
  worker thread would start on, none of the A/B sets uses one). Alternative: an environment variable (rejected
  by §5's "no environment variable"). Reversible by: reverting B, then A (C's tests go with them).
- **DECISION PERF-2-4 (G20).** `phase/reuse.py`'s `EXACT_REUSE` ContextVar added to
  `tests/data/t07_global_state_allowlist.json` (ContextVar hits 2 -> 3): a bool switch, no stored result.
- **DECISION PERF-2-5 (registry pin; FOR THE DESIGN LANE).** `registry_sha256` 1b705c14... -> 498ce425685...
  (`tests/fixtures/registry/builtin-sha256.txt`, `registry_builtin --write`; every table byte-identical, `--check`
  clean): the built-in registry snapshot carries each extension's `self_sha256`, and `cubic.pr-v1`'s (methods/
  cubic_pr.py, P1-2's prescribed edit) moved e917270e... -> 0b0a5e72.... Same mechanism as X08-CI3 (7f85dae9).
  I4 names only `compiler_sha256`/`model_version`; this move is reported, isolated in b0445918, revertible.

### PERF-2 results (code at 3e5620f1; b0445918 differs in tests/ only)

- **Exact counts, F5 public route** (`tests/test_perf2_ab.py`, same-process A/B, spies outside src): drum hits
  M0 4, M1 1, M2 0 (`verify:decanter#drum`), as §5 (e); **also feed#feed 2 hits on M0** (seq 2, 5 repeat seq 0;
  §5's count names the drum only); off: 0 hits. Face evaluations per drum flash: on 5 628 x 3 (M0, M1, M2), off
  14 937 x 8 (P1-2's count as §5). Count run `evidence/PERF/3e5620f198fc/count-run3` (count mode, all fixtures,
  core 7, wall 2 707 s; SUMMARY sampled=15/16, identity=OK within the run): drum pr/distinct per miss 5 628
  (base), 5 519 (c1), 5 383 (c2), repeats 0 PR calls; drum result digests ea8629f35e1aae77 (base), 3ce50afd3a4f4b34
  (c1), c1d55ab0d1c4cdd6 (c2) = P0's. F5 count-mode totals s: cold 109.9, warm 108.6, c1 134.3, c2 1 521.8
  (P0 count-run1 about 545 / 7 909 for c1 / c2 in timing); F5D 111.3. **Peak RSS F5 186 MB, F5D 202 MB** (bound
  P0 156 + 64 = 220 MB; F5D P0 174).
- **A/B bitwise** (reuse off vs on, one process): F1, F2, F5 public route (bundle `solution-state.json`,
  `solution-certificate.json` bytes and `structural_sha256` equal), Q9's v2-compiled run (x, certificate document,
  bundle structural digest); `tests/f4 tests/f5 tests/f6 tests/x08`: on 1 118 passed, 14 xfailed (3 790 s); off
  (`--exact-reuse-off`, without tests/f5/test_exact_reuse.py) 1 109 passed, 14 xfailed (5 475 s).
- **I3 battery at 3e5620f1**: F0 PASS M1 50/50 M2 61/61 M3 61/61 M4 61/61 M5 61/61 M6 85/85 M7 52/52 M8 105/105
  M9 42/42; coverage_matrix --check 132 triples, 50 admitted VERIFIED, 82 refused; Newton files (33, X08-CID-2 (5))
  767 passed; surface suites 2 543 passed, 28 skipped, 2 failed: G20 (fixed by PERF-2-4) and A21 (the harvest,
  failing since PERF-1's manifest: fixed with PERF-2's manifest); tests/test_f8_v2_route.py passed;
  test_f1_builtin_identity 3 failed before PERF-2-5, 6 passed after.
- **STOP (brief: a changed digit in a certificate or bundle structural digest).** `run.py --identity` over the P0
  sets plus count-run3: FAIL, `x` equal on every row; certificate and structural digests differ on every
  v2-compiled row (F1 all kinds, F5 all kinds, F5D certificate, S1, X2); legacy rows (F2, F3, F4, X1) and F6, F7
  equal. One F1 bundle at 8d59fc11 vs one at the head, key by key: `solution-certificate.json` differs only in
  `model_version` (FSR2-4dc08514026c@888302... -> @076632...); `registry-snapshot.json` in `registry_sha256` and
  `cubic.pr-v1`'s `self_sha256`; `run-manifest.json` in `model_version`, `structural_sha256`, the registry and
  snapshot digests, the two artifact hashes, `manifest_sha256` and the walls. So the move is I4's own
  (`model_version`, by construction) plus PERF-2-5's registry row: I3's "certificate and structural digests equal
  P0's" cannot hold together with I4. The design lane rules on the judge (compare with `model_version` and the
  registry rows masked, or register the moves by the `without_<pkg>` pattern).
- **P2-0a capture result (PERF-2-2).** `evidence/PERF/8d59fc11300e/p2-0a-capture/` (index `p2-0a-capture/F5-*.json`,
  count samples; 40 encodings under `artifacts/count-p2-0a/p2-0a-capture/`, 160 K, listing sha256 fa0e9515...),
  at 8d59fc11 (pre-P1), wall 9 896 s (warm discard 402.3, warm 402.6, c1 553.8, warm-sep 414.2, c2 8 117.4 s, all
  CONVERGED VERIFIED; peak RSS 161 MB). 8 drum flashes per solve on M0, M1, M2: base (discard, warm, sep) inputs
  3d70215a6caeb150, result ea8629f35e1aae77, face cb45ec4bf34dbbd3; c1 64111ee3cbb93de0 / 3ce50afd3a4f4b34 /
  70796f763f4ea0e8; c2 99ae5df32f14fa06 / c1d55ab0d1c4cdd6 / 18d50c256a9b0d60: every one equals count-run1's, and
  every record's `result_reencoded` equals its `result`.
- **DECISION PERF-2-6 (harvest).** The branch lacked main's harvest of the 26932a44 X08 merge manifest
  (c422d2c7, on main after the branch base b0ededd3), so A21 failed on wp/PERF since PERF-1: cherry-picked as
  f6a2f167 (its `docs/LINE07_DECISIONS.md` hunk dropped: the orchestrator's log reaches the branch by the merge).
  Then PERF-1's and PERF-2's manifests harvested (12 items, class P), `docs/support-matrix.md` re-emitted,
  `HARVEST_SIZE` (121, 1306, 186) -> (123, 1315, 189), and `test_a21`'s v0.1 quote excludes `evidence/PERF/` (its
  `"PKT"` initial test counted PERF as a P00-T07 package). Alternative: merge `main` into wp/PERF (the
  orchestrator's call). Reversible by: reverting this commit and f6a2f167.

### P0 re-measure (timing-run2) and gate P0 re-judged, by the orchestrator 2026-12-14

Run at d735a898 (PERF-2-1's amendment, pre-P1) from the detached worktree `.claude/worktrees/perf-p0b` (removed
after), protocol cc0fead2e9ca, host quiet (no agent, no test job; load before <= 1.37), PERF-2-1's two commands:
`perf-p0b-f1` SUMMARY `sampled=1/1 noisy=0 partition=OK upper=OK setup_upper=0/2 identity=OK wall=19`;
`perf-p0b-legacy` SUMMARY `sampled=4/4 noisy=1 partition=OK upper=OK setup_upper=0/19 identity=OK wall=100`.
Evidence `evidence/PERF/d735a8983659/timing-run2/` (91 samples, clean, one git SHA).

Medians, s (N 5): F1 replay 2.1007 (other max 6.7 ms; `exact_replay:MATCH`); F2 cold 2.4456, warm 1.3244, c1 1.3302,
c2 1.3276; F3 cold 1.4857, warm 0.5209, c1 0.5228, c2 0.5238; F4 cold 1.8143, warm 0.8449; X1 cold 1.0434, warm
judged on set2: 28.944, 22.984, 23.018, 56.868, 22.326 ms (median 23.018 ms, spread 150 %: noisy again, as in run 1).
Upper bound: 0 violations in every admitted row and in every setup sample. Dispersion: F3 warm 7.2 % (bound 20 %),
the rest <= 4.2 %. Identity: `run.py --identity` over pilot, timing-smoke, count-run1, count-run2, profile-run2,
timing-run1 and timing-run2: PASS, rows 31, none differing. Because `identity_across` does not compare structural
digests (codex PERF-2-RES), the orchestrator also compared (x, certificate, structural, outcome) per fixture and
kind between timing-run1 and timing-run2: 14 rows, none differing.

**Supersession record:** timing-run2's F1:replay, F2:*, F3:*, F4:*, X1:* rows supersede timing-run1's same rows for
gate P0 (3) and the budget card; timing-run1's other rows (F1 cold/warm/c1/c2, F5, F6, F7, S1) stand; timing-run1's
samples are kept unchanged, as are its original misses (above). Protocol digests: timing-run1 cd3391579666,
timing-run2 cc0fead2e9ca (PERF-2-1's amendment adds boundaries only).

**Gate P0: met** on (1)-(7), with X1 warm flagged noisy on the card (a 23 ms refusal path).

## PERF-2b

Brief `docs/briefs/LINE07-PERF-2b.md`; ruling `docs/derivations/PERF-2-RES-codex.md`. Commits: a628a193 (strict
judge), the proof commit after it (`benchmarks/perf/regenerate.py`, `benchmarks/perf/reconstruct.py`,
`tests/test_perf2_reconstruct.py`).

- **Strict judge (a628a193), raw result.** `run.py --identity` now compares x, certificate, checks and structural
  digests, outcome, verification_status and refusal_code per fixture and kind, requires protocol.json's expected
  pair set (modes respected, skipped rows none) and the presence pattern per pair. P0 sets (pilot, timing-smoke,
  count-run1, count-run2, profile-run2, timing-run1, timing-run2): `PASS rows=31 expected=31`. P0 sets plus
  count-run3: `FAIL`, differing = the 17 pairs F1 c1,c2,cold,replay,warm; F5 c1,c2,cold,warm; F5D cold; S1 x5;
  X2 cold,warm (22 certificate and 20 structural sample differences, as codex counted); missing, presence: none.
- **DECISION PERF-2b-1 (the certificate preimage is missing from the bundles).** A sample's certificate digest
  hashes `json.dumps(as_document(), sort_keys=True, default=str)`; the bundle stores canonical JSON (ADR 0002:
  `1.0` spelled `1`), so the file does not hash to the sample (measured: every bundle row). Per the brief's rule
  the preimage is regenerated at each pinned SHA (detached worktrees `perf-regen-p0` at 8e405f27, `perf-regen-head`
  at 3e5620f1) by `regenerate.py`: `run_v2_compiled(revision, store, policy, check_policy)` on the bundle's recorded
  inputs and a copy of its project, F5D by its direct route. Each regenerated text must hash to the sample digest and
  canonicalize to the bundle's certificate bytes. Alternative: rebuild float types from the canonical file (rejected:
  not the measured preimage). Reversible by: reverting the proof commit.
- **DECISION PERF-2b-2 (registered derived leaves).** Besides `model_version`, `compiler_sha256` and `cubic.pr-v1`'s
  `self_sha256`, the moves reach only digests derived from them: the data lock's `implementation_sha256`
  (`implementation_sha256(descriptor, self)`), each unit declaration's `sides[].method_set_sha256` (the same value,
  v2_compiled_run.py:209) and so each `unit` and the `data_lock` structure source, the snapshot's `registry_sha256`,
  the manifest's index, registry, `data_lock_sha256`, `extensions_used` row, structural and manifest digests. Every
  other leaf is refused (STOP). Reversible by: editing `reconstruct.classify`.
- **DECISION PERF-2b-3 (pack not committed).** The preimage pack (bundles and regenerated preimages, about 12 MB) lives
  in `evidence/PERF/3e5620f198fc/reconstruct/artifacts/pack` (ignored); its listing SHA goes into the manifest; the
  pack tests skip by name where it is absent.
- **Measured so far (handoff point).** Sources: compiler_sha256 d0028d83 -> 8746d30f, cubic.pr-v1 self_sha256
  e917270e -> 0b0a5e72. without_PERF2: registry_sha256 498ce425 -> 1b705c14 (= the prior pin), snapshot 384910f3
  (= P0's bytes). P0 integrity: 348 bundles of the P0 sets verify, structural = sample. Proof on the 16 rows
  regenerated by 09:41Z: F1 x7, S1 x5, X2 x3, F5D: every certificate and structural digest REPRODUCED exactly (F5D
  11543719 = its pin); causality F1: registry_only reaches no structural member, compiler_only (model_version)
  reaches P0. **Open:** the six F5 rows (P0 c2 about 8 000 s) are still regenerating.

### PERF-2b resume (for the next engineer)

Regeneration: `nohup` PID 4149522 (`$S/regen_all.sh`, S = the PERF-2b session scratchpad
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/3f5e3a8f-1ec9-4f3c-a407-36446c8bad27/scratchpad`), outputs
`$S/regen/{p0,head}/<key>.json`, logs `$S/regen/*.log`, `ALLDONE` in `$S/regen/all.log` at the end; each log line
prints `cert=` and `sample=`, which must be equal. Then, in the perf worktree with the brief's environment:
1. `python benchmarks/perf/reconstruct.py --prepare --regenerated $S/regen/p0 $S/regen/head` (expect `p0 integrity:
   bundles=348 failing=0`, `keys=22`, a listing SHA);
2. `python benchmarks/perf/reconstruct.py --check --causality --controls` (expect `PASS reconstruction affected=22
   F1=7 F5=6 F5D=1 S1=5 X2=3`, `PASS controls caught=5/5`); a MISS or a STOP on an F5 row is a stop for codex;
3. `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py tests/test_f1_builtin_identity.py`,
   `scripts/registry_builtin.py --check`; record the numbers here;
4. `git worktree remove .claude/worktrees/perf-regen-p0` and `perf-regen-head`;
5. the manifest `evidence/PERF/<proof commit sha12>/manifest.json` (status `implemented`) with the harvest step of
   `docs/LINE07_RULES.md` (rows in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE`, `--emit`, the two harvest
   tests).

### PERF-2b resume results (orchestrator, 2026-12-14)

Run by the orchestrator at bea1f160 with the brief's environment, after the regeneration ended (`ALLDONE`; 22 p0 and
22 head preimages; every log line `cert=` equal to `sample=`, 44 of 44).
1. `reconstruct.py --prepare --regenerated $S/regen/p0 $S/regen/head`: `p0 integrity: bundles=348 failing=0`; pack
   `keys=22 listing_sha256=ad2d52d8bf66ccb35535844e0a1066cd7916600dab2092605c21c8e43266c316`.
2. `reconstruct.py --check --causality --controls`: `PASS reconstruction affected=22 F1=7 F5=6 F5D=1 S1=5 X2=3
   reversed_leaves=362 failures=0` (leaf classes: 249 derived, 64 model_version, 27 registry_row, the rest
   compiler); `without_PERF2 registry_sha256 498ce4256851 -> 1b705c146ca7 snapshot_sha256 384910f39ad2`;
   causality: F1, S1, X2 `registry_only=- (!=P0) compiler_only=model_version (=P0)` (the registry move reaches no
   structural member; the compiler move alone restores P0); F5 x6 `registry_only=data_lock_sha256,extensions_used,
   model_version (!=P0) compiler_only=model_version (!=P0)` (F5 uses `cubic.pr-v1`, so the registry row reaches its
   data lock and `extensions_used`; P0 is restored only with both reversed). Controls `PASS caught=5/5`
   (altered_check_tolerance 3, different_extension_hash 2, unregistered_version 2, stale_derived_hash 6,
   missing_row 1). Log `~/.cache/line07/perf2b-check.log`.
3. `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py tests/test_f1_builtin_identity.py`: 22 passed
   (638 s); `scripts/registry_builtin.py --check`: clean, 94 descriptors, registry_sha256 498ce425.
4. Worktrees `perf-regen-p0` and `perf-regen-head` removed (both clean).

**PERF-2b acceptance: met** (strict judge extended with its raw FAIL recorded; all 22 affected rows reproduce the
exact P0 certificate and structural digests; 5/5 controls; without_PERF2 = 1b705c14; tests pass). Open: the manifest
and harvest (step 5), ruff/format/mypy on the touched files with it.

### PERF-2d

Brief `docs/briefs/LINE07-PERF-2d.md`; ruling `docs/derivations/PERF-2b-RES-codex.md` (binding). No `src/` change, no
solve regenerated, no existing sample, bundle, pin or digest rewritten.

- **Required sets (7dc6a820, codex PERF-2b-RES).** `reconstruct.required_sets` takes the certificate set from
  `protocol.json` (every sample of a `v2_compiled` fixture) and the bundle set from each fixture's route (public, so a
  job writes a bundle; the F1 replay's is its rerun's although its sample carries no structural digest; F5D's direct
  route writes none): 22 and 21 on count-run1 and count-run3 alike, equal to `affected()`. `check_pack` fails on any
  missing or extra preimage, bundle or stray entry on either side; a required bundle is never skipped (the PASS line
  now prints `required=22/21`). New control `missing_bundle` (head `F1-cold-1/bundle` moved out of the pack, its
  preimage left): caught.
- **DECISION PERF-2d-1 (where the listing lives).** The brief's "sha12 of this commit" cannot name the commit that
  holds it; the listing is taken at 7dc6a820 (the judge it was checked under) and committed as
  `evidence/PERF/7dc6a820992a/reconstruct/pack-listing.json` (542 files: path, size, sha256), the evidence-directory
  convention (named after the code commit, committed after it). Its `listing_sha256` = ad2d52d8 (codex's), equal to
  the digest over its entries. `--check` recomputes the pack's listing and fails unless it is this file's.
  Alternative: the listing beside the pack in `evidence/PERF/3e5620f198fc/reconstruct/` (rejected: that directory is
  PERF-2's evidence). Reversible by: moving the file and `PACK_LISTING` in one commit.
- **DECISION PERF-2d-2 (the ignored pack's durability; the brief's default).** The pack stays an ignored artifact
  (`evidence/PERF/3e5620f198fc/reconstruct/artifacts/pack`, 18 223 593 bytes) referenced by its listing, plus one
  archive outside the repository: `~/.cache/line07/evidence/PERF-2b-pack-ad2d52d8bf66.tar.xz`, 80 436 bytes, sha256
  e564b4be190c12064132d2d53db459e802d1df7f0d1e57eb1bd44016398b4248 (`tar --sort=name --mtime=@0 --owner=0 --group=0
  --numeric-owner --format=gnu`, `xz -9e -T1`; extracted, its listing is ad2d52d8 with no failure). `reconstruct.py
  --check` without the pack prints `MISSING pack` and exits 1 (never a pass); the pack tests skip with the reason
  `pack absent: proof not reproduced here`. Alternative: commit the archive (80 KB, under the brief's 2 MB bound;
  it would make the proof reproducible in any clone holding the P0 objects; rejected for now as the brief's default
  and the repo rule against binaries outside `artifacts/`). Reversible by: one commit adding the archive and pointing
  `PACK_ARCHIVE` at it.
- **DECISION PERF-2d-3 (codex (a): the bundle-bound certificate digest, next protocol only).** `run.py` dual-writes
  per sample `certificate_canonical_sha256` = SHA-256 of `canonical_json(certificate.as_document())` (the v2 capture
  holds the certificate; the hash is taken after the measured window, so no boundary's time moves),
  `bundle_certificate_sha256` (the sample's bundle certificate file, a replay's its rerun's; none without a bundle)
  and `hash_scheme` {`certificate_sha256`: `json-dumps-sort-keys-default-str-v1`, `certificate_canonical_sha256`:
  `canonical-json-v1`}. `certificate_sha256` keeps its scheme (the typed digest keeps the float/int distinction the
  canonical one drops). A sample with both digests unequal is flagged `certificate_bundle_mismatch` and the strict
  judge fails it (`bundle=` at the end of its line; P0's sets carry neither field: `bundle=-`, verdicts unchanged).
  Protocol amendment entry PERF-2d-3: cc0fead2e9ca to 566a99e0de0a (full: cc0fead2e9cafb40d71a39b1a162196f1be8b8465c1
  809418757ee2777a448cd to 566a99e0de0a97a00c2ce878687f414384a13e09736514da99d5ba65c3797681). Limited to the
  `v2_compiled` capture (the route of the drift); the legacy and revision_eo captures write none (their bundle
  certificate format is not checked here). Alternative: also the legacy captures (rejected: not verified against their
  bundles in this work order). Reversible by: one commit. Measured (count pilot, F1 cold and replay at 1b850c0f plus
  the change): canonical = bundle file = ea1ace6540a5 on both, `certificate_sha256` 61e46128a25e = count-run3's;
  the pack's head F1-cold-1 certificate file hashes to the same ea1ace65.
- **Rerun at the proof head 938e29e0** (brief's environment; be922a7a's first run had one test failure: the new
  F1 test required `flags == []` and the busy host flagged `load`; fixed in 938e29e0 to require only no
  `certificate_bundle_mismatch`). `reconstruct.py --check --causality --controls`: `listing_sha256=ad2d52d8...
  committed=OK`; `PASS reconstruction affected=22 F1=7 F5=6 F5D=1 S1=5 X2=3 required=22/21 reversed_leaves=362
  failures=0` (249 derived, 64 model_version, 27 registry_row, 22 compiler, as in PERF-2b); `without_PERF2
  registry_sha256 498ce4256851 to 1b705c146ca7 snapshot_sha256 384910f39ad2`; causality 21 rows as PERF-2b;
  `PASS controls caught=6/6` (altered_check_tolerance 3, different_extension_hash 2, unregistered_version 2,
  stale_derived_hash 6, missing_row 3 (was 1: the required sets now also fail it), missing_bundle 1). Log
  `~/.cache/line07/perf2d-rerun2.log`. `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py
  tests/test_f1_builtin_identity.py`: 30 passed (596 s). `scripts/registry_builtin.py --check`: clean, 94
  descriptors. Strict judge: P0 sets `PASS rows=31 expected=31 ... bundle=-`; with count-run3 `FAIL`, differing = the
  17 pairs, missing and presence none, `pins=F5D:cold` (the raw drift, kept). P0 integrity (prepare's first loop, no
  pack written): `bundles=348 failing=0`. ruff, format, mypy clean on reconstruct.py, run.py and the test file.
- **Manifest** `evidence/PERF/938e29e0b9d8/manifest.json` (status `implemented`; 8 checks, 1 non-pass: PERF2D-JUDGE,
  the raw FAIL; 4 limitations), harvest rows (5, class P) in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE`
  (123, 1315, 189) to (124, 1319, 190), `docs/support-matrix.md` re-emitted (PERF P 12 to 17).

PERF-2d surface run (orchestrator, read from `~/.cache/line07/perf2d-surface.log` after the agent ended): the LINE07
surface suites `surface=0` (rc 0) and F0 `PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52,
M8 105/105, M9 42/42` at 6dbe83a0. Not yet in the manifest's checks (a fold-in at the next manifest refresh).

### PERF-2e

Brief `docs/briefs/LINE07-PERF-2e.md`; ruling codex PERF-2d-RES (`docs/derivations/PERF-2d-K0-CI2-codex.md`, the
PERF part; binding). No `src/` change, no solve regenerated, no existing sample, bundle, pin or digest rewritten.

- **The archive in git (codex PERF-2d-RES; supersedes DECISION PERF-2d-2's "not committed").** The pack's archive is
  committed at `evidence/PERF/7dc6a820992a/reconstruct/pack.tar.xz` (the same 80 436 bytes, sha256 e564b4be...,
  `reconstruct.PACK_ARCHIVE`/`PACK_ARCHIVE_SHA256`), beside its listing and a `README.md` (checkout with full
  history, P0_SHA 8e405f27 and HEAD_SHA 3e5620f1 reachable; extraction; the check and its expected lines). Not under
  `artifacts/`, so no `.gitignore` exception is needed (`git check-ignore` empty). `reconstruct.py --extract DIR`
  checks the pin, refuses a non-empty DIR and, before writing anything, any member outside `pack/` (absolute, `..`)
  or not a regular file or directory; then `tarfile` `filter="data"`. `--check` fails first unless the committed
  archive has the pinned digest (`archive_sha256=... pinned=OK`). Tests: extraction into a temp directory gives the
  committed listing (ad2d52d8, 542 files); five unsafe archives (`..`, absolute, outside `pack/`, symlink, hard link)
  refused, each also refused as unpinned bytes.
- **DECISION PERF-2e-1 (the canonical digest on the legacy route: which certificate).** On the legacy route
  (revision_eo F2, F3; legacy_eo F4) the certificate the bundle holds is `solve_route`'s: the verifier's result with
  the plan's `policy_id` and `plan_id` set by `revision_run._run_identity`. A first try that hashed the verifier's
  result (the `certify` capture, `certificate_sha256`'s preimage) was deterministic but never equal to the bundle
  file (exploratory count pilot at 8354947b: F3 cold canonical 325b80e4 vs bundle 1b286309, F4 cold ac0fd51b vs
  8150f05c, every legacy sample flagged `certificate_bundle_mismatch`; the bundle file is `canonical_json` of its own
  parse, so the difference is the two ids). `run.py` therefore captures `solve_route`'s certificate object on the
  `glue` boundary (`_capture_route`, only an object reference inside the frame) and hashes it in `Child.measured`
  after `end`, as on v2; `certificate_sha256` and `checks_sha256` stay the verifier's result's (P0's, unchanged), so
  on this route the two certificate digests name different documents by construction. Second pilot (same tree plus
  the change): canonical = bundle file on every F2, F3, F4 sample (F2 cold d5f411bf, F3 cold 1b286309, F4 cold
  8150f05c; c1, c2, warm alike), the bundle digests equal the first pilot's (deterministic). Protocol amendment
  PERF-2e-1: 566a99e0de0a to abc5526b1f2d (full: 566a99e0de0a97a00c2ce878687f414384a13e09736514da99d5ba65c3797681 to
  abc5526b1f2d160d2328e3ba35134d9251a5ac32614dc4bca62c2997d477af28). Alternative: hash the verifier's result
  (rejected: it is not the bundle's bytes, so the field could bind nothing). Reversible by: one commit.
- **DECISION PERF-2e-2 (presence rules by protocol and route; the exemption by digest).** `run.py`: `BOUND` =
  (`certificate_canonical_sha256`, `bundle_certificate_sha256`); `expected_bound(protocol, modes)` per pair of
  `expected_pairs`: the canonical digest wherever the pair expects `certificate_sha256`, the bundle digest beside it
  on every certifying pair but F5D (direct route, no bundle: a bundle digest there fails presence), neither on F6, F7
  and a refusal (X1). `binding_required(protocol, sample)`: the sample's `protocol_sha256` is not in amendment
  PERF-2e-2's `exempt_protocol_sha256` (9f181e7a pilot, cd339157 P0, cc0fead2 P1, 566a99e0 PERF-2d-3, abc5526b
  PERF-2e-1); never a flag on the sample, and a protocol without that amendment requires nothing. `identity_across`
  checks each sample's present set against its own required set (`DIGESTS`, plus `BOUND` when required); historical
  samples are judged exactly as before (P0 sets `PASS rows=31 expected=31 ... bundle=-`; with count-run3 the same 17
  differing pairs). `bundle_mismatch` (silent on a missing side, codex's defect) is replaced by `bundle_unbound(sample,
  required)`, returning `mismatch`, `missing_canonical` or `missing_bundle` (none when bound); the runner flags
  `certificate_bundle_<reason>` with the required set of its own protocol, row and kind (`Runner.required_bound`;
  `BASE_KIND` maps warm-discard, warm-sep and cold-warmup as the judge does). Protocol `identity.presence` added;
  amendment PERF-2e-2: abc5526b1f2d to 318b90f90781 (full: abc5526b1f2d160d2328e3ba35134d9251a5ac32614dc4bca62c2997d477af28
  to 318b90f90781c4264ded694a57593358438a2949333c0645e517ff82cb19a54d). Alternative: the exempt set derived from the
  amendments' `protocol_sha256_before` (rejected: the pilot's 9f181e7a is in no entry, and a later amendment would
  make this protocol's own samples exempt). Reversible by: one commit.
- **Deletion controls (codex PERF-2d-RES).** `tests/test_perf2_reconstruct.py`: a module fixture runs a fresh
  count-mode pilot at the current protocol (F1 cold and replay, F4 cold, F5D cold; about 2 min); each control edits a
  temp copy and is judged with P1's count-run3 (all 31 pairs, exempt), whose baseline line is `missing=- unexpected=-
  differing=- presence=- pins=F5D:cold bundle=-` (the raw F5D pin drift, kept). Controls and the token each adds:
  F1 cold field deleted `presence=F1:cold`, `bundle=F1:cold`; F1 cold bundle digest deleted, the same; F4 cold field
  deleted `presence=F4:cold`, `bundle=F4:cold`; F5D bundle digest added equal to its canonical `presence=F5D:cold`
  (no mismatch to catch it); F5D bundle digest added unequal `presence=F5D:cold`, `bundle=F5D:cold`; F1 cold field
  altered `bundle=F1:cold` only. Each fails the strict judge.
- **Rerun at the code head 30f20a13** (brief's environment, `run.sh perf2e-verify`, log `~/.cache/line07/perf2e-verify.log`).
  Two count smokes outside the evidence tree (F1, X2, F5D, F4, F3; `sampled=5/5 identity=OK`, protocol 318b90f90781),
  each judged with count-run3: `FAIL ... missing=- unexpected=- differing=- presence=- pins=F5D:cold bundle=-` (the
  raw F5D pin only); smoke1 vs smoke2: 20/20 samples, every digest (x, certificate, checks, structural, canonical,
  bundle) and verdict equal, no `certificate_bundle_*` flag. Canonical = bundle file: F1 cold ea1ace6540a5 (c1
  fc2693e5, c2 fcfc87f0, replay = cold), X2 b4e33555faed, F3 cold 1b286309eb2b (c1 ff9c6d51, c2 b73c46fe), F4 cold
  8150f05c4880; F5D canonical 1d62eb0ea4ce, no bundle digest. P0 sets `PASS rows=31 expected=31 absent_samples=6 ...
  bundle=-`; with count-run3 the same 17 differing pairs, `presence=- pins=F5D:cold bundle=-`. From a fresh
  `--extract` (files=542, ad2d52d8): `archive_sha256=e564b4be... pinned=OK`, `PASS reconstruction affected=22 F1=7
  F5=6 F5D=1 S1=5 X2=3 required=22/21 reversed_leaves=362 failures=0`, `without_PERF2 registry_sha256 498ce4256851 ->
  1b705c146ca7 snapshot_sha256 384910f39ad2`, `PASS controls caught=6/6` (3, 2, 2, 6, 3, 1 failures as PERF-2d).
  `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py tests/test_f1_builtin_identity.py`: 45 passed
  (702 s). `scripts/registry_builtin.py --check`: clean, 94 descriptors, registry_sha256 498ce425. ruff, format,
  mypy clean on run.py, reconstruct.py and the test file.
- **Manifest** `evidence/PERF/30f20a135f5e/manifest.json` (`implemented`; 9 checks, 1 non-pass: PERF2E-JUDGE, the
  raw FAIL; 4 limitations; PERF2E-SURFACE folded in from 509a85bb, src/ unchanged since), harvest rows (5, class P),
  `HARVEST_SIZE` (124, 1319, 190) to (125, 1323, 191), `docs/support-matrix.md` re-emitted;
  `tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py` 44 passed.
- **Surface rerun at 8e709448** (the manifest commit; log `~/.cache/line07/perf2e-surface.log`): LINE07 surface suites
  2545 passed, 28 skipped (1578 s), `surface=0`; F0 `PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42`. Confirms the manifest's PERF2E-SURFACE fold-in.

### PERF-2f

Codex PERF-2e-RES (binding; `docs/derivations/PERF-2e-RES-codex.md`), card `ofs-line07-perf-gate` VERIFIED A. Code
`benchmarks/perf/run.py` and `protocol.json` only; no `src/` change, no sample, bundle, pin or digest rewritten.

- **DECISION: the rule.** `identity_across` collects, per normalized `<row>:<kind>`, the distinct
  `certificate_canonical_sha256` of the samples whose `expected_bound` requires it (binding-required, comparable; F5D
  included, its bundle digest absent); more than one value fails, named in a new last token
  `canonical=<pair>[<v1>|<v2>]` (`-` when none). Exempt samples carry none and are not compared. The P0 tuples are
  unchanged. Alternative: fold the digest into the P0 tuple (rejected: exempt samples lack it, so every historical
  pair would differ). Reversible by: removing the collection in `identity_across`.
- **Control** (the codex defect): two `F4:cold` copies added to `P0_SETS` under the current protocol digest, P0 fields
  unchanged, canonical = bundle = `'a'*64` and `'b'*64`: was `PASS rows=31 differing=- bundle=-` at 0bf21129, now FAIL
  with `canonical=F4:cold[aaaa...|bbbb...]`, `differing=- presence=- bundle=-` (no other token). The same on
  `F5D:cold` (canonical only): FAIL `canonical=F5D:cold[...]`. Equal values on two copies: PASS, `canonical=-`.
  Tests: `tests/test_perf2_reconstruct.py` (`test_a_changed_final_document_across_runs_fails_the_judge`,
  `test_an_unchanged_final_document_across_runs_passes_the_judge`, F4 and F5D each). Two existing assertions that
  ended the judge line with ` bundle=...` now end with ` bundle=... canonical=-`.
- **DECISION: dropping abc5526b prospectively.** New amendment entry `PERF-2f` in `protocol.json`
  (`protocol_sha256_before` 318b90f9...), `exempt_protocol_sha256` = PERF-2e-2's list without `abc5526b1f2d...`
  (the pilot's 9f181e7a, P0's cd339157, P1's cc0fead2, PERF-2d-3's 566a99e0); PERF-2e-2's entry is kept as written.
  To make the new list govern, `binding_required` (`PRESENCE_AMENDMENT` became `PRESENCE_AMENDMENTS = ("PERF-2e-2",
  "PERF-2f")`) takes the last presence amendment in the protocol. Alternative: edit PERF-2e-2's list (rejected: history).
  Reversible by: deleting the entry. No evidence sample carries abc5526b (grep over `evidence/`: only a manifest
  description). Protocol digest: before `318b90f90781c4264ded694a57593358438a2949333c0645e517ff82cb19a54d` (the
  PERF-2e smokes' and the code head 30f20a13's), after `284cd816aaa5e39749ea15b68415ff9ee5122d96fd3c5af71da1bfa7e9f6f1e7`.
- **The two input documents** (also in `protocol.json`, field description of `certificate_canonical_sha256`):
  (1) the verifier's result, `as_document()`, hashed by P0's encoding `json.dumps(as_document(), sort_keys=True,
  default=str)` to `certificate_sha256` (its checks to `checks_sha256`); captured on the v2_compiled route from
  `found.certificate` (`_capture_v2`) and on the legacy route from `verify_revision`/`verify_bound`. (2) `solve_route`'s
  final document, the verifier's result with the plan's `policy_id` and `plan_id` set by `_run_identity`, hashed by
  `canonical_json` to `certificate_canonical_sha256`, equal to the bundle file `solution-certificate.json`; captured on
  the v2_compiled route from the same `found.certificate` as (1) and on the legacy route from `solve_route`'s
  `run.certificate` (`_capture_route`), a different document there. F5D (direct route) has (1) and the canonical
  digest, no bundle. PERF-2e-1 stands (codex (1)).
- **Rerun** (head of this commit): `--identity` over the P0 sets `PASS rows=31 expected=31 absent_samples=6 ...
  bundle=- canonical=-`; P0 plus count-run3: the same 17 differing pairs (`F1` x5, `F5` x4, `F5D:cold`, `S1-U10/20/40/70/
  100:cold`, `X2:cold`, `X2:warm`), `presence=- pins=F5D:cold bundle=- canonical=-` (count-run3 is exempt). The two
  PERF-2e smokes (kept in the session scratchpad) each judged with the P0 sets: no `canonical=` failure (`differing`
  only the P0-vs-new pairs, `pins=F5D:cold` the raw pin as before); smoke1 and smoke2 together: `canonical=-`.
  Tests: `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py` 43 passed (758 s). ruff, format, mypy clean on `run.py` and the test file.

## PERF-3

Brief `docs/briefs/LINE07-PERF-3.md`; PERF-plan §5 P1-3, implemented as written. Commits 01b1e52d (code), 9b25e0cf (tests).

- **DECISION PERF-3-1 (the verifier's bookkeeping once per certify call).** `_Verifier` builds on first use (a) the
  list `energy_units()` returns (the same list object for `energy_checks` and `unit_tolerance`), (b) a dict unit
  instance -> its `UnitEnergy` (`setdefault`, first match wins; `unit_tolerance` keeps its `None` returns), (c) a dict
  `tuple(stream.amounts)` -> `molar_masses` in `self.e.streams` order with `setdefault` (first match wins); `_masses`
  raises the same `ValueError` message for a missing key. No invalidation; nothing shared across instances, no
  module-level state (I2). `verify/` is not in `COMPILER_MODULES`: no registry or compiler pin moves. Reversible by:
  reverting 01b1e52d.
- **S1 `_Verifier.mass_flow` calls** (count mode, cold), U = 10, 20, 40, 70, 100: before 420, 1 640, 6 480, 19 740,
  40 200; after 20, 40, 80, 140, 200 (2U; calls(100)/calls(10) = 10.0).
- **Identity**: count-mode runs at 9b25e0cf (F1 all kinds, F5 cold; scratch `--out`), judged with `run.py --identity`
  against count-run3: `FAIL identity rows=31 expected=31 absent_samples=1 missing=- unexpected=- differing=-
  presence=- pins=F5D:cold bundle=-`, which is count-run3's own baseline line (the F5D raw pin drift kept; F5D not
  run here); every F1 and F5 pair has `distinct=1`: F1 cold x c57f36264727 cert 61e46128a25e structural 99f933ab3705;
  F5 cold x e83e571c6401 cert fe9a24b7b54d structural 40719449f116 (all equal to count-run3's).
- **tests/f6**: 546 passed, 1 xfailed at 0bf21129 (1350 s) and 546 passed, 1 xfailed at the head (1377 s). The
  suite has no check-value digest assertion of its own; the certificates' check values are covered by the F1 and F5
  certificate digests above and by the surface suites (no tolerance added).
- **Surface suites and F0** at the head: surface rc 0 (test_t07_*, test_t08_w2_*, test_m07a_surface_chain); F0 `PASS:
  M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`.
- Lint: ruff check and format clean, mypy clean on `v2_certificate.py` (mypy does not cover `tests/`).

## PERF-4

Brief `docs/briefs/LINE07-PERF-4.md`; PERF-plan §5 P1-4. Commits: code (`PERF-4: one installation legacy store per
process`), tests (`PERF-4: tests for the shared installation legacy store`).

- **DECISION PERF-4-1 (location of the shared instance).** `INSTALLATION_LEGACY: Final = LegacyStore(available_records)`
  lives in `records/stack.py`, not in `records/importers/legacy.py` (§5): that file is the `implementation.modules` of
  the registered `legacy-yaml` data source, so editing it moves that row's digest and the registry digest; `stack.py`
  is hashed by no registry row and is not in `COMPILER_MODULES`. `runner.py` dropped `LEGACY_STORE` (no alias);
  `record_stack` and `installation_stack` use `INSTALLATION_LEGACY`. No import cycle (the module imports; mypy clean).
  Reversible by: reverting the code commit.
- **Digests.** `scripts/registry_builtin.py --check` clean (registry_sha256 498ce42568513a67970a35d8e870fd35ae2e19b83e445188815bf09cc2c76350 unchanged: `records.json`
  and the builtin tables are untouched); `compiler_sha256` unchanged by construction (no `COMPILER_MODULES` file edited).
- **F1 identity** (count mode, all kinds, scratch `--out`, head of the code commit): `run.py --identity count-run3
  <new>`: `FAIL identity rows=31 expected=31 absent_samples=1 missing=- unexpected=- differing=- presence=-
  pins=F5D:cold bundle=- canonical=-`, equal to count-run3's own baseline line.
- **Store boundary of the F1 replay sample: not gone.** count-run3 (c1fce3d5): `store` 1; head: `store` 1 (every other
  boundary count equal). The protocol's replay sample is one new process (`protocol.json` "replay"), so its first
  `store()` fills the legacy store whether the store is per call or per process; the replay route fills it once, before
  and after. P1-4 saves a fill only where one process asks for two stacks (a server or library process that calls
  `installation_stack()` or `record_stack` more than once); the harness's samples do not measure that. The brief's
  expectation (absent at the head) does not hold for this protocol.
- Tests: `tests/test_perf4_installation_store.py` 4 passed; with `test_k05_replay`, `test_f8_replay_v2`,
  `test_f8_v2_route`, `test_f3_store`, `test_f3_legacy`: 200 passed (110 s).
- **Surface suites and F0** at the code head (run.sh): surface (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`)
  2545 passed, 28 skipped, rc 0 (1627 s); F0 `PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52,
  M8 105/105, M9 42/42`.
- Lint: ruff check, ruff format --check and mypy clean on `stack.py`, `runner.py`, `replay_v2.py` and the test.

### PERF-4: the orchestrator's judgment (2026-12-14)

The brief's item "the F1 replay sample's `store` boundary absent at the head" was the brief's error: each replay
sample is a fresh process (`protocol.json` `child_replay`), so its first `store()` fills the store either way, and the
harness cannot see a per-process saving. Restated and measured by the orchestrator instead: one process, one
public-route stack (`runner.record_stack(None)`) then two replay stacks (`replay_v2.installation_stack()`), each
`.legacy.store()` called, fills counted by wrapping `LegacyStore.store`, in detached worktrees at c1fce3d5 and
b0f4a076: **before 3 fills (0.867, 0.805, 0.767 s), after 1 fill (0.867 s)**. PERF-4 met on that criterion.

## PERF-2g (codex PERF-2f-RES follow-ups; orchestrator, 2026-12-14)

Codex confirmed the last recognized presence amendment in protocol order governs. Pinned in
`tests/test_perf2_reconstruct.py::test_the_exemption_transition_at_perf_2f_is_pinned`: per protocol digest,
(required under PERF-2e-2 alone, required under PERF-2f): the four P0/P1/PERF-2d digests (False, False); abc5526b
(False, True); 318b90f9 (PERF-2e smokes) and the current protocol (True, True). Mutation check: with
`PRESENCE_AMENDMENTS = ("PERF-2e-2",)` the test fails; restored, it passes. The stale `BOUND` comment in
`benchmarks/perf/run.py` now says within a sample and, for the canonical digest, across samples. ruff, format, mypy
clean. No protocol or sample change.

## PERF-5a

Brief `docs/briefs/LINE07-PERF-5a.md`; PERF-plan §5 P1-6 (i)-(iii). Probe only, no code, at a7a3501f, one thread
(`OPENBLAS/MKL/OMP_NUM_THREADS=1`). Probe scripts in the engineer's scratchpad (`probe5a.py` and `_b`, `_c`, `_d`), not
committed. They wrap `evaluate_phase`/`flash` of `Iapws95Provider`, `PrC1Provider`, `WilsonIdealGasProviderV2`,
`Syn001Provider` and `ComposedProvider` with a recorder and run FB-04 (`benchmarks/f5/fb04/revision.json`,
`run_v2_compiled`, one stack, cold then 3 warm, all CONVERGED/VERIFIED) and the coverage heater case
(`scripts/coverage_matrix.py` `case_revision`) on `composed.pr-c1-v1` and `composed.wilson-ig-v2` (both CONVERGED).

**Comparison rule.** A result is reduced to a framed byte image: a float by its IEEE-754 bits (`struct.pack("<d")`),
int, str, bool, None, Enum, a Mapping in insertion order with its type name, tuple/list, a dataclass by class name and
every field; an ndarray by dtype, shape and bytes, a numpy scalar by type and bytes (none occurred: every value is a
Python `float`). A request's key is the same image of the request plus every `EvaluationContext` field but `workspace`
(empty in every recorded call).

- **(i) Type dispatch.** No dispatch reads the delegate object; only one reads the composed provider's type.
  - `methods/delegated_face.py:287` `isinstance(method, ComposedProvider)`, then `describe_method()` (:289). A wrap
    inside `ComposedProvider` keeps it. An `ExactPropertyCache` around the `ComposedProvider` breaks it (not a
    `ComposedProvider`, no `describe_method`): the delegated face would silently become `None`.
  - `methods/legacy_adapters/coolprop_heos.py:35` `assert isinstance(provider, CoolPropHeosProvider)` and the private
    `_guard`, `_fluid`, `_jet` (:36-42) in `_ideal_gas`, which `compose` calls on the raw provider through `_anchors`
    and `shifts` (`compose.py:207-210`). A wrap after the anchors keeps it; CoolProp is out anyway.
  - `isinstance(..., NativeProvider)`: `material/model.py:615, 1018, 1031, 1090, 1125, 1238, 1289`,
    `phase/flash.py:169`. A composed provider stays non-native under every placement below.
  - `getattr(method, "face", None)`: `verify/phase_check.py:190, 381`. `ComposedProvider` has no `face`; a placement
    must not add one.
  - `verify/column.py:445` `getattr(provider, "stability", None)`: legacy route only (`unit_checks`,
    `gamma_phi_units`, `flowsheet_rows`, `stream_table`); it never sees a `ComposedProvider` or its delegate, which only
    `compose.py:155, 159` read. (`ExactPropertyCache` does not forward `stability`.)
  - The rest are not on the provider: `compose.py:166` (request state), `:304` (factory), `material/model.py:1239`
    (`_delegate(composition).rule`, the registry's `Delegate`). `verify/v2_certificate.py:187-188` and
    `phase/flash.py:126-478` are annotations.
- **(ii) Purity.** Natural repeats: a request repeated within one instance during the run, interleaved with other
  calls. Replay: after the run, the same instance, request and context, against the run's result.

  | class | requests | calls / distinct | natural repeats differing | replay differing |
  | --- | --- | --- | --- | --- |
  | IAPWS-95 | FB-04 warm1, 3 instances | 260 / 123 | 0 | 0 |
  | IAPWS-95 | grid: 24 states x 2 phases x {values, T/P/n derivatives} x 2, TP flash x 2 | 240 / 120 | 0 | 0 |
  | PR-C1 | coverage heater case, 3 instances | 989 / 300 | 0 | 0 |
  | PR-C1 | grid as above | 240 / 120 | 0 | 0 |
  | Wilson-v2 | coverage heater case, 3 instances | 1179 / 403 | 0 | 0 |
  | Wilson-v2 | grid as above | 240 / 120 | 0 | 0 |
  | SYN-001 | grid in its domain, 48 states, all `ok` | 480 / 240 | 0 | 0 |

  FB-04 cold, warm2 and warm3: natural repeats differing 0 each. Results mutated after return (image at return vs
  after the run): 0 in every run. SYN-001 has no composed method (`methods/legacy_adapters/__init__.py:5`), so P1-6 has
  nothing of it to wrap. CoolProp-HEOS stays out (OQ-6): its `AbstractState` is mutable per-instance state that each
  call updates, so an answer may depend on call history; its anchor also dispatches on the type (above).
- **(iii) What the cache serves, and its key.** `ExactPropertyCache` serves `evaluate_phase` (`cache.py:167`) and
  `flash` (`:183`); all four classes have both, the composition declares `flashes=("TP",)`, and FB-04 calls both
  (per instance 90+8, 49+5, 99+9). The key (`_identity` :198, `_property_key` :216, `_flash_key` :228): the wrapped
  `describe()`'s provider id, implementation and data hashes, components, convention and state definition; the
  context's accuracy policy and phase signature; the kind; n, T, P by `state_sha256` (plus `EvaluationState`
  attributes); the phase by its rendering; properties; derivatives; the flash specification. The classes read the
  request's fields and per-instance constants (covered by the data hash); none reads a context field (`iapws95.py`,
  `pr_c1.py`, `wilson_ig.py`, `wilson_ig_v2.py`, `syn001.py` pass `context` through or `del` it; no `context.` read),
  so `model_version`, `constants_sha256` and `workspace`, which are not in the key, are not inputs. I1 holds.
  Cross-check: in every instance, at the delegate and at the composed level, the distinct cache keys equal the
  distinct request images (e.g. 40/35/48 on FB-04) and no cache key covers two request images (0 conflations).
  Gaps against the invariants, not the key:
  - **I5.** `cache.py:61` `_DETERMINISTIC_FAILURES` stores `out_of_domain` and `unsupported` results (`_store` :260).
    FB-04 warm: 15 `unsupported` (`phase_not_stable: LIQUID at 623.15 K, 3000000.0 Pa; answered ['VAPOR']`, and at
    the neighbouring ulps) per solve, 9 distinct, so 6 would come from the store. I5 says a refusal recomputes.
    Exceptions are not stored (they pass `_store`), so I5's exception clause holds.
  - **I6.** Nothing is frozen at insertion. No ndarray is reachable from any result (values are Python floats; a
    `FlashResult`'s streams are frozen dataclasses of tuples), but `values`, `derivatives` and `k_values` are plain dicts
    shared by every hit (also under (a): `ComposedProvider`'s `replace` is shallow).
- **(iv) FB-04 counts per solve** (cold and warm1-3 identical): solver composition 98 calls / 40 distinct (90
  `evaluate_phase` + 8 `flash`), verifier fresh 54 / 35, verifier second fresh 108 / 48: **260 calls, 123 distinct per
  instance**, 137 repeats (53 %); 56 distinct across the three instances (the rest is I2's price). Plan §4's 143 counted
  the solver's start (20) and solve (40) apart; they share one instance and 20 keys: **updated to 123**. No call is made
  inside `compose` (the native convention needs no shift evaluation). Time, un-instrumented replay of warm3's 260
  requests, min of 7: all 136.7 ms, first-seen 60.4, repeats 76.8; the 260 cache keys 16.6 ms (64 us each); through a
  fresh `ExactPropertyCache` per instance 79.4 ms, **saving 57.3 ms** at the delegate level; at the composed level 140.2
  -> 81.2 ms, **saving 59.0 ms**. Plan §5's 55-60 ms holds; the key costs about a quarter of the gross saving.

**Placements.**

| option | where | hashed | digests that move | reconstruction | saving |
| --- | --- | --- | --- | --- | --- |
| (a) | `compose.py:243`: `ComposedProvider(ExactPropertyCache(provider), ...)`, after the anchors, per opted-in class | `compose.py` is in `COMPILER_MODULES` and in the implementation set of all four composed methods (`registry/builtin/methods.json`); its import of `thermo/cache.py` adds that file to `COMPILER_MODULES` (`tests/f6/test_structure_v2.py:173` requires the import closure) and to the four sets | `compiler_sha256`, so `model_version`, certificate and structural digests of every v2-compiled row (native `cubic.pr-v1` rows too); the four composed `self_sha256`, so `registry_sha256` (builtin pin), the data lock's `implementation_sha256` and `method_set_sha256` on composed rows | a second registered move in `benchmarks/perf/reconstruct.py` (compiler row and four `self_sha256` rows, leaves as PERF-2b-2), a `without_PERF5` registry check, the compiler-row history in `tests/test_f8_v2_route.py` | 57 ms |
| (b) | `application/v2_compiled_run.py:206` `_Material.fresh()`: the composed provider wrapped in a `ComposedProvider` subclass (in `application/`) whose `evaluate_phase`/`flash` go through `ExactPropertyCache(composed)` and whose `describe`/`describe_method` forward | neither `v2_compiled_run.py` nor `thermo/cache.py` is in `COMPILER_MODULES` or any registry row (grep of `registry/builtin/`, `tests/fixtures/registry/`); F0 M6's recorded keys come from `cache.py`, unchanged | none by construction; I3 is a bitwise no-op | none | 59 ms |

Both scopes are I2's: one composition each; the solver's `material.fresh()` (`v2_compiled_run.py:1325`) and each
verifier `fresh_material=material.fresh` (`:1382`) build their own. `v2_compiled_run.py:206` is the only production
caller of `compose_method`. Rejected: an `ExactPropertyCache` directly around the `ComposedProvider` (breaks
`delegated_face.py:287`); writing `ComposedProvider._delegate` from `application/` (a private attribute set from
another module); a memo inside the legacy providers (moves their own `implementation_sha256`, ADR 0065 D17's legacy
freeze); the wrap in an adapter's `_build` (`legacy_adapters/iapws95.py:28`: outside `COMPILER_MODULES`, but the
method's factory module, so it moves `composed.iapws95-v1`'s `self_sha256`, `registry_sha256` and every IAPWS row's
`model_version` through the data lock).

- **DECISION PERF-5a-1 (placement; FOR CODEX AND THE DESIGN LANE).** Recommended: (b). Same mechanism, scope and
  saving as §5, and no digest moves, so I3 holds without a second registered move. Opt-in by method id:
  `composed.iapws95-v1`, `composed.pr-c1-v1`, `composed.wilson-ig-v2`; not `composed.coolprop-heos-v1`. Costs: it
  departs from §5's wording ("`compose` wraps"); direct `compose()` callers (tests, `compose_support`) stay uncached; a
  hit returns the same result object (today each call returns a new one). Alternative: (a), at the price of the
  compiler and four method self-hash moves above. Reversible by: the PERF-5 commit.
- **DECISION PERF-5a-2 (I5 against `_DETERMINISTIC_FAILURES`; default).** I5 governs: PERF-5 stores `ok` results
  only, by a keyword on `ExactPropertyCache` whose default keeps today's behaviour (K02's tests and F0 M6 unchanged;
  `cache.py` is hashed nowhere). FB-04 then recomputes its 6 repeated refusals per solve. Alternative: a design-lane
  ruling that an exact-keyed deterministic refusal may be stored. Reversible by: the keyword.
- **DECISION PERF-5a-3 (I6 for dict-valued results; default).** No type change at insertion (a `MappingProxyType`
  is not JSON-serializable and could move artifact bytes); instead a PERF-5 test that every result's byte image at
  return equals its image at the end of an F1 run, plus the poison check. Alternative: freeze the dicts and prove the
  artifacts unchanged. Reversible by: the test.
- No STOP: every class bit-equal on repeat; a placement survives every dispatch; one exists outside
  `COMPILER_MODULES`.

## PERF-5

Brief `docs/briefs/LINE07-PERF-5.md`; PERF-plan §5 P1-6 under the binding ruling codex PERF-5a-RES (placement (b)).
Commits b7352167 (cache options), fa365fe8 (the wrap), 6e9b5f80 (tests), 6687568c (no-context calls, PERF-5-3).
One thread (`OPENBLAS/MKL/OMP_NUM_THREADS=1`).

- **DECISION PERF-5-1 (I6 mechanism).** `ExactPropertyCache(isolate=True)` stores a private frozen snapshot made at
  insertion: `values`, `derivatives` and each inner map, `k_values` copied into `MappingProxyType`s over dicts nothing
  else holds (an ndarray leaf copied with `writeable=False`; none occurs). Every successful return, the storing miss
  and every hit, is a fresh `replace` of the snapshot with new ordinary dicts (outer and inner); float objects are
  shared (immutable: no rounding, no re-parse). A result that is not stored is returned as the provider gave it (no
  alias with the cache exists). Why the snapshot rather than copy-on-return only: it also isolates the cache from a
  provider that keeps and mutates its own returned object (tested), and returned types stay `dict` as the providers
  give them (the byte image, with type names, is equal cached and uncached). Option off by default. Reversible by:
  b7352167.
- **DECISION PERF-5-2 (wrap form).** `_CachedComposition(ComposedProvider)` in `application/v2_compiled_run.py`, built in
  `_Material.fresh` for `composed.iapws95-v1`, `composed.pr-c1-v1`, `composed.wilson-ig-v2` only. It does not call
  `ComposedProvider.__init__` (it would read the composed provider's private fields); it forwards `describe()` and
  `describe_method()` (the two descriptions the consumers read: capabilities, and `MethodDescription` for
  `delegated_face.py:84/289`, `phase_check.py:182`, `flash.py:390`, `labels.py:163`, `point_eval.py:86`,
  `model.py:392/462/1143/1242`, `v2_certificate.py:920`, `v2_compiled_run.py:440`) unchanged and adds no `face`.
  `evaluate_phase`/`flash` go through one `ExactPropertyCache(composed, ok_only=True, isolate=True)` per instance,
  at the composed level. Reversible by: fa365fe8.
- **DECISION PERF-5-3 (a STOP the brief names: a test that passed at 6a58951a failed; FOR THE CALLER).** At 6e9b5f80
  `tests/f6/test_coverage_cases.py::test_check_on_the_builtin_registry` and `test_coverage_ci.py::
  test_coverage_matrix_check_on_the_builtin_registry` failed: `scripts/coverage_matrix.py` `measure` (:399) calls
  `provider.flash(request, None)` on the route's provider, and the key reads `context.accuracy_policy` (9 bases rows,
  `AttributeError`). Fix taken, isolated in 6687568c: a call with `context=None` is forwarded uncached to the composed
  provider (exactly the pre-PERF-5 answer; test `test_a_call_without_context_is_answered_uncached`, which fails
  without the fix). Both tests then pass (with the PERF-5 file: 35 passed). Alternative: revert 6687568c and pass an
  `EvaluationContext` in `coverage_matrix.py` (`benchmarks/perf/protocol.json` names that script: check first whether
  the protocol digest covers it). `wheel_data_check.py:247` and `v03_rc.py:504` also pass `None`, to providers not built
  by `_Material.fresh`.
- **Counts, FB-04 per solve** (test (viii) harness; solver, verifier fresh, verifier second fresh): uncached delegate
  calls 98 / 54 / 108 (distinct 40 / 35 / 48, as PERF-5a; refusals 8 / 2 / 5, distinct 3 / 2 / 4); cached 45 / 35 / 49
  = 129 (every `ok` request once: 37 / 33 / 44; every refusal called through: 8 / 2 / 5). A fourth `fresh()`
  (`v2_certificate.py:920`, reads `fluid_model`) evaluates nothing. Count mode F1 (IAPWS `property_calls`): cold and
  warm 260 -> 129, c1 267 -> 131, c2 257 -> 124; F2 1 513 and F3 1 676 unchanged (not on a wrapped composition).
- **Net saving (scratch micro-timing, PERF-5a's method, composed level, FB-04 warm3's 260 requests, min of 7, core 5,
  load ~2.3):** uncached 138.3 ms; default cache 81.5; `ok_only`+`isolate` 82.8; `_CachedComposition` 83.0: **saving
  55.3 ms** (PERF-5a: 59.0 at the default options; ok-only and I6 cost about 1.3 ms). End to end, warm
  `run_v2_compiled` min of 5, twice: uncached 944.2 / 945.4 ms, cached 883.4 / 887.4 ms (about 60 ms). Positive.
- **Identity.** Count-mode `run.py --fixture F1 F2 F3` (all kinds) at 6e9b5f80, scratch `--out`: `SUMMARY ... sampled=3/3
  identity=OK`. `run.py --identity count-run3 <new>`: `FAIL identity rows=31 expected=31 absent_samples=1 missing=-
  unexpected=- differing=- presence=- pins=F5D:cold bundle=- canonical=-`, equal to count-run3's own baseline line;
  F1 cold x c57f36264727 cert 61e46128a25e structural 99f933ab3705 (count-run3's), every F1/F2/F3 pair `distinct=1`.
  Test (viii) also has FB-04's `state()`, certificate and artifacts equal cached and uncached in one process.
- **Digests.** `registry_builtin.py --check` clean (94 descriptors); `compiler_sha256` 8746d30f1b83... at 6a58951a
  and at the head (computed; no `COMPILER_MODULES` file touched: the diff is `thermo/cache.py`,
  `application/v2_compiled_run.py` and the test); F0 `PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42`.
- **Battery at 6e9b5f80 (run.sh):** surface suites 2 545 passed, 28 skipped; tests/f4 147 passed (E-F4-8 in it);
  tests/f5 383 passed, 13 xfailed; tests/f6 544 passed, 1 xfailed, 2 failed (PERF-5-3, fixed in 6687568c and those two
  rerun green); tests/x08 + test_k03_newton + test_k02_cache + test_f1_builtin_identity + the PERF-5 file 123 passed.
  At 6687568c only the two coverage tests and the PERF-5 file were rerun (the change touches only `context=None`
  calls, which no route path makes).
- Lint: ruff check, ruff format --check, mypy clean on `cache.py` and `v2_compiled_run.py`; ruff on the test.

## PERF-5b

Brief `docs/briefs/LINE07-PERF-5b.md` (main) with its addendum (codex PERF-R-RES A, binding); findings
`docs/PERF-review.md` 1-5, 7, 8b, 8c. One thread (`OPENBLAS/MKL/OMP_NUM_THREADS=1`). Commits named per entry.

- **Finding 1 (I1, signed zero).** `_CachedComposition` forwards a request whose state holds a -0.0 in n, T, P or
  any attribute value (the only numbers `_property_key`/`_flash_key` encode; phase, properties, derivatives,
  specification and the context fields are strings) to the composed provider: neither looked up nor stored. Tests at
  the wrapper, both call orders, bitwise against an unwrapped composition: the reviewer's PR-C1 pair and -0.0 T, P,
  attribute on IAPWS (scripted echo delegate); 8/8 fail with the bypass disabled. Commit 4f1b5d0f.
- **DECISION PERF-5b-1 (finding 2; orchestrator's default, codex PERF-R-RES A supports it).** `_CACHED_METHODS` =
  `{"composed.iapws95-v1"}`. Reason: reviewer's per-call timing (uncached / hit / miss, us) Wilson 26/75/115, PR-C1
  100/76/195 (break-even about 80 % hits), IAPWS 623/71/725 (about 15 %); only IAPWS has a measured net saving (FB-04).
  Alternative: keep PR-C1 behind a measured hit rate. Reversible by: one line in `v2_compiled_run.py`. Tests: PR-C1
  and Wilson join (vi) "not wrapped"; the Wilson mechanism tests (I6 hits, delegated face) build a local
  `_CachedComposition`; (v) runs on IAPWS only.
- **Finding 3 (switch reaches P1-6).** `_Material.fresh` wraps only while `EXACT_REUSE.get()`; read once per
  composition. `phase/reuse.py`'s docstring names the stores under the switch (P1-1, P1-2, P1-6; not P1-3, P1-4).
  Verified by delegate counts (codex PERF-R-RES A), not only "not wrapped": FB-04 under `exact_reuse_disabled()`
  makes 260 composed requests and 260 IAPWS calls, 0 wrapper calls; a repeated IAPWS request off reaches the
  delegate 3/3 (on: 1/3). `tests/test_perf2_ab.py` F1 A/B now counts in-process: off 260 IAPWS calls, 0 wrapped; on
  260 wrapped requests, 129 IAPWS calls; state, certificate and structural digest equal (the A/B is cached against
  uncached). F2 (legacy route): 1 513 IAPWS calls off and on, 0 wrapped. Commits 55e2a774, 5c1e3d47 (55e2a774
  expected no IAPWS call on F2; it is the legacy route's, never wrapped; test fixed, nothing else changed).
- **Finding 4 (codex PERF-5-RES).** `scripts/coverage_matrix.py` `measure` passes `EvaluationContext(method.id,
  provider.describe().data_sha256)` (as `compose.py:254` builds its own). Callers with a `None` context, grepped over
  `src`, `scripts`, `benchmarks`, `tests`: only `coverage_matrix.py` reached a wrapped provider; `wheel_data_check.py:247`,
  `v03_rc.py:504`, `tests/test_v03_wilson_ship.py:142`, `tests/test_s10_records.py:489/530` call legacy providers
  directly (not wrapped, left as they are). The `context is None` branches, both `type: ignore[arg-type]` and the
  test `test_a_call_without_context_is_answered_uncached` are gone. Unchanged outputs: `coverage_matrix.py --check`
  clean, 132 triples, 50 admitted VERIFIED, 82 refused; the two f6 coverage tests pass. `coverage_matrix.py` is
  named in `protocol.json` only as text (no digest covers it). Commit 3f58a7c1.
- **DECISION PERF-5b-2 (finding 5: what a "Python float" is).** `_floats` requires `type(v) is float` exactly: an
  ndarray, a list, an int and `np.float64` (a float subclass) are not stored. Probe (scratch, FB-04): every IAPWS
  leaf is a Python float (109 values, 306 inner derivatives, 102 inner maps, 15 ok flashes), so no hit is lost.
  Alternative: `isinstance(v, float)` (admits `np.float64`, immutable). Reversible by: one line in `cache.py`.
  `_frozen_leaf` (the array-copy branch) is gone. Tests: codex's case (`setflags(write=True)`, `x[0]=42`: the next
  call is a provider call, value 1.0, 0 entries) and six leaf kinds never stored (list, float64, int, inner array,
  outer array, K-value array). Commit b162d31f.
- **Finding 7.** `test_v_every_public_method_of_composed_provider_is_forwarded`: every public callable of
  `ComposedProvider`'s MRO (without `object`) is defined on `_CachedComposition` itself. Commit 6b1786c1.
- **DECISION PERF-5b-3 (finding 8b under codex PERF-R-RES A: the baseline mode).** `run.py --identity HEAD...
  --identity-baseline BASE --mode M --fixture ... --kinds ...` (the head's own run flags are its declaration).
  Prints the strict judge's rows and line over BASE plus heads, unchanged (the old and new judge print byte-identical
  output with equal exit codes on count-run3 + PERF-5 head, P0 sets + count-run3, P0 sets), then
  `PASS|FAIL identity-baseline baseline=<sha> heads=<n> added= lost= extra= crashed= tolerated=`. It passes exactly
  when (1) each head holds exactly `declared_samples(protocol, M, fixtures, kinds)` (Runner.run_fixture's
  enumeration; repeats included; `lost`, `extra`, `crashed` name `<file>@<mode>:<row>:<kind>:<index>`: a crash or a
  removed record fails even where BASE holds the pair), (2) BASE holds exactly a full run in its own mode, and (3)
  every strict token is a `BASELINE_DEVIATIONS` entry for BASE's git_sha that BASE's own line carries. One entry:
  (3e5620f198fc, pins, F5D:cold), reason in code. Count and profile mode only: a timing run's repeats depend on the
  dispersion and load rules, so `--mode timing` is refused (SystemExit), not guessed. Alternative: a token set
  difference against BASE's raw line (the brief's first form; rejected by codex A: it would tolerate any token BASE
  happens to carry). Reversible by: 51a9994c. No protocol change. Tests `tests/test_perf5b_identity_baseline.py`
  (8): declaration = 43 lines of count-run3, 19 for F1-F3; head = count-run3's F1-F3 passes with
  `tolerated=pins:F5D:cold`; a child_error on F1 cold fails `crashed=...@count:F1:cold:1` and `lost=` (the raw line
  alone stays the baseline's); a removed F2 c1 fails `lost=`; a repeated record fails `extra=`; a changed F3 warm x
  fails `added=differing:F3:warm`; the same baseline under another git_sha fails `added=pins:F5D:cold`; CLI and the
  timing refusal.
- **Finding 8c (logged, nothing changed).** `--exact-reuse-off` (`tests/conftest.py:282-284`) and
  `exact_reuse_disabled()` set a `ContextVar` in the test process only. A solve in a spawned job process
  (`ProcessExecutor`, `application/jobs/executor.py`, a `multiprocessing` spawn) or in a subprocess CLI runs with
  reuse on. Affected under `--exact-reuse-off` (the A/B is vacuous for their process solves): the ProcessExecutor
  files `test_m02_experiment_job.py`, `test_m02_kill_chain.py`, `test_m06_browser_smoke.py`, `test_t07_identity.py`,
  `test_t07_store.py`, `test_t07_v17_reference.py`, `test_t07_w4c_process_executor.py`,
  `test_t07_w4d_duplicate_jobs.py`, `test_t07_w4e_error_mapping.py` (support `t07_process_support.py`,
  `t07_transport_support.py`); the subprocess-CLI files `test_doc_examples.py`, `test_syn001_oracle.py`,
  `test_t07_conformance.py`, `test_t07_w5b_cli.py`, `test_x06_mcp_http.py`. Not affected: `tests/test_perf2_ab.py`
  (inline executor; its F1 counts above prove the off side in-process) and `tests/f5/test_exact_reuse.py`. A/B claims
  exclude those spawned solves (codex PERF-R-RES A); none is claimed.
- **DECISION PERF-5b-4 (a STOP the brief names: a digest moved; resolved by reverting my own change, FOR THE
  CALLER).** The first proof (head 74b3ec55) failed the F1 identity: `differing=F1:c1,F1:c2,F1:cold,F1:replay,F1:warm`
  (certificate 61e46128a25e -> 02ebd4179097, structural 99f933ab3705 -> deadc55e4295, canonical ea1ace6540a5 ->
  f3c297178484; x c57f36264727 unchanged), and `test_perf2_reconstruct.py` 2 failed for the same cause. Cause: the
  certificate differs only in `model_version`'s suffix, the structure document's `compiler` source; `phase/reuse.py`
  is in `COMPILER_MODULES` and 55e2a774 reworded its docstring (finding 3's "reword the docstring"). Fix d2697869:
  `phase/reuse.py` restored to 4fd99318's bytes (`compiler_sha256` 8746d30f1b83... again, PERF-5's value). The
  switch's reach (P1-1, P1-2, P1-6; not P1-3, P1-4; not a spawned job process) is documented at the wrap
  (`_Material.fresh`) and here instead. Alternative: keep the reword and register the move of every v2-compiled
  certificate and structural digest (rejected: a docstring is no reason to move a digest; a design-lane call).
  Reversible by: reverting d2697869. Note for the design lane: a comment edit in any `COMPILER_MODULES` file moves
  every v2-compiled certificate; F0, the surface suites and tests/f6 did not catch it (all green at 74b3ec55), only
  the PERF identity fixtures did.
- **Proof at d2697869** (code head; logs `~/.cache/line07/perf5b-*.log`). Count mode `run.py --mode count --fixture
  F1 F2 F3` (scratch `--out`): `SUMMARY ... sampled=3/3 identity=OK`. Strict judge with count-run3, unchanged:
  `FAIL identity rows=31 expected=31 absent_samples=1 missing=- unexpected=- differing=- presence=- pins=F5D:cold
  bundle=- canonical=-` (count-run3's own line). Baseline mode: `PASS identity-baseline baseline=3e5620f198fc heads=1
  added=- lost=- extra=- crashed=- tolerated=pins:F5D:cold`. F1 cold x c57f36264727 cert 61e46128a25e (count-run3's).
  FB-04 / F1 IAPWS delegate calls per solve (count file, three providers, evaluate_phase + flash): cold, warm, replay
  40+30+44+15 = 129; c1 131; c2 124; equal to PERF-5. F2 24 and F3 117 property calls per solve (unwrapped).
  At 74b3ec55 (differs from d2697869 only in `reuse.py`'s docstring): tests/f6 546 passed, 1 xfailed (the two
  coverage tests in it); surface suites 2 545 passed, 28 skipped; F0 `PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61,
  M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`; `registry_builtin.py --check` clean (94 descriptors,
  registry_sha256 498ce4256851); targeted files (PERF-5, PERF-5b judge, perf2_ab, k02_cache, f4/test_point_check,
  perf2_reconstruct, f1_builtin_identity) 133 passed, 2 failed (the digest move above). The A/B in
  `tests/test_perf2_ab.py` 4 passed (F5's counts: drum hits M0 4, M1 1, M2 0; face evaluations 5 628 on, 14 937 off).
  Lint: ruff check and format clean on the 8 touched Python files; mypy clean on `v2_compiled_run.py`, `reuse.py`,
  `cache.py`, `run.py`; `scripts/coverage_matrix.py:285` has one mypy `no-any-return` from c83fdd9c (2026-12-06), not
  in this diff, left.
  At d2697869 rerun: `tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py` with the PERF-5 and
  PERF-5b judge files, 94 passed, none skipped (the two reconstruct failures gone).

## PERF-5c

Brief `docs/briefs/LINE07-PERF-5c.md` (main); ruling codex PERF-5b-RES (`docs/derivations/PERF-5b-RES-codex.md`,
binding). One thread (`OPENBLAS/MKL/OMP_NUM_THREADS=1`).

- **DECISION PERF-5c-1 (the 8b skip false PASS).** One classifier, `run.py` `sample_status`, used by
  `identity_tokens` and `coverage_tokens`. A skip marker is a `skipped` field or a `skipped` flag; a skip identity
  has kind and index None (`add_skip`). `skip`: marker, skip identity, no outcome; `skipped_required`: a marker on a
  sample with a kind or an index; `crashed`: no marker, `child_error` or no outcome; `skip_outcome`: a skip identity
  carrying an outcome; `held` otherwise. Coverage holds `skip` and `held` only, so a skip counts exactly where
  `declared_samples` expects `(mode, row, None, None)` (elsewhere it is `extra`); the three others are failure tokens,
  printed after `crashed=` as `skipped_required=` and `skip_outcome=` (entries `<file>@<mode>:<row>:<kind>:<index>`).
  The strict judge counts `skip`, `skipped_required`, `crashed` as absent (`ABSENT_STATUSES`), as before; the one
  difference is a marked skip identity carrying an outcome, absent at 3eab503b and now judged as a real sample (its
  `<row>:None` pair is `unexpected`): stricter, on a record no runner writes. Proof the strict output is unchanged:
  old and new `identity_across` print byte-identical lines with equal exit codes on each of the 10
  `evidence/PERF/**/samples.jsonl` files and on all 10 together. The verdict line gains the two fields, so the exact
  PASS line in `test_the_head_equal_to_the_baseline...` gains `skipped_required=- skip_outcome=-` (a format
  addition; the raw line is unchanged). Alternative: fold both into one token (rejected: a skip on a real sample and a
  skip that produced a result are different faults). Tests (4 new, file 12 passed; at 3eab503b's `run.py` the 4 new
  fail and the PASS-line test fails on the added fields): one F2 c1 skip fails `skipped_required=` and `lost=`;
  codex's all-19 head (flag form and field form) fails with `absent_samples=20`, 19 `skipped_required` and 19 `lost`
  entries, CLI exit 1; count-run3 as a full head (S2's registered skip) passes, S2 with an outcome fails
  `skip_outcome=`, S2 removed fails `lost=`; an F3 warm `child_error` with a skip flag fails `skipped_required=`.
- **DECISION PERF-5c-2 (the compiler digest pin, codex PERF-5b-4 ruling).** ADR 0060 D3 unchanged (LF-normalized
  source bytes, comments and docstrings included). `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned`
  asserts `compiler_sha256() == 8746d30f1b835287f10ee8cab1698876a02858662cbb1bf1654a2f34fa8f13e4` (the full digest,
  passes at 3eab503b's sources) and that every `COMPILER_MODULES` entry is under `src/openflowsheet/` (the test
  file is outside the hashed set); its comment requires the reviewed old and new digest, a reason and the affected
  identity evidence for a change, never an automatic refresh. CI selection: `scripts/check.sh`'s `pytest` step
  (testpaths `tests`, `addopts` deselects only `nlp` and `pymrm`; the file has no marker or skip) on all four legs of
  `.github/workflows/ci.yml`; Windows checks out `*.py` with LF (`.gitattributes`) and the hash LF-normalizes anyway.
  Not added to F0: `scripts/corpus_identity.py`'s nearest measure, M9, hashes the files feeding an
  `implementation_sha256` or `artifact_hash`; none of the 55 `COMPILER_MODULES` files is in its set, so a pin there
  is a new measure or an M9 set change, which re-records `benchmarks/f0/corpus.json` (moves F0, a stop) and changes
  ADR 0057 D3's measure table (design lane). Alternative: an M10 `compiler_sha256` measure (left to the design lane;
  codex's "fast CI/F0" is met by the CI selection). Reversible by: reverting this commit.
- **Proof at 3a4bea23** (logs `~/.cache/line07/perf5c-*.log`). Count mode `run.py --mode count --fixture F1 F2 F3`
  (scratch `--out`): `SUMMARY ... sha=3a4bea23dd24 sampled=3/3 identity=OK`. Strict judge with count-run3, unchanged:
  `FAIL identity rows=31 expected=31 absent_samples=1 missing=- unexpected=- differing=- presence=- pins=F5D:cold
  bundle=- canonical=-`. Baseline mode: `PASS identity-baseline baseline=3e5620f198fc heads=1 added=- lost=- extra=-
  crashed=- skipped_required=- skip_outcome=- tolerated=pins:F5D:cold`; F1 cold x c57f36264727 cert 61e46128a25e
  structural 99f933ab3705 (count-run3's). `tests/test_perf5b_identity_baseline.py tests/f6/test_structure_v2.py
  tests/test_perf5_property_cache.py` 59 passed; surface suites 2 545 passed, 28 skipped; F0 `PASS: M1 50/50, M2
  61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`. Lint: ruff check and format clean
  on the 3 touched Python files; mypy clean on `run.py` and the PERF-5b judge tests; `tests/f6/test_structure_v2.py:170`
  has one pre-existing `import-not-found` (`registry_builtin`, not in this diff).

## PERF-6: warm load-rerun on a fresh project (orchestrator, 2026-12-15)

- timing-run2 at 65c67bcd (protocol 284cd816aaa5, 23:10-01:46 CET, load 1.24 before, 3.63 after; 236 of 273 samples
  load-flagged): `identity=FAIL wall=9366 blocked=F2:warm,F3:warm,F5:warm`. Diagnosis: the three blocked rows are the
  only `child_error` samples, and their `None` digests are the only identity differences (every other row has one x
  and one certificate digest). Each child log ends in `idempotency_key_reused`: the load rule reran the whole warm
  process on the first attempt's project, which already held its c1 and c2 commits, so `perf-<row>-c1` was sent again
  against a moved head and the store refused it. P0 ran on a quiet host, where no warm process was load-rerun. Run 1's
  blocked warm rows are taken to be the same defect (not re-diagnosed).
- DECISION PERF-6-a: the warm rerun gets a fresh copy of the template (`warm_process(..., refresh)`, label
  `<warm|warm2>-rerun`); test `test_perf_loaded_warm_process_reruns_on_a_fresh_project`. A harness defect, no change to
  the protocol, the N rule or any P1 source. timing-run3 runs at this commit; timing-run1 and timing-run2 stay as
  records (untracked samples). Alternative: judge timing-run2 with the warm rows absent (rejected: the card needs F2,
  F3, F5 warm). Reversible by: reverting this commit.

### PERF-6b (sonnet-implementer, 2026-12-15): count run, judges, card, gate P1 evidence; STOPPED before the manifest

- timing-run3 (orchestrator): `SUMMARY PERF-P0 sha=d0f64eace9d7 protocol=284cd816aaa5 sampled=14/16 skipped=S2:fixture_absent(E-F6-15)
  noisy=1 partition=OK upper=OK setup_upper=0/64 identity=OK wall=14638`; load average 2.76 (1-min) at the start, 1.41 at the end.
- count-run1 (`evidence/PERF/d0f64eace9d7160bfb344379b51be60c82167e7e/count-run1`, `perf-p1-count`): `SUMMARY PERF-P0
  sha=d0f64eace9d7 protocol=284cd816aaa5 sampled=15/16 skipped=S2:fixture_absent(E-F6-15) noisy=0 partition=OK upper=n/a
  setup_upper=n/a identity=OK wall=2611`. Baseline judge (`--identity` count-run1 `--identity-baseline` count-run3 `--mode
  count`): `PASS identity-baseline baseline=3e5620f198fc heads=1 added=- lost=- extra=- crashed=- skipped_required=-
  skip_outcome=- tolerated=pins:F5D:cold`.
- **STOP (step 3, strict judge, FOR THE CALLER).** (a) `run.py --identity` over count-run3 + timing-run3: `FAIL identity rows=31
  expected=31 absent_samples=3 missing=- unexpected=- differing=- presence=F1:replay pins=F5D:cold bundle=F1:replay
  canonical=-`. The brief allows `pins:F5D:cold` only. (b) over P0 timing-run1 + timing-run3: `x` equal on every one of the
  30 rows (checked per row from the samples); certificate and structural digests differ on F1 (all kinds), F5 (c1, c2, cold,
  warm), S1-U10..U100 and X2 (cold, warm), none on F2, F3, F4, X1, F6, F7 (the PERF-2 STOP's list, F5D has no timing row);
  the same `presence=F1:replay bundle=F1:replay` tokens. Cause (read, not fixed): `child_replay` (`benchmarks/perf/run.py`
  about line 752) takes the bundle digest from `jobs/*/rerun` only when `len(reruns) == 1`; the second and later replays on
  the same project see more than one `rerun` directory, so `bundle_certificate_sha256` is `None` and the sample carries
  `certificate_bundle_missing_bundle` (timing-run3: 9 of 10 F1:replay samples; the same 1 of 5 in timing-run2 and 1 of 10 in
  timing-run1; count mode has one replay, so count-run1 is bound). P0 was exempt from the binding rules (PERF-2e-2),
  P1's protocol 284cd816aaa5 requires it. x and certificate digests of F1:replay equal cold's. Options (the caller's, not
  mine): (1) fix `child_replay` to pick the rerun of its own replay (a harness defect, no protocol or N change) and rerun
  F1 replay only (`--fixture F1 --kinds replay`, minutes) into a new timing run, then the card takes F1:replay from it; (2)
  rerun the whole timing run (4 h); (3) register the F1:replay presence/bundle tokens as a tolerated pin (a judge change).
  I chose none. The manifest is not written.
- Card: `benchmarks/perf/card.py` (committed) generated `evidence/PERF/d0f64eace9d7160bfb344379b51be60c82167e7e/card.md`
  from timing-run1, timing-run2, timing-run3 and the two count runs (every number read; notes section included). Its
  F1:replay row (the defective rows' timing) will move with option (1).
- **Gate P1 (§9) so far.** (1) I3 battery: the PERF-5c proof (65c67bcd: F1 baseline identity PASS, F0 M1-M9, surface
  suites) stands, since 65c67bcd..d0f64eac changed `benchmarks/perf/run.py`, its test and this file only (`git diff
  --stat -- src` empty); rerun here: `tests/test_perf2_ab.py tests/test_perf_runner.py` 11 passed (550 s). PASS. (2) step 3:
  FAIL as above (open). (3) counts, count-run1: F5 drum PR calls per miss 5 628 = distinct (M0, M1, M2 drum opens each 5 628;
  repeats 0), F5 flash structure equal to count-run3's (17 flashes, same per-point PR counts); solver/M1/M2 hits 4 / 1 / 0
  and face evaluations 5 628 on: `tests/test_perf2_ab.py` passed (the test asserts them); F1 IAPWS delegate calls per solve
  cold, warm, replay 129, c1 131, c2 124 (PERF-5's registered counts; distinct 123 / 125 / 117: the difference is the
  refusals called through, 6 / 6 / 7), S1 mass_flow calls(100)/calls(10) = 10.0 (P0 95.7). PASS
  except that "calls = distinct" holds as PERF-5 registered it (ok requests once, refusals through), not literally. (5) F5
  peak RSS (timing-run3): cold 179, warm 183, c1 183, c2 183 MB against P0 157, 156, 156, 156: +22 to +27 MB, bound +64.
  PASS. (6) `compiler_sha256()` = 8746d30f1b835287f10ee8cab1698876a02858662cbb1bf1654a2f34fa8f13e4, `src/` unchanged since
  3eab503b. PASS. (7) card exists: PASS (regenerate after option (1)).

### PERF-6b ruled (orchestrator, 2026-12-15): option 1

- DECISION PERF-6b-a: option 1. `child_replay` binds the rerun its own replay wrote (the one new `jobs/*/rerun`,
  listed outside the measured region); test `test_perf_replay_binds_its_own_rerun` (fails on b799ca41's code, passes
  with the fix; 8 runner tests pass, ruff and mypy clean). Then F1 is re-measured alone at this commit
  (`--fixture F1 --kinds replay`, the P0 re-measure form above), on a quiet host, out
  `evidence/PERF/<this sha>/timing-run4-f1replay`, superseding timing-run3's F1:replay row in the card (as P0's
  timing-run2 superseded named rows). Option 3 rejected: a tolerated pin would mask a digest the protocol requires
  (the brief's "Rejected"). Option 2 rejected: 4 h, and the same defect would recur without the fix. Reversible by:
  reverting this commit and rerunning the whole timing run.
- Judged at PERF-6b: count-run1 PASS identity-baseline; P0-vs-P1 x equal on all 30 rows; gate P1 items 1, 3, 5, 6, 7
  PASS with the numbers above; item 2 open until the F1:replay re-measure.

### PERF-6c (sonnet-implementer, 2026-12-15): judges with the F1:replay re-measure, card, gate P1, manifest

- `src/` is identical at d0f64eac and 600a4d34 (`git diff --stat d0f64eac 600a4d34 -- src` empty), so timing-run3 (every
  other row) and timing-run4-f1replay (`SUMMARY PERF-P0 sha=600a4d342847 protocol=284cd816aaa5 sampled=1/1 skipped=-
  noisy=0 partition=OK upper=OK setup_upper=0/2 identity=OK wall=30`; load 2.46 before, 1.43 after) are one P1 code state.
- DECISION PERF-6c-a: the strict judge takes several files but does not supersede a row: it merges every sample of the
  files it is given, so timing-run3's defective F1:replay samples (bundle digest None, 9 of 10) still fail it
  (`presence=F1:replay bundle=F1:replay`, shown by judging count-run3 + timing-run3 + timing-run4 together). The
  supersession is done on the input: a derived file (scratch, not evidence) `t3_no_f1replay.jsonl` = timing-run3's
  samples minus its 10 F1:replay samples (346 to 336), judged with timing-run4's. Alternative: judge timing-run4 alone
  (also run, below). Reversible by: dropping the derived file; no code change.
- Step 3 judge (a), count-run3 + timing-run3 minus F1:replay + timing-run4: `FAIL identity rows=31 expected=31
  absent_samples=3 missing=- unexpected=- differing=- presence=- pins=F5D:cold bundle=- canonical=-`. The only token is
  `pins=F5D:cold` (count-run3's own registered deviation `pins:F5D:cold`, PERF-5b-3). Timing-run4 alone against count-run3:
  same line with `absent_samples=1` (`F1:replay modes=count,timing x=c57f36264727 cert=61e46128a25e outcome=exact_replay:MATCH
  distinct=1`: timing-run4's replay equals count-run3's digests). PASS as allowed.
- Step 3 judge (b), P0 timing-run1 + timing-run3 minus F1:replay + timing-run4: `FAIL identity rows=30 expected=30
  absent_samples=4 differing=F1:c1,F1:c2,F1:cold,F1:replay,F1:warm,F5:c1,F5:c2,F5:cold,F5:warm,S1-U100:cold,S1-U10:cold,
  S1-U20:cold,S1-U40:cold,S1-U70:cold,X2:cold,X2:warm presence=- pins=- bundle=- canonical=-`: the PERF-2 STOP's list
  (F1, F5 c1/c2/cold/warm, S1, X2), none on F2, F3, F4, X1, F6, F7. `x_sha256` equal on all 47 (fixture, kind) keys of P0 and of
  P1 (timing-run3 minus F1:replay, plus timing-run4), checked per key. PASS as allowed.
- Card: `benchmarks/perf/card.py` takes `--p1-override <dir> --p1-override-rows F1:replay` (a named row of the P1 run
  replaced by a later run, as `--p0-run2` does for P0); `evidence/PERF/d0f64eace9d7160bfb344379b51be60c82167e7e/card.md`
  regenerated; its header and notes name the supersession and the re-measure's host load (12 samples all load-flagged,
  1-min load up to 2.77). F1:replay P1 median 2.122 s [2.103, 2.138] (P0 2.101): +1.0 %, against -1.3 % from the defective
  rows. Other card medians: F1 cold 2.183 to 2.123, warm 0.3228 to 0.2517, F5 cold 398.1 to 108.2, c2 7887.3 to 1465.8.
  Pre-existing lint (E501, 2 mypy messages) in card.py is untouched beyond the added lines.
- **Gate P1 (§9), final.** (1) I3 battery: PASS (PERF-6b: 65c67bcd proof stands, `src/` unchanged since; `test_perf2_ab.py
  test_perf_runner.py` 11 passed). (2) identity: PASS (step 3 above). (3) counts: PASS (PERF-6b numbers: F5 PR calls per
  miss 5 628 = distinct, solver/M1/M2 hits 4/1/0, F1 IAPWS 129/131/124 as registered, S1 calls(100)/calls(10) = 10.0).
  (4) falsifiers and poison: `tests/test_perf*.py tests/f5/test_exact_reuse.py` 144 passed (919 s): PASS. (5) F5 peak RSS +22 to +27 MB against bound +64: PASS. (6) `compiler_sha256`
  8746d30f1b83 unchanged: PASS. (7) card exists, regenerated with the supersession: PASS.

## 2026-12-16: CI 49664049500 red; the benchmark files made portable and lint-clean (orchestrator)

- windows-latest failed at collection of five test modules: `benchmarks/perf/run.py` imported POSIX-only `resource`
  and called `os.getloadavg`. mypy failed `benchmarks/perf/card.py` on every platform (two errors), and ruff did not
  pass card.py (26 E501 plus format). The run was cancelled once it could not pass.
- DECISION PERF-win-1: the two POSIX probes are defined per platform (`sys.platform == "win32"` branch, so mypy checks
  each side): on Windows `_peak_rss_mb()` is None and `load_average()` raises NotImplementedError (the protocol runs
  on POSIX hosts; the module stays importable for its tested helpers). Linux behaviour unchanged (`ru_maxrss / 1024`,
  `os.getloadavg()[0]`). Alternative: skip the five modules on Windows. Reversible by reverting this commit.
- card.py: typed locals (no numerics), ruff format, long strings split by implicit concatenation; the parsed AST is
  identical to before apart from the module docstring's usage line.
- Checks: mypy clean for linux, win32, darwin; `ruff check .` and `ruff format --check .` clean; the five PERF modules
  92 passed with CI's thread pins (OPENBLAS/OMP/MKL_NUM_THREADS=1). Without the pins the `fresh` fixture's F1 replay is
  `compatible_reproduction` and 8 setup errors follow, at the unchanged head 9ce3df9b too: environment, not this change.

## 2026-12-16: CI 49675451620 (7147af24): four check legs and default-install red (orchestrator)

- Platform-independent: `tests/test_t08_w4_changelog.py` globbed `evidence/[PKT]*` and caught `PERF` (last sorted PERF
  manifest `implemented`). DECISION PERF-ci2-1: the review table's package set is the v0.1.0 ids `[PKT]\d\d[a-z]?`.
- macOS, Windows: `taskset` (Linux) absent: the runner cannot run. DECISION PERF-ci2-2: the nodes that spawn the runner
  (`test_perf2_reconstruct.py` fixture `fresh`; `test_perf3_verifier_bookkeeping.py` S1 test) skip with the reason where
  `shutil.which("taskset")` is None.
- macOS, Windows: CoolProp is installed on Linux legs only (ci.yml "Install the coolprop extra's lock"). DECISION
  PERF-ci2-3: the `composed.coolprop-heos-v1` case of `test_vi_...` skips without the extra (the `test_s11_routing.py`
  pattern).
- OPEN (not fixed here): the PERF exact pins (F5 drum distinct `CubicPR.evaluate` 5628; certificate digest de76bd51...;
  identity `differing=` row) hold on TR09 and on CI ubuntu-latest `check`, and differ on arm (5140), macOS (5169),
  Windows (5654) and on **x86-64 Linux `default-install`** (6691, digest 8d62724d..., F4:cold also differing). Same
  platform, locks, thread pins in default-install; hiding CoolProp locally leaves 5628 (hypothesis "the CoolProp
  anchor" rejected). To an engineer: order or process-state dependence (a test defect) or solver nondeterminism (a
  defect). No re-pin and no platform gate until the cause is known.

## 2026-12-16: LINE07-PERF-PINS: the default-install pins move with the OpenBLAS kernel (opus-engineer)

- Cause (class 3, an environment difference that is not recorded): CPU-dependent OpenBLAS kernel selection. CI
  49675451620's `default-install` job ran on an AMD EPYC 9V45 (AVX-512), where NumPy's and SciPy's bundled OpenBLAS
  load the **SkylakeX** kernel; the `check (ubuntu-latest)` job ran on an EPYC 7763 with the **Haswell** kernel, as TR09
  (Threadripper 2950X, `m04_schema_fixtures.machine_class()` = `x86_64/Haswell`). Evidence: the THM-09 line R-796 prints
  (`perf-ci-default-install.log:1039` `cpu_model=AMD EPYC 9V45 ... openblas_numpy=SkylakeX openblas_scipy=SkylakeX`;
  `perf-ci-checkubuntulatest.log:1180` `cpu_model=AMD EPYC 7763 ... Haswell`) and `test_m04_schemas.py`'s E41 skip
  ("this is x86_64/SkylakeX") in the default-install log only. Installed sets differ only by the server and coolprop
  extras (numpy 2.2.4, scipy 1.15.3, casadi 3.8.0 in both).
- Reproduced on TR09 by the kernel alone (`OPENBLAS_CORETYPE=Sandybridge`, the three tests in isolation, thread pins):
  the same three failures with the CI signature: F5 drum on [6375]*3 (off [73319]*8; SkylakeX 6691 / 35889; pins
  5628 / 14937), F4-cold certificate 6e19e471... (pin de76bd51...), judge row `differing=F1:cold,F1:replay,F4:cold,
  F5D:cold`. In that set F4's and F5D's `x_sha256` also differ from count-run3; F1 cold and replay are equal (the v2
  route's digests did not move). Hits (M0 4, M1 1, M2 0), outcome CONVERGED/VERIFIED and the off/on byte equality held.
  Controls: the same three alone at the Haswell kernel 3 passed (651 s); with NumPy's own SIMD dispatch off
  (`NPY_DISABLE_CPU_FEATURES="AVX AVX2 FMA3 F16C"`, Haswell BLAS) 5628 and the digests held, so NumPy's ufunc dispatch
  is not the lever here. Not test order or process state: the certificate samples come from a fresh child, and both
  isolated runs reproduce in-process and child results.
- DECISION PERF-pins-1: the PERF exact pins (F5 counts, `fresh` certificate and x digests, the judge's `differing=`
  row) are judged on the class they were taken on, `PINNED_ON = "x86_64/Haswell"` by E41's `machine_class()`
  (`scripts/m04_schema_fixtures.py`), unchanged there. Elsewhere the discrete and structural assertions still run (hits,
  outcome, A/B bytes, three equal on-counts below eight equal off-counts, binding, hash scheme, bundle digest equality,
  the judge's missing/unexpected/presence/pins/bundle fields, VR's pairs among the differing ones) and the test skips
  with the measured values (pre-1.0 policy: a working pin reports a diff). No pin value changed. This also covers the
  arm, macOS and Windows values (ADR 0080). Alternative: F0's `ref-x86-64` (CPU-model list), which would stop CI's
  Haswell runners from judging the pins. Reversible by reverting the commit.
- OPEN to the design lane (not fixed; provenance): `run/manifest.py` `Environment` records the BLAS name and version
  but not the runtime OpenBLAS kernel, and `replay_rules._alike_and_pinned` gives `exact_replay` on an equal identity,
  version and threads. A bundle written on a SkylakeX host and replayed on a Haswell host is therefore an exact replay
  candidate although F4/F5D-class floats differ between the two. Recording the kernel (as `machine_class()` reads it)
  would change the manifest document and F0's inputs: an ADR 0007 D6 question.
- Checks after the change (thread pins): `test_perf2_ab.py` + `test_perf2_reconstruct.py` at the Haswell kernel 44
  passed (775 s); the three tests at `OPENBLAS_CORETYPE=Sandybridge` 1 passed, 2 skipped with the measured diff; the
  three in a fresh default-install venv (`pip install -c requirements.lock -e '.[dev]'`, no extras) 3 passed (743 s).
  `mypy` clean (514 files), `ruff check .` and `ruff format --check .` clean.

## E0

### E0-0 (opus-engineer, 2026-12-16): measured at dafaaa97, thresholds written before any code

- Tables: `evidence/PERF/dafaaa97ca73/E0-0.md` (probe `benchmarks/perf/e0_probe.py`). Cold judged medians: F1 2.110 s
  (import 0.872, store 0.836, registry 0.079), F5 3.562 s (import 0.856, store 0.817, registry 0.079, start 1.035).
- `start` is the drum's initial flash (`_flash_start` -> `model.open` -> `native_flash`); the F5 warm process has it at
  1.025 s too, so it is numerics, not cold-start cost, and E0 leaves it alone.
- Store: the legacy store's fill, YAML parse 0.403 s (libyaml 0.041 s, equal documents) and D2 `identify` 0.352 s of
  0.796 s; F5 reads 4 records (all of `benchmarks/x08/components.yaml`), F1 1 (`benchmarks/s05/components.yaml`), no
  key lookups. Import: `scipy.stats` (through `studies.surrogate.conformal`, unused by the cold solve) -0.20 s when
  stubbed; `run.compare`'s policy YAML at import 26.7 ms (libyaml 2.6 ms).
- **Thresholds for E0 step 3 D** (judged medians, PERF runner, core 3): F5 cold <= 2.75 s, F1 cold <= 1.25 s; store
  <= 0.08 s and import <= 0.70 s on both. Set from the measurement (estimates F5 about 2.55-2.6 s, F1 about 1.1 s),
  not from the design's scenario (F5 1.2-2.0, F1 0.65-0.9), which counted F5's `start` as fixed cost and an import of
  0.35-0.5 s that the importtime table does not support without restructuring `model_signatures`' tables.

### E0 (opus-engineer, 2026-12-16): build

- Commits (wp/E0): f35357ab E0-0; 87b84e4a libyaml in the legacy importer; f1082a4d the installation legacy store
  opened by digest (`records.importers.legacy.available_parts`, `records.stack.LegacyStore.by_digest`, `_PartStore`);
  22a925fc probe; 6a530637 scipy.stats deferred and run.compare's policy through libyaml; 7c71c76b a digest-index
  miss loads every file. Tests `tests/test_e0_cold_start.py` (10).
- Store after (probe, fresh process): open (read and hash 8 files) 0.0013 s; first read of an x08 record (import of
  the 4-record file, libyaml, D2) 0.026 s; of the s05 record 0.002 s. The eager fill with libyaml is 0.425 s
  (identify 0.341 s of it): libyaml alone would not meet the store threshold; the lazy open does.
- DECISION E0-1 (the design is file-blind): the legacy store's part is one legacy file, the unit the committed index
  hashes. At open every file's bytes are hashed against the index (a mismatch is `legacy_record_drift(<file>, <first
  id>)` at open, as before, with nothing parsed). The per-record check (the importer's SHA against the index's) needs
  the import, so it runs at the first read of a record of that file: a stale index is refused at that read, and a
  record of another file still reads; a SHA the digest index does not hold loads every file before it is answered as
  not held (7c71c76b), so a stale entry is refused as `legacy_record_drift` at the read of the record's true SHA,
  as `tests/test_rel_wheel_f2.py::test_control_b_a_gp_c1_record_altered_in_the_installed_index` pins (X08 design round
  5 ruling 1; it failed with `component_unknown` before 7c71c76b). Before E0 the whole store refused at open. Only a
  stale index (an importer change without `scripts/records_legacy_index.py`, or an altered installed index) reaches
  this path. Alternative: import every file at open (keeps the refusal at open; store stays about 0.43 s with
  libyaml). Reversible by setting `INSTALLATION_LEGACY = LegacyStore(available_records)`.
- DECISION E0-2 (not switched): `records.normalize.loaded` (user files and v2 revisions; the unique-key loader of
  `normalize.py:110`) stays on PyYAML's Python `SafeLoader`. Measured: libyaml's composer (Cython, recursive) crashes
  the process (SIGSEGV, rc 139) on `"[" * 100000 + "]" * 100000` (depth 10 000 parses), where the Python loader raises
  `RecursionError`, which `loaded`'s callers refuse as `record_schema_invalid("")` (test_f3_record_model's unbounded
  input rule). A C loader there needs a depth guard (an event pre-pass refusing aliases and depth) whose bound would
  change which deep documents are refused: a valid-refusal change, for the design lane. Neither cold solve calls
  `loaded` (no YAML parse but the legacy importer's in the F5 cold profile), so E0 loses nothing by leaving it. Its
  repeated-key and alias refusals are re-asserted in `tests/test_e0_cold_start.py`. The legacy importer's input is
  byte-pinned (hashed against the index before the parse), so libyaml there sees only the eight known files.
- Measurement note: the runner's `store` boundary (`LegacyStore.store`'s first call) now times the open only; the
  import of the one file a solve reads lands in the boundary around that read. The judged totals carry both.
- DECISION E0-3 (a working pin re-taken, pre-1.0 policy): the built-in `registry_sha256` (E-F1-5,
  `tests/fixtures/registry/builtin-sha256.txt`) moves 7887fe75... -> 84ab0c02... because the `legacy-yaml` data
  source's implementation module `records/importers/legacy.py` changed (libyaml parse, `available_parts`); the
  descriptor tables and `tables.sha256` are unchanged (`registry_builtin.py --write` rewrote only the constant;
  `--check` clean). The source's output is byte-equal (test A), so its descriptor version stays 1.0.0. No other file
  pins the value. Found by `tests/test_f1_builtin_identity.py` (3 failures at the head, green after the re-take).
  Alternative: keep `legacy.py` byte-identical and give up libyaml in the importer (the lazy store alone parses one
  file per cold solve, so the cold numbers would barely change); not taken because the brief names the libyaml
  loader. Reversible by reverting 87b84e4a and the re-take together.
- Acceptance (`evidence/PERF/1feb7eb5c5e0/E0.md`): D PASS, F5 cold 3.562 -> 2.539 s (<= 2.75), F1 cold 2.110 ->
  1.069 s (<= 1.25); import 0.856/0.872 -> 0.640/0.643 (<= 0.70); store 0.817/0.836 -> 0.001 (<= 0.08); every digest
  equal to the base run's. A, B, E pass; C: F0 PASS at 1feb7eb5, surface/replay/VR suites per test equal to dafaaa97
  after the E0-3 re-take; `test_e_f3_11` fails identically at dafaaa97 (catalogue misses for `verify/` codes, not E0).
- Left over: the syn001 column stack in `model_signatures`' tables (about 85 ms of import beyond scipy.sparse) needs
  those tables restructured; `registry` (0.08 s) is outside §10.3; F5's `start` (1.03 s) is flash numerics.
- 2026-12-16 E0 review (docs/reviews/E0-review.md, 0 must-fix) fix round (orchestrator):
  - S1 fixed: `_PartStore._load` re-checks the requested SHA under the lock (records/stack.py), so a second concurrent
    first read of one part returns instead of importing every part; test
    `test_b_two_threads_reading_one_part_import_it_once_and_no_other` (fails without the re-check, passes with it).
  - S2 (amends E0-3's text): the registry_sha256 re-take also means bundles recorded before E0 that used `legacy-yaml`
    replay as `compatible_reproduction` instead of `exact_replay` (replay_v2.py:196-197, 266-270); accepted under the
    pre-1.0 policy (no user bundles exist; honest provenance kept). The stated alternative (leave legacy.py untouched)
    would also need `available_parts` moved out of legacy.py.
  - E0-1 amends PERF-P2-design §10.3's "a record whose bytes do not match fails at open": file bytes are still checked
    at open; a stale per-record SHA in the index is refused at the first read of its file (or at a listing).
  - Follow-ups, not E0: the parse-equality test checks nothing on a host without libyaml (note); the message catalogue
    and extension discovery already send extension YAML to the C loader, so a deeply nested extension file can crash
    the process (pre-existing; to the next code-health item).

## SCALE-B: the trial jobs of a stability test in lockstep (D08 WO-B, 2026-12-22)

Specification `docs/design/D08-scale.md` §5.2 (main checkout). Commits on wp/SCALE-B from dffbc547. New module
`phase/lockstep.py` (the drivers); `ExactEvaluate.prefetch`; `PhaseModelValues.point`; `CubicPR.batch_exact`;
`trials._minimise` and `_job_steps` over one generator, `_minimisation`; `verify/tpd_search.py` with its own driver
(it still imports nothing of `phase/`); `multiphase._slot_states` prefetches.

- DECISION SCALE-B-1: `batch_exact` is read from the face's **class** and must be `True`, as `pure_evaluate` is
  (D08 §5.2 item 8 writes `getattr(face, ...)`). An instance attribute or a truthy value does not opt in, and a wrapper
  that delegates attributes does not inherit the declaration. `CubicPR` is the one class that declares it;
  `tests/f5/test_lockstep.py` fails for a declaring class of `openflowsheet.methods` it does not check.
- DECISION SCALE-B-2: B1 is bitwise on every field and mask for every point without a NaN amount. At a NaN amount (no
  root present, every field NaN) numpy's vector and scalar loops choose the NaN's sign bit differently; there the test
  compares with one NaN pattern. Measured at the head: no number and no mask differs anywhere, 0 differences at
  points without NaN amounts. Nothing reads those fields: the point is refused on `present`. Alternative: evaluate
  such points alone; not taken, it would add a scan of every batch for no reader.
- DECISION SCALE-B-3: an exception met in lockstep is not kept per job (D08 §5.2 item 6): the test's jobs are driven
  again job by job, in both drivers. The exception raised, its message and the order that decides it are then today's by
  construction, `reverse` included, and a job 2 that is never asked for raises nothing. Price: that one failing test is
  evaluated twice. Reversible by keeping the exceptions with the jobs.
- DECISION SCALE-B-4: `scripts/stab1_census.py` counts the points the jobs ask for, not the calls of the face, and job 2
  only where it ran. Its numbers on F5 equal the parent's: 447 and 481 evaluations, job 2 67 in 10 and 101 in 15 runs.
- DECISION SCALE-B-5: item 9 is kept: N = 10 with certificate 5275 -> 4721 PR calls (554 fewer; the rule was 500).

**State: PARKED at a clean point (budget brake, 2026-12-22). The branch is not mergeable: pins are not re-taken.**

Done, with numbers:
- B1: PASS here (x86_64), at the first commit 8dc3a4029: C = 2 and 10, batches 1 to 64 (SCALE-B-2). Other CI legs unmeasured.
- B3, refusals, exceptions, false declaration: `tests/f5/test_lockstep.py` passed at 8dc3a4029 (44 passed with
  `test_exact_reuse.py` and `test_cubic_pr.py`). **Not re-run** after the restructuring commit 65022c252.
- B4: PASS at 4de7854c9, N = 10 with certificate: 4721 PR calls (at most 5300). Not re-run after 65022c252.
- Code health against dffbc547: debt 278.90 -> 254.60, PASS. Ruff clean on `src`, and on the tests and script touched.

Open (unmeasured): every test at 65022c252; B2 and the bitwise comparison with the parent (column 10, 20, 40, VCM, decanter,
FB-04, coverage matrix); B5 and the timing table; mypy; the neighbour tests; F0; the pins (`compiler_sha256`, and the
registry, catalogue, F1 and F5D digests that may follow) with the forced-digest proof; whole-tree ruff.

Next step: read the two jobs queued on the core queue, `~/.cache/jobwatch/logs/scaleb-full.log` (timings, then the
comparison with the parent, the compiler digest forced in both; the head is a copy of `src` at 65022c252 in
`~/.cache/line07/scaleb/headB`) and `scaleb-narrow.log` (mypy, registry check, neighbour tests, F0, on the worktree).
Relaunch: `bash ~/.cache/line07/scaleb/full.sh ~/.cache/line07/scaleb/headB` and `bash
~/.cache/line07/scaleb/narrow.sh <worktree>`, each through `jobrun --cores 1`. B5: `sc_base*.json` against `sc_head*.json`
(`f6_scaling.py` at N = 10). `full.sh` compares with the parent only; `x_sha256` against `series.json` (B2) is a separate
check. Then re-take the pins once and repeat the narrow run.

## SCALE-B2: the lockstep trials on main 0066c7f9a (2026-12-27)

Order `docs/briefs/LINE08-SCALE-B2.md`. Main merged into wp/SCALE-B (cf9680bcc), the tests extended (7a93f8dff), the pins taken once
(118a16885). Parent of every comparison: main 0066c7f9a. This part closes the open points of part SCALE-B.

**What the merge met.** `phase/trials.py` was the one textual conflict: the jobs are now built from main's `_jobs`, so a trial that
`phase.exclusion.omits` leaves out never becomes a job. The rest merged in silence:

| Main's change | Reached by a lockstep driver? | Shown by |
|---|---|---|
| F5's omitted trials (D6, `omits`) | Yes, before the jobs are built; job 2 as before | `test_b3_an_omitted_and_an_excluded_slot` |
| F5's excluded ends (`stability._admitted`) | No: read after the jobs, from the same `TrialRun`; the test compares the whole `tangent_plane` report | the same test |
| The verifier's `barred` and class `excluded` | Yes, **and the silent merge was broken**: main's `_job` reads `face`, which the branch had taken out of it (ruff F821; every search would have raised `NameError`). `_job` has `face` again, for the declaration only | the same test; `test_confined_exclusive_verifier.py` |
| The verifier's one-component models (`_pure_jobs`) | Yes: jobs of one evaluation, a round per model | the same test (its face has `FLUID(c)`) |
| `_least_trial` and a NaN tm* | No: `verify/phase_check.py`'s test at one component, no search | `test_f5_review_fixes.py` |
| `_scalar_tests` and a refused scalar test | No: one-point calls of `stability.py` after the jobs | `test_delegated_phase_service.py` |
| Wilson K in `methods/wilson_k.py` | No: the starts, before the jobs | B2 |
| X13's flash at a reaction equilibrium | The solver's test: no, it hands `test_set` the provider's bare face, so it runs job by job (618 calls before and after). The verifier's search of its streams: yes | cases `x13flash`, `x13pfr` below |
| F7's dynamic problems, `phase/entering.py` | Yes, through `MaterialModel`'s flashes and `_slot_states`; `entering` itself is linear algebra after the solve | case `f7` below; `test_entering.py` |
| The delegated face, the new methods | No: no other class declares `batch_exact`, and the drivers read the class | `test_every_declaring_class_is_checked_here`; coverage matrix |

- FINDING SCALE-B2-1: X13's solver test would gain the same factor if `phase/reactive.py` took `provider_face(provider)`. Not done: outside this order.

**Gates.** CPU s on TR09, thread pins 1, one core, median of 3, parent and head in turn.

| Gate | Result |
|---|---|
| B1 | Met here (x86_64/Haswell): C = 2 and 10, 1540 points each, batches 1, 2, 5, 7, 13, 14, 64, every field bitwise (SCALE-B-2 at a NaN amount). A failure names field, C, batch size, point, T, P, n and both values. The other CI legs are unmeasured |
| B2 | Met. x of N = 10, 20, 40 is the parent's and `series.json`'s `x_sha256`. Column, VCM, decanter, FB-04, all coverage-matrix cases (131 rows), F7's prototype drum (order 1, 2 s: rows, groups, 67 tests) and X13 (five flashes; PF5 through the service): x, ordered trial reports, counters and certificate equal but for `model_version`; with the parent's source hashes forced, `model_version` too (column 10, VCM, decanter, X13) |
| B3 | Met: a witness, a refused job, job 2 skipped, reversed, omitted, excluded: equal `TrialRun`, `tangent_plane` report and `SearchResult` |
| B4 | Met: 4721 PR calls at N = 10 with certificate (at most 5300; parent 26 605). N = 20: 54 997 -> 9686. N = 40: 109 858 -> 19 363 |
| B5 | Met: 0.259 per iteration (at most 0.35), 0.260 for start, solve and certificate (at most 0.36) |

| Case | Parent | Head | Ratio |
|---|---|---|---|
| Column N = 10, per iteration | 2.749 | 0.711 | 0.259 |
| its start | 19.857 | 4.977 | 0.251 |
| its solve | 27.134 | 7.251 | 0.267 |
| its certificate | 21.001 | 5.387 | 0.257 |
| start + solve + certificate | 67.784 | 17.615 | 0.260 |
| VCM | 17.611 | 9.657 | 0.548 |
| Decanter | 1.345 | 0.702 | 0.522 |
| FB-04 (the small case that does not batch) | 0.663 | 0.652 | 0.983 |
| Column N = 20 (one run) | 143.5 | 37.1 | 0.258 |
| Column N = 40 (one run) | 288.5 | 76.7 | 0.266 |
| F7's prototype drum (one run) | 17.2 | 11.1 | 0.65 |

- DECISION SCALE-B2-1, the switch of a CI leg where B1 fails: `CubicPR.batch_exact` (`methods/cubic_pr.py`) becomes a test of the
  platform there, e.g. `platform.system() != "Windows"`. Both drivers read only that attribute, so that leg runs job by job with
  the same results. `test_every_declaring_class_is_checked_here` and the B1 and batch-size asserts of `test_lockstep.py` then read it too.
- **SCALE-B2-PIN.** `compiler_sha256` ff700815 -> 875b9656 (`phase/lockstep.py` joins `COMPILER_MODULES`; `phase/{trials,reuse,multiphase}.py`,
  `methods/{cubic_pr,phase_model}.py`, `compile/structure_v2.py`). The registry digest b4469e8e -> de39b504: `cubic.pr-v1`'s `self_sha256`.
  PERF-2: F1 cold and replay a98e386b -> ecb4569a, F5D d125a7c3 -> d341a041; F4 de76bd51 unmoved. x equal in all four samples (c57f3626,
  297dbed2, 89227638). Proof: with the parent's source hashes and module set forced into `selfhash`, at 7a93f8dff with the old pins,
  `test_perf2_reconstruct.py`, `test_structure_v2.py`, `test_f1_builtin_identity.py`, `test_f8_v2_route.py` pass (63) and
  `registry_builtin.py --check` is clean. PERF-2's count of model calls in F5's drum flash (`test_perf2_ab.py`): 333 -> 139 with the store, 644 without it as before.
- Code health against 0066c7f9a: debt 265.10 -> 242.10 over 8 files, none rose.
- Scripts and dumps: `~/.cache/line07/scaleb2/` (`full.sh`, `dump.py`, `cmp.py`, `forced.sh`); not committed, no release needs them.
- Tests: the changed files and their neighbours 135, 959 and 53 passed in three runs, a few files in two of them (one red first, the count pin above, then re-taken); the changed test files in
  the default install 85 passed; `mypy` and whole-tree ruff clean; `generator_checks.py --affected 0066c7f9a` 28 PASS of 28, F0 with it.
  The wide run at the final head: `~/.cache/line07/scaleb2.log`, details in `~/.cache/line07/scaleb2/s*.log` and `f0.log`.

**Corrections after the review** (2026-12-27, SCALE-B3; `docs/reviews/LINE08-SCALE-B-review.md`; the sentences above stay as written).

- S1 and S2: `tests/f5/test_lockstep.py` now drives two phase models whose numbers differ (B1 loops over `face.phase_models`; `test_b3_two_models_keep_their_own_numbers`)
  and holds that a job 2 nobody asks for raises nothing (`test_a_job_2_nobody_asks_for_raises_nothing`). The review's three planted faults now fail them.
- S3, over SCALE-B2-1: the switch is not the platform. numpy chooses its loops at run time by the processor's features, so a difference belongs to the processor and the numpy build.
  If B1 fails, `batch_exact` is False everywhere until the operation is named; then it is decided by that operation. A green B1 proves the processor it ran on, not the leg's name.
- N2, over gate B1: "1540 points each" was true of batches 13, 14 and 64 only in part (1534 to 1540) and of batches 1, 2, 5 and 7 not (385 or 386; a batch of 7 met two of the seven
  edge kinds). Now every batch size covers all 1540 points of each C.
- N4, over gate B2: "all coverage-matrix cases (131 rows)" is 128 rows, two for each of 64 cases, and the three columns. 17 of the 64 cases call the PR face; the other 47 do not
  reach a lockstep driver.
- N5: the case `x13pfr` ends `LINE_SEARCH_FAILED`, certificate `FAILED`, in both trees. It is an identity case (444 tests), not a converged reactor; the converged reactors are in
  the coverage matrix.

**SCALE-B4** (2026-12-27, `docs/briefs/LINE08-SCALE-B4.md`).
- Merge: wp/X07b (0b00b998c) is in wp/SCALE-B at 15df50b47; `docs/decision-register.md` is the one file both changed, and no pin was re-taken.
- Runs at 15df50b47: tests 1093 passed (named set), 23 (ledger), 573 (other readers of the pins), 959 in the default install; generator checks 115 PASS, 0 FAIL, 9 UNMET of 124; F0 PASS; ruff and mypy clean. The whole suite at 700443e43: 27801 passed, 0 failed.
- Manifest: not committed. `schemas/evidence-manifest.schema.json` does not admit the id `SCALE-B`; adding it amends ADR 0059 D1 (its D3). Draft: `~/.cache/line07/scaleb4/manifest.draft.json`. B1 on Windows, macOS and Linux ARM is not measured; the package's CI run shows it.
