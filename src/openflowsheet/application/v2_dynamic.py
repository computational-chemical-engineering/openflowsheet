"""The binder of a dynamic document (ADR 0066 D4, D5, Amendment 1; design note F7-refresh 3.7).

`bind_dynamic` takes a v2 revision and a scenario, and gives the compiled problem and its
`DynamicSpec`, or raises `DynamicRefusedError`. The compile is the steady route's
(`v2_compiled_run`) on the revision `v2_scenario.effective` makes, with the dynamic instances
bound in dynamic mode. Beside that it binds:

- the time inputs and the events to parameters: a parameter bound twice, by a signal, a time input
  or an event's `set`, is `parameter_binding_conflict`;
- the scenario's functional programs, also one that no event names;
- the event functions, each of a kind that has a floor in the policy document, and the events'
  values: one from an output of another kind than its target's is `quantity_kind_mismatch`;
- a `specified` start: every held variable has one value, of `values` or of a fill. A fill is the
  unrestricted flash of its composition at (T, P), scaled to the volume. One component whose other
  phase is as stable there, within the policy's `stability_floor`, has no unique one:
  `fill_undetermined(<instance>)`;
- the exchanges with a co-simulated unit (`v2_exchange`).

`TimedProblem` is `V2Problem` with the parameters that change in time as arguments: the parametric
twin of the same rows (ADR 0008 X9), so a new segment of an input compiles nothing. It also writes
the rate row of a saturated controller's integral (`v2_controllers.RateRow`) and the outlets'
rows of a volume whose phases leave apart (`v2_separation.Separation`), and it names the units
that pass an exact zero on (`dynamic.zero_passing`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
import scipy.sparse as sp

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.application.v2_controllers import RateRow, loop_refusals
from openflowsheet.application.v2_exchange import check_units, exchanged
from openflowsheet.application.v2_findings import compiled_errors
from openflowsheet.application.v2_scenario import (
    DynamicRefusedError,
    Refusal,
    effective,
    in_program,
    invalid,
    located,
    parsed_revision,
    parsed_scenario,
    refused,
    target_name,
    trajectories,
)
from openflowsheet.application.v2_separation import separations
from openflowsheet.application.v2_templates import flattened
from openflowsheet.compile.casadi_backend import TwinEvaluationError, compile_parametric_twin
from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.functional import (
    FunctionalOutput,
    FunctionalRefusedError,
    program_outputs,
)
from openflowsheet.dynamic.spec import DynamicSpec, Fill, Horizon, InitialCondition
from openflowsheet.dynamic.zero_passing import Passage, passages
from openflowsheet.material.model import (
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
    composition_key,
)
from openflowsheet.material.scales import energy_scales
from openflowsheet.material.vid import VariableId
from openflowsheet.methods.compose import CompositionRefusedError
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1, DynamicPolicy, EventFloorError
from openflowsheet.records.lock import data_lock_sha256
from openflowsheet.registry import default_registry
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import unit_blocks
from openflowsheet.units_v2.binding import admit, owner_of, signal_models, signal_rows, v2_units
from openflowsheet.units_v2.compile import specification_row_id, specification_value_id
from openflowsheet.units_v2.holdups import DYNAMIC_FOUNDATION
from openflowsheet.units_v2.templates import TemplateRefusedError
from openflowsheet.units_v2.types import EventAction

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.application.v2_scenario import Effective
    from openflowsheet.dynamic.exchange import Exchange
    from openflowsheet.numerics.solve_record import SolvePolicy
    from openflowsheet.records.stack import StoreStack
    from openflowsheet.registry import Registry
    from openflowsheet.revision_v2 import RevisionV2
    from openflowsheet.units_v2.routing import Assignment, Routed
    from openflowsheet.units_v2.types import ContributionV2, HoldupDecl

__all__ = ["DynamicBinding", "TimedProblem", "bind_dynamic"]

#: How `thermo`'s methods name a (T, P) flash of a pure fluid at saturation.
_DEGENERATE: Final = "tp_flash_degenerate"
_TP: Final = (("T", "temperature"), ("P", "pressure"))


class TimedProblem(route.V2Problem):
    """`V2Problem` whose parameters `timed` are arguments: `values` holds theirs, at first the
    compiled ones. Without any it is `V2Problem` on the pinned backend."""

    def __init__(self, *args: Any, timed: Sequence[str] = ()) -> None:
        super().__init__(*args)
        spec = self.compiled.spec
        self.timed = tuple(timed)
        self.values = {name: spec.parameters[name] for name in self.timed}
        self._twin = compile_parametric_twin(spec, self.timed) if self.timed else None
        self._integrals = {pair.row: pair.column for pair in spec.differential_map or ()}
        self._separations = separations(self)
        #: The steady flash's routed rows only: those of a separation are its own.
        self._route_rows = {
            at: row for at, row in self._route_rows.items() if row[0] not in self._separations
        }
        self._passages = passages(self)
        #: The passages of the units whose zero-flow form is open (`zero_passing.zeros_passed`).
        self.without_flow: tuple[Passage, ...] = ()
        #: How many times `jacobian` was asked for.
        self.jacobians = 0

    def set_values(self, values: Mapping[str, float]) -> None:
        """New values of some of the timed parameters; the points' openings stay."""
        unknown = values.keys() - self.values.keys()
        if unknown:
            raise ValueError(f"{sorted(unknown)} do not change in time")
        self.values.update((name, float(value)) for name, value in values.items())

    @property
    def parameters(self) -> dict[str, float]:
        """The full parameter vector now."""
        return {**self.compiled.spec.parameters, **self.values}

    def specified(self, values: Mapping[str, float]) -> dict[str, tuple[float, float]]:
        """The columns that a specification fixes at one of the parameter `values`: that value and
        the tolerance of the specification's row."""
        found = {}
        for row in self.topology.specifications:
            name = specification_value_id(row.id)
            if name in values:
                tolerance = self.row_tolerance[specification_row_id(row.id)]
                found[row.target] = values[name], tolerance
        return found

    def open_forms(self, present: frozenset[str]) -> None:
        super().open_forms(present)
        units = {subject.split(":")[0] for subject in present}
        self.without_flow = tuple(p for p in self._passages if p.unit in units)

    def phase_routing(self, instance: str, x: npt.NDArray[np.float64]) -> Routed:
        own = self._separations.get(instance)
        return super().phase_routing(instance, x) if own is None else own.routed(x)

    def assignment(self, instance: str) -> Assignment | None:
        """The assignment opened for `instance` (`open_routing`)."""
        return self._assignments.get(instance)

    def held_at_zero(self, signal: str) -> bool:
        """Whether a saturated regime holds the variable `signal` at a limit of 0."""
        return any(row.target == signal and row.limit == 0.0 for row in self._regime_rows.values())

    def _rates(self) -> list[tuple[int, int, RateRow]]:
        """The saturated controllers' rate rows: (row index, the integral's column index, row)."""
        return [
            (at, self._position[self._integrals[rate.row]], rate)
            for at, rate in sorted(self._loops.rates.items())
        ]

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        found = super().residual(x)
        own = {at: rate.value(found[at], float(x[j])) for at, j, rate in self._rates()}
        for separation in self._separations.values():
            own |= {at: value for at, (value, _) in separation.rows(x).items()}
        return tuple(own.get(at, v) for at, v in enumerate(found)) if own else found

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        self.jacobians += 1
        found, rates = super().jacobian(x), self._rates()
        separated = [s.rows(x) for s in self._separations.values()]
        if not rates and not separated:
            return found
        kept = np.ones(found.shape[0])
        kept[[at for at, _, _ in rates]] = [rate.kept for _, _, rate in rates]
        kept[[at for rows in separated for at in rows]] = 0.0
        cells = [(at, j, -1.0 / rate.tau_t) for at, j, rate in rates]
        cells += [
            (at, j, value)
            for rows in separated
            for at, (_, entries) in rows.items()
            for j, value in entries.items()
        ]
        scaled = found.tocoo()
        held = kept[scaled.row] != 0.0
        at_row = np.concatenate([scaled.row[held], [at for at, _, _ in cells]]).astype(np.int64)
        cols = np.concatenate([scaled.col[held], [j for _, j, _ in cells]]).astype(np.int64)
        own = [value for _, _, value in cells]
        data = np.concatenate([(scaled.data * kept[scaled.row])[held], own])
        return sp.csc_matrix((data, (at_row, cols)), shape=found.shape)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        rates = [rate for _, _, rate in self._rates()]
        separated = [s.pattern() for s in self._separations.values()]
        entries = super().pattern()
        if not rates and not separated:
            return entries
        gone = {rate.row for rate in rates if rate.kept == 0.0}
        gone |= {self.row_ids[at] for rows in separated for at in rows}
        own = [(rate.row, self._integrals[rate.row]) for rate in rates]
        own += [
            (self.row_ids[at], self.variable_ids[j])
            for rows in separated
            for at, columns in rows.items()
            for j in columns
        ]
        return tuple(entry for entry in entries if entry[0] not in gone) + tuple(own)

    def _declared_residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        if self._twin is None:
            return super()._declared_residual(x)
        try:
            return self._twin.residual(np.asarray(x, dtype=np.float64), self.values)
        except TwinEvaluationError as error:
            raise DomainError(str(error)) from error

    def _csc(self, x: npt.NDArray[np.float64]) -> Any:
        if self._twin is None:
            return super()._csc(x)
        try:
            return self._twin.jacobian_x(np.asarray(x, dtype=np.float64), self.values)
        except TwinEvaluationError as error:
            raise DomainError(str(error)) from error


