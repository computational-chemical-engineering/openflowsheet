"""X28F-DC: does WO3's acceptance see a wrong hold rule?

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/check/mutants.py <x27 directory>

WO3's small cases (the steep three, 400 random steps, BND-02's R = x + 1) under the rule and under
two wrong rules: `unjudged`, a held trial is taken without the merit test of 5.4; `rise`, a held
trial may raise the merit tenfold. Beside them `ascent` of hold_step.py, where d' raises the merit.
With `reactor` as a second word (and tests:tests/x13 on the path) WO3's two reactor cases on the v2
route instead: H2O 1.0 must converge, H2O 0.9 stay failed.
"""

import sys
from contextlib import contextmanager
from functools import partial
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), sys.argv[1]]

import hold  # noqa: E402
import hold_step as small  # noqa: E402
import steep  # noqa: E402

from openflowsheet.numerics import newton  # noqa: E402


@contextmanager
def mutant(name):
    """The author's patch, and in an iteration whose step is held another judgement."""
    with hold.held("hold"):
        inner, judge, now = newton._bound_aware_step, newton._NewtonRun._rejection, [False]

        def step(*args, **more):
            before = hold.SEEN["held"]
            got = inner(*args, **more)
            now[0] = hold.SEEN["held"] > before
            return got

        def rejection(self, evaluation, alpha, merit):
            reason, values = judge(self, evaluation, alpha, merit)
            if now[0] and reason == "armijo":
                own = self.problem.scaling.merit(values, self.problem.row_ids)
                if name == "unjudged" or own <= 10 * merit:
                    return None, values
            return reason, values

        if name != "rule":
            newton._bound_aware_step, newton._NewtonRun._rejection = step, rejection
        try:
            yield
        finally:
            newton._bound_aware_step, newton._NewtonRun._rejection = inner, judge


def reactor():
    import reactors
    import route

    for name in ("rule", "unjudged"):
        route.held = lambda rule, name=name: mutant(name)
        for made in (reactors.converted(1.0, 1.0, 0.5), reactors.drowned(0.9, 1.0)):
            print(f"{name}: {reactors.ended(made, 'eh')}", flush=True)


def main():
    for name in ("rule", "unjudged", "rise"):
        with mutant(name):
            three = [steep.fix2.heated(k0, rise) for k0, rise in ((3, 30), (10, 10), (20, 10))]
            rng, good = np.random.default_rng(7), 0
            for _ in range(400):
                k0, rise = float(rng.uniform(1, 25)), float(rng.uniform(-40, 60))
                good += steep.fix2.heated(k0, rise).startswith("CONVERGED")
        one = small.problem(lambda x: (x[0] + 1,), lambda x: [[1.0]], 1, {0: 0.0})
        two = small.problem(
            lambda x: (x[0] + 1, 10 * x[0] + x[1] + 1), lambda x: [[1, 0], [10, 1.0]], 2, {0: 0.0}
        )
        bnd = small.solve(one, (0.0,), partial(mutant, name))[0]
        up, alphas = small.solve(two, (0.0, 0.0), partial(mutant, name))
        print(
            f"{name}: steep {three}; random {good} of 400; BND-02 {bnd.outcome} "
            f"{bnd.iterations}; ascent {up.outcome} {alphas} merit {up.merit:.3g} from 1"
        )


reactor() if sys.argv[2:] == ["reactor"] else main()
