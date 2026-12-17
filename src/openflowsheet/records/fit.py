"""The fit of a component record's ideal-gas heat capacity to a table (X11 registration 1.3; ADR
0061 Amendment 1): the table format, its normalisation and identity, the exact fit, the stored
coefficients and statistics, and the record build.

The fit is exact: θ_i = T_i / 1000 and R = 8.31446261815324 J/(mol K) are taken as exact
rationals, the unweighted least-squares minimiser of Σ_i (c_p,i / R − Σ_k b_k θ_i^k)² is solved
on `fractions.Fraction`, and each stored coefficient is one correctly rounded binary64 (after an
optional half-even decimal rounding). The same table therefore gives the same bits, and the same
record SHA, on every IEEE-754 platform (registration 1.3, 4, 5).

`fit_record` returns a `RecordOutcome`, as `identity.identify` does: a refusal of the catalogue
(`fit_form_unsupported`, `fit_table_invalid`, `fit_data_insufficient`, ADR 0060's
`reserved_namespace(legacy)` for a legacy base) or D7's errors on the result in `errors`, with
no record. A request defect the caller reports as `invalid_request` raises `FitRequestError`
(DECISION X11-WO1-1). Storing the record (D8) and the base lookup are the operation's.
"""

from __future__ import annotations

import math
import unicodedata
from collections.abc import Mapping, Sequence
from fractions import Fraction
from typing import TYPE_CHECKING, Any, Final

from openflowsheet import __version__
from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.records.identity import identify
from openflowsheet.records.model import (
    CORE_PROPERTIES,
    VOLATILE,
    RecordOutcome,
    pointer,
    record_schema,
)
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.registry import Registry

TABLE_FORMAT: Final = "openflowsheet-fit-table-v1"
FIT_FORMAT: Final = "openflowsheet-fit-v1"
#: The most points a table holds (`/points` beyond it is `fit_table_invalid`).
N_MAX: Final = 10000
#: D4: the gas constant, J/(mol K), as the exact decimal (not the binary64 nearest to it).
R_EXACT: Final = Fraction("8.31446261815324")
#: The one form fitted in 0.7, its property, phase and coefficient names (D4's core table).
FORM: Final = "cp_ig_poly4_theta"
PROPERTY: Final = "ideal_gas_cp"
PHASE: Final = "ig"
COEFFICIENTS: Final = ("b0", "b1", "b2", "b3", "b4")
#: `rounding: {decimals: d}` admits 0 <= d <= 15.
MAX_DECIMALS: Final = 15
OBJECTIVE: Final = "ols"
RESIDUAL_UNIT: Final = "J/(mol K)"
#: The table's closed members, in the order they are checked; `points` is checked by
#: `_point_defect`.
_TABLE_FIXED: Final[Mapping[str, object]] = {
    "table_format": TABLE_FORMAT,
    "variable": {"name": "T", "kind": "temperature", "unit": "K"},
    "result": {"kind": "molar_heat_capacity", "unit": "J/(mol K)"},
}
_POINTS: Final = "points"
#: A request's `source` members (D1's source; `id` names it).
_SOURCE_MEMBERS: Final = ("version", "citation", "licence_stated", "url")
_LEGACY_PREFIX: Final = "legacy."
_LEGACY_MEMBER: Final = "legacy"


class FitRequestError(ValueError):
    """A request defect the operation reports as `invalid_request`: `pointer` into the request,
    `message` its reason."""

    def __init__(self, at: str, message: str) -> None:
        super().__init__(message)
        self.pointer = at
        self.message = message


# -- the table ------------------------------------------------------------------------------------


def table_invalid(at: str) -> Coded:
    """`fit_table_invalid(<pointer>)`, the pointer into the submitted table."""
    return Coded("fit_table_invalid", {"pointer": at})


