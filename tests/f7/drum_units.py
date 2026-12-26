"""The two units of design note F7-refresh 3.7 with its manifests, `std.flash.dynamic` and
`std.pid.dynamic`, in a registry of the tests' own. Neither has an initializer.

**The drum.** A unit's rows read a phase by its slot, and which phase has the slot is known at an
opening only. So the drum declares the level's row and its outlets' (`separated_contents` of its
manifest) as the column alone, and the route writes them (`application.v2_separation`).
`inlet_pressure` is `upstream`.

**The controller** is R1's (`docs/derivations/F7-rulings.md`); `tau_t` is tau_i where the document
leaves it out. Its rows are the ones of `tracking`; the route writes those of a saturated regime
(`application.v2_controllers.Loops`).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from functools import cache
from typing import Any, Final

from openflowsheet.compile.spec import EquationSpec
from openflowsheet.compiled import DifferentialPair
from openflowsheet.material.vid import VariableId
from openflowsheet.registry import Registry, discovery
from openflowsheet.std import common_manifest, declaration, descriptor, stream
from openflowsheet.std.flash import MANIFEST as FLASH
from openflowsheet.std.flash import ROUTING
from openflowsheet.std.pid import MANIFEST as PID
from openflowsheet.units import dimension_of
from openflowsheet.units_v2.controller import ACTIONS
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

DRUM, CONTROLLER = "std.flash.dynamic", "std.pid.dynamic"
SPEC: Final = (("h", "specific"), ("P", "specific"))
#: The volume is `cv`. A manifest's volume and point ids are disjoint, so the point is not.
POINT: Final = "contents"
OUTLETS: Final = ("vapor", "liquid")


def _parameter(name: str, kind: str, manipulable: bool = False, **domain: Any) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": kind,
        "structural": "values" in domain,
        "domain": {**domain, "integer": False},
        "manipulable": manipulable,
    }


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


def _rows(*rows: tuple[str, str, str]) -> list[dict[str, Any]]:
    return [
        {
            "id": name,
            "accumulation": {"kind": accumulation},
            "quantity_kind": kind,
            "dimension": list(dimension_of(kind)),
            "statement": "note 3.7",
        }
        for name, kind, accumulation in rows
    ]


DRUM_MANIFEST: Final = common_manifest(
    modes=["dynamic"],
    variant_of="std.flash",
    ports=FLASH["ports"],
    parameters=[
        _parameter("volume", "volume", min=0),
        _parameter("shape", "dimensionless", values=["vertical"]),
        _parameter("inlet_pressure", "dimensionless", values=["upstream", "vessel"]),
        *(
            entry
            for port in OUTLETS
            for entry in (
                _parameter(
                    f"{port}_outlet", "dimensionless", values=["valve", "valve_void", "pump"]
                ),
                _parameter(f"{port}_capacity", "molar_flow", min=0),
                _parameter(f"{port}_opening", "dimensionless", manipulable=True, min=0, max=1),
            )
        ),
        _parameter("dp_nominal", "pressure", min=0),
    ],
    internal_variables=[
        {"name": "h", "field": "x", "quantity_kind": "specific_enthalpy"},
        {"name": "p", "field": "x", "quantity_kind": "pressure"},
        {"name": "level", "field": "x", "quantity_kind": "dimensionless"},
        {"name": "flow_vapor", "field": "x", "quantity_kind": "molar_flow"},
        {"name": "flow_liquid", "field": "x", "quantity_kind": "molar_flow"},
    ],
    state_points=[
        {
            "id": POINT,
            "side": "main",
            "amounts": {"holdup": "cv"},
            "spec": [list(axis) for axis in SPEC],
            "inputs": [{"variable": "h"}, {"variable": "p"}],
            "candidates": "method",
            "outputs": ["h", "v"],
            "formulation": "procedural",
        }
    ],
    control_volumes=[
        {
            "id": "cv",
            "side": "main",
            "holds": "side_definition",
            "energy": True,
            "non_material": [],
            "zero_holdup_form": None,
        }
    ],
    rows=_rows(
        ("level_state", "dimensionless", "algebraic"),
        ("flow_vapor", "molar_flow", "algebraic"),
        ("h_vapor", "specific_enthalpy", "algebraic"),
        ("flow_liquid", "molar_flow", "algebraic"),
        ("h_liquid", "specific_enthalpy", "algebraic"),
    ),
    phase_routing=[{**ROUTING, "point": POINT}],
    separated_contents={
        "point": POINT,
        "volume": "volume",
        "dp_nominal": "dp_nominal",
        "pressure": "x[p]",
        "level": {"column": "x[level]", "row": "level_state"},
        "outlets": {port: _outlet_names(port) for port in OUTLETS},
    },
    t_seed="first_flowing_inlet",
    initialization={"strategy": "upstream_propagation", "notes": "none: a test manifest"},
    causal_evaluation=False,
    semantic_roles=["flash"],
    coverage={"parameters": {}, "specifications": []},
)
DRUM_ROUTING: Final = Routing.from_manifest(DRUM_MANIFEST["phase_routing"][0])
CONTROLLER_MANIFEST: Final = common_manifest(
    modes=["dynamic"],
    variant_of="std.pid",
    ports=PID["ports"],
    parameters=[
        *(_parameter(name, "dimensionless", True) for name in ("sp",)),
        _parameter("out_min", "dimensionless"),
        _parameter("out_max", "dimensionless"),
        _parameter("action", "dimensionless", values=["direct", "reverse"]),
        _parameter("law", "dimensionless", values=["p", "pi"]),
        _parameter("gain", "dimensionless"),
        _parameter("tau_i", "time", min=0),
        {**_parameter("tau_t", "time", min=0), "default_from": "tau_i"},
        _parameter("pv_span", "dimensionless", min=0),
        _parameter("out_bias", "dimensionless"),
    ],
    rows=_rows(("pid", "dimensionless", "algebraic")),
    initialization={"strategy": "upstream_propagation", "notes": "none: a test manifest"},
    causal_evaluation=False,
    semantic_roles=["controller"],
    validity={"domain": {}, "limitations": []},
    coverage={"parameters": {}, "specifications": []},
)


def _declared(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """The declaration's manifest: a choice is no parameter id."""
    ids = [p for p in manifest["parameters"] if not p["structural"]]
    return {**manifest, "parameters": ids}


