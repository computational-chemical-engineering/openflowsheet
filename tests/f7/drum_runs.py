"""The level loop of design note F7-refresh 3.7, compiled from its documents, in the step loop.

The drum starts half full at 10 bar with both valves half open and the duty that holds it: every row
is 0 there. `scenario` changes its inputs. FINDING F7-WO5-B: the route's `Loops` know only the
steady `std.pid`, so `_Regimes` gives the dynamic controller's reading here (F7-WO6b will)."""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

sys.path[:0] = [str(Path(__file__).parent)]

import numpy as np  # noqa: E402
from document_support import (  # type: ignore[import-not-found]  # noqa: E402,E501
    REVISION,
    SCENARIO,
    bound,
    changed,
)

from openflowsheet.application.v2_controllers import Loops, _Loop  # noqa: E402
from openflowsheet.application.v2_dynamic import DynamicBinding  # noqa: E402
from openflowsheet.application.v2_dynamic_run import run_problem  # noqa: E402
from openflowsheet.dynamic.opening import open_run  # noqa: E402
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run  # noqa: E402
from openflowsheet.units_v2.controller import COORDINATE, Reading  # noqa: E402

AMOUNT, ENERGY, INTEGRAL = "drum@mixed#cv~N[H2O]", "drum#cv~U", "lic~r[i]"
PRESSURE: Final = 1.0e6
#: What holds the state `at_rest`, W.
DUTY: Final = 1709235.6579419232
#: The documents' feed: T, K, and P, Pa.
FEED: Final = (420.0, 2.0e6)


class _Regimes(Loops):
    """`Loops` with the controller `lic`: its row is `out - u`, so u is `out` less the row."""

    def add(self, unit: Any) -> None:
        (pv,), (out,) = unit.wiring.variables["pv"], unit.wiring.variables["out"]
        kinds, name = unit.wiring.kinds, unit.binding.instance
        self._loops[name] = _Loop(f"{name}.pid", out, kinds[pv][0], kinds[out][0], -1, 0.0, 1.0)

    def reading(self, instance: str, x: Any, position: Any, declared: Any) -> Reading:
        found = super().reading(instance, x, position, declared)
        return dataclasses.replace(found, unclamped=found.out - found.error)


def drum(
    volume: float,
    inputs: Sequence[Mapping[str, Any]],
    t_end: float,
    state: tuple[float, float] = FEED,
) -> DynamicBinding:
    """The documents bound with the drum's `volume`, the scenario's `inputs` and the feed's `state`
    (T, P)."""
    parameters = "/instances/0/parameters"
    changes = [("/instances/1/parameters/volume/value", volume), ("/specifications/1/value", DUTY)]
    changes += [
        (f"{parameters}/{k}/value", v) for k, v in zip(("t_spec", "p_spec"), state, strict=True)
    ]
    revision = changed(REVISION, changes)
    found = bound(revision, changed(SCENARIO, [("/t_end", t_end), ("/inputs", list(inputs))]))
    problem: Any = found.problem
    (unit,) = [u for u in problem.topology.units if u.binding.instance == "lic"]
    loops = _Regimes((), (), problem._loops._index, problem._loops._tolerance)
    loops.add(unit)
    problem._loops = loops
    problem.coordinates = (*problem.coordinates, (COORDINATE, "lic"))
    return found


def feed(times: Sequence[float], values: Sequence[float], kind: str = "piecewise_constant") -> Any:
    trajectory = {"kind": kind, "times": list(times), "values": list(values)}
    return {"target": {"specification": "n_feed"}, "trajectory": trajectory}


def at_rest(found: DynamicBinding) -> dict[str, float]:
    """The state by variable, with the duty that holds it."""
    problem: Any = found.problem
    (mass,) = problem.layouts["I"].substreams[0].molar_masses
    volume = problem.parameters["drum~p[volume]"]
    model = problem.model
    t_feed, p_feed = (problem.parameters[f"feed~p[{name}]"] for name in ("t_spec", "p_spec"))
    probe = "drum#contents"
    # a two-phase state at 10 bar: h between the phases', which the kernel gives
    model.open(probe, (1.0, -8.5e5, PRESSURE))
    at = model.evaluate(probe, (1.0, -8.5e5, PRESSURE))
    order = {name: k for k, name in enumerate(model.signature(probe) or ())}
    h = {name: at.phase_enthalpies[k] for name, k in order.items()}
    v = {name: at.phase_volumes[k] for name, k in order.items()}
    n = {name: 0.5 * volume / v[name] for name in order}
    held = sum(n.values())
    enthalpy = sum(n[name] * h[name] for name in order)
    model.open("feed#feed", (100.0, t_feed, p_feed))
    into = model.evaluate("feed#feed", (100.0, t_feed, p_feed)).phase_enthalpies[0]
    duty = 40.0 * h["VAPOR"] + 60.0 * h["LIQUID"] - 100.0 * into
    if (t_feed, p_feed) == FEED:
        assert abs(duty - DUTY) <= 1e-3
    return {
        **{"I@mixed~n[H2O]": 100.0, "I~h": into / mass, "I~P": p_feed, "feed~x[feed_t]": t_feed},
        **{"V@mixed~n[H2O]": 40.0, "V~h": h["VAPOR"] / mass, "V~P": 5.0e5},
        **{"L@mixed~n[H2O]": 60.0, "L~h": h["LIQUID"] / mass, "L~P": 5.0e5},
        **{"drum~x[h]": enthalpy / (mass * held), "drum~x[p]": PRESSURE, "drum~x[level]": 0.5},
        **{"drum~x[flow_vapor]": 40.0, "drum~x[flow_liquid]": 60.0, "drum~Q[duty]": DUTY},
        **{AMOUNT: held, ENERGY: enthalpy - PRESSURE * volume, INTEGRAL: 0.0},
        **{"LV~s": 0.5, "LT~s": 0.5},
    }


def drum_run(found: DynamicBinding, settings: StepSettings) -> tuple[Any, RunResult]:
    """The run from `at_rest`; the problem beside it."""
    given = run_problem(found)
    problem, state = given.problem, at_rest(found)
    pairs = found.spec.differential_map
    held = {name: state[name] for name in (AMOUNT, ENERGY, INTEGRAL)}
    x = np.array([state[v] for v in problem.variable_ids])
    opening = open_run(problem, pairs, found.policy.solve, x, held)
    return problem, run(given, opening, settings)
