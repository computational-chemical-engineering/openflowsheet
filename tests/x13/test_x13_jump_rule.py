"""V7's march on from a jump (X13-rulings 16; X13-spec 7, A53 to A59), and what V7 still passes.

The reactors are those of `benchmarks/x13/resolved_march.py`; the claimed outlets are the check's
own marches with N elements, as registered beside it."""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from test_x13_pfr import SHIFT, check
from unit_support import document, failing, power_law, quantity, rate, run

from benchmarks.x13 import jump_rule_check, jump_rule_review2, resolved_march
from benchmarks.x13 import two_outlets as scan
from openflowsheet.verify import plug_flow_check
from openflowsheet.verify.plug_flow_check import _March

REGISTERED = json.loads(Path(resolved_march.__file__).with_suffix(".json").read_text("utf-8"))
AT_THE_OUTLET = (
    "the reactor ignites, or nearly does, in the last 1/1024 of its volume: no number of elements "
    "resolves its outlet"
)


class Seen:
    """V7's row for a reactor and a claimed outlet; `plain`, the row by ε and the order alone; and
    the added marches, each its first element and its outlet."""

    def __init__(self, given: Any, elements: int, outlet: Any, patch: Any) -> None:
        self.added: list[tuple[int, Any]] = []
        divided, estimated = _March.divided, plug_flow_check.estimated

        def march(self_: Any, state: Any, first: int, grid: int) -> Any:
            self.added.append((first, divided(self_, state, first, grid)))
            return self.added[-1][1]

        def plain(*args: Any) -> Any:
            self.plain = estimated(*args)
            return self.plain

        patch.setattr(_March, "divided", march)
        patch.setattr(plug_flow_check, "estimated", plain)
        one = replace(given[0], elements=elements, outlet=tuple(map(float, outlet)))
        self.row = plug_flow_check.discretisation_check(one, *given[1:], "FLUID", "x")
        self.code = f"discretisation_unresolved(R, {elements}): "


def paired(part: str) -> list[Any]:
    """The cases of a part of the prototype, each with its registered row."""
    cases = {"ends": resolved_march.ends, "controls": resolved_march.controls}[part]()
    return [
        pytest.param(given, n, row, id="-".join(map(str, (*keys.values(), n))))
        for (keys, given, n), row in zip(cases, REGISTERED[part], strict=True)
    ]


ENDS, CONTROLS = paired("ends"), paired("controls")
AUTOCATALYTIC, PF6, SLOW, PLACE = ENDS[5], *(CONTROLS[k] for k in (12, 13, 14))


def test_a53_the_claims_that_need_no_reactor() -> None:
    """Claim 1 is algebra; claim 2 the largest shift over a grid of steps (3.8e-5 by the review,
    whose grid is finer; 3.7e-5 on this one). `claims` itself asserts w < 0.8."""
    found = resolved_march.claims()
    assert found["least_misfit_of_a_jump"] == pytest.approx(1 / 3, rel=0, abs=1e-6)
    shifts = found["largest_shift"]
    assert shifts["1.0"] == max(shifts.values()) == pytest.approx(3.8e-5, rel=0.03)
    assert max(shifts[p] for p in ("3.0", "5.0", "20.0", "inf")) <= 1.08e-5
    assert found["margin"] == pytest.approx(26, abs=0.5)


def test_the_misfit_of_an_element() -> None:
    """A parabola has none; an extent that is hot from a stage on misses by 1/3 or more; a change
    below the floor is not read; the largest over the reactions counts."""
    c = plug_flow_check._collocation()[0]
    before = np.array([0.25, 0.5])

    def misfit(*extents: Any) -> float:
        y = np.column_stack([*(x + b for x, b in zip(extents, before, strict=True)), np.ones(3)])
        return plug_flow_check._misfit(y, before, 1e-11)

    smooth = c - 3.0 * c**2
    assert misfit(smooth, 0.0 * c) < 1e-14
    hot = [np.array(p, float) for p in itertools.product((0, 1), repeat=3) if any(p)]
    assert min(misfit(smooth, 0.4 * p) for p in hot) == pytest.approx(1 / 3)
    assert misfit(smooth, 0.9e-11 * hot[0]) < 1e-14


@pytest.mark.parametrize(("given", "elements", "row"), ENDS[:5])
def test_a_slow_second_reaction_does_not_hide_a_false_outlet(
    given: Any, elements: int, row: Any, monkeypatch: Any
) -> None:
    """A54 (X13-V7-SLOW-SECOND): the shift at 0.999 of its ignition with a slow methanation. The
    reactor ignites just behind its outlet, and every grid inside. By ε and the order four of the
    five outlets pass; the fifth fails on the order."""
    found = Seen(given, elements, row["outlet"], monkeypatch)
    assert found.plain.result == ("pass" if row["V7_now"][0] else "fail")
    assert found.row.result == "fail"
    if found.plain.result == "pass":
        assert [end for _, end in found.added] == [None]
        assert found.row.reason == found.code + AT_THE_OUTLET
    else:
        assert found.row == found.plain and not found.added


