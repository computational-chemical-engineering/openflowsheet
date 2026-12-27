"""X07b sections 5 to 7: the CI job `environments` and its script, without the environment: which
modules it runs, what each step judges, that a failure reddens the whole and stops nothing, how the
solver is let run on a platform that is not admitted, and what is compared there. The solves
themselves are the job's.
"""

from __future__ import annotations

import copy
import json
import math
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO_ROOT, load_json
from m03_fixture_compare import (
    NLP_1,
    NLP_INF,
    NLP_INF_START,
    Machine,
    fixture_differences,
    of_this_machine,
)
from m03_nlp_assertions import C_P, closed_forms, fixture_problems, measurement_problems
from m03_support import number, reference

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import environments_leg as leg_script  # noqa: E402

from openflowsheet.environments import new_record  # noqa: E402

WORKFLOW = yaml.safe_load((REPO_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
JOB: dict[str, Any] = WORKFLOW["jobs"]["environments"]
UNADMITTED = REPO_ROOT / "scripts" / "unadmitted"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "schemas"
NLP_MARK = re.compile(r"^(pytestmark = |@)pytest\.mark\.nlp", re.MULTILINE)
WINDOWS, AARCH64, MACOS = "windows-x86_64", "linux-aarch64", "macos-arm64"
#: Not admitted: no lock is made for it.
REFUSED = "macos-x86_64"
ELSEWHERE = Machine(WINDOWS, {"openblas.dll": "Zen"})
RECORDED = Machine("linux-x86_64", {"libopenblas.so": "Zen", "libscipy_openblas.so": "Haswell"})
OTHER_KERNEL = Machine("linux-x86_64", {"libopenblas.so": "Nehalem"})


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
    assert (JOB["timeout-minutes"], JOB["strategy"]["fail-fast"]) == (75, False)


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


@pytest.mark.parametrize("platform_id", ["linux-x86_64", AARCH64, MACOS, WINDOWS])
def test_the_nlp_step_leaves_one_test_out_off_linux_and_it_exists(
    platform_id: str, leg: leg_script.Leg, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands: list[list[str]] = []

    def call(leg: Any, log: str, command: Any, **options: Any) -> int:
        commands.append([str(word) for word in command])
        return 0

    monkeypatch.setattr(leg_script, "call", call)
    leg_script.tests(leg_script.Leg(leg.work, leg.report, platform_id))
    assert len(commands) == len(leg_script.MODULES)
    node = leg_script.LINUX_NLP_ONLY
    module, name = node.split("::")
    found = [
        (command[-1], word) for command in commands for word in command if "--deselect" in word
    ]
    linux = platform_id.startswith("linux-")
    assert found == ([] if linux else [(module, f"--deselect={node}")])
    assert f"\ndef {name}(" in (REPO_ROOT / module).read_text(encoding="utf-8")


# -- CoolProp and `lca` (G7) ----------------------------------------------------------------------


@pytest.mark.parametrize("name", ["coolprop", "lca"])
@pytest.mark.parametrize(
    ("suite", "problem"),
    [
        ('tests="3" failures="0" errors="0" skipped="0"', None),
        ('tests="3" failures="0" errors="0" skipped="1"', "1 skipped"),
        ('tests="3" failures="1" errors="0" skipped="0"', "1 failures"),
    ],
)
def test_a_skip_or_a_failure_fails_the_coolprop_and_the_lca_step(
    name: str,
    suite: str,
    problem: str | None,
    leg: leg_script.Leg,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def call(leg: Any, log: str, command: Any, **options: Any) -> int:
        for word in map(str, command):
            if word.startswith("--junitxml="):
                junit = Path(word.removeprefix("--junitxml="))
                junit.write_text(f"<testsuites><testsuite {suite}/></testsuites>", encoding="utf-8")
        return 0

    monkeypatch.setattr(leg_script, "call", call)
    found = leg_script.STEPS[name](leg)
    if problem is None:
        assert found == []
    else:
        assert found and all(line.endswith(f": {problem}") for line in found)
    assert len(found) in (0, 1 if name == "lca" else len(leg_script.COOLPROP_MODULES) - 1)


def test_coolprop_has_a_venv_of_its_own_and_is_required_there(
    leg: leg_script.Leg, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands: dict[str, list[str]] = {}
    seen: dict[str, str] = {}

    def call(leg: Any, log: str, command: Any, *, seconds: float, environ: Any) -> int:
        commands[log] = [str(word) for word in command]
        seen.update(environ)
        return 0

    monkeypatch.setattr(leg_script, "call", call)
    leg_script.coolprop(leg)
    assert list(commands)[:4] == [
        "coolprop-venv",
        "coolprop-windows-lock",
        "coolprop-base-lock",
        "coolprop-lock",
    ]
    assert commands["coolprop-venv"][-1] == str(leg.work / "coolprop") != str(leg.prefix)
    assert commands["coolprop-lock"][-3:] == [
        "--require-hashes",
        "-r",
        str(REPO_ROOT / "requirements-coolprop.lock"),
    ]
    modules, left_out = leg_script.coolprop_selection(WINDOWS)
    run = [command for command in commands.values() if "pytest" in command]
    assert sorted(command[-1] for command in run) == sorted(modules)
    assert all(f"--deselect={node}" in command for command in run for node in left_out)
    assert seen["OPENFLOWSHEET_REQUIRE_COOLPROP"] == "1"
    assert all(seen[name] == "1" for name in leg_script.THREAD_VARIABLES)


#: How a test module skips without CoolProp, and the modules that do it another way, or that look
#: for CoolProp and do not skip without it.
COOLPROP_SKIP = re.compile(
    r"require_coolprop\(|importorskip\([\"']CoolProp|needs_coolprop\b|COOLPROP_AVAILABLE"
    r"|find_spec\([\"']CoolProp[\"']\) is (not )?None"
)
SKIPS_ANOTHER_WAY = {"tests/f6/test_equivalence_run.py", "tests/test_doc_examples.py"}
RUNS_WITHOUT_IT = {"tests/test_s10_records.py", "tests/test_st_cli.py"}


def test_the_leg_runs_every_module_that_skips_without_coolprop() -> None:
    skipping = {
        path.relative_to(REPO_ROOT).as_posix()
        for path in (REPO_ROOT / "tests").rglob("test_*.py")
        if path != Path(__file__) and COOLPROP_SKIP.search(path.read_text(encoding="utf-8"))
    }
    assert set(leg_script.COOLPROP_MODULES) == skipping - RUNS_WITHOUT_IT | SKIPS_ANOTHER_WAY
    assert len(leg_script.COOLPROP_MODULES) == len(set(leg_script.COOLPROP_MODULES))


@pytest.mark.parametrize("platform_id", ["linux-x86_64", AARCH64, MACOS, WINDOWS])
def test_what_the_coolprop_step_leaves_out_exists(platform_id: str) -> None:
    modules, left_out = leg_script.coolprop_selection(platform_id)
    assert (leg_script.BITWISE_MODULE in modules) == platform_id.startswith("linux-")
    assert (leg_script.LINUX_BITS_ONLY in left_out) != platform_id.startswith("linux-")
    assert (leg_script.X86_64_ONLY in left_out) == (platform_id != "linux-x86_64")
    for node in left_out:
        module, name = node.split("::")
        assert module in modules
        assert f"def {name}(" in (REPO_ROOT / module).read_text(encoding="utf-8"), node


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
    refused, admitted = _ask(REFUSED), _ask(REFUSED, UNADMITTED)
    assert not refused[0] and f"the platform {REFUSED} is not audited" in refused[1]
    assert admitted[0]
    assert f"(G-A10; NOT ADMITTED: {REFUSED}, solved by the CI job `environments`" in admitted[1]


@pytest.mark.parametrize("platform_id", ["linux-x86_64", AARCH64, MACOS, WINDOWS])
def test_the_jobs_folder_changes_nothing_on_an_admitted_platform(platform_id: str) -> None:
    plain = _ask(platform_id)
    assert plain == (True, "audited by docs/m03-ipopt-audit.md (G-A10)")
    assert _ask(platform_id, UNADMITTED) == plain


def test_every_admitted_platform_has_its_inventory_and_its_check() -> None:
    from openflowsheet.studies.nlp.closure import AUDITED_PLATFORMS

    checks = (REPO_ROOT / "scripts" / "generator_checks.yaml").read_text(encoding="utf-8")
    for platform_id in AUDITED_PLATFORMS:
        assert (REPO_ROOT / f"benchmarks/x07b/nlp-inventory-{platform_id}.json").is_file()
        assert f'"--recorded", {platform_id}]' in checks


def test_the_jobs_folder_waives_no_other_condition() -> None:
    available, detail = _ask(REFUSED, UNADMITTED, problems=("no environment record",))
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
    committed = load_json(FIXTURES / name)
    emitted = copy.deepcopy(committed)
    solver = emitted["solver"]
    solver["pyomo"] = None
    solver["environment"]["environment_record"] = new_record("nlp", WINDOWS, "none")
    solver["environment"]["openmp"] = [
        {"library": "libomp.dll", "max_threads": 1},
        {"library": "vcomp140.dll", "max_threads": 1},
    ]
    return emitted, committed


def _found(emitted: Any, committed: Any, machine: Machine = ELSEWHERE) -> list[str]:
    return fixture_differences(*of_this_machine(emitted, committed, machine))


def test_the_counts_of_an_unverified_start_are_not_compared_elsewhere() -> None:
    emitted, committed = _elsewhere(NLP_INF)
    emitted["starts"][0]["iterations"] += 7
    emitted["starts"][1]["evaluations"]["residual_calls"] += 40
    assert _found(emitted, committed) == []
    assert _found(emitted, committed, RECORDED) != []
    emitted["starts"][0]["ipopt_final"]["primal_infeasibility"] *= 1.001
    assert _found(emitted, committed) != []


def test_the_counts_of_a_verified_start_are_compared_everywhere() -> None:
    emitted, committed = _elsewhere(NLP_1)
    assert _found(emitted, committed) == []
    emitted["starts"][0]["iterations"] += 1
    assert any("iterations" in line for line in _found(emitted, committed))


@pytest.mark.parametrize("name", [NLP_1, NLP_INF])
def test_a_changed_classification_is_seen_elsewhere(name: str) -> None:
    emitted, committed = _elsewhere(name)
    emitted["starts"][0]["classification"] = "SOLVER_FAILED"
    assert any("classification" in line for line in _found(emitted, committed))


MEASUREMENTS = load_json(REPO_ROOT / "benchmarks" / "m03" / "nlp-measurements.json")
#: Q-F2 as nine runs reported it: the workstation under three kernels, and dispatches 2 and 3.
Q_F2_REPORTS = load_json(REPO_ROOT / "tests" / "fixtures" / "x07b" / "q-f2-reports.json")
PRIMAL, UNIT = "ipopt_primal_infeasibility", 2.0**-37
FAULTY = [
    "linux-x86_64, OPENBLAS_CORETYPE Nehalem",
    "linux-x86_64, OPENBLAS_CORETYPE Sandybridge",
    "windows-x86_64, dispatch 2",
]


def _q_f2_problems(q_f2: Any, name: str) -> list[str]:
    row = Q_F2_REPORTS[name]
    machine = Machine(row["platform_id"], {"openblas": row["kernel"]})
    return measurement_problems(MEASUREMENTS | {"q_f2": q_f2}, MEASUREMENTS, machine)


def _set_margin(q_f2: Any, start: int, quantity: str, value: float) -> None:
    """A measured value (of the sense `upper`) with the ratio that follows from it."""
    item = q_f2["starts"][start]["measured"][quantity]
    assert item["sense"] == "upper"
    item |= {"value": value, "ratio": item["tolerance"] / value if value else None}


def _close_again(q_f2: Any) -> None:
    """`closest` made again from the ratios as they stand, as the measuring script makes it."""
    ratio, quantity, start = min(
        (item["ratio"], quantity, index)
        for index, start in enumerate(q_f2["starts"])
        for quantity, item in start["measured"].items()
        if item["ratio"] is not None
    )
    q_f2["closest"] = {"ratio": ratio, "quantity": quantity, "start": start}


def _consistent(*values: tuple[int, str, float]) -> Callable[[Any], None]:
    def change(q_f2: Any) -> None:
        for value in values:
            _set_margin(q_f2, *value)
        _close_again(q_f2)

    return change


def _the_old_ratio_kept(q_f2: Any) -> None:
    q_f2["starts"][1]["measured"][PRIMAL]["value"] = 2e-9


def _no_ratio(value: float | None) -> Callable[[Any], None]:
    def change(q_f2: Any) -> None:
        item = q_f2["starts"][1]["measured"][PRIMAL]
        item |= {"ratio": None} | ({} if value is None else {"value": value})
        _close_again(q_f2)

    return change


def _closest(**names: Any) -> Callable[[Any], None]:
    return lambda q_f2: q_f2["closest"].update(names)


def _one_bit(q_f2: Any) -> None:
    q_f2["closest"]["ratio"] = math.nextafter(q_f2["closest"]["ratio"], math.inf)


def _another_decision(q_f2: Any) -> None:
    q_f2["starts"][0]["final_decisions"][0] *= 1 + 1e-6


RECORD_SAYS = "<root>.q_f2."


@pytest.mark.parametrize("name", FAULTY)
@pytest.mark.parametrize(
    ("change", "by"),
    [
        (_closest(start=0), "B12"),
        (_one_bit, "B12"),
        (_closest(ratio=698.0), "B12"),
        (_closest(quantity="stationarity_residual"), "B12"),
        (_consistent((1, PRIMAL, 2e-9)), "B12"),
        (_the_old_ratio_kept, "B12"),
        (_no_ratio(5e-9), "B12"),
        (_no_ratio(None), "B12"),
        (_consistent((2, "ipopt_complementarity", 5e-10)), "B13"),
        (_consistent((2, "ipopt_complementarity", 2e-11)), "B13"),
        (_consistent((0, "ipopt_dual_infeasibility", 5e-9)), "B13"),
        (lambda q_f2: q_f2.update(within_margin_factor=["start 1: x"]), "B12"),
        (_another_decision, RECORD_SAYS + "starts[0].final_decisions[0]"),
        (lambda q_f2: q_f2["starts"].pop(), RECORD_SAYS + "starts"),
    ],
    ids=[
        "a wrong start", "one bit of the ratio", "another entry's ratio", "a wrong quantity",
        "under the factor", "its old ratio kept", "5e-9 without a ratio", "a value without a ratio",
        "ratio 20 elsewhere", "ratio 500 elsewhere", "ratio 200 elsewhere", "one named within",
        "another decision", "a start missing",
    ],
)  # fmt: skip
def test_a_fault_in_q_f2s_margins_is_refused(name: str, change: Any, by: str) -> None:
    q_f2 = copy.deepcopy(Q_F2_REPORTS[name]["q_f2"])
    change(q_f2)
    assert q_f2 != Q_F2_REPORTS[name]["q_f2"]
    assert any(line.startswith(by) for line in _q_f2_problems(q_f2, name))


def test_the_second_of_two_tied_starts_is_refused() -> None:
    q_f2 = copy.deepcopy(Q_F2_REPORTS[FAULTY[0]]["q_f2"])
    assert len({start["measured"][PRIMAL]["value"] for start in q_f2["starts"][1:]}) == 1
    q_f2["closest"]["start"] = 2
    assert [line[:4] for line in _q_f2_problems(q_f2, FAULTY[0])] == ["B12:"]


@pytest.mark.parametrize("name", sorted(Q_F2_REPORTS))
def test_every_report_of_q_f2_in_hand_passes(name: str) -> None:
    assert _q_f2_problems(Q_F2_REPORTS[name]["q_f2"], name) == []


@pytest.mark.parametrize("machine", [RECORDED, OTHER_KERNEL])
def test_the_record_of_q_f2_passes_against_itself(machine: Machine) -> None:
    assert measurement_problems(MEASUREMENTS, MEASUREMENTS, machine) == []


@pytest.mark.parametrize("name", FAULTY)
@pytest.mark.parametrize("value", [UNIT, 0.0])
def test_q_f2_passes_where_the_infeasibility_is_not_the_least_margin(
    name: str, value: float
) -> None:
    q_f2 = copy.deepcopy(Q_F2_REPORTS[name]["q_f2"])
    _consistent(*((start, PRIMAL, value) for start in range(3)))(q_f2)
    closest = q_f2["closest"]
    assert (closest["quantity"], closest["start"]) == ("stationarity_residual", 0)
    assert _q_f2_problems(q_f2, name) == []


def test_on_the_recorded_class_the_names_are_the_records() -> None:
    q_f2 = Q_F2_REPORTS[FAULTY[1]]["q_f2"]
    found = measurement_problems(MEASUREMENTS | {"q_f2": q_f2}, MEASUREMENTS, RECORDED)
    assert found == ["<root>.q_f2.closest.start: 2 against 1"]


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
    emitted, committed = _elsewhere(NLP_1)
    emitted["solver"]["environment"]["openmp"][1]["max_threads"] = 4
    assert _found(emitted, committed) != []
    emitted, committed = _elsewhere(NLP_1)
    emitted["solver"]["environment"]["environment_record"]["locks"]["nlp.pip.lock"] = "0" * 64
    assert _found(emitted, committed) != []


def test_on_the_recorded_class_the_documents_are_compared_as_they_are() -> None:
    emitted, committed = _elsewhere(NLP_1)
    mine, theirs = of_this_machine(emitted, committed, RECORDED, NLP_1)
    assert mine is emitted and theirs is committed


# -- X07b ruling 1: what a run elsewhere must show, on the reports of dispatch 2 ------------------

DISPATCH: dict[str, Any] = load_json(
    REPO_ROOT / "tests" / "fixtures" / "x07b" / "environments-run-51980807230.json"
)["platforms"]


def _judged(name: str, platform_id: str, change: Callable[[Any], Any] | None = None) -> list[str]:
    """A report of that dispatch, changed, under the ruling. Its solver block is the committed
    one's: what is compared of that is tested above."""
    machine = Machine(platform_id, DISPATCH[platform_id]["openblas_kernels"])
    documents = DISPATCH[platform_id]["documents"]
    start = name == NLP_INF_START
    emitted = copy.deepcopy(documents[NLP_INF]["starts"][0] if start else documents[name])
    if not start:
        emitted["solver"] = _elsewhere(name)[0]["solver"]
        record = new_record("nlp", platform_id, "none")
        emitted["solver"]["environment"]["environment_record"] = record
    if change is not None:
        change(emitted)
    return fixture_problems(name, emitted, load_json(FIXTURES / name), machine)


@pytest.mark.parametrize("platform_id", sorted(DISPATCH))
@pytest.mark.parametrize("name", [NLP_1, NLP_INF, NLP_INF_START])
def test_the_reports_of_the_other_platforms_pass(name: str, platform_id: str) -> None:
    assert _judged(name, platform_id) == []


@pytest.mark.parametrize("name", [NLP_1, NLP_INF, NLP_INF_START])
def test_the_recorded_reports_pass_as_the_record_and_elsewhere(name: str) -> None:
    committed = load_json(FIXTURES / name)
    for machine in (RECORDED, OTHER_KERNEL):
        assert fixture_problems(name, committed, committed, machine) == []


def test_the_recorded_class_leaves_nothing_out() -> None:
    committed = load_json(FIXTURES / NLP_INF)
    emitted = copy.deepcopy(committed)
    emitted["starts"][0]["ipopt_final"]["dual_infeasibility"] *= 2.0
    emitted["starts"][1]["iterations"] += 1
    found = fixture_problems(NLP_INF, emitted, committed, RECORDED)
    assert len(found) == 2 and all(line.startswith("<root>.starts[") for line in found)
    assert fixture_problems(NLP_INF, emitted, committed, OTHER_KERNEL) == []


@pytest.mark.parametrize(
    ("platform_id", "kernels", "recorded"),
    [
        ("linux-x86_64", {"a": "Haswell"}, True),
        ("linux-x86_64", {"a": "Haswell", "b": "Zen"}, True),
        ("linux-x86_64", {"a": "Haswell", "b": "SkylakeX"}, False),
        ("linux-x86_64", {"a": "Haswell", "b": None}, False),
        ("linux-x86_64", {}, False),
        (WINDOWS, {"a": "Haswell", "b": "Zen"}, False),
    ],
)
def test_the_recorded_class_is_the_platform_and_every_kernel(
    platform_id: str, kernels: dict[str, str | None], recorded: bool
) -> None:
    expected = "recorded class" if recorded else "elsewhere"
    assert Machine(platform_id, kernels).comparison == expected


def test_an_openblas_that_names_no_kernel_is_not_passed_over(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    child = sys.modules["environments_child"]
    monkeypatch.setattr(child.ctypes, "CDLL", lambda path: object())
    paths = ["/a/libopenblas.so", "/b/libopenblas.so", "/openblas/libm.so"]
    assert child._openblas_kernels(paths) == {"libopenblas.so": None, "/b/libopenblas.so": None}


def test_the_closed_forms_are_the_references() -> None:
    """The oracle's numbers against `m03_reference.py`'s, which are computed apart from it, and the
    slope against a central difference. The largest value of NLP-INF's constraint is below zero."""
    for start in reference()["nlp"]["NLP-1"]["starts"]:
        split, flash_t = (
            number(start[name]) for name in ("U-SPLIT.split_fraction", "U-FLASH.T_spec")
        )
        constraint, objective, slope = closed_forms(split, flash_t, 0.75)
        assert constraint == pytest.approx(number(start["constraint_scaled"]), rel=0, abs=1e-15)
        assert objective == pytest.approx(number(start["objective"]), rel=1e-13)
        h = 1e-5
        ends = [closed_forms(split + step, flash_t, 0.75)[1] for step in (h, -h)]
        assert slope == pytest.approx(abs(ends[0] - ends[1]) / (2 * h), rel=1e-6)
    assert C_P == 100.0
    assert closed_forms(0.9, 366.0, 1.05)[0] == pytest.approx(-0.061648418463561272798, abs=1e-15)


SPLIT, FLASH_T = "U-SPLIT.split_fraction", "U-FLASH.T_spec"


def _set(*path: Any, to: Any = None, plus: float = 0.0, times: float = 1.0) -> Callable[[Any], Any]:
    """A fault: the member at `path` set, or moved; a V check of a start is named by its name."""

    def change(document: Any) -> None:
        box = document
        for key in path[:-1]:
            if isinstance(key, str) and re.fullmatch(r"V\d", key):
                box = next(check for check in box["checks"] if check["check"] == key)
            else:
                box = box[key]
        box[path[-1]] = box[path[-1]] * times + plus if to is None else to

    return change


def _all(*changes: Callable[[Any], Any]) -> Callable[[Any], None]:
    def change(document: Any) -> None:
        for one in changes:
            one(document)

    return change


def _ending(index: int, classification: str, status: int, iterations: int) -> Callable[[Any], None]:
    start = ("starts", index)
    return _all(
        _set(*start, "classification", to=classification),
        _set(*start, "ipopt_status", to=status),
        _set(*start, "iterations", to=iterations),
    )


def _of_start_0(document: Any) -> None:
    """Start 0 of Windows' NLP-1 is verified and has not the least objective."""
    start = copy.deepcopy(document["starts"][0])
    document["candidate"] |= {"decisions": start["final_decisions"], "checks": start["checks"]}


RECOVERY = ("V6", "constraint_values", "recovery_A")
GRADIENT = ("candidate", "kkt", "objective_gradient_scaled")
#: The ruling's table: the fault, the fixture, and how the line that refuses it begins. Each is made
#: in Windows' report, whose start 1 of NLP-INF ended at the limit.
FAULTS: dict[str, tuple[str, str, Callable[[Any], Any]]] = {
    "a verified start reported infeasible": (
        NLP_1,
        "<root>.starts[1].classification",
        _ending(1, "INFEASIBLE_REPORTED", 2, 16),
    ),
    "a verified start at the limit": (
        NLP_1,
        "<root>.starts[0].classification",
        _ending(0, "SOLVER_FAILED", -1, 500),
    ),
    "NLP-1 infeasible": (NLP_1, "<root>.status", _set("status", to="INFEASIBLE_REPORTED")),
    "NLP-INF verified": (NLP_INF, "B1", _set("status", to="KKT_POINT_VERIFIED")),
    "start 0 verified": (NLP_INF, "B2", _ending(0, "KKT_POINT_VERIFIED", 0, 145)),
    "start 0 verified by its word": (
        NLP_INF,
        "B2",
        _set("starts", 0, "classification", to="KKT_POINT_VERIFIED"),
    ),
    "start 1 verified": (
        NLP_INF,
        "B2",
        _set("starts", 1, "classification", to="KKT_POINT_VERIFIED"),
    ),
    "a candidate of NLP-INF": (NLP_INF, "B1", _set("candidate", to={"decisions": {}})),
    "a solution of NLP-INF": (NLP_INF, "B1", _set("distinct_local_solutions", to=1)),
    "stationarity claimed": (NLP_INF, "B1", _set("claims", "local_stationarity", to=True)),
    "V3 passes": (NLP_INF, "B3", _set("starts", 1, "V3", "outcome", to="pass")),
    "the candidate's active set": (NLP_1, "B8", _set("starts", 1, "V3", "active_set", to=[])),
    "the candidate's active set with a bound": (
        NLP_1,
        "B8",
        _set("starts", 1, "V3", "active_set", to=["recovery_A", f"{FLASH_T}:upper"]),
    ),
    "a verified start's active set": (
        NLP_1,
        "<root>.starts[0].checks[2].active_set",
        _set("starts", 0, "V3", "active_set", to=[]),
    ),
    "a verified start's recovery": (
        NLP_1,
        "<root>.starts[0].checks[5].constraint_values.recovery_A",
        _set("starts", 0, *RECOVERY, plus=2e-8),
    ),
    "recovery off at start 0": (
        NLP_INF,
        "B5 recovery_A, start 0",
        _set("starts", 0, *RECOVERY, plus=2e-8),
    ),
    "recovery off at start 1": (
        NLP_INF,
        "B5 recovery_A, start 1",
        _set("starts", 1, *RECOVERY, plus=2e-8),
    ),
    "recovery with 0.75": (
        NLP_INF,
        "B5 recovery_A, start 1",
        _set("starts", 1, *RECOVERY, plus=0.1),
    ),
    "T_spec 1 mK off": (
        NLP_INF,
        "B5 recovery_A, start 1",
        _set("starts", 1, "final_decisions", FLASH_T, plus=1e-3),
    ),
    "the split fraction 1e-6 off": (
        NLP_INF,
        "B5 objective, start 0",
        _set("starts", 0, "final_decisions", SPLIT, plus=1e-6),
    ),
    "the split fraction outside its box": (
        NLP_INF,
        "section 3, start 0",
        _set("starts", 0, "final_decisions", SPLIT, to=0.98),
    ),
    "V5's residual 1e-6 off": (
        NLP_INF,
        "B6",
        _set("starts", 1, "V5", "stationarity_residual_inf", times=1 + 1e-6),
    ),
    "the limit at 499": (NLP_INF, "B2", _set("starts", 1, "iterations", to=499)),
    "the verdict at 500": (NLP_INF, "B2", _set("starts", 0, "iterations", to=500)),
    "restoration failed": (NLP_INF, "B2", _set("starts", 1, "ipopt_status", to=-2)),
    "Ipopt claims success": (NLP_INF, "B2", _ending(1, "NOT_VERIFIED", 0, 500)),
    "infeasible with the limit's status": (
        NLP_INF,
        "B2",
        _set("starts", 1, "classification", to="INFEASIBLE_REPORTED"),
    ),
    "all three at the limit": (
        NLP_INF,
        "B1",
        _all(
            _ending(0, "SOLVER_FAILED", -1, 500),
            _ending(2, "SOLVER_FAILED", -1, 500),
            _set("status", to="SOLVER_FAILED"),
        ),
    ),
    "a reason against its start": (
        NLP_INF,
        "B3 start 1",
        _set("reasons", 1, "code", to="INFEASIBLE_REPORTED"),
    ),
    "a reason with another check": (
        NLP_INF,
        "B3 start 1",
        _set("reasons", 1, "detail", to="Ipopt Maximum_Iterations_Exceeded (-1); failing V2"),
    ),
    "the bound missing": (NLP_INF, "B4 start 0", _set("starts", 0, "V3", "active_set", to=[])),
    "the bound at 361.8": (
        NLP_INF,
        "B4 start 1",
        _set("starts", 1, "V3", "active_set", to=[f"{FLASH_T}:upper"]),
    ),
    "a violation of 1e-9": (
        NLP_INF,
        "B7 start 1",
        _set("starts", 1, "ipopt_final", "primal_infeasibility", to=1e-9),
    ),
    "V2's difference inside its threshold": (
        NLP_INF,
        "B7 start 0",
        _set("starts", 0, "V2", "scaled_difference_inf", to=1e-7),
    ),
    "a margin at the regime's edge": (
        NLP_INF,
        "B7 start 2",
        _set("starts", 2, "V4", "splits", 0, "margin", to=1e-3),
    ),
    "a measure that is no number": (
        NLP_INF,
        "section 3, start 2",
        _set("starts", 2, "ipopt_final", "complementarity", to=float("nan")),
    ),
    "the candidate's slope": (NLP_1, "B9", _set(*GRADIENT, 0, plus=2e-11)),
    "the candidate's gradient": (NLP_1, "B9", _set(*GRADIENT, 1, plus=1e-8)),
    "the candidate's residual": (
        NLP_1,
        "B9",
        _set("candidate", "kkt", "stationarity_residual_inf", times=1 + 1e-12),
    ),
    "a start's residual": (
        NLP_1,
        "<root>.starts[2].checks.V5.stationarity_residual_inf",
        _set("starts", 2, "V5", "stationarity_residual_inf", plus=2e-11),
    ),
    "a candidate that is no start": (
        NLP_1,
        "B8",
        _set("candidate", "decisions", SPLIT, plus=1e-12),
    ),
    "a candidate not of least objective": (NLP_1, "B8", _of_start_0),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_an_injected_fault_is_refused_by_its_assertion(fault: str) -> None:
    name, refusal, change = FAULTS[fault]
    found = _judged(name, WINDOWS, change)
    assert any(line.startswith(refusal) for line in found), found
    if fault == "a start's residual":
        assert "B10" in found[0]


# -- B11: `scripts/m03_nlp_check.sh` ---------------------------------------------------------------

_INTERPRETER = """#!/usr/bin/env bash
case "$*" in
*"-m pytest"*) [ -z "$SAID" ] || echo "$SAID" >"$M03_NLP_COMPARISON" ;;
*"-m pip"*) mkdir -p "$TOOLS" ;;
esac
"""


@pytest.mark.skipif(sys.platform != "linux", reason="the script is for the release machine, Linux")
@pytest.mark.parametrize(
    ("said", "arguments", "status", "line"),
    [
        ('recorded class: linux-x86_64 {"a": "Zen"}', [], 0, "comparison: recorded class"),
        ('elsewhere: linux-x86_64 {"a": "Nehalem"}', [], 1, "FAILED, not the recorded class"),
        ("", [], 1, "FAILED, the fixtures' test did not say"),
        ("", ["-k", "a35"], 1, "FAILED, the fixtures' test did not say"),
        ("", ["tests/test_m03_nlp_greybox.py", "-k", "a35"], 1, "FAILED, the fixtures' test"),
        ("", ["-m", "nlp or not nlp", "tests/test_e01_b_nlp.py"], 0, "comparison: none"),
    ],
)
def test_the_release_check_fails_unless_the_whole_record_was_compared(
    said: str, arguments: list[str], status: int, line: str, tmp_path: Path
) -> None:
    interpreter, cache = tmp_path / "env" / "bin" / "python", tmp_path / "cache"
    interpreter.parent.mkdir(parents=True)
    interpreter.write_text(_INTERPRETER, encoding="utf-8")
    interpreter.chmod(0o755)
    script = REPO_ROOT / "scripts" / "m03_nlp_check.sh"
    done = subprocess.run(
        ["bash", script, "--no-inventory", tmp_path / "env", cache, "--", *arguments],
        env={**os.environ, "SAID": said, "TOOLS": str(cache / "nlp-test-tools")},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, line in done.stdout) == (status, True), done.stdout + done.stderr
