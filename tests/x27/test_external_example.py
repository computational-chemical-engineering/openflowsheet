"""The example flowsheet of `examples/external`, as a user runs it: the installed package's entry
point, the script, and the route of the application."""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
EXAMPLE: Final = ROOT / "examples" / "external"


def test_the_example_flowsheet_is_solved(tmp_path: Path) -> None:
    project = tomllib.loads((EXAMPLE / "pyproject.toml").read_text("utf-8"))["project"]
    site = tmp_path / "site" / "openflowsheet_external_example-1.0.0.dist-info"
    site.mkdir(parents=True)  # what `pip install -e` writes, as far as it is read
    site.joinpath("METADATA").write_text(
        f"Metadata-Version: 2.1\nName: {project['name']}\nVersion: {project['version']}\n", "utf-8"
    )
    ((group, entries),) = project["entry-points"].items()
    lines = [f"[{group}]", *(f"{name} = {value}" for name, value in entries.items())]
    site.joinpath("entry_points.txt").write_text("\n".join(lines) + "\n", "utf-8")
    path = os.pathsep.join(map(str, (ROOT / "src", site.parent, EXAMPLE)))
    found = subprocess.run(
        [sys.executable, str(EXAMPLE / "solve_recycle.py"), str(tmp_path / "plant")],
        env={**os.environ, "PYTHONPATH": path},
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert found.returncode == 0, found.stderr[-2000:]
    first, *results = found.stdout.splitlines()
    assert first == "CONVERGED VERIFIED"
    assert len(results) == 5
    print(found.stdout)
