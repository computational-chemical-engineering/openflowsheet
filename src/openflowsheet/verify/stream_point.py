"""The `stream_point` check of a v2-compiled run (LINE07-slice D-S6 (6); ADR 0081 D5, which
replaces ADR 0065 D11's "Stream points"; sheet C7 of `docs/derivations/F6-std-seed.md`).

A flowing material connection's derived state has a **source** (`StreamSource`, chosen by the
certificate from `x` and the fresh compile): (a) `point`, a non-dormant point of the producer
side carrying the connection's amounts at its P bitwise, or (b) `routed`, a routed port of such
a point, its members the fresh routing's (ADR 0065 D9, R3) at `x`. Such a connection inherits
its source's claim (derivation Corollary 4.6): no flash. The source confers a result only from
a verified parent (the point bound, its `state_point` and every `phase_admissibility` row
`pass`), else the row is `unsupported(stream_point_unsourced(<connection>, <point>))`; a source
without a claim (`claim_absent`) fails `stream_point_refused(<connection>)`. The rows
(`source_check`): per component |n_c - Σ_j n_j,c| <= `KIND_TOLERANCE["molar_flow"]`, else
`stream_point_inconsistent(<connection>, n)`; the extensive |ṁĥ - Σ_j n_j h_j| <= τ_E of the
producer unit, else `stream_point_inconsistent(<connection>, h)` (`unsupported` without τ_E); T
inside the method's domain, else `stream_point_refused(<connection>)`. The check's value is its
deciding row's (the enthalpy row's on a pass). The derived `StreamPoint` is the source's T, the
members' labels as the method's opening renders that phase set (Q4.R3: per chain, in the
source's order) and each candidate family's amount.

(c) A connection without a source (`rediscovered`) keeps the re-flash: the verifier registers a
point of its own at the connection's (n, ĥ, P), opens it (the method's unrestricted flash) and
evaluates it. A refusal, by the method or by the solve, fails the check with reason
`stream_point_refused(<connection>)`, so such a run is never `VERIFIED` (D11, E-F6-22).

A dormant connection (every amount `+0.0`, ADR 0065 D7) has no derived state: its check is
`not_applicable(ZERO_FLOW)`. Check id `stream_point.<connection>`, category
`bounds_and_domain` (a refused derived state is a state outside the method's domain).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Final, Literal

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import (
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    PointEvaluation,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.phase_id import PhaseId
from openflowsheet.phase.labels import label
from openflowsheet.verify import CheckResult, dormant, evaluated, unsupported
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE

__all__ = [
    "CATEGORY",
    "SourceSlot",
    "StreamPoint",
    "StreamPointInput",
    "StreamSource",
    "rediscovered",
    "reflash",
    "source_check",
    "stream_point_checks",
]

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
    """A derived stream state: T (K), the signature and each candidate phase's amount (mol/s;
    `+0.0` at an inactive one), in the method's candidate order."""

    connection: str
    temperature: float
    signature: tuple[str, ...]
    amounts: tuple[tuple[str, float], ...]


@dataclass(frozen=True, slots=True)
class SourceSlot:
    """One member of a source: its index in the source's signature, its rendering there, its
    claimed component amounts (mol/s) and its molar enthalpy h_j (J/mol) at the claim."""

    index: int
    rendering: str
    n: tuple[float, ...]
    h: float


@dataclass(frozen=True, slots=True)
class StreamSource:
    """ADR 0081 D5's source of one connection: its kind, the source point, the parent's state
    (`verified`; `unverified` by the parent rule; `absent` when the point has no claim), the
    claim's T, the members (the routing's assignment order; every slot for `point`), the
    connection's ṁ (kg/s), τ_E of the producer unit (W; `None` without an energy check), the
    method's T domain and its candidate families."""

    kind: Literal["point", "routed"]
    point: str
    state: Literal["verified", "unverified", "absent"]
    temperature: float
    members: tuple[SourceSlot, ...]
    mass_flow: float
    tolerance: float | None
    domain: tuple[float, float] | None
    families: tuple[str, ...]


def _point_id(connection: str) -> str:
    return f"stream_point:{connection}"


def _failed(check: CheckResult, reason: str) -> CheckResult:
    return replace(check, result="fail", reason=reason)


def rendered_members(members: Sequence[SourceSlot]) -> tuple[tuple[str, SourceSlot], ...]:
    """Q4.R3's labels of the members as a phase set of their own: the source's order within each
    chain (its sort is per slot, so a subset keeps it), numbered from 1, chains in D6's order."""
    counts: dict[tuple[str, str | None], int] = {}
    found: list[tuple[PhaseId, SourceSlot]] = []
    for member in sorted(members, key=lambda m: m.index):
        head = label(member.rendering)
        chain = (head.family, head.qualifier)
        counts[chain] = counts.get(chain, 0) + 1
        found.append((PhaseId(head.family, head.qualifier, counts[chain]), member))
    found.sort(key=lambda item: item[0].sort_key())
    return tuple((phase.render(), member) for phase, member in found)


def _sum(values: Sequence[float]) -> float:
    total = 0.0
    for value in values:
        total += value
    return total


