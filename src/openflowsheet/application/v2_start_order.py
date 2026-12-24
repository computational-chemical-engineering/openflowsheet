"""The order of the v2 route's start over energy connections (ADR 0065 D10; F6-WO7c).

`v2_compiled_run._start` starts a unit when its inlets have a state. A unit joined by an energy
connection also needs that connection's value to give its outlet, so it waits for the partner
that gives it, whatever the order of the instances in the revision (DECISION F6-WO7c-3).
"""

from __future__ import annotations

from collections.abc import Container, Sequence

from openflowsheet.units_v2.energy import EnergyConnection
from openflowsheet.units_v2.types import SpecificationRow
from openflowsheet.verify.v2_certificate import UnitTerms

__all__ = ["next_start"]


def _waits(
    terms: UnitTerms,
    pending: Sequence[UnitTerms],
    states: Container[str],
    known: Container[str],
    energies: Sequence[EnergyConnection],
    specifications: Sequence[SpecificationRow],
) -> bool:
    """A unit that is not ready: an inlet has no state in `states`, or an energy connection
    without a `known` start value joins it to a unit still `pending`, and no derived
    specification on its outlets gives that value here."""
    if not all(c in states for c in terms.inlets):
        return True
    unknown = [{end.instance for end in e.ends} for e in energies if e.variable not in known]
    others = {t.instance for t in pending} - {terms.instance} if unknown else set()
    if not any(terms.instance in joined and joined & others for joined in unknown):
        return False
    derived: set[str] = {s.derived[1] for s in specifications if s.derived is not None}
    return derived.isdisjoint(terms.outlets)


def next_start(
    pending: Sequence[UnitTerms],
    cursor: int,
    states: Container[str],
    known: Container[str],
    energies: Sequence[EnergyConnection],
    specifications: Sequence[SpecificationRow],
) -> int | None:
    """The index in `pending` of the unit to start next: the first ready one from `cursor` on,
    round (the start's sweeps over the units, in order). Without a ready unit, the first that
    waits for energy alone: no partner can give it, so its connection starts at 0. `None` where
    every unit lacks an inlet's state."""
    sweep = [*range(cursor, len(pending)), *range(cursor)]
    k: int
    for k in sweep:
        if not _waits(pending[k], pending, states, known, energies, specifications):
            return k
    fed = (k for k, terms in enumerate(pending) if all(c in states for c in terms.inlets))
    return next(fed, None)
