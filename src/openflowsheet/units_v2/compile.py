"""The v2 unit compiler (ADR 0065 D1, D3, D6, D7; LINE07 slice SL-11).

`compile_units` turns bound v2 units into one backend-free `ProblemSpec` at one opening, and
computes the structure document v2 and `model_version` (`compile/structure_v2.py`). Per instance,
in the given order: `declare(binding)`, then `contribute(decl, wiring, material, mode)`; the
contribution is checked against the declaration (every declared row once, the owned variables and
parameters as declared); its state points are registered on the `MaterialModel` (ADR 0063 D7) at
the opening's active slot; each row's raw-read set is recorded (D6); the no-read rule and the
zero-flow coordinate (D7, D-S4) are applied and each declared form's label rows computed
(`units_v2.forms`; the attempt's system applies the swap, never the spec); each `RowSpecV2` is
lowered to an `EquationSpec` whose builder sees its instance's point handles (`units_v2.points`).

Ids (DECISION F6-S1-1): a compiled row is `<instance>.<row>` (a row id is in the manifest's name
alphabet, which holds no `.`, so the last `.` splits it), its origin `<model id>#<row>`; a point
is `<instance>#<point>` (D4's `#point` slot). Variables are the connections' slots in the given
connection order, then each instance's owned variables; parameters each instance's in declaration
order; then each specification's row `<S>#spec` (target - `<S>~p`, origin
`specification#variable`, no raw read) and parameter `<S>~p`, in the given order (D4, Amendment
6). A point's spec entries come from its `inputs` (D2, Amendment 6): a `{port}` source's slot or
a `{variable}` source's owned `<instance>~x[<name>]`; omitted, the amounts port's slots.

**Derived specifications** (sheet C3; DECISIONs F6-W5b2b-1, -2). A `SpecificationRow` with
`derived` (X, S) compiles, in the given order after the units' and before any `<S>#spec`, to: the
variable `<S>~x[X]` (X's kind; variables after the units' owned ones), pinned by `<S>#spec` as
any target; the XP point `<S>#xp` at S's amounts with spec (X, `P_S`), its X input `<S>~x[X]`,
registered like a unit point but always `equilibrium` with the method's candidates and no
declared phase (default (i); `opening` is not read for it); and the X-form row `<S>#xform`
(origin `specification#derived`, kind `heat_rate`): ṁ_S ĥ_S - Σ_p n_p h_p of the point, read
`amount_weighted` only (division-free, no raw read). Rows `<S>#spec`, `<S>#xform` follow in
that order. C5: the X-form row pins S's `h` for `units_v2.forms.label_rows`, so at a dormant
form of S's producer it is the row that leaves (`not_applicable`, `zero_flow`) and the unit's
declared swap row stays. On a routed outlet S (ADR 0065 D9) the target means S's routed
point's X (sheet C3; DECISION F6-W5b4a2-1): the XP point is at that point's amounts and P input,
the row is ṁ ĥ - Σ_p n_p h_p on its ĥ input (std.flash's drum: ṁ_D ĥ_D - Ḣ^TP(n_D, T, P_D),
applicable while the drum flows whatever S's phase), and C5's pin is that ĥ (ĥ_D). A routed
point that is not PH on one port's one substream refuses `derived_stream:<S>`.
`specification_degenerate(<S>)` is the T point's opening check (`MaterialModel.open`). Refused: S
not a material connection of the problem
(`specification_target_unknown`), S without an `h` slot or of more than one substream
(`construct_unavailable(derived_stream:<S>, F6-WO5)`), an X input that is already a variable
(an instance sharing S's id owns `x[X]`: `construct_unavailable(derived_input:<S>~x[X],
F6-WO5)`), an X without an XP point (`construct_unavailable(state_point_spec:<X>/P, F5-WO1)`).
X = `vapor_fraction` is a βP point (`("beta", "dimensionless")`, W3 rulings §17.4; finding
F6-W5b2b-F1 closed): served where the material model serves it, else its typed refusals.

**Signals** (ADR 0065 D10, `units_v2.signals`). After the derived X inputs, each signal's
`<c>~s`, then each derived probe target's X input `<c>~x[X]` (its XP point `<c>#xp`); after the
specifications' rows, each `<c>#probe`, then each derived probe's `<c>#xform`. Every row reads a
sunk parameter id as its signal's symbol, and the sunk ids leave the parameters. A probe target
that is not a variable of the problem is `specification_target_unknown(<c>)`, one of another kind
`signal_kind_mismatch(<c>)`.

**A unit's own blocks** (`units_v2.unit_blocks`) follow the material model's, in the units' order,
with their refusals.

Mode is per instance (ADR 0066 A-3). A unit bound in dynamic mode pairs its differential rows with
its holdup and rate-state columns; `units_v2.holdups` lowers the pairs to the problem's
differential map, a member of the spec and of the structure document (none for a steady problem).
A dynamic binding in a problem without a differential row is refused `mode_unsupported(dynamic)`
(ADR 0065 D18, E-F6-13; `CompileRefusedError`): nothing in it moves in time.

Refused typed (`CompileRefusedError`, I4), each with the work order that builds it: a selected
form whose labels have no target (`zero_flow_label:<instance>:<form>`, F6-WO5): a unit with one
material outlet connection labels it; with more, a form triggered by an outlet port of one
connection labels that connection and any other form the unit-owned `x[<field>]` of its one label
(std.flash's ĥ_D; DECISION F6-W5b4a-3); a point
whose amounts are rows, whose port carries more than one connection or more than one substream,
whose spec quantity is not a slot of its `{port}` input's connection, or whose input's quantity
kind is not the spec entry's (`state_point_spec:<q>/<k>`; all `state_point_*`, F6-WO5); a point,
or a connection under its producer's method, whose carried ids are not the method's components in
the method's order (`carried_components_mismatch`; F7-WO11: amounts are given by position); a point
the material model refuses (its code); `inactive_phase_read(<row>, <phase>)` (D6) at a `fixed`
opening, whose active set is the compile's (an `equilibrium` point's raw reads are judged per
opening by the route's problem, `application.v2_compiled_run.V2Problem`; F6-W4b3a); a
specification whose target is not a variable of the problem (`specification_target_unknown`),
whose kind is not the variable's (`quantity_kind_mismatch`), or that pins a variable a former one
pins (`specification_conflict`, naming both). Expression and template sources are refused by
`units_v2.binding` before a compile.

**Routed outlets** (ADR 0065 D9; DECISION F6-W4b2b-3). A contribution's `routing` entries (its
manifest's `phase_routing`, matching the declaration's `routing`) name an `equilibrium` point and
its ports; the unit writes no amount row for a routed port. The compiler adds, after the unit's
rows, one framework row per routed port and carried component, `<instance>.route_<port>_<k>`
(k the 0-based carried index; origin `framework#phase_routing`; the kind of the port's amount
slot), whose declared form is the port's amount `x[n_k]`: its residual and Jacobian rows are set
per opening by the attempt's system from the opened assignment (`port_k - sum_{p in port} n_p,k`,
`application/v2_compiled_run.V2Problem`), never from the spec. The rows depend on the routing
entry only, so the assignment moves neither the structure document nor `model_version`
(`routed` lists them). A routed point that is not an `equilibrium` point, a routing entry the
declaration does not hold, or a routed port of more than one connection raises `ValueError`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Final, Literal

from openflowsheet.compile.spec import EquationSpec, ProblemSpec, RowBuilder
from openflowsheet.compile.structure_v2 import (
    COMPILER_ID,
    compiler_sha256,
    spec_structure,
    v2_model_version,
)
from openflowsheet.material.layout import ConnectionLayout, SubstreamLayout
from openflowsheet.material.model import (
    Composition,
    Extent,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
    composition_key,
)
from openflowsheet.material.vid import VariableId
from openflowsheet.registry.tokens import Coded
from openflowsheet.units import KINDS, dimension_of
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.units_v2 import holdups, unit_blocks
from openflowsheet.units_v2.energy import (
    EnergyConnection,
    connected,
    connected_binding,
    port_reads,
)
from openflowsheet.units_v2.points import (
    BoundPoint,
    PointOutputs,
    handle,
    opening_refusals,
    record_raw_reads,
)
from openflowsheet.units_v2.rates import is_kinetic, rates_refused
from openflowsheet.units_v2.reacting import ReactingSystem, Records, reacting_system
from openflowsheet.units_v2.routing import Routing
from openflowsheet.units_v2.signals import SignalRow, probe_row_id, sunk
from openflowsheet.units_v2.types import (
    ContributionV2,
    Label,
    PointInput,
    RawRead,
    RowSpecV2,
    SpecificationRow,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    UnitModelV2,
    WiringV2,
    ZeroFlowFormInstance,
)

__all__ = [
    "CompileRefusedError",
    "CompiledUnitsV2",
    "PointOpening",
    "RoutedPoint",
    "UnitToCompile",
    "compile_units",
    "material_spec",
    "point_id",
    "row_id",
    "specification_row_id",
    "specification_value_id",
    "stream_methods",
    "unit_methods",
    "xform_row_id",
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
    ("beta", "molar"): "dimensionless",  # the molar vapour fraction (W3 rulings §17.4 item 1)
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
    """One instance: its model, its binding and its wiring; `inlets` and `outlets` its material
    connection ids in the revision's `connections` order (read only by zero-flow label rows)."""

    model: UnitModelV2
    binding: UnitBinding
    wiring: WiringV2
    inlets: tuple[str, ...] = ()
    outlets: tuple[str, ...] = ()


