# CH07 decisions (append-only)

Package: CH07, the 0.7 code-health paydown (card `ofs-line07-codehealth`, answer A, VERIFIED 2026-12-17;
`docs/LINE07_DECISIONS.md` 2026-12-17 08:12Z). Design note: `docs/design/CH07-split-plan.md`. Format: DECISION id:
question -> choice. Alternative. Reversible by. Grep this file; do not read it whole.

## Architect (CH07-A, 2026-12-19, measured at wp/CH07 9abd491c)

- **DECISION CH07-D1** Gate mode: which `codehealth gate` mode judges a CH07 step? -> `refactor` mode only, no
  `.codehealth/restructure/` or `interface/` plans (the brief forbids touching `.codehealth/*`). Consequence: no public
  name (no leading underscore) moves, changes signature or disappears; a new module holds only private module-level
  names; code moves to a new module only when it has no runtime reference to a name that stays behind (else a cycle).
  Alternative: restructure mode with orchestrator-committed plans (as S19), which would also allow moving
  `V2RunRefusedError`, `TearSeed`, `carried_index`, multiphase's `Slot`/`TAU_BETA` and phase_check's public constants
  into lower modules and so split `v2_compiled_run.py`, `v2_certificate.py` and `model.py` by file as well.
  Reversible by: a later package commits restructure plans and moves code; nothing in CH07 blocks that.
- **DECISION CH07-D2** New modules: which files does CH07 create? -> exactly three, each a verbatim move of a
  self-contained private group: `phase/rachford_rice.py` (multiphase's Rachford-Rice group), `phase/pure_saturation.py`
  (multiphase's X09 saturation kernel), `verify/phase_check_reads.py` (phase_check's eight leaf helpers). Every other
  restructuring is in-module. Alternative: in-module only (multiphase keeps the `huge_file` smell; phase_check, at 984
  NLOC, crosses the 1000-NLOC `large_file` threshold during extraction, which fails the gate and `codehealth diff`).
  Reversible by: moving the groups back (verbatim) in one commit per module.
- **DECISION CH07-D3** Work-order split: five modules, one Opus WO each? -> six WOs: `phase/multiphase.py` is split
  into M1 (fixed-set kernel) and M2 (set logic and spec flashes): 2687 lines, 560.9 debt and about 1500 lines of
  functions to restructure do not fit 150k context. Riders: `phase/contract.py` with VR (`v2_compiled_run.py`, its
  only src caller of `contract.solve`, same tests); the `methods/cubic_pr.py:240-242` comment with MM (as
  PERF-VCM-RV-N2 names). Alternative: contract.py with PC; cubic_pr with M1. Reversible by: re-assigning in the briefs
  before the WO starts.
- **DECISION CH07-D4** Order: -> WO-0 (baseline, tooling), M1, PC, M2, VC, MM, VR, then one reviewer. Hashed WOs (M1,
  M2, MM: their files are in `COMPILER_MODULES`) run strictly in sequence because each re-pins the same identity
  files; M2 needs M1's file. PC, VC and VR are independent and may each run beside one hashed WO, in pairs (M1 with
  PC, M2 with VC, MM with VR), when no other critical-path agent needs a slot. Alternative: strictly sequential.
  Reversible by: running the list sequentially (the default whenever a slot is short).
- **DECISION CH07-D5** Acceptance procedure: how is each WO judged? -> (a) a static-only trial gate (the WO base's
  `.codehealth/config.toml` with every `[[gate.tier]]` removed, passed with `--config`; exit 3 is a pass) over the WO's
  src-only commits, for every WO; (b) the full refactor gate where its tiers apply (PC, VC, VR: no compiler pin
  moves; for PC at its last src commit, before the test retarget); (c) the CH07 suite, F0, the PERF count comparison
  and the identity evidence at the WO head. Alternative: the full gate for every WO; impossible for M1, M2 and MM,
  whose src change moves `COMPILER_SHA256_PIN` and the PERF certificate pins (tests the gate forbids a step to edit).
  Reversible by: dropping (a) for WOs that pass (b).
- **DECISION CH07-D6** Identity evidence of a hashed WO: -> the PERF-VCM-PIN-1 procedure (count pilot at base and
  head, F1 certificate and state documents differing in `/model_version` alone, re-pin `COMPILER_SHA256_PIN` and a
  new `CH07_<WO>_MOVED` table first in `CERTIFICATE_MOVED`), with the count files compared after masking the
  frame-provenance fields `via`, `caller` and the `model` label suffix, which a restructure moves by design (line
  numbers and function names of callers). Alternative: `benchmarks.perf.run --compare-counts` unmasked; it fails on any
  shifted line. Reversible by: comparing unmasked and reading the differences by hand.
- **DECISION CH07-D7** Debt metric: what does "debt over the module falls and no other file rises" mean when code
  moves to a new module? -> the module set (the module plus the new modules split off it) is the unit;
  `codehealth diff --base <WO base> --head HEAD` must PASS (no rise over touched files, no new file smell, no new brain
  function, no new cycle edge); every pre-existing file other than the module set keeps its debt. Targets per module
  set are in the note, section 6. Alternative: per file, which would count a verbatim move as a rise. Reversible by:
  reporting per file.
