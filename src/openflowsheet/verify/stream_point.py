"""The `stream_point` check of a v2-compiled run (LINE07-slice D-S6 (6); ADR 0065 D11, finding
F6S-a; sheet C7 of `docs/derivations/F6-std-seed.md`).

A flowing material connection's derived state is its PH point under the producer side's method
(C7), evaluated on the verifier's fresh composition (ADR 0063 D8): the verifier registers a point
of its own at the connection's (n, ĥ, P), opens it (the method's unrestricted flash) and evaluates
it. A refusal, by the method or by the solve, fails the check with reason
`stream_point_refused(<connection>)`, so such a run is never `VERIFIED` (D11, E-F6-22). A dormant
connection (every amount `+0.0`, ADR 0065 D7) has no derived state: its check is
`not_applicable(ZERO_FLOW)`.

Check id `stream_point.<connection>`, category `bounds_and_domain` (a refused derived state is a
state outside the method's domain).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import (
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.verify import CheckResult, dormant

__all__ = ["CATEGORY", "StreamPoint", "StreamPointInput", "stream_point_checks"]

CATEGORY: Final = "bounds_and_domain"
#: The point's spec: specific enthalpy and pressure (an `h_mass` connection's coordinates).
_PH: Final = (("h", "specific_enthalpy"), ("P", "pressure"))


@dataclass(frozen=True, slots=True)
class StreamPointInput:
    """One material connection as the run's state gives it: its id, its carried amounts (the
    method's component order, mol/s), ĥ (J/kg) and P (Pa), and the substream (method set key)
    of its producer side."""

    connection: str
    n: tuple[float, ...]
    h: float
    pressure: float
    substream: str


@dataclass(frozen=True, slots=True)
class StreamPoint:
    """A derived stream state: T (K), the opened signature and each candidate phase's amount
    (mol/s; `+0.0` at an inactive one), in the method's candidate order."""

    connection: str
    temperature: float
    signature: tuple[str, ...]
    amounts: tuple[tuple[str, float], ...]


def _point_id(connection: str) -> str:
    return f"stream_point:{connection}"


def stream_point_checks(
    model: MaterialModel, streams: Sequence[StreamPointInput]
) -> tuple[tuple[CheckResult, ...], tuple[StreamPoint, ...]]:
    """D-S6 (6) on every connection of `streams`, in order, on `model` (the verifier's fresh
    material model, which this function registers its points on); the checks and the derived
    states of the connections whose point evaluated."""
    checks: list[CheckResult] = []
    found: list[StreamPoint] = []
    for stream in streams:
        check_id = f"stream_point.{stream.connection}"
        if all(amount == 0.0 for amount in stream.n):
            checks.append(dormant(id=check_id, category=CATEGORY, subject=stream.connection))
            continue
        point = _point_id(stream.connection)
        inputs = (*stream.n, stream.h, stream.pressure)
        try:
            symbols = model.state_point(
                point,
                StateInputs(tuple(f"{point}.n{i}" for i in range(len(stream.n))), ("h", "P")),
                _PH,
                stream.substream,
                PhasePolicy("method", "equilibrium"),
                OutputRequest(per_phase=("n",), mixture=("T",)),
            )
            model.open(point, inputs)
            evaluation = model.evaluate(point, inputs)
        except (DomainError, StatePointRefusedError):
            checks.append(
                CheckResult(
                    id=check_id,
                    category=CATEGORY,
                    subject=stream.connection,
                    result="fail",
                    reason=f"stream_point_refused({stream.connection})",
                )
            )
            continue
        signature = model.signature(point) or ()
        checks.append(
            CheckResult(id=check_id, category=CATEGORY, subject=stream.connection, result="pass")
        )
        found.append(
            StreamPoint(
                stream.connection,
                float(evaluation.values[0]),
                signature,
                tuple(
                    (name.removesuffix(".n"), float(value))
                    for name, value in zip(symbols.outputs, evaluation.values, strict=True)
                    if name.endswith(".n")
                ),
            )
        )
    return tuple(checks), tuple(found)
