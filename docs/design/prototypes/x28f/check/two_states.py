"""X28F-DC, claim 7: the empty start ends at another steady state than the hint meant.

    PYTHONPATH=src:.:scripts:tests:tests/x13 python <this file> \
        <k_ref> <E_a> <T feed> <part back> <elements> <H2O per CO> <hint T[:conversion[:size]] ...>

An adiabatic `std.pfr` (shift, irreversible, no `std.cstr`) with a part of its outlet returned. Each
hint is a recycle at that temperature: `part` of the feed, or with a conversion the amount that the
closed loop has, part/(1 - part) of the feed so converted, times `size`. Prints the starts tried
(route.py: today's, then `e`, the start from empty tears), the end, and the outlet. A hint that
begins with `e` runs the start from empty tears alone, as if today's two had failed.
"""

import sys
import time
from contextlib import contextmanager, nullcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE.parent), str(ROOT / "tests"), str(ROOT / "tests" / "x13")]

import test_x13_pfr as plug  # noqa: E402
import test_x13_second_start as tanks  # noqa: E402
from route import LOG, later, more_starts, route  # noqa: E402
from unit_support import rate, run  # noqa: E402

from openflowsheet.numerics.solve_record import Counters  # noqa: E402
from openflowsheet.phase.contract import ContractResult  # noqa: E402

WHY: list[str] = []
TRIED = later._Later.tried


def tried(self, start, tears):
    """`_Later.tried`, which also keeps why the start from empty tears did not open."""
    solved = self.solved

    def kept(problem, x):
        found = solved(problem, x)
        if start is route._refilled and not found.converged:
            WHY.append(found.message[:110])
        return found

    self.solved = kept
    try:
        return TRIED(self, start, tears)
    finally:
        self.solved = solved


later._Later.tried = tried


def flowsheet(k_ref, e_a, inlet, part, elements, steam, hint, volume=1.0):
    law = rate(k_ref, 700.0, e_a, {"CO": 1, "H2O": 1})
    made = plug.pfr(elements, volume, 2e5, (1.0, steam, 0.0, 0.0), inlet, law)
    t, *more = map(float, hint.split(":"))
    made = tanks.with_a_recycle(made, part, t)
    if more:
        x, size = more[0], part / (1 - part) * (more[1] if more[1:] else 1.0)
        (tear,) = (c for c in made["connections"] if "initialization_hint" in c)
        for c, n in (("CO", 1 - x), ("H2O", steam - x), ("CO2", x), ("H2", x)):
            tear["initialization_hint"][f"S4@fluid~n[{c}]"]["value"] = size * n
    return made


@contextmanager
def empty_first():
    """Every solve before the start from empty tears counts as failed, without being run."""
    solved = route._solved_from

    def skipped(problem, x):
        if problem.refilling:
            return solved(problem, x)
        return ContractResult("BOUND_BLOCKED", x, (), (), (), "skipped", Counters())

    route._solved_from = skipped
    try:
        yield
    finally:
        route._solved_from = solved


def told(revision, letters):
    began = time.process_time()
    LOG.clear()
    WHY.clear()
    with more_starts(letters):
        try:
            found = run(revision)
            s = found.state()
            x = s["S@fluid~n[CO2]"] / (s["S@fluid~n[CO2]"] + s["S@fluid~n[CO]"])
            failing = [c.id for c in found.certificate.checks if c.result == "fail"][:2]
            end = f"{found.result.outcome}/{found.certificate.verification_status} T "
            end += f"{tanks.temperature(found):.1f} K, conversion {x:.4f}, {found.start_source}, "
            end += f"notices {[n.code for n in found.notices]} fails {failing}"
        except Exception as error:  # noqa: BLE001
            end = f"RAISED {type(error).__name__}: {str(error)[:100]}"
    return f"{end} ({' '.join(LOG + WHY)}; {time.process_time() - began:.1f} s)"


if __name__ == "__main__":
    k_ref, e_a, inlet, part = map(float, sys.argv[1:5])
    for hint in sys.argv[7:]:
        alone, given = hint[0] == "e", hint.removeprefix("e")
        made = flowsheet(k_ref, e_a, inlet, part, int(sys.argv[5]), float(sys.argv[6]), given)
        with empty_first() if alone else nullcontext():
            print(f"{' '.join(sys.argv[1:7])} hint {hint}: {told(made, 'e')}", flush=True)
