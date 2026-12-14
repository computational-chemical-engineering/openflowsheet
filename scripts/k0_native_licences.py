"""K0c (ADR 0079 D2; MR-12 v03; DECISION K0-23), K0d (codex K0c-RES): the `native` extra's licence
inventory, and its checker.

`pip install openflowsheet[native]` installs one distribution, `openflowsheet-native`, as one
platform wheel and nothing else (`dependencies = []`). The record, `docs/k0-native-licences.json`,
is read from the **repaired wheels themselves** (codex K0-CI1): for each of the four
`kernel-wheel-*` artifacts, the wheel's sha256, where it was built (`source`: a CI run, or a local
cibuildwheel build in CI's pinned image), every file in it, and three separate lists:

- `bundled`: files the repair step (auditwheel, delocate, delvewheel) grafted into the wheel;
- `compiled_in`: the code compiled or linked into the extension module (our kernel, nanobind and
  the robin-map it carries, the toolchain's runtime code), from the build declaration and the
  binary's own compiler identification;
- `runtime_dependencies`: what the extension module loads from outside the wheel, parsed from the
  binary (ELF `DT_NEEDED`, Mach-O `LC_LOAD_DYLIB`, PE import and delay-import tables), the
  bundled libraries' own imports included. These are not installed by `[native]`.

Each list entry names a component of `COMPONENTS`, the hand audit: SPDX expression, what was read,
and a verdict: `permissive`, `external` (not distributed by the wheel), `excluded` (must not be in
a wheel), or `ruling-required` (a licence that is neither plainly permissive nor copyleft-free in
its own text). A `ruling-required` component passes only with a `ruling` whose `status` is an
affirmative scoped acceptance (`RULINGS_ACCEPTED`), with its `scope`, the `artifacts` it covers,
its `distribution` status and an `evidence` file of the repository (codex K0c-RES 3: a pending or
a rejected ruling fails); in a wheel its `artifacts` do not name, the component is pending under
`--check` and fails under `--release` (codex K0d-RES: no generalization).
A component whose terms ask for their notice to accompany the code names the notice
(`NOTICES`): every wheel carries it under `.dist-info/licenses/` byte-equal to the committed copy,
and the committed copy is byte-equal to its source (codex K0c-RES 3).

`--check` without `--wheels` checks **the recorded facts only**: it regenerates the record from
the per-wheel facts it carries and the repository's declarations (the extra, the distribution's
metadata, its notices, the build pins) and compares bytes. Rows read from a CI run before K0d's
layout (`PRE_K0D_RUNS`) are reported as pending a refresh, not as failures; `--release` (step
17c) fails on them, and on every accepted ruling whose distribution is not cleared (codex K0d-RES:
the release failure is preserved while distribution is held). `--check --wheels DIR` checks
**the actual repaired artifacts**: each `DIR/kernel-wheel-*/*.whl` present is read again and must
equal its row, and its METADATA's `License-Expression` the wheel's (K0-29); `--sdist FILE`
checks the sdist's notices, that it holds no other third-party file and its PKG-INFO's
expression (ours, `Dynamic`), and `--nanobind-sdist FILE` the committed notices against
nanobind's own sdist.
It exits 1 on a byte difference, on an unaudited item, on a missing or changed notice, on an
excluded component in a wheel, or on a `ruling-required` component without an accepted ruling.

Usage:
    python scripts/k0_native_licences.py --wheels DIR --commit SHA [--ci-run N] --write
    python scripts/k0_native_licences.py --check [--release] [--wheels DIR] [--sdist FILE]
        [--nanobind-sdist FILE]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import struct
import sys
import tarfile
import tomllib
import zipfile
from email.parser import HeaderParser
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RECORD = ROOT / "docs" / "k0-native-licences.json"
FORMAT = "k0-native-licences-v2"
EXTRA = "native"
WORKFLOW = ".github/workflows/ci.yml"
#: CI runs whose wheels predate K0d's layout (msvcp140.dll bundled, no third-party notices): K0c
#: read run 49153390444 at d7e13960. Their rows are pending a refresh from a later run.
PRE_K0D_RUNS = (49153390444,)
#: How a `local` row was built (K0d): CI's own build step, on this workstation.
LOCAL_BUILDER = (
    "cibuildwheel 4.4.0 --platform linux, podman, CIBW_ARCHS=x86_64, image "
    "quay.io/pypa/manylinux_2_28_x86_64@sha256:"
    "0f9ea13290d1f6b5c77cffbade29e127b0b1905a240afa4d79a18f5276c1a08d (cibuildwheel's pin)"
)
ARTIFACTS = (
    "kernel-wheel-ubuntu-latest",
    "kernel-wheel-ubuntu-24.04-arm",
    "kernel-wheel-macos-latest",
    "kernel-wheel-windows-latest",
)
#: K0d2 (codex K0d-RES, K0-29): the kernel distribution's licence expression per artifact, from
#: its in-tree scikit-build-core metadata provider (wheel and sdist differ, `Dynamic` in the sdist).
LICENCE_PROVIDER = "native/build_support/licence.py"
#: The only ruling status that closes a `ruling-required` row (codex K0c-RES 3).
RULINGS_ACCEPTED = ("accepted-scoped",)
#: How an accepted ruling's `distribution` begins once the user's card has cleared it; anything else
#: (`not cleared: ...`, `held ...`) fails `--release` (DECISION K0-30).
DISTRIBUTION_CLEARED = "cleared"
#: nanobind's sdist at the build pin, as PyPI serves it (sha256 of the file).
NANOBIND_SDIST = {
    "file": "nanobind-3.1.0.tar.gz",
    "sha256": "6661e3dc1434d78781ccf7913442d90361dab395c3424efadb63bbb6ddea7ea3",
}
#: The notices every wheel and the sdist carry (path under `native/`, which is also the path under
#: `.dist-info/licenses/` and in the sdist), and the source each copy is byte-equal to.
NOTICES: dict[str, dict[str, str]] = {
    "LICENSE": {"component": "openflowsheet-native", "source": "native/LICENSE (ours)"},
    "third_party/nanobind/LICENSE": {
        "component": "nanobind",
        "source": "nanobind-3.1.0.tar.gz member nanobind-3.1.0/LICENSE (= the wheel's "
        "nanobind-3.1.0.dist-info/licenses/LICENSE)",
        "member": "nanobind-3.1.0/LICENSE",
        "source_sha256": "f305091a4e57805870b217a28ea4b1f16610eece8457d2370f822a9696b75836",
    },
    "third_party/tsl-robin-map/LICENSE": {
        "component": "tsl-robin-map",
        "source": "nanobind-3.1.0.tar.gz member nanobind-3.1.0/ext/robin_map/LICENSE (the "
        "headers compiled in, ext/robin_map/include/tsl/*.h, carry the same MIT notice)",
        "member": "nanobind-3.1.0/ext/robin_map/LICENSE",
        "source_sha256": "11f2c685ba565a31aef1219f63a7a8845602c97bff70016b9e3278dfe51a2ec5",
    },
}
_K0C_RES = "docs/derivations/K0c-RES-codex.md"
_K0D_RES = "docs/derivations/K0d-RES-codex.md"
#: Codex K0d-RES (K0-28): what a Windows release needs before the MSVC row's distribution can clear.
MSVC_RELEASE_LIST = (
    "Before any Windows release (codex K0d-RES): (1) the runner's actual Visual Studio edition "
    "and toolset, with the matching licence terms; (2) a link map separating the archive members "
    "included from the imports; (3) the STL header terms; (4) the applicable redistribution grant "
    "and its conditions for the compiled startup objects (the Distributable Code DLL list alone is "
    "insufficient); unresolved rights escalate to the owner or legal"
)
_NOT_CLEARED = "not cleared: the ADR 0079 acceptance card decides distribution"

#: The hand audit (K0c, 2026-12-14; K0d the same day). `read` says what the identification
#: rests on; `notice` names the `NOTICES` entry the component's terms require in each wheel.
COMPONENTS: dict[str, dict[str, Any]] = {
    "openflowsheet-native": {
        "spdx": "Apache-2.0",
        "read": "native/LICENSE (sha256 in `distribution`), the wheel's dist-info licence file "
        "byte-equal to it; our own kernel sources native/src/*",
        "verdict": "permissive",
        "notice": "LICENSE",
    },
    "nanobind": {
        "spdx": "BSD-3-Clause",
        "read": "nanobind 3.1.0 (the build pin), nanobind-3.1.0.dist-info/licenses/LICENSE sha256 "
        "f305091a4e57805870b217a28ea4b1f16610eece8457d2370f822a9696b75836: Copyright (c) 2022 "
        "Wenzel Jakob, three BSD clauses (clause 2: the notice in the documentation or other "
        "materials provided with a binary distribution); its headers and src/*.cpp compile into "
        "the module, every one with the line naming that BSD licence",
        "verdict": "permissive",
        "notice": "third_party/nanobind/LICENSE",
    },
    "tsl-robin-map": {
        "spdx": "MIT",
        "read": "nanobind 3.1.0's ext/robin_map (Copyright (c) 2017 Thibaut Goetghebuer-Planchon, "
        "the MIT notice in include/tsl/robin_map.h and in ext/robin_map/LICENSE of nanobind's "
        "sdist); nanobind's internals use it",
        "verdict": "permissive",
        "notice": "third_party/tsl-robin-map/LICENSE",
    },
    "delvewheel-patch": {
        "spdx": "MIT",
        "read": "the `# start delvewheel patch` block delvewheel 1.13.4 inserts into "
        "openflowsheet_native/__init__.py when it grafts a DLL; delvewheel is MIT. Since K0d "
        "nothing is grafted, so no patch: a wheel that carries one fails (no notice shipped)",
        "verdict": "permissive",
        "notice": "third_party/delvewheel/LICENSE",
    },
    "gcc-runtime": {
        "spdx": "GPL-3.0-or-later WITH GCC-exception-3.1",
        "read": "GCC 14.2.1 20250110 (Red Hat 14.2.1-11, gcc-toolset-14 in manylinux_2_28; the "
        "binary's `GCC: (GNU)` string). Linked into _core.abi3.so on x86_64 (K0d, `ld -t -t` of "
        "CI's build in CI's pinned image): crtbeginS.o and crtendS.o (gcc-toolset-14-gcc "
        "14.2.1-11.el8_10) and libstdc++_nonshared.a(eh_ptr80.o, eh_call.o, eh_terminate.o) "
        "(gcc-toolset-14-libstdc++-devel 14.2.1-11.el8_10); no member of libgcc.a or "
        "libgcc_eh.a; plus libstdc++ template code from its headers. libstdc++.so.6 and "
        "libgcc_s.so.1 are `gcc-runtime-system`. aarch64: same toolchain string, link set not "
        "traced (no aarch64 emulation here). docs/derivations/K0-native-licences.md §4 has the "
        "eligibility (independent modules, inputs, flags, no plugins, the notices)",
        "verdict": "ruling-required",
        "ruling": {
            "status": "accepted-scoped",
            "scope": "MR-12 at K0: the manylinux_2_28 x86_64 and aarch64 wheels of "
            "openflowsheet-native built by CI's kernel-wheels job with GCC 14.2.1 "
            "(gcc-toolset-14); exception-covered compiled output (GCC Runtime Library "
            "Exception 3.1, eligible compilation), the SPDX expression kept, not relabelled "
            "permissive; not generalized to other wheels or to redistributed libraries",
            "artifacts": ["kernel-wheel-ubuntu-latest", "kernel-wheel-ubuntu-24.04-arm"],
            "distribution": _NOT_CLEARED,
            "evidence": _K0C_RES,
        },
    },
    "glibc-crt": {
        "spdx": "LGPL-2.1-or-later WITH GCC-exception-2.0",
        "read": "glibc 2.28's crti.o and crtn.o (glibc-devel 2.28-251.el8_10.53 of "
        "manylinux_2_28), linked into _core.abi3.so on x86_64 (K0d, `ld -t -t`): the .init/.fini "
        "prologue and epilogue. Upstream sysdeps/x86_64/crti.S and crtn.S at glibc-2.28: LGPL "
        "2.1 or later, plus 'unlimited permission to link the compiled version of this file "
        "with other programs, and to distribute those programs without any restriction coming "
        "from the use of this file' (SPDX as Fedora's glibc.spec writes it); no member of "
        "libc_nonshared.a or libmvec_nonshared.a is linked. Found by K0d's trace; not covered "
        "by the GCC ruling (codex: do not generalize). The ruling's record (codex K0d-RES): "
        "object/package pin crti.o and crtn.o of glibc-devel 2.28-251.el8_10.53 in "
        "quay.io/pypa/manylinux_2_28_x86_64@sha256:"
        "0f9ea13290d1f6b5c77cffbade29e127b0b1905a240afa4d79a18f5276c1a08d; link trace K0d's "
        "diagnostic build (CI's build command plus LDFLAGS='-Wl,-t,-t -v', not shipped), "
        "docs/derivations/K0-native-licences.md §4; source headers "
        "https://raw.githubusercontent.com/bminor/glibc/glibc-2.28/sysdeps/x86_64/crti.S and "
        "https://raw.githubusercontent.com/bminor/glibc/glibc-2.28/sysdeps/x86_64/crtn.S (codex "
        "checked the tagged crti.S and the current crtn.S, relying on K0d's report for the "
        "tagged crtn.S; K0d2 read both at the tag, sha256 267360e753135e44... and "
        "a0b9e5ad7dc9db88..., the same LGPL-2.1-or-later header and link exception in each); "
        "exception GCC-exception-2.0, "
        "https://spdx.org/licenses/GCC-exception-2.0.html",
        "verdict": "ruling-required",
        "ruling": {
            "status": "accepted-scoped",
            "scope": "MR-12 at K0 inventory: the traced x86_64 manylinux_2_28 image only "
            "(crti.o and crtn.o of glibc-devel 2.28-251.el8_10.53, linked into the "
            "manylinux_2_28 x86_64 wheel of openflowsheet-native); not aarch64, no other object "
            "or package, not generalized from or to the GCC ruling",
            "artifacts": ["kernel-wheel-ubuntu-latest"],
            "distribution": "held: " + _NOT_CLEARED + " (codex K0d-RES)",
            "evidence": _K0D_RES,
        },
    },
    "msvc-runtime": {
        "spdx": "LicenseRef-Microsoft-Visual-Studio-License-Terms",
        "read": "MSVC (the PE has no compiler string; cibuildwheel's Windows toolchain on "
        "windows-latest): the STL template code (microsoft/STL publishes its headers as "
        "Apache-2.0 WITH LLVM-exception; the runner's copies are not read here) and the static "
        "vcruntime startup objects of vcruntime.lib/msvcrt.lib, compiled in. The Visual Studio "
        "2022 Distributable Code list (learn.microsoft.com .../2022/redistribution, read "
        "2026-12-14) names files to copy unmodified with a program and says nothing about "
        "object code linked from the static libraries; their terms rest on the Visual Studio "
        "licence terms of the runner's installation, not read (K0d report: unverified)",
        "verdict": "ruling-required",
        "ruling": {
            "status": "accepted-scoped",
            "scope": "MR-12 at K0: the win_amd64 wheel of openflowsheet-native built by CI's "
            "kernel-wheels job, the compiled-in STL and startup code only; msvcp140.dll is not "
            "bundled (`msvc-redist-dll`); /MT not used; an app-local DLL is not built",
            "artifacts": ["kernel-wheel-windows-latest"],
            "distribution": _NOT_CLEARED + "; Windows native distribution held while the "
            "compiled-in startup code's terms are unverified (codex K0c-RES 2). "
            + MSVC_RELEASE_LIST,
            "evidence": _K0C_RES,
        },
    },
    "msvc-redist-dll": {
        "spdx": "LicenseRef-Microsoft-Visual-Studio-Distributable-Code",
        "read": "msvcp140.dll as delvewheel grafted it until K0d (FileVersion 14.40.33810.0, "
        "name-mangled). Excluded (codex K0c-RES 2): the repair passes --exclude msvcp140.dll. "
        "Bundling it again would need the distributor's VS licence or Build Tools rights, the "
        "exact REDIST source and version, unmodified bytes (delvewheel renames and may patch), "
        "the downstream terms and an owner of its security updates: a later option, not built",
        "verdict": "excluded",
    },
    "msvc-runtime-system": {
        "spdx": "LicenseRef-Microsoft-Visual-Studio-Distributable-Code",
        "read": "MSVCP140.dll from the system's Microsoft Visual C++ x64 Redistributable, which "
        "`[native]` on Windows requires (K0d); not in the wheel. Without it OFS_KERNEL=auto "
        "falls back and OFS_KERNEL=native names the Redistributable (kernels.py)",
        "verdict": "external",
    },
    "llvm-libcxx": {
        "spdx": "Apache-2.0 WITH LLVM-exception",
        "read": "AppleClang (the binary's string): libc++ template code from its headers "
        "(/usr/lib/libc++.1.dylib itself is `libcxx-system`)",
        "verdict": "permissive",
    },
    "gcc-runtime-system": {
        "spdx": "GPL-3.0-or-later WITH GCC-exception-3.1",
        "read": "libstdc++.so.6 and libgcc_s.so.1 of the platform (manylinux policy keeps them "
        "external; auditwheel grafted neither), not in the wheel",
        "verdict": "external",
    },
    "libcxx-system": {
        "spdx": "Apache-2.0 WITH LLVM-exception",
        "read": "/usr/lib/libc++.1.dylib, part of macOS (delocate grafted nothing), not in the "
        "wheel",
        "verdict": "external",
    },
    "glibc": {
        "spdx": "LGPL-2.1-or-later",
        "read": "the platform C library (libc.so.6, libm.so.6), not in the wheel",
        "verdict": "external",
    },
    "macos-system": {
        "spdx": "LicenseRef-Apple-macOS",
        "read": "/usr/lib/libSystem.B.dylib, part of macOS, not in the wheel",
        "verdict": "external",
    },
    "windows-system": {
        "spdx": "LicenseRef-Microsoft-Windows",
        "read": "KERNEL32.dll and the Universal CRT (api-ms-win-crt-*), part of Windows 10 and "
        "later, not in the wheel",
        "verdict": "external",
    },
    "cpython": {
        "spdx": "PSF-2.0",
        "read": "python3.dll, the interpreter's stable-ABI library, not in the wheel",
        "verdict": "external",
    },
    "vcruntime-of-cpython": {
        "spdx": "LicenseRef-Microsoft-Visual-Studio-Distributable-Code",
        "read": "VCRUNTIME140.dll and VCRUNTIME140_1.dll, which CPython for Windows installs "
        "beside python3.dll (the interpreter itself needs them); not in the wheel",
        "verdict": "external",
    },
}

#: Runtime dependency names (lower case; delvewheel's mangled names first unmangled) -> component.
DEPENDENCIES: tuple[tuple[str, str], ...] = (
    (r"lib(stdc\+\+\.so\.6|gcc_s\.so\.1)", "gcc-runtime-system"),
    (r"lib(c|m)\.so\.6|ld-linux-[\w.-]+\.so\.\d", "glibc"),
    (r"/usr/lib/libc\+\+\.1\.dylib", "libcxx-system"),
    (r"/usr/lib/libsystem\.b\.dylib", "macos-system"),
    (r"python3\.dll", "cpython"),
    (r"vcruntime140(_1)?\.dll", "vcruntime-of-cpython"),
    (r"msvcp140\.dll", "msvc-runtime-system"),
    (r"kernel32\.dll|api-ms-win-crt-[a-z]+-l1-1-0\.dll", "windows-system"),
)
#: Bundled file names (directory stripped, mangling removed) -> component.
BUNDLED: tuple[tuple[str, str], ...] = ((r"msvcp140\.dll", "msvc-redist-dll"),)
#: Code a toolchain links in besides its own runtime (K0d's link trace): GCC links glibc's crt.
COMPANIONS: dict[str, tuple[str, ...]] = {"gcc-runtime": ("glibc-crt",)}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# -- the binaries' dependency tables ------------------------------------------------------------


def _cstring(data: bytes, offset: int) -> str:
    return data[offset : data.index(b"\0", offset)].decode("ascii")


def elf_needed(data: bytes) -> list[str]:
    """`DT_NEEDED` of a little-endian ELF64 shared object, in order."""
    assert data[:4] == b"\x7fELF" and data[4] == 2 and data[5] == 1, "ELF64 LE expected"
    phoff, phentsize, phnum = (
        struct.unpack_from("<Q", data, 32)[0],
        *struct.unpack_from("<HH", data, 54),
    )
    loads, dynamic = [], None
    for index in range(phnum):
        p_type, _, p_offset, p_vaddr, _, p_filesz = struct.unpack_from(
            "<IIQQQQ", data, phoff + index * phentsize
        )
        if p_type == 1:
            loads.append((p_vaddr, p_offset, p_filesz))
        elif p_type == 2:
            dynamic = (p_offset, p_filesz)
    assert dynamic is not None, "no PT_DYNAMIC"
    entries = [
        struct.unpack_from("<qQ", data, dynamic[0] + 16 * i) for i in range(dynamic[1] // 16)
    ]
    strtab = next(value for tag, value in entries if tag == 5)
    base = next(
        off + strtab - vaddr for vaddr, off, size in loads if vaddr <= strtab < vaddr + size
    )
    return [_cstring(data, base + value) for tag, value in entries if tag == 1]


def macho_dylibs(data: bytes) -> list[str]:
    """`LC_LOAD_DYLIB`, `LC_LOAD_WEAK_DYLIB` and `LC_REEXPORT_DYLIB` of a thin 64-bit Mach-O."""
    assert struct.unpack_from("<I", data, 0)[0] == 0xFEEDFACF, "thin 64-bit Mach-O expected"
    ncmds = struct.unpack_from("<I", data, 16)[0]
    offset, names = 32, []
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", data, offset)
        if cmd in (0xC, 0x80000018, 0x8000001F):
            names.append(_cstring(data, offset + struct.unpack_from("<I", data, offset + 8)[0]))
        offset += size
    return names


def pe_imports(data: bytes) -> list[str]:
    """The import and delay-import DLL names of a PE32+ image, in table order."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    assert data[pe : pe + 4] == b"PE\0\0", "PE image expected"
    sections, optional_size = (
        struct.unpack_from("<H", data, pe + 6)[0],
        struct.unpack_from("<H", data, pe + 20)[0],
    )
    optional = pe + 24
    assert struct.unpack_from("<H", data, optional)[0] == 0x20B, "PE32+ expected"
    table = optional + optional_size
    spans = []
    for index in range(sections):
        size, address, raw_size, raw = struct.unpack_from("<IIII", data, table + 40 * index + 8)
        spans.append((address, max(size, raw_size), raw))

    def offset(rva: int) -> int:
        return int(
            next(
                raw + rva - address
                for address, size, raw in spans
                if address <= rva < address + size
            )
        )

    names = []
    for directory, stride, name_at in ((1, 20, 12), (13, 32, 4)):
        rva = struct.unpack_from("<I", data, optional + 112 + 8 * directory)[0]
        if rva == 0:
            continue
        at = offset(rva)
        while any(data[at : at + stride]):
            names.append(_cstring(data, offset(struct.unpack_from("<I", data, at + name_at)[0])))
            at += stride
    return names


