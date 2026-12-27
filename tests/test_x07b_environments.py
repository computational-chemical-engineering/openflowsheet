"""X07b section 4.2 and 4.3: the packaged locks, and `openflowsheet.environments build | verify |
lock` without a network. The installers are replaced by functions that lay down what the real ones
record (`conda-meta/*.json`, `*.dist-info`); the real builds are gate G3 (`docs/X07b_DECISIONS.md`).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT

from openflowsheet import _platform, environments
from openflowsheet.environments import (
    LOCKS,
    RECORD_PATH,
    REQUIREMENTS,
    EnvironmentRefusedError,
    build,
    layout,
    lock_hashes,
    lock_names,
    micromamba,
    packaged_text,
    read_record,
    record_problems,
    solve,
)
from openflowsheet.environments.__main__ import main
from openflowsheet.environments.lockfiles import parse_conda, parse_pip

LINUX = "linux-x86_64"
SHA = "0" * 64
URL = "https://conda.anaconda.org/conda-forge/linux-64/ipopt-3.14.20-h1_0.conda"
CONDA = {name: lock for name, (lock, *_) in LOCKS["nlp"].items()}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# -- the locks ----------------------------------------------------------------------------------


def test_every_environment_has_a_lock_on_the_four_platforms() -> None:
    for platforms in LOCKS.values():
        assert set(platforms) == set(_platform.PLATFORM_IDS.values())
    assert set(json.loads(packaged_text("micromamba.json"))) == set(solve.SUBDIRS)


@pytest.mark.parametrize("platform_id", sorted(CONDA))
def test_a_conda_lock_is_sorted_pinned_and_for_its_platform(platform_id: str) -> None:
    packages = parse_conda(packaged_text(CONDA[platform_id]), CONDA[platform_id])
    assert list(packages) == sorted(packages)
    assert {p.subdir for p in packages.values()} <= {solve.SUBDIRS[platform_id], "noarch"}
    versions = {name: packages[name].version for name in ("python", "ipopt", "cyipopt")}
    assert versions == {"python": "3.13.5", "ipopt": "3.14.20", "cyipopt": "1.7.0"}
    assert "openblas" in packages["libblas"].build
    assert "numpy" not in packages


def test_the_windows_lock_takes_the_flang_mumps_and_no_mkl() -> None:
    packages = parse_conda(packaged_text(CONDA["windows-x86_64"]), "windows")
    assert packages["mumps-seq"].build.startswith("flang_")
    assert [name for name in packages if solve._forbidden(name)] == []


def test_the_linux_x86_64_lock_is_the_audited_package_set() -> None:
    """Not solved again: the 41 packages of the [A10] inventory, by the hashes it recorded."""
    inventory = REPO_ROOT / "benchmarks" / "m03" / "ipopt-inventory-x86_64.json"
    audited = json.loads(inventory.read_text(encoding="utf-8"))["conda_packages"]
    packages = parse_conda(packaged_text(CONDA[LINUX]), CONDA[LINUX]).values()
    assert len(packages) == 41
    assert {(p.name, p.version, p.build, p.sha256) for p in packages} == {
        (row["name"], row["version"], row["build"], row["sha256"]) for row in audited
    }


def test_the_nlp_pip_lock_is_the_default_closure_at_its_versions() -> None:
    default = parse_pip(packaged_text(REQUIREMENTS), REQUIREMENTS, hashed=False)
    pins = parse_pip(packaged_text("nlp.pip.lock"), "nlp.pip.lock")
    assert {name: pin.version for name, pin in pins.items()} == {
        name: default[name].version for name in pins
    }
    compiled = {name for name, pin in pins.items() if len(pin.hashes) == 4}
    assert compiled == {"casadi", "numpy", "pyyaml", "rpds-py", "scipy"}
    assert {len(pin.hashes) for name, pin in pins.items() if name not in compiled} == {1}


@pytest.mark.parametrize(
    ("text", "why"),
    [
        (f"{URL}#sha256:{SHA}", "@EXPLICIT"),
        (f"@EXPLICIT\n{URL}", "not a conda-forge URL"),
        (f"@EXPLICIT\n{URL}#{'0' * 32}", "not a conda-forge URL"),
        (f"@EXPLICIT\n{URL.replace('conda-forge', 'defaults')}#sha256:{SHA}", "not a conda-forge"),
        (f"@EXPLICIT\n{URL}#sha256:{SHA}\n{URL}#sha256:{SHA}", "ipopt is named twice"),
    ],
    ids=["no-header", "no-hash", "md5", "other-channel", "twice"],
)
def test_a_conda_lock_that_is_not_pinned_is_refused(text: str, why: str) -> None:
    with pytest.raises(EnvironmentRefusedError, match=f"environment_lock_invalid: .*{why}"):
        parse_conda(text, "a.conda.txt")


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("attrs==26.1.0", "attrs has no hash"),
        (f"attrs>=26 --hash=sha256:{SHA}", "not a pinned distribution"),
        ("attrs==26.1.0 --hash=md5:0", "not a pinned distribution"),
        (f"a-b==1 --hash=sha256:{SHA}\nA_b==1 --hash=sha256:{SHA}", "a-b is named twice"),
    ],
    ids=["no-hash", "range", "md5", "twice"],
)
def test_a_pip_lock_that_is_not_pinned_is_refused(text: str, why: str) -> None:
    with pytest.raises(EnvironmentRefusedError, match=f"environment_lock_invalid: .*{why}"):
        parse_pip(text, "a.pip.lock")


# -- the platform -------------------------------------------------------------------------------


def test_the_trust_region_lock_is_linux_x86_64s_only() -> None:
    using = {p for p, names in LOCKS["nlp"].items() if "trust-region.pip.lock" in names}
    assert using == {LINUX}


@pytest.mark.parametrize("environment", sorted(LOCKS))
@pytest.mark.parametrize("platform_id", [None, "linux-riscv64"])
def test_a_platform_without_a_lock_is_refused(environment: str, platform_id: str | None) -> None:
    with pytest.raises(EnvironmentRefusedError) as refused:
        lock_names(environment, platform_id)
    assert str(refused.value) == f"environment_unsupported_platform: {platform_id}"
    assert refused.value.status == 2


def test_the_interpreter_is_where_conda_and_venv_put_it(tmp_path: Path) -> None:
    found = {
        (environment, platform_id): layout.interpreter(tmp_path, environment, platform_id)
        .relative_to(tmp_path)
        .as_posix()
        for environment in LOCKS
        for platform_id in ("windows-x86_64", "macos-arm64")
    }
    assert found == {
        ("nlp", "windows-x86_64"): "python.exe",
        ("lca", "windows-x86_64"): "Scripts/python.exe",
        ("nlp", "macos-arm64"): "bin/python",
        ("lca", "macos-arm64"): "bin/python",
    }


# -- build and verify, with the installers replaced ---------------------------------------------


class Installers:
    """What micromamba, `venv` and pip leave behind, laid down from the locks they are given."""

    def __init__(self) -> None:
        self.fail_on: str | None = None
        self.change_cache: Callable[[Path], object] = lambda package: None
        self.commands: list[list[str]] = []

    def __call__(self, argv: Sequence[str | Path], extra: Mapping[str, str] | None = None) -> None:
        words = [str(word) for word in argv]
        self.commands.append(words)
        if "create" in words:
            assert extra is not None
            packages = Path(extra["MAMBA_ROOT_PREFIX"], "pkgs")
            self._conda(Path(words[words.index("-p") + 1]), Path(words[-1]), packages)
        elif "venv" in words:
            self._distribution(Path(words[-1]), "pip", "26.0", "pip")
        elif words[-2] == "-r":
            lock = Path(words[-1])
            text = lock.read_text(encoding="utf-8")
            for pin in parse_pip(text, lock.name, hashed=lock.name != REQUIREMENTS).values():
                self._distribution(self._prefix(words), pin.name, pin.version, "pip")
        else:
            self._distribution(self._prefix(words), "openflowsheet", "0.8.0", "pip")
        if self.fail_on is not None and self.fail_on in " ".join(words):
            raise EnvironmentRefusedError("environment_build_failed", "exit 1", status=1)

    @staticmethod
    def _prefix(words: Sequence[str]) -> Path:
        return Path(words[0]).parent.parent

    def _conda(self, prefix: Path, lock: Path, packages: Path) -> None:
        """Each package with a library, a link to it and a file that conda rewrites, unpacked in
        the cache (unless it is there already) and from there in the prefix."""
        (prefix / "conda-meta").mkdir(parents=True)
        for package in parse_conda(lock.read_text(encoding="utf-8"), lock.name).values():
            name, unpacked = package.name, packages / package.name
            library, link, text = f"lib/{name}.so.1", f"lib/{name}.so", f"lib/{name}.pc"
            cached = {library: f"{name} library".encode(), text: b"prefix=PLACEHOLDER"}
            listed = [
                {"_path": path, "path_type": "hardlink", "sha256": _sha(data)}
                for path, data in cached.items()
            ]
            listed.append({"_path": link, "path_type": "softlink", "sha256": listed[0]["sha256"]})
            if not unpacked.exists():
                (unpacked / "info").mkdir(parents=True)
                (unpacked / "lib").mkdir()
                for path, data in cached.items():
                    (unpacked / path).write_bytes(data)
                paths = unpacked / "info" / "paths.json"
                paths.write_text(json.dumps({"paths": listed}), encoding="utf-8")
            if name == "ipopt":
                self.change_cache(unpacked)
            (prefix / "lib").mkdir(exist_ok=True)
            os.symlink(f"{name}.so.1", prefix / link)
            shutil.copy(unpacked / library, prefix / library)
            rewritten = (unpacked / text).read_bytes().replace(b"PLACEHOLDER", b"/the/prefix")
            (prefix / text).write_bytes(rewritten)
            installed = {library: listed[0]["sha256"], text: _sha(rewritten), link: _sha(b"")}
            entries = [entry | {"sha256_in_prefix": installed[entry["_path"]]} for entry in listed]
            entries.append({"_path": f"lib/{name}.pyc", "path_type": "pyc_file"})
            meta = {
                "name": name,
                "sha256": package.sha256,
                "extracted_package_dir": str(unpacked),
                "paths_data": {"paths": entries},
            }
            path = prefix / "conda-meta" / f"{name}.json"
            path.write_text(json.dumps(meta), encoding="utf-8")
        self._distribution(prefix, "cyipopt", "1.7.0", "conda")

    @staticmethod
    def _distribution(prefix: Path, name: str, version: str, installer: str) -> None:
        info = prefix / "lib/python3.13/site-packages" / f"{name}-{version}.dist-info"
        info.mkdir(parents=True)
        (info / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n", encoding="utf-8"
        )
        (info / "INSTALLER").write_text(f"{installer}\n", encoding="utf-8")


@pytest.fixture
def installers(monkeypatch: pytest.MonkeyPatch) -> Installers:
    replaced = Installers()
    monkeypatch.setattr(_platform, "platform_id", lambda: LINUX)
    monkeypatch.setattr(build, "run", replaced)
    monkeypatch.setattr(micromamba, "fetch", lambda platform_id, cache: cache / "micromamba")
    return replaced


def _build(environment: str, prefix: Path, project: str = "none") -> int:
    return main(["build", environment, "--prefix", str(prefix), "--project", project])


@pytest.mark.parametrize("environment", sorted(LOCKS))
def test_two_builds_carry_one_record_and_verify(
    installers: Installers, tmp_path: Path, environment: str
) -> None:
    prefixes = [tmp_path / name for name in "ab"]
    for prefix in prefixes:
        assert _build(environment, prefix) == 0
        assert main(["verify", str(prefix)]) == 0
    first, second = ((prefix / RECORD_PATH).read_bytes() for prefix in prefixes)
    assert first == second
    assert json.loads(first) == {
        "format": "openflowsheet-environment-v1",
        "environment": environment,
        "platform": LINUX,
        "locks": lock_hashes(environment, LINUX),
        "project": "none",
    }


def test_the_locks_are_installed_in_their_order_with_their_hashes(
    installers: Installers, tmp_path: Path
) -> None:
    for environment in sorted(LOCKS):
        assert _build(environment, tmp_path / environment) == 0
    pip = [words for words in installers.commands if "pip" in words]
    assert [Path(words[-1]).name for words in pip] == [
        REQUIREMENTS,
        "lca.pip.lock",
        "nlp.pip.lock",
        "trust-region.pip.lock",
    ]
    for words in pip:
        assert {"--no-deps", "--only-binary=:all:"} <= set(words)
        assert ("--require-hashes" in words) == (Path(words[-1]).name != REQUIREMENTS)


@pytest.mark.parametrize("fail_on", ["create", "nlp.pip.lock", "trust-region.pip.lock"])
def test_a_failed_build_leaves_no_prefix(
    installers: Installers, tmp_path: Path, fail_on: str
) -> None:
    installers.fail_on = fail_on
    assert _build("nlp", tmp_path / "env") == 1
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("file", "change", "problem"),
    [
        ("lib/ipopt.so.1", lambda path: path.write_bytes(b"other library"), "is not the package's"),
        (
            "lib/ipopt.pc",
            lambda path: path.write_bytes(b"PREFIX=PLACEHOLDER"),
            "is not the package",
        ),
        ("lib/ipopt.pc", lambda path: path.write_bytes(b""), "is not the package's file"),
    ],
    ids=["library", "file-conda-rewrites", "cut"],
)
def test_a_changed_cache_is_named_and_builds_nothing(
    installers: Installers,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    file: str,
    change: Callable[[Path], object],
    problem: str,
) -> None:
    """Review S2 and N2: micromamba installs it without a word."""
    cache = tmp_path / "cache"
    argv = ["build", "nlp", "--cache", str(cache), "--project", "none", "--prefix"]
    assert main([*argv, str(tmp_path / "first")]) == 0
    installers.change_cache = lambda package: change(package / file)
    capsys.readouterr()
    assert main([*argv, str(tmp_path / "second")]) == 1
    message = capsys.readouterr().err
    assert message.startswith(f"environment_cache_changed: ipopt: {file} {problem}")
    assert f"The package cache {cache} is at fault: delete it and build again" in message
    assert not (tmp_path / "second").exists()
    assert not any("pip" in words for words in installers.commands[-1:])


def test_a_build_ends_with_verify(
    installers: Installers, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A file that pip, say, wrote over a conda package's."""
    original = installers._distribution

    def over(prefix: Path, name: str, version: str, installer: str) -> None:
        original(prefix, name, version, installer)
        if installer == "pip":
            _other_library(prefix)

    installers._distribution = over  # type: ignore[method-assign]
    assert _build("nlp", tmp_path / "env") == 1
    assert capsys.readouterr().err.startswith("environment_not_as_locked: ipopt: lib/ipopt.so.1")
    assert list(tmp_path.iterdir()) == []