@dataclass(frozen=True)
class DynamicBinding:
    #: The revision as compiled: with the variants in place.
    revision: RevisionV2
    spec: DynamicSpec
    problem: TimedProblem
    policy: DynamicPolicy
    notices: tuple[Coded, ...]
    data_lock_sha256: str
    #: Start values that a fill gives beside the held ones: `x[h]` and `x[p]` of its contents.
    guess: Mapping[str, float]
    #: The exchange with the co-simulated unit, when there is one; its child is not made yet.
    exchange: Exchange | None = None


def bind_dynamic(
    revision: RevisionV2 | Mapping[str, Any],
    scenario: Any,
    store: StoreStack,
    *,
    policy: DynamicPolicy = F7_DYNAMIC_V1,
    registry: Registry | None = None,
) -> DynamicBinding:
    """Bind and compile (module docstring)."""
    units = registry or default_registry()
    authored = parsed_revision(revision) if isinstance(revision, Mapping) else revision
    given = parsed_scenario(scenario, authored)
    try:
        flat, templates = flattened(authored, store)
    except TemplateRefusedError as error:
        raise DynamicRefusedError([located(c, authored) for c in error.refusals]) from error
    run = effective(flat, given, units)
    cosimulated = check_units(run, units)
    _admitted(run, store, units)
    timed = _TimedTargets(run, given, units)
    solve = policy.solve
    material, topology, solver, lock, compiled = _compiled(run, store, units, solve, templates)
    contributed = {
        unit.binding.instance: unit.model.contribute(decl, unit.wiring, solver[0], decl.mode)
        for unit, decl in zip(topology.units, compiled.contributed, strict=True)
    }
    states = tuple(s for found in contributed.values() for s in found.discrete_states)
    real = [s.id for s in states if s.values is None]
    problem = TimedProblem(
        compiled, solver[0], topology, solve, timed=tuple(dict.fromkeys((*timed.ids, *real)))
    )
    problem.set_values({g.target: g.value(0, given["t0"]) for g in timed.inputs})
    binder = _Events(given, timed, {s.id: s.quantity_kind for s in states}, policy)
    binder.scenario(_parameter_kinds(run, units, problem), problem)
    binder.units(contributed)
    if binder.refusals:
        raise DynamicRefusedError(binder.refusals)
    start, guess = _start(given, contributed, problem, material, policy.stability_floor)
    horizon = Horizon(
        float(given["t0"]),
        float(given["t_end"]),
        None if given["record"] == "every_step" else float(given["record"]["interval_s"]),
    )
    spec = DynamicSpec(
        problem=compiled.spec,
        differential_map=compiled.spec.differential_map or (),
        discrete_states=states,
        events=tuple(binder.events),
        functionals=tuple(binder.outputs.values()),
        time_inputs=timed.inputs,
        initial_condition=start,
        holdups={name: found.holdups for name, found in contributed.items() if found.holdups},
        horizon=horizon,
    )
    spec, exchange = exchanged(cosimulated, spec, given, topology, contributed)
    notices = tuple(run.notices)
    return DynamicBinding(run.revision, spec, problem, policy, notices, lock, guess, exchange)


