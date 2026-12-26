"""X07b section 4.5: what `scripts/environment_inventory.py` refuses, on given rows with the file
names of Windows, macOS and Linux, without the environment; and the committed records, judged again.
The inventory of a real environment is `scripts/m03_nlp_check.sh`'s.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import environment_inventory as inventory  # noqa: E402

from openflowsheet import _platform  # noqa: E402

LINUX, MACOS, WINDOWS = "linux-aarch64", "macos-arm64", "windows-x86_64"
PREFIX = {LINUX: "/home/a b/env", MACOS: "/Users/runner/env", WINDOWS: r"D:\a\_temp\Env"}
SITE = {
    LINUX: "lib/python3.13/site-packages",
    MACOS: "lib/python3.13/site-packages",
    WINDOWS: "Lib/site-packages",
}
MIT = {"path": "LICENSE", "identifiers": ["MIT"], "restrictive_clauses": []}
GPL = {"path": "COPYING", "identifiers": ["GPL-3.0"], "restrictive_clauses": []}
GCC = {"path": "COPYING.RUNTIME", "identifiers": ["GCC-exception-3.1"], "restrictive_clauses": []}


def _package(name: str, licence: str | None = "MIT", *notices: Any, version: str = "1") -> Any:
    row = {"name": name, "version": version, "build": "0", "sha256": "0" * 64}
    return row | {"declared_licence": licence, "notices": list(notices)}


def _owner(name: str, version: str = "1") -> dict[str, str]:
    return {"manager": "conda-forge", "name": name, "version": version, "build": "0"}


def _judged(
    platform_id: str, package: Any, path: str, owner: Any = "the package", **own: Any
) -> Any:
    """The judgement of an environment with one conda package and one loaded library."""
    if owner == "the package":
        owner = _owner(package["name"], package["version"])
    return inventory.judged(
        {
            "platform": platform_id,
            "conda_packages": [package],
            "pip_distributions": [{"name": "numpy"}],
            "loaded_libraries": [{"path": path, "owner": owner} | own],
        }
    )


def _failures(*arguments: Any, **own: Any) -> list[str]:
    return list(_judged(*arguments, **own)["failures"])


# -- the owner of a loaded library ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("platform_id", "path", "listed"),
    [
        (LINUX, "/home/a b/env/lib/libipopt.so.3.14.20", "lib/libipopt.so.3.14.20"),
        (MACOS, "/Users/runner/env/lib/libipopt.3.14.20.dylib", "lib/libipopt.3.14.20.dylib"),
        (WINDOWS, r"d:\a\_temp\env\library\bin\IPOPT-3.DLL", "Library/bin/ipopt-3.dll"),
    ],
)
def test_a_library_is_owned_by_the_package_that_lists_it(
    platform_id: str, path: str, listed: str
) -> None:
    owner = _owner("ipopt")
    index = inventory.owner_index([(owner, [listed]), (_owner("other"), [listed])], platform_id)
    row = inventory.library_row(path, PREFIX[platform_id], index, platform_id)
    assert row["owner"] == owner
    assert row["path"].startswith("$ENV/") and "\\" not in row["path"]


@pytest.mark.parametrize(
    ("platform_id", "path"),
    [
        (LINUX, "/usr/lib/aarch64-linux-gnu/libc.so.6"),
        (LINUX, "/lib/ld-linux-aarch64.so.1"),
        (MACOS, "/usr/lib/libSystem.B.dylib"),
        (MACOS, "/System/Library/Frameworks/Accelerate.framework/Versions/A/Accelerate"),
        (WINDOWS, r"C:\Windows\System32\ntdll.dll"),
        (WINDOWS, r"C:\WINDOWS\SYSTEM32\kernel32.dll"),
        (WINDOWS, r"C:\ProgramData\Microsoft\Windows Defender\Platform\4.18\MpOAV.dll"),
    ],
)
def test_the_operating_systems_libraries_need_no_package(platform_id: str, path: str) -> None:
    row = inventory.library_row(path, PREFIX[platform_id], {}, platform_id)
    assert row["owner"] == {"manager": inventory.OPERATING_SYSTEM}
    assert _failures(platform_id, _package("python"), row["path"], row["owner"]) == []


@pytest.mark.parametrize(
    ("platform_id", "path"),
    [
        (LINUX, "/home/a b/env/lib/libextra.so.1"),
        (LINUX, "/usr/local/lib/libopenblas.so.0"),
        (LINUX, "/home/a b/env2/lib/libipopt.so.3"),
        (MACOS, "/opt/homebrew/lib/libomp.dylib"),
        (MACOS, "/usr/local/lib/libomp.dylib"),
        (WINDOWS, r"C:\Program Files\Tool\hook.dll"),
        (WINDOWS, r"D:\Windows.old\hook.dll"),
        (WINDOWS, r"C:\ProgramData\Tool\hook.dll"),
    ],
)
def test_a_library_no_package_owns_fails(platform_id: str, path: str) -> None:
    row = inventory.library_row(path, PREFIX[platform_id], {}, platform_id)
    assert row["owner"] is None
    failures = _failures(platform_id, _package("python"), row["path"], row["owner"])
    assert failures == [f"{row['path']}: no package owns this loaded library"]


def test_a_library_outside_the_environment_is_recorded_without_its_folder() -> None:
    row = inventory.library_row(r"C:\Users\name\x.dll", PREFIX[WINDOWS], {}, WINDOWS)
    assert row["path"] == "(outside)/x.dll"


# -- its licence ---------------------------------------------------------------------------------

NAMES = [
    (LINUX, "$ENV/lib/libx.so.1"),
    (MACOS, "$ENV/lib/libx.1.dylib"),
    (WINDOWS, "$ENV/Library/bin/x.dll"),
]


@pytest.mark.parametrize(("platform_id", "path"), NAMES)
@pytest.mark.parametrize(
    ("declared", "notices", "licence_class"),
    [
        ("GPL-3.0-only", [GPL], "gpl-family"),
        ("MIT", [GPL], "unresolved"),
        ("MIT", [], "unresolved"),
        (None, [], "unresolved"),
        ("SSPL-1.0", [MIT], "unresolved"),
        ("LicenseRef-Proprietary", [MIT], "unresolved"),
        ("MIT", [MIT | {"restrictive_clauses": ["evaluation only"]}], "restrictive"),
    ],
)
def test_the_gpl_or_an_unresolved_licence_fails(
    platform_id: str, path: str, declared: str | None, notices: list[Any], licence_class: str
) -> None:
    failures = _failures(platform_id, _package("x", declared, *notices), path)
    assert failures == [f"{path}: licence of a loaded library: {licence_class}"]


@pytest.mark.parametrize(("platform_id", "path"), NAMES)
@pytest.mark.parametrize(
    ("declared", "notices"),
    [
        ("GPL-3.0-only WITH GCC-exception-3.1", [GPL, GCC]),
        ("Apache-2.0 WITH LLVM-exception", [MIT]),
        ("MIT", [MIT]),
    ],
)
def test_an_accepted_licence_passes(
    platform_id: str, path: str, declared: str, notices: list[Any]
) -> None:
    assert _failures(platform_id, _package("x", declared, *notices), path) == []


def test_a_gpl_package_that_is_not_loaded_passes() -> None:
    record = _judged(LINUX, _package("x", "MIT", MIT), "$ENV/lib/libx.so")
    record["conda_packages"].append(_package("readline", "GPL-3.0-only", GPL))
    assert inventory.judged(record)["failures"] == []


def test_ipopts_stale_declaration_passes_only_with_the_notice_that_corrects_it() -> None:
    path = "$ENV/lib/libipopt.dylib"
    epl2 = MIT | {"identifiers": ["EPL-2.0"]}
    assert _failures(MACOS, _package("ipopt", "EPL-1.0", epl2), path) == []
    assert _failures(MACOS, _package("ipopt", "EPL-1.0", MIT), path) != []
    assert _failures(MACOS, _package("other", "EPL-1.0", epl2), path) != []


@pytest.mark.parametrize("package", sorted(inventory.ACCEPTED_ON_WINDOWS))
def test_microsofts_runtime_is_accepted_on_windows_only(package: str) -> None:
    declared = inventory.ACCEPTED_ON_WINDOWS[package]
    path = "$ENV/vcruntime140.dll"
    assert _failures(WINDOWS, _package(package, declared), path) == []
    assert _failures(WINDOWS, _package("x", declared, MIT), path) != []
    assert _failures(WINDOWS, _package(package, "LicenseRef-Other", MIT), path) != []
    assert _failures(MACOS, _package(package, declared, MIT), path) != []


@pytest.mark.parametrize(
    ("package", "path", "folder"),
    [
        ("libsqlite", "$ENV/lib/libsqlite3.so.3.53.4", "libsqlite3"),
        ("libsqlite", "$ENV/lib/libsqlite3.3.55.0.dylib", "libsqlite3"),
        ("libsqlite", "$ENV/Library/bin/sqlite3.dll", "libsqlite3"),
        ("libuuid", "$ENV/lib/libuuid.so.1.3.0", "libuuid"),
        ("mumps-seq", "$ENV/lib/libpord_seq.dylib", "libpord"),
        ("mumps-seq", "$ENV/Library/bin/pord_seq.dll", "libpord"),
        ("mumps-seq", "$ENV/lib/libdmumps_seq.so", None),
        ("python", "$ENV/DLLs/_sqlite3.pyd", None),
        ("other", "$ENV/lib/libsqlite3.so", None),
    ],
)
def test_three_libraries_and_no_others_take_a_substituted_notice(
    package: str, path: str, folder: str | None
) -> None:
    own = inventory._own_licence({"path": path, "owner": _owner(package)}, {}, "")
    folders = {Path(notice["path"]).parent.name for notice in own.get("notices", [])}
    assert folders == ({folder} if folder else set())


# -- a pip distribution's library ----------------------------------------------------------------


def _vendored(
    name: str, relative: str, stanzas: list[Any], declared: str, platform_id: str = LINUX
) -> str:
    path, site = f"$ENV/{SITE[platform_id]}/{relative}", SITE[platform_id]
    owner = {"manager": "pypi", "name": name, "version": "1"}
    library = {"path": path, "owner": owner}
    own = inventory._own_licence(library, {name: (stanzas, [], declared)}, site)
    record = _judged(platform_id, _package("python"), path, owner, **own)
    return str(record["loaded_libraries"][0]["licence_class"])


NUMPY = "Copyright (c) 2005-2024, NumPy Developers.; OSI Approved :: BSD License"
SCIPY = (
    "Copyright (c) 2001-2002 Enthought, Inc. 2003-2024, SciPy Developers.; "
    "OSI Approved :: BSD License"
)


def _stanza(files: str, licence: str) -> dict[str, str]:
    return {"files": files, "license": licence, "notice": "LICENSE.txt"}


@pytest.mark.parametrize(
    ("platform_id", "name", "declared", "library", "files", "licence", "expected"),
    [
        (LINUX, "numpy", NUMPY, "numpy.libs/libgfortran-0399.so.5.0.0",
         "numpy.libs/libgfortran*.so", "GPL-3.0-with-GCC-exception",
         "gpl-with-gcc-runtime-exception"),
        (MACOS, "scipy", SCIPY, "scipy/.dylibs/libgcc_s.1.1.dylib",
         "scipy/.dylibs/libgfortran*, scipy/.dylibs/libgcc*", "GPL-3.0-with-GCC-exception",
         "gpl-with-gcc-runtime-exception"),
        (MACOS, "scipy", SCIPY, "scipy/.dylibs/libquadmath.0.dylib",
         "scipy/.dylibs/libquadmath*.so", "LGPL-2.1-or-later", "lgpl"),
        (WINDOWS, "numpy", NUMPY, "numpy.libs/libscipy_openblas64_-43e1.dll",
         "numpy.libs\\libscipy_openblas*.dll", "BSD-3-Clause", "identified"),
    ],
)  # fmt: skip
def test_a_vendored_library_is_judged_by_the_wheels_own_words(
    platform_id: str, name: str, declared: str, library: str, files: str, licence: str,
    expected: str,
) -> None:  # fmt: skip
    stanza = _stanza(files, licence)
    assert _vendored(name, library, [stanza], declared, platform_id) == expected
    assert _vendored(name, library, [], declared, platform_id) == "unresolved"
    gpl = _stanza(files, "GPL-3.0")
    assert _vendored(name, library, [gpl], declared, platform_id) == "gpl-family"


def test_a_distribution_or_a_term_that_is_new_is_unresolved() -> None:
    gcc = _stanza("new.libs/libgfortran*", "GPL-3.0-with-GCC-exception")
    assert _vendored("numpy", "numpy/_core/x.so", [], NUMPY) == "identified"
    assert _vendored("numpy", "numpy/_core/x.so", [], "SSPL-1.0") == "unresolved"
    assert _vendored("new", "new/x.so", [], "MIT") == "unresolved"
    assert _vendored("new", "new.libs/libgfortran.so.5", [gcc], "MIT") == "gpl-family"


def test_microsofts_runtime_in_a_wheel_is_accepted_on_windows_only() -> None:
    runtime = "numpy.libs/msvcp140-263139962577.dll"
    assert _vendored("numpy", runtime, [], NUMPY, WINDOWS) == "microsoft"
    assert _vendored("numpy", runtime, [], NUMPY, LINUX) == "unresolved"
    assert _vendored("numpy", "numpy.libs/other-1.dll", [], NUMPY, WINDOWS) == "unresolved"


# -- the compiler libraries in casadi's wheels (R-1380) -------------------------------------------

CASADI = {"manager": "pypi", "name": "casadi", "version": "3.8.0"}
COMPILER_LIBRARIES = [
    (WINDOWS, "casadi/libgcc_s_seh-1.dll", "gpl-with-gcc-runtime-exception"),
    (WINDOWS, "casadi/libstdc++-6.dll", "gpl-with-gcc-runtime-exception"),
    (WINDOWS, "casadi/libwinpthread-1.dll", "identified"),
    (MACOS, "casadi/libc++.1.0.dylib", "identified"),
]


def _in_a_wheel(platform_id: str, relative: str, owner: Any) -> Any:
    """The row of a library whose wheel says nothing of it, as `inventory` makes it."""
    library = {"path": f"$ENV/{SITE[platform_id]}/{relative}", "owner": owner}
    notice = {"notice": "x", "keys": ["casadi"], "licence": "LGPL-3.0", "restrictive": False}
    sources: dict[str, Any] = {owner["name"]: ([], [notice], None)}
    return library | inventory._own_licence(library, sources, SITE[platform_id])


def _class_of(platform_id: str, row: Any) -> Any:
    own = {name: row[name] for name in ("licence", "notices") if name in row}
    record = _judged(platform_id, _package("python"), row["path"], row["owner"], **own)
    return record["loaded_libraries"][0]["licence_class"]


@pytest.mark.parametrize(("platform_id", "relative", "expected"), COMPILER_LIBRARIES)
def test_casadis_compiler_libraries_are_judged_by_the_committed_texts(
    platform_id: str, relative: str, expected: str
) -> None:
    row = _in_a_wheel(platform_id, relative, CASADI)
    assert row["licence"]["source"] == "none"
    assert _class_of(platform_id, row) == expected


@pytest.mark.parametrize(
    "fault",
    [
        {"owner": CASADI | {"version": "3.8.1"}},
        {"owner": CASADI | {"name": "numpy"}},
        {"owner": _owner("casadi", "3.8.0")},
        {"file": "libgomp-1.dll"},
        {"file": "libgfortran.5.dylib"},
        {"file": "sub/{name}"},
    ],
    ids=["version", "distribution", "manager", "another dll", "another dylib", "folder"],
)
@pytest.mark.parametrize(("platform_id", "relative", "_expected"), COMPILER_LIBRARIES)
def test_the_committed_texts_hold_for_no_other_library(
    platform_id: str, relative: str, _expected: str, fault: Any
) -> None:
    """Neither when the row is made, nor when a record that already holds the texts is judged."""
    good = _in_a_wheel(platform_id, relative, CASADI)
    name = fault.get("file", "{name}").format(name=Path(relative).name)
    owner = fault.get("owner", CASADI)
    if owner["manager"] == "pypi":
        made = _in_a_wheel(platform_id, f"casadi/{name}", owner)
        assert "notices" not in made
        assert _class_of(platform_id, made) == "unresolved"
    path = f"$ENV/{SITE[platform_id]}/casadi/{name}"
    package = _package("casadi", None, version="3.8.0")
    own = {"licence": good["licence"], "notices": good["notices"]}
    record = _judged(platform_id, package, path, owner, **own)
    assert record["failures"] == [f"{path}: licence of a loaded library: unresolved"]


@pytest.mark.parametrize(("platform_id", "relative", "_expected"), COMPILER_LIBRARIES)
def test_a_text_other_than_the_committed_one_is_unresolved(
    platform_id: str, relative: str, _expected: str
) -> None:
    row = _in_a_wheel(platform_id, relative, CASADI)
    first, *others = row["notices"]
    edited = [[], others, [first | {"sha256": "0" * 64}, *others], [MIT]]
    assert {_class_of(platform_id, row | {"notices": notices}) for notices in edited} == {
        "unresolved"
    }


def test_the_committed_texts_are_the_projects_own() -> None:
    """Byte for byte: the SHA-256 of each member of the archive its `SOURCE` names."""
    folder = REPO_ROOT / "benchmarks/m03/notices"
    texts = [
        (
            "casadi-gcc-runtime/COPYING3",
            "8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903",
        ),
        (
            "casadi-gcc-runtime/COPYING.RUNTIME",
            "9d6b43ce4d8de0c878bf16b54d8e7a10d9bd42b75178153e3af6a815bdc90f74",
        ),
        (
            "casadi-libcxx/LICENSE.TXT",
            "539dd7aed86e8a4f12cbdd0e6c50c189c7d74847e4fecc64ce2c6ee3a01da38b",
        ),
        (
            "casadi-libwinpthread/COPYING",
            "63263614cdd29f2f93cba85e992f041b31f9fc7b4033692f31269489a8a1b177",
        ),
        (
            "casadi-libwinpthread/DISCLAIMER",
            "039ed6b4f31bb7fb97e733170b58cc435335352e4745734fcfd113877fdaf340",
        ),
    ]
    found = {
        path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in folder.glob("casadi-*/*")
        if path.name != "SOURCE"
    }
    assert found == dict(texts)


# -- the names that are refused ------------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["mkl", "mkl-service", "mkl_fft", "intel-openmp", "intelpython", "onemkl", "coinhsl"]
)
def test_a_package_of_intel_or_hsl_fails_though_nothing_loads_it(name: str) -> None:
    record = _judged(WINDOWS, _package("x", "MIT", MIT), "$ENV/Library/bin/x.dll")
    for kind in ("conda_packages", "pip_distributions"):
        with_it = record | {kind: [*record[kind], _package(name)]}
        assert inventory.judged(with_it)["failures"] == [f"{name}: a package of this name"]


@pytest.mark.parametrize(
    ("platform_id", "path"),
    [
        (LINUX, "$ENV/lib/libmkl_rt.so.2"),
        (MACOS, "$ENV/lib/libmkl_core.dylib"),
        (WINDOWS, "$ENV/Library/bin/mkl_rt.2.dll"),
    ],
)
def test_a_loaded_mkl_fails_whoever_owns_it(platform_id: str, path: str) -> None:
    assert _failures(platform_id, _package("x", "MIT", MIT), path) == [f"{path}: Intel MKL"]


@pytest.mark.parametrize(
    ("platform_id", "path"),
    [
        (LINUX, "$ENV/lib/libhsl.so"),
        (LINUX, "$ENV/lib/libma57.so.1"),
        (MACOS, "$ENV/lib/libcoinhsl.2.dylib"),
        (WINDOWS, "$ENV/Library/bin/HSL_MA97.dll"),
        (WINDOWS, r"C:\Windows\System32\libhsl.dll"),
    ],
)
def test_an_hsl_name_fails_whoever_owns_it(platform_id: str, path: str) -> None:
    owner = {"manager": inventory.OPERATING_SYSTEM} if "\\" in path else _owner("x")
    failures = _failures(platform_id, _package("x", "MIT", MIT), path, owner)
    assert failures == [f"{path}: an HSL name"]


@pytest.mark.parametrize(
    ("platform_id", "path"),
    [
        (LINUX, "$ENV/lib/libmetis.so"),
        (MACOS, "$ENV/lib/libmetis.dylib"),
        (WINDOWS, "$ENV/Library/bin/metis.dll"),
    ],
)
def test_a_metis_other_than_conda_forges_5_1_0_fails(platform_id: str, path: str) -> None:
    apache = MIT | {"identifiers": ["Apache-2.0"]}
    failure = [f"{path}: a METIS other than conda-forge metis 5.1.0"]

    def failures(name: str, version: str) -> list[str]:
        return _failures(platform_id, _package(name, "Apache-2.0", apache, version=version), path)

    assert failures("metis", "5.1.0") == []
    assert failures("metis", "5.2.1") == failure
    assert failures("casadi", "5.1.0") == failure
    system = {"manager": inventory.OPERATING_SYSTEM}
    assert _failures(platform_id, _package("x"), path, system) == failure


# -- the facts that need no environment ----------------------------------------------------------


def test_the_inventory_needs_no_packaging() -> None:
    """Only Linux x86-64's locks hold `packaging`; the script runs in every environment."""
    code = (
        "import sys, importlib.metadata as m; sys.modules['packaging'] = None\n"
        "import environment_inventory as e\n"
        "print(e.T07.distribution_fields('numpy', m.distribution('numpy'))['name'])"
    )
    folders = [str(REPO_ROOT / "scripts"), str(REPO_ROOT / "src")]
    environ = os.environ | {"PYTHONPATH": os.pathsep.join(folders)}
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False, env=environ
    )
    assert (done.returncode, done.stdout.strip()) == (0, "numpy"), done.stderr[-2000:]


