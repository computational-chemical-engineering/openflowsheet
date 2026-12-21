# PERF-VCM-a review (P1-2's exact store per provider)

Design lane, `reviewer`, 2026-12-19. Under review: `wp/PERF-VCM` b66f2a78..952a563e (7 commits, 12 files).
Brief: `docs/briefs/LINE07-PERF-VCM-review.md`. Status set: none (`reviewed` is not set here).

## Verdict

**Sound. No must-fix.** One should-fix in the Part 3 test, one item that needs a decision (memory), three notes.
The store-per-provider change keeps I1, I2, I5, I6 and I8, changes no trial, and the re-pin is the registered I4 move.

## Rulings on the five questions

1. **Store lifetime and sharing: sound.** A provider is composed per `_Material.fresh()`
   (`application/v2_compiled_run.py:333-348`), the solver's once per run (`:2109`, `:2113`). The verifier's
   models come from `fresh_material=material.fresh` (`:2180`), and `fresh_compile` (`:2137`) takes that fresh tuple,
   so every verifier provider and store is new. The only sharers are `MaterialModel.detached()` siblings
   (`v2_compiled_run.py:1507` start seeds, `units_v2/reactivation.py:229`). Both are solver-side, and `verify/` does
   not import reactivation. The verifier reaches the solver's store only through `solver_model`
   (`verify/v2_certificate.py:416`, `:497`), which is I2's carve-out. D3's `phase_outputs` stays direct (`:509`), so
   the solver-face/fresh-face comparison still recomputes both sides. No module cache holds a provider: the `@cache`
   sites in `application/` hold schemas, tools and SHAs only. Jobs are serialized by `COMPUTE_LOCK`
   (`application/jobs/executor.py:88`). The face is one `CubicPR` whose constructor arrays are read-only
   (`methods/cubic_pr.py:245-260`), and nothing reassigns `NativeProvider.face`. A different method, lock or substream
   is a different `compose_native` call. Nothing is shared across runs, threads or HTTP requests.
2. **I1, I5, I6: sound.** `ExactEvaluate` changes only where its dict comes from. The key is still
   `(phase, shapes, bytes)` after `asarray(float)`. A raising `evaluate` stores nothing: the store is written after
   the call returns (`phase/reuse.py:88-97`). `PhaseModelValues` and `Field` are frozen dataclasses
   (`methods/phase_model.py:72`, `:87`), carry no aliased input array, and `freeze` covers their arrays.
   `CubicPR.evaluate` reads no ContextVar or environment variable, and no `errstate(raise)` or `seterr` exists in
   `src/`, so no ambient state the key omits can change a value across flashes.
3. **Trial set and order: unchanged.**
   - No branch tests a cached value's identity. The only non-`None` identity test on these paths is
     `material/model.py:983`, which compares a callable.
   - No evaluation budget or wall-clock test exists in `phase/`, `material/`, `methods/` or `orchestrator/`.
   - No `isinstance` test on the face exists on the wrapped read paths.
   - The distinct keys are 9 573 both before and after.
4. **PERF-VCM-PIN-1 is inside I4, not a STOP.** Editing compiler modules moves `compiler_sha256`, and with it
   `model_version`, by construction. W3-WO2a (412f7b99) and PrISMa (ccd8ef21) re-pinned the same chain.
   - F1's certificate differs only at `/model_version` (leaf diff in the log).
   - F5D's move is `model_version` alone by transitivity. With reuse off, `provider_face` returns the bare face, so
     head-off runs the same code path as base-off. `tests/test_perf2_ab.py` (`_equal`) asserts that F5's on and off
     certificate documents are equal at the head.
   - F0 passes.
   The engineer brief's acceptance ("every pinned digest unchanged") was stricter than I4. Record the item as met
   under I4.
5. **Part 3 test: it asserts what it claims.** It checks the job status (`completed`, `v2_compiled`),
   `EVALUATION_ERROR`, `FAILED`, one job, and that the bundle exists. It does not pin the cause (see S1).

## Findings, most severe first

- **S1, should-fix.** `tests/w3/test_w3_start_typed.py:88-91`: the job-route test accepts any `EVALUATION_ERROR`.
  - Failure scenario: a regression that fails earlier, or at another point, with the same outcome still passes.
  - Fix: read the bundle as `test_f8_fr1.py:297` does, and assert either the start's state
    (`S2@mixed~n[Cl2] == HALF_CL2`, `R-100~xi[r] == 0.0`) or the outcome message against `MESSAGE`.
- **D1, needs a decision: the store has no bound within a run.**
  - Measured at the head on `benchmarks/w3/revision.json` (one `run_v2_compiled`, thread pins 1): the solver
    provider's store held **5 394 entries, 28.4 MB of values and 2.4 MB of keys (5.7 kB per entry)**. Peak RSS of
    the process was 163 MB.
  - Growth is about 15 MB for each new C_active > 1 edge bracket, which comes from every Newton line search at a new
    z. A many-iteration or multi-edge case grows linearly until the run ends.
  - The memory is freed with the run, because the result object holds it only until the bundle is written.
  - Recommendation: accept the per-run lifetime now and log the number. Add a cap, or a clear at the end of
    `solve`, only if a registered case exceeds a set size, for example 500 MB.
  - Correction to the log: PERF-VCM-2 says "6 693 distinct keys over the solver's provider", but 6 693 is the run's
    new keys including certify's verifier keys (about 1 300). The solver store holds 5 394.
- **N1, note.** PERF-VCM-3 says the wrapped reads are "the same functions as inside the flash". That is not quite
  true. `phase/indicators.py:249 track` and its helpers `_scalar` and `_closed_k` run only from
  `material/model.py:1288` (the screen), so they now receive frozen arrays for the first time. I found no in-place
  write in `indicators.py`. A future write would raise `ValueError`, which `_native_test`'s `except FlashError`
  does not catch, so it fails loudly, as I6 intends. No action needed.
- **N2, note.** The premise comment at `methods/cubic_pr.py:240-242` still says reuse holds "within one call". Fold the
  correction into the next commit that edits a compiler module anyway, because a comment-only edit would move
  `compiler_sha256` again.
- **N3, note.** `thread_safety="thread_safe"` (`methods/native.py:371`) stays true in practice. Providers are per run
  and jobs are serialized. A race between two threads would compute a key twice and store equal bits.

## Not examined

- `scripts/perf_vcm/count_evaluate.py`, beyond its role as the audit's instrument.
- The FINDING's per-site table.
- F5D's certificate leaf by leaf: the transitivity argument in ruling 4 stands in for it.
- I did not re-run F0, the test battery or the wall-clock numbers.
