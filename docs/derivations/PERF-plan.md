# PERF plan: P0 protocol, P1 exact reuse, budget card form, P2 candidates (LINE07 PERF-0)

2026-12-13 | design lane (`architect`) | status: design note, no production code | authority: card
`ofs-line07-perf-gate` VERIFIED A (2026-12-13T00:15Z) | rules: `docs/LINE07_RULES.md` | reviewed draft:
codex's `~/.cache/line07/perf/codex-perf-plan-2026-12-13.md` (adopted with the amendments in §0) | probe tree:
wp/X08 26932a44 (PERF branches from `main` after X08 merges) | probes: `~/.cache/line07/perf/probe/`.

## 0. Summary and amendments to codex's draft

Adopted from codex: the order P0 -> P1 -> budget card -> P2 (waived if P1 meets the budgets) -> P3; exact reuse
scoped to one model and run with explicit invalidation; fresh independent verification; profiling separate from
timing; failures kept; pilots before repeats; unavailable environments decided before measuring.

Amendments, each with its reason:

- **A1. Timers partition the wall time.** Every boundary reports exclusive time (a stack: a nested boundary's time
  is subtracted from its parent), and `other = total - sum(exclusive)` is reported. Codex's "timers overlap" is
  then impossible by construction.
- **A2. The measured duplicate is larger than "call 1 vs call 2".** The pilot (§4) shows one PH flash computed
  **8 times at one input-bit string** in a 402 s decanter run (5 solver-side, 3 verifier-side), about 335 s of
  recomputation. P1 removes 5 of the 8 without crossing the solver/verifier boundary.
- **A3. The 5 628-tuple diagnostic is a second exact item** (P1-2): 62.3 % of the Peng-Robinson calls inside one PH
  flash repeat an earlier call of the same flash bit for bit.
- **A4. Store reload is not on the public route.** `jobs/runner.py:217` already holds one process-wide
  `LEGACY_STORE`; the reload happens where `LegacyStore(available_records)` is built anew
  (`run/replay_v2.py:300` `installation_stack()`, and test helpers). P1-4 is that, not a public-route cache.
- **A5. Batching can be exact.** `cubic_pr._dot` (DECISION F4-WO5b-3) makes a point's values independent of the
  other points in the call; `tests/f4/test_native_compose.py:131` tests it and the pilot confirms it (§4). Batching
  stays in P2 because it restructures the flash algorithm, not because it changes bits.
- **A6. FB-04 needs its own exact item** (P1-6): its warm time is 81 % IAPWS-95 `evaluate_phase`, at least 45 % of those
  calls repeating within one provider. The blueprint's exact property cache (§6.4, `thermo/cache.py`) is the
  sanctioned mechanism.

### 0.1 Amendments from codex's review of af2ae206 (mail 2026-12-13T09:23Z; adopted by the orchestrator)

They bind PERF-1 and win over any text below that they contradict.

- **A1 (F5).** F5 is the committed `benchmarks/x08/changeset.json` through the public route as
  `tests/x08/test_decanter.py:185` (`public_case`: `api commit_change`, `api solve`) runs it; this is codex's 446 s
  case. `protocol.json` records the change set's revision id and record hashes. `tests/f6/test_record_admission.py`
  `case_revision()` is a different generator (revision id, provenance, method settings): direct `run_v2_compiled`
  counts are kept in a separate row and must first be shown to take equal inputs (equal input digests).
- **A2 (F4, X2).** OQ-1's default is confirmed. X2 is CF-3, a dormant heater with nonzero duty, expected
  `SPECIFICATION_CONFLICT` with `zero_flow_conflict(heater.htr_energy)` (`tests/f6/test_std_heater.py:165`).
  PERF-1 confirms a public route for it before the freeze, else labels the row solver-only. No arbitrary x 10
  specification.
- **A3 (changed kind).** `protocol.json` pins, for c1 and c2 separately: the specification id, its unit, the input
  bits before and after the change, and the expected outcome. A test proves the one-ulp change survives
  serialization and unit conversion. Every changed and warm sample is a fresh solve (no result or bundle replay).
  c1 and c2 are separate rows. An unexpected outcome is kept in `samples.jsonl` and blocks that row from passing; it
  is never replaced by a later success.