def check_revision(
    revision: RevisionV2, store: StoreStack, *, registry: Registry | None = None
) -> None:
    """The revision's own part of `bind_dynamic`, for a validation, which has no scenario: its units
    as they stand, admitted and compiled in time. Raises `DynamicRefusedError`."""
    units = registry or default_registry()
    try:
        flat, templates = flattened(revision, store)
    except TemplateRefusedError as error:
        raise DynamicRefusedError([located(c, revision) for c in error.refusals]) from error
    run = effective(flat, {"quasi_steady": [], "variants": {}, "variant_parameters": {}}, units)
    check_units(run, units)
    _admitted(run, store, units)
    _compiled(run, store, units, F7_DYNAMIC_V1.solve, templates)


def _compiled(
    run: Effective, store: StoreStack, units: Registry, solve: SolvePolicy, templates: Any
) -> tuple[Any, Any, Any, str, Any]:
    """The steady route's steps up to the compiled problem: the material, the topology, the
    solver's material model, the hash of the data lock and the problem."""
    try:
        material = route._material(run.revision, store, energy_scales(solve.as_document()))
        topology = route._topology(run.revision, material, units, run.dynamic)
        solver = material.fresh()
        lock = data_lock_sha256(material.lock.document)
        compiled = route._compile(run.revision, topology, solver, lock, templates)
        if brought := unit_blocks.brought(compiled.spec.blocks, compiled.rows):
            # the time steps and the trajectory's checks know no such unit (ADR 0083 D8)
            raise route.V2RunRefusedError(
                [route._unavailable(construct, DYNAMIC_FOUNDATION) for construct in brought]
            )
    except route.V2RunRefusedError as error:
        raise DynamicRefusedError([located(c, run.revision) for c in error.refusals]) from error
    except CompositionRefusedError as error:
        raise DynamicRefusedError([located(error.coded, run.revision)]) from error
    return material, topology, solver, lock, compiled


