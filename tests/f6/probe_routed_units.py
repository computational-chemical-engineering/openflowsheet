"""Test-only compiled routed drums (ADR 0065 D9; F6-W4b2b task 3): a v2 probe unit whose outlet
ports take the phases of one `equilibrium` TP point by its `phase_routing` entry, compiled by
`units_v2.compile` and solved through the v2 route's problem (`V2Problem`) and the contract.

`ProbeDrum`: one material `inlet` (the feed), one outlet connection per routed port, an owned
temperature `x[T]`; the point `drum` (amounts the inlet, T from `x[T]`, P from the inlet). Rows:
per outlet `T_<port>` (T_out - x[T]) and `P_<port>` (P_out - P_in). The outlets' amounts are the
framework's routed rows (`<instance>.route_<port>_<k>`); the unit writes none. Connections are
`mat-v1` with thermal coordinate `T`, one fluid substream holding the method's components.
"""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM  # type: ignore[import-not-found]  # noqa: E402
from probe_units import owned  # noqa: E402

from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2Problem,
    _Topology,
    carried_index,
)
from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.model import MaterialModel  # noqa: E402
from openflowsheet.numerics.newton import Trace  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.contract import ContractResult, solve  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2.compile import PointOpening, UnitToCompile, compile_units  # noqa: E402
from openflowsheet.units_v2.routing import Routing  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    BoundConnection,
    ContributionV2,
    OwnedVariable,
    SpecificationRow,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

UNIT: Final = "DR"
POINT: Final = f"{UNIT}#drum"
POLICY: Final = dataclasses.replace(F6_COMPILED_V1, policy_id="F6-W4b2b-probe")
_TP: Final = (("T", "specific"), ("P", "specific"))


def connection(name: str, masses: Mapping[str, float]) -> ConnectionLayout:
    instance = {
        "template": "mat-v1",
        "thermal_coordinate": "T",
        "substreams": [
            {
                "id": SUBSTREAM,
                "kind": "fluid",
                "components": list(masses),
                "conserved_basis": {"preset": "true"},
                "grids": [],
                "attributes": [],
            }
        ],
    }
    facts = MaterialFacts(
        tuple(masses), {c: ComponentFacts("mol", m) for c, m in masses.items()}, {}
    )
    return draft_connection(ConnectionInput(name, "routed", instance, "d" * 64), facts)


def ids(layout: ConnectionLayout) -> dict[str, str]:
    """A connection's variable ids: `n0`, `n1`, ... (carried order), `T`, `P`."""
    found = {}
    k = 0
    for slot in layout.slots:
        if slot.field == "n":
            found[f"n{k}"] = layout.variable_id(slot)
            k += 1
        else:
            found[slot.field] = layout.variable_id(slot)
    return found


class ProbeDrum:
    model_id = "test.probe_drum"
    version = "1.0.0"
    #: The kinds of a variant's own variables, and the policy that has their nominals.
    kinds: Mapping[str, str] = {}  # noqa: RUF012
    policy = POLICY

    def __init__(self, routing: Routing) -> None:
        self.routing = routing
        self.rows = tuple(r for p in routing.ports for r in (f"T_{p}", f"P_{p}"))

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
            state_points=(("drum", _TP, "method", "main"),),
            control_volumes=(),
            rows=self.rows,
            owned_variables=(owned(binding.instance, "x", "T"),),
            parameters=(),
            forms=(),
            routing=(("drum", self.routing.ports),),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        t = owned(decl.instance, "x", "T")
        inlet = ids(wiring.material["inlet"][0])
        rows = []
        for port in self.routing.ports:
            out = ids(wiring.material[port][0])

            def t_row(x, o, p, al, out=out):  # type: ignore[no-untyped-def]
                return x[out["T"]] - x[t]

            def p_row(x, o, p, al, out=out):  # type: ignore[no-untyped-def]
                return x[out["P"]] - x[inlet["P"]]

            rows.append(algebraic_row(f"T_{port}", t_row, "temperature", _dim("temperature")))
            rows.append(algebraic_row(f"P_{port}", p_row, "pressure", _dim("pressure")))
        point = StatePointRequest(
            "drum",
            "main",
            ("port", "inlet"),
            _TP,
            ("T",),
            inputs=(("variable", "T"), ("port", "inlet")),
        )
        return ContributionV2(
            rows=tuple(rows),
            owned_variables=(OwnedVariable(t, "temperature", "state"),),
            state_points=(point,),
            routing=(self.routing,),
        )


