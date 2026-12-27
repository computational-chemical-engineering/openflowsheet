"""X07b section 4.4, "Availability" and "Schema": when the optimiser may run (gate G4).

The default suite's half, without the `nlp` extra: the three audited refusals of `optimize()` (no
extra, no record, another lock), the judgement of the loaded libraries on given lists of each
platform's paths, and the report's optional `environment_record`. The other half runs in the built
environment (`tests/test_m03_nlp_greybox.py`).
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from m03_support import flowsheet, nlp_formulation

from openflowsheet import _platform
from openflowsheet.environments import RECORD_PATH, new_record, record_bytes
from openflowsheet.schema_check import schema_errors
from openflowsheet.studies.nlp import closure, loaded_stack
from openflowsheet.studies.nlp.closure import audited_solver, optimize

REPORT = "optimization-report.schema.json"
BUILD = "python -m openflowsheet.environments build nlp"
#: Written by version 0.4 through PyNumero; the same bytes on `main`.
OLD_REPORT = REPO_ROOT / "tests/fixtures/opt/replay/OPT-A2/optimization-report.json"


# -- the three refusals ---------------------------------------------------------------------------


@pytest.fixture
def prefix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An environment of our own at `sys.prefix`, on a platform the audit covers, with a `cyipopt`
    that can be found and that no test may import."""
    site = tmp_path / "site"
    site.mkdir()
    (site / "cyipopt.py").write_text("IPOPT_VERSION = (0, 0, 0)\n", encoding="utf-8")
    monkeypatch.syspath_prepend(site)
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "env"))
    monkeypatch.setattr(closure, "AUDITED_PLATFORMS", (closure.running_platform(),))
    return tmp_path / "env"


def _write_record(prefix: Path, **changes: Any) -> None:
    path = prefix / RECORD_PATH
    path.parent.mkdir(parents=True)
    path.write_bytes(record_bytes(new_record("nlp", _platform.platform_id(), "none") | changes))


def _refusal() -> str:
    """The one reason of `optimize()`, refused before the adapter, and so cyipopt, is imported."""
    report = optimize(nlp_formulation(), flowsheet({}))
    assert report.status == "UNSUPPORTED"
    assert report.reason_codes == ("NLP_SOLVER_UNAVAILABLE",)
    assert report.starts == ()
    assert not {"cyipopt", closure.ADAPTER_MODULE} & set(sys.modules)
    assert schema_errors(REPORT, report.as_document()) == []
    return report.reasons[0].detail


def test_g4_an_environment_with_the_packaged_locks_is_available(prefix: Path) -> None:
    """The control: with the record in place nothing else of the fixture refuses."""
    _write_record(prefix)
    assert audited_solver().available, audited_solver().detail


