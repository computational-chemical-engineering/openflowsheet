"""The audit's comparisons of a rediscovered state with a claimed one (ADR 0081 D6).

`certify(evidence, policy, audit=True)` adds, on a third fresh composition, four rows per
non-dormant point and per sourced connection; this module holds the two that compare states:

- `audit.rediscovery.<point>` (category `phase_admissibility`, `rediscovery_check`): the point
  opened by ADR 0064 D1's unrestricted flash at x against the claim. It passes iff the slots
  match one to one **by model, read branch and composition within τ_comp** (`match` on both
  states mapped by `on_branches`; labels are not used), |T − T_claim| ≤ 1e-9 T_claim and each
  matched slot's amounts are within `KIND_TOLERANCE["molar_flow"]`. A differential test of the
  discovery path, not a proof.
- `audit.stream_point.<connection>` (category `bounds_and_domain`, `stream_check`): a source-(a)
  or (b) connection re-flashed (`verify.stream_point.reflash`) against its derived state (the
  source's members at the claim's T). It passes iff the slots match by model, read branch and
  composition within τ_comp and T is within 1e-9 relative; it is
  `unsupported(saturation_ambiguous(<connection>))` iff every derived slot is matched, every
  unmatched re-flashed slot matches a sibling phase of the source point (a claimed slot that is
  not a member) and T is within the band (N3's ill-posedness, classified apart from a
  disagreement); else it fails.

A held root names a density branch (W3 rulings §12), and its stored integer depends on the path
that produced it (rules 3 and 5), so two separately produced states compare the branch each slot
reads at its own state (W3 rulings §16.3): `read_branch` on one evaluation, `on_branches` on a
state (−1 where the held root reads nothing).

The row's value is (T − T_claim)/T_claim against the tolerance 1e-9; its reason names the cause
of a failure. A state the flash refuses fails the row with the refusal's message.
`audit.stability` and `audit.scan` are `verify.phase_check.audit_checks`.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

import numpy as np

from openflowsheet.material.model import ClaimedSlot, ClaimedState, PointEvaluation
from openflowsheet.methods.phase_model import PhaseModelEvaluator, PhaseModelValues, held_root
from openflowsheet.verify import CheckCategory, CheckOutcome, CheckResult
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.tpd_search import TAU_COMP

__all__ = [
    "TAU_T",
    "match",
    "on_branches",
    "read_branch",
    "rediscovery_check",
    "state_of",
    "stream_check",
]

#: D6's band on T: |T − T_claim| ≤ 1e-9 T_claim.
TAU_T: Final = 1e-9


def state_of(signature: Sequence[str], found: PointEvaluation, pressure: float) -> ClaimedState:
    """An opened point's state as a `ClaimedState` (D1's capture's construction): the signature,
    T, P and each slot's model, held root (`None` without roots) and amounts."""
    roots: Sequence[int | None] = found.roots or (None,) * len(found.phase_amounts)
    return ClaimedState(
        tuple(signature),
        found.temperature,
        pressure,
        tuple(
            ClaimedSlot(model, root, tuple(n))
            for model, root, n in zip(found.phase_models, roots, found.phase_amounts, strict=True)
        ),
    )


def _composition(n: Sequence[float]) -> tuple[float, ...]:
    total = 0.0
    for amount in n:
        total += amount
    return tuple(amount / total for amount in n)


def read_branch(values: PhaseModelValues, root: int, k: int = 0) -> int | None:
    """The density branch a slot holding `root` reads at point `k` of `values` (W3 rulings
    §16.3): the declared branch of `held_root`'s index where the face declares branches, the
    index itself where it does not; None where the held root reads nothing."""
    read = held_root(values, root, k)
    if read is None or values.branch is None:
        return read
    return int(values.branch[read, k])


def on_branches(face: PhaseModelEvaluator | None, state: ClaimedState) -> ClaimedState:
    """`state` with each held root replaced by the branch it reads (`read_branch`) on its model
    at the state's own (T, P, n/Σn), −1 where it reads nothing; a slot without a root and a
    faceless state (`face` None) are returned unchanged."""
    if face is None:
        return state
    slots: list[ClaimedSlot] = []
    for slot in state.slots:
        if slot.root is None:
            slots.append(slot)
            continue
        values = face.evaluate(
            slot.model,
            np.array([state.temperature]),
            np.array([state.pressure]),
            np.array([_composition(slot.n)], dtype=float),
        )
        branch = read_branch(values, slot.root)
        slots.append(ClaimedSlot(slot.model, -1 if branch is None else branch, slot.n))
    return ClaimedState(state.signature, state.temperature, state.pressure, tuple(slots))