def dependencies(name: str, data: bytes) -> list[str]:
    if name.endswith((".pyd", ".dll")):
        return pe_imports(data)
    if data[:4] == b"\x7fELF":
        return elf_needed(data)
    return macho_dylibs(data)


def _unmangle(name: str) -> str:
    """delvewheel's `msvcp140-<hash>.dll` -> `msvcp140.dll`."""
    return re.sub(r"-[0-9a-f]{32}(\.dll)$", r"\1", Path(name).name.lower())


def _component(name: str, table: tuple[tuple[str, str], ...]) -> str | None:
    lowered = _unmangle(name) if not name.startswith("/") else name.lower()
    return next((c for pattern, c in table if re.fullmatch(pattern, lowered)), None)


# -- one wheel ----------------------------------------------------------------------------------


def _toolchain(binary: bytes, name: str) -> str:
    if name.endswith(".pyd"):
        return "msvc-runtime"
    if b"GCC: (GNU)" in binary:
        return "gcc-runtime"
    if b"AppleClang" in binary or binary[:4] == b"\xcf\xfa\xed\xfe":
        return "llvm-libcxx"
    raise ValueError(f"{name}: no toolchain identified")


def read_wheel(artifact: str, path: Path, source: dict[str, Any]) -> dict[str, Any]:
    """The three lists (module docstring) and every file of one repaired wheel."""
    with zipfile.ZipFile(path) as wheel:
        contents = {
            info.filename: wheel.read(info)
            for info in sorted(wheel.infolist(), key=lambda i: i.filename)
            if not info.is_dir()
        }
    files = [{"path": n, "size": len(d), "sha256": _sha256(d)} for n, d in contents.items()]
    bundled = [
        {"path": n, "sha256": _sha256(d), "component": _component(n, BUNDLED)}
        for n, d in contents.items()
        if n.split("/")[0].endswith((".libs", ".dylibs"))
    ]
    grafted = {
        Path(n).name.lower() for n in contents if n.split("/")[0].endswith((".libs", ".dylibs"))
    }
    imports = [
        {"of": n, "name": dep, "component": _component(dep, DEPENDENCIES)}
        for n, d in contents.items()
        if n.endswith((".so", ".pyd", ".dll", ".dylib"))
        for dep in dependencies(n, d)
    ]
    (core,) = [n for n in contents if Path(n).name.startswith("_core.")]
    compiled = [
        "openflowsheet-native",
        "nanobind",
        "tsl-robin-map",
        _toolchain(contents[core], core),
    ]
    if any(b"# start delvewheel patch" in d for n, d in contents.items() if n.endswith(".py")):
        compiled.append("delvewheel-patch")
    return _classified(
        {
            "artifact": artifact,
            "source": source,
            "file": path.name,
            "sha256": _sha256(path.read_bytes()),
            "files": files,
            "bundled": bundled,
            "compiled_in": compiled,
            "runtime_dependencies": [i for i in imports if str(i["name"]).lower() not in grafted],
            "resolved_in_wheel": [i for i in imports if str(i["name"]).lower() in grafted],
        }
    )


