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

An exception met in lockstep ends it, and the jobs are driven again job by job: the caller sees the
exception that order meets first, or none where the job is never asked for (DECISION SCALE-B-3).
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Sequence

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import PhaseModelEvaluator, PhaseModelValues
from openflowsheet.phase.reuse import ExactEvaluate

__all__ = ["Job", "Steps", "job_results", "prefetched", "run_alone", "run_together"]

type Steps[R] = Generator[NDArray[np.float64], PhaseModelValues, R]
#: A job: its phase model and what starts it.
type Job[R] = tuple[str, Callable[[], Steps[R]]]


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
    face: PhaseModelEvaluator, temperature: float, pressure: float, jobs: Sequence[Job[R]]
) -> list[R]:
    """Every job to its end, round by round; any exception passes through."""
    steps = [start() for _, start in jobs]
    ends: dict[int, R] = {}
    pending = {job: next(asked) for job, asked in enumerate(steps)}
    while pending:
        prefetched(face, temperature, pressure, [(jobs[job][0], n) for job, n in pending.items()])
        for job, n in list(pending.items()):
            values = _ask(face, jobs[job][0], temperature, pressure, n)
            try:
                pending[job] = steps[job].send(values)
            except StopIteration as end:
                ends[job] = end.value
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


def job_results[R](
    face: PhaseModelEvaluator, temperature: float, pressure: float, jobs: Sequence[Job[R]]
) -> Callable[[int], R]:
    """The result of job k: from lockstep where the face allows it, else by running the job when
    asked (module docstring)."""

    def alone(job: int) -> R:
        model, start = jobs[job]
        return run_alone(face, temperature, pressure, model, start())

    if not (isinstance(face, ExactEvaluate) and face.batches):
        return alone
    try:
        return run_together(face, temperature, pressure, jobs).__getitem__
    except Exception:  # noqa: BLE001 - met again job by job, in that order
        return alone
