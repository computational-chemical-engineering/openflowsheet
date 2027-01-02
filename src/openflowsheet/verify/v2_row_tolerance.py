"""The verifier's reading of a row's own residual tolerance (`RowSpecV2.tolerance`; ADR 0084 D6;
review X27-R1, M1 and ruling 3): the tolerance it is handed is the fresh compile's, and one above
its kind's is said in the certificate. A flowsheet without such a row gets nothing from here."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from openflowsheet.units_v2.compile import CompiledUnitsV2, row_id
from openflowsheet.verify import CheckResult, Limitation

__all__ = ["compared_tolerances", "raised_tolerances"]


def compared_tolerances(
    checks: Sequence[CheckResult],
    compiled: CompiledUnitsV2,
    handed: Mapping[str, float],
    kind: Mapping[str, float],
) -> list[CheckResult]:
    """`checks` (check (1)'s), with the check of each row whose `handed` tolerance is not the fresh
    compile's (the row's own, else its kind's) failed: `row_tolerance_differs`."""
    wrong: dict[str, str] = {}
    for row, spec in compiled.rows.items():
        expected = kind[row] if spec.tolerance is None else spec.tolerance
        if handed[row] != expected:
            wrong[row] = f"row_tolerance_differs({handed[row]!r}, {expected!r})"
    kept = [check for check in checks if check.id.removeprefix("residual.") not in wrong]
    return kept + [
        CheckResult(
            id=f"residual.{row}", category="residual", subject=row, result="fail", reason=reason
        )
        for row, reason in wrong.items()
    ]


def raised_tolerances(
    compiled: CompiledUnitsV2, handed: Mapping[str, float], kind: Mapping[str, float]
) -> list[Limitation]:
    """`row_tolerance_raised` of each unit and quantity kind with a row above its kind's tolerance,
    with the largest such tolerance and the kind's."""
    found: list[Limitation] = []
    for declared in compiled.declarations:
        largest: dict[str, tuple[float, float]] = {}
        for row in (row_id(declared.instance, name) for name in declared.rows):
            quantity = compiled.rows[row].quantity_kind
            if handed[row] > max(kind[row], largest.get(quantity, (0.0, 0.0))[0]):
                largest[quantity] = (handed[row], kind[row])
        found += [
            Limitation(
                "row_tolerance_raised",
                {
                    "unit": declared.instance,
                    "quantity": quantity,
                    "tolerance": own,
                    "kind_tolerance": limit,
                },
            )
            for quantity, (own, limit) in largest.items()
        ]
    return found
