"""scripts/prepush.py, the pre-push command (brief docs/briefs/LINE08-INFRA-2.md).

The steps here are small fixture commands, not the real suites.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location("prepush", REPO / "scripts" / "prepush.py")
assert _spec is not None and _spec.loader is not None
prepush = importlib.util.module_from_spec(_spec)
sys.modules["prepush"] = prepush
_spec.loader.exec_module(prepush)


def step(name: str, code: str, rows: bool = False):
    return prepush.Step(name, (sys.executable, "-c", code), rows)


def test_every_listed_file_exists():
    assert [f for f in (*prepush.PIN_TESTS, *prepush.COUNT_TESTS) if not (REPO / f).is_file()] == []


def test_a_failing_step_fails_the_run_and_later_steps_still_run(tmp_path, capsys):
    steps = [
        step("bad", "print('broken'); raise SystemExit(3)"),
        prepush.Step("absent", (str(tmp_path / "no-such-tool"),)),
        step("after", "print('ran')"),
    ]
    assert prepush.run(steps, tmp_path, tmp_path) == 1
    rows = capsys.readouterr().out.splitlines()
    assert [row.split()[:2] for row in rows[:3]] == [
        ["FAIL", "bad"],
        ["FAIL", "absent"],
        ["PASS", "after"],
    ]
    assert rows[0].split()[3] == str(tmp_path / "bad.log")
    assert "1 PASS, 2 FAIL, 0 UNMET of 3 steps" in rows[-1]
    assert (tmp_path / "after.log").read_text() == "ran\n"


def test_an_unmet_check_is_named_and_is_not_a_pass(tmp_path, capsys):
    code = "print('UNMET\\tx17_oracle\\t0.0 s\\tchemicals'); print('PASS\\tother\\t1.0 s')"
    assert prepush.run([step("generators", code, rows=True)], tmp_path, tmp_path) == 0
    rows = capsys.readouterr().out.splitlines()
    assert rows[0].split()[:2] == ["UNMET", "generators"]
    assert rows[1] == "  UNMET check x17_oracle"
    assert "0 PASS, 0 FAIL, 1 UNMET of 1 steps" in rows[-1]


def test_a_failed_check_is_named_beside_an_unmet_one(tmp_path, capsys):
    code = "print('UNMET\\ta\\t0.0 s'); print('FAIL\\tb\\t1.0 s'); raise SystemExit(1)"
    assert prepush.run([step("generators", code, rows=True)], tmp_path, tmp_path) == 1
    rows = capsys.readouterr().out.splitlines()
    assert rows[0].split()[0] == "FAIL"
    assert rows[1:3] == ["  UNMET check a", "  FAIL check b"]


def test_the_environment_of_the_children(tmp_path, monkeypatch):
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        monkeypatch.setenv(name, "8")
    monkeypatch.setenv("PYTHONPATH", "elsewhere")
    code = (
        "import os\n"
        "for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','PYTHONPATH'):\n"
        "    print(os.environ[n])\n"
        "print(os.environ['PATH'].split(os.pathsep)[0])"
    )
    assert prepush.run([step("env", code)], tmp_path, tmp_path) == 0
    seen = (tmp_path / "env.log").read_text().splitlines()
    assert seen == ["1", "1", "1", "src", os.path.dirname(sys.executable)]


def test_changed_tests_are_the_ones_no_other_step_runs(tmp_path):
    def git(*args: str) -> None:
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", "-C", str(tmp_path), *identity, *args], check=True)

    def write(name: str, text: str) -> None:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)

    git("init", "-q")
    for name in ("tests/test_old.py", "tests/test_gone.py", "tests/test_same.py"):
        write(name, "")
    git("add", "tests")
    git("commit", "-q", "-m", "base")
    write("tests/test_old.py", "x = 1\n")
    (tmp_path / "tests/test_gone.py").unlink()
    write("tests/f6/test_new.py", "")  # untracked
    write("tests/web/a.test.mjs", "")
    write("tests/helpers.py", "")
    write(prepush.PIN_TESTS[0], "")
    write(prepush.COUNT_TESTS[0], "")
    assert prepush.changed_tests(tmp_path, "HEAD") == (
        ["tests/f6/test_new.py", "tests/test_old.py"],
        ["tests/web/a.test.mjs"],
    )


def test_the_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(prepush, "changed_tests", lambda root, base: (["tests/test_x.py"], []))
    steps = {s.name: s.argv for s in prepush.plan(REPO, "abc", 2, tmp_path)}
    assert steps["generators"][1:6] == (
        "scripts/generator_checks.py",
        "--affected",
        "abc",
        "--workers",
        "2",
    )
    assert steps["pin-tests"][-len(prepush.PIN_TESTS) :] == prepush.PIN_TESTS
    assert steps["changed-tests"][-1] == "tests/test_x.py"
    assert "changed-web-tests" not in steps
    for name in ("pin-tests", "count-tests", "changed-tests"):
        assert f"--basetemp={tmp_path / f'tmp-{name}'}" in steps[name]


@pytest.mark.parametrize("argv", [["--workers", "0"]])
def test_a_bad_command_line(argv):
    with pytest.raises(SystemExit) as stopped:
        prepush.main(argv)
    assert stopped.value.code == 2