def table_defect(table: object) -> str | None:
    """The first JSON pointer at which `table` (the submitted table) violates the table format,
    or `None`: `/table_format`, `/variable`, `/result`, `/points` (its count), then each point
    by index, T before c_p; then a member the format does not define, at its own pointer, in
    key order (DECISION X11-WO1-3)."""
    if not isinstance(table, Mapping):
        return ""
    for name, expected in _TABLE_FIXED.items():
        found = _fixed_defect(table.get(name), expected, pointer("", name))
        if found is not None:
            return found
    points = table.get(_POINTS)
    if not isinstance(points, list) or not 1 <= len(points) <= N_MAX:
        return pointer("", _POINTS)
    for index, point in enumerate(points):
        found = _point_defect(point, pointer(pointer("", _POINTS), index))
        if found is not None:
            return found
    extra = sorted(set(table) - {*_TABLE_FIXED, _POINTS})
    return pointer("", extra[0]) if extra else None


def _fixed_defect(value: object, expected: object, at: str) -> str | None:
    """The first pointer at which `value` differs from the fixed `expected` (a string, or an
    object of strings checked member by member, then its undefined members)."""
    if not isinstance(expected, Mapping):
        return None if isinstance(value, str) and value == expected else at
    if not isinstance(value, Mapping):
        return at
    for name, wanted in expected.items():
        if not (isinstance(value.get(name), str) and value[name] == wanted):
            return pointer(at, name)
    extra = sorted(set(value) - set(expected))
    return pointer(at, extra[0]) if extra else None


def _point_defect(point: object, at: str) -> str | None:
    """The first pointer at which `point` is not `[T, c_p]` of two positive binary64 numbers."""
    if not isinstance(point, list):
        return at
    for index in range(2):
        if index >= len(point) or not _positive_number(point[index]):
            return pointer(at, index)
    return pointer(at, 2) if len(point) > 2 else None


