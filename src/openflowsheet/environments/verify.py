"""`verify`: whether the environment at a prefix is what the packaged locks say (X07b design section
4.3): its record, its conda packages and each of their files, and its distributions by name and
version. The files pip installed are not compared."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from importlib import metadata
from pathlib import Path
from typing import Any, Final

from openflowsheet import _platform
from openflowsheet.environments import (
    REQUIREMENTS,
    lock_names,
    packaged_text,
    read_record,
    record_problems,
)
from openflowsheet.environments.conda_files import changed_in_prefix, conda_records
from openflowsheet.environments.layout import site_packages
from openflowsheet.environments.lockfiles import normalized, parse_conda, parse_pip

PROJECT: Final = "openflowsheet"


def verify(prefix: Path) -> list[str]:
    """Every difference between the environment at `prefix` and the packaged locks."""
    return differences(prefix, read_record(prefix))


def differences(prefix: Path, record: Mapping[str, Any] | None) -> list[str]:
    """`verify` under a given record: `build` asks before it writes the record."""
    platform_id = _platform.platform_id()
    problems = record_problems(record, platform_id)
    if problems or record is None or platform_id is None:
        return problems
    environment = record["environment"]
    names = lock_names(environment, platform_id)
    if environment == "nlp":
        problems += _conda_problems(prefix, names[0]) + changed_in_prefix(prefix)
        names = names[1:]
    return problems + _pip_problems(prefix, platform_id, names, record["project"])


def _set_problems(kind: str, found: set[str], expected: set[str]) -> list[str]:
    missing, extra = set(expected) - set(found), set(found) - set(expected)
    return [f"{kind} not in the environment: {item}" for item in sorted(missing)] + [
        f"{kind} not in the locks: {item}" for item in sorted(extra)
    ]


def installed_conda(prefix: Path) -> set[str]:
    """`<name> sha256:<hash>` of each conda package the environment records."""
    return {
        f"{package['name']} sha256:{package.get('sha256')}" for package in conda_records(prefix)
    }


def installed_pip(site: Path) -> set[str]:
    """`<name>==<version>` of each distribution in `site` that conda did not install."""
    return {
        f"{normalized(str(found.metadata['Name']))}=={found.version}"
        for found in metadata.distributions(path=[str(site)])
        if (found.read_text("INSTALLER") or "").strip() != "conda"
    }


def _conda_problems(prefix: Path, lock: str) -> list[str]:
    packages = parse_conda(packaged_text(lock), lock).values()
    expected = {f"{package.name} sha256:{package.sha256}" for package in packages}
    return _set_problems("conda package", installed_conda(prefix), expected)


def _pip_problems(prefix: Path, platform_id: str, locks: Iterable[str], project: str) -> list[str]:
    """The distributions against the pip locks. pip itself is no pin: `venv` brings its own, and
    in the conda environment it is conda's."""
    site = site_packages(prefix, platform_id)
    if site is None:
        return ["no site-packages directory"]
    found = {item for item in installed_pip(site) if not item.startswith("pip==")}
    own = {item for item in found if item.startswith(f"{PROJECT}==")}
    expected = {
        f"{pin.name}=={pin.version}"
        for lock in locks
        for pin in parse_pip(packaged_text(lock), lock, hashed=lock != REQUIREMENTS).values()
    }
    problems = _set_problems("distribution", found - own, expected)
    if bool(own) != (project != "none"):
        state = "is" if own else "is not"
        problems.append(f"{PROJECT} {state} installed, and the record says {project!r}")
    return problems
