# LINE07-PERF-R: the reviewer pass on wp/PERF's P1 code (reviewer)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 200k context: read by `sed -n` range and `grep -n`; never read a log, a sample file, a bundle or
`docs/PERF_DECISIONS.md` whole (go by its headings, `grep -n '^## \|^### '`). Report 300-400 words, then the numbered
findings file.

## What is reviewed

Branch `wp/PERF`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, head da91c0f7, base
`git merge-base main HEAD` (b0ededd3). 56 commits; `src/` diff 11 files, +325 -40: `phase/reuse.py` (new),
`material/model.py`, `phase/flash.py`, `methods/cubic_pr.py`, `compile/structure_v2.py` (PERF-2: P1-1, P1-2, P1-5),
`verify/v2_certificate.py` (PERF-3: P1-3), `records/stack.py`, `application/jobs/runner.py`, `run/replay_v2.py`
(PERF-4: P1-4), `thermo/cache.py`, `application/v2_compiled_run.py` (PERF-5: P1-6). Plus the benchmark harness and
the identity judge (`benchmarks/perf/run.py`, `reconstruct.py`, `regenerate.py`, `protocol.json`) and their tests.

Design: `docs/derivations/PERF-plan.md` §2 invariants I1-I8 (:76-104), §5 P1-1..P1-6 (:245-366), §10 open questions.
Rulings (binding, on main): `docs/derivations/PERF-2b-RES-codex.md`, `PERF-2d-K0-CI2-codex.md` (PERF part),
`PERF-2e-RES-codex.md`, `PERF-2f-RES-codex.md`, `PERF-4-RES-codex.md`, `PERF-5a-RES-codex.md`. Build log
`docs/PERF_DECISIONS.md` on wp/PERF (sections PERF-1 to PERF-5); orchestrator judgments in `docs/LINE07_DECISIONS.md`
on main (`grep -n 'PERF-' docs/LINE07_DECISIONS.md`).

## Measured (engineers' and the orchestrator's numbers)

- PERF-2 (P1-1/2/5): F5 counts solver hits 4, M1 hits 1, M2 hits 0, PR calls per PH flash 5 628; `compiler_sha256`
  moved by construction (I4); strict cross-revision identity proved by reconstruction: PASS 22 certificates / 21
  bundles, 362 reversed leaves (249 derived, 64 model_version, 27 registry_row, 22 compiler_sha256), controls 6/6,
  without_PERF2 registry 498ce425 to 1b705c14. The raw strict FAIL (17 pairs) is kept by design.
- PERF-2d/2e/2f/2g: bound canonical digest (`certificate_canonical_sha256` = sha256 of `canonical_json` of
  `solve_route`'s final document, equal to the bundle file; beside the unchanged P0 `certificate_sha256`), presence
  rules by protocol digest, cross-run comparison (`canonical=`), the exemption transition pinned.
- PERF-3: S1 `mass_flow` calls 420..40 200 to 20..200 (exactly linear); identity differing=-.
- PERF-4: one `INSTALLATION_LEGACY` in `records/stack.py` (not `records/importers/legacy.py`, which is the hashed
  `legacy-yaml` module); in-process fills 3 to 1; the fresh-process replay sample still fills once (1 to 1).
- PERF-5: `_CachedComposition(ComposedProvider)` in `_Material.fresh` for `composed.iapws95-v1`, `pr-c1-v1`,
  `wilson-ig-v2`; ok-only option; I6 by a private read-only snapshot and fresh dicts on every return; FB-04 IAPWS calls
  260 to 129; F1/F2/F3 identity differing=-; no digest moved. Stop PERF-5-3: `scripts/coverage_matrix.py:399` calls
  `flash(request, None)`; fix 6687568c (None bypasses the cache, two `type: ignore[arg-type]`), accepted by the
  orchestrator pending you.

## Rule on each (numbered findings; each must-fix / should-fix / note, with `file:line`)

1. **I1-I8 on every reuse store** (`phase/reuse.py`, the store in `_flash`, the PR proxy, `_Verifier`'s lazy
   bookkeeping, `INSTALLATION_LEGACY`, `ExactPropertyCache` and `_CachedComposition`): exact keys (every input the
   result depends on, bit patterns, no quantization), no solver/verifier sharing (I2), exceptions and refusals never
   stored where the ruling says so (I5), immutability of stored values (I6), determinism. Name any input a key misses.
2. **OQ-3** (P1-5: reuse inside the verifier's own fresh model M1): confirm or reject, with the reason.
3. **PERF-5-3** (codex PERF-5-RES, `docs/derivations/PERF-5-RES-codex.md`): 6687568c accepted as a compatibility
   fix; codex prefers a real `EvaluationContext` in `coverage_matrix.measure`, then the bypass and the two ignores
   removed once every wrapped caller complies. Rule whether that is must-fix before the merge, and check what the
   script's outputs pin if it takes the cached path.
3b. **I6 array leaves** (codex, non-blocking, reproduced): `_thawed(_frozen(PropertyResult(values={'x':
   np.array([1.])})))` returns the snapshot's own array; `setflags(write=True)` then `x[0]=42` changes the next thaw.
   Outside the current float contract. Rule: reject array leaves explicitly, or detach them on every thaw (values,
   inner derivatives, `k_values`) with a mutation test; and whether before the merge.
4. **Does the verification verify?** The identity judge (strict, presence, bound, canonical), the reconstruction and
   its controls, the A/B and mutation tests: for each, a concrete change it would miss, if any.
5. **Architecture**: anything that should not merge (module-level state, a hidden coupling, a public type change),
   and any simplification worth doing before the merge.

## Deliverable

`docs/PERF-review.md` on wp/PERF (one commit, prefix `PERF-R:`, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`): the numbered
findings, a verdict line (`must-fix: N`, `should-fix: M`). Run whatever tests you need (they are free; read only
summary lines). Do not change code. Do not push. Do not set `reviewed` anywhere.
