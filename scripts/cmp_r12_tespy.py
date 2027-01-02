"""CMP-R12, part C: TESPy 0.12.4 on the registered cycle and turbine, without any expectation.

Authority: `docs/derivations/CMP-R12-registration.md`, sections 3 and 5 to 7. The cycle is open, as
it is registered: source, pump, heater, turbine, heater, sink, and no `CycleCloser`. The fluid is
`water` (CoolProp's IAPWS-95); the control C-IF97 has `IF97::water`. This script solves the probes
first and stops with exit 1 if one is off; then every registered case and its control at the
settings A and B, and writes `evidence/CMP-R12/tool/tespy/<case>.json` and `<control>-<case>.json`.

    .venv-tespy/bin/python scripts/cmp_r12_tespy.py [CASE-FILE] [--probes]
"""

from __future__ import annotations

import os
import sys
from typing import Any

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

from importlib.metadata import version  # noqa: E402

import cmp_r12_tool_common as common  # noqa: E402
from tespy.components import (  # noqa: E402
    Pump,
    SimpleHeatExchanger,
    Sink,
    Source,
    Turbine,
)
from tespy.connections import Connection  # noqa: E402
from tespy.networks import Network  # noqa: E402
from tespy.tools.fluid_properties import h_mix_pQ, h_mix_pT, isentropic  # noqa: E402

#: Section 7, "Starts": the second and last trial, in J/kg.
H0 = {"liquid": 2e5, "steam": 3.2e6, "wet": 2.4e6}
#: Every connection of a case, in the order of the flow, with the phase its `h0` is taken from.
STREAMS = {
    "cycle": {
        "feed": "liquid", "pumped": "liquid", "steam": "steam", "exhaust": "wet",
        "condensate": "liquid",
    },
    "turbine": {"steam": "steam", "exhaust": "wet"},
}  # fmt: skip
#: The connections whose T is given, with the name of that input.
GIVEN_T = {
    "cycle": {"feed": "T_feed", "steam": "T_boiler"},
    "turbine": {"steam": "T_in"},
}
#: The connection before and after each unit.
UNITS = {
    "cycle": {
        "pump": ("feed", "pumped"), "boiler": ("pumped", "steam"),
        "turbine": ("steam", "exhaust"), "condenser": ("exhaust", "condensate"),
    },
    "turbine": {"turbine": ("steam", "exhaust")},
}  # fmt: skip


