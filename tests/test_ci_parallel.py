"""LINE08-CI-SPLIT-2: the two parts side by side (`scripts/ci_parallel_tests.py`, `check.sh` with
`OPENFLOWSHEET_TEST_PARALLEL=1`) fail when a part fails or dies, join one junit, and leave the run
without the switch as it was."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from xml.etree import ElementTree

import ci_parts
import pytest
import yaml
from conftest import BASH, REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "scripts"))

import ci_parallel_tests  # noqa: E402
import release_rc  # noqa: E402

SCRIPT = REPO_ROOT / "scripts" / "ci_parallel_tests.py"
PASSING = (
    "def test_one():\n    pass\n\n\ndef test_skip():\n    import pytest\n    pytest.skip('x')\n"
)
FAILING = "def test_two():\n    assert False\n"
KILLED = (
    "import os, signal\n\n\ndef test_two():\n"
    "    os.kill(os.getpid(), getattr(signal, 'SIGKILL', signal.SIGTERM))\n"
)
#: Ends the process with a success code before `pytest` writes its summary.
VANISHED = "import os\n\n\ndef test_two():\n    os._exit(0)\n"


def _file(part: int) -> str:
    """A toy test file name that `ci_parts` puts into the part."""
    return next(f"test_toy{i}.py" for i in range(99) if ci_parts.part_of(f"test_toy{i}.py") == part)


def _toy(root: Path, first: str, second: str) -> Path:
    root.mkdir()
    (root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    (root / "conftest.py").write_text(
        "import ci_parts\n\n\ndef pytest_configure(config):\n    ci_parts.install(config)\n",
        encoding="utf-8",
    )
    (root / _file(0)).write_text(first, encoding="utf-8")
    (root / _file(1)).write_text(second, encoding="utf-8")
    return root


def _environment(**extra: str) -> dict[str, str]:
    drop = {ci_parts.VARIABLE, "OPENFLOWSHEET_JUNIT_DIR", "OPENFLOWSHEET_TEST_PARALLEL"}
    env = {k: v for k, v in os.environ.items() if k not in drop and k != "PYTEST_ADDOPTS"}
    env["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), env["PATH"]])
    env["PYTHONPATH"] = os.pathsep.join(
        filter(None, [str(REPO_ROOT / "tests"), env.get("PYTHONPATH")])
    )
    env.update(extra)
    return env


def _parallel(root: Path, **extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "-q"],
        cwd=root,
        env=_environment(**extra),
        capture_output=True,
        text=True,
    )


def test_both_parts_passing_passes_with_the_sums_last(tmp_path: Path) -> None:
    done = _parallel(_toy(tmp_path / "toy", PASSING, PASSING.replace("one", "three")))
    assert done.returncode == 0, done.stdout
    last = done.stdout.splitlines()[-1]
    assert last.startswith("2 passed, 2 skipped in "), done.stdout
    first, second = (done.stdout.index(f"===== part {p}: log") for p in ("1/2", "2/2"))
    assert first < second


@pytest.mark.parametrize("broken", [FAILING, KILLED, VANISHED], ids=["fails", "killed", "vanishes"])
@pytest.mark.parametrize("position", [0, 1], ids=["part 1", "part 2"])
def test_one_bad_part_fails_the_run_and_the_other_still_ends(
    tmp_path: Path, broken: str, position: int
) -> None:
    files = [PASSING, PASSING]
    files[position] = broken
    done = _parallel(_toy(tmp_path / "toy", *files))
    assert done.returncode == 1, done.stdout
    assert f"===== part {ci_parallel_tests.PARTS[1 - position]}: log" in done.stdout
    assert "1 passed, 1 skipped" in done.stdout, done.stdout
    if broken != FAILING:
        assert f"{ci_parallel_tests.PARTS[position]} exit " in done.stdout
        assert "no summary line" in done.stdout


def test_a_long_run_says_how_far_each_part_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """What is left of the log when the job's time limit ends it."""
    logs = [tmp_path / name for name in ("one", "two")]
    logs[0].write_bytes(b"....  [ 40%]\n....  [ 45%]")
    logs[1].write_bytes(b"")
    monkeypatch.setattr(ci_parallel_tests, "PROGRESS", 0.2)
    slow = [sys.executable, "-c", "import sys, time; time.sleep(1); sys.exit(3)"]
    running = [subprocess.Popen(slow), subprocess.Popen([sys.executable, "-c", ""])]
    assert ci_parallel_tests._ended(running, logs, time.monotonic()) == [3, 0]
    shown = capsys.readouterr().out
    assert "part 1/2 after 0 min: ....  [ 45%]" in shown
    assert "part 2/2 after 0 min: \n" in shown


def _outcomes(path: Path) -> dict[tuple[str, str], list[str]]:
    return {
        (case.get("classname", ""), case.get("name", "")): [child.tag for child in case]
        for case in ElementTree.parse(path).getroot().iter("testcase")
    }


def test_the_joined_junit_has_the_ids_and_outcomes_of_a_run_in_one_piece(tmp_path: Path) -> None:
    root = _toy(tmp_path / "toy", PASSING, FAILING)
    whole = subprocess.run(
        ["pytest", "-q", f"--junitxml={tmp_path / 'whole.xml'}"],
        cwd=root,
        env=_environment(),
        capture_output=True,
    )
    assert whole.returncode == 1
    done = _parallel(root, OPENFLOWSHEET_JUNIT_DIR=str(tmp_path / "junit"))
    assert done.returncode == 1, done.stdout
    expected = _outcomes(tmp_path / "whole.xml")
    assert len(expected) == 3
    assert _outcomes(tmp_path / "junit" / "pytest.xml") == expected