def test_the_callers_pip_and_python_variables_do_not_reach_an_installer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Review N4."""
    for name in ("PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PYTHONPATH"):
        monkeypatch.setenv(name, "elsewhere")
    program = (
        "import os, sys; "
        "sys.exit(any(n.startswith('PIP_') or n == 'PYTHONPATH' for n in os.environ))"
    )
    build.run([sys.executable, "-c", program])


def test_an_interrupted_build_leaves_no_prefix(
    installers: Installers, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupted(record: Mapping[str, Any]) -> bytes:
        raise KeyboardInterrupt

    monkeypatch.setattr(build, "record_bytes", interrupted)
    with pytest.raises(KeyboardInterrupt):
        _build("nlp", tmp_path / "env")
    assert list(tmp_path.iterdir()) == []


def test_an_existing_prefix_is_refused_and_kept(
    installers: Installers, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "kept").write_text("mine", encoding="utf-8")
    assert _build("nlp", tmp_path) == 2
    assert capsys.readouterr().err.startswith("environment_prefix_exists: ")
    assert [path.name for path in tmp_path.iterdir()] == ["kept"]
    assert installers.commands == []


def test_an_unsupported_platform_builds_nothing(
    installers: Installers,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(_platform, "platform_id", lambda: None)
    assert _build("nlp", tmp_path / "env") == 2
    assert capsys.readouterr().err == "environment_unsupported_platform: None\n"
    assert installers.commands == []


def test_the_project_is_pypis_a_wheel_or_none(
    installers: Installers, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(build.openflowsheet, "__version__", "0.8.0.dev0")
    for project in ("pypi", "absent.whl", str(tmp_path)):
        with pytest.raises(EnvironmentRefusedError, match="environment_project_invalid"):
            build.project_requirement(project)
    assert installers.commands == []
    monkeypatch.setattr(build.openflowsheet, "__version__", "0.8.0")
    assert build.project_requirement("pypi") == ("pypi", "openflowsheet==0.8.0")
    wheel = tmp_path / "openflowsheet-0.8.0-py3-none-any.whl"
    wheel.touch()
    assert _build("nlp", tmp_path / "env", str(wheel)) == 0
    assert installers.commands[-1][-1] == str(wheel)
    record = read_record(tmp_path / "env")
    assert record is not None and record["project"] == "wheel"
    assert main(["verify", str(tmp_path / "env")]) == 0


# -- what `verify` refuses ----------------------------------------------------------------------


def _remove_conda(prefix: Path) -> None:
    (prefix / "conda-meta" / "ipopt.json").unlink()


def _other_conda(prefix: Path) -> None:
    path = prefix / "conda-meta" / "ipopt.json"
    meta = json.loads(path.read_text(encoding="utf-8")) | {"sha256": SHA}
    path.write_text(json.dumps(meta), encoding="utf-8")


def _other_library(prefix: Path) -> None:
    (prefix / "lib" / "ipopt.so.1").write_bytes(b"other library")  # of the same size


def _other_rewritten_file(prefix: Path) -> None:
    (prefix / "lib" / "ipopt.pc").write_bytes(b"prefix=/elsewhere")


def _no_library(prefix: Path) -> None:
    (prefix / "lib" / "ipopt.so.1").unlink()


def _other_link(prefix: Path) -> None:
    (prefix / "lib" / "ipopt.so").unlink()
    (prefix / "lib" / "ipopt.so").symlink_to(prefix.parent / "ipopt.so.1")


def _library_for_link(prefix: Path) -> None:
    (prefix / "lib" / "ipopt.so").unlink()
    (prefix / "lib" / "ipopt.so").write_bytes(b"other library")


def _remove_pip(prefix: Path) -> None:
    shutil.rmtree(next(prefix.glob("lib/*/site-packages/scipy-*")))


def _extra_pip(prefix: Path) -> None:
    Installers._distribution(prefix, "mkl", "2026.0", "pip")


def _project(prefix: Path) -> None:
    Installers._distribution(prefix, "openflowsheet", "0.8.0", "pip")


def _no_record(prefix: Path) -> None:
    (prefix / RECORD_PATH).unlink()


def _other_platform(prefix: Path) -> None:
    record = json.loads((prefix / RECORD_PATH).read_text(encoding="utf-8"))
    record["platform"] = "macos-arm64"
    (prefix / RECORD_PATH).write_text(json.dumps(record), encoding="utf-8")


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (_remove_conda, "conda package not in the environment: ipopt sha256:"),
        (_other_conda, f"conda package not in the locks: ipopt sha256:{SHA}"),
        (_other_library, "ipopt: lib/ipopt.so.1 is not the package's file (SHA-256)"),
        (_other_rewritten_file, "ipopt: lib/ipopt.pc is not the package's file (SHA-256)"),
        (_no_library, "ipopt: lib/ipopt.so.1 is missing"),
        (_other_link, "ipopt: lib/ipopt.so is not the package's link"),
        (_library_for_link, "ipopt: lib/ipopt.so is not the package's link"),
        (_remove_pip, "distribution not in the environment: scipy==1.15.3"),
        (_extra_pip, "distribution not in the locks: mkl==2026.0"),
        (_project, "openflowsheet is installed, and the record says 'none'"),
        (_no_record, "no environment record (share/openflowsheet/environment.json)"),
        (_other_platform, "the record is of the platform macos-arm64, not linux-x86_64"),
    ],
)
def test_verify_names_what_is_not_as_locked(
    installers: Installers,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    change: Any,
    problem: str,
) -> None:
    prefix = tmp_path / "env"
    assert _build("nlp", prefix) == 0
    change(prefix)
    capsys.readouterr()
    assert main(["verify", str(prefix)]) == 1
    assert f"environment_not_as_locked: {problem}" in capsys.readouterr().err


def test_one_flipped_byte_of_a_lock_fails_verify(
    installers: Installers, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prefix = tmp_path / "env"
    assert _build("nlp", prefix) == 0
    original = environments.packaged_bytes

    def flipped(name: str) -> bytes:
        data = original(name)
        return bytes([data[0] ^ 1]) + data[1:] if name == "nlp.pip.lock" else data

    monkeypatch.setattr(environments, "packaged_bytes", flipped)
    problems = record_problems(read_record(prefix), LINUX)
    assert problems == ["nlp.pip.lock: the environment was not made from the packaged lock"]
    assert main(["verify", str(prefix)]) == 1


def test_a_record_of_the_other_environment_is_named(installers: Installers, tmp_path: Path) -> None:
    assert _build("lca", tmp_path / "env") == 0
    record = read_record(tmp_path / "env")
    assert record_problems(record, LINUX, "lca") == []
    assert record_problems(record, LINUX, "nlp") == ["the record is of the environment 'lca'"]


# -- the downloads and the solve ----------------------------------------------------------------


def test_a_download_with_another_hash_is_refused_and_not_kept(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.write_bytes(b"not micromamba")
    kept = tmp_path / "kept"
    with pytest.raises(EnvironmentRefusedError, match="environment_download_hash"):
        micromamba.download(source.as_uri(), SHA, kept)
    assert not kept.exists()
    good = hashlib.sha256(b"not micromamba").hexdigest()
    assert micromamba.download(source.as_uri(), good, kept) == b"not micromamba"
    source.unlink()
    assert micromamba.download(source.as_uri(), good, kept) == b"not micromamba"
    with pytest.raises(EnvironmentRefusedError, match="environment_download_failed"):
        micromamba.download(source.as_uri(), SHA, kept)


def _solved(name: str, version: str = "1") -> dict[str, str]:
    url = f"https://conda.anaconda.org/conda-forge/win-64/{name}-{version}-h1_0.conda"
    return {"name": name, "url": url, "sha256": SHA}


def test_a_solve_is_written_sorted_without_numpy() -> None:
    text = solve.lock_text("windows-x86_64", [_solved(n) for n in ("python", "numpy", "ipopt")])
    assert list(parse_conda(text, "lock")) == ["ipopt", "python"]


@pytest.mark.parametrize("name", ["mkl", "mkl-service", "intel-openmp"])
def test_a_solve_with_mkl_is_refused(name: str) -> None:
    with pytest.raises(EnvironmentRefusedError, match="environment_solve_refused"):
        solve.lock_text("windows-x86_64", [_solved("python"), _solved(name)])


def test_the_module_needs_the_standard_library_only() -> None:
    probe = (
        "import sys, openflowsheet.environments.__main__\n"
        "names = {m.split('.')[0] for m in sys.modules} - set(sys.stdlib_module_names)\n"
        "print(sorted(n for n in names if not n.startswith('_')))"
    )
    argv = [sys.executable, "-S", "-c", f"import sys; sys.path.insert(0, 'src')\n{probe}"]
    result = subprocess.run(argv, capture_output=True, text=True, check=True, cwd=REPO_ROOT)
    assert result.stdout.strip() == "['openflowsheet']"
