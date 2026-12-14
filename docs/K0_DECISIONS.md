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

## K0b

Work order `docs/briefs/LINE07-K0b.md`: codex's review at 9bb4038b (`docs/derivations/K0-RES-codex.md` on main),
binding before the four-leg CI run. No native source, OFS number, digest or manifest changed; the kernel hash stays
`6fb1c744...`.

- **K0-16 The leg's class is fixed before the differential** (codex, `ci.yml:1314`). `scripts/k0_leg_class.py`
  compares the leg's §7.6a fingerprint (platform, libc, numpy and its active dispatch, the kernel's compiler,
  version, flags and processor, `KERNEL_SOURCE_SHA256`) with `tests/data/k0_fingerprints.json`: `reference` (a
  recorded fingerprint; bitwise binds), `non-reference` (darwin-arm64, linux-aarch64, win32-amd64; §7.6b binds),
  `unqualified` (anything else; §7.6b binds, the raw bitwise counts recorded, pending review). The CI step runs the
  differential once under that class and fails on any failure; the old retry of a failed strict run as
  non-reference is gone. The registry holds TR09's two bitwise runs (manylinux_2_28 GCC 14.2.1 and local GCC
  14.2.0), each with its evidence file. Dry classification (`--dry`, `test_leg_class_is_fixed_by_the_environment`):
  TR09 both builds reference; ubuntu-latest (glibc 2.39), AVX-512 off or default dispatch, unqualified;
  ubuntu-24.04-arm, windows-latest, macos-latest non-reference; TR09 with other kernel sources unqualified. Run of
  the CI step's own script on TR09: `default-dispatch: reference, pass`, exit 0; with `_dot`'s exception switched
  off (296 NaN-payload differences): `default-dispatch: reference, FAIL`, exit 1 (the old step would have passed it
  as non-reference). **Consequence for CI:** no CI leg is `reference`; the x86-64 leg's bitwise counts are
  diagnostics until a reviewer registers its fingerprint. Alternative: register CI's x86-64 fingerprint on its
  first bitwise run without review. Commit 6c8f115f.
