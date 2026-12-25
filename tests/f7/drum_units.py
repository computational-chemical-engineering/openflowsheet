"""Test units with the manifests of design note F7-refresh 3.7, so that its example binds and
compiles: `std.flash.dynamic` and `std.pid.dynamic`, in a registry of the tests' own.

They are no models to run (F7-WO6b builds those): the drum is for one component, so its route rows
have no composition; its outlets are of the kind `valve`; the controller has the tracking regime
only; neither has an initializer.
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
from openflowsheet.std.pid import MANIFEST as PID
from openflowsheet.units import dimension_of
from openflowsheet.units_v2.points import handle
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
OUTLETS: Final = {"vapor": "VAPOR", "liquid": "LIQUID"}


def _parameter(name: str, kind: str, manipulable: bool = False, **domain: Any) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": kind,
        "structural": "values" in domain,
        "domain": {**domain, "integer": False},
        "manipulable": manipulable,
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
        ("flow_liquid", "molar_flow", "algebraic"),
    ),
    t_seed="first_flowing_inlet",
    initialization={"strategy": "upstream_propagation", "notes": "none: a test manifest"},
    causal_evaluation=False,
    semantic_roles=["flash"],
    coverage={"parameters": {}, "specifications": []},
)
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


class _Unit:
    version = "1.0.0"
    descriptor_sha256 = "e" * 64
    self_sha256 = "5" * 64
    reactivation: Mapping[str, Any] = {}
    t_seed = "first_flowing_inlet"
    manifest: Mapping[str, Any]
    rows: Sequence[str]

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
    rows = (
        "n_hold",
        "u_hold",
        "energy_state",
        "volume_state",
        "level_state",
        *(f"{row}_{port}" for port in OUTLETS for row in ("flow", "route", "h")),
    )

    def _held(self, instance: str) -> tuple[str, str]:
        owner = tuple(instance.split("/"))
        amount = VariableId(owner, "N", ("H2O",), substream="mixed", point="cv").render()
        return amount, VariableId(owner, "U", (), point="cv").render()

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        assert binding.ports["inlet"][0].carried == ("H2O",)
        found = super().declare(binding)
        owned = (*found.owned_variables, *self._held(binding.instance))
        return replace(found, owned_variables=owned, control_volumes=("cv",))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        into = stream(wiring.material["inlet"][0])
        outs = {port: stream(wiring.material[port][0]) for port in OUTLETS}
        h, pressure, level, *flows, duty, amount, energy = decl.owned_variables
        flow = dict(zip(OUTLETS, flows, strict=True))
        values = self._values(decl)
        name = {vid.split("[")[1][:-1]: vid for vid, _ in values}
        (mass,) = into.molar_masses
        volume, dp = name["volume"], name["dp_nominal"]

        def held(o: Any, output: str, ports: Sequence[str] = tuple(OUTLETS)) -> Any:
            first, *rest = (handle(o, POINT).amount_weighted(output, OUTLETS[p]) for p in ports)
            return first + rest[0] if rest else first

        rows = {
            "n_hold": _row(
                "n_hold",
                lambda x, o, p, a: x[into.amounts[0]] - x[flow["vapor"]] - x[flow["liquid"]],
                "molar_flow",
                "holdup_balance",
            ),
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
            "level_state": _row(
                "level_state",
                lambda x, o, p, a: x[level] - held(o, "v", ["liquid"]) / p[volume],
                "dimensionless",
            ),
        }
        for port, out in outs.items():
            rows |= self._outlet(port, out, flow[port], name, pressure, dp, mass)
        point = StatePointRequest(
            POINT,
            "main",
            ("holdup", "cv"),
            SPEC,
            ("h", "v"),
            inputs=(("variable", "h"), ("variable", "p")),
        )
        kinds = [v["quantity_kind"] for v in DRUM_MANIFEST["internal_variables"]]
        kinds += ["heat_rate", "amount", "energy"]
        roles = ["state"] * 5 + ["duty", "holdup", "holdup"]
        return ContributionV2(
            rows=tuple(rows[row] for row in self.rows),
            owned_variables=tuple(
                OwnedVariable(*entry)
                for entry in zip(decl.owned_variables, kinds, roles, strict=True)
            ),
            parameters=values,
            state_points=(point,),
            holdups=(HoldupDecl("cv", "main", "mixed", (amount,), volume=volume),),
            differential_pairs=(
                DifferentialPair("n_hold", amount, "holdup", "amount"),
                DifferentialPair("u_hold", energy, "holdup", "internal_energy"),
            ),
        )

    @staticmethod
    def _outlet(
        port: str, out: Any, flow: str, name: Mapping[str, str], pressure: str, dp: str, mass: float
    ) -> dict[str, RowSpecV2]:
        opening, capacity = name[f"{port}_opening"], name[f"{port}_capacity"]
        slot = OUTLETS[port]

        def valve(x: Any, o: Any, p: Any, a: Any) -> Any:
            return x[flow] - p[opening] * p[capacity] * ((x[pressure] - x[out.pressure]) / p[dp])

        def enthalpy(x: Any, o: Any, p: Any, a: Any) -> Any:
            point = handle(o, POINT)
            return x[out.h] - point.amount_weighted("h", slot) / (point.amount(slot) * mass)

        built = {
            "flow": _row(f"flow_{port}", valve, "molar_flow"),
            "route": _row(
                f"route_{port}", lambda x, o, p, a: x[out.amounts[0]] - x[flow], "molar_flow"
            ),
            "h": _row(f"h_{port}", enthalpy, "specific_enthalpy"),
        }
        return {f"{row}_{port}": found for row, found in built.items()}


class Controller(_Unit):
    model_id = CONTROLLER
    manifest = CONTROLLER_MANIFEST
    rows = ("integral", "pid")

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        found = super().declare(binding)
        integral = VariableId(tuple(binding.instance.split("/")), "r", ("i",)).render()
        (out,) = binding.ports["out"]
        return replace(found, owned_variables=(integral, f"{out.connection}~s"))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (pv,), (out,) = wiring.variables["pv"], wiring.variables["out"]
        integral = decl.owned_variables[0]
        sp, low, high, gain, tau, span, bias = decl.parameters
        sigma = {"direct": -1.0, "reverse": 1.0}[self.parameters["action"]]

        def tracking(x: Any, o: Any, p: Any, a: Any) -> Any:
            k = sigma * p[gain] * (p[high] - p[low]) / p[span]
            return x[out] - p[bias] - k * ((p[sp] - x[pv]) + x[integral] / p[tau])

        return ContributionV2(
            rows=(
                _row("integral", lambda x, o, p, a: p[sp] - x[pv], "dimensionless", "state_rate"),
                _row("pid", tracking, "dimensionless"),
            ),
            owned_variables=(
                OwnedVariable(integral, "integral(dimensionless)", "integral"),
                OwnedVariable(out, "dimensionless", "signal"),
            ),
            parameters=self._values(decl),
            differential_pairs=(DifferentialPair("integral", integral, "rate_state", None),),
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
