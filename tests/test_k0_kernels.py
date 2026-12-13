"""K0 (ADR 0079 D2, D6; design PERF-P2 §6.6, §7.8): the backend switch, the kernel-hash pin and
the packaging invariants of the separate kernel distribution. Runs without the native module:
the module is replaced by a stand-in where a test needs one."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from openflowsheet import kernels
from openflowsheet.kernel_source import KERNEL_SOURCE_SHA256

REPO = Path(__file__).resolve().parent.parent


def _stand_in(
    sha: str = KERNEL_SOURCE_SHA256, qualified: tuple[tuple[str, str, str, str], ...] = ()
) -> SimpleNamespace:
    return SimpleNamespace(KERNEL_SOURCE_SHA256=sha, QUALIFIED=qualified)


@pytest.fixture
def absent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kernels, "_load", lambda: "openflowsheet_native does not import (test)")


def test_unknown_value_is_an_error() -> None:
    with pytest.raises(kernels.KernelError, match="OFS_KERNEL='fast'"):
        kernels.select("K1", {"OFS_KERNEL": "fast"})


def test_unset_means_auto(absent: None) -> None:
    selection = kernels.select("K1", {})
    assert (selection.requested, selection.backend) == ("auto", "reference")
    assert "does not import" in selection.reason


def test_reference_never_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kernels, "_load", lambda: pytest.fail("imported"))
    assert kernels.select("K1", {"OFS_KERNEL": "reference"}).backend == "reference"


def test_native_without_module_is_an_error(absent: None) -> None:
    with pytest.raises(kernels.KernelError, match="does not import"):
        kernels.select("K1", {"OFS_KERNEL": "native"})


def test_mismatched_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kernels, "_load", lambda: _stand_in(sha="0" * 64))
    with pytest.raises(kernels.KernelError, match="built from sources 0000"):
        kernels.select("K1", {"OFS_KERNEL": "native"})
    selection = kernels.select("K1", {"OFS_KERNEL": "auto"})
    assert selection.backend == "reference" and "built from sources" in selection.reason


def test_auto_needs_qualification(monkeypatch: pytest.MonkeyPatch) -> None:
    tag = kernels.platform_tag()
    monkeypatch.setattr(kernels, "_load", lambda: _stand_in())
    assert kernels.select("K1", {}).backend == "reference"
    assert kernels.select("K1", {"OFS_KERNEL": "native"}).backend == "native"
    for row, backend in [
        ((tag, "K1", KERNEL_SOURCE_SHA256, "run 1"), "native"),
        ((tag, "K2", KERNEL_SOURCE_SHA256, "run 1"), "reference"),
        (("elsewhere", "K1", KERNEL_SOURCE_SHA256, "run 1"), "reference"),
        ((tag, "K1", "f" * 64, "run 1"), "reference"),
    ]:
        monkeypatch.setattr(kernels, "_load", lambda row=row: _stand_in(qualified=(row,)))
        assert kernels.select("K1", {}).backend == backend, row


def test_provenance_absent_on_the_interpreted_path(
    monkeypatch: pytest.MonkeyPatch, absent: None
) -> None:
    assert kernels.provenance({}) is None
    assert kernels.provenance({"OFS_KERNEL": "reference"}) is None
    monkeypatch.setattr(kernels, "_load", lambda: _stand_in())
    assert kernels.provenance({"OFS_KERNEL": "native"}) == {
        "backend": "native",
        "kernel_source_sha256": KERNEL_SOURCE_SHA256,
    }


def test_kernel_source_hash_is_current() -> None:
    done = subprocess.run(
        [sys.executable, str(REPO / "scripts/kernel_source_hash.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_native_distribution_versions_with_openflowsheet() -> None:
    ofs = tomllib.loads((REPO / "pyproject.toml").read_text("utf-8"))["project"]
    native = tomllib.loads((REPO / "native/pyproject.toml").read_text("utf-8"))["project"]
    assert native["version"] == ofs["version"]
    assert native["requires-python"] == ofs["requires-python"]
    init = (REPO / "native/python/openflowsheet_native/__init__.py").read_text("utf-8")
    assert f'__version__ = "{ofs["version"]}"' in init


def test_openflowsheet_stays_pure() -> None:
    """ADR 0079 D2: the kernels never enter the OFS distribution's build."""
    project = tomllib.loads((REPO / "pyproject.toml").read_text("utf-8"))
    assert project["build-system"]["build-backend"] == "setuptools.build_meta"
    assert not any("native" in name for name in project["project"]["dependencies"])
    # DECISION K0-7: opt-in, at exactly this version, on the four CI platforms.
    (extra,) = project["project"]["optional-dependencies"]["native"]
    assert extra.startswith(f"openflowsheet-native=={project['project']['version']}; ")
    assert "openflowsheet_native" not in {p.name for p in (REPO / "src").iterdir()}


def test_manifest_records_the_kernel_only_when_native(monkeypatch: pytest.MonkeyPatch) -> None:
    """OQ-5: the run's numerical environment is `run.manifest.Environment`; the kernel member is
    additive and absent on the interpreted path, so no existing manifest byte moves."""
    import json  # noqa: PLC0415

    import jsonschema  # noqa: PLC0415

    from openflowsheet.run.manifest import environment  # noqa: PLC0415

    monkeypatch.setattr(kernels, "_load", lambda: _stand_in())
    monkeypatch.delenv("OFS_KERNEL", raising=False)
    assert "kernel" not in environment().as_document()
    monkeypatch.setenv("OFS_KERNEL", "native")
    member = environment().as_document()["kernel"]
    assert member == {"backend": "native", "kernel_source_sha256": KERNEL_SOURCE_SHA256}
    schema = json.loads((REPO / "schemas/run-manifest.schema.json").read_text("utf-8"))
    jsonschema.validate(member, schema["properties"]["environment"]["properties"]["kernel"])
