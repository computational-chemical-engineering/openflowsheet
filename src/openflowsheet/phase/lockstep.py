"""The trial jobs of one stability test in lockstep (`docs/design/D08-scale.md` §5.2).

A job is a generator (`Steps`): it yields the amounts W (C,) it wants evaluated, receives the
face's one-point answer there and returns its result. One arithmetic, two drivers:

- **job by job** (`run_alone`): each job to its end when its result is asked for, so a job never
  asked for makes no call. Every face without a batch declaration, and every face without an exact
  store (`exact_reuse_disabled()`), is driven this way.
- **lockstep** (`run_together`): each round prefetches the amounts all pending jobs want
  (`ExactEvaluate.prefetch`, one batched call), then every job, in the order given, makes its
  ordinary one-point call and advances. It needs a face whose class declares `batch_exact = True`,
  so each job receives the bits it would receive alone.

A job's exception is kept with the job and raised when its result is asked for, so the caller's
order of asking decides which one it sees, as job by job.
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Sequence
from typing import Never

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import PhaseModelEvaluator, PhaseModelValues
from openflowsheet.phase.reuse import ExactEvaluate

__all__ = ["Steps", "job_results", "prefetched", "run_alone", "run_together"]

type Steps[R] = Generator[NDArray[np.float64], PhaseModelValues, R]


def _ask(
    face: PhaseModelEvaluator, model: str, temperature: float, pressure: float, n: object
) -> PhaseModelValues:
    return face.evaluate(
        model, np.array([temperature]), np.array([pressure]), np.asarray(n, dtype=float)[None]
    )


def run_alone[R](
    face: PhaseModelEvaluator, temperature: float, pressure: float, model: str, steps: Steps[R]
) -> R:
    """One job to its end; an exception of the face or of the job passes through."""
    n = next(steps)
    while True:
        values = _ask(face, model, temperature, pressure, n)
        try:
            n = steps.send(values)
        except StopIteration as end:
            result: R = end.value
            return result


def run_together[R](
    face: ExactEvaluate,
    temperature: float,
    pressure: float,
    jobs: Sequence[tuple[str, Steps[R]]],
) -> list[Callable[[], R]]:
    """Every job (its model and steps) to its end, round by round; per job, what gives its result
    or raises its exception."""
    ends: dict[int, Callable[[], R]] = {}
    pending = {job: next(steps) for job, (_, steps) in enumerate(jobs)}
    while pending:
        prefetched(face, temperature, pressure, [(jobs[job][0], n) for job, n in pending.items()])
        for job, n in list(pending.items()):
            model, steps = jobs[job]
            try:
                pending[job] = steps.send(_ask(face, model, temperature, pressure, n))
            except StopIteration as end:
                ends[job] = _given(end.value)
            except Exception as error:  # noqa: BLE001 - raised when the job's result is asked for
                ends[job] = _raising(error)
            if job in ends:
                del pending[job]
    return [ends[job] for job in range(len(jobs))]


def prefetched(
    face: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    wanted: Sequence[tuple[str, NDArray[np.float64]]],
) -> None:
    """The (model, amounts) that one-point calls at (T, P) are about to ask for, answered by one
    batched call per model where the face allows it; else nothing."""
    if isinstance(face, ExactEvaluate) and face.batches:
        for model in dict.fromkeys(name for name, _ in wanted):
            amounts = [n for name, n in wanted if name == model]
            face.prefetch(model, temperature, pressure, amounts)


def _given[R](value: R) -> Callable[[], R]:
    return lambda: value


def _raising(error: Exception) -> Callable[[], Never]:
    def ask() -> Never:
        raise error

    return ask


def job_results[R](
    face: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    jobs: Sequence[tuple[str, Steps[R]]],
) -> Callable[[int], R]:
    """The result of job k (once per job): from lockstep where the face allows it, else by running
    the job when asked (module docstring)."""
    if isinstance(face, ExactEvaluate) and face.batches:
        ends = run_together(face, temperature, pressure, jobs)
        return lambda job: ends[job]()
    return lambda job: run_alone(face, temperature, pressure, *jobs[job])
