"""E-F7-1 on the group basis (Q1.A10, Q1.R7; F7-WO10): the probe tank of `group_tank` compiled, and
solved with `bdf.fixed1` at three step lengths against `group_reference`, which has nothing of the
library. With error control and with a certificate: `tests/tx/test_group_control.py`. Run with `-s`
for the numbers."""

from __future__ import annotations

import dataclasses
import functools
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from group_method import GROUPS, GroupGas, medium_of  # type: ignore[import-not-found]  # noqa: E402
from group_tank import (  # type: ignore[import-not-found]  # noqa: E402
    CONTENTS,
    START,
    T_END,
    TIMES,
    Errors,
    Posed,
    posed,
)
from method_runs import MethodRun  # type: ignore[import-not-found]  # noqa: E402
from probes import ProbeSteadyTank  # type: ignore[import-not-found]  # noqa: E402
from tank_support import (  # type: ignore[import-not-found]  # noqa: E402
    POINT,
    UNIT,
    TankCase,
    probe_units,
)
from test_probe_tank import _worst as worst_entry  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.validation import rendered_coded  # noqa: E402
from openflowsheet.dynamic.stepper import StepSettings, run  # noqa: E402
from openflowsheet.messages.legacy import parse_chain  # noqa: E402
from openflowsheet.methods.phase_model import Field  # noqa: E402
from openflowsheet.units_v2.compile import (  # noqa: E402
    CompiledUnitsV2,
    CompileRefusedError,
    PointOpening,
    UnitToCompile,
    compile_units,
)

STEPS: Final = (4.0, 2.0, 1.0)


class Run:
    def __init__(self, given: Posed, h: float) -> None:
        self.posed = given
        self.result = run(given.given, given.opening, StepSettings(h))
        self.rows = {round(row.t, 9): row.x for row in self.result.rows}

    @functools.cached_property
    def errors(self) -> Errors:
        return self.posed.errors(self.rows.__getitem__)


@functools.cache
def made(closed: bool, h: float, reacts: bool = True) -> Run:
    found = Run(posed(closed=closed, reacts=reacts), h)
    assert found.result.end is None
    assert found.result.steps == T_END / h
    return found


# -- the compiled problem --------------------------------------------------------------------------


def test_the_differential_states_are_three_groups_and_an_energy() -> None:
    case = posed(closed=False).case
    spec = case.compiled.spec
    pairs = {pair.row: pair.column for pair in spec.differential_map}
    held = {f"{UNIT}.n_hold[{g}]": f"{UNIT}@mixed#cv~N[{g}]" for g in GROUPS}
    assert pairs == held | {f"{UNIT}.u_hold": f"{UNIT}#cv~U"}
    # no species and no extent anywhere: 5 columns of each connection, 4 of the unit, 4 held
    assert len(spec.variable_ids) == 2 * (len(GROUPS) + 2) + 4 + len(pairs)
    assert not [v for v in (*spec.variable_ids, *spec.equation_ids) if "MEACOOH" in v]
    expected = np.zeros((len(spec.equation_ids), len(spec.variable_ids)))
    for row, column in pairs.items():
        expected[spec.equation_ids.index(row), spec.variable_ids.index(column)] = 1.0
    assert np.array_equal(case.mass_matrix(), expected)


@pytest.mark.parametrize("closed", [True, False])
def test_the_jacobian_against_differences(closed: bool) -> None:
    """At the start and at the end of the run."""
    found = made(closed, 4.0)
    case = found.posed.case
    worst = [worst_entry(case, case.state(found.rows[t])) for t in (0.0, T_END)]
    print(f"\nclosed {closed}: " + ", ".join(f"{w:.1e}" for w in worst))
    assert max(worst) < 1e-6


# -- in time ---------------------------------------------------------------------------------------


def _orders(found: list[Errors], name: str) -> list[float]:
    sizes = [getattr(errors, name) for errors in found]
    return [float(np.log2(a / b)) for a, b in zip(sizes, sizes[1:], strict=False)]


def _show(title: str, found: list[Errors]) -> None:
    print(f"\n{title}")
    for h, errors in zip(STEPS, found, strict=True):
        print(f"  h {h}: " + ", ".join(f"{k} {v:.2e}" for k, v in errors._asdict().items()))


@pytest.mark.parametrize("reacts", [True, False])
def test_with_the_outlet_closed(reacts: bool) -> None:
    """N is linear in t, which one step gives exactly; U is quadratic, and T, P and the extent
    follow it at its order."""
    found = [made(True, h, reacts).errors for h in STEPS]
    _show(f"closed, reacts {reacts}", found)
    assert max(errors.held for errors in found) < 1e-12
    for name in ("energy", "t", "p"):
        assert _orders(found, name) == pytest.approx([1.0, 1.0], abs=0.05)


