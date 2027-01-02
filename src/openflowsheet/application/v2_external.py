"""External units (ADR 0084) on the v2-compiled route: what `v2_compiled_run` calls for a unit whose
model is a program of its own (X27, design note sections 5.3, 5.5 and 9).

- `external_builder`: the constructor of `units_v2.external_unit.ExternalUnit` for a registered
  model of the class `external_process`. It reads the description again; it starts nothing.
- `external_sessions`: the children of a run. One session per unit, for every start of the run, is
  opened at once; a fault there is the run's refusal. The verifier's own session, in a directory of
  its own and with a budget of its own, starts at its first question, and never where the solver's
  has failed: it then gives the same fault. All children are gone when the `with` ends.
- `for_verifier`: the units as the verifier compiles them, asking their own sessions.
- `external_start`: one call at the inlets of the start; the closed answer is the outlets' start.
- `opened_units`: the opening rule, the last act of every start. In flow order, n, T, P and h of
  each unit's outlets become its closed answer at the inlets of the start vector, so that its
  balance is closed before the first step, and every Newton step keeps it so.
- `open_balance`: how far a balance of an external unit is open at a state, for the closing rule.
- `convention_refusals`: a component that the conserved rows let change needs a formation enthalpy.
- `opening_refusals`: a bundle with an external unit is not opened again, until its record can
  answer in place of the model (X27-WO6).
"""

from __future__ import annotations

import math
import sys
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.adapters.external.session import CallBudget, ExternalSession, SessionLimits
from openflowsheet.adapters.external.unit_messages import Opening
from openflowsheet.adapters.external.unit_program import ExternalProgram
from openflowsheet.compile.spec import DomainError
from openflowsheet.methods.convention import ConventionRefusedError, check_reaction
from openflowsheet.reaction.structure import null_space
from openflowsheet.registry import Registry, default_registry
from openflowsheet.registry.descriptor import Registered
from openflowsheet.registry.external import (
    SHIFT,
    ExternalDescriptionError,
    inlet_point,
    inlet_temperature,
    moved_parameter,
    outlet_point,
    outlet_temperature,
    registered_description,
)
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import reactivation
from openflowsheet.units_v2.compile import UnitToCompile
from openflowsheet.units_v2.energy import port_reads, port_values
from openflowsheet.units_v2.external_block import (
    Conserved,
    ExternalAnswer,
    ExternalFault,
    Purpose,
    Question,
)
from openflowsheet.units_v2.external_order import flow_order
from openflowsheet.units_v2.external_unit import ExternalUnit, unit_variable
from openflowsheet.units_v2.forms import port_dormant
from openflowsheet.units_v2.types import ParameterValue
from openflowsheet.verify.v2_certificate import UnitTerms

__all__ = [
    "EXTERNAL",
    "ExternalRun",
    "convention_refusals",
    "distinct",
    "external_builder",
    "external_sessions",
    "external_start",
    "for_verifier",
    "is_external",
    "open_balance",
    "opened_units",
    "opening_refusals",
    "with_balances",
]

#: The execution class of a model that is a program of its own.
EXTERNAL: Final = "external_process"


def is_external(entry: Registered) -> bool:
    """Whether the registered unit model is an external one without code of its own."""
    document = entry.document
    return (
        document["payload"].get("execution", {}).get("class") == EXTERNAL
        and document["implementation"]["factory"] is None
    )


def external_builder(
    registry: Registry, entry: Registered
) -> Callable[[Mapping[str, ParameterValue]], ExternalUnit] | Coded:
    """The unit's constructor from an instance's parameters, or why its description cannot be
    read."""
    try:
        description, package = registered_description(entry, registry.import_root(entry))
    except ExternalDescriptionError as error:
        return error.coded
    model = (entry.id, entry.version, entry.descriptor_sha256, entry.self_sha256)
    manifest = entry.document["payload"]
    return lambda parameters: ExternalUnit(description, package, manifest, model, parameters)


# ---------------------------------------------------------------------------------------------
# The sessions of a run


def _program(unit: ExternalUnit) -> ExternalProgram:
    """The model's program. Its `{python}` is this process's interpreter until a registration can
    name another (DECISION X27-WO5-4)."""
    return ExternalProgram(unit.description, unit.package, Path(sys.executable))


def _opening(item: UnitToCompile, unit: ExternalUnit) -> Opening:
    wiring = item.wiring
    interface = unit.interface(item.binding.instance, wiring)
    ports = tuple(port.name for port in interface.ports)
    return Opening(
        ports=ports,
        components=interface.components,
        molar_masses=unit.molar_masses(wiring),
        inputs=interface.input_ids,
        outputs=interface.output_ids,
        settings=unit.settings,
        constants=unit.constants,
    )


