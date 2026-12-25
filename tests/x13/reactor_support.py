"""An unregistered reactor over a point with a `basis` (ADR 0082 D1), compiled on the registered
species: one inlet port of several connections, one outlet, all phases routed to it."""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any, Final, cast

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / d) for d in ("f6",)]

import probe_units  # type: ignore[import-not-found]  # noqa: E402
from flash_support import provider  # noqa: E402
from x13_support import RECORDS  # noqa: E402

from openflowsheet.application.v2_compiled_run import V2Problem, _Topology  # noqa: E402
from openflowsheet.compile.spec import EquationSpec  # noqa: E402
from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.model import Composition, MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.numerics.newton import Trace  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.contract import ContractResult, solve  # noqa: E402
from openflowsheet.std import enthalpy_flow, stream  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2.compile import (  # noqa: E402
    PointOpening,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.points import handle  # noqa: E402
from openflowsheet.units_v2.routing import Routing  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    BoundConnection,
    BoundReaction,
    ContributionV2,
    OwnedVariable,
    RowSpecV2,
    SpecificationRow,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
)

UNIT: Final = "R1"
POINT: Final = f"{UNIT}#rx"
SUBSTREAM: Final = "fluid"
SPECS: Final = {
    "TP": (("T", "molar"), ("P", "molar")),
    "PH": (("h", "specific"), ("P", "molar")),
}
KINDS: Final = {"T": "temperature", "h": "specific_enthalpy", "P": "pressure"}


class Lock:
    """The registered records as the lock of one substream."""

    def __init__(self, species: Sequence[str], change: Mapping[str, Mapping[str, Any]]) -> None:
        self.records = {
            c: {
                "id": c,
                "molar_mass": {"value": float(RECORDS[c]["molar_mass"])},
                "elements": RECORDS[c]["elements"],
                "charge": 0,
                "anchor_phase": "ig",
                "formation": [
                    {
                        "phase": "ig",
                        "h": float(RECORDS[c]["formation_ig_h"]),
                        "s": float(RECORDS[c]["formation_ig_s"]),
                    }
                ],
                **change.get(c, {}),
            }
            for c in species
        }

    def components(self, _substream: str) -> tuple[tuple[str, str], ...]:
        return tuple((c, c) for c in self.records)

    def record(self, sha: str) -> dict[str, Any]:
        return self.records[sha]


def owned(name: str) -> str:
    return str(probe_units.owned(UNIT, "x", name))


