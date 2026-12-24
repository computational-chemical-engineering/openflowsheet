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
problem's parameters. A unit signal port end (`std.pid`'s `pv`, `out`; F6-WO7b) is a
`SignalRow` without a probe (from the port: the unit owns `<c>~s`) or without a sink (into it).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from openflowsheet.units_v2.types import SpecificationRow

if TYPE_CHECKING:
    from openflowsheet.compile.spec import RowBuilder

__all__ = ["SignalRow", "probe_row_id", "signal_variable_id", "sunk"]


def signal_variable_id(connection: str) -> str:
    """D10: a signal connection's variable, `<c>~s`: `material.vid`'s rendering of
    `VariableId((c,), "s")` (a uid holds none of `/@#~[`; the module imports no compiler layer)."""
    return f"{connection}~s"


def probe_row_id(connection: str) -> str:
    """D10: a probe's row, `<c>#probe`."""
    return f"{connection}#probe"


@dataclass(frozen=True)
class SignalRow:
    """One signal connection resolved (module docstring): its id, quantity kind and dimension,
    its probe target as a `SpecificationRow` under the connection's id (`target` the target's
    variable id, or the X input `<c>~x[X]` with `derived`; `value` unused, 0.0) and the
    parameter id it sinks into; `probe` is `None` from a unit port (`std.pid`'s `out`: the unit
    owns `<c>~s`), `sink` `None` into one (`pv`: the unit's row reads `<c>~s`)."""

    id: str
    kind: str
    dimension: tuple[int, ...]
    probe: SpecificationRow | None
    sink: str | None

    @property
    def variable(self) -> str:
        return signal_variable_id(self.id)

    @property
    def probed(self) -> SpecificationRow:
        """The probe target of a signal from a probe (`units_v2.compile` reads only those)."""
        if self.probe is None:
            raise ValueError(f"signal {self.id}: from a unit port, no probe")
        return self.probe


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
