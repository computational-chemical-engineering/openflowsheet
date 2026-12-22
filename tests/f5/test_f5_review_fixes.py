"""F5-FIX: the F5 review's must-fixes (`docs/reviews/F5-review.md` M-1 to M-3), on wrappers of
Q4.A10's fixture (`x08_methods.ConfinedWaterMethod`). No registered method has such a face.

**M-1.** At C = 1 the `equilibrium` row compares every active slot with the first: a third slot
out of equilibrium fails, and the two-slot values are what they were.

**M-2.** The verifier's search tests every one-component confined fluid model, declared
`confined_exclusive` or not, as the solver does: a `local` claim fails on FLUID(N2). A NaN trial at
C = 1 (a model without the component) is skipped and hides no later one.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_confined_exclusive import T_D, T_HOT, P, _tm_closed  # noqa: E402
from test_confined_exclusive_verifier import Slots, _audit, _rows  # noqa: E402
from test_vs1_tpd_search import _claim  # noqa: E402

from openflowsheet.methods.phase_model import Field, PhaseModelValues  # noqa: E402
from openflowsheet.phase.labels import label as phase_id  # noqa: E402
from openflowsheet.phase.multiphase import Slot  # noqa: E402
from openflowsheet.phase.multiphase import test_set as stability_of  # noqa: E402
from openflowsheet.verify.phase_check import FLUID, _least_trial  # noqa: E402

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


#: tm* of FLUID(N2) (f = 0.5e5 Pa) against {FLUID} at (0.1, 0.9), P: ln 0.5 - ln 0.9.
N2_TM: Final = -0.5877866649021191
N2_LED: Final[Slots] = [("FLUID", 0, (0.1, 0.9))]


class TwoConfinedMethod(xm.ConfinedWaterMethod):
    """The fixture with a second confined model, FLUID(N2) at the fugacity 0.5e5 Pa."""

    def __init__(self, *, exclusive: tuple[str, ...] = ()) -> None:
        super().__init__(exclusive=exclusive)
        self.supports = {"FLUID(water)": ("water",), "FLUID(N2)": ("N2",)}

    @property
    def phase_models(self) -> tuple[str, ...]:
        return ("FLUID", "FLUID(water)", "FLUID(N2)")

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> PhaseModelValues:
        if phase != "FLUID(N2)":
            return super().evaluate(phase, temperature, pressure, n)
        values = super().evaluate("FLUID(water)", temperature, pressure, n)
        ln_phi = values.ln_phi.value.copy()
        ln_phi[..., 0] = np.nan
        ln_phi[..., 1] = np.log(0.5e5) - np.log(np.asarray(pressure, dtype=float))
        return replace(values, phase=phase, ln_phi=replace(values.ln_phi, value=ln_phi))


@pytest.mark.parametrize("exclusive", [("water",), ()])
def test_m2_a_second_confined_model_is_tested(exclusive: tuple[str, ...]) -> None:
    face = TwoConfinedMethod(exclusive=exclusive)
    row = _rows(face, T_D + 5.0, N2_LED, "local")["stability"]
    print(f"\ndeclared {exclusive}, local: {row.result} {row.value!r}, {row.reason}")
    assert (row.result, row.value) == ("fail", N2_TM)
    assert "pure_phase[N2] on FLUID(N2)" in row.reason
    assert abs(N2_TM - (np.log(0.5) - np.log(0.9))) <= 1e-12
    assert _audit(face, T_D + 5.0, N2_LED)[0].result == "fail"
    slots = [Slot(phase_id(m), m, root, n) for m, root, n in N2_LED]
    solver = stability_of(face, slots, T_D + 5.0, P)
    assert solver.result == "fail" and solver.witness is not None
    assert solver.witness.model == "FLUID(N2)" and abs(solver.witness.tm - N2_TM) <= 1e-12


def test_a_nan_trial_hides_no_later_one() -> None:
    """`_least_trial` on trials in model order, the first without the component (NaN)."""
    face: Any = xm.ConfinedWaterMethod()
    point, _ = _claim(face, "S", T_HOT, P, [("FLUID", 0, (0.0, 1.0))])
    one: Any = SimpleNamespace(face=face, point=point, components=face.components)
    trials = [("FLUID(water)", {"lnphi_N2": np.nan}), (FLUID, {"lnphi_N2": -0.5})]
    assert _least_trial(one, 0.0, trials, "lnphi_N2") == (-0.5, FLUID, "")
    assert _least_trial(one, 0.0, trials[:1], "lnphi_N2") == (None, None, "")
