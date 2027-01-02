"""X28F-DC2, point 1: what (g) leaves out on the v2 route, where a stream carries h and not T.

    PYTHONPATH=src:.:scripts:tests:tests/x13 python docs/design/prototypes/x28f/check/enthalpy.py

`KIND_TOLERANCE` has no `specific_enthalpy`, so (g) judges no `~h` and no `x[h]`. The author's
stoichiometric reactors (`second.py reactors`, a part of them), the same rule, and at every judged
state also the largest |d| of a carried enthalpy, in J/kg (1e-6 K is about 2e-3 J/kg).
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import reactors  # noqa: E402
import second  # noqa: E402

from openflowsheet.numerics import newton  # noqa: E402

FOUND: list[tuple] = []
RELEASE = newton._release_step


def main():
    asking = [False]
    jacobian = newton._NewtonRun._jacobian

    def watched(self, *args):
        now = np.abs(np.asarray(self.values)) <= self.tolerance
        asking[0] = bool(now.all())
        names.update(ids=self.problem.variable_ids)
        return jacobian(self, *args)

    def release(x, direction, lower, **more):
        got = RELEASE(x, direction, lower, **more)
        if asking[0]:
            ids = names["ids"]
            h = [
                (abs(float(got[0][i])), ids[i])
                for i in range(len(ids))
                if ids[i].endswith(("~h", "x[h]"))
            ]
            FOUND.append(max(h, default=(0.0, "none")))
            asking[0] = False
        return got

    names = {"ids": ()}
    newton._NewtonRun._jacobian, newton._release_step = watched, release
    for back in (0.5, 0.99, 0.999):
        for short in (0.0, 1e-10, 2e-9, -1e-10, -1e-8):
            for make in (reactors.converted, reactors.drowned):
                FOUND.clear()
                made = make(1.0 - short, 1.0, back)
                end = second.told(made, "eh", "all", reactors.run).split(" | ")
                print(
                    f"{make.__name__} back {back} short {short:g}: {end[0][:60]} | "
                    f"{end[2][:150] if len(end) > 2 else ''}"
                    f" | h {[(f'{a:.1e}', b) for a, b in FOUND]}",
                    flush=True,
                )


main()
