"""The registered dynamic cases (`docs/derivations/TX-registration.md` section 3) as `SpecProblem`s,
written from the registration's rows, and the loop with imposed steps.

`imposed` makes the steps in the product's own loop. A history may be given: the loop has no other
way in before a checkpoint can be resumed."""

from __future__ import annotations

import dataclasses
import itertools
import json
import math
import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

sys.path[:0] = [str(Path(__file__).parents[1] / "f7")]

import numpy as np  # noqa: E402
from loop_support import (  # type: ignore[import-not-found]  # noqa: E402,E501
    SpecProblem,
    loop_problem,
    opened,
)

from openflowsheet.dynamic import options  # noqa: E402
from openflowsheet.dynamic.control import (  # noqa: E402
    ControlSettings,
    ErrorControl,
    ImposedControl,
)
from openflowsheet.dynamic.events import Event  # noqa: E402
from openflowsheet.dynamic.formula import (  # noqa: E402
    BDF_VARIABLE,
    HistoryRow,
    Integrator,
    combined,
    extrapolation,
)
from openflowsheet.dynamic.functional import FunctionalOutput  # noqa: E402
from openflowsheet.dynamic.inputs import TimeInput, input_values, segments_at  # noqa: E402
from openflowsheet.dynamic.ledger import Balance  # noqa: E402
from openflowsheet.dynamic.options import norm_of, options_of  # noqa: E402
from openflowsheet.dynamic.reader import Volume  # noqa: E402
from openflowsheet.dynamic.row_corrector import RowCorrectorSettings  # noqa: E402
from openflowsheet.dynamic.run_state import RunEndError  # noqa: E402
from openflowsheet.dynamic.spec import Horizon  # noqa: E402
from openflowsheet.dynamic.stepper import (  # noqa: E402
    Along,
    Beginning,
    RunProblem,
    StepSettings,
    _Loop,
)
from openflowsheet.dynamic.weights import WeightedNorm  # noqa: E402
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1  # noqa: E402
from openflowsheet.units_v2.types import DiscreteState  # noqa: E402

SCRIPTS = Path(__file__).parents[2] / "docs" / "derivations" / "scripts"
REFERENCE = json.loads((SCRIPTS / "tx_reference.json").read_text(encoding="utf-8"))


POLICY = TX_DYNAMIC_V1


def corrector_settings(norm: WeightedNorm, **numbers: Any) -> RowCorrectorSettings:
    """`numbers` in place of the policy's."""
    given = options.corrector_settings(norm, POLICY)
    return dataclasses.replace(given, numbers=dataclasses.replace(given.numbers, **numbers))


def control_settings(norm: WeightedNorm, **document: Any) -> ControlSettings:
    return options.control_settings(options_of(document), norm, POLICY)


@dataclasses.dataclass(frozen=True)
class Case:
    problem: Any
    start: Mapping[str, float]
    scales: Mapping[str, float]
    #: The fluxes of each balance row at a state, one by one: a closure is small against their
    #: sizes.
    fluxes: Callable[[Any], Any]
    inputs: tuple[TimeInput, ...] = ()
    events: tuple[Event, ...] = ()
    outputs: tuple[FunctionalOutput, ...] = ()
    states: tuple[DiscreteState, ...] = ()
    volumes: tuple[Volume, ...] = ()

    def settings(self, rtol: float, **numbers: Any) -> RowCorrectorSettings:
        """The registration's weights: atol_q = rtol s_q. `numbers` in place of the policy's."""
        return corrector_settings(self.norm(rtol=rtol), **numbers)

    def norm(self, kinds: Mapping[str, str] | None = None, **document: Any) -> WeightedNorm:
        """The weights that the options `document` give; `kinds` of the columns, for `atol`."""
        return norm_of(options_of(document), self.problem, kinds or {})

    @property
    def balances(self) -> list[Balance]:
        """Every flux of a row is a source given one by one: these problems have no connections."""
        return [
            Balance(p.column, p.row, p.holdup_kind, (), sources=lambda x, k=k: self.fluxes(x)[k])
            for k, p in enumerate(self.problem.pairs)
        ]

    def posed(self, t_end: float) -> RunProblem:
        """The run problem to `t_end`."""
        given = {name: getattr(self, name) for name in ("events", "outputs", "states", "volumes")}
        balances = self.balances
        return loop_problem(self.problem, t_end, balances=balances, inputs=self.inputs, **given)

    def passing(self, x: Any) -> Any:
        """The sum of |flux| of each balance row."""
        return [sum(map(abs, row)) for row in self.fluxes(x)]


# TX-1, the mass balance alone (the problem of the order table, section 6) ------------------------

FEED, RATE, MASS = 2.0, 0.002, 400.0


