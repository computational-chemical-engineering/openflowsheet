"""The options of a run of kind `transient` (`docs/design/TX-design.md` section 4; ADR 0083 D4, D9)
and TXR-F3 of `docs/derivations/TX-registration.md`: one absolute tolerance for all columns does not
serve mol, J, Pa and psi."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from cases import chosen  # type: ignore[import-not-found]
from event_cases import drum  # type: ignore[import-not-found]
from registered import registered  # type: ignore[import-not-found]

from openflowsheet.dynamic.options import (
    OptionsRefusedError,
    TransientOptions,
    control_settings,
    corrector_settings,
    default_atol,
    flowsheet_norm,
    options_of,
)
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1

#: The quantity kinds of TX-4's columns.
KINDS = {
    "N_A": "amount",
    "N_B": "amount",
    "U": "energy",
    "T": "temperature",
    "P": "pressure",
    "psi": "dimensionless",
}
REFUSED = "schema_invalid"
UNKNOWN = "tolerance_target_unknown"


# -- TXR-F3 ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("rtol", [1e-4, 1e-6, 1e-8])
def test_one_absolute_tolerance_does_not_serve_all_kinds(rtol: float) -> None:
    own = registered("TX-4", rtol)
    assert own.error("TX-4") <= 100.0 * rtol
    scalar = dict.fromkeys(KINDS.values(), 1e-6)
    made = chosen(drum(), 4000.0, rtol, kinds=KINDS, atol=scalar)
    missed = made.result.end is not None or made.error("TX-4") > 100.0 * rtol
    assert missed or abs(made.result.steps - own.result.steps) > 2


# -- the document ----------------------------------------------------------------------------------


def test_an_empty_document_has_the_defaults() -> None:
    assert options_of({}) == TransientOptions(1e-6, {}, {}, 5, None, None, 100_000, 100)


@pytest.mark.parametrize(
    "given",
    [
        {"rtol": 1e-10},
        {"rtol": 1e-3},
        {"atol": {"amount": 1e-300}},
        {"max_order": 1},
        {"max_order": 5},
        {"h_max": 1e-300},
        {"h_initial": None},
        {"max_steps": 1},
        {"checkpoint_every": 1},
    ],
)
def test_the_ends_of_the_ranges(given: dict[str, Any]) -> None:
    (name, value), found = next(iter(given.items())), options_of(given)
    assert getattr(found, name) == value


@pytest.mark.parametrize(
    ("given", "pointer"),
    [
        ({"rtol": 0.99e-10}, "/rtol"),
        ({"rtol": 1.01e-3}, "/rtol"),
        ({"rtol": math.nan}, "/rtol"),
        ({"rtol": "1e-6"}, "/rtol"),
        ({"rtol": None}, "/rtol"),
        ({"atol": {"amount": 0.0}}, "/atol/amount"),
        ({"atol": {"amount": -1.0}}, "/atol/amount"),
        ({"atol": {"amount": math.inf}}, "/atol/amount"),
        ({"atol": 1e-6}, "/atol"),
        ({"atol_columns": {"d~x[p]": 0.0}}, "/atol_columns/d~0x[p]"),
        ({"atol_columns": {"d~x[p]": math.nan}}, "/atol_columns/d~0x[p]"),
        ({"max_order": 0}, "/max_order"),
        ({"max_order": 6}, "/max_order"),
        ({"max_order": 2.5}, "/max_order"),
        ({"h_max": 0.0}, "/h_max"),
        ({"h_max": math.inf}, "/h_max"),
        ({"h_initial": 0.0}, "/h_initial"),
        ({"h_initial": math.nan}, "/h_initial"),
        ({"max_steps": 0}, "/max_steps"),
        ({"max_steps": 0.5}, "/max_steps"),
        ({"checkpoint_every": 0}, "/checkpoint_every"),
        ({"checkpoint_every": 1.5}, "/checkpoint_every"),
        ({"row_test": 1e-9}, ""),
    ],
)
def test_what_the_schema_refuses(given: dict[str, Any], pointer: str) -> None:
    with pytest.raises(OptionsRefusedError) as refused:
        options_of(given)
    ((coded, at),) = refused.value.refusals
    params = dict(coded.params)
    assert params.pop("rule")  # the validator's own words, or "a finite number"
    assert (coded.code, params, at) == (REFUSED, {"pointer": pointer}, pointer)


def test_an_unknown_member_is_named() -> None:
    with pytest.raises(OptionsRefusedError, match="row_test"):
        options_of({"row_test": 1e-9})


def test_the_schema_is_registered_and_closed() -> None:
    schemas = Path(__file__).parents[2] / "schemas"
    name = "transient-options.schema.json"
    assert name in json.loads((schemas / "registry.json").read_text(encoding="utf-8"))
    schema = json.loads((schemas / name).read_text(encoding="utf-8"))
    assert schema["additionalProperties"] is False
    assert schema["properties"].keys() == set(TransientOptions.__dataclass_fields__)
    assert all("default" in member for member in schema["properties"].values())


# -- the weights -----------------------------------------------------------------------------------


def test_a_column_goes_before_its_kind_and_its_kind_before_the_default() -> None:
    case, rtol = drum(), 1e-5
    given = {"atol": {"amount": 0.25, "pressure": 7.0}, "atol_columns": {"N_B": 0.5, "T": 3.0}}
    norm = case.norm(KINDS, rtol=rtol, **given)
    found = dict(zip(case.problem.variable_ids, norm.atol, strict=True))
    assert norm.rtol == rtol
    assert found == {
        "N_A": 0.25,
        "N_B": 0.5,
        "U": default_atol(rtol, 5e7),
        "T": 3.0,
        "P": 7.0,
        "psi": default_atol(rtol, 3e-3),
    }


def test_the_default_is_rtol_times_the_nominal() -> None:
    assert default_atol(1e-5, 300.0) == 1e-5 * 300.0


def test_names_that_nothing_has() -> None:
    """All of them at once, each at its place."""
    given = {"atol": {"pressures": 1.0, "amount": 1.0}, "atol_columns": {"d~x[P]": 1.0, "P": 1.0}}
    with pytest.raises(OptionsRefusedError) as refused:
        drum().norm(KINDS, **given)
    assert [(c.code, dict(c.params), at) for c, at in refused.value.refusals] == [
        (UNKNOWN, {"name": "pressures", "member": "atol"}, "/atol/pressures"),
        (UNKNOWN, {"name": "d~x[P]", "member": "atol_columns"}, "/atol_columns/d~0x[P]"),
    ]


class _Flowsheet:
    """A tank `V`, its feed `S1` from the instance `F`, the integral of a controller `C` that a
    probe's signal `m` enters."""

    variable_ids = ("S1~n[A]", "V~holdup[A]", "C~r", "m~value")

    class topology:  # noqa: N801 - as the compiled problem names it
        kinds = {
            "S1~n[A]": "molar_flow",
            "V~holdup[A]": "amount",
            "C~r": "integral(dimensionless)",
            "m~value": "dimensionless",
        }

    class scaling:  # noqa: N801
        column = {
            name: TX_DYNAMIC_V1.solve.scales[kind]
            for name, kind in {
                "S1~n[A]": "molar_flow",
                "V~holdup[A]": "amount",
                "C~r": "integral(dimensionless)",
                "m~value": "dimensionless",
            }.items()
        }


