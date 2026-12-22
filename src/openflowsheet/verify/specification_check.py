"""The declared specification check of a v2-compiled run (ADR 0065 D3, D4 as amended by
Amendment 6 and Amendment VR; ruling `docs/derivations/VR-verification-repairs.md` §4.2).

One required row `specification.<S>` (category `specification`) per specification of the
revision, in document order, judged at the tolerance the revision declares. The verifier reads the
declarations as written and reconstructs, independently of the compiled parameter `<S>~p`:

- the target `t`: `unit-conversion-v2` of (`value`, `unit`, `kind`), the binding's call (ADR 0016
  D2, D5), so the check is a reader of D5's kind;
- the actual: `x[v]` for `{variable: v}`; for `{derived: X, stream: S'}` the stream's X at first
  order, `x[<S>~x[X]] - r/J`, `r` the fresh residual of the X-form row `<S>#xform` and `J` its
  fresh Jacobian entry in column `<S>~x[X]` (§9 Q2);
- for a `{signal: c}` target the actual is `x[<c>~s]`, for an `{energy: c}` one the connection's
  own `x[<c>~Q]` (declared kind `heat_rate`) or `x[<c>~W]` (`power`), the flow from its `from` to
  its `to` unit (L07-SPEC1 S1-R5); for a specification a signal sinks into
  (ADR 0065 D10, the connections as written) the target `t` is `x[<c>~s]`, not the declared value;
- the error `e = x[v] - t`, or `fl(fl(x[<S>~x[X]] - t) - fl(r/J))` in that order, a signed zero
  normalised to `+0.0`;
- the tolerance `τ = RN(a·D(absolute) + D(relative)·s)` in exact rationals with one rounding (ADR
  0016 D1.3: the unit's linear part `a` only, no offset; `D(v)` the shortest decimal of `v`), `s =
  a·D(scale)` when a scale is declared, else `|t|` (the target in SI, a registered value; §9 Q1);
  an absent `relative` counts as 0.

It is judged `|e| <= τ` (`verify.evaluated`, its near-threshold flag included): `value` is `e`,
`tolerance` is `τ`, `reference` is `s`, `subject` the target's variable id (`<S>~x[X]` for a derived
target), `reason` `target <repr(t)> <SI unit>` (§9 Q5: no new certificate field). A specification
whose row (`<S>#spec` or `<S>#xform`) a form the verifier selects swaps (sheet C5), or a derived one
whose point `<S>#xp` is dormant in `x`, is `not_applicable(ZERO_FLOW)`; a variable target pinned to
0.0 is evaluated. §4.2's refusals are `unsupported` with the reason naming the specification, and
a compiled `<S>#spec` row with no declaration is `unsupported(specification_declaration_missing)`.

The policy's row `residual.<S>#spec` is not this module's: both rows are required, so a declared
tolerance can only tighten. Nothing here enters `model_version`, `constants_sha256` or a scale
(F6-S1 R1); the unit rows are read from the public `units.CONVERSION_ROWS`.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.material.vid import VariableId
from openflowsheet.units import (
    CONVERSION_ROWS,
    KIND_SI_UNITS,
    UnitConversionError,
    convert_input_value,
)
from openflowsheet.units_v2.compile import point_id, specification_row_id, xform_row_id
from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.verify import CheckResult, dormant, evaluated, unsupported

__all__ = [
    "applied_tolerance",
    "check_specification",
    "specification_checks",
]

CATEGORY: Final = "specification"
#: `units_v2.compile`'s XP point name (sheet C3): the derived point is `<S>#xp`.
_XP_POINT: Final = "xp"
#: A `{derived}` target's own members besides `derived` and `stream`; `component` and `phase`
#: are not lowered (`units_v2.binding`), so the check refuses them too.
_UNLOWERED: Final = ("component", "phase")

#: A Jacobian entry by (row id, column id); `None` when the row or the column is absent.
Jacobian = Callable[[str, str], float | None]


def _decimal(value: float) -> Fraction:
    """ADR 0016 D2's `D(v)`: the shortest decimal that rounds to `v`, as an exact rational."""
    return Fraction(repr(float(value)))


