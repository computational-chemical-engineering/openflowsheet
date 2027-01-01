"""The `UnitModelV2` protocol and the types it exchanges (ADR 0065 D1, D3).

A v2 unit is pure in `declare` (no state, no property call) and contributes rows against a
`WiringV2` that hands it layout slots and variable ids, never an id to parse. v1's `UnitModel`,
`Contribution` and `EquationSpec` are untouched; `RowSpecV2` is new and the v2 compiler (F6-S1)
lowers it to an `EquationSpec`. Dynamic mode's members (ADR 0066 D2, D4, D8: `holdups`,
`differential_pairs`, `transfers`) are `()` for a steady unit; `units_v2.holdups` lowers them. The
discrete states and event functionals of ADR 0066 A-3 come with the scenario (F7-WO5).

Three collaborators are not built yet and are typed `Any` here, each named where it is used:
`MaterialModel` (ADR 0063, F4-WO4a), the opening view and the re-seed value (ADR 0064 and D8, the
F5 contract and F6-WO4).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Literal, NamedTuple, Protocol

from openflowsheet.canonical import document_sha256
from openflowsheet.units_v2.routing import Routing

if TYPE_CHECKING:
    from openflowsheet.compile.spec import EquationSpec
    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.material.layout import ConnectionLayout, MaterialState
    from openflowsheet.thermo import PropertyStatus

__all__ = [
    "DECLARATION_FORMAT",
    "BoundConnection",
    "BoundRate",
    "BoundReaction",
    "CausalUnitModelV2",
    "ContributionV2",
    "HoldupDecl",
    "Label",
    "Mode",
    "OpeningView",
    "OwnedVariable",
    "ParameterValue",
    "PointInput",
    "RawRead",
    "ReseedValue",
    "RowSpecV2",
    "SpecificationRow",
    "StatePointRequest",
    "TransferDecl",
    "UnitBinding",
    "UnitDeclaration",
    "UnitEvaluationV2",
    "UnitModelV2",
    "WiringV2",
    "ZeroFlowFormInstance",
    "algebraic_row",
]

DECLARATION_FORMAT = "openflowsheet-unit-declaration-v1"

type Mode = Literal["steady", "dynamic"]
#: ADR 0063's `MaterialModel` (F4-WO4a); not built yet.
type MaterialModel = Any
#: A state-point spec: two (quantity, kind) pairs (D2).
type PointSpec = tuple[tuple[str, str], tuple[str, str]]
#: A source of one state-point spec value (D2 `inputs`, Amendment 6): `("port", <port>)`, that
#: port's one connection's slot, or `("variable", <name>)`, the unit-owned `x[<name>]`.
type PointInput = tuple[Literal["port", "variable"], str]


def _frozen(mapping: Mapping[str, Any]) -> Mapping[str, Any]:
    return MappingProxyType(dict(mapping))


@dataclass(frozen=True)
class BoundConnection:
    """One connection on a port, in the port's order, with its definition's SHA (`None` for an
    energy or signal connection) and its carried index (ADR 0065 D1 as amended, F5-WO2b Q5 (a)):
    the index of each carried amount slot as the connection's `n` renders it inside the
    brackets, in the layout's carried order (ADR 0062 D8); `()` for an energy or signal
    connection and where no layout exists. `declare` may name rows by it; owned variable and
    parameter ids never read it."""

    connection: str
    definition_sha256: str | None
    carried: tuple[str, ...]


#: An instance parameter's value as a unit's factory and `UnitBinding` take it (D1 as amended by
#: Amendment 9-3): a quantity in SI, a string (a choice or a component), or a carried-indexed
#: parameter's values by component in the binding's carried order.
type ParameterValue = float | str | Mapping[str, float]


@dataclass(frozen=True)
class BoundRate:
    """The `power_law` rate of one reaction (ADR 0082 D6), in SI: r = k a^orders, or reversible k
    (a^orders - a^(orders + ν)/K), k = k_ref exp(-(E_a/R)(1/T - 1/T_ref)), per reactor volume;
    `orders` holds the non-zero ones in the binding's carried order."""

    driving: Literal["partial_pressure", "fugacity", "concentration"]
    k_ref: float
    t_ref: float
    e_a: float
    orders: tuple[tuple[str, float], ...]
    reversible: bool


