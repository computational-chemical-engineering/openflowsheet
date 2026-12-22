"""F5-FIX: the F5 review's must-fixes (`docs/reviews/F5-review.md` M-1 to M-3), on wrappers of
Q4.A10's fixture (`x08_methods.ConfinedWaterMethod`). No registered method has such a face.

**M-1.** At C = 1 the `equilibrium` row compares every active slot with the first: a third slot
out of equilibrium fails, and the two-slot values are what they were.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_confined_exclusive import T_HOT, _tm_closed  # noqa: E402
from test_confined_exclusive_verifier import Slots, _rows  # noqa: E402

from openflowsheet.methods.phase_model import Field, PhaseModelValues  # noqa: E402

#: ln f of the confined water over the ideal gas's at pure water, 380 K, 1e5 Pa, as measured.
GAP: Final = 0.24934667125269883
PARTS: Final = ("value", "d_t", "d_p", "d_n")


class TwoRootMethod(xm.ConfinedWaterMethod):
    """The fixture with a second FLUID root, the confined liquid's values: at pure water, 380 K,
    root 1 lies `GAP` above root 0 in ln f."""

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> PhaseModelValues:
        gas = super().evaluate(phase, temperature, pressure, n)
        if phase != "FLUID":
            return gas
        liquid = super().evaluate("FLUID(water)", temperature, pressure, n)

        def both(name: str) -> Field:
            a, b = getattr(gas, name), getattr(liquid, name)
            return Field(*(np.concatenate([getattr(a, k), getattr(b, k)]) for k in PARTS))

        fields = {name: both(name) for name in ("ln_phi", "h", "s", "v", "rho")}
        stacked = {
            k: np.concatenate([getattr(gas, k), getattr(liquid, k)])
            for k in ("present", "character")
        }
        return replace(gas, **fields, **stacked)


@pytest.mark.parametrize(
    ("face", "slots"),
    [
        (
            xm.ConfinedWaterMethod(),
            [("FLUID", 0, 0.4), ("FLUID.2", 0, 0.3), ("FLUID(water)", 0, 0.3)],
        ),
        (  # the off slot in the middle
            xm.ConfinedWaterMethod(),
            [("FLUID", 0, 0.4), ("FLUID(water)", 0, 0.3), ("FLUID.2", 0, 0.3)],
        ),
        (TwoRootMethod(), [("FLUID", 0, 0.4), ("FLUID.2", 0, 0.3), ("FLUID.3", 1, 0.3)]),
        (xm.ConfinedWaterMethod(), [("FLUID", 0, 0.7), ("FLUID(water)", 0, 0.3)]),  # control
    ],
)
def test_m1_every_slot_is_compared(face: Any, slots: list[tuple[str, int, float]]) -> None:
    claim: Slots = [(label, root, (amount, 0.0)) for label, root, amount in slots]
    row = _rows(face, T_HOT, claim, "exact")["equilibrium"]
    print(f"\n{[s[0] for s in slots]}: {row.result} {row.value!r}")
    assert (row.result, row.value) == ("fail", GAP)
    assert abs(GAP + _tm_closed()) <= 1e-12


def test_m1_three_slots_in_equilibrium_pass() -> None:
    claim: Slots = [(label, 0, (0.3, 0.0)) for label in ("FLUID", "FLUID.2", "FLUID.3")]
    row = _rows(xm.ConfinedWaterMethod(), T_HOT, claim, "exact")["equilibrium"]
    assert (row.result, row.value) == ("pass", 0.0)