- **A4 (statistics, host).** N = 5 or 3 and median with the raw range stand; N is frozen per row at the pilot and
  kept through P3. Flagged attempts are kept; the rerun rule (which sample is rerun, once) is in `protocol.json`
  before the first sample. A noisy or borderline row is confirmed before it passes. All stamps use
  `time.perf_counter_ns` (system-wide monotonic on Linux) in parent and child. Warm failure latency starts at the
  call. The card's per-boundary split uses the sample whose total is the median (component medians need not sum),
  and each row's end-to-end time is confirmed once with no wrappers. P3 runs on TR09 in the same pinned environment
  and the same effective BLAS kernel; budgets are never scaled by the PR speed index (P2 may change that kernel). A
  different host needs a paired rerun of the frozen baseline there and an explicit budget ruling (OQ-5's default).
- **A5 (P1-5, falsifiers).** P1-5 holds within the fresh M1 only, with exact immutable native results and unchanged
  checks; M2 starts empty and recomputes (OQ-4's default). The roughly 32 s M1 saving is reported apart from
  keeping M2. Tests prove M1's and M2's misses independently and that neither hits the solver's or an earlier
  certify's entries. The poison test perturbs the solver-side values that check (2) actually judges, not only a store
  entry that may never be read. P1-1 keeps one entry per point, so A, B, A misses on the return to A after B
  succeeded (corrects §5's "change back hits").

## 1. Scope

In: the P0 protocol and runner specification; the P1 exact-reuse designs (P1-1 to P1-6); the budget card's form;
the P2 candidates and what P0/P1 must measure for them; work orders PERF-1 to PERF-6; gates P0, P1, P3.

Out: any change of the numerical path (P2 designs); caches across runs or processes (compile reuse between solves,
on-disk caches); budget figures; F6-WO8's column scaling (E-F6-15) beyond recording it in P0; the legacy (K03)
route's P1 items (designed after P0's count runs show its duplicates; none are designed here); CI changes.

## 2. Invariants (bind every PERF work order)

- **I1 Exact keys.** A reuse hit requires equality of every input the result depends on, by exact bytes: float64
  bit patterns (so +0.0 and -0.0 differ, a one-ulp change misses), array shapes and dtypes included, object
  identity for configuration objects (the registered point, the provider). Never quantized, never toleranced.
- **I2 No sharing across the solver/verifier boundary.** A reuse store lives in one object (a `MaterialModel`, a
  composed provider, one flash call, one `_Verifier`). The verifier's objects are born from `fresh_material()` /
  `fresh_compile()` and never hold an object the solver created; `V2Evidence.solver_model` keeps its present role
  only (check (2) reads the solver's values as the thing judged).
- **I3 P1 is a proved no-op.** F0 M1-M9; coverage 132/50/82 rows; X08 pins; FB-04's G17 strings;
  `test_k03_newton` 767 passed bitwise; the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`); every P0 fixture's `x` digest, certificate document digest and bundle
  structural digest equal to P0's. A changed digit is a STOP.
- **I4 Registered code-hash moves.** `material/model.py`, `phase/flash.py`, `methods/cubic_pr.py` and
  `methods/native.py` are in `COMPILER_MODULES` (`compile/structure_v2.py:84-141`), so PERF-2 moves
  `compiler_sha256` and with it `model_version` by construction. The WO records old -> new in
  `docs/PERF_DECISIONS.md` (as F6-W5b6b-4 did, `tests/f6/test_coverage_cases.py:16`); `test_fr2_f6_*` proves only
  the compiler row moved (F8-FR2-PIN, `tests/test_f8_v2_route.py:405`). No served digest moves; if one does it is
  registered by the `without_<pkg>` pattern or it is a STOP.
- **I5 Exceptions are never stored.** A refusal or failure recomputes on the next call; failure messages and
  first-failure latency are unchanged.
- **I6 Stored results are immutable.** Every ndarray reachable from a stored value is set `writeable = False`
  at insertion, so a consumer that writes in place raises instead of corrupting a later hit.
- **I7 Work counts may change; outputs may not.** Internal call counts are not identity unless an artifact
  records them; any artifact byte change is a STOP until the reviewer classifies it.
- **I8 Determinism premise.** One thread (`OMP/OPENBLAS/MKL_NUM_THREADS=1`); identical input bytes and shapes give
  identical output bytes in one process. `_dot` uses no BLAS (`cubic_pr.py:439`); the pilot's 8 repeated flashes
  gave 8 equal result digests.

## 3. P0 protocol (frozen in `benchmarks/perf/protocol.json` before the first sample)

### 3.1 Fixtures

| id | case | route and entry | kinds | env |
| --- | --- | --- | --- | --- |
| F1 | FB-04 turbine, `benchmarks/f5/fb04/revision.json` | v2 compiled, public solve operation (the one `openflowsheet` dispatches), bundle written | cold, warm, changed, replay | base |
| F2 | Rankine, `examples/rankine-cycle.changeset.json` | cold: the quickstart CLI commands (`docs-site/getting-started/quickstart.md`, as `tests/test_doc_examples.py:180` runs them); warm/changed: the quickstart Python block's solve repeated in one process | cold, warm, changed | base |
| F3 | `benchmarks/syn001/cases/SYN-001-nominal.yaml` | its registered route, public solve | cold, warm, changed | base |
| F4 | SYN-001 hard start (OQ-1): `SYN-001-A02-355-dew-guess-377.yaml` | as F3 | cold, warm | base |
| F5 | X08 decanter: `benchmarks/x08/changeset.json` (A1) | public route as `tests/x08/test_decanter.py:185`; direct `run_v2_compiled` counts in a separate row with equal inputs shown | cold, warm, changed | base |
| F6 | C-MW, `benchmarks/opt/performance.py` | its own phase times (certify, twin, ipopt, verify), two starts | cold | nlp |
| F7 | `benchmarks/m02/c1-loop-real.json` | its runner, qualified host | cold | reactor |
| S1 | codex §1.4 synthetic: FB-04 unit terms duplicated, U in {10, 20, 40, 70, 100} | `_Verifier.unit_tolerance` once per unit | counts + certify wall | base |
| S2 | E-F6-15 column, stages {10, 20, 40, 70, 100} | F6-WO8's fixture if present at the P0 SHA (OQ-7) | record only | base |
| X1 | `SYN-001-conflicting-heater-spec.yaml` | as F3 | failure latency | base |
| X2 | CF-3 dormant heater with nonzero duty, `SPECIFICATION_CONFLICT` (A2, `tests/f6/test_std_heater.py:165`) | public route if one exists, else labelled solver-only | failure latency | base |

Unavailable environment: the runner probes it (`scripts/m03_nlp_check.sh` for nlp; the reactor env's import for
F7), records `skipped: environment_unavailable(<env>)` with the probe's output, and never drops the row. A skipped
row enters the budget card as "no baseline".

### 3.2 Host and pins

`host.json` per run: hostname; `/proc/cpuinfo` model name and core count; `scaling_governor`; kernel; glibc; Python,
numpy, scipy, casadi versions; digest of `numpy.show_config()`; the three thread variables (all `1`); the core
pinned with `taskset -c 2`; 1-min load average before and after each sample (a sample with load > 2.0 is rerun
once, then kept and flagged); a **host speed index**: median ms per `CubicPR.evaluate` at batch 1 over 400 calls
on the X08 W/H parameters (`~/.cache/line07/perf/probe/pr_cost.py`; 1.864 ms on TR09 in the pilot, under load).
Samples run one at a time; no other job of this session runs during a timing run.

### 3.3 Boundaries (exclusive, stack-based; A1)

| boundary | v2 route function (wrapped from outside, no source edit) |
| --- | --- |
| proc | parent `time.perf_counter_ns()` before spawn -> child's first line (interpreter start) |
| import | child's first line -> after the route's import list |
| store | first call of `records/stack.py` `LegacyStore.store` (the lazy load; subtracted from its caller) |
| material, topology | `v2_compiled_run._material`, `_topology` |
| compile | `v2_compiled_run._compile` and `compile_problem` (solver's; the verifier's are under certify.*) |
| start | `v2_compiled_run._start` + `V2Problem.reactivate` |
| solve | `phase.contract.solve` as bound in `v2_compiled_run` |
| certify.compiled, certify.points, certify.energy, certify.other | `_Verifier.compiled_checks`, `.point_checks`, `.energy_checks`; the rest of `certify` |
| bundle | `revision_run.run_v2_compiled_session` minus `run_v2_compiled` |
| other | total - sum of the above (reported; must be >= 0) |

For the legacy route (F3, F4, X1) and F2's route, PERF-1 names the analogous functions in `protocol.json`
(orchestrator solve, certificate, bundle) before measuring, under the same partition rule. F6 and F7 keep their
runners' own phase times; the runner adds proc, import and total.

### 3.4 Kinds, repeats, statistic

- **cold**: a new process per sample; one discarded warm-up process first (file cache).
- **warm**: one process, a first solve discarded, then N solves of the unchanged revision on the same
  application and store (data reused, numerical start cold: the v2 route always starts from the initializer). A
  route that offers a warm numerical start records it as a separate kind; none is known on F1-F5.
- **changed**: in the warm process, the fixture's change spec from `protocol.json`: c1 = `math.nextafter(v, inf)`
  of the first `role: fixed` specification with a nonzero value; c2 = that value x 1.01. Both alternate with the
  unchanged revision so each changed sample follows a warm one.
- **replay** (F1 only): `revision_replay.reproduce_bundle(rerun=True)` on the cold sample's bundle (P1-4's number).
- **Pilot**: one sample per fixture and kind, archived, not in the statistic. N = 5 if the pilot's total < 60 s,
  N = 3 otherwise (F5).
- **Statistic**: median, min, max and every raw sample, per fixture, kind and boundary. Successes only; a sample
  whose outcome or verification status differs from the fixture's expected one is a P0 finding, never a sample.
- **Failure latency**: X1, X2 cold and warm, process start -> terminal outcome, in its own table.

### 3.5 Three modes, never mixed

- **timing**: boundary stamps only (at most 20 wrapper calls per solve).
- **count**: per-call hooks: `MaterialModel._flash` (via open/settle/discover, caller `file:function:line`, model
  instance, point, input-bit digest, result and face digests, wall); per flash `_bracketed`, `_tp`, `solve_set`,
  `_closure_within_tau_beta`; property calls by provider instance, batch size and exact key (`CubicPR.evaluate`;
  the legacy providers' `evaluate_phase` and `flash`), calls vs distinct per flash and per instance; Newton steps
  from the result's counters; linear solves (PERF-1 wraps the factorization the Newton uses); the verifier's
  `mass_flow` and `energy_units` calls; fresh models and compiles; peak RSS.
- **profile**: cProfile per fixture, plus the inflation factor (profiled / timing median); a sampling profiler
  (py-spy) as well if installed.
- Identity across modes: each fixture's `x` digest and certificate document digest are equal in all three modes
  (the pilot shows instrumentation changes nothing, §4).

### 3.6 Runner

`benchmarks/perf/run.py --protocol benchmarks/perf/protocol.json --mode {timing,count,profile} [--fixture ID ...]
[--kinds ...] --out evidence/PERF/<sha12>/`, launched through `.claude/skills/line07/run.sh perf-p0 ...` in the
background. The parent spawns one pinned child per process sample and appends one JSON line per sample to
`samples.jsonl`: protocol digest, git SHA and dirty flag, host digest, fixture, kind, mode, index, outcome, status,
total, exclusive times, other, `x` digest, certificate digest, bundle structural digest, peak RSS, load before and
after. It writes `summary.json` (per fixture and kind: n, median, min, max), `host.json`, `counts/<fixture>.json`;
pstats files go to `evidence/PERF/<sha12>/artifacts/` (ignored, hashed in the manifest). It prints one line:

`SUMMARY PERF-P0 sha=<12> protocol=<12> sampled=<k>/<n> skipped=<list> noisy=<k> partition=OK|FAIL identity=OK|FAIL wall=<s>`

## 4. Pilot measurements (this note; not P0)

TR09, 26932a44, one thread; the four decanter modes ran concurrently on 16 cores (about 3 % slower than
OQ-R5-1's solo 390.9 s). Scripts and JSON in `~/.cache/line07/perf/probe/` (`dup_probe.py`, `pr_cost.py`,
`fb04_split.py`, `fb04_dups.py`).

**Decanter, four modes** (`run_v2_compiled`, CONVERGED, VERIFIED in all four):

| mode | wall s | start | solve | certify | peak RSS MB |
| --- | ---: | ---: | ---: | ---: | ---: |
| plain (stage stamps) | 402.2 | 49.2 | 194.6 | 158.4 | 168 |
| count (per-call hooks) | 397.5 | 48.5 | 192.2 | 156.8 | 176 |
| ro (PR results read-only) | 399.7 | 48.8 | 193.0 | 157.8 | 168 |
| memo (prototype of P1-1+P1-2+P1-5) | 103.3 | 32.4 | 0.01 | 70.9 | 266 |

`x` digest `e83e571c6401`, check-values digest `72c9eff00ee1` and certificate document digest `11543719d3cf` are
equal in all four modes. "ro" raised nothing: no consumer writes into a PR result on this path.

**The native flashes of one run** (17 calls; 12 `_bracketed`, 430 `_tp`, 1917 `solve_set`, 320 closures, 127 012
`CubicPR.evaluate` all at batch 1, 223.4 s inside PR):

| seq | model | via, caller | point | wall s |
| --- | --- | --- | --- | ---: |
| 1 | M0 solver | open, `v2_compiled_run.py:_flash_start:1094` | decanter#drum | 48.2 |
| 3 | M0 | open, `contract.py:_open:780` | decanter#drum | 48.2 |
| 4 | M0 | discover, `v2_compiled_run.py:phase_routing:735` | decanter#drum | 47.9 |
| 6 | M0 | settle, `contract.py:converged:577` | decanter#drum | 47.8 |
| 7 | M0 | discover, `phase_routing:735` | decanter#drum | 47.7 |
| 9 | M1 verifier fresh | open, `v2_certificate.py:compiled_checks:312` | decanter#drum | 47.7 |
| 10 | M1 | discover, `v2_certificate.py:route:544` | decanter#drum | 47.8 |
| 12 | M2 verifier second fresh | open, `point_checks:808` | verify:decanter#drum | 47.9 |
| 0, 2, 5, 8, 11 | M0, M1, M2 | the feed point | feed#feed | 0.2 each |
| 13-16 | M2 | `stream_point.py:91` | stream points I, V, L, H | 12.8 total |

All eight drum flashes have the input digest `3d70215a6caeb150` and equal result and face digests
(`ea8629f3`, `cb45ec4b`). Each made 14 937 PR calls with 5 628 distinct keys, 44 `_tp`, 219 `solve_set`, 40
closures (codex at 7f85dae9: 14 931, 45, 222, 40). The opening state is already the equilibrium, so the Newton
takes no step and settle repeats the opening's inputs.

**PR cost per point** (X08 W/H): batch 1 1.864 ms, batch 4 0.479, batch 16 0.124, batch 64 0.035; batched values
equal the points alone bit for bit (64 random states, every field and derivative).

**FB-04** (`run_v2_compiled`, test helpers): fresh store 925-1100 ms, of which store load 759-802 ms; reused store
166.3-168.7 ms over 4 solves: certify 93 (point_checks 58.5, compiled_checks 32), solve 39.7, start 15.0,
`_compile` x2 8.8, `compile_problem` x2 5.5, other 5-8. IAPWS-95 `evaluate_phase` takes 14.0 / 35.7 / 85.2 ms of
start / solve / certify. Calls vs distinct exact requests per provider: solver start 28/20, solve 70/40; verifier
fresh 54/35; verifier second fresh 108/48.

## 5. P1 exact-reuse design

Each item states: evidence, full context, key, scope, invalidation, location, proof plan, expected saving
(measured or estimated, labelled).

### P1-1 Native flash reuse within one material model

- **Evidence.** §4: seq 3, 4, 6, 7 repeat seq 1 on M0; seq 10 repeats seq 9 on M1 (that hit is P1-5).
- **Full context, proved.** `MaterialModel._flash` (`material/model.py:625`) reads only: the registered `_Point`
  (spec, masses, candidates, composition and with it the provider: face parameters, `describe()`, `keys`, the T
  domain), the input bits and `point_id`. On the native path it calls
  `native_flash(tuple(inputs), point.spec, "method", provider, FlashBasis(point.masses), point=point_id)` with no
  `opening` and no `reverse_trials`. The flash code holds no module-level mutable state (`phase/*.py`,
  `methods/cubic_pr.py`, `methods/native.py`: no globals, counters, clocks or randomness); the one global counter,
  `LABEL_INPUTS` (`model.py:718`), is incremented before the flash and stays outside the reuse. Call 1 and call 2 run
  on the same instance (`_Run.model = problem.model`, `contract.py:424`) and the same `_Point`. Ruling F5-W2a3 R2
  already states the flash "a function of the inputs alone" (`model.py:602`). Measured: 8 equal input digests give 8
  equal result digests across three instances.
- **Key.** `(point is entry.point, _bits(inputs) == entry.bits)`, with `_bits` the existing exact helper
  (`model.py:317`, the key the point `_cache` already uses).
- **Scope.** One `MaterialModel` instance, one entry per point (the last successful native flash). A run creates
  its own instance (`_Material.fresh`); `detached()` siblings and the verifier's fresh models have their own.
- **Invalidation.** Implicit and complete: a re-registered point is a new `_Point` object (identity miss); the
  provider is inside the point; nothing else is read. Failures are not stored (I5).
- **Location.** Inside `_flash`'s `try`, around the `native_flash` call only, after the dormancy test and
  `_count_label_input`; the delegated and legacy branches are untouched (`DelegatedFace.refusals` is mutable
  state, so they are not proved pure). `open`, `settle` and `discover` keep all their bookkeeping (signatures,
  dormancy marks, `_faces`, `_solved`, `_tracked`, degeneracy refusal) and run it on the hit exactly as on a miss.
  The stored `(result, face)` arrays are frozen (I6).
- **Switch.** New module `openflowsheet/phase/reuse.py` (added to `COMPILER_MODULES`): a `ContextVar` `EXACT_REUSE`
  (default on) and a context manager `exact_reuse_disabled()` for the A/B tests. No environment variable.
- **Proof plan.** (a) same-process A/B on F1, F2, F5 and the native test sets (`tests/f4`, `tests/f5`, `tests/f6`,
  `tests/x08`): equal `x`, certificate document and bundle structural digests; (b) I3's battery; (c) falsifiers:
  one-ulp change misses, change back misses (one entry per point, A5), re-registered point misses, another provider misses, disabled gives zero
  hits; (d) poison test: replace the solver's stored face with a perturbed copy, then certify: check (2) must fail
  (the verifier never reads a solver store), and the verifier's fresh model starts with an empty store; (e) exact
  hit counts on F5: solver hits 4, M1 hits 1, M2 hits 0.
- **Saving (measured, pilot).** Solve stage 194.6 s -> 0.01 s on F5. FB-04: none (delegated).

### P1-2 Peng-Robinson reuse within one native flash call

- **Evidence.** 14 937 calls, 5 628 distinct per PH flash: 62.3 % repeats (§4).
- **Full context, proved.** `CubicPR.evaluate` (`cubic_pr.py:294`) reads its constructor arrays (`_p`, `_tc`,
  `_kappa`, `_sqrt_ac`, `_b`, `_one_minus_k`, `_cp`, `_mass`, set only in `__init__`, `cubic_pr.py:237-247`) and its
  arguments; it writes nothing outside its locals; it calls no BLAS. PERF-2 makes those arrays read-only in
  `__init__`, so the premise is enforced, and adds the class attribute `pure_evaluate = True`: the opt-in a face needs.
- **Key.** `(phase, t.shape, t.tobytes(), p.shape, p.tobytes(), n.shape, n.tobytes())` after the same
  `np.asarray(..., dtype=float)` conversions `evaluate` applies first.
- **Scope.** One `native_flash` call: it wraps `method.face` once in a proxy (`evaluate` stored, every other
  attribute delegated) and hands the proxy to `flash_face` and `implicit_rows`; the proxy dies with the call. Bounded
  memory (about 5 KB per entry; at most 5 628 entries, about 28 MB transient; estimate from the pilot's +98 MB for
  19 857 entries). Faces without `pure_evaluate` (the delegated face) are not wrapped.
- **Invalidation.** None needed: the face is immutable during the call and the store is discarded at return.
- **Proof plan.** As P1-1 (a)-(c), plus: a stored `PhaseModelValues` is read-only (a write raises); two calls on
  equal bytes return bit-equal values; the face's arrays hash equal before and after a solve.
- **Saving (measured, pilot).** Start stage 49.2 -> 32.4 s, one PH flash 48.2 -> about 32.4 s (-33 %): 9 309
  avoided calls x 1.76 ms. The prototype's store was per face instance across the run; per call loses at most the
  cross-call hits inside M2's stream points (estimate <= 3 s).

### P1-3 Verifier energy bookkeeping once per certify call (codex §1.4)

- **Evidence.** `_Verifier.unit_tolerance` (`verify/v2_certificate.py:754`) rebuilds every unit's `energy_units()`
  per state point, and `_masses` (`:878`) scans all streams per point: calls grow as U^2 (codex: 200 -> 20 000 for
  U = 10 -> 100).
- **Full context.** `energy_units()` reads `self.at` (built once from `evidence.x`, `:273`, never reassigned) and
  `self.e` (the frozen evidence).
- **Key and scope.** The `_Verifier` instance (one certify call, one state). Built lazily on first use: the list
  `energy_units()` returns (the same list object for `energy_checks` and `unit_tolerance`), a dict unit -> its
  `UnitEnergy`, and a dict `tuple(stream.amounts) -> molar_masses` filled in `self.e.streams` order with
  `setdefault` (first match wins, as the scan does); a missing key raises the same `ValueError`.
- **Invalidation.** None within a certify call; a test asserts `self.at` and `self.e` are unchanged after certify.
- **Location.** Verifier only; it holds only the verifier's own derived values (I2).
- **Proof plan.** The same floats in the same order reach `energy_tolerance`; S1: `mass_flow` calls exactly linear
  (calls(100) / calls(10) = 10.0); check values bitwise equal on F1, F5 and `tests/f6`.
- **Saving (estimate).** About 0 on F1-F5 (U <= 3); it is the scaling item for columns and plants.

### P1-4 One installation store per process

- **Evidence.** A fresh `LegacyStore` costs 759-802 ms (§4); `installation_stack()` (`run/replay_v2.py:300`)
  builds one per call, so every replay with rerun reloads; the public route already shares `LEGACY_STORE`
  (`application/jobs/runner.py:217`).
- **Full context.** `LegacyStore.store()` (`records/stack.py:43`) loads `available_records()` (installed package
  data) once under a lock; the records are content-addressed.
- **Key and scope.** The process and its installation; one instance, defined next to `available_records`
  (`records/importers/legacy.py`) and imported by `runner.py` and `replay_v2.py` (no re-export shim).
- **Invalidation.** None within a process (a reinstall needs a new process anyway).
- **Proof plan.** A test: registering records through the public surface leaves the legacy store's record set
  unchanged (the legacy layer is never written); F0 and the replay tests (`tests/test_k05_replay.py`, the VR tests)
  pass; bundle structural digests equal.
- **Saving (measured, pilot).** About 0.76-0.80 s per replay with rerun or other fresh-stack call; 0 on the warm
  public route (already shared); cold processes still pay one load (P2-e).

### P1-5 Verifier-internal flash reuse in one fresh model

The same mechanism as P1-1, on the verifier's own fresh model M1: check (2)'s routing `discover` (`route:544`)
repeats its own `open` (`compiled_checks:312`) at the same inputs. **DECISION: allowed**, because the store is
born empty with the verifier's fresh model and only ever holds the verifier's own results; I2 holds by instance
separation and the P1-1 poison test proves it. The second fresh model M2 (`point_checks`) keeps its own computation
(different instance, different point id). Alternative: restrict P1-1 to the solver's model. Reversible by one
line in `compiled_checks` (disable the store on M1). OQ-3 asks the reviewer to confirm. **Saving (measured,
pilot):** one PH flash, about 32 s after P1-2; without P1-5 the decanter projects to about 135 s (estimate).

### P1-6 The blueprint's exact property cache on delegated compositions (FB-04)

- **Evidence.** FB-04 warm: IAPWS-95 `evaluate_phase` is 135 of 167 ms; 260 calls, at most 143 distinct per
  provider instance (§4).
- **Mechanism.** `thermo/cache.py` `ExactPropertyCache` (blueprint §6.4; its key covers implementation and data
  hashes, components, convention, state definition, canonical one-ulp-sensitive inputs, phase or branch policy,
  properties, derivative order and accuracy policy; `tests/test_k02_cache.py` proves a one-ulp miss). It is a
  `PropertyProvider`, so callers cannot tell it apart.
- **Scope.** One composition: `methods/compose.py` wraps the delegated legacy provider it builds, per call
  (`compose` "builds new objects ... nothing is cached between calls", `compose.py:4`, stays true across calls).
  The solver's composition and each verifier fresh composition have their own.
- **Preconditions (PERF-5's first step, a probe, no code).** (i) No `isinstance` dispatch on the wrapped object
  along the v2 route or the verifier (else the wrap moves inside the delegated face); (ii) per-class purity: IAPWS-95,
  SYN-001, PR-C1 and Wilson opt in after the probe shows bit-equal repeated answers; CoolProp-HEOS stays out
  (`AbstractState` carries state; OQ-6); (iii) `ExactPropertyCache` serves both `evaluate_phase` and `flash` or only
  what it supports.
- **Proof plan.** As P1-1 (a)-(c); `tests/f4/test_point_check.py` E-F4-8 passes; F1's IAPWS calls per instance
  equal its distinct count.
- **Saving (estimate, time proportional to calls).** About 55-60 ms of FB-04's 167 ms warm.

### Expected P1 position

| fixture | P0 pilot | after P1 | basis |
| --- | --- | --- | --- |
| F5 decanter | 402 s | 103 s (135 s without P1-5) | measured prototype (estimate) |
| F1 FB-04 warm | 167 ms | about 105-110 ms | estimate from call counts |
| F1 FB-04 replay | +0.76-0.80 s store load | -0.76-0.80 s | measured load |

Three PH flashes remain on F5 (initializer, verifier fresh, verifier second fresh), about 32 s each: exact reuse
under I2 cannot go below that.

## 6. Budget card form (numbers from P0 and P1; no figures proposed here)

One row per fixture F1-F7 and kind (cold, warm, changed c1/c2, replay), columns: P0 median [min, max]; P1 median
[min, max]; delta; split of the P1 median into data (proc + import + store), solve (material + topology + compile
+ start + solve), verify (certify.*), bundle, other; peak RSS; the aspiration where one exists (X08 2 s, FB-04 warm
100 ms, labelled aspirations); a blank budget cell. Separate tables: failure latency (X1, X2); scaling (S1 calls
and certify wall vs U; S2 if present); skipped rows with their reason.

The card asks the user to decide: (a) per row a budget in seconds or "record only"; (b) the statistic (default:
median of N on the P0 protocol) and the host rule for P3 (OQ-5); (c) per missed row whether P2 runs, and which
candidate first, given P1's residual profile (§7); (d) whether the verifier's second fresh model (M2) stays an
independent recomputation (OQ-4, about 32 s of F5 and 58 ms of F1 warm); (e) whether feature work resumes alongside
P2 (codex: only by explicit choice).

## 7. P2 candidates and what P0/P1 must measure

- **P2-a PH continuation, bracket as fallback.** After P1 no remaining F5 flash has a legitimate warm neighbour
  (the initializer is cold, the verifier is fresh by I2), so the candidate is a faster cold PH search: an in-set
  Newton on T started after a few bisections, the bracket kept as fallback. Measure per PH flash: TP flashes in the
  bisection, the step at which the in-set solve first succeeds, time split bisection / in-set solve / τβ closures
  (codex: closures about 33 s of 48), and the same under phase appearance and disappearance, reordered trials,
  near-boundary and failed starts. Changes the path: a design-lane ruling, registered moves.
- **P2-b scalar PR cost.** After P1 the PR share per PH flash is about 5 628 x 1.76 ms = 9.9 s of 32.4 s (estimate):
  a faster PR saves at most about 30 %. Measure: the sampling-profile PR share at the P1 head; the cost split
  (dual arithmetic, `cubic_roots`, ideal gas). A scalar rewrite changes operation order and libm: registered moves.
- **P2-c batching.** Exact per point by F4-WO5b-3 (§4: 53x cheaper per point at batch 64). Measure from the count
  run: per call site, the groups of PR evaluations that are mutually independent (known before any returns): trial
  phases at fixed (T, P), the bracket ends, implicit rows. Restructures the algorithm: design review even if bits hold.
- **P2-d delegated property cost (FB-04 type).** About 0.5 ms per IAPWS `evaluate_phase` (135 ms / 260 calls);
  measure after P1-6 the remaining calls by caller, and certify's split (M2's point checks 58 ms).
- **P2-e cold start.** Import 0.8 s (pilot, with test helpers; P0 measures the package alone) and the store load
  0.76-0.80 s, which loads every installation record. Measure records loaded vs records each fixture reads; a lazy
  by-digest load changes no number but is a structural change with its own identity proof.
- **Not P2:** caches across runs (compile reuse between solves of an unchanged revision). A scope change for the user.

## 8. Work orders (one branch `wp/PERF` from `main` after X08 merges; worktree `.claude/worktrees/perf`;
decisions in `docs/PERF_DECISIONS.md`; one `reviewer` pass before the merge)

| WO | lane | content | acceptance |
| --- | --- | --- | --- |
| PERF-1 | Opus | `benchmarks/perf/protocol.json` committed first (fixtures, change specs, boundary functions per route, N rule, X2's case); then `benchmarks/perf/run.py` (§3.6); then pilot, baseline in timing, count and profile modes at the P0 SHA; `evidence/PERF/<sha12>/` manifest | gate P0 (§9) |
| PERF-2 | Opus | P1-2 (commit A: `phase/reuse.py`, the proxy in `native_flash`, `CubicPR` read-only arrays and `pure_evaluate`), P1-1 + P1-5 (commit B: the store in `_flash`), tests (commit C: A/B, falsifiers, poison, exact hit counts); `compiler_sha256` old -> new registered | I3 battery green; A/B bitwise on F1, F2, F5 and `tests/{f4,f5,f6,x08}`; F5 counts: solver hits 4, M1 hits 1, M2 hits 0, PR calls per PH flash 5 628 (re-measured if the P0 SHA differs, recorded); F5 peak RSS <= P0's + 64 MB |
| PERF-3 | Sonnet | P1-3 exactly as §5 | S1 calls(100)/calls(10) = 10.0; F1, F5 and `tests/f6` check values bitwise equal; surface suites, F0 |
| PERF-4 | Sonnet | P1-4 exactly as §5 | legacy-layer test; `tests/test_k05_replay.py`, VR tests, F0 green; F1 replay after a solve in the same process: store boundary 0 |
| PERF-5 | Opus | P1-6: the precondition probe (logged), then the wrap in `compose`, then tests | E-F4-8 green; F1 IAPWS calls per instance = distinct; A/B bitwise on F1, F2, F3; I3 battery |
| PERF-6 | Sonnet | rerun the frozen protocol at the P1 head (same protocol digest); the §6 tables in `evidence/PERF/<sha12>/card.md` | gate P1 (§9) |

Order: PERF-1 before any P1 code. PERF-3 and PERF-4 may run beside PERF-2 (disjoint files); at most two agents.

## 9. Gates

**P0** (PERF-1): (1) `protocol.json` precedes the first sample in `git log`, and every sample carries its digest;
(2) every fixture sampled or skipped with a recorded reason, F1-F5 sampled on TR09; (3) partition: `other >= 0` in
every sample, and `other <= max(10 ms, 5 % of total)` (else the boundary list is amended by a logged DECISION and
the fixture re-measured); (4) dispersion: (max - min)/median <= 10 % for totals > 1 s, <= 20 % otherwise, one rerun
allowed, else the row is flagged noisy on the card; (5) per fixture the timing, count and profile modes give equal
`x` and certificate digests, equal to the existing pins (FB-04 G17 strings, X08 pins); (6) two count runs give
identical counts; (7) F5's count table reproduces §4 (8 drum flashes at one input digest; 14 937 / 5 628 per PH
flash) or the difference is attributed to a named commit after 26932a44.

**P1** (PERF-2 to PERF-6): (1) I3's battery green at the P1 head; (2) every P0 fixture's `x`, certificate and
bundle structural digests equal P0's; (3) PERF-2's and PERF-5's exact counts and PERF-3's linearity hold; (4) the
falsifiers and the poison test pass; (5) F5 peak RSS <= P0's + 64 MB; (6) `compiler_sha256` move registered, no
other identity moved; (7) the card tables exist. P1 passes on identity, not on speed: speed is judged against the
user's budgets.

**P3** (codex, independent): at the candidate SHA, the P0 protocol (same digest), on TR09 or with the card's host
rule: (1) each budgeted row's median <= its budget; (2) scientific checks unchanged: `x` and certificate digests
equal P0's (P1-only candidates) or only the reviewed, registered moves (P2 candidates); F0, coverage rows, pins,
expected refusals, adversarial certificate tests, derivative checks, replay guarantees; (3) scaling: S1 linear; S2
slope <= 1.3 where F6-WO8's fixture exists; (4) every miss reported with its three largest exclusive boundaries.

## 10. Open questions (each with a default; work proceeds on the default)

| id | question | needs | default |
| --- | --- | --- | --- |
| OQ-1 | Which case is SYN-001's "registered hard start"? | fact (codex) | answered (A2): `SYN-001-A02-355-dew-guess-377` (T04 HOM-02) |
| OQ-2 | Which v2 case gives failure latency? | fact | answered (A2): CF-3, dormant heater with nonzero duty |
| OQ-3 | Is verifier-internal reuse in one fresh model acceptable (P1-5)? | design-lane confirmation (reviewer) | yes; one-line revert |
| OQ-4 | Must the verifier's second fresh model recompute (M2)? | user preference | yes; untouched in P1; shown on the card |
| OQ-5 | P3's host | user preference | TR09, same pinned environment and BLAS kernel (A4); another host needs a paired baseline rerun there and an explicit budget ruling, never speed-index scaling |
| OQ-6 | Is CoolProp-HEOS pure enough for P1-6? | fact | excluded |
| OQ-7 | Does F6-WO8's E-F6-15 fixture exist at the P0 SHA? | fact | record S2 if present; else S1 only |
| OQ-8 | Do tests pin internal hit counts? | preference | yes, F5 only, numbers from P0's count run, logged in `PERF_DECISIONS.md` |
| OQ-9 | Is a sampling profiler installed? | fact | cProfile plus its inflation factor; py-spy if present |
| OQ-10 | Are the nlp and reactor environments on TR09? | fact | detect; skip with reason; F7 on a qualified host before the card, else "no baseline" |
| OQ-11 | N for F5 | preference (cost: about 90 min per mode set) | N = 3 per kind |
| OQ-12 | P1 items for the legacy route (F3, F4, F2 if legacy) | fact (P0 counts) | none this round; designed from P0's count tables if they show duplicates |
