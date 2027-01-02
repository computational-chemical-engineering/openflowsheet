"""X28F-WO4, gate G4: the seconds of a failed run with and without the last start.

    PYTHONPATH=src:.:scripts:tests:tests/x13 python docs/design/prototypes/x28f/times.py

Each failed run is made with the last start and without it: process seconds, the least of three. The
runs: reactors with too little water in a loop (`reactors.drowned`), the drum at 450 and 500 kW
without the start from empty tears, and the drum just above its bubble point with Amendment 15's
rule on D9 taken out, so that its last start is refused as the first was.
"""

from __future__ import annotations

import sys
import time
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent)]

import reactors  # noqa: E402
from route import probe  # noqa: E402
from route import route as v2  # noqa: E402

from openflowsheet.application import v2_repropagation as later  # noqa: E402

GIVEN, SOLVED = later._Later.ended, v2._solved_from


@contextmanager
def without_the_last_start():
    """`composed(last=True)` gives no problem and `ended` no solve of it."""
    again = v2.V2Compilation.again

    def composed(self, settling, *, last=False):
        return (None, None) if last else again(self, settling)

    def ended(self, made, problem, at):
        return None if problem is None else GIVEN(self, made, problem, at)

    with (
        mock.patch.object(v2.V2Compilation, "again", composed),
        mock.patch.object(later._Later, "ended", ended),
    ):
        yield


def drum(duty):
    return lambda: v2.run_v2_compiled(
        probe.document(duty), probe.doc.stack({}), probe.F6_COMPILED_V1
    )


def timed(run):
    """(the least of three process times, the end, the last starts solved in one run)"""
    times, lasts = [], []

    def solved(problem, start):
        lasts.append(problem.last_start)
        return SOLVED(problem, start)

    with mock.patch.object(v2, "_solved_from", solved):
        for _ in range(3):
            lasts.clear()
            began = time.process_time()
            try:
                found = run()
                end = f"{found.result.outcome}"
                if found.result.converged:
                    end += " CONVERGED, not a failed run"
            except v2.V2RunRefusedError:
                end = "refused"
            times.append(time.process_time() - began)
    return min(times), end, sum(lasts), len(lasts)


def told(name, run):
    ours, end, lasts, solves = timed(run)
    with without_the_last_start():
        today, same, none, _ = timed(run)
    assert end == same and not none
    print(f"{name}: {end}, {solves} solves, {lasts} of them the last start's; without it "
          f"{today:.1f} s, with it {ours:.1f} s (+{ours - today:.1f} s)", flush=True)  # fmt: skip


def main():
    for h2o, back in ((0.9, 0.5), (0.9, 0.9), (0.5, 0.5)):
        made = reactors.drowned(h2o, 1.0, back)
        told(f"reactor, H2O {h2o:g}, {back:g} back", partial(reactors.run, made))
    given = v2.repropagated
    with mock.patch.object(
        v2, "repropagated", lambda first, c, start, solved, _: given(first, c, start, solved)
    ):
        for duty in (450, 500):
            told(f"drum {duty} kW, no empty tears", drum(duty * 1e3))
    with mock.patch.object(v2, "_held_set_stands", lambda *_: False):
        told("drum 35554.664 W, no rule on D9", drum(35554.664))


if __name__ == "__main__":
    main()
