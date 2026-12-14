"""K0c (MR-12 v03, R-1087 proposed): the `native` extra's licence inventory and its check.

`scripts/k0_native_licences.py` reads `docs/k0-native-licences.json` from the repaired wheels;
without them (here) `--check` regenerates it from the per-wheel facts it records and the
repository's own declarations. K0d (codex K0c-RES): the GCC and MSVC rows carry scoped rulings,
the wheels ship the third-party notices, the Windows wheel bundles no msvcp140.dll; the rows
read before that layout are pending a refresh. This module pins the open rows exactly, so a new
unaudited item, or a ruling recorded without its test moving, is caught.
"""

from __future__ import annotations

import copy
import importlib.metadata
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tomllib
import zipfile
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
#: K0d2: no row open. The GCC and MSVC rows carry codex K0c-RES's scoped rulings, glibc's
#: crti.o/crtn.o (found by K0d's link trace) codex K0d-RES's, scoped to the traced x86_64 image.
OPEN_RULINGS: list[str] = []
#: The three rows of CI 49153390444 pending a refresh, and the aarch64 glibc-crt outside its
#: ruling (K0-31).
PENDING = 4


def _committed() -> dict[str, Any]:
    record: dict[str, Any] = json.loads(LICENCES.RECORD.read_text(encoding="utf-8"))
    return record


def _with_ruling(monkeypatch: pytest.MonkeyPatch, component: str, ruling: object) -> dict[str, Any]:
    components = copy.deepcopy(LICENCES.COMPONENTS)
    components[component]["ruling"] = ruling
    monkeypatch.setattr(LICENCES, "COMPONENTS", components)
    return _committed()


ACCEPTED = {
    "status": "accepted-scoped",
    "scope": "test",
    "artifacts": list(LICENCES.ARTIFACTS),
    "distribution": "not cleared",
    "evidence": "docs/derivations/K0c-RES-codex.md",
}
#: K0-31: glibc-crt's ruling covers the traced x86_64 wheel only; the aarch64 wheel's crt objects
#: (inferred from its toolchain, not traced) are outside it.
OUTSIDE = ["kernel-wheel-ubuntu-24.04-arm: glibc-crt is outside its ruling's scope"]


def test_the_record_regenerates_byte_identically() -> None:
    record = LICENCES.build(_committed()["wheels"])
    assert LICENCES.render(record) == LICENCES.RECORD.read_text(encoding="utf-8")


