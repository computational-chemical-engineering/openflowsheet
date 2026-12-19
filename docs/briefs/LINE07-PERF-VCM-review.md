# Reviewer brief: PERF-VCM-a (the P1-2 exact store per provider)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Report at most 25 lines.
Context cap about 100k: one focused diff (12 files, about 630 lines added, most of it a script and tests).

## Under review

`git -C /home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf-vcm diff b66f2a78 952a563e` (wp/PERF-VCM, not
pushed; read-only for you). Log: `docs/PERF-VCM_DECISIONS.md` there (FINDING PERF-VCM-1, DECISIONs PERF-VCM-2, -3, -4,
-CH-1, -PIN-1). Authority: card `ofs-line07-perf-vcm-1` option A: "an evaluation-count audit of the phase trials
(reuse, never drop, trials; F0 and all digests bit-identical)". Invariants I1-I8: `docs/derivations/PERF-plan.md` §5
(lines ~80-110). Brief the engineer worked from: `docs/briefs/LINE07-PERF-VCM-a.md`.

## Facts established (engineer's measurements; the orchestrator re-ran F0 at the head)

- `CubicPR.evaluate` on `scripts/w3/q7_probe.py`: 16 986 -> 9 847; distinct exact keys 9 573 before and after.
  Wall median of 3 (pins 1): 24.5 -> 16.1 s.
- F0 PASS (M1-M9), `coverage_matrix --check` clean, no re-pin. Re-pins: `compiler_sha256` ea1fbb08 -> 31cdf471 and
  with it `model_version`, so the PERF fresh-sample certificate digests F1 and F5D move (I4, PERF-VCM-PIN-1; the
  engineer showed F1's certificate differs only at `/model_version`); F5 drum `PR_DISTINCT` 415 -> 333 (I7).
- Battery: w3+f6 and phase/perf suites 0 failed after those re-pins; surface 2559 passed.

## Rule on (sound / must-fix / should-fix, file:line)

1. Store lifetime and sharing (PERF-VCM-2, -3): is every reader of one store guaranteed the same `CubicPR` face, the
   same parameter set and composition? Can a solver store ever be reached from the verifier (I2: certificate
   independence)? Are `NativeProvider` objects cached or shared across runs, jobs, threads or HTTP requests (module
   caches, `lru_cache`, a registry)? If so: unbounded memory, cross-run work-count drift, and thread safety.
2. I1/I5/I6: exact bytes only, nothing stored on a raise, values frozen; any path where a mutable array escapes the
   store or a key omits something the value depends on (phase, shapes, lock, substream).
3. Trial set and order unchanged: does any edit change which trials run, their order, or a branch taken on a cached
   value's identity (`is`) rather than its value?
4. PERF-VCM-PIN-1: is a `model_version` move from editing compiler modules the registered I4 move (precedent: W3-WO2a
   412f7b99, PrISMa ccd8ef21), or did a served digest move? The brief's acceptance said "every pinned digest
   unchanged"; rule whether the re-pin is inside I4 or a STOP.
5. Part 3 test (`tests/w3/test_w3_start_typed.py`): does it assert the job-route outcome it claims
   (EVALUATION_ERROR, FAILED, bundle written)?

## Deliverable

Write `docs/reviews/PERF-VCM-review.md` on **main** (`/home/eajfpeters/Code/OpenFlowsheet`), commit that one path,
message `docs: PERF-VCM review`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Never set `reviewed`. Targeted test runs
allowed in the worktree (thread pins `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`,
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`); no commits there.
