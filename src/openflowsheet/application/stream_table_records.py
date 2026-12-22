"""The stream table's records, shared by the v1 table (`stream_table`) and the table of a
v2-compiled run (`stream_table_v2`): a quantity or its typed absence (ADR 0068 D6, D7), a phase's
and a substream's members (D5) and the error of a bundle no table can be derived from."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Protocol

from openflowsheet.messages import audit

SCHEMA_VERSION: Final = "stream-table-v1"


#: v1 has one substream per stream (§4.2).
SUBSTREAM: Final = "mixed"


ENVELOPE_ROW: Final = "energy_balance.envelope"


#: The seven codes an `absent` entry may carry (§6.4).
CODES: Final = frozenset(
    {
        "zero_flow",
        "property_not_provided",
        "property_evaluation_failed",
        "flash_failed",
        "value_not_finite",
        "stream_enthalpy_absent",
        "energy_balance_undefined",
    }
)


@dataclass(frozen=True)
class Absent:
    """A quantity that cannot be given: the typed reason its object's `absent` map carries."""

    code: str
    params: Mapping[str, Any]

    def entry(self) -> dict[str, Any]:
        return {"code": self.code, "params": dict(self.params)}


def absent(code: str, **params: Any) -> Absent:
    assert code in CODES, code
    if audit.auditor is not None:  # G15 (MSG-G3): an emitted code must have a catalogue entry
        audit.auditor.code(code, __name__)
    return Absent(code, params)


#: A reported quantity: a number, or why it is absent.
Quantity = float | Absent


def first_absent(*quantities: Quantity) -> Absent | None:
    for quantity in quantities:
        if isinstance(quantity, Absent):
            return quantity
    return None


def finite(value: float, subject: str, name: str) -> Quantity:
    return (
        value
        if math.isfinite(value)
        else absent("value_not_finite", subject=subject, quantity=name)
    )


def _quotient(numerator: Quantity, denominator: Quantity, subject: str, name: str) -> Quantity:
    """An IEEE-754 quotient (Q4.R11 (c)): a non-finite result is `value_not_finite`, never a raise.
    An absent input's reason is copied (D6)."""
    missing = first_absent(numerator, denominator)
    if missing is not None:
        return missing
    assert isinstance(numerator, float) and isinstance(denominator, float)
    try:
        value = numerator / denominator
    except (ZeroDivisionError, OverflowError):
        value = math.nan
    return finite(value, subject, name)


def product(left: Quantity, right: Quantity, subject: str, name: str) -> Quantity:
    missing = first_absent(left, right)
    if missing is not None:
        return missing
    assert isinstance(left, float) and isinstance(right, float)
    return finite(left * right, subject, name)


def total_of(terms: Iterable[Quantity], subject: str, name: str) -> Quantity:
    """`Σ terms` accumulated from 0.0 in order; the first absent term's reason otherwise."""
    total = 0.0
    for term in terms:
        if isinstance(term, Absent):
            return term
        total += term
    return finite(total, subject, name)


def _array(values: Sequence[Quantity]) -> list[float] | Absent:
    """An array is given whole or is absent whole (§5): the first absent element's reason."""
    missing = first_absent(*values)
    if missing is not None:
        return missing
    return [value for value in values if isinstance(value, float)]


class Record:
    """One document object's members and its `absent` map, kept in step: a member is `None` iff
    it has an entry."""

    def __init__(self, **members: Any) -> None:
        self.members: dict[str, Any] = dict(members)
        self.missing: dict[str, dict[str, Any]] = {}

    def put(self, name: str, value: Quantity | list[float] | Absent) -> None:
        if isinstance(value, Absent):
            self.members[name] = None
            self.missing[name] = value.entry()
        else:
            self.members[name] = value

    def document(self) -> dict[str, Any]:
        return {**self.members, "absent": self.missing}


class Basis(Protocol):
    """The component facts every record is built on: the provider's order, the declared order and
    the molar masses (kg/mol)."""

    @property
    def components(self) -> tuple[str, ...]: ...

    @property
    def declared(self) -> tuple[str, ...]: ...

    @property
    def molar_mass(self) -> Mapping[str, float]: ...


