"""LINE07 F6-INTEG2 B: a parameter an instance gives and its unit's manifest does not declare.

`units_v2.binding.admit` refuses it `parameter_unsupported(<instance>, <parameter>)`, so the public
`validate` and the compiled entry both do; before, both accepted it and nothing read it. The public
route of a controller and of a plugin unit: `test_public_constructs.py`,
`test_x01_plugin_selection.py`. The last test holds the committed documents to the rule.
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tests" / "w3")]

from public_support import commit, refusals  # type: ignore[import-not-found]  # noqa: E402
from test_f8_fr1 import _fb04  # noqa: E402
from test_w3_signals import stack  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.units_v2.binding import v2_units  # noqa: E402

#: A quantity, and a string, which the compiled route read as another fault.
VALUES: Final = {"quantity": None, "string": "fast"}


def _document(value: str | None) -> dict[str, Any]:
    """FB-04 with a parameter `effciency` on its turbine: a misspelt name."""
    document = copy.deepcopy(_fb04())
    (turbine,) = (i for i in document["instances"] if i["id"] == "turbine")
    parameters = turbine["parameters"]
    parameters["effciency"] = dict(parameters["p_spec"]) if value is None else value
    return document


@pytest.mark.parametrize("value", VALUES.values(), ids=VALUES)
def test_validate_refuses_it(value: str | None) -> None:
    with LocalApplication.in_memory() as app:
        found = refusals(app, commit(app, _document(value)))
    assert found == {"parameter_unsupported(turbine, effciency)"}


@pytest.mark.parametrize("value", VALUES.values(), ids=VALUES)
def test_the_compiled_route_refuses_it(value: str | None) -> None:
    with pytest.raises(V2RunRefusedError) as refused:
        run_v2_compiled(_document(value), stack(), F6_COMPILED_V1)
    params = {"instance": "turbine", "parameter": "effciency"}
    assert refused.value.refusals == (Coded("parameter_unsupported", params),)


def _revisions(node: Any) -> Iterator[dict[str, Any]]:
    """Every member of a JSON tree that has a list of `instances`."""
    if isinstance(node, dict):
        if isinstance(node.get("instances"), list):
            yield node
        node = list(node.values())
    if isinstance(node, list):
        for member in node:
            yield from _revisions(member)


def test_no_committed_document_carries_one() -> None:
    """The JSON files of `benchmarks/` and `examples/` (no YAML file there has a v2 unit)."""
    declared = {
        key: {p["name"] for p in unit.document["payload"]["parameters"]}
        for key, unit in v2_units().items()
    }
    checked, found = 0, []
    files = [path for top in ("benchmarks", "examples") for path in (ROOT / top).rglob("*.json")]
    for path in files:
        text = path.read_text(encoding="utf-8")
        for document in _revisions(json.loads(text)) if '"std.' in text else ():
            for instance in document["instances"]:
                model = instance.get("model") or {}
                names = declared.get((model.get("id"), model.get("version")))
                if names is not None:
                    checked += 1
                    extra = instance["parameters"].keys() - names
                    found += [(path.name, instance["id"], parameter) for parameter in extra]
    assert checked >= 11
    assert found == []
