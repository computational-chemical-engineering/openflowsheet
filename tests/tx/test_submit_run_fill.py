"""A second phase that appears in steam, through `submit_run` and with its method
(`composed.iapws95-v1`): the vessel of `examples/level-loop-*.json` filled with water or with steam
alone. The method refuses a phase that is not stable, so the appearance is located by the stability
test's answer, past its threshold; the certificate allows that and no more (R-1456)."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application import v2_time_route
from openflowsheet.application.local import LocalApplication
from openflowsheet.dynamic.reader import WatchReader
from openflowsheet.verify.trajectory import StoredRun, certify_trajectory

DRUM: Final = "drum#contents"


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    yield from support.project(tmp_path / "project")


@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> list[StoredRun]:
    """What the certificates of the runs were made of."""
    found: list[StoredRun] = []

    def certified(record: StoredRun) -> Any:
        found.append(record)
        return certify_trajectory(record)

    monkeypatch.setattr(v2_time_route, "certify_trajectory", certified)
    return found


def _filled(app: LocalApplication, t: float, p: float, t_end: float) -> dict[str, Any]:
    fill = {"instance": "drum", "cv": "cv", "T": t, "P": p, "composition": {"H2O": 1.0}}
    integral = {"vid": "lic~r[i]", "value": 0.0}
    start = {"kind": "specified", "values": [integral], "fills": [fill]}
    given = support.drum(app, initial_condition=start, inputs=[], t_end=t_end)
    job = support.submitted(app, support.request(given))
    assert (job.error, job.status) == (None, "completed")
    return support.result_of(app, job)


def _phase_sets(record: StoredRun) -> tuple[str, str | None, float | None]:
    (item,) = (i for i in certify_trajectory(record).items if i.id == "phase_sets")
    return item.outcome, item.subject, item.t


@pytest.mark.parametrize(
    ("t", "p", "t_end", "at", "phase"),
    [(440.0, 8e5, 80.0, 70.3251, "VAPOR"), (440.0, 7e5, 3.0, 0.014804, "LIQUID")],
)
def test_a_phase_that_appears(
    app: LocalApplication,
    stored: list[StoredRun],
    t: float,
    p: float,
    t_end: float,
    at: float,
    phase: str,
) -> None:
    result = _filled(app, t, p, t_end)
    assert (result["end"], result["certificate"]["status"]) == (None, "VERIFIED")
    first = result["events"][0]
    assert first["id"] == f"phase_set:{DRUM}"
    assert first["t"] == pytest.approx(at, rel=1e-4)
    assert set(first["to"][DRUM].split("+")) - set(first["from"][DRUM].split("+")) == {phase}
    # the run to the instant alone: only what the stability test says there can fail
    (record,) = stored
    here = _until(record, first["t"])
    assert _phase_sets(here)[0] == "pass"
    old = first["from"][DRUM]
    for wrong in (old, f"{old}+{old}.2"):  # not recorded; another phase is
        assert _phase_sets(_recorded(here, wrong)) == ("fail", DRUM, first["t"])
        assert _phase_sets(_recorded(record, wrong))[0] == "fail"


def _until(record: StoredRun, t: float) -> StoredRun:
    """The rows to the restart at `t`, as those of a run that has its horizon there."""
    rows = [
        row for row in record.rows if row.t < t or (row.t == t and not (row.s and not row.order))
    ]
    return dataclasses.replace(record, rows=rows)


def _recorded(record: StoredRun, phases: str) -> StoredRun:
    """The first change of the drum's phase set recorded as one to `phases`; where that is the set
    before, without its routing's either."""
    groups = list(record.groups)
    k = next(k for k, g in enumerate(groups) if any(c[1] == DRUM for c in g.changes))
    (change,) = (c for c in groups[k].changes if c[1] == DRUM)
    others = [c for c in groups[k].changes if c[1] != DRUM]
    changes = () if phases == change[2] else ((*change[:3], phases), *others)
    groups[k] = dataclasses.replace(groups[k], changes=changes)
    return dataclasses.replace(record, groups=groups)


def _blind(monkeypatch: pytest.MonkeyPatch, until: float) -> None:
    """No run looks for another phase set before `until`."""
    read = WatchReader.read

    def blind(self: WatchReader, x: Any, t: float, *given: Any) -> Any:
        found = read(self, x, t, *given)
        return {k: v for k, v in found.items() if t >= until or k[0] != "phase_set"}

    monkeypatch.setattr(WatchReader, "read", blind)


def test_a_phase_that_is_recorded_late(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The run does not look for the vapour while it can still hold the water without it. The
    method answers that for 2.3e-4 s, 3000 times what an instant is known to."""
    _blind(monkeypatch, 71.3)
    result = _filled(app, 440.0, 8e5, 72.0)
    first = result["events"][0]
    assert first["t"] - 70.325100 == pytest.approx(2.33e-4, rel=0.02)
    (item,) = (i for i in result["certificate"]["items"] if i["id"] == "phase_sets")
    assert (item["outcome"], item["subject"], item["t"]) == ("fail", DRUM, first["t"])


def test_a_phase_that_is_recorded_a_second_late(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same with a method that answers for a set that is not stable: TX-4's fluid."""
    support.offer(monkeypatch)
    app = next(support.project(tmp_path / "project"))
    given = support.case(app, "TX-4", t_end=400.0, inputs=[])
    sound = support.result_of(app, support.submitted(app, support.request(given)))
    first = sound["events"][0]
    assert sound["certificate"]["status"] == "VERIFIED"
    _blind(monkeypatch, first["t"] + 1.0)
    late = support.result_of(app, support.submitted(app, support.request(given, "late")))
    (item,) = (i for i in late["certificate"]["items"] if i["id"] == "phase_sets")
    assert item["outcome"] == "fail"
    assert late["events"][0]["t"] == pytest.approx(first["t"] + 1.0, abs=1e-3)


@pytest.mark.xfail(strict=True, reason="FINDING TX-FIX-D-S7: the end does not name the method")
def test_the_end_names_a_method_that_refuses(app: LocalApplication) -> None:
    """Steam in the shut drum is heated to 22.0 MPa between 647 and 648 K, where the method begins
    to refuse (`near_critical`). Every step across it is refused, and the last length that is
    tried is too short: the run says so, and not that the method has no answer there."""
    fill = {"instance": "drum", "cv": "cv", "T": 647.6, "P": 2.199e7, "composition": {"H2O": 1.0}}
    start = {
        "kind": "specified",
        "values": [{"vid": "lic~r[i]", "value": 0.0}],
        "fills": [fill],
    }
    edits = [
        ("/instances/1/parameters/vapor_opening/value", 0.0),
        ("/specifications/0/value", 1.0),
        ("/specifications/1/value", 4e6),
    ]
    given = support.drum(app, *edits, initial_condition=start, inputs=[], t_end=1.0)
    result = support.result_of(app, support.submitted(app, support.request(given)))
    assert result["end"]["code"] == "time_step_refused"
    assert result["end"]["params"]["reason"] == "domain"
