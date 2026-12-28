"""The exchange record of a run with a co-simulated unit (ADR 0067 D10;
`schemas/exchange-record.schema.json`): the communication points and the values both ways.

`ExchangeLog` collects the exchanges as the run makes them (`stepper.Along.on_exchange`), `document`
is what the job stores, and `exchanges_in` reads that back for the certificate, which takes the
child's values from nowhere else. The document has nothing of the job that made it.

`snapshot_sha256` is the place of the child's state at the exchange. It is `null` until a run with a
child has checkpoints (TX-WO8c).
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
    """The exchanges of a run with `exchange`, in order."""

    exchange: Exchange
    made: list[Exchanged] = field(default_factory=list)

    def document(self) -> dict[str, Any]:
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
                    "snapshot_sha256": None,
                }
                for one in self.made
            ],
        }


def exchanges_in(document: Mapping[str, Any]) -> list[Exchanged]:
    members = ("t", "until", "received", "mean", "end")
    return [Exchanged(*(entry[name] for name in members)) for entry in document["exchanges"]]
