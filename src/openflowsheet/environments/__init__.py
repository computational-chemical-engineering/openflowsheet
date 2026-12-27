"""The optional environments the package builds for itself: which locks each has per platform, and
the record a built one carries. Layer introduced by package X07b (design section 4; ADR 0032
Amendment 2).

`python -m openflowsheet.environments build nlp --prefix <dir>` makes the environment of the
general-NLP path, or that of the offline LCA adapter (`lca`), from the locks in `locks/` (pinned by
hash, but for `requirements.lock`, `lca`'s base, which pins versions), without a checkout, a
compiler or an administrator's right. The result carries
`share/openflowsheet/environment.json`: the environment, the platform id, the SHA-256 of each lock
it was made from and how the project was installed; no clock value and no path, so two builds of
the same locks write the same bytes.

This module names the locks, writes and reads the record, and compares it with the locks this
package carries (`record_problems`). It imports the standard library only, and so does everything
below it.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final

FORMAT: Final = "openflowsheet-environment-v1"
#: Where a built environment keeps its record, relative to its prefix.
RECORD_PATH: Final = Path("share", "openflowsheet", "environment.json")
#: How the project itself was installed (`--project`): from PyPI, from a wheel file, not at all.
PROJECT_MODES: Final = ("pypi", "wheel", "none")
#: The default closure's lock: the package carries one copy, with its other runtime data.
REQUIREMENTS: Final = "requirements.lock"

_MEMBERS: Final = frozenset({"format", "environment", "platform", "locks", "project"})
_LCA_LOCKS: Final = (REQUIREMENTS, "lca.pip.lock")
#: environment -> platform id -> its locks, in the order they are installed. A platform that is
#: not named has no lock, and no environment is built there. Pyomo (`trust-region.pip.lock`) serves
#: the trust-region study, which is audited on Linux x86-64 only.
LOCKS: Final[Mapping[str, Mapping[str, tuple[str, ...]]]] = MappingProxyType(
    {
        "nlp": {
            "linux-x86_64": (
                "nlp-linux-x86_64.conda.txt",
                "nlp.pip.lock",
                "trust-region.pip.lock",
            ),
            "linux-aarch64": ("nlp-linux-aarch64.conda.txt", "nlp.pip.lock"),
            "windows-x86_64": ("nlp-windows-x86_64.conda.txt", "nlp.pip.lock"),
            "macos-arm64": ("nlp-macos-arm64.conda.txt", "nlp.pip.lock"),
        },
        "lca": {
            "linux-x86_64": _LCA_LOCKS,
            "linux-aarch64": _LCA_LOCKS,
            "windows-x86_64": _LCA_LOCKS,
            "macos-arm64": _LCA_LOCKS,
        },
    }
)


class EnvironmentRefusedError(Exception):
    """A build, a lock or a prefix that is refused: `code: detail`, and the exit status."""

    def __init__(self, code: str, detail: str, *, status: int = 2) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


def lock_names(environment: str, platform_id: str | None) -> tuple[str, ...]:
    """The locks of `environment` on the platform, in the order they are installed."""
    names = LOCKS[environment].get(platform_id) if platform_id is not None else None
    if names is None:
        raise EnvironmentRefusedError("environment_unsupported_platform", str(platform_id))
    return names


def packaged_bytes(name: str) -> bytes:
    """The bytes of the packaged file `name`: `requirements.lock` or a file of `locks/`."""
    root = files("openflowsheet")
    if name == REQUIREMENTS:
        return root.joinpath("_data", name).read_bytes()
    return root.joinpath("environments", "locks", name).read_bytes()


def packaged_text(name: str) -> str:
    return packaged_bytes(name).decode("utf-8")


def lock_hashes(environment: str, platform_id: str | None) -> dict[str, str]:
    """`{lock file: SHA-256}` of the packaged locks of `environment` on the platform."""
    return {
        name: hashlib.sha256(packaged_bytes(name)).hexdigest()
        for name in lock_names(environment, platform_id)
    }


def new_record(environment: str, platform_id: str | None, project: str) -> dict[str, Any]:
    """The record of an environment made now from the packaged locks."""
    return {
        "format": FORMAT,
        "environment": environment,
        "platform": platform_id,
        "locks": lock_hashes(environment, platform_id),
        "project": project,
    }


def record_bytes(record: Mapping[str, Any]) -> bytes:
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()


def read_record(prefix: Path) -> dict[str, Any] | None:
    """The record of the environment at `prefix`; `None` when it has none or it is not one."""
    try:
        record = json.loads((prefix / RECORD_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or set(record) != _MEMBERS or record["format"] != FORMAT:
        return None
    if not all(isinstance(record[name], str) for name in ("environment", "platform", "project")):
        return None
    return record


def record_problems(
    record: Mapping[str, Any] | None, platform_id: str | None, environment: str | None = None
) -> list[str]:
    """Why the record does not name what this package would build here; empty when it does.
    `environment` is the one the caller needs, or `None` for whichever the record names."""
    if record is None:
        return [f"no environment record ({RECORD_PATH.as_posix()})"]
    name = record["environment"]
    if name not in LOCKS or name != (environment or name):
        return [f"the record is of the environment {name!r}"]
    if record["platform"] != platform_id:
        return [f"the record is of the platform {record['platform']}, not {platform_id}"]
    problems = []
    if record["project"] not in PROJECT_MODES:
        problems.append(f"the record names an unknown project mode {record['project']!r}")
    found = record["locks"] if isinstance(record["locks"], dict) else {}
    expected = lock_hashes(name, platform_id)
    problems += [
        f"{lock}: the environment was not made from the packaged lock"
        for lock in sorted(expected.keys() | found.keys())
        if found.get(lock) != expected.get(lock)
    ]
    return problems
