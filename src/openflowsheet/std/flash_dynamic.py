"""`std.flash.dynamic`, the dynamic variant of `std.flash` (design note F7-refresh 3.7; ADR 0066):
a vertical drum that holds its contents and lets them out through two valves or pumps.

Ports as `std.flash`: `inlet` (one connection), the routed outlets `vapor` and `liquid`, and `duty`
(energy into the contents). One control volume `cv`; its point `contents` is PH(n = the held
amounts, `x[h]`, `x[p]`). A manifest's volume and point ids are disjoint, so they differ.

Owned, in this order: `x[h]` and `x[p]` of the contents, `x[level]`, `x[flow_vapor]`,
`x[flow_liquid]`, `Q[duty]`, the held amounts `~N[<c>]` and the internal energy `~U`. Rows:

- `n_hold[<c>]` (`n_hold` alone for one component): dN/dt = n_in - n_vapor - n_liquid;
- `u_hold`: dU/dt = mdot_in h_in - mdot_vapor h_vapor - mdot_liquid h_liquid + Q;
- `energy_state`: U - H + P V, H the enthalpy of the contents: U is an internal energy;
- `volume_state`: V less the volume of the contents;
- `level_state`, `flow_<port>` and `h_<port>`: a unit reads a phase by its slot, and which phase has
  the slot is known at an opening only. So the unit declares each as its column alone
  (`separated_contents` of the manifest) and the route writes it (`application.v2_separation`), with
  the amount rows `route_<port>_<k>`;
- `p_inlet` (`inlet_pressure: vessel` only): P_in - P, for a source that leaves P open, as another
  drum's outlet does. With `upstream` the feed keeps its own P and is throttled at the inlet.

An outlet that no phase leaves by carries +0.0 and its enthalpy is a label. There is no initializer:
a run starts from a steady state or from given contents (`application.v2_dynamic`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from typing import Any, Final

from openflowsheet.material.vid import VariableId
from openflowsheet.std import (
    VERSION,
    Stream,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    self_sha256,
    stream,
)
from openflowsheet.std.flash import MANIFEST as STEADY
from openflowsheet.std.flash import MODEL_ID as STEADY_ID
from openflowsheet.std.flash import PORTS, ROUTING
from openflowsheet.units_v2.differential import balance, closure, held_pair, manifest_row
from openflowsheet.units_v2.points import handle
from openflowsheet.units_v2.routing import Routing
from openflowsheet.units_v2.types import (
    ContributionV2,
    HoldupDecl,
    OwnedVariable,
    RowSpecV2,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "FlashDynamic"]

MODEL_ID: Final = "std.flash.dynamic"
VOLUME: Final = "cv"
POINT: Final = "contents"
SPEC: Final = (("h", "specific"), ("P", "specific"))
LAWS: Final = ("valve", "valve_void", "pump")


def _parameter(name: str, kind: str, manipulable: bool = False, **domain: Any) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": kind,
        "structural": "values" in domain,
        "domain": {**domain, "integer": False},
        "manipulable": manipulable,
    }


def _outlet_parameters(port: str) -> list[dict[str, Any]]:
    return [
        _parameter(f"{port}_outlet", "dimensionless", values=list(LAWS)),
        _parameter(f"{port}_capacity", "molar_flow", min=0),
        _parameter(f"{port}_opening", "dimensionless", manipulable=True, min=0, max=1),
    ]


def _outlet_names(port: str) -> dict[str, str]:
    """An outlet of `separated_contents`."""
    return {
        "law": f"{port}_outlet",
        "capacity": f"{port}_capacity",
        "opening": f"{port}_opening",
        "flow": f"x[flow_{port}]",
        "flow_row": f"flow_{port}",
        "enthalpy_row": f"h_{port}",
    }


def _outlet_rows(port: str) -> list[dict[str, Any]]:
    """An outlet's rows, as the route writes them while a phase leaves by it."""
    law = f"F - opening capacity f = 0, F the flow to {port}; f = (P - P_{port})/dp_nominal for "
    law += f"valve, that times V_{port}/V for valve_void, 1 for pump"
    enthalpy = f"h_{port} - sum_(p->{port}) H_p / sum_(p->{port}) m_p = 0"
    return [
        manifest_row(f"flow_{port}", "molar_flow", law),
        manifest_row(f"h_{port}", "specific_enthalpy", enthalpy),
    ]


def _holdup(kind: str, index: str | None) -> dict[str, Any]:
    held = {"cv": VOLUME, "kind": kind, "index": index}
    return {"kind": "holdup_balance", "holdup": held}


