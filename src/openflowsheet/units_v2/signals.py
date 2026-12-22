"""ADR 0065 D10's signal constructs on the compiled route (LINE07 F6-WO7s).

A signal connection `<c>` whose source is a probe `{probe: target}` lowers to the signal variable
`<c>~s` (the connection's quantity kind) and the algebraic row `<c>#probe`, `x[<c>~s] - x[t]`
(origin `signal#probe`, the connection's kind), `t` the probe target's variable as a
specification's: `{variable: v}` is `v`, `{signal: c'}` is `<c'>~s`, and `{derived: X, stream:
S}` is the probe's own X input `<c>~x[X]` on its XP point `<c>#xp` and X-form row `<c>#xform`
(`units_v2.compile`'s derived lowering under the connection's id; the X-form row determines X
from S's ĥ, so it pins nothing for the zero-flow labels).

Its sink is one parameter id that the rows read the signal symbol in place of (`sunk`): a unit's
manipulable parameter `<U>~p[<name>]` (the parameter is the column `<c>~s`, one variable) or a
specification's value `<S>~p` (its row `<S>#spec` reads `x[<c>~s]`). A sunk id leaves the
problem's parameters. A unit signal port (no `std` unit has one; `std.pid` is F6-WO7b) is
refused before a compile (`units_v2.binding`).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from openflowsheet.compile.spec import EquationSpec, RowBuilder
from openflowsheet.material.vid import VariableId
from openflowsheet.units_v2.types import RowSpecV2, SpecificationRow

__all__ = ["SignalRow", "probe_row", "probe_row_id", "signal_variable_id", "sunk"]


def signal_variable_id(connection: str) -> str:
    """D10: a signal connection's variable, `<c>~s`."""
    return VariableId((connection,), "s").render()


def probe_row_id(connection: str) -> str:
    """D10: a probe's row, `<c>#probe`."""
    return f"{connection}#probe"


@dataclass(frozen=True)
class SignalRow:
    """One signal connection resolved (module docstring): its id, quantity kind and dimension,
    its probe target as a `SpecificationRow` under the connection's id (`target` the target's
    variable id, or the X input `<c>~x[X]` with `derived`; `value` unused, 0.0) and the
    parameter id it sinks into."""

    id: str
    kind: str
    dimension: tuple[int, ...]
    probe: SpecificationRow
    sink: str

    @property
    def variable(self) -> str:
        return signal_variable_id(self.id)


def probe_row(signal: SignalRow) -> RowSpecV2:
    """The row `<c>#probe`: `x[<c>~s] - x[t]`."""
    variable, target = signal.variable, signal.probe.target

    def probe(x, o, p, a):  # type: ignore[no-untyped-def]
        return x[variable] - x[target]

    equation = EquationSpec(probe_row_id(signal.id), probe, "algebraic", origin="signal#probe")
    return RowSpecV2(equation, signal.kind, signal.dimension)


class _SunkParameters(Mapping[str, Any]):
    """A row's parameters with each sunk id read as its signal's symbol."""

    def __init__(
        self, parameters: Mapping[str, Any], symbols: Mapping[str, Any], sinks: Mapping[str, str]
    ) -> None:
        self._parameters, self._symbols, self._sinks = parameters, symbols, sinks

    def __getitem__(self, key: str) -> Any:
        signal = self._sinks.get(key)
        return self._parameters[key] if signal is None else self._symbols[signal]

    def __iter__(self) -> Iterator[str]:
        return iter(self._parameters)

    def __len__(self) -> int:
        return len(self._parameters)


def sunk(build: RowBuilder, sinks: Mapping[str, str]) -> RowBuilder:
    """`build` reading each sunk parameter id (`sinks`: id -> signal variable) as the signal's
    symbol; `build` itself when nothing is sunk."""
    if not sinks:
        return build

    def reading(symbols, outputs, parameters, algebra):  # type: ignore[no-untyped-def]
        return build(symbols, outputs, _SunkParameters(parameters, symbols, sinks), algebra)

    return reading
