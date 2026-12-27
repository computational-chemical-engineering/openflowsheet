"""F7-WO4, acceptance 2: what a point does at a phase boundary (the first table of
`docs/design/F7-refresh.md` section 3.2), row by row, on the PH point of `edge_states` at three,
one and five components. The rows state today's behaviour; the event rule of ADR 0066 stands on
them. One cell of the table does not hold as written (FINDING F7-WO4-1): at one component on a
face without a phase split no tracked indicator exists, so iota has a value on the far side only
(the witness's); `test_one_phase_set_past_the_appearance` pins both."""

from __future__ import annotations

from typing import Final

import pytest
from edge_states import POINT, Edge, edge, model  # type: ignore[import-not-found]

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import MaterialModel, SetChangedError

NAMES: Final = ["C3", "C1", "C5"]
#: `phase.multiphase`'s least phase fraction.
TAU_BETA: Final = 1e-12


def _claimed(at: Edge, fraction: float | None) -> MaterialModel:
    found = model()
    found.open_claimed(POINT, at.at(0.0), at.claim(fraction))
    return found


@pytest.mark.parametrize("name", NAMES)
def test_two_phase_set_past_the_disappearance(name: str) -> None:
    at = edge(name)
    opened = model()
    opened.open(POINT, at.at(1e-3))
    for inside in (1e-6, 1e-8, 1e-10):  # the amount falls to 0 linearly, never below
        least = min(opened.evaluate(POINT, at.at(inside)).amounts) / sum(at.n)
        assert TAU_BETA < least < 1e3 * inside
    for past in (-1e-12, -1e-6, -1e-4):
        with pytest.raises(SetChangedError) as refused:
            opened.evaluate(POINT, at.at(past))
        ((label, fraction),) = refused.value.removed
        assert label == ("FLUID" if at.born_first else "FLUID.2")
        assert 0.0 <= fraction < TAU_BETA


@pytest.mark.parametrize("name", NAMES)
def test_one_phase_set_past_the_appearance(name: str) -> None:
    at = edge(name)
    opened = model()
    opened.open(POINT, at.at(-1e-3))
    iota = {}
    for h in (-1e-3, -1e-5, 1e-5, 1e-3):
        assert len(opened.evaluate(POINT, at.at(h)).amounts) == 1  # a metastable state evaluates
        iota[h] = [value for _, value in opened.indicators(POINT, at.at(h)).iota]
    print(f"\n{name}: iota {iota}")
    assert all(value < 0.0 for h in (1e-5, 1e-3) for value in iota[h]) and iota[1e-5]
    if name == "C1":  # FINDING F7-WO4-1
        assert iota[-1e-3] == iota[-1e-5] == []
        return
    (near,), (far,) = iota[-1e-5], iota[-1e-3]
    assert 0.0 < near < far
    assert near == pytest.approx(-iota[1e-5][0], rel=1e-4)  # it passes zero at the edge, linearly


@pytest.mark.parametrize("name", NAMES)
def test_a_claim_at_no_amount(name: str) -> None:
    """At amount 0 the claim is refused; at fraction 1e-14 it is accepted and then refused at
    every other input."""
    at = edge(name)
    with pytest.raises(DomainError, match="root_absent"):
        _claimed(at, 0.0)
    claimed = _claimed(at, 1e-14)
    assert len(claimed.evaluate(POINT, at.at(0.0)).amounts) == 2
    for h in (1e-15, 1e-10, 1e-6, 1e-3):
        with pytest.raises(SetChangedError):
            claimed.evaluate(POINT, at.at(h))


@pytest.mark.parametrize("fraction", [1e-9, 1e-6])
@pytest.mark.parametrize("name", NAMES)
def test_a_seeded_claim(name: str, fraction: float) -> None:
    """Solved at the edge itself (one rounding off the claim's inputs) it fails, its exact amount
    being 0; solved inside it works, and gives the flash's answer."""
    at = edge(name)
    claimed = _claimed(at, fraction)
    with pytest.raises(SetChangedError):
        claimed.evaluate(POINT, at.at(1e-15))
    # this near the edge the flash itself may still answer one phase
    assert min(claimed.evaluate(POINT, at.at(1e-10)).amounts) > TAU_BETA * sum(at.n)
    for h in (1e-8, 1e-6, 1e-3):
        found = claimed.evaluate(POINT, at.at(h))
        flashed = model()
        flashed.open(POINT, at.at(h))
        exact = flashed.evaluate(POINT, at.at(h))
        assert found.temperature == pytest.approx(
            exact.temperature, rel=1e-10
        )  # the flash stops at its own tolerance
        assert min(found.amounts) == pytest.approx(min(exact.amounts), rel=1e-3)


@pytest.mark.parametrize("name", NAMES)
def test_a_claim_of_the_bulk_alone(name: str) -> None:
    """It works with no iteration and carries no tracked trial phase: below the edge no iota."""
    at = edge(name)
    claimed = _claimed(at, None)
    assert claimed.evaluate(POINT, at.at(0.0)).iterations == 0
    assert len(claimed.evaluate(POINT, at.at(-1e-6)).amounts) == 1
    found = claimed.indicators(POINT, at.at(-1e-5))
    assert found.iota == () and found.tracked == ()


@pytest.mark.parametrize("name", NAMES)
def test_a_claim_of_one_phase_inside_is_accepted(name: str) -> None:
    """A claim proves nothing about the set: the bulk alone inside two phases opens, and only the
    stability test finds the missing phase."""
    at = edge(name)
    claimed = _claimed(at, None)
    assert len(claimed.evaluate(POINT, at.at(1e-3)).amounts) == 1
    assert claimed.stability(POINT, at.at(1e-3)).witness is not None
