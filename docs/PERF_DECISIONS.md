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
