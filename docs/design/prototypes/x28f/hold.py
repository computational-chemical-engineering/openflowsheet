"""X28F-BOUND: the hold rule as a patch on `numerics.newton` from outside (no production code).

`with held("hold"):` every `solve_newton` inside goes on where it would end `BOUND_BLOCKED`: the
blockers keep their bound, the other components take the Newton step, cut at the next bound, and
the trial is judged by K03 5.4's test as any other. Where no trial passes, the attempt ends
`BOUND_BLOCKED` with the blockers and the direction of the step that was held, as without the rule.

Variants: `least` (the free components take the step of least scaled residual with the blockers
held, instead of their Newton step) and `fraction` (no hold: a crossing step stops at a tenth of
the flow that crosses, K03 5.3's landing only where the exact target is 0).
"""

from __future__ import annotations

from contextlib import contextmanager

import numpy as np

from openflowsheet.numerics import newton

BOUND = newton._bound_aware_step
FINISH = newton._NewtonRun.finish
LINEAR = newton._NewtonRun._linear_step

#: The counts of the last `held` block: steps held, attempts that a held step ended.
SEEN = {"held": 0, "ended": 0, "cut": 0}


@contextmanager
def held(rule="hold", keep=0.1, log=None):
    """`solve_newton` under `rule` inside the block."""
    now = {"block": None, "scaled": None, "rhs": None, "column": None}
    SEEN.update(held=0, ended=0, cut=0)

    def linear(self, iteration, scaled, infinity, merit):
        now["scaled"] = scaled
        now["rhs"] = self.problem.scaling.scale_residual(self.values, self.problem.row_ids)
        now["column"] = np.array(
            [self.problem.scaling.column[i] for i in self.problem.variable_ids]
        )
        return LINEAR(self, iteration, scaled, infinity, merit)

    def step(x, direction, lower, *, opening, residual, jacobian):
        more = {"opening": opening, "residual": residual, "jacobian": jacobian}
        now["block"] = None
        d, alpha, landing, released = BOUND(x, direction, lower, **more)
        if rule == "fraction":
            crossing = (d < 0.0) & np.isfinite(lower) & (x + d < lower) & (x > lower)
            if 0.0 < alpha < 1.0 and crossing.any():
                exact = newton._crossing_tie(x, d, lower, residual, jacobian)
                if not exact:
                    SEEN["cut"] += 1
                    return d, alpha * (1.0 - keep), (), released
            return d, alpha, landing, released
        if alpha != 0.0:
            return d, alpha, landing, released
        out = (x == lower) & (d < 0.0)
        taken = d.copy()
        if rule == "hold":
            taken[out] = 0.0
        else:
            a, b = now["scaled"].toarray(), -now["rhs"]
            at = out.copy()
            while True:
                free = ~at
                taken[:] = 0.0
                taken[free] = np.linalg.lstsq(a[:, free], b, rcond=None)[0] * now["column"][free]
                more_out = (x == lower) & (taken < 0.0) & free
                if not more_out.any():
                    break
                at |= more_out
            out = at
        if not taken.any():
            return d, alpha, landing, released
        again, alpha2, landing2, released2 = BOUND(x, taken, lower, **more)
        if alpha2 == 0.0:
            return d, alpha, landing, released
        SEEN["held"] += 1
        now["block"] = (landing, d)
        if log is not None:
            log(x, d, out, alpha2, landing2)
        return again, alpha2, landing2, (*released2, *(int(i) for i in np.flatnonzero(out)))

    def finish(self, outcome, values, **more):
        if outcome == "LINE_SEARCH_FAILED" and now["block"] is not None:
            landing, d = now["block"]
            SEEN["ended"] += 1
            more |= {
                "blocked_by": tuple(self.problem.variable_ids[i] for i in landing),
                "blocked_direction": d,
                "message": "blocked: no trial with the blockers held at their bound",
            }
            outcome = "BOUND_BLOCKED"
        return FINISH(self, outcome, values, **more)

    newton._bound_aware_step = step
    newton._NewtonRun.finish = finish
    newton._NewtonRun._linear_step = linear
    try:
        yield SEEN
    finally:
        newton._bound_aware_step = BOUND
        newton._NewtonRun.finish = FINISH
        newton._NewtonRun._linear_step = LINEAR