def _signed(value: float) -> float:
    """A signed zero normalised to `+0.0`."""
    return 0.0 if value == 0.0 else value


def _refused(sid: str, subject: str, code: str) -> CheckResult:
    return unsupported(
        id=f"specification.{sid}", category=CATEGORY, subject=subject, reason=f"{code}({sid})"
    )


def applied_tolerance(
    tolerance: Mapping[str, Any], kind: str, unit: str, target: float
) -> tuple[float, float] | None:
    """`(τ, s)` of a declared `tolerance` on a target `target` (SI) declared in `unit` of `kind`
    (module docstring), or `None` when it cannot be converted as a difference: a `mass_to_molar`
    row, an absent or invalid member, or a result that is not a finite binary64."""
    if unit == KIND_SI_UNITS.get(kind):
        a = Fraction(1)
    else:
        row = CONVERSION_ROWS.get((kind, unit))
        if row is None or row.rule == "mass_to_molar":
            return None
        a = row.a
    absolute = tolerance.get("absolute")
    relative = tolerance.get("relative", 0.0)
    scale = tolerance.get("scale")
    members = [absolute, relative] + ([] if scale is None else [scale])
    if any(not isinstance(m, int | float) or isinstance(m, bool) for m in members):
        return None
    if any(not math.isfinite(m) or m < 0 for m in members) or (scale is not None and scale <= 0):
        return None
    assert absolute is not None
    s = a * _decimal(scale) if scale is not None else abs(Fraction(target))
    try:
        tau = float(a * _decimal(absolute) + _decimal(relative) * s)
        reference = float(s)
    except OverflowError:
        return None
    return tau, reference


def _form(declaration: Mapping[str, Any]) -> bool:
    """§4.2's first refusal: a `fixed` specification with a value and a `{variable}`,
    `{derived}`, `{signal}` or `{energy}` target (the forms the binding lowers)."""
    if declaration.get("role") != "fixed" or "bounds" in declaration:
        return False
    if "value" not in declaration:
        return False
    target = declaration.get("target")
    if not isinstance(target, Mapping):
        return False
    if "derived" in target:
        return "stream" in target and not any(k in target for k in _UNLOWERED)
    return set(target) in ({"variable"}, {"signal"}, {"energy"})


def _subject(sid: str, target: Any, kind: Any) -> str:
    """The target's variable id: `<S>~x[X]` for a derived one, `<c>~s` for a signal, `<c>~Q` or
    `<c>~W` (declared `kind` `power`) for an energy connection."""
    if not isinstance(target, Mapping):
        return ""
    if target.get("derived") is not None:
        return VariableId(tuple(sid.split("/")), "x", (str(target["derived"]),)).render()
    if "signal" in target:
        return signal_variable_id(str(target["signal"]))
    if "energy" in target:
        return f"{target['energy']}~{'W' if kind == 'power' else 'Q'}"
    return str(target.get("variable", ""))


def _target(
    declaration: Mapping[str, Any], state: Mapping[str, float], subject: str, signal: str | None
) -> tuple[float, tuple[float, float]] | CheckResult:
    """The target `t` of a declaration of a lowered form (SI; a sinking `signal`'s `x[<c>~s]`)
    with its applied `(τ, s)`, or §4.2's refusal."""
    sid, unit, kind = str(declaration.get("id")), declaration.get("unit"), declaration.get("kind")
    if not isinstance(kind, str) or kind not in KIND_SI_UNITS or not isinstance(unit, str):
        return _refused(sid, subject, "specification_unit_unsupported")
    try:
        found, _ = convert_input_value(sid, declaration["value"], unit, kind, kind, "", None, {})
    except UnitConversionError as error:
        code = "value" if error.reason == "value" else "unit"
        return _refused(sid, subject, f"specification_{code}_unsupported")
    if signal is not None and signal not in state:
        return _refused(sid, signal, "specification_target_absent")
    t = float(found if signal is None else state[signal])
    tolerance = declaration.get("tolerance")
    applied = (
        applied_tolerance(tolerance, kind, unit, t) if isinstance(tolerance, Mapping) else None
    )
    if applied is None:
        return _refused(sid, subject, "specification_tolerance_unsupported")
    return t, applied


