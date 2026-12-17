# LINE07-PERF-5: P1-6, the exact property cache on the three delegated compositions (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read by `sed -n` range and `grep -n`; never read a log, a sample file or a bundle whole.
Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Design: `docs/derivations/PERF-plan.md` §5 "P1-6" (:347-365) and
§2 (I1-I8); the probe `docs/PERF_DECISIONS.md` "## PERF-5a" (:641 on wp/PERF); **binding ruling** codex
PERF-5a-RES, verbatim in `docs/derivations/PERF-5a-RES-codex.md` (on main). Where the plan and the ruling differ, the
ruling holds (placement (b), not inside `compose`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 6a58951a, local). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-5:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in a new section `## PERF-5` appended at the end of `docs/PERF_DECISIONS.md` (one `Edit`). Do not push. No
timing-mode run (count and profile modes only; a scratch micro-timing like PERF-5a's is fine, outside evidence).
Long runs through `.claude/skills/line07/run.sh <name> <cmd>` in the background. K0d/K0e work in
`.claude/worktrees/k0`: do not touch it.

## Facts (PERF-5a, measured)

- Placement (b): `src/openflowsheet/application/v2_compiled_run.py:206` `_Material.fresh` builds each composition
  (`compose_method(...)` then `Composition(...)`, then `MaterialModel`). That file is in neither `COMPILER_MODULES`
  (`compile/structure_v2.py:84`) nor any registry row; `thermo/cache.py` is in neither either. So **no digest may
  move**: x, certificate, checks, structural, registry, `compiler_sha256`, method self-hashes.
- `methods/delegated_face.py:287` dispatches on `isinstance(method, ComposedProvider)`: the wrapped object must stay
  a `ComposedProvider` (a subclass or the same object with its delegate wrapped; your choice, logged).
  `coolprop_heos.py:35` dispatches on the raw provider inside `_ideal_gas` (anchors, `compose.py:207-210`).
- Bit-pure on repeats: IAPWS-95 (FB-04: 260 calls, 123 distinct), PR-C1 (989/300), Wilson-v2 (1179/403). The three
  method ids to wrap: `composed.iapws95-v1`, `composed.pr-c1-v1`, `composed.wilson-ig-v2`
  (`registry/builtin/methods.json:105, 197, 286`). **Not** `composed.coolprop-heos-v1` (OQ-6) and nothing native.
- F1 warm per instance: solver 98/40, verifier fresh 1 54/35, fresh 2 108/48. IAPWS 136.7 ms per solve uncached,
  79.4 ms cached (key building 16.6 ms of it).
- `thermo/cache.py` `ExactPropertyCache` (:146; `__init__` :154 with `capacity`; `evaluate_phase` :167, `flash`
  :183, `_lookup` :241, `_store` :260): it currently stores `ok` **and** the deterministic failures
  `out_of_domain`/`unsupported` (`_DETERMINISTIC_FAILURES`), and returns the stored object itself on a hit.
- **The alias (codex, reproduced synthetically):** mutating a miss result's nested `derivatives['x']['T']` changed
  what the next hit returned. No current consumer mutates, but the alias is real.

## Task (each a commit)

1. **Cache options (thermo/cache.py),** default behaviour unchanged for every existing caller
   (`tests/test_k02_cache.py` green unchanged): (a) an explicit option to store only `ok` results (refusals,
   `out_of_domain`, `unsupported`, `not_converged`, `error` and exceptions call through every time); (b) I6
   isolation: the cached object stays private; either a private frozen snapshot made at insertion (values,
   derivatives outer **and** inner maps, `k_values`, any array `writeable=False`) with ordinary fresh dicts
   materialized on every return, or a fresh deep copy of those containers on **every** successful return, miss and
   hit. Your choice, logged with the reason; floats copied by value (no rounding, no re-parse).
2. **The wrap in `_Material.fresh`,** only for the three method ids above, one independent cache per fresh
   composition (solver's and each verifier fresh composition separate; nothing module-level; I2). Preserve
   `ComposedProvider` dispatch; forward both descriptions (`describe()` and the composition's own description
   fields, as codex says "forward both descriptions": find which two the consumers read and forward both
   unchanged). Uses option (a) and (b).
3. **Tests** `tests/test_perf5_property_cache.py`: (i) mutation of the first return and of a later return
   (values, outer and inner derivatives, `k_values`): write rejected or the next hit bitwise pristine, with no
   provider call (count it); (ii) a repeated refusal and a repeated exception call the provider each time; (iii) a
   one-ulp change in an input misses; (iv) the solver's and a verifier's compositions hold distinct caches (no
   shared entries); (v) `isinstance(..., ComposedProvider)` holds and `describe()` equals the unwrapped one; (vi) a
   CoolProp-HEOS and a native composition are not wrapped; (vii) the byte-image check (supplementary); (viii) F1's
   IAPWS provider calls per instance equal its distinct count (40, 35, 48 or as re-measured, recorded).
4. **Proof (recorded in the DECISION section).**
   - Cached vs uncached artifact identity: count-mode runs of `benchmarks/perf/run.py` on F1 (all kinds), F2 and
     F3 at your head, `--out` a scratch dir, judged with `run.py --identity` against
     `evidence/PERF/3e5620f198fc/count-run3/samples.jsonl`: `differing=-`, and every other token equal to
     count-run3's own baseline line (`run.py --identity` on count-run3 alone; F5D not run gives its known tokens).
   - `tests/f4/test_point_check.py` (E-F4-8) green; `tests/test_k02_cache.py` green; `scripts/registry_builtin.py
     --check` clean; `compiler_sha256` unchanged (no `COMPILER_MODULES` file touched: state it).
   - I3 battery as PERF-2 ran it (find the command in `docs/PERF_DECISIONS.md` "PERF-2-3" and the surface/F0 runs of
     PERF-3/PERF-4): surface suites, F0, `test_k03_newton`, `tests/{f4,f5,f6,x08}` through run.sh.
   - Net cost re-measured with ok-only and I6 active: the PERF-5a micro-timing (uncached vs cached IAPWS per F1
     solve, same method), plus the counts.
   - ruff, ruff format --check, mypy clean on touched files.

## Rejected (do not reopen)

The wrap inside `methods/compose.py` (moves compiler_sha256 and four self-hashes; codex 5a-1); a cache shared across
compositions or across the solver/verifier boundary (I2); a quantized or toleranced key (I1); CoolProp-HEOS or native
in scope; the byte-image test as the only I6 proof (codex 5a-3); changing the cache's default for existing callers;
changing a public type.

## Acceptance

The three compositions wrapped, independently per composition, dispatch and descriptions preserved; ok-only and I6
isolation proven by the mutation, refusal and exception tests; F1/F2/F3 identity `differing=-` against count-run3; no
digest or pin moved; E-F4-8, K02, the I3 battery green; the net saving re-measured; lint clean.

Stops (report, do not choose): any digest moves; a test that passed at 6a58951a fails; a consumer that needs the
cached object's identity; the net saving is not positive.

## Report (200-300 words)

Commits; the I6 mechanism and why; the descriptions forwarded; the tests; identity and battery results; the counts
and the re-measured saving; anything for codex and the reviewer. No manifest in this WO (PERF-6 writes the P1 manifest).