MANIFEST: Final = common_manifest(
    modes=["dynamic"],
    variant_of=STEADY_ID,
    ports=STEADY["ports"],
    parameters=[
        _parameter("volume", "volume", min=0),
        _parameter("shape", "dimensionless", values=["vertical"]),
        _parameter("inlet_pressure", "dimensionless", values=["upstream", "vessel"]),
        *(entry for port in PORTS for entry in _outlet_parameters(port)),
        _parameter("dp_nominal", "pressure", min=0),
    ],
    internal_variables=[
        {"name": "h", "field": "x", "quantity_kind": "specific_enthalpy"},
        {"name": "p", "field": "x", "quantity_kind": "pressure"},
        {"name": "level", "field": "x", "quantity_kind": "dimensionless"},
        *({"name": f"flow_{q}", "field": "x", "quantity_kind": "molar_flow"} for q in PORTS),
        {"name": "n", "field": "N", "quantity_kind": "amount", "index": "carried"},
        {"name": "u", "field": "U", "quantity_kind": "energy"},
    ],
    state_points=[
        {
            "id": POINT,
            "side": "main",
            "amounts": {"holdup": VOLUME},
            "spec": [list(axis) for axis in SPEC],
            "inputs": [{"variable": "h"}, {"variable": "p"}],
            "candidates": "method",
            "outputs": ["h", "v"],
            "formulation": "procedural",
        }
    ],
    control_volumes=[
        {
            "id": VOLUME,
            "side": "main",
            "holds": "side_definition",
            "energy": True,
            "non_material": [],
            "zero_holdup_form": None,
        }
    ],
    rows=[
        manifest_row(
            "n_hold",
            "molar_flow",
            "dN/dt = n_in - n_vapor - n_liquid",
            _holdup("amount", "carried"),
            index="carried",
        ),
        manifest_row(
            "u_hold",
            "heat_rate",
            "dU/dt = mdot_in h_in - mdot_vapor h_vapor - mdot_liquid h_liquid + Q",
            _holdup("internal_energy", None),
        ),
        manifest_row("energy_state", "energy", "U - sum_p H_p + P V = 0"),
        manifest_row("volume_state", "volume", "V - sum_p V_p = 0"),
        manifest_row("level_state", "dimensionless", "level - V_liquid / V = 0"),
        *(entry for port in PORTS for entry in _outlet_rows(port)),
        manifest_row("p_inlet", "pressure", "inlet_pressure vessel only: P_in - P = 0"),
    ],
    # the duty goes into the contents, which have one temperature
    heat_ports=[{"port": "duty", "side": "main", "from": POINT, "to": POINT}],
    phase_routing=[{**ROUTING, "point": POINT}],
    separated_contents={
        "point": POINT,
        "volume": "volume",
        "dp_nominal": "dp_nominal",
        "pressure": "x[p]",
        "level": {"column": "x[level]", "row": "level_state"},
        "outlets": {port: _outlet_names(port) for port in PORTS},
    },
    initialization={"strategy": "none", "notes": "The run's start gives the contents."},
    causal_evaluation=False,
    semantic_roles=["flash"],
    # the feed as `std.flash`'s, whose methods it runs on; a unit without a steady mode has no case
    coverage={"feed": STEADY["coverage"]["feed"], "parameters": {}, "specifications": []},
)
#: The declaration's manifest: a choice is no parameter id, and a held column has an id of its own.
_DECLARED: Final = {
    **MANIFEST,
    "parameters": [p for p in MANIFEST["parameters"] if not p["structural"]],
    "internal_variables": [v for v in MANIFEST["internal_variables"] if v["field"] == "x"],
}
_ROUTING: Final = Routing.from_manifest(MANIFEST["phase_routing"][0])

DESCRIPTOR: Final = descriptor(
    MODEL_ID,
    "Drum with contents in time",
    MANIFEST,
    ["openflowsheet/std/flash_dynamic.py", "openflowsheet/std/flash.py"],
    factory=__name__,
)


def _row_ids(carried: tuple[str, ...], at_vessel: bool) -> tuple[str, ...]:
    """The rows in their order; the amounts' first, one per component and unindexed for one."""
    amounts = ("n_hold",) if len(carried) == 1 else tuple(f"n_hold[{c}]" for c in carried)
    outlets = (row for port in PORTS for row in (f"flow_{port}", f"h_{port}"))
    inlet = ("p_inlet",) if at_vessel else ()
    return (*amounts, "u_hold", "energy_state", "volume_state", "level_state", *outlets, *inlet)


def _held_ids(instance: str, carried: tuple[str, ...]) -> tuple[str, ...]:
    """The columns of what the volume holds: the amounts, then the internal energy."""
    owner = tuple(instance.split("/"))
    amounts = (VariableId(owner, "N", (c,), substream="mixed", point=VOLUME) for c in carried)
    return tuple(vid.render() for vid in (*amounts, VariableId(owner, "U", (), point=VOLUME)))


