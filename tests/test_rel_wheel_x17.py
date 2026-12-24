"""Line 0.7's RC item `WHEEL-X17` (`docs/briefs/REL070-line-0.7.md` D-4, WX-1 to WX-6).

`scripts/wheel_data_check.py --x17` calls `get_stream_table(transport=True)` through the Python
binding of an installed package and of the checkout, on a state whose record file is package data
(`a`) and on one whose record file is not (`b`). Here `x17_findings` and `x17_controls` are judged
on two real probe documents: the checkout's, and that of the checkout's `src/openflowsheet` copied
(links followed) into a scratch `site-packages`, which has no `benchmarks/` beside it, so `b`'s
records are absent as in a wheel. Each edit below is made on that pair, which passes every clause,
so each failure is the edit's. That the wheel passes is the item's own run at C.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import corpus_identity  # noqa: E402
import wheel_data_check  # noqa: E402

SCRIPT = REPO_ROOT / "scripts" / "wheel_data_check.py"
#: Component A's record of `benchmarks/syn001/components.yaml` (D-4, read at 390fc6f7d).
SHA = "03a4bfc4f7534c756f4d5ebc7404eb40de63e139ab4de83c817e6cc9ca7c283e"
Pair = tuple[dict[str, Any], dict[str, Any]]


def _probe(out: Path, inputs: Path, *, cwd: Path, pythonpath: Path, checkout: bool) -> Any:
    """`wheel_data_check.py probe --x17` with only `pythonpath` on the path and the thread
    variables at 1, as the item runs it; its document."""
    environment = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    environment |= dict.fromkeys(wheel_data_check.F2_THREADS, "1")
    environment["PYTHONPATH"] = str(pythonpath)
    flags = ["--in-checkout"] if checkout else []
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "probe", "--x17", *flags, "--inputs", str(inputs)]
        + ["--out", str(out)],
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def inputs() -> dict[str, Any]:
    return wheel_data_check.x17_inputs()


@pytest.fixture(scope="module")
def probes(tmp_path_factory: pytest.TempPathFactory, inputs: dict[str, Any]) -> dict[str, Any]:
    """The checkout's probe, the installed copy's, and the copy's without `X17_DATA`."""
    tmp = tmp_path_factory.mktemp("x17")
    given = tmp / "inputs.json"
    given.write_bytes(wheel_data_check.canonical(inputs))
    empty = tmp / "cwd"
    empty.mkdir()
    venv = tmp / "venv"
    site = venv / "lib" / "python3.13" / "site-packages"
    shutil.copytree(
        REPO_ROOT / "src" / "openflowsheet",
        site / "openflowsheet",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    found = {
        "checkout": _probe(
            tmp / "checkout.json",
            given,
            cwd=REPO_ROOT,
            pythonpath=REPO_ROOT / "src",
            checkout=True,
        ),
        "installed": _probe(
            tmp / "installed.json", given, cwd=empty, pythonpath=site, checkout=False
        ),
    }

    def without_data() -> int:
        assert not (site / "openflowsheet" / wheel_data_check.X17_DATA).exists()
        found["deleted"] = _probe(
            tmp / "deleted.json", given, cwd=empty, pythonpath=site, checkout=False
        )
        return 0

    assert wheel_data_check._probe_without_data(venv, without_data) == 0
    # The file is back, and the checkout's was never touched.
    source = REPO_ROOT / "src" / "openflowsheet" / wheel_data_check.X17_DATA
    installed = site / "openflowsheet" / wheel_data_check.X17_DATA
    assert installed.read_bytes() == source.read_bytes()
    return found


@pytest.fixture
def pair(probes: dict[str, Any]) -> Pair:
    """Copies of the installed copy's probe and the checkout's: a pair that passes."""
    installed, checkout = copy.deepcopy(probes["installed"]), copy.deepcopy(probes["checkout"])
    found = wheel_data_check.x17_findings(installed, checkout, SHA)
    assert found == dict.fromkeys(found, True)
    return installed, checkout


def _failing(pair: Pair, sha: str | None = SHA) -> set[str]:
    return {k for k, ok in wheel_data_check.x17_findings(*pair, sha).items() if not ok}


def _cells(side: dict[str, Any], state: str, stream: str, family: str) -> dict[str, Any]:
    (cells,) = (
        cells
        for ident, phase, cells in side["states"][state]["part"]
        if (ident, phase["family"]) == (stream, family)
    )
    return cells


def test_the_inputs(inputs: dict[str, Any]) -> None:
    registered = corpus_identity.revision_document(*wheel_data_check.X17_PACKAGED)
    said = wheel_data_check.x17_inputs_findings(inputs, registered)
    assert said["ok"] is True
    assert len(set(said["documents"].values())) == 2
    # Not `a`: the registered document itself, another flash temperature, an edit elsewhere.
    unchanged = {**inputs, "a": registered}
    assert wheel_data_check.x17_inputs_findings(unchanged, registered)["ok"] is False
    for edit in (
        lambda a: a["specifications"][7].update(value=241.0),
        lambda a: a["component_set"].update(record_source="x"),
    ):
        other = copy.deepcopy(inputs)
        edit(other["a"])
        assert wheel_data_check.x17_inputs_findings(other, registered)["ok"] is False


def test_the_index_sha() -> None:
    text = (REPO_ROOT / wheel_data_check.LEGACY_INDEX).read_text(encoding="utf-8")
    assert wheel_data_check.x17_record_sha(text) == SHA
    assert wheel_data_check.x17_record_sha("{}") is None


def test_the_probes_answers(probes: dict[str, Any]) -> None:
    for side in ("installed", "checkout"):
        assert probes[side]["coolprop"]["type"] == "ModuleNotFoundError"
        assert len(wheel_data_check.x17_part(probes[side], "a")) == 3
        assert len(wheel_data_check.x17_part(probes[side], "b")) == 8
    # b, WX-6: 22 cells are data_unavailable in the installed package, none in the checkout.
    text = {side: json.dumps(probes[side]["states"]["b"]["part"]) for side in probes}
    assert text["installed"].count('"data_unavailable"') == 22
    assert text["installed"].count('"property_not_provided"') == 18
    assert text["checkout"].count('"data_unavailable"') == 0


def test_the_controls_fail_exactly_the_findings_named(probes: dict[str, Any]) -> None:
    before = copy.deepcopy(probes)
    found = wheel_data_check.x17_controls(
        probes["installed"], probes["checkout"], probes["deleted"], SHA
    )
    assert found == {k: sorted(v) for k, v in wheel_data_check.X17_CONTROLS.items()}
    assert probes == before


def test_controls_on_empty_documents_do_not_pass() -> None:
    found = wheel_data_check.x17_controls({}, {}, {}, None)
    assert all(found[k] != sorted(v) for k, v in wheel_data_check.X17_CONTROLS.items())


@pytest.mark.parametrize("side", [0, 1])
@pytest.mark.parametrize(
    ("edit", "fails"),
    [
        # WX-3: a number of S2 changed and still positive.
        (
            lambda d: _cells(d, "a", "S2", "VAPOR")["D_ms"][9].update(value=1.0),
            {"packaged_equal"},
        ),
        # WX-4 (and WX-3, the other side being unchanged): one cell of 24 no positive number.
        *(
            (
                lambda d, v=value: _cells(d, "a", "S2", "VAPOR")["D_ms"][9].update(value=v),
                {"packaged_equal", "packaged_numbers"},
            )
            for value in (0.0, -1.0, float("inf"), float("nan"), None, True)
        ),
        (
            lambda d: _cells(d, "a", "S1", "VAPOR")["D_ms"].pop(),
            {"packaged_equal", "packaged_numbers"},
        ),
        # WX-5: another refusal of S3, or one cell fewer.
        (
            lambda d: _cells(d, "a", "S3", "LIQUID")["mu"]["params"].update(extra="x"),
            {"packaged_equal", "packaged_refusals"},
        ),
        (
            lambda d: _cells(d, "a", "S3", "LIQUID")["D_ms"][3].update(refused="x"),
            {"packaged_equal", "packaged_refusals"},
        ),
        (
            lambda d: _cells(d, "a", "S3", "LIQUID")["D_ms"].pop(),
            {"packaged_equal", "packaged_refusals"},
        ),
        # A cell of b outside the routed ones, and b's order.
        (
            lambda d: _cells(d, "b", "S1", "LIQUID")["D_ms"][0].update(refused="x"),
            {"unpackaged_refused"},
        ),
        (lambda d: d["states"]["b"]["part"].reverse(), {"unpackaged_refused"}),
        (lambda d: d["states"]["b"]["part"].pop(), {"unpackaged_refused"}),
        # No part: a table that is not whole, or not VERIFIED, or an error.
        (lambda d: d["states"]["b"].update(truncated=True), {"unpackaged_refused"}),
        (lambda d: d["states"]["b"].update(next_cursor="c"), {"unpackaged_refused"}),
        (lambda d: d["states"]["b"].update(verification_status="FAILED"), {"unpackaged_refused"}),
        (
            lambda d: d["states"].update(a={"error": {"type": "X", "message": ""}}),
            {"packaged_equal", "packaged_numbers", "packaged_refusals"},
        ),
        # WX-2.
        (lambda d: d.update(coolprop=None), {"no_coolprop"}),
        (lambda d: d.update(entry_points=["x = pkg:Plugin"]), {"no_extensions"}),
        (lambda d: d["threads"].update(OMP_NUM_THREADS="2"), {"threads"}),
    ],
)
def test_a_flipped_answer_fails_its_findings(
    pair: Pair, side: int, edit: Callable[[dict[str, Any]], Any], fails: set[str]
) -> None:
    edit(pair[side])
    assert _failing(pair) == fails


@pytest.mark.parametrize(
    ("edit", "finding"),
    [
        (
            lambda d: _cells(d, "a", "S1", "VAPOR")["lambda"].update(value=0.0),
            "packaged_numbers",
        ),
        (
            lambda d: _cells(d, "a", "S3", "LIQUID")["lambda"].update(refused="x"),
            "packaged_refusals",
        ),
    ],
)
def test_both_sides_wrong_alike_fail(
    pair: Pair, edit: Callable[[dict[str, Any]], Any], finding: str
) -> None:
    for document in pair:
        edit(document)
    assert _failing(pair) == {finding}


def test_a_routed_cell_of_b_not_refused_so_fails_wx6(pair: Pair) -> None:
    _cells(pair[0], "b", "S3", "VAPOR")["D_ms"][1]["params"]["sha"] = "0" * 64
    assert _failing(pair) == {"unpackaged_refused"}


@pytest.mark.parametrize("sha", [None, "0" * 64, "x"])
def test_another_index_sha_fails_wx6(pair: Pair, sha: str | None) -> None:
    assert _failing(pair, sha) == {"unpackaged_refused"}


def test_the_checkouts_answer_given_as_the_wheels_is_caught(pair: Pair) -> None:
    checkout = pair[1]
    assert _failing((checkout, checkout)) == {"site_packages", "unpackaged_refused"}


def test_the_item_refuses_a_checkout_not_at_c() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--commit", "0" * 40, "--x17"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2
    assert "not at " + "0" * 40 in done.stderr