def unit_methods(unit: UnitToCompile, substream: str) -> str:
    """The `MaterialModel.state_point` key of `substream` under `unit`'s method set (F4-BND D3):
    its binding's one side's digest. A binding with more sides raises `ValueError` (per-side
    overrides are not built)."""
    (method_set,) = unit.binding.method_sets.values()
    return composition_key(substream, method_set)


def stream_methods(units: Sequence[UnitToCompile]) -> dict[str, str]:
    """By connection, the `state_point` key of its producer side (F4-BND §4.4): each unit's
    outlet's first substream under the unit's method set (`unit_methods`)."""
    found: dict[str, str] = {}
    for unit in units:
        layouts = {c.connection: c for port in unit.wiring.material.values() for c in port}
        for connection in unit.outlets:
            substream = layouts[connection].substreams[0].substream
            found[connection] = unit_methods(unit, substream)
    return found


@dataclass(frozen=True)
class PointOpening:
    """A point at the opening: its candidate slots (the method's phase models) and the active
    ones. `fixed` (SL-11): the active set is frozen at compile, one slot (the material model
    refuses more). `equilibrium` (SL-15): the material model registers the point with candidates
    `"method"` and the phase-attempt contract opens it (ADR 0064 D4), so every candidate slot may
    be active; `active` must then equal `candidates`."""

    candidates: tuple[str, ...]
    active: frozenset[str]
    mode: Literal["fixed", "equilibrium"] = "fixed"

    def __post_init__(self) -> None:
        if self.mode == "equilibrium" and self.active != frozenset(self.candidates):
            raise ValueError("an equilibrium opening holds every candidate slot as active")


@dataclass(frozen=True)
class RoutedPoint:
    """D9's framework rows of one routed point (module docstring): the routing entry, the
    compiled point id and per routed port (declaration order) its rows `(row id, amount variable
    id)` in carried order."""

    routing: Routing
    point: str
    ports: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]


@dataclass(frozen=True)
class CompiledUnitsV2:
    """The compiler's output: the spec, the declarations, the lowered rows with their raw-read
    sets (by compiled row id), the bound points (by compiled point id), the zero-flow coordinate,
    the attempt-signature entries, the structure document v2, `model_version` and every declared
    form's label rows (`labels`, by (instance, form)). `spec`, `structure` and `model_version` are
    those of the declared rows whatever form is selected (D7); `row_ids` is this opening's row set.
    """

    spec: ProblemSpec
    declarations: tuple[UnitDeclaration, ...]
    rows: Mapping[str, RowSpecV2]
    points: Mapping[str, BoundPoint]
    forms: Mapping[tuple[str, str], zero_flow.FormValue]
    signature: tuple[tuple[str, str, str], ...]
    structure: Mapping[str, object]
    model_version: str
    labels: Mapping[tuple[str, str], tuple[zero_flow.LabelRow, ...]] = MappingProxyType({})
    #: The routed points' framework rows by unit instance (module docstring).
    routed: Mapping[str, RoutedPoint] = MappingProxyType({})
    #: Each derived specification's XP point (module docstring): compiled point id -> its D2
    #: spec as a declaration records it (`material_spec` reads it), as `state_points` do.
    derived: Mapping[str, tuple[tuple[str, str], tuple[str, str]]] = MappingProxyType({})
    #: Per unit the declaration its own code reads (`reseed`, `initialize`), its energy ports
    #: unconnected (`units_v2.energy`); `declarations`' where it has no energy connection.
    contributed: tuple[UnitDeclaration, ...] = ()
    #: The energy connections the rows read (ADR 0065 D10).
    energies: tuple[EnergyConnection, ...] = ()

    @property
    def row_ids(self) -> tuple[str, ...]:
        """The row set at this compile's forms (`forms.opened_rows`)."""
        return zero_flow.opened_rows(self.spec.equation_ids, self.labels, self.forms)


def row_id(instance: str, row: str) -> str:
    return f"{instance}.{row}"


def point_id(instance: str, point: str) -> str:
    return f"{instance}#{point}"


def _unavailable(construct: str, foundation: str = POINT_FOUNDATION) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def _slots(connection: ConnectionLayout) -> dict[str, tuple[str, str]]:
    """A connection's single-valued slots (`h`, `T`, `P`) by field: (variable id, kind)."""
    return {
        slot.field: (connection.variable_id(slot), slot.quantity_kind)
        for slot in connection.slots
        if slot.substream is None
    }


def _one_connection(wiring: WiringV2, port: str) -> ConnectionLayout:
    connections = wiring.material.get(port, ())
    if len(connections) != 1:
        raise CompileRefusedError([_unavailable(f"state_point_port:{len(connections)}")])
    return connections[0]


def _spec_entry(quantity: str, kind: str) -> tuple[str, str]:
    """A D2 spec entry as the `MaterialModel`'s (quantity, quantity kind)."""
    if quantity == "T":
        return ("T", "temperature")
    if quantity == "P":
        return ("P", "pressure")
    found = _SPEC_KINDS.get((quantity, kind))
    if found is None:
        raise CompileRefusedError([_unavailable(f"state_point_spec:{quantity}/{kind}")])
    return (quantity, found)


