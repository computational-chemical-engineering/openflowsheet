"""IDAES 2.13.0 on states that are NOT registered: can it express the cases, and what is its floor?

Registration CMP-R12 (`docs/derivations/CMP-R12-registration.md`, section 5). This script reads the
probe states and their closed-form values from `benchmarks/cmp/r12_probes.json`, which holds no
registered state, builds each with IDAES's own property packages and unit models, solves it at the
registered solver settings A and B, and writes `benchmarks/cmp/r12_probe_idaes.json`: per probe and
setting the termination, the values, and their distance to the closed forms in tolerances.

    IDAES_DATA=.venv-idaes/idaes-data .venv-idaes/bin/python \
        docs/derivations/scripts/cmp_r12_probe_idaes.py

It is the log of the trial that the brief allows. It decides nothing: the tool-only run on the
registered states (work order 2) measures the floor that counts.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")
ENV = Path(sys.prefix)
os.environ.setdefault("IDAES_DATA", str(ENV / "idaes-data"))

import idaes  # noqa: E402
import idaes.logger as idaeslog  # noqa: E402
import pyomo.environ as pyo  # noqa: E402
from idaes.core import FlowsheetBlock  # noqa: E402
from idaes.core.util.model_statistics import degrees_of_freedom  # noqa: E402
from idaes.models.properties import iapws95  # noqa: E402
from idaes.models.properties.modular_properties.base.generic_property import (  # noqa: E402
    GenericParameterBlock,
)
from idaes.models.properties.modular_properties.eos.ceos import Cubic, CubicType  # noqa: E402
from idaes.models.properties.modular_properties.eos.ideal import Ideal  # noqa: E402
from idaes.models.properties.modular_properties.pure import RPP5  # noqa: E402
from idaes.models.properties.modular_properties.state_definitions import FpcTP  # noqa: E402
from idaes.models.unit_models import (  # noqa: E402
    GibbsReactor,
    Heater,
    PressureChanger,
    Pump,
    Turbine,
)
from idaes.models.unit_models.pressure_changer import ThermodynamicAssumption  # noqa: E402
from pyomo.environ import units as pu  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
CMP = ROOT / "benchmarks" / "cmp"
QUIET = idaeslog.CRITICAL


def solve(model: Any, setting: dict[str, Any]) -> tuple[bool, str]:
    """Ipopt's final solve; converged means optimal and 'Optimal Solution Found' (S10 A3-2).
    A setting with `displace` starts away from the initializer's solution."""
    sign = 1.0
    for v in model.component_data_objects(pyo.Var, descend_into=True):
        if setting["displace"] and not v.fixed and v.value is not None:
            v.set_value(v.value * (1.0 + sign * setting["displace"]), skip_validation=True)
            sign = -sign
    solver = pyo.SolverFactory("ipopt")
    for key, value in setting["ipopt"].items():
        solver.options[key] = value
    result = solver.solve(model, tee=False, load_solutions=True)
    message = str(result.solver.message)
    good = result.solver.termination_condition == pyo.TerminationCondition.optimal
    return good and "Optimal Solution Found" in message, message


def water(model: Any) -> Any:
    model.fs = FlowsheetBlock(dynamic=False)
    model.fs.water = iapws95.Iapws95ParameterBlock(
        phase_presentation=iapws95.PhaseType.MIX, state_vars=iapws95.StateVars.PH
    )
    return model.fs


def feed(port: Any, n: float, t: float, p: float) -> None:
    port.flow_mol[0].fix(n)
    port.enth_mol[0].fix(pyo.value(iapws95.htpx(t * pu.K, p * pu.Pa)))
    port.pressure[0].fix(p)


def pump_of(fs: Any, own: bool) -> Any:
    """The isentropic form. IDAES's own `Pump` (`own`, the control C-PUMP) is another equation:
    V_out dP / efficiency (`pressure_changer.py`, `add_pump`)."""
    if own:
        return Pump(property_package=fs.water)
    return PressureChanger(
        property_package=fs.water,
        compressor=True,
        thermodynamic_assumption=ThermodynamicAssumption.isentropic,
    )


