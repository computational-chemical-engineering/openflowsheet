"""X28F-BOUND: reactors whose reactant runs out, today and with the starts of `route.py`.

    PYTHONPATH=src:.:scripts:tests:tests/x13 python docs/design/prototypes/x28f/reactors.py [words]

`std.conversion_reactor` (shift, key CO) with too little H2O has no state without a negative flow:
it must stay failed (`drowned`: every flow starts above 0). `std.cstr` (KC6's rate law, its
activation energy and rate changed) runs its reactant out steeply, alone and in a recycle.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "tests"), str(ROOT / "tests" / "x13")]

import test_x13_second_start as tanks  # noqa: E402
from route import LOG, more_starts  # noqa: E402
from unit_support import document, quantity, rate, run  # noqa: E402

SHIFT, CASES = tanks.SHIFT, tanks.CASES


def converted(h2o: float, x: float, back: float | None = None, hint: float = 500.0):
    """CO 1 mol/s and `h2o` at 500 K; conversion `x` of CO; `back`: the part that comes back."""
    feed = {"CO": 1.0, "H2O": h2o, "CO2": 0.05, "H2": 0.05}
    given = {"key": "CO", "conversion": quantity("dimensionless", "1", x)}
    made = document(
        "std.conversion_reactor", tuple(SHIFT), [(feed, 500.0)], 2.0e5,
        reactions={"r1": SHIFT}, parameters=given,
    )  # fmt: skip
    return made if back is None else tanks.with_a_recycle(made, back, hint)


def drowned(h2o: float, x: float, back: float = 0.5):
    """`converted` in its recycle, with 5 mol/s of H2O in the hint: no flow starts below 0."""
    made = converted(h2o, x, back)
    (tear,) = (c for c in made["connections"] if "initialization_hint" in c)
    tear["initialization_hint"]["S4@fluid~n[H2O]"]["value"] = 5.0
    return made


def tank(k_ref: float, e_a: float, t_in: float, back: float | None = None, hint: float = 500.0):
    """KC6's tank with an irreversible law."""
    case = dict(CASES["KC6"])
    _, _, t_ref = case["law"]
    case["T_in"] = t_in
    made = tanks.tank(case, {"r1": rate(k_ref, t_ref, e_a, case["orders"], False)})
    return made if back is None else tanks.with_a_recycle(made, back, hint)


def lines():
    for h2o, x in ((0.5, 1.0), (0.9, 1.0), (1.0, 1.0), (1.1, 1.0), (1.5, 0.999999)):
        yield "conversion", f"H2O {h2o:g}, X {x:g}", converted(h2o, x)
        yield "conversion", f"H2O {h2o:g}, X {x:g}, half back", converted(h2o, x, 0.5)
    for h2o, x in ((0.5, 1.0), (0.9, 1.0), (0.999, 1.0), (1.0, 1.0), (1.001, 1.0), (0.9, 0.95)):
        yield "drowned", f"H2O {h2o:g}, X {x:g}, half back, 5 H2O in the hint", drowned(h2o, x)
    for k_ref in (4.2, 400.0):
        for e_a in (8.0e4, 1.6e5):
            for t_in in (500.0, 560.0, 640.0):
                name = f"k {k_ref:g} E {e_a:g} T {t_in:g}"
                yield "tank", name, tank(k_ref, e_a, t_in)
                for hint in (500.0, 900.0):
                    again = tank(k_ref, e_a, t_in, 0.5, hint)
                    yield "back", f"{name}, half back, hint {hint:g} K", again


def ended(revision, letters):
    began = time.process_time()
    LOG.clear()
    with more_starts(letters):
        try:
            found = run(revision)
            least = min(v for k, v in found.state().items() if "~n[" in k)
            end = f"{found.result.outcome}/{found.certificate.verification_status}"
            end += f" least flow {least:.2e}"
        except Exception as error:  # noqa: BLE001
            end = f"RAISED {type(error).__name__}: {str(error)[:80]}"
    return f"{end} ({' '.join(LOG)}; {time.process_time() - began:.1f} s)"


if __name__ == "__main__":
    for kind, name, revision in lines():
        if len(sys.argv) < 2 or kind in sys.argv[1:]:
            print(f"{kind} {name}: {ended(revision, 'eh')}", flush=True)
