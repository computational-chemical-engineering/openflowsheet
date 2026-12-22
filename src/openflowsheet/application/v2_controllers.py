"""`std.pid` on the compiled route (ADR 0065 D10, LINE07 F6-WO7b): its signal ports' wiring and
its instance refusals.

- **Wiring** (`signal_ports`): each signal connection with a unit port end gives that port its
  `<c>~s`, of the connection's quantity kind and dimension (`WiringV2.kinds`, DECISION
  F6-WO7b-2), and a `BoundConnection` without a definition or carried index (ADR 0065 D1).
- **Refusals** (`controller_refusals`): D2's `out_min <= out_max` is
  `parameter_quantity_invalid(<instance>, out_min)` (Q-F6-WO7b-B); steady mode without integral
  action (`law: p`) is `mode_unsupported(steady, proportional_only)` (Q-F6-WO7b-C).
- **Start** (`sink_start`): a unit port's `<c>~s` (`std.pid`'s `out`) starts at its sink's
  declared value, a specification's or a unit parameter's (SI), so that the row reading it holds
  at the start (DECISION F6-WO7b-8).
- **Regime** (`Loops`): each loop's reading at a state (`units_v2.controller.Reading`; e = sp - pv
  is the declared `pid` row's residual, so a sunk sp reads its signal) and its rows: a saturated
  regime's `x[out] - limit` (`RegimeRow`, out's kind) in place of `<pid>.pid`, as a label row
  without a source replaces its row (`V2Problem.open_regime`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.registry.tokens import Coded
from openflowsheet.units import KINDS, convert_input_value
from openflowsheet.units_v2.compile import UnitToCompile
from openflowsheet.units_v2.controller import MODEL, SATURATED_HIGH, TRACKING, Reading
from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.units_v2.types import BoundConnection, SpecificationRow
from openflowsheet.verify.v2_certificate import UnitTerms

__all__ = [
    "PID",
    "Loops",
    "RegimeRow",
    "SignalPorts",
    "controller_refusals",
    "signal_ports",
    "sink_start",
]

PID: Final = MODEL


class SignalPorts:
    """An instance's signal ports: variables and bound connections by port, and each
    variable's (kind, dimension)."""

    def __init__(self) -> None:
        self.variables: dict[str, tuple[str, ...]] = {}
        self.bound: dict[str, tuple[BoundConnection, ...]] = {}
        self.kinds: dict[str, tuple[str, tuple[int, ...]]] = {}


def signal_ports(document: Mapping[str, Any], instance: str) -> SignalPorts:
    """The instance's signal port ends, in `connections` order (module docstring)."""
    found = SignalPorts()
    for connection in document["connections"]:
        if connection["kind"] != "signal":
            continue
        for end in ("from", "to"):
            point = connection[end]
            if point.get("instance") != instance or "port" not in point:
                continue
            port, kind = point["port"], connection["quantity_kind"]
            variable = signal_variable_id(connection["id"])
            found.variables[port] = (*found.variables.get(port, ()), variable)
            bound = BoundConnection(connection["id"], None, ())
            found.bound[port] = (*found.bound.get(port, ()), bound)
            found.kinds[variable] = (kind, tuple(KINDS[kind]))
    return found


def controller_refusals(instance: Mapping[str, Any]) -> list[Coded]:
    """A `std.pid` instance's refusals (module docstring); none for another model."""
    if instance["model"]["id"] != PID:
        return []
    parameters = instance["parameters"]
    refusals = []
    low, high = parameters.get("out_min"), parameters.get("out_max")
    if isinstance(low, Mapping) and isinstance(high, Mapping) and _si(low) > _si(high):
        refusals.append(
            Coded(
                "parameter_quantity_invalid", {"instance": instance["id"], "parameter": "out_min"}
            )
        )
    if parameters.get("law") == "p":
        refusals.append(
            Coded("mode_unsupported", {"mode": "steady", "reason": "proportional_only"})
        )
    return refusals


def _si(entry: Mapping[str, Any]) -> float:
    kind = entry["kind"]
    value, _ = convert_input_value("limit", entry["value"], entry["unit"], kind, kind, "", None, {})
    return float(value)


def sink_start(
    sink: str, specifications: Sequence[SpecificationRow], terms: Sequence[UnitTerms]
) -> float:
    """A unit port's `<c>~s` start (module docstring): the declared value of its sink, a
    specification's `<S>~p` or a unit's `<U>~p[<name>]`."""
    if sink.endswith("]"):
        instance, name = sink[:-1].split("~p[")
        found = next(t for t in terms if t.instance == instance)
        assert found.parameters is not None
        return float(found.parameters[name])
    return next(s.value for s in specifications if f"{s.id}~p" == sink)


@dataclass(frozen=True)
class RegimeRow:
    """A saturated regime's row `x[target] - limit` (module docstring): its compiled id
    `<pid>.<regime>`, the row it replaces, out's variable and kind; no `source` (its Jacobian is
    +1 at `target` alone)."""

    row: str
    swapped: str
    target: str
    limit: float
    kind: str
    source: None = None

    def value(self, at: Mapping[str, float]) -> float:
        """The row's residual at `at` (by variable id)."""
        return at[self.target] - self.limit


@dataclass(frozen=True)
class _Loop:
    row: str
    out: str
    pv_kind: str
    out_kind: str
    sigma: int
    out_min: float
    out_max: float


class Loops:
    """The problem's `std.pid` instances (module docstring): `index` the declared rows' indices,
    `tolerance` the certificate tolerance of a kind."""

    def __init__(
        self,
        units: Sequence[UnitToCompile],
        index: Mapping[str, int],
        tolerance: Callable[[str], float],
    ) -> None:
        self._index, self._tolerance = index, tolerance
        self._loops: dict[str, _Loop] = {}
        for unit in units:
            if getattr(unit.model, "model_id", None) != PID:
                continue
            model, wiring = unit.model, unit.wiring
            (pv,), (out,) = wiring.variables["pv"], wiring.variables["out"]
            self._loops[unit.binding.instance] = _Loop(
                f"{unit.binding.instance}.pid",
                out,
                wiring.kinds[pv][0],
                wiring.kinds[out][0],
                model.sigma,  # type: ignore[attr-defined]
                model.out_min,  # type: ignore[attr-defined]
                model.out_max,  # type: ignore[attr-defined]
            )
        #: The swapped rows by declared row index (`open`).
        self.rows: dict[int, RegimeRow] = {}

    @property
    def instances(self) -> tuple[str, ...]:
        return tuple(self._loops)

    def reading(
        self,
        instance: str,
        x: npt.NDArray[np.float64],
        position: Mapping[str, int],
        declared: Sequence[float],
    ) -> Reading:
        """`instance`'s reading at `x`; `declared` the declared rows' residuals there."""
        loop, at = self._loops[instance], self._index[self._loops[instance].row]
        return Reading(
            loop.sigma,
            float(declared[at]),
            float(x[position[loop.out]]),
            loop.out_min,
            loop.out_max,
            self._tolerance(loop.pv_kind),
            self._tolerance(loop.out_kind),
        )

    def open(self, instance: str, regime: str) -> dict[int, RegimeRow]:
        """`rows` with `instance`'s row `regime`'s (none for `tracking`)."""
        loop = self._loops[instance]
        at = self._index[loop.row]
        self.rows.pop(at, None)
        if regime != TRACKING:
            limit = loop.out_max if regime == SATURATED_HIGH else loop.out_min
            name = f"{instance}.{regime}"
            self.rows[at] = RegimeRow(name, loop.row, loop.out, limit, loop.out_kind)
        return dict(sorted(self.rows.items()))
