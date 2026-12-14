"""K0 (ADR 0079 D2, D6; design PERF-P2 §6.6, §7.6, §7.8): the backend switch, the kernel-hash
and version pins, the packaging invariants of the separate kernel distribution, the differential's
comparator and the leg classification. Runs without the native module: the module is replaced by
a stand-in where a test needs one."""

from __future__ import annotations

import ast
import importlib.util
import socket
import subprocess
import sys
import tomllib
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest
from k0_differential_support import compare, nan_patterns, partition

from openflowsheet import __version__, kernels
from openflowsheet.kernel_source import KERNEL_SOURCE_SHA256

REPO = Path(__file__).resolve().parent.parent


def _stand_in(
    sha: str = KERNEL_SOURCE_SHA256,
    qualified: tuple[tuple[str, str, str, str], ...] = (),
    version: str = __version__,
) -> SimpleNamespace:
    return SimpleNamespace(KERNEL_SOURCE_SHA256=sha, QUALIFIED=qualified, __version__=version)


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


@pytest.mark.parametrize("version", ["0.6.0", "0.7.0", None])
def test_mismatched_version(monkeypatch: pytest.MonkeyPatch, version: str | None) -> None:
    """Codex K0-RES Q2: a kernel package of another version (or none stated), even one built
    from the same sources and qualified here: `auto` falls back, `native` fails and says why."""
    tag = kernels.platform_tag()
    stand_in = _stand_in(qualified=((tag, "K1", KERNEL_SOURCE_SHA256, "run 1"),))
    if version is None:
        del stand_in.__version__
    else:
        stand_in.__version__ = version
    monkeypatch.setattr(kernels, "_load", lambda: stand_in)
    selection = kernels.select("K1", {})
    assert selection.backend == "reference"
    assert f"this package needs {__version__}" in selection.reason
    with pytest.raises(kernels.KernelError, match=f"needs {__version__}; install it with pip"):
        kernels.select("K1", {"OFS_KERNEL": "native"})
    stand_in.__version__ = __version__
    assert kernels.select("K1", {}).backend == "native"


