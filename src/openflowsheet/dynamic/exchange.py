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

Whoever made the child closes it.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final, Protocol

from openflowsheet.dynamic.ledger import ConnectionTerm, Interface, Ledger

if TYPE_CHECKING:
    from openflowsheet.dynamic.inputs import TimeInput
    from openflowsheet.dynamic.regroup import Regroup
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.stepper import RunProblem

__all__ = ["Child", "Exchange", "Exchanged", "Exchanger", "Flow", "Given", "joined", "times_of"]

#: The part of H within which an instant is that of an exchange, and the horizon N H.
_SAME: Final = 1e-9


@dataclass(frozen=True, slots=True)
class Given:
    """What a child gives for an interval: the `mean` of each flow over it, and its outputs at its
    `end`, which are recorded only."""

    mean: Mapping[str, float]
    end: Mapping[str, float]


class Child(Protocol):
    """A unit that integrates itself. `received` has the owner's values by the names of
    `Exchange.received`; the child holds them over the interval."""

    def start(self, t0: float, received: Mapping[str, float]) -> None: ...

    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
        """From `t` over the length `h`."""

    def export_state(self) -> bytes | None:
        """All that `restore` needs to go on bit for bit; `None` where it cannot be given."""

    def restore(self, state: bytes) -> None: ...

    def close(self) -> None: ...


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
    """One exchange, at `t`: the values both ways, those of the child for the time to `until`."""

    t: float
    until: float
    received: Mapping[str, float]
    mean: Mapping[str, float]
    end: Mapping[str, float]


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
    """`given` with `exchange`, and with the breakpoints of its inputs that are at an exchange at
    its very time. Raises `ValueError` for a step that does not fit the horizon, or two breakpoints
    of one input at one exchange."""
    spec, step = given.spec, exchange.step
    times = times_of(spec.horizon.t0, spec.horizon.t_end, step)
    inputs = tuple(_aligned(one, times, step) for one in spec.time_inputs)
    spec = replace(spec, time_inputs=inputs)
    return replace(given, spec=spec, exchange=replace(exchange, times=times))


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
    """The exchanges of one run, each added to `made`."""

    def __init__(
        self,
        given: Exchange,
        state: RunState,
        regroup: Regroup,
        ledger: Ledger,
        made: list[Exchanged],
    ) -> None:
        self._given, self._state, self._regroup = given, state, regroup
        self._ledger, self._made = ledger, made
        self._until = dict(zip(given.times, given.times[1:], strict=False))

    def start(self) -> None:
        """The child begins at the opened state, and the first exchange."""
        self._given.child.start(self._state.t, self._received())
        self.exchange()

    def exchange(self) -> None:
        """The exchange at the present instant, whose other groups are done."""
        given, t = self._given, self._state.t
        until, received = self._until[t], self._received()
        got = given.child.advance(t, until - t, received)
        mean = {name: float(value) for name, value in got.mean.items()}
        if mean.keys() != given.flows.keys() or not all(map(math.isfinite, mean.values())):
            wanted = sorted(given.flows)
            raise ValueError(f"{given.instance}: finite mean flows {wanted} needed, not {mean}")
        self._ledger.gave(mean, until - t)
        self._made.append(Exchanged(t, until, received, mean, dict(got.end)))
        values = {flow.parameter: mean[name] for name, flow in given.flows.items()}
        self._regroup.exchanged(f"exchange:{given.instance}", values)

    def _received(self) -> dict[str, float]:
        state = self._state
        at = state.problem.variable_ids.index
        return {name: float(state.x[at(column)]) for name, column in self._given.received.items()}