def _admitted(run: Effective, store: StoreStack, registry: Registry) -> None:
    """The steady route's admission of the revision, but for the targets and probes of a dynamic
    unit's own variables: only its binding knows what it holds, so the compiler judges them."""
    revision = run.revision
    names = _own_targets(run)
    found = {
        coded.sort_key(): coded
        for coded in (
            *compiled_errors(revision, store, registry),
            *admit(revision, registry),
            *loop_refusals(revision.document),
        )
        if not (
            coded.code == "specification_target_unknown" and coded.params["specification"] in names
        )
    }
    if found:
        raise DynamicRefusedError([located(found[key], revision) for key in sorted(found)])


def _own_targets(run: Effective) -> set[str]:
    """The specifications and probes whose variable is one of a dynamic instance's."""
    document = run.revision.document
    targets = [(s["id"], s["target"]) for s in document["specifications"]]
    targets += [(c["id"], c["from"].get("probe", {})) for c in document["connections"]]
    return {name for name, target in targets if owner_of(target.get("variable", "")) in run.dynamic}


# -- what changes in time --------------------------------------------------------------------------


class _TimedTargets:
    """The parameter ids of the time inputs and of the events' `set` actions."""

    def __init__(self, run: Effective, scenario: Mapping[str, Any], registry: Registry) -> None:
        document = run.revision.document
        units = v2_units(registry)
        declared = {
            i["id"]: units[(i["model"]["id"], i["model"]["version"])].document["payload"][
                "parameters"
            ]
            for i in document["instances"]
        }
        self._manipulable = {
            name: {p["name"]: p["manipulable"] for p in found} for name, found in declared.items()
        }
        self._domains = {
            (name, p["name"]): p["domain"] for name, found in declared.items() for p in found
        }
        self._specifications = {s["id"] for s in document["specifications"]}
        self._refusals: list[Refusal] = []
        #: What a signal or an earlier time input gives.
        signals, _ = signal_rows(run.revision, signal_models(units))
        self._bound = {row.sink for row in signals if row.sink is not None}
        targets = []
        for at, entry in enumerate(scenario["inputs"]):
            targets.append(self._free(entry["target"], f"/inputs/{at}/target"))
            self._bound.add(targets[-1])
        self.inputs, late = trajectories(scenario, targets)
        #: Of the events' actions, by (event, action) position.
        self.actions = {
            (at, k): self._free(action["set"], f"/events/{at}/actions/{k}/set")
            for at, event in enumerate(scenario["events"])
            for k, action in enumerate(event["actions"])
            if "set" in action
        }
        late += self._outside_domains(scenario)
        if self._refusals or late:
            raise DynamicRefusedError([*self._refusals, *late])
        self.ids = tuple(dict.fromkeys((*targets, *self.actions.values())))

    def _outside_domains(self, scenario: Mapping[str, Any]) -> list[Refusal]:
        """Each value of an input's trajectory, and each number an action sets, outside the
        `domain` of its parameter. A value from a program is not known before the run."""
        given = [
            (entry["target"], value, f"/inputs/{at}/trajectory/values/{k}")
            for at, entry in enumerate(scenario["inputs"])
            for k, value in enumerate(entry["trajectory"]["values"])
        ]
        given += [
            (action["set"], action["value"], f"/events/{at}/actions/{k}/value")
            for at, event in enumerate(scenario["events"])
            for k, action in enumerate(event["actions"])
            if "set" in action and not isinstance(action["value"], Mapping)
        ]
        found = []
        for target, value, pointer in given:
            key = (target.get("instance", ""), target.get("parameter", ""))
            domain = self._domains.get(key, {})  # a specification has none
            if not domain.get("min", -math.inf) <= value <= domain.get("max", math.inf):
                params = {"instance": key[0], "parameter": key[1]}
                found.append(refused("parameter_quantity_invalid", params, "scenario", pointer))
        return found

    def _free(self, target: Mapping[str, str], pointer: str) -> str:
        """`parameter`, refused where something else gives it; "" stands for a refused one."""
        found = self.parameter(target, pointer)
        if not isinstance(found, Refusal) and found in self._bound:
            found = _conflict(target, pointer)
        if isinstance(found, Refusal):
            self._refusals.append(found)
            return ""
        return found

    def parameter(self, target: Mapping[str, str], pointer: str) -> str | Refusal:
        """The compiled parameter id of a scenario's target."""
        if "specification" in target:
            name = target["specification"]
            if name in self._specifications:
                return specification_value_id(name)
            params = {"specification": name}
            return refused("specification_target_unknown", params, "scenario", pointer)
        name, parameter = target["instance"], target["parameter"]
        if name not in self._manipulable:
            return refused("instance_missing", {"instance": name}, "scenario", pointer)
        params = {"instance": name, "parameter": parameter}
        if parameter not in self._manipulable[name]:
            return refused("parameter_unknown", params, "scenario", pointer)
        if not self._manipulable[name][parameter]:
            return refused("parameter_not_manipulable", params, "scenario", pointer)
        return VariableId(tuple(name.split("/")), "p", (parameter,)).render()