def test_the_check_passes_with_only_the_pending_rows() -> None:
    found, pending = LICENCES.problems(_committed())
    assert found == OPEN_RULINGS
    assert len(pending) == PENDING
    run = subprocess.run(
        [sys.executable, "scripts/k0_native_licences.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0
    assert run.stdout.splitlines()[-1] == (
        f"k0 native licences: pass (0 problems, {PENDING} pending a refresh or a ruling; from the "
        "recorded facts only, not the artifacts)"
    )


def test_gcc_and_msvc_carry_affirmative_scoped_rulings() -> None:
    for component in ("gcc-runtime", "msvc-runtime"):
        audit = LICENCES.COMPONENTS[component]
        assert audit["ruling"]["status"] == "accepted-scoped"
        assert audit["ruling"]["distribution"].startswith("not cleared")
        assert LICENCES.ruling_problems(component, audit) == []
    assert LICENCES.COMPONENTS["gcc-runtime"]["spdx"] == "GPL-3.0-or-later WITH GCC-exception-3.1"


def test_glibc_crt_carries_codex_k0d_res_scoped_ruling() -> None:
    """Codex K0d-RES (K0-27): accepted-scoped for MR-12's K0 inventory, the traced x86_64
    manylinux_2_28 image only, distribution held; the record names the object/package pin, the
    link trace, both source headers and the exception."""
    audit = LICENCES.COMPONENTS["glibc-crt"]
    ruling = audit["ruling"]
    assert ruling["status"] == "accepted-scoped"
    assert ruling["evidence"] == "docs/derivations/K0d-RES-codex.md"
    assert "traced x86_64 manylinux_2_28 image only" in ruling["scope"]
    assert "not aarch64" in ruling["scope"]
    assert ruling["distribution"].startswith("held")
    for fact in (
        "glibc-devel 2.28-251.el8_10.53",
        "crti.o and crtn.o",
        "ld -t -t",
        "glibc-2.28/sysdeps/x86_64/crti.S",
        "glibc-2.28/sysdeps/x86_64/crtn.S",
        "GCC-exception-2.0",
    ):
        assert fact in audit["read"]
    assert audit["spdx"] == "LGPL-2.1-or-later WITH GCC-exception-2.0"
    assert LICENCES.ruling_problems("glibc-crt", audit) == []
    assert "Codex K0d-RES" in (ROOT / ruling["evidence"]).read_text(encoding="utf-8")


def test_glibc_crt_passes_only_with_its_scoped_evidence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Without codex K0d-RES's file, or without the scope, the glibc row fails again."""
    audit = LICENCES.COMPONENTS["glibc-crt"]
    for key, expected in (
        ("scope", "glibc-crt: the ruling has no scope"),
        ("evidence", "glibc-crt: the ruling has no evidence"),
    ):
        stripped = {**audit, "ruling": {**audit["ruling"], key: ""}}
        assert LICENCES.ruling_problems("glibc-crt", stripped) == [expected]
    monkeypatch.setattr(LICENCES, "ROOT", tmp_path)
    assert LICENCES.ruling_problems("glibc-crt", audit) == [
        "glibc-crt: the ruling's evidence docs/derivations/K0d-RES-codex.md is not in the "
        "repository"
    ]


def test_msvc_stays_held_with_codex_k0d_res_release_list() -> None:
    """Codex K0d-RES (K0-28): no status change; the distribution names what a Windows release
    must capture first, and `--release` fails on it."""
    ruling = LICENCES.COMPONENTS["msvc-runtime"]["ruling"]
    assert ruling["status"] == "accepted-scoped"
    assert ruling["distribution"].startswith("not cleared")
    for item in (
        "Visual Studio edition and toolset, with the matching licence terms",
        "link map separating the archive members included from the imports",
        "the STL header terms",
        "redistribution grant and its conditions for the compiled startup objects",
        "DLL list alone is insufficient",
        "escalate to the owner or legal",
    ):
        assert item in ruling["distribution"]
    assert any(
        line.startswith("msvc-runtime: distribution held")
        for line in LICENCES.problems(_committed(), release=True)[0]
    )


def test_an_accepted_ruling_closes_its_row(monkeypatch: pytest.MonkeyPatch) -> None:
    record = _with_ruling(monkeypatch, "glibc-crt", ACCEPTED)
    assert LICENCES.problems(record)[0] == []


@pytest.mark.parametrize(
    ("ruling", "expected"),
    [
        (
            {**ACCEPTED, "status": "pending"},
            "glibc-crt: ruling 'pending' is not an accepted scoped ruling",
        ),
        (
            {**ACCEPTED, "status": "rejected"},
            "glibc-crt: ruling 'rejected' is not an accepted scoped ruling",
        ),
        ("R-0000", "glibc-crt: ruling 'R-0000' is not an accepted scoped ruling"),
        (
            {**ACCEPTED, "evidence": "docs/no-such-file.md"},
            "glibc-crt: the ruling's evidence docs/no-such-file.md is not in the repository",
        ),
        ({**ACCEPTED, "scope": ""}, "glibc-crt: the ruling has no scope"),
    ],
)
def test_a_pending_rejected_or_unsupported_ruling_fails(
    monkeypatch: pytest.MonkeyPatch, ruling: object, expected: str
) -> None:
    """Codex K0c-RES 3: a truthy ruling is not enough; only an accepted scoped one with its
    scope, distribution status and an evidence file of the repository passes."""
    assert LICENCES.problems(_with_ruling(monkeypatch, "glibc-crt", ruling))[0] == [expected]


def test_the_three_lists_of_each_wheel() -> None:
    """Codex K0-CI1: per wheel, bundled files, compiled-in code and external dependencies."""
    wheels = {w["artifact"]: w for w in _committed()["wheels"]}
    assert list(wheels) == list(LICENCES.ARTIFACTS)
    bundled = {a: [b["component"] for b in w["bundled"]] for a, w in wheels.items()}
    assert bundled == {
        "kernel-wheel-ubuntu-latest": [],
        "kernel-wheel-ubuntu-24.04-arm": [],
        "kernel-wheel-macos-latest": [],
        "kernel-wheel-windows-latest": ["msvc-redist-dll"],
    }
    common = ["openflowsheet-native", "nanobind", "tsl-robin-map"]
    assert {a: w["compiled_in"] for a, w in wheels.items()} == {
        "kernel-wheel-ubuntu-latest": [*common, "gcc-runtime", "glibc-crt"],
        "kernel-wheel-ubuntu-24.04-arm": [*common, "gcc-runtime", "glibc-crt"],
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


def test_the_rows_sources() -> None:
    """K0d: the x86-64 row is read from a local build in CI's pinned image at K0d's layout; the
    other three are K0c's CI run, pending a refresh from the next run."""
    sources = {w["artifact"]: w["source"] for w in _committed()["wheels"]}
    assert sources["kernel-wheel-ubuntu-latest"]["kind"] == "local"
    assert sources["kernel-wheel-ubuntu-latest"]["builder"] == LICENCES.LOCAL_BUILDER
    for artifact in LICENCES.ARTIFACTS[1:]:
        assert sources[artifact] == {
            "kind": "ci",
            "ci_run": 49153390444,
            "commit": "d7e1396031debc9f37ed031aaab5da2ad0732d08",
        }


def test_the_local_wheel_ships_the_notices_and_the_windows_row_is_pending() -> None:
    record = _committed()
    wheels = {w["artifact"]: w for w in record["wheels"]}
    assert LICENCES.layout_problems(record, wheels["kernel-wheel-ubuntu-latest"]) == []
    windows = LICENCES.layout_problems(record, wheels["kernel-wheel-windows-latest"])
    licences = "openflowsheet_native-0.7.0.dev0.dist-info/licenses/"
    assert windows == [
        f"kernel-wheel-windows-latest: {licences}third_party/nanobind/LICENSE is missing or not "
        "byte-equal to native/third_party/nanobind/LICENSE",
        f"kernel-wheel-windows-latest: {licences}third_party/tsl-robin-map/LICENSE is missing "
        "or not byte-equal to native/third_party/tsl-robin-map/LICENSE",
        "kernel-wheel-windows-latest: delvewheel-patch's notice third_party/delvewheel/LICENSE "
        "is not shipped",
        "kernel-wheel-windows-latest: openflowsheet_native.libs/"
        "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll is msvc-redist-dll, excluded",
    ]


#: K0-30 (codex K0d-RES): every accepted ruling holds its distribution, so `--release` fails on it.
HELD = ["gcc-runtime", "glibc-crt", "msvc-runtime"]


def test_release_fails_on_pending_rows() -> None:
    """Step 17c (`--release`): a row read before K0d's layout fails instead of pending."""
    found, pending = LICENCES.problems(_committed(), release=True)
    assert pending == []
    assert len(found) == len(OPEN_RULINGS) + len(HELD) + len(OUTSIDE) + 2 + 2 + 4


def test_release_fails_while_distribution_is_held(monkeypatch: pytest.MonkeyPatch) -> None:
    """Codex K0d-RES: the release failure is preserved while an accepted ruling holds
    distribution, even with every row refreshed; only a cleared distribution lifts it."""
    monkeypatch.setattr(LICENCES, "PRE_K0D_RUNS", ())
    record = _committed()
    for row in record["wheels"]:
        row["files"] = row["files"] + [
            {
                "path": f"openflowsheet_native-0.7.0.dev0.dist-info/licenses/{n['path']}",
                "sha256": n["sha256"],
            }
            for n in record["notices"]
        ]
        row["bundled"] = []
        row["compiled_in"] = [c for c in row["compiled_in"] if c != "delvewheel-patch"]
    found = LICENCES.problems(record, release=True)[0]
    held = [line for line in found if "distribution held" in line]
    assert [line.split(":")[0] for line in held] == HELD
    assert [line for line in found if line not in held] == OPEN_RULINGS + OUTSIDE
    assert LICENCES.problems(record) == (OPEN_RULINGS, OUTSIDE)
    components = copy.deepcopy(LICENCES.COMPONENTS)
    for component in HELD:
        components[component]["ruling"]["distribution"] = "cleared: test"
    monkeypatch.setattr(LICENCES, "COMPONENTS", components)
    assert LICENCES.problems(record, release=True)[0] == OPEN_RULINGS + OUTSIDE


def test_a_ruling_covers_only_the_artifacts_it_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """Codex K0d-RES, no generalization to aarch64 (K0-31): the glibc ruling names the x86_64
    wheel only, so the aarch64 wheel's glibc-crt is pending under `--check` and fails under
    `--release`; a ruling naming no artifacts, or a name that is not an artifact, fails."""
    assert LICENCES.COMPONENTS["glibc-crt"]["ruling"]["artifacts"] == ["kernel-wheel-ubuntu-latest"]
    assert LICENCES.COMPONENTS["gcc-runtime"]["ruling"]["artifacts"] == [
        "kernel-wheel-ubuntu-latest",
        "kernel-wheel-ubuntu-24.04-arm",
    ]
    assert LICENCES.COMPONENTS["msvc-runtime"]["ruling"]["artifacts"] == [
        "kernel-wheel-windows-latest"
    ]
    found, pending = LICENCES.problems(_committed())
    assert found == OPEN_RULINGS
    assert [line for line in pending if "outside" in line] == OUTSIDE
    assert set(OUTSIDE) <= set(LICENCES.problems(_committed(), release=True)[0])
    record = _with_ruling(monkeypatch, "glibc-crt", {**ACCEPTED, "artifacts": []})
    assert LICENCES.problems(record)[0] == ["glibc-crt: the ruling has no artifacts"]
    record = _with_ruling(monkeypatch, "glibc-crt", {**ACCEPTED, "artifacts": ["aarch64"]})
    assert "glibc-crt: the ruling names 'aarch64', not an artifact" in LICENCES.problems(record)[0]


def test_a_changed_or_missing_notice_fails() -> None:
    record = _committed()
    row = record["wheels"][0]
    row["source"] = {"kind": "local", "commit": "0" * 40, "builder": "test"}
    licences = "openflowsheet_native-0.7.0.dev0.dist-info/licenses/third_party/nanobind/LICENSE"
    row["files"] = [{**f, "sha256": "0" * 64} if f["path"] == licences else f for f in row["files"]]
    record["notices"][0]["sha256"] = "1" * 64
    found = LICENCES.problems(record)[0]
    assert (
        f"kernel-wheel-ubuntu-latest: {licences} is missing or not byte-equal to native/"
        "third_party/nanobind/LICENSE" in found
    )
    assert "notice native/LICENSE is not byte-equal to its source" not in found
    record["notices"][1]["sha256"] = "1" * 64
    assert (
        "notice native/third_party/nanobind/LICENSE is not byte-equal to its source"
        in (LICENCES.problems(record)[0])
    )


def test_the_windows_repair_must_exclude_msvcp140() -> None:
    record = _committed()
    assert "--exclude msvcp140.dll" in record["windows_repair"]
    record["windows_repair"] = None
    assert (
        "the Windows repair command does not exclude msvcp140.dll" in (LICENCES.problems(record)[0])
    )


def _tarball(path: Path, members: dict[str, bytes]) -> Path:
    with tarfile.open(path, "w:gz") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


#: K0-29: the sdist's PKG-INFO fields the check reads.
PKG_INFO = (
    b"Metadata-Version: 2.4\nName: openflowsheet-native\nVersion: 0.7.0.dev0\n"
    b"License-Expression: Apache-2.0\nDynamic: License\nDynamic: License-Expression\n\n"
)


def test_the_sdist_check(tmp_path: Path) -> None:
    notices = {p: (ROOT / "native" / p).read_bytes() for p in LICENCES.NOTICES}
    top = "openflowsheet_native-0.7.0.dev0"
    members = {f"{top}/{p}": d for p, d in notices.items()} | {f"{top}/PKG-INFO": PKG_INFO}
    good = _tarball(tmp_path / f"{top}.tar.gz", members)
    assert LICENCES.sdist_problems(good) == []
    (tmp_path / "bad").mkdir()
    partial = {n: d for n, d in members.items() if n != f"{top}/LICENSE"}
    bad = _tarball(tmp_path / "bad" / f"{top}.tar.gz", partial)
    assert LICENCES.sdist_problems(bad) == [
        f"{top}.tar.gz: {top}/LICENSE is missing or not byte-equal to native/LICENSE"
    ]


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (
            {"third_party/nanobind/src/nb_func.cpp": b"//"},
            "{top}/third_party/nanobind/src/nb_func.cpp is third-party content besides the notices",
        ),
        (
            {"PKG-INFO": PKG_INFO.replace(b"Apache-2.0", b"Apache-2.0 AND MIT")},
            "License-Expression 'Apache-2.0 AND MIT', not 'Apache-2.0'",
        ),
        (
            {"PKG-INFO": PKG_INFO.replace(b"Dynamic: License-Expression\n", b"")},
            "License-Expression is not marked Dynamic",
        ),
    ],
)
def test_the_sdist_holds_notices_only_and_keeps_our_expression(
    tmp_path: Path, change: dict[str, bytes], expected: str
) -> None:
    """K0-29 (codex K0d-RES): the sdist keeps Apache-2.0 only while it carries no third-party
    code, and marks the field Dynamic since its wheels differ."""
    top = "openflowsheet_native-0.7.0.dev0"
    members = {p: (ROOT / "native" / p).read_bytes() for p in LICENCES.NOTICES}
    members |= {"PKG-INFO": PKG_INFO, **change}
    sdist = _tarball(tmp_path / f"{top}.tar.gz", {f"{top}/{p}": d for p, d in members.items()})
    assert LICENCES.sdist_problems(sdist) == [f"{top}.tar.gz: " + expected.format(top=top)]


def _wheel(path: Path, expression: str) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "openflowsheet_native-0.7.0.dev0.dist-info/METADATA",
            "Metadata-Version: 2.4\nName: openflowsheet-native\n"
            f"License-Expression: {expression}\n",
        )
    return path


