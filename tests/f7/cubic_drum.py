"""The documents' drum on `cubic.pr-v1` with the five components of W3.1b, in the step loop. Not
collected.

`prototype` is the vessel of design note F7-refresh 3.2 (`proto.py`, own code):
100 mol at 450 K and 26 bar, 2 mol/s of feed in the same state, the vapour through a linear valve to
10 bar that passes 2 mol/s at 26 bar, no liquid outlet, -14 kW to 40 s and then +10 kW."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "f5")]

import numpy as np  # noqa: E402
from document_support import (  # type: ignore[import-not-found]  # noqa: E402
    REVISION,
    ROOT,
    SCENARIO,
    bound,
    changed,
)
from drum_problem import separated  # type: ignore[import-not-found]  # noqa: E402
from edge_states import POINT, model, w3  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_dynamic import DynamicBinding  # noqa: E402
from openflowsheet.application.v2_dynamic_run import run_problem  # noqa: E402
from openflowsheet.dynamic.opening import Opening, open_run  # noqa: E402
from openflowsheet.dynamic.stepper import RunProblem, RunResult, StepSettings, run  # noqa: E402

PANEL: Final = json.loads((ROOT / "benchmarks/w3/panel/hr/revision.json").read_text("utf-8"))
COMPONENTS: Final = tuple(c["id"] for c in PANEL["component_set"]["components"])
T0, P0, P_OUT, RATE = 450.0, 2.6e6, 1.0e6, 2.0
_FEED: Final = np.array(w3.feed(7))
#: The prototype's mole fractions.
SHARES: Final = tuple(float(v) for v in _FEED / _FEED.sum())
DRUM: Final = "/instances/1/parameters"


def molar_volume() -> float:
    """m3/mol of the start's vapour, from the method."""
    contents, n = model(), SHARES
    h = w3.bulk_h(T0, P0, n, 2) / float(np.dot(w3.cubic().face.molar_masses, n))
    contents.open(POINT, (*n, h, P0))
    (v,) = contents.evaluate(POINT, (*n, h, P0)).phase_volumes
    return float(v)


def documents(changes: Sequence[tuple[str, Any]] = (), loop: bool = False) -> dict[str, Any]:
    """The example's revision on the cubic method; without `loop` the controller is taken out and
    the liquid valve closed."""
    found: dict[str, Any] = changed(REVISION, ())
    for member in ("component_set", "materials", "property_methods"):
        found[member] = PANEL[member]
    for connection in found["connections"]:
        if connection["kind"] == "material":
            connection["definition"] = PANEL["materials"]["definitions"][0]["id"]
    (amount,) = [s for s in found["specifications"] if s["id"] == "n_feed"]
    feeds = [
        {
            **amount,
            "id": f"n_{c}",
            "target": {"variable": f"I@mixed~n[{c}]"},
            "value": RATE * share,
        }
        for c, share in zip(COMPONENTS, SHARES, strict=True)
    ]
    found["specifications"] = [s for s in found["specifications"] if s["id"] != "n_feed"] + feeds
    if not loop:
        found["instances"] = [i for i in found["instances"] if i["id"] != "lic"]
        found["connections"] = [c for c in found["connections"] if c["kind"] == "material"]
        found = changed(found, [(f"{DRUM}/liquid_opening/value", 0.0)])
    return changed(  # type: ignore[no-any-return]
        found,
        [
            ("/instances/0/parameters/t_spec/value", T0),
            ("/instances/0/parameters/p_spec/value", P0),
            (f"{DRUM}/vapor_opening/value", 1.0),
            (f"{DRUM}/vapor_capacity/value", RATE),
            (f"{DRUM}/dp_nominal/value", P0 - P_OUT),
            *changes,
        ],
    )


def duty(times: Sequence[float], values: Sequence[float]) -> dict[str, Any]:
    trajectory = {"kind": "piecewise_constant", "times": list(times), "values": list(values)}
    return {"target": {"specification": "q_drum"}, "trajectory": trajectory}


def outlet_pressures(found: dict[str, Any], value: float) -> dict[str, Any]:
    for specification in found["specifications"]:
        if specification["id"] in ("p_vap", "p_liq"):
            specification["value"] = value
    return found


def filled(
    revision: Mapping[str, Any],
    inputs: Sequence[Any],
    t_end: float,
    state: tuple[float, float] = (T0, P0),
    shares: Sequence[float] = SHARES,
) -> DynamicBinding:
    """Bound from a fill of the volume at `state`, with the outlets' rows of `DrumProblem`."""
    fill = {
        "instance": "drum", "cv": "cv", "T": state[0], "P": state[1],
        "composition": dict(zip(COMPONENTS, shares, strict=True)),
    }  # fmt: skip
    scenario = changed(
        SCENARIO,
        [
            ("/t_end", t_end),
            ("/inputs", list(inputs)),
            ("/initial_condition", {"kind": "specified", "fills": [fill]}),
        ],
    )
    return separated(bound(revision, scenario))  # type: ignore[no-any-return]


