"""The two lock formats: conda's explicit list with SHA-256, and pip's pins with hashes.

Both are read strictly: a line that is not understood, a package named twice or a missing hash is
refused with `environment_lock_invalid`, so that nothing unpinned reaches an installer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final, NoReturn

from openflowsheet.environments import EnvironmentRefusedError

_CONDA_LINE: Final = re.compile(
    r"(?P<url>https://conda\.anaconda\.org/conda-forge/(?P<subdir>[a-z0-9-]+)/"
    r"(?P<name>[a-z0-9_.-]+)-(?P<version>[^-/#]+)-(?P<build>[^-/#]+?)\.(?:conda|tar\.bz2))"
    r"#sha256:(?P<sha256>[0-9a-f]{64})"
)
_PIN: Final = re.compile(r"(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)==(?P<version>[A-Za-z0-9.+!_-]+)")
_HASH: Final = re.compile(r"--hash=sha256:([0-9a-f]{64})")


@dataclass(frozen=True)
class CondaPackage:
    """One line of an explicit conda lock."""

    name: str
    version: str
    build: str
    subdir: str
    url: str
    sha256: str


@dataclass(frozen=True)
class PipPin:
    """One pinned distribution, with the SHA-256 of every file that may satisfy it."""

    name: str
    version: str
    hashes: tuple[str, ...]


def _refuse(lock: str, detail: str) -> NoReturn:
    raise EnvironmentRefusedError("environment_lock_invalid", f"{lock}: {detail}")


def normalized(name: str) -> str:
    """A distribution's name as PEP 503 compares it."""
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_conda(text: str, lock: str) -> dict[str, CondaPackage]:
    """The packages of an explicit conda lock, by name."""
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line and not line.startswith("#")]
    if not lines or lines[0] != "@EXPLICIT":
        _refuse(lock, "the first line must be @EXPLICIT")
    packages: dict[str, CondaPackage] = {}
    for line in lines[1:]:
        match = _CONDA_LINE.fullmatch(line)
        if match is None:
            _refuse(lock, f"not a conda-forge URL with its SHA-256: {line!r}")
        package = CondaPackage(**match.groupdict())
        if package.name in packages:
            _refuse(lock, f"{package.name} is named twice")
        packages[package.name] = package
    return packages


def parse_pip(text: str, lock: str, *, hashed: bool = True) -> dict[str, PipPin]:
    """The pins of a pip lock, by normalized name. `hashed=False` reads `requirements.lock`, which
    carries no hashes (as in CI)."""
    pins: dict[str, PipPin] = {}
    lines = [line.split("#", 1)[0] for line in text.replace("\\\n", " ").splitlines()]
    for line in filter(str.strip, lines):
        pin = _pip_pin(line, lock)
        if hashed and not pin.hashes:
            _refuse(lock, f"{pin.name} has no hash")
        if pin.name in pins:
            _refuse(lock, f"{pin.name} is named twice")
        pins[pin.name] = pin
    return pins


def _pip_pin(line: str, lock: str) -> PipPin:
    first, *others = line.split()
    pin = _PIN.fullmatch(first)
    hashes = [match[1] for match in map(_HASH.fullmatch, others) if match]
    if pin is None or len(hashes) != len(others):
        _refuse(lock, f"not a pinned distribution with SHA-256 hashes: {line.strip()!r}")
    return PipPin(normalized(pin["name"]), pin["version"], tuple(hashes))
