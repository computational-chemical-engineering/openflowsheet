"""Line 0.8's RC item `WHEEL-L08` (`docs/briefs/REL080-line-0.8.md` D-5, WL-1 to WL-7).

`scripts/wheel_l08.py`'s judgement on real probe documents: the checkout's, and those of a copy of
its `src/openflowsheet` (links followed) in an environment of its own, run with `-I` from an empty
folder. That copy has no `benchmarks/` beside it, so the reactors' records are absent as in a wheel.
The pair passes every finding, so each failure below is the edit's or the control's. That the wheel
passes is the item's own run at C.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import sysconfig
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import wheel_data_check  # noqa: E402
import wheel_l08  # noqa: E402

SCRIPT = REPO_ROOT / "scripts" / "wheel_l08.py"
PACKAGE = REPO_ROOT / "src" / "openflowsheet"
TEXTS = {name: (REPO_ROOT / name).read_text("utf-8") for name in wheel_l08.INPUTS}
SHAS = {name: wheel_data_check.sha256(text.encode()) for name, text in TEXTS.items()}
FILES = {
    path.relative_to(PACKAGE).as_posix(): wheel_data_check.sha256(path.read_bytes())
    for path in [
        *(PACKAGE / wheel_l08.LOCKS).iterdir(),
        *(PACKAGE / name for name in (wheel_l08.OVERLAY, *wheel_l08.SCHEMAS)),
    ]
}
GIBBS, TANK = wheel_l08.REACTORS
Edit = Callable[[dict[str, Any]], Any]
Pair = tuple[dict[str, Any], dict[str, Any]]


def _environment(root: Path) -> tuple[Path, Path]:
    """An environment with a copy of the package and this one's dependencies: its python, and the
    copy."""
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(root)], check=True)
    windows = sys.platform == "win32"
    python = root / ("Scripts/python.exe" if windows else "bin/python")
    ask = "import sysconfig; print(sysconfig.get_paths()['purelib'])"
    said = subprocess.run(
        [str(python), "-I", "-c", ask], capture_output=True, text=True, check=True
    )
    site = Path(said.stdout.strip())
    paths = dict.fromkeys(sysconfig.get_paths()[name] for name in ("purelib", "platlib"))
    lines = list(paths)
    if windows:  # Python reads no .pth file of a folder that a .pth file adds: repeat pywin32's.
        lines += [str(Path(path) / name) for path in paths for name in ("win32", "win32/lib")]
        lines.append("import pywin32_bootstrap")
    (site / "dependencies.pth").write_text("\n".join(lines) + "\n", encoding="utf-8")
    copied = site / "openflowsheet"
    shutil.copytree(PACKAGE, copied, ignore=shutil.ignore_patterns("__pycache__"))
    return python, copied


@pytest.fixture(scope="module")
def probes(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """The checkout's document, the copy's, and the copy's of every control but the first."""
    pytest.importorskip("mcp")  # WL-7 reads the MCP binding's tools: the `server` extra.
    tmp = tmp_path_factory.mktemp("l08")
    given, empty = tmp / "inputs.json", tmp / "cwd"
    given.write_text(json.dumps(TEXTS), encoding="utf-8")
    empty.mkdir()
    python, copied = _environment(tmp / "venv")
    clean = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    clean |= dict.fromkeys(wheel_data_check.F2_THREADS, "1")

    def probe(name: str, argv: list[str], *more: str, **env: str) -> Any:
        out = tmp / f"{name}.json"
        done = subprocess.run(
            [*argv, str(SCRIPT), "--inputs", str(given), "--out", str(out), *more],
            cwd=empty,
            env=clean | env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, done.stderr[-2000:]
        return json.loads(out.read_text(encoding="utf-8"))

    installed = [str(python), "-I"]
    source = str(REPO_ROOT / "src")
    found = {
        "checkout": probe("checkout", [sys.executable], "--in-checkout", PYTHONPATH=source),
        "installed": probe("installed", installed),
        "unregistered": probe("unregistered", installed, "--unregistered"),
    }
    for name, pattern in wheel_l08.DELETED.items():
        held = {path: path.read_bytes() for path in copied.glob(pattern)}
        for path in held:
            path.unlink()
        found[name] = probe(name, installed)
        for path, data in held.items():
            path.write_bytes(data)
    return found


@pytest.fixture
def pair(probes: dict[str, Any]) -> Pair:
    """Copies of the two documents, which pass every finding."""
    installed, checkout = copy.deepcopy(probes["installed"]), copy.deepcopy(probes["checkout"])
    found = wheel_l08.findings(installed, checkout, SHAS, FILES)
    assert found == dict.fromkeys(found, True)
    return installed, checkout


def _failing(pair: Pair, inputs: Any = SHAS, files: Any = FILES) -> set[str]:
    return {k for k, ok in wheel_l08.findings(*pair, inputs, files).items() if not ok}


def _controls(probes: dict[str, Any]) -> dict[str, list[str] | None]:
    probed = {k: v for k, v in probes.items() if k not in ("installed", "checkout")}
    found: dict[str, list[str] | None] = wheel_l08.controls(
        probes["installed"], probes["checkout"], probed, SHAS, FILES
    )
    return found


def test_the_controls_fail_exactly_the_findings_named(probes: dict[str, Any]) -> None:
    before = copy.deepcopy(probes)
    assert len(wheel_l08.CONTROLS) == 7
    assert _controls(probes) == {k: sorted(v) for k, v in wheel_l08.CONTROLS.items()}
    assert probes == before


def test_the_controls_fail_for_their_own_reason(probes: dict[str, Any]) -> None:
    loop = probes["runs_deleted"]["level_loop"]["error"]
    assert loop["type"] == "ApplicationError" and "transient" in loop["message"]
    for name in ("lock_deleted", "exchange_schema_deleted", "checkpoint_schema_deleted"):
        assert set(FILES) - set(probes[name]["data_files"]) == {wheel_l08.DELETED[name]}
        assert probes[name]["tools"] == probes["checkout"]["tools"]
    assert probes["descriptions_deleted"]["data_files"] == FILES
    assert probes["descriptions_deleted"]["tools"]["error"]["type"] == "FileNotFoundError"
    for said in probes["unregistered"]["reactors"].values():
        assert "revision_not_ready" in said["error"]["message"]


def test_a_probe_that_ran_nothing_passes_nothing() -> None:
    nothing = wheel_l08.findings({}, {}, {}, {})
    assert nothing == dict.fromkeys(nothing, False)
    found = wheel_l08.controls({}, {}, {}, {}, {})
    assert found == dict.fromkeys(wheel_l08.CONTROLS)


def test_what_was_compared(probes: dict[str, Any]) -> None:
    loop = probes["installed"]["level_loop"]
    assert (len(loop["outputs"]), loop["rows"], loop["variables"]) == (15, 89, 21)
    assert len(probes["installed"]["reactors"][GIBBS]["digests"]) == 9
    assert len(FILES) == 11
    assert {"submit_run", "get_trajectory"} <= probes["installed"]["tools"].keys()


@pytest.mark.parametrize("side", [0, 1])
@pytest.mark.parametrize(
    ("edit", "fails"),
    [
        # WL-4, a member each
        *(
            (lambda d, k=key, v=value: d["level_loop"].update({k: v}), "level_loop")
            for key, value in (
                ("status", "failed"),
                ("verification_status", "UNVERIFIED"),
                ("span", [0.0, 599.0]),
                ("complete", False),
                ("events", []),
                ("events", ["more_duty", "more_duty"]),
                ("rows_sha256", "0" * 64),
                ("rows", 88),
            )
        ),
        (lambda d: d["level_loop"]["outputs"].pop(), "level_loop"),
        # WL-5
        (lambda d: d["reactors"].pop(TANK), "reactors"),
        (lambda d: d["reactors"][TANK].update(outcome="FAILED"), "reactors"),
        (lambda d: d["reactors"][TANK].update(verification_status="FAILED"), "reactors"),
        (lambda d: d["reactors"][GIBBS].update(certificate_sha256="0" * 64), "reactors"),
        (lambda d: d["reactors"][GIBBS]["digests"].update(O2="0" * 64), "reactors"),
        # WL-2 and WL-3
        (lambda d: d["threads"].update(OMP_NUM_THREADS="2"), "threads"),
        (lambda d: d["inputs"].update({wheel_l08.RECORDS: "0" * 64}), "inputs"),
        # WL-7
        (lambda d: d["tools"].pop("get_trajectory"), "data_files"),
        (lambda d: d["tools"].update(submit_run="0" * 64), "data_files"),
    ],
)
def test_a_changed_answer_fails_its_finding(pair: Pair, side: int, edit: Edit, fails: str) -> None:
    edit(pair[side])
    assert _failing(pair) == {fails}


@pytest.mark.parametrize(
    ("edit", "fails"),
    [
        (lambda d: d.update(isolated=False), "placed"),
        (lambda d: d.update(cwd_empty=False), "placed"),
        (lambda d: d.update(prefix=str(REPO_ROOT / "docs")), "placed"),
        (lambda d: d["unregistered"][TANK].update(status="DRAFT"), "unregistered"),
        (lambda d: d["unregistered"][GIBBS]["checks"].clear(), "unregistered"),
        (lambda d: d["unregistered"].pop(GIBBS), "unregistered"),
        (lambda d: d["data_files"].update({wheel_l08.OVERLAY: "0" * 64}), "data_files"),
        (lambda d: d["data_files"].update({"environments/locks/x": "0" * 64}), "data_files"),
        (lambda d: d["data_files"].pop(wheel_l08.EXCHANGE_SCHEMA), "data_files"),
    ],
)
def test_a_changed_answer_of_the_wheel_fails_its_finding(
    pair: Pair, edit: Edit, fails: str
) -> None:
    edit(pair[0])
    assert _failing(pair) == {fails}


@pytest.mark.parametrize(
    ("edit", "fails"),
    [
        (lambda d: d["level_loop"].update(outputs=[]), "level_loop"),
        (lambda d: d["level_loop"].update(rows=0), "level_loop"),
        (lambda d: d.update(level_loop={"error": {"type": "X", "message": ""}}), "level_loop"),
        (lambda d: d.update(tools={}), "data_files"),
        (lambda d: d.update(tools={"error": {"type": "X", "message": ""}}), "data_files"),
    ],
)
def test_both_sides_wrong_alike_fail(pair: Pair, edit: Edit, fails: str) -> None:
    for document in pair:
        edit(document)
    assert _failing(pair) == {fails}


def test_the_checkout_given_as_the_wheel_is_caught(pair: Pair) -> None:
    """The records are in the checkout, so there the change sets are ready as they are (WL-6)."""
    assert _failing((pair[1], pair[1])) == {"placed", "unregistered"}


def test_no_expected_file_is_a_failure(pair: Pair) -> None:
    assert _failing(pair, files={}) == {"data_files"}
    assert _failing(pair, inputs={}) == {"inputs"}


def test_what_the_item_reads_from_a_commit() -> None:
    assert set(wheel_l08.committed_inputs("HEAD")) == set(wheel_l08.INPUTS)
    assert set(wheel_l08.committed_files("HEAD")) == set(FILES)
    assert wheel_l08.committed_inputs("0" * 40) == {} == wheel_l08.committed_files("0" * 40)


def test_the_item_refuses_a_checkout_not_at_c() -> None:
    item = [sys.executable, str(REPO_ROOT / "scripts" / "wheel_data_check.py"), "--l08"]
    done = subprocess.run(
        [*item, "--commit", "0" * 40], capture_output=True, text=True, check=False
    )
    assert done.returncode == 2 and "not at " + "0" * 40 in done.stderr
