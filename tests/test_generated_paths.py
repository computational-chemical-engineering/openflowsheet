"""No generated file carries a path of the machine that generated it (brief LINE08-INFRA-1).

The files are the `outputs` of `scripts/generator_checks.yaml`. An absolute path of a build machine,
or a repository path spelled with backslashes, makes a file reproducible on one machine only. JSON
and YAML files are read as data, so an escape such as `\\n` is not taken for a separator.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
#: The top-level directories a repository path can start with, dot directories aside.
TOP = sorted(p.name for p in REPO.iterdir() if p.is_dir() and re.fullmatch(r"[a-z][a-z-]*", p.name))
ABSOLUTE = re.compile(r"(?<![\w.-])/(?:home|Users|tmp)/|(?<![A-Za-z])[A-Za-z]:\\")
BACKSLASHED = re.compile(rf"(?:^|[\s\"'(=/\\])(?:{'|'.join(TOP)})\\\w")

#: File to the text that is allowed in it and why. Any other hit in the same file still fails.
ALLOWED = {
    "docs-site/messages/refusals.md": (
        r"C:\Users\me\projects\plant",
        "the example in a message about Windows's path length limit, not a machine's path",
    ),
    "docs/derivations/scripts/hostmove_host_leaves.json": (
        "/home/frankp/.cache/openflowsheet/external",
        "its data are the leaves of old records that name the former host",
    ),
    "benchmarks/x07b/nlp-inventory-windows-x86_64.json": (
        "C:\\Windows\\System32\\",
        "the system's own libraries that the solver loads; every Windows has them there",
    ),
}


def outputs() -> list[str]:
    listing = yaml.safe_load((REPO / "scripts/generator_checks.yaml").read_text(encoding="utf-8"))
    return sorted({output for check in listing["checks"] for output in check["outputs"]})


def strings(value: Any) -> Iterator[str]:
    """Every string of a parsed document, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from strings(key)
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def machine_paths(name: str, text: str) -> list[str]:
    if name.endswith(".json"):
        found = strings(json.loads(text))
    elif name.endswith(".yaml"):
        found = strings(yaml.load(text, getattr(yaml, "CSafeLoader", yaml.SafeLoader)))
    else:
        found = iter(text.splitlines())
    return [s for s in found if ABSOLUTE.search(s) or BACKSLASHED.search(s)]


def test_no_generated_file_holds_a_machine_path() -> None:
    hits = {
        name: machine_paths(name, (REPO / name).read_text(encoding="utf-8")) for name in outputs()
    }
    wrong = {
        name: [s[:200] for s in found if name not in ALLOWED or ALLOWED[name][0] not in s]
        for name, found in hits.items()
    }
    assert {name: found for name, found in wrong.items() if found} == {}
    unused = [name for name in ALLOWED if not hits.get(name)]
    assert unused == [], "an allowance nothing needs any more"


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("a.json", json.dumps({"source": "/home/someone/repo/docs/a.md"})),
        ("a.json", json.dumps({"/Users/someone/x": 1})),
        ("a.json", json.dumps([{"source": "docs\\derivations\\a.md"}])),
        ("a.json", json.dumps("D:\\work\\a.md")),
        ("a.yaml", "source: benchmarks\\t08\\a.yaml\n"),
        ("a.md", "written to /tmp/x/a.md\n"),
        ("a.py", "SOURCE = 'src\\openflowsheet\\a.py'\n"),
    ],
)
def test_a_machine_path_is_found(name: str, text: str) -> None:
    assert machine_paths(name, text)


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("a.json", json.dumps("see docs\nand https://example.org/home")),
        ("a.json", json.dumps({"formula": "\\alpha, T:\t3", "source": "docs/home/a.md"})),
    ],
)
def test_ordinary_text_is_not(name: str, text: str) -> None:
    assert not machine_paths(name, text)
