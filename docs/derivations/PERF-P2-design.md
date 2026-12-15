# PERF-P2 design: a fast flash search and a compiled solver core (LINE07 PERF-P2D)

Design lane (`architect`), 2026-12-13, on `main` at fa32ea7a. Brief: `docs/briefs/LINE07-PERF-P2D.md`. Binding inputs:
`docs/LINE07_RULES.md` ("The user on solver speed"), `docs/derivations/PERF-plan.md` (P0/P1, invariants I1-I8, gates),
`docs/derivations/PERF-P0-1-codex.md`, `docs/derivations/PERF-REV-2-codex.md` (joint position, PEC-1). Companion ADR:
`docs/adr/0079-compiled-solver-kernels.md` (proposed). Every number is labelled **measured** (with its source) or
**estimate** (with its basis). No production code here. **Amended** 2026-12-13 on `main` at 8d987d51 (PERF-P2D-A,
brief `docs/briefs/LINE07-PERF-P2D-A.md`) on codex's review `docs/derivations/PERF-P2D-1-codex.md`.

## Amendments from codex's review PERF-P2D-1

Codex accepted the staged kernel boundary with two BLOCKs (points 1 and 5). Every point is adopted; none is rejected.

| point | codex | change made | where |
| --- | --- | --- | --- |
| 1a BLOCK | §5.1's no-op proof is wrong: pi > S gives a rank-deficient RR Hessian, not a nonunique constrained minimum (reproduced on main: a = [[1, .25], [.25, 1], [.5, .5]], z = [.5, .5] gives beta = (.5, .5, 0), g = (0, 0, .2)) | Proof and skip guard withdrawn. Route (b) (skip the closure at pi > S) is a phase-semantics change and is **not proposed**. Route (a) in its only proved form: an early exit at the first removal of an original slot (a proved sufficient condition for nonconversion, lemma L1-L2), adopted only if P2-0a measures that it saves >= 20 % of closure time. Otherwise the closure runs exactly as today. Codex's shadow battery is the evidence, STOP on any difference. Decanter times restated without the guard. | §3, §4, §5.1, §6.2, §11-§14 |
| 1b | §5.2's local stability cannot prove global uniqueness | Uniqueness argument withdrawn; every accepted early union is shadowed against the full path; competing branches, greedy ties and permutations, PS added | §5.2, G-E1 |
| 2 | K1/K2/K3a,b with an inspectable Python controller accepted, K4 conditional; measure post-P1 calls, crossing and marshalling cost, controller self time; 3 + 4 flashes after P1, not 12; reconsider K4 below 25 % if it could close a gap | Adopted: P2-0b measures at the P1 head, K0 measures a structured return, the flash count is corrected, K4 also triggers when controller plus crossing time >= the budget gap | §6.2, §6.5, §9 |
| 3 | E1: per-commit gates and a cumulative comparison; reference identity tied to the exact environment and dispatch, shipped defaults tested; 2^-40 empirical, not a proof; ADR D4 vs §7's ln_phi exception; independent high-precision checks near zero and coalescence; real MSVC and arm64 builds; reference fallback on unqualified legs | Adopted in full; the RR gate's domain (pi <= S) is stated and pi > S calls get their own criteria (the closures stay) | §7.1, §7.6, §7.8, §12, ADR D4, D6, D7 |
| 4 | 2.5-3.5 s is a scenario; §3's product is 32-40, not 100; c2 not projected from cold numbers; K5 and E0 need pilot evidence | Adopted: §11 is a labelled scenario, c2 is not projected, budgets are written from P2-0b, K0, K5-0 and E0-0 measurements, product corrected | §3, §9, §11, §13 |
| 5 BLOCK | Harness mismatch: `dup_probe.py:101,107` hashes `MaterialModel._flash` inputs and result/face, not `_bracketed` | Adopted: capture and replay the outer `_flash` on a fresh identical model, counters inside `_bracketed`, inner hashes registered; 80 % and 1.3 x are screening; timing separate from counters; borderline repeats; on/off equality per case; "closures dominate" judged apart from "fallbacks caused it"; any mismatch blocks P2-1 | §4, §9, G-P2a |

**Derived (this amendment), used in §5.1 and §7.1.** F(beta) = sum_p beta_p - sum_i z_i ln e_i with e = A^T beta over the
S components (z_i > 0). -sum_i z_i ln e_i is strictly convex in e, so two minimizers with different e would give a
strictly lower F at their midpoint: every minimizer has the same e, hence the same g_p = 1 - sum_i a_pi z_i / e_i and
the same substitution compositions x_pi = z_i a_pi / e_i. Only beta can move, along the minimizer face. At pi > S a
closure's outcome (a slot's beta <= tau_beta n) is therefore determined when that face is a point (codex's case: then
the closure can convert, so skipping it is a semantics change) and depends on where the RR stops when it is not.

## 1. Problem and scope

Take the decanter (F5: 395.5 s cold, 7909 s at the c2 change) and FB-04 (F1: 343 ms warm, 2.19 s cold) towards the
user's aspirations (X08 about 2 s, FB-04 warm 100 ms) **without a looser check, a narrower case set or a weaker
certificate**, and with every number move registered.

In scope: the PH flash search (P2-a), the c2 anomaly, a compiled core for Peng-Robinson (PR), Rachford-Rice (RR), the
fixed-set solve and the stability-trial minimization, an IAPWS-95 kernel, the FB-04 data path and cold start (P2-d,
P2-e), the identity policy for all of it, the order with P1, work orders and gates.

Out of scope: caches across runs and any quantized or toleranced cache (rejected); P1's design (PERF-plan §5, unchanged
here except the recommendations in §8); the legacy route (F2-F4 equation-oriented solves: only the data path applies);
F6/F7 (other environments); scaling budgets by a speed index; feature work.

## 2. Constraints and invariants

- PERF-plan §2 I1-I8 bind every WO here. I3 (P1 is a proved no-op) extends to every P2 step labelled "no-op" below.
- LINE07 identity rule: no WO changes a released number, hash or replay without the user's authority. P2 **must** move
  some numbers (§6.3); those moves are collected into one move event E1 that needs the user's acceptance (ADR 0079 D4).