def tank_mass(t: float) -> float:
    return FEED / RATE + (MASS - FEED / RATE) * math.exp(-RATE * t)


def tank(made: type[SpecProblem] = SpecProblem) -> Case:
    scales = {"m": 1500.0, "F_out": 3.0}
    problem = made(
        ["m", "F_out"],
        [
            ("mass", lambda x, p: p["F_in"] - x["F_out"], "m"),
            ("outflow", lambda x, p: x["F_out"] - p["k"] * x["m"], None),
        ],
        {"F_in": FEED, "k": RATE},
        lower={"m": 0.0},
        scales=scales,
    )
    return Case(problem, {"m": MASS, "F_out": RATE * MASS}, scales, lambda x: [(FEED, -x[1])])


# TX-1, whole: the energy and an inflow that steps at 400 s ----------------------------------------

STEP = TimeInput("F_in", "piecewise_constant", (400.0,), (FEED, 3.0))
HEAT, WARM, WARMTH, COLD = 4000.0, 350.0, 40000.0, 300.0


def quiet_columns(count: int) -> tuple[dict[str, float], list[Any]]:
    """The scales, which are the values too, and the rows of `count` columns that stay at 1."""

    def fixed(name: str) -> Any:
        return lambda x, p: x[name] - 1.0

    names = [f"quiet_{k}" for k in range(count)]
    return dict.fromkeys(names, 1.0), [(f"row_{name}", fixed(name), None) for name in names]


