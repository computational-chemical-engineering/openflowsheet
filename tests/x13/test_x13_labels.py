"""X13: zero-flow labels on owned variables (ADR 0082 D4): the manifest's rule and the rows an
indexed swap gives."""

from __future__ import annotations

import copy
from dataclasses import replace
from typing import Any

import pytest
from test_x13_pfr import pf2, pinned
from unit_support import run

from openflowsheet.std.equilibrium_units import EQUILIBRIUM_MANIFEST
from openflowsheet.units_v2.forms import (
    ABSENT,
    PRESENT,
    label_rows,
    opened_rows,
    without_void,
)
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


# --- a void label frees its row for the unit's next label (R-1233; DECISION LINE08-X13-FREED-ROW)

T_LABEL = Label("t_label", "x", "zero", "t_reactor")
AT_REST = ZeroFlowFormInstance(
    "at_rest", ("port", "inlet"), ("rate", "iso"),
    (Label("xi_label", "xi", "zero", "extent"), T_LABEL),
)  # fmt: skip
LEAVING = ZeroFlowFormInstance(
    "leaving", ("port", "outlet"), ("energy", "routed"),
    (("h_label", "h", "zero"), ("t_out", "T", "zero")),
)  # fmt: skip
PIN = {"U~x[t_reactor]": "spec.t"}


def _pairs(*forms: ZeroFlowFormInstance, pins: dict[str, str]) -> dict[str, list[tuple[str, str]]]:
    return {
        form.id: [
            (swap, Label(*label).row) for swap, label in zip(form.swap, form.labels, strict=False)
        ]
        for form in without_void("U", forms, pins)
    }


def test_without_a_void_label_every_form_is_as_declared() -> None:
    for pins in ({}, {"S~h": "spec.h"}, {"V~x[t_reactor]": "spec.other"}):
        found = without_void("U", (AT_REST, LEAVING), pins)
        assert found[0] is AT_REST and found[1] is LEAVING


def test_a_freed_row_passes_to_the_next_label_of_the_next_form_once() -> None:
    assert _pairs(AT_REST, LEAVING, pins=PIN) == {
        "at_rest": [("rate", "xi_label")],
        "leaving": [("iso", "h_label"), ("routed", "t_out")],
    }


def test_a_freed_row_passes_within_its_form_and_no_further() -> None:
    one = replace(
        AT_REST, swap=(*AT_REST.swap, "energy"), labels=(*AT_REST.labels, ("h_in", "h", "zero"))
    )
    assert _pairs(one, LEAVING, pins=PIN) == {
        "at_rest": [("rate", "xi_label"), ("iso", "h_in")],
        "leaving": [("energy", "h_label"), ("routed", "t_out")],
    }


def test_two_void_labels_free_one_row_and_the_last_form_may_free_a_row_for_none() -> None:
    twice = replace(LEAVING, swap=("other", *LEAVING.swap), labels=(T_LABEL, *LEAVING.labels))
    assert _pairs(AT_REST, twice, pins=PIN)["leaving"] == [("iso", "h_label"), ("routed", "t_out")]
    assert _pairs(LEAVING, AT_REST, pins=PIN) == {
        "leaving": [("energy", "h_label"), ("routed", "t_out")],
        "at_rest": [("rate", "xi_label")],
    }


@pytest.mark.parametrize("thermal", ["uniform_flux", "isothermal"])
@pytest.mark.parametrize("closed", ["duty", "T_R"])
def test_the_rows_that_leave_in_each_pattern_of_std_pfr(thermal: str, closed: str) -> None:
    """The opened row set of the compiled unit for every pair of selected forms: square, and
    each row leaves at most once."""
    if (thermal, closed) == ("uniform_flux", "T_R"):
        pytest.skip("no T_R")
    given = pf2(1, 0.1, thermal=thermal)
    compiled = run(pinned(given) if closed == "T_R" else given).problem.compiled
    rest, dormant = ("R", "reactor_at_rest"), ("R", "reactor_dormant")
    assert set(compiled.labels) >= {rest, dormant}
    rates = {f"R.colloc[r1][{k}]" for k in (1, 2, 3)}
    leaves = {
        rest: rates | ({"R.iso"} if (thermal, closed) == ("isothermal", "duty") else set()),
        dormant: {"R.iso" if closed == "T_R" else "R.rx_energy"},
    }
    declared = compiled.spec.equation_ids
    for chosen in ((), (rest,), (dormant,), (rest, dormant)):
        values = {key: PRESENT if key in chosen else ABSENT for key in (rest, dormant)}
        opened = opened_rows(declared, compiled.labels, values)
        assert len(set(opened)) == len(declared)
        assert set(declared) - set(opened) == set().union(*(leaves[key] for key in chosen))