def _classified(wheel: dict[str, Any]) -> dict[str, Any]:
    """A row with its components taken from the current audit tables: the row's facts are the
    names, hashes and the toolchain; which component a name belongs to is the audit's."""
    row = dict(wheel)
    row["bundled"] = [{**b, "component": _component(b["path"], BUNDLED)} for b in wheel["bundled"]]
    for key in ("runtime_dependencies", "resolved_in_wheel"):
        row[key] = [{**i, "component": _component(i["name"], DEPENDENCIES)} for i in wheel[key]]
    compiled: list[str] = []
    for component in wheel["compiled_in"]:
        if component not in compiled:
            compiled.append(component)
        compiled += [c for c in COMPANIONS.get(component, ()) if c not in compiled]
    row["compiled_in"] = compiled
    return row


# -- the record ---------------------------------------------------------------------------------


def _licence_provider() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ofs_native_licence", ROOT / LICENCE_PROVIDER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def repository() -> dict[str, Any]:
    """The parts read again from the repository on every check."""
    extra = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "optional-dependencies"
    ][EXTRA]
    native = tomllib.loads((ROOT / "native" / "pyproject.toml").read_text(encoding="utf-8"))
    ci = (ROOT / WORKFLOW).read_text(encoding="utf-8")
    cibuildwheel = sorted(set(re.findall(r"cibuildwheel==[\w.]+", ci)))
    project = native["project"]
    provider = _licence_provider()
    return {
        "extra": {"name": EXTRA, "requirements": extra},
        "distribution": {
            "name": project["name"],
            "version": project["version"],
            "license": {
                "static": project.get("license"),
                "dynamic": "license" in project.get("dynamic", []),
                "providers": native["tool"].get("dynamic-metadata", []),
                "wheel": provider.WHEEL,
                "sdist": provider.SDIST,
            },
            "license_files": project.get("license-files", []),
            "dependencies": project.get("dependencies", []),
        },
        "notices": [
            {
                "path": path,
                "sha256": _sha256((ROOT / "native" / path).read_bytes()),
                **NOTICES[path],
            }
            for path in sorted(NOTICES)
            if (ROOT / "native" / path).is_file()
        ],
        "windows_repair": native["tool"]["cibuildwheel"]
        .get("windows", {})
        .get("repair-wheel-command"),
        "not_installed_by_the_extra": {
            "build_requires": native["build-system"]["requires"],
            "ci_build_tools": cibuildwheel,
            "note": "build tools and repair tools (auditwheel, delocate, delvewheel) run in CI "
            "only; an install of [native] receives the wheel's files and nothing else",
        },
    }


