# PERF-R: reviewer pass on wp/PERF's P1 code (design lane, `reviewer`)

Reviewed: `wp/PERF` at da91c0f7 against b0ededd3 (the 11 `src/` files, `benchmarks/perf/run.py` and
`reconstruct.py` by section, the PERF test files). Design: `docs/derivations/PERF-plan.md` §2 I1-I8, §5 P1-1..P1-6;
rulings PERF-2b/2d/2e/2f/4/5a/5 RES. Run here (one thread): `tests/test_perf3_*`, `test_perf4_*`, `test_perf5_*`,
`tests/f5/test_exact_reuse.py -k 'not q9 and not poison'`: 39 passed. Two probes, scratch only: the signed-zero pair
(finding 1) and a micro-timing of the wrapped providers (finding 2). Not examined: `regenerate.py`, `capture.py`,
`fixtures.py`, the protocol's digest rules beyond `identity_across`, the evidence pack itself, and the F5 446 s runs
(not rerun; the engineers' counts are taken as measured).

**Verdict: must-fix: 1, should-fix: 4.** Nothing else blocks the merge. The P1-1, P1-2, P1-3 and P1-4 stores satisfy
I1-I8 (finding 9).

## Findings

1. **must-fix: the P1-6 key does not see the sign of zero (I1).** `thermo/cache.py:121-140` hashes the state through
   `canonical.state_sha256` -> `encode_doubles` (`canonical.py:100-114`, `+ 0.0` folds -0.0 into +0.0, per ADR 0001
   D1.5). I1 says "+0.0 and -0.0 differ". Reproduced: one `_CachedComposition` over `composed.pr-c1-v1`,
   `FlashRequest` n=(0.0,1,1,1,1) and then n=(-0.0,1,1,1,1) at 330 K, 101325 Pa. The second call is a hit and returns
   `vapor.n[0] = +0.0`, while the uncached provider returns -0.0. On `composed.wilson-ig-v2`, `liquid` differs the same
   way. `iapws95-v1` showed no difference. `test_perf5_property_cache.py:318` covers one ulp but not the signed zero
   (P1-2's test does). Minimal fix: `_CachedComposition.evaluate_phase`/`flash` (`v2_compiled_run.py:233-243`) forward
   the call uncached when any of n, T, P or an attribute value is a negative zero (`v == 0.0 and math.copysign(1.0, v)
   < 0.0`), with a test on the pair above. This leaves the blueprint key, and with it F0 M6, untouched. The other way
   out is for the design lane to amend I1 for P1-6. I would not take it.
2. **should-fix, needs a decision: P1-6 makes Wilson and PR-C1 slower.** Micro-timing in this review (one thread,
   load 2.1, min of 3 x 300 calls, per call: uncached / cached hit / cached miss): `wilson-ig-v2` evaluate_phase
   26 / 75 / 115 us, flash 33 / 70 / 120 us; `pr-c1-v1` evaluate_phase 100 / 76 / 195 us; `iapws95-v1` evaluate_phase
   623 / 71 / 725 us. The key costs about 70 us per call, hit or miss, because `_identity` is re-canonicalised on every
   request (`cache.py:228-268`). Wilson is therefore slower at any hit rate, PR-C1 breaks even at about 80 % hits and
   IAPWS at about 15 %. PERF-5 measured its net saving on FB-04 (IAPWS) only, and PERF-5a's probe tested purity, not
   profitability. My choice: keep only `composed.iapws95-v1` in `_CACHED_METHODS` (`v2_compiled_run.py:204`) for this
   merge. No digest moves, and the case reproduced in finding 1 goes with it. Readmit the other two when a P2 item makes
   the key cheap. The user's speed rule applies (LINE07_RULES, 2026-12-13).
3. **should-fix: `EXACT_REUSE` does not reach P1-6.** `phase/reuse.py:34,40` says `exact_reuse_disabled()` turns
   "every store off", but `_Material.fresh` (`v2_compiled_run.py:261`) wraps whatever the switch says. As a result
   `tests/test_perf2_ab.py:153`'s F1 A/B (F1 is IAPWS, so wrapped) compares cached against cached, and the
   `--exact-reuse-off` battery never runs P1-6 off. Fix: add `and EXACT_REUSE.get()` to the wrap condition. It is read
   once per composition, so a store is built or skipped as a whole, and the existing F1 A/B then covers P1-6 for free.
   Reword the docstring to name the stores it covers (P1-3 and P1-4 are not under it, which is right).
4. **should-fix (PERF-5-3; before the merge, not blocking).** 6687568c is behaviour-preserving and stands until the
   callers are fixed. Codex's order is right: `scripts/coverage_matrix.py:400` passes a real `EvaluationContext`, then
   the two `context is None` branches and both `type: ignore[arg-type]` go (`v2_compiled_run.py:233-243`) in the same
   commit. That restores the frozen protocol's signature on a `ComposedProvider` subclass. On the cached path the
   script's outputs pin the same thing: `measure` builds a fresh material per (method, bases state) and makes one
   flash, so every call is a miss and the delegate gets the same request with a context instead of `None`. The rows pin
   the phase set or `status: message`, and those cannot move, because a delegate that read the context would have
   raised on `None`. Acceptance: `scripts/coverage_matrix.py --check`, `tests/f6/test_coverage_cases.py::
   test_check_on_the_builtin_registry`, `test_coverage_ci.py::test_coverage_matrix_check_on_the_builtin_registry`.
   `wheel_data_check.py:247` and `v03_rc.py:504` make the same protocol breach on unwrapped providers. They are optional
   in the same commit.
5. **should-fix (3b; may follow the merge).** Reject array leaves explicitly rather than detaching them on every thaw.
   In `_frozen` (`cache.py:336`), a leaf that is not a Python float means "do not store", so the provider's result is
   returned uncached, as for a refusal. The copy branch of `_frozen_leaf` (`cache.py:321-328`) then goes. That is less
   code than detaching values, inner derivatives and `k_values` on each return, and it matches the
   `Mapping[str, float]` contract. Mutation test: a provider returning `{'x': np.array([1.])}` is called on every
   request, and a caller's write to its array never reaches a later answer. It does not block the merge, because none
   of the three providers returns arrays. Parity: P1-1/P1-2's `freeze` has the same `setflags(write=True)` hole. That
   meets I6 as written (writeable=False at insertion), and I accept it.
6. **note: OQ-3 (P1-5) confirmed.** M1's `_native` is born empty with M1, holds only M1's own flashes and is keyed on
   M1's own `_Point` objects. Under I8, recomputing `discover` at the bits `open` just used gives the same bytes, so the
   repeat adds no independent evidence. Independence comes from M1 being separate from M0, and the poison test's
   born-empty assertion pins that (`tests/f5/test_exact_reuse.py:295`). M2 keeps its own computation (hits 0).
7. **note: `_CachedComposition` skips `ComposedProvider.__init__`** (`v2_compiled_run.py:209-228`). This is ruled
   placement (b), and it holds today. But a method added to `ComposedProvider` later that reads `_delegate` or
   `_adapter` is inherited and raises `AttributeError` only on the three wrapped methods. A one-line test would turn
   that into a test failure: every public callable of `ComposedProvider` is overridden by `_CachedComposition`.
8. **note: what the verification would miss (item 4).**
   (a) No identity fixture runs a wrapped PR-C1 or Wilson composition (F1 is IAPWS; F2 and F3 are unwrapped). The judge
   and the reconstruction are blind to P1-6 on those two, and finding 1 passes every gate. Their coverage is the pinned
   battery (`tests/f5/test_delegated_verifier.py`, `tests/test_f8_v2_route.py`) plus unit tests.
   (b) `identity_across` (`run.py:1775-1790`): a sample that becomes `child_error` or skipped in the head run only
   raises `absent_samples`. When the baseline file holds that key, `missing` stays empty and the exit code passes a
   head-run crash. The judge also FAILs on the baseline itself (`pins=F5D:cold`), so its exit code gates nothing: PERF-5
   held because the orchestrator compared the whole line against count-run3's. Suggest counting absence per input file,
   or a baseline mode that requires equal lines.
   (c) `--exact-reuse-off` (`tests/conftest.py:282-284`) sets the ContextVar in the main thread. A test whose solve runs
   in a spawned job process (`application/jobs/executor.py`) runs with reuse on, so the A/B is vacuous for that test.
   Log it.
   (d) The poison test's check-(2) failure would happen even with a shared `_native` dict, because the verifier's
   `_Point` objects miss on identity. The born-empty assertion is the real I2 pin. Adequate.
   (e) `test_perf2_ab` compares bundle files in canonical JSON, which spells +0 and -0 alike. `run.py`'s `x_sha256`,
   `certificate_sha256` and `checks_sha256` are sign-exact, so the judge is the stricter of the two. The reconstruction
   (reverse two leaves, recompute with production functions, require P0's bytes; controls 6/6) is sound as designed.
9. **note: I1-I8 hold on the other stores.**
   P1-1 (`model.py:616-633`): the key is point identity plus `_bits` (struct `<d`: sign and NaN payload exact).
   `native_flash` reads only the point, the inputs and `point_id`. Exceptions escape before anything is stored. Stored
   values are frozen dataclasses of tuples.
   P1-2 (`reuse.py:66-85`): the key is exact, and `_dot` sums in sequence, so layout cannot change bits. The outputs
   alias neither the inputs nor the constructor arrays (checked here with `np.shares_memory`), and the wrong-phase
   `ValueError` is not stored.
   P1-3 (`v2_certificate.py:728-902`): it is a pure function of `self.at` and `self.e`. First match wins as before, and
   the errors are unchanged.
   P1-4 (`records/stack.py:55-57`): one store per process. A registration never reaches it, and a failing loader is
   retried (both tested).
   P1-6, finding 1 apart: the key covers every request field. No provider reads `context.workspace` or
   `model_version`. `ok_only` and `isolate` behave as documented, and each fresh composition has its own cache.
   I2 holds by instance. `detached()` shares providers (`model.py:453-458`), but its one caller is the solver's
   reactivation (`units_v2/reactivation.py:229`), on the solver side.
10. **note: architecture.** `thermo/cache.py` and `v2_compiled_run.py` lie outside `COMPILER_MODULES`, so
    `_CACHED_METHODS` is not covered by `compiler_sha256`. That is acceptable under the no-op proof, but record it in
    `PERF_DECISIONS.md`. `ExactPropertyCache` is unsynchronised while `describe()` forwards the composed provider's
    `thread_safety`. That is harmless with one run per composition, but it matters for free-threaded builds. No
    module-level state beyond `INSTALLATION_LEGACY` (allowlisted) and the `EXACT_REUSE` ContextVar. No public type
    changed.