def joined(kind: str, units: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """The network of the units in a row between a source and a sink."""
    network = Network(iterinfo=False)
    row = [Source("source"), *units.values(), Sink("sink")]
    streams = {
        name: Connection(a, "out1", b, "in1", label=name)
        for name, a, b in zip(STREAMS[kind], row[:-1], row[1:], strict=True)
    }
    network.add_conns(*streams.values())
    return network, streams


def cycle(case: dict[str, Any], fluid: str) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    i = {k: float(v) for k, v in case["inputs"].items()}
    units = {
        "pump": Pump("pump"),
        "boiler": SimpleHeatExchanger("boiler"),
        "turbine": Turbine("turbine"),
        "condenser": SimpleHeatExchanger("condenser"),
    }
    network, streams = joined("cycle", units)
    units["pump"].set_attr(eta_s=i["eta_pump"])
    units["boiler"].set_attr(pr=1)
    units["turbine"].set_attr(eta_s=i["eta_turbine"])
    units["condenser"].set_attr(pr=1)
    flow = float(case["mass_flow_kg_per_s"])
    streams["feed"].set_attr(fluid={fluid: 1}, m=flow, T=i["T_feed"], p=i["P_low"])
    streams["pumped"].set_attr(p=i["P_high"])
    streams["steam"].set_attr(T=i["T_boiler"])
    streams["exhaust"].set_attr(p=i["P_low"])
    streams["condensate"].set_attr(x=0)
    return network, streams, units


def turbine(case: dict[str, Any], fluid: str) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    i = {k: float(v) for k, v in case["inputs"].items()}
    units = {"turbine": Turbine("turbine")}
    network, streams = joined("turbine", units)
    units["turbine"].set_attr(eta_s=i["eta"])
    flow = float(case["mass_flow_kg_per_s"])
    streams["steam"].set_attr(fluid={fluid: 1}, m=flow, T=i["T_in"], p=i["P_in"])
    streams["exhaust"].set_attr(p=i["P_out"])
    return network, streams, units


def stream_of(connection: Any) -> dict[str, float]:
    keys = {"flow": "m", "P": "p", "T": "T", "h": "h", "s": "s", "x": "x"}
    return {k: float(getattr(connection, a).val_SI) for k, a in keys.items()}


def read(case: dict[str, Any], streams: dict[str, Any], units: dict[str, Any]) -> dict[str, Any]:
    """The compared quantities and the raw numbers of a solved network. `h_at_given_T` is the
    tool's own h(p, T) at each given T: the form in which the network holds that specification."""
    kind = case["kind"]
    found = {name: stream_of(c) for name, c in streams.items()}
    sides = {
        f"{unit}.{side}": found[name]
        for unit, names in UNITS[kind].items()
        for side, name in zip(("in", "out"), names, strict=True)
    }
    h_s = {}
    for name in (n for n in ("pump", "turbine") if n in units):
        inlet, outlet = (streams[s] for s in UNITS[kind][name])
        h_s[name] = float(
            isentropic(
                inlet.p.val_SI, inlet.h.val_SI, outlet.p.val_SI, inlet.fluid_data,
                inlet.mixing_rule, T0=inlet.T.val_SI,
            )
        )  # fmt: skip
    raw = {"basis": "kg/s, J/kg", "streams": sides, "h_s": h_s}
    raw["h_at_given_T"] = {
        name: float(h_mix_pT(c.p.val_SI, float(case["inputs"][key]), c.fluid_data, c.mixing_rule))
        for name, c, key in ((n, streams[n], key) for n, key in GIVEN_T[kind].items())
    }
    exhaust = found["exhaust"]
    w_t = float(units["turbine"].P.val_SI)
    values = {
        "W_turbine": w_t,
        "T_turbine_outlet": exhaust["T"],
        "beta_turbine_outlet": exhaust["x"],
    }
    if kind == "cycle":
        condensate = streams["condensate"]
        raw["h_liquid_sat"] = float(
            h_mix_pQ(condensate.p.val_SI, 0, condensate.fluid_data, condensate.mixing_rule)
        )
        w_p, q_b = float(units["pump"].P.val_SI), float(units["boiler"].Q.val_SI)
        values |= {
            "W_pump": w_p,
            "Q_boiler": q_b,
            "Q_condenser": float(units["condenser"].Q.val_SI),
            "efficiency": (-w_t - w_p) / q_b,
            "T_pump_outlet": found["pumped"]["T"],
            "T_condenser_outlet": found["condensate"]["T"],
        }
    return {"quantities": values, "raw": raw}


def attempt(
    case: dict[str, Any], setting: dict[str, Any], fluid: str, guesses: bool
) -> dict[str, Any]:
    """One solve of a new network; converged means status 0 (rule 2: 1 is not accepted)."""
    kind = case["kind"]
    start = f"h0 {H0} J/kg" if guesses else "TESPy's own starting values"
    network, streams, units = (cycle if kind == "cycle" else turbine)(case, fluid)
    if guesses:
        for name, phase in STREAMS[kind].items():
            streams[name].set_attr(h0=H0[phase])
    # CoolProp's errors are ValueErrors: a result. Any other error is a fault of this script.
    try:
        network.solve(print_results=False, **setting["solve"])
    except ValueError as error:
        return {"start": start, "converged": False, "message": f"solve: {error}"[:400]}
    ended = {"start": start, "converged": network.status == 0, "status": network.status}
    problem = network._problem
    ended["dof"] = problem.variable_counter - len(problem.residual)
    ended["residual_history"] = [float(x) for x in problem.residual_history]
    if not network.converged:
        return ended
    try:
        return {**ended, **read(case, streams, units)}
    except ValueError as error:
        return {**ended, "converged": False, "message": f"properties: {error}"[:400]}


def solve(
    case: dict[str, Any], setting: dict[str, Any], control: str | None, document: dict[str, Any]
) -> dict[str, Any]:
    """The registered starts in their order; a start that did not converge stays in the record."""
    fluid = "IF97::water" if control == "C-IF97" else "water"
    first = attempt(case, setting, fluid, guesses=False)
    if first["converged"]:
        return {"fluid": fluid, **first}
    second = attempt(case, setting, fluid, guesses=True)
    return {"fluid": fluid, **second, "earlier_start": first}


def about() -> dict[str, Any]:
    return {
        "tool": "TESPy",
        "version": version("tespy"),
        "coolprop": version("coolprop"),
        "fingerprint": {"pip_freeze_sha256": common.pip_freeze_sha256()},
    }


if __name__ == "__main__":
    sys.exit(
        common.main(
            solve,
            controls=lambda _case: "C-IF97",
            # a probe's control is C-PUMP or C-PHI, which are IDAES's
            probe_controls=lambda _case: None,
            kinds=("cycle", "turbine"),
            about=about(),
        )
    )