def _row(name: str, build: Any, kind: str, accumulation: Any = "algebraic") -> RowSpecV2:
    return RowSpecV2(EquationSpec(name, build, accumulation), kind, dimension_of(kind))


def _alone(column: str) -> Any:
    return lambda x, o, p, a: x[column]


class _Unit:
    version = "1.0.0"
    descriptor_sha256 = "e" * 64
    self_sha256 = "5" * 64
    reactivation: Mapping[str, Any] = {}
    t_seed = "first_flowing_inlet"
    manifest: Mapping[str, Any]

    @property
    def rows(self) -> Sequence[str]:
        raise NotImplementedError

    def __init__(self, **parameters: Any) -> None:
        self.parameters = parameters

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, _declared(self.manifest), self.rows)

    def _values(self, decl: UnitDeclaration) -> tuple[tuple[str, float], ...]:
        names = [p["name"] for p in _declared(self.manifest)["parameters"]]
        return tuple(
            (vid, self.parameters[n]) for vid, n in zip(decl.parameters, names, strict=True)
        )


class Drum(_Unit):
    model_id = DRUM
    manifest = DRUM_MANIFEST
    carried: tuple[str, ...] = ()

    def _of(self, row: str) -> tuple[str, ...]:
        """`row` per component; without one in its name where there is one."""
        return (row,) if len(self.carried) == 1 else tuple(f"{row}[{c}]" for c in self.carried)

    @property
    def rows(self) -> tuple[str, ...]:
        return (
            *self._of("n_hold"),
            "u_hold",
            "energy_state",
            "volume_state",
            "level_state",
            *(row for port in OUTLETS for row in (f"flow_{port}", f"h_{port}")),
        )

    def _held(self, instance: str) -> tuple[str, ...]:
        owner = tuple(instance.split("/"))
        amounts = [
            VariableId(owner, "N", (c,), substream="mixed", point="cv").render()
            for c in self.carried
        ]
        return *amounts, VariableId(owner, "U", (), point="cv").render()

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        assert self.parameters.get("inlet_pressure", "upstream") == "upstream"
        self.carried = tuple(map(str, binding.ports["inlet"][0].carried))
        found = super().declare(binding)
        owned = (*found.owned_variables, *self._held(binding.instance))
        return replace(
            found,
            owned_variables=owned,
            control_volumes=("cv",),
            routing=((POINT, DRUM_ROUTING.ports),),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        into = stream(wiring.material["inlet"][0])
        outs = {port: stream(wiring.material[port][0]) for port in OUTLETS}
        h, pressure, level, vapor, liquid, duty, *amounts, energy = decl.owned_variables
        flow = {"vapor": vapor, "liquid": liquid}
        values = self._values(decl)
        name = {vid.split("[")[1][:-1]: vid for vid, _ in values}
        volume = name["volume"]

        def held(o: Any, output: str) -> Any:
            point = handle(o, POINT)
            first, *rest = (point.amount_weighted(output, slot) for slot in point.slots)
            return sum(rest, first)

        def balance(k: int) -> Any:
            names = into.amounts[k], outs["vapor"].amounts[k], outs["liquid"].amounts[k]
            return lambda x, o, p, a: x[names[0]] - x[names[1]] - x[names[2]]

        rows = {
            name: _row(name, balance(k), "molar_flow", "holdup_balance")
            for k, name in enumerate(self._of("n_hold"))
        }
        rows |= {
            "u_hold": _row(
                "u_hold",
                lambda x, o, p, a: (
                    into.mass_flow(x) * x[into.h]
                    - outs["vapor"].mass_flow(x) * x[outs["vapor"].h]
                    - outs["liquid"].mass_flow(x) * x[outs["liquid"].h]
                    + x[duty]
                ),
                "heat_rate",
                "holdup_balance",
            ),
            "energy_state": _row(
                "energy_state",
                lambda x, o, p, a: x[energy] - held(o, "h") + x[pressure] * p[volume],
                "energy",
            ),
            "volume_state": _row(
                "volume_state", lambda x, o, p, a: p[volume] - held(o, "v"), "volume"
            ),
        }
        rows |= self._separation(outs, flow, level)
        point = StatePointRequest(
            POINT,
            "main",
            ("holdup", "cv"),
            SPEC,
            ("h", "v"),
            inputs=(("variable", "h"), ("variable", "p")),
        )
        kinds = [v["quantity_kind"] for v in DRUM_MANIFEST["internal_variables"]]
        kinds += ["heat_rate", *("amount" for _ in amounts), "energy"]
        roles = ["state"] * 5 + ["duty"] + ["holdup"] * (len(amounts) + 1)
        return ContributionV2(
            rows=tuple(rows[row] for row in self.rows),
            owned_variables=tuple(
                OwnedVariable(*entry)
                for entry in zip(decl.owned_variables, kinds, roles, strict=True)
            ),
            parameters=values,
            state_points=(point,),
            routing=(DRUM_ROUTING,),
            holdups=(HoldupDecl("cv", "main", "mixed", tuple(amounts), volume=volume),),
            differential_pairs=(
                *(
                    DifferentialPair(row, amount, "holdup", "amount")
                    for row, amount in zip(self._of("n_hold"), amounts, strict=True)
                ),
                DifferentialPair("u_hold", energy, "holdup", "internal_energy"),
            ),
        )

    def _separation(
        self,
        outs: Mapping[str, Any],
        flow: Mapping[str, str],
        level: str,
    ) -> dict[str, RowSpecV2]:
        """The level's and the outlets' rows as declared: the route writes them per opening."""
        columns = {"level_state": (level, "dimensionless")}
        for port, out in outs.items():
            columns[f"flow_{port}"] = (flow[port], "molar_flow")
            columns[f"h_{port}"] = (out.h, "specific_enthalpy")
        return {row: _row(row, _alone(vid), kind) for row, (vid, kind) in columns.items()}


class Controller(_Unit):
    model_id = CONTROLLER
    manifest = CONTROLLER_MANIFEST

    def __init__(self, **parameters: Any) -> None:
        super().__init__(**parameters)
        self.sigma = ACTIONS[parameters["action"]]
        self.sp, self.gain, self.law = (parameters[k] for k in ("sp", "gain", "law"))
        self.out_min, self.out_max = parameters["out_min"], parameters["out_max"]
        self.out_bias, self.pv_span = parameters["out_bias"], parameters["pv_span"]
        self.tau_i, self.tau_t = parameters["tau_i"], parameters["tau_t"]

    @property
    def rows(self) -> tuple[str, ...]:
        return ("integral", "pid") if self.law == "pi" else ("pid",)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        found = super().declare(binding)
        integral = VariableId(tuple(binding.instance.split("/")), "r", ("i",)).render()
        (out,) = binding.ports["out"]
        owned = (integral, f"{out.connection}~s")
        return replace(found, owned_variables=owned if self.law == "pi" else owned[1:])

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (pv,), (out,) = wiring.variables["pv"], wiring.variables["out"]
        sp, low, high, gain, tau, _, span, bias = decl.parameters
        sigma = float(self.sigma)
        integrals = decl.owned_variables[:-1]

        def tracking(x: Any, o: Any, p: Any, a: Any) -> Any:
            k = sigma * p[gain] * (p[high] - p[low]) / p[span]
            error = p[sp] - x[pv]
            return x[out] - p[bias] - k * sum((x[r] / p[tau] for r in integrals), error)

        rate = _row("integral", lambda x, o, p, a: p[sp] - x[pv], "dimensionless", "state_rate")
        return ContributionV2(
            rows=(*(rate for _ in integrals), _row("pid", tracking, "dimensionless")),
            owned_variables=(
                *(OwnedVariable(r, "integral(dimensionless)", "rate_state") for r in integrals),
                OwnedVariable(out, "dimensionless", "signal"),
            ),
            parameters=self._values(decl),
            differential_pairs=tuple(
                DifferentialPair("integral", r, "rate_state", None) for r in integrals
            ),
        )


BUILDERS: Final = {
    DRUM: lambda parameters: Drum(**parameters),
    CONTROLLER: lambda parameters: Controller(**parameters),
}


def entries() -> list[dict[str, Any]]:
    units = ((DRUM, DRUM_MANIFEST), (CONTROLLER, CONTROLLER_MANIFEST))
    return [
        descriptor(model, "Test unit of F7-WO5", manifest, [], factory=__name__)
        for model, manifest in units
    ]


def registry_with(added: Sequence[dict[str, Any]]) -> Registry:
    tables = discovery.builtin_tables()
    tables["std"] = [*tables["std"], *added]
    registry = Registry.build(builtin_tables=tables, packages=[])
    assert registry.quarantined == (), registry.quarantined
    return registry


@cache
def registry() -> Registry:
    """The built-in registry and the two units."""
    return registry_with(entries())
