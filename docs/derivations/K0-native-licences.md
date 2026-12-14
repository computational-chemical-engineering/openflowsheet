# K0: the `native` extra's licence audit (MR-12 v03)

Build lane, K0c (2026-12-14). Register entry R-1087 (**proposed**; it goes to the user on the ADR 0079 acceptance
card). Inventory `docs/k0-native-licences.json`; check `scripts/k0_native_licences.py --check`; `MR12_AUDITS_V03
["native"]` in `scripts/m07a_evidence_manifest.py`. Codex K0-CI1 asked for the evidence from each actual repaired
wheel and for three separate lists per wheel; this note follows that.

## §1 What `[native]` installs

`pyproject.toml`: `native = ["openflowsheet-native==0.7.0.dev0"]`. `native/pyproject.toml`: `dependencies = []`,
`license = "Apache-2.0"`, `license-files = ["LICENSE"]`. An install of the extra therefore receives one platform wheel
of `openflowsheet-native` and nothing else. Its build tools are **not** installed: `scikit-build-core==1.2.0` and
`nanobind==3.1.0` (the build-system requirements; nanobind's code is compiled in, its package is not installed),
CMake, `cibuildwheel==4.4.0` and the repair tools it runs (auditwheel, delocate, delvewheel). They run in CI only.

## §2 The evidence: the four repaired wheels of CI 49153390444

Read with `gh run download 49153390444 -p 'kernel-wheel-*'` at `d7e13960` (every kernel job green), not built
locally: the CI wheels are the ones a release would publish. The script parses each binary's own dependency table in
pure Python (ELF `DT_NEEDED`, Mach-O `LC_LOAD_DYLIB`, PE import and delay-import tables).

| wheel | sha256 (first 16) | bundled files | compiled-in code | external runtime dependencies |
| --- | --- | --- | --- | --- |
| manylinux_2_28 x86_64 | `d3e61e6a95eb4b05` | none (auditwheel grafted nothing) | kernel (Apache-2.0); nanobind 3.1.0 (BSD-3-Clause) with tsl-robin-map (MIT); GCC 14.2.1 runtime code (GPL-3.0-or-later WITH GCC-exception-3.1) | libstdc++.so.6, libgcc_s.so.1 (GCC, exception 3.1); libc.so.6, libm.so.6 (glibc, LGPL-2.1-or-later) |
| manylinux_2_28 aarch64 | `7140d2be96e2b1b5` | none | as x86_64 (same GCC string) | as x86_64 |
| macosx_11_0 arm64 | `34624b6761800c1c` | none (delocate grafted nothing) | kernel; nanobind; robin-map; libc++ template code (AppleClang; Apache-2.0 WITH LLVM-exception) | /usr/lib/libc++.1.dylib, /usr/lib/libSystem.B.dylib (macOS) |
| win_amd64 | `3768d1a1147da8bd` | `openflowsheet_native.libs/msvcp140-a4c2229b….dll` (delvewheel 1.13.4; Microsoft, FileVersion 14.40.33810.0) | kernel; nanobind; robin-map; MSVC STL template code and static vcruntime startup objects; delvewheel's `__init__.py` patch (MIT) | python3.dll (CPython, PSF-2.0); VCRUNTIME140.dll, VCRUNTIME140_1.dll (installed by CPython for Windows); KERNEL32.dll and api-ms-win-crt-* (Windows) |

Every other file of each wheel is ours: `openflowsheet_native/__init__.py` and `qualified.toml` (byte-equal to
`native/python/openflowsheet_native/__init__.py` and `native/qualified.toml`, except the Windows `__init__.py`, which
carries delvewheel's 12-line `os.add_dll_directory` patch), `_core.abi3.so` / `_core.pyd`, and the dist-info
(`METADATA`, `WHEEL`, `RECORD`, `licenses/LICENSE` byte-equal to `native/LICENSE`, and on Windows `DELVEWHEEL`). The
full file lists with sha256s are in the inventory.

## §3 Verdicts

- **Permissive:** our kernel (Apache-2.0), nanobind (BSD-3-Clause; its LICENSE sha256 `f305091a…` read from
  `nanobind-3.1.0.dist-info`), tsl-robin-map (MIT, the notice in `include/tsl/robin_map.h`), the delvewheel patch
  (MIT), the libc++ template code (Apache-2.0 WITH LLVM-exception).
- **External, not distributed:** glibc, macOS, Windows and the UCRT, python3.dll, CPython's vcruntime140 pair. The
  wheel loads them; `[native]` does not install them.
- **Ruling required (the brief's stop; not chosen here):**
  1. `gcc-runtime` on both manylinux wheels: libstdc++ template code from its headers, `crtbeginS.o`/`crtendS.o`,
     and what gcc-toolset-14's `libstdc++_nonshared.a` supplies (the binary is stripped, so which objects of it were
     linked cannot be read off; the highest versions it requires are `GLIBCXX_3.4.21` on both, `CXXABI_1.3.11` on
     x86_64).
     GPL-3.0-or-later WITH GCC-exception-3.1: the exception lets compiled output carry any licence. It is copyleft
     text with an exception, so it is not called permissive without a ruling.
  2. `msvc-runtime` on win_amd64: `msvcp140.dll` **bundled** (redistributed by us), plus STL and startup code
     compiled in. Microsoft's Visual Studio licence terms allow redistributing it as Distributable Code; it is
     proprietary, neither copyleft nor an open-source permissive licence. Options the ruling can take: accept the
     redistribution (the common practice of numpy and scipy wheels), or link the MSVC runtime statically (a build
     change, an ADR 0079 matter) so that nothing is bundled.

K0c's check exited 1 while either ruling was open. K0d (below) records codex's rulings and changes the layout.

## §4 K0d: the rulings and the layout (codex K0c-RES, `docs/derivations/K0c-RES-codex.md`)

**GCC (`gcc-runtime`), accepted for MR-12 at K0, scoped, distribution not cleared.** The SPDX expression stays
`GPL-3.0-or-later WITH GCC-exception-3.1`; the row is not relabelled permissive. Scope: the two manylinux_2_28
wheels of `openflowsheet-native` built by CI's `kernel-wheels` job; not generalized to other wheels or to
redistributed libraries. The toolchain, read in CI's pinned image (`quay.io/pypa/manylinux_2_28_x86_64@sha256:0f9ea132…`,
cibuildwheel 4.4.0's pin, the image the CI run used): `g++ (GCC) 14.2.1 20250110 (Red Hat 14.2.1-11)` from
gcc-toolset-14, GNU ld 2.41-4.el8_10.1. The link of `_core.abi3.so`, traced with `ld -t -t` in a diagnostic
build (same command as CI, plus `LDFLAGS="-Wl,-t,-t -v"`; not shipped), takes from the GCC runtime exactly:

| file | package | what |
| --- | --- | --- |
| `crtbeginS.o`, `crtendS.o` | gcc-toolset-14-gcc 14.2.1-11.el8_10 | GCC's crtstuff (as linked) |
| `libstdc++_nonshared.a(eh_ptr80.o)`, `(eh_call.o)`, `(eh_terminate.o)` | gcc-toolset-14-libstdc++-devel 14.2.1-11.el8_10 | the libstdc++ symbols the system libstdc++.so.6 lacks (as linked) |
| libstdc++ headers | the same | template code instantiated in our and nanobind's translation units |

No member of `libgcc.a`, `libgcc_eh.a` is linked (`libgcc_s.so.1` and `libstdc++.so.6` stay external). Why the
compilation is eligible under the GCC Runtime Library Exception 3.1: the Independent Modules are our kernel
(`native/src`, Apache-2.0) and nanobind 3.1.0 with robin-map (BSD-3-Clause, MIT), none derived from GCC; they are
compiled by GCC itself (`g++ -O2 -DNDEBUG -fPIC -ffp-contract=off -fno-fast-math -fno-unsafe-math-optimizations`,
C++17, plus nanobind's own flags) and linked with collect2/ld; no `-fplugin` is given (collect2's
`liblto_plugin.so` is GCC's own and no LTO is requested), and no intermediate representation leaves GCC for a
GPL-incompatible tool. The exception notices: GCC's runtime sources carry its standard header, GPL-3.0-or-later
with the Section 7 additional permission of the GCC Runtime Library Exception 3.1 (the rpm licence fields list
`GPL-3.0-or-later WITH GCC-exception-3.1` among others; the Red Hat `nonshared80` sources of the three objects were
not read here, which the ruling's scope should note); exception 3.1 requires no notice in the Target Code.
aarch64: the same toolchain string; its link set was not traced (no aarch64 emulation on the workstation): an
open measurement, not a different ruling.

**glibc's `crti.o`/`crtn.o` (`glibc-crt`), accepted-scoped (codex K0d-RES), distribution held.** The same trace shows glibc-devel 2.28-251.el8_10.53's
`crti.o` and `crtn.o` linked in (the `.init`/`.fini` prologue and epilogue; no member of `libc_nonshared.a` or
`libmvec_nonshared.a`). Upstream `sysdeps/x86_64/crti.S` at glibc-2.28: LGPL-2.1-or-later with "unlimited
permission to link the compiled version of this file with other programs, and to distribute those programs
without any restriction coming from the use of this file". The terms are clear; the verdict is a ruling (codex:
do not generalize the GCC one). Codex K0d-RES (`docs/derivations/K0d-RES-codex.md`) accepts the row for MR-12's
K0 inventory on the traced x86_64 manylinux_2_28 image only, distribution held: no aarch64, no other object. The
row records the pin, the trace, both headers at the tag (`crti.S`, `crtn.S`, read by K0d2, the same header in
each) and the exception (`GCC-exception-2.0`); `--check` passes on it and `--check --release` fails (held).

**MSVC compiled-in code (`msvc-runtime`), accepted for MR-12 at K0, scoped, distribution not cleared.** Scope:
the win_amd64 wheel, the STL template code and the static vcruntime startup objects compiled in. Their terms:
microsoft/STL publishes the STL headers as Apache-2.0 WITH LLVM-exception (the runner's copies were not read);
the startup objects come from `vcruntime.lib`/`msvcrt.lib` under the Visual Studio licence terms of the runner's
installation. The Visual Studio 2022 Distributable Code list (read 2026-12-14) names files to copy unmodified
with a program and says nothing about object code linked from the static libraries: **unverified**, so Windows
native distribution is held (codex), the pure path unaffected. Not `/MT`.

**Windows layout.** `msvcp140.dll` is excluded (`msvc-redist-dll`, verdict `excluded`): the repair is
`delvewheel repair --exclude msvcp140.dll -w {dest_dir} -v {wheel}` (`native/pyproject.toml`). With nothing left to
graft, delvewheel 1.13.4 copies the wheel unchanged: no `openflowsheet_native.libs/`, no `__init__.py` patch, no
`DELVEWHEEL` record. `MSVCP140.dll` becomes a runtime dependency (`msvc-runtime-system`, external) that the system's
Visual C++ x64 Redistributable provides; `kernels.py` falls back (`auto`) or names the Redistributable (`native`)
when it is missing. An app-local DLL stays a possible later convenience, only with codex's conditions (the
distributor's VS or Build Tools rights, the exact REDIST source and version, unmodified bytes against
delvewheel's rename or patch, the downstream terms, an owner of security updates); not built.

**Notices.** Every wheel carries `native/LICENSE`, `third_party/nanobind/LICENSE` (BSD-3-Clause, byte-equal to
`nanobind-3.1.0/LICENSE` of PyPI's sdist, sha256 `6661e3dc…`, and to the wheel's dist-info licence) and
`third_party/tsl-robin-map/LICENSE` (MIT, byte-equal to `nanobind-3.1.0/ext/robin_map/LICENSE`) under
`.dist-info/licenses/` (`license-files`); the sdist carries them at the same paths. No delvewheel patch remains,
so no delvewheel notice is needed; a wheel with the patch fails. The GCC, glibc-crt and LLVM exceptions need no
notice in compiled output.

**The check.** A `ruling-required` row passes only with `status: accepted-scoped`, a scope, a distribution status
and an evidence file of the repository; a pending or rejected ruling fails (tests). `--check` alone checks the
recorded facts, and says so; `--check --wheels DIR [--sdist F] [--nanobind-sdist F]` checks actual artifacts; rows
read from CI run 49153390444 (before this layout) are pending a refresh, and `--release` (step 17c) fails on
them.