def test_a_wheel_carries_the_wheel_expression(tmp_path: Path) -> None:
    wheel = "openflowsheet_native-0.7.0.dev0-cp312-abi3-linux_x86_64.whl"
    good = _wheel(tmp_path / wheel, "Apache-2.0 AND BSD-3-Clause AND MIT")
    assert LICENCES.wheel_metadata_problems(good) == []
    (tmp_path / "old").mkdir()
    old = _wheel(tmp_path / "old" / wheel, "Apache-2.0")
    assert LICENCES.wheel_metadata_problems(old) == [
        f"{wheel}: License-Expression 'Apache-2.0', not 'Apache-2.0 AND BSD-3-Clause AND MIT'"
    ]


def test_the_licence_provider_per_build_state() -> None:
    """K0-29: only the sdist keeps Apache-2.0; the field is reported as differing in wheels."""
    module = LICENCES._licence_provider()
    assert module.WHEEL == "Apache-2.0 AND BSD-3-Clause AND MIT"
    assert module.SDIST == "Apache-2.0"
    for state in ("sdist", "wheel", "editable", "metadata_wheel", "metadata_editable"):
        provider = module.Licence()
        provider.build_state(state)
        expected = module.SDIST if state == "sdist" else module.WHEEL
        assert provider.dynamic_metadata({}, {}) == {"license": expected}
    assert module.Licence().dynamic_wheel({}) == {"license": True}
    with pytest.raises(RuntimeError, match="takes no settings"):
        module.Licence().dynamic_metadata({"result": "x"}, {})


