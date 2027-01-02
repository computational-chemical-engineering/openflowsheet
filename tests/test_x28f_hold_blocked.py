"""K03 §5.3 (f) and (g) in the Newton core (X28F-WO3; `docs/design/X28F-bound.md` 4.2): blockers
held at their bound, and the state after a held step judged by the next Newton step.

Small problems whose answer is known in closed form; most are those of the design's independent
check (`docs/derivations/X28F-check.md`). g(T) = exp(-k0 exp(T/50)) is a flow that falls steeply
while T goes from 0 to `rise`. Each wrong version of the rule that the check names is run too, as a
patch on the core, and must fail the case that holds the rule.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import mpmath as mp
import numpy as np
import pytest
import scipy.sparse as sp

from openflowsheet.numerics import newton
from openflowsheet.numerics.newton import Evaluation, NewtonResult, Problem, solve_newton
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace

POLICY = SolvePolicy(policy_id="x28f-wo3", residual_tolerances={}, scales={})
#: `models.lifted_tolerance.KIND_TOLERANCE`'s, mol/s and K.
FLOW, TEMPERATURE = 3.1e-8, 1e-6

Rows = Callable[[Any], Sequence[float]]
Matrix = Callable[[Any], Any]


def problem(
    rows: Rows, jacobian: Matrix, flows: Sequence[int], n: int, tol: float = 1e-9
) -> Problem:
    """`rows` in x0..x(n-1), those of `flows` bounded by 0, the others temperatures; rule on."""
    names, labels = tuple(f"x{i}" for i in range(n)), tuple(f"r{i}" for i in range(n))
    return Problem(
        variable_ids=names,
        row_ids=labels,
        residual=lambda x: Evaluation("ok", tuple(float(v) for v in rows(x))),
        jacobian=lambda x: sp.csc_matrix(np.array(jacobian(x), dtype=np.float64)),
        scaling=Scaling(column=dict.fromkeys(names, 1.0), row=dict.fromkeys(labels, 1.0)),
        row_tolerance=dict.fromkeys(labels, tol),
        lower_bounds={names[i]: 0.0 for i in flows},
        hold_blocked={v: FLOW if i in flows else TEMPERATURE for i, v in enumerate(names)},
    )


def off(made: Problem) -> Problem:
    return Problem(**{**vars(made), "hold_blocked": None})


def solved(made: Problem, x0: Sequence[float], **more: Any) -> tuple[NewtonResult, Trace]:
    trace = Trace()
    return solve_newton(made, x0, more.pop("policy", POLICY), trace=trace, **more), trace


def alphas(trace: Trace) -> list[float]:
    return [round(float(e.alpha or 0.0), 4) for e in trace.events if e.kind == "step_accepted"]


def g(k0: float, t: float) -> float:
    return float(np.exp(-k0 * np.exp(t / 50)))


def dg(k0: float, t: float) -> float:
    return -g(k0, t) * k0 * float(np.exp(t / 50)) / 50


# -- a flow above 0 that falls steeply --


def heated(k0: float, rise: float) -> tuple[Problem, tuple[float, ...]]:
    """X27's smallest case: one reactant c = g(T), its product d = 1 - g(T), T = `rise`."""
    made = problem(
        lambda x: (x[0] - rise, x[1] - g(k0, x[0]), x[2] - 1.0 + g(k0, x[0])),
        lambda x: [[1, 0, 0], [-dg(k0, x[0]), 1, 0], [dg(k0, x[0]), 0, 1]],
        (1, 2),
        3,
        4e-7,
    )
    scaling = Scaling(
        column=dict(zip(made.variable_ids, (300.0, 3.0, 3.0), strict=True)),
        row=dict(zip(made.row_ids, (300.0, 39.0, 39.0), strict=True)),
    )
    made = Problem(**{**vars(made), "scaling": scaling})
    return made, (0.0, g(k0, 0.0), 1.0 - g(k0, 0.0))


STEEP = [(3, 30, [0.56, 1, 1]), (10, 10, [0.5, 1, 1]), (20, 10, [0.25, 1])]