def cycle(case: dict[str, Any], setting: dict[str, Any], control: bool = False) -> dict[str, Any]:
    """Pump, boiler, turbine and condenser once through, solved as one system."""
    i = {k: float(v) for k, v in case["inputs"].items()}
    m = pyo.ConcreteModel()
    fs = water(m)
    fs.pump, fs.boiler = pump_of(fs, control), Heater(property_package=fs.water)
    fs.turbine = Turbine(property_package=fs.water)
    fs.condenser = Heater(property_package=fs.water)
    from pyomo.network import Arc

    fs.a1 = Arc(source=fs.pump.outlet, destination=fs.boiler.inlet)
    fs.a2 = Arc(source=fs.boiler.outlet, destination=fs.turbine.inlet)
    fs.a3 = Arc(source=fs.turbine.outlet, destination=fs.condenser.inlet)
    pyo.TransformationFactory("network.expand_arcs").apply_to(m)
    feed(fs.pump.inlet, i["n"], i["T_feed"], i["P_low"])
    fs.pump.outlet.pressure.fix(i["P_high"])
    (fs.pump.efficiency_pump if control else fs.pump.efficiency_isentropic).fix(i["eta_pump"])
    boiled = fs.boiler.control_volume.properties_out[0]
    fs.boiler_t = pyo.Constraint(expr=boiled.temperature == i["T_boiler"] * pu.K)
    fs.turbine.outlet.pressure.fix(i["P_low"])
    fs.turbine.efficiency_isentropic.fix(i["eta_turbine"])
    wet = fs.condenser.control_volume.properties_out[0]
    fs.saturated = pyo.Constraint(expr=wet.enth_mol == wet.enth_mol_sat_phase["Liq"])
    # start: every unit initialised in the order of the flow, with its outlet enthalpy given
    from idaes.core.util.initialization import propagate_state

    fs.pump.initialize(outlvl=QUIET)
    propagate_state(fs.a1)
    fs.boiler_t.deactivate()
    fs.boiler.outlet.enth_mol.fix(
        pyo.value(iapws95.htpx(i["T_boiler"] * pu.K, i["P_high"] * pu.Pa))
    )
    fs.boiler.initialize(outlvl=QUIET)
    fs.boiler.outlet.enth_mol.unfix()
    fs.boiler_t.activate()
    propagate_state(fs.a2)
    fs.turbine.initialize(outlvl=QUIET)
    propagate_state(fs.a3)
    fs.saturated.deactivate()
    fs.condenser.heat_duty.fix(-4.0e4 * i["n"])
    fs.condenser.initialize(outlvl=QUIET)
    fs.condenser.heat_duty.unfix()
    fs.saturated.activate()
    dof = degrees_of_freedom(m)
    good, message = solve(m, setting)
    v = pyo.value
    w_p, w_t = v(fs.pump.work_mechanical[0]), v(fs.turbine.work_mechanical[0])
    q_b, q_c = v(fs.boiler.heat_duty[0]), v(fs.condenser.heat_duty[0])
    out = fs.turbine.control_volume.properties_out[0]
    values = {
        "W_pump": w_p,
        "Q_boiler": q_b,
        "W_turbine": w_t,
        "Q_condenser": q_c,
        "efficiency": (-w_t - w_p) / q_b,
        "T_pump_outlet": v(fs.pump.control_volume.properties_out[0].temperature),
        "T_turbine_outlet": v(out.temperature),
        "beta_turbine_outlet": v(out.vapor_frac),
        "T_condenser_outlet": v(wet.temperature),
    }
    return {"converged": good, "message": message, "dof": dof, "values": values}


def turbine(case: dict[str, Any], setting: dict[str, Any]) -> dict[str, Any]:
    i = {k: float(v) for k, v in case["inputs"].items()}
    m = pyo.ConcreteModel()
    fs = water(m)
    fs.turbine = Turbine(property_package=fs.water)
    feed(fs.turbine.inlet, i["n"], i["T_in"], i["P_in"])
    fs.turbine.outlet.pressure.fix(i["P_out"])
    fs.turbine.efficiency_isentropic.fix(i["eta"])
    fs.turbine.initialize(outlvl=QUIET)
    dof = degrees_of_freedom(m)
    good, message = solve(m, setting)
    v, out = pyo.value, fs.turbine.control_volume.properties_out[0]
    values = {
        "W_turbine": v(fs.turbine.work_mechanical[0]),
        "T_turbine_outlet": v(out.temperature),
        "beta_turbine_outlet": v(out.vapor_frac),
    }
    return {"converged": good, "message": message, "dof": dof, "values": values}


def package(species: list[str], records: dict[str, Any], ideal: bool) -> dict[str, Any]:
    """The generic package on our records. c_p/R = sum a_k T^k is RPP5's own form."""
    from idaes.core import Component, VaporPhase

    components = {}
    for c in species:
        r = records[c]
        components[c] = {
            "type": Component,
            "elemental_composition": r["elements"],
            "cp_mol_ig_comp": RPP5,
            "enth_mol_ig_comp": RPP5,
            "entr_mol_ig_comp": RPP5,
            "parameter_data": {
                "mw": (r["M"], pu.kg / pu.mol),
                "temperature_crit": (r["T_c"], pu.K),
                "pressure_crit": (r["P_c"], pu.Pa),
                "omega": r["omega"],
                "cp_mol_ig_comp_coeff": {
                    f"a{k}": (b / 1000.0**k, pu.K**-k) if k else b for k, b in enumerate(r["b"])
                },
                "enth_mol_form_vap_comp_ref": (r["h"], pu.J / pu.mol),
                "entr_mol_form_vap_comp_ref": (r["s"], pu.J / pu.mol / pu.K),
            },
        }
    vapour: dict[str, Any] = {"type": VaporPhase, "equation_of_state": Ideal if ideal else Cubic}
    if not ideal:
        vapour["equation_of_state_options"] = {"type": CubicType.PR}
    return {
        "components": components,
        "phases": {"Vap": vapour},
        "base_units": {
            "time": pu.s, "length": pu.m, "mass": pu.kg, "amount": pu.mol, "temperature": pu.K,
        },
        "state_definition": FpcTP,
        "state_bounds": {
            "flow_mol_phase_comp": (0, 1, 1000, pu.mol / pu.s),
            "temperature": (200, 700, 1500, pu.K),
            "pressure": (1e4, 1e5, 1e8, pu.Pa),
        },
        "pressure_ref": (1e5, pu.Pa),
        "temperature_ref": (298.15, pu.K),
        "parameter_data": {"PR_kappa": {(a, b): 0.0 for a in species for b in species}},
    }  # fmt: skip