class ProbeReactor:
    model_id = "test.probe_reactor"
    version = "1.0.0"

    def __init__(self, form: str, basis: Any = "elements") -> None:
        self.form, self.basis = form, basis
        self.first = SPECS[form][0][0]

    def _owned(self) -> tuple[OwnedVariable, ...]:
        names = (self.first, "P")
        return tuple(OwnedVariable(owned(n), KINDS[n], "state") for n in names)

    def _rows(self) -> tuple[str, ...]:
        return ("pressure", "outlet_p", "energy", *(("outlet_h",) if self.form == "PH" else ()))

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return UnitDeclaration(
            instance=binding.instance,
            model=(self.model_id, self.version, "e" * 64, "5" * 64),
            mode=binding.mode,
            ports=tuple(
                (port, tuple(c.connection for c in found), found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(("rx", SPECS[self.form], "method", "main"),),
            control_volumes=(),
            rows=self._rows(),
            owned_variables=tuple(v.vid for v in self._owned()),
            parameters=(),
            forms=(),
            routing=(("rx", ("outlet",)),),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        into = [stream(c) for c in wiring.material["inlet"]]
        (out,) = (stream(c) for c in wiring.material["outlet"])
        first, pressure = owned(self.first), owned("P")

        def energy_h(x: Any, o: Any, p: Any, a: Any) -> Any:
            """Adiabatic: the point's specific enthalpy is that of all inlets together."""
            return sum(s.mass_flow(x) * (x[s.h] - x[first]) for s in into)

        def energy_t(x: Any, o: Any, p: Any, a: Any) -> Any:
            point = handle(o, "rx")
            return enthalpy_flow(point, point.slots) - out.mass_flow(x) * x[out.h]

        builders = {
            "pressure": (lambda x, o, p, a: x[pressure] - x[into[0].pressure], "pressure"),
            "outlet_p": (lambda x, o, p, a: x[out.pressure] - x[pressure], "pressure"),
            "energy": (energy_h if self.form == "PH" else energy_t, "heat_rate"),
            "outlet_h": (lambda x, o, p, a: x[out.h] - x[first], "specific_enthalpy"),
        }
        point = StatePointRequest(
            "rx", "main", ("port", "inlet"), cast(Any, SPECS[self.form]), ("T", "h"),
            inputs=(("variable", self.first), ("variable", "P")), basis=self.basis,
        )  # fmt: skip
        return ContributionV2(
            rows=tuple(
                RowSpecV2(
                    EquationSpec(name, builders[name][0], "algebraic", origin="probe"),
                    builders[name][1],
                    tuple(dimension_of(builders[name][1])),
                )
                for name in self._rows()
            ),
            owned_variables=self._owned(),
            state_points=(point,),
            routing=(Routing("rx", None, ("outlet",)),),
        )


def connection(name: str, species: Sequence[str]) -> ConnectionLayout:
    instance = {
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": [
            {
                "id": SUBSTREAM,
                "kind": "fluid",
                "components": list(species),
                "conserved_basis": {"preset": "true"},
                "grids": [],
                "attributes": [],
            }
        ],
    }
    masses = {c: ComponentFacts("mol", float(RECORDS[c]["molar_mass"])) for c in species}
    facts = MaterialFacts(tuple(species), masses, {})
    return draft_connection(
        ConnectionInput(name, "x13", instance, probe_units.DEFINITION_SHA), facts
    )


class Reactor:
    """The compiled reactor: inlets `F0`, `F1`, ... at (`h`, P), the outlet `S`."""

    def __init__(
        self,
        species: Sequence[str],
        inlets: Sequence[Sequence[float]],
        form: str,
        level: float,
        pressure: float,
        *,
        basis: Any = "elements",
        ideal: bool = False,
        reactions: Mapping[str, Mapping[str, Fraction]] | None = None,
        change: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> None:
        self.names = tuple(species)
        feeds = [connection(f"F{k}", species) for k in range(len(inlets))]
        outlet = connection("S", species)
        ports = {"inlet": feeds, "outlet": [outlet]}
        binding = UnitBinding(
            UNIT,
            {},
            {
                port: tuple(
                    BoundConnection(c.connection, c.definition_sha256, probe_units.carried_index(c))
                    for c in found
                )
                for port, found in ports.items()
            },
            {"main": "m" * 64},
            "steady",
            tuple(
                BoundReaction(
                    name, tuple((c, f.numerator, f.denominator) for c, f in nu.items() if f)
                )
                for name, nu in (reactions or {}).items()
            ),
        )
        wiring = WiringV2({port: tuple(found) for port, found in ports.items()}, {})
        reactor = ProbeReactor(form, basis)
        unit = UnitToCompile(reactor, binding, wiring, tuple(c.connection for c in feeds), ("S",))
        self.into, self.out = [stream(c) for c in feeds], stream(outlet)
        #: At PH every inlet has the enthalpy `level`; at TP it is only a number.
        h = level if form == "PH" else 0.0
        specs = []
        for s, amounts in zip(self.into, inlets, strict=True):
            specs += [self.pin(v, "molar_flow", a) for v, a in zip(s.amounts, amounts, strict=True)]
            specs.append(self.pin(s.h, "specific_enthalpy", h))
        specs.append(self.pin(self.into[0].pressure, "pressure", pressure))
        specs += [self.pin(s.pressure, "pressure", pressure) for s in self.into[1:]]
        if form == "TP":
            specs.append(self.pin(owned("T"), "temperature", level))
        composition = Composition(
            SUBSTREAM, "cubic.pr-v1", "1.0.0", provider(self.names, ideal=ideal)
        )
        lock = Lock(species, change or {})
        self.model = MaterialModel(
            cast(Any, lock), [composition], energy_scales(F6_COMPILED_V1.as_document())
        )
        layouts = [*feeds, outlet]
        self.compiled = compile_units(
            [unit], layouts, self.model,
            {POINT: PointOpening(("FLUID",), frozenset(("FLUID",)), "equilibrium")},
            configuration_sha256="c" * 64, data_lock_sha256="a" * 64, specifications=specs,
        )  # fmt: skip
        kinds = {c.variable_id(s): s.quantity_kind for c in layouts for s in c.slots}
        kinds |= {v.vid: v.quantity_kind for v in reactor._owned()}
        topology = _Topology(
            {c.connection: c for c in layouts}, (unit,), (), {}, kinds, tuple(specs)
        )
        self.problem = V2Problem(self.compiled, self.model, topology, F6_COMPILED_V1)
        total = np.sum(np.array(inlets, dtype=float), axis=0)
        self.start = dict.fromkeys(self.problem.variable_ids, 0.0)
        self.start |= {row.target: row.value for row in specs}
        self.start |= dict(zip(self.out.amounts, (float(a) for a in total), strict=True))
        self.start |= {self.out.h: h, self.out.pressure: pressure, owned("P"): pressure}
        if form == "PH":
            self.start[owned("h")] = level

    @staticmethod
    def pin(target: str, kind: str, value: float) -> SpecificationRow:
        name = "".join(ch if ch.isalnum() else "_" for ch in target)
        return SpecificationRow(
            f"spec_{name}", target, kind, float(value), tuple(dimension_of(kind))
        )

    def solve(self) -> ContractResult:
        x = np.array([self.start[v] for v in self.problem.variable_ids])
        return solve(self.problem, x, F6_COMPILED_V1, trace=Trace())

    def state(self, x: Any) -> dict[str, float]:
        return {v: float(a) for v, a in zip(self.problem.variable_ids, x, strict=True)}


__all__ = ["POINT", "UNIT", "Reactor", "dataclasses", "owned"]