@dataclass(frozen=True)
class BoundReaction:
    """One of an instance's reactions (Amendment 9-1): its id and, for each non-zero coefficient
    in the binding's carried order, (component, p, q): the coefficient is the rational p / q (ADR
    0062 D11), used in a row or a check as the double nearest it (`p / q` on Python ints).
    `kinetics` is its rate, for a unit whose manifest requires one."""

    id: str
    stoichiometry: tuple[tuple[str, int, int], ...]
    kinetics: BoundRate | None = None


@dataclass(frozen=True)
class UnitBinding:
    """D1: what `declare` reads. `instance` is the instance path (D13); `parameters` the
    validated values by name; `ports` the ordered connections per port; `method_sets` the method
    set's SHA per side (ADR 0063 D5; one side `main` by default); `mode` the run's; `reactions`
    the instance's reactions (Amendment 9-1; `()` for a unit whose manifest declares none)."""

    instance: str
    parameters: Mapping[str, ParameterValue]
    ports: Mapping[str, tuple[BoundConnection, ...]]
    method_sets: Mapping[str, str]
    mode: Mode
    reactions: tuple[BoundReaction, ...] = ()

    def __post_init__(self) -> None:
        for name in ("parameters", "ports", "method_sets"):
            object.__setattr__(self, name, _frozen(getattr(self, name)))


@dataclass(frozen=True)
class StatePointRequest:
    """A state point the unit asks for (D2 `state_points`, D6): its id, side, amounts (`("port",
    <port>)`, `("rows", (<row id>, ...))` or, in dynamic mode, `("holdup", <control volume>)`: the
    volume's contents, whose extensive outputs are J or m3, not flows), spec and outputs;
    candidates are the method's. `inputs[i]` supplies `spec[i]`; `None` (the manifest omits
    `inputs`) is the amounts port twice. `basis` (ADR 0082 D1; `None`: the components) puts the
    point at chemical equilibrium: it conserves the elements, or what the instance's reactions
    conserve; its amounts are then those of every connection of the port. `("reacted", <port>,
    <extent>)` (ADR 0082 D3) is what the instance's reactions leave of every connection of the port;
    with a `node` k the point is member k of its index, its id `<point>.<k>`, and the extents and an
    input `("variable", ...)` with the index are read at k."""

    id: str
    side: str
    amounts: (
        tuple[Literal["port", "holdup"], str]
        | tuple[Literal["rows"], tuple[str, ...]]
        | tuple[Literal["reacted"], str, str]
    )
    spec: PointSpec
    outputs: tuple[str, ...]
    candidates: Literal["method"] = "method"
    inputs: tuple[PointInput, PointInput] | None = None
    basis: Literal["elements", "references"] | None = None
    node: int | None = None


class Label(NamedTuple):
    """A label row of a zero-flow form (D7): its id, the field it writes and its value. `variable`
    is the internal variable a label on `xi` or `x` writes (ADR 0082 D4)."""

    row: str
    field: Literal["h", "T", "xi", "x"]
    label: Literal["first_inlet", "zero"]
    variable: str | None = None


@dataclass(frozen=True)
class ZeroFlowFormInstance:
    """A declared zero-flow form for this instance (D7): its trigger (`("port", <port>)` or
    `("phase_inactive", <point>, <slot>)`), the rows it swaps and its label rows, each a `Label`
    or its members `(row, field, label)`. A manifest's `{ports: [...]}` trigger (ADR 0084) has no
    form here yet: `binding.admit` refuses its unit (X27-WO5)."""

    id: str
    trigger: tuple[str, ...]
    swap: tuple[str, ...]
    labels: tuple[Label | tuple[str, str, str], ...]