def _positive_number(value: object) -> bool:
    """Whether `value` is a JSON number with a binary64 form (ADR 0002 D3) that is finite and
    greater than zero."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return False
    try:
        as_float = float(value)
    except OverflowError:
        return False
    if not math.isfinite(as_float) or as_float <= 0:
        return False
    return not isinstance(value, int) or int(as_float) == value


def normalized_table(table: Mapping[str, Any]) -> dict[str, Any]:
    """The normalised form of a valid table: its points as binary64 pairs sorted ascending by
    (T, c_p), duplicates kept."""
    return {
        **{name: _TABLE_FIXED[name] for name in _TABLE_FIXED},
        _POINTS: sorted([float(t), float(cp)] for t, cp in table[_POINTS]),
    }


def table_sha256(normalized: Mapping[str, Any]) -> str:
    """The table's identity: the SHA-256 of the normalised table's canonical JSON (ADR 0002 D3),
    which is also the SHA-256 of a table file stored as exactly those bytes."""
    return document_sha256(normalized)


# -- the fit --------------------------------------------------------------------------------------


def exact_fit(points: Sequence[Sequence[float]]) -> list[Fraction]:
    """The exact minimiser b* of Σ_i (c_p,i / R − Σ_k b_k θ_i^k)², θ_i = T_i / 1000: the normal
    equations accumulated and solved by Gauss-Jordan elimination in rational arithmetic. Raises
    `ZeroDivisionError` when they are singular (fewer than five distinct T)."""
    return _gauss_jordan(_normal_equations(points))


def _normal_equations(points: Sequence[Sequence[float]]) -> list[list[Fraction]]:
    """The augmented normal equations [Σ θ^(j+k) | Σ θ^j c_p / R], exact."""
    order = len(COEFFICIENTS)
    moments = [Fraction(0)] * (2 * order - 1)
    rhs = [Fraction(0)] * order
    for temperature, cp in points:
        theta, scaled, power = Fraction(temperature) / 1000, Fraction(cp) / R_EXACT, Fraction(1)
        for k in range(2 * order - 1):
            moments[k] += power
            if k < order:
                rhs[k] += power * scaled
            power *= theta
    return [[moments[j + k] for k in range(order)] + [rhs[j]] for j in range(order)]


def _gauss_jordan(rows: list[list[Fraction]]) -> list[Fraction]:
    """The solution of an augmented square system, by Gauss-Jordan elimination without pivoting
    (the normal equations of distinct abscissae are positive definite)."""
    order = len(rows)
    for i in range(order):
        pivot = rows[i][i]
        for row in range(order):
            if row != i and rows[row][i] != 0:
                factor = rows[row][i] / pivot
                rows[row] = [u - factor * v for u, v in zip(rows[row], rows[i], strict=True)]
    return [rows[i][order] / rows[i][i] for i in range(order)]


def stored_coefficients(exact: Sequence[Fraction], decimals: int | None) -> list[float]:
    """The stored doubles: `float(b*_k)`, or with `decimals` d, `float(round_half_even(b*_k ·
    10^d) / 10^d)`; one correct rounding to binary64 either way."""
    if decimals is None:
        return [float(value) for value in exact]
    scale = 10**decimals
    return [float(Fraction(round(value * scale), scale)) for value in exact]


def residual_statistics(
    points: Sequence[Sequence[float]], coefficients: Sequence[float]
) -> dict[str, float]:
    """`max_abs`, `max_rel` and `rms` of r_i = c_p,i − R Σ_k b_k θ_i^k, evaluated exactly with
    the stored doubles b_k: the first two correctly rounded, `rms` the square root of the
    correctly rounded mean square."""
    exact = [Fraction(value) for value in coefficients]
    largest = largest_relative = squares = Fraction(0)
    for temperature, cp in points:
        theta, value = Fraction(temperature) / 1000, Fraction(0)
        for coefficient in reversed(exact):
            value = value * theta + coefficient
        residual = abs(Fraction(cp) - R_EXACT * value)
        largest = max(largest, residual)
        largest_relative = max(largest_relative, residual / Fraction(cp))
        squares += residual * residual
    return {
        "max_abs": float(largest),
        "max_rel": float(largest_relative),
        "rms": math.sqrt(float(squares / len(points))),
    }


def transformation(n_points: int, decimals: int | None, residuals: Mapping[str, float]) -> str:
    """`provenance.transformation`: the canonical JSON text of the fit's format, objective, point
    count, rounding and residual statistics."""
    return canonical_json(
        {
            "fit_format": FIT_FORMAT,
            "objective": OBJECTIVE,
            "n_points": n_points,
            "rounding": None if decimals is None else {"decimals": decimals},
            "residuals": {**residuals, "unit": RESIDUAL_UNIT},
        }
    ).decode("ascii")


def fitted_entry(
    normalized: Mapping[str, Any],
    *,
    decimals: int | None,
    origin: Sequence[str],
    source_id: str,
) -> dict[str, Any]:
    """The written `ideal_gas_cp` entry of a normalised table (registration 1.3's table)."""
    points = normalized[_POINTS]
    coefficients = stored_coefficients(exact_fit(points), decimals)
    residuals = residual_statistics(points, coefficients)
    return {
        "property": PROPERTY,
        "phase": PHASE,
        "form": FORM,
        "coefficients": dict(zip(COEFFICIENTS, coefficients, strict=True)),
        "validity": {"T": [points[0][0], points[-1][0]]},
        "uncertainty": None,
        "meaning": None,
        "note": None,
        "provenance": {
            "origin": sorted(origin),
            "derivation": "fitted",
            "source": source_id,
            "inputs": [{"scheme": "file", "sha256": table_sha256(normalized), "path": None}],
            "transformation": transformation(len(points), decimals, residuals),
        },
    }


# -- the request and the record -------------------------------------------------------------------


def check_request(request: Mapping[str, Any]) -> None:
    """The request checks that precede the base lookup: the property/form pair (the form must
    be the property's in D4's core table), `origin` (non-empty, each a D4 origin) and `rounding`.
    Raises `FitRequestError`."""
    core = CORE_PROPERTIES["component"].get(str(request.get("property")))
    if core is None or core.form == "constant":
        raise FitRequestError("/property", "property is not a correlation property of a component")
    if request.get("form") != core.form:
        raise FitRequestError("/form", f"form is not property {request['property']!r}'s form")
    origin = request.get("origin")
    known = record_schema()["$defs"]["provenance"]["properties"]["origin"]["items"]["enum"]
    if not isinstance(origin, list) or not origin or any(item not in known for item in origin):
        raise FitRequestError("/origin", "origin must be a non-empty list of origins")
    source = request.get("source")
    if not isinstance(source, Mapping) or not isinstance(source.get("id"), str):
        raise FitRequestError("/source", "source must be an object with an id")
    _decimals(request.get("rounding"))


def _decimals(rounding: object) -> int | None:
    if rounding is None:
        return None
    if isinstance(rounding, Mapping):
        for member in rounding:
            if member != "decimals":
                raise FitRequestError(
                    pointer("/rounding", member), "rounding defines only decimals"
                )
    decimals = rounding.get("decimals") if isinstance(rounding, Mapping) else None
    if isinstance(decimals, bool) or not isinstance(decimals, int):
        raise FitRequestError("/rounding", "rounding must be null or {decimals: <integer>}")
    if not 0 <= decimals <= MAX_DECIMALS:
        raise FitRequestError("/rounding/decimals", f"decimals must be 0 to {MAX_DECIMALS}")
    return decimals


def base_refusal(base: Mapping[str, Any], source: Mapping[str, Any]) -> Coded | None:
    """The base checks: a base that is not a `component` raises `FitRequestError`; a base that
    carries `legacy` or a `legacy.` source is `reserved_namespace(legacy)` (D11); a request
    `source.id` the base holds with a different entry raises `FitRequestError` (DECISION
    X11-WO1-2: checked here, before the form and the table)."""
    if base.get("record_type") != "component":
        raise FitRequestError("/record_sha256", "the base record is not a component")
    sources = base.get("sources") or {}
    if _LEGACY_MEMBER in base or any(str(ident).startswith(_LEGACY_PREFIX) for ident in sources):
        return Coded("reserved_namespace", {"namespace": "legacy"})
    ident = source.get("id")
    if ident in sources and sources[ident] != source_entry(source):
        raise FitRequestError("/source/id", f"the base holds source {ident!r} with another entry")
    return None


def source_entry(source: Mapping[str, Any]) -> dict[str, Any]:
    """The record's `sources` entry for a request `source`: its D1 members, `null` dropped and
    strings in NFC, as the normaliser writes them."""
    return {
        name: unicodedata.normalize("NFC", value) if isinstance(value, str) else value
        for name in _SOURCE_MEMBERS
        if (value := source.get(name)) is not None
    }


def fit_record(
    base: Mapping[str, Any], request: Mapping[str, Any], *, registry: Registry | None = None
) -> RecordOutcome:
    """Registration 1.3 on a base record (an identity projection) and a `fit_record` request:
    the request checks, the base checks, the form, the table and its distinct temperatures, in
    that order, then the new record through D2 (`identify`). Raises `FitRequestError` for a
    request defect; returns a refusal as the outcome's one error, with no record."""
    check_request(request)
    refused = base_refusal(base, request["source"])
    if refused is None and request["form"] != FORM:
        refused = Coded("fit_form_unsupported", {"form": request["form"]})
    if refused is None:
        found = table_defect(request.get("table"))
        refused = None if found is None else table_invalid(found)
    if refused is not None:
        return RecordOutcome({}, None, None, (refused,))
    normalized = normalized_table(request["table"])
    distinct = len({t for t, _ in normalized[_POINTS]})
    if distinct < len(COEFFICIENTS):
        insufficient = {"distinct": str(distinct), "required": str(len(COEFFICIENTS))}
        return RecordOutcome({}, None, None, (Coded("fit_data_insufficient", insufficient),))
    try:
        built = built_record(base, request, normalized)
    except OverflowError:
        # Values so large or small that a coefficient or a statistic has no binary64 value.
        return RecordOutcome({}, None, None, (table_invalid(pointer("", _POINTS)),))
    return identify(built, registry=registry)


def built_record(
    base: Mapping[str, Any], request: Mapping[str, Any], normalized: Mapping[str, Any]
) -> dict[str, Any]:
    """The base with the fitted entry added (or replacing its `ideal_gas_cp` entry of phase
    `ig`), the request's source in `sources` and `volatile` the adapter version; nothing else
    changes."""
    source = request["source"]
    entry = fitted_entry(
        normalized,
        decimals=_decimals(request.get("rounding")),
        origin=request["origin"],
        source_id=source["id"],
    )
    kept = [
        item
        for item in base.get("entries") or []
        if not (item.get("property") == PROPERTY and item.get("phase") == PHASE)
    ]
    record = {name: value for name, value in base.items() if name != VOLATILE}
    record["entries"] = [*kept, entry]
    record["sources"] = {**base["sources"], source["id"]: source_entry(source)}
    record[VOLATILE] = {"adapter_version": __version__}
    return record
