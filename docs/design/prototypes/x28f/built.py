"""X28F-WO3: the cases of `last_cases.py` with the BUILT rule (K03 5.3 (f) and (g)), no patch of it.

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/built.py loops
    ... built.py <x27 prototypes directory>
    PYTHONPATH=src:.:scripts:tests:tests/x13 python docs/design/prototypes/x28f/built.py route

`built(tolerance)` gives every problem solved inside it `hold_blocked`, `tolerance(name)` for each
variable. `loops`: the purge cases, 3000 draws of each of three loops, and the forms of
`check/last_loops.py` (2000 draws, seed 5). With X27's directory (read only): the three steep cases,
the 400 random steps, and the 400 rough starts against the seeds of `rough_seeds.json`. `route`: the
v2 route as built, the nine duties with the last start as the only later one, and the 64 reactor
runs of `second.py`, what leaves the loop against the same reactor without it.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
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


def route():
    import reactors
    from route import probe
    from route import route as v2

    given = v2.repropagated

    def last_only(first, composed, start, solved, refilled, last):
        return given((*first[:2], {}), composed, start, solved, None, last)

    v2.repropagated = last_only
    for duty in (320, 340, 360, 375, 400, 450, 500, 520, 700):
        run = v2.run_v2_compiled(probe.document(duty * 1e3), probe.doc.stack({}),
                                 probe.F6_COMPILED_V1)  # fmt: skip
        vapour = sum(run.state()[f"v@mixed~n[{c}]"] for c in probe.FEED)
        print(f"{duty} kW, last start only: {run.result.outcome}/"
              f"{run.certificate.verification_status} {vapour!r} {[n.code for n in run.notices]}",
              flush=True)  # fmt: skip
    v2.repropagated = given
    ended, by_last, off = Counter(), 0, 0.0
    for back in (0.5, 0.9, 0.99, 0.999):
        for short in (0.0, 1e-12, 1e-10, 5e-10, 2e-9, 1e-7, -1e-10, -1e-8):
            for make in (reactors.converted, reactors.drowned):
                try:
                    run = reactors.run(make(1.0 - short, 1.0, back))
                except v2.V2RunRefusedError as refused:
                    ended[f"refused {refused}"[:60]] += 1
                    continue
                end = f"{run.result.outcome}/{run.certificate.verification_status}"
                ended[end] += 1
                by_last += "last_start_used" in {n.code for n in run.notices}
                if run.result.converged:
                    state, alone = run.state(), {"CO": 0.0, "H2O": 0.0, "CO2": 1.05, "H2": 1.05}
                    far = max(abs(state[f"S5@fluid~n[{c}]"] - n) for c, n in alone.items())
                    off = max(off, far - abs(short))
    print(f"64 reactor runs: {dict(ended)}, {by_last} by the last start; what leaves is off by at "
          f"most {off:.1e} mol/s more than the water is short or over")  # fmt: skip


if __name__ == "__main__":
    last_cases.full_last = built
    last_cases.RULES = ("after",)
    if sys.argv[1] == "loops":
        last_cases.traces()
        forms()
    elif sys.argv[1] == "route":
        route()
    else:
        sys.path.insert(0, sys.argv[1])
        import steep

        last_cases.steps(steep, "after")
        rough(steep)
