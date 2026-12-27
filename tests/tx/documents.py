"""TX-4 and TX-9B of `docs/derivations/TX-registration.md` (3.4, 3.9) as documents: the acceptance
flowsheet of `docs/design/TX-design.md` section 5, and its run by the route a document takes. Not
collected.

A feed, the drum `std.flash.dynamic`, two sinks and, in TX-9B, `std.pid.dynamic` on the level. The
level is 1 less the void fraction, so the controller's integral is the registration's r. In place of
the registered T and psi the flowsheet has the enthalpy of the contents; both are read from the
contents' point."""

from __future__ import annotations

import dataclasses
import functools
import itertools
from collections.abc import Mapping
from typing import Any, Final

import numpy as np
from cases import REFERENCE, Chosen  # type: ignore[import-not-found]
from document_support import (  # type: ignore[import-not-found]
    REVISION,
    SCENARIO,
    changed,
)
from event_cases import data  # type: ignore[import-not-found]
from synthetic_method import (  # type: ignore[import-not-found]
    COMPONENTS,
    MASS,
    METHOD_ID,
    registered,
    store,
)

from openflowsheet.application.v2_dynamic import DynamicBinding, bind_dynamic
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.formula import BDF_VARIABLE
from openflowsheet.dynamic.opening import Opening, open_run
from openflowsheet.dynamic.options import (
    control_settings,
    corrector_settings,
    flowsheet_norm,
    options_of,
)
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.revision_v2 import content_hash
from openflowsheet.units import KIND_SI_UNITS, KINDS

POINT: Final = "drum#contents"
T_END: Final = 4000.0
CASES: Final = ("TX-4", "TX-9B")


def _quantity(kind: str, value: float, meaning: str) -> dict[str, Any]:
    found = {"kind": kind, "unit": KIND_SI_UNITS[kind], "value": value, "meaning": meaning}
    return {**found, "dimension": list(KINDS[kind]), "role": "fixed"}


def _drum_parameters(d: Any) -> dict[str, Any]:
    return {
        "volume": _quantity("volume", d.V, "V"),
        "shape": "vertical",
        "inlet_pressure": "upstream",
        "vapor_outlet": "valve_void",
        "vapor_capacity": _quantity("molar_flow", d.C_V * d.P_r, "C_V times dp_nominal"),
        "vapor_opening": _quantity("dimensionless", 1.0, "open"),
        "liquid_outlet": "valve",
        "liquid_capacity": _quantity("molar_flow", d.C_L * d.P_r, "C_L times dp_nominal"),
        "liquid_opening": _quantity("dimensionless", 1.0, "u; LV gives it in TX-9B"),
        "dp_nominal": _quantity("pressure", d.P_r, "1 bar"),
    }


def _controller_parameters(d: Any) -> dict[str, Any]:
    numbers = {
        "sp": d.pi_sp,
        "gain": -d.pi_K_c,
        "pv_span": 1.0,
        "out_bias": d.pi_bias,
        "out_min": 0.0,
        "out_max": d.pi_out_max,
    }
    found = {name: _quantity("dimensionless", value, name) for name, value in numbers.items()}
    integral_time = _quantity("time", d.pi_tau_i, "tau_i")
    return {"action": "direct", "law": "pi", "tau_i": integral_time, **found}


def _specified(name: str, target: str, kind: str, value: float) -> dict[str, Any]:
    return {
        "id": name,
        "target": {"variable": target},
        "kind": kind,
        "unit": KIND_SI_UNITS[kind],
        "value": value,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "TX-registration 3.4",
    }


def _materials() -> dict[str, Any]:
    substream = {
        "id": "mixed",
        "kind": "mixed",
        "components": list(COMPONENTS),
        "conserved_basis": {"preset": "true"},
        "grids": [],
        "attributes": [],
    }
    definition = {"id": "fluid", "template": "mat-v1", "thermal_coordinate": "h_mass"}
    return {
        "thermal_coordinate": "h_mass",
        "definitions": [{**definition, "substreams": [substream]}],
    }


