"""What a v2-compiled run tells its verifier about its solve: the phase report of the converged
points, their specs, and the policy's scales of its label rows; and what it tells its user, the
notices. Split out of `v2_compiled_run`."""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.application.v2_repropagation import CSTR
from openflowsheet.application.v2_start_march import STEADY, PointRates, coefficients
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.material.scales import PolicyScalesError
from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.phase.contract import ContractResult
from openflowsheet.phase.labels import label
from openflowsheet.phase.types import StabilityReport
from openflowsheet.registry.tokens import Coded
from openflowsheet.std.pfr import RADAU_A, STAGES
from openflowsheet.std.rate_law import P_STANDARD, at_rest
from openflowsheet.units_v2.compile import CompiledUnitsV2, UnitToCompile, material_spec
from openflowsheet.units_v2.compile import point_id as compiled_point_id
from openflowsheet.units_v2.nodes import point_node
from openflowsheet.units_v2.rates import is_kinetic
from openflowsheet.units_v2.types import BoundReaction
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


def _evidence_points(
    compiled: CompiledUnitsV2,
) -> dict[str, tuple[tuple[tuple[str, str], tuple[str, str]], tuple[str, ...]]]:
    """Each state point's D2 spec and bound inputs (`V2Evidence.points`)."""
    return {
        pid: (
            material_spec(_declared_spec(compiled, pid)),
            (*bound.amounts, *bound.spec_inputs),
        )
        for pid, bound in compiled.points.items()
    }


def _declared_spec(compiled: CompiledUnitsV2, point_id: str) -> Any:
    """A point's D2 spec: a unit's declared one, or a derived specification's XP point's (sheet
    C3, `CompiledUnitsV2.derived`; F6-W5b2b-F2)."""
    derived = compiled.derived.get(point_id)
    if derived is not None:
        return derived
    instance, point = point_id.split("#")
    for decl in compiled.declarations:
        if decl.instance == instance:
            for pid, spec, _, _ in decl.state_points:
                if pid == point:
                    return spec
    raise KeyError(point_id)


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


#: `rate_beyond_resolution` (X13-spec section 5): the reverse flow of a rate's row over the row's
#: tolerance from which rounding alone moves the row by a fifth of its tolerance or more.
_UNRESOLVED: Final = 2e13


def resolution_notices(problem: V2Problem, result: ContractResult) -> tuple[Coded, ...]:
    """`rate_beyond_resolution(<instance>, <r>)` of each reaction of each `std.cstr` and `std.pfr`
    whose rate rows rounding decides at the run's last state, converged or not."""
    return tuple(
        Coded("rate_beyond_resolution", {"instance": unit.binding.instance, "reaction": r})
        for unit in problem.units
        for r, (flow, row) in reverse_flows(problem, unit, result.x).items()
        if flow >= _UNRESOLVED * problem.declared_tolerance[row]
    )


def reverse_flows(
    problem: V2Problem, unit: UnitToCompile, x: npt.NDArray[np.float64]
) -> dict[str, tuple[float, str]]:
    """Of each reversible reaction of the kinetic `unit` the reverse flow at `x`, mol/s, with a row
    that it sets: V times the reverse term of a tank, or its largest share in a row of one element
    of `std.pfr` (X13-rulings 11). None where the outlet is dormant or a point has no state."""
    read = {"std.cstr": _tank_flows, "std.pfr": _element_flows}.get(unit.model.model_id)
    reactions = tuple(
        r for r in unit.binding.reactions if r.kinetics is not None and r.kinetics.reversible
    )
    if read is None or not reactions:
        return {}
    (outlet,) = unit.wiring.material["outlet"]
    *amounts, _, pressure = (problem.at(outlet.variable_id(slot), x) for slot in outlet.slots)
    if not any(amounts):
        return {}
    try:
        return read(_Reverse(problem, unit, reactions, x, np.array(amounts), pressure))
    except (DomainError, StatePointRefusedError, OverflowError):
        return {}


