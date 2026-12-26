"""Set S7: two bubble points on which the specification's kernel ends in the typed failure `newton`
(FINDING LINE08-X13-BUBBLE), and the sweeps S1 to S6 in part (X13.A33 runs them all).

The states are judged by the reference kernel (`x13_sweeps.judge`): balances and tangent plane."""

from __future__ import annotations

import importlib
import json
from dataclasses import replace
from typing import Any

import pytest
from x13_support import SCRIPTS, face, gibbs_system, oracle, solver, standard

from openflowsheet.reaction import (
    EquilibriumState,
    ReactionEquilibriumNotConvergedError,
    descent,
    equilibrium,
)
from openflowsheet.reaction.controls import CONTROLS, Controls

STATES = {
    "a": (("N2", "H2", "NH3", "H2O"), (0.0018, 0.0157, 1.7637, 0.1977), 302.0, 6035325.200289829),
    "b": (
        ("Ar", "NH3", "H2O", "CO2", "CH4", "CO", "H2", "N2"),
        (0.0, 1.1571, 0.1318, 0.0, 0.0, 0.0, 0.0027, 0.0066),
        263.4,
        5238753.1517924825,
    ),
}
OFFSETS = (0.0, 1e-7, -1e-7, 1e-6, -1e-6, 1e-5, -1e-5)
#: Beyond S7: the bubble points themselves lie near +2.331e-6 (a) and +2.977e-6 (b).
AT_THE_BUBBLE = {"a": (2.2e-6, 2.3e-6, 2.33e-6, 2.35e-6), "b": (2.8e-6, 2.97e-6, 2.98e-6, 3e-6)}


def sweeps() -> Any:
    oracle()  # puts the scripts on the path
    return importlib.import_module("x13_sweeps")


def judged(name: str, offset: float) -> tuple[int, float, float]:
    """(phases, G/RT, ε_G) of the returned state, which the reference accepts."""
    species, feed, t, base = STATES[name]
    p = base * (1.0 + offset)
    got = solver(species, feed, t, p, None)
    why, gibbs = sweeps().judge(species, list(feed), t, p, None, got)
    assert why is None
    assert got[2] <= 60
    k = oracle()
    one = k.equilibrium(k.Face(species, False, k.FL), list(feed), t, p, slots=1).state
    assert gibbs <= one.G + one.floor  # the best state of one phase
    return len(got[1]), gibbs, one.floor


@pytest.mark.parametrize("offset", OFFSETS)
@pytest.mark.parametrize("name", sorted(STATES))
def test_s7(name: str, offset: float) -> None:
    phases, _, _ = judged(name, offset)
    assert phases == (1 if offset == 1e-5 else 2)


@pytest.mark.parametrize("name", sorted(STATES))
def test_s7_across_the_bubble_point(name: str) -> None:
    found = [judged(name, d)[0] for d in AT_THE_BUBBLE[name]]
    assert found == sorted(found, reverse=True)
    assert (found[0], found[-1]) == (2, 1)


def kernel_at(offset: float, controls: Controls = CONTROLS) -> EquilibriumState:
    species, feed, t, base = STATES["a"]
    p = base * (1.0 + offset)
    g0 = standard(species, t)
    return equilibrium(gibbs_system(species), [feed], t, p, g0, face(species), controls=controls)


def test_s7_control_halving_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without the shrinking slot's share in the contraction test, state (a) ends as the finding
    says: its one-phase state has a witness (tm* = -2.1e-6), so fewer phases are no answer there.
    Only the second opening of 2.4 step 4 (d) then still finds the state, so it is off here. At the
    bubble point itself fewer phases are the answer, and the result says that G did not decide."""
    monkeypatch.setattr(descent, "contracted", lambda size, last: size <= last / 2.0)
    with pytest.raises(ReactionEquilibriumNotConvergedError, match="newton"):
        kernel_at(0.0, replace(CONTROLS, reopenings=0))
    state = kernel_at(2.331e-6)
    assert len(state.phases) == 1
    assert state.near_threshold


def test_near_threshold_is_not_set_away_from_a_boundary() -> None:
    assert not kernel_at(1e-3).near_threshold
    assert not kernel_at(-1e-2).near_threshold


@pytest.mark.parametrize("name", ["S1", "S2", "S3", "S4", "S5", "S6"])
def test_a33_a_part_of_each_sweep(name: str) -> None:
    rows = json.loads((SCRIPTS / "x13_sweeps.json").read_text())["sets"][name]
    for row in rows[:: max(1, len(rows) // 8)]:
        args = (row["species"], row["feed"], row["T"], row["P"], None)
        got = solver(*args)
        why, gibbs = sweeps().judge(*args, got)
        assert why is None
        assert got[2] <= 60
        assert gibbs <= row["G_over_RT"] + 1e-9 * abs(row["G_over_RT"])