- **DECISION CH07-D8** W3's rises outside the five modules (`phase/flash.py::flash` +2, `units_v2/compile.py::_derived`
  +1, part of R-6's +27.9) -> not edited in CH07; the rest of R-3, R-4, R-6 and X09's +47.0 sit in functions CH07
  restructures and are paid there. Alternative: add the two files (two more hashed edits, no further debt of note).
  Reversible by: a later code-health item.
- **DECISION CH07-D9** Speed: how is "restructuring never slows the solver" checked? -> by design rules on every WO
  (extract at loop level, no per-iteration allocation, no recomputation; the PERF evaluation counts must stay equal)
  and one PERF timing pilot at the end of CH07 (CH07 base against CH07 head, quiet slot under LINE07 rules), pass when
  no fixture's median wall rises by more than 3 %. Alternative: a timing run per WO (six quiet slots). Reversible by:
  adding per-WO timing to a WO brief.
- **DECISION CH07-D10** Shared Newton/sensitivity layout: `_newton` and `implicit_rows` build the same unknown layout
  and the same local blocks; CH07-M1 builds both from one `_layout` and one `_local_block` (residual and Jacobian
  paths describe the same function; CLAUDE.md scientific conduct). The shared `_local_block` computes the
  normalisation `x` only for a non-incipient slot (`implicit_rows`'s form), so `_newton` stops evaluating an unused
  `x` for the incipient slot: no value changes, and no exception can (numpy's default errstate warns, never raises,
  and no enclosing `np.errstate(... = "raise")` exists). Alternative: `_newton`'s form (compute `x` for every slot);
  equally harmless. Reversible by: one line in `_local_block`.

## BASELINE CH07-WO0 (2026-12-19/20, code at wp/CH07 851cac31 = wp/PERF-VCM 9abd491c; HEAD 566e9ec3 adds only `scripts/ch07/counts_equal.py`)

Environment: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src`, tools from the main checkout, jobs through `line07/run.sh`. Logs under `~/.cache/line07/` (`ch07-g3w.log`, `ch07-full.log`, `ch07/*`).

- **G9** `codehealth arch`: `ARCH ch07@worktree: 454 files, 5380 imports, 102 violation(s), 1 cycle(s) at depth 4 (largest 6 nodes, 11 cycle edges)`. As the plan expects.
- **G8** `patch_noop.py .`: `415 module-attribute patches; 1 where the module neither defines nor uses the name: tests/test_f8_platform_refs.py:245`. As the plan expects.
- **G4** `scripts/corpus_identity.py --check`: `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`.
- **G7** `ruff check .` and `ruff format --check .`: clean (1709 files). `codehealth diff --base 851cac31 --head HEAD`: `DIFF PASS ... 0 touched files, debt 0.00 -> 0.00, 0 failure(s)`.
- **G5 base counts**: `benchmarks.perf.run --mode count --pilot --fixture F1 F4 F5D --kinds cold replay --core 3 --out ~/.cache/line07/ch07/pilot1`, kept as `~/.cache/line07/ch07/base-counts` with `COMMIT` = 851cac31 (summary `sampled=3/3 noisy=0 partition=OK identity=OK`). A second pilot at the same commit (`~/.cache/line07/ch07/pilot2`): `counts/` files compare PASS (3 files, masks cover the run-to-run noise), but **`counts_equal.py` base against pilot2 prints `FAIL samples.jsonl/0/exclusive_s/admit`**. `samples.jsonl` carries timing and load fields that differ run to run: `exclusive_s/*`, `other_s`, `total_s`, `load_before`, `load_after`, `peak_rss_mb` (the only differing fields; every count, hash and counter field is equal). The split plan's rule (samples.jsonl field by field except `--moved`) cannot pass a run-to-run comparison as written. OPEN, not fixed: needs a ruling on which sample fields are masked (default proposed: mask `exclusive_s`, `other_s`, `total_s`, `load_before`, `load_after`, `peak_rss_mb`).
- **G3 CH07 suite** (the section 6 command, two deviations forced by the tooling, both recorded): (1) `tests/test_t07_w2d_noncanonical.py` cannot run under `-n 8` (xdist "Different tests were collected": a parameter id holds an object address, `_RepeatedKeys object at 0x...`; all 7 workers error at collection), so it runs alone: `95 passed in 28.48s`; (2) the rest with `-n 8 -v --timeout=900`, run alone on the machine (`ch07-g3w`, 1:53:27): **5 failed, 4632 passed, 37 skipped, 15 xfailed, 205 errors**. Failed: `tests/f5/test_stab1_coverage.py::test_stab1_a0_reference_check`, `tests/f5/test_fl1_early_union.py::test_fl1_a0_reference_check`, `tests/f6/test_coverage_cases.py::test_check_on_the_builtin_registry`, `tests/test_t07_conformance.py::test_the_budget_of_the_scenario_runs`, `tests/test_t07_r6_routes.py::test_g_r7_6_the_perturbed_refusals_are_rf6s`. Errors: 203 in `tests/test_t07_v17_reference.py` (g16b 47+1, g16d 55, g16e 11, fx10 11, f6 budget 1 and the rest; setup errors) and 2 in `tests/w3/test_w3s1_beta_point.py` (`test_a7_the_rows_against_differences[7]`, `test_a8_the_mutations[7]`; "Failed: Timeout"). Full id list: `~/.cache/line07/ch07/g3w-fail.txt`. The set is load-dependent in part (wall-budget and 900 s timeouts) and was measured once; it is the standing set only until a second quiet run says otherwise.
- **G3 hangs when a second suite runs concurrently.** Two earlier G3 attempts ran beside the full-suite run and both stalled at 97 to 98 % with every worker idle and no timeout firing (killed after 2.6 h and 2 h). In the second (`-v`), the collected-but-unfinished ids were exactly the 54 of `tests/test_t07_v17_reference.py` (test_a19, test_f6, test_g16b_reference_run[V17-T01-mcp-http .. T11-python]); failures that run: `tests/f6/test_coverage_cases.py::test_check_on_the_builtin_registry`, `tests/test_t07_conformance.py::test_the_budget_of_the_scenario_runs`, `tests/w3/test_row5_hr.py::test_r5_a16_converged_within_the_budget[0.01]` and `::test_d4_1_verified_in_one_attempt[0.01]`. Alone, the same selection finished (above). Rule for later WOs: never run two suites at once; the gate script already says t07_v17_reference fails under two concurrent suites.
- **Full suite** (`S19_GATE_FULL=1` form: `scripts/test_impact.py run --base 851cac31 --full --workers 8 -- --timeout=900 --durations=25 -rsfE`, run at 566e9ec3 CONCURRENTLY with the hung G3 attempts, so NOT a clean baseline): `28 failed, 24879 passed, 116 skipped, 18 xfailed, 203 error, pytest calls 2, wall 15223s`. Failing ids: `~/.cache/line07/ch07/full-fail.txt` (231 lines: 203 in test_t07_v17_reference, `tests/w3/test_row5_hr.py` x4, `tests/test_s09_references.py` x4, `tests/f5/test_boundary_diagnostics.py` x4, `tests/f6/test_coverage_ci.py` x3, `tests/test_m02_kill_chain.py` x2, and one each in x11_fit, t07_r6_routes, t07_conformance, s03_references, s03_ours, msg_explain, m04_prewarm, m04_iterations, m03_reference, m02_pymrm_child, f6/test_coverage_cases). Many are generator `--check` and timing tests that fail under load. A clean full-suite standing set was not measured (4 h alone); the G2 full-gate WOs (PC, VC, VR) must run it alone and compare against this list only for ids outside the load-dependent ones.

## WO-0 judgment and rulings (orchestrator, 2026-12-20 00:45Z)

- **WO-0 judged: partly met.** Met: script and self-test (three lines), F0 PASS M1..M9, arch 102/1/11, patch_noop 1 flag
  at `tests/test_f8_platform_refs.py:245`, lint clean, DIFF PASS. Missed: the second-pilot comparison (FAIL
  `samples.jsonl/0/exclusive_s/admit`), a clean full-suite set, a G3 that runs as written. Misses recorded, remedies below.
- **DECISION CH07-WO0-MASK:** samples.jsonl run-to-run fields -> masked in `counts_equal.py` (`_NOISE`: `exclusive_s`,
  `other_s`, `total_s`, `load_before`, `load_after`, `peak_rss_mb`, plus `git_sha`, which differs between any base and
  head by construction). Every count and digest field stays compared. Alternative: pass them by `--moved` each time
  (error-prone). Reversible by: removing `_NOISE`. Evidence after the fix: pilot1 vs pilot2 `PASS counts files=3
  samples=4`; base-counts vs pilot2 PASS; planted `boundary_calls/admit` +1 -> `FAIL samples.jsonl/0/boundary_calls/admit`.
- **DECISION CH07-WO0-G3SPLIT:** G3 -> G3a = the section 6 command without `tests/test_t07_v17_reference.py` and
  `tests/test_t07_w2d_noncanonical.py` (`-n 8 --timeout=900`); G3b = those two files with `-p no:xdist --timeout=3600`.
  Reason: w2d cannot collect under xdist (object address in a parameter id); v17_reference's 203 errors are module
  fixture timeouts at 900 s under `-n 8` load, and it was the file left unfinished when G3 hung. Alternative: keep
  203 load-dependent errors as a "standing set" (a comparison on noise). Reversible by: restoring the one command.
- **DECISION CH07-WO0-QUIET:** the missing baselines (G3a and G3b alone, then the full suite alone) run now, at the
  WO-0 head in the detached worktree `.claude/worktrees/ch07-base`, chained, nothing else testing on the machine
  except the engineers' targeted tests. Logs `~/.cache/line07/ch07-q-{g3a,g3b,full}.log`; done marker
  `~/.cache/line07/ch07/quiet-done`. A WO runs its G3 only after the marker exists. G2 (PC, VC, VR) compares against
  the quiet full-suite set.
