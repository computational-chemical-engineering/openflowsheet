"""TX-8 (`docs/derivations/TX-registration.md` 3.8): a tank that the loop integrates and a heated
jacket that integrates itself, as an exchange on the level of the problem."""

from __future__ import annotations

import dataclasses
import math
import struct
from collections.abc import Mapping
from typing import Any

from cases import (  # type: ignore[import-not-found]
    BDF_VARIABLE,
    REFERENCE,
    Case,
    control_settings,
    corrector_settings,
    opened,
)
from loop_support import SpecProblem  # type: ignore[import-not-found]

from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.exchange import Exchange, Flow, Given, joined
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.ledger import Balance, ConnectionTerm
from openflowsheet.dynamic.stepper import Along, RunProblem, StepSettings, run

TX8 = REFERENCE["cases"]["TX-8"]
DATA = {name: float(value) for name, value in TX8["data"].items()}
SCALES = {name: float(value) for name, value in TX8["scales"].items()}
DUTY = ConnectionTerm(1, ("q",), (1.0,))


class Jacket:
    """The jacket in closed form. `calls`: (t, h, received) of every advance. `lost`: the heat that
    it gave up by its own content, whatever it says. `sampled`: it says the flux at the start of
    the interval in place of the mean."""

    def __init__(self, sampled: bool = False) -> None:
        self.sampled, self.temperature, self.lost = sampled, DATA["T_j0"], 0.0
        self.started: list[tuple[float, Mapping[str, float]]] = []
        self.calls: list[tuple[float, float, Mapping[str, float]]] = []

    def start(self, t0: float, received: Mapping[str, float]) -> None:
        self.started.append((t0, dict(received)))

    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
        self.calls.append((t, h, dict(received)))
        held, power, loss = received["T"], received["power"], DATA["UA"]
        rest = held + power / loss
        before = self.temperature
        self.temperature = rest + (before - rest) * math.exp(-loss * h / DATA["C_j"])
        lost = power * h - DATA["C_j"] * (self.temperature - before)
        self.lost += lost
        mean = loss * (before - held) if self.sampled else lost / h
        return Given({"duty": mean}, {"T_j": self.temperature})

    def export_state(self) -> bytes:
        return struct.pack(">dd", self.temperature, self.lost)

    def restore(self, state: bytes) -> None:
        self.temperature, self.lost = struct.unpack(">dd", state)

    def close(self) -> None: ...


def tank(power: TimeInput | None = None, taken: float = 1.0) -> Case:
    """The tank; `power`, that of the jacket's heater, is an algebraic column that the jacket
    gets, as a controller's output would be; `more`, a parameter, is added to it. Mutation: the
    part `taken` of the duty."""
    scales = {"U": SCALES["U"], "T": SCALES["T"], "q": 5e4, "power": 5e4}

    def out(x: Any) -> Any:
        return DATA["Fc"] * (DATA["T_in"] - x["T"])

    problem = SpecProblem(
        list(scales),
        [
            ("energy", lambda x, p: out(x) + x["q"], "U"),
            ("content", lambda x, p: (x["U"] - DATA["mc"] * (x["T"] - DATA["T_ref"])) / 1e6, None),
            ("duty", lambda x, p: x["q"] - taken * p["duty"], None),
            ("heater", lambda x, p: x["power"] - p["set"] - p["more"], None),
        ],
        {"duty": 0.0, "set": DATA["q_h"], "more": 0.0},
        kinds={"U": "internal_energy"},
        scales=scales,
    )
    start = {"U": 0.0, "T": DATA["T_0"], "q": 0.0, "power": DATA["q_h"]}
    names = dict(zip(problem.variable_ids, range(4), strict=True))

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        return [(DATA["Fc"] * (DATA["T_in"] - x[names["T"]]), x[names["q"]])]

    return Case(problem, start, scales, fluxes, () if power is None else (power,))


def exchange(step: float, child: Any) -> Exchange:
    received = {"T": "T", "power": "power"}
    return Exchange("jacket", step, child, received, {"duty": Flow("duty", DUTY)})


def posed(case: Case, child: Any, step: float, t_end: float = DATA["t_end"]) -> RunProblem:
    """The run problem, whose balance has the duty as a term of its own."""
    given = case.posed(t_end)
    (balance,) = given.balances
    balances = (Balance(balance.column, balance.row, balance.kind, (DUTY,)),)
    return joined(dataclasses.replace(given, balances=balances), exchange(step, child))


@dataclasses.dataclass
class Exchanging:
    """A finished run with its child."""

    case: Case
    child: Jacket
    result: Any
    control: ErrorControl

    @property
    def grid(self) -> dict[float, dict[str, float]]:
        """U, T and T_j at every exchange and at the end, the values before the instant's groups."""
        names = self.case.problem.variable_ids
        found: dict[float, dict[str, float]] = {}
        for row in self.result.rows:
            found.setdefault(row.t, dict(zip(names, map(float, row.x), strict=True)))
        ends = {0.0: DATA["T_j0"]} | {made.until: made.end["T_j"] for made in self.result.exchanges}
        return {t: found[t] | {"T_j": ends[t]} for t in ends if t in found}

    def error(self, table: str = "grid") -> float:
        """The largest distance from the registered `table`, in the registered scales."""
        grid = self.grid
        return max(
            abs(grid[float(t)][name] - float(value)) / SCALES[name]
            for t, values in TX8[table].items()
            for name, value in values.items()
        )

    @property
    def interface(self) -> dict[str, Any]:
        (found,) = self.result.ledger_document()["interfaces"]
        return dict(found)


def cosimulated(
    step: float,
    rtol: float,
    *,
    child: Any = None,
    case: Case | None = None,
    t_end: float = DATA["t_end"],
    log: Any = None,
    **document: Any,
) -> Exchanging:
    """The run at `rtol` with the options `document` beside it."""
    child, case = child or Jacket(), case or tank()
    norm = case.norm(rtol=rtol, **document)
    settings = StepSettings(1.0, corrector=corrector_settings(norm), integrator=BDF_VARIABLE)
    control = ErrorControl(control_settings(norm, **document))
    control.log = log
    given = posed(case, child, step, t_end)
    result = run(given, opened(case.problem, case.start), settings, Along(control=control))
    return Exchanging(case, child, result, control)