def _owned_input(
    instance: str, name: str, owned: Mapping[str, str], node: int | None
) -> tuple[str, str]:
    """The id and quantity kind of the unit-owned `x[<name>]`; at `node` k its member k where it
    has the index."""
    vid = VariableId(tuple(instance.split("/")), "x", (name,)).render()
    vid = vid if node is None or f"{vid}[{node}]" not in owned else f"{vid}[{node}]"
    if vid not in owned:
        raise ValueError(f"{instance}: the point input {vid!r} is not an owned variable")
    return vid, owned[vid]


def _spec_input(
    instance: str,
    source: PointInput,
    entry: tuple[str, str],
    wiring: WiringV2,
    owned: Mapping[str, str],
    node: int | None = None,
) -> str:
    """The variable id that supplies the spec entry `entry` (D2 `inputs`, Amendment 6): a
    `{port}` source's slot, or a `{variable}` source's unit-owned `x[<name>]`; its quantity kind
    must be the entry's. At `node` k the variable is its member k where it has the index."""
    quantity, kind = entry
    expected = _spec_entry(quantity, kind)[1]
    if source[0] == "port":
        slots = _slots(_one_connection(wiring, source[1]))
        if quantity not in slots:
            raise CompileRefusedError([_unavailable(f"state_point_spec:{quantity}")])
        vid, found = slots[quantity]
    else:
        vid, found = _owned_input(instance, source[1], owned, node)
    if found != expected:
        raise CompileRefusedError([_unavailable(f"state_point_spec:{quantity}/{kind}")])
    return vid


def _extents(
    binding: UnitBinding, request: StatePointRequest, names: Sequence[str]
) -> tuple[Extent, ...]:
    """The extents of a point with `reacted` amounts, at its own node: one per reaction, ν by the
    component's position in `names`, the carried order."""
    if request.amounts[0] != "reacted":
        return ()
    if len(set(names)) != len(names):  # an amount by class has no ν of its own
        raise CompileRefusedError([_unavailable("state_point_substreams")])
    owner = tuple(binding.instance.split("/"))
    at = () if request.node is None else (str(request.node),)
    return tuple(
        Extent(
            VariableId(owner, "xi", (reaction.id, *at)).render(),
            tuple((names.index(c), p, q) for c, p, q in reaction.stoichiometry),
        )
        for reaction in binding.reactions
    )


def _feeding(
    request: StatePointRequest, wiring: WiringV2, port: str
) -> tuple[tuple[ConnectionLayout, ...], str]:
    """The connections of `port` whose amounts `request` takes, and their one substream."""
    if request.basis is None and request.amounts[0] == "port":
        connections: tuple[ConnectionLayout, ...] = (_one_connection(wiring, port),)
    else:  # every inlet: the point forms their sum (ADR 0082 D1, D3)
        connections = tuple(wiring.material.get(port, ()))
    if not connections or any(len(c.substreams) != 1 for c in connections):
        raise CompileRefusedError([_unavailable("state_point_substreams")])
    substream, *others = (c.substreams[0].substream for c in connections)
    if any(other != substream for other in others):
        raise CompileRefusedError([_unavailable("state_point_substreams")])
    return connections, substream


def _carried_names(layout: ConnectionLayout, substream: SubstreamLayout) -> tuple[str, ...]:
    """The ids of the amounts that `layout` carries in its `substream`, in order."""
    return tuple(str(layout.slots[i].index[0]) for i in substream.carried)


def _admit_carried(
    place: str, carried: Sequence[tuple[str, ...]], methods: str, material: MaterialModel
) -> None:
    """Refuse amounts whose ids (one tuple per inlet of `place`) are not the components of the
    method keyed `methods`, in its order: a point hands its method the amounts by position, so
    another order would give a wrong answer (F7-WO11). The ids are joined without a comma, at which
    `messages.legacy` splits a refusal's text."""
    composition = material.composition(methods)
    components = composition.provider.describe().components
    for names in carried:
        if names != components:
            params = {
                "place": place,
                "carried": " + ".join(names),
                "method": composition.method,
                "components": " + ".join(components),
            }
            raise CompileRefusedError([Coded("carried_components_mismatch", params)])


def _admit_connections(
    connections: Sequence[ConnectionLayout], producers: Mapping[str, str], material: MaterialModel
) -> None:
    """`_admit_carried` for every connection of one substream under its producer's method: the
    points that no unit asks for (a derived specification's, the verifier's, the stream table's)
    take a connection's amounts under that key, by position."""
    for layout in connections:
        if layout.connection in producers and len(layout.substreams) == 1:
            names = _carried_names(layout, layout.substreams[0])
            _admit_carried(layout.connection, [names], producers[layout.connection], material)


def _point_names(
    request: StatePointRequest, wiring: WiringV2, contribution: ContributionV2
) -> list[tuple[str, ...]]:
    """The ids of the amounts of an admitted `request` (`_point_inputs`), one tuple per inlet."""
    if request.amounts[0] == "holdup":
        return [holdups.carried(holdups.contents(contribution, request))]
    connections, _ = _feeding(request, wiring, str(request.amounts[1]))
    return [_carried_names(c, c.substreams[0]) for c in connections]


def _point_inputs(
    binding: UnitBinding,
    request: StatePointRequest,
    wiring: WiringV2,
    owned: Mapping[str, str],
    contribution: ContributionV2,
) -> tuple[StateInputs, str]:
    """The variable ids feeding `request` and the substream whose method evaluates it. Each spec
    entry comes from its `inputs` source (default: the amounts port's slot). A point over a
    volume's contents (`("holdup", <cv>)`) has the volume's `~N` columns as its amounts, and no
    default source."""
    instance = binding.instance
    if request.amounts[0] == "holdup":
        volume = holdups.contents(contribution, request)
        if request.inputs is None:
            raise ValueError(f"{instance}: point {request.id!r} over a holdup declares its inputs")
        first, second = request.inputs
        spec = (
            _spec_input(instance, first, request.spec[0], wiring, owned),
            _spec_input(instance, second, request.spec[1], wiring, owned),
        )
        return StateInputs((volume.amounts,), spec), volume.substream
    if request.amounts[0] not in ("port", "reacted"):
        raise CompileRefusedError([_unavailable("state_point_amounts:rows")])
    port = str(request.amounts[1])
    connections, substream = _feeding(request, wiring, port)
    inlets = tuple(
        tuple(c.variable_id(c.slots[i]) for i in c.substreams[0].carried) for c in connections
    )
    default: PointInput = ("port", port)
    first, second = request.inputs or (default, default)
    spec = (
        _spec_input(instance, first, request.spec[0], wiring, owned, request.node),
        _spec_input(instance, second, request.spec[1], wiring, owned, request.node),
    )
    names = _carried_names(connections[0], connections[0].substreams[0])
    return StateInputs(inlets, spec, _extents(binding, request, names)), substream


def material_spec(spec: Sequence[Sequence[str]]) -> tuple[tuple[str, str], tuple[str, str]]:
    """A D2 point spec (two (quantity, kind) pairs, as a declaration records it) as the
    `MaterialModel`'s; the verifier registers its own points with it (D-S6 (5))."""
    first, second = spec
    return _spec_entry(first[0], first[1]), _spec_entry(second[0], second[1])


def _material_spec(request: StatePointRequest) -> tuple[tuple[str, str], tuple[str, str]]:
    return material_spec(request.spec)


