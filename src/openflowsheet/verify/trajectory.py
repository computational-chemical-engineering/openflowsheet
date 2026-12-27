"""The certificate of a run in time, class `trajectory` (`docs/design/TX-design.md` section 7).

`certify_trajectory` reads what a run left behind, its stored rows, ledger and events, and evaluates
the model's rows at them again. It shares no formula with the integrator: nothing here comes from
`dynamic/formula.py`, and the problem is bound anew.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np

from openflowsheet.registry.tokens import Coded
from openflowsheet.verify.trajectory_checks import Checks, Outcome, Worst

if TYPE_CHECKING:
    from openflowsheet.dynamic.regroup import GroupRecord
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.dynamic.trajectory import TrajectoryRow
    from openflowsheet.dynamic.weights import WeightedNorm

__all__ = [
    "CERTIFICATE_FORMAT",
    "NOT_RECHECKED",
    "STATEMENTS",
    "CertificateItem",
    "StoredRun",
    "TrajectoryCertificate",
    "certify_trajectory",
]

CERTIFICATE_FORMAT: Final = "openflowsheet-trajectory-certificate-v1"

type Status = Literal["VERIFIED", "UNVERIFIED", "FAILED"]

#: Item 3: a closure and a change of a holdup, over what is held and what passed.
_CLOSED: Final = 1e-10
_NEAR_SINGULAR: Final = "dae_index_near_singular"
#: What a run's record cannot be judged without.
_NOT_STORED: Final = "steps_not_stored"

#: The typed ends that an event gives, whose step it ended.
_AT_AN_EVENT: Final = frozenset(
    {
        "outlet_flow_reversal",
        "event_chattering",
        "simultaneous_event_conflict",
        "discrete_state_not_adjacent",
        "holdup_dormancy_unsupported",
        "reinitialisation_failed",
        "dae_index_unsupported",
    }
)

#: What every certificate says (S9 of the design).
STATEMENTS: Final = (
    "The local error of each step was controlled at the relative tolerance {rtol:g}. The global "
    "error in time is not bounded.",
    "The algebraic rows were checked at the start, after each event and at the end, not at every "
    "step.",
    "An event that comes and goes inside one step is not seen; the option h_max limits the step.",
    "States between the accepted steps are interpolated and were not checked.",
)
NOT_RECHECKED: Final = "Whether the balances hold from step to step in time was not checked."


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
    the certificate repeats them. `end` is the typed end, `None` at the horizon.

    Of a run that went on from a checkpoint, `begun` counts the `rows` up to that state, which
    another job made, `checkpoint` is its body, and `signature` and `groups` are those from there
    on. The events before it are not known here, so the certificate covers the rows from the last
    restart before it, and says so (`not_rechecked(rows_before_checkpoint, resumed)`) where that is
    not the start."""

    bind: Callable[[], RunProblem]
    norm: WeightedNorm
    rows: Sequence[TrajectoryRow]
    signature: Sequence[tuple[str, str, str]]
    groups: Sequence[GroupRecord]
    ledger: Mapping[str, Any]
    facts: Sequence[tuple[float, Coded]] = ()
    end: Coded | None = None
    begun: int = 0
    checkpoint: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class CertificateItem:
    """One check: `algebraic_rows`, `phase_sets`, `start_steps`, `ledger_closure`, `holdups` or
    `balance_rows`. `value` is the worst one over what it may be, so `limit` is the item's;
    `subject` names the column, row or point it belongs to and `t` its instant. `checked` counts
    what was read; an item with nothing to read passes with 0. `reason` is given where the
    outcome is `unsupported`. A failed item without a value met what has none: a step without the
    rows before it, or a state at which a row does not evaluate."""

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
    limit, `None` where a step has none. `facts` repeat the run's record."""

    status: Status
    items: tuple[CertificateItem, ...]
    limitations: tuple[Coded, ...]
    statements: tuple[str, ...]
    floored: tuple[str, ...] = ()
    defects: Mapping[str, float | None] | None = None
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
    an exception."""
    given = record.bind()
    policy: Any = given.policy
    numbers = getattr(policy, "certificate", None)
    sizes = np.asarray(record.norm.atol / record.norm.rtol, dtype=np.float64)
    checks = Checks(given, sizes, 1e-9 if numbers is None else numbers.balance_row)
    stored = given.spec.horizon.interval is None
    ended = record.end is not None
    by_event = record.end is not None and record.end.code in _AT_AN_EVENT
    first = _covered(record)
    if record.checkpoint is not None:
        checks.from_checkpoint(record.checkpoint)
    if first:
        checks.left_out.append(("rows_before_checkpoint", "resumed"))
    checks.run(
        record.rows[first:], record.groups, record.signature, stored, ended, by_event, first > 0
    )
    ledger, floored = _ledger(record, dict(zip(given.problem.variable_ids, sizes, strict=True)))
    found = {**checks.found, **ledger}
    limitations = [Coded("not_rechecked", {"subject": s, "reason": r}) for s, r in checks.left_out]
    items = tuple(_item(name, worst) for name, worst in found.items())
    if not stored:
        reason = Coded("not_rechecked", {"subject": "balance_rows", "reason": _NOT_STORED})
        limitations.append(reason)
        items = tuple(
            CertificateItem(i.id, "unsupported", reason=_NOT_STORED)
            if i.id in ("balance_rows", "start_steps")
            else i
            for i in items
        )
    near = {coded.code: coded for _, coded in record.facts if coded.code == _NEAR_SINGULAR}
    statements = [line.format(rtol=record.norm.rtol) for line in STATEMENTS]
    return TrajectoryCertificate(
        _status(items, bool(limitations)),
        items,
        (*limitations, *near.values()),
        tuple(statements if stored else [*statements, NOT_RECHECKED]),
        floored,
        {name: _finite(v) for name, v in checks.defects.items()} if stored else None,
        tuple(record.facts),
    )


def _covered(record: StoredRun) -> int:
    """The first row that is judged: the start, or the last restart at or before the checkpoint."""
    before = range(record.begun - 1, 0, -1)
    return next((k for k in before if not record.rows[k].order and not record.rows[k].s), 0)


def _item(name: str, worst: Worst) -> CertificateItem:
    outcome: Outcome = "pass" if worst.holds else "fail"
    value = _finite(worst.value)
    return CertificateItem(name, outcome, value, worst.limit, worst.subject, worst.t, worst.checked)


def _finite(value: float) -> float | None:
    """`value`, or `None`: a document has no infinity."""
    return value if isfinite(value) else None


def _status(items: Sequence[CertificateItem], left_out: bool) -> Status:
    outcomes = {item.outcome for item in items}
    if "fail" in outcomes:
        return "FAILED"
    return "UNVERIFIED" if left_out or "unsupported" in outcomes else "VERIFIED"


def _ledger(
    record: StoredRun, sizes: Mapping[str, float]
) -> tuple[dict[str, Worst], tuple[str, ...]]:
    """Item 3: the ledger's closure from its own members, and its holdups against the rows. The
    second member are the columns judged on the floor of their size."""
    closure, holdups, floored = Worst(_CLOSED), Worst(_CLOSED), []
    first, last = record.rows[0], record.rows[-1]
    names = {name: k for k, name in enumerate(sizes)}
    for entry in record.ledger["balances"]:
        column, booked = entry["column"], entry["net_inflow"] + entry["sources"]
        before, after = (float(row.x[names[column]]) for row in (first, last))
        gross = abs(entry["start"]) + abs(entry["end"]) + entry["throughput"]
        if gross < sizes[column]:
            floored.append(column)
        gross = max(gross, sizes[column]) or 1.0
        missed = abs((entry["end"] - entry["start"]) - booked) / gross
        closure.see(max(missed, entry.get("closure_worst", 0.0)), column, last.t)
        apart = max(abs(before - entry["start"]), abs(after - entry["end"]))
        holdups.see(max(apart, abs((after - before) - booked)) / gross, column, last.t)
    return {"ledger_closure": closure, "holdups": holdups}, tuple(floored)
