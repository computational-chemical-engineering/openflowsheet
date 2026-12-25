"""What a v2-compiled run tells its verifier about its solve: the phase report of the converged
points, and the policy's scales of its label rows. Split out of `v2_compiled_run`."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.application.v2_start_march import STEADY, PointRates, coefficients
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.material.scales import PolicyScalesError
from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.phase.contract import ContractResult
from openflowsheet.phase.labels import label
from openflowsheet.registry.tokens import Coded
from openflowsheet.std.rate_law import P_STANDARD, at_rest
from openflowsheet.units_v2.compile import CompiledUnitsV2, UnitToCompile
from openflowsheet.units_v2.compile import point_id as compiled_point_id
from openflowsheet.units_v2.rates import is_kinetic
from openflowsheet.verify.phase_report import (
    UNSUPPORTED_REASONS,
    PhaseReport,
    PhaseStabilityEntry,
    PointPhaseReport,
    ReactionEquilibriumEntry,
    StabilityWitness,
)

if TYPE_CHECKING:
    from openflowsheet.application.v2_compiled_run import V2Problem


def _label_scales(
    compiled: CompiledUnitsV2, policy: SolvePolicy, saturated: Mapping[str, str] | None = None
) -> tuple[dict[str, float], dict[str, float]]:
    """`label_tolerance` and `label_nominal` (ruling LINE07-F6-cert §5): every label row of
    `compiled` and every controller's `saturated` row (id -> kind,
    `v2_controllers.saturated_rows`) by id, at the policy's tolerance and nominal of its kind; a
    kind the policy does not carry is left out."""
    kinds = {row.row: row.kind for found in compiled.labels.values() for row in found}
    kinds.update(saturated or {})
    tolerance = {
        row: _tolerance(policy, kind)
        for row, kind in kinds.items()
        if kind in policy.residual_tolerances
    }
    return tolerance, {
        r: _nominal(policy, kind) for r, kind in kinds.items() if kind in policy.scales
    }


def _reaction_entry(
    problem: V2Problem, point_id: str, result: ContractResult
) -> ReactionEquilibriumEntry | None:
    """The evidence of a point with a `basis` (ADR 0082) at the solution."""
    inputs = problem.point_inputs(point_id, result.x)
    found = problem.model.reaction_record(point_id, inputs)
    if found is None:
        return None
    return ReactionEquilibriumEntry(found.basis_species, found.accuracy, found.near_threshold)


def trace_notices(problem: V2Problem, result: ContractResult) -> tuple[Coded, ...]:
    """`trace_underflow(<instance>, <c>)` (X13-spec sections 2.7 and 5) of each component whose
    equilibrium amount at a converged run's point is below the least normal double."""
    found = []
    for point_id, _ in result.closure if result.converged else ():
        if problem.model.opened_dormant(point_id):
            continue
        record = problem.model.reaction_record(point_id, problem.point_inputs(point_id, result.x))
        instance = point_id.partition("#")[0]
        for component in record.underflowed if record is not None else ():
            found.append(Coded("trace_underflow", {"instance": instance, "component": component}))
    return tuple(found)


def resting_reactions(problem: V2Problem, x: Sequence[float]) -> frozenset[tuple[str, str]]:
    """Each (instance, reaction) of a kinetic unit whose reversible rate has both terms exactly 0
    at its outlet's state at `x` (X13-spec 3.1); a dormant outlet has no rate."""
    found: set[tuple[str, str]] = set()
    for unit in problem.units:
        if not is_kinetic(unit.binding):
            continue
        name, (outlet,) = unit.binding.instance, unit.wiring.material["outlet"]
        *amounts, _, pressure = (
            problem.at(outlet.variable_id(slot), np.asarray(x)) for slot in outlet.slots
        )
        carried = unit.binding.ports["outlet"][0].carried
        total = math.fsum(amounts)
        if total == 0.0:
            continue
        partial = {
            c: n / total * pressure / P_STANDARD for c, n in zip(carried, amounts, strict=True)
        }
        found.update((name, r.id) for r in unit.binding.reactions if at_rest(r, partial))
    return frozenset(found)


#: `rate_beyond_resolution` (X13-spec section 5): V times the reverse term over the tolerance of the
#: rate's row from which rounding of ĥ alone moves the row by a fifth of its tolerance or more.
_UNRESOLVED: Final = 2e13


def resolution_notices(
    problem: V2Problem, tanks: Sequence[str], result: ContractResult
) -> tuple[Coded, ...]:
    """`rate_beyond_resolution(<instance>, <r>)` of each reaction of each of the `std.cstr`
    instances `tanks` whose rate row rounding decides at the run's last state, converged or
    not."""
    units = {u.binding.instance: u for u in problem.units}
    return tuple(
        Coded("rate_beyond_resolution", {"instance": name, "reaction": r})
        for name in tanks
        for r in _unresolved(problem, units[name], result.x)
    )


