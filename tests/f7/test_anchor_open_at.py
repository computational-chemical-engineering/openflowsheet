"""F7-WO4, acceptance 3 and 4: `MaterialModel.anchor` and `MaterialModel.open_at` (ADR 0066;
`docs/design/F7-refresh.md` section 3.2, "Anchor" and "At the event").

The steps are those of a closed rigid vessel of contents n at (h, P): U(t) = U0 + q t and V fixed,
solved for (h, P) by Newton on the point's `phase_volumes` and their rows, order 1 (exact here,
since the duty is constant). Run with `-s` for the numbers."""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / d) for d in ("f4", "f5", "f6")]

from edge_states import (  # type: ignore[import-not-found]  # noqa: E402
    POINT,
    Edge,
    edge,
    mass,
    model,
    w3,
)
from material_support import TP  # type: ignore[import-not-found]  # noqa: E402
from sheet_method import material as sheet_material  # type: ignore[import-not-found]  # noqa: E402
from test_phase_volumes import H_W, P_W, _water  # type: ignore[import-not-found]  # noqa: E402
from x08_methods import sl  # noqa: E402

from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.material import opening  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    SetChangedError,
    StateInputs,
)
from openflowsheet.material.opening import SEED  # noqa: E402
from openflowsheet.phase import flash as flash_module  # noqa: E402
from openflowsheet.phase.indicators import track  # noqa: E402
from openflowsheet.phase.labels import label  # noqa: E402
from openflowsheet.phase.multiphase import Slot, flash_face  # noqa: E402
from openflowsheet.phase.types import Incipient  # noqa: E402

NAMES: Final = ["C3", "C1", "C5"]
ONE: Final = (label("FLUID"),)
TWO: Final = (label("FLUID"), label("FLUID.2"))
SETS: Final = {1: ONE, 2: TWO}


@dataclass
class Vessel:
    """The closed rigid vessel, its volume and energy those of the state it starts from."""

    material: MaterialModel
    start: tuple[float, ...]

    def __post_init__(self) -> None:
        self.n, (h, p) = self.start[:-2], self.start[-2:]
        self.m = mass(self.n)
        self.volume = self._contents(h, p)[0]
        self.energy = self.m * h - p * self.volume

    def _contents(self, h: float, p: float) -> tuple[float, Any]:
        """V of the contents and its (h, P) derivatives, from the slots."""
        found = self.material.evaluate(POINT, (*self.n, h, p))
        volume, row = 0.0, np.zeros(2)
        for k, v in enumerate(found.phase_volumes):
            amount = sum(found.phase_amounts[k])
            rate = np.sum(np.array(found.phase_amount_rows[k]), axis=0)
            volume += amount * v
            row += rate[-2:] * v + amount * np.array(found.phase_volume_rows[k])[-2:]
        return volume, row

    def step(self, duty: float, dt: float) -> tuple[tuple[float, ...], int]:
        """The state after `dt` seconds of `duty` watts, and the Newton iterations."""
        h, p = self.start[-2:]
        for iteration in range(12):
            volume, row = self._contents(h, p)
            r = np.array(
                [
                    (self.m * h - p * self.volume - self.energy - duty * dt) / (self.m * 1e4),
                    volume / self.volume - 1.0,
                ]
            )
            if float(np.max(np.abs(r))) <= 1e-12:
                return (*self.n, h, p), iteration
            jacobian = np.array([[1e-4, -self.volume / (self.m * 1e4)], row / self.volume])
            dh, dp = np.linalg.solve(jacobian, -r)
            h, p = h + float(dh), p + float(dp)
        raise RuntimeError("no convergence")


def _event(at: Edge) -> tuple[MaterialModel, tuple[float, ...]]:
    """A one-phase vessel at an appearance, located on the far side of iota's zero."""
    opened = model()
    opened.open(POINT, at.at(-1e-3))
    event = at.at(1e-13)
    assert opened.anchor(POINT, event)
    opened.indicators(POINT, event)
    return opened, event