- **K0-17 Q1 ruled (codex): the `_dot` NaN exception is narrow.** `tests/k0_differential_support.py` `compare`
  allows a difference only where native and oracle are both NaN and only with `nan_payload=False` (`_dot` alone);
  signed zeros, infinities, finite values and NaN against non-NaN keep raw bits; `cubic_roots` strict; no mask,
  decision or digest is compared under it. Reports carry `raw_differences`, `allowed_differences`, `failures`
  separately. At the head on TR09: 3 625 526 values, 296 raw, 296 allowed (all `_dot`, widths 5-20), 0 failures.
  `test_oracle_nan_payload_is_not_defined` records the payloads (`0x7ff8...` batch, `0xfff8...` single on TR09) and
  requires NaN only. Comparator tests: constructed NaNs of four sign/payload patterns (allowed 4 / strict 4
  failures), six rejected mismatches beside allowed NaN pairs, the §7.6b judge. Mutant (allowed widened to "either
  NaN"): the NaN-vs-1.0 and NaN-vs-inf cases fail (2 failed, 6 passed); restored, 8 passed. Commit 6c8f115f.
- **K0-18 Q2 ruled (codex): K0-7 stands; the version is pinned at selection too.** `kernels.select` requires
  `openflowsheet_native.__version__ == openflowsheet.__version__` before the hash: `auto` falls back, `native`
  raises `KernelError` with the cause and `kernels.INSTALL` (`pip install "openflowsheet[native]==<v>"
  --only-binary openflowsheet-native`). A yanked kernel wheel: the exact pin still resolves a yanked file (PEP 592),
  so "yanked" reaches the runtime only as a missing package, tested as such. No runtime download: an import audit
  of `kernels.py` and the missing-package test with sockets blocked. Installs on TR09 at d15905fc: reference PASS
  (9 steps), no-compiler PASS (18; binary-only with only the sdist on offer: "No matching distribution found for
  openflowsheet-native==0.7.0.dev0", exit 1 in 0.3 s, no build), native PASS (7, binary-only). `k0_measure` rows
  carry `backend` (timed: native; selection under `OFS_KERNEL`): noop 0.026 us, structured 0.993 us, import 2.52 ms.
  Commit d15905fc.
- **K0-19 Q3 ruled (codex): K0-5's deferral holds only while no native solve exists.** Before K1 wires any kernel
  into a solve, K1 must register first: a versioned numerical-policy revision or addendum classifying the kernel
  hash exactly, with an additive `environment` schema member; the old policy bytes and hash kept, and pre-native
  bundles replaying unchanged; no renaming to evade the `sha256` audit. The record carries the actual per-kernel
  backend map (mixed dispatch is possible), the kernel source hash and the built binary's build fingerprint;
  `kernels.provenance()` today reports the seed's selection, which cannot say what executed, so it is replaced, not
  extended. The backend enters the mode comparison, not the scientific model identity. Tests codex names: missing
  legacy member vs reference, native vs reference, two binaries from the same sources, mixed backends, each on v1
  and v2 manifests; no exact replay across distinct or unknown native fingerprints. No code in K0.
- **K0-20 The v0.1 harvest denominator is a frozen set** of the 18 ids (P00-P03, K01-K06, T01-T07, T05b), each
  asserted present in `evidence/`; (18, 232) holds. No manifest text changed, so no harvest row, `HARVEST_SIZE` or
  support-matrix change. Commit feca44d2.

### Open for the design lane (K0b)

- **Q4** (K0-16): may a CI leg's fingerprint become `reference` by registry entry after review of its first bitwise
  run, and does the match include `KERNEL_SOURCE_SHA256` (then every kernel source change re-registers)? Default
  taken: yes to both, nothing registered yet.

## K0c

CI fix round of CI 49153390444 at d7e13960 (every kernel job green; every check leg and default-install fail 4
tests): the `native` extra's MR-12 audit, the v0.1 changelog filter, the ARM NaN partition (codex K0-CI1), the Q4
evidence archive.

- **K0-21 The v0.1 set has one definition, `tests/v0_1_support.py`.** `V0_1_PACKAGES` (the 18 ids of K0-20) moved
  there from `tests/test_t08_w2_support_envelope.py`; the changelog test reads `V0_1_REVIEWED = V0_1_PACKAGES |
  {"T08"}` instead of the glob `evidence/[PKT]*/*/manifest.json`, which matched `K0` (and would match `PERF`). The
  v0.1.0 changelog's review table has had a `T08` row since the release (CHANGELOG.md:837, `tested`): the release's
  own package is reviewed in it, so the union, not the bare 18, is the table's set. Alternative: drop the T08 row
  from the table (changes a released text). Reversible by: the one line in `tests/v0_1_support.py`.
- **K0-22 The raw count is partitioned (codex K0-CI1), diagnostics only.** `k0_differential_support.partition`
  splits `raw` into `raw_nan_sign_only`, `raw_nan_payload`, `raw_opposite_zeros`, `raw_finite_other`,
  `raw_nonfinite_mismatch`, asserts the sum, and every `compare` report carries the five; `nan_patterns` adds each
  side's NaN bit patterns to the two `cubic_roots` comparisons, and `test_missing_root_sentinel_bits` records the
  sentinel bits. No judge reads them; Q1 unchanged (`_dot` alone has the allowance). TR09 (x86-64, numpy 2.2.4, the
  CI 49153390444 manylinux x86-64 wheel): `np.nan`, `np.sort`'s NaN slots, the oracle's and the native missing roots
  are all `0x7ff8000000000000`; random states 1,901,900 NaN slots each side, near coalescence 126,100, every class
  0. The ARM split (raw 1,901,921 and 126,100 at d7e13960) waits for the next CI run's report.
- **K0-23 The `native` extra's MR-12 audit** is `docs/derivations/K0-native-licences.md` (a note of its own, not a
  section here: `MR12_AUDITS_V03` names an audit file), inventory `docs/k0-native-licences.json`, check
  `scripts/k0_native_licences.py --check`, register R-1087 (**proposed**; next free over HEAD, main, wp/VR, wp/PERF
  and every other ref: the highest heading was R-1086; the heading keeps the ` — ` the measure matches). The record
  is read from the four repaired `kernel-wheel-*` artifacts of CI 49153390444 (codex K0-CI1), three lists per wheel
  parsed from the binaries in pure Python. **The check exits 1 while `gcc-runtime` and `msvc-runtime` have no
  recorded ruling** (the brief's licence stop): `tests/test_k0_native_licences.py` pins exactly those two open rows,
  so CI stays green while step 17c at a release candidate fails until the ruling is recorded (a `ruling` field on the
  component, and that test moved). Alternative: a passing check with the rows flagged (the measure would then close
  the extra before anyone ruled). Reversible by: `problems()`'s ruling clause. `MR12_AUDITS_V03["native"]`,
  `v03_rc.NEW_SINCE_V0_2_0`, `STEP17C_LABELS` and the four pinned tests now carry three extras; each still fails for
  an extra without an entry. Not done: a 0.7 release line's `MR12-native` row (no `release/lines/0.7.json` yet), and
  V03 spec §9.3/V03.A11's text (a released v0.3 spec, unchanged).

## K0d

Codex K0c-RES points 1-3 (`docs/derivations/K0c-RES-codex.md`; brief `docs/briefs/LINE07-K0d.md`). The note is
`docs/derivations/K0-native-licences.md` §4; the numbers are there and in `docs/k0-native-licences.json`.

- **K0-24 Record v2: rulings, notices, Windows layout, per-row sources.** A `ruling-required` row passes only with
  `ruling.status == "accepted-scoped"`, a scope, a distribution status and an evidence file in the repository; a
  pending, rejected, string or evidence-less ruling fails (tests). `gcc-runtime` and `msvc-runtime` carry codex's
  rulings, **scoped, accepted for MR-12 at K0, distribution not cleared** (the ADR 0079 card decides). The bundled
  msvcp140.dll is its own component `msvc-redist-dll`, verdict `excluded`; the system one is `msvc-runtime-system`
  (external). Each component whose terms want a notice names it; every wheel must carry it under
  `.dist-info/licenses/` byte-equal to `native/<path>`, which must equal its source (nanobind 3.1.0's PyPI sdist,
  sha256 `6661e3dc…`; `--nanobind-sdist` checks the bytes). Components are re-derived from the recorded names on
  every check, so a table change re-classifies old rows. Alternative: a ruling string (K0c). Reversible by: revert
  6687fa9f.
- **K0-25 Pending rows and `--release`.** Rows of CI run 49153390444 (before this layout) are pending under
  `--check` and fail under `--check --release`, which `MR12_AUDITS_V03["native"]["check"]` now names (ac54667d), so
  step 17c cannot pass on a stale row. Alternative: a plain `--check` failing at this head on the three stale rows
  (the brief's step 4 refreshes them from the next CI run). Reversible by: revert ac54667d and `_pending`.
- **K0-26 The x86-64 row is a local build** (b3faf883): cibuildwheel 4.4.0 with podman in CI's pinned image
  (`manylinux_2_28_x86_64@sha256:0f9ea132…`) at 6687fa9f, wheel sha256 `34bbc3508c9f32b8…`; notices present and
  byte-equal, nothing bundled. `docs/derivations/K0c-RES-codex.md` is copied byte-equal from the orchestrator's line
  (393ed189) as the rulings' evidence file (identical bytes merge cleanly).
- **K0-27 STOP for codex: `glibc-crt`.** K0d's link trace (`ld -t -t`, diagnostic build only) shows glibc-devel
  2.28-251.el8_10.53's `crti.o`/`crtn.o` linked into `_core.abi3.so`, next to GCC's crtbeginS/crtendS and
  `libstdc++_nonshared.a(eh_ptr80.o, eh_call.o, eh_terminate.o)`. Terms clear (LGPL-2.1-or-later with glibc's
  unlimited link-and-distribute permission); the verdict is not mine and the GCC ruling is not generalized, so the
  row is open and `--check` exits 1 on it alone (`tests/test_k0_native_licences.py` pins it). aarch64's link set is
  not traced (no emulation here).
- **K0-28 STOP for codex: MSVC compiled-in terms unverified.** The VS 2022 Distributable Code list names files to
  copy, not object code linked from `vcruntime.lib`/`msvcrt.lib`; the runner's VS licence terms and STL headers
  were not read. The scoped ruling is recorded as the brief says, with Windows native distribution held.
- **K0-29 Question for codex, nothing changed:** `License-Expression` of the kernel wheel stays `Apache-2.0`
  although it now ships BSD-3-Clause and MIT notices for compiled-in code (`Apache-2.0 AND BSD-3-Clause AND MIT`
  would describe the binary).

**CI expectation (next run on wp/K0).** Windows `kernel-wheels`: delvewheel prints `no external dependencies are
needed` and copies the wheel; no `openflowsheet_native.libs/`, no `DELVEWHEEL`, `__init__.py` byte-equal to
`native/python/…`; `_core.pyd` imports `MSVCP140.dll` (`msvc-runtime-system`); the self-test passes with the runner's
Redistributable, and `test_the_windows_runtime_is_present_on_this_host` runs on the Windows check leg. Every wheel
and the sdist carry the three notices. Refresh (the orchestrator runs it; `D=~/.cache/line07/k0/ci-<RUN>`):

    gh run download <RUN> -p 'kernel-wheel-*' -D $D && gh run download <RUN> -n kernel-sdist -D $D/sdist
    python scripts/k0_native_licences.py --wheels $D --commit <SHA> --ci-run <RUN> --write
    python scripts/k0_native_licences.py --check --release --wheels $D \
        --sdist $D/sdist/openflowsheet_native-0.7.0.dev0.tar.gz --nanobind-sdist <nanobind-3.1.0.tar.gz>

Fact, out of K0d's scope (orchestrator, CI 49241525454 at 4efce718): `kernel-differential` ubuntu-latest, an
AVX512_SPR/FP16 runner, unqualified: avx512-disabled passes, default-dispatch fails under 6b (random states 502 of
3,000,000 values, first (5109,0) native nan vs oracle 2.3654e-51; batch vs single 1 of 12288); taken to codex. That
run's check.sh failed on every leg on one ruff E501 (`tests/test_m07a_harvest.py:136`), shortened in K0d.

Expected: all four rows from `<RUN>`, zero pending, only `glibc-crt` failing until it is ruled; then
`tests/test_k0_native_licences.py`'s `PENDING`, `test_the_rows_sources`, `test_the_three_lists_of_each_wheel` (Windows
bundles nothing, no `delvewheel-patch`, `MSVCP140.dll` external) and the layout test move with it.

## K0d2

Codex K0d-RES (`docs/derivations/K0d-RES-codex.md`, verbatim from main; brief `docs/briefs/LINE07-K0d2.md`).

- **K0-30 DECISION: `--release` fails on a held distribution.** Codex: "preserve release failure". Before K0d2
  `--check --release` failed only on the pending rows and the open glibc row, so a refresh plus the glibc ruling
  would have let step 17c pass while every ruling says distribution is not cleared. Now an accepted ruling whose
  `distribution` does not begin with `cleared` (`DISTRIBUTION_CLEARED`) fails under `--release` ("<component>:
  distribution held (...)"); plain `--check` is unchanged. Only the user's card can write `cleared`. Tests:
  `test_release_fails_while_distribution_is_held` (every row refreshed by hand, `PRE_K0D_RUNS` emptied: the held
  rulings still fail; `cleared: test` lifts them). Alternative: a boolean field in the ruling. Reversible by:
  revert this commit.
- **K0-27 closed: `glibc-crt` accepted-scoped (codex K0d-RES).** The row's ruling: `accepted-scoped`, scope MR-12
  at K0 inventory, the traced x86_64 manylinux_2_28 image only (glibc-devel 2.28-251.el8_10.53's `crti.o`,
  `crtn.o`), not aarch64, no other object; distribution held; evidence `docs/derivations/K0d-RES-codex.md` (copied
  byte-equal from main). The `read` carries the pin, the image digest, the trace (K0-native-licences.md §4), both
  headers at `glibc-2.28` (K0d2 fetched both: crti.S sha256 `267360e7…`, crtn.S `a0b9e5ad…`, the same LGPL-2.1+
  header and link exception; codex had read the tagged crti.S and the current crtn.S) and `GCC-exception-2.0`.
  `--check`: pass (0 problems, 3 pending refresh). `--check --release`: FAIL, 11 problems (8 layout gaps of the
  pending rows, 3 held distributions). Tests: the row's facts, and a stripped scope, a stripped evidence or a
  missing evidence file fails it.
- **K0-31 DECISION: a ruling covers the artifacts it names, no others.** Without it the glibc ruling, scoped to the
  traced x86_64 wheel, would also close the aarch64 row's `glibc-crt` (inferred from the toolchain through
  `COMPANIONS`, never traced): the generalization codex rejected. Each ruling now carries `artifacts` (gcc-runtime:
  both manylinux wheels, as its K0c-RES scope says; glibc-crt: `kernel-wheel-ubuntu-latest`; msvc-runtime:
  `kernel-wheel-windows-latest`), required like its scope. A ruled component in a wheel outside them is
  **pending under `--check`** (as the pre-K0d rows are, so CI stays green and the brief's `--check` PASS holds) and
  **fails under `--release`**. At this commit: `--check` pass (0 problems, 4 pending: 3 rows + "kernel-wheel-ubuntu-24.04-arm:
  glibc-crt is outside its ruling's scope"); `--check --release` FAIL, 12 problems (8 layout gaps, 3 held, 1
  outside). The summary reads "pending a refresh or a ruling". Closing aarch64 needs its own trace and a ruling.
  Alternative: the scope in text only (the check passing aarch64 silently), or the gap failing `--check` (CI red
  until an aarch64 trace). Reversible by: revert this commit. **Question for the orchestrator** (report).
- **K0-28 answered: MSVC held, with codex's release list (codex K0d-RES).** No status change: `msvc-runtime` stays
  accepted-scoped, distribution not cleared. Its `distribution` now ends with `MSVC_RELEASE_LIST`, what any Windows
  release must capture first: (1) the runner's actual Visual Studio edition and toolset with the matching licence
  terms; (2) a link map separating the included archive members from the imports; (3) the STL header terms; (4) the
  applicable redistribution grant and its conditions for the compiled startup objects (the Distributable Code DLL
  list alone is insufficient); unresolved rights escalate to the owner or legal (codex's link:
  learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution). `--release` fails on the row (held).
  Test: `test_msvc_stays_held_with_codex_k0d_res_release_list`.
- **K0-29 answered: the wheel's licence expression (codex K0d-RES).** scikit-build-core 1.2.0 (the pin) carries it
  without a plugin dependency: an in-tree `[[tool.dynamic-metadata]]` provider, `native/build_support/licence.py`
  (`{path = "build_support", module = "licence:Licence"}`), using the backend's `build_state` hook (the sdist gets
  `Apache-2.0`, every wheel, editable and metadata build `Apache-2.0 AND BSD-3-Clause AND MIT`) and its
  `dynamic_wheel` hook (the sdist's PKG-INFO marks `Dynamic: License` and `Dynamic: License-Expression`, core
  metadata 2.2). `native/pyproject.toml`: `dynamic = ["license"]`, no static value; the sdist includes the
  provider and excludes `__pycache__`. The sdist holds our sources and the three notices only (checked: no other
  `third_party/` file). Measured (local build in a scratch venv with scikit-build-core 1.2.0, nanobind 3.1.0;
  `python -m build --no-isolation`, wheel built from the sdist): PKG-INFO `Metadata-Version: 2.4`,
  `License-Expression: Apache-2.0`, `Dynamic: License`, `Dynamic: License-Expression`, three `License-File`;
  METADATA `License-Expression: Apache-2.0 AND BSD-3-Clause AND MIT`, the same three `License-File`, the three
  notices under `.dist-info/licenses/`. The checker: the record's `distribution.license` is now
  `{static, dynamic, providers, wheel, sdist}`; `licence_problems` (the wheel's expression is the AND of the
  notices' components, the sdist's ours, the declaration dynamic); `--sdist` checks PKG-INFO and no extra
  third-party file; `--wheels` each wheel's METADATA. Root `openflowsheet` stays `Apache-2.0` (tested). The
  end-to-end test `test_a_built_sdist_and_wheel_metadata` skips where scikit-build-core is not installed (the
  repository venv and, likely, CI's test legs); K0d2 ran it in the scratch venv: 1 passed. The CI wheels at the
  next run, read by the refresh command, are the real artifacts check.
