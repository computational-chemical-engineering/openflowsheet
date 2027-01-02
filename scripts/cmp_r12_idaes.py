"""CMP-R12, part C: IDAES 2.13.0 on the registered states, without any expectation.

Authority: `docs/derivations/CMP-R12-registration.md`, sections 3 and 5 to 7. The models are those
of `docs/derivations/scripts/cmp_r12_probe_idaes.py`, which ran on the probes. This script solves
the probes first and stops with exit 1 if one is off; then every registered case and its control
(C-PUMP: IDAES's own `Pump`; C-PHI: the ideal gas), each at the settings A and B, and writes
`evidence/CMP-R12/tool/idaes/<case>.json` and `<control>-<case>.json`.

    .venv-idaes/bin/python scripts/cmp_r12_idaes.py [CASE-FILE] [--probes]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")
ENV = Path(sys.prefix)
os.environ.setdefault("IDAES_DATA", str(ENV / "idaes-data"))

import cmp_r12_tool_common as common  # noqa: E402
import idaes  # noqa: E402
import idaes.logger as idaeslog  # noqa: E402
import pyomo.environ as pyo  # noqa: E402
from idaes.core import Component, FlowsheetBlock, VaporPhase  # noqa: E402
from idaes.core.util.initialization import propagate_state  # noqa: E402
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
from pyomo.network import Arc  # noqa: E402

QUIET = idaeslog.CRITICAL
CONTROLS = {"cycle": "C-PUMP", "reactor": "C-PHI"}


def finish(model: Any, setting: dict[str, Any]) -> dict[str, Any]:
    """Ipopt's final solve; converged means optimal and 'Optimal Solution Found' (rule 2).
    A setting with `displace` starts away from the initializer's solution."""
    dof = degrees_of_freedom(model)
    sign = 1.0
    for v in model.component_data_objects(pyo.Var, descend_into=True):
        if setting["displace"] and not v.fixed and v.value is not None:
            v.set_value(v.value * (1.0 + sign * setting["displace"]), skip_validation=True)
            sign = -sign
    solver = pyo.SolverFactory("ipopt")
    for key, value in setting["ipopt"].items():
        solver.options[key] = value
    try:
        result = solver.solve(model, tee=False, load_solutions=True)
    except Exception as error:  # noqa: BLE001  (a solve that ends in an error is a result)
        return {"converged": False, "message": f"{type(error).__name__}: {error}"[:400], "dof": dof}
    message = str(result.solver.message)
    condition = str(result.solver.termination_condition)
    good = condition == "optimal" and "Optimal Solution Found" in message and dof == 0
    return {"converged": good, "termination": condition, "message": message, "dof": dof}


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


def water_stream(state: Any) -> dict[str, float]:
    return {
        "flow": pyo.value(state.flow_mol),
        "P": pyo.value(state.pressure),
        "T": pyo.value(state.temperature),
        "h": pyo.value(state.enth_mol),
        "s": pyo.value(state.entr_mol),
        "x": pyo.value(state.vapor_frac),
    }


def water_raw(units: dict[str, Any]) -> dict[str, Any]:
    """Both sides of every unit, and h_s of each machine that has an isentropic state."""
    streams, isentropic = {}, {}
    for name, unit in units.items():
        volume = unit.control_volume
        streams[f"{name}.in"] = water_stream(volume.properties_in[0])
        streams[f"{name}.out"] = water_stream(volume.properties_out[0])
        if hasattr(unit, "properties_isentropic"):
            isentropic[name] = pyo.value(unit.properties_isentropic[0].enth_mol)
    return {"basis": "mol/s, J/mol", "streams": streams, "h_s": isentropic}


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