@pytest.mark.parametrize(("k0", "rise", "steps"), STEEP)
def test_a_steep_reactant_converges_with_the_blocker_held(
    k0: int, rise: int, steps: list[float]
) -> None:
    made, x0 = heated(k0, rise)
    blocked, _ = solved(off(made), x0)
    assert (blocked.outcome, blocked.blocked_by) == ("BOUND_BLOCKED", ("x1",))
    found, trace = solved(made, x0)
    assert found.outcome == "CONVERGED"
    assert alphas(trace) == pytest.approx(steps, abs=0.01)
    assert found.x[1] == pytest.approx(g(k0, rise), rel=0, abs=FLOW)
    told = [e.message for e in trace.events if e.kind == "step_accepted"]
    assert told[:2] == ["", "held(x1)"]
    assert set(told[2:]) <= {""}


def test_every_random_step_converges() -> None:
    rng = np.random.default_rng(7)
    for _ in range(400):
        made, x0 = heated(float(rng.uniform(1, 25)), float(rng.uniform(-40, 60)))
        found, _ = solved(made, x0)
        assert found.converged
        assert abs(found.x[1] + found.x[2] - 1.0) <= FLOW


# -- a trace in a loop that lets a part p out: (g) --


def made_in_the_loop(p: float, k0: float, rise: float, tol: float) -> tuple[Problem, Any]:
    """T, m = r + g(T), r = (1 - p) m: the trace is made inside the loop."""
    made = problem(
        lambda x: (x[0] - rise, x[1] - x[2] - g(k0, x[0]), x[2] - (1 - p) * x[1]),
        lambda x: [[1, 0, 0], [-dg(k0, x[0]), 1, -1], [0, p - 1, 1]],
        (1, 2),
        3,
        tol,
    )
    start = g(k0, 0.0) / p
    return made, (0.0, start, (1 - p) * start)


def fed_loop(p: float, k0: float, rise: float, tol: float) -> tuple[Problem, Any]:
    """T, f = g(T), m = f + 1e-3 + (1 - p) m: the loop has a feed, so m itself is never held."""
    made = problem(
        lambda x: (x[0] - rise, x[1] - g(k0, x[0]), x[2] - x[1] - 1e-3 - (1 - p) * x[2]),
        lambda x: [[1, 0, 0], [-dg(k0, x[0]), 1, 0], [0, -1, p]],
        (1, 2),
        3,
        tol,
    )
    return made, (0.0, g(k0, 0.0), (g(k0, 0.0) + 1e-3) / p)


PURGES = [
    (1e-3, 15.0, 16.4, 1e-9, 9.0523e-7, [0.2033, 1.0, 1.0]),
    (1e-2, 9.0, 24.8, 4e-7, 3.8146e-5, [0.224, 0.0, 1.0, 1.0]),
]


@pytest.mark.parametrize(("p", "k0", "rise", "tol", "answer", "steps"), PURGES)
def test_a_trace_held_at_0_is_not_the_answer_of_a_nearly_closed_loop(
    p: float, k0: float, rise: float, tol: float, answer: float, steps: list[float]
) -> None:
    made, x0 = made_in_the_loop(p, k0, rise, tol)
    found, trace = solved(made, x0)
    assert found.outcome == "CONVERGED"
    assert found.x[1] == pytest.approx(g(k0, rise) / p, rel=0, abs=1e-12)
    assert found.x[1] == pytest.approx(answer, rel=1e-4)
    assert alphas(trace) == steps
    # the refused state's step is taken with the factorization that judged it: one a step, and one
    # for the state that closes
    spent = found.counters
    assert spent.factorizations == spent.jacobian_calls == found.iterations + 1


def _wrong_fed_loops(draws: int = 3000) -> int:
    """Converged states with the trace at 0 and the loop's flow off by more than a tolerance."""
    rng, wrong = np.random.default_rng(11), 0
    for _ in range(draws):
        tol = float(rng.choice([1e-9, 4e-7]))
        p, k0 = float(10 ** rng.uniform(-4, -0.3)), float(rng.uniform(1, 25))
        rise = float(rng.uniform(-40, 60))
        found, _ = solved(*fed_loop(p, k0, rise, tol))
        assert found.converged
        wrong += found.x[1] == 0.0 and abs(found.x[2] - (g(k0, rise) + 1e-3) / p) > FLOW
    return wrong


def test_no_fed_loop_keeps_a_wrong_flow_behind_a_held_one() -> None:
    assert _wrong_fed_loops() == 0


def _sink_answer(k0: float, rise: float, p: float, c: float, v: float) -> float:
    """m > 0 with p m + v m / (c + m) = g(rise), in 60 digits."""
    with mp.workdps(60):
        made = mp.exp(-mp.mpf(k0) * mp.exp(mp.mpf(rise) / 50))
        b = mp.mpf(p) * c + v - made
        return float(2 * made * c / (b + mp.sqrt(b * b + 4 * mp.mpf(p) * made * c)))