@dataclass
class _Verifying:
    """The verifier's model: a session that `start` opens at the first question, and none where the
    `solver`'s has failed."""

    solver: ExternalSession
    start: Callable[[], ExternalSession]
    session: ExternalSession | None = None
    fault: ExternalFault | None = None

    def __call__(self, question: Question, purpose: Purpose) -> ExternalAnswer:
        fault = self.solver.fault or self.fault
        if fault is not None:
            raise fault
        try:
            if self.session is None:
                self.session = self.start()
            return self.session(question, purpose)
        except ExternalFault as failed:
            self.fault = failed
            raise


@dataclass
class ExternalRun:
    """The open sessions of a run: the solver's and the verifier's, by instance."""

    solver: dict[str, ExternalSession] = field(default_factory=dict)
    verifier: dict[str, _Verifying] = field(default_factory=dict)

    @property
    def faults(self) -> tuple[Coded, ...]:
        """Why a child ended before its time, each once: no artifact of the run says it."""
        found = [model.fault for model in self.solver.values()]
        found += [model.fault for model in self.verifier.values()]
        return distinct(fault.coded for fault in found if fault is not None)


def distinct(codes: Iterable[Coded]) -> tuple[Coded, ...]:
    """`codes` without repeats, in their order (a `Coded` has no hash)."""
    found: list[Coded] = []
    for coded in codes:
        if coded not in found:
            found.append(coded)
    return tuple(found)


def with_balances(
    units: Sequence[UnitToCompile], terms: tuple[UnitTerms, ...]
) -> tuple[UnitTerms, ...]:
    """`terms`, the verifier's, with what each external unit of `units` conserves: check (3)."""
    external = {
        item.binding.instance: item.model.conserved(item.wiring)
        for item in units
        if isinstance(item.model, ExternalUnit)
    }
    return tuple(
        replace(unit, external=_named_rows(external[unit.instance]))
        if unit.instance in external
        else unit
        for unit in terms
    )


def _named_rows(conserved: Conserved) -> tuple[tuple[str, Mapping[str, float]], ...]:
    return tuple(
        (name, {c: float(conserved.matrix[i, k]) for k, c in enumerate(conserved.components)})
        for i, name in enumerate(conserved.rows)
    )


@contextmanager
def external_sessions(units: Sequence[UnitToCompile]) -> Iterator[ExternalRun]:
    """The sessions of the external ones of `units` (module docstring); no folder and no child
    without one. Raises the `ExternalFault` of a session that does not open."""
    run = ExternalRun()
    external = [(item, item.model) for item in units if isinstance(item.model, ExternalUnit)]
    if not external:
        yield run
        return
    with ExitStack() as stack:
        given = tempfile.TemporaryDirectory(prefix="ofs-external-", ignore_cleanup_errors=True)
        root = Path(stack.enter_context(given))
        solving = SessionLimits(calls=CallBudget())
        checking = SessionLimits(calls=CallBudget())

        def opened(
            item: UnitToCompile, unit: ExternalUnit, name: str, limits: SessionLimits
        ) -> ExternalSession:
            instance, opening = item.binding.instance, _opening(item, unit)
            session = ExternalSession(instance, _program(unit), opening, root / name, limits)
            return stack.enter_context(session)

        for index, (item, unit) in enumerate(external):
            instance = item.binding.instance
            session = opened(item, unit, f"{index}-solver", solving)
            verifying = _Verifying(
                session,
                lambda item=item, unit=unit, name=f"{index}-verifier": opened(  # type: ignore[misc]
                    item, unit, name, checking
                ),
            )
            run.solver[instance], run.verifier[instance] = session, verifying
            unit.calls.model, unit.checker.model = session, verifying
        yield run


def for_verifier(units: tuple[UnitToCompile, ...]) -> tuple[UnitToCompile, ...]:
    """`units` with each external one asking the verifier's session; the same tuple without one."""
    if not any(isinstance(item.model, ExternalUnit) for item in units):
        return units
    return tuple(
        replace(item, model=item.model.for_verifier())
        if isinstance(item.model, ExternalUnit)
        else item
        for item in units
    )


# ---------------------------------------------------------------------------------------------
# The start