def test_a54_the_solver_s_own_end(monkeypatch: Any) -> None:
    """At N = 4 the solver's last element can have stage 1 cold (CHH). With methanation 1e-7 that
    end passes by ε and the order, where the check's own does not."""
    given, elements, _ = ENDS[3].values
    cold, hot, _ = scan.outlets(given, elements, [])
    assert np.abs(cold - hot).max() > 1e-9
    found = Seen(given, elements, cold, monkeypatch)
    assert found.plain.result == "pass" and found.row.result == "fail"
    assert found.row.reason == found.code + AT_THE_OUTLET


def test_a55_an_autocatalytic_reaction_ignites_falsely_in_the_first_element(
    monkeypatch: Any,
) -> None:
    """X13-V7-AUTOCATALYTIC, one reaction: the trace grows to 9.2e-4 in the reactor, and on each
    grid the first element ignites; the hot elements behind it agree within 1e-11."""
    given, elements, row = AUTOCATALYTIC.values
    found = Seen(given, elements, row["outlet"], monkeypatch)
    assert found.plain.result == "pass" and found.row.result == "fail"
    ((first, end),) = found.added
    assert first == 0 and end[0] == pytest.approx(9.23e-4, rel=0.02)
    told = "the profile jumps in element 1 of the 4 of the finest grid, and a march in shorter "
    assert found.row.reason is not None
    told += "steps gives an extent that differs by 0.93 mol/s (limit"
    assert found.row.reason.startswith(found.code + told)


#: The all-hot outlets of the grids of 16 and 32 in X13-V7-PLACE.
PLACED = ((0.9212545404703191, 0.008325784980367712), (0.9212545403706661, 0.008325785066393664))


def test_a55_an_ignition_that_every_grid_places_at_the_same_wrong_node(monkeypatch: Any) -> None:
    """X13-V7-PLACE: the reactor ignites at 0.769 of its length and the grids of 8, 16 and 32 at
    0.75, with a slower reaction behind it. The distance is that of the first extent, 7.9e-4; the
    second is 6.8e-4 off. Rounding can put the element of 16 that ignites on its solution with a
    cold stage 1; then the order refuses the outlet too, so the rule is judged on `PLACED`."""
    given, elements, row = PLACE.values
    found = Seen(given, elements, row["outlet"], monkeypatch)
    assert found.row.result == "fail"
    one = replace(given[0], elements=elements, outlet=tuple(row["outlet"]))
    plain = plug_flow_check.estimated(one, *map(np.array, PLACED))
    assert plain.result == "pass" and plain.value <= plain.tolerance
    if not found.added:
        assert "observed order" in str(found.row.reason)
        march = _March(one, *given[1:], "FLUID", "x")
        march.outlet(4 * elements)
        assert march.jump is not None
        found.row = plug_flow_check._followed(march, *march.jump, plain)
    assert found.row.value is not None and found.row.value <= found.row.tolerance
    ((first, end),) = found.added
    assert first == 22 and end == pytest.approx([0.922045, 0.007644], rel=0, abs=1e-5)
    assert abs(end[1] - row["outlet"][1]) == pytest.approx(6.8e-4, rel=0.01)
    assert found.row.result == "fail" and found.row.reason == (
        f"{found.code}the profile jumps in element 23 of the 32 of the finest grid, and a march in "
        "shorter steps gives an extent that differs by 0.00079 mol/s (limit 6.9e-07): the elements "
        "do not resolve this jump, or make one that the reactor does not have"
    )


@pytest.mark.parametrize(("given", "elements", "row"), CONTROLS[:12] + CONTROLS[15:])
def test_a56_a_reactor_without_a_jump_keeps_its_row(
    given: Any, elements: int, row: Any, monkeypatch: Any
) -> None:
    """PF1 to PF5 and PF7: nothing is added, also where ε or the order fails a reactor that
    jumps. PF3's ε is rounding."""
    found = Seen(given, elements, row["outlet"], monkeypatch)
    assert found.row is found.plain and not found.added
    passed, ratio, _ = row["V7_now"]
    assert (found.row.result == "pass") is passed
    if ratio > 1e-6:
        assert found.row.value / found.row.tolerance == pytest.approx(ratio, rel=1e-3)


