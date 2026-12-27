"""The certificate of a run in time, class `trajectory` (`docs/design/TX-design.md` section 7).

`certify_trajectory` reads what a run left behind, its stored rows, ledger and events, and evaluates
the model's rows at them again. It shares no formula with the integrator: nothing here comes from
`dynamic/formula.py`, and the problem is bound anew.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.dynamic.regroup import GroupRecord
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.dynamic.trajectory import TrajectoryRow
    from openflowsheet.dynamic.weights import WeightedNorm

__all__ = [
    "CERTIFICATE_FORMAT",
    "CertificateItem",
    "StoredRun",
    "TrajectoryCertificate",
    "certify_trajectory",
]

CERTIFICATE_FORMAT: Final = "openflowsheet-trajectory-certificate-v1"

type Status = Literal["VERIFIED", "UNVERIFIED", "FAILED"]
type Outcome = Literal["pass", "fail", "unsupported"]


@dataclass(frozen=True)
class StoredRun:
    """What a reader has after a run.

    `bind` gives the problem bound anew from the run's documents (`run_problem(bind_dynamic(...))`),
    never the one that the run was made with: its spec has the inputs in time and the horizon, its
    policy the limits. `norm` is the run's options as the tolerances of every column
    (`options.flowsheet_norm`). `rows` are `TrajectoryReader.rows()`. `signature` is the rendered
    signature that the run opened with (`Opening.record.signature`), `groups` are
    `RunResult.groups`, `ledger` is `RunResult.ledger_document()`. `facts` are the notices of the
    run with their times, `state_jump`, `event_in_band` and `dae_index_near_singular` among them:
    the certificate repeats them. `end` is the typed end, `None` at the horizon."""

    bind: Callable[[], RunProblem]
    norm: WeightedNorm
    rows: Sequence[TrajectoryRow]
    signature: Sequence[tuple[str, str, str]]
    groups: Sequence[GroupRecord]
    ledger: Mapping[str, Any]
    facts: Sequence[tuple[float, Coded]] = ()
    end: Coded | None = None


@dataclass(frozen=True, slots=True)
class CertificateItem:
    """One check: `algebraic_rows`, `phase_sets`, `start_steps`, `ledger_closure`, `holdups` or
    `balance_rows`. `value` is the worst one over what it may be, so `limit` is the item's;
    `subject` names the column, row or point it belongs to and `t` its instant. `checked` counts
    what was read; an item with nothing to read passes with 0. `reason` is given where the
    outcome is `unsupported`."""

    id: str
    outcome: Outcome
    value: float | None = None
    limit: float | None = None
    subject: str | None = None
    t: float | None = None
    checked: int = 0
    reason: str | None = None

    def as_document(self) -> dict[str, Any]:
        members = ("id", "outcome", "value", "limit", "subject", "t", "checked", "reason")
        return {name: getattr(self, name) for name in members}


@dataclass(frozen=True)
class TrajectoryCertificate:
    """`UNVERIFIED`: an item could not be done. `statements` are the words that every certificate
    has. `floored`: the ledger columns that were judged on the floor of their size. `defects`: per
    balance column the signed defects of item 4 over a, summed over the steps, a figure without a
    limit. `facts` repeat the run's record."""

    status: Status
    items: tuple[CertificateItem, ...]
    limitations: tuple[Coded, ...]
    statements: tuple[str, ...]
    floored: tuple[str, ...] = ()
    defects: Mapping[str, float] | None = None
    facts: tuple[tuple[float, Coded], ...] = ()

    @property
    def clean(self) -> bool:
        """`VERIFIED` without a limitation."""
        return self.status == "VERIFIED" and not self.limitations

    def as_document(self) -> dict[str, Any]:
        return {
            "certificate_format": CERTIFICATE_FORMAT,
            "certificate_class": "trajectory",
            "status": self.status,
            "items": [item.as_document() for item in self.items],
            "limitations": [coded.as_document() for coded in self.limitations],
            "statements": list(self.statements),
            "floored": list(self.floored),
            "defects": dict(self.defects or {}),
            "facts": [{"t": t, **coded.as_document()} for t, coded in self.facts],
        }


def certify_trajectory(record: StoredRun) -> TrajectoryCertificate:
    """The certificate of `record`. A stored run that does not hold is a `FAILED` certificate, not
    an exception. Not built yet: `UNVERIFIED`, with every item unsupported."""
    reason = "not_built"
    names = ("algebraic_rows", "phase_sets", "start_steps", "ledger_closure", "holdups")
    items = tuple(
        CertificateItem(n, "unsupported", reason=reason) for n in (*names, "balance_rows")
    )
    limitation = Coded("not_rechecked", {"subject": "trajectory", "reason": reason})
    return TrajectoryCertificate("UNVERIFIED", items, (limitation,), (), facts=tuple(record.facts))
