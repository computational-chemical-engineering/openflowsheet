"""F7-WO4: `phase.contract.solve` at a prescribed opening (ADR 0066; `docs/design/F7-refresh.md`
section 3.2, "At the event" 2): the held operator at t* of a closed rigid vessel, (h, P) from U and
V, with a phase set, a routing and a regime as its coordinates. A prescribed value opens without a
flash and is what the solve keeps while it closes; one that does not close restarts as any other."""

from __future__ import annotations

from typing import Any, Final

import numpy as np
import numpy.typing as npt
import pytest
from edge_states import POINT, edge, mass, model  # type: ignore[import-not-found]

from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3
from openflowsheet.phase.contract import (
    CONTROLLER_REGIME,
    PHASE_ROUTING,
    PHASE_SET,
    ContractResult,
    solve,
)
from openflowsheet.phase.labels import label
from openflowsheet.units_v2 import controller
from openflowsheet.units_v2.routing import Assignment, Routed, Routing, assign

ONE: Final = (label("FLUID"),)
TWO: Final = (label("FLUID"), label("FLUID.2"))
POLICY: Final = SolvePolicy(
    policy_id="F7-WO4", residual_tolerances={}, scales={}, phase_contract=CONTRACT_V3
)
SET: Final = (PHASE_SET, POINT)
ROUTE: Final = (PHASE_ROUTING, "v")
REGIME: Final = (CONTROLLER_REGIME, "c")
ROUTING: Final = Routing("cv", "V", ("L",))