def source_check(
    stream: StreamPointInput, source: StreamSource
) -> tuple[CheckResult, StreamPoint | None]:
    """ADR 0081 D5's rows of a source-(a)/(b) connection (module docstring), every sum from
    +0.0 in the members' order; the check and, on a pass, the derived state."""
    connection = stream.connection
    check_id = f"stream_point.{connection}"
    if source.state == "absent":
        reason = f"stream_point_refused({connection})"
        return CheckResult(check_id, CATEGORY, connection, "fail", reason=reason), None
    if source.state == "unverified":
        reason = f"stream_point_unsourced({connection}, {source.point})"
        return unsupported(id=check_id, category=CATEGORY, subject=connection, reason=reason), None
    worst = 0.0
    for k, amount in enumerate(stream.n):
        difference = amount - _sum([member.n[k] for member in source.members])
        if not abs(difference) <= abs(worst):
            worst = difference
            if worst != worst:
                break
    amounts = evaluated(
        id=check_id,
        category=CATEGORY,
        subject=connection,
        value=worst,
        tolerance=KIND_TOLERANCE["molar_flow"],
    )
    if amounts.result != "pass":
        return _failed(amounts, f"stream_point_inconsistent({connection}, n)"), None
    if source.tolerance is None:
        reason = "stream_point: no energy tolerance given (the policy carries no energy_check)"
        return unsupported(id=check_id, category=CATEGORY, subject=connection, reason=reason), None
    flow = 0.0
    for member in source.members:
        flow += _sum(member.n) * member.h
    enthalpy = evaluated(
        id=check_id,
        category=CATEGORY,
        subject=connection,
        value=source.mass_flow * stream.h - flow,
        tolerance=source.tolerance,
    )
    if enthalpy.result != "pass":
        return _failed(enthalpy, f"stream_point_inconsistent({connection}, h)"), None
    t = source.temperature
    if source.domain is not None and not source.domain[0] <= t <= source.domain[1]:
        return _failed(enthalpy, f"stream_point_refused({connection})"), None
    rendered = rendered_members(source.members)
    per_family = tuple(
        (
            family,
            _sum([_sum(m.n) for r, m in rendered if label(r).family == family]),
        )
        for family in source.families
    )
    return enthalpy, StreamPoint(connection, t, tuple(r for r, _ in rendered), per_family)


def _registered(
    model: MaterialModel, stream: StreamPointInput
) -> tuple[str, tuple[float, ...], tuple[str, ...]]:
    """The point `stream_point:<connection>` registered on `model`: its id, its inputs (the
    connection's n, ĥ, P) and its output names."""
    point = _point_id(stream.connection)
    symbols = model.state_point(
        point,
        StateInputs((tuple(f"{point}.n{i}" for i in range(len(stream.n))),), ("h", "P")),
        _PH,
        stream.substream,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("T",)),
    )
    return point, (*stream.n, stream.h, stream.pressure), tuple(symbols.outputs)


def reflash(
    model: MaterialModel, stream: StreamPointInput
) -> tuple[tuple[str, ...], PointEvaluation, tuple[str, ...]]:
    """D5 (c)'s re-flash (and D6's `audit.stream_point`): registers the point
    `stream_point:<connection>` on `model` at the connection's (n, ĥ, P), opens it by the
    method's unrestricted flash and evaluates it; the output names, the evaluation and the
    signature. A refusal raises `DomainError` or `StatePointRefusedError`."""
    point, inputs, outputs = _registered(model, stream)
    model.open(point, inputs)
    evaluation = model.evaluate(point, inputs)
    return outputs, evaluation, tuple(model.signature(point) or ())


def rediscovered(model: MaterialModel, stream: StreamPointInput) -> tuple[float, float]:
    """T (K) and the vapour fraction by the method's unrestricted flash at the connection's
    (n, ĥ, P), at a point registered on `model` as `reflash`'s. The vapour is the `VAPOR` phases,
    or a `single` method's `vapour_like` ones. A refusal raises as there."""
    point, inputs, _ = _registered(model, stream)
    found = model.discover(point, inputs)
    vapour = [
        found.fraction(p.phase)
        for p in found.phases
        if p.phase.family == "VAPOR" or p.character == "vapour_like"
    ]
    return found.temperature, _sum(vapour)


def stream_point_checks(
    model: MaterialModel,
    streams: Sequence[StreamPointInput],
    sources: Mapping[str, StreamSource] = MappingProxyType({}),
) -> tuple[tuple[CheckResult, ...], tuple[StreamPoint, ...]]:
    """D-S6 (6) on every connection of `streams`, in order: a connection in `sources` by its
    source's rows (`source_check`), any other (`rediscovered`, ADR 0081 D5 (c)) re-flashed on
    `model` (the verifier's fresh material model, which this function registers its points on);
    the checks and the derived states of the connections that passed."""
    checks: list[CheckResult] = []
    found: list[StreamPoint] = []
    for stream in streams:
        check_id = f"stream_point.{stream.connection}"
        if all(amount == 0.0 for amount in stream.n):
            checks.append(dormant(id=check_id, category=CATEGORY, subject=stream.connection))
            continue
        source = sources.get(stream.connection)
        if source is not None:
            check, derived = source_check(stream, source)
            checks.append(check)
            if derived is not None:
                found.append(derived)
            continue
        try:
            outputs, evaluation, signature = reflash(model, stream)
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
                    for name, value in zip(outputs, evaluation.values, strict=True)
                    if name.endswith(".n")
                ),
            )
        )
    return tuple(checks), tuple(found)