def test_the_licence_declaration(monkeypatch: pytest.MonkeyPatch) -> None:
    """The record's distribution licence, and what breaks it: a static licence, a wheel
    expression missing a compiled-in component, an sdist expression other than ours. The root
    `openflowsheet` package stays Apache-2.0."""
    licence = _committed()["distribution"]["license"]
    assert licence["wheel"] == "Apache-2.0 AND BSD-3-Clause AND MIT"
    assert licence["sdist"] == "Apache-2.0"
    assert LICENCES.licence_problems(licence) == []
    assert LICENCES.licence_problems({**licence, "static": "Apache-2.0"}) == [
        "native/pyproject.toml's license is not dynamic (K0-29: per artifact)"
    ]
    assert LICENCES.licence_problems({**licence, "wheel": "Apache-2.0 AND BSD-3-Clause"}) == [
        "the wheel's licence 'Apache-2.0 AND BSD-3-Clause' is not the AND of "
        "['Apache-2.0', 'BSD-3-Clause', 'MIT']"
    ]
    assert LICENCES.licence_problems({**licence, "sdist": "MIT"}) == [
        "the sdist's licence 'MIT' is not ours"
    ]
    assert LICENCES.licence_problems({**licence, "providers": []}) != []
    root = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert root["license"] == "Apache-2.0"


