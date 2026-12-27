"""REL070-NOTES part C: the heat-recovery example with a controller in place of its specification.

`examples/heat-recovery.ipynb` (run and compared by `test_doc_examples.py`) has a template and an
energy connection. Here `std.pid` moves the duty of its connection `Q` until the cold outlet is at
330 K, and once with a limit of 1500 W. The compiled route solves both, and the public route admits
the revision (finding REL070N-F1, `docs/REL070_DOC_AUDIT.md`, repaired by F6-PUB). The public
stream table of the notebook's own plant gives both outlet temperatures and both duties.
"""

from __future__ import annotations

import json
from typing import Any, Final

import pytest
from conftest import REPO_ROOT

from openflowsheet.application import stream_table_format
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.application.v2_compiled_run import run_v2_compiled
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.revision_v2 import content_hash

NOTEBOOK: Final = REPO_ROOT / "examples" / "heat-recovery.ipynb"
HEAT_RATE: Final = ("W", [2, 1, -3, 0, 0, 0, 0])
#: The duty the notebook's closing cell states, W.
DUTY: Final = 2258.8


@pytest.fixture(scope="module")
def page() -> dict[str, Any]:
    """The notebook's names after its first three code cells: the helpers, `side` and `plant`."""
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    names: dict[str, Any] = {}
    for cell in [c for c in cells if c["cell_type"] == "code"][:3]:
        exec(compile("".join(cell["source"]), NOTEBOOK.name, "exec"), names)
    names["app"].close()
    names["KINDS"]["heat_rate"] = HEAT_RATE
    names["TOLERANCE"]["heat_rate"] = (1e-5, "W")
    return names


def _controlled(page: dict[str, Any], largest_duty: float) -> dict[str, Any]:
    """`plant` with `TIC` setting `Q`'s specification from the temperature of `COLD`."""
    document: dict[str, Any] = page["plant"](330.0)
    parameter, port, connect = page["parameter"], page["port"], page["connect"]
    controller = page["unit"](
        "TIC",
        "std.pid",
        "controller",
        sp=parameter(330.0, "temperature", "cold outlet temperature wanted"),
        out_min=parameter(0.0, "heat_rate", "smallest duty"),
        out_max=parameter(largest_duty, "heat_rate", "largest duty"),
        gain=parameter(1.0, "dimensionless", "no effect at steady state"),
        action="reverse",
        law="pi",
    )
    probe = {"probe": {"derived": "T", "version": "1.0.0", "stream": "COLD"}}
    sink = {"specification": "duty"}
    document["instances"].append(controller)
    document["connections"] += [
        connect("pv", "signal", "signal-v1", probe, port("TIC.pv"), quantity_kind="temperature"),
        connect("out", "signal", "signal-v1", port("TIC.out"), sink, quantity_kind="heat_rate"),
    ]
    document["specifications"] = [page["fix"]("duty", {"energy": "Q"}, "heat_rate", 1000.0)]
    return document


@pytest.mark.parametrize(
    ("largest_duty", "duty", "t_cold"), [(1.0e4, DUTY, 330.0), (1500.0, 1500.0, 319.926)]
)
def test_the_compiled_route_solves_the_controlled_plant(
    page: dict[str, Any], largest_duty: float, duty: float, t_cold: float
) -> None:
    """At its setpoint the controller finds the notebook's duty; at its limit it stays there."""
    templates = {content_hash(page["side"]): page["side"]}
    stack = StoreStack(RecordStore.in_memory(), LegacyStore(available_records), templates.get)
    document = {
        **_controlled(page, largest_duty),
        "revision_id": "controlled",
        "parent_revision": None,
    }
    run = run_v2_compiled(document, stack, F6_COMPILED_V1)
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "VERIFIED")
    temperatures = {p.connection: p.temperature for p in run.certified.stream_points}
    assert run.state()["Q~Q"] == pytest.approx(duty, abs=0.05)
    assert temperatures["COLD"] == pytest.approx(t_cold, abs=1e-3)


def test_the_public_route_admits_the_controlled_plant(page: dict[str, Any]) -> None:
    with LocalApplication.in_memory() as app:
        page["commit"](app, page["side"], "exchanger-side", None)
        page["commit"](app, _controlled(page, 1.0e4), "controlled", "exchanger-side")
        report = app.validate("controlled", "simulation")
        assert report.status == "READY_FOR_SIMULATION", report.checks


def test_the_public_stream_table_of_the_plant(page: dict[str, Any]) -> None:
    """The notebook's 330 K plant by `get_stream_table`: one side gives what the other takes."""
    with LocalApplication.in_memory() as app:
        page["commit"](app, page["side"], "exchanger-side", None)
        page["commit"](app, page["plant"](330.0), "recovery-330", "exchanger-side")
        run = app.solve("recovery-330", "default")

        def fetch(pointer: str, depth: int, cursor: str | None, limit: int) -> Any:
            request = {"job_id": run.job_id, "pointer": pointer, "depth": depth, "limit": limit}
            page_of = {} if cursor is None else {"cursor": cursor}
            return dispatch(app, "get_stream_table", request | page_of)

        table = stream_table_format.assemble(fetch)
    assert table["verification_status"] == "VERIFIED"
    temperatures = {stream["id"]: stream["T"] for stream in table["streams"]}
    assert temperatures["COLD"] == pytest.approx(330.0, abs=1e-3)
    assert temperatures["HOT"] == pytest.approx(330.08, abs=5e-3)  # two decimals are stated
    duties = {unit["id"]: unit["Q"] for unit in table["energy"]["units"]}
    assert duties["hot/hx"] == pytest.approx(-DUTY, abs=0.05)
    assert duties["cold/hx"] == pytest.approx(DUTY, abs=0.05)
