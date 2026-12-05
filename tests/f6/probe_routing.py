"""Test-only routed drums (ADR 0065 D9; F6-W4b2 task 4): a hand-built `CompiledProblem` whose
outlet ports take the phases of one TP point by its `phase_routing` assignment.

The routed rows in `V2Problem` need per-component phase amounts as point outputs, which do not
exist yet (DECISION F6-W4b2-1 (b)); the drum therefore evaluates its point's flash
(`phase.multiphase.flash_face`, the method's own) at x and routes it with the contract's frozen
assignment (`routing.port_amounts`). Unknowns: the drum's T and each port's per-component amounts;
rows: `T - T_spec` and `n_port,i - sum_{p in port} n_p,i(T)`, the last with dn_p,i/dT by central
differences of the flash (h = 1e-3 K). P and the feed z are fixed.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f5"))

from openflowsheet.numerics.newton import Trace  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import SolvePolicy  # noqa: E402
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3  # noqa: E402
from openflowsheet.phase.contract import PHASE_ROUTING, ContractResult, solve  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash  # noqa: E402
from openflowsheet.units_v2.routing import (  # noqa: E402
    Assignment,
    Phase,
    Routed,
    Routing,
    port_amounts,
    route,
)

POLICY: Final = SolvePolicy(
    policy_id="F6-W4b2-routing", residual_tolerances={}, scales={}, phase_contract=CONTRACT_V3
)
UNIT: Final = "DR"
_H: Final = 1e-3


def face_phases(face: FaceFlash, masses: Sequence[float]) -> list[Phase]:
    """The router's input from a face flash: id, family, character, q (pi) and the mass density
    M_mix / v (v molar), in the flash's canonical order."""
    found = []
    for slot, character, pi, v in zip(face.slots, face.characters, face.pi, face.v, strict=True):
        n = np.asarray(slot.n, dtype=float)
        molar_mass = float((n / n.sum()) @ np.asarray(masses, dtype=float))
        q = pi if character is not None else None
        found.append(Phase(slot.phase.render(), slot.phase.family, character, q, molar_mass / v))
    return found


class RoutedDrum:
    """A TP drum routed by `routing` (module docstring); `flash(T)` is its point's flash."""

    def __init__(
        self,
        routing: Routing,
        flash: Callable[[float], FaceFlash],
        masses: Sequence[float],
        t_spec: float,
    ) -> None:
        self.routing = routing
        self.flash = flash
        self.masses = tuple(masses)
        self.t_spec = t_spec
        self.width = len(self.masses)
        ports = routing.ports
        self.variable_ids = ("T", *(f"{p}.n{i}" for p in ports for i in range(self.width)))
        self.row_ids = ("r_T", *(f"r_{p}.n{i}" for p in ports for i in range(self.width)))
        self.scaling = Scaling(
            column={v: 1e2 if v == "T" else 1.0 for v in self.variable_ids},
            row={r: 1e2 if r == "r_T" else 1.0 for r in self.row_ids},
        )
        self.row_tolerance = {r: 1e-10 for r in self.row_ids}
        self.lower_bounds = {v: 0.0 for v in self.variable_ids if v != "T"}
        self.coordinates = ((PHASE_ROUTING, UNIT),)
        self.model: Any = None
        self.assignment: Assignment | None = None
        self.opened: list[str] = []
        self._cache: dict[float, FaceFlash] = {}

    def at(self, t: float) -> FaceFlash:
        if t not in self._cache:
            self._cache[t] = self.flash(t)
        return self._cache[t]

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        raise AssertionError("no phase_set coordinate")

    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str:
        raise AssertionError("no zero_flow_form coordinate")

    def phase_routing(self, instance: str, x: npt.NDArray[np.float64]) -> Routed:
        assert instance == UNIT
        return route(self.routing, face_phases(self.at(float(x[0])), self.masses))

    def open_routing(self, instance: str, assignment: Assignment) -> None:
        assert instance == UNIT
        self.assignment = assignment
        self.opened.append(assignment.render())

    def _routed(self, t: float) -> npt.NDArray[np.float64]:
        assert self.assignment is not None
        face = self.at(t)
        amounts = {s.phase.render(): tuple(float(v) for v in s.n) for s in face.slots}
        # a phase of the frozen assignment absent at t refuses (the attempt's set is fixed)
        ports = port_amounts(self.assignment, amounts)
        return np.array([v for p in self.routing.ports for v in ports[p]])

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        t = float(x[0])
        return (t - self.t_spec, *(float(v) for v in np.asarray(x[1:]) - self._routed(t)))

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        t = float(x[0])
        d_t = (self._routed(t + _H) - self._routed(t - _H)) / (2.0 * _H)
        dense = np.eye(len(self.variable_ids))
        dense[1:, 0] = -d_t
        return sp.csc_matrix(dense)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        cells = [("r_T", "T")]
        for k, row in enumerate(self.row_ids[1:]):
            cells += [(row, "T"), (row, self.variable_ids[k + 1])]
        return tuple(cells)

    def swapped_rows(self, x: npt.NDArray[np.float64]) -> tuple[tuple[str, float, float], ...]:
        return ()

    def open_forms(self, present: frozenset[str]) -> None:
        assert not present


def solve_drum(drum: RoutedDrum, t0: float) -> ContractResult:
    """Open the drum at `t0` with its ports at the flash's routing there (the warm start of a
    previous solution at `t0`) and solve to its T specification."""
    routed = route(drum.routing, face_phases(drum.at(t0), drum.masses)).assignment
    amounts = {s.phase.render(): tuple(float(v) for v in s.n) for s in drum.at(t0).slots}
    ports = port_amounts(routed, amounts)
    x0 = [t0, *(v for p in drum.routing.ports for v in ports[p])]
    return solve(drum, x0, POLICY, trace=Trace())