def reactor(
    case: dict[str, Any], setting: dict[str, Any], records: dict[str, Any], control: bool = False
) -> dict[str, Any]:
    """`GibbsReactor` at a given outlet T (the duty follows) or adiabatic; `control` is C-PHI, the
    ideal gas in place of Peng-Robinson. The outlet starts from
    the even mixture 0.5 mol/s of every reacting species at the feed's T: no expectation enters."""
    species = case["species"]
    feed_n = [float(x) for x in case["feed"]]
    m = pyo.ConcreteModel()
    m.fs = FlowsheetBlock(dynamic=False)
    m.fs.props = GenericParameterBlock(**package(species, records, control))
    inert = case["inert"]
    m.fs.r = GibbsReactor(
        property_package=m.fs.props, has_heat_transfer=True, has_pressure_change=False,
        inert_species=inert,
    )  # fmt: skip
    r = m.fs.r
    for c, n in zip(species, feed_n, strict=True):
        r.inlet.flow_mol_phase_comp[0, "Vap", c].fix(n)
    r.inlet.temperature[0].fix(float(case["T_in"]))
    r.inlet.pressure[0].fix(float(case["P"]))
    isothermal = case["T_out"] is not None
    if isothermal:
        r.outlet.temperature[0].fix(float(case["T_out"]))
    else:
        r.heat_duty[0].fix(0.0)
    start = {("Vap", c): feed_n[k] if c in inert else 0.5 for k, c in enumerate(species)}
    for key, n in start.items():
        r.control_volume.properties_out[0].flow_mol_phase_comp[key].set_value(n)
    dof = degrees_of_freedom(m)
    note = ""
    try:
        r.initialize(
            outlvl=QUIET,
            state_args={
                "flow_mol_phase_comp": start,
                "temperature": float(case["T_out"] or case["T_in"]),
                "pressure": float(case["P"]),
            },
        )
    except Exception as error:  # noqa: BLE001  (recorded; the final solve still runs, S10 A3-2)
        note = f"initialize: {type(error).__name__}: {error}"[:200]
    good, message = solve(m, setting)
    v, out = pyo.value, r.control_volume.properties_out[0]
    values = {f"n_{c}": v(out.flow_mol_phase_comp["Vap", c]) for c in species}
    values["Q" if isothermal else "T_outlet"] = (
        v(r.heat_duty[0]) if isothermal else v(out.temperature)
    )
    return {
        "converged": good, "message": message, "dof": dof, "initializer": note, "values": values,
    }  # fmt: skip


def main() -> int:
    document = json.loads((CMP / "r12_probes.json").read_text(encoding="utf-8"))
    builders = {"cycle": cycle, "turbine": turbine, "reactor": reactor}
    record: dict[str, Any] = {
        "what": "IDAES on unregistered probe states (CMP-R12 section 5). No registered state.",
        "idaes": idaes.__version__,
        "settings": document["settings"],
        "probes": {},
    }
    for name, case in document["probes"].items():
        found: dict[str, Any] = {}
        extra = {"records": document["records"]} if case["kind"] == "reactor" else {}
        tolerance = {k: float(x) for k, x in case["tolerance"].items()}

        def off(run: dict[str, Any], expected: dict[str, str]) -> dict[str, float]:
            return {
                k: float(f"{abs(run['values'][k] - float(x)) / tolerance[k]:.3g}")  # noqa: B023
                for k, x in expected.items()
            }

        for label, setting in document["settings"][case["row"]].items():
            run = builders[case["kind"]](case, setting, **extra)
            run["error_in_tolerances"] = off(run, case["expected"])
            found[label] = run
            print(name, label, run["converged"], max(run["error_in_tolerances"].values()),
                  run.get("initializer", ""), flush=True)  # fmt: skip
        pairs = list(found.values())
        found["largest_change_between_settings_in_tolerances"] = float(
            f"{max(abs(pairs[0]['values'][k] - pairs[1]['values'][k]) / tolerance[k] for k in tolerance):.3g}"  # noqa: E501
        )
        if case["control"]:
            first = document["settings"][case["row"]]["A"]
            run = builders[case["kind"]](case, first, control=True, **extra)
            run["distance_to_the_case_in_tolerances"] = off(run, case["expected"])
            run["error_in_tolerances"] = off(run, case["control"])
            found["control"] = run
            print(name, "control", run["converged"],
                  max(run["distance_to_the_case_in_tolerances"].values()),
                  max(run["error_in_tolerances"].values()), flush=True)  # fmt: skip
        record["probes"][name] = found
    out = CMP / "r12_probe_idaes.json"
    out.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