def _wrong_sinks(draws: int = 2000) -> dict[str, int]:
    """A unit takes v m / (c + m) out of the loop: the states off by more than a flow tolerance at
    which a solve ends with the trace at 0, or with the trace above 0 after a refused state."""
    rng, wrong = np.random.default_rng(5), {"at 0": 0, "above 0": 0}
    for _ in range(draws):
        k0, rise = float(rng.uniform(1, 25)), float(rng.uniform(-40, 60))
        p, c = float(10 ** rng.uniform(-4, -0.3)), float(10 ** rng.uniform(-6, 0))
        v = p * c * float(10 ** rng.uniform(-1, 2))
        tol = float(rng.choice([1e-9, 4e-7]))
        made = problem(
            lambda x, a=(k0, rise, p, c, v): (
                x[0] - a[1],
                a[2] * x[1] + a[4] * x[1] / (a[3] + x[1]) - g(a[0], x[0]),
            ),
            lambda x, a=(k0, rise, p, c, v): [
                [1, 0],
                [-dg(a[0], x[0]), a[2] + a[4] * a[3] / (a[3] + x[1]) ** 2],
            ],
            (1,),
            2,
            tol,
        )
        b = p * c + v - g(k0, 0.0)
        start = (-b + np.sqrt(b * b + 4 * p * g(k0, 0.0) * c)) / (2 * p)
        found, trace = solved(made, (0.0, float(start)))
        assert found.converged
        if found.x[1] == 0.0 or _refused(trace, tol):
            far = abs(found.x[1] - _sink_answer(k0, rise, p, c, v)) > FLOW
            wrong["at 0" if found.x[1] == 0.0 else "above 0"] += bool(far)
    return wrong


def _refused(trace: Trace, tol: float) -> bool:
    """Whether a step was taken from a state whose rows pass."""
    passing = {
        e.iteration
        for e in trace.events
        if e.kind == "jacobian" and (e.residual_inf_unscaled or 0.0) <= tol
    }
    return any(e.iteration in passing for e in trace.events if e.kind == "step_accepted")


def test_the_state_after_a_refused_one_is_judged_too() -> None:
    assert _wrong_sinks() == {"at 0": 0, "above 0": 0}


def far_temperature() -> tuple[Problem, Any]:
    """T, f = g(T), and a temperature u that f heats against a small loss, 1e-7 u = 1e-3 f. At f = 0
    the flow is off by 5e-10 mol/s, within its tolerance, every row passes, and u is off."""
    made = problem(
        lambda x: (x[0] - 17.9, x[1] - g(15.0, x[0]), 1e-7 * x[2] - 1e-3 * x[1]),
        lambda x: [[1, 0, 0], [-dg(15.0, x[0]), 1, 0], [0, -1e-3, 1e-7]],
        (1,),
        3,
    )
    return made, (0.0, g(15.0, 0.0), 1e4 * g(15.0, 0.0))


def test_a_temperature_alone_refuses_the_state() -> None:
    made, x0 = far_temperature()
    found, trace = solved(made, x0)
    assert found.converged
    assert _refused(trace, 1e-9)
    assert found.x[2] == pytest.approx(1e4 * g(15.0, 17.9), rel=0, abs=TEMPERATURE)


def closing_loop() -> tuple[Problem, Any]:
    """T and a loop's trace m, q(T) m = g(T): the part q that leaves falls from 1 to 1e-3 in the
    held step, so the gain of the loop is in the new Jacobian only."""
    fall = -3.0 * float(np.log(10.0)) / 17.9

    def q(t: float) -> float:
        return float(np.exp(fall * t))

    made = problem(
        lambda x: (x[0] - 17.9, q(x[0]) * x[1] - g(15.0, x[0])),
        lambda x: [[1, 0], [fall * q(x[0]) * x[1] - dg(15.0, x[0]), q(x[0])]],
        (1,),
        2,
    )
    return made, (0.0, 0.0)


def test_the_state_is_judged_with_its_own_jacobian() -> None:
    found, _ = solved(*closing_loop())
    assert found.converged
    assert found.x[1] == pytest.approx(1e3 * g(15.0, 17.9), rel=1e-9)


