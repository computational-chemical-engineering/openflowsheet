"""The verifier's own reading of a signal's parameter sink (ADR 0065 D10; F6 review M3).

A signal `<c>` into a unit's parameter p makes the unit's rows read x[`<c>~s`] in place of p. The
compiler does so in one place (`units_v2.signals.sunk`), which the verifier's fresh compile shares.
So a run with a parameter sink is compiled once more, on a fresh material model, with no parameter
sunk and each such parameter a constant of value x[`<c>~s`] (`pins`, the connections as written).
At `x` the two compiles state the same equations: one row `sink.<c>` (category `specification`) per
parameter sink, in document order, compares the residuals of the rows of the unit `<c>` sinks into,
and of the units no signal sinks into, each at its own tolerance. Its value and tolerance are those
of the row with the largest difference in tolerances, named by its reason. A run without a
parameter sink has no row and no second compile.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any, Final

from openflowsheet.material.vid import VariableId
from openflowsheet.verify import CheckResult, evaluated, unsupported

__all__ = ["Pin", "pins", "sink_checks"]

CATEGORY: Final = "specification"
#: A connection's (parameter id `<U>~p[<name>]`, value to hold it at).
Pin = tuple[str, float]


def _into_parameters(signals: Sequence[Mapping[str, Any]]) -> dict[str, tuple[str, str]]:
    """Each parameter sink's (instance, parameter name) by connection id, in document order."""
    return {
        c["id"]: (c["to"]["instance"], c["to"]["parameter"])
        for c in signals
        if "parameter" in c["to"]
    }


def pins(signals: Sequence[Mapping[str, Any]], at: Mapping[str, float]) -> dict[str, Pin]:
    """Each parameter sink's pin at the state `at`, by connection id."""
    return {
        connection: (
            VariableId(tuple(instance.split("/")), "p", (name,)).render(),
            at[f"{connection}~s"],
        )
        for connection, (instance, name) in _into_parameters(signals).items()
    }


def _check(
    connection: str,
    rows: Sequence[str],
    sunk: Mapping[str, float],
    pinned: Mapping[str, float],
    tolerance: Mapping[str, float],
) -> CheckResult:
    """The row `sink.<connection>` on the compared `rows` (module docstring)."""
    check_id, subject = f"sink.{connection}", f"{connection}~s"
    if not rows or any(row not in pinned for row in rows):
        reason = f"sink_rows_missing({connection})"
        return unsupported(id=check_id, category=CATEGORY, subject=subject, reason=reason)
    worst, share = rows[0], 0.0
    for row in rows:
        found = abs(sunk[row] - pinned[row]) / tolerance[row]
        if not found <= share:
            worst, share = row, found
            if found != found:
                break
    check = evaluated(
        id=check_id,
        category=CATEGORY,
        subject=subject,
        value=sunk[worst] - pinned[worst],
        tolerance=tolerance[worst],
    )
    return replace(check, reason=f"row {worst}")


def sink_checks(
    signals: Sequence[Mapping[str, Any]],
    sunk: Mapping[str, float],
    pinned: Mapping[str, float] | None,
    tolerance: Mapping[str, float],
) -> list[CheckResult]:
    """One row per parameter sink (module docstring): `sunk` the fresh residual at `x` by row id,
    `pinned` the second compile's (`None` when it gave none: `sink_unread(<c>)`)."""
    sinks = _into_parameters(signals)
    checks = []
    for connection, (instance, _) in sinks.items():
        if pinned is None:
            reason = f"sink_unread({connection})"
            checks.append(
                unsupported(
                    id=f"sink.{connection}",
                    category=CATEGORY,
                    subject=f"{connection}~s",
                    reason=reason,
                )
            )
            continue
        others = tuple(f"{other}." for other, _ in sinks.values() if other != instance)
        rows = [row for row in sunk if not row.startswith(others)]
        checks.append(_check(connection, rows, sunk, pinned, tolerance))
    return checks