def build(wheels: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "format": FORMAT,
        **repository(),
        "workflow": WORKFLOW,
        "artifacts": list(ARTIFACTS),
        "components": COMPONENTS,
        "wheels": [_classified(w) for w in wheels],
    }


def render(record: dict[str, Any]) -> str:
    return json.dumps(record, indent=1, ensure_ascii=False) + "\n"


def ruling_problems(component: str, audit: dict[str, Any]) -> list[str]:
    """Codex K0c-RES 3: only an affirmative scoped ruling with its evidence closes the row."""
    ruling = audit.get("ruling")
    if not ruling:
        return [f"{component} ({audit['spdx']}): ruling required, none recorded"]
    if not isinstance(ruling, dict):
        return [f"{component}: ruling {ruling!r} is not an accepted scoped ruling"]
    if ruling.get("status") not in RULINGS_ACCEPTED:
        return [f"{component}: ruling {ruling.get('status')!r} is not an accepted scoped ruling"]
    found = [
        f"{component}: the ruling has no {key}"
        for key in ("scope", "artifacts", "distribution", "evidence")
        if not ruling.get(key)
    ]
    found += [
        f"{component}: the ruling names {artifact!r}, not an artifact"
        for artifact in ruling.get("artifacts") or ()
        if artifact not in ARTIFACTS
    ]
    evidence = ruling.get("evidence")
    if evidence and not (ROOT / evidence).is_file():
        found.append(f"{component}: the ruling's evidence {evidence} is not in the repository")
    return found