def test_a_built_sdist_and_wheel_metadata(tmp_path: Path) -> None:
    """K0-29 end to end: scikit-build-core 1.2.0 (the build pin) builds the sdist and prepares
    the wheel's metadata from a copy of native/ (no compile); PKG-INFO keeps Apache-2.0,
    `Dynamic`, the wheel's METADATA carries the AND, both name the three notices. Runs where the
    build backend is installed (K0d2 ran it in a venv with the build pins)."""
    backend = pytest.importorskip("scikit_build_core.build")
    assert importlib.metadata.version("scikit-build-core") == "1.2.0"
    source = tmp_path / "native"
    shutil.copytree(ROOT / "native", source, ignore=shutil.ignore_patterns("__pycache__", "build"))
    here = Path.cwd()
    os.chdir(source)
    try:
        sdist = tmp_path / backend.build_sdist(str(tmp_path))
        info = tmp_path / "meta"
        info.mkdir()
        dist_info = info / backend.prepare_metadata_for_build_wheel(str(info))
    finally:
        os.chdir(here)
    assert LICENCES.sdist_problems(sdist) == []
    metadata = LICENCES._headers((dist_info / "METADATA").read_text(encoding="utf-8"))
    assert metadata["License-Expression"] == "Apache-2.0 AND BSD-3-Clause AND MIT"
    assert metadata.get_all("License-File") == sorted(LICENCES.NOTICES)
    assert metadata.get_all("Dynamic") is None


