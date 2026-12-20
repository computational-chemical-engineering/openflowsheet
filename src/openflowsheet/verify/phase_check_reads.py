"""The phase check's reads of a face that need nothing of `verify.phase_check` at run time (moved
verbatim, CH07-PC): a slot's family, a root's closure character, the phases β counts, the trial
attaining a search's value, the closed-form trials at composition-free K, a `split` face's answers
at a one-component support and a `single` slot's held root index. `verify.phase_check` imports
them from here. Like it, this module imports nothing of `openflowsheet.phase`,
`material.point_eval` or `material.model` (R-016)."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np

from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE, held_root

if TYPE_CHECKING:
    from openflowsheet.verify.phase_check import PhasePoint
    from openflowsheet.verify.tpd_search import SearchResult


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
