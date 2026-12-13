# ADR 0079: Compiled solver kernels (C++/nanobind) as faithful ports of an interpreted oracle

**Status:** **Proposed, 2026-12-13** (design lane, `architect`, LINE07 PERF-P2D; brief `docs/briefs/LINE07-PERF-P2D.md`).
Not accepted: no build, packaging or CI change may merge before the user accepts it on a signed Decision Desk card.
The card may authorize Step 0 (D8) alone first.
**Author:** design lane (`architect`). **Design note:** `docs/derivations/PERF-P2-design.md` (the numbers, work orders
and gates; this ADR records only the decisions).
**Authority for the scope:** DECISION LINE07-PERF-compiled (compiled kernels in scope, an ADR before any build or
packaging change); the user, 2026-12-13: "For a solver, maximizing speed (while maintaining accuracy and robustness) is
essential."; card `ofs-line07-perf-gate` (no feature work until PERF passes).
**Amends** (each on acceptance only):
- Build: a second distribution under `native/` (D2); `pyproject.toml` gains one dependency line with platform markers.
  OFS's own build backend, package data, `scripts/t08_dist.py` and the `_data` link are unchanged.
- CI and release (`.github/workflows/ci.yml`, `release.yml`): a kernel wheel per leg, the differential and install
  jobs (D7), the second distribution in the release.
- `docs/interfaces-frozen.md` §2.2: one additive provenance member recording the backend and the kernel source hash
  (D6); its exact location is a fact the first work order establishes.
- `PhaseModelEvaluator` (§2.1): one optional method `native_handle()` returning `None` by default (D3).
- F0's registry: re-recorded once for the move event E1 (D4), only if the user accepts E1 on its own card line.

## Context

- **Measured (pilot and profile, wp/PERF):** F5 (X08 decanter) cold 395.5 s, c2 7909 s; F1 (FB-04) warm 343 ms, cold
  2.19 s. F5's profile: Peng-Robinson 53 %, flash search 46.5 %; `CubicPR.evaluate` 1.76 ms per point for a binary,
  built from millions of numpy calls on arrays of one to four elements; one Rachford-Rice pass about 186 us around a
  21 us `lstsq` on a matrix of at most 3 x 3. About 99 % of this is interpreter and dispatch overhead (estimate).
- **Measured (this pass, TR09, numpy 2.2.4, AVX2, no AVX-512):** numpy's float64 `log, exp, sqrt, arccos, cos, cbrt`
  and `**` equal glibc (`math`) bit for bit on 200 000 arguments each. Peng-Robinson's interpreted code uses only IEEE
  basic operations, an explicit-order `_dot` and these functions. Rachford-Rice and the Newton use BLAS and LAPACK.
- **Algorithmic share:** most of F5's time is algorithmic (closures at pi > S, a full bisection at a C + 1 invariant
  point, repeated flashes); those changes are in the design note and do not need this ADR, except that they move
  numbers (D4).
- **Joint position (orchestrator and codex, PERF-REV-3):** C++/nanobind first as a bounded trial, Step 0 a packaging
  and call-boundary trial, setuptools plus Cython the fallback, strict FP, the interpreted reference kept as oracle, a
  reference-only install and an sdist install check. **PEC-1:** Peclet ships four-platform wheels but tests them by
  import only, runs numerics on Linux x86-64 only, sets no MSVC FP mode, and has no compiler-free fallback; OFS cannot
  borrow its evidence, only its cibuildwheel configuration.

## Decisions

**D1 Toolchain.** C++17, nanobind >= 2.0, scikit-build-core >= 0.8, CMake. Stable ABI (`STABLE_ABI`,
`wheel.py-api = "cp312"`) if Step 0 shows it builds and passes on all four legs. No runtime JIT, no Rust, no code
generator in the build.

