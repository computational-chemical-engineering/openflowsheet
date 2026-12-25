"""The reactors' example documents (`examples/*-reactor.changeset.json`), each solved to VERIFIED
by the command line in a process of its own."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
CLI = "import sys; from openflowsheet.application.cli import main; sys.exit(main())"


def _command(*arguments: str) -> dict[str, Any]:
    ended = subprocess.run([sys.executable, "-c", CLI, *arguments], capture_output=True, text=True)
    assert ended.returncode == 0, ended.stderr
    found: dict[str, Any] = json.loads(ended.stdout) if ended.stdout.startswith("{") else {}
    return found


@pytest.mark.parametrize(
    "path", sorted(EXAMPLES.glob("*-reactor.changeset.json")), ids=lambda p: p.name
)
def test_the_example_is_verified(path: Path, tmp_path: Path) -> None:
    project = str(tmp_path / "plant")
    revision = json.loads(path.read_text("utf-8"))["new_revision_id"]
    _command("project", "init", project)
    _command("api", "--project", project, "commit_change", "--json-file", str(path))
    request = json.dumps({"revision_id": revision, "policy_id": "default"})
    answer = json.dumps(_command("api", "--project", project, "solve", "--json", request))
    assert '"CONVERGED"' in answer and '"VERIFIED"' in answer, answer[:2000]


def test_there_is_one_example_per_unit() -> None:
    used = set()
    for path in EXAMPLES.glob("*-reactor.changeset.json"):
        edits = {tuple(e["path"]): e["value"] for e in json.loads(path.read_text())["edits"]}
        used |= {i["model"]["id"] for i in edits[("instances",)]}
    reactors = {"std.gibbs_reactor", "std.equilibrium_reactor", "std.cstr", "std.pfr"}
    assert used == {"std.feed", "std.sink", *reactors}
