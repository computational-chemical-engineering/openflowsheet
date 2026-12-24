"""The verifier's `heat_direction` check (ADR 0065 D11, Q5.R10; registered cases Q5.A12).

A `heat-v1` connection from A to B carries Q, positive from A into B (`v2_energy.connection_flow`,
as the revision writes it). Each end's heat port has the temperature interval of D11's
`heat_ports` entry: [min, max] of the derived T at `from` and `to`. With Q > τ_Q the value is
min T_B - max T_A, with Q < -τ_Q it is min T_A - max T_B; the check passes iff value <= τ_hd and is
near threshold iff τ_hd/10 < value <= 10 τ_hd (the exchanger's one-sided cross rule). A dormant
`from` or `to` on either side is `not_applicable(zero_flow)`, read before Q; then |Q| <= τ_Q is
`not_applicable(no_heat_flow)`. τ_hd and τ_Q are the registered `temperature` and `heat_rate`
tolerances. Necessary, not sufficient: it excludes a source wholly colder than its sink.

A connection with an end that declares no interval for its port, and a `work-v1` connection, have
no row: D11 defines the check on two intervals. The row is judged, never a residual.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal

from openflowsheet.verify import NEAR_THRESHOLD_MARGIN, CheckResult, dormant, unsupported
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.v2_energy import HEAT, connection_flow

__all__ = ["CATEGORY", "HeatEnd", "HeatInterval", "HeatReads", "heat_direction_checks"]

CATEGORY: Final = "bounds_and_domain"


@dataclass(frozen=True, slots=True)
class HeatEnd:
    """One end of an interval: the side's inlet or outlet connections, or a compiled point."""

    connections: tuple[str, ...] = ()
    point: str | None = None


@dataclass(frozen=True, slots=True)
class HeatInterval:
    """An instance's `heat_ports` entry on its connections: the process side from `start` to
    `stop`."""

    start: HeatEnd
    stop: HeatEnd


#: An end's derived temperatures: `()` when it is dormant, `None` when the verifier has none.
type Temperatures = Callable[[HeatEnd], tuple[float, ...] | None]


@dataclass(frozen=True, slots=True)
class HeatReads:
    """The verifier's own states an end is read from: amounts and derived T by connection (T of
    the flowing ones whose `stream_point` passed), amounts and bound claims' T by point."""

    amounts: Mapping[str, Sequence[float]]
    derived: Mapping[str, float]
    point_amounts: Mapping[str, Sequence[float]]
    claimed: Mapping[str, float]

    def temperatures(self, end: HeatEnd) -> tuple[float, ...] | None:
        """`end`'s `Temperatures`: a stream or point with every amount 0.0 is dormant, and an end
        of several streams is where all of them are."""
        named, amounts, known = end.connections, self.amounts, self.derived
        if end.point is not None:
            named, amounts, known = (end.point,), self.point_amounts, self.claimed
        flowing = [name for name in named if any(n != 0.0 for n in amounts[name])]
        if not all(name in known for name in flowing):
            return None
        return tuple(known[name] for name in flowing)


def _judged(check_id: str, connection: str, value: float) -> CheckResult:
    tolerance = KIND_TOLERANCE["temperature"]
    return CheckResult(
        id=check_id,
        category=CATEGORY,
        subject=connection,
        result="pass" if value <= tolerance else "fail",
        value=value,
        tolerance=tolerance,
        near_threshold=(
            tolerance / NEAR_THRESHOLD_MARGIN < value <= tolerance * NEAR_THRESHOLD_MARGIN
        ),
    )


def _check(
    connection: str, flow: float, sides: Sequence[HeatInterval], temperatures: Temperatures
) -> CheckResult:
    """The row of `connection` carrying `flow` between `sides` (A, B)."""
    check_id = f"heat_direction.{connection}"

    def not_applicable(reason: Literal["zero_flow", "no_heat_flow"]) -> CheckResult:
        return dormant(id=check_id, category=CATEGORY, subject=connection, reason=reason)

    found = [(temperatures(side.start), temperatures(side.stop)) for side in sides]
    if any(end == () for ends in found for end in ends):
        return not_applicable("zero_flow")
    if abs(flow) <= KIND_TOLERANCE["heat_rate"]:
        return not_applicable("no_heat_flow")
    spans = [(*start, *stop) for start, stop in found if start is not None and stop is not None]
    if len(spans) != len(found):
        reason = "no derived temperature at an end of the heat connection"
        return unsupported(id=check_id, category=CATEGORY, subject=connection, reason=reason)
    source, sink = spans if flow > 0.0 else spans[::-1]
    return _judged(check_id, connection, min(sink) - max(source))


def heat_direction_checks(
    connections: Sequence[Mapping[str, Any]],
    at: Mapping[str, float],
    intervals: Mapping[str, Mapping[str, HeatInterval]],
    temperatures: Temperatures,
) -> list[CheckResult]:
    """One `heat_direction.<connection>` row per `heat-v1` connection of `connections` whose two
    ports have an interval in `intervals` (by instance, then port), in document order."""
    found = []
    for connection in connections:
        if connection["definition"] != HEAT:
            continue
        ends = (connection["from"], connection["to"])
        sides = [intervals.get(e["instance"], {}).get(e["port"]) for e in ends]
        known = [side for side in sides if side is not None]
        if len(known) == len(sides):
            flow = connection_flow(connection, at)
            found.append(_check(connection["id"], flow, known, temperatures))
    return found
