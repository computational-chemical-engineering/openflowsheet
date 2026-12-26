"""F7-WO4, acceptance 6: each watch function of `dynamic.watch` against its value from an
independent calculation, at one state on each side of its zero; its band and R2's three states
(`docs/derivations/F7-rulings.md` section 2); and `std.pid`'s closure on the unclamped output
against R1's registered states (section 1.6)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / d) for d in ("f4", "f6")]

from edge_states import POINT, edge, model, w3  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.dynamic.watch import (  # noqa: E402
    Watch,
    band,
    empty_watch,
    event_watches,
    phase_watches,
    regime_watches,
    routing_watch,
)
from openflowsheet.phase.labels import label  # noqa: E402
from openflowsheet.units_v2 import controller  # noqa: E402
from openflowsheet.units_v2.controller import (  # noqa: E402
    SATURATED_HIGH,
    SATURATED_LOW,
    TRACKING,
    Reading,
)
from openflowsheet.units_v2.routing import Phase, Routing, route  # noqa: E402

DELTA: Final = 1e-9


def _tpd(at: Any, found: Any, w: Any, root: int) -> float:
    """The least tangent-plane function 1 + sum W (ln W + ln phi(W) - d) by successive
    substitution from `w`, on the face's fugacity coefficients alone."""
    face, t, p = w3.cubic().face, found.temperature, at[-1]

    def ln_phi(n: Any, r: int) -> Any:
        values = face.evaluate("FLUID", np.array([t]), np.array([p]), np.array([n]))
        present = np.flatnonzero(np.ravel(values.present))
        k = r if r in present else int(present[-1] if r else present[0])
        return np.asarray(values.ln_phi.value)[k, 0]

    n = np.array(found.phase_amounts[0])
    on = n > 0.0
    z = n / n.sum()
    d = np.where(on, np.log(np.where(on, z, 1.0)) + ln_phi(z, found.roots[0]), 0.0)
    trial = np.array(w)
    for _ in range(4000):
        new = np.where(on, np.exp(d - np.where(on, ln_phi(trial / trial.sum(), root), 0.0)), 0.0)
        done = float(np.max(np.abs(new - trial))) < 1e-15
        trial = new
        if done:
            break
    return 1.0 - float(trial.sum())  # at the stationary point


@pytest.mark.parametrize("name", ["C3", "C5"])
def test_a_slot_that_may_appear(name: str) -> None:
    at = edge(name)
    opened = model()
    opened.open(POINT, at.at(-1e-3))
    for relative, state in ((-1e-3, "armed"), (1e-3, "below")):
        inputs = at.at(relative)
        (watch,) = phase_watches(opened, POINT, inputs, DELTA)
        assert (watch.coordinate, watch.name) == ("phase_set", "+FLUID.2")
        assert watch.location == "two_sided" and watch.state == state and not watch.crossing
        expected = _tpd(inputs, opened.evaluate(POINT, inputs), at.w, at.born)
        print(f"\n{name} {relative:g}: iota {watch.value!r}, by substitution {expected!r}")
        assert watch.value == pytest.approx(expected, rel=1e-7)


@pytest.mark.parametrize("name", ["C3", "C1"])
def test_a_slot_without_an_iota(name: str) -> None:
    """One component on a face, and any point opened by a bare claim: the test's yes or no."""
    at = edge(name)
    opened = model()
    opened.open_claimed(POINT, at.at(0.0), at.claim(None))
    for relative, holds in ((-1e-3, True), (1e-3, False)):
        (watch,) = phase_watches(opened, POINT, at.at(relative), DELTA)
        assert (watch.location, watch.value, watch.holds) == ("bisection", None, holds)
        kernel = model()
        kernel.open(POINT, at.at(relative))
        assert (len(kernel.signature(POINT) or ()) == 1) is holds
        assert watch.state == ("armed" if holds else "below")


def test_an_untracked_slot_with_a_witness() -> None:
    """Opened too far from the edge for a trial phase to exist, the point has an entry without an
    iota: the watch is the stability test's answer, `below` where the test has a witness."""
    at = edge("C3")
    opened = model()
    opened.open(POINT, at.at(-0.3))
    for relative, holds in ((-1e-3, True), (1e-3, False)):
        inputs = at.at(relative)
        found = opened.indicators(POINT, inputs)
        assert [slot.phase.render() for slot in found.untracked] == ["FLUID.2"]
        (watch,) = phase_watches(opened, POINT, inputs, DELTA)
        assert (watch.name, watch.location, watch.value) == ("+FLUID.2", "bisection", None)
        assert (opened.stability(POINT, inputs).witness is None) is holds
        assert watch.holds is holds and watch.state == ("armed" if holds else "below")


