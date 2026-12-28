"""X07B-9 in the default suite, which never runs the reactor (`docs/design/X07b-c1-windows.md`
sections 5 and 7): the form of each committed platform record and its gates computed again, what
each gate refuses, that a failed step hides nothing and stops nothing, and the job's calls.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO_ROOT, load_json

sys.path.insert(0, str(REPO_ROOT))
from benchmarks.m02 import reactor_platform as script  # noqa: E402
from benchmarks.m02 import reactor_platform_env as leg_env  # noqa: E402
from benchmarks.m02 import reactor_platform_gates as gates  # noqa: E402
from openflowsheet.adapters import variants  # noqa: E402
from openflowsheet.adapters.experiments import backends  # noqa: E402
from openflowsheet.adapters.external import launcher, protocol  # noqa: E402
from openflowsheet.adapters.pymrm import env  # noqa: E402
from openflowsheet.canonical import document_sha256  # noqa: E402

RECORDS = sorted((REPO_ROOT / "benchmarks" / "m02").glob("reactor-platform-*.json"))
LINUX: dict[str, Any] = load_json(
    REPO_ROOT / "benchmarks" / "m02" / "reactor-platform-linux-x86_64.json"
)
WORKFLOW = yaml.safe_load((REPO_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
JOB: dict[str, Any] = WORKFLOW["jobs"]["reactor"]
GATES = ("E1", "E2", "R1", "R2", "R3", "R4")


# -- the committed records ------------------------------------------------------------------------


@pytest.mark.parametrize("path", RECORDS, ids=lambda path: path.stem)
def test_a_record_is_a_measurement_of_the_registered_variant(path: Path) -> None:
    record = load_json(path)
    variant = variants.registered_variant(gates.VARIANT_ID)
    assert (record["record"], record["judged"]) == ("x07b-reactor-platform", False)
    assert record["variant"] == {"variant_id": variant.variant_id, "sha256": variant.sha256}
    assert path.stem == f"reactor-platform-{record['facts']['platform_id']}"
    assert list(record["points"]["runs"]) == list(gates.reference_points())
    assert len(record["handshakes"]["runs"]) == gates.HANDSHAKES
    for fingerprint in record["handshakes"]["fingerprints"]:
        assert fingerprint["runner_sha256"] == variant.evaluation["runner_sha256"]
        assert fingerprint["lock_sha256"] == gates.reference_hashes()["lock"]
        assert document_sha256(fingerprint) in record["gates"]["E2"]["fingerprints"]
    assert record["gates"] == gates.gates(record)
    # The file's name registers the platform, so a committed record that missed a gate would too.
    assert all(gate["met"] is True for gate in record["gates"].values())


def test_the_profile_is_registered_where_a_record_was_made() -> None:
    measured = {path.stem.removeprefix("reactor-platform-") for path in RECORDS}
    assert measured == launcher.REGISTERED_PLATFORM_IDS


def test_the_reference_machines_record_equals_the_stored_results_bitwise() -> None:
    computed = gates.gates(LINUX)
    assert {name: computed[name]["met"] for name in GATES} == dict.fromkeys(GATES, True)
    assert set(computed["R3"]["bitwise_equal"].values()) == {True}


def test_the_ten_points_have_stored_answers_and_the_four_hashes_their_pins() -> None:
    stored = gates.reference_points()
    assert len(stored) == 10
    assert [len(stored[label]["continuation"]["path_T_K"]) for label in gates.CONTINUATION] == [
        1,
        4,
    ]
    assert {name: value[:8] for name, value in gates.reference_hashes().items()} == {
        "export_tree": "c51b4734",
        "database": "74cb058c",
        "licence": "795d48d7",
        "lock": "032a050c",
    }


# -- what each gate refuses -----------------------------------------------------------------------


def _point(record: dict[str, Any], label: str) -> dict[str, Any]:
    point: dict[str, Any] = record["points"]["runs"][label]
    return point


def _scaled_flow(record: dict[str, Any], factor: float) -> None:
    _point(record, "boundary T_in 653.15")["tube_outlet"]["flows"][2] *= factor


def _other_bit(record: dict[str, Any], label: str) -> None:
    _point(record, label)["outlet_hex"][0] = (0.5).hex()


REFUSED: dict[str, tuple[str, Callable[[dict[str, Any]], Any]]] = {
    "a failed build": ("E1", lambda r: r["build"].update(exit=1)),
    "another export tree": ("E1", lambda r: r["build"]["hashes"].update(export_tree="0" * 64)),
    "a difference after the runs": ("E1", lambda r: r["verify-after"].update(exit=1)),
    "a slow handshake": ("E2", lambda r: r["handshakes"]["runs"][3].update(wall_s=60.1)),
    "a second fingerprint": (
        "E2",
        lambda r: r["handshakes"]["runs"][3].update(fingerprint_sha256="0" * 64),
    ),
    "nineteen handshakes": ("E2", lambda r: r["handshakes"]["runs"].pop()),
    "a refused solve": ("R1", lambda r: _point(r, gates.NOMINAL).update(stage="S3")),
    "an element defect": (
        "R1",
        lambda r: _point(r, "boundary i14").update(element_defect_max=1.1e-7),
    ),
    "a pressure drop": ("R1", lambda r: _point(r, "boundary i14").update(dP_over_P=-1.1e-3)),
    "a bit of the backflow switch": ("R1", lambda r: _other_bit(r, gates.BACKFLOW)),
    "a bit between two runs": ("R2", lambda r: _other_bit(r, gates.REPEATS[1])),
    "a flow 2e-6 away": ("R3", lambda r: _scaled_flow(r, 1.0 + 2e-6)),
    "a T_out 2e-6 away": (
        "R3",
        lambda r: _point(r, "boundary T_in 653.15")["tube_outlet"].update(
            temperature=_point(r, "boundary T_in 653.15")["tube_outlet"]["temperature"]
            * (1.0 + 2e-6)
        ),
    ),
    "another path": (
        "R4",
        lambda r: _point(r, "boundary i14")["continuation"]["path_T_K"].pop(),
    ),
    "an envelope that is not ok": (
        "R4",
        lambda r: _point(r, "boundary i28").update(envelope_status="refused"),
    ),
}


@pytest.mark.parametrize("case", REFUSED)
def test_a_gate_is_not_met_past_its_criterion(case: str) -> None:
    name, change = REFUSED[case]
    record = copy.deepcopy(LINUX)
    change(record)
    assert gates.gates(record)[name]["met"] is False


def test_a_flow_inside_the_band_meets_r3_and_is_not_called_bitwise() -> None:
    record = copy.deepcopy(LINUX)
    _scaled_flow(record, 1.0 + 5e-7)
    point = _point(record, "boundary T_in 653.15")
    point["outlet_hex"] = gates.outlet_hex(point["tube_outlet"])
    measured = gates.gates(record)["R3"]
    assert measured["met"] is True and measured["bitwise_equal"]["boundary T_in 653.15"] is False


@pytest.mark.parametrize("missing", ["build", "verify-after", "handshakes", "points"])
def test_a_step_that_did_not_run_meets_no_gate(missing: str) -> None:
    record = {name: value for name, value in LINUX.items() if name != missing}
    lost = {"build": ["E1"], "verify-after": ["E1"], "handshakes": ["E2"]}.get(
        missing, ["R1", "R2", "R3", "R4"]
    )
    computed = gates.gates(record)
    assert [name for name in GATES if computed[name]["met"] is not True] == lost
    assert all(computed[name]["met"] is None for name in lost)


# -- a failure hides nothing and stops nothing ----------------------------------------------------


def _main(tmp_path: Path, step: str) -> tuple[int, dict[str, Any]]:
    report = tmp_path / "r"
    status = script.main([step, "--work", str(tmp_path / "w"), "--report", str(report)])
    (path,) = report.glob("reactor-platform-*.json")
    return status, load_json(path)


@pytest.mark.parametrize("raises", [False, True])
@pytest.mark.parametrize("broken", script.STEPS)
def test_a_failed_step_reddens_the_whole_and_the_later_steps_run(
    broken: str, raises: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran = []

    def step(name: str) -> Any:
        def judged(leg: Any, entry: dict[str, Any]) -> bool:
            ran.append(name)
            if name == broken and raises:
                raise OSError("injected")
            return name != broken

        return judged

    monkeypatch.setattr(script, "STEPS", {name: step(name) for name in script.STEPS})
    status, record = _main(tmp_path, "all")
    assert (status, ran) == (1, list(script.STEPS))
    key = "gates" if broken == "report" else broken
    assert ("injected" in record[key].get("error", "")) is raises


def test_a_build_that_fails_leaves_its_whole_error_and_the_partial_builds_facts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    whole = "first line\n" + "x" * 5000 + "\nlast line"

    def main(arguments: list[str]) -> int:
        stage = tmp_path / "w" / "x" / ".partial-12345678"
        (stage / env.EXPORT_DIR / "a").mkdir(parents=True)
        (stage / env.EXPORT_DIR / "a" / "file").write_text("1")
        try:
            env._run([sys.executable, "-c", f"import sys; sys.exit({whole!r})"])
        except env.EnvironmentBuildError as error:
            print(f"build refused: {error}", file=sys.stderr)
        env._remove(stage)
        return 1

    monkeypatch.setattr(env, "main", main)
    status, record = _main(tmp_path, "build")
    built = record["build"]
    assert (status, built["exit"], len(built["commands"])) == (1, 1, 1)
    assert built["commands"][0]["stderr"].splitlines() == whole.splitlines()
    assert built["stderr"][-1] == "last line" and "last line" in capsys.readouterr().out
    assert built["longest_path"]["relative"] == len("export/a/file")
    assert len(built["hashes"]["export_tree"]) == 64 and built["hashes"]["lock"] is None
    assert built["hashes_differ"] == list(gates.HASHES)
    assert not list((tmp_path / "w" / "x").iterdir())


def test_after_a_failed_install_every_pin_that_fails_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lock = env.packaged_lock().read_text(encoding="utf-8")
    (tmp_path / env.LOCK_FILE).write_text(lock, encoding="utf-8")
    tried = []

    def install(python: Path, *arguments: str) -> str:
        pin = Path(arguments[-1]).read_text(encoding="utf-8")
        tried.append(pin)
        if pin.startswith(("numba==", "scipy==")):
            raise env.EnvironmentBuildError("pip exited 1: no wheel")
        return ""

    monkeypatch.setattr(env, "_run_python", install)
    answer = leg_env.install_one_by_one(tmp_path, tmp_path)
    assert (answer["tried"], answer["of"], len(env.locked_versions(lock))) == (85, 85, 85)
    assert [name.partition("==")[0] for name in answer["refused"]] == ["numba", "scipy"]
    assert set(answer["refused"].values()) == {"1: no wheel"}
    assert "".join(tried).count("--hash=sha256:") == lock.count("--hash=sha256:")


def test_two_failed_handshakes_end_the_step_with_the_childs_words(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    allowed = []

    def launch(
        program: Any, request: Any, directory: Path, limits: launcher.Limits, **options: Any
    ) -> launcher.LaunchResult:
        allowed.append(limits.timeout_s)
        directory.mkdir(parents=True)
        (directory / protocol.STDERR_FILE).write_text("ImportError: DLL load failed")
        return launcher.LaunchResult("crashed", 1, None, "crashed: exit 1", wall_s=0.5)

    monkeypatch.setattr(launcher, "launch", launch)
    status, record = _main(tmp_path, "handshakes")
    runs = record["handshakes"]["runs"]
    assert (status, len(runs), "stopped" in record["handshakes"]) == (1, 2, True)
    assert runs[0]["stderr"] == "ImportError: DLL load failed"
    assert (runs[0]["message"], runs[0]["fingerprint_sha256"]) == ("crashed: exit 1", None)
    assert allowed == [script.HANDSHAKE_LIMIT_S] * 2
    status, record = _main(tmp_path, "points")
    assert status == 1 and list(record["points"]["runs"]) == [gates.NOMINAL]
    (failed,) = record["points"]["runs"][gates.NOMINAL]["failed_launches"]
    assert failed["stderr"] == "ImportError: DLL load failed"
    assert backends.launch is not launch  # the program's own is back


# -- the job --------------------------------------------------------------------------------------


def test_the_job_makes_one_call_per_step_whatever_the_others_did() -> None:
    calls = [step for step in JOB["steps"] if "reactor_platform.py" in step.get("run", "")]
    assert [step["run"] for step in calls] == [
        f'python benchmarks/m02/reactor_platform.py {name} --work "$RUNNER_TEMP/r" '
        "--report reactor-record"
        for name in script.STEPS
    ]
    judged = [step for step in JOB["steps"] if "pytest" in step.get("run", "")]
    for step in [*calls, *judged]:
        assert step["if"] == "${{ !cancelled() }}" and 0 < step["timeout-minutes"] <= 45
    assert not any("continue-on-error" in step for step in JOB["steps"])
    upload = JOB["steps"][-1]
    assert (upload["if"], upload["with"]["path"]) == ("always()", "reactor-record/")
    assert (JOB["timeout-minutes"], JOB["strategy"]["fail-fast"]) == (75, False)


def test_the_script_starts_from_a_checkout_without_a_path() -> None:
    command = [sys.executable, "-I", "benchmarks/m02/reactor_platform.py", "--help"]
    ended = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True, timeout=120)
    assert ended.returncode == 0, ended.stderr
    assert json.dumps(list(script.STEPS)[0]).strip('"') in ended.stdout