@dataclass(frozen=True)
class UnitDeclaration:
    """D3's canonical declaration of one instance. Numeric parameter values and raw-read sets are
    not in it. `model` is (id, version, descriptor_sha256, self_sha256); `ports` holds per port
    its connection ids and their definition's SHA; `state_points` per point (id, spec, candidates
    rendering, side); `routing` per routed point its ports."""

    instance: str
    model: tuple[str, str, str, str]
    mode: Mode
    ports: tuple[tuple[str, tuple[str, ...], str | None], ...]
    sides: tuple[tuple[str, str], ...]
    structural_parameters: Mapping[str, float | str | bool]
    state_points: tuple[tuple[str, PointSpec, str, str], ...]
    control_volumes: tuple[str, ...]
    rows: tuple[str, ...]
    owned_variables: tuple[str, ...]
    parameters: tuple[str, ...]
    forms: tuple[str, ...]
    routing: tuple[tuple[str, tuple[str, ...]], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "structural_parameters", _frozen(self.structural_parameters))

    def as_document(self) -> dict[str, Any]:
        """The `unit-declaration.schema.json` document."""
        return {
            "declaration_format": DECLARATION_FORMAT,
            "instance": self.instance,
            "model": list(self.model),
            "mode": self.mode,
            "ports": [
                {"port": port, "connections": list(connections), "definition_sha256": sha}
                for port, connections, sha in self.ports
            ],
            "sides": [{"side": side, "method_set_sha256": sha} for side, sha in self.sides],
            "structural_parameters": dict(self.structural_parameters),
            "state_points": [
                {
                    "id": point,
                    "spec": [list(pair) for pair in spec],
                    "candidates": rendering,
                    "side": side,
                }
                for point, spec, rendering, side in self.state_points
            ],
            "control_volumes": list(self.control_volumes),
            "rows": list(self.rows),
            "owned_variables": list(self.owned_variables),
            "parameters": list(self.parameters),
            "forms": list(self.forms),
            "routing": [{"point": point, "ports": list(ports)} for point, ports in self.routing],
        }

    @property
    def declaration_sha256(self) -> str:
        """D3: `document_sha256` of the declaration document."""
        return document_sha256(self.as_document())


@dataclass(frozen=True)
class WiringV2:
    """D1: each material port's connections as `MaterialLayout` connection parts (ADR 0062 D8),
    and each energy or signal port's variable ids, in the port's connection order; `kinds` each
    signal port variable's quantity kind and its dimension (ADR 0001 D1.2), its connection's
    (`std.pid`'s kinds are its loop's, read at binding: DECISION F6-WO7b-2)."""

    material: Mapping[str, tuple[ConnectionLayout, ...]]
    variables: Mapping[str, tuple[str, ...]]
    kinds: Mapping[str, tuple[str, tuple[int, ...]]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "material", _frozen(self.material))
        object.__setattr__(self, "variables", _frozen(self.variables))
        object.__setattr__(self, "kinds", _frozen(self.kinds))


@dataclass(frozen=True, order=True)
class RawRead:
    """One `raw` access of a state point's slot while a row was built (D6)."""

    point: str
    slot: str
    output: str


@dataclass(frozen=True)
class RowSpecV2:
    """D1: an `EquationSpec` with its quantity kind, dimension (ADR 0001 D1.2's exponent vector)
    and the build-time raw-read set (D6; row metadata, in no identity document).

    `tolerance` is the row's own residual tolerance in the kind's unit, for the solver and the
    verifier alike, in place of the policy's for the kind (`None`; X27 design section 5.3)."""

    equation: EquationSpec
    quantity_kind: str
    dimension: tuple[int, ...]
    raw_reads: frozenset[RawRead] = frozenset()
    tolerance: float | None = None

    def __post_init__(self) -> None:
        if self.tolerance is not None and not 0.0 < self.tolerance < math.inf:
            raise ValueError(f"{self.equation.equation_id}: row tolerance {self.tolerance!r}")


def algebraic_row(
    row: str,
    build: Any,
    quantity_kind: str,
    dimension: tuple[int, ...],
    tolerance: float | None = None,
) -> RowSpecV2:
    """A steady algebraic `RowSpecV2` over `EquationSpec(row, build, "algebraic")`: the one
    constructor a unit module needs (ADR 0065 D16's import rule keeps `compile.spec` out of
    `std.*`)."""
    from openflowsheet.compile.spec import EquationSpec

    equation = EquationSpec(row, build, "algebraic")
    return RowSpecV2(equation, quantity_kind, dimension, tolerance=tolerance)