def _conflict(target: Mapping[str, str], pointer: str) -> Refusal:
    params = {"target": target_name(target)}
    return refused("parameter_binding_conflict", params, "scenario", pointer)


def _parameter_kinds(run: Effective, registry: Registry, problem: TimedProblem) -> dict[str, str]:
    """The quantity kind of each parameter of the problem a program may read: a unit's quantity
    and a specification's value."""
    units = v2_units(registry)
    kinds = {
        specification_value_id(s["id"]): s["kind"] for s in run.revision.document["specifications"]
    }
    for instance in run.revision.document["instances"]:
        manifest = units[(instance["model"]["id"], instance["model"]["version"])].document[
            "payload"
        ]
        owner = tuple(instance["id"].split("/"))
        for p in manifest["parameters"]:
            kind, given = p["quantity_kind"], instance["parameters"].get(p["name"])
            if kind == "from_port" and isinstance(given, Mapping):
                kind = given["kind"]
            kinds[VariableId(owner, "p", (p["name"],)).render()] = kind
    return {name: kind for name, kind in kinds.items() if name in problem.compiled.spec.parameters}


# -- events ----------------------------------------------------------------------------------------


type _Outputs = Mapping[tuple[str, str], FunctionalOutput]


def _program_outputs(
    programs: Mapping[str, Any], parameters: Mapping[str, str], problem: TimedProblem
) -> _Outputs:
    """The outputs of the scenario's functional programs, by the program's name and their own."""
    known: dict[tuple[str, str], FunctionalOutput] = {}
    refusals = []
    for name, program in programs.items():
        try:
            found = program_outputs(program, problem.topology.kinds, parameters)
        except FunctionalRefusedError as error:
            refusals.append(in_program(name, error.coded, error.pointer))
            continue
        known.update(((name, output.id.split(":")[1]), output) for output in found)
    if refusals:
        raise DynamicRefusedError(refusals)
    return known