@pytest.mark.parametrize("dt", [1e-3, 1e-2, 0.1, 1.0])
@pytest.mark.parametrize("name", NAMES)
def test_an_opening_at_the_seed_solves_the_next_step(name: str, dt: float) -> None:
    at = edge(name)
    opened, event = _event(at)
    vessel = Vessel(opened, event)
    assert opened.open_at(POINT, event, TWO) == TWO
    seeded = opened.evaluate(POINT, event)
    assert min(seeded.amounts) == pytest.approx(SEED * sum(at.n), rel=1e-6)
    assert np.sum(seeded.phase_amounts, axis=0) == pytest.approx(at.n, rel=1e-15)
    # 1e-3 |h| per second; cooling brings a vessel full of liquid to two phases as well: its P falls
    duty = -abs(at.h) * mass(at.n) * 1e-3
    after, iterations = vessel.step(duty, dt)
    found = opened.evaluate(POINT, after)
    print(f"\n{name} dt {dt:g}: {iterations} iterations, new {min(found.amounts) / sum(at.n):.2e}")
    assert len(found.amounts) == 2
    flashed = model()
    flashed.open(POINT, after)
    exact = flashed.evaluate(POINT, after)
    assert min(found.amounts) == pytest.approx(min(exact.amounts), rel=1e-3)
    if name != "C1":  # a third phase is untracked, so the closure's test answers for it
        third = opened.indicators(POINT, after)
        assert [e.phase.render() for e in third.untracked] == ["FLUID.3"]
        assert third.closure is not None and third.closure.witness is None
    assert opened.stability(POINT, after).witness is None


@pytest.mark.parametrize("name", NAMES)
def test_a_slot_that_leaves_is_tracked(name: str) -> None:
    """After a removal the point is one phase, holds its amounts exactly, and (C > 1) the phase
    that left is the tracked trial phase: iota 0 there, positive further out, negative inside."""
    at = edge(name)
    opened = model()
    opened.open(POINT, at.at(1e-3))
    event = at.at(3e-10)
    assert opened.anchor(POINT, event)
    left = min(opened.evaluate(POINT, event).amounts) / sum(at.n)
    assert opened.open_at(POINT, event, ONE) == ONE
    found = opened.evaluate(POINT, event)
    assert found.phase_amounts == (tuple(at.n),)
    at_event, outside, inside = (
        opened.indicators(POINT, h) for h in (event, at.at(-1e-5), at.at(1e-5))
    )
    print(f"\n{name}: left {left:.1e}, iota {[i.iota for i in (at_event, outside, inside)]}")
    if name == "C1":  # one component on this face has no tracked indicator (test_point_boundary)
        assert outside.iota == () and inside.iota[0][1] < 0.0
        return
    assert not at_event.untracked and abs(at_event.iota[0][1]) <= 1e-8
    assert inside.iota[0][1] < 0.0 < outside.iota[0][1]
    assert [e.phase for e in outside.tracked] == [TWO[1]]


@pytest.mark.parametrize("phases", [1, 2])
@pytest.mark.parametrize("name", NAMES)
def test_an_anchor_moves_no_value(name: str, phases: int, monkeypatch: pytest.MonkeyPatch) -> None:
    """At the anchored inputs and at fixed inputs beside them, no flash and no Newton step."""
    at = edge(name)
    way = -1.0 if phases == 1 else 1.0
    opened = model()
    opened.open(POINT, at.at(way * 1e-3))
    state, beside = at.at(way * 2e-2), at.at(way * 2.1e-2)
    before = [opened.evaluate(POINT, x) for x in (beside, state)][::-1]
    if phases == 1:
        opened.indicators(POINT, state)
    tracked = opened._tracked.get(POINT)

    def forbidden(*_: Any, **__: Any) -> Any:
        raise AssertionError("a flash or a Newton solve")

    with monkeypatch.context() as patch:
        for module in (flash_module, sys.modules["openflowsheet.material.model"]):
            for solver in ("flash_face", "native_flash", "solve_set", "test_set"):
                if hasattr(module, solver):
                    patch.setattr(module, solver, forbidden)
        assert opened.anchor(POINT, state)
        assert opened.evaluate(POINT, state).iterations == 0
    assert opened._tracked.get(POINT) == tracked
    assert opened.signature(POINT) == tuple(p.render() for p in SETS[phases])
    after = [opened.evaluate(POINT, x) for x in (state, beside)]
    change = [
        max(
            abs(a - b) / max(abs(a), abs(b), 1e-300)
            for a, b in zip(_values(x), _values(y), strict=True)
        )
        for x, y in zip(before, after, strict=True)
    ]
    print(
        f"\n{name}, {phases} phase(s): change at the state {change[0]:.1e}, beside {change[1]:.1e}"
    )
    assert change[0] == 0.0 and change[1] <= 1e-10


