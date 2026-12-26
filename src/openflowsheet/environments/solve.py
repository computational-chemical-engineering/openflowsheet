"""`lock nlp`: a new conda lock for one platform, solved on conda-forge (X07b design section 4.2).

A maintainer runs it by hand, on any machine and never in CI, reads the result and commits it. It
prints the lock and overwrites nothing: replacing a committed lock means a new licence record.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from openflowsheet import _platform
from openflowsheet.environments import EnvironmentRefusedError, micromamba
from openflowsheet.environments.lockfiles import parse_conda

SUBDIRS: Final[Mapping[str, str]] = {
    "linux-x86_64": "linux-64",
    "linux-aarch64": "linux-aarch64",
    "windows-x86_64": "win-64",
    "macos-arm64": "osx-arm64",
}
SPECS: Final = ("python=3.13.5", "ipopt=3.14.20", "cyipopt=1.7.0", "libblas=*=*openblas", "pip")
#: The newest Windows MUMPS (`ifx`) needs Intel MKL, whose licence is not accepted.
PLATFORM_SPECS: Final[Mapping[str, tuple[str, ...]]] = {
    "windows-x86_64": ("mumps-seq=5.8.2=flang*",)
}
PLATFORM_ENVIRON: Final[Mapping[str, Mapping[str, str]]] = {
    "macos-arm64": {"CONDA_OVERRIDE_OSX": "14.0"}
}
#: numpy is the pip lock's, at the default closure's version.
NOT_LOCKED: Final = frozenset({"numpy"})


def _forbidden(name: str) -> bool:
    return name == "mkl" or name.startswith(("mkl-", "intel", "onemkl"))


def lock_text(platform_id: str, packages: Sequence[Mapping[str, Any]]) -> str:
    """The lock of a solved package list: sorted by name, without numpy, every hash present."""
    forbidden = sorted(p["name"] for p in packages if _forbidden(p["name"]))
    if forbidden:
        raise EnvironmentRefusedError(
            "environment_solve_refused", f"{', '.join(forbidden)}: Intel MKL is excluded", status=1
        )
    kept = sorted((p for p in packages if p["name"] not in NOT_LOCKED), key=lambda p: p["name"])
    lines = [f"{package['url']}#sha256:{package.get('sha256')}" for package in kept]
    specs = " ".join(SPECS + PLATFORM_SPECS.get(platform_id, ()))
    environ = "".join(f"{k}={v} " for k, v in PLATFORM_ENVIRON.get(platform_id, {}).items())
    header = [
        "# The conda-forge packages of the `nlp` environment (X07b design section 4.2), by URL and",
        "# SHA-256; micromamba refuses a file with another hash. Solved for this platform by",
        f"#   {environ}python -m openflowsheet.environments lock nlp --platform {platform_id}",
        f"# from {specs}",
        "# (numpy left out: it is in nlp.pip.lock).",
        "@EXPLICIT",
    ]
    text = "\n".join(header + lines) + "\n"
    parse_conda(text, f"nlp-{platform_id}.conda.txt")
    return text


def solve(platform_id: str, cache: Path) -> str:
    """The new lock's text; `cache` keeps micromamba and conda-forge's index."""
    here = _platform.platform_id()
    if here is None or here not in SUBDIRS:
        raise EnvironmentRefusedError("environment_unsupported_platform", str(here))
    tool = micromamba.fetch(here, cache)
    with tempfile.TemporaryDirectory(prefix="openflowsheet-solve-") as scratch:
        # fmt: off
        argv = [
            str(tool), "create", "--no-rc", "--dry-run", "--json",
            "-p", str(Path(scratch, "prefix")),
            "--platform", SUBDIRS[platform_id],
            "--override-channels", "-c", "conda-forge",
            *SPECS, *PLATFORM_SPECS.get(platform_id, ()),
        ]
        # fmt: on
        environ = os.environ | PLATFORM_ENVIRON.get(platform_id, {})
        environ |= {"MAMBA_ROOT_PREFIX": str(cache / "root")}
        result = subprocess.run(argv, env=environ, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise EnvironmentRefusedError(
            "environment_solve_failed", result.stdout[-2000:] + result.stderr[-2000:], status=1
        )
    return lock_text(platform_id, json.loads(result.stdout)["actions"]["LINK"])
