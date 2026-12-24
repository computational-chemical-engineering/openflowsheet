"""The openings of a point at an event in time (ADR 0066; `docs/design/F7-refresh.md` section 3.2,
"At the event"), as pure functions on a phase-model face: the slots a set opens with when one slot
leaves or appears, and the tracked trial phases (Q5.R8) that go with them. No flash and no Newton
step. `MaterialModel.anchor` and `MaterialModel.open_at` claim the result (ADR 0081 D2); no steady
path calls either.

- **A slot leaves** (`without`, `restarted`): the slot of least amount of each family the new set
  holds fewer of; its amount goes to the largest slot that carries its components. Tracking
  restarts from it: its composition and root are its trial phase, with iota 0.
- **A slot appears** (`seeded`, `continued`): the trial phase of least iota, at the fraction `SEED`
  of the point's total, taken from the largest slot that carries its components. A component the
  largest slot holds too little of caps the fraction (at most half of it moves).
- **The other trial phases** are kept under the id their model's next slot has in the new set. A
  tested model left without one gets an entry without a value, `indicator_untracked`: the closure's
  stability test then answers for it.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Final, Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.phase.labels import label
from openflowsheet.phase.multiphase import Slot, _born, carries, next_slot, tested
from openflowsheet.phase.stability import pure_component
from openflowsheet.phase.trials import k_values
from openflowsheet.phase.types import Incipient

if TYPE_CHECKING:
    from openflowsheet.methods.phase_model import PhaseModelEvaluator

__all__ = [
    "SEED",
    "best_trial",
    "continued",
    "labelled",
    "restarted",
    "seeded",
    "set_change",
    "without",
]

type Array = NDArray[np.float64]

#: The fraction of the point's total a phase opens with (design note 3.2, "At the event" 4; seeds
#: of 1e-11, 1e-9 and 1e-6 gave its prototype one and the same run).
SEED: Final = 1e-9


def _kind(phase: PhaseId) -> tuple[str, str | None]:
    """A phase's id without its place in its chain."""
    return phase.family, phase.qualifier


def set_change(held: PhaseSet, prescribed: PhaseSet) -> tuple[Counter[tuple[str, str | None]], int]:
    """The slots `prescribed` holds fewer of than `held` by family, and +1, 0 or -1: one slot
    appears, the set stays, or slots leave. `DomainError` for any other change: an event moves a
    point's set one way, and one phase appears at a time."""
    old, new = Counter(map(_kind, held)), Counter(map(_kind, prescribed))
    gone, born = old - new, new - old
    if prescribed and not born:
        return gone, -1 if gone else 0
    if born.total() == 1 and not gone:
        return born, 1
    names = [", ".join(p.render() for p in s) for s in (held, prescribed)]
    raise DomainError(f"no opening leads from the set ({names[0]}) to ({names[1]})")


def labelled(slots: Sequence[Slot], rendered: Sequence[str]) -> tuple[Slot, ...]:
    """`slots` under the ids `rendered`, in order."""
    return tuple(replace(s, phase=label(r)) for s, r in zip(slots, rendered, strict=True))


def _receiver(face: PhaseModelEvaluator, slots: Sequence[Slot], n: Array) -> int:
    """The largest slot that carries every component of `n`."""
    able = [k for k, s in enumerate(slots) if bool(carries(face, s.model)[n > 0.0].all())]
    if not able:
        raise DomainError("no slot carries the components of the phase that leaves or appears")
    return max(able, key=lambda k: float(np.sum(slots[k].n)))


def _moved(slots: Sequence[Slot], at: int, n: Array, total: Array) -> tuple[Slot, ...]:
    """`slots` with `n` added to slot `at`; a slot alone holds the point's amounts exactly."""
    amounts = total if len(slots) == 1 else np.array(slots[at].n) + n
    return tuple(
        replace(s, n=tuple(float(a) for a in amounts)) if k == at else s
        for k, s in enumerate(slots)
    )


def without(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    leaving: Counter[tuple[str, str | None]],
    total: Array,
) -> tuple[tuple[Slot, ...], tuple[Slot, ...]]:
    """The slots kept, holding the point's amounts `total`, and those that left (module
    docstring)."""
    gone: list[Slot] = []
    for kind, count in leaving.items():
        of_kind = sorted((s for s in slots if _kind(s.phase) == kind), key=lambda s: sum(s.n))
        gone += of_kind[:count]
    kept = tuple(s for s in slots if s not in gone)
    for slot in gone:
        n = np.array(slot.n)
        kept = _moved(kept, _receiver(face, kept, n), n, total)
    return kept, tuple(gone)