def heated(quiet: int = 0, late: float = 0.0, lost: float = 0.0) -> Case:
    """With `quiet` columns beside it. Mutations: the inflow's step `late`, s; the part `lost` of
    the enthalpy that leaves."""
    still, fixed = quiet_columns(quiet)
    scales = {"m": 1500.0, "U": 3e8, "F_out": 3.0, "T": 100.0} | still
    leaves = (1.0 - lost) * HEAT

    problem = SpecProblem(
        list(scales),
        [
            ("mass", lambda x, p: p["F_in"] - x["F_out"], "m"),
            (
                "energy",
                lambda x, p: (
                    p["F_in"] * HEAT * (WARM - COLD)
                    - x["F_out"] * leaves * (x["T"] - COLD)
                    + WARMTH
                ),
                "U",
            ),
            ("outflow", lambda x, p: x["F_out"] - p["k"] * x["m"], None),
            ("content", lambda x, p: (x["U"] - x["m"] * HEAT * (x["T"] - COLD)) / 3e8, None),
            *fixed,
        ],
        {"F_in": FEED, "k": RATE},
        lower={"m": 0.0},
        scales=scales,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        inflow = problem.parameters["F_in"]
        leaving = -x[2] * leaves * (x[3] - COLD)
        return [(inflow, -x[2]), (inflow * HEAT * (WARM - COLD), leaving, WARMTH)]

    start = {"m": 400.0, "U": 3.2e7, "F_out": 0.8, "T": 320.0} | still
    step = dataclasses.replace(STEP, times=(400.0 + late,))
    return Case(problem, start, scales, fluxes, (step,))


# TX-3, index 1 with an algebraic loop ------------------------------------------------------------


def dimer(units: float = 2.0) -> Case:
    """`units`: of the monomer in the dimer."""
    scales = {"n": 2.1, "x": 0.3, "y": 0.9}
    problem = SpecProblem(
        ["n", "x", "y"],
        [
            ("monomer_units", lambda x, p: -p["k"] * x["x"], "n"),
            ("closure", lambda x, p: x["n"] - x["x"] - units * x["y"], None),
            ("equilibrium", lambda x, p: x["y"] - p["K"] * x["x"] ** 2, None),
        ],
        {"k": 0.1, "K": 10.0},
        lower={"n": 0.0},
        scales=scales,
    )
    return Case(problem, {"n": 2.1, "x": 0.3, "y": 0.9}, scales, lambda x: [(-0.1 * x[1],)])


# TX-6, Robertson ---------------------------------------------------------------------------------


class Leaning(SpecProblem):  # type: ignore[misc]
    """Its Jacobian is 3 % off in every entry of its own: the updates shrink by that and what the
    weights allow to stay is left in the rows."""

    def jacobian(self, x: Any) -> Any:
        return 1.03 * super().jacobian(x)


def robertson(problem: type[SpecProblem] = SpecProblem, k3: float = 1e4) -> Case:
    scales = {"A": 1.0, "B": 3.65e-5, "C": 1.0}
    rows = [
        ("a_hold", lambda x, p: p["k3"] * x["B"] * x["C"] - p["k1"] * x["A"], "A"),
        (
            "b_hold",
            lambda x, p: p["k1"] * x["A"] - p["k3"] * x["B"] * x["C"] - p["k2"] * x["B"] ** 2,
            "B",
        ),
        ("c_hold", lambda x, p: p["k2"] * x["B"] ** 2, "C"),
    ]
    made = problem(
        ["A", "B", "C"],
        rows,
        {"k1": 0.04, "k2": 3e7, "k3": k3},
        lower=dict.fromkeys("ABC", 0.0),
        scales=scales,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        r1, r2, r3 = 0.04 * x[0], 3e7 * x[1] ** 2, k3 * x[1] * x[2]
        return [(-r1, r3), (r1, -r2, -r3), (r2,)]

    return Case(made, {"A": 1.0, "B": 0.0, "C": 0.0}, scales, fluxes)


# a chain A, B, C with a fast second step ----------------------------------------------------------


def chain(k2: float, k1: TimeInput | None = None, problem: type[SpecProblem] = SpecProblem) -> Case:
    scales = {"A": 1.0, "B": 1.0 / k2, "C": 1.0}
    rows = [
        ("a_hold", lambda x, p: -p["k1"] * x["A"], "A"),
        ("b_hold", lambda x, p: p["k1"] * x["A"] - p["k2"] * x["B"], "B"),
        ("c_hold", lambda x, p: p["k2"] * x["B"], "C"),
    ]
    made = problem(
        ["A", "B", "C"],
        rows,
        {"k1": 1.0, "k2": k2},
        lower=dict.fromkeys("ABC", 0.0),
        scales=scales,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        first, second = made.parameters["k1"] * x[0], k2 * x[1]
        return [(-first,), (first, -second), (second,)]

    inputs = () if k1 is None else (k1,)
    return Case(made, {"A": 1.0, "B": 0.0, "C": 0.0}, scales, fluxes, inputs)


# a trace that a flow takes away -------------------------------------------------------------------


def washed(start: float) -> Case:
    """A trace N beside a constant amount: N leaves with the flow of the whole."""
    scales = {"N": 1e-6, "all": 1.0, "out": 1e-6}
    problem = SpecProblem(
        ["N", "all", "out"],
        [
            ("n_hold", lambda x, p: -x["out"], "N"),
            ("whole", lambda x, p: x["all"] - p["rest"] - x["N"], None),
            ("outlet", lambda x, p: x["out"] * x["all"] - p["flow"] * x["N"], None),
        ],
        {"rest": 1.0, "flow": 0.4},
        lower=dict.fromkeys(("N", "all", "out"), 0.0),
        scales=scales,
    )
    state = {"N": start, "all": 1.0 + start, "out": 0.4 * start / (1.0 + start)}
    return Case(problem, state, scales, lambda x: [(-x[2],)])


# the loop with its own steps ----------------------------------------------------------------------


@dataclasses.dataclass
class Chosen:
    """A run of `bdf.variable` with its own steps, judged by the registration: `case_id` in
    `tx_reference.json`, whose columns the case's are by name."""

    case: Case
    result: Any
    control: ErrorControl
    state: Any

    @property
    def orders(self) -> dict[int, int]:
        """The number of steps of each order."""
        return dict(sorted(Counter(row.order for row in self.result.rows if row.order).items()))

    @property
    def shortest(self) -> float:
        """The smallest h/s_0 of an accepted step."""
        pairs = itertools.pairwise(self.result.rows)
        return min((new.s - old.s) / old.s for old, new in pairs if new.s > old.s > 0.0)

    def at(self, t: float) -> Any:
        """The state at `t`, on the polynomial of the step that passes it; at a restart, the one
        before it."""
        rows = self.result.rows
        new = next(k for k, row in enumerate(rows) if row.t >= t)
        if rows[new].t == t:
            return rows[new].x
        used = rows[new - rows[new].order : new + 1][::-1]
        ages = [used[0].s - row.s for row in used]
        return combined(extrapolation(t - rows[new].t, ages), [row.x for row in used])

    def error(self, case_id: str) -> float:
        """E of the registration, section 2."""
        reference = REFERENCE["cases"][case_id]
        grid = reference.get("back_calculation", reference)["grid"]  # TX-7S has it apart
        last = float(reference.get("scope", {}).get("TX", {}).get("grid_to", math.inf))
        found = 0.0
        for t, values in grid.items():
            if float(t) > last:
                break
            x = dict(zip(self.case.problem.variable_ids, self.at(float(t)), strict=True))
            for name, scale in reference["scales"].items():
                found = max(found, abs(x[name] - float(values[name])) / float(scale))
        return found

    @property
    def events(self) -> list[tuple[str, float, dict[str, float]]]:
        """(id, time, discrete states after it) of every declared event."""
        held = {state.id: state.initial for state in self.case.states}
        found = []
        for group in self.result.groups:
            for name, writes in group.events:
                held = held | dict(writes)
                found.append((name, group.t, held))
        return found

    def closure(self) -> float:
        """TX-A7 at every accepted step, over the registration's gross with this module's own sum of
        the fluxes."""
        rows, places = self.result.rows, self.columns
        first, through, worst = rows[0], np.zeros(len(places)), 0.0
        for old, new in itertools.pairwise(rows):
            if not new.order:
                continue
            inputs = self.case.inputs
            self.case.problem.set_values(input_values(inputs, segments_at(inputs, old.t), new.t))
            through = through + (new.s - old.s) * np.array(self.case.passing(new.x))
            held, start = new.x[places], first.x[places]
            missed = np.abs(held - start - (new.q - first.q).sum(axis=0))
            worst = max(worst, float((missed / (np.abs(held) + np.abs(start) + through)).max()))
        return worst

    @property
    def columns(self) -> list[int]:
        problem = self.case.problem
        return [problem.variable_ids.index(pair.column) for pair in problem.pairs]


def finished(given: RunProblem, start: Any, corrector: Any, control: ErrorControl) -> Any:
    """The loop of `bdf.variable` from the opening `start` after its run to the horizon."""
    settings = StepSettings(1.0, corrector=corrector, integrator=BDF_VARIABLE)
    loop = _Loop(given, Beginning.at(given, start), settings, Along(control=control))
    try:
        loop.regroup.at_start()
        while loop.state.t < given.spec.horizon.t_end:
            loop.advance()
    except RunEndError as error:
        loop.result.end = error.coded
    return loop


def chosen(
    case: Case,
    t_end: float,
    rtol: float,
    *,
    corrector: Any = None,
    blocks: Any = None,
    kinds: Mapping[str, str] | None = None,
    **document: Any,
) -> Chosen:
    """The run to `t_end` with the options `document` beside `rtol`; `blocks` are of its norm,
    `kinds` of the columns."""
    given = case.posed(t_end)
    norm = dataclasses.replace(case.norm(kinds, rtol=rtol, **document), blocks=blocks)
    corrector = corrector or corrector_settings(norm)
    control = ErrorControl(control_settings(norm, **document))
    loop = finished(given, opened(case.problem, case.start), corrector, control)
    return Chosen(case, loop.result, control, loop.state)


# the loop with imposed steps ---------------------------------------------------------------------


@dataclasses.dataclass
class Imposed:
    """The newest history row after each step, the first one included, and the loop's result."""

    case: Case
    rows: list[HistoryRow]
    result: Any
    history: list[HistoryRow]

    @property
    def columns(self) -> list[int]:
        problem = self.case.problem
        return [problem.variable_ids.index(pair.column) for pair in problem.pairs]

    def closures(self) -> Any:
        """X - x(0) - q and x - X of every row, over the gross up to it, which the
        registration takes per flux (section 6)."""
        first = self.rows[0]
        through: Any = np.zeros(len(self.columns))
        carried, own = [], []
        for before, row in zip(self.rows, self.rows[1:], strict=False):
            through = through + (row.s - before.s) * np.array(self.case.passing(row.x))
            held = row.x[self.columns]
            start = first.x[self.columns]
            gross = np.abs(start) + np.abs(held) + through
            carried.append((row.own - start - (row.q - first.q).sum(axis=0)) / gross)
            own.append((held - row.own) / gross)
        return np.array(carried), np.array(own)


def imposed(
    case: Case,
    steps: Sequence[tuple[float, int]],
    corrector: Any,
    *,
    integrator: Integrator = BDF_VARIABLE,
    t0: float = 0.0,
    t_end: float | None = None,
    inputs: Sequence[TimeInput] = (),
    history: Sequence[HistoryRow] | None = None,
) -> Imposed:
    given = loop_problem(case.problem, 1.0, balances=case.balances, inputs=inputs)
    horizon = Horizon(t0, t0 + math.fsum(h for h, _ in steps) if t_end is None else t_end)
    given = dataclasses.replace(given, spec=dataclasses.replace(given.spec, horizon=horizon))
    settings = StepSettings(1.0, corrector=corrector, integrator=integrator)
    start = opened(case.problem, case.start)
    loop = _Loop(given, Beginning.at(given, start), settings, Along(control=ImposedControl(steps)))
    if history is not None:
        loop.state.history = list(history)
    rows = [loop.state.history[0]]
    try:
        while loop.state.t < horizon.t_end:
            loop.advance()
            rows.append(loop.state.history[0])
    except RunEndError as error:
        loop.result.end = error.coded
    return Imposed(case, rows, loop.result, loop.state.history)