**D2 Packaging: a separate distribution in this repository.** `native/` holds its own `pyproject.toml`
(scikit-build-core), `CMakeLists.txt`, sources and the package `openflowsheet_native`; it is released from the same
tag at the same version (name: the user's choice, default `openflowsheet-native`). OFS stays a pure
`py3-none-any` setuptools wheel and depends on `openflowsheet-native==<its own version>` under platform markers for the
four CI platforms. Rejected default: moving OFS itself to scikit-build-core, because it breaks `scripts/t08_dist.py`
(setuptools package data, isolated install, direct hook calls), the symlinked `_data`, CI's reuse of one pure wheel
across architectures and `release.yml`'s use of `t08_dist`; it is chosen only if the separate distribution fails a
Step-0 criterion.

**D3 Kernels and boundary.** K1 Peng-Robinson `evaluate` (one call per evaluate, batch N), K2 Rachford-Rice and the
successive substitution, K3a the fixed-set solve (all forms), K3b the stability-trial minimization, K5 the IAPWS-95
residual jet with its density and saturation solves. Phase decisions stay in Python: the stage-wise controller, the
bracket, closures, labels, ordering, records and error texts; a native call returns structured data and Python renders
every string. A kernel runs only when every phase model of the face exposes `native_handle()`. A native controller (K4)
needs its own design note, on a measured trigger (the Python controller >= 25 % of a fixture that misses its budget).

**D4 Oracle and identity.**
1. The interpreted implementation is the oracle and stays in the package. Every number move happens in the oracle,
   once, as a registered move: the explicit-order Rachford-Rice (M-RR), the explicit-order linear algebra inside the
   ported regions (M-LA) and the early union at a C + 1 set change. They form one move event **E1**, each change
   classified by the round-4 phase log ((gamma), (alpha'), (alpha''), 0 STOP) and the 40-digit RR gate, with one
   re-take of pins and of F0 rows M2/M4/M5 after the user accepts E1. No outcome, label, root, status, verification or
   check result may change; any M7 replay verdict change is a STOP.
2. Every kernel is a faithful port: the oracle's operation order, the platform libm at the oracle's call sites, no
   BLAS or LAPACK. On the reference platform (Linux x86-64, glibc, numpy dispatching these functions to libm) kernel and
   oracle are **bitwise** equal at every level and on every digest, so switching backends moves no number there.
3. On the other legs, kernel against oracle: Peng-Robinson fields within 2^-40 relative outside the near-coalescing
   zone, presence, root count and NaN pattern equal everywhere, flash results within (gamma) with every discrete field
   equal. A miss is a STOP to the design lane, never a tolerance change. Bitwise pins stay reference-platform only.

**D5 Floating point.** GCC, Clang, Apple Clang: `-O2 -ffp-contract=off`, no `-ffast-math`, no `-march`/`-mfma`. MSVC:
`/O2 /fp:precise`, never `/fp:fast` or `/fp:contract`. No FTZ or DAZ, no OpenMP, no threads; the kernels hold the GIL.
The module exports a runtime self-test (an unfused `a*b + c` and a subnormal probe) asserted on every leg before any
numerical test.

**D6 Backend selection and fingerprint.** `OFS_KERNEL` = `auto` (default: native if importable and its
`KERNEL_SOURCE_SHA256` equals the one OFS commits, else the interpreted path), `native` (unavailable or mismatched is an
error; never a silent fallback), `reference`. The backend and the kernel hash are recorded in the run's provenance as an
additive member; they do not enter `model_version` (D4.2 makes them equal on the reference platform).

**D7 Verification.** Per kernel: the bitwise differential on the reference platform over archived states, random
states, near-coalescing families, batch independence and every full-solve digest; the D4.3 comparison on the other
legs; the full numerical suites run against the native backend on all four legs (not an import smoke test); the
interpreted backend runs the differential and phase suites on Linux x86-64; a reference-only install (no kernel
package) and an install from the unpacked sdist on every leg; the kernel-hash generator's `--check`.

**D8 Step 0 first.** Before any mathematics is ported: `native/` with the self-test and a seed (`cubic_roots`,
`_dot`), the cibuildwheel matrix, the OFS dependency and `OFS_KERNEL`, and in CI: kernel wheel per leg, self-test,
the seed's bitwise differential, reference-only install, unpacked-sdist install, `t08_dist.py` and resource byte parity
unchanged, a release dry run of both distributions. Criteria with numbers: a no-op call <= 1 us median, zero-copy
output asserted, wheel <= 2 MB, module import <= 10 ms, the CI wall-time delta recorded. If D2 fails a criterion: the
in-tree variant is evaluated against the same list; if both fail or cost too much, setuptools plus Cython in the D2
layout.

## Alternatives rejected

Numba (cold JIT per process breaks the cold budgets; its disk cache is a cross-run artefact); Rust/PyO3 (second
toolchain, no alignment with Peclet); casadi-generated C (no root selection or branching; a generator in the build;
not the oracle's operation order); batching alone (a serial search allows batches of 2 to 6: about 3 x at most);
hand-derived analytic derivatives (different rounding from the oracle, so a permanent toleranced comparison, for a
saving invisible behind the Python wrapper); a tolerance-only kernel policy without M-RR and M-LA (every kernel stage
would move numbers and re-take pins, and a toleranced differential framework would be kept forever); linking the
LAPACK that numpy bundles (not reachable as a stable C interface, and its kernels vary by CPU); two kernel shoot-out
(no evidence of a binding-specific limit).

## Consequences

- Speed: the design note's stage table estimates F5 cold 395.5 s -> 1.2-2.0 s and F1 warm 343 -> 110-150 ms after all
  stages (estimates, with bases there); the FB-04 100 ms aim depends on a warm data-path profile not yet taken.
- Identity: one move event (E1) on the user's authority; every other P2 step is a proved no-op.
- Cost: a C++ code base of four kernels to maintain beside its oracle; CI minutes per four-leg run (estimate +10 to 20
  min); a second PyPI project.
- The interpreted path gets slower where M-RR and M-LA replace LAPACK by explicit Python code; it remains the oracle and
  the path on platforms without wheels, never the budgeted path.

## Acceptance evidence (for moving this ADR to Accepted)

Step 0's evidence manifest (D8 items green on four legs, criteria met); the design note's G-P2a gate passed (the
algorithmic no-op landed); a reviewer record on this ADR and the design note. E1 is accepted separately on its own card
line after G-E1.

## Open questions (defaults in the design note §14)

Distribution name and PyPI (preference); native by default through markers (preference); stable ABI (fact); numpy
AVX-512 dispatch on CI runners (fact); where the run records its numerical environment (fact); IAPWS-95's arithmetic
order (fact); M7 under E1 (fact).
