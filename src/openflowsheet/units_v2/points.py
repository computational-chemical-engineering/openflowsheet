"""State points as a row builder reads them: the D6 handle, raw-read sets and the no-read rule
(ADR 0065 D6, Q5.R7; LINE07 slice SL-11).

A row builder reads a point through `handle(outputs, point)`, which is valid inside a row the v2
compiler lowered (`units_v2.compile`): the compiler hands every such row a `PointOutputs` in place
of the plain block-output mapping. The handle has two accessors per phase slot:

- `amount_weighted(output, slot)` = `n_p * o_p`. At an inactive slot both factors are labels:
  `n_p` the amount `+0.0` and `o_p` the label `INACTIVE_LABEL`, so the product is `+0.0` with
  derivative `+0.0` for any finite label (Q5.A8's seam sets the label to 1.0 and nothing moves).
- `raw(output, slot)` = `o_p`. Every call is recorded as a `RawRead(point, slot, output)` in the
  row's raw-read set (row metadata: in neither the declaration nor the structure document, D3).

Amounts (`amount(slot)`) are always readable; so are the point-level outputs (`point_output`).
`opening_refusals` is the no-read rule: at an opening, a raw read of a slot the opening leaves
inactive is refused `inactive_phase_read(<row>, <phase>)` unless an active zero-flow form swaps
that row.

The raw-read set is recorded at compile time by building each row once over inert operands
(`record_raw_reads`): no backend, no property call, deterministic.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from openflowsheet.compile.spec import Expr, RowBuilder
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.types import RawRead

__all__ = [
    "INACTIVE_LABEL",
    "BoundPoint",
    "PointHandle",
    "PointOutputs",
    "handle",
    "opening_refusals",
    "record_raw_reads",
]

#: Q5.R7's label of every output of an inactive slot (and of a dormant point, sheet C4). A module
#: attribute so that Q5.A8's seam can set it; production never assigns it.
INACTIVE_LABEL: float = 0.0


@dataclass(frozen=True)
class BoundPoint:
    """A registered point as its unit's rows see it: its instance-local id, its candidate slots
    (the method's phase models) and the active ones at this opening, the amount variable ids
    feeding it and its compiled output ids by name (`T`, `enthalpy_flow`, `<slot>.<item>`)."""

    point: str
    slots: tuple[str, ...]
    active: frozenset[str]
    amounts: tuple[str, ...]
    symbols: Mapping[str, str]
    #: An `equilibrium` point (candidates `"method"`, opened by the phase-attempt contract): its
    #: amounts are the material model's per-phase `n` outputs, and every per-phase output of an
    #: inactive slot is the model's `+0.0` (Q5.R7) rather than this module's label.
    discovered: bool = False
    #: The variable ids of the two spec inputs, in spec order.
    spec_inputs: tuple[str, ...] = ()
    #: The inlets whose amounts `amounts` holds, one after the other (ADR 0082 D1).
    inlets: int = 1


class PointOutputs(Mapping[str, Expr]):
    """The block outputs a lowered row receives, with the handles of its instance's points.
    `recorder`, when given, collects the `raw` reads made through these handles; `own` is the
    instance's names of its own blocks' outputs (`unit_blocks.names`)."""

    def __init__(
        self,
        outputs: Mapping[str, Expr],
        symbols: Mapping[str, Expr],
        points: Mapping[str, BoundPoint],
        recorder: set[RawRead] | None = None,
        own: Mapping[str, str] | None = None,
    ) -> None:
        self._own = own or {}
        self._outputs = outputs
        self._symbols = symbols
        self._points = points
        self._recorder = recorder

    def __getitem__(self, key: str) -> Expr:
        return self._outputs[self._own.get(key, key)]

    def __iter__(self) -> Iterator[str]:
        return iter(self._outputs)

    def __len__(self) -> int:
        return len(self._outputs)

    def point(self, point: str) -> PointHandle:
        bound = self._points.get(point)
        if bound is None:
            raise KeyError(f"no state point {point!r} is declared by this instance")
        return PointHandle(bound, self._outputs, self._symbols, self._recorder)


def handle(outputs: Mapping[str, Expr], point: str) -> PointHandle:
    """The D6 handle of `point` (the instance-local id) inside a row the v2 compiler lowered."""
    if not isinstance(outputs, PointOutputs):
        raise TypeError("a state-point handle exists only inside a row the v2 compiler lowered")
    return outputs.point(point)


class PointHandle:
    """D6's two accessors per phase slot, plus the amounts and the point-level outputs."""

    def __init__(
        self,
        bound: BoundPoint,
        outputs: Mapping[str, Expr],
        symbols: Mapping[str, Expr],
        recorder: set[RawRead] | None,
    ) -> None:
        self._bound = bound
        self._outputs = outputs
        self._symbols = symbols
        self._recorder = recorder

    @property
    def slots(self) -> tuple[str, ...]:
        """The point's candidate slots in canonical order."""
        return self._bound.slots

    def _slot(self, slot: str) -> bool:
        if slot not in self._bound.slots:
            raise KeyError(f"{self._bound.point}: {slot!r} is not a candidate slot")
        return slot in self._bound.active

    def amount(self, slot: str) -> Expr:
        """`n_p`: the point's total amount at an active slot (π = 1: the amounts feeding it; an
        `equilibrium` point: the material model's `<slot>.n`), `+0.0` at an inactive one. Always
        readable."""
        if not self._slot(slot):
            return 0.0
        if self._bound.discovered:
            return self._outputs[self._bound.symbols[f"{slot}.n"]]
        terms = [self._symbols[vid] for vid in self._bound.amounts]
        total = terms[0]
        for term in terms[1:]:
            total = total + term
        return total

    def _value(self, output: str, slot: str) -> Expr:
        if not self._slot(slot):
            return INACTIVE_LABEL
        name = f"{slot}.{output}"
        if name not in self._bound.symbols:
            raise KeyError(f"{self._bound.point}: output {name!r} was not requested")
        return self._outputs[self._bound.symbols[name]]

    def amount_weighted(self, output: str, slot: str) -> Expr:
        """`n_p * o_p` (D6): `+0.0` with derivative `+0.0` at an inactive slot."""
        return self.amount(slot) * self._value(output, slot)

    def raw(self, output: str, slot: str) -> Expr:
        """`o_p`, recorded in the row's raw-read set (D6)."""
        if self._recorder is not None:
            self._recorder.add(RawRead(self._bound.point, slot, output))
        return self._value(output, slot)

    def point_output(self, name: str) -> Expr:
        """A point-level output (`T`, `enthalpy_flow`, `entropy_flow`): readable at any slot."""
        if name not in self._bound.symbols:
            raise KeyError(f"{self._bound.point}: output {name!r} was not requested")
        return self._outputs[self._bound.symbols[name]]


class _Inert:
    """An operand every operation maps to itself: building a row over it runs the builder's
    control flow and its handle calls, and computes nothing."""

    def _same(self, *_: Any) -> _Inert:
        return self

    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = _same
    __truediv__ = __rtruediv__ = __pow__ = __rpow__ = __neg__ = __pos__ = _same


class _InertMapping(Mapping[str, Any]):
    def __init__(self, keys: Sequence[str]) -> None:
        self._keys = tuple(keys)

    def __getitem__(self, key: str) -> Any:
        return _INERT

    def __iter__(self) -> Iterator[str]:
        return iter(self._keys)

    def __len__(self) -> int:
        return len(self._keys)


class _InertAlgebra:
    def exp(self, value: Any) -> Any:
        return _INERT

    def log(self, value: Any) -> Any:
        return _INERT

    def sqrt(self, value: Any) -> Any:
        return _INERT


_INERT = _Inert()


def record_raw_reads(
    build: RowBuilder,
    points: Mapping[str, BoundPoint],
    variable_ids: Sequence[str],
    output_ids: Sequence[str],
    parameter_ids: Sequence[str],
) -> frozenset[RawRead]:
    """The raw-read set of one row: `build` run once over inert operands, every `raw` call
    recorded. The point handles see `points` (their slots and active sets), so a read of an
    inactive slot is recorded exactly as one of an active slot."""
    recorder: set[RawRead] = set()
    symbols = _InertMapping(variable_ids)
    outputs = PointOutputs(_InertMapping(output_ids), symbols, points, recorder)
    build(symbols, outputs, _InertMapping(parameter_ids), _InertAlgebra())
    return frozenset(recorder)


def opening_refusals(
    rows: Sequence[tuple[str, frozenset[RawRead]]],
    inactive: frozenset[tuple[str, str]],
    swapped: frozenset[str] = frozenset(),
) -> tuple[Coded, ...]:
    """D6's no-read rule at an opening: for each active row `(row id, raw-read set)` and each raw
    read of a slot `inactive` holds as `(point, slot)`, `inactive_phase_read(<row>, <phase>)`
    unless the row is in `swapped` (an active zero-flow form swaps it). Sorted, unique."""
    found = {
        (row, read.slot)
        for row, reads in rows
        if row not in swapped
        for read in reads
        if (read.point, read.slot) in inactive
    }
    return tuple(
        Coded("inactive_phase_read", {"row": row, "phase": phase}) for row, phase in sorted(found)
    )