class HeldVessel:
    """Contents n, U and V held; the unknowns h and P; a controller whose out sits at its upper
    limit with e = 0, where every regime but `saturated_low` closes."""

    variable_ids = ("h", "P")
    row_ids = ("energy", "volume")
    row_tolerance: Final = {"energy": 1e-10, "volume": 1e-10}
    lower_bounds: Final = {"P": 1e4}
    coordinates = (SET, ROUTE, REGIME)

    def __init__(self, material: Any, state: tuple[float, ...]) -> None:
        self.model, self.n = material, state[:-2]
        self.m, (h, p) = mass(self.n), state[-2:]
        self.scaling = Scaling(
            column={"h": 1e4, "P": 1e5}, row={"energy": self.m * 1e4, "volume": 1.0}
        )
        self.volume = self._contents(h, p)[0]
        self.energy = self.m * h - p * self.volume
        self.told: list[Any] = []

    def _contents(self, h: float, p: float) -> tuple[float, Any]:
        found = self.model.evaluate(POINT, (*self.n, h, p))
        volume, row = 0.0, np.zeros(2)
        for k, v in enumerate(found.phase_volumes):
            amount = sum(found.phase_amounts[k])
            rate = np.sum(np.array(found.phase_amount_rows[k]), axis=0)
            volume += amount * v
            row += rate[-2:] * v + amount * np.array(found.phase_volume_rows[k])[-2:]
        return volume, row

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        assert point_id == POINT
        return (*self.n, float(x[0]), float(x[1]))

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        h, p = float(x[0]), float(x[1])
        volume = self._contents(h, p)[0]
        return self.m * h - p * self.volume - self.energy, volume / self.volume - 1.0

    def jacobian(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        row = self._contents(float(x[0]), float(x[1]))[1]
        return np.array([[self.m, -self.volume], row / self.volume])

    def pattern(self) -> tuple[tuple[str, str], ...]:
        return tuple((r, c) for r in self.row_ids for c in self.variable_ids)

    def phase_routing(self, instance: str, x: npt.NDArray[np.float64]) -> Routed:
        """The phase of the largest molar volume is the vapour when there are two."""
        assert instance == "v"
        names = self.model.signature(POINT) or ()
        volumes = self.model.evaluate(POINT, self.point_inputs(POINT, x)).phase_volumes
        ordered = [n for _, n in sorted(zip(volumes, names, strict=True), reverse=True)]
        vapour, liquid = (ordered[:1], ordered[1:]) if len(ordered) > 1 else ([], ordered)
        return Routed(assign(ROUTING, vapour, liquid, (), names))

    def open_routing(self, instance: str, assignment: Assignment) -> None:
        self.told.append((instance, assignment))

    def open_regime(self, instance: str, regime: str) -> None:
        self.told.append((instance, regime))

    def controller_reading(self, instance: str, x: npt.NDArray[np.float64]) -> controller.Reading:
        return controller.Reading(1, 0.0, 1.0, 0.0, 1.0, 1e-9, 1e-9)

    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str:
        raise AssertionError("no such coordinate")


def _solve(vessel: Any, x: tuple[float, ...], opening: Any = None) -> ContractResult:
    return solve(vessel, x[-2:], POLICY, trace=Trace(), opening=opening)


def _counted(material: Any, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The flashes asked of `material` from now on."""
    calls: list[str] = []
    flash = material._flash

    def counting(point_id: str, inputs: Any) -> Any:
        calls.append(point_id)
        return flash(point_id, inputs)

    monkeypatch.setattr(material, "_flash", counting)
    return calls


def _two_phase(relative: float, name: str = "C5") -> tuple[HeldVessel, tuple[float, ...]]:
    """A vessel with two phases at `relative` inside its edge; C5 is a vapour with its dew."""
    at = edge(name)
    material = model()
    material.open(POINT, at.at(1e-3))
    event = at.at(relative)
    assert material.anchor(POINT, event)
    return HeldVessel(material, event), event


def test_a_removal_is_solved_at_the_prescribed_set(monkeypatch: pytest.MonkeyPatch) -> None:
    vessel, event = _two_phase(3e-10)
    calls = _counted(vessel.model, monkeypatch)
    held = assign(ROUTING, (), ("FLUID",), ())
    prescribed = {SET: ONE, ROUTE: held, REGIME: controller.SATURATED_HIGH}
    result = _solve(vessel, event, prescribed)
    assert result.outcome == "CONVERGED" and len(result.attempts) == 1
    assert calls == [POINT]  # the closure's, at the converged state; none at the opening
    assert [entry[2] for entry in result.signature][0] == "FLUID"
    assert result.signature[2] == (*REGIME, controller.SATURATED_HIGH)
    assert ("v", held) in vessel.told and ("c", controller.SATURATED_HIGH) in vessel.told
    moved = abs(result.x[0] / event[-2] - 1.0), abs(result.x[1] / event[-1] - 1.0)
    print(f"\nh and P moved by {moved[0]:.1e}, {moved[1]:.1e}")
    assert max(moved) <= 1e-7
    # the phase that left is tracked at the end of the re-initialisation
    (tracked,) = vessel.model.indicators(POINT, (*event[:-2], *map(float, result.x))).tracked
    assert tracked.iota is not None and abs(tracked.iota) <= 1e-8


def test_a_prescribed_set_that_does_not_close_restarts() -> None:
    """One phase prescribed well inside two: the closure's stability test finds the witness and
    the kernel's set follows, as for any other attempt."""
    vessel, event = _two_phase(1e-2, "C1")
    result = _solve(vessel, event, {SET: ONE})
    assert result.outcome == "CONVERGED" and len(result.attempts) >= 2
    assert result.attempts[0].signature[0][2] == "FLUID"
    assert result.signature[0][2] == "FLUID+FLUID.2"
    assert result.x == pytest.approx(event[-2:], rel=1e-8)


def test_a_prescribed_routing_is_not_routed_again() -> None:
    """F7-REVIEW-A, A7. The two phases of C5 with their characters exchanged: the first attempt
    opens so, though the state routes them the other way, and the closure gives the state's own."""
    vessel, event = _two_phase(1e-2)
    names = ("FLUID", "FLUID.2")
    orders = (names[:1], names[1:]), (names[1:], names[:1])
    own = _solve(vessel, event).signature[1]
    (other,) = (
        found
        for vapour, liquid in orders
        if (found := assign(ROUTING, vapour, liquid, (), names)).render() != own[2]
    )
    vessel, event = _two_phase(1e-2)
    result = _solve(vessel, event, {SET: TWO, ROUTE: other})
    assert vessel.told[0] == ("v", other)
    assert result.attempts[0].signature[1] == (*ROUTE, other.render())
    assert result.outcome == "CONVERGED" and result.signature[1] == own


def test_without_an_opening_the_points_are_flashed(monkeypatch: pytest.MonkeyPatch) -> None:
    vessel, event = _two_phase(1e-2)
    calls = _counted(vessel.model, monkeypatch)
    result = _solve(vessel, event)
    assert result.outcome == "CONVERGED" and calls == [POINT, POINT]
    assert result.signature[0][2] == "FLUID+FLUID.2"
    assert result.signature[2] == (*REGIME, controller.TRACKING)
    partly = _solve(vessel, event, {REGIME: controller.SATURATED_HIGH})  # the set is not named
    assert partly.signature[2] == (*REGIME, controller.SATURATED_HIGH) and len(calls) == 4


def test_what_an_opening_may_not_name() -> None:
    vessel, event = _two_phase(1e-2)
    with pytest.raises(ValueError, match="not all coordinates"):
        _solve(vessel, event, {(PHASE_SET, "other"): ONE})
    with pytest.raises(ValueError, match="controller_regime c"):
        _solve(vessel, event, {REGIME: "open"})
    refused = _solve(vessel, event, {SET: (*TWO, label("FLUID.3"), label("FLUID.4"))})
    assert refused.outcome == "EVALUATION_ERROR" and "no opening leads" in refused.message
