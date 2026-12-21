"""The X09 saturation kernel of `phase.multiphase` (moved verbatim, CH07-M1): T_sat(P) or
P_sat(T) of a pure component and both branches there, the one-phase leg, and Edmister's seed.
The method is multiphase's docstring section "One component: the saturation route" (X09
registration §4); `_pure`, `_pure_spec` and `_pure_beta` stay in multiphase, which imports
`_Saturation`, `_Beyond`, `_SaturationRefusedError`, `_saturation`, `_one_phase` and `_edmister_t`
from here. No saturation is `_SaturationRefusedError("saturation_absent", ...)`, which multiphase
raises as the flash's typed refusal (CH07-M1-RULE-1: this module imports nothing above `phase`)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal

import numpy as np

from openflowsheet.methods.phase_model import (
    LIQUID_LIKE_ABOVE,
    Array,
    PhaseModelEvaluator,
    PhaseModelValues,
)
from openflowsheet.phase.types import FlashError

#: X09 registration §4: the saturation's target on |ln φ^L − ln φ^V|, the step cap of its Newton
#: and of the one-phase leg, and Edmister's constant (the seed's only approximation).
_SAT_TARGET: Final = 1e-12
_SAT_STEPS: Final = 100
#: X09 review S1: the relative margin about the record's critical value of the fixed variable
#: (P_c, or T_c for TBETA) inside which the saturation's bisection runs as before; beyond it a
#: no-saturation case exits early (`_sat_start`).
_SAT_MARGIN: Final = 1e-2
_EDMISTER: Final = 5.373


@dataclass(frozen=True, slots=True)
class _Saturation:
    """T_sat(P) or P_sat(T) of the pure component (`_saturation`) and both branches there."""

    t: float
    p: float
    #: |ln φ^L − ln φ^V| at (t, p): the ln-fugacity residual.
    residual: float
    steps: int
    #: (liquid, vapour): h (J/mol), ∂h/∂T, s (J/(mol K)), ∂s/∂T on the smallest and largest root.
    branches: tuple[tuple[float, float, float, float], tuple[float, float, float, float]]


class _SaturationRefusedError(Exception):
    """A typed refusal of the saturation kernel (`_absent`'s `saturation_absent`). It carries the
    catalogue code and its params; multiphase builds the `Coded` (this module stays below
    `registry` in the layer order, as `methods.isotherm.IsothermRefusedError`)."""

    def __init__(self, code: str, params: Mapping[str, str]) -> None:
        super().__init__(code)
        self.code = code
        self.params = dict(params)


@dataclass(frozen=True, slots=True)
class _Beyond:
    """`_saturation`'s saturation lies outside the box, `above` or below it in the free variable
    (T, or P for TBETA); `message` is the core's out-of-box error (`_spec_bracket`)."""

    above: bool
    message: str


def _saturation(
    face: PhaseModelEvaluator,
    k: int,
    z: Array,
    free: Literal["T", "P"],
    fixed: float,
    box: tuple[float, float],
) -> _Saturation | _Beyond:
    """§4's saturation: f = ln φ^L − ln φ^V on the smallest and largest of three roots, Newton
    in T at fixed P (f' = ∂f/∂T > 0) or in ln P at fixed T (∂f/∂ln P = Z^L − Z^V < 0) from
    Edmister's seed, until |f| ≤ 1e-12. Safeguarded: every evaluation narrows a bracket inside
    `box` (with three roots by the sign of f, `_three_root_step`; with one by its character,
    `_one_root_below`), and a step leaving the bracket is a bisection. The start is
    `_sat_start`'s. A bracket that collapses (1e-12 relative) is classified by `_unsaturated`."""
    model = face.phase_models[0]
    lo, hi, x = _sat_start(face, k, free, fixed, box)
    three = False
    moved = [False, False]  # lo, hi: set by an evaluation
    for step in range(1, _SAT_STEPS + 1):
        t, p = (x, fixed) if free == "T" else (fixed, math.exp(x))
        values = face.evaluate(model, np.array([t]), np.array([p]), z[None])
        nxt = math.nan
        if int(np.count_nonzero(values.present[:, 0])) == 3:
            three = True
            found = _three_root_step(values, k, free, x, t, p, step)
            if isinstance(found, _Saturation):
                return found
            below, nxt = found
        else:
            below = _one_root_below(values, free)
        if below:
            lo = x
        else:
            hi = x
        moved[not below] = True
        if hi - lo <= 1e-12 * abs(hi):
            break
        x = nxt if lo < nxt < hi else 0.5 * (lo + hi)
    else:
        moved = [True, True]  # no collapse: no box end is classified
    where = f"in {step} steps on [{lo!r}, {hi!r}]"
    return _unsaturated(face, k, free, fixed, box, three, moved, where)


def _sat_start(
    face: PhaseModelEvaluator,
    k: int,
    free: Literal["T", "P"],
    fixed: float,
    box: tuple[float, float],
) -> tuple[float, float, float]:
    """`_saturation`'s bracket and start in its variable (T, or ln P): Edmister's seed inside
    the box. Review S1: the fixed variable above the record's critical value by more than
    `_SAT_MARGIN` (relative) is `saturation_absent` without an evaluation; outside that margin
    a seed beyond the box starts at the box end it lies beyond, so one evaluation classifies a
    saturation outside the box; inside the margin the seed beyond the box starts at the middle
    (the bisection, as before)."""
    tc, pc, omega = (float(c[k]) for c in face.critical_constants)  # type: ignore[attr-defined]
    if free == "T":
        lo, hi = box
        x = _edmister_t(face, k, fixed)
    else:
        lo, hi = math.log(box[0]), math.log(box[1])
        x = math.log(pc) + _EDMISTER * (1.0 + omega) * (1.0 - tc / fixed)
    critical = pc if free == "T" else tc
    if fixed > critical * (1.0 + _SAT_MARGIN):
        raise _absent(face, k, free)
    if not lo < x < hi:
        x = 0.5 * (lo + hi) if fixed >= critical * (1.0 - _SAT_MARGIN) else (lo if x <= lo else hi)
    return lo, hi, x


def _absent(face: PhaseModelEvaluator, k: int, free: Literal["T", "P"]) -> _SaturationRefusedError:
    """§4's refusal: no saturation of the component at the fixed variable."""
    variable = "P" if free == "T" else "T"
    return _SaturationRefusedError(
        "saturation_absent", {"component": face.components[k], "variable": variable}
    )


def _unsaturated(
    face: PhaseModelEvaluator,
    k: int,
    free: Literal["T", "P"],
    fixed: float,
    box: tuple[float, float],
    three: bool,
    moved: Sequence[bool],
    where: str,
) -> _Beyond:
    """`_saturation`'s exit without a saturation in the box (X09 review M1). A collapse at a box
    end that no evaluation moved, with the fixed variable below the record's critical value (P_c,
    or T_c for TBETA), puts the saturation beyond that end: `_Beyond`. Otherwise without a
    three-root point there is none, `saturation_absent(<component>, P|T)` (the fixed variable
    named; the collapse strictly inside the box is the supercritical character boundary), and
    with one the solve did not converge (`FlashError`)."""
    tc, pc, _ = (float(c[k]) for c in face.critical_constants)  # type: ignore[attr-defined]
    variable = "P" if free == "T" else "T"
    if not all(moved) and fixed < (pc if free == "T" else tc):
        above = moved[0]
        return _Beyond(above, f"the spec is outside the box {box}: the saturation of "
                              f"{face.components[k]} at {variable} = {fixed!r} lies "
                              f"{'above' if above else 'below'} it")  # fmt: skip
    if not three:
        raise _absent(face, k, free)
    raise FlashError(f"saturation of {face.components[k]} at {variable} = {fixed!r}: no "
                     f"convergence {where}")  # fmt: skip


def _three_root_step(
    values: PhaseModelValues,
    k: int,
    free: Literal["T", "P"],
    x: float,
    t: float,
    p: float,
    step: int,
) -> _Saturation | tuple[bool, float]:
    """One `_saturation` step at a three-root point x (T, or ln P): the saturation when |f| ≤
    1e-12 (its smallest and largest roots checked liquid- and vapour-like), else whether x lies
    below the saturation and Newton's next x (NaN where f' = 0)."""
    ln_phi = values.ln_phi
    f = float(ln_phi.value[0, 0, k] - ln_phi.value[2, 0, k])
    if abs(f) <= _SAT_TARGET:
        character = values.character[:, 0]
        if not character[0] > LIQUID_LIKE_ABOVE >= character[2]:
            raise FlashError(f"saturation at T = {t!r} K, P = {p!r} Pa: the smallest and "
                             f"largest roots have characters {character[0]!r}, "
                             f"{character[2]!r}")  # fmt: skip
        h, s = values.h, values.s
        branches = tuple(
            (float(h.value[r, 0]), float(h.d_t[r, 0]), float(s.value[r, 0]), float(s.d_t[r, 0]))
            for r in (0, 2)
        )
        return _Saturation(t, p, abs(f), step, (branches[0], branches[1]))
    if free == "T":
        slope_f = float(ln_phi.d_t[0, 0, k] - ln_phi.d_t[2, 0, k])
        below = f < 0.0
    else:
        slope_f = p * float(ln_phi.d_p[0, 0, k] - ln_phi.d_p[2, 0, k])
        below = f > 0.0
    return below, (x - f / slope_f if slope_f != 0.0 else math.nan)


def _one_root_below(values: PhaseModelValues, free: Literal["T", "P"]) -> bool:
    """Whether a one-root point lies below the saturation in `_saturation`'s variable: liquid-like
    lies on the low-T, high-P side."""
    liquid = bool(values.character[0, 0] > LIQUID_LIKE_ABOVE)
    return liquid if free == "T" else not liquid


def _one_phase(
    face: PhaseModelEvaluator,
    z: Array,
    p: float,
    target: float,
    name: str,
    t: float,
    bracket: tuple[float, float],
    largest: bool,
) -> tuple[float, int, int]:
    """§4's one-phase leg: Newton in T on y(T) = ŷ (y = h or s per mole, ∂y/∂T > 0) on the
    smallest or `largest` present root, T inside `bracket` (the start clamped into it, review N1;
    a step leaving it bisects), until |ΔT| ≤ 1e-13 T; returns T, its root index there and the
    steps (evaluations)."""
    model = face.phase_models[0]
    lo, hi = bracket
    t = min(max(t, lo), hi)
    for step in range(1, _SAT_STEPS + 1):
        values = face.evaluate(model, np.array([t]), np.array([p]), z[None])
        root = int(np.count_nonzero(values.present[:, 0])) - 1 if largest else 0
        field_ = values.h if name == "h" else values.s
        r = float(field_.value[root, 0]) - target
        if r < 0.0:
            lo = t
        else:
            hi = t
        delta = r / float(field_.d_t[root, 0])
        if abs(delta) <= 1e-13 * t:
            return t - delta, root, step
        t = t - delta if lo < t - delta < hi else 0.5 * (lo + hi)
        if hi - lo <= 1e-13 * hi:
            break
    raise FlashError(f"the one-phase {name} spec {target!r} is not met in the T box {bracket} "
                     f"at P = {p!r} Pa (T = {t!r} K)")  # fmt: skip


def _edmister_t(face: PhaseModelEvaluator, k: int, p: float) -> float:
    """Edmister's T at P (§4's seed); +inf where its denominator is not positive."""
    tc, pc, omega = (float(c[k]) for c in face.critical_constants)  # type: ignore[attr-defined]
    denominator = 1.0 - math.log(p / pc) / (_EDMISTER * (1.0 + omega))
    return tc / denominator if denominator > 0.0 else math.inf