- Round-4 rulings (`docs/derivations/F6-X08-round4-rulings.md` §4) are the existing machinery for judging a numerics
  change: the 40-digit RR gate (KKT |g*_p| <= 3(pi+S)eps r*_p, passes <= 20 + 2 Lambda, 0 cap and 0 line-search exits)
  and the phase-log classification of solves: (gamma) |dT|/T <= 1e-10, |d ln x| <= 1e-8, |dN_p| <= 1e-8 N_p + 4e-13
  n/l_p; (alpha') duplicate collapse; (alpha'') corrected base; anything else at a settled result is a STOP. P2 reuses
  it unchanged; no constant there is tuned. The RR gate's registered domain is pi <= S; §7.1 says how pi > S calls are
  judged (amendment).
- One thread (`OMP/OPENBLAS/MKL_NUM_THREADS=1`); the kernels hold the GIL and start no threads.
- "Bitwise" means equal raw 64-bit patterns, NaN sign and payload and the sign of zero included.
- Reference platform: Linux x86-64, glibc libm, numpy dispatching its float64 transcendental ufuncs to libm. **Measured
  on TR09 (this pass, numpy 2.2.4, AVX2+FMA, no AVX512F):** `np.log, exp, sqrt, arccos, cos, cbrt` and `**` (exponents
  2, 3, 1.5) equal Python's `math` (glibc) bit for bit on 200 000 random arguments each, and at batch 1.

## 3. Where the time goes (F5 cold profile, 529 s self time, wp/PERF 8e405f27; pilot cd256)

**Measured, call structure** (pstats `F5-cold1.pstats`, cumulative under cProfile; 8 drum PH flashes + 4 stream-point
PH flashes = 12 `_bracketed` calls, 525.7 s):

| inside `_bracketed` | calls | cum s | share |
| --- | ---: | ---: | ---: |
| `_closure_within_tau_beta` (the tau_beta closure) | 320 (40 per drum flash, 0 at stream points) | 357.5 | 68 % |
| `_tp` at bracket points (stage-wise TP flash) | 425 (44 per drum flash, 73 at stream points) | 130.1 | 25 % |
| in-set fixed-set solve + its test | 324 + 324 | 10.8 + 25.5 | 7 % |

All 8 drum flashes run the bisection to its floor (`hi - lo <= 1e-12 hi`, about 42 steps) and end in the union path.
Cause (from the code, `multiphase.py:1526-1609`, and X08's case: components W, H; the drum outlet sits at T3, "outlet
T within 1e-8 relative of T3", `tests/x08/test_decanter.py:12`): the drum is a **C + 1 invariant point**, three phases
of a binary at fixed P. H_eq(T) jumps at T3, so no bracket ever has one set on both sides; the two-slot in-set solve
(`same` compares model multisets, and every slot is the one PR model) lands on a metastable state every step; its test
returns a witness; the closure stages it and solves **three slots at TP with S = 2 positive components**. There F (the RR
objective) is convex but not strictly (pi > S), the RR takes flat passes towards an arbitrary point of the minimizer
face, and the TP Newton is singular. **Derived:** RR calls 6 663 with 1 225 173 directions (mean 184 passes, cap 500);
`_newton` 3 389 calls against 1 917 `solve_set` calls, so 1 472 fallback restarts; `_at` per `_substitution` 2.28,
consistent with about 1 860 three-slot substitutions. The round-4 RR gate never saw this path (its shadow ran over
tests/f5, f6, t03; the RR docstring calls pi > S unreachable).

**Measured, interpreter overhead** (self time): `CubicPR.evaluate` 127 012 calls at 1.76 ms each unprofiled (pilot),
built from dual `__mul__` 6.35 M x 4.6 us, `__truediv__` 3.05 M, `__sub__` 2.79 M, ufunc reduce 8.04 M, `_dot` 3.81 M,
`np.stack` 2.79 M, `ix_` 2.59 M, `issubdtype` 5.18 M; `ideal_gas` 381 042 calls (3 per evaluate: `ideal_gas_cp` calls
it twice more) at 90 us; `_character` 381 036 at 38 us; one RR pass about 186 us (228 s / 1.225 M) of which `lstsq` 21
us on a matrix of at most 3 x 3. By file: PR 40.6 %, flash 21.9 %, numpy internals 33.8 %, other 3.7 %. **Estimate:**
the floating-point work of one PR point (C = 2, three roots, all derivatives) is a few microseconds in C++, so about
99 % of PR time and nearly all of the numpy-internal time is dispatch overhead on arrays of 1 to 4 elements.

**Product (estimate, corrected by codex point 4):** 8/3 (repeated drum flashes, P1's target) x 3 (closures, 68 % of
bracket time) x 4 to 5 (bisection steps, 42 against 6 to 12) = 32 to 40 x the work of one early-union flash per distinct
state without closures (44f534ba wrote "about 100", an arithmetic error), each operation at about 100 x the cost of
compiled arithmetic. The closures stay (§5.1), so their factor 3 is not removed by an algorithmic step; K2 and K3 take
its cost.

**Outside the solver (measured, pilot split):** F5 cold 2.04 s (import 0.846, store 0.814, registry 0.079, material
0.064, job 0.111, bundle 0.051, rest 0.07). F1 warm 343 ms: job 113, certify.points 60, bundle 42.5, certify.compiled
41.6, solve 41.3, start 15.2, admit 8.1, compile 7.1, bind 6.4, other 6.0, glue 5.6; IAPWS-95 `evaluate_phase` is about
135 of the 158 ms of start + solve + certify (PERF-plan §4, helper route). F1 cold adds import 0.842 and store 0.817.

## 4. The c2 anomaly: the measurement that explains it

**Facts (measured):** c2 (40.0 -> 40.4 mol/s on `n_I_W`) gives start/solve/certify.compiled/certify.points
990/3946/1973/999 s, the 1:4:2:1 pattern of base's drum-flash copies (48/191/95/60 s). So each of the 8 drum flashes
costs about 987 s at c2 against 48 s at base (20.6 x per flash, same flash count). c1 (one ulp) is 1.38 x.

**Two hypotheses, judged separately (codex point 5).** *H-where:* at c2 the pi = S + 1 closures carry the 20 x.
*H-why:* the multiplication is in fallback substitutions inside closures (each `_NotDescentError` adds one
substitution, whose RR runs up to 500 singular passes, up to `_MAX_FALLBACK` = 200 per `solve_set`). Base averages
1 472/320 = 4.6 restarts per closure if every restart is a closure's (derived; not all need be, so P2-0a counts
restarts inside and outside closures); at the same RR call count the 500-pass cap allows only 2.72 x more directions
(codex), so 20 x through H-why needs about 20 x the substitutions.

**The harness (corrected; WO P2-0a, §9).** The pilot's digests are not `_bracketed`'s: `dup_probe.py:101,107`
(`~/.cache/line07/perf/probe/`) hashes `MaterialModel._flash`'s `inputs` (sha256 of their float64 bytes, 16 hex:
base `3d70215a6caeb150`) and its result and face (`digest(res[0])`: base `ea8629f3`). Between `_flash` and
`_bracketed` lie `native_flash`'s conversion to the native target (before) and `_closure` and `implicit_rows`
(after). P2-0a therefore works on the outer call:

1. *Capture* (per case: base, c1, c2): a hook on `MaterialModel._flash` records the first drum flash at the initializer
   (`v2_compiled_run.py:_flash_start`): `point_id`, `inputs` as float64 hex, the case document's digest and the call
   path that built the model; it lets that one flash finish, records dup_probe's input, result and face digests, and
   aborts the run (about 48 s base, 66 s c1, 990 s c2).
2. *Replay*: a new process builds a fresh model the same way (same code, environment and case document) and calls
   `_flash(point_id, inputs)` once. Counters live inside `_bracketed` and below, as count-only wrappers that return the
   wrapped call's own objects. *Inner hashes* are registered at each case's first faithful replay: `_bracketed`'s
   arguments (floats and arrays as float64 hex, the face by its provider's `describe().data_sha256`, spec and opening by
   name) and its return (slots as (model index, root, n as hex), T as hex, sha256 of the records).