@dataclass(frozen=True)
class _Reverse:
    """The reverse terms of the `reactions` of `unit` at the state `x`, where the outlet has
    `amounts` and `pressure`."""

    problem: V2Problem
    unit: Any
    reactions: tuple[BoundReaction, ...]
    x: npt.NDArray[np.float64]
    amounts: npt.NDArray[np.float64]
    pressure: float

    def at(self, point: str, amounts: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """r_b, mol/(m3 s), of each reaction at `point` with these `amounts`: the rate without its
        reverse term, less the rate."""
        pid = compiled_point_id(self.unit.binding.instance, point)
        problem, names = self.problem, self.unit.binding.ports["outlet"][0].carried
        values = np.array(problem.model.evaluate(pid, problem.point_inputs(pid, self.x)).values)
        bound = problem.compiled.points[pid]
        forward = (
            replace(r, kinetics=replace(r.kinetics, reversible=False))  # type: ignore[type-var]
            for r in self.reactions
        )
        both = (*forward, *self.reactions)
        nu, outputs = coefficients(both, names), tuple(bound.symbols)
        read = PointRates(both, names, nu, outputs, bound.slots, self.pressure)
        without, net = np.split(np.array(read.at(values, amounts)), 2)
        found: npt.NDArray[np.float64] = without - net
        return found


def _tank_flows(reverse: _Reverse) -> dict[str, tuple[float, str]]:
    unit = reverse.unit
    flows = unit.model.volume * reverse.at("rx", reverse.amounts)
    name = unit.binding.instance
    return {
        r.id: (float(flow), f"{name}.rate[{r.id}]")
        for r, flow in zip(reverse.reactions, flows, strict=True)
    }


def _element_flows(reverse: _Reverse) -> dict[str, tuple[float, str]]:
    """max over the elements e and rows i of (V/N) Σ_j |a_ij| r_b(e, j)."""
    problem, unit, model = reverse.problem, reverse.unit, reverse.unit.model
    name, reactions = unit.binding.instance, unit.binding.reactions
    (owned,) = (d.owned_variables for d in problem.compiled.declarations if d.instance == name)
    extents = np.array(
        [[problem.at(v, reverse.x) for v in nodes] for nodes in model.unpacked(owned)[0]]
    )
    inlets = unit.wiring.material["inlet"]
    fed = [[problem.at(c.variable_id(slot), reverse.x) for slot in c.slots[:-2]] for c in inlets]
    nu = coefficients(reactions, unit.binding.ports["outlet"][0].carried)
    held = np.sum(fed, axis=0)[:, None] + nu @ extents
    rates = np.array(
        [reverse.at(point_node(model.point, k + 1), held[:, k]) for k in range(model.nodes)]
    ).reshape(model.elements, STAGES, len(reverse.reactions))
    shares = model.volume / model.elements * np.abs(RADAU_A) @ rates
    return {
        r.id: (float(flow), f"{name}.colloc[{r.id}][1]")
        for r, flow in zip(reverse.reactions, shares.max(axis=(0, 1)), strict=True)
    }


def kinetic_notices(
    problem: V2Problem,
    resting: frozenset[tuple[str, str]],
    settling: Mapping[str, str],
    unresolved: Collection[str],
) -> tuple[Coded, ...]:
    """Of each unit with rates `steady_state_not_unique_checked(<instance>)`, and
    `reaction_at_rest(<instance>, <r>)` of each of the `resting` reactions. `settling` says of a run
    that failed from both starts how the march of each `std.cstr` ended (`V2Problem.settling`), and
    `unresolved` holds the instances that `rate_beyond_resolution` names."""
    kinetic = [u.binding.instance for u in problem.units if is_kinetic(u.binding)]
    return (
        *(Coded("steady_state_not_unique_checked", {"instance": name}) for name in kinetic),
        *(
            Coded("reaction_at_rest", {"instance": name, "reaction": r})
            for name, r in sorted(resting)
        ),
        *_unsettled(settling, unresolved),
    )


def _unsettled(settling: Mapping[str, str], unresolved: Collection[str]) -> tuple[Coded, ...]:
    """`steady_state_not_found(<instance>, <reason>)` of the tanks whose march found no steady
    state, or, where every tank has one, `flowsheet` of each but the `unresolved`: rounding ends
    the run there, and a better start of the other units does not help (X13-rulings 15)."""
    stopped = {name: reason for name, reason in settling.items() if reason != STEADY}
    others = dict.fromkeys(settling.keys() - set(unresolved), "flowsheet")
    return tuple(
        Coded("steady_state_not_found", {"instance": name, "reason": reason})
        for name, reason in sorted((stopped or others).items())
    )


def start_notices(problem: V2Problem) -> tuple[Coded, ...]:
    """`last_start_used` of a `problem` that was solved from the last start, and `empty_start_used`
    of one from the third, whose empty tears drop the hints' flows (ADR 0065 Amendment 15). A run
    reports such a problem only when its solve converged. The third start not with a `std.cstr`:
    these runs had it, without a notice, in 0.8.0."""
    if problem.last_start:
        return (Coded("last_start_used"),)
    if not problem.refilling or any(u.model_id == CSTR for u in problem.topology.terms):
        return ()
    return (Coded("empty_start_used"),)


def solve_notices(
    problem: V2Problem,
    result: ContractResult,
    resting: frozenset[tuple[str, str]],
    settling: Mapping[str, str],
) -> tuple[Coded, ...]:
    """The notices of a solve: `trace_notices`, `kinetic_notices` (the `settling` of a converged
    run is not told), `resolution_notices` and `start_notices`."""
    resolution = resolution_notices(problem, result)
    unresolved = {str(notice.params["instance"]) for notice in resolution}
    return (
        *trace_notices(problem, result),
        *kinetic_notices(problem, resting, {} if result.converged else settling, unresolved),
        *resolution,
        *start_notices(problem),
    )


def _dormant(problem: V2Problem, point_id: str, reason: str) -> bool:
    """Opened dormant, or opened flowing and closed dormant (X13-rulings 8b)."""
    return problem.model.opened_dormant(point_id) or reason == "zero_flow"


def _within_the_flash(
    problem: V2Problem, point_id: str, report: StabilityReport
) -> StabilityReport:
    """`report`, with the flash's tm and `near_threshold` at a point whose held set stands although
    its flash finds a phase less (`V2Problem.within`; ADR 0065 Amendment 15)."""
    tm = problem.within.get(point_id)
    return report if tm is None else replace(report, near_threshold=True, tm_min=tm)


def _phase_report(problem: V2Problem, result: ContractResult) -> PhaseReport | None:
    if not result.converged:
        return None
    entries = []
    for point_id, closed in result.closure:
        report = _within_the_flash(problem, point_id, closed)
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
