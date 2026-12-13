# K0 build decisions (ADR 0079 Step 0, branch wp/K0)

Work order `docs/briefs/LINE07-K0.md`; authority card `ofs-line07-adr0079-step0` (A). ADR 0079 stays `proposed`;
nothing here merges into `main`. Each DECISION is isolated in the commit named, reversible by reverting it.

## Decisions

- **K0-1 The seed is not wired into the solver.** `methods/cubic_pr.py` is unchanged; the native seed is reachable
  only through `openflowsheet.kernels.native_cubic_roots` / `native_dot` (tests, measurements). No OFS number,
  certificate or digest can move in K0. Alternative: route `cubic_roots` through `select` now (K1's job).
  Commit 71cb47f6.
- **K0-2 Exact build pins.** `native/pyproject.toml` requires `scikit-build-core==1.2.0`, `nanobind==3.1.0` (the
  design's `>= 0.8`, `>= 2.0` hold); CI pins `cibuildwheel==4.4.0`, `build==1.3.0`, `twine==6.1.0`, as every other
  input of the repository is pinned. Alternative: floors only. Commit 411be244.
- **K0-3 Qualification table as package data.** `native/qualified.toml` is installed into the wheel and read on first
  use of `openflowsheet_native.QUALIFIED` (a lazy module attribute; reading it at import with `tomllib` and
  `importlib.resources` cost 28 ms of the 10 ms import budget, measured). Outside the hashed sources (§7.8). It is
  empty: Step 0 qualifies nothing, so `OFS_KERNEL=auto` selects the interpreted path on every platform.
  Alternative: compile the table into the extension (`configure_file`). Commits 411be244, d5e29f36.
- **K0-4 Platform key** `f"{sys.platform}-{platform.machine().lower()}"`: `linux-x86_64`, `linux-aarch64`,
  `darwin-arm64`, `win32-amd64`. Commit 71cb47f6.
- **K0-5 Provenance (OQ-5): located, value ready, member withdrawn (for the design lane, Q3).** The run records its
  numerical environment in `run/manifest.py` `Environment` (`environment()`; schema
  `run-manifest.schema.json#/properties/environment`, `additionalProperties: false`; v2 adds `environment.registry`
  the same way, `run/manifest_v2.py:135,155`). `kernels.provenance()` returns the value to record, `None` on the
  interpreted path, `{backend: "native", kernel_source_sha256}` otherwise. An optional member `environment.kernel`
  written only when native (commit c0e27dbb) kept every existing manifest byte, but its name
  `kernel_source_sha256` is then unclassified in T08's numerical policy (`t08_numerical_policy.py --check`: "(d)
  unclassified sha256 names: ['kernel_source_sha256']"), and classifying it changes the packaged
  `numerical_policy_v2.yaml` (sha256 6b449911..., pinned in `release/rc-trees/*.json`). That is a registered move
  outside Step 0, so the member is withdrawn (8003f4d0) and left to ADR 0079's schema amendment. Nothing native
  runs in a solve in K0 (K0-1), so no run lacks provenance it needs.
- **K0-6 NaN payloads are not compared for `_dot`.** The interpreted `_dot` gives NaN + NaN a payload that depends on
  numpy's loop: measured on TR09, the same row gives `0x7ff8...` in a batch of 40 and `0xfff8...` alone
  (`test_oracle_nan_payload_is_not_defined`). The oracle has no defined payload there, so `_dot` is compared with a
  NaN required to meet a NaN and every other value bitwise; `cubic_roots` is compared on raw bits, NaN included.
  Before this, 129 of 20 000 values differed for C = 5, all NaN against NaN of the other sign. **For the design
  lane** (Q1). Commit 71cb47f6.
- **K0-7 The kernel is an opt-in extra, not D2's base dependency** (codex's K0 test point). Measured on TR09 with an
  OFS wheel carrying D2's conditional exact base dependency, in a fresh venv with no compiler on PATH: (a) nothing on
  offer: `ERROR: Could not find a version that satisfies the requirement openflowsheet-native==0.7.0.dev0`, exit 1;
  (b) the kernel's sdist on offer: `CMake Error: CMAKE_CXX_COMPILER not set`, exit 1. OpenFlowsheet does not
  install at all. D2 therefore blocks a reference install on every matched platform the kernel wheels do not serve
  (glibc older than 2.28, musl, free-threaded CPython, an index or mirror without the kernel wheels).
  `pyproject.toml` declares `native = ["openflowsheet-native==0.7.0.dev0"]`, unmarked (a marked requirement fails
  `t08_dist.py`'s `a43.requires_dist`, which expects `<req>; extra == "<name>"`; whoever asks for the extra asks for
  the kernel). The default install is reference-only and resolves normally (`k0_install_check.py reference` and
  `no-compiler`, PASS). Alternative kept open: D2 as written, fallback scope "unmatched platforms only". **For the
  design lane and the default-install card** (Q2). Commits 03403733, 2bbab7d2.
- **K0-8 Kernel hash mechanics.** `native/CMakeLists.txt` computes `KERNEL_SOURCE_SHA256` at configure time over
  `src/**` and itself (sorted `sha256  path` lines), the module exports it, and `scripts/kernel_source_hash.py`
  computes the same in Python (`--check` in CI and `tests/test_k0_kernels.py`). The build-info template lives in
  `src/` so it is hashed. `.gitattributes` pins LF for `native/src/**` and `native/CMakeLists.txt` (Windows
  checkouts). Commits 411be244, 71cb47f6.
- **K0-9 Structured return shape.** `structured_probe` returns `((model, root, n-tuple) x 3, T, residual,
  iterations, ((kind, slot, value) x 4))` as Python objects, n as a tuple of C floats. Alternative: n written into a
  caller array (zero-copy) and only indices returned. Commit 411be244.
- **K0-10 Python versions.** `requires-python >= 3.13` as OpenFlowsheet; cibuildwheel builds `cp313-*` only; the
  wheel is tagged `cp312-abi3` (OQ-13). Commit 411be244.
- **K0-11 Compiler flags.** GCC/Clang `-O2 -DNDEBUG -ffp-contract=off -fno-fast-math -fno-unsafe-math-optimizations`
  (release flags replaced, not appended); MSVC `/O2 /DNDEBUG /fp:precise` (VS 2022 does not contract under
  `/fp:precise`; the Windows leg's `fp_selftest` is the check). The flags are in `BUILD_INFO` and in every
  differential report. Commit 411be244.
- **K0-12 CI job set on push and pull request only** (`if: github.event_name != 'workflow_dispatch'`), so the
  release-RC dispatch job lists (RP §6.10, `tests/test_rel_ci_release_rc.py`) are unchanged. Commit 4c340f66.
- **K0-13 Evidence id.** The manifest schema's `work_package` pattern admitted `K01`-`K99` only; one alternative
  `K[0-9][a-z]?` is added (the ADR 0079 stages K0, K1, K3a, ...), as V17C3 was. Commit fb599f81.

- **K0-14 Global state.** `kernels._load`'s `@cache` is allowlisted for gate G20 (`cache` count 50 -> 51). Commit
  7ea6bc37.
- **K0-15 The differential job installs the base requirements only** (lock as constraints, project `--no-deps`), so
  `requirements-windows.lock` stays the check job's alone (R-1063). Commit 6a903197.

## Open questions for the design lane

- **Q1** (K0-6): define "bitwise" for K1+ as raw bits except NaN payloads where the oracle's own payload depends on
  numpy's loop? Default taken: yes for `_dot`; `cubic_roots` strict.
- **Q2** (K0-7): D2's base dependency or the `native` extra? Default taken: the extra (reversible; one line).
- **Q3** (K0-5): record `environment.kernel` with `kernel_source_sha256` classified exact in a numerical-policy
  revision or addendum, or under a name outside the policy's `sha256` audit? Default taken: not recorded until K1.

## Measurements on TR09 (Linux x86-64, glibc 2.41, numpy 2.2.4, active dispatch up to AVX2; evidence/K0)

| item | criterion | measured |
| --- | --- | --- |
| no-op call, median of 10^6 (1000 batches of 1000, loop included) | <= 1 us | 0.026 us |
| structured return (3 slots of C = 2, 4 records), median of 10^6 | <= 5 us expected | 0.945 us |
| zero-copy | asserted | 10^4 calls of varying N, 0 violations; outputs `noconvert`, a float32 or strided argument is a TypeError |
| kernel wheel (cibuildwheel, manylinux_2_28 x86-64, GCC 14.2.1) | <= 2 MB | 59 088 B (local GCC 14.2.0 build 58 059 B) |
| module import (`-X importtime` cumulative, median of 21 interpreters) | <= 10 ms | 2.40 ms (28.35 ms before K0-3's lazy table) |
| self-test | unfused 0.0, subnormal kept | pass (both builds) |
| seed vs oracle, raw bits | 0 differences | random 10^6 states (3 x 10^6 values) 0; near coalescence 50 x 2001 0 (families straddle one/three roots); batch-64 vs single 0; archived 730 290 states (119 131 unique, from 727 967 `cubic_roots` calls in tests/f4 + tests/f5) 0; `_dot` 7 widths x 3 shapes 0 outside NaN payloads (K0-6) |
| local CI-equivalent wall, one leg | recorded | cibuildwheel 21 s (image cached; 53 s first), differential 2.6 s, installs 12 + 17 + 15 + 10 s, t08_dist 12 s: about 1.5 min |

OQ-4: TR09 has no AVX-512 (numpy's active features end at AVX2), so `NPY_DISABLE_CPU_FEATURES` cannot be exercised
here; `kernel-differential` runs it on the x86-64 runner when AVX-512 is active and records the leg's class. OQ-13:
the abi3 (`cp312-abi3`) wheel builds and passes on Linux x86-64 (local and manylinux); the other three legs are
CI's.