def test_one_component_past_its_boundary() -> None:
    """The same for one component, opened by the kernel, which keeps no trial phase of it."""
    at = edge("C1")
    opened = model()
    opened.open(POINT, at.at(-1e-3))
    for relative, holds in ((-1e-3, True), (1e-3, False)):
        inputs = at.at(relative)
        (watch,) = phase_watches(opened, POINT, inputs, DELTA)
        assert (watch.name, watch.location, watch.value) == ("+", "bisection", None)
        assert (opened.stability(POINT, inputs).witness is None) is holds
        assert watch.holds is holds and watch.state == ("armed" if holds else "below")


@pytest.mark.parametrize("name", ["C3", "C1", "C5"])
def test_a_slot_that_may_leave(name: str) -> None:
    """Its amount against the lever rule on the enthalpy balance at the flash's own two phases; it
    has no value past its zero, where the point refuses."""
    at = edge(name)
    opened = model()
    opened.open(POINT, at.at(1e-3))
    inputs = at.at(1e-2)
    watches = [w for w in phase_watches(opened, POINT, inputs, DELTA) if w.location == "one_sided"]
    assert [w.name for w in watches] == ["-FLUID", "-FLUID.2"]
    found = opened.evaluate(POINT, inputs)
    h0, h1 = found.phase_enthalpies
    total = sum(at.n)
    enthalpy = inputs[-2] * float(np.dot(w3.cubic().face.molar_masses, at.n))
    first = (enthalpy - total * h1) / (h0 - h1)
    assert [w.value for w in watches] == pytest.approx([first, total - first], rel=1e-8)
    assert all(w.total == total and w.state == "armed" and w.band is None for w in watches)
    others = [w for w in phase_watches(opened, POINT, inputs, DELTA) if w.location != "one_sided"]
    if name == "C1":  # two phases of one component: no third
        assert others == []
    else:
        assert [(w.name, w.location, w.holds) for w in others] == [("+FLUID.3", "bisection", True)]


def test_a_point_without_amounts_has_none() -> None:
    at = edge("C3")
    opened = model()
    empty = (*(0.0 for _ in at.n), at.h, at.p)
    opened.open(POINT, empty)
    assert phase_watches(opened, POINT, empty, DELTA) == ()


def test_routing() -> None:
    """Two liquids that exchange their densities: held `L1` light, the route by hand."""
    ports = Routing("cv", None, ("light", "heavy"))

    def phases(first: float, second: float) -> tuple[Phase, ...]:
        return (
            Phase("LIQUID", "LIQUID", None, None, first),
            Phase("LIQUID.2", "LIQUID", None, None, second),
        )

    held = route(ports, phases(700.0, 900.0)).assignment
    assert dict(held.ports)["light"] == ("LIQUID",)
    same = routing_watch("v", route(ports, phases(790.0, 810.0)).assignment, held)
    other = routing_watch("v", route(ports, phases(810.0, 790.0)).assignment, held)
    assert (same.location, same.holds, same.state) == ("bisection", True, "armed")
    assert (other.holds, other.state) == (False, "below")


#: R1's registered states: sigma, sp, pv, tau_t -> u, regime, out, dr/dt (limits 0.1 and 0.9,
#: |K| = 0.6, out_bias 0.4, tau_i 40 s, r 4 pv s).
STATES: Final = {
    "S1": (1, 1.0, 0.8, 10.0, 0.58, TRACKING, 0.58),
    "S2": (1, 1.0, 0.2, 10.0, 0.94, SATURATED_HIGH, 0.9),
    "S4": (1, 1.0, 2.0, 10.0, -0.14, SATURATED_LOW, 0.1),
    "S5": (-1, 1.0, 0.2, 10.0, -0.14, SATURATED_LOW, 0.1),
    "S7": (1, 0.0, 0.2, 10.0, 0.34, TRACKING, 0.34),
    "S8": (1, -0.6, 0.2, 10.0, -0.02, SATURATED_LOW, 0.1),
}


def _reading(sigma: int, sp: float, pv: float, out: float) -> Reading:
    gain = sigma * 1.5 * (0.9 - 0.1) / 2.0
    u = controller.unclamped_output(gain, 0.4, sp - pv, 4.0, 40.0)
    return Reading(sigma, sp - pv, out, 0.1, 0.9, 1e-9, 1e-9, u)


@pytest.mark.parametrize("name", sorted(STATES))
def test_the_regime_of_the_registered_states(name: str) -> None:
    sigma, sp, pv, _, u, regime, out = STATES[name]
    reading = _reading(sigma, sp, pv, out)
    assert reading.unclamped == pytest.approx(u, abs=1e-15)
    assert [r for r in controller.REGIMES if controller.closes(r, reading)] == [regime]
    visited: set[str] = set()
    found = controller.REGIMES[0]
    while (following := controller.transition(found, reading, visited)) is not None:
        visited.add(found)
        found = following
    assert found == regime
    assert not controller.near_threshold(regime, reading)
    # the watch functions of the regime that holds are admissible, of any other one not all are
    for held in controller.REGIMES:
        holds = all(w.holds for w in regime_watches("c", held, reading, DELTA))
        assert holds is (held == regime)