def test_g4_no_extra_is_refused(prefix: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_record(prefix)
    monkeypatch.setattr(closure, "NLP_LIBRARIES", ("openflowsheet_no_such_library",))
    detail = _refusal()
    assert detail.startswith("the optional `nlp` extra is not installed")
    assert "record" not in detail


def test_g4_no_record_is_refused_with_the_build_command(prefix: Path) -> None:
    detail = _refusal()
    assert detail.startswith(f"no environment record ({RECORD_PATH.as_posix()})")
    assert BUILD in detail and "not installed" not in detail


def test_g4_another_lock_is_refused_by_its_name(prefix: Path) -> None:
    locks = new_record("nlp", _platform.platform_id(), "none")["locks"]
    _write_record(prefix, locks=locks | {"nlp.pip.lock": "0" * 64})
    detail = _refusal()
    assert detail.startswith("nlp.pip.lock: the environment was not made from the packaged lock")
    assert BUILD in detail


def test_the_record_is_the_last_problem_named(
    prefix: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(closure, "NLP_LICENCES_ACCEPTED", False)
    monkeypatch.setattr(closure, "AUDITED_PLATFORMS", ())
    detail = audited_solver().detail
    found = [detail.index(text) for text in ("(N1)", "is not audited", "no environment record")]
    assert found == sorted(found)


@pytest.mark.parametrize("changes", [{"platform": None}, {"environment": ["nlp"]}])
def test_a_malformed_record_is_no_record(prefix: Path, changes: dict[str, Any]) -> None:
    _write_record(prefix, **changes)
    assert audited_solver().detail.startswith("no environment record")


# -- the loaded libraries, on lists of paths ------------------------------------------------------

_ENVIRONMENTS = {
    "linux": ("/env/lib/python3.13/site-packages/casadi", "/env/lib/"),
    "macos": ("/Users/a b/env/lib/python3.13/site-packages/casadi", "/Users/a b/env/lib/"),
    "windows": (r"C:\env\Lib\site-packages\casadi", "C:\\env\\Library\\bin\\"),
}


@pytest.mark.parametrize(
    ("system", "names"),
    [
        ("linux", ["libipopt.so.3", "libcoinmumps.so.3", "libmetis.so", "libcasadi.so.3.7"]),
        ("macos", ["libipopt.3.dylib", "libdmumps_seq.dylib", "libmetis.dylib", "libcasadi.dylib"]),
        ("windows", ["ipopt-3.dll", "libdmumps-5.8.dll", "METIS.DLL", "libcasadi.dll"]),
    ],
)
def test_ipopt_mumps_and_metis_are_forbidden_only_from_casadi(
    system: str, names: list[str]
) -> None:
    casadi, environment = _ENVIRONMENTS[system]
    separator = "\\" if system == "windows" else "/"
    own = [environment + name for name in names]
    bundled = [casadi + separator + name for name in names]
    forbidden = loaded_stack.forbidden_libraries(own + bundled, casadi)
    assert forbidden == sorted(bundled[:3])
    assert loaded_stack.forbidden_libraries(own + bundled, None) == []


@pytest.mark.parametrize(
    ("prefix", "own", "others"),
    [
        (
            "/env",
            ["/env/lib/libipopt.so.3.14.20", "/env/lib/libmetis.so", "/usr/lib/libc.so.6"],
            ["/opt/libipopt.so.3", "/env2/lib/libdmumps_seq.so", "/usr/lib/libmetis.so.5"],
        ),
        (
            "/Users/a b/env",
            ["/Users/a b/env/lib/libipopt.3.dylib", "/usr/lib/libSystem.B.dylib"],
            ["/opt/homebrew/lib/libipopt.3.dylib", "/usr/local/lib/libdmumps.dylib"],
        ),
        (
            r"C:\env",
            [r"c:\ENV\Library\bin\ipopt-3.dll", r"C:\Windows\System32\kernel32.dll"],
            [r"C:\idaes\bin\ipopt-3.dll", r"D:\env\Library\bin\dmumps.dll", r"C:\m\METIS.DLL"],
        ),
    ],
    ids=["linux", "macos", "windows"],
)
def test_the_solvers_libraries_are_the_environments_own(
    prefix: str, own: list[str], others: list[str]
) -> None:
    """Review S1."""
    assert loaded_stack.solver_libraries_outside(own + others, prefix) == sorted(others)


@pytest.mark.parametrize("platform_id", sorted(_platform.PLATFORM_IDS.values()))
def test_no_library_of_an_audited_environment_is_refused(platform_id: str) -> None:
    """Every library a solve loaded there, as the inventory of its platform records it."""
    record = REPO_ROOT / f"benchmarks/x07b/nlp-inventory-{platform_id}.json"
    rows = json.loads(record.read_text(encoding="utf-8"))["loaded_libraries"]
    paths = [str(row["path"]) for row in rows]
    prefix, casadi = "/env", "/env/lib/python3.13/site-packages/casadi"
    if platform_id.startswith("windows-"):
        prefix, casadi = r"C:\env", r"C:\env\Lib\site-packages\casadi"
        paths = [path.replace("/", "\\") for path in paths]
    paths = [path.replace("$ENV", prefix) for path in paths]
    assert any("ipopt" in path for path in paths)
    assert loaded_stack.solver_libraries_outside(paths, prefix) == []
    assert loaded_stack.forbidden_libraries(paths, casadi) == []


def test_a_windows_directory_is_the_same_in_another_case() -> None:
    path = r"c:\ENV\lib\SITE-PACKAGES\casadi\ipopt.dll"
    assert loaded_stack.forbidden_libraries([path], _ENVIRONMENTS["windows"][0]) == [path]


@pytest.mark.parametrize(
    ("path", "refused"),
    [
        ("/opt/lib/libhsl.so", True),
        ("/opt/lib/libcoinhsl.dylib", True),
        (r"C:\hsl\bin\coinhsl.dll", True),
        (r"C:\hsl\bin\ipopt-3.dll", False),
        ("/env/lib/libmkl_rt.so.2", True),
        ("/env/lib/libmkl_core.dylib", True),
        (r"C:\env\Library\bin\mkl_rt.2.dll", True),
        (r"C:\env\Library\bin\MKL_core.2.dll", True),
        ("/env/lib/libopenblas.so.0", False),
    ],
)
def test_hsl_and_mkl_are_forbidden_from_anywhere_by_file_name(path: str, refused: bool) -> None:
    assert loaded_stack.forbidden_libraries([path], None) == ([path] if refused else [])


def test_a_module_from_outside_the_environment_is_named() -> None:
    user = r"C:\Users\a\AppData\Roaming\Python\Python313\site-packages\numpy\__init__.py"
    inside = r"c:\env\Lib\site-packages\scipy\__init__.py"
    found = loaded_stack.modules_outside({"numpy": user, "scipy": inside}, r"C:\env")
    assert found == [f"numpy from {user}"]
    files = {
        "cyipopt": "/env/lib/python3.13/site-packages/cyipopt/__init__.py",
        "casadi": "/env2/lib/python3.13/site-packages/casadi/__init__.py",
    }
    assert loaded_stack.modules_outside(files, "/env") == [f"casadi from {files['casadi']}"]


def test_the_openmp_runtimes_of_each_platform_are_recognised() -> None:
    runtimes = [
        "/env/lib/libgomp.so.1.0.0",
        "/env/lib/libomp.dylib",
        "/env/lib/libomp.so",
        "/env/lib/libiomp5.so",
        r"C:\Windows\System32\VCOMP140.DLL",
        r"C:\env\Library\bin\libiomp5md.dll",
        r"C:\env\Library\bin\libomp.dll",
    ]
    others = ["/env/lib/libompi.so", "/env/lib/libgompers.so", r"C:\env\vcomp140x\numpy.dll"]
    assert loaded_stack.openmp_libraries(runtimes + others) == sorted(runtimes)


def test_this_process_is_judged_by_what_it_loaded(monkeypatch: pytest.MonkeyPatch) -> None:
    """`_platform.loaded_libraries()` is what is read, on every platform; and numpy, loaded here,
    is outside another prefix."""
    monkeypatch.setattr(_platform, "loaded_libraries", lambda: ["[heap]", sys.executable])
    assert loaded_stack.loaded_paths() == [str(Path(sys.executable).resolve())]
    loaded = ["/opt/lib/libhsl.so", "/opt/lib/libipopt.so.3"]
    monkeypatch.setattr(loaded_stack, "loaded_paths", lambda: loaded)
    monkeypatch.setattr(sys, "prefix", str(REPO_ROOT / "no-such-environment"))
    forbidden, outside, foreign = loaded_stack.environment_problems()
    assert forbidden == "objects the audit forbids are mapped: ['/opt/lib/libhsl.so']"
    assert outside.startswith("solver libraries from outside the environment")
    assert outside.endswith(": ['/opt/lib/libipopt.so.3']")
    assert foreign.startswith("modules loaded from outside the environment") and "numpy" in foreign


# -- the report's record --------------------------------------------------------------------------


def test_a_stored_report_without_the_record_stays_valid() -> None:
    report = json.loads(OLD_REPORT.read_bytes())
    environment = report["solver"]["environment"]
    assert environment["pynumero_asl"]["sha256"] is not None
    assert "environment_record" not in environment
    assert schema_errors(REPORT, report) == []


@pytest.mark.parametrize("platform_id", sorted(_platform.PLATFORM_IDS.values()))
def test_the_report_takes_the_record_the_builder_writes(platform_id: str) -> None:
    report = json.loads(OLD_REPORT.read_bytes())
    record = json.loads(record_bytes(new_record("nlp", platform_id, "wheel")))
    report["solver"]["environment"]["environment_record"] = record
    assert schema_errors(REPORT, report) == []
    for member in record:
        broken = copy.deepcopy(report)
        del broken["solver"]["environment"]["environment_record"][member]
        assert schema_errors(REPORT, broken) != [], member
    record["locks"]["nlp.pip.lock"] = "not a hash"
    assert schema_errors(REPORT, report) != []