class StreamTableError(Exception):
    """A bundle the report cannot be derived from. `code` is an existing `ApiError` code
    (`not_found`, `unsupported`, `internal_error`; note §6.1) and `detail` its typed detail."""

    def __init__(self, code: str, message: str, **detail: Any) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.detail = detail


def quote(index: int, row: Mapping[str, Any]) -> dict[str, Any]:
    """§4.4: a certificate row, quoted verbatim, with its position in `checks`."""
    return {
        "index": index,
        "id": row["id"],
        "result": row["result"],
        "scope": row["scope"],
        "value": row.get("value"),
        "tolerance": row.get("tolerance"),
        "reason": row.get("reason", ""),
        "near_threshold": bool(row.get("near_threshold", False)),
    }


@dataclass(frozen=True)
class PhaseValues:
    """One listed phase's extensive values, kept for the substream's sums; `vapour` when the
    vapour fraction counts it."""

    vapour: bool
    n_total: float
    m_total: float
    enthalpy: Quantity
    entropy: Quantity
    volume: Quantity


def _mass(inputs: Basis, n: Sequence[float]) -> tuple[list[float], float]:
    """`m_c = M_c n_c` and `m_tot = Σ_c m_c` from 0.0, provider order."""
    masses = [inputs.molar_mass[c] * flow for c, flow in zip(inputs.components, n, strict=True)]
    total = 0.0
    for mass in masses:
        total += mass
    return masses, total


def _by_id(inputs: Basis, values: Sequence[Quantity]) -> list[Quantity]:
    """Provider-order values in the declared order, by component id (§4.1)."""
    keyed = dict(zip(inputs.components, values, strict=True))
    return [keyed[c] for c in inputs.declared]


def _fractions(
    inputs: Basis, values: Sequence[float], total: float, name: str, quantity: str
) -> list[float] | Absent:
    return _array(_by_id(inputs, [_quotient(v, total, name, quantity) for v in values]))


def _put_amounts(
    record: Record, basis: Basis, name: str, n: Sequence[float]
) -> tuple[float, float]:
    """`n`, `m`, `x`, `w` and the totals of amounts `n` (provider order) on `record`."""
    n_total = sum(n)
    masses, m_total = _mass(basis, n)
    record.put("n", [v + 0.0 for v in _by_id(basis, n) if isinstance(v, float)])
    record.put("m", [v + 0.0 for v in _by_id(basis, masses) if isinstance(v, float)])
    record.put("x", _fractions(basis, n, n_total, name, "x"))
    record.put("w", _fractions(basis, masses, m_total, name, "w"))
    record.put("n_total", n_total)
    record.put("m_total", m_total)
    return n_total, m_total


def phase_record(
    basis: Basis,
    name: str,
    phase_id: Mapping[str, Any],
    n: Sequence[float],
    properties: tuple[Quantity, Quantity, Quantity],
    vapour: bool,
) -> tuple[Record, PhaseValues]:
    """One listed phase of the stream `name`: its amounts `n` (provider order) and its enthalpy
    flow (W), molar entropy and molar volume `properties`."""
    enthalpy, s_value, v_value = properties
    record = Record(id=dict(phase_id))
    n_total, m_total = _put_amounts(record, basis, name, n)
    entropy = product(n_total, s_value, name, "S_flow")
    volume = product(n_total, v_value, name, "V_flow")
    record.put("H_flow", enthalpy)
    record.put("S_flow", entropy)
    record.put("V_flow", volume)
    record.put("h", _quotient(enthalpy, n_total, name, "h"))
    record.put("h_mass", _quotient(enthalpy, m_total, name, "h_mass"))
    record.put("s", s_value)
    record.put("s_mass", _quotient(entropy, m_total, name, "s_mass"))
    record.put("v", v_value)
    record.put("rho", _quotient(m_total, volume, name, "rho"))
    return record, PhaseValues(vapour, n_total, m_total, enthalpy, entropy, volume)