def check_specification(
    declaration: Mapping[str, Any],
    state: Mapping[str, float],
    *,
    swapped: frozenset[str] = frozenset(),
    asleep: frozenset[str] = frozenset(),
    residual: Mapping[str, float] | None = None,
    jacobian: Jacobian | None = None,
    signal: str | None = None,
) -> CheckResult:
    """The row `specification.<S>` of one declaration (module docstring). `state` is `x` by
    variable id; `swapped` the row ids the verifier's selected forms swap; `asleep` the point ids
    dormant in `x`; `residual` and `jacobian` the fresh compile's, read for a derived target
    only; `signal` the variable `<c>~s` of a signal that sinks into the specification (ADR 0065
    D10: the target is `x[<c>~s]` in place of the declared value)."""
    sid = str(declaration.get("id"))
    target = declaration.get("target")
    derived = target.get("derived") if isinstance(target, Mapping) else None
    subject = _subject(sid, target, declaration.get("kind"))
    if not _form(declaration):
        return _refused(sid, subject, "specification_form_unsupported")
    judged = _target(declaration, state, subject, signal)
    if isinstance(judged, CheckResult):
        return judged
    t, (tau, reference) = judged
    rows = {specification_row_id(sid)} | ({xform_row_id(sid)} if derived is not None else set())
    if rows & swapped or (derived is not None and point_id(sid, _XP_POINT) in asleep):
        return dormant(id=f"specification.{sid}", category=CATEGORY, subject=subject)
    if subject not in state:
        code = "specification_derived_unavailable" if derived else "specification_target_absent"
        return _refused(sid, subject, code)
    x = float(state[subject])
    if derived is None:
        e = _signed(x - t)
    else:
        row = xform_row_id(sid)
        r = None if residual is None else residual.get(row)
        j = None if jacobian is None else jacobian(row, subject)
        if r is None or j is None:
            return _refused(sid, subject, "specification_derived_unavailable")
        if j == 0.0 or not math.isfinite(j) or not math.isfinite(r):
            return _refused(sid, subject, "specification_derived_degenerate")
        e = _signed((x - t) - r / j)
    check = evaluated(
        id=f"specification.{sid}",
        category=CATEGORY,
        subject=subject,
        value=e,
        tolerance=tau,
        reference=reference,
    )
    return replace(check, reason=f"target {t!r} {KIND_SI_UNITS[declaration['kind']]}")


def specification_checks(
    declarations: Sequence[Mapping[str, Any]],
    state: Mapping[str, float],
    *,
    compiled: Sequence[str],
    swapped: frozenset[str],
    asleep: frozenset[str],
    residual: Mapping[str, float],
    jacobian: Jacobian,
    sinks: Mapping[str, str] = MappingProxyType({}),
) -> list[CheckResult]:
    """Every declaration's row in document order (`sinks`: specification id -> the variable of
    the signal sinking into it), then `unsupported(specification_declaration_missing(<S>))` for
    each compiled row `<S>#spec` (in `compiled`, the fresh compile's row ids) that no declaration
    names."""
    found = [
        check_specification(
            d,
            state,
            swapped=swapped,
            asleep=asleep,
            residual=residual,
            jacobian=jacobian,
            signal=sinks.get(str(d.get("id"))),
        )
        for d in declarations
    ]
    declared = {str(d.get("id")) for d in declarations}
    suffix = specification_row_id("")
    for row in compiled:
        sid = row.removesuffix(suffix)
        if row.endswith(suffix) and sid not in declared:
            found.append(_refused(sid, row, "specification_declaration_missing"))
    return found
