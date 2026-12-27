"""The conda packages' files against the SHA-256 recorded for each: in an environment (`verify`),
and in the package cache a build installs from (`build`).

micromamba compares no more than sizes when it takes an unpacked package from its cache, and it
links the environment's files to the cache's, so a file changed in one environment is changed in the
cache and in the next environment made from it (X07b review S2).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, Final

#: What micromamba records for a link whose target was not there yet.
_OF_NOTHING: Final = hashlib.sha256(b"").hexdigest()


def conda_records(prefix: Path) -> Iterator[dict[str, Any]]:
    """What micromamba recorded of each conda package in the environment (`conda-meta/*.json`)."""
    for path in sorted((prefix / "conda-meta").glob("*.json")):
        yield json.loads(path.read_text(encoding="utf-8"))


def changed_in_prefix(prefix: Path) -> list[str]:
    """Each file that is not the one installed.

    Compared with `sha256_in_prefix`, the hash of the file as installed. For most files it is the
    package's own `sha256`; the few into which conda writes the environment's path have only this
    one to be compared with. Not judged: `.pyc` files, which Python writes again. Only looked for:
    the scripts conda writes itself, which have no recorded hash."""
    return [
        f"{package['name']}: {problem}"
        for package in conda_records(prefix)
        for entry in package["paths_data"]["paths"]
        if (problem := _problem(prefix, entry, entry.get("sha256_in_prefix")))
    ]


def changed_in_cache(prefix: Path) -> list[str]:
    """Each file of the unpacked packages the environment was just installed from that is not its
    package's, by the package's own list (`info/paths.json`). This finds a change in a file conda
    rewrites too, whose `sha256_in_prefix` is taken after the change."""
    problems = []
    for package in conda_records(prefix):
        unpacked = Path(package["extracted_package_dir"])
        listed = json.loads((unpacked / "info" / "paths.json").read_text(encoding="utf-8"))
        problems += [
            f"{package['name']}: {problem}"
            for entry in listed["paths"]
            if entry["path_type"] != "softlink"  # its target is listed itself
            if (problem := _problem(unpacked, entry, entry.get("sha256")))
        ]
    return problems


def _problem(root: Path, entry: Mapping[str, Any], sha256: str | None) -> str | None:
    name = entry["_path"]
    path = root / name
    if name.endswith(".pyc"):
        return None
    if entry["path_type"] == "softlink" and sha256 == _OF_NOTHING:
        inside = path.is_symlink() and path.resolve().is_relative_to(root.resolve())
        return None if inside else f"{name} is not the package's link"
    if not path.is_file():
        return f"{name} is missing"
    if sha256 is None or _sha256(path) == sha256:
        return None
    return f"{name} is not the package's file (SHA-256)"


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