def revision(case_id: str, records: Mapping[str, str], method: str = METHOD_ID) -> dict[str, Any]:
    """The example of design note F7-refresh 3.7 with this case's fluid, numbers and units."""
    d, controlled = data(case_id), case_id == "TX-9B"
    parameters = {
        "feed": {
            "t_spec": _quantity("temperature", d.T_F, "T_F"),
            "p_spec": _quantity("pressure", d.P_F, "P_F"),
        },
        "drum": _drum_parameters(d),
        "sv": {},
        "sl": {},
    }
    if controlled:
        parameters["lic"] = _controller_parameters(d)
    amounts = zip(COMPONENTS, (d.z_A, d.z_B), strict=True)
    found: dict[str, Any] = changed(REVISION, [])
    components = [{"id": c, "record": records[c]} for c in COMPONENTS]
    return found | {
        "revision_id": case_id.lower(),
        "component_set": {"components": components, "parameter_sets": []},
        "materials": _materials(),
        "property_methods": {"default": method, "overrides": []},
        "instances": [
            {**i, "parameters": parameters[i["id"]]}
            for i in found["instances"]
            if i["id"] in parameters
        ],
        "connections": [
            {**c, "definition": "fluid"} if c["kind"] == "material" else c
            for c in found["connections"]
            if controlled or c["kind"] == "material"
        ],
        "specifications": [
            *(_specified(f"n_{c}", f"I@mixed~n[{c}]", "molar_flow", d.F * z) for c, z in amounts),
            _specified("q_drum", "drum~Q[duty]", "heat_rate", d.Q_1),
            _specified("p_vap", "V~P", "pressure", d.P_b),
            _specified("p_liq", "L~P", "pressure", d.P_b),
        ],
    }


def scenario(case_id: str, revised: Mapping[str, Any]) -> dict[str, Any]:
    d = data(case_id)
    composition = dict(zip(COMPONENTS, (d.z_A, d.z_B), strict=True))
    fill = {"instance": "drum", "cv": "cv", "T": d.T_F, "P": d.P_F, "composition": composition}
    start: dict[str, Any] = {"kind": "specified", "fills": [fill]}
    if case_id == "TX-9B":
        start["values"] = [{"vid": "lic~r[i]", "value": 0.0}]
    duty = {"kind": "piecewise_constant", "times": [d.t_c], "values": [d.Q_1, d.Q_2]}
    return {
        **SCENARIO,
        "revision": content_hash(revised),
        "t_end": T_END,
        "record": "every_step",
        "initial_condition": start,
        "inputs": [{"target": {"specification": "q_drum"}, "trajectory": duty}],
    }


def bound(case_id: str, method: str = METHOD_ID) -> DynamicBinding:
    """Within `synthetic_method.registered`."""
    stack, records = store()
    revised = revision(case_id, records, method)
    with registered() as registry:
        return bind_dynamic(
            revised, scenario(case_id, revised), stack, policy=TX_DYNAMIC_V1, registry=registry
        )


def _start(found: DynamicBinding) -> Any:
    """What the documents say, and what a flooded drum does: the feed leaves as liquid, with the
    enthalpy of the fill."""
    problem: Any = found.problem
    start = dict.fromkeys(problem.variable_ids, 0.0)
    start |= dict(found.spec.initial_condition.values) | dict(found.guess)
    pins = {s.target: s.value for s in problem.topology.specifications}
    start |= {name: float(value) for name, value in pins.items() if name in start}
    start |= {f"{stream}~h": start["drum~x[h]"] for stream in "IVL"}
    d = data("TX-4")
    start |= {"I~P": d.P_F, "feed~x[feed_t]": d.T_F, "drum~x[flow_liquid]": d.F}
    start |= {f"L@mixed~n[{c}]": start[f"I@mixed~n[{c}]"] for c in COMPONENTS}
    start |= dict.fromkeys(("drum~x[level]", "LT~s", "LV~s"), 1.0)
    return np.array([start[name] for name in problem.variable_ids])


def opened(found: DynamicBinding) -> tuple[Any, Opening]:
    given = run_problem(found)
    held = dict(found.spec.initial_condition.values)
    pairs = found.spec.differential_map
    return given, open_run(given.problem, pairs, found.policy.solve, _start(found), held)


# -- the run, read as the registration's table -----------------------------------------------------

#: The registered column of each of the flowsheet's; T and psi are the contents'.
_OWN: Final = {
    "N_A": "drum@mixed#cv~N[A]",
    "N_B": "drum@mixed#cv~N[B]",
    "U": "drum#cv~U",
    "P": "drum~x[p]",
    "r": "lic~r[i]",
    "u": "LV~s",
}