@pytest.mark.parametrize(("case", "ratio"), [(PF6, 3.6e-4), (SLOW, 3.0e-3)], ids=["PF6", "slow"])
def test_a57_a_right_ignition_inside_keeps_its_verdict(
    case: Any, ratio: float, monkeypatch: Any
) -> None:
    given, elements, row = case.values
    found = Seen(given, elements, row["outlet"], monkeypatch)
    ((first, end),) = found.added
    assert first == row["first_jump"]
    assert found.row is found.plain and found.row.result == "pass"
    over = 4 / 3 * np.abs(np.array(row["outlet"]) - end).max() / (1e-6 * np.abs(end).max())
    assert over == pytest.approx(ratio, rel=0.05) and over <= 0.01


def test_a58_the_added_march_against_the_closed_form() -> None:
    """Isothermal autocatalysis: every ignition on the right side, and the outlets of the reactors
    that do not ignite within the claim's shift of 3.8e-5 of the length."""
    ignited = 0
    for keys, given in resolved_march.isothermal():
        true = resolved_march.logistic(keys)
        for n in (1, 8):
            march = _March(*given, "FLUID", "x")
            end = march.divided(march.beginning(), 0, 4 * n)
            assert end is not None
            hot = bool(end[0] >= 0.5)
            assert hot is (true["half_at"] <= 1.0), (keys, n)
            if not hot:
                assert end[0] == pytest.approx(true["outlet"][0], rel=3.8e-5 * keys["growth"])
            ignited += hot
    assert ignited == 14


def test_a59_reactions_in_series_from_the_first_reactant_alone() -> None:
    """X13-V7-NO-INTERMEDIATE through the service: neither H2 nor CH4 is fed."""
    species = ("CO", "H2O", "CO2", "H2", "CH4")
    laws = {
        "r1": rate(10.0, 700.0, 60e3, {"CO": 1, "H2O": 1}, True),
        "r2": rate(0.05, 700.0, 80e3, {"CO": 1, "H2": 3}, True),
    }
    fed = dict(zip(species, (1.0, 3.0, 0.0, 0.0, 0.0), strict=True))
    found = run(
        document(
            "std.pfr",
            species,
            [(fed, 600.0)],
            1e5,
            reactions={"r1": SHIFT, "r2": {"CO": -1, "H2": -3, "CH4": 1, "H2O": 1}},
            kinetics=power_law(laws, "fugacity"),
            parameters={
                "volume": quantity("volume", "m3", 1.0),
                "elements": quantity("dimensionless", "1", 16),
                "thermal": "uniform_flux",
            },
        )
    )
    assert found.certificate.verification_status == "VERIFIED", failing(found)
    assert check(found).result == "pass"


def test_a59_the_check_s_march_of_three_reactions_in_series() -> None:
    """A to B to C to D from pure A, isothermal and of first order, against the closed form."""
    k = (0.75, 1.25, 0.5)
    names = ("CO", "CO2", "H2", "CH4")
    laws = [
        ({a: -1.0, b: 1.0}, {a: 1.0}, x, 0.0)
        for (a, b), x in zip(itertools.pairwise(names), k, strict=True)
    ]
    one, *rest = scan.reactor(laws, dict(zip(names, (1.0, 0.0, 0.0, 0.0), strict=True)))
    rates = tuple(replace(r, reversible=False) for r in one.rates)
    one = replace(one, temperature=500.0, rates=rates)
    (end,) = plug_flow_check.outlets(one, *rest, "FLUID", "x", (16,))
    a, b = math.exp(-k[0]), math.exp(-k[1])
    first, second = 1.0 - a, 1.0 - a - k[0] / (k[1] - k[0]) * (a - b)
    third = 1.0 - sum(math.exp(-x) * math.prod(y / (y - x) for y in k if y != x) for x in k)
    assert end == pytest.approx([first, second, third], rel=0, abs=1e-8)


@pytest.fixture
def cheap(monkeypatch: Any) -> None:
    """The check on the cheap method of `benchmarks/x13/jump_rule_review2.py`."""
    for name, value in jump_rule_review2.replaced().items():
        monkeypatch.setattr(plug_flow_check, name, value)


@pytest.mark.usefixtures("cheap")
@pytest.mark.parametrize("row", jump_rule_review2.SERIES, ids=lambda row: f"{row[0]:.0f}K-{row[1]}")
def test_rounding_does_not_stop_the_added_march(row: Any) -> None:
    """A series from CO and H2O alone that is fast at the inlet: Newton's first move of the
    methanation is 0 with rounding, which can put CH4 below 0 at every length of the step. The
    outlets are right (docs/reviews/LINE08-X13-review2.md, finding 1)."""
    given, elements = jump_rule_review2.series_reactor(row), row[1]
    own = jump_rule_review2.march(given).outlet(elements)
    assert jump_rule_review2.judged(given, elements, own) == "pass"


