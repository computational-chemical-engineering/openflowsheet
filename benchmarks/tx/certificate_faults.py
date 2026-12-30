"""Faults planted in the integrator of a run in time: which of them does the certificate find?

    PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx \\
        python benchmarks/tx/certificate_faults.py [--check]

Each fault is one patch of the loop; the certificate is that of `src`, with the problem bound anew
from the sound documents. `--check` exits 1 while a wrong run is not `FAILED`, or a sound one is.
Written for `docs/reviews/LINE08-TX-review-C1.md`, finding 1; `tests/tx/test_certificate_faults.py`
runs it.
"""

from __future__ import annotations

import dataclasses
import functools
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any
from unittest import mock

import documents  # type: ignore[import-not-found]
import drum_runs  # type: ignore[import-not-found]
import event_cases  # type: ignore[import-not-found]
import jacket_unit  # type: ignore[import-not-found]
import pytest
import stored_runs  # type: ignore[import-not-found]
import synthetic_method  # type: ignore[import-not-found]
import test_certificate  # type: ignore[import-not-found]
import test_cosimulated_unit  # type: ignore[import-not-found]
from flow_cases import with_events  # type: ignore[import-not-found]
from memory_host import Host  # type: ignore[import-not-found]

import openflowsheet.registry as registry_module
from openflowsheet.application import v2_time_route
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic import control, run_state, search
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.verify.trajectory import TrajectoryCertificate, certify_trajectory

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


@functools.cache
def sound_cubic() -> Any:
    return cubic()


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

    with mock.patch.object(test_certificate, "with_events", less):
        made = cubic()
    return dataclasses.replace(
        made, stored=dataclasses.replace(made.stored, bind=sound_cubic().stored.bind)
    )


def cubic_at(level: float) -> Any:
    """The event at another level than that of the documents."""
    made = test_certificate._drum_with.__wrapped__(level)
    return dataclasses.replace(
        made, stored=dataclasses.replace(made.stored, bind=sound_cubic().stored.bind)
    )


def another_input(times: list[float], values: list[float]) -> Any:
    """The run of another feed than that of the documents."""
    made = stored_runs.documented(
        bound(drum_runs.feed(times, values), 60.0), stored_runs.opened_drum, 1e-6
    )
    return stored_runs.made(made, lambda: run_problem(bound(STEP, 60.0)))


def one_step() -> Any:
    """One number of one accepted step in the middle, in a column that no balance row reads."""
    made = drum()
    k = len(made.stored.rows) // 2
    return dataclasses.replace(made, stored=made.changed(k, "drum~x[level]", lambda v: 1.001 * v))


# through a job ------------------------------------------------------------------------------------


@contextmanager
def _jobs() -> Iterator[None]:
    """The registry of the synthetic method and the jacket, and the kind `transient` on it."""
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(registry_module, "_process_registry", jacket_unit.registry())
        patched.setattr(jacket_unit.JacketChild, "made", [])
        yield


def _certified(run: Callable[[], Any]) -> TrajectoryCertificate:
    """The job's own certificate."""
    kept: list[TrajectoryCertificate] = []

    def seen(stored: Any) -> TrajectoryCertificate:
        kept.append(certify_trajectory(stored))
        return kept[-1]

    with mock.patch.object(v2_time_route, "certify_trajectory", seen):
        run()
    return kept[-1]


def _feed(at: float) -> list[dict[str, Any]]:
    """The feed of A 5 % higher from `at` on."""
    rate = event_cases.data("TX-4").F * event_cases.data("TX-4").z_A
    trajectory = {"kind": "piecewise_constant", "times": [at], "values": [rate, 1.05 * rate]}
    return [{"target": {"specification": "n_A"}, "trajectory": trajectory}]


@contextmanager
def _sound() -> Iterator[None]:
    yield


def cosimulated(fault: Callable[[], Any] = _sound) -> Any:
    """TX-4 with the jacket in place of its duty; the feed changes at 50 s, at an exchange."""
    with _jobs():
        asked = test_cosimulated_unit.host(10.0, t_end=100.0, inputs=_feed(50.0))
        with fault():
            return _certified(asked.ran)


def resumed(fault: Callable[[], Any] = _sound) -> Any:
    """TX-4 to 100 s, stopped after a checkpoint before 50 s; the fault is in the second job."""
    with _jobs():
        records, papers = synthetic_method.store()
        revised = documents.revision("TX-4", papers)
        asked = {**documents.scenario("TX-4", revised), "t_end": 100.0, "inputs": _feed(50.0)}
        given = {"revision": revised, "dynamic_scenario": asked}
        first = Host(given, records, {"rtol": 1e-6, "checkpoint_every": 5}).ran()
        place = [name for name, t in first.checkpoints.items() if t < 50.0][-1]
        with fault():
            return _certified(lambda: first.resumed(place))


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
    "a breakpoint is met 1 s late": lambda: another_input([6.0], [100.0, 200.0]),
    "a breakpoint that no document has": lambda: another_input([5.0, 9.0], [100.0, 200.0, 200.0]),
    "one accepted step has another level": one_step,
    "an event happens before its level": lambda: cubic_at(1.0001 * LEVEL),
    "resumed, a breakpoint is never met": lambda: resumed(no_breakpoint),
    "co-simulated, a breakpoint is never met": lambda: cosimulated(no_breakpoint),
}


SOUND: dict[str, tuple[Callable[[], Any], str]] = {
    "sound": (drum, "VERIFIED"),
    "sound, with an event": (sound_cubic, "VERIFIED"),
    "sound, resumed": (resumed, "VERIFIED"),
    "sound, co-simulated": (cosimulated, "UNVERIFIED"),
}


def judged(name: str) -> tuple[bool, str]:
    """Whether the certificate of the case is what it should be, and a line about it."""
    make, wanted = SOUND.get(name) or (FAULTS[name], "FAILED")
    made = make()
    found = made if isinstance(made, TrajectoryCertificate) else certify_trajectory(made.stored)
    failed = {i.id: i.subject for i in found.items if i.outcome == "fail"}
    return found.status == wanted, f"{name:40s} {found.status:10s} {failed or ''}"


def main() -> int:
    wrong = 0
    for name in [*SOUND, *FAULTS]:
        right, line = judged(name)
        print(line, flush=True)
        wrong += not right
    print(f"{wrong} of {len(SOUND) + len(FAULTS)} certificates are wrong")
    return int(wrong > 0 and "--check" in sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