def _reacting(
    binding: UnitBinding, request: StatePointRequest, records: Records
) -> ReactingSystem | None:
    """The system whose rows a point with a `basis` conserves (`reacting_system`); None without."""
    if request.basis is None:
        return None
    found = reacting_system(request.basis, binding, records)
    if isinstance(found, tuple):
        raise CompileRefusedError([Coded(code, params) for code, params in found])
    return found


def _admit_rates(unit: UnitToCompile, records: Records, composed: Composition) -> None:
    """Refuse a unit whose reaction rates its method or records cannot serve (`rates_refused`)."""
    refused = rates_refused(unit.model.model_id, unit.binding, records, composed)
    if refused:
        raise CompileRefusedError([Coded(code, params) for code, params in refused])


def _bind_point(
    unit: UnitToCompile,
    request: StatePointRequest,
    owned: Mapping[str, str],
    material: MaterialModel,
    opening: PointOpening,
    contribution: ContributionV2,
) -> BoundPoint:
    """`unit`'s `request` registered on `material` under its side's method set (F4-BND §4.4)."""
    instance = unit.binding.instance
    inputs, substream = _point_inputs(unit.binding, request, unit.wiring, owned, contribution)
    active = tuple(slot for slot in opening.candidates if slot in opening.active)
    mixture = tuple(o for o in request.outputs if o in _MIXTURE)
    per_phase = tuple(o for o in request.outputs if o not in _MIXTURE)
    discovered = opening.mode == "equilibrium"
    if discovered:
        # n_p is the material model's per-phase amount (+0.0 at an inactive slot, Q5.R7)
        per_phase = per_phase + (() if "n" in per_phase else ("n",))
        policy = PhasePolicy("method", "equilibrium")
    else:
        policy = PhasePolicy(active)
    methods = composition_key(substream, unit.binding.method_sets[request.side])
    names = _point_names(request, unit.wiring, contribution)
    _admit_carried(point_id(instance, request.id), names, methods, material)
    records = material.components(methods)
    _admit_rates(unit, records, material.composition(methods))
    requested = OutputRequest(
        per_phase=per_phase,
        mixture=mixture,
        volumes=discovered and request.amounts[0] == "holdup",  # F7: v_p by slot
    )
    try:
        symbols = material.state_point(
            point_id(instance, request.id),
            inputs,
            _material_spec(request),
            methods,
            policy,
            requested,
            reacting=_reacting(unit.binding, request, records),
        )
    except StatePointRefusedError as refused:
        raise CompileRefusedError([refused.coded]) from None
    if discovered:
        _check_candidates(point_id(instance, request.id), opening, requested, symbols.outputs)
    return BoundPoint(
        request.id,
        opening.candidates,
        frozenset(opening.active),
        inputs.amounts,
        MappingProxyType(dict(symbols.outputs)),
        discovered,
        inputs.spec,
        len(inputs.inlets),
    )


def _check_candidates(
    point: str, opening: PointOpening, requested: OutputRequest, outputs: Mapping[str, str]
) -> None:
    """Raise `ValueError` unless an `equilibrium` point's candidates are the method's: each slot
    has its `requested` outputs, and there is no output beyond those and the mixture's."""
    found = tuple(slot for slot in opening.candidates if f"{slot}.n" in outputs)
    expected = len(requested.mixture) + len(found) * len(requested.per_phase)
    if found != opening.candidates or len(outputs) != expected:
        raise ValueError(
            f"{point}: the opening's candidates {opening.candidates} are not the method's"
        )


@dataclass(frozen=True)
class _BoundUnit:
    """One unit with its points bound at the opening: the declaration its own code reads
    (`CompiledUnitsV2.contributed`), its D3 declaration, its contribution, its points by their
    id in the contribution and its zero-flow forms' values."""

    unit: UnitToCompile
    contributed: UnitDeclaration
    declaration: UnitDeclaration
    contribution: ContributionV2
    points: Mapping[str, BoundPoint]
    forms: Mapping[tuple[str, str], zero_flow.FormValue]

    @property
    def requests(self) -> dict[str, StatePointRequest]:
        """The contribution's point requests by id."""
        return {request.id: request for request in self.contribution.state_points}


def _inactive(points: Mapping[str, BoundPoint]) -> frozenset[tuple[str, str]]:
    """The (point, slot) of every slot of `points` that is not active at the opening."""
    return frozenset(
        (p.point, slot) for p in points.values() for slot in p.slots if slot not in p.active
    )


def _bound_unit(
    unit: UnitToCompile,
    material: MaterialModel,
    opening: Mapping[str, PointOpening],
    energies: Sequence[EnergyConnection],
    state: Mapping[str, float],
) -> _BoundUnit:
    """`unit` declared and contributing (`_contributed`), its points registered on `material` at
    `opening` and its forms' values at `state`. Raises `ValueError` for a point `opening` does
    not hold."""
    instance = unit.binding.instance
    given, decl, contribution = _contributed(unit, material, energies)
    owned = {v.vid: v.quantity_kind for v in contribution.owned_variables}
    points: dict[str, BoundPoint] = {}
    for request in contribution.state_points:
        compiled = point_id(instance, request.id)
        if compiled not in opening:
            raise ValueError(f"the opening holds no phase set for point {compiled!r}")
        points[request.id] = _bind_point(
            unit, request, owned, material, opening[compiled], contribution
        )
    amounts = _port_amounts(unit, state)
    forms = zero_flow.coordinate_values(instance, contribution.forms, amounts, _inactive(points))
    return _BoundUnit(unit, given, decl, contribution, points, forms)


def _label_target(
    unit: UnitToCompile,
    form: ZeroFlowFormInstance,
    layouts: Mapping[str, ConnectionLayout],
    kinds: Mapping[str, str],
) -> tuple[list[ConnectionLayout], tuple[str, str] | None] | None:
    """What `form`'s labels write (DECISION F6-W5b4a-3): the unit's one outlet connection; else,
    for a form triggered by an outlet port of one connection, that connection; else the
    unit-owned `x[<field>]` of its one label (std.flash's ĥ_D); else `None` (refused)."""
    outlets = [layouts[c] for c in unit.outlets]
    if len(outlets) == 1 or all(Label(*label).variable is not None for label in form.labels):
        return outlets, None  # a label that names its variable reads no outlet
    if form.trigger[0] == "port":
        found = [
            layouts[c.connection]
            for c in unit.wiring.material.get(form.trigger[1], ())
            if c.connection in unit.outlets
        ]
        if len(found) == 1:
            return found, None
    if len(form.labels) == 1:
        instance = unit.binding.instance
        vid = VariableId(tuple(instance.split("/")), "x", (form.labels[0][1],)).render()
        if vid in kinds:
            return [], (vid, kinds[vid])
    return None


def _label_rows(
    bound: _BoundUnit,
    layouts: Mapping[str, ConnectionLayout],
    kinds: Mapping[str, str],
    pins: Mapping[str, str],
) -> tuple[dict[tuple[str, str], tuple[zero_flow.LabelRow, ...]], list[Coded]]:
    """The label rows of each of the unit's forms, by (instance, form), and the refusal of each
    selected form whose labels have no target (`pins` as for `forms.label_rows`)."""
    unit, declaration = bound.unit, bound.declaration
    instance = declaration.instance
    inlets = [layouts[c] for c in unit.inlets]
    labels: dict[tuple[str, str], tuple[zero_flow.LabelRow, ...]] = {}
    refusals: list[Coded] = []
    for form in zero_flow.without_void(instance, bound.contribution.forms, pins):
        written = _label_target(unit, form, layouts, kinds)
        if written is not None:
            outlets, owned = written
            labels[(instance, form.id)] = zero_flow.label_rows(
                instance, form, inlets, outlets, declaration.rows, pins, owned, kinds
            )
        elif bound.forms[(instance, form.id)] == zero_flow.PRESENT:
            refusals.append(_unavailable(f"zero_flow_label:{instance}:{form.id}"))
    return labels, refusals