def cycle_model(i: dict[str, float], own_pump: bool) -> Any:
    """Pump, boiler, turbine and condenser once through, fully specified."""
    m = pyo.ConcreteModel()
    fs = water(m)
    fs.pump, fs.boiler = pump_of(fs, own_pump), Heater(property_package=fs.water)
    fs.turbine = Turbine(property_package=fs.water)
    fs.condenser = Heater(property_package=fs.water)
    fs.a1 = Arc(source=fs.pump.outlet, destination=fs.boiler.inlet)
    fs.a2 = Arc(source=fs.boiler.outlet, destination=fs.turbine.inlet)
    fs.a3 = Arc(source=fs.turbine.outlet, destination=fs.condenser.inlet)
    pyo.TransformationFactory("network.expand_arcs").apply_to(m)
    feed(fs.pump.inlet, i["n"], i["T_feed"], i["P_low"])
    fs.pump.outlet.pressure.fix(i["P_high"])
    (fs.pump.efficiency_pump if own_pump else fs.pump.efficiency_isentropic).fix(i["eta_pump"])
    boiled = fs.boiler.control_volume.properties_out[0]
    fs.boiler_t = pyo.Constraint(expr=boiled.temperature == i["T_boiler"] * pu.K)
    fs.turbine.outlet.pressure.fix(i["P_low"])
    fs.turbine.efficiency_isentropic.fix(i["eta_turbine"])
    wet = fs.condenser.control_volume.properties_out[0]
    fs.saturated = pyo.Constraint(expr=wet.enth_mol == wet.enth_mol_sat_phase["Liq"])
    return m


def initialize_cycle(fs: Any, i: dict[str, float]) -> None:
    """Every unit in the order of the flow, with its outlet enthalpy given."""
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


def initialized(step: Any) -> str:
    """Run an initializer; its error is recorded and the final solve still runs (S10 A3-2)."""
    try:
        step()
    except Exception as error:  # noqa: BLE001
        return f"{type(error).__name__}: {error}"[:400]
    return ""


def cycle(case: dict[str, Any], setting: dict[str, Any], control: str | None) -> dict[str, Any]:
    i = {k: float(v) for k, v in case["inputs"].items()}
    m = cycle_model(i, control == "C-PUMP")
    fs, v = m.fs, pyo.value
    note = initialized(lambda: initialize_cycle(fs, i))
    ended = {"start": "each unit's initializer, in order of flow", "initializer": note}
    ended |= finish(m, setting)
    w_p, w_t = v(fs.pump.work_mechanical[0]), v(fs.turbine.work_mechanical[0])
    q_b, q_c = v(fs.boiler.heat_duty[0]), v(fs.condenser.heat_duty[0])
    units = {"pump": fs.pump, "boiler": fs.boiler, "turbine": fs.turbine, "condenser": fs.condenser}
    raw = water_raw(units)
    wet = fs.condenser.control_volume.properties_out[0]
    raw["h_liquid_sat"] = v(wet.enth_mol_sat_phase["Liq"])
    streams = raw["streams"]
    quantities = {
        "W_pump": w_p,
        "Q_boiler": q_b,
        "W_turbine": w_t,
        "Q_condenser": q_c,
        "efficiency": (-w_t - w_p) / q_b,
        "T_pump_outlet": streams["pump.out"]["T"],
        "T_turbine_outlet": streams["turbine.out"]["T"],
        "beta_turbine_outlet": streams["turbine.out"]["x"],
        "T_condenser_outlet": streams["condenser.out"]["T"],
    }
    return {**ended, "quantities": quantities, "raw": raw}


def turbine(case: dict[str, Any], setting: dict[str, Any]) -> dict[str, Any]:
    i = {k: float(v) for k, v in case["inputs"].items()}
    m = pyo.ConcreteModel()
    fs = water(m)
    fs.turbine = Turbine(property_package=fs.water)
    feed(fs.turbine.inlet, i["n"], i["T_in"], i["P_in"])
    fs.turbine.outlet.pressure.fix(i["P_out"])
    fs.turbine.efficiency_isentropic.fix(i["eta"])
    note = initialized(lambda: fs.turbine.initialize(outlvl=QUIET))
    ended = {"start": "the unit's initializer", "initializer": note, **finish(m, setting)}
    raw = water_raw({"turbine": fs.turbine})
    quantities = {
        "W_turbine": pyo.value(fs.turbine.work_mechanical[0]),
        "T_turbine_outlet": raw["streams"]["turbine.out"]["T"],
        "beta_turbine_outlet": raw["streams"]["turbine.out"]["x"],
    }
    return {**ended, "quantities": quantities, "raw": raw}