def a_wish_below_the_bound() -> tuple[Problem, Any]:
    """T and a flow f whose row asks for f = -1e-7 mol/s, within the row's tolerance: 0 is the
    nearest state inside the bounds, and it is right."""
    made = problem(
        lambda x: (x[0] - 1.0, 1e-3 * x[1] + 1e-10 + 1e-6 * (1.0 - x[0])),
        lambda x: [[1, 0], [-1e-6, 1e-3]],
        (1,),
        2,
    )
    return made, (0.0, 0.0)


def test_what_a_held_flow_asks_below_its_bound_is_not_judged() -> None:
    found, trace = solved(*a_wish_below_the_bound())
    assert (found.outcome, alphas(trace)) == ("CONVERGED", [1.0])
    assert found.x.tolist() == [1.0, 0.0]


def test_a_refused_state_at_the_budget_ends_the_attempt_there() -> None:
    made, x0 = made_in_the_loop(1e-3, 15.0, 16.4, 1e-9)
    policy = SolvePolicy(
        policy_id="two", residual_tolerances={}, scales={}, max_iterations_per_attempt=2
    )
    found, _ = solved(made, x0, policy=policy)
    assert (found.outcome, found.budget) == ("BUDGET_EXHAUSTED", "newton_iterations")


# -- where it must not converge --


def same_end(ours: NewtonResult, theirs: NewtonResult) -> None:
    assert (ours.outcome, ours.blocked_by) == (theirs.outcome, theirs.blocked_by)
    assert (ours.iterations, ours.merit, ours.accepted_any) == (
        theirs.iterations,
        theirs.merit,
        theirs.accepted_any,
    )
    assert ours.x.tobytes() == theirs.x.tobytes()
    assert ours.blocked_direction is not None and theirs.blocked_direction is not None
    assert ours.blocked_direction.tobytes() == theirs.blocked_direction.tobytes()


def ascent() -> tuple[Problem, Any]:
    """F = (a + 1, 10 a + b + 1), a, no state: with a held, b's step raises the merit."""
    made = problem(lambda x: (x[0] + 1, 10 * x[0] + x[1] + 1), lambda x: [[1, 0], [10, 1]], (0,), 2)
    return made, (0.0, 0.0)


def test_bnd_02_ends_as_without_the_rule() -> None:
    """R = x + 1: nothing is left to move when x is held."""
    made = problem(lambda x: (x[0] + 1,), lambda _: [[1]], (0,), 1)
    found, trace = solved(made, (0.0,))
    plain, today = solved(off(made), (0.0,))
    same_end(found, plain)
    assert [e.as_document() for e in trace.events] == [e.as_document() for e in today.events]


def test_a_held_step_that_raises_the_merit_is_refused() -> None:
    made, x0 = ascent()
    found, trace = solved(made, x0)
    plain, _ = solved(off(made), x0)
    same_end(found, plain)
    assert (found.outcome, found.merit, alphas(trace)) == ("BOUND_BLOCKED", 1.0, [])


def test_a_blocked_end_records_the_released_zeros() -> None:
    """`ascent` with a row z = 0 closed at the opening: `blocked_direction` has +0.0 there."""
    made = problem(
        lambda x: (x[0] + 1, 10 * x[0] + x[1] + 1, 3.0 * x[2]),
        lambda _: [[1, 0, 0], [10, 1, 0], [0, 0, 3.0]],
        (0, 2),
        3,
    )
    found, plain = solved(made, (0.0, 0.0, 0.0))[0], solved(off(made), (0.0, 0.0, 0.0))[0]
    same_end(found, plain)
    assert found.blocked_direction is not None
    assert found.blocked_direction.tolist() == [-1.0, 9.0, 0.0]


def test_a_start_below_its_bound_stays_blocked() -> None:
    made = problem(lambda x: (x[0] + 1, x[1] - 2), lambda _: np.eye(2), (0,), 2)
    found, trace = solved(made, (-0.5, 0.0))
    assert (found.outcome, alphas(trace)) == ("BOUND_BLOCKED", [])
    same_end(found, solved(off(made), (-0.5, 0.0))[0])


def test_the_record_of_a_held_step_is_of_the_step_taken() -> None:
    """x0 asks -9 and is held, x1 takes 2: the recorded norm is 2."""
    made = problem(lambda x: (x[0] + 9, x[1] - 2), lambda _: np.eye(2), (0,), 2)
    _, trace = solved(made, (0.0, 0.0))
    (first, *_) = (e for e in trace.events if e.kind == "step_accepted")
    assert (first.message, first.step_inf_scaled) == ("held(x0)", 2.0)