@dataclass(frozen=True)
class OwnedVariable:
    """A variable the unit owns (D4's id), its quantity kind and its role. A column of the
    differential map (ADR 0066 D4) has its pair's kind as its role: `holdup` or `rate_state`."""

    vid: str
    quantity_kind: str
    role: str


@dataclass(frozen=True)
class SpecificationRow:
    """A `fixed` specification with a `{variable}` target, resolved (D4, Amendment 6): its id,
    the target's variable id, its quantity kind and its value in SI (ADR 0016 D5's reader), and
    the kind's dimension (ADR 0001 D1.2's exponent vector, for the row's `RowSpecV2`). The
    compiler lowers it to the parameter `<id>~p` and the row `<id>#spec`: target - `<id>~p`.

    `derived` is `(X, S)` for a `{derived: X, stream: S}` target (sheet C3): `target` is then the
    specification's X input `<id>~x[X]`, a variable the compiler adds, pinned by `<id>#spec`,
    that feeds the XP point `<id>#xp` of the X-form row `<id>#xform` (`units_v2.compile`)."""

    id: str
    target: str
    kind: str
    value: float
    dimension: tuple[int, ...]
    derived: tuple[str, str] | None = None


@dataclass(frozen=True)
class HoldupDecl:
    """A control volume of the instance in dynamic mode (ADR 0066 D4, from the manifest's
    `control_volumes`): its id, the side whose method set its contents use, their substream, its
    `~N` variable ids in the carried order, its zero-holdup form's id or `None`, and the id of the
    parameter that is its volume, in m3 (`None`: the volume takes no `fills` start)."""

    cv: str
    side: str
    substream: str
    amounts: tuple[str, ...]
    zero_holdup_form: str | None = None
    volume: str | None = None


@dataclass(frozen=True)
class TransferDecl:
    """A transfer between two rows of the instance (ADR 0066 D8): the term of `build` is added to
    the row `into` and subtracted from the row `source`."""

    id: str
    into: str
    source: str
    build: Any


@dataclass(frozen=True)
class DiscreteState:
    """An assigned state (ADR 0066 D5, A-4): constant between events, changed only by an event's
    action. With `values` it is integer-valued, a `discrete_state` coordinate of the signature;
    `adjacent` are the changes (from, to) its owner allows, `None` for any. With `values` `None` it
    is real-valued: the parameter of the problem whose id is `id` (`z[<name>]`, ADR 0065 D4), of
    the kind `quantity_kind`."""

    id: str
    owner: str
    values: tuple[int, ...] | None
    initial: float
    adjacent: tuple[tuple[int, int], ...] | None = None
    quantity_kind: str = "dimensionless"

    def __post_init__(self) -> None:
        if self.values is not None and self.initial not in self.values:
            raise ValueError(f"discrete state {self.id!r}: {self.initial} is not one of its values")


@dataclass(frozen=True)
class EventAction:
    """One write of an event (D5): `assign` a discrete state, `set` a parameter, or `empty` a
    control volume. `value` is a number, or the id of the functional output that gives it on the
    state before the event group; `None` for `empty`."""

    kind: Literal["assign", "set", "empty"]
    target: str
    value: float | str | None = None

    def __post_init__(self) -> None:
        if (self.value is None) != (self.kind == "empty"):
            raise ValueError(f"action {self.kind!r} on {self.target!r}: value {self.value!r}")


@dataclass(frozen=True)
class EventFunctional:
    """An event a dynamic unit declares: a built-in program of its own (D5, D9). `build` is a row
    builder over the problem's variables and parameters; it reads no state-point output (`o` is
    empty). `quantity_kind` is the function's kind, whose floor the policy document registers."""

    id: str
    quantity_kind: str
    build: Any
    direction: Literal["rising", "falling", "either"]
    priority: int = 0
    actions: tuple[EventAction, ...] = ()


