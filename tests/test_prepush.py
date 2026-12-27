"""scripts/prepush.py, the pre-push command (brief docs/briefs/LINE08-INFRA-2.md).

The steps here are small fixture commands, not the real suites.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location("prepush", REPO / "scripts" / "prepush.py")
assert _spec is not None and _spec.loader is not None
prepush = importlib.util.module_from_spec(_spec)
sys.modules["prepush"] = prepush
_spec.loader.exec_module(prepush)


def step(name: str, code: str, rows: bool = False, **options: Any):
    return prepush.Step(name, (sys.executable, "-c", code), rows, **options)


def git(root: Path, *args: str) -> None:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
    subprocess.run(["git", "-C", str(root), *identity, *args], check=True)


def write(root: Path, name: str, text: str = "") -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text)


def test_every_listed_file_exists():
    listed = (*prepush.PIN_TESTS, *prepush.COUNT_TESTS, *prepush.SURFACE_TESTS, *prepush.SLOW_SCANS)
    assert [f for f in listed if not (REPO / f).is_file()] == []


def test_the_lists_own_tests_are_counted():
    assert {"tests/test_generator_checks.py", "tests/test_generated_paths.py"} <= set(
        prepush.COUNT_TESTS
    )


def test_the_tests_of_what_has_failed_in_ci_only_are_run(tmp_path):
    assert set(prepush.SURFACE_TESTS) >= {
        "tests/test_m02_schemas.py",
        "tests/test_m04_study_job.py",
        "tests/test_t07_w5e_application_results.py",
        "tests/test_x07a_git_show_separator.py",
        "tests/test_rel_wheel_f1_f3.py",
        "tests/test_rel_wheel_f2.py",
        "tests/test_rel_wheel_x17.py",
        "tests/x17/test_x17_exposure.py",
    }
    steps = {s.name: s.argv for s in prepush.plan(REPO, "HEAD", 2, tmp_path)}
    assert steps["surface-tests"][-len(prepush.SURFACE_TESTS) :] == prepush.SURFACE_TESTS
    assert steps["collect-tests"][-1] == "--collect-only"
    every = sorted(p.relative_to(REPO).as_posix() for p in REPO.glob("tests/web/*.test.mjs"))
    assert every and list(steps["web-tests"][2:]) == every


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
    assert prepush.run([step("generators", code, rows=True)], tmp_path, tmp_path) == 3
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
    monkeypatch.setenv("OPENFLOWSHEET_REQUIRE_COOLPROP", "0")
    code = (
        "import os\n"
        "for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','PYTHONPATH'):\n"
        "    print(os.environ[n])\n"
        "print(os.environ['PATH'].split(os.pathsep)[0])\n"
        "print(os.environ.get('OPENFLOWSHEET_REQUIRE_COOLPROP'))"
    )
    assert prepush.run([step("env", code)], tmp_path, tmp_path) == 0
    seen = (tmp_path / "env.log").read_text().splitlines()
    required = "1" if sys.platform == "linux" else "None"
    source = str(tmp_path.resolve() / "src")
    assert seen == ["1", "1", "1", source, os.path.dirname(sys.executable), required]


def test_a_dirty_tree_fails_first_and_last_and_the_other_steps_run(tmp_path, capsys):
    root, logs = tmp_path / "repo", tmp_path / "logs"
    root.mkdir()
    logs.mkdir()
    git(root, "init", "-q")
    write(root, "kept.txt")
    git(root, "add", "kept.txt")
    git(root, "commit", "-q", "-m", "base")
    head = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    plan = prepush.plan(REPO, "HEAD", 1, logs)
    first, last = plan[0], plan[-1]
    assert (first.name, last.name) == ("clean-tree", "clean-tree-end")
    assert first.argv == last.argv

    assert prepush.run([first, step("other", "pass"), last], root, logs) == 0
    assert f"SUMMARY prepush: HEAD {head}, 3 PASS" in capsys.readouterr().out

    for i in range(12):
        write(root, f"new/{i:02d}.py")  # untracked
    assert prepush.run([first, step("other", "pass"), last], root, logs) == 1
    out = capsys.readouterr().out
    assert [line.split()[:2] for line in out.splitlines() if not line.startswith(" ")][:3] == [
        ["FAIL", "clean-tree"],
        ["PASS", "other"],
        ["FAIL", "clean-tree-end"],
    ]
    assert "  new/09.py\n  and 2 more\n" in out and "new/10.py" not in out


def test_an_uncommitted_repair_of_a_commit_fails(tmp_path, capsys):
    git(tmp_path, "init", "-q")
    write(tmp_path, "a.json", "wrong")
    git(tmp_path, "add", "a.json")
    git(tmp_path, "commit", "-q", "-m", "base")
    write(tmp_path, "a.json", "right")
    logs = tmp_path.parent / f"{tmp_path.name}-logs"
    logs.mkdir()
    clean = prepush.plan(REPO, "HEAD", 1, logs)[0]
    assert prepush.run([clean], tmp_path, logs) == 1
    assert "  a.json" in capsys.readouterr().out.splitlines()


def test_the_changed_files_that_no_row_matches_are_named(tmp_path, capsys):
    git(tmp_path, "init", "-q")
    row = {
        "id": "one",
        "argv": ["python", "scripts/gen.py"],
        "env": {},
        "requires": [],
        "outputs": [],
        "inputs": ["a.in"],
        "cost_s": 1,
        "expect": 0,
    }
    always = {**row, "id": "ledger", "inputs": None}
    listing = {
        "version": 1,
        "common_inputs": [],
        "requires": {},
        "checks": [row, always],
        "not_a_check": {},
    }
    write(tmp_path, "scripts/generator_checks.yaml", yaml.safe_dump(listing))
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base")
    for name in ("a.in", "scripts/gen.py", "docs/x.json", "README.md"):
        write(tmp_path, name, "x")
    for i in range(22):
        write(tmp_path, f"tests/helper{i:02d}.py")
    line = prepush.unmatched(tmp_path, "HEAD")
    start = "changed files that no row matches: 24; not documents: tests/helper00.py"
    assert line.startswith(start)
    assert line.endswith("tests/helper19.py and 2 more")
    plan = {s.name: s for s in prepush.plan(REPO, "HEAD", 1, tmp_path)}
    assert plan["generators"].note is not None
    shown = step("generators", "pass", rows=True, note=lambda: line)
    logs = tmp_path / "logs"
    logs.mkdir()
    prepush.run([shown], tmp_path, logs)
    assert capsys.readouterr().out.splitlines()[1] == f"  {line}"


def test_a_skipped_test_is_counted_in_the_steps_line(tmp_path, capsys):
    write(
        tmp_path,
        "test_s.py",
        "import pytest\n\ndef test_a():\n    pytest.skip('x')\n\ndef test_b():\n    pass\n",
    )
    argv = (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_s.py")
    assert prepush.run([prepush.Step("t", argv, pytest=True)], tmp_path, tmp_path) == 0
    assert capsys.readouterr().out.splitlines()[0].endswith("t.log 1 skipped")
    plan = prepush.plan(REPO, "HEAD", 1, tmp_path)
    assert all(s.pytest for s in plan if "pytest" in s.argv)


@pytest.mark.parametrize("code", ["", "raise SystemExit(1)"])
def test_a_steps_test_files_are_removed_and_its_log_stays(tmp_path, code):
    folder = prepush.scratch(tmp_path, "t")
    make = f"from pathlib import Path; p = Path({str(folder)!r}) / 'closed'; p.mkdir(parents=True)"
    body = f"{make}; (p / 'file').write_text('x'); p.chmod(0o500)\n{code}"
    prepush.run([step("t", body)], tmp_path, tmp_path)
    assert not folder.exists()
    assert (tmp_path / "t.log").is_file()


def test_changed_tests_are_the_ones_no_other_step_runs(tmp_path):
    git(tmp_path, "init", "-q")
    for name in ("tests/test_old.py", "tests/test_gone.py", "tests/test_same.py"):
        write(tmp_path, name)
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "base")
    write(tmp_path, "tests/test_old.py", "x = 1\n")
    (tmp_path / "tests/test_gone.py").unlink()
    write(tmp_path, "tests/f6/test_new.py")  # untracked
    write(tmp_path, "tests/web/a.test.mjs")
    write(tmp_path, "tests/helpers.py")
    for listed in (prepush.PIN_TESTS, prepush.COUNT_TESTS, prepush.SURFACE_TESTS):
        write(tmp_path, listed[0])
    assert prepush.changed_tests(tmp_path, "HEAD") == [
        "tests/f6/test_new.py",
        "tests/test_old.py",
    ]


def test_the_tests_that_scan_the_repository_are_found(tmp_path):
    """Both files failed in CI or a wide run only (2026-12-25): a manifest whose id the schema did
    not admit, and a test file that an inventory did not list."""
    found = prepush.scanning_tests(REPO)
    assert {"tests/test_evidence_manifests.py", "tests/test_t05b_literal.py"} <= set(found)
    listed = {*prepush.PIN_TESTS, *prepush.COUNT_TESTS, *prepush.SURFACE_TESTS}
    assert not {*listed, *prepush.SLOW_SCANS} & set(found)
    assert all(prepush.SCAN.search((REPO / f).read_text("utf-8")) for f in prepush.SLOW_SCANS)
    steps = {s.name: s for s in prepush.plan(REPO, "HEAD", 2, tmp_path)}
    assert list(steps["scanning-tests"].argv[-len(found) :]) == found
    assert "tests/test_m04_study.py" in steps["scanning-tests"].note()


@pytest.mark.parametrize(
    ("line", "scans"),
    [
        ('for p in (ROOT / "src").rglob("*.py"):', True),
        ('files = git("ls-files", "docs")', True),
        ('for p in (tmp_path / "src").rglob("*.py"):', False),
        ('path = ROOT / "src"', False),
    ],
)
def test_what_a_scan_is(tmp_path, line, scans):
    write(tmp_path, "tests/f6/test_new.py", line + "\n")
    assert prepush.scanning_tests(tmp_path) == (["tests/f6/test_new.py"] if scans else [])


def test_the_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(prepush, "changed_tests", lambda root, base: ["tests/test_x.py"])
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
    for name in ("pin-tests", "count-tests", "surface-tests", "changed-tests"):
        assert f"--basetemp={tmp_path / f'tmp-{name}'}" in steps[name]


@pytest.mark.parametrize("argv", [["--workers", "0"]])
def test_a_bad_command_line(argv):
    with pytest.raises(SystemExit) as stopped:
        prepush.main(argv)
    assert stopped.value.code == 2