def _composition(
    face: PhaseModelEvaluator, entry: Incipient, t: float, p: float, z: Array
) -> Array:
    """A trial phase's mole fractions; of the composition-free kind, from the method's K."""
    if entry.kind == "composition_free_k":
        k, _ = k_values(face, t, p, z)
        assert k is not None
        w = z * k if entry.model == "VAPOR" else z / k
    else:
        w = np.array(entry.w)
    fractions: Array = w / w.sum()
    return fractions


def seeded(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    entry: Incipient,
    state: tuple[float, float, Array],
) -> tuple[tuple[Slot, ...], Slot]:
    """The slots less the new phase, and the new phase, from its trial phase `entry` at `state`
    (T, P, the point's amounts; module docstring)."""
    t, p, total = state
    w = _composition(face, entry, t, p, total / total.sum())
    n = SEED * float(total.sum()) * w
    at = _receiver(face, slots, n)
    on = n > 0.0
    n *= min(1.0, float(np.min(0.5 * np.array(slots[at].n)[on] / n[on])))
    root = _born(face, entry.model, t, p, w, entry.root)
    return _moved(slots, at, -n, total - n), Slot(
        entry.phase, entry.model, root, tuple(float(a) for a in n)
    )


def best_trial(tracked: Sequence[Incipient], born: tuple[str, str | None]) -> Incipient | None:
    """The trial phase of least iota for a slot of the family `born`; `None` without one."""
    able = [
        (e.iota, k) for k, e in enumerate(tracked) if e.iota is not None and _kind(e.phase) == born
    ]
    return tracked[min(able)[1]] if able else None


def _closed(face: PhaseModelEvaluator, model: str) -> bool:
    """Whether `model`'s trial phase is SYN-001's closed form (`phase.indicators`)."""
    return bool(getattr(face, "composition_free_k", False)) and model in ("VAPOR", "LIQUID")


def _entry(
    face: PhaseModelEvaluator, phase: PhaseId, model: str, slot: Slot | None = None
) -> Incipient:
    """A trial phase of `model`: the phase `slot` that left, at iota 0; without one an entry with
    no value, which the next evaluation fills for the kinds in closed form."""
    iota, why = (0.0, "") if slot is not None else (None, "no trial phase at the event")
    n = np.array(() if slot is None else slot.n)
    w, root = tuple(float(a) for a in n / n.sum()) if n.size else (), slot.root if slot else 0
    if _closed(face, model):
        return Incipient(phase, model, "composition_free_k", (), 0, iota, why)
    kind: Literal["pure", "trial"] = "pure" if pure_component(model) is not None else "trial"
    return Incipient(phase, model, kind, w, root, iota, why)


def continued(
    face: PhaseModelEvaluator, slots: Sequence[Slot], tracked: Sequence[Incipient]
) -> tuple[Incipient, ...]:
    """The trial phases `tracked` for the set `slots` (module docstring); none where the set
    already holds as many phases as components, as `phase.indicators.open_tracking`."""
    active, models = tested(face, slots)
    support = int(np.count_nonzero(np.sum([s.n for s in slots], axis=0)))
    if len(active) > support:
        return ()
    held = {s.model for s in slots}
    found: list[Incipient] = []
    for model in models:
        if model in held and (pure_component(model) is not None or _closed(face, model)):
            continue  # one slot at most
        phase = next_slot(slots, model)
        entries = [replace(e, phase=phase) for e in tracked if e.model == model]
        found += entries or [_entry(face, phase, model)]
    return tuple(found)


def restarted(
    face: PhaseModelEvaluator, gone: Sequence[Slot], tracked: Sequence[Incipient]
) -> tuple[Incipient, ...]:
    """The trial phases with those of the slots `gone` first, each at iota 0; an entry without a
    value of the same model is answered by them."""
    models = {slot.model for slot in gone}
    kept = [e for e in tracked if e.w or e.iota is not None or e.model not in models]
    return (*(_entry(face, slot.phase, slot.model, slot) for slot in gone), *kept)
