"""F6-W5b2b task 2: `specification_degenerate(<spec>)` at an XP point's opening (sheet C3,
DECISION F6-W5b2b-3), on the sheet method's `MaterialModel`.

A TP point registered with `degenerate` refuses at `open` where (T, P) does not fix the state: a
pure fluid exactly at T_sat(P), where the one-component stability test finds the inactive
candidate exactly as stable (`tm_min == 0.0`). Pure B at P_r = 1e5 Pa has T_sat = T_b = 360 K
exactly (sheet §2: K_B = 1 there)."""

from __future__ import annotations

from typing import Final

import pytest
from sheet_method import SUBSTREAM, fresh

from openflowsheet.material.model import (
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.registry.tokens import Coded

REFUSAL: Final = Coded("specification_degenerate", {"specification": "s"})
TP: Final = (("T", "temperature"), ("P", "pressure"))


def _open(n: tuple[float, ...], t: float, p: float = 1.0e5, refusal: Coded | None = REFUSAL):
    model, _ = fresh()
    model.state_point(
        "s#xp",
        StateInputs((("a", "b", "c"),), ("t", "p")),
        TP,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("h", "n"), mixture=()),
        degenerate=refusal,
    )
    return model.open("s#xp", (*n, t, p))


def test_pure_b_at_t_sat_is_degenerate() -> None:
    with pytest.raises(StatePointRefusedError) as refused:
        _open((0.0, 1.0, 0.0), 360.0)
    assert refused.value.coded == REFUSAL


@pytest.mark.parametrize(
    ("n", "t", "p"),
    [
        ((0.0, 1.0, 0.0), 359.99, 1.0e5),  # liquid: tm_min > 0
        ((0.0, 1.0, 0.0), 360.0, 1.2e5),  # T_sat(1.2e5) != 360 K
        ((1.0, 1.0, 1.0), 350.0, 1.0e5),  # a mixture's TP state is fixed (HTR-T)
        ((0.0, 0.0, 0.0), 360.0, 1.0e5),  # dormant: nothing is evaluated (sheet C4)
    ],
)
def test_a_fixed_state_is_not(n: tuple[float, ...], t: float, p: float) -> None:
    _open(n, t, p)


def test_without_the_check_the_flash_picks_a_phase() -> None:
    """The point without `degenerate` (a unit's point) opens at T_sat as before: one phase."""
    assert len(_open((0.0, 1.0, 0.0), 360.0, refusal=None).signature) == 1


def test_only_an_equilibrium_tp_point_takes_the_check() -> None:
    model, _ = fresh()
    with pytest.raises(ValueError, match="degeneracy"):
        model.state_point(
            "s#xp",
            StateInputs((("a", "b", "c"),), ("h", "p")),
            (("h", "specific_enthalpy"), ("P", "pressure")),
            SUBSTREAM,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(per_phase=("h", "n"), mixture=()),
            degenerate=REFUSAL,
        )
