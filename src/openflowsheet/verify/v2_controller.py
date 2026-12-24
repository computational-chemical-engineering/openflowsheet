"""The verifier's own reading of a steady `std.pid` (ADR 0065 D10, Q5.R9; LINE07 F6-WO7b4).

**The condition.** With integral action, limits out_min <= out_max and sigma = +1 for `reverse`,
-1 for `direct`, the steady states of the loop are the solutions of sigma e in N(out), e = sp - pv
and N the normal cone of [out_min, out_max] at out. The claimed `controller_regime` names the face
of the interval the state is on, and each face gives one equation and one inequality:

| claim | equation (check (1), a residual row) | inequality (`condition`) |
| --- | --- | --- |
| `tracking` | e = 0 (the declared row `<pid>.pid`) | out_min <= out <= out_max |
| `saturated_high` | out - out_max = 0 (`<pid>.saturated_high`) | sigma e >= 0 |
| `saturated_low` | out - out_min = 0 (`<pid>.saturated_low`) | sigma e <= 0 |

**The checks.** A saturated claim's equation replaces the declared row in place, in check (1) and in
check (8)'s matrix (`rows`). `phase_admissibility.<pid>.controller_regime` (`checks`) is the amount
by which the inequality is violated at the state, against the certificate tolerance of the signal it
bounds, tau_out for `tracking` and tau_pv for a saturated claim (DECISION F6-WO7b-1). A `tracking`
claim whose inequality holds is held to its equation too, read here from the state: |sigma e| above
tau_pv fails it with |sigma e| as the value (F6 review M2). It is flagged
`near_threshold` within ten tolerances of the regime's edge (Q5.R9, ADR 0007 D2.4). A claim that is
none of the three names, a loop with no claim or with more than one, and a claim for an instance
that is no `std.pid` fail; the declared row is then the one evaluated.

**Independence.** The run chooses its regime by `units_v2/controller.py`; this module does not
import it, so an error there is not certified. It reads the state, the revision's signal connections
as written, and each loop's parameters (a sunk one from the state).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final, Protocol

from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.verify import CheckResult, evaluated, unsupported

__all__ = ["COORDINATE", "Controllers", "Loop", "RegimeRow", "condition"]

#: The F1 coordinate of the run's claim, and the unit it belongs to.
COORDINATE: Final = "controller_regime"
_MODEL: Final = "std.pid"
_TRACKING: Final = "tracking"
#: A saturated claim -> the limit its equation holds `out` at, and the sign sigma e must have.
_SATURATED: Final = {"saturated_high": ("out_max", 1.0), "saturated_low": ("out_min", -1.0)}
_SIGMA: Final = {"reverse": 1.0, "direct": -1.0}
#: Q5.R9's near-threshold band, in tolerances.
_BAND: Final = 10.0


class _Unit(Protocol):
    """What is read of `v2_certificate.UnitTerms`."""

    @property
    def instance(self) -> str: ...
    @property
    def model_id(self) -> str: ...
    @property
    def choices(self) -> Mapping[str, str]: ...
    def parameter(self, name: str, x: Mapping[str, float]) -> float: ...


@dataclass(frozen=True)
class RegimeRow:
    """A saturated claim's equation `x[target] - limit = 0`: its row id, the declared row it
    replaces, out's variable and kind; no `source` (its Jacobian row is +1 at `target`)."""

    row: str
    swapped: str
    target: str
    limit: float
    kind: str
    source: None = None

    def value(self, at: Mapping[str, float]) -> float:
        """The row's residual at `at` (by variable id)."""
        return at[self.target] - self.limit


@dataclass(frozen=True)
class Loop:
    """One `std.pid` at a state: sigma e, out and its limits, out's variable and kind."""

    instance: str
    signed_error: float
    out: float
    limits: Mapping[str, float]
    target: str
    kind: str

    @property
    def declared(self) -> str:
        return f"{self.instance}.pid"

    def saturated(self, regime: str) -> RegimeRow:
        """The equation of the saturated claim `regime`."""
        limit = self.limits[_SATURATED[regime][0]]
        name = f"{self.instance}.{regime}"
        return RegimeRow(name, self.declared, self.target, limit, self.kind)


def condition(loop: Loop, regime: str) -> float:
    """How far `loop` is inside the inequality of `regime` (module docstring): negative by the
    amount of the violation, NaN at a state that holds one."""
    if regime == _TRACKING:
        below, above = loop.out - loop.limits["out_min"], loop.limits["out_max"] - loop.out
        return below if below <= above else above
    return _SATURATED[regime][1] * loop.signed_error


