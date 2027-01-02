"""X28F-DC, claims 1 to 3: the hold rule on small problems whose answer is known in closed form.

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/check/hold_step.py

The core is the package's own `solve_newton`; the rule is the author's patch (`hold.py`), and where
the note's text is less than the patch, `literal`: the text of 4.2 as written, without a guard.
"""

import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hold import held  # noqa: E402

from openflowsheet.numerics import newton  # noqa: E402
from openflowsheet.numerics.newton import Evaluation, Problem, solve_newton  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import SolvePolicy, Trace  # noqa: E402

POLICY = SolvePolicy(policy_id="x28f-dc", residual_tolerances={}, scales={})
CORE = newton._bound_aware_step


def problem(f, j, n, lower, tol=1e-9):
    names = tuple(f"x{i}" for i in range(n))
    rows = tuple(f"r{i}" for i in range(n))
    return Problem(
        names, rows, lambda x: Evaluation("ok", tuple(float(v) for v in f(x))),
        lambda x: sp.csc_matrix(j(x)),
        Scaling(column=dict.fromkeys(names, 1.0), row=dict.fromkeys(rows, 1.0)),
        dict.fromkeys(rows, tol), {names[i]: b for i, b in lower.items()},
    )  # fmt: skip


@contextmanager
def literal():
    """4.2 steps 1 to 3 as written: B = {x_i == lo_i, d_i < 0}, then `_bound_aware_step(x, d')`."""

    def step(x, direction, lower, **more):
        d, alpha, landing, released = CORE(x, direction, lower, **more)
        out = (x == lower) & (d < 0.0)
        if alpha != 0.0 or not d[~out].any():
            return d, alpha, landing, released
        return CORE(x, np.where(out, 0.0, d), lower, **more)

    newton._bound_aware_step = step
    try:
        yield
    finally:
        newton._bound_aware_step = CORE


def solve(made, x, rule=None, **more):
    trace = Trace()
    if rule is None:
        found = solve_newton(made, np.array(x, float), POLICY, trace=trace, **more)
    else:
        with rule():
            found = solve_newton(made, np.array(x, float), POLICY, trace=trace, **more)
    alphas = [round(float(e.alpha), 4) for e in trace.events if e.kind == "step_accepted"]
    return found, alphas


def tie():
    """(c) and (d) read a held column as one whose exact step is 0; it is not. Two heaters behind
    two flows that are held: n_out - n_in = 0 with n_in = 0, n_out = 1 and 5 mol/s."""
    x = np.array([0.0, 0.0, 1.0, 5.0])
    j = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [-1, 0, 1, 0], [0, -1, 0, 1.0]])
    f = np.array([9.0, 1.0, 1.0, 5.0])
    d = np.linalg.solve(j, -f)
    lower, out = np.zeros(4), (x == 0) & (d < 0)
    more = {"opening": np.ones(4), "residual": tuple(f), "jacobian": sp.csc_matrix(j)}
    taken, alpha, landing, _ = CORE(x, np.where(out, 0.0, d), lower, **more)
    first = newton._trial_point(x, taken, alpha, lower, landing)
    print(f"tie: d {d}, held step {taken}, alpha {alpha:.3g}, landing {landing}")
    print(f"tie: first trial {first}, the point x + alpha d' is {x + alpha * taken}")


def ascent():
    """d' is no descent direction: F = (a + 1, 10 a + b + 1), a >= 0, at (0, 0): the slope of the
    merit along d' = (0, 9) is F.(F + J d') - F.F = +9 > 0. No state has a >= 0."""
    made = problem(
        lambda x: (x[0] + 1, 10 * x[0] + x[1] + 1), lambda x: [[1, 0], [10, 1.0]], 2, {0: 0.0}
    )
    for rule in (None, held):
        found, alphas = solve(made, (0.0, 0.0), rule)
        print(f"ascent, {'hold' if rule else 'today'}: {found.outcome} {alphas} x {found.x}")


def reached(slip):
    """The same, where a state exists: T goes to 1, a = T^2 - 0.3 leaves 0 once T has moved, and b
    reads a and T. From T = 0.5 the row of a points out; the coupling makes the held step an
    ascent for a large `slip`."""

    def f(x):
        t, a, b = x
        return t - 1, a - (1.3 * t - 0.9 + slip * (t - 1) * (t - 0.5)), b

    def j(x):
        t = x[0]
        return [[1, 0, 0], [-(1.3 + slip * (2 * t - 1.5)), 1, 0], [0, 0, 1.0]]

    made = problem(f, j, 3, {1: 0.0})
    for rule in (None, held):
        found, alphas = solve(made, (0.5, 0.0, 0.0), rule)
        print(
            f"state exists, slip {slip}, {'hold' if rule else 'today'}: {found.outcome} {alphas} "
            f"x {found.x}"
        )


def nothing():
    """No state (a + 1 = 0, a >= 0) and a second row that can still close: the merit falls from step
    to step, and the attempt ends at another x than today's."""
    made = problem(
        lambda x: (x[0] + 1, np.exp(x[1]) - 1), lambda x: [[1, 0], [0, np.exp(x[1])]], 2, {0: 0.0}
    )
    for rule in (None, held):
        found, alphas = solve(made, (0.0, 3.0), rule)
        print(
            f"no state, {'hold' if rule else 'today'}: {found.outcome} {found.iterations} "
            f"iterations x {found.x}"
        )


def below():
    """A start below its bound, and a flow so small that (lo - x)/d is 0: alpha_max stays 0."""
    made = problem(lambda x: (x[0] + 1, x[1] - 2), lambda x: np.eye(2), 2, {0: 0.0})
    for start in ((-0.5, 0.0), (5e-324, 0.0)):
        for name, rule in (("today", None), ("patch", held), ("text", literal)):
            found, alphas = solve(made, start, rule)
            print(f"start {start}, {name}: {found.outcome} accepted steps {alphas} x {found.x}")


def purge(tol, part, k0, rise):
    """A trace made at g(T) = exp(-k0 exp(0.02 T)) in a loop that lets `part` out: m = r + g,
    r = (1 - part) m, so m = g/part. T goes from 0 to `rise`."""

    def g(t):
        return np.exp(-k0 * np.exp(0.02 * t))

    def f(x):
        return x[0] - rise, x[1] - x[2] - g(x[0]), x[2] - (1 - part) * x[1]

    def j(x):
        return [[1, 0, 0], [g(x[0]) * k0 * 0.02 * np.exp(0.02 * x[0]), 1, -1], [0, part - 1, 1.0]]

    made = problem(f, j, 3, {1: 0.0, 2: 0.0}, tol)
    for rule in (None, held):
        found, alphas = solve(made, (0.0, g(0) / part, (1 - part) * g(0) / part), rule)
        print(
            f"purge {part}, tol {tol:g}, {'hold' if rule else 'today'}: {found.outcome} {alphas} "
            f"m {found.x[1]:.3g}, true {g(rise) / part:.3g}, largest row {found.residual_inf:.2g}"
        )


if __name__ == "__main__":
    np.set_printoptions(precision=4, suppress=False, linewidth=120)
    tie()
    ascent()
    for slip in (0.0, 3.0):
        reached(slip)
    nothing()
    below()
    purge(1e-9, 1e-3, 15.0, 16.4)
    purge(4e-7, 1e-2, 9.0, 24.8)