class _Events:
    """The events of the scenario and of the units, with the functional outputs they name."""

    def __init__(
        self,
        scenario: Mapping[str, Any],
        timed: _TimedTargets,
        states: Mapping[str, str],
        policy: DynamicPolicy,
    ) -> None:
        self._scenario, self._timed, self._states = scenario, timed, states
        #: The kinds of the parameters that a program reads or an action sets (`scenario`).
        self._parameters: Mapping[str, str] = {}
        self._policy = policy
        self.events: list[Event] = []
        self.outputs: dict[str, FunctionalOutput] = {}
        self.refusals: list[Refusal] = []

    def scenario(self, parameters: Mapping[str, str], problem: TimedProblem) -> None:
        known = _program_outputs(self._scenario.get("programs", {}), parameters, problem)
        self._parameters = parameters
        seen: set[str] = set()
        for at, event in enumerate(self._scenario["events"]):
            pointer = f"/events/{at}"
            if event["id"] in seen:
                self.refusals.append(invalid(f"{pointer}/id", "an event before it has this id"))
            seen.add(event["id"])
            self._event(at, event, known, pointer)

    def _event(
        self,
        at: int,
        event: Mapping[str, Any],
        known: _Outputs,
        pointer: str,
    ) -> None:
        """Event `at` of the scenario, at `pointer`."""
        function = self._function(event["function"], known, f"{pointer}/function")
        if function is not None:
            self._floor(self.outputs[function].quantity_kind, f"{pointer}/function")
        actions = [
            self._action((at, k), action, known, f"{pointer}/actions/{k}")
            for k, action in enumerate(event["actions"])
        ]
        self._once(event, actions, pointer)
        self._of_kind(event, actions, pointer)
        made = tuple(a for a in actions if a is not None)
        self.events.append(
            Event(event["id"], function or "", event["direction"], event["priority"], made)
        )

    def _once(
        self, event: Mapping[str, Any], actions: Sequence[EventAction | None], pointer: str
    ) -> None:
        """One event gives one target one value: a second action on it is refused."""
        seen: set[str] = set()
        for k, (action, made) in enumerate(zip(event["actions"], actions, strict=True)):
            if made is None:
                continue
            if made.target in seen:
                target = target_name(action["set"]) if "set" in action else made.target
                params = {"event": event["id"], "target": target}
                self._refuse("event_target_duplicate", params, f"{pointer}/actions/{k}")
            seen.add(made.target)

    def _of_kind(
        self, event: Mapping[str, Any], actions: Sequence[EventAction | None], pointer: str
    ) -> None:
        """A value that an output gives is of its target's kind; a number is in that kind."""
        for k, (action, made) in enumerate(zip(event["actions"], actions, strict=True)):
            if made is None or not isinstance(made.value, str):
                continue
            kinds = self._parameters if made.kind == "set" else self._states
            if self.outputs[made.value].quantity_kind != kinds[made.target]:
                target = target_name(action["set"]) if "set" in action else made.target
                params = {"event": event["id"], "target": target}
                self._refuse("quantity_kind_mismatch", params, f"{pointer}/actions/{k}/value")

    def units(self, contributed: Mapping[str, ContributionV2]) -> None:
        """The units' own events, each id prefixed by its instance."""
        for instance, found in contributed.items():
            for own in found.event_functionals:
                name = f"{instance}.{own.id}"
                self.outputs[name] = FunctionalOutput(name, "event", own.quantity_kind, own.build)
                self.events.append(Event(name, name, own.direction, own.priority, own.actions))
                try:
                    self._policy.event_floor(own.quantity_kind)
                except EventFloorError as error:
                    self.refusals.append(Refusal(error.coded, "revision", f"/instances/{instance}"))

    def _refuse(self, code: str, params: Mapping[str, str], pointer: str) -> None:
        self.refusals.append(refused(code, params, "scenario", pointer))

    def _floor(self, kind: str, pointer: str) -> None:
        try:
            self._policy.event_floor(kind)
        except EventFloorError as error:
            self.refusals.append(Refusal(error.coded, "scenario", pointer))

    def _output(self, named: Mapping[str, str], known: _Outputs, pointer: str) -> str | None:
        output = known.get((named["program"], named["output"]))
        if output is None:
            self._refuse("functional_program_invalid", {"pointer": pointer}, pointer)
            return None
        self.outputs[output.id] = output
        return output.id

    def _function(self, named: Mapping[str, str], known: _Outputs, pointer: str) -> str | None:
        """An event's function: an output of the role `event`."""
        output = self._output(named, known, pointer)
        if output is not None and self.outputs[output].role != "event":
            self._refuse("functional_program_invalid", {"pointer": pointer}, pointer)
            return None
        return output

    def _action(
        self,
        place: tuple[int, int],
        action: Mapping[str, Any],
        known: _Outputs,
        pointer: str,
    ) -> EventAction | None:
        if "empty" in action:
            params = {"construct": "event_action:empty", "foundation": DYNAMIC_FOUNDATION}
            self._refuse("construct_unavailable", params, f"{pointer}/empty")
            return None
        value = action["value"]
        if isinstance(value, Mapping):
            value = self._output(value, known, f"{pointer}/value")
            if value is None:
                return None
        else:
            value = float(value)
        if "set" in action:
            return EventAction("set", self._timed.actions[place], value)
        if action["assign"] not in self._states:
            at = f"{pointer}/assign"
            self.refusals.append(invalid(at, "not a variable with a balance in time"))
            return None
        return EventAction("assign", action["assign"], value)