def test_the_nanobind_sdist_check_rejects_another_file(tmp_path: Path) -> None:
    other = _tarball(tmp_path / "nanobind-3.1.0.tar.gz", {"x": b""})
    assert LICENCES.nanobind_problems(other) == [
        "nanobind-3.1.0.tar.gz: sha256 is not PyPI's nanobind-3.1.0.tar.gz"
    ]


def test_every_external_dependency_is_not_distributed() -> None:
    for wheel in _committed()["wheels"]:
        for dependency in wheel["runtime_dependencies"]:
            verdict = LICENCES.COMPONENTS[dependency["component"]]["verdict"]
            assert verdict in ("external", "ruling-required"), dependency


def test_an_unaudited_bundled_file_or_dependency_fails() -> None:
    record = _committed()
    record["wheels"][0]["bundled"].append(
        {"path": "openflowsheet_native.libs/libfoo.so", "sha256": "0" * 64, "component": None}
    )
    record["wheels"][2]["runtime_dependencies"].append(
        {"of": "x", "name": "/opt/libbar.dylib", "component": None}
    )
    found = LICENCES.problems(record)[0]
    assert found[:2] == [
        "kernel-wheel-ubuntu-latest: openflowsheet_native.libs/libfoo.so has no audited component",
        "kernel-wheel-macos-latest: /opt/libbar.dylib has no audited component",
    ]


def test_a_second_requirement_or_a_dependency_fails() -> None:
    record = _committed()
    record["extra"]["requirements"].append("numpy")
    record["distribution"]["dependencies"] = ["numpy"]
    found = LICENCES.problems(record)[0]
    assert found[0].startswith("the extra is ") and found[1].endswith(
        "declares dependencies ['numpy']"
    )


def test_a_changed_declaration_breaks_the_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    """The repository's parts are read again: a changed notice hash moves the record."""
    real = LICENCES.repository

    def moved() -> dict[str, Any]:
        parts: dict[str, Any] = real()
        parts["notices"][0]["sha256"] = "0" * 64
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
