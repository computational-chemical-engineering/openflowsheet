"""`std.pid` on the compiled route (ADR 0065 D10, LINE07 F6-WO7b): its signal ports' wiring and
its instance refusals.

- **Wiring** (`signal_ports`): each signal connection with a unit port end gives that port its
  `<c>~s`, of the connection's quantity kind and dimension (`WiringV2.kinds`, DECISION
  F6-WO7b-2), and a `BoundConnection` without a definition or carried index (ADR 0065 D1).
- **Refusals** (`controller_refusals`): D2's `out_min <= out_max` is
  `parameter_quantity_invalid(<instance>, out_min)` (Q-F6-WO7b-B); steady mode without integral
  action (`law: p`) is `mode_unsupported(steady, proportional_only)` (Q-F6-WO7b-C).
- **Start** (`sink_start`): a unit port's `<c>~s` (`std.pid`'s `out`) starts at the start value of
  the variable its specification sink targets (the declared value where the start honours it), or
  at a unit parameter sink's declared value (SI), so that the row reading it holds at the start
  (DECISIONs F6-WO7b-8, F6-WO7b-12). `setpoint_target` gives the T a loop holds through a
  variable, for that unit's own start (`std.heater`'s duty).
- **Regime** (`Loops`): each loop's reading at a state (`units_v2.controller.Reading`; e = sp - pv
  is the declared `pid` row's residual, so a sunk sp reads its signal) and its rows: a saturated
  regime's `x[out] - limit` (`RegimeRow`, out's kind) in place of `<pid>.pid`, as a label row
  without a source replaces its row (`V2Problem.open_regime`); `saturated_rows` gives every
  loop's saturated row ids with out's kind (the certificate's tolerances).
- **Dormant `pv`** (`Loops.dormant_reads`; sheet §4.9): a `pv` read from a derived probe reads
  that probe's XP point; at an opening that finds the point dormant the read is refused
  `inactive_phase_read(<probe row>, <point>)`, as D6's no-read rule refuses a row's.
- **Notice** (`regime_notices`): `controller_saturated(<instance>, <regime>)` per saturated loop.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.registry.tokens import Coded
from openflowsheet.units import KINDS, convert_input_value
from openflowsheet.units_v2.compile import UnitToCompile, point_id
from openflowsheet.units_v2.controller import (
    COORDINATE,
    MODEL,
    REGIMES,
    SATURATED_HIGH,
    TRACKING,
    Reading,
    notice,
)
from openflowsheet.units_v2.signals import SignalRow, probe_row_id, signal_variable_id
from openflowsheet.units_v2.types import BoundConnection, SpecificationRow
from openflowsheet.verify.v2_certificate import UnitTerms

__all__ = [
    "PID",
    "Loops",
    "RegimeRow",
    "SignalPorts",
    "controller_refusals",
    "regime_notices",
    "saturated_rows",
    "setpoint_target",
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
    sink: str,
    specifications: Sequence[SpecificationRow],
    terms: Sequence[UnitTerms],
    start: Callable[[str], float],
) -> float:
    """A unit port's `<c>~s` start (module docstring): the `start` value of the variable its
    sink `<S>~p` specifies, or the declared value of a unit's `<U>~p[<name>]`."""
    if sink.endswith("]"):
        instance, name = sink[:-1].split("~p[")
        found = next(t for t in terms if t.instance == instance)
        assert found.parameters is not None
        return float(found.parameters[name])
    return start(next(s.target for s in specifications if f"{s.id}~p" == sink))


def setpoint_target(
    variable: str,
    outlet: str,
    specifications: Sequence[SpecificationRow],
    signals: Sequence[SignalRow],
    units: Sequence[UnitToCompile],
) -> SpecificationRow | None:
    """The derived T of `outlet` as a controller specifies it: the probe target its `pv` reads,
    valued at the declared `sp`, when its `out` sinks into a specification of `variable`; `None`
    without such a controller."""
    sinks = {f"{s.id}~p" for s in specifications if s.target == variable}
    driving = {s.variable for s in signals if s.sink in sinks}
    probes = {s.variable: s.probe for s in signals if s.probe is not None}
    for unit in units:
        ports = unit.wiring.variables
        if getattr(unit.model, "model_id", None) != PID or ports["out"][0] not in driving:
            continue
        probe = probes.get(ports["pv"][0])
        if probe is not None and probe.derived == ("T", outlet):
            return replace(probe, value=unit.model.sp)  # type: ignore[attr-defined]
    return None


def _measured(variable: str, signals: Sequence[SignalRow]) -> tuple[str, str] | None:
    """The (probe row, XP point) a `pv` on the signal `variable` reads, through any `{signal: c}`
    probe targets; `None` where it ends at a variable, which is defined on a dormant stream."""
    probing = {s.variable: s for s in signals if s.probe is not None}
    while (signal := probing.pop(variable, None)) is not None:
        if signal.probed.derived is not None:
            return probe_row_id(signal.id), point_id(signal.id, "xp")
        variable = signal.probed.target
    return None


def saturated_rows(units: Sequence[UnitToCompile]) -> dict[str, str]:
    """Each loop's saturated rows' ids `<pid>.<regime>` -> out's kind."""
    return {
        f"{unit.binding.instance}.{regime}": unit.wiring.kinds[unit.wiring.variables["out"][0]][0]
        for unit in units
        if getattr(unit.model, "model_id", None) == PID
        for regime in REGIMES
        if regime != TRACKING
    }


def regime_notices(outcome: str, signature: Iterable[tuple[str, str, str]]) -> tuple[Coded, ...]:
    """Q5.R9's notice of each saturated loop in a solve's last `signature`; none unless it
    closed (`outcome` `CONVERGED`)."""
    return tuple(
        Coded(code, {"instance": instance, "regime": regime})
        for coordinate, instance, regime in signature
        if outcome == "CONVERGED"
        and coordinate == COORDINATE
        and (code := notice(regime)) is not None
    )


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
    """The problem's `std.pid` instances (module docstring): `signals` the connections from a
    probe or a port, `index` the declared rows' indices, `tolerance` the certificate tolerance of
    a kind."""

    def __init__(
        self,
        units: Sequence[UnitToCompile],
        signals: Sequence[SignalRow],
        index: Mapping[str, int],
        tolerance: Callable[[str], float],
    ) -> None:
        self._index, self._tolerance = index, tolerance
        self._loops: dict[str, _Loop] = {}
        #: Each `pv`'s (probe row, XP point) (`_measured`).
        self._reads: list[tuple[str, str]] = []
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
            read = _measured(pv, signals)
            if read is not None:
                self._reads.append(read)
        #: The swapped rows by declared row index (`open`).
        self.rows: dict[int, RegimeRow] = {}

    @property
    def instances(self) -> tuple[str, ...]:
        return tuple(self._loops)

    def dormant_reads(self, dormant: Callable[[str], bool]) -> tuple[Coded, ...]:
        """The refusal of each `pv` whose point `dormant` holds (module docstring)."""
        return tuple(
            Coded("inactive_phase_read", {"row": row, "phase": point})
            for row, point in sorted(set(self._reads))
            if dormant(point)
        )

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
