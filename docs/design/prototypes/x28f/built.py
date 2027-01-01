"""X28F-WO3: the cases of `last_cases.py` with the BUILT rule (K03 5.3 (f) and (g)), no patch of it.

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/built.py loops
    ... built.py <x27 prototypes directory>

`built(tolerance)` gives every problem solved inside it `hold_blocked`, `tolerance(name)` for each
variable. `loops`: the purge cases, 3000 draws of each of three loops, and the forms of
`check/last_loops.py` (2000 draws, seed 5). With X27's directory (read only): the three steep cases,
the 400 random steps, and the 400 rough starts against the seeds of `rough_seeds.json`.
"""

from __future__ import annotations

import json
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "check")]

import hold_step  # noqa: E402
import last_cases  # noqa: E402
import last_loops as loops  # noqa: E402

from openflowsheet.numerics import newton  # noqa: E402

CORE = newton._NewtonRun
SEEN = last_cases.SEEN


@contextmanager
def built(tolerance, which="after"):
    """The core with the option on. `SEEN` counts the states judged and those that went on."""
    SEEN.update(asked=0, again=0)

    class Run(CORE):
        def __init__(self, **more):
            super().__init__(**more)
            self.hold_tolerance = np.array([tolerance(i) for i in self.problem.variable_ids])

        def _within_hold_tolerance(self, bounded):
            within = CORE._within_hold_tolerance(self, bounded)
            SEEN["asked"] += 1
            SEEN["again"] += not within
            return within

    newton._NewtonRun = Run
    try:
        yield
    finally:
        newton._NewtonRun = CORE


def forms(draws=2000, seed=5):
    """`last_loops.py`'s four forms: states off by more than a tolerance, by what the solve had."""
    for form, hot in ((loops.nested, 1), (loops.heat, 1), (loops.pair, 2), (loops.sink, 1)):
        loops.TEMPERATURES.clear()
        loops.TEMPERATURES.update(f"x{i}" for i in range(hot))
        rng, count = np.random.default_rng(seed), {"converged": 0, "held": 0, "after": 0, "full": 0}
        for _ in range(draws):
            rows, jac, x0, flows = form(rng)
            tol, n = float(rng.choice([1e-9, 4e-7])), len(x0)
            made = hold_step.problem(rows, jac, n, dict.fromkeys(range(flows, n), 0.0), tol)
            found, _ = hold_step.solve(made, x0, lambda: built(loops.tolerance))
            count["converged"] += found.converged
            true = loops.root(rows, jac, found.x) if found.converged else None
            if true is None or (true[flows:] < -1e-30).any():
                continue
            tau = np.array([loops.tolerance(f"x{i}") for i in range(n)])
            if np.max(np.abs(true - found.x) / tau) > 1.0:
                count["after" if SEEN["again"] else "held" if SEEN["asked"] else "full"] += 1
        print(f"{form.__name__} [built] of {draws}: converged {count['converged']}; wrong after a "
              f"held step {count['held']}, after a refusal {count['after']}, "
              f"after another step {count['full']}", flush=True)  # fmt: skip


def rough(steep):
    known = json.loads((HERE / "rough_seeds.json").read_text())
    today, new, failed = 0, [], {}
    for seed in range(400):
        _, problem, z = steep.case(seed)
        found, _, _ = steep.fix1.from_state(problem, z)
        today += found.converged
        if found.converged:
            continue
        with built(last_cases.tolerance):
            found, _, _ = steep.fix1.from_state(problem, z)
        if found.converged:
            new.append(seed)
        else:
            failed[str(seed)] = found.outcome
    same = new == known["new"] and failed == known["failed"]
    print(f"400 rough starts: today {today}, new {new}, failed {len(failed)}; "
          f"{'the seeds and outcomes of' if same else 'NOT'} rough_seeds.json")  # fmt: skip


if __name__ == "__main__":
    last_cases.full_last = built
    last_cases.RULES = ("after",)
    if sys.argv[1] == "loops":
        last_cases.traces()
        forms()
    else:
        sys.path.insert(0, sys.argv[1])
        import steep

        last_cases.steps(steep, "after")
        rough(steep)