@dataclass(frozen=True)
class ContributionV2:
    """D1: what one instance adds in its mode. `parameters` are (parameter id, value) in
    declaration order; `blocks` are the unit's own opaque blocks and `block_inputs` the variable
    ids feeding each, by block id (`units_v2.unit_blocks`); `routing` the manifest's
    `phase_routing` entries (D9): the compiler adds each routed port's per-component amount rows,
    so the unit's rows hold none (DECISION F6-W4b2b-3).

    The last five are dynamic mode's (ADR 0066 D4, D5, D8), `()` in steady mode: the control
    volumes, each differential row (its declared id) with the owned variable it gives the rate of,
    the transfers between rows, the assigned states and the events of the unit's own."""

    rows: tuple[RowSpecV2, ...] = ()
    owned_variables: tuple[OwnedVariable, ...] = ()
    parameters: tuple[tuple[str, float], ...] = ()
    state_points: tuple[StatePointRequest, ...] = ()
    forms: tuple[ZeroFlowFormInstance, ...] = ()
    blocks: tuple[Any, ...] = ()
    routing: tuple[Routing, ...] = ()
    holdups: tuple[HoldupDecl, ...] = ()
    differential_pairs: tuple[DifferentialPair, ...] = ()
    transfers: tuple[TransferDecl, ...] = ()
    discrete_states: tuple[DiscreteState, ...] = ()
    event_functionals: tuple[EventFunctional, ...] = ()
    block_inputs: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "block_inputs", _frozen(self.block_inputs))


@dataclass(frozen=True)
class UnitEvaluationV2:
    """D1: the causal evaluator's answer: outlet states per port, energy and work per port, and
    the status. On any status but `ok` nothing else is set (no partial answer), as v1's
    `UnitEvaluation`."""

    status: PropertyStatus
    outlets: Mapping[str, tuple[MaterialState, ...]] = field(default_factory=dict)
    energy: Mapping[str, float] = field(default_factory=dict)
    work: Mapping[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("outlets", "energy", "work"):
            object.__setattr__(self, name, _frozen(getattr(self, name)))
        if self.status != "ok" and (self.outlets or self.energy or self.work):
            raise ValueError(
                f"a unit evaluation with status {self.status!r} carries no outlet, energy or work"
            )


@dataclass(frozen=True)
class OpeningView:
    """D8 (kind `unit_code`, F6-W4b3b): what `reseed` sees of the opening it re-seeds at.
    `values` is the opening's state by variable id, every seed of the pass before this one
    applied; `material` the unit's material wiring; `point(<local point id>, overrides)` is
    that point of the unit evaluated at `values` with `overrides` (variable id -> value)
    written over them, opened first when the point is `equilibrium` (ADR 0064 D4), as a
    mapping output symbol -> value (`<slot>.<output>`, a point output's own name). A refused
    evaluation raises as `MaterialModel.evaluate` does."""

    instance: str
    values: Mapping[str, float]
    point: Callable[[str, Mapping[str, float]], Mapping[str, float]]
    #: The unit's material wiring (`WiringV2.material`): port -> its connections.
    material: Mapping[str, Sequence[ConnectionLayout]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", _frozen(self.values))
        object.__setattr__(self, "material", _frozen(self.material))


@dataclass(frozen=True)
class ReseedValue:
    """What `reseed` returns (D8): the outlet's re-seeded `h` (J/kg on `mat-v1`) and the owned
    variables re-seeded with it (an owned `{variable}` input of a point, from the value its tie
    row gives at the opening, sheet C6; Amendment 6), by variable id."""

    h: float
    owned: Mapping[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "owned", _frozen(self.owned))


class UnitModelV2(Protocol):
    """D1's protocol. `model_id` and `version` are the `unit_model` descriptor's. `evaluate`,
    `reseed` and `initialize` exist iff the manifest declares them (`causal_evaluation`, a
    `unit_code` reactivation, an initializer)."""

    model_id: str
    version: str

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        """Pure: no state, no property call."""

    def contribute(
        self,
        decl: UnitDeclaration,
        wiring: WiringV2,
        material: MaterialModel,
        mode: Mode,
    ) -> ContributionV2: ...


class CausalUnitModelV2(UnitModelV2, Protocol):
    """A v2 unit with the optional members of D1."""

    def evaluate(
        self,
        decl: UnitDeclaration,
        inlets: Mapping[str, Sequence[MaterialState]],
        material: MaterialModel,
    ) -> UnitEvaluationV2: ...

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue: ...

    def initialize(
        self,
        decl: UnitDeclaration,
        inlets: Mapping[str, Sequence[MaterialState]],
        material: MaterialModel,
    ) -> Mapping[str, float]: ...
