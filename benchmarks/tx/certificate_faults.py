"""Faults planted in the integrator of a run in time: which of them does the certificate find?

    PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx \\
        python benchmarks/tx/certificate_faults.py [--check]

Each fault is one patch of the loop; the certificate is that of `src`, with the problem bound anew
from the sound documents. `--check` exits 1 while a wrong run is `VERIFIED`. Written for
`docs/reviews/LINE08-TX-review-C1.md`, finding 1; about 3 min on one core.
"""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any
from unittest import mock

import drum_runs  # type: ignore[import-not-found]
import stored_runs  # type: ignore[import-not-found]
import test_certificate  # type: ignore[import-not-found]
from flow_cases import with_events  # type: ignore[import-not-found]

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic import control, run_state, search
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.verify.trajectory import certify_trajectory

STEP = drum_runs.feed([5.0], [100.0, 200.0])
RAMP = drum_runs.feed([5.0, 25.0], [100.0, 200.0], "piecewise_linear")
#: The cubic drum falls below this pressure at 7.184 s; the event then writes the duty.
LEVEL = 2478988.658577277


def bound(feed: Any, t_end: float) -> Any:
    return dataclasses.replace(drum_runs.drum(0.2, [feed], t_end), policy=TX_DYNAMIC_V1)


def drum(feed: Any = STEP, t_end: float = 60.0) -> Any:
    """F7's drum to `t_end`; the documents say 60 s."""
    posed = stored_runs.documented(bound(feed, t_end), stored_runs.opened_drum, 1e-6)
    return stored_runs.made(posed, lambda: run_problem(bound(feed, 60.0)))


def cubic() -> Any:
    return test_certificate._drum_with.__wrapped__(LEVEL)


@contextmanager
def no_breakpoint() -> Iterator[None]:
    with mock.patch.object(run_state, "breakpoints", lambda inputs: ()):
        yield


@contextmanager
def early_input() -> Iterator[None]:
    """The ramp read up to a tenth of its length early, and right at both its ends."""
    real = run_state.RunState.write_inputs

    def write(self: Any, t: float) -> None:
        s, end = t - self.t_r, self.s_stop
        real(self, t - 0.4 * s * (1.0 - s / end) if 0.0 < s < end else t)

    with mock.patch.object(run_state.RunState, "write_inputs", write):
        yield


@contextmanager
def lax_test() -> Iterator[None]:
    real = control.Estimates.size
    with mock.patch.object(control.Estimates, "size", lambda self, m: 1e-8 * real(self, m)):
        yield


@contextmanager
def missed_event() -> Iterator[None]:
    real = search.StepSearch._past

    def past(self: Any, trial: Any, hits: Any) -> Any:
        return [key for key in real(self, trial, hits) if key[0] != "event"]

    with mock.patch.object(search.StepSearch, "_past", past):
        yield


@contextmanager
def late_event() -> Iterator[None]:
    real = search.StepSearch._locate

    def locate(self: Any, trials: Any, key: Any, trial: Any) -> Any:
        hit = real(self, trials, key, trial)
        late = {"length": trial.h, "t": trial.t}
        return dataclasses.replace(hit, **late) if key[0] == "event" else hit

    with mock.patch.object(search.StepSearch, "_locate", locate):
        yield


def another_value() -> Any:
    """The event writes 0.9 of what the documents say."""

    def less(given: Any, declared: Any) -> Any:
        return with_events(given, [(*e[:4], (e[4][0], 0.9 * e[4][1])) for e in declared])

    sound = cubic()
    with mock.patch.object(test_certificate, "with_events", less):
        made = cubic()
    return dataclasses.replace(
        made, stored=dataclasses.replace(made.stored, bind=sound.stored.bind)
    )


def under(fault: Callable[[], Any], make: Callable[[], Any]) -> Any:
    with fault():
        return make()


def moved_time() -> Any:
    made = drum()
    rows, k = list(made.stored.rows), len(made.stored.rows) // 2
    rows[k] = dataclasses.replace(rows[k], t=0.5 * (rows[k].t + rows[k + 1].t))
    return dataclasses.replace(made, stored=dataclasses.replace(made.stored, rows=rows))


FAULTS: dict[str, Callable[[], Any]] = {
    "a breakpoint is never met": lambda: under(no_breakpoint, drum),
    "a ramp is read early": lambda: under(early_input, lambda: drum(RAMP)),
    "an event with an action is missed": lambda: under(missed_event, cubic),
    "an event is located at its step's end": lambda: under(late_event, cubic),
    "an event writes another value": another_value,
    "the run stops at 30 of 60 s": lambda: drum(t_end=30.0),
    "one stored t is moved": moved_time,
    "the error test sees 1e-8 of the error": lambda: under(lax_test, drum),
}


def main() -> int:
    passed = 0
    cases: dict[str, Callable[[], Any]] = {"sound": drum, "sound, with an event": cubic, **FAULTS}
    for name, make in cases.items():
        found = certify_trajectory(make().stored)
        failed = {i.id: i.subject for i in found.items if i.outcome == "fail"}
        print(f"{name:40s} {found.status:10s} {failed or ''}", flush=True)
        passed += name in FAULTS and found.status == "VERIFIED"
    print(f"{passed} of {len(FAULTS)} faults are VERIFIED")
    return int(passed > 0 and "--check" in sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
