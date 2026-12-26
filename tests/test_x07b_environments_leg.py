"""X07b sections 5 to 7: the CI job `environments` and its script, without the environment: which
modules it runs, what each step judges, that a failure reddens the whole and stops nothing, how the
solver is let run on a platform that is not admitted, and what is compared there. The solves
themselves are the job's.
"""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO_ROOT, load_json
from m03_fixture_compare import fixture_differences, measurement_differences, of_this_platform

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import environments_leg as leg_script  # noqa: E402

from openflowsheet.environments import new_record  # noqa: E402

WORKFLOW = yaml.safe_load((REPO_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
JOB: dict[str, Any] = WORKFLOW["jobs"]["environments"]
UNADMITTED = REPO_ROOT / "scripts" / "unadmitted"
REPORTS = REPO_ROOT / "tests" / "fixtures" / "schemas" / "optimization_report" / "valid"
NLP_MARK = re.compile(r"^(pytestmark = |@)pytest\.mark\.nlp", re.MULTILINE)
WINDOWS, AARCH64 = "windows-x86_64", "linux-aarch64"


@pytest.fixture
def leg(tmp_path: Path) -> leg_script.Leg:
    (tmp_path / "r").mkdir()
    return leg_script.Leg(tmp_path / "w", tmp_path / "r", WINDOWS)


# -- the job --------------------------------------------------------------------------------------


def test_the_leg_runs_every_marked_module_but_m05s() -> None:
    marked = {
        path.stem
        for path in (REPO_ROOT / "tests").glob("test_*.py")
        if not path.stem.startswith("test_m05_")
        and NLP_MARK.search(path.read_text(encoding="utf-8"))
    }
    assert sorted(leg_script.MODULES) == sorted(marked)


def test_the_job_runs_each_step_of_the_script_once_whatever_the_others_did() -> None:
    calls = [step for step in JOB["steps"] if "environments_leg.py" in step.get("run", "")]
    assert [step["run"] for step in calls] == [
        f'python scripts/environments_leg.py {name} --work "$RUNNER_TEMP/e" '
        "--report environments-report"
        for name in leg_script.STEPS
    ]
    assert {step["if"] for step in calls} == {"${{ !cancelled() }}"}
    assert not any("continue-on-error" in step for step in JOB["steps"])
    upload = JOB["steps"][-1]
    assert (upload["if"], upload["with"]["path"]) == ("always()", "environments-report/")


def test_the_job_has_three_legs_of_45_minutes() -> None:
    assert JOB["strategy"]["matrix"]["runner"] == [
        "ubuntu-24.04-arm",
        "windows-latest",
        "macos-latest",
    ]
    assert (JOB["timeout-minutes"], JOB["strategy"]["fail-fast"]) == (45, False)


# -- the script -----------------------------------------------------------------------------------


def _run_all(tmp_path: Path) -> int:
    return leg_script.main(["all", "--work", str(tmp_path / "w"), "--report", str(tmp_path / "r")])


@pytest.mark.parametrize("broken", leg_script.STEPS)
@pytest.mark.parametrize("raises", [False, True])
def test_a_failure_in_one_step_reddens_the_whole_and_the_later_steps_run(
    broken: str, raises: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran = []

    def step(name: str) -> Any:
        def judged(leg: leg_script.Leg) -> list[str]:
            ran.append(name)
            if name == broken and raises:
                raise OSError("injected")
            return ["injected"] if name == broken else []

        return judged

    monkeypatch.setattr(leg_script, "STEPS", {name: step(name) for name in leg_script.STEPS})
    assert _run_all(tmp_path) == 1
    assert ran == list(leg_script.STEPS)
    for name in ran:
        verdict = (tmp_path / "r" / f"{name}.txt").read_text(encoding="utf-8")
        assert ("FAILED" in verdict, "injected" in verdict) == (name == broken, name == broken)


def test_a_command_that_fails_in_a_step_is_that_steps_problem(
    leg: leg_script.Leg, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(leg_script, "call", lambda *arguments, **options: 1)
    for name, step in leg_script.STEPS.items():
        assert step(leg), name


def test_a_command_that_hangs_is_ended_and_its_output_kept(leg: leg_script.Leg) -> None:
    code = "import sys, time; print('begun', flush=True); time.sleep(60)"
    command = [sys.executable, "-c", code]
    status = leg_script.call(leg, "hang", command, seconds=8, environ=os.environ)
    assert status == leg_script.TIMED_OUT
    assert "begun" in (leg.report / "logs" / "hang.log").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("suite", "problems"),
    [
        ('tests="3" failures="0" errors="0" skipped="0"', []),
        ('tests="3" failures="1" errors="0" skipped="0"', ["1 failures"]),
        ('tests="3" failures="0" errors="2" skipped="1"', ["2 errors", "1 skipped"]),
        ('tests="0" failures="0" errors="0" skipped="0"', ["no test ran"]),
        (None, ["no JUnit file: FileNotFoundError"]),
        ("", ["no JUnit file: ParseError"]),
    ],
)
def test_what_a_junit_file_is_judged_by(
    suite: str | None, problems: list[str], tmp_path: Path
) -> None:
    path = tmp_path / "junit.xml"
    if suite is not None:
        path.write_text(f"<testsuites><testsuite {suite}/></testsuites>" if suite else "")
    assert leg_script.junit_problems(path) == problems


def test_two_runs_differ_by_one_last_bit_and_not_by_their_wall_times() -> None:
    first = {"starts": [{"x": 0.1, "wall_time_s": 1.0, "active": []}], "status": "A"}
    other = copy.deepcopy(first)
    other["starts"][0]["wall_time_s"] = 2.0  # type: ignore[index]
    assert leg_script.run_differences(first, other) == []
    other["starts"][0]["x"] = 0.1 + 2**-56  # type: ignore[index]
    (found,) = leg_script.run_differences(first, other)
    assert found.startswith("report.starts.0.x: 0.1 against 0.1000000000000000")
    assert leg_script.run_differences({"a": []}, {"a": {}}) == ["report.a: [] against {}"]


def test_the_variables_of_the_environments_interpreters(leg: leg_script.Leg) -> None:
    given = {"PATH": "rest", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "KEPT": "yes"}
    given |= {"PYTHONPATH": "elsewhere", "PYTEST_ADDOPTS": "-x", "pythonLocation": "tools"}
    found = leg_script.nlp_variables(leg, given)
    assert not found.keys() & {
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "PYTEST_ADDOPTS",
        "pythonLocation",
    }
    assert (found["OMP_NUM_THREADS"], found["PYTHONNOUSERSITE"], found["KEPT"]) == ("1", "1", "yes")
    assert "elsewhere" not in found["PYTHONPATH"]
    folders = found["PATH"].split(";")
    assert folders[-1] == "rest" and folders[0] == str(leg.prefix)
    assert str(leg.prefix / "Library/bin") in folders
    assert leg_script.nlp_variables(leg, given, activated=False)["PATH"] == "rest"
    other = leg_script.Leg(leg.work, leg.report, "macos-arm64")
    assert leg_script.nlp_variables(other, given)["PATH"] == "rest"


# -- the solver on a platform that is not admitted ------------------------------------------------

_ASK = """
import json, sys
from openflowsheet import _platform
_platform.platform_id = lambda: sys.argv[1]
from openflowsheet.studies.nlp import closure
closure.importlib.util.find_spec = lambda name: object()
closure._record_problem = lambda: json.loads(sys.argv[2])
solver = closure.audited_solver()
print(json.dumps([solver.available, solver.detail]))
"""


def _ask(platform_id: str, *folders: Path, problems: tuple[str, ...] = ()) -> tuple[bool, str]:
    path = os.pathsep.join(str(folder) for folder in (REPO_ROOT / "src", *folders))
    done = subprocess.run(
        [sys.executable, "-c", _ASK, platform_id, json.dumps(problems)],
        env={**os.environ, "PYTHONPATH": path},
        capture_output=True,
        text=True,
        check=True,
    )
    available, detail = json.loads(done.stdout)
    return available, detail


def test_the_jobs_folder_lets_the_solver_run_and_the_report_says_so() -> None:
    refused, admitted = _ask(AARCH64), _ask(AARCH64, UNADMITTED)
    assert not refused[0] and f"the platform {AARCH64} is not audited" in refused[1]
    assert admitted[0]
    assert f"(G-A10; NOT ADMITTED: {AARCH64}, solved by the CI job `environments`" in admitted[1]


def test_the_jobs_folder_changes_nothing_on_an_admitted_platform() -> None:
    plain = _ask("linux-x86_64")
    assert plain == (True, "audited by docs/m03-ipopt-audit.md (G-A10)")
    assert _ask("linux-x86_64", UNADMITTED) == plain


def test_the_jobs_folder_waives_no_other_condition() -> None:
    available, detail = _ask(AARCH64, UNADMITTED, problems=("no environment record",))
    assert not available and "no environment record" in detail


def test_nothing_in_the_package_or_another_workflow_names_the_folder() -> None:
    package = [p for p in (REPO_ROOT / "src").rglob("*") if p.suffix in (".py", ".toml", ".json")]
    workflows = [p for p in (REPO_ROOT / ".github").rglob("*.yml") if p.name != "ci.yml"]
    for path in [*package, *workflows, REPO_ROOT / "pyproject.toml"]:
        text = path.read_text(encoding="utf-8")
        assert "scripts/unadmitted" not in text and "sitecustomize" not in text, path


# -- what is compared on another platform ---------------------------------------------------------


def _elsewhere(name: str) -> tuple[Any, Any]:
    """A committed report, and the same one as another platform's environment would write it."""
    committed = load_json(REPORTS / name)
    emitted = copy.deepcopy(committed)
    solver = emitted["solver"]
    solver["pyomo"] = None
    solver["environment"]["environment_record"] = new_record("nlp", WINDOWS, "none")
    solver["environment"]["openmp"] = [
        {"library": "libomp.dll", "max_threads": 1},
        {"library": "vcomp140.dll", "max_threads": 1},
    ]
    return emitted, committed


def _found(emitted: Any, committed: Any, platform_id: str = WINDOWS) -> list[str]:
    return fixture_differences(*of_this_platform(emitted, committed, platform_id))


def test_the_counts_of_an_unverified_start_are_not_compared_on_another_platform() -> None:
    emitted, committed = _elsewhere("nlp_inf_solved.json")
    emitted["starts"][0]["iterations"] += 7
    emitted["starts"][1]["evaluations"]["residual_calls"] += 40
    assert _found(emitted, committed) == []
    assert _found(emitted, committed, "linux-x86_64") != []
    emitted["starts"][0]["ipopt_final"]["primal_infeasibility"] *= 1.001
    assert _found(emitted, committed) != []


def test_the_counts_of_a_verified_start_are_compared_everywhere() -> None:
    emitted, committed = _elsewhere("nlp_1_solved.json")
    assert _found(emitted, committed) == []
    emitted["starts"][0]["iterations"] += 1
    assert any("iterations" in line for line in _found(emitted, committed))


@pytest.mark.parametrize("name", ["nlp_1_solved.json", "nlp_inf_solved.json"])
def test_a_changed_classification_is_seen_on_another_platform(name: str) -> None:
    emitted, committed = _elsewhere(name)
    emitted["starts"][0]["classification"] = "SOLVER_FAILED"
    assert any("classification" in line for line in _found(emitted, committed))


def _measured(ratio: float, start: int, platform_id: str = WINDOWS) -> list[str]:
    committed = load_json(REPO_ROOT / "benchmarks" / "m03" / "nlp-measurements.json")
    emitted = copy.deepcopy(committed)
    emitted["q_f2"]["closest"] |= {"ratio": ratio, "start": start}
    return measurement_differences(*of_this_platform(emitted, committed, platform_id))


def test_the_closest_start_is_left_out_only_where_the_smallest_margins_agree() -> None:
    recorded = 85.89934592
    assert _measured(recorded, 2) == []
    assert _measured(recorded, 2, "linux-x86_64") == ["<root>.q_f2.closest.start: 2 against 1"]
    assert _measured(recorded * (1 + 1e-6), 2) == ["<root>.q_f2.closest.start: 2 against 1"]


def test_a_module_that_replays_has_every_thread_variable_set(
    leg: leg_script.Leg, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0007 F4 and Amendment 3: without all three no replay is exact, and off the registered
    platforms none is made."""
    seen: dict[str, Any] = {}

    def call(leg: Any, log: str, command: Any, *, seconds: float, environ: Any) -> int:
        seen[log] = {name: environ.get(name) for name in leg_script.THREAD_VARIABLES}
        return 0

    monkeypatch.setattr(leg_script, "call", call)
    for module in leg_script.MODULES:
        leg_script.run_module(leg, module)
    pinned = {name for name, variables in seen.items() if None not in variables.values()}
    replaying = {
        module
        for module in leg_script.MODULES
        if re.search(
            r"rerun=True", (REPO_ROOT / "tests" / f"{module}.py").read_text(encoding="utf-8")
        )
    }
    assert pinned == leg_script.REPLAYS == replaying
    assert all(variables["OMP_NUM_THREADS"] == "1" for variables in seen.values())


def test_the_documents_a_test_compared_are_in_the_report(
    leg: leg_script.Leg, monkeypatch: pytest.MonkeyPatch
) -> None:
    def call(leg: Any, log: str, command: Any, **options: Any) -> int:
        made = leg.work / "t" / "3" / "test_x0" / leg_script.EMITTED
        made.mkdir(parents=True)
        (made / "nlp_1_solved.json").write_text("{}", encoding="utf-8")
        return 1

    monkeypatch.setattr(leg_script, "call", call)
    leg_script.run_module(leg, leg_script.MODULES[3])
    assert (leg.report / leg_script.EMITTED / "nlp_1_solved.json").is_file()


def test_ipopts_log_may_change_nothing(
    leg: leg_script.Leg, monkeypatch: pytest.MonkeyPatch
) -> None:
    def solved(leg: Any, name: str, problem: str, *log: Path) -> Any:
        return {"starts": [{"wall_time_s": len(name), "objective": 1.0 + len(log)}]}, []

    monkeypatch.setattr(leg_script, "_solved", solved)
    (problem,) = leg_script._infeasible(leg)
    assert "objective: 1.0 against 2.0" in problem


def test_the_environment_of_another_platform_is_its_locks_on_one_thread() -> None:
    emitted, committed = _elsewhere("nlp_1_solved.json")
    emitted["solver"]["environment"]["openmp"][1]["max_threads"] = 4
    assert _found(emitted, committed) != []
    emitted, committed = _elsewhere("nlp_1_solved.json")
    emitted["solver"]["environment"]["environment_record"]["locks"]["nlp.pip.lock"] = "0" * 64
    assert _found(emitted, committed) != []


def test_on_linux_x86_64_the_documents_are_compared_as_they_are() -> None:
    emitted, committed = _elsewhere("nlp_1_solved.json")
    mine, theirs = of_this_platform(emitted, committed, "linux-x86_64")
    assert mine is emitted and theirs is committed