class _Start:
    """One unit's start in `v2_compiled_run._start`: `states` holds the (n..., h, P) of each
    connection so far, `fixed` what a specification gives."""

    def __init__(
        self,
        problem: Any,
        item: UnitToCompile,
        states: Mapping[str, tuple[float, ...]],
        fixed: Mapping[str, float],
    ) -> None:
        assert isinstance(item.model, ExternalUnit)
        self.problem, self.unit = problem, item.model
        self.fixed, self.states = fixed, states
        self.instance = item.binding.instance
        self.layouts = {port: found[0] for port, found in item.wiring.material.items()}
        self.block = self.unit.block(self.instance, item.wiring)
        interface = self.block.interface
        self.inlets = [port.name for port in interface.inlets]
        self.outlets = [port.name for port in interface.outlets]
        self.components = interface.components

    def _own(self, name: str) -> str:
        return unit_variable(self.instance, "x", name)

    def _point(self, name: str, inputs: tuple[float, ...]) -> tuple[float, float]:
        """(T, enthalpy flow) of a point of the unit opened at `inputs`."""
        pid, model = f"{self.instance}#{name}", self.problem.model
        bound = self.problem.compiled.points[pid]
        if bound.discovered:
            model.open(pid, inputs)
        found = model.evaluate(pid, inputs)
        out = dict(zip(tuple(bound.symbols), found.values, strict=True))
        flow = reactivation.point_enthalpy_flow(bound.discovered, bound.slots, out, found)
        return float(found.temperature), float(flow)

    def _mass(self, port: str, amounts: Sequence[float]) -> float:
        masses = self.unit.stream_masses(self.layouts[port])
        return sum(m * n for m, n in zip(masses, amounts, strict=True))

    def _pressure(self, port: str) -> float:
        """The start of a pressure that the model is given: a specification's, else the hint's of a
        torn stream, else the first inlet's."""
        layout = self.layouts[port]
        fixed = self.fixed.get(layout.variable_id(layout.slots[-1]))
        if fixed is not None:
            return fixed
        known = self.states.get(layout.connection)
        return known[-1] if known else self.states[self.layouts[self.inlets[0]].connection][-1]

    def inputs(self, values: dict[str, float]) -> dict[str, float]:
        """u by name, at the inlets of the start; the unit's own variables go into `values`."""
        u = {"Q": self.fixed.get(unit_variable(self.instance, "Q", self.unit.duty), 0.0)}
        for port in self.inlets:
            *amounts, h, p = self.states[self.layouts[port].connection]
            rests = port_dormant(amounts)
            t = 0.0 if rests else self._point(inlet_point(port), (*amounts, h, p))[0]
            names = self.unit.stream_components(self.layouts[port])
            u |= {f"{port}.n.{c}": n for c, n in zip(names, amounts, strict=True)}
            u |= {f"{port}.T": t, f"{port}.P": p}
            values[self._own(inlet_temperature(port))] = t
        u |= {f"{port}.P": self._pressure(port) for port in self.outlets}
        for parameter in self.unit.movable:
            name = parameter["name"]
            variable = self._own(moved_parameter(name))
            u[name] = self.fixed.get(variable, float(self.unit.parameters[name]))  # type: ignore[arg-type]
            values[variable] = u[name]
        return u

    def temperature(self, port: str, answer: Mapping[str, float]) -> float:
        """T of an outlet: the model's own, with the shift of the mode `duty` where it is known."""
        shift = self.fixed.get(self._own(SHIFT), 0.0) if self.unit.shifted else 0.0
        return answer[f"{port}.T"] + shift

    def answer(self, values: dict[str, float]) -> tuple[dict[str, float], dict[str, float]]:
        """(u, the closed answer to it) by name, at the inlets; the unit's own variables but the
        duty go into `values`."""
        u = self.inputs(values)
        given = self.block.values([u[name] for name in self.block.input_ids])
        answer = dict(zip(self.block.output_ids, given, strict=True))
        for port in self.outlets:
            values[self._own(outlet_temperature(port))] = self.temperature(port, answer)
        return u, answer

    def outlet(self, port: str, answer: Mapping[str, float]) -> tuple[tuple[float, ...], float]:
        """(state, enthalpy flow) of an outlet at `temperature`."""
        names = self.unit.stream_components(self.layouts[port])
        amounts = tuple(answer[f"{port}.n.{c}"] for c in names)
        t = self.temperature(port, answer)
        p = answer.get(f"{port}.P", self._pressure(port))
        if port_dormant(amounts):
            h = self.states[self.layouts[self.inlets[0]].connection][-2]
            return (*amounts, h, p), 0.0
        flow = self._point(outlet_point(port), (*amounts, t, p))[1]
        return (*amounts, flow / self._mass(port, amounts), p), flow


