"""Zero-flow forms: the trigger, the exact dormancy test and the coordinate (ADR 0065 D7; LINE07
slice D-S4).

A form is **selected exactly when its trigger is exactly dormant**: a port trigger when every
carried amount of every connection on the port is `== 0.0` after signed-zero normalisation (ADR
0062 D4; a NaN is not zero, so a NaN amount never selects a form), a `phase_inactive` trigger when
the opening leaves that slot inactive. Its value is the F1 `discrete_coordinate` `zero_flow_form`
per (instance, form): `absent` (not selected) or `present` (selected); adjacency absent <-> present.
The attempt signature carries it as ADR 0064 D3 renders a coordinate: `(coordinate, point, value)`,
the point slot here `<instance>:<form>` (DECISION F6-S1-4).

**The swap** (F6-W4b1). A selected form's `swap` rows leave and its label rows
`<field>_out - <field>_label = 0` enter, paired in declaration order (`swap[i]` with `labels[i]`).
`<field>_out` is the `h` (`mat-v1`) or `T` (`nTP-v1`) slot of the unit's one material outlet
connection; `<field>_label` the same field of the unit's first material inlet in the revision's
`connections` order, a variable the row differentiates through (`+1` at the outlet, `-1` at the
inlet, ADR 0012 D4 (c)'s label row; DECISION F6-W4b1-3), or `+0.0` for `"zero"`. A label row's id
is `<instance>.<label row>`, with the index of the row it replaces for a label on an owned variable
(below) (the compiled-row scheme of DECISION F6-S1-1; the label row id is the
form's, never a declared row; DECISION F6-W4b1-2). **C5** (sheet §3): when a specification pins
the label's target, that specification's row leaves instead (reported `not_applicable`,
`zero_flow`, never tested) and the unit's declared swap row stays; else the unit's declared row
leaves and is tested at closure (`zero_flow_conflict(<row>)`). The label row is never in the
declaration, the `ProblemSpec` or the structure document, so `model_version` never moves (D7;
the attempt's system applies the swap, DECISION F6-W4b1-1): `opened_rows` gives the row set of
an opening.

**Labels on owned variables** (ADR 0082 D4). A label on `xi` or `x` names an internal variable and
its label is `"zero"`: `<variable> - 0 = 0`. An indexed swap row, declared as `<swap>[<r>]...`, is
swapped member by member, each for the label of the variable with the same index. The swapped rows
are not tested at closure (`not_applicable`, `zero_flow`): a rate at a dormant point is undefined.

**Void labels** (`without_void`). A label on an unindexed owned variable that a specification fixes
is void: the specification stays, and the unit's next label in declaration order takes the row the
void one would have replaced, also when that label stands in the unit's next form (DECISIONS
X13-UNITS-VOID-LABEL, LINE08-X13-FREED-ROW). This does not depend on the forms selected, because a
specification is there in every pattern; a row that no label takes stays.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Final, Literal

from openflowsheet.canonical import normalize_zero
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.units_v2.types import Label, ZeroFlowFormInstance

__all__ = [
    "ABSENT",
    "COORDINATE",
    "PRESENT",
    "FormValue",
    "LabelRow",
    "coordinate_values",
    "label_rows",
    "opened_rows",
    "port_dormant",
    "selected",
    "signature_entries",
    "without_void",
]

#: The F1 `discrete_coordinate` this module computes (registered in `registry/builtin/units.json`).
COORDINATE: Final = "zero_flow_form"
ABSENT: Final = "absent"
PRESENT: Final = "present"
#: The slot field a label targets, per `field` (D7: `h` on `mat-v1`, `T` on `nTP-v1`).
_FIELDS: Final = frozenset({"h", "T"})
#: The fields of a label on an owned variable (ADR 0082 D4).
_OWNED: Final = frozenset({"xi", "x"})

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
    if kind == "ports":  # ADR 0084: every listed port
        return all(port_dormant(port_amounts[port]) for port in form.trigger[1:])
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


@dataclass(frozen=True)
class LabelRow:
    """One label row of a form (module docstring): `x[target] - x[source] = 0`, or
    `x[target] - 0.0 = 0` when `source` is `None` (`"zero"`). `row` is its compiled id, `form`
    its (instance, form), `swapped` the compiled id of the row it replaces, `tested` whether that
    row is the unit's own (tested at closure) or a specification's (C5: `not_applicable`,
    `zero_flow`), `kind` the target's quantity kind."""

    row: str
    form: tuple[str, str]
    swapped: str
    tested: bool
    target: str
    source: str | None
    kind: str

    @property
    def report(self) -> tuple[str, str]:
        """What the closure reports of the swapped row: `("not_applicable", "zero_flow")` for a
        specification's row (C5: never tested), else `("tested", "zero_flow_conflict")` (ADR 0012
        D4 (c): it must hold at closure)."""
        return ("tested", "zero_flow_conflict") if self.tested else ("not_applicable", "zero_flow")

    def value(self, at: Mapping[str, float]) -> float:
        """The row's residual at `at` (by variable id)."""
        return at[self.target] - (0.0 if self.source is None else at[self.source])


def _field(layout: ConnectionLayout, field: str) -> tuple[str, str]:
    for slot in layout.slots:
        if slot.field == field:
            return layout.variable_id(slot), slot.quantity_kind
    raise ValueError(f"connection {layout.connection!r} carries no {field!r} slot")