def _same(a: ClaimedSlot, b: ClaimedSlot) -> bool:
    """Model and root equal, the compositions within τ_comp in every component."""
    if a.model != b.model or a.root != b.root or len(a.n) != len(b.n):
        return False
    x, y = _composition(a.n), _composition(b.n)
    return all(abs(p - q) <= TAU_COMP for p, q in zip(x, y, strict=True))


def match(
    found: Sequence[ClaimedSlot], claimed: Sequence[ClaimedSlot]
) -> tuple[tuple[tuple[int, int], ...], tuple[int, ...], tuple[int, ...]]:
    """One-to-one matching by model, root and composition within τ_comp, each found slot to the
    first unmatched claimed slot it matches (D4.2 makes two slots within τ_comp one, so the
    first is the only one on a canonical claim): the pairs (found, claimed), the unmatched found
    slots and the unmatched claimed slots, by index."""
    pairs: list[tuple[int, int]] = []
    taken: set[int] = set()
    for i, slot in enumerate(found):
        j = next(
            (j for j, other in enumerate(claimed) if j not in taken and _same(slot, other)), None
        )
        if j is not None:
            pairs.append((i, j))
            taken.add(j)
    matched = {i for i, _ in pairs}
    return (
        tuple(pairs),
        tuple(i for i in range(len(found)) if i not in matched),
        tuple(j for j in range(len(claimed)) if j not in taken),
    )


def _row(
    check_id: str,
    category: CheckCategory,
    subject: str,
    relative: float,
    reason: str,
    result: CheckOutcome,
) -> CheckResult:
    return CheckResult(
        id=check_id,
        category=category,
        subject=subject,
        result=result,
        value=relative,
        tolerance=TAU_T,
        reason=reason,
    )


def rediscovery_check(point: str, claim: ClaimedState, found: ClaimedState | str) -> CheckResult:
    """`audit.rediscovery.<point>`: the rediscovered state `found` (or the flash's refusal)
    against the claim (module docstring)."""
    check_id = f"audit.rediscovery.{point}"
    if isinstance(found, str):
        return CheckResult(
            id=check_id,
            category="phase_admissibility",
            subject=point,
            result="fail",
            reason=f"rediscovery refused: {found}",
        )
    relative = (found.temperature - claim.temperature) / claim.temperature
    pairs, extra, missing = match(found.slots, claim.slots)
    worst = 0.0
    for i, j in pairs:
        for a, b in zip(found.slots[i].n, claim.slots[j].n, strict=True):
            if not abs(a - b) <= abs(worst):
                worst = a - b
    if extra or missing:
        reason = (
            f"slots differ: rediscovered {found.signature} (unmatched {list(extra)}) against "
            f"the claim's {claim.signature} (unmatched {list(missing)})"
        )
    elif not abs(relative) <= TAU_T:
        reason = f"T differs: {found.temperature!r} against the claim's {claim.temperature!r}"
    elif not abs(worst) <= KIND_TOLERANCE["molar_flow"]:
        reason = f"amounts differ: worst {worst!r} mol/s in a matched slot"
    else:
        return _row(check_id, "phase_admissibility", point, relative, "", "pass")
    return _row(check_id, "phase_admissibility", point, relative, reason, "fail")


def stream_check(
    connection: str,
    temperature: float,
    members: Sequence[ClaimedSlot],
    siblings: Sequence[ClaimedSlot],
    found: ClaimedState | str,
) -> CheckResult:
    """`audit.stream_point.<connection>`: the re-flashed state `found` (or the flash's refusal)
    against the derived state, the source's `members` at the claim's `temperature`; `siblings`
    are the source point's other claimed slots (module docstring)."""
    check_id = f"audit.stream_point.{connection}"
    if isinstance(found, str):
        return CheckResult(
            id=check_id,
            category="bounds_and_domain",
            subject=connection,
            result="fail",
            reason=f"re-flash refused: {found}",
        )
    relative = (found.temperature - temperature) / temperature
    pairs, extra, missing = match(found.slots, members)
    within = abs(relative) <= TAU_T
    if not extra and not missing and within:
        return _row(check_id, "bounds_and_domain", connection, relative, "", "pass")
    ambiguous = (
        within
        and not missing
        and bool(extra)
        and all(any(_same(found.slots[i], s) for s in siblings) for i in extra)
    )
    if ambiguous:
        return CheckResult(
            id=check_id,
            category="bounds_and_domain",
            subject=connection,
            result="unsupported",
            scope="unsupported",
            value=relative,
            tolerance=TAU_T,
            reason=f"saturation_ambiguous({connection})",
        )
    reason = (
        f"re-flash {found.signature} at T {found.temperature!r} against the derived state at "
        f"T {temperature!r} (unmatched re-flashed slots {list(extra)}, unmatched members "
        f"{list(missing)})"
    )
    return _row(check_id, "bounds_and_domain", connection, relative, reason, "fail")
