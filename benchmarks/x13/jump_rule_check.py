"""The two counterexamples of docs/reviews/LINE08-X13-check3.md, against X13-rulings 16.

`balance`: a cooled reactor whose duty takes away the heat that the reaction makes. That state is
unstable: the reactor ignites or is quenched. A long element stays on it, on every grid, and no
element jumps. The rule is the prototype's (`resolved_march.rule`), the reactor is SciPy's LSODA.
`steps`: single steps of du/dt = (1 - u/B) exp(u) that the misfit accepts, with their own scheme and
a quadrature: the reactant runs out in the step of the ignition.

`python -m benchmarks.x13.jump_rule_check` prints both; about a minute on one core."""

from __future__ import annotations

import importlib
from dataclasses import replace
from typing import Any, Final

import numpy as np

from benchmarks.x13 import resolved_march
from benchmarks.x13 import two_outlets as scan
from openflowsheet.verify import plug_flow_check as v7

FEED: Final = {"CO": 1.0, "H2": 4.0, "CH4": 0.0, "H2O": 0.0}
#: N, k_ref at 500 K in mol/(m3 s bar) and the duty in W: ignites, ignites, is quenched.
CASES: Final = ((1, 1.5, -64123.462), (2, 2.5, -106872.44), (2, 2.5, -106904.59))
ROOT: Final = 6.0**0.5
C: Final = np.array([(4 - ROOT) / 10, (4 + ROOT) / 10, 1.0])
A: Final = np.array(
    [
        [(88 - 7 * ROOT) / 360, (296 - 169 * ROOT) / 1800, (-2 + 3 * ROOT) / 225],
        [(296 + 169 * ROOT) / 1800, (88 + 7 * ROOT) / 360, (-2 - 3 * ROOT) / 225],
        [(16 - ROOT) / 36, (16 + ROOT) / 36, 1 / 9],
    ]
)
WEIGHTS: Final = np.array([1.5580782, -0.8914115, 1 / 3])


def cooled(k_ref: float, duty: float) -> tuple[Any, ...]:
    """Methanation, irreversible, first order in CO, 300 kJ/mol, 500 K, 1 bar, 1 m3."""
    one, *rest = scan.reactor([(scan.METHANATION, {"CO": 1.0}, k_ref, 300e3)], FEED)
    rate = replace(one.rates[0], reversible=False, driving="partial_pressure")
    return replace(one, rates=(rate,), duty=duty), *rest


def fate(given: tuple[Any, ...]) -> tuple[str, float]:
    """Which way the reactor leaves the balance, and where it is 100 K hotter or 60 K colder."""
    solve_ivp = importlib.import_module("scipy.integrate").solve_ivp
    one, method, records = given
    march, at = v7._March(one, method, records, "FLUID", "x"), [500.0]

    def temperature(z: float, xi: Any) -> float:
        for _ in range(40):
            h, up = (march.stage(np.array([*xi, t]))[1] for t in (at[0], at[0] + 1e-3))
            move = (one.enthalpy + z * one.duty - h) * 1e-3 / (up - h)
            at[0] += move
            if abs(move) < 1e-9:
                break
        return at[0]

    def slope(z: float, xi: Any) -> Any:
        return one.volume * march.stage(np.array([*xi, temperature(z, xi)]))[0]

    def hot(z: float, xi: Any) -> float:
        return temperature(z, xi) - 600.0

    def cold(z: float, xi: Any) -> float:
        return temperature(z, xi) - 440.0

    hot.terminal = cold.terminal = True  # type: ignore[attr-defined]
    found = solve_ivp(slope, (0, 1), [0.0], "LSODA", rtol=1e-10, atol=1e-13, events=(hot, cold))
    ends = [name for name, t in zip(("ignites", "quenched"), found.t_events, strict=True) if t.size]
    return (ends or ["neither"])[0], round(float(found.t[-1]), 4)


def step(b: float, x: float, w: float) -> str:
    """One step from x with w = h f'(x): its misfit, its stages, and its time against the true."""
    quad = importlib.import_module("scipy.integrate").quad

    def f(u: Any) -> Any:
        return (1 - u / b) * np.exp(u)

    def df(u: Any) -> Any:
        return (1 - (1 + u) / b) * np.exp(u)

    y: Any = np.full(3, x)
    h = w / df(x)
    for _ in range(60):
        move = np.linalg.solve(np.eye(3) - h * A * df(y)[None, :], h * A @ f(y) + x - y)
        part = 1.0
        while (y + part * move).max() >= b:
            part /= 2
        y = y + part * move
    assert np.abs(y - x - h * A @ f(y)).max() < 1e-10, "no solution of the stage equations"
    misfit = abs(WEIGHTS @ y - x) / np.abs(y - x).max()
    true = quad(lambda u: 1 / f(u), x, y[2], limit=500)[0]
    stages = np.round(y / b, 3)
    return f"B {b:g} x {x:g} w {w}: misfit {misfit:.4f} stages/B {stages} true/h {true / h:.4f}"


def main() -> None:
    for elements, k_ref, duty in CASES:
        given = cooled(k_ref, duty)
        found = resolved_march.rule(given, elements)
        told = {k: found[k] for k in ("outlet", "V7_now", "first_jump", "after")}
        print(f"N {elements} duty {duty}: {told}; the reactor {fate(given)}", flush=True)
    print(step(7.0, -0.04, 0.9744))
    print(step(10.0, 2.5, 0.932))


if __name__ == "__main__":
    main()
