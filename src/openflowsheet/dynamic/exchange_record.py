"""The exchange record of a run with a co-simulated unit (ADR 0067 D10;
`schemas/exchange-record.schema.json`): the communication points and the values both ways.

`ExchangeLog` collects the exchanges as the run makes them (`stepper.Along.on_exchange`), `document`
is what the job stores. The certificate takes the child's values from that document and nowhere
else, with a reader of its own (`verify.trajectory_exchanges`). It has nothing of the
job that made it.

`snapshot` has the SHA-256 of the child's state at the exchange where a checkpoint was taken there,
and is `null` elsewhere: a child's state may be dear to export.

At a checkpoint only the exchanges since the last one are written, a `part` with the number and the
SHA-256 of the part before it (`previous`). So a checkpoint that pins its newest part pins them all,
and what is written grows with the number of exchanges and not with its square.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from openflowsheet.dynamic.exchange import Exchange, Exchanged

__all__ = ["EXCHANGE_FORMAT", "HOLD", "SCHEMA", "ExchangeLog", "exchanges_in"]

EXCHANGE_FORMAT: Final = "openflowsheet-exchange-record-v1"
SCHEMA: Final = "exchange-record.schema.json"
#: Both sides hold what they got from one exchange to the next.
HOLD: Final = "zero_order"


@dataclass
class ExchangeLog:
    """The exchanges of a run with `exchange`, in order. A resumed run's begin with those before
    its checkpoint."""

    exchange: Exchange
    made: list[Exchanged] = field(default_factory=list)

    def document(self, first: int = 0) -> dict[str, Any]:
        """Of the exchanges from the number `first` on."""
        given = self.exchange
        return {
            "exchange_format": EXCHANGE_FORMAT,
            "unit": given.instance,
            "step": given.step,
            "hold": HOLD,
            "received": dict(given.received),
            "flows": {name: flow.parameter for name, flow in given.flows.items()},
            "exchanges": [
                {
                    "t": one.t,
                    "until": one.until,
                    "received": dict(one.received),
                    "mean": dict(one.mean),
                    "end": dict(one.end),
                    "snapshot": None if one.snapshot is None else {"sha256": one.snapshot},
                }
                for one in self.made[first:]
            ],
        }


def exchanges_in(document: Mapping[str, Any]) -> list[Exchanged]:
    """The exchanges of a record or of a part of one."""

    def numbers(given: Mapping[str, Any]) -> dict[str, float]:
        return {name: float(value) for name, value in given.items()}

    return [
        Exchanged(
            float(one["t"]),
            float(one["until"]),
            numbers(one["received"]),
            numbers(one["mean"]),
            numbers(one["end"]),
            None if one["snapshot"] is None else one["snapshot"]["sha256"],
        )
        for one in document["exchanges"]
    ]
