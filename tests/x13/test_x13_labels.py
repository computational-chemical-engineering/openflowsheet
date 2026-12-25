"""X13: zero-flow labels on owned variables (ADR 0082 D4): the manifest's rule and the rows an
indexed swap gives."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from openflowsheet.std.equilibrium_units import EQUILIBRIUM_MANIFEST
from openflowsheet.units_v2.forms import PRESENT, label_rows, opened_rows
from openflowsheet.units_v2.manifest import manifest_problem
from openflowsheet.units_v2.types import Label, ZeroFlowFormInstance

XI = {"row": "xi_label", "field": "xi", "label": "zero", "variable": "extent"}


def _manifest(**changed: Any) -> dict[str, Any]:
    """The equilibrium reactor's manifest whose form also swaps `rx_extent` for ξ = 0."""
    manifest = copy.deepcopy(EQUILIBRIUM_MANIFEST)
    (form,) = manifest["zero_flow_forms"]
    form["swap"].append("rx_extent")
    label = {k: v for k, v in {**XI, **changed}.items() if v is not None}
    form["labels"] = [*form["labels"], label]
    return manifest


def test_d4_a_label_on_an_extent_is_admitted() -> None:
    assert manifest_problem(_manifest()) is None


@pytest.mark.parametrize(
    ("changed", "member"),
    [
        ({"label": "first_inlet"}, "/label"),
        ({"variable": None}, "/variable"),
        ({"variable": "volume"}, "/variable"),
        ({"field": "x"}, "/variable"),
        ({"field": "h"}, "/variable"),
        ({"field": "H"}, "/field"),
    ],
)
def test_d4_a_wrong_label_is_refused_by_its_pointer(changed: dict[str, Any], member: str) -> None:
    assert manifest_problem(_manifest(**changed)) == f"/zero_flow_forms/0/labels/1{member}"


def test_d4_the_label_needs_the_index_of_the_swapped_row() -> None:
    manifest = _manifest()
    manifest["zero_flow_forms"][0]["swap"][1] = "rx_p"
    assert manifest_problem(manifest) == "/zero_flow_forms/0/labels/1/variable"


def _rows(owned: dict[str, str]) -> Any:
    form = ZeroFlowFormInstance(
        "reactor_dormant", ("port", "outlet"), ("rate", "iso"),
        (Label("xi_label", "xi", "zero", "extent"), Label("t_label", "x", "zero", "t_reactor")),
    )  # fmt: skip
    return label_rows("U", form, [], [], ("rate[a.1]", "rate[b]", "rate_b", "iso"), {}, None, owned)


def test_d4_each_member_is_swapped_for_its_own_label() -> None:
    owned = dict.fromkeys(("U~xi[a.1]", "U~xi[b]"), "molar_flow")
    owned["U~x[t_reactor]"] = "temperature"
    rows = _rows(owned)
    assert [(r.row, r.swapped, r.target, r.source, r.kind) for r in rows] == [
        ("U.xi_label[a.1]", "U.rate[a.1]", "U~xi[a.1]", None, "molar_flow"),
        ("U.xi_label[b]", "U.rate[b]", "U~xi[b]", None, "molar_flow"),
        ("U.t_label", "U.iso", "U~x[t_reactor]", None, "temperature"),
    ]
    assert {r.report for r in rows} == {("not_applicable", "zero_flow")}
    assert rows[0].value({"U~xi[a.1]": 0.25}) == 0.25
    key = ("U", "reactor_dormant")
    opened = opened_rows(("U.rate[a.1]", "U.rate[b]", "U.rx_p"), {key: rows}, {key: PRESENT})
    assert opened == ("U.xi_label[a.1]", "U.xi_label[b]", "U.rx_p")


def test_d4_a_member_without_its_variable_is_an_error() -> None:
    with pytest.raises(ValueError, match=r"no variable 'U~xi\[b\]'"):
        _rows({"U~xi[a.1]": "molar_flow", "U~x[t_reactor]": "temperature"})