def _dim(kind: str) -> tuple[int, ...]:
    return tuple(dimension_of(kind))


def pin(target: str, kind: str, value: float) -> SpecificationRow:
    name = "".join(ch if ch.isalnum() else "_" for ch in target)
    return SpecificationRow(f"spec_{name}", target, kind, value, _dim(kind))


class Drum:
    """The compiled flowsheet: feed `F` -> `DR` -> one connection per routed port."""

    def __init__(
        self,
        model: MaterialModel,
        routing: Routing,
        masses: Mapping[str, float],
        z: Sequence[float],
        pressure: float,
        t_spec: float,
        dynamic: ProbeDrum | None = None,
    ) -> None:
        """`dynamic`: the unit in place of `ProbeDrum`, with its own row for the temperature."""
        feed = connection("F", masses)
        outlets = {p: connection(f"S_{p}", masses) for p in routing.ports}
        connections = [feed, *outlets.values()]
        ports = {"inlet": [feed], **{p: [c] for p, c in outlets.items()}}
        binding = UnitBinding(
            UNIT,
            {},
            {
                p: tuple(
                    BoundConnection(c.connection, c.definition_sha256, carried_index(c)) for c in f
                )
                for p, f in ports.items()
            },
            {"main": "m" * 64},
            "steady" if dynamic is None else "dynamic",
        )
        drum = dynamic or ProbeDrum(routing)
        unit = UnitToCompile(
            drum,
            binding,
            WiringV2({p: tuple(f) for p, f in ports.items()}, {}),
            ("F",),
            tuple(f"S_{p}" for p in routing.ports),
        )
        f = ids(feed)
        self.t = owned(UNIT, "x", "T")
        specs = [pin(f[f"n{k}"], "molar_flow", v) for k, v in enumerate(z)]
        specs += [pin(f["T"], "temperature", t_spec), pin(f["P"], "pressure", pressure)]
        if dynamic is None:
            specs.append(pin(self.t, "temperature", t_spec))
        provider = model._compositions[SUBSTREAM].provider  # noqa: SLF001
        candidates = tuple(p.phase for p in provider.describe_method().phase_models)
        opening = {POINT: PointOpening(candidates, frozenset(candidates), "equilibrium")}
        self.compiled = compile_units(
            [unit],
            connections,
            model,
            opening,
            configuration_sha256="c" * 64,
            data_lock_sha256="a" * 64,
            specifications=specs,
        )
        kinds = {c.variable_id(s): s.quantity_kind for c in connections for s in c.slots}
        kinds |= {self.t: "temperature", **drum.kinds}
        topology = _Topology(
            {c.connection: c for c in connections}, (unit,), (), {}, kinds, tuple(specs)
        )
        self.problem = V2Problem(self.compiled, model, topology, drum.policy)
        self.feed, self.outlets, self.z, self.pressure = (
            f,
            {p: ids(c) for p, c in outlets.items()},
            tuple(z),
            pressure,
        )

    def start(self, t0: float) -> dict[str, float]:
        """The warm start of a previous solution at `t0`: the feed, T and P everywhere at t0,
        each outlet's amounts the flash's routing at t0."""
        state = {self.feed[f"n{k}"]: v for k, v in enumerate(self.z)}
        state |= {self.feed["T"]: t0, self.feed["P"]: self.pressure, self.t: t0}
        x = np.array([state.get(v, 0.0) for v in self.problem.variable_ids])
        inputs = self.problem.point_inputs(POINT, x)
        result = self.problem.model.discover(POINT, inputs)
        routed = self.problem.phase_routing(UNIT, x).assignment
        amounts = {p.phase.render(): p.n for p in result.phases}
        for port, phases in routed.ports:
            out = self.outlets[port]
            state |= {out["T"]: t0, out["P"]: self.pressure}
            for k in range(len(self.z)):
                total = 0.0
                for phase in phases:
                    total += amounts[phase][k]
                state[out[f"n{k}"]] = total
        return state

    def solve(self, t0: float) -> ContractResult:
        start = self.start(t0)
        x0 = np.array([start.get(v, 0.0) for v in self.problem.variable_ids], dtype=np.float64)
        return solve(self.problem, x0, POLICY, trace=Trace())