def _routed_rows(bound_unit: _BoundUnit) -> tuple[RoutedPoint | None, list[RowSpecV2]]:
    """The instance's routed point and its framework rows (module docstring)."""
    unit, decl = bound_unit.unit, bound_unit.declaration
    contribution, local = bound_unit.contribution, bound_unit.points
    if decl.routing != tuple((r.point, r.ports) for r in contribution.routing):
        raise ValueError(f"{decl.instance}: the contribution's routing is not the declared one")
    if not contribution.routing:
        return None, []
    if len(contribution.routing) != 1:
        raise ValueError(f"{decl.instance}: one routed point per instance (the coordinate's)")
    (routing,) = contribution.routing
    bound = local.get(routing.point)
    if bound is None or not bound.discovered:
        raise ValueError(f"{decl.instance}: routed point {routing.point!r} is not equilibrium")
    rows: list[RowSpecV2] = []
    ports = []
    for port in routing.ports:
        connection = _one_connection(unit.wiring, port)
        found = []
        for k, slot in enumerate(
            connection.slots[i] for sub in connection.substreams for i in sub.carried
        ):
            vid = connection.variable_id(slot)
            row = f"route_{port}_{k}"

            def declared(x, o, p, a, vid=vid):  # type: ignore[no-untyped-def]
                return x[vid]

            equation = EquationSpec(row, declared, "algebraic", origin="framework#phase_routing")
            kind = slot.quantity_kind
            rows.append(RowSpecV2(equation, kind, tuple(dimension_of(kind))))
            found.append((row_id(decl.instance, row), vid))
        if len(found) * bound.inlets != len(bound.amounts):
            raise ValueError(f"{decl.instance}: {port!r} does not carry the point's components")
        ports.append((port, tuple(found)))
    return RoutedPoint(routing, point_id(decl.instance, routing.point), tuple(ports)), rows


def _lowered(
    build: RowBuilder, points: Mapping[str, BoundPoint], own: Mapping[str, str] | None = None
) -> RowBuilder:
    def lowered(symbols, outputs, parameters, algebra):  # type: ignore[no-untyped-def]
        return build(symbols, PointOutputs(outputs, symbols, points, own=own), parameters, algebra)

    return lowered


@dataclass(frozen=True)
class _UnitRows:
    """One unit's rows lowered: its routed point, each row by its compiled id with its raw reads,
    the equations in the same order, and the `inactive_phase_read` refusals."""

    routed: RoutedPoint | None
    rows: Mapping[str, RowSpecV2]
    equations: Sequence[EquationSpec]
    refusals: Sequence[Coded]


def _unit_rows(bound: _BoundUnit, reading: _Reading) -> _UnitRows:
    """The unit's own rows, then its routed point's framework rows, each over the unit's points."""
    instance, points = bound.declaration.instance, bound.points
    routed, framework = _routed_rows(bound)
    clash = {r.equation.equation_id for r in framework} & set(bound.declaration.rows)
    if clash:
        raise ValueError(f"{instance}: rows {sorted(clash)} are the framework's routed rows")
    model = bound.unit.model.model_id
    given = [(row, f"{model}#{row.equation.equation_id}") for row in bound.contribution.rows]
    given += [(row, row.equation.origin) for row in framework]
    rows: dict[str, RowSpecV2] = {}
    equations: list[EquationSpec] = []
    own = unit_blocks.names(bound.contribution)
    for row, origin in given:
        equation = row.equation
        compiled = row_id(instance, equation.equation_id)
        rows[compiled] = replace(row, raw_reads=reading.raw(equation.build, points))
        build = _lowered(equation.build, points, own)
        equations.append(EquationSpec(compiled, build, equation.accumulation, origin=origin))
    recorded = [(compiled, row.raw_reads) for compiled, row in rows.items()]
    return _UnitRows(routed, rows, equations, opening_refusals(recorded, _inactive(points)))


def specification_value_id(specification: str) -> str:
    """D4 (Amendment 6): a specification's value, `<S>~p` (`p` without an index)."""
    return VariableId(tuple(specification.split("/")), "p").render()


def specification_row_id(specification: str) -> str:
    """D4 (Amendment 6): a specification's row, `<S>#spec`."""
    return f"{specification}#spec"


def _specification_row(row: SpecificationRow) -> RowSpecV2:
    target, value = row.target, specification_value_id(row.id)

    def pinned(x, o, p, a):  # type: ignore[no-untyped-def]
        return x[target] - p[value]

    equation = EquationSpec(
        specification_row_id(row.id), pinned, "algebraic", origin="specification#variable"
    )
    return RowSpecV2(equation, row.kind, row.dimension)


def xform_row_id(specification: str) -> str:
    """Sheet C3: a derived specification's X-form row, `<S>#xform` (DECISION F6-W5b2b-2)."""
    return f"{specification}#xform"


#: Sheet C3's X -> the XP point's D2 spec entry; `vapor_fraction` is the βP point (W3 rulings
#: §17.4; finding F6-W5b2b-F1 closed).
_XP_SPECS: Final[Mapping[str, tuple[str, str]]] = {
    "T": ("T", "specific"),
    "vapor_fraction": ("beta", "molar"),
}
_XP_POINT: Final = "xp"


@dataclass(frozen=True)
class _Derived:
    """One derived specification lowered (module docstring): its row, its stream's `h` slot and
    the X-form row over the bound XP point."""

    specification: SpecificationRow
    h: str
    row: RowSpecV2
    point: BoundPoint
    spec: tuple[tuple[str, str], tuple[str, str]]


@dataclass(frozen=True)
class _DerivedInputs:
    """What an X-form row is written on: amounts (with their substream and molar masses), ĥ and
    P. A plain connection's own slots; a routed outlet's the routed point's inputs (sheet C3)."""

    amounts: tuple[str, ...]
    substream: SubstreamLayout
    h: str
    pressure: str


#: A routed point's spec, the one sheet C3's X-form row can be written on: (ĥ, P) (std.flash).
_ROUTED_SPEC: Final = (("h", "specific_enthalpy"), ("P", "pressure"))


def _routed_input(
    unit: UnitToCompile, bound: BoundPoint | None, request: StatePointRequest | None
) -> _DerivedInputs | None:
    """A routed outlet's point inputs, where the point is PH on one port's amounts."""
    if (
        bound is None
        or request is None
        or request.amounts[0] != "port"
        or _material_spec(request) != _ROUTED_SPEC
    ):
        return None
    (substream, *rest) = _one_connection(unit.wiring, request.amounts[1]).substreams
    if rest:
        return None
    h, pressure = bound.spec_inputs
    return _DerivedInputs(bound.amounts, substream, h, pressure)