def test_no_junit_is_written_for_a_half(tmp_path: Path) -> None:
    root = _toy(tmp_path / "toy", PASSING, KILLED)
    done = _parallel(root, OPENFLOWSHEET_JUNIT_DIR=str(tmp_path / "junit"))
    assert done.returncode == 1
    assert "junit parts not joined" in done.stdout
    assert not (tmp_path / "junit" / "pytest.xml").exists()


def _check_sh(tmp_path: Path, **extra: str) -> list[str]:
    """The command lines `check.sh` runs, with every tool replaced by a recorder."""
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for tool in ("ruff", "mypy", "pytest", "python"):
        stub = stubs / tool
        script = f'#!/bin/sh\nprintf "%s\\n" "{tool} $*" >> "$CALLS"\n'
        stub.write_text(script, encoding="utf-8", newline="\n")
        stub.chmod(0o755)
    env = _environment(CALLS=str(tmp_path / "calls"), OPENFLOWSHEET_SKIP_WEB_TESTS="1", **extra)
    env["PATH"] = os.pathsep.join([str(stubs), env["PATH"]])
    done = subprocess.run(
        [BASH, "scripts/check.sh"], cwd=REPO_ROOT, env=env, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return (tmp_path / "calls").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("value", [None, "", "0"], ids=["unset", "empty", "0"])
def test_without_the_switch_the_commands_are_the_present_ones(
    tmp_path: Path, value: str | None
) -> None:
    extra = {} if value is None else {"OPENFLOWSHEET_TEST_PARALLEL": value}
    junit = tmp_path / "junit"
    calls = _check_sh(tmp_path, OPENFLOWSHEET_JUNIT_DIR=str(junit), **extra)
    assert calls == [
        "ruff check .",
        "ruff format --check .",
        "mypy ",
        f"pytest -q -rsfE --junitxml={junit}/pytest.xml",
    ]


def test_with_the_switch_the_parts_run_in_place_of_pytest(tmp_path: Path) -> None:
    calls = _check_sh(tmp_path, OPENFLOWSHEET_TEST_PARALLEL="1")
    assert calls[-1] == "python scripts/ci_parallel_tests.py -q -rsfE"
    assert not [call for call in calls if call.startswith("pytest ")]


def test_the_workflow_sets_the_switch_on_linux_and_keeps_the_names() -> None:
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    check = yaml.safe_load(text)["jobs"]["check"]
    (run,) = [s["run"] for s in check["steps"] if "./scripts/check.sh" in s.get("run", "")]
    switched = run.split('if [ "${{ runner.os }}" = "Linux" ]; then')[1].split("fi")[0]
    assert "export OPENFLOWSHEET_TEST_PARALLEL=1" in switched
    assert run.count("OPENFLOWSHEET_TEST_PARALLEL") == 1
    # What `release_rc.py` and the manifest generators read: the job `check (<runner>)` with no
    # part, and its one artifact `junit-<arch>`.
    matrix = check["strategy"]["matrix"]
    assert "name" not in check
    for arch, runner in release_rc.LEGS.items():
        assert runner.startswith("ubuntu")
        assert runner in matrix["runner"]
        assert runner not in {entry["runner"] for entry in matrix["include"]}
        assert f"'{arch}'" in text
    assert check["timeout-minutes"] == 300
    uploads = [s["with"] for s in check["steps"] if "junit" in s.get("with", {}).get("path", "")]
    assert uploads[0]["name"].startswith("junit-${{ runner.os == 'Linux' && ")


def test_the_x86_64_leg_alone_runs_f7s_long_drum_runs() -> None:
    """POST080 ruling 2, B2: the switch is set in the `ubuntu-latest` block and nowhere else."""
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    check = yaml.safe_load(text)["jobs"]["check"]
    (run,) = [s["run"] for s in check["steps"] if "./scripts/check.sh" in s.get("run", "")]
    block = run.split('if [ "${{ matrix.runner }}" = "ubuntu-latest" ]; then')[1].split("\nfi\n")[0]
    assert "export OPENFLOWSHEET_F7_LONG=1" in block
    assert text.count("OPENFLOWSHEET_F7_LONG") == 1


def test_the_default_install_job_runs_the_two_parts_at_once() -> None:
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = yaml.safe_load(text)["jobs"]["default-install"]
    runs = [step.get("run", "") for step in job["steps"]]
    assert runs[-1] == "python scripts/ci_parallel_tests.py -q -rs"
    assert not [run for run in runs if "-m pytest" in run]
    assert job["timeout-minutes"] == 300


def test_the_files_of_one_shared_thing_are_in_one_part(monkeypatch: pytest.MonkeyPatch) -> None:
    for _, files in ci_parts.ONE_PART:
        assert all((REPO_ROOT / path).is_file() for path in files), files
        assert len({ci_parts.part_of(path) for path in files}) == 1, files
    apart = (_file(0), _file(1))
    assert [ci_parts.part_of(path) for path in apart] == [0, 1]
    monkeypatch.setattr(ci_parts, "ONE_PART", (("a planted port", apart),))
    assert [ci_parts.part_of(path) for path in apart] == [0, 0]
    assert ci_parts.part_of("tests\\" + apart[1]) == ci_parts.part_of("tests/" + apart[1])
