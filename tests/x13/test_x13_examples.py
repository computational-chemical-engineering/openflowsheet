"""The reactors' example documents (`examples/*-reactor.changeset.json`), each solved to VERIFIED
by the command line in a process of its own; and with the records that a user registers from
`examples/reactor-records.json` (REL080 F-2), by the text of `examples/README.md`."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from openflowsheet.records.stack import INSTALLATION_LEGACY

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
RECORDS = EXAMPLES / "reactor-records.json"
PATHS = sorted(EXAMPLES.glob("*-reactor.changeset.json"))
CLI = "import sys; from openflowsheet.application.cli import main; sys.exit(main())"


def _command(*arguments: str) -> dict[str, Any]:
    ended = subprocess.run([sys.executable, "-c", CLI, *arguments], capture_output=True, text=True)
    assert ended.returncode == 0, ended.stderr
    found: dict[str, Any] = json.loads(ended.stdout) if ended.stdout.startswith("{") else {}
    return found


@pytest.mark.parametrize("path", PATHS, ids=lambda p: p.name)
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


# -- the records a user registers --------------------------------------------------------------


def _of_user(value: Any) -> Any:
    """`value` with the source `legacy.x13` named `user.x13`, as a member and as a value."""
    if isinstance(value, dict):
        return {_of_user(name): _of_user(item) for name, item in value.items()}
    if isinstance(value, list):
        return [_of_user(item) for item in value]
    return "user.x13" if value == "legacy.x13" else value


def test_the_records_are_the_test_records_under_a_users_source() -> None:
    """Equal in every member but the source's name; `legacy`, reserved for the built-in records and
    no value of the component, is left out."""
    index = json.loads(
        (EXAMPLES.parent / "src/openflowsheet/records/legacy_index.json").read_text("utf-8")
    )
    (file,) = [f for f in index["files"] if f["path"] == "benchmarks/x13/components.yaml"]
    expected = []
    for row in sorted(file["records"], key=lambda row: row["position"]):
        held = dict(INSTALLATION_LEGACY.store().record(row["sha256"]))
        assert held.pop("legacy")["profile"] == "x13"
        expected.append(_of_user(held))
    given = json.loads(RECORDS.read_text("utf-8"))
    assert len(given) == 9 and given == expected
    assert [set(record["sources"]) for record in given] == [{"user.x13"}] * 9
    assert "legacy" not in RECORDS.read_text("utf-8")


@pytest.mark.parametrize("path", PATHS, ids=lambda p: p.name)
def test_the_readme_registers_the_records_and_solves(path: Path, tmp_path: Path) -> None:
    text = (EXAMPLES / "README.md").read_text("utf-8")
    (code,) = re.findall(r"```python\n(.*?)```", text, re.S)
    assert code.count("gibbs-reactor.changeset.json") == 1
    code = code.replace("gibbs-reactor.changeset.json", path.name)
    (tmp_path / "examples").mkdir()
    for given in (RECORDS, path):
        (tmp_path / "examples" / given.name).write_bytes(given.read_bytes())
    code += "print(json.dumps([sorted(digests.values()), change['edits']]))\n"
    source = str(EXAMPLES.parent / "src")
    ended = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": source},
    )
    assert ended.returncode == 0, ended.stderr
    said, facts = ended.stdout.splitlines()
    assert said == "CONVERGED VERIFIED"
    digests, edits = json.loads(facts)
    (named,) = [e["value"]["components"] for e in edits if e["path"] == ["component_set"]]
    assert {component["record"] for component in named} <= set(digests)
    shipped = {component["record"] for component in _components(path)}
    assert len(digests) == 9 and not shipped & set(digests)


def _components(path: Path) -> list[dict[str, Any]]:
    edits = json.loads(path.read_text("utf-8"))["edits"]
    (found,) = [e["value"]["components"] for e in edits if e["path"] == ["component_set"]]
    return list(found)
