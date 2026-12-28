"""The exchange with a co-simulated unit (`docs/design/TX-design.md` section 6).

A part of the plant, the *child*, integrates itself and meets the flowsheet, its *owner*, at fixed
times t_n = t0 + n H, n = 0 .. N - 1. At t_n the child gets the owner's values, advances to t_(n+1)
with them held, and gives its mean flows over the interval. These are the event
`exchange:<instance>`: they are written as parameters of the owner's problem and held to t_(n+1),
the owner's algebraic columns are solved with them and the integrator starts again. t_N is the end
of the horizon and no exchange.

**The exchange is the last group of its instant.** An input's breakpoint and the events there come
first, with their own held solve: a value that the child gets may jump with them, as a controller's
output does with its set point. A breakpoint within 1e-9 H of an exchange is at that exchange, so
`joined` gives it the time t_n: 0.3 is not 3 x 0.1 in double precision, and the child would hold the
values from before the break for the whole interval.

**The child advances once per interval.** A refused step, the location of an event and an event
inside the interval never call it. A run that ends inside an interval has its child ahead of it, at
the last `Exchanged.until`.

**A checkpoint is taken at an exchange, before the child advances** (`stepper`), and has the
SHA-256 of what `export_state` gave then. The run that goes on from it restores the child and makes
that exchange first.

Whoever made the child closes it.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final, Protocol

from openflowsheet.dynamic.ledger import ConnectionTerm, Interface, Ledger
from openflowsheet.dynamic.run_state import RunEndError
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.dynamic.inputs import TimeInput
    from openflowsheet.dynamic.regroup import Regroup
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.spec import DynamicSpec
    from openflowsheet.dynamic.stepper import RunProblem

__all__ = [
    "Child",
    "Deferred",
    "Exchange",
    "Exchanged",
    "Exchanger",
    "Flow",
    "Given",
    "RecordDiffersError",
    "fitted",
    "joined",
    "not_exported",
    "stateless",
    "times_of",
]

#: The part of H within which an instant is that of an exchange, and the horizon N H.
_SAME: Final = 1e-9
#: The most that a run's end repeats of what a child raised, in characters.
_SAID: Final = 200


@dataclass(frozen=True, slots=True)
class Given:
    """What a child gives for an interval: the `mean` of each flow over it, and its outputs at its
    `end`, which are recorded only."""

    mean: Mapping[str, float]
    end: Mapping[str, float]


class Child(Protocol):
    """A unit that integrates itself. `received` has the owner's values by the names of
    `Exchange.received`; the child holds them over the interval. A child is made, then either
    started or restored, and advanced."""

    def start(self, t0: float, received: Mapping[str, float]) -> None: ...

    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
        """From `t` over the length `h`."""

    def export_state(self) -> bytes | None:
        """All that `restore` needs to go on bit for bit; `None` where it cannot be given, also of
        a child that was made and not started. The format is the unit's own: the run compares the
        SHA-256 and reads nothing of it."""

    def restore(self, state: bytes) -> None:
        """Goes on from what `export_state` gave, in place of `start`. The bytes come from the
        files of a job: a format that can run code, as `pickle` does, trusts whoever wrote them."""

    def close(self) -> None: ...


class RecordDiffersError(ValueError):
    """The record that stands in the place of a child (`forced_replay.Recorded`) has another
    exchange: no unit ran, so none has failed."""


class Deferred:
    """The child that `make` gives, made when the run first calls it: a problem that is only bound,
    for a check or for the certificate, makes none. `close` can always be called; what the child
    raises there changes nothing of the run, which is over."""

    def __init__(self, make: Callable[[], Child]) -> None:
        self._make = make
        self._made: Child | None = None

    def _child(self) -> Child:
        if self._made is None:
            self._made = self._make()
        return self._made

    def start(self, t0: float, received: Mapping[str, float]) -> None:
        self._child().start(t0, received)

    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
        return self._child().advance(t, h, received)

    def export_state(self) -> bytes | None:
        return self._child().export_state()

    def restore(self, state: bytes) -> None:
        self._child().restore(state)

    def close(self) -> None:
        made, self._made = self._made, None
        if made is not None:
            with suppress(Exception):
                made.close()


@dataclass(frozen=True, slots=True)
class Flow:
    """The `parameter` of the owner's problem that holds a mean flow, and the owner's `term` that
    receives it."""

    parameter: str
    term: ConnectionTerm


@dataclass(frozen=True)
class Exchange:
    """The exchange of a run with the co-simulated `instance`, every `step` s. `received` has the
    owner's column by the name of what the child gets, `flows` what it gives. `times` are t_0 to
    t_N (`joined`)."""

    instance: str
    step: float
    child: Child
    received: Mapping[str, str]
    flows: Mapping[str, Flow]
    times: tuple[float, ...] = ()

    @property
    def interfaces(self) -> tuple[Interface, ...]:
        return tuple(Interface(self.instance, name, f.term) for name, f in self.flows.items())


@dataclass(frozen=True, slots=True)
class Exchanged:
    """One exchange, at `t`: the values both ways, those of the child for the time to `until`.
    `snapshot`: the SHA-256 of the child's state at `t`, where a checkpoint has it."""

    t: float
    until: float
    received: Mapping[str, float]
    mean: Mapping[str, float]
    end: Mapping[str, float]
    snapshot: str | None = None


