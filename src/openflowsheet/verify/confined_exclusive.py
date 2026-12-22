"""The verifier's reading of `confined_exclusive` (ADR 0064 D6; F5-W5b).

An independent implementation, written from D6: it imports nothing of `openflowsheet.phase`
(pinned by `tests/f5/test_phase_check_c1.py`). A face may declare `confined_exclusive`, the names
of components whose rich phase is the confined model's alone. For a declared k, on every
*unconfined* model (a fluid model that holds all the components the face's fluid models hold
between them, Q4.R8; a sorbent, which none of them holds, does not count, Q8.R7):

- the search runs no `near_pure[<k>]` start (`omitted`);
- a composition whose largest mole fraction is k, the first largest in the components' order,
  is no witness (`barred`); the search and the reasons keep it on record;
- the claim may hold no such active phase, and claims at most `local` (`breach`);

and a pass states the limitation `confined_exclusion(<k>)` (`limited`). Without a declaration
these are inert. Declared or not, the search tests every one-component confined fluid model
itself (`confined`; ADR 0064 D2's scalar test, F5 review M-2): a `local` claim runs no closed
form, so no other check would see such a witness.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

__all__ = ["barred", "breach", "confined", "limited", "omitted"]

#: The fluid phase families (Q4.R1's heads); a solid or adsorbed model is not one.
_FLUIDS: Final = ("FLUID", "VAPOR", "LIQUID")


def _names(face: Any) -> tuple[str, ...]:
    """The declared components as the face gives them; `()` without a declaration or a face."""
    return tuple(getattr(face, "confined_exclusive", ()))


def _holds(face: Any, model: str) -> frozenset[str]:
    """The components `model` holds: its declared support, else every component."""
    return frozenset(getattr(face, "supports", {}).get(model, face.components))


def _unconfined(face: Any, model: str) -> bool:
    """`model` is a fluid model and lacks no component that another fluid model holds."""
    if model.split("(")[0] not in _FLUIDS:
        return False
    own = _holds(face, model)
    others = (m for m in face.phase_models if m.split("(")[0] in _FLUIDS)
    return all(_holds(face, other) <= own for other in others)


def omitted(face: Any, model: str, component: str | None) -> bool:
    """D6: the `near_pure` start of `component` (`None`: another start) is not run on `model`."""
    return component in _names(face) and _unconfined(face, model)


def barred(face: Any, model: str, n: Any) -> NDArray[np.bool_]:
    """Per row of `n` (N, C; amounts or mole fractions of any scale, the face's order), whether
    D6 bars it as a witness on `model`."""
    rows = np.atleast_2d(np.asarray(n, dtype=float))
    names = _names(face)
    if not names or not _unconfined(face, model):
        return np.zeros(rows.shape[0], dtype=bool)
    declared = np.array([c in names for c in face.components])
    return np.asarray(declared[np.argmax(rows, axis=1)])


def confined(face: Any) -> list[tuple[str, int]]:
    """The fluid models whose support is one component, with that component's index."""
    found = []
    for model in face.phase_models:
        held = _holds(face, model)
        if model.split("(")[0] in _FLUIDS and len(held) == 1:
            found.append((model, face.components.index(*held)))
    return found


def breach(face: Any, active: Iterable[tuple[str, str, Any]], exact: bool) -> str | None:
    """Why the claim contradicts D6, else `None`: a declared name that is no component, an
    active phase (label, model, amounts in the face's order) D6 lets none open, or an `exact`
    claim."""
    names = _names(face)
    unknown = [name for name in names if name not in face.components]
    if unknown:
        return f"confined_exclusive names {unknown[0]!r}, not a component of the face"
    for label, model, amounts in active if names else ():
        if barred(face, model, amounts)[0]:
            lead = face.components[int(np.argmax(np.asarray(amounts, dtype=float)))]
            return f"active {label} is led by {lead}: {limited(face)} lets no such slot open"
    if names and exact:
        return f"claim 'exact' under {limited(face)}; every pass is at most 'local' (ADR 0064 D6)"
    return None


def limited(face: Any, limitation: str = "") -> str:
    """`limitation` followed by D6's, one `confined_exclusion(<k>)` per declared component in the
    components' order; `limitation` itself without a declaration."""
    names = _names(face)
    own = [f"confined_exclusion({c})" for c in face.components if c in names] if names else []
    return "; ".join([*([limitation] if limitation else []), *own])
