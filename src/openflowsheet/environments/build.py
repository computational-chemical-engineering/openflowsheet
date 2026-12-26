"""`build`: an environment from its packaged locks, made in its final place and removed again on any
failure (X07b design section 4.3).

The environment is not made beside its place and renamed: pip writes the interpreter's path into the
console scripts of the wheels it installs, and `venv` into its own files, so a renamed prefix would
hold broken scripts. The record is written last: a prefix without one (a build that was killed) is
not an environment, and `verify` says so.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path

import openflowsheet
from openflowsheet import _platform
from openflowsheet._files import atomic_write_bytes
from openflowsheet.environments import (
    RECORD_PATH,
    REQUIREMENTS,
    EnvironmentRefusedError,
    lock_names,
    micromamba,
    new_record,
    packaged_bytes,
    packaged_text,
    record_bytes,
)
from openflowsheet.environments.layout import interpreter
from openflowsheet.environments.lockfiles import parse_conda, parse_pip


def run(argv: Sequence[str | Path], extra: Mapping[str, str] | None = None) -> None:
    """Run one installer command, its output passed on. The caller's `PYTHON*` variables do not
    reach it, and neither does the user site, which conda's Python enables."""
    environ = {name: value for name, value in os.environ.items() if not name.startswith("PYTHON")}
    environ |= {"PYTHONNOUSERSITE": "1", **(extra or {})}
    command = [str(word) for word in argv]
    status = subprocess.run(command, env=environ, check=False).returncode
    if status != 0:
        raise EnvironmentRefusedError(
            "environment_build_failed", f"exit {status} of {' '.join(command)}", status=1
        )


def project_requirement(project: str) -> tuple[str, str | None]:
    """`--project` as its mode in the record and what pip installs for it."""
    if project == "none":
        return "none", None
    if project == "pypi":
        version = openflowsheet.__version__
        if ".dev" in version:
            raise EnvironmentRefusedError(
                "environment_project_invalid",
                f"{version} is not on PyPI; give --project a wheel file, or none",
            )
        return "pypi", f"openflowsheet=={version}"
    wheel = Path(project).resolve()
    if wheel.suffix != ".whl" or not wheel.is_file():
        raise EnvironmentRefusedError(
            "environment_project_invalid", f"{project} is not pypi, none or a wheel file"
        )
    return "wheel", str(wheel)


def check_locks(names: Sequence[str]) -> None:
    """Refuse a packaged lock that does not parse, before anything is downloaded."""
    for name in names:
        if name.endswith(".conda.txt"):
            parse_conda(packaged_text(name), name)
        else:
            parse_pip(packaged_text(name), name, hashed=name != REQUIREMENTS)


def build(environment: str, prefix: Path, *, cache: Path | None = None, project: str) -> Path:
    """Make `environment` at `prefix`, which must not exist; its interpreter. `cache` keeps
    micromamba and its packages for the next build; without it they are removed at the end."""
    platform_id = _platform.platform_id()
    names = lock_names(environment, platform_id)
    assert platform_id is not None  # `lock_names` refuses it
    prefix = prefix.absolute()
    if os.path.lexists(prefix):
        raise EnvironmentRefusedError("environment_prefix_exists", f"{prefix} is not overwritten")
    mode, requirement = project_requirement(project)
    check_locks(names)
    with tempfile.TemporaryDirectory(prefix="openflowsheet-environment-") as scratch:
        locks = [Path(scratch, name) for name in names]
        for lock in locks:
            lock.write_bytes(packaged_bytes(lock.name))
        packages = Path(scratch, "cache") if cache is None else cache.absolute()
        complete = False
        try:
            python = _install(environment, platform_id, prefix, locks, packages)
            if requirement is not None:
                _pip(python, "--only-binary=:all:", requirement)
            record = prefix / RECORD_PATH
            record.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_bytes(record, record_bytes(new_record(environment, platform_id, mode)))
            complete = True
        finally:
            if not complete:  # an error or an interrupt: no half-made prefix is left
                shutil.rmtree(prefix, ignore_errors=True)
    return python


def _install(
    environment: str, platform_id: str, prefix: Path, locks: Sequence[Path], cache: Path
) -> Path:
    """The interpreter's packages or the venv, then each pip lock in its order."""
    python = interpreter(prefix, environment, platform_id)
    if environment == "nlp":
        conda, *locks = locks
        tool = micromamba.fetch(platform_id, cache)
        run(
            [tool, "create", "--no-rc", "-y", "-p", prefix, "-f", conda],
            {"MAMBA_ROOT_PREFIX": str(cache / "root")},
        )
    else:
        run([sys.executable, "-I", "-m", "venv", prefix])
    for lock in locks:
        hashes = [] if lock.name == REQUIREMENTS else ["--require-hashes"]
        _pip(python, "--only-binary=:all:", *hashes, "-r", lock)
    return python


def _pip(python: Path, *arguments: str | Path) -> None:
    run([python, "-I", "-m", "pip", "install", "--no-deps", "--no-cache-dir", *arguments])