def _loops(
    units: Iterable[_Unit], signals: Sequence[Mapping[str, Any]], at: Mapping[str, float]
) -> dict[str, Loop]:
    """Each `std.pid` instance's loop at the state `at`, in the units' order."""
    into = {(c["to"].get("instance"), c["to"].get("port")): c for c in signals}
    out_of = {(c["from"].get("instance"), c["from"].get("port")): c for c in signals}
    found = {}
    for unit in units:
        if unit.model_id != _MODEL:
            continue
        pv = signal_variable_id(into[unit.instance, "pv"]["id"])
        out = out_of[unit.instance, "out"]
        target = signal_variable_id(out["id"])
        found[unit.instance] = Loop(
            unit.instance,
            _SIGMA[unit.choices["action"]] * (unit.parameter("sp", at) - at[pv]),
            at[target],
            {name: unit.parameter(name, at) for name in ("out_min", "out_max")},
            target,
            out["quantity_kind"],
        )
    return found


class Controllers:
    """The state's controllers and the run's claims on them (module docstring). `tolerance` holds
    the certificate tolerances of the declared rows (pv's kind) and of the saturated rows (out's
    kind), by row id."""

    def __init__(
        self,
        units: Iterable[_Unit],
        signals: Sequence[Mapping[str, Any]],
        claimed: Iterable[tuple[str, str, str]],
        at: Mapping[str, float],
        tolerance: Mapping[str, float],
    ) -> None:
        self._loops, self._tolerance = _loops(units, signals, at), tolerance
        self._claims: dict[str, list[str]] = {}
        for coordinate, subject, regime in claimed:
            if coordinate == COORDINATE:
                self._claims.setdefault(subject, []).append(regime)

    def _regime(self, instance: str) -> str | None:
        """The one claim on `instance` when it is one of the three names, else `None`."""
        claims = self._claims.get(instance, [])
        known = len(claims) == 1 and (claims[0] == _TRACKING or claims[0] in _SATURATED)
        return claims[0] if known else None

    def rows(self) -> dict[str, RegimeRow]:
        """Each saturated claim's row by the declared row it replaces."""
        found = {}
        for instance, loop in self._loops.items():
            regime = self._regime(instance)
            if regime in _SATURATED:
                found[loop.declared] = loop.saturated(regime)
        return found

    def checks(self) -> list[CheckResult]:
        """The regime check of each loop, then a failure per claim on no `std.pid`."""
        found = [self._check(loop) for loop in self._loops.values()]
        undeclared = [s for s in self._claims if s not in self._loops]
        return found + [_failed(subject, "undeclared_coordinate") for subject in undeclared]

    def _check(self, loop: Loop) -> CheckResult:
        regime = self._regime(loop.instance)
        if regime is None:
            claims = "|".join(self._claims.get(loop.instance, ())) or "unclaimed"
            return _failed(loop.instance, f"controller_regime_unknown({claims})")
        # `tracking` bounds out, a saturated claim bounds e
        bounded = loop.declared if regime in _SATURATED else loop.saturated("saturated_high").row
        tolerance = self._tolerance.get(bounded)
        if tolerance is None:
            return unsupported(
                id=_check_id(loop.instance),
                category="phase_admissibility",
                subject=loop.instance,
                reason=f"controller_tolerance_missing({bounded})",
            )
        inside = condition(loop, regime)
        check = evaluated(
            id=_check_id(loop.instance),
            category="phase_admissibility",
            subject=loop.instance,
            value=0.0 if inside >= 0.0 else -inside,
            tolerance=tolerance,
        )
        if check.result == "pass" and regime == _TRACKING:
            check = self._tracked(loop, check)
        if check.result == "fail":
            check = replace(check, reason=f"controller_regime_open({regime})")
        return replace(check, near_threshold=abs(inside) <= _BAND * tolerance)

    def _tracked(self, loop: Loop, check: CheckResult) -> CheckResult:
        """The passing `tracking` check, or e = 0's own when that is what fails: the declared row
        is read off the fresh compile (check (1)), which shares a compiler fault."""
        tolerance = self._tolerance.get(loop.declared)
        if tolerance is None:
            reason = f"controller_tolerance_missing({loop.declared})"
            return replace(check, result="unsupported", value=None, tolerance=None, reason=reason)
        equation = replace(check, value=abs(loop.signed_error), tolerance=tolerance, result="fail")
        return check if abs(loop.signed_error) <= tolerance else equation


def _check_id(instance: str) -> str:
    return f"phase_admissibility.{instance}.{COORDINATE}"


def _failed(instance: str, reason: str) -> CheckResult:
    check = evaluated(
        id=_check_id(instance),
        category="phase_admissibility",
        subject=instance,
        value=1.0,
        tolerance=0.0,
    )
    return replace(check, reason=reason)
