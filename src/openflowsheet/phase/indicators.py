"""Appearance indicators (ADR 0064 D5; Q5.R8): at C = 1 in closed form (LINE07-slice SL-13), at
C > 1 tracked.

**C = 1.** D5's indicator of an inactive candidate p is ι_p = tm*(W_p) for the next slot of its
family and qualifier. With one component every phase has x = 1 and there is no trial composition to
track, so ι_p is closed form: the Gibbs energy of p against the active phase at the point's (T, P),

    ι_p = (g_p − g_active)/RT = ln f_p − ln f_active = ln φ_p − ln φ_active,

the scalar tm* of `phase.stability` (the reference is the first active phase in signature order).
The attempt contract (`phase/contract.py`) screens every trial with it and closes with
`stability`, and both read `lnphi_<c>` by the same evaluation and subtract in the same order, so a
screen and a closure at one state agree to the bit (ADR 0005 D3: the screen is the closure's
function). A candidate the method refuses at (T, P) (outside the legacy guard's band a metastable
phase is `phase_not_stable`) is the method's admissibility decision (Q5.R5): it is `unanswered`, not
an indicator. At π = 2 = C + 1 every candidate is active and there is no indicator.

**C > 1** (a native method's face; the readings in `docs/F5_DECISIONS.md`). For the next inactive
slot of each tested phase model (Q4.R2's next ordinal), ι_p = tm*(W_p) against the reference plane
of the solved state, W_p *tracked*: at an opening (`open_tracking`) the lowest-tm* converged
non-trivial outcome of the opening's `F5-trials-v1` test on that model (ties by generator order;
under `single`, one W per distinct minimum, ι their least defined one), then at each later
evaluation (`track`) one local Newton solve of the tm* stationarity from the previous W (the trial
set's Newton stage alone, no new search). ι_p is defined where that solve converges to a non-trivial
point with λ_min of the stability matrix at W_p > 0, else it is `indicator_untracked(<point>, <p>)`
(`Untracked`), never a number and never read as a sign: the caller then runs the full trial search.
Closed forms, defined everywhere: a pure solid or one-component confined slot ι = tm_S, a
composition-free-K method ι_V = 1 − Σ z_i K_i and ι_L = 1 − Σ z_i/K_i. None at π = C + 1. ι depends
on the evaluation history (Q5.R8's continuation); it is a function of the opening and the ordered
evaluated inputs.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.material.point_eval import evaluate_state
from openflowsheet.phase.labels import label
from openflowsheet.phase.multiphase import Slot, next_slot, tested
from openflowsheet.phase.stability import (
    TangentPlaneReport,
    pure_component,
    reference_plane,
    stability_matrix,
)
from openflowsheet.phase.trials import (
    TAU_COMP,
    TrialUnansweredError,
    _minimise,
    evaluate_point,
    k_values,
    tm_star,
)
from openflowsheet.phase.types import FlashError, Incipient, StabilityReport

if TYPE_CHECKING:
    from openflowsheet.material.point_eval import EvaluatingMethod
    from openflowsheet.methods.phase_model import PhaseModelEvaluator

__all__ = [
    "UNTRACKED",
    "Indicators",
    "Untracked",
    "indicators",
    "open_tracking",
    "track",
    "tracked_indicators",
]

type Array = NDArray[np.float64]

#: Q5.R8's typed value of an indicator the continuation does not define.
UNTRACKED: Final = "indicator_untracked"


@dataclass(frozen=True, slots=True)
class Untracked:
    """`indicator_untracked(<point>, <p>)` (Q5.R8): a typed value, never a number, never a sign."""

    point: str
    phase: PhaseId
    reason: str

    def render(self) -> str:
        return f"{UNTRACKED}({self.point}, {self.phase.render()})"


@dataclass(frozen=True, slots=True)
class Indicators:
    """ι_p of each inactive candidate the method answers at (T, P), in candidate order, and the
    candidates it refuses there with its reason. `flagged` when some ι_p < 0 (ADR 0005 D3: the
    trial asks the kernel for its set). At C > 1 (module docstring) `tracked` holds the W_p
    behind each ι_p, `untracked` the slots whose ι is `indicator_untracked`, and `closure` the
    full trial search such a slot falls to; its witness flags too."""

    temperature: float
    pressure: float
    iota: tuple[tuple[PhaseId, float], ...]
    unanswered: tuple[tuple[PhaseId, str], ...] = ()
    tracked: tuple[Incipient, ...] = ()
    untracked: tuple[Untracked, ...] = ()
    closure: StabilityReport | None = None

    @property
    def flagged(self) -> bool:
        if any(value < 0.0 for _, value in self.iota):
            return True
        return self.closure is not None and self.closure.witness is not None


def indicators(
    method: EvaluatingMethod,
    n: tuple[float, ...],
    temperature: float,
    pressure: float,
    active: PhaseSet,
    candidates: PhaseSet,
    context: EvaluationContext,
) -> Indicators:
    """ι of `candidates` outside `active` at (T, P) (module docstring). Raises `FlashError` when
    the method refuses the reference phase there or does not offer `lnphi_<c>`."""
    (component,) = [c for c, amount in zip(method.describe().components, n, strict=True) if amount]
    item = f"lnphi_{component}"
    if item not in method.describe().properties:
        raise FlashError(f"indicators: {item} is not offered by the method")

    def ln_phi(phase: PhaseId) -> float | str:
        found = evaluate_state(method, phase.family, n, temperature, pressure, (item,), context)
        return found if isinstance(found, str) else float(found.values[item])

    reference = ln_phi(active[0])
    if isinstance(reference, str):
        raise FlashError(f"indicators: {active[0].render()} refused: {reference}")
    iota: list[tuple[PhaseId, float]] = []
    unanswered: list[tuple[PhaseId, str]] = []
    for phase in candidates:
        if phase in active:
            continue
        value = ln_phi(phase)
        if isinstance(value, str):
            unanswered.append((phase, value))
        else:
            iota.append((phase, value - reference))
    return Indicators(temperature, pressure, tuple(iota), tuple(unanswered))


# -- C > 1: tracked indicators (ADR 0064 D5; Q5.R8) ---------------------------------------------


def _undefined(
    face: PhaseModelEvaluator,
    model: str,
    t: float,
    p: float,
    w: Array,
    root: int,
    ln_v: float,
    converged: bool,
    phases: Sequence[tuple[str, Array, float]],
) -> str:
    """Why the stationary point W of `model` defines no ι (empty when it does): not converged,
    trivial (within τ_comp of an active phase of the same model and, under FLUID, of its root's
    ln v; Q5.R3), or not a local minimum (λ_min of the stability matrix at W ≤ 0)."""
    if not converged:
        return "not converged"
    x = w / w.sum()
    single = face.fluid_model == "single"
    for active_model, xa, ln_va in phases:
        if active_model != model or float(np.max(np.abs(x - xa))) > TAU_COMP:
            continue
        if single and abs(ln_v - ln_va) > TAU_COMP:
            continue
        return "trivial"
    if stability_matrix(face, model, t, p, w, root)[0] <= 0.0:
        return "not a local minimum"
    return ""


def _scalar(
    face: PhaseModelEvaluator, phase: PhaseId, model: str, t: float, p: float, d: Array
) -> Incipient:
    """A pure solid's or a one-component confined slot's ι = tm* = ln φ_k(pure) − d_k."""
    k = face.components.index(str(pure_component(model)))
    pure = np.zeros(len(face.components))
    pure[k] = 1.0
    at = evaluate_point(face, model, t, p, pure)
    return Incipient(phase, model, "pure", tuple(pure), at.root, float(at.ln_phi[k] - d[k]))


def _closed_k(face: PhaseModelEvaluator, model: str, t: float, p: float, z: Array) -> float:
    """SYN-001's composition-free K: ι_V = 1 − Σ z_i K_i, ι_L = 1 − Σ z_i/K_i."""
    k, _ = k_values(face, t, p, z)
    assert k is not None
    return 1.0 - float(np.dot(z, k)) if model == "VAPOR" else 1.0 - float(np.dot(z, 1.0 / k))


