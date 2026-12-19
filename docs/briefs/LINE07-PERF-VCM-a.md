# Work order PERF-VCM-a: evaluation-count audit of the phase trials on Seider VCM (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
the identity rule, the code-health rule and the pre-push lint rule apply). Report 200-300 words. Context cap about 150k.
Authority: card `ofs-line07-perf-vcm-1` option A (VERIFIED 12-19, `docs/LINE07_DECISIONS.md` ~5120): "an
evaluation-count audit of the phase trials (reuse, never drop, trials; F0 and all digests bit-identical), Opus, one
reviewer pass; compiled PR stays parked to 0.8 planning."

## Setup (the orchestrator fills the head when W3 has merged)

Branch `wp/PERF-VCM` from `main` at **b66f2a78** (W3 merged 2ce21054, re-pin 356b9ae5), worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf-vcm`. Commit named paths only; log DECISIONs and
FINDINGs in a new file `docs/PERF-VCM_DECISIONS.md` (append-only). Do not push. Run tests with thread pins
(`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`), `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.`; long runs through `.claude/skills/line07/run.sh`, logs to files, quote summary lines only.

## Facts established (FINDING LINE07-PERF-VCM-1, `docs/LINE07_DECISIONS.md` ~5114; W3 review 2 Notes)

- cProfile of `scripts/w3/q7_probe.py` at wp/W3 66f72470 (thread pins 1, shared host, profiled wall inflated):
  run_v2_compiled 32.4 s (unprofiled 24.4 s): solve 18.3 s, certify 4.6 s, compile 0.08 s; Newton 2 iterations.
- `methods/cubic_pr.py:301 evaluate`: 16986 calls, 41.1 of 50.8 s cumulative, about 2.4 ms per call (pure-Python
  dual arithmetic: `__mul__` 849k calls, `_dot` 510k).
- Callers, all through `phase/reuse.py:75` (the P1-2 exact-reuse proxy, so these are store **misses**):
  `phase/trials.py:264 evaluate_point` 13166 (29.9 s), `multiphase.py:291 _at` 5478, `trials.py:307 _held_points` 1600.
  About 3/4 of the PR time is phase-trial points, not the Newton system.
- The P1-2 store (`phase/reuse.py` docstring) lives for one flash call: keys are exact float64 bit patterns
  (I1, never quantized), values frozen (I6), exceptions never stored (I5). Invariants I1-I8: PERF-plan §5
  (`docs/derivations/PERF-plan.md`, read by section).
- W3 review 2 (`docs/reviews/W3-review-2.md` Notes): the solver opens a C_active > 1 edge by a **43-flash bracket**
  in 5.7 to 6.6 s; the verifier's completion takes 0.019 s; the two edges are most of VCM's ~14 s solve.
- One known repeat (DECISION LINE07-W3-PERF2-1): `_born` (`phase/multiphase.py`, W3-D2-1, 83cc2c19, W3 rulings
  §13.1) evaluates the PR face once at (T, P, W) per staged witness. On the F5 drum's off path that is 4 calls per
  flash (`tests/test_perf2_ab.py` PR_CALLS 640 -> 644, re-pinned 356b9ae5 on main), all exact-reuse hits on the on
  path (PR_DISTINCT 415 unchanged). Include it in Part 1; if Part 2 has `_born` reuse the witness's existing
  evaluation, PR_CALLS returns to 640 and the pin moves back in the same commit.

## Task

**Part 1, audit (no `src/` change).** On `scripts/w3/q7_probe.py` (Seider VCM, the W3 public case) count, per caller
site and per flash call: `CubicPR.evaluate` calls, distinct exact keys within one flash, and distinct exact keys over
the whole run (the same key seen again in a later flash is a cross-flash repeat the current store cannot hit). Break
the trial points down by stream/unit and by solver phase (Newton iterations, the C_active > 1 edge bracket, certify).
Answer in a FINDING: why ~13k trial evaluations for 16 streams and 2 Newton iterations, and which share is exact
repeats (reusable) versus genuinely new points. Commit the instrumentation as a script under `scripts/perf_vcm/`
(not in `src/`).

**Part 2, reuse (only what Part 1 shows to be exact repeats).** Remove repeated evaluations by exact reuse only:
the same key returns the identical stored value. **Never drop, skip, coarsen or reorder a trial**, never change a
trial's point set, never key on anything but exact bit patterns. A wider store lifetime (across flashes inside one
solve, for example) is allowed only if it keeps I1-I8; state in a DECISION why each invariant still holds
(in particular that no stored value can be read under a different material model, parameter set or EOS face).
If the only lever left changes which trials run or their order, STOP that part and report the numbers: that is a
design-lane question.

**Part 3, RV3 S1 (ride-along, W3 review 2 addendum).** One public-route assertion in the pattern of
`tests/test_f8_fr1.py::test_f4_b_a_turbine_point_that_never_opens_writes_its_bundle` (line 291): a start failure
(`_STARTS`, `reactor_start:S3` route) through the job route completes EVALUATION_ERROR, FAILED, with a bundle written.
Plus one appended line in `docs/W3_DECISIONS.md` stating the before on the job route was job `unsupported`
(`_refused_typed`'s `DomainError` branch, `application/revision_run.py` ~1084 at a6155610). No grading change.

## Acceptance (the orchestrator judges on this alone)

1. Part 1 FINDING with the counts table committed; the script reproduces it.
2. Part 2: `CubicPR.evaluate` call count on the VCM probe before and after (quote both); the solve's results
   bit-identical: F0 `scripts/corpus_identity.py --check` PASS, `scripts/coverage_matrix.py --check` clean with no
   re-pin, every pinned digest unchanged (no `without_<pkg>` registration may be needed; if one is, STOP: something
   moved). The P1 A/B tests (`exact_reuse_disabled()`) pass and, if the store lifetime changed, one new A/B test
   shows identical results with the wider store on and off on VCM.
3. Unprofiled wall of the probe before and after, three runs each, thread pins 1 (quote median; a speed number is
   reported, not judged against a budget).
4. Part 3's test passes.
5. Touched tests plus `tests/w3`, `tests/f6`, the phase tests and the surface suites (`tests/test_t07_*.py`,
   `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`): 0 failed; quote summary lines.
6. Whole-tree `ruff check .` and `ruff format --check .` clean; `mypy` on touched files clean;
   `.venv-codehealth/bin/codehealth diff --base main --head HEAD`: no file rises, or each rise logged with its cause.