def test_missing_or_yanked_wheel(monkeypatch: pytest.MonkeyPatch, absent: None) -> None:
    """Codex K0-RES Q2: no kernel package (no wheel for this platform, a yanked one, an index
    without it). `auto` runs the reference path; `native` fails with the cause and the
    binary-only install; neither touches the network (no runtime download)."""

    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("the backend selection opened a socket")

    monkeypatch.setattr(socket, "socket", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    selection = kernels.select("K1", {})
    assert (selection.backend, selection.reason) == (
        "reference",
        "openflowsheet_native does not import (test)",
    )
    with pytest.raises(kernels.KernelError) as raised:
        kernels.select("K1", {"OFS_KERNEL": "native"})
    assert str(raised.value) == (
        "OFS_KERNEL=native: openflowsheet_native does not import (test); install it with "
        f'pip install "openflowsheet[native]=={__version__}" --only-binary openflowsheet-native'
    )


def _import_failing(monkeypatch: pytest.MonkeyPatch, failure: ImportError, runtime: bool) -> None:
    """A Windows import of the module that fails with `failure`, the VC++ runtime present or not."""

    def import_module(name: str) -> ModuleType:
        raise failure

    kernels._load.cache_clear()
    monkeypatch.setattr(importlib, "import_module", import_module)
    monkeypatch.setattr(kernels, "_system", lambda: "win32")
    monkeypatch.setattr(kernels, "_runtime_loads", lambda name: runtime)


DLL_FAILED = "DLL load failed while importing _core: The specified module could not be found."


def test_missing_vc_runtime_falls_back_and_names_the_redistributable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """K0d (codex K0c-RES 2): the Windows wheel bundles no msvcp140.dll. Without the system's
    VC++ Redistributable, `auto` runs the reference path with the reason and `native` raises an
    error naming the Redistributable (not the package's install line: the package is there)."""
    _import_failing(monkeypatch, ImportError(DLL_FAILED), runtime=False)
    try:
        expected = (
            f"openflowsheet_native does not import ({DLL_FAILED}): msvcp140.dll is not "
            "installed; install the Microsoft Visual C++ Redistributable for Visual Studio "
            "2015-2022 (x64), https://aka.ms/vs/17/release/vc_redist.x64.exe"
        )
        selection = kernels.select("K1", {})
        assert (selection.backend, selection.reason) == ("reference", expected)
        with pytest.raises(kernels.KernelError) as raised:
            kernels.select("K1", {"OFS_KERNEL": "native"})
        assert str(raised.value) == f"OFS_KERNEL=native: {expected}"
    finally:
        kernels._load.cache_clear()


@pytest.mark.parametrize(
    "failure", [ImportError(DLL_FAILED), ModuleNotFoundError("No module named 'x'")]
)
def test_present_vc_runtime_or_absent_package_keeps_the_import_reason(
    monkeypatch: pytest.MonkeyPatch, failure: ImportError
) -> None:
    """With the runtime present (another DLL failed), or with no package at all, the reason is
    the import's own and `native` names the package's install line."""
    _import_failing(monkeypatch, failure, runtime=not isinstance(failure, ModuleNotFoundError))
    try:
        reason = f"openflowsheet_native does not import ({failure})"
        assert kernels.select("K1", {}).reason == reason
        with pytest.raises(kernels.KernelError) as raised:
            kernels.select("K1", {"OFS_KERNEL": "native"})
        install = f"; install it with {kernels.INSTALL}"
        assert str(raised.value) == f"OFS_KERNEL=native: {reason}{install}"
    finally:
        kernels._load.cache_clear()


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows leg's own VC++ runtime")
def test_the_windows_runtime_is_present_on_this_host() -> None:
    """The present case on the Windows CI leg: the runner's VC++ Redistributable loads, so an
    installed wheel imports without a bundled msvcp140.dll."""
    assert kernels._runtime_loads(kernels.VC_RUNTIME)
    if importlib.util.find_spec("openflowsheet_native") is not None:
        kernels._load.cache_clear()
        assert not isinstance(kernels._load(), str)


def test_no_runtime_download() -> None:
    """The selection module imports nothing that could fetch or install a package."""
    tree = ast.parse((REPO / "src/openflowsheet/kernels.py").read_text("utf-8"))
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        (node.module or "").split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    assert imported <= {
        "__future__",
        "collections",
        "ctypes",
        "dataclasses",
        "functools",
        "importlib",
        "numpy",
        "openflowsheet",
        "os",
        "platform",
        "sys",
        "types",
        "typing",
    }, imported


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
    # DECISION K0-7: opt-in, at exactly this version.
    native = project["project"]["optional-dependencies"]["native"]
    assert native == [f"openflowsheet-native=={project['project']['version']}"]
    assert "openflowsheet_native" not in {p.name for p in (REPO / "src").iterdir()}


def _nan(sign: int, payload: int) -> float:
    return float(np.array([(sign << 63) | (0x7FF << 52) | payload], np.uint64).view(np.float64)[0])


NANS = [_nan(0, 1 << 51), _nan(1, 1 << 51), _nan(0, (1 << 51) | 5), _nan(1, 1)]


def test_comparator_allows_matched_nans_only_where_asked() -> None:
    """Constructed NaNs of every sign and payload meeting each other: `_dot`'s exception
    (`nan_payload=False`) allows them and counts them; the strict comparison rejects them."""
    native = np.array([*NANS, 1.0, -0.0, np.inf])
    oracle = np.array([*NANS[::-1], 1.0, -0.0, np.inf])
    counts, failing = compare(native, oracle, nan_payload=False)
    assert (counts["raw_differences"], counts["allowed_differences"], counts["failures"]) == (
        4,
        4,
        0,
    )
    assert not failing.any()
    counts, failing = compare(native, oracle)
    assert (counts["raw_differences"], counts["allowed_differences"], counts["failures"]) == (
        4,
        0,
        4,
    )
    assert failing.tolist() == [True] * 4 + [False] * 3


@pytest.mark.parametrize(
    ("native", "oracle"),
    [
        (0.0, -0.0),  # signed zero
        (np.inf, -np.inf),  # signed infinity
        (np.inf, 1e308),  # infinity against a finite value
        (np.nan, 1.0),  # NaN against a number
        (np.nan, np.inf),  # NaN against an infinity
        (1.0, float(np.nextafter(1.0, 2.0))),  # one ulp
    ],
)
def test_comparator_rejects_every_other_difference(native: float, oracle: float) -> None:
    """Codex K0-RES Q1: the NaN exception reaches no other value. Each mismatch sits beside
    allowed NaN pairs and is the one failure, on the bitwise judge with the exception on."""
    left = np.array([NANS[0], native, NANS[1]])
    right = np.array([NANS[1], oracle, NANS[0]])
    counts, failing = compare(left, right, nan_payload=False)
    assert (counts["raw_differences"], counts["allowed_differences"], counts["failures"]) == (
        3,
        2,
        1,
    )
    assert failing.tolist() == [False, True, False]


def test_comparator_6b_judge() -> None:
    """§7.6b: NaN pattern and infinities exact, finite values within 2^-40 (scale floor 1)."""
    one_ulp = float(np.nextafter(1.0, 2.0))
    native = np.array([1.0, 0.0, 1e-300, np.nan, np.inf, 1.0, NANS[0]])
    oracle = np.array([one_ulp, -0.0, 2e-300, 1.0, -np.inf, 1.0 + 2.0**-39, NANS[1]])
    counts, failing = compare(native, oracle, judge="6b")
    assert failing.tolist() == [False, False, False, True, True, True, False]
    assert counts["raw_differences"] == 7 and counts["failures"] == 3


def _leg_class() -> ModuleType:
    spec = importlib.util.spec_from_file_location("k0_leg_class", REPO / "scripts/k0_leg_class.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_leg_class_is_fixed_by_the_environment() -> None:
    """Codex K0-RES (ci.yml): the class comes from the fingerprint before the differential, so a
    strict failure on a recorded reference fingerprint can never be retried as non-reference,
    and an unknown environment stays `unqualified`. The four CI legs' known environments:"""
    table = {name: leg for name, leg, _ in _leg_class().dry_table()}
    assert table == {
        "recorded TR09-manylinux_2_28": "reference",
        "recorded TR09-local": "reference",
        "recorded, other kernel sources": "unqualified",
        "ubuntu-latest, AVX-512 disabled": "unqualified",
        "ubuntu-latest, default dispatch": "unqualified",
        "ubuntu-24.04-arm": "non-reference",
        "windows-latest": "non-reference",
        "macos-latest": "non-reference",
    }


def test_ci_classifies_before_the_differential() -> None:
    """The workflow reads the class from `k0_leg_class.py` and runs the differential once under
    it: no step retries a failed strict run under a looser class."""
    workflow = (REPO / ".github/workflows/ci.yml").read_text("utf-8")
    job = workflow[workflow.index("  kernel-differential:") : workflow.index("  kernel-installs:")]
    assert "scripts/k0_leg_class.py" in job
    assert job.count("tests/test_k0_seed_differential.py") == 1
    assert "OFS_K0_LEG=non-reference" not in job


PARTITION_CLASSES = (
    "raw_nan_sign_only",
    "raw_nan_payload",
    "raw_opposite_zeros",
    "raw_finite_other",
    "raw_nonfinite_mismatch",
)


@pytest.mark.parametrize(
    ("native", "oracle", "expected"),
    [
        (_nan(0, 1 << 51), _nan(1, 1 << 51), "raw_nan_sign_only"),  # 0x7ff8... vs 0xfff8...
        (_nan(0, 1 << 51), _nan(0, (1 << 51) | 5), "raw_nan_payload"),  # same sign
        (_nan(0, 1 << 51), _nan(1, 1), "raw_nan_payload"),  # sign and payload both differ
        (0.0, -0.0, "raw_opposite_zeros"),
        (1.0, float(np.nextafter(1.0, 2.0)), "raw_finite_other"),  # one ulp
        (5e-324, -5e-324, "raw_finite_other"),  # opposite subnormals are not zeros
        (np.nan, 1.0, "raw_nonfinite_mismatch"),  # NaN mask
        (np.inf, -np.inf, "raw_nonfinite_mismatch"),  # inf mismatch
        (np.inf, 1e308, "raw_nonfinite_mismatch"),
        (np.nan, np.inf, "raw_nonfinite_mismatch"),
    ],
)
def test_the_raw_partition_classifies_each_difference_once(
    native: float, oracle: float, expected: str
) -> None:
    """Codex K0-CI1: each synthetic raw difference lands in exactly its class, beside equal
    values (equal NaNs, zeros, infinities) that count in none; the classes sum to `raw`."""
    left = np.array([native, NANS[0], -0.0, np.inf, 2.0])
    right = np.array([oracle, NANS[0], -0.0, np.inf, 2.0])
    counts = partition(left, right)
    assert counts == {name: int(name == expected) for name in PARTITION_CLASSES}
    full, _ = compare(left, right, judge="6b")
    assert full["raw_differences"] == 1 and all(full[name] == counts[name] for name in counts)


def test_the_raw_partition_sums_over_a_mixed_array() -> None:
    native = np.array([NANS[0], NANS[0], 0.0, 1.0, np.nan, 3.0, NANS[2]])
    oracle = np.array([NANS[1], NANS[2], -0.0, 2.0, 1.0, 3.0, NANS[2]])
    counts = partition(native, oracle)
    assert [counts[name] for name in PARTITION_CLASSES] == [1, 1, 1, 1, 1]
    assert compare(native, oracle)[0]["raw_differences"] == 5
    assert nan_patterns(native) == {"0x7ff8000000000000": 3, "0x7ff8000000000005": 1}
