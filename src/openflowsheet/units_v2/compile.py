"""The v2 unit compiler (ADR 0065 D1, D3, D6, D7; LINE07 slice SL-11).

`compile_units` turns bound v2 units into one backend-free `ProblemSpec` at one opening, and
computes the structure document v2 and `model_version` (`compile/structure_v2.py`). Per instance,
in the given order: `declare(binding)`, then `contribute(decl, wiring, material, mode)`; the
contribution is checked against the declaration (every declared row once, the owned variables and
parameters as declared); its state points are registered on the `MaterialModel` (ADR 0063 D7) at
the opening's active slot; each row's raw-read set is recorded (D6); the no-read rule and the
zero-flow coordinate (D7, D-S4) are applied; each `RowSpecV2` is lowered to an `EquationSpec`
whose builder sees its instance's point handles (`units_v2.points`).

Ids (DECISION F6-S1-1): a compiled row is `<instance>.<row>` (a row id is in the manifest's name
alphabet, which holds no `.`, so the last `.` splits it), its origin `<model id>#<row>`; a point
is `<instance>#<point>` (D4's `#point` slot). Variables are the connections' slots in the given
connection order, then each instance's owned variables; parameters each instance's in declaration
order.

Refused typed (`CompileRefusedError`, I4), each with the work order that builds it:
a dynamic mode (`mode:dynamic`, F6-WO5, which builds E-F6-13's `mode_unsupported`); a selected
zero-flow form (`zero_flow_form:present`, F6-WO4 W4b); a point whose amounts are rows, whose port
carries more than one connection or more than one substream, or whose spec quantity is not a slot
of the port's connection (`state_point_*`, F6-WO5); a point the material model refuses (its code);
`inactive_phase_read(<row>, <phase>)` (D6). Expression and template sources are refused by
`units_v2.binding` before a compile.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Final

from openflowsheet.compile.spec import EquationSpec, ProblemSpec, RowBuilder
from openflowsheet.compile.structure_v2 import (
    COMPILER_ID,
    compiler_sha256,
    structure_document_v2,
    v2_model_version,
)
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.model import (
    MaterialModel,
    MethodBlock,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.units_v2.points import (
    BoundPoint,
    PointOutputs,
    opening_refusals,
    record_raw_reads,
)
from openflowsheet.units_v2.types import (
    RowSpecV2,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    UnitModelV2,
    WiringV2,
)

__all__ = [
    "CompileRefusedError",
    "CompiledUnitsV2",
    "PointOpening",
    "UnitToCompile",
    "compile_units",
    "point_id",
    "row_id",
]

#: The work order that builds what the point binding here refuses (the `std.*` seed's points).
POINT_FOUNDATION: Final = "F6-WO5"
#: D2's state-point spec kinds -> `MaterialModel`'s quantity kinds, per quantity.
_SPEC_KINDS: Final[Mapping[tuple[str, str], str]] = {
    ("h", "specific"): "specific_enthalpy",
    ("h", "molar"): "molar_enthalpy",
    ("h", "extensive"): "enthalpy_flow",
    ("s", "specific"): "specific_entropy",
    ("s", "molar"): "molar_entropy",
    ("s", "extensive"): "entropy_flow",
}
_MIXTURE: Final = frozenset({"T", "enthalpy_flow", "entropy_flow"})


class CompileRefusedError(Exception):
    """The compile is refused with typed codes (sorted, unique)."""

    def __init__(self, refusals: Sequence[Coded]) -> None:
        unique = {coded.sort_key(): coded for coded in refusals}
        self.refusals = tuple(unique[key] for key in sorted(unique))
        super().__init__(", ".join(coded.code for coded in self.refusals))


@dataclass(frozen=True)
class UnitToCompile:
    """One instance: its model, its binding and its wiring."""

    model: UnitModelV2
    binding: UnitBinding
    wiring: WiringV2


@dataclass(frozen=True)
class PointOpening:
    """A point at the opening: its candidate slots (the method's phase models) and the active
    ones (π = 1 in the slice: the material model refuses more than one)."""

    candidates: tuple[str, ...]
    active: frozenset[str]


@dataclass(frozen=True)
class CompiledUnitsV2:
    """The compiler's output: the spec, the declarations, the lowered rows with their raw-read
    sets (by compiled row id), the bound points (by compiled point id), the zero-flow coordinate,
    the attempt-signature entries, the structure document v2 and `model_version`."""

    spec: ProblemSpec
    declarations: tuple[UnitDeclaration, ...]
    rows: Mapping[str, RowSpecV2]
    points: Mapping[str, BoundPoint]
    forms: Mapping[tuple[str, str], zero_flow.FormValue]
    signature: tuple[tuple[str, str, str], ...]
    structure: Mapping[str, object]
    model_version: str
    sources: tuple[tuple[str, str, str], ...] = field(default=())


def row_id(instance: str, row: str) -> str:
    return f"{instance}.{row}"


def point_id(instance: str, point: str) -> str:
    return f"{instance}#{point}"


def _unavailable(construct: str, foundation: str = POINT_FOUNDATION) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def _slot_ids(connection: ConnectionLayout) -> dict[str, str]:
    """A connection's single-valued slots (`h`, `T`, `P`) by field."""
    return {
        slot.field: connection.variable_id(slot)
        for slot in connection.slots
        if slot.substream is None
    }


def _point_inputs(request: StatePointRequest, wiring: WiringV2) -> tuple[StateInputs, str]:
    """The variable ids feeding `request` and the substream whose method evaluates it."""
    if request.amounts[0] != "port":
        raise CompileRefusedError([_unavailable("state_point_amounts:rows")])
    port = request.amounts[1]
    connections = wiring.material.get(port, ())
    if len(connections) != 1:
        raise CompileRefusedError([_unavailable(f"state_point_port:{len(connections)}")])
    (connection,) = connections
    if len(connection.substreams) != 1:
        raise CompileRefusedError([_unavailable("state_point_substreams")])
    (substream,) = connection.substreams
    amounts = tuple(connection.variable_id(connection.slots[i]) for i in substream.carried)
    single = _slot_ids(connection)
    spec_ids = []
    for quantity, _ in request.spec:
        if quantity not in single:
            raise CompileRefusedError([_unavailable(f"state_point_spec:{quantity}")])
        spec_ids.append(single[quantity])
    return StateInputs(amounts, (spec_ids[0], spec_ids[1])), substream.substream


def _material_spec(request: StatePointRequest) -> tuple[tuple[str, str], tuple[str, str]]:
    def one(quantity: str, kind: str) -> tuple[str, str]:
        if quantity == "T":
            return ("T", "temperature")
        if quantity == "P":
            return ("P", "pressure")
        found = _SPEC_KINDS.get((quantity, kind))
        if found is None:
            raise CompileRefusedError([_unavailable(f"state_point_spec:{quantity}/{kind}")])
        return (quantity, found)

    first, second = request.spec
    return one(*first), one(*second)


def _bind_point(
    instance: str,
    request: StatePointRequest,
    wiring: WiringV2,
    material: MaterialModel,
    opening: PointOpening,
) -> BoundPoint:
    inputs, substream = _point_inputs(request, wiring)
    active = tuple(slot for slot in opening.candidates if slot in opening.active)
    mixture = tuple(o for o in request.outputs if o in _MIXTURE)
    per_phase = tuple(o for o in request.outputs if o not in _MIXTURE)
    try:
        symbols = material.state_point(
            point_id(instance, request.id),
            inputs,
            _material_spec(request),
            substream,
            PhasePolicy(active),
            OutputRequest(per_phase=per_phase, mixture=mixture),
        )
    except StatePointRefusedError as refused:
        raise CompileRefusedError([refused.coded]) from None
    return BoundPoint(
        request.id,
        opening.candidates,
        frozenset(opening.active),
        inputs.n,
        MappingProxyType(dict(symbols.outputs)),
    )


def _lowered(build: RowBuilder, points: Mapping[str, BoundPoint]) -> RowBuilder:
    def lowered(symbols, outputs, parameters, algebra):  # type: ignore[no-untyped-def]
        return build(symbols, PointOutputs(outputs, symbols, points), parameters, algebra)

    return lowered


def _checked(decl: UnitDeclaration, rows: Sequence[RowSpecV2], owned: Sequence[str]) -> None:
    given = [row.equation.equation_id for row in rows]
    if sorted(given) != sorted(decl.rows) or len(set(given)) != len(given):
        raise ValueError(
            f"{decl.instance}: the contribution's rows {given} are not the declared {decl.rows}"
        )
    if tuple(owned) != decl.owned_variables:
        raise ValueError(f"{decl.instance}: owned variables differ from the declaration")


def compile_units(
    units: Sequence[UnitToCompile],
    connections: Sequence[ConnectionLayout],
    material: MaterialModel,
    opening: Mapping[str, PointOpening],
    *,
    configuration_sha256: str,
    data_lock_sha256: str,
    state: Mapping[str, float] | None = None,
) -> CompiledUnitsV2:
    """Compile `units` at `opening` (by compiled point id) into one `ProblemSpec` (module
    docstring). `connections` are the problem's material connections in variable order; `state`
    (by variable id) is the opening's state, read only by port-triggered zero-flow forms."""
    variable_ids = [c.variable_id(slot) for c in connections for slot in c.slots]
    declarations: list[UnitDeclaration] = []
    equations: list[EquationSpec] = []
    rows: dict[str, RowSpecV2] = {}
    points: dict[str, BoundPoint] = {}
    parameter_ids: list[str] = []
    parameters: dict[str, float] = {}
    values: dict[tuple[str, str], zero_flow.FormValue] = {}
    refusals: list[Coded] = []
    staged: list[
        tuple[UnitToCompile, UnitDeclaration, tuple[RowSpecV2, ...], dict[str, BoundPoint]]
    ]
    staged = []

    for unit in units:
        instance = unit.binding.instance
        if unit.binding.mode != "steady":
            raise CompileRefusedError([_unavailable(f"mode:{unit.binding.mode}")])
        decl = unit.model.declare(unit.binding)
        contribution = unit.model.contribute(decl, unit.wiring, material, "steady")
        _checked(decl, contribution.rows, [v.vid for v in contribution.owned_variables])
        local: dict[str, BoundPoint] = {}
        for request in contribution.state_points:
            compiled = point_id(instance, request.id)
            if compiled not in opening:
                raise ValueError(f"the opening holds no phase set for point {compiled!r}")
            local[request.id] = _bind_point(
                instance, request, unit.wiring, material, opening[compiled]
            )
            points[compiled] = local[request.id]
        port_amounts = {
            port: [
                (state or {}).get(c.variable_id(c.slots[i]), float("nan"))
                for c in layouts
                for sub in c.substreams
                for i in sub.carried
            ]
            for port, layouts in unit.wiring.material.items()
        }
        inactive = frozenset(
            (p.point, slot) for p in local.values() for slot in p.slots if slot not in p.active
        )
        values.update(
            zero_flow.coordinate_values(instance, contribution.forms, port_amounts, inactive)
        )
        variable_ids.extend(v.vid for v in contribution.owned_variables)
        for pid, value in contribution.parameters:
            parameter_ids.append(pid)
            parameters[pid] = value
        declarations.append(decl)
        staged.append((unit, decl, contribution.rows, local))

    outputs = [name for block in material.blocks() for name in _outputs_of(block)]
    for unit, decl, unit_rows, local in staged:
        instance = decl.instance
        recorded = []
        for row in unit_rows:
            reads = record_raw_reads(
                row.equation.build, local, variable_ids, outputs, parameter_ids
            )
            compiled_id = row_id(instance, row.equation.equation_id)
            rows[compiled_id] = replace(row, raw_reads=reads)
            recorded.append((compiled_id, reads))
            equations.append(
                EquationSpec(
                    compiled_id,
                    _lowered(row.equation.build, local),
                    row.equation.accumulation,
                    origin=f"{unit.model.model_id}#{row.equation.equation_id}",
                )
            )
        inactive = frozenset(
            (p.point, slot) for p in local.values() for slot in p.slots if slot not in p.active
        )
        refusals.extend(opening_refusals(recorded, inactive))
    refusals.extend(zero_flow.present_refusals(values))
    if refusals:
        raise CompileRefusedError(refusals)

    spec = ProblemSpec(
        label="",
        variable_ids=tuple(variable_ids),
        equations=tuple(equations),
        parameter_ids=tuple(parameter_ids),
        parameters=parameters,
        blocks=material.blocks(),
        block_inputs=material.block_inputs(),
    )
    sources = [
        ("compiler", COMPILER_ID, compiler_sha256()),
        ("configuration", "", configuration_sha256),
        ("data_lock", "", data_lock_sha256),
        *{("definition", c.definition, c.definition_sha256) for c in connections},
        *(("unit", d.instance, d.declaration_sha256) for d in declarations),
    ]
    structure = structure_document_v2(
        spec.variable_ids,
        spec.equation_ids,
        spec.parameter_ids,
        spec.row_accumulation,
        sources,
    )
    version = v2_model_version(configuration_sha256, structure)
    spec = replace(spec, label=version.partition("@")[0])
    spec.validate()
    return CompiledUnitsV2(
        spec,
        tuple(declarations),
        MappingProxyType(rows),
        MappingProxyType(points),
        MappingProxyType(values),
        zero_flow.signature_entries(values),
        MappingProxyType(structure),
        version,
        tuple(sorted(set(sources), key=lambda s: (s[0].encode("utf-8"), s[1].encode("utf-8")))),
    )


def _outputs_of(block: MethodBlock) -> tuple[str, ...]:
    return tuple(f"{block.block_id}.{name}" for name in block.output_ids)
