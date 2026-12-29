"""LINE08-CI-SPLIT: the two parts of `OPENFLOWSHEET_TEST_PART` are disjoint, together are the whole
selection, and are the same on every platform; unset, the collection is untouched."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree

import ci_parts
import pytest
import yaml
from conftest import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "scripts"))

import ci_join_junit  # noqa: E402


def _pytest(part: str | None, *arguments: str, **extra: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != ci_parts.VARIABLE}
    env.update(extra)
    if part is not None:
        env[ci_parts.VARIABLE] = part
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *arguments],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def _collected(part: str | None, *arguments: str, **extra: str) -> list[str]:
    done = _pytest(part, "--collect-only", "-q", *arguments, **extra)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    # A parameter without a name of its own is shown by its `repr`, address included
    # (in capitals on Windows).
    return [
        re.sub(r" at 0x[0-9a-fA-F]+>", ">", line)
        for line in done.stdout.splitlines()
        if line.startswith("tests/") and "::" in line
    ]


@pytest.fixture(scope="module")
def whole() -> list[str]:
    ids = _collected(None, PYTHONHASHSEED="0")
    assert len(ids) > 1000
    return ids


@pytest.fixture(scope="module")
def parts() -> list[list[str]]:
    return [_collected(part, PYTHONHASHSEED="0") for part in ci_parts.PARTS]


def test_the_parts_are_disjoint_and_together_the_whole_selection(
    whole: list[str], parts: list[list[str]]
) -> None:
    first, second = (set(ids) for ids in parts)
    assert first and second
    assert not first & second
    assert first | second == set(whole)
    assert len(parts[0]) + len(parts[1]) == len(whole)
    assert not {i.partition("::")[0] for i in first} & {i.partition("::")[0] for i in second}


def test_the_parts_do_not_depend_on_the_hash_seed(parts: list[list[str]]) -> None:
    assert _collected("1/2", PYTHONHASHSEED="12345") == parts[0]


def test_the_parts_do_not_depend_on_the_path_separator(whole: list[str]) -> None:
    for path in sorted({node.partition("::")[0] for node in whole}):
        assert ci_parts.part_of(path.replace("/", "\\")) == ci_parts.part_of(path), path


@pytest.mark.parametrize("value", ["", "0/2", "3/2", "1", "1/3", "all", " 1/2"])
def test_a_malformed_value_is_an_error(value: str) -> None:
    done = _pytest(value, "--collect-only", "-q", "tests/test_ci_parts.py")
    assert done.returncode == pytest.ExitCode.USAGE_ERROR, done.stdout[-2000:]
    assert f"{ci_parts.VARIABLE}={value!r}" in done.stderr


def test_unset_the_collection_is_that_of_a_run_without_the_module(
    whole: list[str], tmp_path: Path
) -> None:
    (tmp_path / "without_ci_parts.py").write_text(
        "import sys, types\n"
        "stub = types.ModuleType('ci_parts')\n"
        "stub.install = lambda config: None\n"
        "stub.VARIABLE, stub.PARTS = 'OPENFLOWSHEET_TEST_PART', {}\n"
        "sys.modules['ci_parts'] = stub\n",
        encoding="utf-8",
    )
    path = os.pathsep.join(filter(None, [str(tmp_path), os.environ.get("PYTHONPATH")]))
    without = _collected(
        None,
        "-p",
        "without_ci_parts",
        "--ignore=tests/test_ci_parts.py",
        PYTHONPATH=path,
        PYTHONHASHSEED="0",
    )
    assert without == [node for node in whole if not node.startswith("tests/test_ci_parts.py::")]


def test_the_summary_names_the_part() -> None:
    part = f"{ci_parts.part_of('tests/test_ci_parts.py') + 1}/2"
    node = "tests/test_ci_parts.py::test_every_file_of_the_table_exists"
    done = _pytest(part, "-q", node)
    assert done.returncode == 0, done.stdout[-2000:]
    assert f"{ci_parts.VARIABLE}={part}: ran 1 test files, deselected 0" in done.stdout


def test_a_child_pytest_does_not_inherit_the_part(monkeypatch: pytest.MonkeyPatch) -> None:
    config = SimpleNamespace(
        option=None, pluginmanager=SimpleNamespace(register=lambda plugin, name: None)
    )
    monkeypatch.setenv(ci_parts.VARIABLE, "1/2")
    ci_parts.install(config)
    assert ci_parts.VARIABLE not in os.environ


def test_every_file_of_the_table_exists() -> None:
    missing = [path for path in ci_parts.SLOW_SECONDS if not (REPO_ROOT / path).is_file()]
    assert not missing, f"tests/ci_parts.py lists test files that do not exist: {missing}"


def test_the_estimated_times_of_the_parts_differ_by_less_than_20_percent() -> None:
    loads = [0, 0]
    for path, seconds in ci_parts.SLOW_SECONDS.items():
        loads[ci_parts.part_of(path)] += seconds
    assert abs(loads[0] - loads[1]) < 0.2 * min(loads), loads


# -- the workflow, and the junit of the two parts --------------------------------------------------


def test_the_workflow_runs_every_part_once() -> None:
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    jobs = yaml.safe_load(text)["jobs"]
    matrix = jobs["check"]["strategy"]["matrix"]
    assert not {"part", "exclude"} & set(matrix)
    parts: dict[str, list[str]] = {}
    for entry in matrix["include"]:
        assert set(entry) == {"runner", "part"}
        assert entry["runner"] not in matrix["runner"]  # it would replace that leg, not add one
        parts.setdefault(entry["runner"], []).append(entry["part"])
    assert {runner: sorted(found) for runner, found in parts.items()} == {
        "windows-latest": sorted(ci_parts.PARTS)
    }
    (run,) = [s["run"] for s in jobs["check"]["steps"] if "./scripts/check.sh" in s.get("run", "")]
    assert f'export {ci_parts.VARIABLE}="${{{{ matrix.part }}}}"' in run
    assert len(ci_parts.PARTS) == ci_join_junit.PARTS


def _part(root: Path, k: int, *cases: str) -> None:
    directory = root / f"junit-part-Windows-X64-{k}"
    directory.mkdir(parents=True)
    rows = "".join(f'<testcase classname="tests.{c}" name="t" />' for c in cases)
    text = f'<testsuites><testsuite name="pytest">{rows}</testsuite></testsuites>'
    (directory / "pytest.xml").write_text(text, encoding="utf-8")
    (directory / "node.xml").write_text(f"<testsuites>{k}</testsuites>", encoding="utf-8")


def test_the_joined_junit_has_the_cases_of_both_parts(tmp_path: Path) -> None:
    _part(tmp_path / "in", 1, "a", "b")
    _part(tmp_path / "in", 2, "c")
    assert ci_join_junit.main(tmp_path / "in", tmp_path / "out") == 0
    root = ElementTree.parse(tmp_path / "out" / "pytest.xml").getroot()
    assert [case.get("classname") for case in root.iter("testcase")] == [
        "tests.a",
        "tests.b",
        "tests.c",
    ]
    assert "1" in (tmp_path / "out" / "node.xml").read_text(encoding="utf-8")


def test_a_file_skipped_at_collection_is_in_every_part_and_kept_once(tmp_path: Path) -> None:
    for k, own in ((1, "a"), (2, "b")):
        _part(tmp_path / "in", k, own)
        path = tmp_path / "in" / f"junit-part-Windows-X64-{k}" / "pytest.xml"
        path.write_text(
            '<testsuites><testsuite name="pytest" tests="2" skipped="1">'
            '<testcase classname="" name="tests.no_wheel"><skipped message="collection skipped" />'
            f'</testcase><testcase classname="tests.{own}" name="t" /></testsuite></testsuites>',
            encoding="utf-8",
        )
    assert ci_join_junit.main(tmp_path / "in", tmp_path / "out") == 0
    root = ElementTree.parse(tmp_path / "out" / "pytest.xml").getroot()
    names = [case.get("classname") or case.get("name") for case in root.iter("testcase")]
    assert names == ["tests.no_wheel", "tests.a", "tests.b"]
    counts = [(suite.get("tests"), suite.get("skipped")) for suite in root.iter("testsuite")]
    assert counts == [("2", "1"), ("1", "0")]


@pytest.mark.parametrize("second", [None, (), ("a",)], ids=["missing", "empty", "in both"])
def test_half_a_junit_is_not_taken_for_the_whole(
    tmp_path: Path, second: tuple[str, ...] | None
) -> None:
    _part(tmp_path / "in", 1, "a", "b")
    if second is not None:
        _part(tmp_path / "in", 2, *second)
    assert ci_join_junit.main(tmp_path / "in", tmp_path / "out") == 1
    assert not (tmp_path / "out").exists()