def _values(found: Any) -> tuple[float, ...]:
    """T, the outputs, and each slot's total amount, h and v."""
    members = (found.values, found.amounts, found.phase_enthalpies, found.phase_volumes)
    return (found.temperature, *(float(v) for member in members for v in member))


@pytest.mark.parametrize("name", NAMES)
def test_a_claim_is_not_the_kernels_answer(name: str) -> None:
    """`discover` at an anchored state asks the kernel: one phase held inside two is found out."""
    at = edge(name)
    opened = model()
    opened.open(POINT, at.at(-1e-3))
    assert opened.anchor(POINT, at.at(1e-2))
    assert opened.signature(POINT) == ("FLUID",)
    assert opened.discover(POINT, at.at(1e-2)).signature == TWO


def test_no_opening_leads_there() -> None:
    at = edge("C3")
    opened = model()
    with pytest.raises(DomainError, match="not opened"):
        opened.open_at(POINT, at.at(0.0), TWO)
    opened.open(POINT, at.at(-1e-3))
    with pytest.raises(DomainError, match="no opening leads"):
        opened.open_at(POINT, at.at(-1e-3), (*TWO, label("FLUID.3")))
    with pytest.raises(DomainError, match="no opening leads"):
        opened.open_at(POINT, at.at(-1e-3), ())
    assert opened.signature(POINT) == ("FLUID",)


def test_without_a_face_the_set_is_the_opening() -> None:
    """Water on `composed.iapws95-v1`: the evaluation is the set's, from no opening."""
    material = _water(True)
    wet = (2.0, H_W, P_W)
    material.open(POINT, wet)
    vapour, liquid = material.signature(POINT) or ()
    assert not material.anchor(POINT, wet)
    found = material.evaluate(POINT, wet)
    x = found.amounts[0] / 2.0
    dry = H_W + (1.0 - x) * (found.phase_enthalpies[0] - found.phase_enthalpies[1]) / 0.01801528
    # FINDING F7-WO4-2: past the edge the refusal names no slot (the lever rule's amount is < 0)
    with pytest.raises(DomainError, match="not finite and non-negative") as refused:
        material.evaluate(POINT, (2.0, dry + 1e3, P_W))
    assert not isinstance(refused.value, SetChangedError)
    assert material.open_at(POINT, wet, (label(vapour),)) == (label(vapour),)
    # FINDING F7-WO4-2: this method answers stable states only, so past the reappearance the
    # vapour alone neither evaluates nor has an iota, and on the near side iota is unanswered
    near = material.indicators(POINT, (2.0, dry + 1e3, P_W))
    assert near.iota == () and "phase_not_stable" in near.unanswered[0][1]
    with pytest.raises(DomainError):
        material.evaluate(POINT, (2.0, dry - 1e3, P_W))
    both = (label(vapour), label(liquid))
    assert material.open_at(POINT, (2.0, dry + 1e3, P_W), both) == both
    assert len(material.evaluate(POINT, (2.0, dry - 1e3, P_W)).amounts) == 2