3. *Counters* (unchanged list, codex's): per bracket step T bits, end sets (model, root, composition), union size under
   the strict and the greedy matching (§5.2), in-set outcome; per closure: pi and S, substitutions (5 initial +
   fallbacks), Newton steps and backtracks, the substitution or Newton step at which the first original slot is removed
   and the time spent after it, outcome (dropped / failed / retained / None / exception type); restarts inside and
   outside closures; per RR call: pi, S, free set and rank, passes by kind (N, Fl, C), holds, halvings, exit (converged,
   gradient, 500 cap, 60 halvings), KKT residual; `solve_set` and PR calls distinct/total; the first record at which c2
   diverges from base.
4. *Timing runs are separate processes* from counter runs: only a `perf_counter` pair around `_bracketed` and around
   each closure call (overhead calibrated with an empty pair and subtracted). N = 3 per case and configuration, median;
   a median within +-15 % of a threshold below is borderline and gets 3 more runs, reported with the range.
5. *Configurations*, each with outer and inner digests: original; the early exit of §5.1 (by monkeypatch, no source
   change); the skip guard of route (b) (by monkeypatch, measured for OQ-2 only).

**Pre-registered rules** (80 % and 1.3 x are screening thresholds, not proofs):

- *Fidelity:* each case's replay reproduces its capture's outer digests (base: `3d70215a6caeb150` / `ea8629f3`), each
  case independently. Otherwise the harness is wrong, nothing else in P2-0a counts, and P2-1 is blocked.
- *No-op:* early exit on and off give equal outer and inner digests for base, c1 and c2, each independently, and the
  §5.1 shadow battery shows 0 differences. A mismatch blocks P2-1 and goes to the design lane (44f534ba's "P2-1 still
  proceeds" is withdrawn).
- *Adoption of the early exit:* at base the timed share of closure time after the exit point is >= 20 % (§5.1).
- *H-where:* closures take >= 80 % of c2's timed `_bracketed`.
- *H-why:* write the c2/base closure-time ratio as (closures) x (substitutions per closure) x (RR directions per
  substitution) x (time per direction); H-why holds iff the substitutions-per-closure factor carries >= 50 % of the
  logarithm of the ratio. Otherwise the largest factor names the multiplied quantity.
- *Route (b) for the record (OQ-2):* the skip guard's digests against the original's per case, and whether c2 with it is
  <= 1.3 x base with it.

Consequence: no rule of P2 changes on these results. c2 is measured by one sample at every stage (§11 does not project
it). If H-where and H-why both fail, the named quantity goes to the design lane before P2-4 (it may bear on the early
union at c2). If after K3 c2 misses its budget and H-where holds, the closure question returns to the design lane
(OQ-1).

## 5. Algorithmic changes (P2-a; all in the interpreted path, so the oracle carries them)

### 5.1 P2-a1: an early exit from a closure that can no longer convert (no-op by lemma; adopted on measurement)

**Withdrawn (codex point 1):** 44f534ba's rule "return `None` when `len(slots) + 1 > S`" and its proof. pi > S makes
the RR Hessian rank-deficient; it does not make the constrained minimum nonunique (codex's case above: a unique minimum
with slot 3 strictly excluded), so a staged slot can be dropped by tau_beta before any singular Newton and the closure
can convert. Zero conversions in F5 is corpus evidence, not a proof.

**Decision: route (a) in its only proved form; route (b) is not proposed.**

- *(b) Skip the closure at pi > S.* Where the RR minimum is unique (the derived note above) the closure is well defined
  and can convert, so skipping it changes phase semantics: a noise witness at an invariant point that converts today
  would make the in-set attempt fail, and at the end union or `_spec_bracket` could turn a settled result into a
  refusal. Its gain is interpreted-path time only: at K3 a closure is one K3a call of about 3 ms (**estimate**: about
  4 000 RR directions x 0.2-0.5 us plus about 270 PR points x 5 us per closure, from §3's totals over 320 closures),
  and after P2-4 an F5 run makes about 18-36 closures, so about 0.05-0.1 s. Not worth a semantics change against the
  user's "never bought with ... a weaker certificate". P2-0a records its shadow difference count as a fact (OQ-2).
- *(a) Early exit.* `solve_set` gains an optional keyword `abandon` (a frozenset of labels; empty by default, which is
  today's function bit for bit). After each `_substitution` and after each `_VanishedError` removal, if a label in
  `abandon` is no longer among the slots, `solve_set` raises a private `_Abandoned`. `_closure_within_tau_beta` passes
  `abandon = {s.phase for s in slots}` (the original slots' labels) and returns `None` on `_Abandoned`. The three call
  sites are unchanged.

**Lemma (a sufficient condition for nonconversion).** (L1) Inside `solve_set` the label set only shrinks: slots leave
by `_substitution`'s beta <= tau_beta n rule or by `_VanishedError` (`multiphase.py:556-564`); `_newton`'s return,
`_NotDescentError.slots` and `replace(..., n=...)` keep labels; nothing adds a slot (the `incipient` branch is not
reached from a closure). (L2) The closure returns non-`None` only if `{s.phase for s in solved} == {s.phase for s in
slots}` (`multiphase.py:1150`); the staged label is fresh (`_next`). So once an original label is removed, the closure
returns `None` whatever the rest of the solve does, provided the rest returns or raises `FlashError`. The one exception:
after the exit point a non-`FlashError` exception can escape `solve_set` today (on main, `np.linalg.solve` at
`multiphase.py:779` raises an uncaught `LinAlgError` on an exactly singular Jacobian); there today's flash ends in an
unhandled internal error and the early exit would return `None` instead. The shadow counts that case as a changed
exception; any hit is a STOP (OQ-16), never absorbed. L1 is the P2-1 engineer's obligation: verified by reading
`solve_set`, `_substitution`, `_newton` (file:line in `docs/PERF_DECISIONS.md`) and asserted in the shadow (no label
set grows inside any `solve_set` call of the corpus).

Side effects: the abandoned remainder only evaluates PR, whose values are equal on a hit or a miss of P1-2's exact store
(I1); work counts move (I7: PERF-2's counts re-pinned with cause). Any other side effect the engineer finds (a counter
feeding a record, certificate or provenance field) is a STOP.

**Adoption rule (pre-registered, for simplicity).** The early exit adds a parameter to `solve_set` and to K3a's
interface for good, so it lands only if P2-0a measures at base that the time after the exit point is >= 20 % of all
closure time. Otherwise P2-1 is `ideal_gas` once only and the closure stays exactly as today. Expected small: 4.6
restarts per closure suggest the original slot vanishes after the singular phase, not before it. Default while P2-0a is
pending: not adopted.

**Shadow battery** (codex point 1; P2-0a; the same battery counts route (b)'s differences). At all three call sites
(`_bracketed` in-set, `_bracketed` end union, `_spec_bracket`) the original closure runs to completion beside the
early-exit version, and their return values, records, exception types and messages are compared, on:
tests/f5, tests/f6, tests/test_t03_phase*, tests/x08 and the P0 fixtures; the decanter's drum face with closures called
directly at T = T3 (1 +- 10^-k), k = 4, 6, 8, 10, 12, on the two-slot sets and witnesses the in-set solve produces there
(T3 from the base drum flash's solved T); witnesses near tau: cases whose staged slot ends with beta within a factor 10
of TAU_BETA n on either side (a feed amount bisected); trace feeds (one z_i in {1e-12, 1e-100, 1e-300}, so S changes at
the trace); witnesses from each root (liquid and vapour trials) and both trial orders (`reverse`). Per site: returns,
records, exceptions, label-set growth. Acceptance: 0 differences for the early exit; any difference is a STOP to the
design lane.

Tests that hold it (if adopted): the I3 battery bitwise; `abandon` empty gives today's `solve_set` bitwise; a
constructed case in which an original slot vanishes during the closure solve asserts `_Abandoned` and `None` (spy on the
skipped work); the round-3 D1 tests (a trace witness at pi <= S still converts) stay green.

### 5.2 P2-a2: early union at a C + 1 set change (registered move)

Rule, in `_bracketed` only (PH, PS; `_spec_bracket` refuses set changes at an interior spec and stays as is), and not
when an `opening` is given (that mode keeps today's semantics). At each bracket `[lo, hi]` not yet tried for a union,
after today's in-set attempt (unchanged, same order):

1. Form the greedy union: match slots of `s_hi` to slots of `s_lo` one to one, same model and same root, closest pairs
   first by max |x_u - x_s| (ties: lower `s_lo` index, then lower `s_hi` index; the `_relabels` pattern); take `s_lo`'s
   slot for a matched pair; append each unmatched `s_hi` slot under `_next(union, model)`.
2. Attempt only if the ends differ under today's strict union rule (TAU_COMP) and the greedy union has exactly S + 1
   slots (the invariant-point signature at fixed P: F = C - pi + 1 = 0).
3. `t0 = 0.5 (lo + hi)`; `_lever` amounts; `solve_set(face, union, z, p, t0, form, target)`.
4. Accept iff: no `FlashError`; `len(slots) == len(union)` (no slot vanished); `lo <= t <= hi`; `_test` gives no
   witness. The early path never runs a closure: with a witness the bracket is marked tried and bisection continues, and
   the end path keeps its closure as today (§5.1). Record exactly as the end path does: `set change at [lo, hi] K:
   union of N slots`. Otherwise mark the bracket tried and bisect as today.

The end-of-bisection path is untouched, so a failed attempt only costs one fixed-set solve; no settled result can turn
into a refusal. **Expected, not proved (codex point 1):** at fixed P, H_eq(T) is monotone and the stable equilibrium at
each T is unique off degenerate points, so a converged, all-slots-present union that passes the stability test inside
the bracket is expected to be the solution the end path reaches, differing by Newton's stopping point, which (gamma)
bounds. The test is a finite trial set, local evidence only; it does not prove global uniqueness. The evidence is
therefore a **full-path shadow**: at every accepted early union in the corpus and the battery below, today's path runs
to its end in the same process (early union disabled) and the two results are compared: (gamma), every discrete field
equal (sets, models, roots, labels, statuses, other records); only the bracket bounds in the `set change` record may
differ, and they are E1's listed move. Any other difference is a STOP. Expected bisection steps on the drum: 6 to 12
instead of about 42 (**estimate**; P2-0a's trace gives the step at which the greedy union first converges; the
acceptance bound is written from it before P2-4 runs).

Tests: X08 decanter within (gamma) with every discrete field equal and bracket steps <= the P2-0a bound; the same
drum as a PS flash (S target from the PH solution) and a pure-component PR PS flash at saturation (the rule applies to
PS in `_bracketed`); a pure-component PR PH flash at saturation (C = 1, L + V at T_sat is the same C + 1 jump) within
(gamma) and <= 10 steps; competing branches: every corpus bracket whose ends admit two different unions (counted by
P2-0a's trace) and a constructed case in which the greedy union differs from the strict one; greedy ties and
permutations: the decanter's end sets in all 6 slot orders and a constructed pair of ends with exactly equal
max |x_u - x_s| (results equal across orders; ties resolved by the stated index rule); kink cases (bubble or dew point
near T*, union <= S) bitwise unchanged; a wide box where early unions fail still ends equal to today's within (gamma);
SYN-001-A02-355-dew-guess-377 and the round-4 suites in the phase log, 0 STOP; the full-path shadow above at every
accepted early union.

### 5.3 Rejected or deferred algorithmic candidates

- **Warm-started TP flashes at bracket points.** Makes a bracket point's set depend on the path (hysteresis), against
  D1's cold TP per point; generic PH flashes need about 3 TP flashes anyway (stream points: 18 per flash, 3 % of F5).
  Rejected for this round.
- **P2-c batching as a separate step.** Its measured 53 x at batch 64 amortizes interpreter overhead, which K1 removes;
  inside K3 the trial phases are evaluated natively. The kernel keeps batch-N calls bitwise per point. Dropped; saving
  forgone after K1: below 1 % of F5 (**estimate**).
- **RR at pi > S.** Reached in every closure at pi > S (they stay, §5.1) and in union solves' fallback substitutions;
  the RR docstring's "unreachable" is wrong and P2-1 corrects it. Its algorithm is not changed beyond M-RR; P2-0a counts
  its calls and exits and G-E1 judges them by §7.1's pi > S criteria.

## 6. The compiled core

### 6.1 Decision and rejected alternatives

C++17 with nanobind (>= 2.0), scikit-build-core (>= 0.8), CMake: the joint position (codex PERF-REV-3) and the user's
wish to align with Peclet. Rejected: Numba (cold JIT of seconds per process breaks the cold budgets; an on-disk JIT
cache is a cross-run artefact), Rust/PyO3 (a second toolchain, no alignment), casadi code generation (no root selection
or branching, a generator in the build, operation order not the oracle's), pure-numpy batching (serial search limits
batches to 2 to 6 points: at most about 3 x), hand-derived analytic PR derivatives (fewer flops, but different rounding
from the oracle, so a permanent tolerance comparison; the C++ dual costs microseconds against a Python wrapper of tens
of microseconds, so the saving would be invisible). Cython under setuptools stays the fallback if Step 0 fails (§6.6).

### 6.2 Kernels and boundary

| kernel | content | one native call per | oracle |
| --- | --- | --- | --- |
| K1 | PR `evaluate`: a C++ dual type with `_Dual`'s operation order, `cubic_roots`, `ideal_gas` (once), `_character`, `_split` | `CubicPR.evaluate` call (batch N >= 1) | `methods/cubic_pr.py` |
| K2 | `_rachford_rice` with `_rr_direction`, `_rr_newton`; `_substitution` (uses K1's core directly) | RR call; substitution | `phase/multiphase.py` after P2-2 |
| K3a | `solve_set`: substitutions, `_newton` with `system` for every form, line search, fallbacks, vanish handling | fixed-set solve | after P2-3 |
| K3b | the stability test's trial minimizations (`phase/trials.py`) | trial set of one test | after P2-3 |
| K5 | IAPWS-95 residual jet, `_pressure` density solve, `_saturation` (`thermo/iapws95.py`) | `evaluate_phase` | as is, or after a determinism move (OQ-7) |
| K4 | the stage-wise TP controller and the PH bracket | flash | **conditional**, §6.5 |

Phase decisions stay in Python: the stage-wise loop, staging, `_merge`, root switches, the bracket, closures, labels,
`order`, records and every error text. A native call returns structured data (slots as (model index, root, n), T or P,
residual, iterations, removal records as (kind, slot index, value)); Python renders records and raises `FlashError`
with today's message text, so strings cannot drift.

Departure from codex's "one native call per supported flash" (accepted by codex, PERF-P2D-1 point 2), argued with
numbers: after P2-4 a drum PH flash makes about 6 to 12 bracket TP flashes of about 15 native calls each, as many in-set
solves and as many closures (one K3a call each; the closures stay, §5.1), about 110 to 200 native calls (**estimate**
from the per-flash counts in §3 scaled by the step reduction). At 20 to 50 us of Python controller work per call that is
2 to 10 ms per drum PH flash. After P1, F5 makes 3 drum and 4 stream PH flashes if P1 leaves the stream flashes
unchanged (codex; 44f534ba counted 12, the pre-P1 number), so about 20 to 60 ms per F5 run. These are estimates: P2-0b
measures the post-P1 flash and call counts and the controller's self time, and K0 the crossing and marshalling cost;
K4's trigger (§6.5) reads those numbers. Porting the controller would duplicate about 1 000 lines of phase semantics in
C++ and make phase decisions uninspectable to save at most that. Codex's own staging ("fixed-set/closure and the
driver, as measured") allows this.

Face plumbing: `PhaseModelEvaluator` gains an optional `native_handle()` (None by default). `CubicPR` returns its handle;
P1-2's reuse proxy and composed providers forward it. K2/K3 run natively only when every phase model of the face has a
handle; otherwise the Python path runs (IAPWS faces, ideal models, mixtures with delegated models).

### 6.3 Data layout

- Handle (built once per `CubicPR` from its own float64 arrays, copied bit for bit): `sqrt_ac`, `b`, `kappa`, `tc`
  (C each), `one_minus_k` (C x C, row-major), `cp` (C x 5), `mass` (C), and the module constants it needs, passed in
  from Python (single source; the kernel has no copy of `R`, `OMEGA_A`, `TAU_BETA`, `SS_STEPS`, `_MAX_NEWTON`, ...).
  A grow-only workspace in the handle: no heap allocation per call in steady state.
- K1 output: one C-contiguous float64 buffer allocated by the Python wrapper (`np.empty`), filled in place; the
  `PhaseModelValues` fields are views with today's shapes: `ln_phi` value/dT/dP (3, N, C) and dn (3, N, C, C); `h, s,
  v, rho` value/dT/dP (3, N) and dn (3, N, C); `character` (3, N); `present` from a uint8 view. Field-major, then root,
  then point, so every view is contiguous and no copy is made (asserted: the view's data pointer lies in the buffer).
  Views are set `writeable = False` (I6).
- Inputs are taken as `nb::ndarray<const double, nb::c_contig>`; a non-contiguous or non-float64 input is converted
  in Python before the call (today's `np.asarray(..., dtype=float)` already does it).
- Per point, the kernel computes independently (no cross-point reduction), so batch N equals N single calls bitwise.

### 6.4 Floating-point contract

GCC and Clang: `-O2 -ffp-contract=off`, no `-ffast-math`, no `-march`/`-mfma`; Apple Clang the same (its default is
`-ffp-contract=on`); aarch64 GCC needs the flag most (it contracts by default). MSVC: `/O2 /fp:precise`, never
`/fp:fast` or `/fp:contract`. No FTZ/DAZ. Transcendentals only through the platform libm (`std::log, exp, pow, acos,
cos, cbrt, sqrt`) at exactly the oracle's call sites, with numpy's fast paths mirrored where the oracle hits them
(`x**2` as `x*x`; `x**3` and `x**1.5` as `pow`; Python-float `**` as `pow`). No BLAS, no LAPACK, no OpenMP, no
threads. The module exports `fp_selftest(a, b, c)` returning `a*b + c` from runtime arguments: with a = 1 + 2^-27,
b = 1 - 2^-27, c = -1 it returns 0.0 unfused and -2^-54 fused; and a subnormal probe (2^-1022 / 2 == 2^-1023). A test
on every leg asserts both before any differential test runs.

### 6.5 K4 trigger

Design K4 only if, after K3, a budgeted fixture misses its budget and its controller cost C (time in `multiphase.py`,
`stability.py`, `order.py`, `labels.py` excluding the native calls' own time, plus the native call count times K0's
measured crossing and marshalling cost per call) satisfies C >= 25 % of that fixture's median **or** C >= the gap
(median minus budget): in the second case a native controller could close the gap even below 25 % (codex point 2).
Default threshold 25 % (preference, OQ-11).

### 6.6 Packaging (Step 0, WO K0)

Default (ADR 0079 D2): a **separate distribution** in this repository, `native/` (its own `pyproject.toml` on
scikit-build-core, `CMakeLists.txt`, `src/*.cpp`, Python package `openflowsheet_native`), released from the same tag at
the same version. OFS stays a pure `py3-none-any` setuptools wheel, so `scripts/t08_dist.py` (setuptools package data,
isolated install, direct hook calls), the `_data` symlink (`pyproject.toml:86`), CI's cross-architecture reuse of one
pure wheel (`ci.yml:684`) and `release.yml:181` stay untouched. OFS depends on `openflowsheet-native==<same version>`
under platform markers for the four CI platforms; elsewhere the interpreted path runs. Stable ABI (nanobind
`STABLE_ABI`, `wheel.py-api = "cp312"`) if Step 0 confirms it, so one wheel per platform covers Python >= 3.13.
Rejected default: migrating OFS itself to scikit-build-core (breaks the four items above; chosen only if the separate
distribution fails a Step-0 criterion). Fallback: setuptools + Cython in the same separate layout.

Version skew: OFS commits `KERNEL_SOURCE_SHA256` (sha256 over `native/src/**` and `native/CMakeLists.txt`, generator
with `--check`); the module exports the same constant from its build. Backend selection `OFS_KERNEL` = `auto`
(default: native if importable, the hash matches and the kernel is qualified on this platform (§7.8), else reference), `native` (unavailable or mismatched: an error,
never a silent fallback), `reference`. The backend and the kernel hash are recorded in the run's provenance next to the
numerical environment it already records (fact to locate, OQ-5); they do not enter `model_version`, because on the
reference platform the backends give equal bits (§7) and elsewhere the platform already differs.

## 7. Numerics and identity

**Policy: every number move happens once, in the interpreted oracle, judged by the round-4 machinery; every kernel is a
faithful port that is bitwise equal to the oracle on the reference platform.**

1. Moves (E1, one event): P2-2 (M-RR), P2-3 (M-LA), P2-4 (a2). Each its own commit, each classified separately by the
   phase log against its parent ((gamma)/(alpha')/(alpha''), 0 STOP) and, for M-RR, the 40-digit RR gate on every
   shadow call; **and** the E1 head classified once more, cumulatively, against the pre-E1 commit (P2-1's merge), with
   the counts per class reported per commit and cumulative, 0 STOP in each (codex point 3; the card cites the
   cumulative table). **RR gate domain.** Round 4's criteria (KKT |g*_p| <= 3(pi+S) eps r*_p, passes <= 20 + 2 Lambda,
   0 cap and 0 line-search exits) were registered on calls with pi <= S (its shadow never saw pi > S) and apply to those
   calls unchanged. Calls with pi > S (every closure, union fallbacks) lie outside that domain and today reach the
   500-pass cap (derived, §3: mean 184 passes); they are judged by: the KKT criterion on e and g (unique even where beta
   is not, the derived note at the top) against the 40-digit reference at every non-cap exit; exits by kind counted
   old against new and listed; and every closure's outcome (return, record, exception) equal old against new, a
   difference being a STOP (risk R-6). One re-take (P2-5) after the user accepts E1: X08 pins, PERF-2 counts, `compiler_sha256` old -> new in
   `docs/PERF_DECISIONS.md`, served digests by the `without_<pkg>` pattern, F0 rows that move (M2/M4/M5 only; M7's
   replay verdicts must not change, else STOP). FB-04's G17 strings are expected not to move (IAPWS face).
2. No-ops: P2-1, K1, K2, K3a, K3b, K5 (if OQ-7 holds), J1, E0. Each proves I3 bitwise; K-stages additionally prove
   `OFS_KERNEL=native` equal to `reference` on every digest, on the recorded reference fingerprint (§7.6a).
3. Why bitwise is reachable: the oracle's PR uses only IEEE basic operations, `_dot`'s explicit order and libm
   transcendentals (measured equal to numpy on TR09, §2). Its RR and Newton use BLAS (`@`, `norm`) and LAPACK
   (`lstsq`, `solve`, `eigh`, `eigvalsh`) whose order no kernel can reproduce. M-RR and M-LA therefore replace them in
   the oracle by explicit-order code first (precedent: `_dot`, DECISION F4-WO5b-3), which also removes the BLAS-kernel
   dependence from flash numerics (A4, I8). Rule for every region a kernel ports: no `@`, `np.dot`, `np.einsum`,
   `np.sum`, `np.nansum`, `np.linalg.*`, builtin `sum` over Python floats (compensated since 3.12), `math.fsum`,
   `math.hypot`; a lint test enforces it per ported function. If K1's lint finds an implicit reduction in `cubic_pr.py`,
   STOP to the design lane.
4. M-RR specification: `e_i = sum_p beta_p a_pi`, `r_p = sum_i a_pi (z_i/e_i)`, `w_i = z_i/(e_i e_i)`, `h_pq =
   sum_i (a_pi w_i) a_qi` for p <= q with `h_qp = h_pq` (exactly symmetric), objective `sum_p beta_p - sum_i z_i ln
   e_i`, every sum left to right in index order starting from the first term. `_rr_newton`'s `lstsq(M, b, rcond=1e-14)`
   becomes the pseudo-inverse through a cyclic Jacobi eigendecomposition of the symmetric scaled M (k x k): row-cyclic
   sweeps over p < q, rotation by Golub-Van Loan 8.5.2 (tau = (m_qq - m_pp)/(2 m_pq), t = sign(tau)/(|tau| +
   sqrt(1 + tau^2)) with sign(0) = +1, c = 1/sqrt(1 + t^2), s = t c), skip when m_pq == 0, stop when the sum of
   squared off-diagonals <= (eps ||M||_F)^2 or after 30 sweeps (then `FlashError`, expected never); keep eigenpairs with
   |lambda_j| > 1e-14 max |lambda| (dgelsd's rule, singular values of a symmetric matrix being |lambda|); x =
   sum_j v_j (v_j . b)/lambda_j over kept j in index order. Falsifier pass counts (F1-F4 of round 4) count the new
   solver's calls instead of `lstsq`'s.
5. M-LA specification (inside K3's scope only): `np.linalg.solve` -> LU with partial pivoting (column k: pivot = first
   row of maximal |a_ik|, i >= k; physical row swap; exact-zero pivot raises the same `LinAlgError` path as today),
   forward then back substitution in index order; `np.linalg.norm(r)` -> sqrt of the left-to-right sum of squares;
   `eigh`, `eigvalsh` -> the M-RR Jacobi with eigenvalues sorted ascending (LAPACK's order; ties by index); `@` and
   `sum(...@...)` -> explicit loops. `_lever` and `_rescale` (`lstsq`, Python controller, not ported) stay as they are.
6. Kernel vs oracle tolerance (amended, codex point 3).
   a. **Reference environment: zero** (bitwise) at the PR, RR, fixed-set and trial levels and on every full-solve
      digest, claimed only for a recorded **fingerprint**: platform tag, glibc version, numpy version and its active
      CPU dispatch targets, the kernel's compiler, version and flags, `KERNEL_SOURCE_SHA256`. G-K's evidence records
      the fingerprint it ran on; the claim does not extend to another fingerprint (another glibc, AVX-512 dispatch)
      without a G-K run there, and until then 6b applies there. On the x86-64 leg the differential runs twice: with
      `NPY_DISABLE_CPU_FEATURES` for the AVX-512 groups when the runner has them (bitwise; OQ-4), and with numpy's
      default dispatch, the shipped default (bitwise if the fingerprint equals the reference, else 6b).
   b. **Other legs** (macOS arm64, Windows, Linux aarch64) and other fingerprints: every PR field compared as
      |k - o| <= 2^-40 max(|k|, |o|, s_f), with the field scale s_f = 1 for `ln_phi`, R T for h, R for s, |v| for v,
      |rho| for rho, and for a derivative its field's scale divided by T, P or n (the point's total amount) for d/dT,
      d/dP, d/dn. The floor 1 makes `ln_phi`'s comparison absolute below |ln_phi| = 1: 44f534ba's "absolute for ln_phi"
      exception is now this one uniform rule, and ADR 0079 D4.3 says the same. Presence, root count, `character` and
      NaN pattern equal everywhere; flash results within (gamma) with every discrete field equal; (gamma) is round 4's
      bound for two correct stopping points of the same Newton.
   c. **2^-40 is an empirical gate, not a proof.** No universal 1-ulp bound holds for every platform's libm; 2 ulp x 20
      transcendental results x 100 cancellation is already 8.9e-13, at 2^-40 = 9.1e-13; conditioning is unbounded near
      a zero and at coalescence. 44f534ba's argument (about 20 results per output, cancellation <= about 100 for the
      liquids seen) is a rationale only. The measured maximum of |k - o| / max(|k|, |o|, s_f) per field and leg is
      reported. A miss is a STOP to the design lane, never a tolerance change.
   d. **Near zero and near coalescence: checked, not masked.** States where a field is below its scale (|value| < s_f)
      and states in the near-coalescing zone (normalized cubic slope |f_z|/(3z^2 + |2 c2 z| + |c1|) < 1e-6, or
      |cos_arg| > 1 - 1e-6) are compared on every leg with an independent high-precision evaluation: a separate
      closed-form PR implementation in 50-digit mpmath (not the dual code), derivatives by mpmath differentiation, at
      the same (T, P, n) and root branch. Criteria: the kernel's error <= max(4 x the oracle's error on the same leg,
      2^-40 s_f); the cubic residual at every returned root |f(Z)| <= 16 eps (|Z|^3 + |c2| Z^2 + |c1| |Z| + |c0|), for
      kernel and oracle. Corpus: the 50 near-coalescing families x 2001 ulp offsets and every near-zero state of the
      archived and random corpora.
   e. **Real builds tested** (Windows MSVC, macOS arm64, Linux aarch64, x86-64): the K-gates run the built wheels on
      their own runners and include: the Jacobi rank decisions of M-RR and M-LA (the kept-eigenpair count) equal oracle
      against kernel on every shadow call, a flip being a discrete difference (STOP); exact ties (LU pivot columns with
      equal |a_ik|; equal eigenvalues, ordered by index); subnormal inputs (z and n entries from 2^-1074 to 2^-1022);
      runtime contraction (`fp_selftest` and a K1 probe whose fused and unfused results differ, from runtime
      arguments); numpy's default dispatch.
7. Cross-platform pins: bitwise pins stay reference-platform only (as F0 M4 today); the four legs judge outcomes, check
   results and the tolerances above.
8. **Qualification and shipped defaults** (codex point 3). A committed table `native/qualified.toml` (platform tag x
   kernel -> qualified, with the `KERNEL_SOURCE_SHA256` and the CI run that qualified it; outside the hashed sources)
   is compiled into each wheel; the module exports `QUALIFIED`. `OFS_KERNEL=auto` runs a kernel natively only where it
   is qualified on that platform at that hash, else the reference path; `native` forces it (tests only; recorded in
   provenance). A leg that misses a G-K item stays on the reference path until the design lane rules: no silent
   tolerance relaxation. The full numerical suites also run with the shipped defaults (`OFS_KERNEL=auto`, numpy's
   default dispatch) on every leg, beside the forced `native` and `reference` runs.

## 8. Order with P1

P1 (PERF-2 to PERF-6) goes first and stays bit-identical. P2-0a is measurement only and may run beside it; P2-0b runs at the P1 head.

| P1 item | after P2 | recommendation | saving forgone if dropped (estimate) |
| --- | --- | --- | --- |
| P1-1 flash reuse in one model (8 -> 3 drum flashes) | not moot (flash count) | keep | 5/8 of flash time at any speed |
| P1-2 PR reuse in one flash | moot inside K3a/K3b (calls never cross the proxy) | keep now; retire at K3 if its measured saving < 5 % of F5 | about 16 s per drum flash until K1 (48 -> 32 s) |
| P1-3 verifier bookkeeping once | not moot | keep | S1 linearity |
| P1-4 one store per process | not moot (E0 builds on it) | keep | 0.76-0.80 s per replay |
| P1-5 verifier-internal reuse (M1) | not moot | keep | about 32 s of F5 now |
| P1-6 IAPWS exact cache | moot after K5 (0.5 ms -> about 20 us per call; dedup then saves about 2 ms) | **defer PERF-5 until Step 0 decides**; run it if K5 is not approved | about 60 ms of F1 warm meanwhile |

Verifier independence (I2, M2 recomputation) is untouched by every P2 step.

## 9. Work orders (each about 150k context; Opus = build lane numerics, Sonnet = bounded; one `reviewer` pass per package)

Branch `wp/PERF-P2` from `main` after P1 merges (P2-0a runs earlier in a detached worktree at the P0 SHA); kernels on
`wp/PERF-K`. Speed numbers marked "scenario" come from §11 and are recomputed from P2-0b before the budget card. Decisions in `docs/PERF_DECISIONS.md`. Every WO's acceptance includes F0 and the surface suites
(LINE07_RULES), and identity items are pass/fail; a speed number "expected" is reported, and a miss beyond the upper
estimate x 1.5 goes to the design lane with its three largest exclusive boundaries.

| WO | lane | content | depends | acceptance |
| --- | --- | --- | --- | --- |
| P2-0a | Opus | c2 diagnosis with the corrected harness (§4): outer `_flash` capture and replay on a fresh model per case, inner `_bracketed` hashes registered, counters inside `_bracketed`, separate timing runs, configurations original / early exit / skip guard; the §5.1 shadow battery at all three sites; bracket trace with greedy-union sizes and competing unions; RR exits split pi <= S / pi > S; census of exception types escaping `solve_set` (OQ-16) | none (P0 SHA) | fidelity per case (base `3d70215a6caeb150` / `ea8629f3`); early exit on/off digests equal per case; battery differences counted; every §4 rule evaluated and written; `evidence/PERF/<sha12>/p2-0a/` |
| P2-0b | Opus | post-P1 measurement at the P1 head (after PERF-6), codex points 2 and 4: flash count by kind (drum, stream); per flash the PR, RR, `solve_set`, trial and closure calls; the closure share after P1's reuse; controller self time excluding the functions K1-K3 replace; non-flash time inside start, solve and certify; per-boundary residual outside the PH flashes | P1 merged | tables in evidence; §11's scenario recomputed from them; no code |
| P2-1 | Opus | `ideal_gas` once per `evaluate` (bit-identical); the §5.1 early exit only if §4's adoption rule holds; the RR docstring's "pi > S unreachable" corrected | PERF-2; P2-0a fidelity and no-op rules met | G-P2a; only `compiler_sha256` moves (registered); PERF-2 counts re-pinned with cause; F5 cold N = 3 median expected 97-100 s (scenario); c2 one sample, reported |
| P2-2 | Opus | M-RR (§7.4) | P2-1 | round-4 RR gate on every pi <= S shadow call over tests/f5, f6, t03_phase*, x08 and P0 fixtures: 0 exceptions, 0 cap and 0 line-search exits, passes <= 20 + 2 Lambda; pi > S calls by §7.1 (KKT on e and g at non-cap exits, exits listed, every closure outcome equal); falsifiers F1-F4; phase log 0 STOP |
| P2-3 | Opus | M-LA (§7.5) and the lint test | P2-2 | phase log 0 STOP; lint green on the K2/K3 regions; `test_k03_newton` 767 passed |
| P2-4 | Opus | a2 (§5.2) with its tests and the full-path shadow; bound from P2-0a's trace | P2-0a, P2-1 | §5.2 tests incl. PS, competing branches, ties and permutations; full-path shadow at every accepted early union; phase log 0 STOP; F5 cold expected 25-45 s (scenario) |
| E1 card | orchestrator | the move event to the user (§13), with the per-commit and cumulative classification tables | G-E1 | signed card |
| P2-5 | Sonnet | the one re-take (§7.1) | E1 signed | F0 PASS against the re-recorded rows; only listed rows moved; surface suites; registry `--check` |
| K0 | Opus | Step 0 (§6.6): `native/` with `fp_selftest`, a K1 seed (`cubic_roots`, `_dot`), build config, cibuildwheel matrix (Peclet flow's config as the template), OFS dependency and `OFS_KERNEL`; CI: kernel wheel per leg, self-test, seed bitwise differential, reference-only install, install from the unpacked sdist, `t08_dist.py` and resource byte parity unchanged, release dry run of both distributions | ADR 0079 Step 0 authorized | all items green on four legs; no-op call <= 1 us median (10^6 calls); a structured return (3 slots of C = 2, 4 removal records) measured, <= 5 us median expected (a miss goes to the design lane); zero-copy asserted; wheel <= 2 MB; module import <= 10 ms; CI wall delta recorded |
| K1 | Opus | PR kernel (§6.2-6.4) behind `OFS_KERNEL` | K0, P2-1 | bitwise on the reference fingerprint over >= 10^5 archived states (captured from the suites and P0 fixtures), 10^6 random states (traces 1e-300, zeros, subnormals), 50 near-coalescing families x 2001 ulp offsets, batch-64 vs single; all full-solve digests native == reference; other legs and fingerprints §7.6 b-e incl. the high-precision check; qualification table entries (§7.8); evaluate <= 30 us median incl. wrapper; F5 expected 13-23 s after P2-4 (scenario) |
| K2 | Opus | RR + substitution kernel | K1, P2-2 | bitwise over every shadow RR call (pi <= S and pi > S) and F1-F4; Jacobi rank decisions equal on every leg; solves bitwise; RR call <= 3 us median; F5 expected 3-4.5 s (scenario) |
| K3a | Opus | fixed-set solve kernel, all forms | K2, P2-3 | bitwise over every shadow `solve_set` call (closures included); solves bitwise; K3 self time and crossing time per flash reported; F5 expected 2.5-3.5 s with K3b (scenario, codex point 4: not established until P2-0b and K0) |
| K3b | Opus | trial-minimization kernel | K3a | bitwise over every shadow test; solves bitwise |
| K5-0 | Opus | K5 pilot (codex point 4): port the IAPWS-95 residual jet only; bitwise over 10^4 captured states; time per call; with J0's call counts it gives the K5 row | K0 | numbers in evidence; pilot code need not merge |
| K5 | Opus | IAPWS-95 kernel | K5-0 (and an oracle move first if OQ-7) | bitwise over captured states and suites; FB-04 G17 strings equal; F1 warm expected from K5-0 (scenario 205-220 ms without PERF-5) |
| J0 | Sonnet | F1 warm profile at the P1 head with sub-boundaries inside `job` and `bundle` (transactions and commits per job, validations by schema, canonicalizations per object); E0-0, the cold-start pilot: `python -X importtime` table, store open split (read and hash, YAML parse, object build), libyaml parse time of the same store by a probe script | P1 | tables in evidence; no code |
| J1 | Opus | data path (§10.2) | J0 | I3 battery bitwise; F1 warm against the G-D threshold written from J0 |
| E0 | Opus | cold start (§10.3) | PERF-4, J0 (E0-0) | every store record's canonical bytes equal before/after; F0, replay suites; F1 and F5 cold against the G-D thresholds written from E0-0 (scenario 0.65-0.9 s and 1.2-2.0 s) |
| K4 | design lane | only on the §6.5 trigger | K3b | a design note first |
| REV | `reviewer` | one pass per package (P2 algorithmic; kernels; data path) | each package | review record |

## 10. FB-04 (F1): the data path to 100 ms

### 10.1 Split and the arithmetic of the aim

Warm 343 ms (measured) = solver 158 (IAPWS about 135) + data path 189 (job 113, bundle 42.5, admit 8, compile 7, bind
6.4, other 6, glue 5.6). K5 takes the solver to about 20-25 ms (**estimate**: 260 `evaluate_phase` calls at about 20 us
each, plus about 20 ms of remaining Python). 100 ms then needs the data path at <= 75-80 ms, a 58 % cut that no
measurement yet supports. **The 100 ms aim is therefore not promised by this design; J0 decides whether it is
reachable.** Cold and warm get separate budget rows (codex).

### 10.2 J1 rules (decided; their savings are estimates until J0)

- **Hash once per immutable document.** Canonical bytes and sha256 are computed once per immutable document object and
  carried with it (memo on the object by identity, within one request; never keyed by content, never across runs).
  Cold-profile evidence: `canonical_json` 1 599 calls, `document_sha256` 282 calls (196 ms cum, cold).
- **Every validation stays; validators are compiled once per process** (per schema id; a validator object is pure).
  Moving or removing a validation is a design-lane ruling, never a build-lane choice ("no looser check"). Cold evidence:
  `sorted(iter_errors)` 177 calls, 614 ms cum including validator construction.
- **sqlite: fewer transactions, same durable points.** Writes between two lifecycle states that recovery relies on go
  in one transaction; every such state keeps its own commit; no PRAGMA change (journal mode and `synchronous` are a
  durability contract: design-lane ruling if J0 shows they dominate). Cold evidence: `store.writing` 22 transactions,
  73 ms, about 3.3 ms each (fsync-bound).
- Bundle: the same two rules; measured after J0.

### 10.3 E0, cold start (P2-e)

- **YAML through libyaml** (`yaml.CSafeLoader` when present, else `SafeLoader`): proof by equal canonical bytes of every
  parsed record in the store. The constructors stay Python, so the objects are the same.
- **Lazy store by digest:** at open, read and hash every record's raw bytes (integrity stays eager, no parse), build
  the digest index; parse a record on first read. A record whose bytes do not match fails at open, as today.
- **Imports:** `python -X importtime` decides; defer heavy modules (jsonschema, yaml, schema compilation, optional
  solver stacks) to first use. Expected import 0.85 -> 0.35-0.5 s, store 0.81 -> 0.05-0.1 s (**estimates**).

## 11. Stage table: a scenario, not a budget (medians; F5 cold includes about 2.0 s outside the solver until E0)

**Scenario (codex point 4).** Every row after P0 is an estimate built on estimates; it orders the work and sizes the
risk, and it is not a budget. Budgets are written from measurements: P2-0b (post-P1 counts, closure share, controller
self time, non-flash time), K0 (crossing and marshalling), K5-0 and E0-0 (pilots). c2 is a changed (warm) run and is
not projected from cold numbers; it is measured by one sample at each stage. Restated without the withdrawn skip guard
(§5.1): the closures stay in every stage, so the RR keeps a large share until K2.

| stage | F5 cold | F5 c2 | F1 warm | F1 cold | basis |
| --- | ---: | ---: | ---: | ---: | --- |
| P0 | 395.5 s | 7909 s | 343 ms | 2.19 s | measured (pilot, one sample) |
| P1 (PERF-2..6, with PERF-5) | 103 s | measured at PERF-6 | about 285 ms | about 2.13 s | prototype 103.3 s measured; rest estimate (plan §5) |
| P1 without PERF-5 (recommended) | 103 s | measured | about 330 ms | about 2.18 s | estimate |
| + P2-1 (`ideal_gas` once; early exit only if adopted, its saving not counted) | 97-100 s | measured | = | = | estimate: `ideal_gas` is about 6.5 % of the profile, two thirds of it saved. 44f534ba's 39-55 s needed the withdrawn guard |
| + P2-2..4 (E1) | 25-45 s | measured | = | = | estimate: drum bracket work (about 90 % of P1's time: 3 drum flashes of about 31 s) x (8-14)/45 step-equivalents; M-RR's interpreted RR up to 1.3 x slower on its 43 % share; stream flashes about 8 s; outside 2 s |
| + K1 | 13-23 s | measured | = | = | estimate: PR about 53 % of solver time, 1.76 ms -> about 25 us per evaluate |
| + K2 | 3-4.5 s | measured | = | = | estimate: RR about 43 % of solver time (closures keep it large); about 4 % Python left |
| + K3a, K3b | 2.5-3.5 s | measured | = | = | scenario only: 0.46-1.46 s for all native work, controller, stream flashes and certification beside 2.04 s outside; P2-0b and K0 supply its inputs |
| + K5 | = | = | 205-220 ms | about 2.05 s | needs K5-0: IAPWS 135 -> about 5 ms is unpiloted |
| + J1 | = | = | 110-150 ms | about 1.95 s | low confidence until J0 |
| + E0 | 1.2-2.0 s | measured | = | 0.65-0.9 s | needs E0-0: import and store as §10.3 |

F5 warm = F5 cold minus import and store (about 1.66 s today). F2-F4 and S1: the data-path stages apply to all; the
kernel stages apply where their flashes use PR (from P0's count tables); not modelled per stage here. The X08 2 s
aspiration is a plausible scenario after E0, not an established one: the unknowns are certify's non-flash work, the
controller residual and c2 (closures at c2 cost H-where's multiple even natively); K4 is the contingency. FB-04 warm
100 ms is open (§10.1).

## 12. Gates

- **G-P2a (P2-1):** I3 battery bitwise (F0 PASS with `compiler_sha256` the only moved row, registered; coverage
  132/50/82; X08 pins; FB-04 G17; `test_k03_newton` 767 bitwise; surface suites; every P0 fixture's `x`, certificate and
  bundle structural digests equal P0's); P2-0a's fidelity and no-op rules met for base, c1 and c2 independently (outer
  and inner digests); if the early exit is adopted: the §5.1 shadow battery 0 differences (returns, records, exceptions)
  and no label set growing inside any `solve_set` call of the corpus; F5 cold N = 3 median <= the P1 head's median
  + 3 % (expected 97-100 s). Any harness mismatch blocks this gate (codex point 5).
- **G-E1 (P2-2..4, before the card):** round-4 RR gate on every pi <= S shadow call over tests/f5, f6, t03_phase*, x08
  and the P0 fixtures, 0 exceptions; pi > S calls by §7.1, every closure outcome equal; phase log 0 STOP per commit and
  cumulatively against the pre-E1 commit, every change classified and listed, class counts per commit and cumulative;
  falsifiers F1-F4; §5.2 tests and the full-path shadow at every accepted early union; no outcome, label, root,
  status, verification or check-result change anywhere (M5 equal); F5 cold reported against the 25-45 s scenario
  (§9's 1.5 x rule).
- **G-K (each kernel):** bitwise on the recorded reference fingerprint over the stated corpora and on every full-solve
  digest (`OFS_KERNEL=native` vs `reference`), the fingerprint in the evidence; the x86-64 differential also under
  numpy's default dispatch; other legs and fingerprints §7.6 b-e (field-scaled 2^-40 with the measured maximum
  reported, high-precision checks near zero and coalescence, rank decisions, ties, subnormals, runtime contraction) on
  the built wheels, 0 exceptions; `fp_selftest` on every leg; the full numerical suites under the shipped defaults on
  every leg; qualification table updated only for legs that passed (§7.8); reference-only install and unpacked-sdist
  install on every leg; kernel hash check (`--check`) green.
- **G-D (J1, E0):** I3 battery bitwise; speed thresholds for F1 warm, F1 cold and F5 cold written into this gate from
  J0, E0-0 and K5-0 before J1 and E0 run (codex point 4: the earlier 150 ms, 1.0 s and 2.5 s were scenario numbers).
- **P3** (codex, independent): PERF-plan §9 unchanged; for P2 candidates "only the reviewed, registered moves" means
  exactly the E1 list.

## 13. For the user's budget card (Decision Desk, via hub)

1. ADR 0079: authorize **Step 0 only** (K0 on a branch, no merge), with acceptance of the ADR after Step 0's evidence
   (recommended), or accept the ADR now, or keep the interpreted path only (then F5 stops near 25-45 s, scenario, and
   PERF-5 runs).
2. E1: authorize the one move event (M-RR, M-LA, early union): native-flash results move within (gamma), F0 rows
   M2/M4/M5 and the X08 pins are re-recorded once, nothing discrete changes; asked after G-E1 with the per-commit and
   cumulative classification tables. Without it, P2 stops at P2-1 plus K1 (F5 about 45-50 s, scenario).
3. Public name and coupling of the kernel distribution: default `openflowsheet-native`, same version, same tag, on PyPI.
4. Default install: native through platform markers on the four CI platforms (default) or an opt-in extra.
5. CI cost: a kernel wheel build and the differential jobs per leg (estimate +10 to 20 min per four-leg run).
6. Budgets per row, cold and warm separately (PERF-plan §6 form): **not on this card** by default; a later card line
   carries them, written from P2-0b, K0, K5-0 and E0-0 measurements (codex point 4). §11 is a scenario (OQ-17).
7. PERF-5 (P1-6) deferred in favour of K5 (forgoes about 60 ms of F1 warm meanwhile).

## 14. Risks and open questions (each with a default; work proceeds on the default)

| id | question | needs | default |
| --- | --- | --- | --- |
| OQ-1 | Do H-where and H-why hold at c2? | fact (P2-0a) | no P2 rule changes on it; c2 measured at every stage; if c2 misses its budget after K3 with closures dominant, the closure question returns to the design lane |
| OQ-2 | How many closures would route (b)'s skip guard change, and would it cure c2? | fact (P2-0a shadow) | (b) not proposed whatever the count; the count is kept for any later ruling |
| OQ-3 | pi > S RR calls (closures, union fallbacks) | fact (P2-0a, G-E1) | judged by §7.1's pi > S criteria; listed |
| OQ-4 | numpy AVX-512 dispatch on CI x86-64 runners; does `NPY_DISABLE_CPU_FEATURES` restore libm equality? | fact (K0) | set it in the differential job; if it does not, that runner is a non-reference leg |
| OQ-5 | Where the run records its numerical environment (for backend and kernel hash) | fact (K0) | an additive provenance member, covered by ADR 0079's schema amendment |
| OQ-6 | F1 warm `job` and `bundle` internals | fact (J0) | §10.2 rules |
| OQ-7 | Does `iapws95.py` use only explicit-order arithmetic? | fact (K5 lint) | port; otherwise an oracle move joins E1 (or a second event if E1 has closed) |
| OQ-8 | M7 (v0.3.0 bundle replays) under E1 | fact (P2-5 dry run) | if any M7 verdict changes, STOP to the user |
| OQ-9 | Public distribution name, PyPI | preference | `openflowsheet-native`, same version and tag |
| OQ-10 | Native by default via markers | preference | yes |
| OQ-11 | K4 threshold | preference | 25 % of a missed fixture's median |
| OQ-12 | Retire P1-2 at K3 | fact (measured hit saving) | retire if < 5 % of F5 |
| OQ-13 | Stable ABI wheels | fact (K0) | abi3 cp312 if it builds and passes on four legs; else one wheel per Python |
| OQ-14 | Lazy store's eager integrity cost | fact (E0) | raw-byte hashing at open; parse lazily |
| OQ-15 | Does the early exit save >= 20 % of closure time? | fact (P2-0a) | not adopted until measured; P2-1 is `ideal_gas` once |
| OQ-16 | Which exception types can escape `solve_set` after an original slot's removal? | fact (P2-1 engineer by reading; P2-0a census) | `LinAlgError` at `multiphase.py:779` is known; any shadow hit is a STOP, and the design lane rules whether it is a defect to fix first as its own registered change |
| OQ-17 | Budgets on the first card or a later one | preference | a later card line, after P2-0b, K0, K5-0, E0-0 |
| OQ-18 | Does every leg qualify every kernel? | fact (G-K) | an unqualified leg runs the reference path (§7.8) |

Risks: the E1 card may be refused (then P2-2..4 do not merge and K2/K3 cannot be bitwise; K1 and K5 are no-ops and
still apply: F5 about 45-50 s after P2-1 and K1, scenario); the separate distribution may be refused as a public name
(then Step 0's in-tree variant, with `t08_dist.py` rewritten); the near-coalescing zone may hold a discrete divergence
on a non-reference leg (STOP, design lane); CI minutes rise; **R-6:** at pi > S the RR's beta is not unique where its
face is not a point (the derived note at the top), so M-RR may move where the RR stops and with it a closure's outcome
(a STOP, design lane; P2-0a's per-closure records are the baseline); c2 may stay expensive after K3 if H-where holds
(closures cost their multiple natively too; OQ-1).
