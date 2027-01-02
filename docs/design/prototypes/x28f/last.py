"""X28F-BOUND Revision 2, claim 3: a converged state is not accepted on a held step unless the
Newton step from it is small. A patch on `numerics.newton` from outside, on top of `hold.py`.

    with full_last(tolerance, which="all"): ...

Where the rows pass at a state that a held step reached, the direction d' there (K03 5.3 with its
release, and the hold again) is judged: |d'_j| <= tolerance(j) for every variable j, and the solve
closes `CONVERGED`; else the iteration goes on as from any state that has not converged. `which`:
`after` (the rule of Revision 3: once a state was refused, every later state that passes is judged
too), `all` (Revision 2: only the state right after a held step), `held` (only the variables that
the last step held) or `off` (`hold.py` alone).
"""

from __future__ import annotations

from contextlib import contextmanager

import hold
import numpy as np

from openflowsheet.numerics import newton

CLOSING = newton._NewtonRun._closing_at_convergence

#: `models.lifted_tolerance.KIND_TOLERANCE` by the quantity in the variable's id.
KINDS = (("~n[", 3.1e-8), ("~T", 1e-6), ("~P", 1e-2), ("~Q", 1.01e-3))
SEEN = {"asked": 0, "again": 0}
LOG: list[tuple] = []


def by_id(name: str) -> float:
    return next((t for mark, t in KINDS if mark in name), np.inf)


@contextmanager
def full_last(tolerance=by_id, which="all", rule="hold"):
    """`hold.held` with the rule inside the block."""
    SEEN.update(asked=0, again=0)
    LOG.clear()
    with hold.held(rule):
        step, last = newton._bound_aware_step, {"out": None, "refused": False}

        def noted(x, direction, lower, **more):
            before = hold.SEEN["held"]
            found = step(x, direction, lower, **more)
            last["out"] = None
            if hold.SEEN["held"] > before:
                d = newton._release_step(x, direction, lower, **more)[0]
                last["out"] = (x == lower) & (d < 0.0)
            return found

        def closing(self, iteration, array):
            if iteration == 0:
                last.update(out=None, refused=False)
            out = last["out"]
            if out is None and which == "after" and last["refused"]:
                out = np.zeros(self.x.shape, dtype=bool)
            if which == "off" or out is None or not np.all(np.abs(array) <= self.tolerance):
                return CLOSING(self, iteration, array)
            SEEN["asked"] += 1
            merit = self.problem.scaling.merit(self.values, self.problem.row_ids)
            matrices = self._jacobian(iteration, float(np.max(np.abs(array))), merit)
            if isinstance(matrices, newton.NewtonResult):
                return matrices
            solved = self._linear_step(iteration, matrices[1], 0.0, merit)
            if isinstance(solved, newton.NewtonResult):
                return solved
            d, _ = newton._pinned_step(self.problem, solved, self.values, matrices[0])
            more = {"opening": self.opened, "residual": self.values, "jacobian": matrices[0]}
            d = newton._release_step(self.x, d, self.lower, **more)[0]
            blocked = (self.x == self.lower) & (d < 0.0)
            taken = np.where(blocked, 0.0, d)
            tau = np.array([tolerance(name) for name in self.problem.variable_ids])
            ratio = np.abs(taken) / tau
            if which == "held":
                ratio = np.where(out, ratio, 0.0)
            worst = int(np.argmax(ratio))
            LOG.append((float(ratio[worst]), self.problem.variable_ids[worst], float(d[worst]),
                        float(np.max(np.abs(np.where(out, d, 0.0))))))  # fmt: skip
            if ratio[worst] <= 1.0:
                return CLOSING(self, iteration, array)
            SEEN["again"] += 1
            last["refused"] = True
            if iteration == self.policy.max_iterations_per_attempt:
                return self.finish("BUDGET_EXHAUSTED", self.values, budget="newton_iterations",
                                   iterations=iteration, accepted_any=True)  # fmt: skip
            return None

        newton._bound_aware_step = noted
        newton._NewtonRun._closing_at_convergence = closing
        try:
            yield SEEN
        finally:
            newton._NewtonRun._closing_at_convergence = CLOSING