def _routed_inputs(
    units: Sequence[_BoundUnit],
) -> dict[str, _DerivedInputs | None]:
    """By connection name, each routed outlet's point inputs (sheet C3: a derived target on a
    routed outlet means its point's X); `None` where the point is not PH on one port's
    amounts. An outlet of a point with a conserved basis carries all its phases: it is not here."""
    found: dict[str, _DerivedInputs | None] = {}
    for one in units:
        requests = one.requests
        for routing in one.contribution.routing:
            bound, request = one.points.get(routing.point), requests.get(routing.point)
            if request is not None and request.basis is not None:
                continue  # its amounts are the inlets': the outlet's own slots (ADR 0082 D1)
            inputs = _routed_input(one.unit, bound, request)
            carrying = [c for port in routing.ports for c in one.unit.wiring.material.get(port, ())]
            found.update((c.connection, inputs) for c in carrying)
    return found


@dataclass(frozen=True)
class _Lowering:
    """What a derived specification is lowered against: the material model its XP point is
    registered on, the variables' quantity kinds and, by connection, the layouts, the routed
    outlets' point inputs (`_routed_inputs`) and the producer keys (`stream_methods`)."""

    material: MaterialModel
    kinds: Mapping[str, str]
    layouts: Mapping[str, ConnectionLayout]
    routed: Mapping[str, _DerivedInputs | None]
    producers: Mapping[str, str]


def _derived_inputs(name: str, lowering: _Lowering) -> _DerivedInputs | None:
    """What an X-form row on the stream `name` is written on: a routed outlet's point inputs, else
    the connection's own slots; `None` where the stream has no `h` or `P`, or not one substream,
    or is a routed outlet `_routed_inputs` gives none for."""
    if name in lowering.routed:
        return lowering.routed[name]
    layout = lowering.layouts[name]
    fields = _slots(layout)
    if "h" not in fields or "P" not in fields or len(layout.substreams) != 1:
        return None
    (substream,) = layout.substreams
    amounts = tuple(layout.variable_id(layout.slots[i]) for i in substream.carried)
    return _DerivedInputs(amounts, substream, fields["h"][0], fields["P"][0])


def _derived(row: SpecificationRow, lowering: _Lowering) -> _Derived | Coded:
    """`row`'s XP point registered (under the stream's producer key, F4-BND §4.4)
    and its X-form row on the stream's `_derived_inputs`, or its refusal."""
    assert row.derived is not None
    quantity, name = row.derived
    if name not in lowering.layouts:
        return Coded("specification_target_unknown", {"specification": row.id})
    inputs = _derived_inputs(name, lowering)
    if inputs is None:
        return _unavailable(f"derived_stream:{name}")
    if quantity not in _XP_SPECS:
        return _unavailable(f"state_point_spec:{quantity}/P", "F5-WO1")
    substream, amounts = inputs.substream, inputs.amounts
    h, pressure = inputs.h, inputs.pressure
    spec = (_XP_SPECS[quantity], ("P", "specific"))
    point = point_id(row.id, _XP_POINT)
    try:
        symbols = lowering.material.state_point(
            point,
            StateInputs((amounts,), (row.target, pressure)),
            material_spec(spec),
            # a stream no compiled unit produces keeps the bare key (one composition only)
            lowering.producers.get(name, substream.substream),
            PhasePolicy("method", "equilibrium"),
            OutputRequest(per_phase=("h", "n"), mixture=()),
            # (T, P) may not fix the state (sheet C3); (β, P) is refused typed where it would not
            degenerate=(
                Coded("specification_degenerate", {"specification": row.id})
                if quantity == "T"
                else None
            ),
        )
    except StatePointRefusedError as refused:  # a method without a βP point (W3 rulings §17.4)
        return refused.coded
    slots = tuple(dict.fromkeys(name.partition(".")[0] for name in symbols.outputs))
    bound = BoundPoint(
        _XP_POINT,
        slots,
        frozenset(slots),
        amounts,
        MappingProxyType(dict(symbols.outputs)),
        True,
        (row.target, pressure),
    )
    masses = substream.molar_masses

    def xform(x, o, p, a):  # type: ignore[no-untyped-def]
        xp = handle(o, _XP_POINT)
        mass = masses[0] * x[amounts[0]]
        for m, amount in zip(masses[1:], amounts[1:], strict=True):
            mass = mass + m * x[amount]
        enthalpy = xp.amount_weighted("h", slots[0])
        for slot in slots[1:]:
            enthalpy = enthalpy + xp.amount_weighted("h", slot)
        return mass * x[h] - enthalpy

    origin = "specification#derived"
    equation = EquationSpec(xform_row_id(row.id), xform, "algebraic", origin=origin)
    found = RowSpecV2(equation, "heat_rate", tuple(dimension_of("heat_rate")))
    return _Derived(row, h, found, bound, spec)


@dataclass(frozen=True)
class _Reading:
    """The ids a row builder can read when its raw reads are recorded: the problem's variables,
    its points' outputs and the units' parameters."""

    variables: tuple[str, ...]
    outputs: tuple[str, ...]
    parameters: tuple[str, ...]

    def raw(self, build: RowBuilder, points: Mapping[str, BoundPoint]) -> frozenset[RawRead]:
        """The raw reads of `build` over `points`."""
        return record_raw_reads(build, points, self.variables, self.outputs, self.parameters)


def _xform(found: _Derived, reading: _Reading) -> tuple[RowSpecV2, EquationSpec]:
    """A derived lowering's X-form row with its raw reads, and its equation over its XP point."""
    local = {_XP_POINT: found.point}
    build = found.row.equation.build
    return replace(found.row, raw_reads=reading.raw(build, local)), replace(
        found.row.equation, build=_lowered(build, local)
    )


def _specification_rows(
    specifications: Sequence[SpecificationRow], derived: Sequence[_Derived], reading: _Reading
) -> list[tuple[RowSpecV2, EquationSpec]]:
    """Each `<S>#spec`, a derived one's `<S>#xform` after it (`_xform`; the raw reads are point
    reads only, so the parameter ids read are immaterial)."""
    xforms = {d.specification.id: d for d in derived}
    found: list[tuple[RowSpecV2, EquationSpec]] = []
    for specification in specifications:
        row = _specification_row(specification)
        found.append((row, row.equation))
        if specification.id in xforms:
            found.append(_xform(xforms[specification.id], reading))
    return found


def _probe_row(signal: SignalRow) -> RowSpecV2:
    """The row `<c>#probe`: `x[<c>~s] - x[t]` (`units_v2.signals`)."""
    variable, target = signal.variable, signal.probed.target

    def probe(x, o, p, a):  # type: ignore[no-untyped-def]
        return x[variable] - x[target]

    equation = EquationSpec(probe_row_id(signal.id), probe, "algebraic", origin="signal#probe")
    return RowSpecV2(equation, signal.kind, signal.dimension)


def _signal_rows(
    signals: Sequence[SignalRow], probes: Sequence[_Derived], reading: _Reading
) -> list[tuple[RowSpecV2, EquationSpec]]:
    """Each `<c>#probe`, then each derived probe's `<c>#xform` (`_xform`)."""
    found = [(row, row.equation) for row in map(_probe_row, signals)]
    found.extend(_xform(p, reading) for p in probes)
    return found