def open_tracking(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    t: float,
    p: float,
    report: TangentPlaneReport,
) -> tuple[Incipient, ...]:
    """Q5.R8 at an opening: W_p of the next inactive slot of each tested phase model at the
    opened state `slots` at (t, p), from its `F5-trials-v1` test `report` (module docstring).
    Empty at π = C + 1."""
    active, models = tested(face, slots)
    plane = reference_plane(face, t, p, active)
    if len(active) > int(np.count_nonzero(plane.on)):
        return ()
    held = {s.model for s in slots}
    closed_k = getattr(face, "composition_free_k", False) and {"VAPOR", "LIQUID"} <= set(models)
    found: list[Incipient] = []
    for model in models:
        if pure_component(model) is not None:
            k = face.components.index(str(pure_component(model)))
            if model not in held and plane.on[k]:
                found.append(_scalar(face, label(model), model, t, p, plane.d))
            continue
        phase = next_slot(slots, model)
        if closed_k and model in ("VAPOR", "LIQUID"):
            if model not in held:  # a second slot of an ideal model never splits (DECISION)
                iota = _closed_k(face, model, t, p, plane.z)
                found.append(Incipient(phase, model, "composition_free_k", (), 0, iota))
            continue
        reached = [o for o in report.trials if o.model == model and o.reached is None]
        if face.fluid_model == "single":
            picked = [m for m in report.minima if m.model == model and m.converged]
        else:
            stationary = [o for o in reached if o.converged]
            least = min((o.tm for o in stationary), default=None)
            picked = [next(o for o in stationary if o.tm == least)] if stationary else []
        if not picked:
            found.append(Incipient(phase, model, "trial", (), 0, None, "no non-trivial minimum"))
        for o in picked:
            w = np.array(o.w)
            why = _undefined(face, model, t, p, w, o.root, o.ln_v, True, plane.phases)
            found.append(Incipient(phase, model, "trial", o.w, o.root, None if why else o.tm, why))
    return tuple(found)