def test_a_package_whose_cache_is_gone_is_refused(tmp_path: Path) -> None:
    package = _package("ipopt") | {"extracted_package_dir": str(tmp_path / "gone")}
    with pytest.raises(inventory.NothingToJudgeError, match="build nlp") as refusal:
        inventory.conda_row(tmp_path, package)
    assert refusal.value.code == "inventory_cache_missing"


def test_an_environment_that_is_not_as_locked_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "record.json"
    assert inventory.main(["--env", str(tmp_path), "--out", str(out)]) == 2
    assert capsys.readouterr().out.startswith("inventory_environment_invalid: ")
    assert not out.exists()


def test_the_solving_child_on_windows_finds_condas_dlls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SYSTEMROOT", r"C:\WINDOWS")
    environ = inventory.child_environment(Path("env"), WINDOWS)
    assert str(Path("env/Library/bin")) in environ["PATH"].split(";")
    assert environ["PATH"].endswith(r";C:\WINDOWS\System32")
    assert (environ["SYSTEMROOT"], environ["OMP_NUM_THREADS"]) == (r"C:\WINDOWS", "1")
    assert "SYSTEMROOT" not in inventory.child_environment(Path("env"), LINUX)


# -- the committed records -----------------------------------------------------------------------

RECORDED = [
    platform_id
    for platform_id in sorted(_platform.PLATFORM_IDS.values())
    if inventory.record_path(platform_id).is_file()
]


