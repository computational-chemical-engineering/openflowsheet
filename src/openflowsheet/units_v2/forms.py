"""Zero-flow forms: the trigger, the exact dormancy test and the coordinate (ADR 0065 D7; LINE07
slice D-S4).

A form is **selected exactly when its trigger is exactly dormant**: a port trigger when every
carried amount of every connection on the port is `== 0.0` after signed-zero normalisation (ADR
0062 D4; a NaN is not zero, so a NaN amount never selects a form), a `phase_inactive` trigger when
the opening leaves that slot inactive. Its value is the F1 `discrete_coordinate` `zero_flow_form`
per (instance, form): `absent` (not selected) or `present` (selected); adjacency absent <-> present.
The attempt signature carries it as ADR 0064 D3 renders a coordinate: `(coordinate, point, value)`,
the point slot here `<instance>:<form>` (DECISION F6-S1-4).

Only the trigger and the coordinate live here (D-S4). The swap itself (the swapped rows leave,
the label rows enter) is W4b's: until it is built, a selected form is refused
`construct_unavailable(zero_flow_form:present, F6-WO4)` (I4).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Final, Literal

from openflowsheet.canonical import normalize_zero
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.types import ZeroFlowFormInstance

__all__ = [
    "ABSENT",
    "COORDINATE",
    "PRESENT",
    "SWAP_FOUNDATION",
    "FormValue",
    "coordinate_values",
    "port_dormant",
    "present_refusals",
    "selected",
    "signature_entries",
]

#: The F1 `discrete_coordinate` this module computes (registered in `registry/builtin/units.json`).
COORDINATE: Final = "zero_flow_form"
ABSENT: Final = "absent"
PRESENT: Final = "present"
#: The work order that builds the swap (W4b of F6-WO4).
SWAP_FOUNDATION: Final = "F6-WO4"

type FormValue = Literal["absent", "present"]


def port_dormant(amounts: Iterable[float]) -> bool:
    """D7's exact dormancy test of a port: every carried amount of every connection on it is
    `+0.0` after signed-zero normalisation. A port with no amount is not dormant (nothing flows
    through it, but nothing was tested either; D7 names a material port, which carries amounts)."""
    found = False
    for amount in amounts:
        found = True
        if normalize_zero(float(amount)) != 0.0:
            return False
    return found


def selected(
    form: ZeroFlowFormInstance,
    port_amounts: Mapping[str, Sequence[float]],
    inactive: frozenset[tuple[str, str]],
) -> bool:
    """Whether `form`'s trigger is exactly dormant: `port_amounts` holds each material port's
    carried amounts (every connection's, concatenated), `inactive` the opening's inactive
    `(point, slot)` pairs."""
    kind = form.trigger[0]
    if kind == "port":
        return port_dormant(port_amounts[form.trigger[1]])
    if kind == "phase_inactive":
        return (form.trigger[1], form.trigger[2]) in inactive
    raise ValueError(f"form {form.id!r}: trigger {form.trigger!r} is not one of D7's")


def coordinate_values(
    instance: str,
    forms: Sequence[ZeroFlowFormInstance],
    port_amounts: Mapping[str, Sequence[float]],
    inactive: frozenset[tuple[str, str]] = frozenset(),
) -> dict[tuple[str, str], FormValue]:
    """The coordinate's value per (instance, form), in the forms' declaration order."""
    return {
        (instance, form.id): PRESENT if selected(form, port_amounts, inactive) else ABSENT
        for form in forms
    }


def signature_entries(
    values: Mapping[tuple[str, str], FormValue],
) -> tuple[tuple[str, str, str], ...]:
    """ADR 0064 D3's attempt-signature entries `(coordinate, point, value)` of `values`, in its
    order (the plan's)."""
    return tuple(
        (COORDINATE, f"{instance}:{form}", value) for (instance, form), value in values.items()
    )


def present_refusals(values: Mapping[tuple[str, str], FormValue]) -> tuple[Coded, ...]:
    """I4 until W4b: one `construct_unavailable(zero_flow_form:present, F6-WO4)` when any form is
    selected (the construct is the swap, not the instance), else none."""
    if any(value == PRESENT for value in values.values()):
        return (
            Coded(
                "construct_unavailable",
                {"construct": f"{COORDINATE}:{PRESENT}", "foundation": SWAP_FOUNDATION},
            ),
        )
    return ()