@dataclasses.dataclass
class Flowsheet:
    """A document's run beside the reference."""

    case_id: str
    found: DynamicBinding
    opening: Opening
    result: RunResult
    control: ErrorControl
    #: The largest closure of each ledger column at any accepted step, over the product's gross.
    closure: Any
    chosen: Chosen

    def registered(self, t: float) -> dict[str, float]:
        """The registered columns at `t`."""
        problem = self.found.problem
        at = self.chosen.at(t)
        x = dict(zip(problem.variable_ids, map(float, at), strict=True))
        values = {name: x[column] for name, column in _OWN.items() if column in x}
        inputs = problem.point_inputs(POINT, at)
        problem.model.open(POINT, inputs)
        contents = problem.model.evaluate(POINT, inputs)
        phases = problem.model.signature(POINT)
        amounts = dict(zip(phases, map(sum, contents.phase_amounts), strict=True))
        total = sum(amounts.values())
        return values | {"T": contents.temperature, "psi": amounts.get("VAPOR", 0.0) / total}

    @functools.cached_property
    def errors(self) -> dict[str, float]:
        """The largest error of each registered column on the grid, over its scale."""
        reference = REFERENCE["cases"][self.case_id]
        worst = dict.fromkeys(reference["scales"], 0.0)
        for t, values in reference["grid"].items():
            found = self.registered(float(t))
            for name, scale in reference["scales"].items():
                missed = abs(found[name] - float(values[name])) / float(scale)
                worst[name] = max(worst[name], missed)
        return worst

    @property
    def error(self) -> float:
        """E of the registration, section 2."""
        return max(self.errors.values())

    @property
    def events(self) -> list[tuple[str, float, dict[str, float]]]:
        """(registered id, time, registered discrete states after it) of every change of the drum's
        phases and of the controller's regime. A change that the registration does not know has its
        own name, so it fails the comparison."""
        states = {
            n: float(v) for n, v in REFERENCE["cases"][self.case_id]["discrete_initial"].items()
        }
        found = []
        for group in self.result.groups:
            if group.breakpoint:
                states = states | {"heater": 1.0}
            for coordinate, subject, before, after in group.changes:
                if coordinate == "phase_routing":  # it follows the phase set
                    continue
                name, writes = _EVENTS.get(
                    (subject, before, after), (f"{coordinate} {subject}: {before} to {after}", {})
                )
                states = states | writes
                found.append((name, group.t, states))
        return found

    @property
    def conditions(self) -> list[tuple[float, float]]:
        """(t, rcond_1) of the algebraic block at the opening and after each group (TX-A17)."""
        opened = [(0.0, self.opening.record.algebraic)]
        blocks = [*opened, *((g.t, g.algebraic) for g in self.result.groups)]
        return [(t, block.rcond_1) for t, block in blocks]

    def closures(self) -> Any:
        """TX-A7: the largest closure of N_A, N_B and U at any accepted step, over the
        registration's gross, with the fluxes of the balances read from the streams here."""
        problem, rows = self.found.problem, self.result.rows
        ids = list(problem.variable_ids)
        amounts = np.array([[ids.index(f"{s}@mixed~n[{c}]") for c in COMPONENTS] for s in "IVL"])
        enthalpies = [ids.index(f"{s}~h") for s in "IVL"]
        held, duty = (
            [ids.index(_OWN[name]) for name in ("N_A", "N_B", "U")],
            ids.index("drum~Q[duty]"),
        )
        first, through, worst = rows[0], np.zeros(3), np.zeros(3)
        for old, new in itertools.pairwise(rows):
            if not new.order:
                continue
            n = new.x[amounts]
            energy = np.abs(n @ np.array(MASS) * new.x[enthalpies]).sum() + abs(new.x[duty])
            through = through + (new.s - old.s) * np.array([*np.abs(n).sum(axis=0), energy])
            missed = np.abs(new.x[held] - first.x[held] - (new.q - first.q).sum(axis=0))
            gross = np.abs(new.x[held]) + np.abs(first.x[held]) + through
            worst = np.maximum(worst, missed / gross)
        return worst


_LIQUID, _BOTH = "LIQUID", "VAPOR+LIQUID"
#: The registered event of each (subject, before, after), and what it writes.
_EVENTS: Final[Mapping[tuple[str, str, str], tuple[str, dict[str, float]]]] = {
    (POINT, _LIQUID, _BOTH): ("vapour_appears", {"vapour": 1.0}),
    (POINT, _BOTH, _LIQUID): ("vapour_vanishes", {"vapour": 0.0}),
    ("lic", "tracking", "saturated_high"): ("out_max_reached", {"valve": 1.0}),
    ("lic", "saturated_high", "tracking"): ("out_max_left", {"valve": 0.0}),
}


def flowsheet(found: DynamicBinding, case_id: str, rtol: float, **options: Any) -> Flowsheet:
    """The run of `found` under the document's options: `rtol`, and the default absolute tolerances
    unless `options` has others."""
    given, opening = opened(found)
    settled = options_of({"rtol": rtol, **options})
    norm = flowsheet_norm(settled, found.problem, found.revision.document)
    control = ErrorControl(control_settings(settled, norm, TX_DYNAMIC_V1))
    corrector = corrector_settings(norm, TX_DYNAMIC_V1)
    start = TX_DYNAMIC_V1.integrator.start
    settings = StepSettings(1.0, corrector=corrector, integrator=BDF_VARIABLE, start=start)
    states: list[Any] = []
    result = run(given, opening, settings, on_row=states.append, control=control)
    chosen = Chosen(given, result, control, states[-1])
    return Flowsheet(case_id, found, opening, result, control, states[-1].closure, chosen)


@functools.cache
def flowsheet_run(case_id: str, rtol: float) -> Flowsheet:
    return flowsheet(bound(case_id), case_id, rtol)