def _cleared(ruling: dict[str, Any]) -> bool:
    return str(ruling["distribution"]).startswith(DISTRIBUTION_CLEARED)


def scope_gaps(wheel: dict[str, Any]) -> list[str]:
    """A ruling covers the artifacts it names, no others (codex K0d-RES: glibc-crt's ruling is
    not generalized to aarch64): a ruled component in another wheel is pending under `--check`
    and fails under `--release` (DECISION K0-31)."""
    found = []
    for component in [*wheel["compiled_in"], *(b["component"] for b in wheel["bundled"])]:
        ruling = COMPONENTS.get(component, {}).get("ruling")
        if isinstance(ruling, dict) and wheel["artifact"] not in (ruling.get("artifacts") or ()):
            found.append(f"{wheel['artifact']}: {component} is outside its ruling's scope")
    return found


def layout_problems(record: dict[str, Any], wheel: dict[str, Any]) -> list[str]:
    """K0d's wheel layout: each component's notice under `.dist-info/licenses/`, byte-equal to
    the committed copy; no `excluded` component bundled."""
    distribution = record["distribution"]
    licences = f"{distribution['name'].replace('-', '_')}-{distribution['version']}.dist-info/"
    licences += "licenses/"
    files = {f["path"]: f["sha256"] for f in wheel["files"]}
    notices = {n["path"]: n["sha256"] for n in record["notices"]}
    found = []
    for component in [*wheel["compiled_in"], *(b["component"] for b in wheel["bundled"])]:
        notice = COMPONENTS.get(component, {}).get("notice")
        if notice is None:
            continue
        if notice not in notices:
            found.append(f"{wheel['artifact']}: {component}'s notice {notice} is not shipped")
        elif files.get(licences + notice) != notices[notice]:
            found.append(
                f"{wheel['artifact']}: {licences}{notice} is missing or not byte-equal to "
                f"native/{notice}"
            )
    for item in wheel["bundled"]:
        if COMPONENTS.get(item["component"], {}).get("verdict") == "excluded":
            found.append(f"{wheel['artifact']}: {item['path']} is {item['component']}, excluded")
    return found


