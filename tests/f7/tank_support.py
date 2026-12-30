"""`probes.ProbeTank` and its steady variant compiled on `cubic.pr-v1` (ADR 0066 E-F7-2), and the
states and residuals F7's tests read them at.

`TankCase` compiles one variant between a feed `S1` and an outlet `S2` of the method's five
components (those absent at amount 0) and wraps it in the route's `V2Problem`. The scales of the
holdup kinds are those of `docs/design/F7-refresh.md` section 3.5 under a test-only policy; the
registered document `F7-dynamic-v1` is F7-WO5's."""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / d) for d in ("f4", "f6")]

import probe_units  # type: ignore[import-not-found]  # noqa: E402
from edge_states import w3  # type: ignore[import-not-found]  # noqa: E402
from material_support import model_of  # type: ignore[import-not-found]  # noqa: E402
from probes import ProbeSteadyTank, ProbeTank  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_compiled_run import V2Problem, _Topology  # noqa: E402
from openflowsheet.dynamic.operators import held_operator, held_start  # noqa: E402
from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.numerics.newton import Trace  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.compiled_problem import CompiledProblem  # noqa: E402
from openflowsheet.phase.contract import ContractResult, solve  # noqa: E402
from openflowsheet.std import stream  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2.compile import (  # noqa: E402
    PointOpening,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.holdups import mass_entries  # noqa: E402
from openflowsheet.units_v2.types import SpecificationRow  # noqa: E402

UNIT: Final = "V1"
POINT: Final = f"{UNIT}#cv"
#: V, m3, of every tank here.
VOLUME: Final = 1.0
#: Design note 3.5: theta = 100 s; amount and energy are the flow nominals times theta, volume 1 m3.
THETA: Final = 100.0
_HELD: Final = {
    "amount": F6_COMPILED_V1.scales["molar_flow"] * THETA,
    "energy": F6_COMPILED_V1.scales["heat_rate"] * THETA,
    "volume": 1.0,
}
#: The closures' and the held amounts' row tolerances: 1e-10 of their nominals.
POLICY: Final = dataclasses.replace(
    F6_COMPILED_V1,
    policy_id="F7-WO2b-probe",
    scales={**F6_COMPILED_V1.scales, **_HELD},
    residual_tolerances={
        **F6_COMPILED_V1.residual_tolerances,
        **{k: {"absolute": 1e-10 * v, "relative": 0.0, "scale": v} for k, v in _HELD.items()},
    },
)


@dataclasses.dataclass(frozen=True)
class Medium:
    """What a tank holds: the components, their molar masses, a fresh model, the method's slots.
    `layout` gives a connection of a given name; without it the substream carries the components
    themselves (the preset `true`)."""

    components: tuple[str, ...]
    masses: tuple[float, ...]
    model: Callable[[], Any]
    slots: tuple[str, ...]
    layout: Callable[[str], ConnectionLayout] | None = None


def cubic() -> Medium:
    provider = w3.cubic()
    return Medium(
        tuple(provider.describe().components),
        tuple(float(m) for m in provider.face.molar_masses),
        w3.material,
        tuple(p.phase for p in provider.describe_method().phase_models),
    )


def composed(identifier: str) -> Medium:
    """`identifier` over its legacy lock (`compose_support.METHODS`)."""
    model = model_of(identifier)
    provider = model.composition(w3.SUBSTREAM).provider
    return Medium(
        tuple(provider.describe().components),
        model.molar_masses(w3.SUBSTREAM),
        lambda: model_of(identifier),
        tuple(p.phase for p in provider.describe_method().phase_models),
    )


def connection(name: str, medium: Medium | None = None) -> ConnectionLayout:
    medium = medium or cubic()
    if medium.layout is not None:
        return medium.layout(name)
    components, masses = medium.components, medium.masses
    instance = {
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": [
            {
                "id": w3.SUBSTREAM,
                "kind": "fluid",
                "components": list(components),
                "conserved_basis": {"preset": "true"},
                "grids": [],
                "attributes": [],
            }
        ],
    }
    facts = MaterialFacts(
        tuple(components),
        {c: ComponentFacts("mol", float(m)) for c, m in zip(components, masses, strict=True)},
        {},
    )
    return draft_connection(
        ConnectionInput(name, "tank", instance, probe_units.DEFINITION_SHA), facts
    )


def pin(target: str, kind: str, value: float) -> SpecificationRow:
    name = "".join(ch if ch.isalnum() else "_" for ch in target)
    return SpecificationRow(f"pin_{name}", target, kind, value, dimension_of(kind))


