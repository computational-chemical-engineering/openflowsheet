"""What the certificate of a run in time reads of its exchanges with a co-simulated unit
(`docs/design/TX-design.md` section 6; ADR 0083 D8).

The values come from the stored exchange record. `Exchanges.groups` puts what the child gave into
the groups of the run, so that the rows are evaluated with it. Two items are added:

- `exchanges`: the record is that of the problem's exchange, each one is at its time, none is left
  out, and what the child got is what the stored state has;
- `interface_closure`: what the record says was given up to the run's last state, over what the
  owner received by its ledger (TX-A14). A run that ends between two exchanges has received a part
  of the last interval.

Neither says that the child lost what it gave. Its inside is not checked and the error of the
exchange is not controlled, so the limitations are there always.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.registry.tokens import Coded
from openflowsheet.verify.trajectory_checks import Worst
from openflowsheet.verify.trajectory_steps import starts_again

if TYPE_CHECKING:
    from openflowsheet.dynamic.exchange import Exchange
    from openflowsheet.dynamic.trajectory import TrajectoryRow
    from openflowsheet.verify.trajectory_steps import Group

__all__ = ["CLOSURE", "exchanges_of"]

#: TX-A14.
CLOSURE: Final = 1e-12
#: What the document says of the values between two exchanges.
HOLD: Final = "zero_order"
_SYSTEM: Final = (
    "The unit {unit} integrated itself and exchanged values with the flowsheet every {step:g} s. "
    "Each side held the other's values in between. The result is the solution of this co-simulated "
    "system, not of the coupled equations."
)
_INTERFACE: Final = (
    "What the flowsheet received from {unit} was compared with what the unit says it gave. Only "
    "the unit knows what it lost, so this does not verify the interface."
)
_AHEAD: Final = "The run ended between two exchanges: {unit} is at t = {until:g} s, ahead of it."


@dataclass(frozen=True)
class _Written:
    """The group of an exchange with what the child gave as its event's writes."""

    t: float
    events: Sequence[tuple[str, tuple[tuple[str, float], ...]]]
    changes: Sequence[tuple[str, str, str, str]]
    breakpoint: bool = False
    located: bool = False
    recorded: bool = False
    exchanged: bool = True


@dataclass(frozen=True, slots=True)
class _Entry:
    """One exchange of the stored record."""

    t: float
    until: float
    received: Mapping[str, float]
    mean: Mapping[str, float]


def _entries(record: Mapping[str, Any]) -> list[_Entry]:
    names = ("t", "until", "received", "mean")
    return [_Entry(*(entry[name] for name in names)) for entry in record["exchanges"]]


class NoExchanges:
    """A run without a co-simulated unit: nothing changes."""

    limitations: Sequence[Coded] = ()

    def groups(self, groups: Sequence[Group]) -> Sequence[Group]:
        return groups

    def found(
        self,
        rows: Sequence[TrajectoryRow],
        groups: Sequence[Group],
        names: Sequence[str],
        ledger: Mapping[str, Any],
    ) -> dict[str, Worst]:
        return {}

    def statements(self, last: float) -> list[str]:
        return []