def _sunk(
    signals: Sequence[SignalRow],
    equations: list[EquationSpec],
    parameters: list[tuple[str, float]],
) -> tuple[list[EquationSpec], list[tuple[str, float]]]:
    """D10's sinks: every equation reading each sunk id as its signal's symbol, the sunk ids out
    of the parameters; the inputs themselves when nothing is sunk."""
    sinks = {s.sink: s.variable for s in signals if s.sink is not None}
    if not sinks:
        return equations, parameters
    if not sinks.keys() <= {pid for pid, _ in parameters}:
        raise ValueError(f"a signal sink is not a parameter of the problem: {sorted(sinks)}")
    return (
        [replace(e, build=sunk(e.build, sinks)) for e in equations],
        [(pid, value) for pid, value in parameters if pid not in sinks],
    )


def _derived_rows(
    rows: Sequence[SpecificationRow], lowering: _Lowering
) -> tuple[list[_Derived], list[Coded]]:
    """Each derived row of `rows` (a specification's, or a probe's under its connection id,
    `units_v2.signals`) lowered by `_derived`, and the refusals, each in order. An X input that is
    already a variable is `derived_input`."""
    found: list[_Derived] = []
    refusals: list[Coded] = []
    for row in rows:
        if row.derived is None:
            continue
        if row.target in lowering.kinds:  # a unit's own `x[X]` under the specification's id
            refusals.append(_unavailable(f"derived_input:{row.target}"))
            continue
        lowered = _derived(row, lowering)
        if isinstance(lowered, Coded):
            refusals.append(lowered)
        else:
            found.append(lowered)
    return found, refusals


def _lowered_probes(
    signals: Sequence[SignalRow], lowering: _Lowering
) -> tuple[list[SignalRow], list[_Derived], list[Coded]]:
    """The signals from a probe, their probe targets lowered and the refusals (`_derived_rows`); a
    signal from a unit port (`std.pid`'s `out`) has none, its `<c>~s` is that unit's owned
    variable."""
    probed = [s for s in signals if s.probe is not None]
    return probed, *_derived_rows([s.probed for s in probed], lowering)


def _signal_refusals(
    signals: Sequence[SignalRow], kinds: Mapping[str, str], lowered: frozenset[str]
) -> list[Coded]:
    """A probe target that is not a variable of the problem, or not of the signal's kind; a
    derived target not `lowered` was refused by `_derived_rows`."""
    found: list[Coded] = []
    for signal in signals:
        target = signal.probed.target
        if signal.probed.derived is not None and signal.id not in lowered:
            continue
        if target not in kinds:
            found.append(Coded("specification_target_unknown", {"specification": signal.id}))
        elif kinds[target] != signal.kind:
            found.append(Coded("signal_kind_mismatch", {"connection": signal.id}))
    return found


def _specification_refusals(
    specifications: Sequence[SpecificationRow], kinds: Mapping[str, str]
) -> list[Coded]:
    """A target that is not a variable of the problem, of another kind, or pinned twice."""
    found: list[Coded] = []
    pinned: dict[str, str] = {}
    for row in specifications:
        if row.target not in kinds:
            found.append(Coded("specification_target_unknown", {"specification": row.id}))
        elif kinds[row.target] != row.kind:
            found.append(Coded("quantity_kind_mismatch", {"specification": row.id}))
        elif row.target in pinned:
            found.append(
                Coded(
                    "specification_conflict",
                    {"specification": row.id, "conflicts_with": pinned[row.target]},
                )
            )
        else:
            pinned[row.target] = row.id
    return found


@dataclass(frozen=True)
class _Stated:
    """What the revision states beside its units, lowered (module docstring): its specifications,
    the derived ones' lowering, its signals from a probe and their derived targets' lowering."""

    specifications: Sequence[SpecificationRow]
    derived: Sequence[_Derived]
    probed: Sequence[SignalRow]
    probes: Sequence[_Derived]

    @property
    def columns(self) -> list[tuple[str, str]]:
        """The variables these add, in the problem's order, each with its quantity kind."""
        return [
            *((d.specification.target, d.specification.kind) for d in self.derived),
            *((s.variable, s.kind) for s in self.probed),
            *((p.specification.target, p.specification.kind) for p in self.probes),
        ]

    @property
    def pins(self) -> dict[str, str]:
        """The row that pins a variable, by variable (as for `forms.label_rows`); the X-form row's
        entry replaces a specification's on the same variable."""
        found = {s.target: specification_row_id(s.id) for s in self.specifications}
        # C5: a derived specification's X-form row reads the point S's `h` leaves dormant at
        found.update((d.h, xform_row_id(d.specification.id)) for d in self.derived)
        return found

    @property
    def xp_points(self) -> dict[str, _Derived]:
        """Each derived lowering by its XP point's compiled id."""
        lowered = (*self.derived, *self.probes)
        return {point_id(d.specification.id, _XP_POINT): d for d in lowered}

    def refusals(self, kinds: Mapping[str, str]) -> list[Coded]:
        """The refusals of the targets against the problem's variables, `kinds`; a derived one
        that is not lowered was refused by `_derived_rows`."""
        lowered = {d.specification.id for d in self.derived}
        checked = [s for s in self.specifications if s.derived is None or s.id in lowered]
        probes = frozenset(p.specification.id for p in self.probes)
        return [
            *_specification_refusals(checked, kinds),
            *_signal_refusals(self.probed, kinds, probes),
        ]

    def rows(self, reading: _Reading) -> list[tuple[RowSpecV2, EquationSpec]]:
        return [
            *_specification_rows(self.specifications, self.derived, reading),
            *_signal_rows(self.probed, self.probes, reading),
        ]


def _stated(
    specifications: Sequence[SpecificationRow],
    signals: Sequence[SignalRow],
    lowering: _Lowering,
) -> tuple[_Stated, list[Coded]]:
    """The specifications and the signals from a probe with their derived rows lowered, and those
    rows' refusals."""
    derived, refusals = _derived_rows(specifications, lowering)
    probed, probes, unprobed = _lowered_probes(signals, lowering)
    return _Stated(specifications, derived, probed, probes), [*refusals, *unprobed]


def _checked(decl: UnitDeclaration, rows: Sequence[RowSpecV2], owned: Sequence[str]) -> None:
    given = [row.equation.equation_id for row in rows]
    if sorted(given) != sorted(decl.rows) or len(set(given)) != len(given):
        raise ValueError(
            f"{decl.instance}: the contribution's rows {given} are not the declared {decl.rows}"
        )
    if tuple(owned) != decl.owned_variables:
        raise ValueError(f"{decl.instance}: owned variables differ from the declaration")


def _port_amounts(unit: UnitToCompile, state: Mapping[str, float]) -> dict[str, list[float]]:
    """Each material port's carried amounts at the opening's `state`, NaN where it has none."""
    return {
        port: [
            state.get(c.variable_id(c.slots[i]), float("nan"))
            for c in layouts
            for sub in c.substreams
            for i in sub.carried
        ]
        for port, layouts in unit.wiring.material.items()
    }


def _contributed(
    unit: UnitToCompile, material: MaterialModel, energies: Sequence[EnergyConnection]
) -> tuple[UnitDeclaration, UnitDeclaration, ContributionV2]:
    """The unit's declaration with its energy ports unconnected (its own code's), its D3
    declaration, and its contribution reading its energy connections (`units_v2.energy`)."""
    given = unit.model.declare(unit.binding)
    contribution = unit.model.contribute(given, unit.wiring, material, unit.binding.mode)
    _checked(given, contribution.rows, [v.vid for v in contribution.owned_variables])
    missing = holdups.unavailable(given.instance, contribution)
    if missing:
        raise CompileRefusedError([_unavailable(c, holdups.DYNAMIC_FOUNDATION) for c in missing])
    reads = port_reads(energies, unit.binding.instance)
    if not reads:
        return given, given, contribution
    decl = unit.model.declare(connected_binding(unit.binding, energies))
    return given, decl, connected(contribution, reads)


