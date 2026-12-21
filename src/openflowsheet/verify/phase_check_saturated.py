"""The phase check's saturated-β route (F6GAP rulings §2.1, §2.4 items 1 to 3; paydown (2) of
DECISION F6GAP-B9, moved verbatim out of `verify.phase_check`): whether a method is on the
route, the incipient family of a βP edge's empty slot, the signature re-created at an edge, and
C = 1's two-sided saturation row at a β edge. With them `_edge` (W3 rulings §17.7), which
`_recreated` reads, and the check's `TAU_TM` and `CATEGORY`, which the saturation row reads:
this module needs nothing of `verify.phase_check` at run time, and `verify.phase_check`
imports all of them from here. Like it, this module imports nothing of `openflowsheet.phase`,
`material.point_eval` or `material.model` (R-016)."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.verify import CheckResult, unsupported

if TYPE_CHECKING:
    from openflowsheet.verify.phase_check import PhasePoint, _One

#: Q5.R3's τ_tm: a trial is a witness iff its tm* is below −τ_tm.
TAU_TM: Final = 1e-8
CATEGORY: Final = "phase_admissibility"


def _saturated_pair(method: Any, face: Any, components: tuple[str, ...]) -> bool:
    """The saturated-β route (F6GAP rulings §2.1, restated here: the verifier imports nothing
    of `openflowsheet.phase`): a method without a face (not a `NativeProvider`) that lists one
    component and answers `Tsat`; its βP point is the saturated pair at every β."""
    return face is None and len(components) == 1 and "Tsat" in method.describe().properties


def _edge(point: PhasePoint) -> bool:
    """A βP point at β* ∈ {0, 1}, whose `saturation` row applies (W3 rulings §17.7)."""
    return point.spec is not None and point.spec[0] == "beta" and point.spec[1] in (0.0, 1.0)


def _incipient(point: PhasePoint) -> str:
    """The family a βP edge's empty slot holds on the saturated-β route: VAPOR at β* = 0,
    LIQUID at β* = 1 (F6GAP rulings §2.1)."""
    return "VAPOR" if point.spec == ("beta", 0.0) else "LIQUID"


def _recreated(one: _One, reported: tuple[str, ...]) -> tuple[str, ...] | None:
    """At a βP edge on the saturated-β route the claim holds the bulk alone and the point's
    signature is the saturated pair (F6GAP rulings §2.1, §2.4 item 1): the claim's label and
    the incipient family re-created, in the `reported` order where it holds exactly those two
    distinct families, else the claim's label then the incipient (the row then fails). `None`
    elsewhere."""
    if not (one.pair and _edge(one.point) and len(one.labels) == 1):
        return None
    pair = (*one.labels, _incipient(one.point))
    if pair[0] != pair[1] and len(reported) == 2 and set(reported) == set(pair):
        return reported
    return pair


def _saturation_pair(
    one: _One,
    ask: Callable[[str, tuple[str, ...]], dict[str, float] | str],
    lnphi: str,
    reference: float,
    stability: CheckResult,
) -> CheckResult:
    """C = 1 on the saturated-β route at a β edge (F6GAP rulings §2.4 item 3): tm* = ln φ of
    the incipient family (VAPOR at β* = 0, LIQUID at 1) minus the bulk's (`reference`) at the
    claim's (T, P) and the point's amounts, two-sided: |tm*| ≤ τ_tm. Evaluating the incipient
    family is the character check (rulings A4 §12.4: the family is the evaluated model on these
    methods, so `ask(other, ...)` evaluates its own character); no `vapour_like`/`liquid_like`
    value is read. Fails when the incipient is refused at (T, P) or is the claimed bulk."""
    point = one.point
    name = point.point_id
    identifier = f"{CATEGORY}.{name}.saturation"
    if stability.result == "unsupported":
        return unsupported(id=identifier, category=CATEGORY, subject=name, reason=stability.reason)
    other = _incipient(point)
    found = ask(other, (lnphi,))
    if isinstance(found, str) or one.labels == (other,):
        # the incipient refused at (T, P), or claimed as the bulk (its character is the bulk's)
        why = found if isinstance(found, str) else "claimed as the bulk"
        reason = f"phase_check: saturation: {other} at (T, P): {why}"
        return CheckResult(
            id=identifier, category=CATEGORY, subject=name, result="fail", reason=reason
        )
    tm = found[lnphi] - reference
    passed = abs(tm) <= TAU_TM
    return CheckResult(
        id=identifier,
        category=CATEGORY,
        subject=name,
        result="pass" if passed else "fail",
        value=tm,
        tolerance=TAU_TM,
        reason=f"|tm*| = |{tm!r}| (tau_tm {TAU_TM!r}, two-sided); incipient {other}",
    )