# -- a specified start -----------------------------------------------------------------------------


def _start(
    scenario: Mapping[str, Any],
    contributed: Mapping[str, ContributionV2],
    problem: TimedProblem,
    material: Any,
    floor: float,
) -> tuple[InitialCondition, dict[str, float]]:
    """The initial condition with a value for every held variable, and the guesses of the fills."""
    given = scenario["initial_condition"]
    if given["kind"] == "steady_at_t0":
        return InitialCondition("steady_at_t0", {}), {}
    held = {pair.column for pair in problem.compiled.spec.differential_map or ()}
    start = _Start(held)
    for at, entry in enumerate(given.get("values", ())):
        start.give(entry["vid"], float(entry["value"]), f"/initial_condition/values/{at}/vid")
    guess: dict[str, float] = {}
    fills = []
    for at, entry in enumerate(given.get("fills", ())):
        pointer = f"/initial_condition/fills/{at}"
        fill = Fill(
            entry["instance"],
            entry["cv"],
            float(entry["T"]),
            float(entry["P"]),
            {c: float(z) for c, z in entry["composition"].items()},
        )
        found = _filled(fill, contributed, problem, material, floor, pointer)
        if isinstance(found, Refusal):
            start.refusals.append(found)
            continue
        fills.append(fill)
        guess.update(found.guess)
        for column, value in found.held.items():
            start.give(column, value, pointer)
    values = start.complete(problem.variable_ids)
    return InitialCondition("specified", values, tuple(fills)), guess


class _Start:
    """The values of the held variables, each given once."""

    def __init__(self, held: set[str]) -> None:
        self._held = held
        self._values: dict[str, float] = {}
        self.refusals: list[Refusal] = []

    def _refuse(self, code: str, params: Mapping[str, str], pointer: str) -> None:
        self.refusals.append(refused(code, params, "scenario", pointer))

    def give(self, column: str, value: float, pointer: str) -> None:
        if column not in self._held:
            self.refusals.append(invalid(pointer, "not a variable that the start gives"))
        elif column in self._values:
            self._refuse("parameter_binding_conflict", {"target": column}, pointer)
        self._values[column] = value

    def complete(self, order: Sequence[str]) -> dict[str, float]:
        """The values, when every held variable has one; else `DynamicRefusedError`."""
        missing = [c for c in order if c in self._held and c not in self._values]
        if missing and not self.refusals:
            params = {"columns": ", ".join(missing)}
            self._refuse("initial_state_undetermined", params, "/initial_condition")
        if self.refusals:
            raise DynamicRefusedError(self.refusals)
        return self._values


@dataclass(frozen=True, slots=True)
class _Filled:
    held: dict[str, float]
    guess: dict[str, float]