@pytest.mark.usefixtures("cheap")
def test_an_extent_ten_times_the_limit_off_is_refused(monkeypatch: Any) -> None:
    """The shift by two rate laws, fast at the inlet, with 2 elements: the grids agree on a split of
    the extent between the two laws that is 7.3e-6 mol/s off. The other refused cases are at 1000
    times the limit or more, so this one holds the limit itself."""
    laws = [
        (scan.SHIFT, scan.ORDERS, 295.75270978683346, 114941.31726137527),
        (scan.SHIFT, {"CO": 1.0}, 1.6601996242633672e-06, 146445.80323805296),
    ]
    one, *rest = jump_rule_review2.reactor(laws, scan.FEED, 472.35649285650135)
    rates = (one.rates[0], replace(one.rates[1], reversible=False))
    given = (replace(one, duty=-1997.9207800994657, rates=rates), *rest)
    own = jump_rule_review2.march(given).outlet(2)
    found = Seen(given, 2, own, monkeypatch)
    assert found.plain.result == "pass" and found.plain.value < 0.01 * found.plain.tolerance
    ((first, end),) = found.added
    assert first == 0
    over = 4 / 3 * np.abs(own - end).max() / (1e-6 * np.abs(end).max())
    assert over == pytest.approx(10.3, rel=0.05)
    assert found.row.result == "fail" and "differs by 7.3e-06 mol/s" in str(found.row.reason)


def test_only_rounding_is_read_as_a_zero_amount() -> None:
    """Down to -1e-15 of the largest feed the state is that of the amount 0; below, refused."""
    feed = {**scan.FEED, "CH4": 0.0}
    law = (1.0, 80e3, 1.0, 80e3)
    march = _March(*scan.reactor(jump_rule_review2.two(*law), feed), "FLUID", "x")
    y = march.beginning()

    def at(extent: float) -> Any:
        rates, flow = march.stage(np.array([0.1, extent, y[-1]]))
        return *rates, flow

    assert at(-0.9e-15 * march.scale) == pytest.approx(at(0.0), rel=1e-13)
    with pytest.raises(plug_flow_check.MarchError, match="negative amount"):
        at(-1.1e-15 * march.scale)


def planted(fits: Any, patch: Any) -> tuple[_March, list[tuple[float, float]]]:
    """A march whose steps have the misfits `fits`, one after the other, and its accepted steps."""
    taken: list[tuple[float, float]] = []

    def step(_: Any, state: Any, z: float, h: float) -> Any:
        fit = next(fits)
        if fit <= plug_flow_check._SMOOTH:
            taken.append((z, h))
        return np.tile(state, (3, 1)), fit

    patch.setattr(_March, "_step", step)
    return _March(*next(iter(resolved_march.controls()))[1], "FLUID", "x"), taken


def test_a_step_that_was_shortened_often_does_not_shorten_the_next_ones(monkeypatch: Any) -> None:
    """Ten refusals leave a step 1e-10 as long. The march goes on in steps that grow again."""
    fits = itertools.chain([math.inf] * 10, itertools.repeat(0.0))
    march, taken = planted(fits, monkeypatch)
    assert march.divided(np.array([0.0, 500.0]), 0, 4) is not None
    lengths = [h for _, h in taken[:-2]]
    assert lengths[0] == pytest.approx(0.25e-10)
    assert min(b / a for a, b in itertools.pairwise(lengths)) >= 0.4 * (1.0 - 1e-12)
    assert max(lengths) == 0.25


def test_steps_that_only_shrink_end_the_march(monkeypatch: Any) -> None:
    """Each step is accepted and the next one is shorter: the march stops, and says where."""
    march, _ = planted(itertools.repeat(0.009), monkeypatch)
    told = "found no solution from element 36 of the 64 of the finest grid on"
    with pytest.raises(plug_flow_check.MarchError, match=told):
        march.divided(np.array([0.0, 500.0]), 32, 64)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="FINDING X13-V7-BALANCE: open, a design question",
)
def test_a_reactor_on_the_unstable_balance_of_its_heat_does_not_pass(monkeypatch: Any) -> None:
    """The duty takes away the heat of methanation (docs/reviews/LINE08-X13-check3.md, claim 5). The
    reactor ignites at 0.146 of its length (LSODA); every grid stays on the balance, and no element
    jumps. The outlet passes with ε 0.60 of its limit and order 1.70."""
    elements, k_ref, duty = jump_rule_check.CASES[0]
    given = jump_rule_check.cooled(k_ref, duty)
    (own,) = plug_flow_check.outlets(*given, "FLUID", "x", (elements,))
    if abs(own[0] - 0.300127) > 1e-6:
        pytest.fail("the grid of one element is not on the balance", pytrace=False)
    assert Seen(given, elements, own, monkeypatch).row.result == "fail"
