"""K0c (ADR 0079 D2; MR-12 v03; DECISION K0-23): the `native` extra's licence inventory, and its
checker.

`pip install openflowsheet[native]` installs one distribution, `openflowsheet-native`, as one
platform wheel and nothing else (`dependencies = []`). The record, `docs/k0-native-licences.json`,
is read from the **repaired wheels themselves** (codex K0-CI1): for each of the four
`kernel-wheel-*` artifacts of the CI run it names, the wheel's sha256, every file in it, and three
separate lists:

- `bundled`: files the repair step (auditwheel, delocate, delvewheel) grafted into the wheel;
- `compiled_in`: the code compiled or linked into the extension module (our kernel, nanobind and
  the robin-map it carries, the toolchain's runtime code), from the build declaration and the
  binary's own compiler identification;
- `runtime_dependencies`: what the extension module loads from outside the wheel, parsed from the
  binary (ELF `DT_NEEDED`, Mach-O `LC_LOAD_DYLIB`, PE import and delay-import tables), the
  bundled libraries' own imports included. These are not installed by `[native]`.

Each list entry names a component of `COMPONENTS`, the hand audit: SPDX expression, what was read,
and a verdict: `permissive`, `external` (not distributed by the wheel), or `ruling-required` (a
licence that is neither plainly permissive nor copyleft-free in its own text; the design lane and
the user rule, and the row then cites the ruling). Build tools (scikit-build-core, nanobind as a
package, CMake, cibuildwheel and the repair tools) are not installed by `[native]`; the record
lists them as such.

`--check` regenerates the record and compares bytes: from the wheels when `--wheels DIR` is given,
otherwise from the per-wheel facts the record carries (the wheels are CI artifacts, not committed),
with the extra, the distribution's metadata and licence file and the build pins read again from
the repository. It exits 1 on a byte difference, on a wheel item without an audited component, or
while a `ruling-required` component has no `ruling`.

Usage:
    python scripts/k0_native_licences.py --wheels DIR --write   # DIR/kernel-wheel-*/*.whl
    python scripts/k0_native_licences.py --check [--wheels DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
import tomllib
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RECORD = ROOT / "docs" / "k0-native-licences.json"
FORMAT = "k0-native-licences-v1"
EXTRA = "native"
#: The CI run whose repaired wheels the record was read from (K0c; d7e13960, all kernel jobs green).
SOURCE_RUN: dict[str, Any] = {
    "ci_run": 49153390444,
    "commit": "d7e1396031debc9f37ed031aaab5da2ad0732d08",
    "workflow": ".github/workflows/ci.yml",
    "job": "kernel-wheels",
}
ARTIFACTS = (
    "kernel-wheel-ubuntu-latest",
    "kernel-wheel-ubuntu-24.04-arm",
    "kernel-wheel-macos-latest",
    "kernel-wheel-windows-latest",
)

#: The hand audit (K0c, 2026-12-14). `read` says what the identification rests on.
COMPONENTS: dict[str, dict[str, str]] = {
    "openflowsheet-native": {
        "spdx": "Apache-2.0",
        "read": "native/LICENSE (sha256 in `distribution`), the wheel's dist-info licence file "
        "byte-equal to it; our own kernel sources native/src/*",
        "verdict": "permissive",
    },
    "nanobind": {
        "spdx": "BSD-3-Clause",
        "read": "nanobind 3.1.0 (the build pin), nanobind-3.1.0.dist-info/licenses/LICENSE sha256 "
        "f305091a4e57805870b217a28ea4b1f16610eece8457d2370f822a9696b75836: Copyright (c) 2022 "
        "Wenzel Jakob, three BSD clauses; its headers and src/*.cpp compile into the module",
        "verdict": "permissive",
    },
    "tsl-robin-map": {
        "spdx": "MIT",
        "read": "nanobind 3.1.0's ext/robin_map (Copyright (c) 2017 Thibaut Goetghebuer-Planchon, "
        "the MIT notice in include/tsl/robin_map.h); nanobind's internals use it",
        "verdict": "permissive",
    },
    "delvewheel-patch": {
        "spdx": "MIT",
        "read": "the `# start delvewheel patch` block delvewheel 1.13.4 inserts into "
        "openflowsheet_native/__init__.py (os.add_dll_directory of openflowsheet_native.libs); "
        "delvewheel is MIT",
        "verdict": "permissive",
    },
    "gcc-runtime": {
        "spdx": "GPL-3.0-or-later WITH GCC-exception-3.1",
        "read": "GCC 14.2.1 (Red Hat gcc-toolset-14, manylinux_2_28; the binary's `GCC: (GNU)` "
        "string): libstdc++ template code from its headers, crtbeginS.o/crtendS.o, and whatever "
        "gcc-toolset's libstdc++_nonshared.a supplies (libstdc++.so.6 and libgcc_s.so.1 are "
        "`gcc-runtime-system`). The GCC Runtime Library Exception 3.1 lets the combined "
        "work carry any licence; whether that counts as permissive for MR-12 is ruled, not "
        "assumed",
        "verdict": "ruling-required",
    },
    "msvc-runtime": {
        "spdx": "LicenseRef-Microsoft-Visual-Studio-Distributable-Code",
        "read": "MSVC (the PE has no compiler string; cibuildwheel's Windows toolchain): "
        "msvcp140.dll bundled by delvewheel 1.13.4 (name-mangled, sha256 in `bundled`), the STL "
        "template code and the static vcruntime startup objects compiled in. Microsoft's "
        "Visual Studio licence terms permit redistributing msvcp140.dll as Distributable Code; "
        "proprietary, neither open-source permissive nor copyleft (the STL's source is "
        "published as Apache-2.0 WITH LLVM-exception, the shipped binary is under the VS terms)",
        "verdict": "ruling-required",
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
    (r"msvcp140\.dll", "msvc-runtime"),
    (r"kernel32\.dll|api-ms-win-crt-[a-z]+-l1-1-0\.dll", "windows-system"),
)
#: Bundled file names (directory stripped, mangling removed) -> component.
BUNDLED: tuple[tuple[str, str], ...] = ((r"msvcp140\.dll", "msvc-runtime"),)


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


def read_wheel(artifact: str, path: Path) -> dict[str, Any]:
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
    return {
        "artifact": artifact,
        "file": path.name,
        "sha256": _sha256(path.read_bytes()),
        "files": files,
        "bundled": bundled,
        "compiled_in": compiled,
        "runtime_dependencies": [i for i in imports if str(i["name"]).lower() not in grafted],
        "resolved_in_wheel": [i for i in imports if str(i["name"]).lower() in grafted],
    }


# -- the record ---------------------------------------------------------------------------------


def repository() -> dict[str, Any]:
    """The parts read again from the repository on every check."""
    extra = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "optional-dependencies"
    ][EXTRA]
    native = tomllib.loads((ROOT / "native" / "pyproject.toml").read_text(encoding="utf-8"))
    ci = (ROOT / SOURCE_RUN["workflow"]).read_text(encoding="utf-8")
    cibuildwheel = sorted(set(re.findall(r"cibuildwheel==[\w.]+", ci)))
    project = native["project"]
    return {
        "extra": {"name": EXTRA, "requirements": extra},
        "distribution": {
            "name": project["name"],
            "version": project["version"],
            "license": project["license"],
            "license_file": {
                "path": "native/LICENSE",
                "sha256": _sha256((ROOT / "native" / "LICENSE").read_bytes()),
            },
            "dependencies": project.get("dependencies", []),
        },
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
        "source": {**SOURCE_RUN, "artifacts": list(ARTIFACTS)},
        "components": COMPONENTS,
        "wheels": wheels,
    }


def render(record: dict[str, Any]) -> str:
    return json.dumps(record, indent=1, ensure_ascii=False) + "\n"


def problems(record: dict[str, Any]) -> list[str]:
    """Every audit gap: an unaudited item, an extra other than the one distribution, an open
    ruling."""
    found = []
    name, version = record["distribution"]["name"], record["distribution"]["version"]
    if record["extra"]["requirements"] != [f"{name}=={version}"]:
        found.append(f"the extra is {record['extra']['requirements']}, not [{name}=={version}]")
    if record["distribution"]["dependencies"]:
        found.append(f"{name} declares dependencies {record['distribution']['dependencies']}")
    if [w["artifact"] for w in record["wheels"]] != list(ARTIFACTS):
        found.append(
            f"wheels {[w['artifact'] for w in record['wheels']]}, expected {list(ARTIFACTS)}"
        )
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
    for component in sorted(used & set(COMPONENTS)):
        audit = COMPONENTS[component]
        if audit["verdict"] == "ruling-required" and not audit.get("ruling"):
            found.append(f"{component} ({audit['spdx']}): ruling required, none recorded")
        elif audit["verdict"] not in ("permissive", "external", "ruling-required"):
            found.append(f"{component}: verdict {audit['verdict']!r}")
    return found


def wheels_from(directory: Path) -> list[dict[str, Any]]:
    found = []
    for artifact in ARTIFACTS:
        (path,) = sorted((directory / artifact).glob("*.whl"))
        found.append(read_wheel(artifact, path))
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--wheels", type=Path, help="directory holding the kernel-wheel-* artifacts"
    )
    parser.add_argument("--write", action="store_true", help="write the record (needs --wheels)")
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args(argv)
    if arguments.write:
        if arguments.wheels is None:
            parser.error("--write reads the wheels: give --wheels")
        record = build(wheels_from(arguments.wheels))
        RECORD.write_text(render(record), encoding="utf-8")
        print(f"wrote {RECORD.relative_to(ROOT)}: {len(record['wheels'])} wheels")
        for line in problems(record):
            print(f"open: {line}")
        return 0
    if not arguments.check:
        parser.error("give --check or --write")
    committed = RECORD.read_text(encoding="utf-8")
    wheels = wheels_from(arguments.wheels) if arguments.wheels else json.loads(committed)["wheels"]
    record = build(wheels)
    found = problems(record)
    if render(record) != committed:
        found.insert(0, f"{RECORD.relative_to(ROOT)} does not regenerate byte-identically")
    for line in found:
        print(f"FAIL {line}")
    source = "the wheels" if arguments.wheels else "the recorded wheel facts"
    print(
        f"k0 native licences: {'FAIL' if found else 'pass'} ({len(found)} problems; from {source})"
    )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