def not_exported(instance: str, detail: str | None = None) -> Coded:
    """That the co-simulated `instance` gave no state, so that no checkpoint can have it. `detail`:
    what it raised or gave, where it did not say so itself with `None`."""
    said = {} if detail is None else {"detail": detail}
    return Coded("cosimulation_state_not_exported", {"unit": instance, **said})


def _said(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"[:_SAID]


def stateless(child: Child) -> bool:
    """Whether `child`, which no run has started, says that it cannot export its state."""
    try:
        return child.export_state() is None
    except Exception:
        return False
    finally:
        child.close()


def times_of(t0: float, t_end: float, step: float) -> tuple[float, ...]:
    """t_0 to t_N, the last one `t_end` itself. Each is a product: a sum of steps ends beside the
    horizon, with one exchange too many. Raises `ValueError` where the horizon is not a whole
    number of steps, at least one."""
    length = t_end - t0
    if not (math.isfinite(step) and step > 0.0):
        raise ValueError(f"an exchange step is finite and positive, not {step!r}")
    count = round(length / step)
    if count < 1 or abs(length - count * step) > _SAME * step:
        raise ValueError(f"the horizon of {length!r} s is not a whole number of steps {step!r} s")
    return (*(t0 + n * step for n in range(count)), t_end)


def joined(given: RunProblem, exchange: Exchange) -> RunProblem:
    """`given` with `exchange`, both as `fitted` gives them."""
    spec, own = fitted(given.spec, exchange)
    return replace(given, spec=spec, exchange=own)


def fitted(spec: DynamicSpec, exchange: Exchange) -> tuple[DynamicSpec, Exchange]:
    """`exchange` with its times in the horizon of `spec`, and `spec` with the breakpoints of its
    inputs that are at an exchange at its very time. Raises `ValueError` for a step that does not
    fit the horizon, or two breakpoints of one input at one exchange."""
    step = exchange.step
    times = times_of(spec.horizon.t0, spec.horizon.t_end, step)
    inputs = tuple(_aligned(one, times, step) for one in spec.time_inputs)
    return replace(spec, time_inputs=inputs), replace(exchange, times=times)


def _aligned(given: TimeInput, times: Sequence[float], step: float) -> TimeInput:
    last = len(times) - 2

    def at(t: float) -> float:
        nearest = times[min(max(round((t - times[0]) / step), 0), last)]
        return nearest if abs(t - nearest) <= _SAME * step else t

    found = replace(given, times=tuple(at(t) for t in given.times))
    if found.problem() is not None:
        raise ValueError(f"{given.target}: two breakpoints at one exchange")
    return found


class Exchanger:
    """The exchanges of one run; `made` gets each. A child that raises, or that does not give a
    finite number for each flow and output, ends the run at the exchange:
    `time_step_refused(cosimulated_unit_failed)` or `time_step_refused(exchange_values_invalid)`,
    and a record that differs in a replay `time_step_refused(exchange_differs_from_record)`."""

    def __init__(
        self,
        given: Exchange,
        state: RunState,
        regroup: Regroup,
        ledger: Ledger,
        made: Callable[[Exchanged], None],
    ) -> None:
        self._given, self._state, self._regroup = given, state, regroup
        self._ledger, self._made = ledger, made
        self._until = dict(zip(given.times, given.times[1:], strict=False))
        #: The SHA-256 of the child's state in a checkpoint at the present instant.
        self.snapshot: str | None = None
        #: Whether the groups that happen now are those of an exchange.
        self.exchanging = False

    @property
    def instance(self) -> str:
        return self._given.instance

    def start(self) -> None:
        """The child begins at the opened state, and the first exchange."""
        received = self._received()
        with self._failing():
            self._given.child.start(self._state.t, received)
        self.exchange()

    def resume(self, exported: bytes, sha256: str) -> None:
        """The child goes on from `exported`, the state in the checkpoint at the present instant,
        and the exchange that follows the checkpoint."""
        with self._failing():
            self._given.child.restore(exported)
        self.snapshot = sha256
        self.exchange()

    def exported(self) -> bytes | Coded:
        """The child's state, or the notice that it gives none, raises, or gives something else. A
        run does not need the state to go on, so none of them ends the run."""
        try:
            found: object = self._given.child.export_state()
        except Exception as error:
            return not_exported(self.instance, _said(error))
        if isinstance(found, bytes):
            return found
        return not_exported(self.instance, None if found is None else type(found).__name__[:_SAID])

    def exchange(self) -> None:
        """The exchange at the present instant, whose other groups are done."""
        given, t = self._given, self._state.t
        until, received = self._until[t], self._received()
        with self._failing():
            got = given.child.advance(t, until - t, received)
            mean, end = _numbers(got.mean), _numbers(got.end)
        if mean.keys() != given.flows.keys():
            raise self._ended("exchange_values_invalid", f"mean flows {sorted(given.flows)} needed")
        wrong = [name for name, value in (mean | end).items() if not math.isfinite(value)]
        if wrong:
            raise self._ended("exchange_values_invalid", f"not finite: {', '.join(sorted(wrong))}")
        self._ledger.gave(mean, until - t)
        self._made(Exchanged(t, until, received, mean, end, self.snapshot))
        self.snapshot = None
        values = {flow.parameter: mean[name] for name, flow in given.flows.items()}
        self.exchanging = True
        self._regroup.exchanged(f"exchange:{given.instance}", values)
        self.exchanging = False

    @contextmanager
    def _failing(self) -> Iterator[None]:
        """What the child raises ends the run."""
        try:
            yield
        except RecordDiffersError as error:
            raise self._ended("exchange_differs_from_record", str(error)[:_SAID]) from error
        except Exception as error:
            raise self._ended("cosimulated_unit_failed", _said(error)) from error

    def _ended(self, reason: str, detail: str) -> RunEndError:
        time = f"{self._state.t:.9g}"
        params = {"reason": reason, "time": time, "unit": self._given.instance, "detail": detail}
        return RunEndError(Coded("time_step_refused", params))

    def _received(self) -> dict[str, float]:
        state = self._state
        at = state.problem.variable_ids.index
        return {name: float(state.x[at(column)]) for name, column in self._given.received.items()}


def _numbers(given: Mapping[str, float]) -> dict[str, float]:
    return {str(name): float(value) for name, value in given.items()}
