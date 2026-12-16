# LINE07-PERF-5b: the reviewer's fix round on wp/PERF (PERF-R findings 1-5, 7, 8b, 8c) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 120k context: read by `sed -n` range and `grep -n`; never read a log, a sample file or a bundle whole.
Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Findings: `docs/PERF-review.md` on wp/PERF (4fd99318), read
findings 1-5, 7, 8 by their numbers. Rulings in force: codex PERF-5a-RES and PERF-5-RES (`docs/derivations/` on main).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 4fd99318, local). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, one commit per item, prefix `PERF-5b:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. DECISIONs in a new section `## PERF-5b` appended at the end
of `docs/PERF_DECISIONS.md`. Do not push. No timing-mode run. Long runs through `.claude/skills/line07/run.sh <name>
<cmd>` in the background. Scratch files only under
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/3f5e3a8f-1ec9-4f3c-a407-36446c8bad27/scratchpad/perf5b/`.
K0d2 works in `.claude/worktrees/k0`: do not touch it.

## Task

1. **Finding 1 (must-fix, I1): the sign of zero.** `thermo/cache.py:121-140` keys through `canonical.encode_doubles`
   (ADR 0001 D1.5 maps -0.0 to +0.0). Do not change the blueprint key or F0 M6. In `_CachedComposition`
   (`application/v2_compiled_run.py:233-243`) send every request carrying a negative zero anywhere in its numeric
   inputs (amounts, T, P, any float attribute the key encodes: enumerate them from `_property_key`/`_flash_key`)
   straight to the provider, uncached. Test: the reviewer's pair (n=(0.0,1,1,1,1) then (-0.0,1,1,1,1), 330 K) on a
   wrapped composition returns the uncached provider's bits on both calls, with the provider call count shown; plus a
   negative-zero T or P case.
2. **Finding 2 (DECISION PERF-5b-1, orchestrator's default): `_CACHED_METHODS` = `{"composed.iapws95-v1"}` only.**
   Reason: the reviewer's per-call timing (uncached / hit / miss, us): Wilson 26/75/115 (slower at any hit rate),
   PR-C1 100/76/195 (break-even about 80 % hits), IAPWS 623/71/725 (about 15 %); only IAPWS has a measured net saving
   (FB-04). Alternative: keep PR-C1 behind a measured hit rate. Reversible by: one line. Update the PERF-5 tests that
   wrap PR-C1 or Wilson so they test exclusion (not wrapped) and keep the mechanism tests on IAPWS or on a local
   wrapper.
3. **Finding 3: `exact_reuse_disabled()` reaches P1-6.** The wrap condition at `v2_compiled_run.py:261` also requires
   `EXACT_REUSE.get()`; a test that under `exact_reuse_disabled()` the composition is not wrapped. Then rerun
   `tests/test_perf2_ab.py` (now a real cached vs uncached A/B on F1).
4. **Finding 4 (codex PERF-5-RES): a real `EvaluationContext` in `scripts/coverage_matrix.py` `measure` (:399),** then
   remove the `context is None` branches and both `type: ignore[arg-type]` from 6687568c once no wrapped caller
   passes None (grep every caller of the wrapped provider's `flash`/`evaluate_phase` with a None context). The two f6
   coverage tests must pass with unchanged outputs (the reviewer: one flash per fresh material, always a miss; rows
   record phase sets or status messages only).
5. **Finding 5 (codex 3b): reject non-float leaves.** `_frozen` refuses to store a result whose values, derivatives
   (outer or inner) or `k_values` hold anything other than Python floats (an ndarray, a list): it is returned uncached.
   A test with an ndarray leaf (codex's case: `setflags(write=True)`, `x[0]=42`): the next call is a provider call,
   never a mutated hit.
6. **Finding 7:** a test that every public method of `ComposedProvider` is reachable on `_CachedComposition` (it skips
   `ComposedProvider.__init__`), so a method added later fails that test, not a wrapped run.
7. **Finding 8b: the identity judge's exit code.** In `benchmarks/perf/run.py` `identity_across` (:1775-1790): count
   absence per input file, so a sample present in the baseline file but `child_error`/skipped in the head file FAILs
   with a token naming the file and pair; add a baseline-relative mode (for example `--identity-baseline <file>`)
   whose exit code passes exactly when the head adds no failure token beyond the baseline's own line (so
   count-run3's `pins=F5D:cold` no longer forces a reading by eye). Tests: a head crash on a baseline-held pair fails;
   the PERF-5 head against count-run3 passes in the new mode. No protocol change unless needed (then an amendment
   entry with both digests).
8. **Finding 8c:** log in the DECISION section that `--exact-reuse-off` does not reach solves in spawned job processes
   (`tests/conftest.py:282-284`, `application/jobs/executor.py`), and list which A/B tests that affects.
9. **Proof.** F1 count-mode identity against count-run3 in the new baseline mode (pass); `tests/test_perf5_property_cache.py`,
   `tests/test_perf2_ab.py`, `tests/test_k02_cache.py`, `tests/f4/test_point_check.py`, the two f6 coverage tests,
   `tests/test_perf2_reconstruct.py`; the full `tests/f6` and the surface suites and F0 through run.sh;
   `scripts/registry_builtin.py --check`; ruff, format, mypy on touched files. FB-04 IAPWS calls per solve
   re-counted (PERF-5 had 129 cached).

## Rejected (do not reopen)

Changing ADR 0001's canonical encoding or the blueprint key; a toleranced or quantized key; caching any non-IAPWS
method in this round; relaxing the judge.

## Acceptance

The negative-zero pair returns uncached bits; only IAPWS wrapped; `exact_reuse_disabled()` reaches P1-6 and the A/B is
real; no `None` context and no ignores left; non-float leaves never stored; the `ComposedProvider` surface test; the
judge fails a head crash and has a baseline mode; 8c logged; tests, f6, surface, F0, registry, lint green; F1
identity passes in the new mode.

Stops (report, do not choose): any digest moves; the A/B on F1 differs (cached vs uncached); a test that passed at
4fd99318 fails; a wrapped caller that cannot supply a context.

## Report (200-300 words)

Commits per item; the negative-zero result; the judge's new token and mode; the A/B and identity results; the counts;
anything for codex.

## Addendum (codex PERF-R-RES A, 16:45Z, verbatim in `docs/derivations/PERF-R-RES-codex.md`; binding)

- Item 1: the signed-zero bypass applies **before lookup and before insertion**; test both call orders (-0.0 first
  then +0.0, and the reverse), bitwise, directly at the wrapper, even though only IAPWS stays wrapped.
- Item 3: verify reuse-off by the actual delegate call counts (uncached count equals the request count), not only by
  "not wrapped"; A/B claims exclude solves in spawned job processes (8c) unless verified.
- Item 7 (8b): compare head coverage against the **declared per-file expected sample ids, repeats included**; tolerate
  only an enumerated list of historical baseline deviations (named in code, each with its reason); a removed record or
  a `child_error` fails even when the baseline covers that pair. Keep the raw verdict line as it is.