def external_start(
    problem: Any,
    item: UnitToCompile,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """The outlet states of an external unit in `_start`, and its own variables into `values`: one
    call at the inlets of the start, or the answer that the session already has."""
    start = _Start(problem, item, states, fixed)
    u, answer = start.answer(values)
    found, heat = {}, 0.0
    for port in start.outlets:
        state, flow = start.outlet(port, answer)
        found[start.layouts[port].connection] = state
        heat += flow
    for port in start.inlets:
        *amounts, h, _ = states[start.layouts[port].connection]
        heat -= start._mass(port, amounts) * h
    duty = unit_variable(start.instance, "Q", start.unit.duty)
    values[duty] = u["Q"] if start.unit.shifted else heat
    return found


def opened_units(problem: Any, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """`x` after the opening rule (module docstring), `x` itself without an external unit. Besides
    the outlets, T of each inlet is made that of its stream: the block reads it. A connected outlet
    that is a declared tear is set too, in place of its hint. Where the model refuses a state, this
    unit and those after it stay as they are: the first residual gives the same refusal."""
    external = [item for item in problem.units if isinstance(item.model, ExternalUnit)]
    units = {item.binding.instance: item for item in external}
    order = flow_order({name: (item.inlets, item.outlets) for name, item in units.items()})
    with suppress(DomainError):
        for name in order:
            x = _opened(problem, units[name], x)
    return x


def _opened(
    problem: Any, item: UnitToCompile, x: npt.NDArray[np.float64]
) -> npt.NDArray[np.float64]:
    at = dict(zip(problem.variable_ids, map(float, x), strict=True))
    reads = port_reads(problem.topology.energies, item.binding.instance)
    layouts = [found[0] for found in item.wiring.material.values()]
    states = {
        layout.connection: tuple(at[layout.variable_id(slot)] for slot in layout.slots)
        for layout in layouts
    }
    start = _Start(problem, item, states, {**at, **port_values(reads, at)})
    written: dict[str, float] = {}
    _, answer = start.answer(written)
    for port in start.outlets:
        layout = start.layouts[port]
        state, _ = start.outlet(port, answer)
        written |= dict(zip(map(layout.variable_id, layout.slots), state, strict=True))
    return np.array([written.get(v, at[v]) for v in problem.variable_ids], dtype=np.float64)


def open_balance(problem: Any, x: Sequence[float] | npt.NDArray[np.float64]) -> float:
    """The largest |sum out - sum in| of a row that an external unit conserves at `x`, mol/s,
    summed as the certificate sums it (check (3)); 0 without an external unit."""
    at = dict(zip(problem.variable_ids, map(float, x), strict=True))
    return max(
        (
            abs(_open(item, row, at))
            for item in problem.units
            if isinstance(item.model, ExternalUnit)
            for _, row in _named_rows(item.model.conserved(item.wiring))
        ),
        default=0.0,
    )


def _open(item: UnitToCompile, row: Mapping[str, float], at: Mapping[str, float]) -> float:
    assert isinstance(item.model, ExternalUnit)
    terms = []
    for (layout, *_), sign in (
        (found, 1.0 if found[0].connection in item.outlets else -1.0)
        for found in item.wiring.material.values()
    ):
        names = item.model.stream_components(layout)
        amounts = (at[layout.variable_id(slot)] for slot in layout.slots)
        terms += [sign * row[c] * n for c, n in zip(names, amounts, strict=False)]
    return math.fsum(terms)


# ---------------------------------------------------------------------------------------------
# Refusals


def convention_refusals(
    units: Sequence[UnitToCompile], records: Mapping[str, Mapping[str, Any]]
) -> list[Coded]:
    """`component_not_reaction_consistent(<c>)` for each component that the conserved rows of an
    external unit let change and whose record has no formation enthalpy: the flowsheet's enthalpy
    would then say nothing of the heat of reaction (design note section 6)."""
    external = [(item.model, item.wiring) for item in units if isinstance(item.model, ExternalUnit)]
    changing = [c for model, wiring in external for c in _changing(model.conserved(wiring))]
    found = []
    for component in dict.fromkeys(changing):
        try:
            check_reaction(records, {component: 1.0}, "g")
        except ConventionRefusedError as error:
            found.append(error.coded)
    return found


def _changing(conserved: Conserved) -> list[str]:
    """The components whose amounts the conserved rows let change."""
    rows = tuple(tuple(Fraction(float(x)) for x in row) for row in conserved.matrix)
    free = null_space(rows, len(conserved.components))
    return [c for index, c in enumerate(conserved.components) if any(nu[index] for nu in free)]


def opening_refusals(
    document: Mapping[str, Any], registry: Registry | None = None
) -> tuple[Coded, ...]:
    """Why a bundle with the revision `document` is not opened or run again (module docstring)."""
    held = registry or default_registry()
    for instance in document.get("instances", ()):
        model = instance.get("model") or {}
        try:
            entry = held.resolve("unit_model", model["id"], model["version"])
        except (KeyError, ValueError):
            continue  # the used extensions' own check
        if is_external(entry):
            params = {"construct": "external_record", "foundation": "X27-WO6"}
            return (Coded("construct_unavailable", params),)
    return ()
