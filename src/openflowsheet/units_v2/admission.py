"""Per-side admission and the semantic-role check (ADR 0065 D5 and D15).

D5, additive to ADR 0060 D5 and D12: a side is a manifest-declared group of material ports
evaluated with one method set. `admit_sides(unit, {side: (method, definition)})` runs ADR 0060
D5's steps 0 to 3 once per side, in manifest order, with the unit-level `requires` conjoined to
that side's `requires` (the conjunction normalised as D2 normalises a descriptor's), and refuses
with the first failing side: `capability_missing(<unit>, <method>, <clause>)` plus `params.side`.
A unit whose manifest declares no `sides` has one side, `main`, whose `requires` is empty; its
verdict is `capability.admit`'s itself, bitwise, with no `side` parameter (E-F6-3).

The notices of a multi-side verdict are those of every side evaluated (each side's
`capability_unresolved` flags and, when admitted, its evidence notices), sorted and deduplicated
as D5 sorts one side's.

D15: an instance's semantic role must be one its unit model lists in `semantic_roles`, or
`other`; otherwise `semantic_role_mismatch(<instance>)`. Roles stay descriptive (ADR 0054 D2):
this check reads the role and nothing else does.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any, Final

from openflowsheet.registry.capability import Admission, admit
from openflowsheet.registry.descriptor import Registered
from openflowsheet.registry.tokens import Coded, normalise_requires
from openflowsheet.units_v2.manifest import DEFAULT_SIDE

__all__ = ["OTHER_ROLE", "admit_sides", "role_refusal", "side_ids"]

#: ADR 0054 D2: the role of an instance whose unit none of the listed roles describes.
OTHER_ROLE: Final = "other"


def _sides(unit: Registered) -> list[Mapping[str, Any]] | None:
    """The unit's declared `sides`, or `None` when its payload declares none (a legacy payload,
    or a v2 manifest without `sides`)."""
    sides = unit.payload.get("sides")
    return None if sides is None else list(sides)


def side_ids(unit: Registered) -> tuple[str, ...]:
    """The unit's side ids in manifest order; `(main,)` when it declares no `sides` (D2)."""
    sides = _sides(unit)
    return (DEFAULT_SIDE,) if sides is None else tuple(str(side["id"]) for side in sides)


def _notices(notices: list[Coded]) -> tuple[Coded, ...]:
    unique = {notice.sort_key(): notice for notice in notices}
    return tuple(unique[key] for key in sorted(unique))


def admit_sides(
    unit: Registered, bindings: Mapping[str, tuple[Registered, Registered]]
) -> Admission:
    """D5's per-side admission of `unit` with `bindings`, each side id mapped to its (method,
    definition) descriptors. `ValueError` unless `bindings` names exactly the unit's sides."""
    if unit.kind != "unit_model":
        raise ValueError(f"{unit.id!r} is a {unit.kind}, not a unit_model")
    expected = side_ids(unit)
    if set(bindings) != set(expected):
        raise ValueError(
            f"{unit.id!r} has sides {list(expected)}, the bindings name {sorted(bindings)}"
        )
    sides = _sides(unit)
    if sides is None:
        method, definition = bindings[DEFAULT_SIDE]
        return admit(unit, method, definition)
    seen: list[Coded] = []
    for side in sides:
        method, definition = bindings[side["id"]]
        clauses = normalise_requires((*unit.requires, *side["requires"]))
        conjoined = replace(
            unit,
            document={**unit.document, "requires": [list(clause) for clause in clauses]},
        )
        verdict = admit(conjoined, method, definition)
        seen.extend(verdict.notices)
        if verdict.refusal is not None:
            refusal = verdict.refusal
            if refusal.code == "capability_missing":
                refusal = Coded(refusal.code, {**refusal.params, "side": str(side["id"])})
            return Admission(False, refusal, _notices(seen))
    return Admission(True, None, _notices(seen))


def role_refusal(instance: str, role: str, manifest: Mapping[str, Any]) -> Coded | None:
    """D15: `semantic_role_mismatch(<instance>)` when `role` is neither one of the unit's
    `semantic_roles` nor `other`, else `None`."""
    if role == OTHER_ROLE or role in manifest["semantic_roles"]:
        return None
    return Coded("semantic_role_mismatch", {"instance": instance})