def test_with_an_outlet_flow() -> None:
    """N goes to the feed's proportions exponentially."""
    found = [made(False, h).errors for h in STEPS]
    _show("with an outlet flow", found)
    for name in Errors._fields:
        assert _orders(found, name) == pytest.approx([1.0, 1.0], abs=0.1)


@pytest.mark.parametrize("closed", [True, False])
def test_the_reaction_is_felt_and_is_no_balance_term(closed: bool) -> None:
    """The same V, N, U, feed and duty without the reaction: N(t) is the same, and with the outlet
    closed U(t) too, since the heat of reaction is in no balance."""
    on, off = made(closed, 1.0), made(closed, 1.0, reacts=False)
    seen = [[r.posed.seen(r.rows[t]) for t in (0.0, *TIMES)] for r in (on, off)]
    for a, b in zip(*seen, strict=True):
        assert a.held == pytest.approx(b.held, rel=1e-12)
        if closed:
            assert a.energy == pytest.approx(b.energy, rel=1e-12)
        print(f"T {a.t:.2f} {b.t:.2f} K, P {a.p:.4e} {b.p:.4e} Pa, extent {a.xi:.3f} {b.xi:.1e}")
        assert abs(a.t - b.t) / a.t > 20.0 * on.errors.t
        assert abs(a.p - b.p) / a.p > 20.0 * on.errors.p


# -- the order of the names ------------------------------------------------------------------------


ORDER: Final = ("MEA", "CO2", "H2O")


class Reordered(GroupGas):  # type: ignore[misc]
    """The same gas with its groups in another order than a connection's, which is by id."""

    components = ORDER

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> Any:
        there, back = ([a.index(g) for g in b] for a, b in ((ORDER, GROUPS), (GROUPS, ORDER)))
        values = super().evaluate(phase, temperature, pressure, np.asarray(n)[:, there])
        found = {}
        for name in ("ln_phi", "h", "s", "v", "rho"):
            field = getattr(values, name)
            parts = [field.value, field.d_t, field.d_p]
            if name == "ln_phi":
                parts = [part[..., back] for part in parts]
            by_n = field.d_n[..., back, :] if name == "ln_phi" else field.d_n
            found[name] = Field(*parts, by_n[..., back])
        return dataclasses.replace(values, **found)


MISMATCH: Final = {
    "carried": "CO2 + H2O + MEA",
    "method": "f7.mea-groups",
    "components": "MEA + CO2 + H2O",
}
HEATED: Final = "U1#inlet"


def _refused(compiled: Callable[[], Any]) -> dict[str, str]:
    with pytest.raises(CompileRefusedError) as raised:
        compiled()
    (coded,) = raised.value.refusals
    assert coded.code == "carried_components_mismatch"
    # A result carries the refusal as text, which is split at its commas before it is explained.
    (segment,) = parse_chain(rendered_coded(coded)).segments
    assert segment.args == tuple(coded.params.values())
    return dict(coded.params)


def _heater(face: Callable[[], Any]) -> CompiledUnitsV2:
    """A unit with a point on each of its two ports, on the group basis."""
    medium = medium_of(face)
    layouts = [medium.layout(name) for name in ("S1", "S2")]
    opening = PointOpening(medium.slots, frozenset(medium.slots))
    unit = probe_units.ProbeHeater(medium.slots)
    return compile_units(
        [UnitToCompile(unit, probe_units.binding("U1", *layouts), probe_units.wiring(*layouts))],
        layouts,
        medium.model(),
        {HEATED: opening, "U1#outlet": opening},
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
    )


def test_a_method_in_another_order_is_refused() -> None:
    """FINDING F7-WO10-1: a point gets the amounts by position, so that the MEA of this method would
    be the CO2 of the contents (431.83 K for 400.00 K, before the check)."""
    vessel = MethodRun(medium_of(Reordered), CONTENTS, *START, flow=1.0)
    assert _refused(lambda: vessel.given(((), (0.0,)), 1.0)) == {"place": POINT, **MISMATCH}


def test_the_point_of_a_port_is_refused_too() -> None:
    assert _refused(lambda: _heater(Reordered)) == {"place": HEATED, **MISMATCH}


def test_a_connection_without_a_point_is_refused_too() -> None:
    """The steady tank asks for no point; the verifier would, on its outlet."""
    feed = ((0.8, 0.4, 0.4), 0.0, 3e5)
    pins = {"duty": 0.0, "pressure": 3e5}
    unit = ProbeSteadyTank()
    assert _refused(lambda: TankCase(unit, feed, pins, medium_of(Reordered))) == {
        "place": "S2",
        **MISMATCH,
    }
    assert TankCase(unit, feed, pins, medium_of(GroupGas)).compiled.points == {}


def test_the_same_names_in_the_same_order_compile() -> None:
    assert set(_heater(GroupGas).points) == {HEATED, "U1#outlet"}
    assert posed(closed=False).case.compiled.points.keys() == {POINT}
