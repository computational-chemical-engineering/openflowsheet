"""The registered cases with events (`docs/derivations/TX-registration.md` sections 3.2 to 3.9) as
`SpecProblem`s, written from the registration's rows; the data are those of `tx_reference.json`.

A regime is a parameter that is 0 or 1 and that the events write. An event belongs to one regime:
its function is 1 on the admissible side in the other one. The arguments of the makers are the
mutations of the registration's section 7."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal

import numpy as np
from cases import (  # type: ignore[import-not-found]
    REFERENCE,
    Case,
    quiet_columns,
    robertson,
)
from loop_support import SpecProblem, output  # type: ignore[import-not-found]

from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.reader import Volume
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.units_v2.types import DiscreteState, EventAction

type Rule = Literal["back_calculation", "frozen", "running"]


def data(case_id: str) -> Any:
    """The registered data by name."""
    given = REFERENCE["cases"][case_id]["data"]
    return dataclasses.make_dataclass("Data", list(given))(
        **{k: float(v) for k, v in given.items()}
    )


def scales(case_id: str) -> dict[str, float]:
    return {name: float(s) for name, s in REFERENCE["cases"][case_id]["scales"].items()}


def start(case_id: str) -> dict[str, float]:
    given = (
        REFERENCE["cases"][case_id].get("grid")
        or (REFERENCE["cases"][case_id]["back_calculation"]["grid"])
    )
    return {name: float(v) for name, v in given["0"].items()}


@dataclasses.dataclass(frozen=True)
class Crossing:
    """`g(x, p)` through zero in `direction`, while the regime `of` has the value `when`, which the
    event turns round. Without a regime it is recorded only."""

    id: str
    g: Callable[[Any, Any], Any]
    direction: Literal["rising", "falling"]
    of: str | None = None
    when: int = 0

    def function(self, x: Any, p: Any) -> Any:
        if self.of is None:
            return self.g(x, p)
        on = p[self.of] if self.when else 1.0 - p[self.of]
        aside = -1.0 if self.direction == "rising" else 1.0
        return on * self.g(x, p) + (1.0 - on) * aside

    @property
    def event(self) -> Event:
        actions = ()
        if self.of is not None:
            actions = (EventAction("assign", self.of, 1.0 - self.when),)
        return Event(self.id, self.id, self.direction, 0, actions)


def with_events(
    case: Case,
    crossings: Sequence[Crossing],
    regimes: Mapping[str, float] = {},
    kind: str = "dimensionless",
) -> Case:
    return dataclasses.replace(
        case,
        events=tuple(crossing.event for crossing in crossings),
        outputs=tuple(output(c.id, c.function, kind) for c in crossings),
        states=tuple(DiscreteState(name, "test", None, v) for name, v in regimes.items()),
    )


# TX-2, two tanks under a PI level loop ------------------------------------------------------------


def two_tanks(ramp_as_step: bool = False, integral: float = 1.0) -> Case:
    d, sizes = data("TX-2"), scales("TX-2")

    def asked(x: Any) -> Any:
        return d.bias + d.K_c * (d.sp - x["pv"] + x["r"] / d.tau_i)

    problem = SpecProblem(
        list(sizes),
        [
            ("first", lambda x, p: p["F_in"] - x["F12"], "m1"),
            ("second", lambda x, p: x["F12"] - d.F_max * x["u"], "m2"),
            ("integral", lambda x, p: integral * (d.sp - x["pv"]), "r"),
            ("flow", lambda x, p: x["F12"] - d.k12 * (x["m1"] - x["m2"]), None),
            ("level", lambda x, p: x["pv"] - x["m2"] / d.M, None),
            ("output", lambda x, p: x["u"] - asked(x), None),
        ],
        {"F_in": d.F_0},
        lower={"m1": 0.0, "m2": 0.0},
        scales=sizes,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        inflow, between = problem.parameters["F_in"], x[3]
        return [(inflow, -between), (between, -d.F_max * x[5]), (d.sp - x[4],)]

    given = TimeInput("F_in", "piecewise_linear", (d.t_a, d.t_b), (d.F_0, d.F_1))
    if ramp_as_step:
        given = TimeInput("F_in", "piecewise_constant", (d.t_a,), (d.F_0, d.F_1))
    return Case(problem, start("TX-2"), sizes, fluxes, (given,))


# TX-4 and TX-9B, the flash drum -------------------------------------------------------------------


#: What the pressure scale is of the volume of a flooded drum: kappa s_P.
_FLOODED = 1e-9 * 1e5


class _DrumProblem(SpecProblem):  # type: ignore[misc]
    """The volume's row counts in the pressure scale of a flooded drum, 1e-4 of the volume, so that
    a solve is as tight there; its nominal is the whole volume, as the registration scales it. The
    rows do not evaluate at the state of ones, where `SpecProblem` reads its pattern."""

    def __init__(self, *given: Any, **named: Any) -> None:
        super().__init__(*given, **named)
        row = {**self.scaling.row, "volume": 1.0 / _FLOODED}
        self.scaling = Scaling(column=self.scaling.column, row=row)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        given = start("TX-9B")
        found = self.jacobian(
            np.array([given.get(name, 1.0) for name in self.variable_ids])
        ).tocoo()
        entries = zip(found.row, found.col, strict=True)
        return tuple((self.row_ids[r], self.variable_ids[c]) for r, c in entries)


class Drum:
    """The model of section 3.4 at a state `x` by name; exp is that of the argument."""

    def __init__(self, x: Any) -> None:
        d = self.d = data("TX-4")
        t, over = x["T"], x["P"] - d.P_r
        lifted = self.lifted(over)
        self.n = x["N_A"] + x["N_B"]
        self.z = [x["N_A"] / self.n, x["N_B"] / self.n]
        self.k = [
            d.P_r / x["P"] * np.exp(latent / d.R * (1.0 / boils - 1.0 / t) + lifted / (d.R * t))
            for latent, boils in ((d.L_A, d.T_b_A), (d.L_B, d.T_b_B))
        ]
        psi = x["psi"]
        self.x = [z / (1.0 + psi * (k - 1.0)) for z, k in zip(self.z, self.k, strict=True)]
        self.y = [k * x_i for k, x_i in zip(self.k, self.x, strict=True)]
        self.v_liquid, self.v_vapour = d.v_0 * (1.0 - d.kappa * over), d.R * t / x["P"]
        self.h_liquid = d.c_p * (t - d.T_r) + lifted
        self.h_vapour = d.c_p * (t - d.T_r) + self.y[0] * d.L_A + self.y[1] * d.L_B
        self.void = self.n * psi * self.v_vapour / d.V
        self.volume = self.n * ((1.0 - psi) * self.v_liquid + psi * self.v_vapour)
        self.enthalpy = self.n * ((1.0 - psi) * self.h_liquid + psi * self.h_vapour)
        self.vapour_flow = d.C_V * self.void * (x["P"] - d.P_b)
        self.full_flow = d.C_L * (x["P"] - d.P_b)

    def lifted(self, over: Any) -> Any:
        """G(P), the integral of v_L."""
        return self.d.v_0 * (over - 0.5 * self.d.kappa * over * over)

    def split(self, psi: Any) -> Any:
        """The sum of z_i (K_i - 1) / (1 + psi (K_i - 1))."""
        parts = zip(self.z, self.k, strict=True)
        return sum(z * (k - 1.0) / (1.0 + psi * (k - 1.0)) for z, k in parts)

    def flows(self, opening: Any, duty: Any) -> list[tuple[Any, ...]]:
        """The terms of the rows of N_A, N_B and U, the valve at `opening`."""
        d, liquid, vapour = self.d, opening * self.full_flow, self.vapour_flow
        h_feed = d.c_p * (d.T_F - d.T_r) + self.lifted(d.P_F - d.P_r)
        return [
            (d.F * d.z_A, -liquid * self.x[0], -vapour * self.y[0]),
            (d.F * d.z_B, -liquid * self.x[1], -vapour * self.y[1]),
            (d.F * h_feed, -liquid * self.h_liquid, -vapour * self.h_vapour, duty),
        ]


def _held(row: int, opening: Callable[[Any], Any]) -> Callable[[Any, Any], Any]:
    return lambda x, p: sum(Drum(x).flows(opening(x), p["Q"])[row])


def _drum_rows(opening: Callable[[Any], Any], work: float) -> list[Any]:
    """The three balances and the rows of P, T and psi."""
    d = data("TX-4")

    def split(x: Any, p: Any) -> Any:
        return p["vapour"] * Drum(x).split(x["psi"]) + (1.0 - p["vapour"]) * x["psi"] / 0.003

    return [
        ("a_hold", _held(0, opening), "N_A"),
        ("b_hold", _held(1, opening), "N_B"),
        ("energy", _held(2, opening), "U"),
        ("volume", lambda x, p: (Drum(x).volume / d.V - 1.0) / _FLOODED, None),
        ("content", lambda x, p: (Drum(x).enthalpy - work * x["P"] * d.V - x["U"]) / 5e7, None),
        ("split", split, None),
    ]


PHASES = (
    Crossing("vapour_appears", lambda x, p: Drum(x).split(0.0), "rising", "vapour", 0),
    Crossing("vapour_vanishes", lambda x, p: x["psi"], "falling", "vapour", 1),
)
_AMOUNTS = {"N_A": 0.0, "N_B": 0.0}


def _duty(late: float) -> TimeInput:
    d = data("TX-4")
    return TimeInput("Q", "piecewise_constant", (d.t_c + late,), (d.Q_1, d.Q_2))


def drum(work: float = 1.0, late: float = 0.0) -> Case:
    """`work` 0: U closed as an enthalpy. `late`: of the duty's step, s."""
    sizes, d = scales("TX-4"), data("TX-4")
    problem = _DrumProblem(
        list(sizes),
        _drum_rows(lambda x: 1.0, work),
        {"Q": d.Q_1, "vapour": 0.0},
        lower=_AMOUNTS,
        scales=sizes,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        at = Drum(dict(zip(problem.variable_ids, x, strict=True)))
        return at.flows(1.0, problem.parameters["Q"])

    case = Case(problem, start("TX-4"), sizes, fluxes, (_duty(late),))
    return with_events(case, PHASES, {"vapour": 0.0})


@dataclasses.dataclass(frozen=True)
class Loop:
    """The PI law of a level loop with one limit (section 3.7)."""

    sp: float
    gain: float
    tau_i: float
    bias: float
    limit: float
    rule: Rule

    def asked(self, x: Any, pv: Any) -> Any:
        """v."""
        return self.bias + self.gain * (self.sp - pv + x["r"] / self.tau_i)

    def terms(self, x: Any, pv: Any, saturated: Any) -> tuple[Any, Any]:
        """Those of dr/dt."""
        off = self.sp - pv
        if self.rule == "frozen":
            return (1.0 - saturated) * off, 0.0
        if self.rule == "running":
            return off, 0.0
        return off, saturated * (self.limit - self.asked(x, pv)) / self.gain

    def output(self, x: Any, pv: Any, saturated: Any) -> Any:
        """The row of u."""
        held = saturated * self.limit
        return x["u"] - (1.0 - saturated) * self.asked(x, pv) - held

    def crossings(self, pv: Callable[[Any], Any]) -> tuple[Crossing, Crossing]:
        def over(x: Any, p: Any) -> Any:
            return self.asked(x, pv(x)) - self.limit

        return (
            Crossing("out_max_reached", over, "rising", "valve", 0),
            Crossing("out_max_left", over, "falling", "valve", 1),
        )


def drum_with_loop(rule: Rule = "back_calculation", quiet: int = 0) -> Case:
    """With `quiet` columns that stay at 1 beside it."""
    still, fixed = quiet_columns(quiet)
    sizes, d = scales("TX-9B") | still, data("TX-9B")
    loop = Loop(d.pi_sp, d.pi_K_c, d.pi_tau_i, d.pi_bias, d.pi_out_max, rule)

    def full(x: Any) -> Any:
        return 1.0 - Drum(x).void

    rows = _drum_rows(lambda x: x["u"], 1.0)
    rows.insert(3, ("integral", lambda x, p: sum(loop.terms(x, full(x), p["valve"])), "r"))
    rows.append(("output", lambda x, p: loop.output(x, full(x), p["valve"]), None))
    problem = _DrumProblem(
        [*REFERENCE["cases"]["TX-9B"]["columns"], *still],
        [*rows, *fixed],
        {"Q": d.Q_1, "vapour": 0.0, "valve": 1.0},
        lower=_AMOUNTS,
        scales=sizes,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        named = dict(zip(problem.variable_ids, x, strict=True))
        at, held = Drum(named), problem.parameters
        flows = at.flows(named["u"], held["Q"])
        return [*flows, loop.terms(named, 1.0 - at.void, held["valve"])]

    case = Case(problem, start("TX-9B") | still, sizes, fluxes, (_duty(0.0),))
    return with_events(case, (*PHASES, *loop.crossings(full)), {"vapour": 0.0, "valve": 1.0})


# TX-5, a vessel that is emptied -------------------------------------------------------------------


def vessel() -> Case:
    d, sizes = data("TX-5"), scales("TX-5")
    gas = d.R / d.M
    problem = SpecProblem(
        list(sizes),
        [
            ("mass", lambda x, p: -(d.F_p + d.k * x["m"]), "m"),
            (
                "energy",
                lambda x, p: (d.F_p + d.k * x["m"]) * gas * (d.T_0 - d.cp_R * x["T"]),
                "U",
            ),
            ("content", lambda x, p: (x["U"] - x["m"] * d.cv_R * gas * x["T"]) / 222708.8, None),
        ],
        {"unused": 0.0},
        lower={"m": 0.0},
        scales=sizes,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        out = d.F_p + d.k * x[0]
        return [(-out,), (-out * d.cp_R * gas * x[2], out * gas * d.T_0)]

    volume = Volume("contents", "vessel", ("m",), (1.0,))
    return dataclasses.replace(Case(problem, start("TX-5"), sizes, fluxes), volumes=(volume,))


# TX-6 with its record-only event ------------------------------------------------------------------


def robertson_recorded(k3: float = 1e4) -> Case:
    rises = Crossing("C_rises", lambda x, p: x["C"] - 0.01, "rising")
    return with_events(robertson(k3=k3), (rises,), kind="amount")


# TX-7B and TX-7S, a level loop that saturates -----------------------------------------------------


def level_loop(case_id: str = "TX-7B", rule: Rule = "back_calculation") -> Case:
    d, sizes = data(case_id), scales(case_id)
    loop = Loop(d.sp, d.K_c, d.tau_i, d.bias, d.out_max, rule)
    problem = SpecProblem(
        list(sizes),
        [
            ("mass", lambda x, p: p["F_in"] - d.F_max * x["u"], "m"),
            ("integral", lambda x, p: sum(loop.terms(x, x["pv"], p["valve"])), "r"),
            ("level", lambda x, p: x["pv"] - x["m"] / d.M, None),
            ("output", lambda x, p: loop.output(x, x["pv"], p["valve"]), None),
        ],
        {"F_in": d.F_0, "valve": 0.0},
        lower={"m": 0.0},
        scales=sizes,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        named, held = dict(zip(problem.variable_ids, x, strict=True)), problem.parameters
        terms = loop.terms(named, named["pv"], held["valve"])
        return [(held["F_in"], -d.F_max * named["u"]), terms]

    pulse = TimeInput("F_in", "piecewise_constant", (d.t_a, d.t_b), (d.F_0, d.F_1, d.F_0))
    case = Case(problem, start(case_id), sizes, fluxes, (pulse,))
    return with_events(case, loop.crossings(lambda x: x["pv"]), {"valve": 0.0})
