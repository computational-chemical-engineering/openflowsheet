"""The phase check's reads of a face that need nothing of `verify.phase_check` at run time
(CH07-PC). Moved verbatim: a slot's family, a root's closure character, the phases β counts,
the trial attaining a search's value, the closed-form trials at composition-free K, a `split`
face's answers at a one-component support and a `single` slot's held root index. Split out of
`_many` and `_not_canonical`: each active phase's read on its root, the equilibrium row's worst
ln f difference and the normalised compositions of D4.2's `duplicate`. `verify.phase_check`
imports them from here. Like it, this module imports nothing of `openflowsheet.phase`,
`material.point_eval` or `material.model` (R-016). F5-W5b moved a `single` face's root reads here
(`_roots`, `_fluid`, their two constants), which also read a confined fluid's own model."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE, held_root

if TYPE_CHECKING:
    from openflowsheet.verify.phase_check import PhasePoint, _One
    from openflowsheet.verify.tpd_search import SearchResult

#: The family of a `single` method's fluid model (`phase/labels.py`): one chain, slots `FLUID`,
#: `FLUID.2`, ...
FLUID: Final = "FLUID"
#: "The same root" in ln v (the solver's `TAU_COMP`, restated): a present root within it of an
#: active slot's root is that slot, not an inactive candidate.
TAU_SAME_ROOT: Final = 1e-6


@dataclass(frozen=True, slots=True)
class _Frame:
    """A C > 1 point's slots on the method's face (`_framed`), as `_many` checks them and
    `_claimed` hands them to D4.1's search: each slot's family, the face's order of the method's
    components, each slot's root and support (the method's component indices its model holds)."""

    description: Any
    components: tuple[str, ...]
    candidates: tuple[str, ...]
    labels: tuple[str, ...]
    single: bool
    face: Any
    families: list[str]
    order: list[int]
    roots: tuple[int, ...]
    holds: list[frozenset[int]]


def _family(label: str, candidates: Sequence[str]) -> str | None:
    """The family of a first, unqualified slot that is one of `candidates`, else `None`."""
    return label if label in candidates else None


def _character(values: Any, root: int) -> str:
    """A root's closure character from the face's Π (`methods.phase_model`, Q5.A10)."""
    return "liquid_like" if float(values.character[root, 0]) > LIQUID_LIKE_ABOVE else "vapour_like"


def _counted_many(
    active: Sequence[tuple[Any, int]],
    families: Sequence[str | None],
    candidates: Sequence[str],
    single: bool,
) -> list[bool] | None:
    """Which active phases β counts: on a `single` face (`active`: each slot's answers and root)
    the `vapour_like` slots, on a face with a VAPOR model its phases; `None` where the face
    names no β phase (a `split` method without VAPOR: its points are refused at registration)."""
    if single:
        return [_character(values, root) == "vapour_like" for values, root in active]
    return [family == "VAPOR" for family in families] if "VAPOR" in candidates else None


def _attaining(found: SearchResult | None) -> tuple[str, tuple[float, ...], int, float] | None:
    """The trial attaining a search's value: its witness, else its stationary end of least tm*
    (model, W in the face's order, root, tm*); `None` without either."""
    if found is None:
        return None
    if found.witness is not None:
        witness = found.witness
        return witness.model, witness.w, witness.root, witness.tm
    for end in found.ends:
        if end.end == "stationary" and end.tm == found.value:
            return end.model, end.w, end.root, end.tm
    return None


def _slot_family(label: str, candidates: Sequence[str]) -> str | None:
    """The family of an unconfined fluid slot (`<family>`, `<family>.<k>`) of a `split`
    method whose family is one of `candidates`, else `None` (a confined, solid or adsorbed
    slot, whose C > 1 check is not built)."""
    head, _, ordinal = label.partition(".")
    if "(" in label or head not in candidates:
        return None
    return head if not ordinal or ordinal.isdigit() else None


def _confined_models(face: Any) -> tuple[str, ...]:
    """A `single` face's confined fluid models `FLUID(<c>)`, each with its declared support."""
    return tuple(m for m in getattr(face, "supports", {}) if m.startswith("FLUID("))


def _single_family(label: str, face: Any) -> str | None:
    """The model of a `single` method's fluid slot: FLUID of its unconfined chain, `FLUID(<c>)`
    of a first confined slot whose support the face declares, else `None`."""
    return _fluid(label) or (label if label in _confined_models(face) else None)


def _face_amounts(one: _One) -> list[float]:
    """The point's amounts at C = 1 in the face's component order (the method's without one)."""
    if one.face is None or sorted(one.face.components) != sorted(one.components):
        return list(one.point.n)
    return [one.point.n[one.components.index(c)] for c in one.face.components]


def _fluid(label: str) -> str | None:
    """`FLUID` for an unconfined slot of a `single` method's chain (`FLUID`, `FLUID.<k>`)."""
    head, _, ordinal = label.partition(".")
    return FLUID if head == FLUID and (not ordinal or ordinal.isdigit()) else None


def _closed_forms(
    face: Any,
    point: PhasePoint,
    phases: list[tuple[str, str, int, tuple[float, ...]]],
) -> Iterator[tuple[str, tuple[float, ...]]]:
    """At a method declaring composition-free K (Q5.R4's `exact` at C > 1), each inactive
    model's one stationary point W_i = exp(d_i − ln φ_i^trial), d_i = ln x_i + ln φ_i(x) of the
    first active phase (its tm* is 1 − Σ W_i), in the face's component order; else nothing."""
    if not getattr(face, "composition_free_k", False):
        return
    _, family, root, x = phases[0]
    held = {model for _, model, _, _ in phases}
    t, p = np.array([point.temperature]), np.array([point.pressure])
    reference = face.evaluate(family, t, p, np.array([x])).ln_phi.value[root, 0]
    for model in face.phase_models:
        if model in held:
            continue
        ln_phi = face.evaluate(model, t, p, np.array([x])).ln_phi.value[0, 0]
        yield (
            model,
            tuple(
                math.exp(math.log(x[k]) + float(reference[k]) - float(ln_phi[k]))
                if x[k] > 0.0
                else 0.0
                for k in range(len(x))
            ),
        )


def _models(
    face: Any,
    point: PhasePoint,
    components: Sequence[str],
    component: str,
    labels: tuple[str, ...],
    lnphi: str,
) -> tuple[
    Callable[[str, tuple[str, ...]], dict[str, float] | str],
    Callable[[], Iterator[tuple[str, dict[str, float] | str]]],
]:
    """A `split` method's answers at (T, P) on its face at a one-component support (ruling 9):
    each phase model evaluated once at the point's amounts (the face's component order, an absent
    component +0.0) on its one root; an active label by its model, every other model of the face
    an inactive candidate. A model the face does not hold, or without its root, is refused."""
    held = sorted(face.components) == sorted(components)
    # the point's amounts in the face's order; an absent component's −0.0 normalised to +0.0
    amounts = [point.n[components.index(c)] for c in face.components] if held else []
    n = np.array([[a if a != 0.0 else 0.0 for a in amounts]], dtype=float)
    k = face.components.index(component) if held else -1
    reads = _ModelReads(face, point, labels, lnphi, held, n, k, {})
    return reads.answer, reads.trials


@dataclass(frozen=True, slots=True)
class _ModelReads:
    """A `split` face's answers at (T, P) (`_models`): the face, the point, its labels, the item
    `lnphi` of component index `k`, whether the face holds the method's components, the point's
    amounts in the face's order and each model's evaluation once made (`found`)."""

    face: Any
    point: PhasePoint
    labels: tuple[str, ...]
    lnphi: str
    held: bool
    n: Any
    k: int
    found: dict[str, Any]

    def answer(self, label: str, items: tuple[str, ...]) -> dict[str, float] | str:
        face, point, found = self.face, self.point, self.found
        if not self.held or label not in face.phase_models:
            return f"model_absent: {label} on the face's {face.phase_models}, {face.components}"
        if label not in found:
            found[label] = face.evaluate(
                label, np.array([point.temperature]), np.array([point.pressure]), self.n
            )
        values = found[label]
        if not bool(values.present[0, 0]):
            return f"root_absent: no root 0 at T={point.temperature!r}, P={point.pressure!r}"
        return {
            item: float(values.ln_phi.value[0, 0, self.k])
            if item == self.lnphi
            else float(getattr(values, item).value[0, 0])
            for item in items
        }

    def trials(self) -> Iterator[tuple[str, dict[str, float] | str]]:
        for model in self.face.phase_models:
            if model not in self.labels:
                yield model, self.answer(model, (self.lnphi,))


def _fluid_values(face: Any, point: PhasePoint) -> Any:
    """A `single` face's FLUID answers at the point's (T, P) and amounts (C = 1: x_p is z)."""
    return _values(face, FLUID, point)


def _values(face: Any, model: str, point: PhasePoint) -> Any:
    """The face's answers on `model` at the point's (T, P) and amounts."""
    return face.evaluate(
        model,
        np.array([point.temperature]),
        np.array([point.pressure]),
        np.array([point.n], dtype=float),
    )


def _roots(
    face: Any,
    point: PhasePoint,
    component: str,
    labels: tuple[str, ...],
    lnphi: str,
) -> tuple[
    Callable[[str, tuple[str, ...]], dict[str, float] | str],
    Callable[[], Iterator[tuple[str, dict[str, float] | str]]],
]:
    """A `single` method's answers at (T, P), one call of its face per model holding the
    component: the active slot of a label on the state's root, and every other present root (a
    confined model's under its own name) as an inactive candidate."""
    values = {
        model: _values(face, model, point)
        for model in (FLUID, *_confined_models(face))
        if component in getattr(face, "supports", {}).get(model, face.components)
    }
    k = face.components.index(component)
    # the active slots' held roots, each read on its density branch (rulings §12)
    models = [_fluid(label) or label for label in labels]
    read = [
        held_root(values[m], r) if m in values else None
        for m, r in zip(models, point.roots, strict=True)
    ]
    reads = _RootReads(values, point, labels, lnphi, k, models, read)
    return reads.answer, reads.trials


@dataclass(frozen=True, slots=True)
class _RootReads:
    """A `single` face's answers at (T, P) (`_roots`): each model's evaluation (`values`), the
    point, its labels, the item `lnphi` of component index `k`, each active slot's model
    (`models`) and its held root read on its density branch (`read`, `None`: absent)."""

    values: dict[str, Any]
    point: PhasePoint
    labels: tuple[str, ...]
    lnphi: str
    k: int
    models: list[str]
    read: list[int | None]

    def at(self, model: str, root: int, items: tuple[str, ...]) -> dict[str, float]:
        values = self.values[model]
        return {
            item: float(values.ln_phi.value[root, 0, self.k])
            if item == self.lnphi
            else float(getattr(values, item).value[root, 0])
            for item in items
        }

    def answer(self, label: str, items: tuple[str, ...]) -> dict[str, float] | str:
        point = self.point
        index = self.labels.index(label)
        root, at_root = point.roots[index], self.read[index]
        if at_root is None:
            return f"root_absent: no root {root} at T={point.temperature!r}, P={point.pressure!r}"
        return self.at(self.models[index], at_root, items)

    def trials(self) -> Iterator[tuple[str, dict[str, float] | str]]:
        for model, values in self.values.items():
            slots = zip(self.models, self.read, strict=True)
            for root in _inactive(values, {r for m, r in slots if m == model and r is not None}):
                name = f"root[{root}]" if model == FLUID else model
                yield name, self.at(model, root, (self.lnphi,))


def _inactive(values: Any, active: set[int]) -> list[int]:
    """The present roots that are no active slot's: neither its index nor, by the solver's
    same-root rule, within `TAU_SAME_ROOT` of it in ln v."""

    def ln_v(root: int) -> float:
        return math.log(float(values.v.value[root, 0]))

    held = [ln_v(r) for r in sorted(active)]
    others = [r for r, here in enumerate(values.present[:, 0]) if bool(here) and r not in active]
    return [
        r for r in others if not (held and min(abs(ln_v(r) - h) for h in held) <= TAU_SAME_ROOT)
    ]


def _read_index(
    face: Any, family: str, point: PhasePoint, w: tuple[float, ...], root: int, single: bool
) -> int | str:
    """The root index a `single` slot's held `root` reads at (T, P, w) on its density branch (W3
    rulings §12 rule 2, §16.4), else the `root_absent` refusal; a `split` family's `root` as is."""
    if not single:
        return root
    t, p = np.array([point.temperature]), np.array([point.pressure])
    read = held_root(face.evaluate(family, t, p, np.array([w])), root)
    if read is None:
        return f"root_absent: no root {root} at T={point.temperature!r}, P={point.pressure!r}"
    return read


def _active_reads(frame: _Frame, point: PhasePoint) -> tuple[list[tuple[Any, int]], str | None]:
    """Each active phase on its root at its composition (the face's component order): its
    answers and held root, up to the first whose root is absent, with that refusal (else
    `None`); an absent root leaves equilibrium, spec and stability unsupported (`_many`)."""
    active: list[tuple[Any, int]] = []
    for label, family, root, x in zip(
        frame.labels, frame.families, frame.roots, point.compositions, strict=True
    ):
        values = frame.face.evaluate(
            family,
            np.array([point.temperature]),
            np.array([point.pressure]),
            np.array([[x[j] for j in frame.order]], dtype=float),
        )
        read = held_root(values, root)  # the held root on its density branch (rulings §12)
        if read is None:
            absent = (
                f"phase_check: {label} refused at (T, P): root_absent: no root {root} at "
                f"T={point.temperature!r}, P={point.pressure!r}"
            )
            return active, absent
        active.append((values, read))
    return active, None


def _worst(
    point: PhasePoint,
    frame: _Frame,
    active: Sequence[tuple[Any, int]],
    totals: Sequence[float],
) -> float:
    """Equilibrium: ln x_i + ln φ_i of every phase holding i against the first phase holding it,
    i within each phase's support only; a component of p's support present in the point
    (z_i > 0) with n_p,i exactly 0.0 has ln f_p,i = −inf: the row fails, value inf."""
    first: dict[int, float] = {}
    worst = 0.0
    for (values, root), x, total, support in zip(
        active, point.compositions, totals, frame.holds, strict=True
    ):
        for k, i in enumerate(frame.order):
            if i not in support:
                continue
            if x[i] == 0.0 and point.n[i] > 0.0:
                worst = math.inf
                continue
            if x[i] <= 0.0:
                continue
            ln_f = math.log(x[i] / total) + float(values.ln_phi.value[root, 0, k])
            if i not in first:
                first[i] = ln_f
            elif abs(ln_f - first[i]) > abs(worst):
                worst = ln_f - first[i]
    return worst


def _normalised(compositions: Sequence[tuple[float, ...]]) -> list[list[float]]:
    """Each phase's composition over its `sum` (NaN at a zero total), D4.2's `duplicate` test."""
    xs = []
    for x in compositions:
        total = sum(x)
        xs.append([a / total if total else math.nan for a in x])
    return xs