def _sources(
    configuration_sha256: str,
    data_lock_sha256: str,
    templates: Sequence[tuple[str, str]],
    connections: Sequence[ConnectionLayout],
    declarations: Sequence[UnitDeclaration],
) -> tuple[tuple[str, str, str], ...]:
    """The structure sources (role, id, sha256) of ADR 0065 D3 in their order, (role, id) in UTF-8
    bytes: the run's, then the ones the compiler reads itself."""
    found = [
        ("configuration", "", configuration_sha256),
        ("data_lock", "", data_lock_sha256),
        *(("template", path, template) for path, template in templates),
        ("compiler", COMPILER_ID, compiler_sha256()),
        *{("definition", c.definition, c.definition_sha256) for c in connections},
        *(("unit", d.instance, d.declaration_sha256) for d in declarations),
    ]
    return tuple(sorted(found, key=lambda s: (s[0].encode("utf-8"), s[1].encode("utf-8"))))


def _from_zero(binding: UnitBinding) -> bool:
    """Whether amounts of the unit start at 0 and enter: a holdup's, a kinetic extent's."""
    return binding.mode == "dynamic" or is_kinetic(binding)


def compile_units(
    units: Sequence[UnitToCompile],
    connections: Sequence[ConnectionLayout],
    material: MaterialModel,
    opening: Mapping[str, PointOpening],
    *,
    configuration_sha256: str,
    data_lock_sha256: str,
    state: Mapping[str, float] | None = None,
    specifications: Sequence[SpecificationRow] = (),
    signals: Sequence[SignalRow] = (),
    energies: Sequence[EnergyConnection] = (),
    templates: Sequence[tuple[str, str]] = (),
) -> CompiledUnitsV2:
    """Compile `units` at `opening` (by compiled point id) into one `ProblemSpec` (module
    docstring). `connections` are the problem's material connections in variable order; `state`
    (by variable id) is the opening's state, read only by port-triggered zero-flow forms;
    `specifications` (`units_v2.binding.specification_rows`, in the revision's order) are
    lowered after every unit's rows and parameters; `signals` (`units_v2.binding.signal_rows`,
    `units_v2.signals`) after the specifications. Each energy connection (`units_v2.energy`) is
    one variable after the units' own; the units it joins read it in place of their port's.
    `templates` (`units_v2.templates.flatten`: each flattened instance path and its template's
    `content_hash`) are the `template` sources (D13). A dynamic unit, and one with
    rates (its extents start at 0), sets `material.entering`,
    before the first point is registered, so it holds for every point of the problem."""
    material.entering |= any(_from_zero(u.binding) for u in units)
    bound = [_bound_unit(unit, material, opening, energies, state or {}) for unit in units]
    columns = _unit_columns(connections, bound)
    layouts = {c.connection: c for c in connections}
    producers = stream_methods(units)
    _admit_connections(connections, producers, material)
    lowering = _Lowering(material, dict(columns), layouts, _routed_inputs(bound), producers)
    stated, refusals = _stated(specifications, signals, lowering)
    columns += [(e.variable, e.kind) for e in energies]
    columns += stated.columns
    kinds = dict(columns)
    brought = [(b.declaration.instance, b.contribution) for b in bound]
    blocks, block_inputs = unit_blocks.joined(material.blocks(), material.block_inputs(), brought)
    outputs = unit_blocks.outputs_of(*blocks)
    reading = _Reading(
        tuple(vid for vid, _ in columns),
        outputs,
        tuple(pid for b in bound for pid, _ in b.contribution.parameters),
    )
    refusals += unit_blocks.refusals(brought, kinds, frozenset(outputs))
    pins = stated.pins
    labels: dict[tuple[str, str], tuple[zero_flow.LabelRow, ...]] = {}
    routed: dict[str, RoutedPoint] = {}
    rows: dict[str, RowSpecV2] = {}
    equations: list[EquationSpec] = []
    for b in bound:
        written, unlabelled = _label_rows(b, layouts, kinds, pins)
        lowered = _unit_rows(b, reading)
        labels.update(written)
        rows.update(lowered.rows)
        equations.extend(lowered.equations)
        refusals += [*unlabelled, *lowered.refusals]
        if lowered.routed is not None:
            routed[b.declaration.instance] = lowered.routed
    refusals += stated.refusals(kinds)
    for row, equation in stated.rows(reading):
        rows[row.equation.equation_id] = row
        equations.append(equation)
    parameters = [given for b in bound for given in b.contribution.parameters]
    parameters += [(specification_value_id(s.id), s.value) for s in specifications]
    equations, parameters = _sunk(signals, equations, parameters)
    if refusals:
        raise CompileRefusedError(refusals)

    declarations = tuple(b.declaration for b in bound)
    spec = ProblemSpec(
        label="",
        variable_ids=reading.variables,
        equations=tuple(equations),
        parameter_ids=tuple(pid for pid, _ in parameters),
        parameters=dict(parameters),
        blocks=blocks,
        block_inputs=block_inputs,
        structure_sources=_sources(
            configuration_sha256, data_lock_sha256, templates, connections, declarations
        ),
    )
    spec = _with_differential_map(spec, [(b.declaration, b.contribution) for b in bound])
    structure = spec_structure(spec)
    version = v2_model_version(configuration_sha256, structure)
    spec = replace(spec, label=version.partition("@")[0])
    spec.validate()
    points = {point_id(b.unit.binding.instance, p): v for b in bound for p, v in b.points.items()}
    points.update((point, d.point) for point, d in stated.xp_points.items())
    forms = {form: value for b in bound for form, value in b.forms.items()}
    return CompiledUnitsV2(
        spec,
        declarations,
        MappingProxyType(rows),
        MappingProxyType(points),
        MappingProxyType(forms),
        zero_flow.signature_entries(forms),
        MappingProxyType(structure),
        version,
        MappingProxyType(labels),
        MappingProxyType(routed),
        MappingProxyType({point: d.spec for point, d in stated.xp_points.items()}),
        tuple(b.contributed for b in bound),
        tuple(energies),
    )


def _unit_columns(
    connections: Sequence[ConnectionLayout], units: Sequence[_BoundUnit]
) -> list[tuple[str, str]]:
    """The connections' variables, then the units' owned ones, each with its quantity kind."""
    found = [(c.variable_id(slot), slot.quantity_kind) for c in connections for slot in c.slots]
    found += [(v.vid, v.quantity_kind) for b in units for v in b.contribution.owned_variables]
    return found


def _with_differential_map(
    spec: ProblemSpec, units: Sequence[tuple[UnitDeclaration, ContributionV2]]
) -> ProblemSpec:
    """`spec`, holding its sources, with the units' differential map, or the refusal of the first
    unit whose pairs are wrong."""
    refusals = (holdups.unit_problem(*unit, KINDS) for unit in units)
    refusal = next(filter(None, refusals), None)
    if refusal is not None:
        raise CompileRefusedError([refusal])
    spec = replace(spec, differential_map=holdups.lowered_map(units, spec.equation_ids))
    if spec.differential_map is None and any(decl.mode == "dynamic" for decl, _ in units):
        raise CompileRefusedError([Coded("mode_unsupported", {"mode": "dynamic"})])
    return spec