def track(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    t: float,
    p: float,
    previous: Sequence[Incipient],
) -> tuple[Incipient, ...]:
    """`previous` continued to the solved state `slots` at (t, p): each `trial` W by one local
    Newton solve of the tm* stationarity from the previous W, the closed forms recomputed."""
    if not previous:
        return ()
    active, _ = tested(face, slots)
    plane = reference_plane(face, t, p, active)
    found: list[Incipient] = []
    for entry in previous:
        if entry.kind == "pure":
            found.append(_scalar(face, entry.phase, entry.model, t, p, plane.d))
            continue
        if entry.kind == "composition_free_k":
            found.append(replace(entry, iota=_closed_k(face, entry.model, t, p, plane.z)))
            continue
        if not entry.w:
            found.append(entry)
            continue
        start = np.array(entry.w)
        if not np.array_equal(start > 0.0, plane.on):
            found.append(replace(entry, iota=None, reason="the support changed"))
            continue
        try:
            w, point, converged, _, _ = _minimise(
                face, entry.model, t, p, plane.d, plane.on, start, successive=0
            )
        except TrialUnansweredError:  # an absent root while continuing W (D5; note 5.3)
            found.append(replace(entry, iota=None, reason="no present root at an iterate"))
            continue
        why = _undefined(
            face, entry.model, t, p, w, point.root, point.ln_v, converged, plane.phases
        )
        iota = None if why else tm_star(w, point.ln_phi, plane.d, plane.on)
        found.append(replace(entry, w=tuple(float(v) for v in w), root=point.root, iota=iota,
                             reason=why))  # fmt: skip
    return tuple(found)


def tracked_indicators(point: str, t: float, p: float, tracked: Sequence[Incipient]) -> Indicators:
    """The screen's `Indicators` of the tracked entries: per next slot, in entry order, ι the
    least defined one (FLUID: one W per distinct minimum), else `indicator_untracked`."""
    iota: list[tuple[PhaseId, float]] = []
    untracked: list[Untracked] = []
    for phase in dict.fromkeys(e.phase for e in tracked):
        entries = [e for e in tracked if e.phase == phase]
        defined = [e.iota for e in entries if e.iota is not None]
        if defined:
            iota.append((phase, min(defined)))
        else:
            untracked.append(Untracked(point, phase, entries[0].reason))
    return Indicators(t, p, tuple(iota), (), tuple(tracked), tuple(untracked))