def opened(found: DynamicBinding) -> tuple[RunProblem, Opening]:
    """The opening at the held values, from a start that knows the fill's state only."""
    given = run_problem(found)
    problem: Any = given.problem
    held = dict(found.spec.initial_condition.values)
    start = {v: 0.0 for v in problem.variable_ids} | held | dict(found.guess)
    h = start["drum~x[h]"]
    pins = {s.target: s.value for s in problem.topology.specifications}
    start |= {v: float(value) for v, value in pins.items() if v in start}
    start |= {"I~h": h, "V~h": h, "L~h": h, "I~P": P0, "feed~x[feed_t]": T0}
    x = np.array([start[v] for v in problem.variable_ids])
    return given, open_run(problem, found.spec.differential_map, found.policy.solve, x, held)


def prototype(settings: StepSettings) -> tuple[Any, RunResult]:
    revision = outlet_pressures(
        documents([(f"{DRUM}/volume/value", 100.0 * molar_volume())]), P_OUT
    )
    found = filled(revision, [duty([40.0], [-1.4e4, 1.0e4])], 80.0)
    given, opening = opened(found)
    return given.problem, run(given, opening, settings)


def resting(shares: Sequence[float], q: float = -4.0e4, p: float = 1.8e6) -> Any:
    """The drum with the level loop, half full at `p`, and its steady state: the feed of `shares`
    with the duty `q` splits at `p` into the two outlets' flows, and the valves' capacities pass
    them half open. Gives the binding (`steady_at_t0`) and the state."""
    masses = np.array(w3.cubic().face.molar_masses)
    n = RATE * np.array(shares)
    feed_mass = float(masses @ n)
    into = w3.bulk_h(T0, P0, tuple(shares), 2) * RATE / feed_mass
    contents, h = model(), into + q / feed_mass
    contents.open(POINT, (*n, h, p))
    at = contents.evaluate(POINT, (*n, h, p))
    heavy, light = sorted(range(2), key=lambda k: at.phase_volumes[k])
    volume = 1.0
    out = {"V": np.array(at.phase_amounts[light]), "L": np.array(at.phase_amounts[heavy])}
    molar = {"V": light, "L": heavy}
    held = {k: a * 0.5 * volume / (a.sum() * at.phase_volumes[molar[k]]) for k, a in out.items()}
    enthalpy = {k: at.phase_enthalpies[molar[k]] for k in out}
    changes = [
        (f"{DRUM}/volume/value", volume),
        (f"{DRUM}/dp_nominal/value", p - P_OUT),
        (f"{DRUM}/vapor_opening/value", 0.5),
        (f"{DRUM}/vapor_capacity/value", 2.0 * float(out["V"].sum())),
        (f"{DRUM}/liquid_capacity/value", 2.0 * float(out["L"].sum())),
    ]
    revision = outlet_pressures(documents(changes, loop=True), P_OUT)
    for specification in revision["specifications"]:
        if specification["id"] == "q_drum":
            specification["value"] = q
        for c, amount in zip(COMPONENTS, n, strict=True):
            if specification["id"] == f"n_{c}":
                specification["value"] = float(amount)
    found = separated(bound(revision, changed(SCENARIO, [("/inputs", [])])))
    total = sum(held.values())
    energy = sum(float(held[k].sum()) * enthalpy[k] for k in out)
    state = {
        "I~h": into, "I~P": P0, "feed~x[feed_t]": T0, "drum~Q[duty]": q, "drum#cv~U": energy - p,
        "drum~x[h]": energy / float(masses @ total), "drum~x[p]": p, "drum~x[level]": 0.5,
        "drum~x[flow_vapor]": out["V"].sum(), "drum~x[flow_liquid]": out["L"].sum(),
        "lic~r[i]": 0.0, "LV~s": 0.5, "LT~s": 0.5,
    }  # fmt: skip
    for name, a in (("I", n), ("V", out["V"]), ("L", out["L"])):
        state |= {f"{name}@mixed~n[{c}]": v for c, v in zip(COMPONENTS, a, strict=True)}
    for name, a in out.items():
        state |= {f"{name}~h": a.sum() * enthalpy[name] / float(masses @ a), f"{name}~P": P_OUT}
    state |= {f"drum@mixed#cv~N[{c}]": v for c, v in zip(COMPONENTS, total, strict=True)}
    return found, {name: float(value) for name, value in state.items()}
