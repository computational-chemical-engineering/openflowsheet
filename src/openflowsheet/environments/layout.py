"""Where a built environment keeps its interpreter and its distributions, per platform."""

from __future__ import annotations

from pathlib import Path


def interpreter(prefix: Path, environment: str, platform_id: str) -> Path:
    """The environment's Python: conda's layout for `nlp`, `venv`'s for every other
    environment (`lca`, and `c1.reactor`, which `adapters.pymrm.env` builds)."""
    if platform_id.startswith("windows-"):
        return prefix / "python.exe" if environment == "nlp" else prefix / "Scripts" / "python.exe"
    return prefix / "bin" / "python"


def site_packages(prefix: Path, platform_id: str) -> Path | None:
    """The one `site-packages` directory of the environment, or `None`."""
    if platform_id.startswith("windows-"):
        found = [prefix / "Lib" / "site-packages"]
    else:
        found = sorted(prefix.glob("lib/python3.*/site-packages"))
    return found[0] if len(found) == 1 and found[0].is_dir() else None
