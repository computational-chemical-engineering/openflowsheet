"""Runs in time as a reader has them: the rows written and read again, with the ledger, the events
and a new binding (`verify.trajectory.StoredRun`)."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import Any

import documents  # type: ignore[import-not-found]
import drum_runs  # type: ignore[import-not-found]
import numpy as np
from flow_cases import MethodRun, composed  # type: ignore[import-not-found]

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.formula import BDF_VARIABLE, Integrator
from openflowsheet.dynamic.opening import open_run
from openflowsheet.dynamic.options import (
    control_settings,
    corrector_settings,
    flowsheet_norm,
    options_of,
)
from openflowsheet.dynamic.record import SLOPED, Recorder
from openflowsheet.dynamic.stepper import Along, RunResult, StepSettings, run
from openflowsheet.dynamic.trajectory import TrajectoryReader, TrajectoryRow, TrajectoryWriter
from openflowsheet.dynamic.weights import WeightedNorm
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.verify.trajectory import StoredRun

FEED = drum_runs.feed([5.0], [100.0, 200.0])


@dataclasses.dataclass
class Made:
    """A stored run beside the loop's own result."""

    stored: StoredRun
    result: RunResult
    names: tuple[str, ...]

    def changed(self, at: int, column: str, value: Callable[[float], float]) -> StoredRun:
        """The stored run with one number of row `at` altered."""
        rows = list(self.stored.rows)
        x = rows[at].x.copy()
        k = self.names.index(column)
        x[k] = value(float(x[k]))
        rows[at] = dataclasses.replace(rows[at], x=x)
        return dataclasses.replace(self.stored, rows=rows)


def read_back(names: Any, record: Callable[[TrajectoryWriter], Any], optional: Any) -> Any:
    """What `record` appends, written in chunks and read again."""
    chunks: dict[str, bytes] = {}
    writer = TrajectoryWriter(chunks.__setitem__, "run", "0" * 64, names, optional)
    record(writer)
    writer.close_chunk()
    return TrajectoryReader(writer.manifest(True), names, chunks.get).rows()


@dataclasses.dataclass
class Posed:
    """A run's problem and opening, and the tolerances of its columns."""

    given: Any
    opening: Any
    norm: WeightedNorm


def documented(found: Any, opened: Callable[[Any], Any], rtol: float) -> Posed:
    """`opened(binding)`: the run's problem and opening."""
    norm = flowsheet_norm(options_of({"rtol": rtol}), found.problem, found.revision.document)
    return Posed(*opened(found), norm)


def made(posed: Posed, bind: Callable[[], Any], integrator: Integrator = BDF_VARIABLE) -> Made:
    """The run of `posed` with error control, stored; `bind()` is the problem bound anew."""
    given, norm = posed.given, posed.norm
    corrector = corrector_settings(norm, TX_DYNAMIC_V1)
    settings = StepSettings(1.0, corrector=corrector, integrator=integrator)
    options = options_of({"rtol": norm.rtol})
    control = ErrorControl(control_settings(options, norm, TX_DYNAMIC_V1))
    results: list[RunResult] = []

    def record(writer: TrajectoryWriter) -> None:
        recorder = Recorder(writer.append, given.policy, SLOPED)
        results.append(run(given, posed.opening, settings, Along(recorder, control=control)))
        recorder.flush()

    names = tuple(given.problem.variable_ids)
    rows: list[TrajectoryRow] = read_back(names, record, SLOPED)
    result, signature = results[0], posed.opening.record.signature
    document, facts = result.ledger_document(), result.limitations
    stored = StoredRun(bind, norm, rows, signature, result.groups, document, facts, result.end)
    return Made(stored, result, names)


def flowsheet(case_id: str, rtol: float, **members: Any) -> Made:
    """TX-4 or TX-9B as documents, with `members` of the scenario in place of the case's."""
    posed = documented(documents.bound(case_id, **members), documents.opened, rtol)
    return made(posed, lambda: run_problem(documents.bound(case_id, **members)))


def drum_binding(volume: float, t_end: float, interval: float | None = None) -> Any:
    bound = drum_runs.drum(volume, [FEED], t_end)
    horizon = dataclasses.replace(bound.spec.horizon, interval=interval)
    spec = dataclasses.replace(bound.spec, horizon=horizon)
    return dataclasses.replace(bound, spec=spec, policy=TX_DYNAMIC_V1)


def drum(
    rtol: float,
    volume: float = 1.0,
    t_end: float = 400.0,
    interval: float | None = None,
    integrator: Integrator = BDF_VARIABLE,
) -> Made:
    """F7's drum with twice its feed from 5 s on; that of 1 m3 has lost its vapour at 361.5 s."""
    posed = documented(drum_binding(volume, t_end, interval), opened_drum, rtol)
    return made(posed, lambda: run_problem(drum_binding(volume, t_end, interval)), integrator)


def trace(rtol: float = 1e-6) -> Made:
    """1 mol/s through 1 m3 of liquid ammonia, which 1e-4 mol/s of nitrogen enter: of the other
    components and the nitrogen less is held and passed than their usual size."""

    def given() -> Any:
        medium = composed("composed.pr-c1-v1")
        amounts = [float(name == "NH3") for name in medium.components]
        vessel = MethodRun(medium, amounts, 300.0, 3e6)
        vessel.feed[medium.components.index("N2")] = 1e-4
        _, found, opening = vessel.given(((), (0.0,)), 5.0)
        return dataclasses.replace(found, policy=TX_DYNAMIC_V1), opening

    found, opening = given()
    names = found.problem.variable_ids
    atol = rtol * np.array([found.problem.scaling.column[name] for name in names])
    return made(Posed(found, opening, WeightedNorm(rtol, atol)), lambda: given()[0])


def opened_drum(found: Any) -> Any:
    given, state = run_problem(found), drum_runs.at_rest(found)
    held = {name: state[name] for name in (drum_runs.AMOUNT, drum_runs.ENERGY, drum_runs.INTEGRAL)}
    x = np.array([state[name] for name in given.problem.variable_ids])
    pairs = found.spec.differential_map
    return given, open_run(given.problem, pairs, found.policy.solve, x, held)