def _owned_labels(
    key: tuple[str, str],
    swap: str,
    label: Label,
    declared: Sequence[str],
    owned: Mapping[str, str],
) -> list[LabelRow]:
    """The rows of a label of the form `key` on an owned variable, one per member of `swap` (module
    docstring); `owned` holds the kinds of the variables by id."""
    instance, form = key
    members = [row for row in declared if row == swap or row.startswith(f"{swap}[")]
    if not members or label.variable is None or label.label != "zero":
        raise ValueError(f"{instance}:{form}: swap {swap!r} -> label {label}")
    base = f"{instance}~xi" if label.field == "xi" else f"{instance}~x[{label.variable}]"
    found = []
    for row in members:
        index = row[len(swap) :]
        target = base + index
        if target not in owned:
            raise ValueError(f"{instance}:{form}: no variable {target!r} for {row!r}")
        name, swapped = f"{instance}.{label.row}{index}", f"{instance}.{row}"
        found.append(LabelRow(name, key, swapped, False, target, None, owned[target]))
    return found


def _written(outlets: Sequence[ConnectionLayout], field: str) -> tuple[str, str]:
    """The one outlet's variable of `field` and its kind."""
    (outlet,) = outlets
    return _field(outlet, field)


def _label_source(
    where: str, inlets: Sequence[ConnectionLayout], field: str, label: str
) -> str | None:
    """The variable a label reads: the first inlet's `field`, or none for a zero label."""
    if label != "first_inlet":
        return None
    if not inlets:
        raise ValueError(f"{where}: a first_inlet label and no inlet")
    return _field(inlets[0], field)[0]


def without_void(
    instance: str, forms: Sequence[ZeroFlowFormInstance], pins: Mapping[str, str]
) -> tuple[ZeroFlowFormInstance, ...]:
    """All of a unit's `forms` in declaration order without their void labels (module docstring);
    `pins` as for `label_rows`. A form that neither has a void label nor takes a freed row is
    returned as it is."""
    freed: str | None = None
    found = []
    for form in forms:
        if len(form.swap) != len(form.labels):
            raise ValueError(f"{instance}:{form.id}: swap and labels do not pair")
        swap, labels = [], []
        for declared, label in zip(form.swap, (Label(*e) for e in form.labels), strict=True):
            row, freed = freed or declared, None
            if label.field == "x" and f"{instance}~x[{label.variable}]" in pins:
                freed = row
                continue
            swap.append(row)
            labels.append(label)
        same = tuple(swap) == tuple(form.swap) and len(labels) == len(form.labels)
        found.append(form if same else replace(form, swap=tuple(swap), labels=tuple(labels)))
    return tuple(found)


def label_rows(
    instance: str,
    form: ZeroFlowFormInstance,
    inlets: Sequence[ConnectionLayout],
    outlets: Sequence[ConnectionLayout],
    declared: Sequence[str],
    pins: Mapping[str, str],
    target: tuple[str, str] | None = None,
    owned: Mapping[str, str] = MappingProxyType({}),
) -> tuple[LabelRow, ...]:
    """The label rows of `form`, one of `without_void` (module docstring): `inlets` and `outlets`
    are the unit's material connections in the revision's `connections` order, `declared` its
    declared row ids, `pins` the specification row id by the variable it pins. Raises `ValueError`
    for a form whose swap and labels do not pair, whose swap row is not declared, whose label row
    id is a declared row, or whose label has no outlet or no inlet to read; one outlet connection
    is the caller's precondition (`compile_units` refuses any other count typed). `target` (id,
    kind), when given, is the labels' unit-owned target in place of the outlet's field (DECISION
    F6-W5b4a-3); `owned` holds the kinds of the variables a label on `xi` or `x` may write."""
    found: list[LabelRow] = []
    for swap, entry in zip(form.swap, (Label(*e) for e in form.labels), strict=True):
        row, field, label, _ = entry
        if field in _OWNED:
            found.extend(_owned_labels((instance, form.id), swap, entry, declared, owned))
            continue
        if swap not in declared or row in declared or field not in _FIELDS:
            raise ValueError(f"{instance}:{form.id}: swap {swap!r} -> label row {row!r} ({field})")
        written, kind = _written(outlets, field) if target is None else target
        source = _label_source(f"{instance}:{form.id}", inlets, field, label)
        pinned = pins.get(written)
        found.append(
            LabelRow(
                f"{instance}.{row}",
                (instance, form.id),
                f"{instance}.{swap}" if pinned is None else pinned,
                pinned is None,
                written,
                source,
                kind,
            )
        )
    return tuple(found)


def opened_rows(
    equation_ids: Sequence[str],
    labels: Mapping[tuple[str, str], Sequence[LabelRow]],
    values: Mapping[tuple[str, str], FormValue],
) -> tuple[str, ...]:
    """The row set at an opening: `equation_ids` (the spec's, declared) with each selected form's
    swapped rows replaced in place by its label rows."""
    swapped = {
        label.swapped: label.row
        for key, value in values.items()
        if value == PRESENT
        for label in labels.get(key, ())
    }
    return tuple(swapped.get(row, row) for row in equation_ids)
