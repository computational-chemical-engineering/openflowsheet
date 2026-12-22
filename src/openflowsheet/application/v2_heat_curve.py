"""ADR 0065 D11's heat curves: a projection of a solved v2 run, computed on request (ADR 0068's
rule C5: derived after the solve from the verified state). It is in no artifact, certificate or
identity of the run.

An instance whose manifest has `heat_curve: {port, side, points}` gives `points` PH points of its
process side, evenly spaced in ĥ from the `from` to the `to` end of the port's `heat_ports` entry,
at the `to` end's P and the side's amounts, each opened by the method's unrestricted flash on a
fresh composition (`verify.stream_point.reflash`). The cumulative Q is ṁ (ĥ - ĥ_from), the heat into the
side up to there, so the last one is the heat the side took up.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from openflowsheet.registry import default_registry
from openflowsheet.verify.stream_point import StreamPointInput, reflash

if TYPE_CHECKING:
    from openflowsheet.application.v2_compiled_run import V2CompiledRun
    from openflowsheet.verify.v2_certificate import V2Evidence
    from openflowsheet.verify.v2_heat import HeatEnd, HeatInterval

__all__ = ["HeatCurve", "heat_curves"]


@dataclass(frozen=True, slots=True)
class HeatCurve:
    """One instance's curve: per point T (K) and the cumulative heat into the side (W)."""

    instance: str
    port: str
    side: str
    temperatures: tuple[float, ...]
    heats: tuple[float, ...]


def heat_curves(run: V2CompiledRun) -> tuple[HeatCurve, ...]:
    """The curves of `run`'s instances, in instance order; `()` unless the run is `VERIFIED`. An
    instance without `heat_curve` and a dormant side have none. A point the method refuses raises
    the method's `DomainError` or `StatePointRefusedError`."""
    if run.certificate.verification_status != "VERIFIED":
        return ()
    terms = {u.instance: u for u in run.evidence.units}
    at = run.state()
    found = []
    for item in run.problem.topology.units:
        unit = item.model
        manifest = default_registry().resolve("unit_model", unit.model_id, unit.version)
        declared = manifest.document["payload"]["heat_curve"]
        if declared is None:
            continue
        instance = item.binding.instance
        interval = terms[instance].heat_ports[declared["port"]]
        curve = _curve(run.evidence, at, interval, instance, declared)
        if curve is not None:
            found.append(curve)
    return tuple(found)


def _coordinates(evidence: V2Evidence, end: HeatEnd) -> tuple[tuple[str, ...], str, str]:
    """The variables (amounts, ĥ, P) of a curve's end: its one stream, or its PH point."""
    if end.point is not None:
        spec, variables = evidence.points[end.point]
        if spec == (("h", "specific_enthalpy"), ("P", "pressure")):
            return variables[:-2], variables[-2], variables[-1]
        raise ValueError(f"heat_curve: {end.point} is not a specific-enthalpy, pressure point")
    if len(end.connections) != 1:
        raise ValueError(f"heat_curve: an end of {len(end.connections)} streams has no one state")
    (stream,) = (s for s in evidence.streams if s.connection == end.connections[0])
    return stream.amounts, stream.h, stream.pressure


def _curve(
    evidence: V2Evidence,
    at: Mapping[str, float],
    interval: HeatInterval,
    instance: str,
    declared: Mapping[str, Any],
) -> HeatCurve | None:
    amounts, h_from, _ = _coordinates(evidence, interval.start)
    _, h_to, pressure = _coordinates(evidence, interval.stop)
    n = tuple(at[a] for a in amounts)
    if all(value == 0.0 for value in n):
        return None
    stream = next(s for s in evidence.streams if s.amounts == amounts)
    mass_flow = sum(m * a for m, a in zip(stream.molar_masses, n, strict=True))
    start, stop, count = at[h_from], at[h_to], declared["points"]
    model, _ = evidence.fresh_material()
    temperatures, heats = [], []
    for k in range(count):
        h = stop if k == count - 1 else start + (stop - start) * (k / (count - 1))
        name = f"heat_curve:{instance}:{k}"
        point = StreamPointInput(name, n, h, at[pressure], stream.substream)
        temperatures.append(reflash(model, point)[1].temperature)
        heats.append(mass_flow * (h - start))
    return HeatCurve(
        instance, declared["port"], declared["side"], tuple(temperatures), tuple(heats)
    )