def test_a_state_at_the_limit_closes_both_regimes() -> None:
    """S3: u is one rounding below out_min."""
    reading = _reading(1, 1.0, 1.6, 0.1)
    closing = [r for r in controller.REGIMES if controller.closes(r, reading)]
    assert closing == [TRACKING, SATURATED_LOW]
    assert all(controller.near_threshold(r, reading) for r in closing)
    ((low, high), (own,)) = (regime_watches("c", r, reading, DELTA) for r in closing)
    assert low.state == own.state == "in_band" and high.state == "armed"


def test_the_regime_functions() -> None:
    def values(regime: str, pv: float) -> list[tuple[str, float | None]]:
        reading = _reading(1, 1.0, pv, 0.9)
        return [(w.name, w.value) for w in regime_watches("c", regime, reading, DELTA)]

    approx = pytest.approx
    # u = 0.4 + 0.6 (1 - pv + 0.1): 0.94 at pv 0.2 and 0.88 at pv 0.3
    assert values(TRACKING, 0.2) == [("out_min", approx(0.84)), ("out_max", approx(-0.04))]
    assert values(TRACKING, 0.3) == [("out_min", approx(0.78)), ("out_max", approx(0.02))]
    assert values(SATURATED_HIGH, 0.2) == [("out_max", approx(0.04))]
    assert values(SATURATED_HIGH, 0.3) == [("out_max", approx(-0.02))]
    assert values(SATURATED_LOW, 2.0) == [("out_min", approx(0.24))]
    assert values(SATURATED_LOW, 0.3) == [("out_min", approx(-0.78))]
    with pytest.raises(ValueError, match="unclamped"):
        regime_watches("c", TRACKING, Reading(1, 0.0, 0.5, 0.1, 0.9, 1e-9, 1e-9), DELTA)
    with pytest.raises(ValueError, match="open"):
        regime_watches("c", "open", _reading(1, 1.0, 0.8, 0.58), DELTA)


def test_a_reading_without_u_is_the_steady_closure() -> None:
    """The steady test reads e, not u: at S2's error a saturated `out` closes high, whatever u."""
    steady = Reading(1, 0.8, 0.9, 0.1, 0.9, 1e-9, 1e-9)
    assert controller.closes(SATURATED_HIGH, steady)
    assert not controller.closes(SATURATED_HIGH, Reading(1, -0.8, 0.9, 0.1, 0.9, 1e-9, 1e-9))
    assert controller.closes(SATURATED_HIGH, Reading(1, -0.8, 0.9, 0.1, 0.9, 1e-9, 1e-9, 1.2))


def test_held_mass() -> None:
    held = empty_watch("cv", (2.0, 0.0, 1.0), (0.018, 0.044, 0.1))
    assert held.value == pytest.approx(0.136, rel=1e-15) and held.location == "one_sided"
    assert held.state == "armed" and empty_watch("cv", (0.0, 0.0), (0.018, 0.044)).state == "below"


def test_event_programs() -> None:
    """G is positive before the event: the program's value falls through 0 for `falling`."""
    for direction, before, after in (("rising", -0.3, 0.2), ("falling", 0.3, -0.2)):
        (armed,), (past,) = (event_watches("e", v, direction, 1e-3) for v in (before, after))  # type: ignore[arg-type]
        assert (armed.value, armed.state) == (0.3, "armed")
        assert (past.value, past.state) == (-0.2, "below") and past.crossing
    both = event_watches("e", 0.3, "both", 1e-3)
    assert [(w.name, w.value) for w in both] == [("rising", -0.3), ("falling", 0.3)]


def test_the_band() -> None:
    """R2: ten floors; for a function of algebraic columns at least s_g times the looser of the
    two tolerances. The band's own edges are inside it."""
    assert band(1e-9) == 1e-8
    assert band(1e-9, 2.0, (1e-10, 1e-8)) == pytest.approx(2e-7, rel=1e-15)
    assert band(1e-6, 2.0, (1e-10, 1e-8)) == pytest.approx(1e-5, rel=1e-15)
    states = [
        Watch("event", "e", "rising", "two_sided", g, g >= 0, 0.5).state
        for g in (0.6, 0.5, 0.0, -0.5, -0.6)
    ]
    assert states == ["armed", "in_band", "in_band", "in_band", "below"]


def test_a_new_phase_is_watched_by_the_name_it_takes() -> None:
    at = edge("C5")
    opened = model()
    opened.open(POINT, at.at(1e-3))
    event = at.at(3e-10)
    opened.anchor(POINT, event)
    opened.open_at(POINT, event, (label("FLUID"),))
    (watch,) = phase_watches(opened, POINT, event, band(1e-9))
    assert watch.name == "+FLUID.2" and watch.state == "in_band"
