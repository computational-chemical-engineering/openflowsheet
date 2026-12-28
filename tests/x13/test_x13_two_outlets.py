"""V7 where an element that ignites has two solutions (X13-rulings 13, X13-V7-TWO-OUTLETS): all
three stages hot (H), or stage 1 cold (C). A Newton start puts stage 1 on its cold solution on
chosen grids; no equation is changed."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import replace
from typing import Any

import numpy as np
import pytest
from test_x13_pfr import CASES, FALSE, SHIFT, march

from openflowsheet.verify import plug_flow_check
from openflowsheet.verify.plug_flow_check import MarchError

ABOVE = FALSE["above_1"]


def plant(monkeypatch: Any, grids: Collection[int]) -> list[int]:
    """In an element that ignites, of a march of volume 1 with one of `grids` elements, Newton's
    steps from the element's beginning are replaced by steps from a cold stage 1 and two hot ones.
    Returns the list in which each such element leaves its grid."""
    solve, planted = plug_flow_check._March._newton, []

    def newton(self: Any, y: Any, before: Any, z: Any, step: float) -> Any:
        grid = round(1.0 / step)
        if len(y) == 1 or grid not in grids or not np.array_equal(y[0, :-1], before):
            return solve(self, y, before, z, step)
        try:
            found = solve(self, y, before, z, step)
            if found[2, 0] - before[0] < 0.5:
                return found
        except MarchError:
            pass
        start = self._spent(y[0], z, step)
        start[0] = y[0] + 0.1 / (start[0, 0] - y[0, 0]) * (start[0] - y[0])
        planted.append(grid)
        return solve(self, start, before, z, step)

    monkeypatch.setattr(plug_flow_check._March, "_newton", newton)
    return planted


def ended(own: int) -> tuple[Any, list[float]]:
    """V7's row of the reactor of ruling 13 (260 kJ/mol, N = 2) with the outlet of kind `own`, 0 for
    H and 1 for C, and the outlets of the check's own marches."""
    one, provider, records = march({**CASES["PF5"], "law": ABOVE["law"]}, True, dict(SHIFT), False)
    given = provider, records, "FLUID", "m"
    at = replace(one, elements=2, outlet=(float(ABOVE["outlets"]["2"][own]),))
    seen: list[float] = []
    marches = plug_flow_check.outlets

    def outlets(*args: Any) -> Any:
        found = marches(*args)
        seen.extend(float(x[0]) for x in found)
        return found

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(plug_flow_check, "outlets", outlets)
        return plug_flow_check.discretisation_check(at, *given), seen


def test_the_end_hcc_passes_v7(monkeypatch: Any) -> None:
    """The fault: the outlet is wrong by more than 0.7, and both rules pass it."""
    planted = plant(monkeypatch, {4, 8})
    row, seen = ended(0)
    assert planted == [4, 8]
    registered = [float(ABOVE["outlets"][n][1]) for n in ("4", "8")]
    assert seen == pytest.approx(registered, rel=0, abs=1e-12)
    order = plug_flow_check._order(
        np.array([float(ABOVE["outlets"]["2"][0])]), *(np.array([x]) for x in seen), 1.0
    )
    print(f"order {order} epsilon {row.value} limit {row.tolerance}")
    assert order == pytest.approx(1.0435, rel=0, abs=5e-4)
    assert row.value == pytest.approx(8.8167e-7, rel=1e-4)
    assert row.result == "pass"