def _ids(expression: str) -> list[str]:
    return expression.split(" AND ")


def licence_problems(licence: dict[str, Any]) -> list[str]:
    """Codex K0d-RES (K0-29): a wheel's expression is the AND of every component whose notice it
    ships (the code compiled in); the sdist keeps ours; native/pyproject.toml declares the
    licence dynamic through the in-tree provider, with no static value."""
    found = []
    if licence["static"] is not None or not licence["dynamic"]:
        found.append("native/pyproject.toml's license is not dynamic (K0-29: per artifact)")
    wanted = {"path": "build_support", "module": "licence:Licence"}
    if [entry.get("provider") for entry in licence["providers"]] != [wanted]:
        found.append(f"native/pyproject.toml's [[tool.dynamic-metadata]] is not {wanted}")
    shipped = sorted({COMPONENTS[n["component"]]["spdx"] for n in NOTICES.values()})
    if sorted(_ids(licence["wheel"])) != shipped or len(set(_ids(licence["wheel"]))) != len(
        _ids(licence["wheel"])
    ):
        found.append(f"the wheel's licence {licence['wheel']!r} is not the AND of {shipped}")
    if licence["sdist"] != COMPONENTS["openflowsheet-native"]["spdx"]:
        found.append(f"the sdist's licence {licence['sdist']!r} is not ours")
    return found