def component(r: dict[str, Any]) -> dict[str, Any]:
    """One of our records for the generic package. c_p/R = sum a_k T^k is RPP5's own form."""
    return {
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


def package(species: list[str], records: dict[str, Any], ideal: bool) -> dict[str, Any]:
    vapour: dict[str, Any] = {"type": VaporPhase, "equation_of_state": Ideal if ideal else Cubic}
    if not ideal:
        vapour["equation_of_state_options"] = {"type": CubicType.PR}
    return {
        "components": {c: component(records[c]) for c in species},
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


def gas_stream(state: Any, species: list[str]) -> dict[str, Any]:
    flows = {c: pyo.value(state.flow_mol_phase_comp["Vap", c]) for c in species}
    return {
        "flow": flows,
        "P": pyo.value(state.pressure),
        "T": pyo.value(state.temperature),
        "h": pyo.value(state.enth_mol_phase["Vap"]),
    }


def reactor_model(case: dict[str, Any], records: dict[str, Any], ideal: bool) -> Any:
    """`GibbsReactor` at a given outlet T (the duty follows) or adiabatic."""
    species = case["species"]
    m = pyo.ConcreteModel()
    m.fs = FlowsheetBlock(dynamic=False)
    m.fs.props = GenericParameterBlock(**package(species, records, ideal))
    m.fs.r = GibbsReactor(
        property_package=m.fs.props, has_heat_transfer=True, has_pressure_change=False,
        inert_species=case["inert"],
    )  # fmt: skip
    for c, n in zip(species, case["feed"], strict=True):
        m.fs.r.inlet.flow_mol_phase_comp[0, "Vap", c].fix(float(n))
    m.fs.r.inlet.temperature[0].fix(float(case["T_in"]))
    m.fs.r.inlet.pressure[0].fix(float(case["P"]))
    if case["T_out"] is not None:
        m.fs.r.outlet.temperature[0].fix(float(case["T_out"]))
    else:
        m.fs.r.heat_duty[0].fix(0.0)
    return m


def reactor(
    case: dict[str, Any], setting: dict[str, Any], control: str | None, records: dict[str, Any]
) -> dict[str, Any]:
    """The outlet starts from 0.5 mol/s of every reacting species at the given or the feed's T."""
    species, inert = case["species"], case["inert"]
    m = reactor_model(case, records, control == "C-PHI")
    r, v = m.fs.r, pyo.value
    start = {
        ("Vap", c): float(n) if c in inert else 0.5
        for c, n in zip(species, case["feed"], strict=True)
    }
    for key, n in start.items():
        r.control_volume.properties_out[0].flow_mol_phase_comp[key].set_value(n)
    state = {
        "flow_mol_phase_comp": start,
        "temperature": float(case["T_out"] or case["T_in"]),
        "pressure": float(case["P"]),
    }
    note = initialized(lambda: r.initialize(outlvl=QUIET, state_args=state))
    ended = {
        "start": "0.5 mol/s of every reacting species at the given or the feed's T",
        "initializer": note,
        **finish(m, setting),
    }
    volume = r.control_volume
    inlet = gas_stream(volume.properties_in[0], species)
    outlet = gas_stream(volume.properties_out[0], species)
    # the inlet's entropy is left out: an absent species has no ln x, and no rule needs it
    outlet["s"] = v(volume.properties_out[0].entr_mol_phase["Vap"])
    quantities = {f"n_{c}": outlet["flow"][c] for c in species}
    duty = v(r.heat_duty[0])
    quantities |= {"T_outlet": outlet["T"]} if case["T_out"] is None else {"Q": duty}
    g = {c: v(volume.properties_out[0].gibbs_mol_phase_comp["Vap", c]) for c in species}
    raw = {"basis": "mol/s, J/mol", "streams": {"in": inlet, "out": outlet}, "Q": duty, "g": g}
    return {**ended, "quantities": quantities, "raw": raw}


def solve(
    case: dict[str, Any], setting: dict[str, Any], control: str | None, document: dict[str, Any]
) -> dict[str, Any]:
    if case["kind"] == "cycle":
        return cycle(case, setting, control)
    if case["kind"] == "turbine":
        return turbine(case, setting)
    return reactor(case, setting, control, document["records"])


def about() -> dict[str, Any]:
    data = ENV / "idaes-data" / "bin"
    return {
        "tool": "IDAES",
        "version": idaes.__version__,
        "fingerprint": {
            "pip_freeze_sha256": common.pip_freeze_sha256(),
            "idaes_data_bin_tree": common.tree_hash(data),
            "ipopt_sha256": common.file_sha256(data / "ipopt"),
        },
    }


if __name__ == "__main__":

    def control_of(case: dict[str, Any]) -> str | None:
        return CONTROLS.get(case["kind"])

    kinds = ("cycle", "turbine", "reactor")
    sys.exit(common.main(solve, control_of, control_of, kinds, about()))
