"""What the attempt contract (`phase.contract`) needs of a problem: the protocol
`CompiledProblem`."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt
    import scipy.sparse as sp

    from openflowsheet.material.model import MaterialModel
    from openflowsheet.numerics.newton import TrialMap
    from openflowsheet.numerics.scaling import Scaling
    from openflowsheet.units_v2 import controller
    from openflowsheet.units_v2.routing import Assignment, Routed

__all__ = ["CompiledProblem"]


class CompiledProblem(Protocol):
    """What the contract needs of a v2-compiled problem (the slice's compiler, SL-11/SL-15, or a
    hand-built problem). `residual`, `jacobian` and `pattern` hold at the points' current
    openings in `model`; `residual` and `jacobian` raise `DomainError` where a point refuses."""

    @property
    def variable_ids(self) -> tuple[str, ...]: ...
    @property
    def row_ids(self) -> tuple[str, ...]: ...
    @property
    def scaling(self) -> Scaling: ...
    @property
    def row_tolerance(self) -> Mapping[str, float]: ...
    @property
    def lower_bounds(self) -> Mapping[str, float]: ...
    @property
    def model(self) -> MaterialModel: ...
    @property
    def coordinates(self) -> tuple[tuple[str, str], ...]:
        """The signature's (coordinate, point or instance) in plan order."""
        ...

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]: ...
    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str: ...
    def residual(self, x: npt.NDArray[np.float64]) -> Sequence[float]: ...
    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.spmatrix | npt.NDArray[np.float64]: ...
    def open_forms(self, present: frozenset[str]) -> None:
        """ADR 0065 D7: apply the swap of the forms `present` (`<instance>:<form>`) from now on;
        `row_ids`, `scaling`, `row_tolerance` and `pattern` follow. Called only when the present
        set changes, so a problem whose forms are never `present` need not implement it."""
        ...

    def phase_routing(self, instance: str, x: npt.NDArray[np.float64]) -> Routed:
        """ADR 0065 D9: Q4.R13's routing of `instance`'s routed point at `x` (`routing.route` on
        the point's phases there: the flash's answer at `x`, in its canonical order). Called
        only when `coordinates` hold `phase_routing`."""
        ...

    def open_routing(self, instance: str, assignment: Assignment) -> None:
        """ADR 0065 D9: route `instance`'s point by `assignment` from now on (the routed ports'
        rows read the assigned phases); fixed for the attempt."""
        ...

    def reopen(
        self, x: npt.NDArray[np.float64], present: frozenset[str]
    ) -> npt.NDArray[np.float64]:
        """ADR 0065 D8 (F6-W4b3b ruling R1): `x` with every released label target re-seeded (a
        target a label row wrote that no form in `present`, `<instance>:<form>`, labels), and
        `x` itself when it seeds nothing. It writes only those `h` (or `T`) coordinates and the
        owned variables a `unit_code` seed returns, evaluates points at the openings the
        contract has made (never `model.open`), and raises its own refusal, which the contract
        does not catch. Called once per opening and only when `coordinates` hold
        `zero_flow_form`, so a problem without forms need not implement it."""
        ...

    def settle(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """ADR 0065 D7 (LINE07-X08 ruling 11): `x` with each present label row and each
        `copy_inlet` unit's copy row made exact (the target takes its source's value, or
        `+0.0`), in plan order; `x` itself when nothing changes. Called on a converged attempt's
        x before closure reads it, and only when implemented (no F5 problem implements it)."""
        ...

    @property
    def trial_map(self) -> TrialMap | None:
        """W3 rulings §15.4: the map each Newton trial of an attempt goes through
        (`Problem.trial_map`), or `None`; read only when implemented."""
        ...

    def phase_amounts(
        self, vid: str, x: npt.NDArray[np.float64]
    ) -> Sequence[tuple[str, str, float]]:
        """X08 review ruling 1 (Q1), DECISION LINE07-X08-WO4-Q4: `(point, phase, amount)` of each
        phase whose amount variable `vid` is, at `x` (empty when it is none). Read on a terminal
        `BOUND_BLOCKED` attempt's `blocked_by`, and only when implemented."""
        ...

    def controller_reading(self, instance: str, x: npt.NDArray[np.float64]) -> controller.Reading:
        """ADR 0065 D10: `instance`'s controller at `x` (Q5.R9's sigma, e = sp - pv, out, the
        limits, the two signals' tolerances). Called only when `coordinates` hold
        `controller_regime`."""
        ...

    def open_regime(self, instance: str, regime: str) -> None:
        """ADR 0065 D10: `instance`'s row is `regime`'s from now on (`tracking` the declared
        row); `row_ids`, `scaling`, `row_tolerance` and `pattern` follow. Called only when the
        regime changes."""
        ...

    def swapped_rows(self, x: npt.NDArray[np.float64]) -> Sequence[tuple[str, float, float]]:
        """ADR 0012 D4 (c): `(row, value, tolerance)` of each tested swapped row at `x`, in
        signature order (called only while a form is present)."""
        ...

    def pattern(self) -> Sequence[tuple[str, str]]:
        """The structural (row id, column id) entries at the current openings."""
        ...
