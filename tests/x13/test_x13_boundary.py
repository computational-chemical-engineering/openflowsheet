"""X13 at a phase boundary: set S8 of `docs/derivations/X13-spec.md` section 6.6 on the kernel."""

from __future__ import annotations

import json
from typing import Any

import pytest
from x13_support import SCRIPTS, at_enthalpy, datum, face, gibbs_system

from openflowsheet.methods.cubic_pr import R
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import CONTROLS
from openflowsheet.reaction.response import evaluated, point_at

ROWS: dict[str, dict[str, Any]] = {
    row["id"]: row for row in json.loads((SCRIPTS / "x13_boundary.json").read_text())["states"]
}
STARTS = (205.0, 480.0, 990.0)


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("name", ["J1", "J2", "J3", "J4", "J6", "N1", "N2", "N3"])
def test_the_enthalpy_flow_is_the_one_asked_for(name: str, start: float) -> None:
    """Section 2.5: |H_dot - H| <= 1e-9 RT n_tot, formed here from the returned amounts. The judge
    of the sweeps allows 1e-3 W, which a T that Newton no longer moves can miss."""
    row = ROWS[name]
    names, feed, p = tuple(row["species"]), row["feed"], row["P"]
    state = at_enthalpy(names, feed, row["H"], p, start).state
    amounts = ConservedAmounts(gibbs_system(names), [feed], CONTROLS)
    point = point_at(amounts, datum(names), face(names), state.temperature, p, CONTROLS)
    rt = R * state.temperature
    residual = rt * evaluated(point, datum(names), state).flow - row["H"]
    assert abs(residual) <= 1e-9 * rt * sum(state.amounts)
