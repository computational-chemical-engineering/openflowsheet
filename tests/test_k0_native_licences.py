"""K0c (MR-12 v03, R-1087 proposed): the `native` extra's licence inventory and its check.

`scripts/k0_native_licences.py` reads `docs/k0-native-licences.json` from the four repaired CI
wheels; without them (here) `--check` regenerates it from the per-wheel facts it records and the
repository's own declarations. The two open rulings (`gcc-runtime`, `msvc-runtime`) keep the
check failing until the design lane and the user record them; this module pins exactly that, so
a new unaudited item, or a ruling recorded without its test moving, is caught.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "k0_native_licences", ROOT / "scripts" / "k0_native_licences.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


LICENCES = _load()
OPEN_RULINGS = [
    "gcc-runtime (GPL-3.0-or-later WITH GCC-exception-3.1): ruling required, none recorded",
    "msvc-runtime (LicenseRef-Microsoft-Visual-Studio-Distributable-Code): ruling required, "
    "none recorded",
]


def _committed() -> dict[str, Any]:
    record: dict[str, Any] = json.loads(LICENCES.RECORD.read_text(encoding="utf-8"))
    return record


def test_the_record_regenerates_byte_identically() -> None:
    record = LICENCES.build(_committed()["wheels"])
    assert LICENCES.render(record) == LICENCES.RECORD.read_text(encoding="utf-8")


def test_the_check_fails_on_the_two_open_rulings_and_nothing_else() -> None:
    assert LICENCES.problems(_committed()) == OPEN_RULINGS
    run = subprocess.run(
        [sys.executable, "scripts/k0_native_licences.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 1
    assert run.stdout.splitlines()[-1] == (
        "k0 native licences: FAIL (2 problems; from the recorded wheel facts)"
    )


def test_the_three_lists_of_each_wheel() -> None:
    """Codex K0-CI1: per wheel, bundled files, compiled-in code and external dependencies."""
    wheels = {w["artifact"]: w for w in _committed()["wheels"]}
    assert list(wheels) == list(LICENCES.ARTIFACTS)
    bundled = {a: [b["component"] for b in w["bundled"]] for a, w in wheels.items()}
    assert bundled == {
        "kernel-wheel-ubuntu-latest": [],
        "kernel-wheel-ubuntu-24.04-arm": [],
        "kernel-wheel-macos-latest": [],
        "kernel-wheel-windows-latest": ["msvc-runtime"],
    }
    common = ["openflowsheet-native", "nanobind", "tsl-robin-map"]
    assert {a: w["compiled_in"] for a, w in wheels.items()} == {
        "kernel-wheel-ubuntu-latest": [*common, "gcc-runtime"],
        "kernel-wheel-ubuntu-24.04-arm": [*common, "gcc-runtime"],
        "kernel-wheel-macos-latest": [*common, "llvm-libcxx"],
        "kernel-wheel-windows-latest": [*common, "msvc-runtime", "delvewheel-patch"],
    }
    linux = ["libstdc++.so.6", "libm.so.6", "libgcc_s.so.1", "libc.so.6"]
    for artifact in ("kernel-wheel-ubuntu-latest", "kernel-wheel-ubuntu-24.04-arm"):
        assert [d["name"] for d in wheels[artifact]["runtime_dependencies"]] == linux
    assert [d["name"] for d in wheels["kernel-wheel-macos-latest"]["runtime_dependencies"]] == [
        "/usr/lib/libc++.1.dylib",
        "/usr/lib/libSystem.B.dylib",
    ]
    windows = wheels["kernel-wheel-windows-latest"]
    assert {d["component"] for d in windows["runtime_dependencies"]} == {
        "cpython",
        "vcruntime-of-cpython",
        "windows-system",
    }
    assert [d["name"] for d in windows["resolved_in_wheel"]] == [
        "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll"
    ]


def test_every_external_dependency_is_not_distributed() -> None:
    for wheel in _committed()["wheels"]:
        for dependency in wheel["runtime_dependencies"]:
            verdict = LICENCES.COMPONENTS[dependency["component"]]["verdict"]
            assert verdict in ("external", "ruling-required"), dependency


def test_a_ruling_closes_its_row(monkeypatch: pytest.MonkeyPatch) -> None:
    components = copy.deepcopy(LICENCES.COMPONENTS)
    components["gcc-runtime"]["ruling"] = "R-0000"
    monkeypatch.setattr(LICENCES, "COMPONENTS", components)
    assert LICENCES.problems(_committed()) == OPEN_RULINGS[1:]


def test_an_unaudited_bundled_file_or_dependency_fails() -> None:
    record = _committed()
    record["wheels"][0]["bundled"].append(
        {"path": "openflowsheet_native.libs/libfoo.so", "sha256": "0" * 64, "component": None}
    )
    record["wheels"][2]["runtime_dependencies"].append(
        {"of": "x", "name": "/opt/libbar.dylib", "component": None}
    )
    found = LICENCES.problems(record)
    assert found[:2] == [
        "kernel-wheel-ubuntu-latest: openflowsheet_native.libs/libfoo.so has no audited component",
        "kernel-wheel-macos-latest: /opt/libbar.dylib has no audited component",
    ]


def test_a_second_requirement_or_a_dependency_fails() -> None:
    record = _committed()
    record["extra"]["requirements"].append("numpy")
    record["distribution"]["dependencies"] = ["numpy"]
    found = LICENCES.problems(record)
    assert found[0].startswith("the extra is ") and found[1].endswith(
        "declares dependencies ['numpy']"
    )


def test_a_changed_declaration_breaks_the_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    """The repository's parts are read again: a changed licence file hash moves the record."""
    real = LICENCES.repository

    def moved() -> dict[str, Any]:
        parts: dict[str, Any] = real()
        parts["distribution"]["license_file"]["sha256"] = "0" * 64
        return parts

    monkeypatch.setattr(LICENCES, "repository", moved)
    record = LICENCES.build(_committed()["wheels"])
    assert LICENCES.render(record) != LICENCES.RECORD.read_text(encoding="utf-8")


def test_unmangle_and_component_tables() -> None:
    assert LICENCES._unmangle("msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll") == "msvcp140.dll"
    assert LICENCES._component("VCRUNTIME140_1.dll", LICENCES.DEPENDENCIES) == (
        "vcruntime-of-cpython"
    )
    assert LICENCES._component("api-ms-win-crt-heap-l1-1-0.dll", LICENCES.DEPENDENCIES) == (
        "windows-system"
    )
    assert LICENCES._component("libfoo.so.1", LICENCES.DEPENDENCIES) is None


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="an ELF on this host")
def test_elf_needed_reads_a_real_extension_module() -> None:
    """The pure-Python `DT_NEEDED` reader on numpy's own extension module of this interpreter."""
    import numpy

    (module,) = Path(numpy.__file__).parent.glob("_core/_multiarray_umath.*.so")
    needed = LICENCES.elf_needed(module.read_bytes())
    assert "libc.so.6" in needed and all(name.startswith(("lib", "ld-")) for name in needed)