def _filled(
    fill: Fill,
    contributed: Mapping[str, ContributionV2],
    problem: TimedProblem,
    material: Any,
    floor: float,
    pointer: str,
) -> _Filled | Refusal:
    """The contents of `fill` (module docstring), on a material model of its own: the problem's
    points are not opened here."""
    volume = _volume(fill, contributed, pointer)
    if isinstance(volume, Refusal):
        return volume
    contribution = contributed[fill.instance]
    model = material.fresh()[0]
    unit = next(u for u in problem.units if u.binding.instance == fill.instance)
    methods = composition_key(volume.substream, unit.binding.method_sets[volume.side])
    components = model.composition(methods).provider.describe().components
    total = sum(fill.composition.values())
    if not set(fill.composition) <= set(components) or total <= 0.0:
        rule = f"fractions with a sum above 0, of {', '.join(components)}"
        return invalid(f"{pointer}/composition", rule)
    fractions = [fill.composition.get(c, 0.0) / total for c in components]
    single = sum(1 for z in fractions if z) == 1
    try:
        margin, found = _flashed(model, methods, fractions, fill)
    except StatePointRefusedError as error:
        return Refusal(error.coded, "scenario", pointer)
    except DomainError as error:
        code = "fill_undetermined" if _DEGENERATE in str(error) else "state_outside_domain"
        return refused(code, {"instance": fill.instance}, "scenario", pointer)
    if single and (len(found.phase_amounts) > 1 or margin <= floor):
        params = {"instance": fill.instance}
        return refused("fill_undetermined", params, "scenario", pointer)
    return _scaled(
        fill, volume, contribution, problem, fractions, found, model.molar_masses(methods)
    )


def _volume(
    fill: Fill, contributed: Mapping[str, ContributionV2], pointer: str
) -> HoldupDecl | Refusal:
    """The control volume, of a given size, that `fill` names."""
    if fill.instance not in contributed:
        params = {"instance": fill.instance}
        return refused("instance_missing", params, "scenario", f"{pointer}/instance")
    holdups = contributed[fill.instance].holdups
    volume = next((v for v in holdups if v.cv == fill.cv), None)
    if volume is None or volume.volume is None:
        rule = f"not a control volume of a given size of {fill.instance}"
        return invalid(f"{pointer}/cv", rule)
    return volume


def _flashed(model: Any, methods: str, n: Sequence[float], fill: Fill) -> tuple[float, Any]:
    """The unrestricted flash of 1 mol of `n` at the fill's (T, P): how far the closest trial phase
    is from stable (|tm|, infinite without one), and the evaluation."""
    names = tuple(f"n{k}" for k in range(len(n)))
    outputs = OutputRequest(mixture=("enthalpy_flow",), volumes=True)
    policy = PhasePolicy("method", "equilibrium")
    model.state_point("fill", StateInputs((names,), ("T", "P")), _TP, methods, policy, outputs)
    inputs = (*n, fill.temperature, fill.pressure)
    margin = model.open("fill", inputs).stability.tm_min
    return math.inf if margin is None else abs(margin), model.evaluate("fill", inputs)


def _scaled(
    fill: Fill,
    volume: HoldupDecl,
    contribution: ContributionV2,
    problem: TimedProblem,
    fractions: Sequence[float],
    found: Any,
    masses: Sequence[float],
) -> _Filled:
    """`found`, of 1 mol, scaled to the control volume."""
    totals = [sum(slot) for slot in found.phase_amounts]
    molar_volume = sum(n * v for n, v in zip(totals, found.phase_volumes, strict=True))
    enthalpy = sum(n * h for n, h in zip(totals, found.phase_enthalpies, strict=True))
    assert volume.volume is not None
    space = problem.compiled.spec.parameters[volume.volume]
    amount = space / molar_volume
    held = {column: amount * z for column, z in zip(volume.amounts, fractions, strict=True)}
    owner = tuple(fill.instance.split("/"))
    energy = VariableId(owner, "U", (), point=fill.cv).render()
    if any(p.column == energy for p in contribution.differential_pairs):
        held[energy] = amount * enthalpy - fill.pressure * space
    mass = sum(z * m for z, m in zip(fractions, masses, strict=True))
    guess = {
        VariableId(owner, "x", ("h",)).render(): enthalpy / mass,
        VariableId(owner, "x", ("p",)).render(): fill.pressure,
    }
    return _Filled(held, {v: a for v, a in guess.items() if v in problem.variable_ids})
