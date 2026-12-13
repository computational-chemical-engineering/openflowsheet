# PERF-P2 design: a fast flash search and a compiled solver core (LINE07 PERF-P2D)

Design lane (`architect`), 2026-12-13, on `main` at fa32ea7a. Brief: `docs/briefs/LINE07-PERF-P2D.md`. Binding inputs:
`docs/LINE07_RULES.md` ("The user on solver speed"), `docs/derivations/PERF-plan.md` (P0/P1, invariants I1-I8, gates),
`docs/derivations/PERF-P0-1-codex.md`, `docs/derivations/PERF-REV-2-codex.md` (joint position, PEC-1). Companion ADR:
`docs/adr/0079-compiled-solver-kernels.md` (proposed). Every number is labelled **measured** (with its source) or
**estimate** (with its basis). No production code here.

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
  it unchanged; no constant there is tuned.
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

**Product (estimate):** F5 does about 100 x the necessary work, as 8/3 (repeated drum flashes, P1's target) x 3
(closures) x about 4 to 5 (bisection steps), each step at about 100 x the cost of compiled arithmetic.

**Outside the solver (measured, pilot split):** F5 cold 2.04 s (import 0.846, store 0.814, registry 0.079, material
0.064, job 0.111, bundle 0.051, rest 0.07). F1 warm 343 ms: job 113, certify.points 60, bundle 42.5, certify.compiled
41.6, solve 41.3, start 15.2, admit 8.1, compile 7.1, bind 6.4, other 6.0, glue 5.6; IAPWS-95 `evaluate_phase` is about
135 of the 158 ms of start + solve + certify (PERF-plan §4, helper route). F1 cold adds import 0.842 and store 0.817.

## 4. The c2 anomaly: the measurement that explains it

**Facts (measured):** c2 (40.0 -> 40.4 mol/s on `n_I_W`) gives start/solve/certify.compiled/certify.points
990/3946/1973/999 s, the 1:4:2:1 pattern of base's drum-flash copies (48/191/95/60 s). So each of the 8 drum flashes
costs about 987 s at c2 against 48 s at base (20.6 x per flash, same flash count). c1 (one ulp) is 1.38 x.

**Named hypothesis H-closure:** the 20 x lives in the pi = S + 1 closures: more fallback substitutions per closure
(each `_NotDescentError` adds one substitution, whose RR runs up to 500 singular passes, up to `_MAX_FALLBACK` = 200 per
`solve_set`). Base averages 1 472/320 = 4.6 restarts per closure (derived); at the same RR call count the 500-pass cap
allows only 2.72 x more directions (codex), so 20 x needs about 20 x the substitutions.

**The measurement (WO P2-0, §9):** capture the exact `_bracketed` inputs of the first drum flash at the initializer
(`v2_compiled_run.py:_flash_start`) for base, c1 and c2 by a hook that records them (float64 as hex) and aborts the run
at once (seconds per capture, not 990 s). Replay ONE isolated `_bracketed` per case with counters (codex's list):
per bracket step T bits, end sets (model, root, composition), union size under the strict and the greedy matching
(§5.2), in-set outcome; per closure: pi and S, substitutions (5 initial + fallbacks), Newton steps and backtracks,
outcome (dropped / failed / retained / None); per RR call: pi, S, free set and rank, passes by kind (N, Fl, C), holds,
halvings, exit (converged, gradient, 500 cap, 60 halvings), KKT residual; `solve_set` and PR calls distinct/total; the
time split bisection TP / in-set / test / closure; the first record at which c2 diverges from base. Then the same
replay with the closure guard of §5.1 applied by monkeypatch (no source change): result digest and time.

**Pre-registered decision rule:** H-closure is confirmed iff at c2 the pi > S closures take >= 80 % of the isolated
flash's wall time, the guard-on replay's result digest equals the guard-off digest bit for bit, and its time is <= 1.3 x
base's guard-on time. Then P2-1 cures c2 as a no-op. Otherwise the counters name the multiplied quantity and the design
lane rules on it before P2-4; P2-1 still proceeds (its justification in §5.1 does not depend on c2). The isolated base
replay must reproduce the pilot's drum flash: input digest `3d70215a6caeb150`, result digest `ea8629f3`; if not, the
harness is wrong and nothing else in P2-0 counts.

## 5. Algorithmic changes (P2-a; all in the interpreted path, so the oracle carries them)

### 5.1 P2-a1: no tau_beta closure where the staged set has pi > S (expected no-op)

Rule: `_closure_within_tau_beta` returns `None` at once when `len(slots) + 1 > S`, S = count(z > 0) (the RR's component
count in `_substitution`). One guard covers its three call sites (`_bracketed` in-set and end union, `_spec_bracket`).

Argument: F(beta) = sum(beta) - sum_i z_i ln(sum_p beta_p a_pi) is strictly convex iff the pi rows of `a` restricted to
the S components are linearly independent, which needs pi <= S. For pi > S the minimizer is a face of dimension >=
pi - S and the TP Newton Jacobian is singular, so "the staged slot is dropped by tau_beta" depends on where the
iteration stops, not on the state. D1's within-tau_beta conversion (LINE07-X08 round 3, ruling 2) is undefined there;
`None` is the closure's existing "not converted" answer.

No-op proof: today every such closure in F5 returns `None` (the bisection never returns early; measured by P2-0 as a
count). Skipping the solve changes no output: the closure's `solve_set` has no side effect except PR evaluations, and
an exact store (P1-2) gives equal values on a hit or a miss (I1). Work counts change (I7): PERF-2's pinned F5 counts are
re-pinned with cause. **Obligation:** P2-0 counts, over tests/f5, tests/f6, tests/test_t03_phase*, tests/x08 and the P0
fixtures, the pi > S closures that return non-`None`; if any, each is a registered move and a design-lane ruling before
P2-1 merges.

Tests that hold it: the I3 battery bitwise; a constructed binary case at T != T3 with two slots plus a staged witness
asserts the closure returns `None` without calling `solve_set` (spy); the existing round-3 D1 tests (a trace witness at
pi <= S still converts) stay green.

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
   witness (no closure: pi = S + 1 > S, §5.1). Record exactly as the end path does: `set change at [lo, hi] K: union of
   N slots`. Otherwise mark the bracket tried and bisect as today.

The end-of-bisection path is untouched, so a failed attempt only costs one fixed-set solve; no settled result can turn
into a refusal. Uniqueness argument: at fixed P, H_eq(T) is monotone and the stable equilibrium at each T is unique off
degenerate points, so a converged, stable, all-slots-present solution at H* inside the bracket is the solution the end
path reaches; they differ by Newton's stopping point, which (gamma) bounds. A discrete difference contradicts uniqueness
and is a STOP. Expected bisection steps on the drum: 6 to 12 instead of about 42 (**estimate**; P2-0's trace gives the
step at which the greedy union first converges; the acceptance bound is written from it before P2-4 runs).

Tests: X08 decanter within (gamma) with every discrete field equal and bracket steps <= the P2-0 bound; a pure-component
PR PH flash at saturation (C = 1, L + V at T_sat is the same C + 1 jump) within (gamma) and <= 10 steps; kink cases
(bubble or dew point near T*, union <= S) bitwise unchanged; a wide box where early unions fail still ends equal to
today's within (gamma); SYN-001-A02-355-dew-guess-377 and the round-4 suites in the phase log, 0 STOP.

### 5.3 Rejected or deferred algorithmic candidates

- **Warm-started TP flashes at bracket points.** Makes a bracket point's set depend on the path (hysteresis), against
  D1's cold TP per point; generic PH flashes need about 3 TP flashes anyway (stream points: 18 per flash, 3 % of F5).
  Rejected for this round.
- **P2-c batching as a separate step.** Its measured 53 x at batch 64 amortizes interpreter overhead, which K1 removes;
  inside K3 the trial phases are evaluated natively. The kernel keeps batch-N calls bitwise per point. Dropped; saving
  forgone after K1: below 1 % of F5 (**estimate**).
- **RR at pi > S.** After P2-1 it can still be reached through a union solve's fallback substitution. Not changed in
  P2: P2-0 and G-E1 count it; a ruling follows only if the count is nonzero at a result.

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

Departure from codex's "one native call per supported flash", argued with numbers: after P2-1 and P2-4 a drum PH flash
makes about 10 bracket TP flashes of about 15 native calls each plus about 10 in-set or union solves, about 170 native
calls (**estimate** from the per-flash counts in §3 scaled by the step reduction). At 20 to 50 us of Python controller
work per call that is 3 to 9 ms per PH flash and 40 to 100 ms per F5 run (about 12 PH-type flashes after P1). Porting
the controller would duplicate about 1 000 lines of phase semantics in C++ and make phase decisions uninspectable to
save at most that. K4 is designed only on the trigger in §6.5. Codex's own staging ("fixed-set/closure and the driver,
as measured") allows this.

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

Design K4 only if, after K3, a budgeted fixture misses its budget and the Python controller (time in `multiphase.py`,
`stability.py`, `order.py`, `labels.py` excluding native calls) is >= 25 % of that fixture's median. Default threshold
25 % (preference, §11).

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
(default: native if importable and the hash matches, else reference), `native` (unavailable or mismatched: an error,
never a silent fallback), `reference`. The backend and the kernel hash are recorded in the run's provenance next to the
numerical environment it already records (fact to locate, OQ-5); they do not enter `model_version`, because on the
reference platform the backends give equal bits (§7) and elsewhere the platform already differs.

## 7. Numerics and identity

**Policy: every number move happens once, in the interpreted oracle, judged by the round-4 machinery; every kernel is a
faithful port that is bitwise equal to the oracle on the reference platform.**

1. Moves (E1, one event): P2-2 (M-RR), P2-3 (M-LA), P2-4 (a2). Each its own commit, each classified separately by the
   phase log against its parent ((gamma)/(alpha')/(alpha''), 0 STOP) and, for M-RR, the 40-digit RR gate on every
   shadow call. One re-take (P2-5) after the user accepts E1: X08 pins, PERF-2 counts, `compiler_sha256` old -> new in
   `docs/PERF_DECISIONS.md`, served digests by the `without_<pkg>` pattern, F0 rows that move (M2/M4/M5 only; M7's
   replay verdicts must not change, else STOP). FB-04's G17 strings are expected not to move (IAPWS face).
2. No-ops: P2-1, K1, K2, K3a, K3b, K5 (if OQ-7 holds), J1, E0. Each proves I3 bitwise; K-stages additionally prove
   `OFS_KERNEL=native` equal to `reference` on every digest.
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
6. Kernel vs oracle tolerance. Reference platform: **zero** (bitwise), at the PR, RR, fixed-set and trial levels and on
   every full-solve digest. On a reference-platform CI runner whose numpy dispatches AVX-512 code, the differential job
   sets `NPY_DISABLE_CPU_FEATURES` for the AVX512 groups (fact to confirm, OQ-4). Other legs (macOS arm64, Windows,
   Linux aarch64), where both libm and numpy's loops differ: PR fields within 2^-40 relative (absolute for `ln_phi`)
   outside the near-coalescing zone (normalized cubic slope |f_z|/(3z^2 + |2 c2 z| + |c1|) < 1e-6, or |cos_arg| >
   1 - 1e-6), presence, root count and NaN pattern equal everywhere; flash results within (gamma) with every discrete
   field equal. Argument: each libm result is within 1 ulp of exact on all four platforms, so two of them differ by
   <= 2 ulp; a PR output depends on about 20 transcendental results; the twice-polished cubic root is insensitive to
   its start to first order outside the zone; the worst cancellation (log(z - B), z/(z - B) <= 100 for the liquids
   seen) amplifies at most about 100: 20 x 2.2e-16 x 100 = 4.4e-13 < 2^-40 = 9.1e-13. (gamma) is round 4's bound for
   two correct stopping points of the same Newton. A miss is a STOP to the design lane, never a tolerance change.
7. Cross-platform pins: bitwise pins stay reference-platform only (as F0 M4 today); the four legs judge outcomes, check
   results and the tolerances above.

## 8. Order with P1

P1 (PERF-2 to PERF-6) goes first and stays bit-identical. P2-0 is measurement only and may run beside it.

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

Branch `wp/PERF-P2` from `main` after P1 merges (P2-0 runs earlier in a detached worktree at the P0 SHA); kernels on
`wp/PERF-K`. Decisions in `docs/PERF_DECISIONS.md`. Every WO's acceptance includes F0 and the surface suites
(LINE07_RULES), and identity items are pass/fail; a speed number "expected" is reported, and a miss beyond the upper
estimate x 1.5 goes to the design lane with its three largest exclusive boundaries.

| WO | lane | content | depends | acceptance |
| --- | --- | --- | --- | --- |
| P2-0 | Opus | c2 diagnosis (§4): capture hook, isolated replays base/c1/c2 with counters, guard-on replays, bracket trace with greedy-union sizes; corpus count of pi > S closures by outcome; RR exit histogram with the guard; per-boundary residual outside the PH flashes at the P1 head (from PERF-6) | none | base replay digests `3d70215a6caeb150` / `ea8629f3`; all counters; decision rule evaluated; `evidence/PERF/<sha12>/p2-0/` |
| P2-1 | Opus | §5.1 guard; `ideal_gas` once per `evaluate` (bit-identical) | PERF-2, P2-0 corpus count = 0 | I3 battery bitwise; only `compiler_sha256` moves (registered); PERF-2 counts re-pinned with cause; F5 cold N = 3 median expected 39-55 s; c2 one sample expected <= 1.3 x F5 cold |
| P2-2 | Opus | M-RR (§7.4) | P2-1 | RR gate on every shadow call over tests/f5, f6, t03_phase*, x08 and P0 fixtures: 0 exceptions, 0 cap and 0 line-search exits, passes <= 20 + 2 Lambda; falsifiers F1-F4; phase log 0 STOP |
| P2-3 | Opus | M-LA (§7.5) and the lint test | P2-2 | phase log 0 STOP; lint green on the K2/K3 regions; `test_k03_newton` 767 passed |
| P2-4 | Opus | a2 (§5.2) with its tests; bound from P2-0's trace | P2-0, P2-1 | §5.2 tests; phase log 0 STOP; F5 cold expected 15-19 s |
| E1 card | orchestrator | the move event to the user (§10) | P2-2..4 green | signed card |
| P2-5 | Sonnet | the one re-take (§7.1) | E1 signed | F0 PASS against the re-recorded rows; only listed rows moved; surface suites; registry `--check` |
| K0 | Opus | Step 0 (§6.6): `native/` with `fp_selftest`, a K1 seed (`cubic_roots`, `_dot`), build config, cibuildwheel matrix (Peclet flow's config as the template), OFS dependency and `OFS_KERNEL`; CI: kernel wheel per leg, self-test, seed bitwise differential, reference-only install, install from the unpacked sdist, `t08_dist.py` and resource byte parity unchanged, release dry run of both distributions | ADR 0079 Step 0 authorized | all items green on four legs; no-op call <= 1 us median (10^6 calls); zero-copy asserted; wheel <= 2 MB; module import <= 10 ms; CI wall delta recorded |
| K1 | Opus | PR kernel (§6.2-6.4) behind `OFS_KERNEL` | K0, P2-1 | bitwise on the reference platform over >= 10^5 archived states (captured from the suites and P0 fixtures), 10^6 random states (traces 1e-300, zeros), 50 near-coalescing families x 2001 ulp offsets, batch-64 vs single; all full-solve digests native == reference; other legs §7.6; evaluate <= 30 us median incl. wrapper; F5 expected 7-9.5 s after P2-4 |
| K2 | Opus | RR + substitution kernel | K1, P2-2 | bitwise over every shadow RR call and F1-F4; solves bitwise; RR call <= 3 us median |
| K3a | Opus | fixed-set solve kernel, all forms | K2, P2-3 | bitwise over every shadow `solve_set` call; solves bitwise; F5 expected 2.5-3.5 s with K3b |
| K3b | Opus | trial-minimization kernel | K3a | bitwise over every shadow test; solves bitwise |
| K5 | Opus | IAPWS-95 kernel | K0 (and an oracle move first if OQ-7) | bitwise over captured states and suites; FB-04 G17 strings equal; F1 warm expected 205-220 ms (without PERF-5) |
| J0 | Sonnet | F1 warm profile at the P1 head with sub-boundaries inside `job` and `bundle` (transactions and commits per job, validations by schema, canonicalizations per object) | P1 | table in evidence; no code |
| J1 | Opus | data path (§10.2) | J0 | I3 battery bitwise; F1 warm expected <= 150 ms with K5 |
| E0 | Opus | cold start (§10.3) | PERF-4, J0 | every store record's canonical bytes equal before/after; F0, replay suites; F1 cold expected 0.65-0.9 s; F5 cold expected 1.2-2.0 s after K3 |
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

## 11. Stage table (medians; F5 cold includes about 2.0 s outside the solver until E0)

| stage | F5 cold | F5 c2 | F1 warm | F1 cold | basis |
| --- | ---: | ---: | ---: | ---: | --- |
| P0 | 395.5 s | 7909 s | 343 ms | 2.19 s | measured (pilot, one sample) |
| P1 (PERF-2..6, with PERF-5) | 103 s | about 2 000 s | about 285 ms | about 2.13 s | estimate: prototype 103.3 s; c2 at 20 x per flash; plan §5 |
| P1 without PERF-5 (recommended) | 103 s | about 2 000 s | about 330 ms | about 2.18 s | estimate |
| + P2-1 (guard) | 39-55 s | 39-55 s if H-closure | = | = | estimate: closures 68 % of bracket time; c2 per P2-0 rule |
| + P2-2..4 (E1) | 15-19 s | = cold | = | = | estimate: 42 -> 6-12 steps |
| + K1 | 7-9.5 s | = cold | = | = | estimate: PR 55-65 % of the rest, 1.76 ms -> about 25 us |
| + K2 | 6.5-9 s | = cold | = | = | estimate |
| + K3a, K3b | 2.5-3.5 s | = cold | = | = | estimate: about 170 calls x 20-50 us per PH flash plus certify's non-flash work |
| + K5 | = | = | 205-220 ms | about 2.05 s | estimate: IAPWS 135 -> about 5 ms |
| + J1 | = | = | 110-150 ms | about 1.95 s | estimate, low confidence until J0 |
| + E0 | 1.2-2.0 s | = cold | = | 0.65-0.9 s | estimate: import and store as §10.3 |

F5 warm = F5 cold minus import and store (about 1.66 s today). F2-F4 and S1: the data-path stages apply to all; the
kernel stages apply where their flashes use PR (from P0's count tables); not modelled per stage here. The X08 2 s
aspiration is plausible after E0 (estimate, medium confidence: the unknowns are certify's non-flash work and the
controller residual; K4 is the contingency). FB-04 warm 100 ms is open (§10.1).

## 12. Gates

- **G-P2a (P2-1):** I3 battery bitwise (F0 PASS with `compiler_sha256` the only moved row, registered; coverage
  132/50/82; X08 pins; FB-04 G17; `test_k03_newton` 767 bitwise; surface suites; every P0 fixture's `x`, certificate and
  bundle structural digests equal P0's); pi > S non-`None` closures 0; F5 cold N = 3 median <= 60 s.
- **G-E1 (P2-2..4, before the card):** round-4 RR gate extended to tests/x08 and the P0 fixtures, 0 exceptions; phase
  log 0 STOP with every change classified and listed; falsifiers F1-F4; §5.2 tests; no outcome, label, root, status,
  verification or check-result change anywhere (M5 equal); F5 cold <= 25 s.
- **G-K (each kernel):** bitwise on the reference platform over the stated corpora and on every full-solve digest
  (`OFS_KERNEL=native` vs `reference`); other legs §7.6 with 0 exceptions; `fp_selftest` on every leg; reference-only
  install and unpacked-sdist install on every leg; kernel hash check (`--check`) green.
- **G-D (J1, E0):** I3 battery bitwise; F1 warm <= 150 ms (with K5), F1 cold <= 1.0 s; F5 cold <= 2.5 s once K3b and
  E0 are both in.
- **P3** (codex, independent): PERF-plan §9 unchanged; for P2 candidates "only the reviewed, registered moves" means
  exactly the E1 list.

## 13. For the user's budget card (Decision Desk, via hub)

1. ADR 0079: authorize **Step 0 only** (K0 on a branch, no merge), with acceptance of the ADR after Step 0's evidence
   (recommended), or accept the ADR now, or keep the interpreted path only (then F5 stops near 15-19 s and PERF-5 runs).
2. E1: authorize the one move event (M-RR, M-LA, early union): native-flash results move within (gamma), F0 rows
   M2/M4/M5 and the X08 pins are re-recorded once, nothing discrete changes. Without it, P2 stops at P2-1 plus K1.
3. Public name and coupling of the kernel distribution: default `openflowsheet-native`, same version, same tag, on PyPI.
4. Default install: native through platform markers on the four CI platforms (default) or an opt-in extra.
5. CI cost: a kernel wheel build and the differential jobs per leg (estimate +10 to 20 min per four-leg run).
6. Budgets per row, cold and warm separately (PERF-plan §6 form; §11 here as context, all estimates).
7. PERF-5 (P1-6) deferred in favour of K5 (forgoes about 60 ms of F1 warm meanwhile).

## 14. Risks and open questions (each with a default; work proceeds on the default)

| id | question | needs | default |
| --- | --- | --- | --- |
| OQ-1 | Is H-closure the c2 cause? | fact (P2-0) | P2-1 proceeds; P2-4's bound waits for P2-0 |
| OQ-2 | Does any pi > S closure return non-`None` in the corpus? | fact (P2-0) | assume 0; each hit is a ruling before P2-1 merges |
| OQ-3 | pi > S RR calls after P2-1 (union fallbacks) | fact (P2-0, G-E1) | no change; listed |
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

Risks: the E1 card may be refused (then P2-2..4 do not merge and K2/K3 cannot be bitwise; K1 and K5 are no-ops and
still apply: F5 about 14-25 s after P2-1 and K1, estimate); the separate distribution may be refused as a public name
(then Step 0's in-tree variant, with `t08_dist.py` rewritten); the near-coalescing zone may hold a discrete divergence
on a non-reference leg (STOP, design lane); CI minutes rise; the H-closure hypothesis may fail (then c2 needs its own
ruling and the P2-1 row of §11 holds for base only).
