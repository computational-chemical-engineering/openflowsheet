"""X28F-DC2, points 1 and 2: wrong accepted states under rule (g), on loops of another form.

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/check/last_loops.py [draws] [seed]

`nested`: a trace made in an inner loop inside an outer loop, both nearly closed. `heat`: the
trace of a loop warms or cools the unit that makes it, and part of it reacts away. `pair`: two
traces made at two temperatures, the second loop fed by the first. `sink`: a unit takes up v m /
(c + m) of the trace (Langmuir), c from 1e-6 to 1 mol/s. g(T) = exp(-k0 exp(0.02 T)), T from 0.

Rules: `today` (no hold), `off` (Revision 1), `all` (the author's `last.py`), and my own (g) in
three readings: `mine` (the note's text), `after` (the state after a refusal is judged too),
`since` (every state after the first held step of the solve is judged).

A state is wrong when a flow is off by more than 3.1e-8 mol/s or a temperature by more than 1e-6 K
from the root of the same rows (Newton in 60 digits from the accepted state; without a root in the
bounds near it: `no root`). Wrong states are counted by the step that reached them: `held`, `cut`
(not held, alpha < 1), `full`, and with `+` when (g) had refused a state before in the same solve.
"""

import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import mpmath as mp
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import hold  # noqa: E402
import hold_step as small  # noqa: E402
import last  # noqa: E402

from openflowsheet.numerics import newton  # noqa: E402

mp.mp.dps = 60
STEPS: list[bool] = []
RULES = ("today", "off", "all", "mine", "after", "since")


def tolerance(name):
    return 1e-6 if name in TEMPERATURES else 3.1e-8


TEMPERATURES: set[str] = set()


def made(k0, t):
    return mp.exp(-k0 * mp.exp(t / 50)) if isinstance(t, mp.mpf) else np.exp(-k0 * np.exp(t / 50))


def slope(k0, t):
    return -made(k0, t) * k0 * (mp.exp(t / 50) if isinstance(t, mp.mpf) else np.exp(t / 50)) / 50


def nested(rng):
    """T, f, inner flow m, outer flow n."""
    k, rise, p, q = rng.uniform(1, 25), rng.uniform(-40, 60), *10 ** rng.uniform(-2.5, -0.3, 2)
    feed = float(rng.choice([0.0, 1e-3]))

    def rows(x):
        t, f, m, n = x
        return t - rise, f - made(k, t), p * m - f - feed - (1 - q) * n, n - p * m

    def jac(x):
        return [[1, 0, 0, 0], [-slope(k, x[0]), 1, 0, 0], [0, -1, p, q - 1], [0, 0, -p, 1]]

    f = made(k, 0.0)
    m = (f + feed) / (p * q)
    return rows, jac, (0.0, f, m, p * m), 1


def heat(rng):
    """T, loop flow m; T rises with m, a part r of m reacts."""
    k, rise, p = rng.uniform(1, 25), rng.uniform(-40, 60), 10 ** rng.uniform(-4, -0.3)
    r = p * rng.uniform(0, 1)
    h = rng.uniform(-20, 20) * (p + r) / made(k, 0.0)

    def rows(x):
        return x[0] - rise - h * x[1], (p + r) * x[1] - made(k, x[0])

    def jac(x):
        return [[1, -h], [-slope(k, x[0]), p + r]]

    return rows, jac, (0.0, made(k, 0.0) / (p + r)), 1


def pair(rng):
    """T1, T2, f1, f2, m1, m2."""
    (k, k2), (a, b) = rng.uniform(1, 25, 2), rng.uniform(-40, 60, 2)
    p, q = 10 ** rng.uniform(-4, -0.3, 2)
    e = float(rng.choice([0.0, 1e-3]))

    def rows(x):
        t, u, f, g, m, n = x
        return (t - a, u - b, f - made(k, t), g - made(k2, u), p * m - f, q * n - g - e * m)

    def jac(x):
        return [
            [1, 0, 0, 0, 0, 0],
            [0, 1, 0, 0, 0, 0],
            [-slope(k, x[0]), 0, 1, 0, 0, 0],
            [0, -slope(k2, x[1]), 0, 1, 0, 0],
            [0, 0, -1, 0, p, 0],
            [0, 0, 0, -1, -e, q],
        ]

    f, g = made(k, 0.0), made(k2, 0.0)
    return rows, jac, (0.0, 0.0, f, g, f / p, (g + e * f / p) / q), 2


def sink(rng):
    """T, loop flow m; a unit takes up v m / (c + m) of it, c a flow of 1e-6 to 1 mol/s."""
    k, rise, p = rng.uniform(1, 25), rng.uniform(-40, 60), 10 ** rng.uniform(-4, -0.3)
    c = 10 ** rng.uniform(-6, 0)
    v = p * c * 10 ** rng.uniform(-1, 2)

    def rows(x):
        return x[0] - rise, p * x[1] + v * x[1] / (c + x[1]) - made(k, x[0])

    def jac(x):
        return [[1, 0], [-slope(k, x[0]), p + v * c / (c + x[1]) ** 2]]

    g = made(k, 0.0)
    b = p * c + v - g
    return rows, jac, (0.0, (-b + np.sqrt(b * b + 4 * p * g * c)) / (2 * p)), 1


