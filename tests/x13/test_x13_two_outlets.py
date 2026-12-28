"""V7 where an element that ignites has two solutions (X13-rulings 13, X13-V7-TWO-OUTLETS): all
three stages hot (H), or stage 1 cold (C). The scan's `planted` march puts stage 1 on its cold
solution on chosen grids by a Newton start; no equation is changed."""

from __future__ import annotations

import json
from collections.abc import Collection
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from test_x13_pfr import FALSE

from benchmarks.x13 import two_outlets as scan
from openflowsheet.verify import plug_flow_check

ABOVE = FALSE["above_1"]
LAW = [(scan.SHIFT, scan.ORDERS, *ABOVE["law"][:2])]
#: log2(1 + b/6) with b = 2.532, the largest order of an end CHH (ruling 13).
MOST = 0.51


def v7(monkeypatch: Any, own: int, on: Collection[int], *, repair: bool) -> tuple[Any, float]:
    """V7's row and order for the outlet of kind `own` (0 is H, 1 is C) of the reactor of ruling 13
    (260 kJ/mol, N = 2), where the check's marches with `on` elements first find stage 1 cold."""
    monkeypatch.setattr(plug_flow_check, "_March", scan.planted(on, repair=repair))
    one, method, records = scan.reactor(LAW, scan.FEED)
    outlet = np.array([float(ABOVE["outlets"]["2"][own])])
    seen = plug_flow_check.outlets(one, method, records, "FLUID", "m", (4, 8))
    kinds = [0 if repair or n not in on else 1 for n in (4, 8)]
    expected = [float(ABOVE["outlets"][str(n)][k]) for n, k in zip((4, 8), kinds, strict=True)]
    assert [float(x[0]) for x in seen] == pytest.approx(expected, rel=0, abs=1e-12)
    monkeypatch.setattr(plug_flow_check, "outlets", lambda *_: seen)
    passed, ratio, order = scan.verdict((one, method, records), 2, [outlet, *seen])
    assert ratio < 1.0 or own == 1
    return passed, order


def test_the_end_hcc_passes_v7_without_the_repair(monkeypatch: Any) -> None:
    """The fault: the outlet is wrong by more than 0.7, and both rules pass it."""
    passed, order = v7(monkeypatch, 0, {4, 8}, repair=False)
    assert passed and order == pytest.approx(1.0435, rel=0, abs=5e-4)


@pytest.mark.parametrize(("own", "order"), [(0, -0.9664), (1, 0.4571)], ids=["H", "C"])
def test_the_check_s_marches_take_the_all_hot_solution(
    own: int, order: float, monkeypatch: Any
) -> None:
    passed, found = v7(monkeypatch, own, {4, 8}, repair=True)
    assert not passed and found == pytest.approx(order, rel=0, abs=5e-4)


def test_a_part_of_the_scan() -> None:
    """350 kJ/mol, at 0.9995 of the k_ref that ignites at the outlet: of the ends that rounding gave
    one or more pass; of the two that are left none does, and their order is that of the ruling."""
    rows = [
        r for r in REGISTERED["ruling_13"]["rows"] if (r["E_a_kJ_mol"], r["part"]) == (350, 0.9995)
    ]
    law = [(scan.SHIFT, scan.ORDERS, rows[0]["k_ref"], 350e3)]
    found = [r for r in scan.judged(law, scan.FEED, np.array([0.2]), []) if r["wrong"]]
    assert [r["elements"] for r in found] == [r["elements"] for r in rows] == [1, 2, 4]
    for new, old in zip(found, rows, strict=True):
        for kind, (passed, _, order) in new["ends"].items():
            assert (passed, order) == (
                old["ends"][kind][0],
                pytest.approx(old["ends"][kind][2], abs=5e-3),
            )
        for kind, most in (("HHH", -0.9), ("CHH", MOST)):
            assert not new["ends"][kind][0] and new["ends"][kind][2] <= most


REGISTERED = json.loads(Path(scan.__file__).with_suffix(".json").read_text("utf-8"))


def test_the_registered_scan_has_no_wrong_outlet_that_passes() -> None:
    marches = {name: found["marches"] for name, found in REGISTERED.items() if name in scan.SCANS}
    assert marches == {"spec_3.3": 66, "ruling_13": 84}
    for name in marches:
        after = REGISTERED[name]["after"]
        assert after["wrong_ends_that_pass"] == 0
        assert after["largest_order"]["HHH"] < 0.0 and after["largest_order"]["CHH"] <= MOST
        assert after["least_epsilon_at_order_1"] > 1e3
    gap = REGISTERED["ruling_13"]["gap_of_stages_2_and_3"]
    assert gap["largest_where_stage_3_is_hot"] < plug_flow_check._HOT / 100
    assert gap["least_of_the_others"] > plug_flow_check._HOT * 100


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="FINDING X13-V7-SLOW-SECOND: open, a design question",
)
def test_a_slow_second_reaction_does_not_hide_a_false_outlet() -> None:
    """The shift (300 kJ/mol) at 0.999 of its ignition, N = 1, with methanation so slow that it
    moves 9e-8 mol/s over the false hot length. All three grids are H and wrong by 0.7; the slow
    extent halves with the element, which makes the order 1.07, and it is small, which makes ε a
    tenth of its limit."""
    nu, orders, energy, _, feed = scan.TWO["consecutive"]
    laws = [(scan.SHIFT, scan.ORDERS, 0.140676, 300e3), (nu, orders, 3e-8, energy)]
    given = scan.reactor(laws, feed)
    end = plug_flow_check.outlets(*given, "FLUID", "x", (1, 2, 4))
    if not all(x[0] > 0.9 for x in end):
        pytest.fail("the grids are not all ignited", pytrace=False)
    passed, _, _ = scan.verdict(given, 1, end)
    assert not passed


def element(stages: list[float]) -> tuple[Any, Any, list[Any]]:
    """`_all_hot` of an element from 0 with these extents, where Newton's steps from the hot start
    end one unit in the last place beside them; the element, the result and the starts."""
    y = np.array([[x, 700.0] for x in stages])
    check: Any = object.__new__(plug_flow_check._March)
    starts: list[Any] = []

    def newton(start: Any, *_: Any) -> Any:
        starts.append(start)
        return np.nextafter(y, 1e3)

    check._newton = newton
    return y, check._all_hot(y, np.zeros(1), np.zeros(3), 1.0), starts


@pytest.mark.parametrize(
    ("stages", "solves"),
    [
        ([0.1, 0.5, 0.9], 0),  # resolved
        ([0.9, 0.9, 0.9], 0),  # all hot
        ([0.9 - 1e-7, 0.9 + 1e-7, 0.9], 0),
        ([0.8, 0.9, 0.9], 1),  # another solution is looked for, and there is none
        ([0.0, 0.0, 0.0], 0),  # nothing reacts
    ],
)
def test_the_solution_found_stays_bit_for_bit(stages: list[float], solves: int) -> None:
    y, kept, starts = element(stages)
    assert kept is y and len(starts) == solves