def test_a_composition_free_method() -> None:
    """The sheet method (K free of composition, V and L, three components): the closed iota on
    both sides, and a liquid that leaves and comes back."""
    material = sheet_material()
    material.state_point(
        POINT,
        StateInputs((("a", "b", "c"),), ("T", "P")),
        TP,
        next(iter(material._compositions)),
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("T",)),
    )
    n, p = (1.0, 1.0, 1.0), 1e5

    def signature(t: float) -> tuple[str, ...]:
        material.open(POINT, (*n, t, p))
        return material.signature(POINT) or ()

    low, high = 350.0, 600.0
    assert signature(low) == ("VAPOR", "LIQUID") and signature(high) == ("VAPOR",)
    for _ in range(60):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if len(signature(middle)) == 2 else (low, middle)
    dew = 0.5 * (low + high)
    vapour, both = (label("VAPOR"),), (label("VAPOR"), label("LIQUID"))
    material.open(POINT, (*n, 350.0, p))
    wet = (*n, dew - 1e-6, p)
    assert material.open_at(POINT, wet, vapour) == vapour
    iota = {d: dict(material.indicators(POINT, (*n, dew + d, p)).iota) for d in (-1.0, 1.0)}
    assert iota[-1.0][both[1]] < 0.0 < iota[1.0][both[1]]
    assert material.open_at(POINT, (*n, dew, p), both) == both
    seeded = material.evaluate(POINT, (*n, dew, p)).phase_amounts[1]
    found = material.evaluate(POINT, (*n, dew - 1e-3, p))
    assert np.array(seeded) / sum(seeded) == pytest.approx(
        np.array(found.phase_amounts[1]) / found.amounts[1], rel=1e-4
    )


def test_a_pure_solid_leaves_and_appears() -> None:
    """The set algebra on a solid's face (S + solvent, a liquid and `SOLID(S)`): the solid's trial
    phase is its pure component, and its closed iota has the right sign on both sides."""
    face, z, p = sl(), np.array([1.0, 1.0]), 1e5
    low, high = 250.0, 400.0

    def flash(t: float) -> Any:
        return flash_face(face, tuple(z), "TP", p, t, (0.1, 0.1))

    assert len(flash(low).slots) == 2 and len(flash(high).slots) == 1
    for _ in range(45):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if len(flash(middle).slots) == 2 else (low, middle)
    wet, solid = flash(low).slots
    kept, gone = opening.without(face, (wet, solid), Counter([("SOLID", solid.phase.qualifier)]), z)
    assert gone == (solid,) and kept[0].n == tuple(z)
    entries = opening.continued(face, kept, opening.restarted(face, gone, ()))
    ((phase, kind, iota),) = [(e.phase, e.kind, e.iota) for e in entries]
    assert (phase, kind, iota) == (solid.phase, "pure", 0.0)
    (cold,), (hot,) = (track(face, kept, t, p, entries) for t in (low - 1.0, high + 1.0))
    assert cold.iota is not None and hot.iota is not None and cold.iota < 0.0 < hot.iota
    bulk, new = opening.seeded(face, kept, cold, (low, p, z))
    assert new.n == (0.0, pytest.approx(SEED * 2.0)) and new.phase == solid.phase
    assert np.array(bulk[0].n) + np.array(new.n) == pytest.approx(z, rel=1e-15)
    assert opening.continued(face, (*bulk, new), ()) == ()


def test_a_seed_moves_at_most_half_of_a_component() -> None:
    """A largest slot that holds 1e-10 of a component the seed asks 5e-10 of: half of it moves, the
    new phase keeps its trial composition, no amount is negative and the totals stay exact."""
    at = edge("C3")
    face = w3.cubic().face
    major, trace = np.flatnonzero(at.n)
    total, w = np.zeros(len(at.n)), np.zeros(len(at.n))
    total[major], total[trace] = 1.0, 1e-10
    w[major], w[trace] = 0.5, 0.5
    held = (Slot(TWO[0], "FLUID", at.root, tuple(total.tolist())),)
    entry = Incipient(TWO[1], "FLUID", "trial", tuple(w.tolist()), at.born, 0.0)
    (bulk,), new = opening.seeded(face, held, entry, (at.t, at.p, total))
    print(f"\nseed asks {SEED * w[trace]:.1e} of {total[trace]:.1e}: moves {new.n[trace]:.3e}")
    assert new.n[trace] == pytest.approx(0.5 * total[trace], rel=1e-15)
    assert new.n[major] == pytest.approx(new.n[trace], rel=1e-15)
    assert min(*bulk.n, *new.n) >= 0.0
    assert np.array_equal(np.array(bulk.n) + np.array(new.n), total)
