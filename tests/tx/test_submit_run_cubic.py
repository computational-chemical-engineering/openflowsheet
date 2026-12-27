"""F7's drum on `cubic.pr-v1` (`tests/f7/cubic_drum.py`) through `submit_run`: the runs of the other
job tests have the tests' own fluid, whose numbers are Python's; a real method gives numpy's."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]
from cubic_drum import (  # type: ignore[import-not-found]
    COMPONENTS,
    DRUM,
    P0,
    P_OUT,
    SHARES,
    T0,
    documents,
    duty,
    molar_volume,
    outlet_pressures,
)
from document_support import SCENARIO  # type: ignore[import-not-found]

from openflowsheet.application.local import LocalApplication


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    support.offer(monkeypatch)
    yield from support.project(tmp_path / "project")


def cubic_drum(app: LocalApplication, t_end: float) -> dict[str, Any]:
    """The documents of the prototype: cooled to 40 s, then heated."""
    volume = (f"{DRUM}/volume/value", 100.0 * molar_volume())
    revision = outlet_pressures(documents([volume, ("/revision_id", "cubic-drum")]), P_OUT)
    fill = {
        "instance": "drum",
        "cv": "cv",
        "T": T0,
        "P": P0,
        "composition": dict(zip(COMPONENTS, SHARES, strict=True)),
    }
    members = {
        "t_end": t_end,
        "record": "every_step",
        "inputs": [duty([40.0], [-1.4e4, 1.0e4])],
        "initial_condition": {"kind": "specified", "fills": [fill]},
    }
    return support.stored(  # type: ignore[no-any-return]
        app, revision, lambda *_: dict(SCENARIO), "drum", members
    )


def test_a_run_on_a_real_method_has_its_result(app: LocalApplication) -> None:
    """`result.json` parses and its certificate is `VERIFIED`: every item has a number of JSON."""
    job = support.submitted(app, support.request(cubic_drum(app, 80.0), "cubic"))
    assert (job.error, job.status) == (None, "completed")
    result = support.result_of(app, job)
    assert (result["t_reached"], result["end"]) == (80, None)
    certificate = result["certificate"]
    assert certificate["status"] == "VERIFIED"
    values = {item["id"]: item["value"] for item in certificate["items"]}
    assert len(values) == 6
    assert all(type(value) in (int, float) for value in values.values()), values