class _Columns:
    """The variables and the streams that the rows read, by name."""

    def __init__(self, decl: UnitDeclaration, wiring: WiringV2) -> None:
        h, self.pressure, self.level, vapor, liquid, duty, *held = decl.owned_variables
        self.h, self.duty = h, duty
        self.flow = {"vapor": vapor, "liquid": liquid}
        *self.amounts, self.energy = held
        self.inlet = stream(wiring.material["inlet"][0])
        self.outlets = {port: stream(wiring.material[port][0]) for port in PORTS}
        self.volume = decl.parameters[0]

    def owned(self) -> Iterator[OwnedVariable]:
        """In the declaration's order."""
        yield OwnedVariable(self.h, "specific_enthalpy", "state")
        yield OwnedVariable(self.pressure, "pressure", "state")
        yield OwnedVariable(self.level, "dimensionless", "state")
        yield from (OwnedVariable(vid, "molar_flow", "state") for vid in self.flow.values())
        yield OwnedVariable(self.duty, "heat_rate", "duty")
        yield from (OwnedVariable(vid, "amount", "holdup") for vid in self.amounts)
        yield OwnedVariable(self.energy, "energy", "holdup")


def _held(o: Any, output: str) -> Any:
    """The sum over the phases of the contents of amount times `output`."""
    point = handle(o, POINT)
    first, *rest = (point.amount_weighted(output, slot) for slot in point.slots)
    return sum(rest, first)


def _amount_balance(row: str, inlet: str, vapor: str, liquid: str) -> RowSpecV2:
    return balance(row, lambda x, o, p, a: x[inlet] - x[vapor] - x[liquid], "molar_flow")


def _energy_flow(x: Any, at: Stream) -> Any:
    return at.mass_flow(x) * x[at.h]


def _balances(names: tuple[str, ...], at: _Columns) -> Iterator[RowSpecV2]:
    """The differential rows, `names` the amounts'."""
    vapor, liquid = (at.outlets[port] for port in PORTS)
    flows = zip(names, at.inlet.amounts, vapor.amounts, liquid.amounts, strict=True)
    yield from (_amount_balance(*columns) for columns in flows)

    def energy(x: Any, o: Any, p: Any, a: Any) -> Any:
        leaving = _energy_flow(x, at.inlet) - _energy_flow(x, vapor) - _energy_flow(x, liquid)
        return leaving + x[at.duty]

    yield balance("u_hold", energy, "heat_rate")


def _closures(at: _Columns) -> Iterator[RowSpecV2]:
    """What ties the held amounts and energy to the state of the contents."""
    volume = at.volume

    def energy_state(x: Any, o: Any, p: Any, a: Any) -> Any:
        return x[at.energy] - _held(o, "h") + x[at.pressure] * p[volume]

    yield closure("energy_state", energy_state, "energy")
    yield closure("volume_state", lambda x, o, p, a: p[volume] - _held(o, "v"), "volume")


def _alone(row: str, column: str, kind: str) -> RowSpecV2:
    return closure(row, lambda x, o, p, a: x[column], kind)


def _separation(at: _Columns) -> Iterator[RowSpecV2]:
    """The level's and the outlets' rows as declared (module docstring)."""
    yield _alone("level_state", at.level, "dimensionless")
    for port in PORTS:
        yield _alone(f"flow_{port}", at.flow[port], "molar_flow")
        yield _alone(f"h_{port}", at.outlets[port].h, "specific_enthalpy")


def _inlet_pressure(at: _Columns) -> RowSpecV2:
    return closure("p_inlet", lambda x, o, p, a: x[at.inlet.pressure] - x[at.pressure], "pressure")


class FlashDynamic:
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, parameters: Mapping[str, Any]) -> None:
        self.parameters = dict(parameters)
        self.at_vessel = parameters["inlet_pressure"] == "vessel"

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        """D3's declaration with the volume, its columns and the routed point."""
        carried = tuple(map(str, binding.ports["inlet"][0].carried))
        found = declaration(self, binding, _DECLARED, _row_ids(carried, self.at_vessel))
        return replace(
            found,
            owned_variables=(*found.owned_variables, *_held_ids(binding.instance, carried)),
            control_volumes=(VOLUME,),
            routing=((POINT, _ROUTING.ports),),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        at = _Columns(decl, wiring)
        names = decl.rows[: len(at.amounts)]
        point = StatePointRequest(
            POINT,
            "main",
            ("holdup", VOLUME),
            SPEC,
            ("h", "v"),
            inputs=(("variable", "h"), ("variable", "p")),
        )
        volume = HoldupDecl(VOLUME, "main", "mixed", tuple(at.amounts), volume=at.volume)
        amounts = zip(names, at.amounts, strict=True)
        inlet = (_inlet_pressure(at),) if self.at_vessel else ()
        return ContributionV2(
            rows=(*_balances(names, at), *_closures(at), *_separation(at), *inlet),
            owned_variables=tuple(at.owned()),
            parameters=tuple(
                (vid, self.parameters[p["name"]])
                for vid, p in zip(decl.parameters, _DECLARED["parameters"], strict=True)
            ),
            state_points=(point,),
            routing=(_ROUTING,),
            holdups=(volume,),
            differential_pairs=(
                *(held_pair(row, amount, "amount") for row, amount in amounts),
                held_pair("u_hold", at.energy, "internal_energy"),
            ),
        )


#: D7's factory (`implementation.factory`): model id -> constructor from SI parameters.
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], FlashDynamic]]] = {
    MODEL_ID: FlashDynamic
}