class Exchanges(NoExchanges):
    """Of the bound `exchange` and the stored `record`, `None` where a job wrote none."""

    def __init__(self, exchange: Exchange, record: Mapping[str, Any] | None) -> None:
        self._exchange, self._record = exchange, record
        self._made: list[_Entry] = [] if record is None else _entries(record)
        unit, step = exchange.instance, f"{exchange.step:g}"
        self.limitations = (
            Coded("not_rechecked", {"subject": unit, "reason": "cosimulated_interior"}),
            Coded("splitting_error_uncontrolled", {"unit": unit, "step": step, "hold": HOLD}),
        )

    def groups(self, groups: Sequence[Group]) -> list[Group]:
        """`groups` with the record's values in those of the exchanges."""
        found: list[Group] = []
        made, flows = iter(self._made), self._exchange.flows.items()
        for group in groups:
            one = next(made, None) if group.exchanged else None
            if one is not None:
                writes = tuple((f.parameter, one.mean[name]) for name, f in flows)
                event = f"exchange:{self._exchange.instance}"
                group = _Written(group.t, ((event, writes),), group.changes)
            found.append(group)
        return found

    def found(
        self,
        rows: Sequence[TrajectoryRow],
        groups: Sequence[Group],
        names: Sequence[str],
        ledger: Mapping[str, Any],
    ) -> dict[str, Worst]:
        """The two items (module docstring); `names` are the columns of `rows`."""
        exchanges, closure, last = Worst(0.0), Worst(CLOSURE), rows[-1].t
        for wrong, subject, t in self._compared(rows, groups, names):
            exchanges.see(1.0 if wrong else 0.0, subject, t)
        stated = {(entry["unit"], entry["flow"]): entry for entry in ledger.get("interfaces", ())}
        for name in self._exchange.flows:
            entry = stated.get((self._exchange.instance, name))
            closure.see(
                float("inf") if entry is None else self._apart(name, entry, last), name, last
            )
        return {"exchanges": exchanges, "interface_closure": closure}

    def _apart(self, flow: str, entry: Mapping[str, float], last: float) -> float:
        """How far the ledger is from the record, over the sizes of what was given."""
        given = [(one.mean[flow], one.t, one.until) for one in self._made]
        gross = sum(abs(mean) * (until - t) for mean, t, until in given) or 1.0
        whole = sum(mean * (until - t) for mean, t, until in given)
        passed = sum(mean * (min(until, last) - t) for mean, t, until in given)
        return max(abs(whole - entry["given"]), abs(passed - entry["received"])) / gross

    def _compared(
        self, rows: Sequence[TrajectoryRow], groups: Sequence[Group], names: Sequence[str]
    ) -> Iterator[tuple[bool, str, float]]:
        """(wrong, what, when) of everything that is compared."""
        own, record, start = self._exchange, self._record or {}, rows[0].t
        flows = {name: flow.parameter for name, flow in own.flows.items()}
        same = {"unit": own.instance, "step": own.step, "hold": HOLD, "flows": flows}
        same["received"] = dict(own.received)
        yield any(record.get(name) != value for name, value in same.items()), "record", start
        times = [group.t for group in groups if group.exchanged]
        yield times != [one.t for one in self._made], "record", start
        due = [t for t in own.times[:-1] if t < rows[-1].t]
        yield len(self._made) < len(due), "times", rows[-1].t
        for one, t, until in zip(self._made, own.times, own.times[1:], strict=False):
            yield (one.t, one.until) != (t, until), "times", one.t
        for one, row in zip(self._made, _before(rows, groups), strict=False):
            if row.t != one.t:  # a record at intervals does not have it
                continue
            for name, column in own.received.items():
                yield one.received.get(name) != float(row.x[names.index(column)]), name, one.t

    def statements(self, last: float) -> list[str]:
        """Of a run whose last state is at `last`."""
        unit, until = self._exchange.instance, self._made[-1].until if self._made else last
        found = [_SYSTEM.format(unit=unit, step=self._exchange.step), _INTERFACE.format(unit=unit)]
        return found + ([_AHEAD.format(unit=unit, until=until)] if until > last else [])


def exchanges_of(exchange: Exchange | None, record: Mapping[str, Any] | None) -> NoExchanges:
    """What the certificate reads of the exchanges of a run."""
    return NoExchanges() if exchange is None else Exchanges(exchange, record)


def _before(rows: Sequence[TrajectoryRow], groups: Sequence[Group]) -> list[TrajectoryRow]:
    """The stored row before the restart of each exchange."""
    restarts = [k for k, row in enumerate(rows) if k and not row.order and not row.s]
    again = [group for group in groups if starts_again(group)]
    pairs = zip(restarts, again, strict=False)
    return [rows[k - 1] for k, group in pairs if group.exchanged]