REVISION = {
    "connections": [
        {"id": "S1", "from": {"instance": "F", "port": "outlet"}},
        {"id": "m", "from": {"probe": {}}},
    ]
}


def test_a_rate_state_is_the_integral_of_its_kind() -> None:
    given = {"rtol": 1e-6, "atol": {"integral(dimensionless)": 0.125}}
    norm = flowsheet_norm(options_of(given), _Flowsheet, REVISION)
    assert norm.atol.tolist() == [1e-6 * 3.0, 1e-6 * 300.0, 0.125, 1e-6 * 1.0]
    assert norm.blocks is not None and norm.blocks.tolist() == [0, 1, 2, 3]
    only = {"atol": {"dimensionless": 0.5}}
    assert flowsheet_norm(options_of(only), _Flowsheet, REVISION).atol[2] == 1e-6 * 100.0


# -- the settings ----------------------------------------------------------------------------------


def test_the_settings_take_the_rest_from_the_policy() -> None:
    given = {"rtol": 1e-4, "max_order": 3, "h_max": 9.0, "h_initial": 0.5, "max_steps": 7}
    options, norm = options_of(given), drum().norm(rtol=1e-4)
    corrector = corrector_settings(norm, TX_DYNAMIC_V1)
    assert corrector.numbers is TX_DYNAMIC_V1.integrator.corrector
    assert corrector.event_noise == TX_DYNAMIC_V1.event_noise.at(1e-4)
    control = control_settings(options, norm, TX_DYNAMIC_V1)
    assert control.numbers is TX_DYNAMIC_V1.integrator.steps
    assert (control.max_order, control.h_max, control.h_initial, control.max_steps) == (
        3,
        9,
        0.5,
        7,
    )
    assert control_settings(options_of({}), norm, TX_DYNAMIC_V1).h_max == np.inf