def test_flows_behind_held_ones_land_with_the_first_trial() -> None:
    """(c) and (d) in a held step: two outlets, 1 and 5 mol/s, whose inlets are held at 0."""
    x = np.array([0.0, 0.0, 1.0, 5.0])
    made = problem(
        lambda x: (x[0] + 9, x[1] + 1, x[2] - x[0], x[3] - x[1]),
        lambda _: [[1, 0, 0, 0], [0, 1, 0, 0], [-1, 0, 1, 0], [0, -1, 0, 1]],
        (0, 1, 2, 3),
        4,
    )
    trace = Trace()
    solve_newton(made, x, POLICY, trace=trace, opening=np.ones(4))
    (first, *_) = (e for e in trace.events if e.kind == "step_accepted")
    assert first.message == "held(x0, x1)"
    found, _ = solved(made, x, opening=np.ones(4))
    assert found.x.tolist() == [0.0, 0.0, 0.0, 0.0]


# -- the controls: a wrong version of the rule is seen --


def _judge(monkeypatch: pytest.MonkeyPatch, verdict: Callable[[Any, Any], bool]) -> None:
    monkeypatch.setattr(newton._NewtonRun, "_within_hold_tolerance", verdict)


def test_control_judging_only_the_flows_accepts_the_far_temperature() -> None:
    made, x0 = far_temperature()
    flows = Problem(**{**vars(made), "hold_blocked": {"x1": FLOW}})
    found, _ = solved(flows, x0)
    assert found.converged
    assert abs(found.x[2] - 1e4 * g(15.0, 17.9)) > 1e3 * TEMPERATURE


def test_control_the_jacobian_from_before_the_held_step_accepts_the_closing_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real, kept = newton._NewtonRun._jacobian, []

    def stale(self: Any, iteration: int, infinity: float, merit: float) -> Any:
        kept.append(real(self, iteration, infinity, merit))
        passes = np.all(np.abs(np.asarray(self.values)) <= self.tolerance)
        return kept[-2] if passes else kept[-1]

    monkeypatch.setattr(newton._NewtonRun, "_jacobian", stale)
    found, _ = solved(*closing_loop())
    assert (found.outcome, found.x[1]) == ("CONVERGED", 0.0)


def test_control_judging_the_held_flows_wish_refuses_a_right_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _judge(monkeypatch, lambda run, at: bool(np.all(np.abs(at.blocking) <= run.hold_tolerance)))
    assert solved(*a_wish_below_the_bound())[0].outcome == "BOUND_BLOCKED"


def test_control_a_refused_states_successor_not_judged(monkeypatch: pytest.MonkeyPatch) -> None:
    right = newton._NewtonRun._within_hold_tolerance

    def forgets(run: Any, at: Any) -> bool:
        within = right(run, at)
        run.refused = False
        return within

    _judge(monkeypatch, forgets)
    wrong = _wrong_sinks()
    assert wrong["at 0"] == 0 and wrong["above 0"] > 0


def test_control_without_the_judgement_the_trace_stays_0(monkeypatch: pytest.MonkeyPatch) -> None:
    _judge(monkeypatch, lambda *_: True)
    for p, k0, rise, tol, *_ in PURGES:
        found, _ = solved(*made_in_the_loop(p, k0, rise, tol))
        assert (found.outcome, found.x[1]) == ("CONVERGED", 0.0)


def test_control_judging_the_held_flows_only_keeps_wrong_loops(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def held_only(run: Any, at: Any) -> bool:
        on = run.x == run.lower
        return bool(np.all(np.abs(at.step.direction[on]) <= run.hold_tolerance[on]))

    _judge(monkeypatch, held_only)
    assert _wrong_fed_loops() > 0


def test_control_without_the_merit_test_ascent_takes_a_step(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        newton._NewtonRun, "_rejection", lambda _self, at, _alpha, _merit: (None, at.values)
    )
    found, _ = solved(*ascent())
    assert found.merit == pytest.approx(50.5)


def test_control_the_blockers_entry_not_set_to_0(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(newton, "_held", lambda *_: ())
    for k0, rise, _ in STEEP:
        assert solved(*heated(k0, rise))[0].outcome == "BOUND_BLOCKED"