def _unresolved(problem: V2Problem, unit: UnitToCompile, x: npt.NDArray[np.float64]) -> list[str]:
    """The reversible reactions of the tank `unit` whose reverse term times V is at least
    `_UNRESOLVED` tolerances of their row at `x`; none where its outlet is dormant or has no
    state."""
    name, (outlet,) = unit.binding.instance, unit.wiring.material["outlet"]
    *amounts, _, pressure = (problem.at(outlet.variable_id(slot), x) for slot in outlet.slots)
    held = np.array(amounts)
    if not held.any():
        return []
    pid = compiled_point_id(name, "rx")
    try:
        values = np.array(problem.model.evaluate(pid, problem.point_inputs(pid, x)).values)
        bound = problem.compiled.points[pid]
        volume: float = unit.model.volume  # type: ignore[attr-defined]
        found = []
        for reaction in unit.binding.reactions:
            law = reaction.kinetics
            if law is None or not law.reversible:
                continue
            # the reverse term: the rate without it, less the rate
            forward = replace(reaction, kinetics=replace(law, reversible=False))
            both = (forward, reaction)
            names = unit.binding.ports["outlet"][0].carried
            read = PointRates(
                both, names, coefficients(both, names), tuple(bound.symbols), bound.slots, pressure
            )
            without, net = read.at(values, held)
            tolerance = problem.declared_tolerance[f"{name}.rate[{reaction.id}]"]
            if volume * (without - net) >= _UNRESOLVED * tolerance:
                found.append(reaction.id)
    except (DomainError, StatePointRefusedError, OverflowError):
        return []
    return found


def kinetic_notices(
    problem: V2Problem, resting: frozenset[tuple[str, str]], settling: Mapping[str, str]
) -> tuple[Coded, ...]:
    """Of each unit with rates `steady_state_not_unique_checked(<instance>)`, and
    `reaction_at_rest(<instance>, <r>)` of each of the `resting` reactions. `settling` says of a run
    that failed from both starts how the march of each `std.cstr` ended (`V2Problem.settling`)."""
    kinetic = [u.binding.instance for u in problem.units if is_kinetic(u.binding)]
    return (
        *(Coded("steady_state_not_unique_checked", {"instance": name}) for name in kinetic),
        *(
            Coded("reaction_at_rest", {"instance": name, "reaction": r})
            for name, r in sorted(resting)
        ),
        *_unsettled(settling),
    )


def _unsettled(settling: Mapping[str, str]) -> tuple[Coded, ...]:
    """`steady_state_not_found(<instance>, <reason>)` of the tanks whose march found no steady
    state, or, where every tank has one, `flowsheet` of each."""
    stopped = {name: reason for name, reason in settling.items() if reason != STEADY}
    return tuple(
        Coded("steady_state_not_found", {"instance": name, "reason": reason})
        for name, reason in sorted((stopped or dict.fromkeys(settling, "flowsheet")).items())
    )


def solve_notices(
    problem: V2Problem,
    result: ContractResult,
    resting: frozenset[tuple[str, str]],
    settling: Mapping[str, str],
    tanks: Sequence[str],
) -> tuple[Coded, ...]:
    """The notices of a solve: `trace_notices`, `kinetic_notices` (the `settling` of a converged
    run is not told) and `resolution_notices` of the `std.cstr` instances `tanks`."""
    return (
        *trace_notices(problem, result),
        *kinetic_notices(problem, resting, {} if result.converged else settling),
        *resolution_notices(problem, tanks, result),
    )


def _dormant(problem: V2Problem, point_id: str, reason: str) -> bool:
    """Opened dormant, or opened flowing and closed dormant (X13-rulings 8b)."""
    return problem.model.opened_dormant(point_id) or reason == "zero_flow"


def _phase_report(problem: V2Problem, result: ContractResult) -> PhaseReport | None:
    if not result.converged:
        return None
    entries = []
    for point_id, report in result.closure:
        if _dormant(problem, point_id, report.reason):
            # ADR 0065 D6, sheet C4: a dormant point is not evaluated and is null in reports
            # (`zero_flow`); D7's vocabulary has no stability word for it, so it has no entry
            # (finding F6-W5b1-F2; DECISION F6-W5b1c-3)
            continue
        families = problem.model.signature(point_id) or ()
        labels = tuple(label(f).render() for f in families)
        witness = None
        if report.witness is not None:
            witness = StabilityWitness((1.0,), float(report.tm_min or 0.0), report.witness.render())
        entries.append(
            PointPhaseReport(
                point_id,
                "+".join(labels),
                labels,
                (),
                PhaseStabilityEntry(
                    # an `unsupported` test is told by its reason (ADR 0064 Amendment 5, 64-m:
                    # `inconclusive` is never read as a pass; DECISION STAB1-WO1-3)
                    "witness"
                    if witness is not None
                    else "unsupported"
                    if report.reason in UNSUPPORTED_REASONS
                    else "stable",
                    report.claim,
                    witness,
                    report.trial_set,
                    report.reason,
                    report.near_threshold,
                    report.tm_min,
                ),
                _reaction_entry(problem, point_id, result),
            )
        )
    return PhaseReport(tuple(entries))


#: The kinds a policy scales as another of the same unit (`std.pfr`'s enthalpy flow at a node).
_SCALED_AS: Final = {"enthalpy_flow": "heat_rate"}


def _nominal(policy: SolvePolicy, kind: str) -> float:
    kind = _SCALED_AS.get(kind, kind)
    if kind not in policy.scales:
        raise PolicyScalesError(f"the policy carries no nominal for kind {kind!r}")
    return float(policy.scales[kind])


def _tolerance(policy: SolvePolicy, kind: str) -> float:
    entry = policy.residual_tolerances.get(kind)
    if entry is None:
        raise PolicyScalesError(f"the policy carries no residual tolerance for kind {kind!r}")
    return float(entry["absolute"]) + float(entry["relative"]) * float(entry["scale"])
