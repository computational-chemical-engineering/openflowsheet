"""FINDING LINE08-KIND: a parameter's quantity is of the manifest's declared kind, with that
kind's registered dimension, else `parameter_quantity_invalid`; before, the number was read in the
SI unit of the declared kind (a `p_spec` in K was a pressure)."""

from __future__ import annotations

import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import pytest

TESTS: Final = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(TESTS), str(TESTS / "w3")]

from public_support import commit, gate  # type: ignore[import-not-found]  # noqa: E402
from template_support import Library, plant  # type: ignore[import-not-found]  # noqa: E402
from test_component_separator import (  # type: ignore[import-not-found]  # noqa: E402
    separator_revision,
)
from test_template_run import _stack  # type: ignore[import-not-found]  # noqa: E402
from test_w3_heaters import heater_revision  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.application.v2_instances import parameter_refusals  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.std.pid import MANIFEST as PID_MANIFEST  # noqa: E402

SEPARATOR: Final = "T-100"
TEMPERATURE: Final = {"kind": "temperature", "unit": "K", "dimension": [0, 0, 0, 1, 0, 0, 0]}


def _parameter(document: Mapping[str, Any], name: str) -> tuple[str, dict[str, Any]]:
    """The first instance holding the parameter `name`, and its quantity."""
    for instance in document["instances"]:
        if name in instance["parameters"]:
            return instance["id"], instance["parameters"][name]
    raise KeyError(name)


def _refused(document: Any, library: Library | None = None) -> list[tuple[str, str, str]]:
    """`(code, instance, parameter)` of the run route's refusals."""
    with pytest.raises(V2RunRefusedError) as refused:
        run_v2_compiled(document, _stack(library), F6_COMPILED_V1)
    return [(c.code, c.params["instance"], c.params["parameter"]) for c in refused.value.refusals]


@pytest.mark.parametrize(
    "change",
    [TEMPERATURE, {"dimension": [0, 0, 0, 1, 0, 0, 0]}],
    ids=["kind", "dimension"],
)
def test_a_quantity_of_another_kind_does_not_run(change: Mapping[str, Any]) -> None:
    document = heater_revision("E-101")
    owner, quantity = _parameter(document, "p_spec")
    quantity.update(change)
    assert _refused(document) == [("parameter_quantity_invalid", owner, "p_spec")]


def test_the_public_solve_refuses_it(tmp_path: Path) -> None:
    document = heater_revision("E-101")
    owner, quantity = _parameter(document, "p_spec")
    quantity.update(TEMPERATURE)
    with LocalApplication.create(tmp_path / "p", project_id="kind") as app:
        revision_id = commit(app, document)
        with gate.pinned_threads():
            run = app.solve(revision_id, "default").as_document()
    assert (run["job_status"], run["outcome"], run["outputs"]) == ("failed", None, [])
    assert run["error"]["code"] == "unsupported"
    assert run["error"]["message"] == f"parameter_quantity_invalid({owner}, p_spec)"


def test_a_member_of_a_carried_indexed_map_is_refused_by_its_name() -> None:
    document = separator_revision("T-100")
    owner, split = _parameter(document, "split_top")
    split["VC"].update(TEMPERATURE)
    assert _refused(document) == [("parameter_quantity_invalid", owner, "split_top[VC]")]


def test_a_template_s_parameter_is_judged_on_the_flattened_document() -> None:
    library = Library()
    document = plant(library)
    document["instances"][0]["parameters"]["p_out"] = {
        **TEMPERATURE,
        "value": 1.0e5,
        "meaning": "probe",
        "role": "fixed",
    }
    assert _refused(document, library) == [
        ("parameter_quantity_invalid", "train/stage/turbine", "p_spec")
    ]


def test_a_from_port_parameter_is_judged_by_its_dimension_only() -> None:
    """`std.pid`'s `sp` takes its port's kind (`controller_refusals`' caller judges which)."""
    sp = {**TEMPERATURE, "value": 300.0, "meaning": "probe", "role": "fixed"}
    instance = {"id": "C", "parameters": {"sp": sp}}

    def judged() -> list[str]:
        found = parameter_refusals(PID_MANIFEST, instance)
        return [c.params["parameter"] for c in found if c.code == "parameter_quantity_invalid"]

    assert judged() == []
    sp["dimension"] = [0] * 7
    assert judged() == ["sp"]