def _record(platform_id: str) -> Any:
    return json.loads(inventory.record_path(platform_id).read_text(encoding="utf-8"))


def test_linux_x86_64_has_a_record() -> None:
    assert "linux-x86_64" in RECORDED


@pytest.mark.parametrize("platform_id", RECORDED)
def test_a_committed_record_passes_its_own_rules(platform_id: str) -> None:
    assert inventory.main(["--check", "--recorded", platform_id]) == 0


def test_the_linux_record_has_the_old_audits_libraries_and_owners() -> None:
    audit = json.loads(
        (REPO_ROOT / "benchmarks/m03/ipopt-inventory-x86_64.json").read_text("utf-8")
    )

    def owner(row: Any) -> str:
        package = row["owner"]
        if package["manager"] == inventory.OPERATING_SYSTEM:
            return "platform"
        parts = [package[key] for key in ("name", "version", "build") if key in package]
        return f"{package['manager']}: {'-'.join(parts)}".lower()

    old = {
        row["path"]: "platform" if row["origin"].startswith("platform:") else row["origin"].lower()
        for row in audit["objects"]
    }
    assert {row["path"]: owner(row) for row in _record("linux-x86_64")["loaded_libraries"]} == old


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda r: r["locks"].update(dict.fromkeys(r["locks"], "0")), "other locks"),
        (lambda r: r["conda_packages"][0].update(sha256="0"), "not the lock's"),
        (lambda r: r.update(platform=MACOS), "another platform"),
        (lambda r: r["loaded_libraries"][0].update(owner=None), "no package owns"),
        (lambda r: r["loaded_libraries"][0].update(licence_class="mit"), "not what the rules give"),
        (lambda r: r.update(failures=["x"]), "not what the rules give"),
    ],
)
def test_an_edited_record_fails(change: Any, problem: str) -> None:
    record = _record("linux-x86_64")
    change(record)
    problems = inventory.recorded_problems(record, "linux-x86_64")
    assert any(problem in line for line in problems)