class TankCase:
    """One compiled variant: the feed (n, h, P) and `pins` (`duty`, and `pressure` of the steady
    variant or `flow` of the dynamic one) by specification."""

    def __init__(
        self,
        unit: ProbeSteadyTank,
        feed: tuple[Sequence[float], float, float],
        pins: Mapping[str, float],
        medium: Medium | None = None,
    ) -> None:
        self.dynamic = isinstance(unit, ProbeTank)
        medium = medium or cubic()
        layouts = [connection("S1", medium), connection("S2", medium)]
        self.into, self.out = (stream(layout) for layout in layouts)
        bound = dataclasses.replace(
            probe_units.binding(UNIT, *layouts),
            parameters={},
            mode="dynamic" if self.dynamic else "steady",
        )
        decl = unit.declare(bound)
        self.duty, self.h, self.p, *held = decl.owned_variables
        self.flow, self.amounts, self.energy = "", (), ""
        if held:
            self.flow, *amounts, self.energy = held
            self.amounts = tuple(amounts)
        named = {
            "duty": (self.duty, "heat_rate"),
            "pressure": (self.p, "pressure"),
            "flow": (self.flow, "molar_flow"),
        }
        n, h, p = feed
        specs = [
            *(pin(v, "molar_flow", x) for v, x in zip(self.into.amounts, n, strict=True)),
            pin(self.into.h, "specific_enthalpy", h),
            pin(self.into.pressure, "pressure", p),
            *(pin(*named[name], value) for name, value in pins.items()),
        ]
        slots = medium.slots
        opening = PointOpening(slots, frozenset(slots), "equilibrium")
        compiled_unit = UnitToCompile(unit, bound, probe_units.wiring(*layouts), ("S1",), ("S2",))
        self.model = medium.model()
        self.compiled = compile_units(
            [compiled_unit],
            layouts,
            self.model,
            {POINT: opening} if self.dynamic else {},
            configuration_sha256="c" * 64,
            data_lock_sha256="a" * 64,
            specifications=specs,
        )
        kinds = {c.variable_id(s): s.quantity_kind for c in layouts for s in c.slots}
        contributed = unit.contribute(decl, compiled_unit.wiring, self.model, bound.mode)
        kinds |= {v.vid: v.quantity_kind for v in contributed.owned_variables}
        topology = _Topology(
            {c.connection: c for c in layouts}, (compiled_unit,), (), {}, kinds, tuple(specs)
        )
        self.problem = V2Problem(self.compiled, self.model, topology, POLICY)
        #: The held columns and their values (`hold`).
        self.held: dict[str, float] = {}

    def vector(self, state: Mapping[str, float]) -> np.ndarray:
        return np.array([state[v] for v in self.problem.variable_ids], dtype=np.float64)

    def state(self, x: Any) -> dict[str, float]:
        return {v: float(a) for v, a in zip(self.problem.variable_ids, x, strict=True)}

    def mass_matrix(self) -> np.ndarray:
        """M, dense, of the compiled rows and columns."""
        spec = self.compiled.spec
        m = np.zeros((len(spec.equation_ids), len(spec.variable_ids)))
        pairs = spec.differential_map or ()
        for row, column, value in mass_entries(pairs, spec.variable_ids, spec.equation_ids):
            m[row, column] += value
        return m

    def dynamic_residual(self, x: np.ndarray, rate: np.ndarray) -> dict[str, float]:
        """G(x, x') = F(x) - M x' (ADR 0066 D4), by row id."""
        f = np.array(self.problem.residual(x))
        return dict(
            zip(self.problem.row_ids, (f - self.mass_matrix() @ rate).tolist(), strict=True)
        )

    def solve(self, state: Mapping[str, float]) -> ContractResult:
        """The attempt contract from `state`, on the held operator after `hold`."""
        if not self.held:
            return solve(self.problem, self.vector(state), POLICY, trace=Trace())
        start = held_start(self.problem, self.vector(state), self.held)
        return solve(self.held_problem(), start, POLICY, trace=Trace())

    def hold(self, state: Mapping[str, float]) -> None:
        """From now on `solve` is the re-initialisation: the holdups those of `state`, the rest
        solved."""
        pairs = self.compiled.spec.differential_map or ()
        self.held = {pair.column: state[pair.column] for pair in pairs}

    def held_problem(self) -> CompiledProblem:
        pairs = self.compiled.spec.differential_map or ()
        return held_operator(self.problem, pairs, self.held)