@contextmanager
def mine(reading):
    """(g) from the note's text, on `hold.py`: no code of `last.py`."""
    with hold.held("hold"):
        inner, closing = newton._bound_aware_step, newton._NewtonRun._closing_at_convergence
        now = {"held": False, "ever": False, "refused": False}
        last.SEEN.update(asked=0, again=0)

        def step(*args, **more):
            before = hold.SEEN["held"]
            got = inner(*args, **more)
            now["held"] = hold.SEEN["held"] > before
            now["ever"] |= now["held"]
            return got

        def close(self, iteration, array):
            asked = {
                "mine": now["held"],
                "after": now["held"] or now["refused"],
                "since": now["ever"],
            }[reading]
            now["refused"] = False
            if iteration == 0 or not asked or (np.abs(array) > self.tolerance).any():
                return closing(self, iteration, array)
            j = self.problem.jacobian(self.x)
            d = np.linalg.solve(j.toarray(), -np.asarray(array))
            d = newton._release_step(
                self.x, d, self.lower, opening=self.opened, residual=self.values, jacobian=j
            )[0]
            out = (self.x == self.lower) & (d < 0)
            tau = np.array([tolerance(name) for name in self.problem.variable_ids])
            WISH.append(float(np.max(np.where(out, -d, 0.0) / tau)))
            if (np.abs(np.where(out, 0.0, d)) <= tau).all():
                return closing(self, iteration, array)
            last.SEEN["again"] += 1
            now["refused"] = True
            if iteration == self.policy.max_iterations_per_attempt:
                return self.finish(
                    "BUDGET_EXHAUSTED",
                    self.values,
                    budget="newton_iterations",
                    iterations=iteration,
                    accepted_any=True,
                )
            return None

        newton._bound_aware_step, newton._NewtonRun._closing_at_convergence = step, close
        try:
            yield
        finally:
            newton._NewtonRun._closing_at_convergence = closing


#: At each judged state: the largest entry of d that (g) does not look at, in tolerances.
WISH: list[float] = []


@contextmanager
def noted(which):
    """The rule, and for every step whether it was held."""
    with last.full_last(tolerance, which) if which in ("off", "all") else mine(which):
        inner = newton._bound_aware_step

        def step(*args, **more):
            before = hold.SEEN["held"]
            got = inner(*args, **more)
            STEPS.append(hold.SEEN["held"] > before)
            return got

        newton._bound_aware_step = step
        yield


def root(rows, jac, x):
    """The root of the same rows nearest to x in Newton's sense, in 60 digits, or None."""
    z = mp.matrix([mp.mpf(float(v)) for v in x])
    for _ in range(60):
        f = mp.matrix([mp.mpf(v) for v in rows(list(z))])
        d = mp.lu_solve(mp.matrix([[mp.mpf(v) for v in row] for row in jac(list(z))]), -f)
        z += d
        if mp.norm(d, mp.inf) < mp.mpf(10) ** -45:
            return np.array([float(v) for v in z])
    return None


def main():
    draws = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    for form, hot in ((nested, {"x0"}), (heat, {"x0"}), (pair, {"x0", "x1"}), (sink, {"x0"})):
        TEMPERATURES.clear()
        TEMPERATURES.update(hot)
        for which in RULES:
            rng, ended, wrong, again, worst = (
                np.random.default_rng(seed),
                Counter(),
                Counter(),
                0,
                {},
            )
            for draw in range(draws):
                rows, jac, x0, flows = form(rng)
                tol = float(rng.choice([1e-9, 4e-7]))
                n = len(x0)
                problem = small.problem(rows, jac, n, dict.fromkeys(range(flows, n), 0.0), tol)
                STEPS.clear()
                last.SEEN.update(again=0)
                if which == "today":
                    found, alphas = small.solve(problem, x0)
                    STEPS.extend([False] * len(alphas))
                else:
                    found, alphas = small.solve(problem, x0, lambda w=which: noted(w))
                ended[found.outcome] += 1
                again += last.SEEN["again"]
                if not found.converged or not alphas:
                    continue
                true = root(rows, jac, found.x)
                tau = np.array([tolerance(f"x{i}") for i in range(n)])
                step = "held" if STEPS[len(alphas) - 1] else "full" if alphas[-1] == 1 else "cut"
                step += "+" if last.SEEN["again"] else ""
                if true is None or (true[flows:] < -1e-30).any():
                    wrong["no root " + step] += 1
                    continue
                off = float(np.max(np.abs(true - found.x) / tau))
                if off > 1.0:
                    zero = " a flow 0" if (np.asarray(found.x)[flows:] == 0).any() else ""
                    wrong[step + zero] += 1
                    if off > worst.get(step, (0,))[0]:
                        worst[step] = (off, draw, alphas)
            wish, _ = max(WISH, default=0.0), WISH.clear()
            print(
                f"{form.__name__} [{which}] {dict(ended)}; refused by (g) {again}, largest wish "
                f"{wish:.1g}; wrong "
                f"{dict(sorted(wrong.items()))}; worst, in tolerances "
                f"{ ({k: (round(v[0], 1), v[1], v[2]) for k, v in worst.items()}) }",
                flush=True,
            )


if __name__ == "__main__":
    main()