@pytest.mark.parametrize("platform_id", [LINUX, MACOS, WINDOWS])
def test_a_platform_without_a_record_is_a_refusal_that_says_how_to_make_one(
    platform_id: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(inventory, "RECORDS", tmp_path)
    monkeypatch.setattr(_platform, "platform_id", lambda: platform_id)
    for arguments in (["--check", "--recorded", platform_id], ["--check", "--env", str(tmp_path)]):
        assert inventory.main(arguments) == 2
        text = capsys.readouterr().out
        assert text.startswith(f"inventory_record_missing: {platform_id} ")
        assert "python -m openflowsheet.environments build nlp" in text
        assert "scripts/environment_inventory.py --env PREFIX" in text


@pytest.mark.parametrize(
    ("platform_id", "compared"), [("linux-x86_64", True), (MACOS, False), (WINDOWS, False)]
)
def test_the_systems_own_libraries_are_compared_on_linux_only(
    platform_id: str, compared: bool
) -> None:
    system = {"manager": inventory.OPERATING_SYSTEM}
    old = _judged(platform_id, _package("x", "MIT", MIT), "/usr/lib/one", system)
    new = copy.deepcopy(old)
    new["loaded_libraries"][0]["path"] = "/usr/lib/two"
    assert bool(inventory.differences(new, old)) is compared
    new = copy.deepcopy(old)
    new["loaded_libraries"].append({"path": "$ENV/x", "owner": _owner("x"), "licence_class": "x"})
    assert inventory.differences(new, old) == ["loaded_libraries differs"]


@pytest.mark.parametrize("missing", ["pyomo", "yaml"])
def test_the_walk_skips_the_trust_region_study_without_pyomo_and_nothing_else(missing: str) -> None:
    """Pyomo is locked on Linux x86-64 only (X07B-4-13). Without it the audits' child skips the
    modules of the trust-region study; without any other package it still fails."""
    walk = inventory.M03.SOLVE_NLP_1.split("def nlp():")[0]
    code = (
        "import sys; from unittest.mock import MagicMock\n"
        "sys.modules['cyipopt'] = MagicMock()  # the default environment has none\n"
        "class Absent:\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        f"        if name == {missing!r}:\n"
        "            raise ModuleNotFoundError(f'No module named {name!r}', name=name)\n"
        f"sys.meta_path.insert(0, Absent())\n{walk}\n"
        "project(); print(json.dumps([m for m in skipped if not m.startswith(SERVER)]))"
    )
    arguments = [str(REPO_ROOT / "src"), "project-first", "unused"]
    done = subprocess.run(
        [sys.executable, "-c", code, *arguments], capture_output=True, text=True, check=False
    )
    if missing != "pyomo":
        assert done.returncode != 0
        assert "ModuleNotFoundError" in done.stderr
        return
    assert done.returncode == 0, done.stderr[-2000:]
    skipped = json.loads(done.stdout.splitlines()[-1])
    assert "openflowsheet.studies.trust_region.projection" in skipped
    assert all(name.startswith("openflowsheet.studies.trust_region.") for name in skipped)