def _headers(text: str) -> Any:
    return HeaderParser().parsestr(text)


def wheel_metadata_problems(wheel: Path) -> list[str]:
    """A built wheel's METADATA carries the wheel's expression (K0-29)."""
    expected = _licence_provider().WHEEL
    with zipfile.ZipFile(wheel) as archive:
        (name,) = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        metadata = _headers(archive.read(name).decode("utf-8"))
    found = metadata.get("License-Expression")
    if found != expected:
        return [f"{wheel.name}: License-Expression {found!r}, not {expected!r}"]
    return []


def _pending(wheel: dict[str, Any]) -> bool:
    return wheel["source"].get("ci_run") in PRE_K0D_RUNS


def problems(record: dict[str, Any], release: bool = False) -> tuple[list[str], list[str]]:
    """Every audit gap, and the rows pending a refresh: a pre-K0d row's layout gaps are pending,
    except under `release` (step 17c), where they fail, as does a ruling whose distribution is
    held."""
    found, pending = [], []
    name, version = record["distribution"]["name"], record["distribution"]["version"]
    if record["extra"]["requirements"] != [f"{name}=={version}"]:
        found.append(f"the extra is {record['extra']['requirements']}, not [{name}=={version}]")
    if record["distribution"]["dependencies"]:
        found.append(f"{name} declares dependencies {record['distribution']['dependencies']}")
    if [w["artifact"] for w in record["wheels"]] != list(ARTIFACTS):
        found.append(
            f"wheels {[w['artifact'] for w in record['wheels']]}, expected {list(ARTIFACTS)}"
        )
    shipped = {n["path"]: n for n in record["notices"]}
    for path, notice in NOTICES.items():
        if path not in shipped:
            found.append(f"notice native/{path} is not committed")
        elif notice.get("source_sha256", shipped[path]["sha256"]) != shipped[path]["sha256"]:
            found.append(f"notice native/{path} is not byte-equal to its source")
        if path not in record["distribution"]["license_files"]:
            found.append(f"notice {path} is not in native/pyproject.toml's license-files")
    found += licence_problems(record["distribution"]["license"])
    if "--exclude msvcp140.dll" not in (record["windows_repair"] or ""):
        found.append("the Windows repair command does not exclude msvcp140.dll")
    used = set()
    for wheel in record["wheels"]:
        items = [*wheel["bundled"], *wheel["runtime_dependencies"], *wheel["resolved_in_wheel"]]
        for item in items:
            if item["component"] not in COMPONENTS:
                found.append(
                    f"{wheel['artifact']}: {item.get('path') or item['name']} has no audited "
                    "component"
                )
            used.add(item["component"])
        used.update(wheel["compiled_in"])
        unknown = [c for c in wheel["compiled_in"] if c not in COMPONENTS]
        found += [f"{wheel['artifact']}: compiled-in {c} is not audited" for c in unknown]
        outside = scope_gaps(wheel)
        if release:
            found += outside
        else:
            pending += outside
        layout = layout_problems(record, wheel)
        if layout and _pending(wheel) and not release:
            pending.append(
                f"{wheel['artifact']} (CI run {wheel['source']['ci_run']}, before K0d): "
                f"{len(layout)} layout gaps until its refresh"
            )
        else:
            found += layout
    for component in sorted(used & set(COMPONENTS)):
        audit = COMPONENTS[component]
        if audit["verdict"] == "ruling-required":
            ruled = ruling_problems(component, audit)
            found += ruled
            if release and not ruled and not _cleared(audit["ruling"]):
                found.append(f"{component}: distribution held ({audit['ruling']['distribution']})")
        elif audit["verdict"] not in ("permissive", "external", "excluded"):
            found.append(f"{component}: verdict {audit['verdict']!r}")
    return found, pending


def _members(archive: Path) -> dict[str, bytes]:
    with tarfile.open(archive) as tar:
        return {
            m.name: data.read()
            for m in tar.getmembers()
            if m.isfile() and (data := tar.extractfile(m)) is not None
        }


