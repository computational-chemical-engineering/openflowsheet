"""The verifier's own reading of a v2 revision's probes (ADR 0065 D10; LINE07 F6-WO7e, FINDING
F6-WO7c-F1), from the signal connections as the revision writes them.

One row `signal.<c>` (category `specification`) per connection `<c>` whose source is a probe, in
document order: x[`<c>~s`] minus the probed quantity, at the certificate tolerance of the signal's
kind (the policy's, that of the row `<c>#probe`). The quantity, by the target's form:

- `{variable: v}`: x[v];
- `{signal: c'}`: x[`<c'>~s`] (c' has a row of its own, or a unit owns it);
- `{energy: c'}`: x[`<c'>~Q`] of a `heat-v1` connection, x[`<c'>~W`] of a `work-v1` one, the flow
  from its `from` to its `to` unit (L07-SPEC1 S1-R5);
- `{derived: X, stream: S}`: X of S at S's own amounts, enthalpy and pressure in `x`, by an
  unrestricted flash at a point the verifier registers on a material model of its own: `T` its
  temperature, `vapor_fraction` the amount of its `VAPOR` phases, or of a `single` method's
  `vapour_like` ones, over the total. The solver closes X's own row `<c>#xform` to its residual
  tolerance only, so its remainder r is taken out at first order, r / J with J the row's entry in
  X (`specification_check`'s rule); an r above that tolerance, or an r / J above
  `specification_check.REMAINDER_BOUND` (1e-6 K, 1e-6 for a vapour fraction: at a trace flow J is
  small too), is not taken out, so the row keeps the raw difference and fails.

**Refusals**, each `unsupported` and naming the connection, so that no such run is `VERIFIED`: a
form that is none of these (`signal_form_unsupported`), a target or signal that `x` does not hold
(`signal_target_absent`), no tolerance (`signal_tolerance_missing`), a flash that refuses
(`signal_probe_refused`), and a derived quantity of a stream without flow, which does not exist
(`signal_probe_dormant`; FINDING F6-WO7s-F2).

**Independence.** The compiler lowers a probe in `units_v2/signals.py` and `units_v2/compile.py`,
and the verifier's fresh compile shares an error there; this module imports neither. A signal from
a unit port has no probe and no row here.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import MaterialModel, StatePointRefusedError
from openflowsheet.units import KIND_SI_UNITS
from openflowsheet.verify import CheckResult, evaluated, unsupported
from openflowsheet.verify.specification_check import REMAINDER_BOUND
from openflowsheet.verify.stream_point import StreamPointInput, rediscovered
from openflowsheet.verify.v2_energy import HEAT, WORK

__all__ = ["CATEGORY", "Solved", "signal_checks"]

CATEGORY: Final = "specification"
#: An energy definition -> the slot of its connection's variable.
_SLOTS: Final = {HEAT: "Q", WORK: "W"}


class _RefusedError(Exception):
    """A probe that cannot be read; its message is the refusal's code."""


@dataclass(frozen=True)
class Solved:
    """The state the probes are read in: `at` by variable id, the material connections `streams`
    by id, the revision's `energies`, the residual tolerances by row id, the fresh `residual` by
    row id with its Jacobian `entry` (row, column; `None` when absent), and `material`, a fresh
    material model per call."""

    at: Mapping[str, float]
    streams: Mapping[str, StreamPointInput]
    energies: Sequence[Mapping[str, Any]]
    tolerance: Mapping[str, float]
    residual: Mapping[str, float]
    entry: Callable[[str, str], float | None]
    material: Callable[[], MaterialModel]

    def value(self, variable: str) -> float:
        if variable not in self.at:
            raise _RefusedError("signal_target_absent")
        return self.at[variable]

    def remainder(self, row: str, column: str, bound: float) -> float:
        """r / J of `row` in `column`; 0.0 without either, for an r the row does not allow, or for
        a quotient above `bound`."""
        r, j = self.residual.get(row), self.entry(row, column)
        if r is None or not j or not abs(r) <= self.tolerance.get(row, 0.0):
            return 0.0
        return r / j if math.isfinite(j) and abs(r / j) <= bound else 0.0


def _derived(quantity: str, stream: StreamPointInput, material: MaterialModel) -> float:
    """`quantity` of `stream` by the verifier's flash (module docstring)."""
    if all(amount == 0.0 for amount in stream.n):
        raise _RefusedError("signal_probe_dormant")
    try:
        temperature, vapour_fraction = rediscovered(material, stream)
    except (DomainError, StatePointRefusedError) as error:
        raise _RefusedError("signal_probe_refused") from error
    return temperature if quantity == "T" else vapour_fraction


def _energy_variable(connection: str, energies: Sequence[Mapping[str, Any]]) -> str:
    for energy in energies:
        if energy["id"] == connection:
            return f"{connection}~{_SLOTS[energy['definition']]}"
    raise _RefusedError("signal_target_absent")


def _probed(connection: str, target: Mapping[str, Any], solved: Solved) -> tuple[float, float]:
    """The probed quantity, and the remainder of the solver's own value of it."""
    if set(target) == {"variable"}:
        return solved.value(target["variable"]), 0.0
    if set(target) == {"signal"}:
        return solved.value(f"{target['signal']}~s"), 0.0
    if set(target) == {"energy"}:
        return solved.value(_energy_variable(target["energy"], solved.energies)), 0.0
    quantity, stream = str(target.get("derived")), solved.streams.get(target.get("stream", ""))
    if quantity not in REMAINDER_BOUND or "component" in target or "phase" in target:
        raise _RefusedError("signal_form_unsupported")
    if stream is None:
        raise _RefusedError("signal_target_absent")
    row, column = f"{connection}#xform", f"{connection}~x[{quantity}]"
    remainder = solved.remainder(row, column, REMAINDER_BOUND[quantity])
    return _derived(quantity, stream, solved.material()), remainder


def _check(signal: Mapping[str, Any], solved: Solved) -> CheckResult:
    connection = str(signal["id"])
    check_id, subject = f"signal.{connection}", f"{connection}~s"
    try:
        carried = solved.value(subject)
        probed, remainder = _probed(connection, signal["from"]["probe"], solved)
        tolerance = solved.tolerance.get(f"{connection}#probe")
        if tolerance is None:
            raise _RefusedError("signal_tolerance_missing")
    except _RefusedError as refused:
        reason = f"{refused}({connection})"
        return unsupported(id=check_id, category=CATEGORY, subject=subject, reason=reason)
    check = evaluated(
        id=check_id,
        category=CATEGORY,
        subject=subject,
        value=(carried - probed) - remainder,
        tolerance=tolerance,
    )
    return replace(check, reason=f"probe {probed!r} {KIND_SI_UNITS[signal['quantity_kind']]}")


def signal_checks(signals: Sequence[Mapping[str, Any]], solved: Solved) -> list[CheckResult]:
    """The row of each signal connection from a probe (module docstring); none without one."""
    return [_check(signal, solved) for signal in signals if "probe" in signal["from"]]
