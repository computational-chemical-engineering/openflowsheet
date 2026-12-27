"""LINE07-X08 ruling 6 (ESCALATION F6-W5b6b-Q1): a choice parameter is a JSON string in the v2
revision (`schemas/process-revision-v2.schema.json`, `parameters` `oneOf` quantity | string).

`parse` passes a string through; the route admits it only on a choice parameter (`structural`,
not `manipulable`, `quantity_kind` `dimensionless`, string `domain.values`) and only as one of
`values`. A string outside `values`, a string on `p_spec` and a quantity on `work_model` are each
`parameter_quantity_invalid` (no new code), before the unit is built. PMP-W from a revision
document, both work models, is `test_std_pump_water.py`'s.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

import pytest
from test_std_pump_water import pmp_w

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.application.v2_instances import (  # noqa: E402
    parameter_refusals,
    parameter_value,
)
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.revision_v2 import RevisionV2Error, canonical_bytes, parse  # noqa: E402
from openflowsheet.std.machines import PUMP_MANIFEST, TURBINE_MANIFEST  # noqa: E402

#: A complete dimensionless quantity: PMP-W's own `eta` (1.0).
DIMENSIONLESS = pmp_w("isentropic")["instances"][1]["parameters"]["eta"]


def _pump(**parameters: Any) -> dict[str, Any]:
    document = pmp_w("isentropic")
    document["instances"][1]["parameters"].update(copy.deepcopy(parameters))
    return document


def test_parse_passes_a_string_through() -> None:
    """A string value is schema-valid and parses as given; an empty one is `schema_invalid`."""
    document = _pump(work_model="incompressible")
    parsed = parse(document)
    assert parsed.document["instances"][1]["parameters"]["work_model"] == "incompressible"
    assert canonical_bytes(parsed.document) == canonical_bytes(parse(document).document)
    with pytest.raises(RevisionV2Error) as refused:
        parse(_pump(work_model=""))
    assert refused.value.coded == Coded(
        "schema_invalid", {"pointer": "/instances/1/parameters/work_model"}
    )


def test_parameter_leaves_a_string_and_converts_a_quantity() -> None:
    assert parameter_value("work_model", "isentropic", "dimensionless") == "isentropic"
    eta = {"kind": "dimensionless", "unit": "1", "value": 0.75}
    assert parameter_value("eta", eta, "dimensionless") == 0.75


def test_manifest_admits_a_member_of_values() -> None:
    for value in ("isentropic", "incompressible"):
        instance = _pump(work_model=value)["instances"][1]
        assert parameter_refusals(PUMP_MANIFEST, instance) == []
    # quantities only, on parameters that are not choices: as before
    turbine = pmp_w("isentropic")["instances"][1]
    del turbine["parameters"]["work_model"]
    assert parameter_refusals(TURBINE_MANIFEST, turbine) == []


@pytest.mark.parametrize(
    ("parameters", "name"),
    [
        ({"work_model": "adiabatic"}, "work_model"),  # a string outside `values`
        ({"p_spec": "high"}, "p_spec"),  # a string on `p_spec`
        ({"work_model": DIMENSIONLESS}, "work_model"),  # a quantity on `work_model`
    ],
    ids=["outside_values", "string_on_p_spec", "quantity_on_work_model"],
)
def test_route_refuses_parameter_quantity_invalid(parameters: dict[str, Any], name: str) -> None:
    """Each of ruling 6's three refusals, through `run_v2_compiled`, before the pump is built."""
    with pytest.raises(V2RunRefusedError) as refused:
        run_v2_compiled(_pump(**parameters), stack(), F6_COMPILED_V1)
    assert refused.value.refusals == (
        Coded("parameter_quantity_invalid", {"instance": "pump", "parameter": name}),
    )