def sdist_problems(sdist: Path) -> list[str]:
    """The kernel sdist carries every notice byte-equal to the committed copy and no third-party
    file besides them; its PKG-INFO keeps our expression, marked `Dynamic` (K0-29)."""
    members = _members(sdist)
    top = sdist.name.removesuffix(".tar.gz")
    found = [
        f"{sdist.name}: {top}/{path} is missing or not byte-equal to native/{path}"
        for path in sorted(NOTICES)
        if members.get(f"{top}/{path}") != (ROOT / "native" / path).read_bytes()
    ]
    found += [
        f"{sdist.name}: {name} is third-party content besides the notices"
        for name in sorted(members)
        if name.startswith(f"{top}/third_party/") and name.removeprefix(f"{top}/") not in NOTICES
    ]
    pkg_info = members.get(f"{top}/PKG-INFO")
    if pkg_info is None:
        return [*found, f"{sdist.name}: no PKG-INFO"]
    metadata = _headers(pkg_info.decode("utf-8"))
    expected = _licence_provider().SDIST
    if metadata.get("License-Expression") != expected:
        found.append(
            f"{sdist.name}: License-Expression {metadata.get('License-Expression')!r}, not "
            f"{expected!r}"
        )
    if "License-Expression" not in (metadata.get_all("Dynamic") or []):
        found.append(f"{sdist.name}: License-Expression is not marked Dynamic")
    return found


def nanobind_problems(sdist: Path) -> list[str]:
    """The committed third-party notices are byte-equal to their members of nanobind's sdist."""
    if _sha256(sdist.read_bytes()) != NANOBIND_SDIST["sha256"]:
        return [f"{sdist.name}: sha256 is not PyPI's {NANOBIND_SDIST['file']}"]
    members = _members(sdist)
    return [
        f"native/{path} is not byte-equal to {notice['member']}"
        for path, notice in sorted(NOTICES.items())
        if "member" in notice
        and members.get(notice["member"]) != (ROOT / "native" / path).read_bytes()
    ]


def wheels_from(directory: Path, sources: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The rows of the artifacts present under `directory`, each with its `source`."""
    found = {}
    for artifact in ARTIFACTS:
        paths = sorted((directory / artifact).glob("*.whl"))
        if paths:
            (path,) = paths
            found[artifact] = read_wheel(artifact, path, sources[artifact])
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--wheels", type=Path, help="directory holding kernel-wheel-* artifact directories"
    )
    parser.add_argument("--write", action="store_true", help="write the rows read from --wheels")
    parser.add_argument("--commit", help="--write: the commit the wheels were built from")
    parser.add_argument("--ci-run", type=int, help="--write: the CI run (else a local build)")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--release", action="store_true", help="--check: pending rows fail")
    parser.add_argument("--sdist", type=Path, help="--check: the kernel sdist to check")
    parser.add_argument("--nanobind-sdist", type=Path, help="--check: nanobind 3.1.0's sdist")
    arguments = parser.parse_args(argv)
    committed = RECORD.read_text(encoding="utf-8") if RECORD.is_file() else None
    recorded = {w["artifact"]: w for w in json.loads(committed)["wheels"]} if committed else {}
    if arguments.write:
        if arguments.wheels is None or arguments.commit is None:
            parser.error("--write reads the wheels: give --wheels and --commit")
        source: dict[str, Any] = (
            {"kind": "ci", "ci_run": arguments.ci_run, "commit": arguments.commit}
            if arguments.ci_run
            else {"kind": "local", "commit": arguments.commit, "builder": LOCAL_BUILDER}
        )
        fresh = wheels_from(arguments.wheels, dict.fromkeys(ARTIFACTS, source))
        rows = {**recorded, **fresh}
        record = build([rows[a] for a in ARTIFACTS if a in rows])
        RECORD.write_text(render(record), encoding="utf-8")
        print(f"wrote {RECORD.relative_to(ROOT)}: rows {sorted(fresh)} from {source}")
        found, pending = problems(record)
        for line in [*found, *pending]:
            print(f"open: {line}")
        return 0
    if not arguments.check:
        parser.error("give --check or --write")
    if committed is None:
        print(f"FAIL {RECORD.relative_to(ROOT)} does not exist")
        return 1
    fresh = (
        wheels_from(arguments.wheels, {a: w["source"] for a, w in recorded.items()})
        if arguments.wheels
        else {}
    )
    record = build([fresh.get(a, w) for a, w in recorded.items()])
    found, pending = problems(record, release=arguments.release)
    if arguments.wheels:
        for artifact in fresh:
            (path,) = sorted((arguments.wheels / artifact).glob("*.whl"))
            found += wheel_metadata_problems(path)
    if render(record) != committed:
        what = "the artifacts" if fresh else "its recorded facts"
        found.insert(0, f"{RECORD.relative_to(ROOT)} does not regenerate from {what}")
    if arguments.sdist:
        found += sdist_problems(arguments.sdist)
    if arguments.nanobind_sdist:
        found += nanobind_problems(arguments.nanobind_sdist)
    for line in found:
        print(f"FAIL {line}")
    for line in pending:
        print(f"PENDING {line}")
    read = (
        f"the artifacts {', '.join(sorted(fresh))} and the recorded facts of the rest"
        if fresh
        else "the recorded facts only, not the artifacts"
    )
    print(
        f"k0 native licences: {'FAIL' if found else 'pass'} ({len(found)} problems, "
        f"{len(pending)} pending a refresh or a ruling; from {read})"
    )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
