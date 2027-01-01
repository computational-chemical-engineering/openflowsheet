"""X28F-DC2, point 4: which wrong (g) passes WO3's acceptance?

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/check/last_mutants.py

WO3's small cases for (g): the two purge cases (value within 1e-12 mol/s, accepted alphas) and the
3000 `fed` loops of `last_cases.py` (none with a flow at 0 and the loop's flow off by more than
3.1e-8). My own (g) and, each with one fault: `flows` (judges the flows only), `chord` (the
direction comes from the Jacobian of the step before), `wish` (judges the entries of B too),
`wide3`, `wide10` (tolerances times 3 and 10), `once` (a second state in one solve is not judged),
`budget` (the budget is not asked where (g) goes on). Then what the acceptance does not have: the
first purge case with a budget of 2 iterations, and a loop whose trace is taken up (`sink` of
`last_loops.py`): states accepted with a flow at 0, or after a refusal, off by more than 3.1e-8.
"""

import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import hold  # noqa: E402
import hold_step as small  # noqa: E402
import last  # noqa: E402
import last_cases  # noqa: E402
import last_loops as loops  # noqa: E402

from openflowsheet.numerics import newton  # noqa: E402

MUTANTS = ("rule", "flows", "chord", "wish", "wide3", "wide10", "once", "budget")


@contextmanager
def g(tau, name):
    with hold.held("hold"):
        inner, closing = newton._bound_aware_step, newton._NewtonRun._closing_at_convergence
        now = {"held": False, "j": None, "asked": 0}
        last.SEEN.update(asked=0, again=0)

        def step(*args, **more):
            before = hold.SEEN["held"]
            got = inner(*args, **more)
            now.update(held=hold.SEEN["held"] > before, j=more["jacobian"])
            return got

        def close(self, iteration, array):
            skip = name == "once" and now["asked"]
            if iteration == 0 or not now["held"] or skip or (np.abs(array) > self.tolerance).any():
                return closing(self, iteration, array)
            now["asked"] += 1
            j = now["j"] if name == "chord" else self.problem.jacobian(self.x)
            d = np.linalg.solve(j.toarray(), -np.asarray(array))
            d = newton._release_step(
                self.x, d, self.lower, opening=self.opened, residual=self.values, jacobian=j
            )[0]
            if name != "wish":
                d = np.where((self.x == self.lower) & (d < 0), 0.0, d)
            wide = {"wide3": 3.0, "wide10": 10.0}.get(name, 1.0)
            t = np.array([tau(v) for v in self.problem.variable_ids])
            t = np.where(t > 1e-7, np.inf, t) if name == "flows" else t
            if (np.abs(d) <= wide * t).all():
                return closing(self, iteration, array)
            last.SEEN["again"] += 1
            if iteration == self.policy.max_iterations_per_attempt and name != "budget":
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


def acceptance(name):
    last_cases.full_last = g
    told, ok = [], True
    for tol, p, k0, rise, value, alphas in (
        (1e-9, 1e-3, 15.0, 16.4, 9.0523e-7, [0.2033, 1.0, 1.0]),
        (4e-7, 1e-2, 9.0, 24.8, 3.8146e-5, [0.224, 0.0, 1.0, 1.0]),
    ):
        found, got, m, true = last_cases.solve("loop", tol, p, k0, rise, name)
        ok &= found.converged and abs(m - true) <= 1e-12 and got == alphas
        ok &= abs(true - value) < 1e-9
    rng, wrong = np.random.default_rng(11), 0
    for _ in range(3000):
        tol = float(rng.choice([1e-9, 4e-7]))
        p, k0 = float(10 ** rng.uniform(-4, -0.3)), float(rng.uniform(1, 25))
        found, _, m, true = last_cases.solve("fed", tol, p, k0, float(rng.uniform(-40, 60)), name)
        wrong += found.converged and found.x[1] == 0.0 and abs(m - true) > 3.1e-8
    told.append(f"purge cases {'pass' if ok else 'FAIL'}, fed wrong {wrong}")
    return ok and not wrong, told[0]


def more(name):
    policy, small.POLICY = (
        small.POLICY,
        small.SolvePolicy(
            policy_id="x28f-dc2", residual_tolerances={}, scales={}, max_iterations_per_attempt=2
        ),
    )
    try:
        end = last_cases.solve("loop", 1e-9, 1e-3, 15.0, 16.4, name)[0].outcome
    except AssertionError as error:
        end = f"AssertionError({str(error)[:20]})"
    small.POLICY = policy
    rng, zero, after = np.random.default_rng(5), 0, 0
    loops.TEMPERATURES.clear()
    loops.TEMPERATURES.add("x0")
    for _ in range(2000):
        rows, jac, x0, flows = loops.sink(rng)
        tol = float(rng.choice([1e-9, 4e-7]))
        made = small.problem(rows, jac, 2, {1: 0.0}, tol)
        last.SEEN.update(again=0)
        found, _ = small.solve(made, x0, lambda: g(loops.tolerance, name))
        if found.converged and (found.x[1] == 0.0 or last.SEEN["again"]):
            off = abs(loops.root(rows, jac, found.x)[1] - found.x[1]) > 3.1e-8
            zero += off and found.x[1] == 0.0
            after += off and found.x[1] != 0.0
    return f"budget of 2: {end}; sink: wrong at 0 {zero}, wrong after a refusal {after}"


for word in MUTANTS:
    passed, told = acceptance(word)
    print(f"{word}: {'PASSES' if passed else 'fails'} ({told}) | {more(word)}", flush=True)
