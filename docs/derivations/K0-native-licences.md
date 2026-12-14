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

`--check` exits 1 while either ruling is open; the record then gets a `ruling` field per component and the check
passes. Step 17c at a release candidate runs the check, so 0.7.0 cannot ship the extra unruled.