def dormant_substream(basis: Basis, name: str, n: Sequence[float], convention: str) -> Record:
    """R0 (Q1.R11): no provider call; every amount and extensive exactly `+0.0`."""
    zero_flow = absent("zero_flow", stream=name)
    masses, _ = _mass(basis, n)
    record = substream_header(basis, convention, "zero_flow", near_boundary=False)
    record.put("n", [v + 0.0 for v in _by_id(basis, n) if isinstance(v, float)])
    record.put("m", [v + 0.0 for v in _by_id(basis, masses) if isinstance(v, float)])
    for member in ("n_total", "m_total", "H_flow", "S_flow", "V_flow"):
        record.put(member, 0.0)
    for member in ("x", "w", "h", "h_mass", "s", "s_mass", "rho"):
        record.put(member, zero_flow)
    record.put("vapor_fraction_molar", zero_flow)
    record.put("vapor_fraction_mass", zero_flow)
    record.members["phases"] = []
    return record


def substream_header(basis: Basis, convention: str, source: str, *, near_boundary: bool) -> Record:
    return Record(
        id=SUBSTREAM,
        kind=SUBSTREAM,
        components=list(basis.declared),
        convention=convention,
        phase_source=source,
        flash_near_phase_boundary=near_boundary,
    )


def _vapour_fraction(
    phases: Sequence[tuple[Record, PhaseValues]], basis: str, name: str
) -> Quantity:
    """Q4.R10: the vapour phases' share of the listed phases' sum, on `molar` or `mass`; each
    phase's own share is put on its record."""
    totals = [v.n_total if basis == "molar" else v.m_total for _, v in phases]
    listed, vapour = 0.0, 0.0
    for (_, value), total in zip(phases, totals, strict=True):
        listed += total
        if value.vapour:
            vapour += total
    member = f"phase_fraction_{basis}"
    for (record, _), total in zip(phases, totals, strict=True):
        record.put(member, _quotient(total, listed, name, member))
    return _quotient(vapour, listed, name, f"vapor_fraction_{basis}")


def fill_substream(
    record: Record,
    basis: Basis,
    name: str,
    n: Sequence[float],
    phases: Sequence[tuple[Record, PhaseValues]],
    enthalpy: Quantity,
    undecided: Absent | None,
) -> None:
    """The members of a flowing substream on `record` (its header): amounts `n` (provider order),
    the enthalpy flow `enthalpy`, the sums over `phases` (absent with `undecided` when the phase
    list is not known) and the vapour fractions."""
    vapour = {kind: _vapour_fraction(phases, kind, name) for kind in ("molar", "mass")}
    n_total, m_total = _put_amounts(record, basis, name, n)
    entropy = undecided or total_of((v.entropy for _, v in phases), name, "S_flow")
    volume = undecided or total_of((v.volume for _, v in phases), name, "V_flow")
    record.put("H_flow", enthalpy)
    record.put("S_flow", entropy)
    record.put("V_flow", volume)
    record.put("h", _quotient(enthalpy, n_total, name, "h"))
    record.put("h_mass", _quotient(enthalpy, m_total, name, "h_mass"))
    record.put("s", _quotient(entropy, n_total, name, "s"))
    record.put("s_mass", _quotient(entropy, m_total, name, "s_mass"))
    record.put("rho", _quotient(m_total, volume, name, "rho"))
    record.put("vapor_fraction_molar", undecided or vapour["molar"])
    record.put("vapor_fraction_mass", undecided or vapour["mass"])
    record.members["phases"] = [phase.document() for phase, _ in phases]


def closure(duty: float, work: float, out: Quantity, into: Quantity, subject: str) -> Quantity:
    """`(Q + W) − (Ḣ_out − Ḣ_in)`: the verifier's residual sign (C-5)."""
    missing = first_absent(out, into)
    if missing is not None:
        return missing
    assert isinstance(out, float) and isinstance(into, float)
    return finite((duty + work) - (out - into), subject, "closure")
