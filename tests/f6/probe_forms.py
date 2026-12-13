"""Test-only v2 probe units with zero-flow forms (ADR 0065 D7, F6-WO4 "test-only probe units";
F6-W4b1 task 3), and the helpers that compile and solve them through the v2 route's problem.

No probe here reads a state point (sheet C4's dormant points, built by F6-W4b3a, are probed in
`test_dormant_points.py`).

- `ProbeMixer`: one material port `inlet` holding two connections, one `outlet`, an owned duty
  `q`; rows `mole` (n_out - n_a - n_b), `energy` (M (n_out h_out - n_a h_a - n_b h_b) - q) and
  `pressure` (P_out - P_a). Form `inlet_dormant` (port trigger `inlet`): `energy` leaves for
  `h_label` (`h_out - h_a`, label `first_inlet`). D8 kind `copy_inlet` from `inlet` (its first
  connection, A: exact while B carries +0.0, as in every probe flowsheet here; F6-W4b3c).
- `ProbeSource`: one material port `outlet`; rows `source_h` (M n (h - p[h_spec])) and
  `source_p` (P - p[p_spec]). Form `outlet_dormant` (port trigger `outlet`): `source_h` leaves
  for `h_label` (`h - 0.0`, label `zero`).
- `ProbeSplitter` (sheet §4.4's `std.splitter` in miniature, F6-W4b3d): one `inlet`, one
  `outlet` port holding two branches; a parameter `fraction` f; rows `n_1` (n_1 - f n_I), `n_2`
  (n_1 + n_2 - n_I), the copy rows `h_<j>` (`SPL-h:<j>`: h_j - h_I) and `P_<j>`. No form (a copy
  row keeps its rank at dormancy), D8 kind `copy_inlet` from `inlet`.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from typing import Any, Final

import numpy as np
from probe_units import M_H2O, connection, ids, material, owned

from openflowsheet.application.v2_compiled_run import V2Problem, _Topology, carried_index
from openflowsheet.compile.spec import Expr
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.numerics.newton import Trace
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.phase.contract import ContractResult, solve
from openflowsheet.units_v2.compile import CompiledUnitsV2, UnitToCompile, compile_units
from openflowsheet.units_v2.types import (
    BoundConnection,
    ContributionV2,
    OwnedVariable,
    SpecificationRow,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

CONFIGURATION: Final = "c" * 64
DATA_LOCK: Final = "a" * 64
POWER: Final = (2, 1, -3, 0, 0, 0, 0)
DIMENSIONS: Final = {
    "molar_flow": (0, 0, -1, 0, 0, 1, 0),
    "heat_rate": POWER,
    "pressure": (-1, 1, -2, 0, 0, 0, 0),
    "specific_enthalpy": (2, 0, -2, 0, 0, 0, 0),
}
#: F6-compiled-v1 with a residual tolerance for `specific_enthalpy`, the label rows' kind on
#: `mat-v1`, which the registered policy does not carry (finding F6-W4b1-F2).
POLICY: Final = dataclasses.replace(
    F6_COMPILED_V1,
    policy_id="F6-W4b1-probe",
    residual_tolerances={
        **F6_COMPILED_V1.residual_tolerances,
        "specific_enthalpy": {"absolute": 1e-9, "relative": 1e-12, "scale": 1e6},
    },
)
X = Mapping[str, Expr]


def _declaration(
    binding: UnitBinding, model: tuple[str, str], rows: tuple[str, ...], forms: tuple[str, ...]
) -> UnitDeclaration:
    return UnitDeclaration(
        instance=binding.instance,
        model=(model[0], model[1], "e" * 64, "5" * 64),
        mode=binding.mode,
        ports=tuple(
            (port, tuple(c.connection for c in found), found[0].definition_sha256)
            for port, found in sorted(binding.ports.items())
        ),
        sides=tuple(sorted(binding.method_sets.items())),
        structural_parameters={},
        state_points=(),
        control_volumes=(),
        rows=rows,
        owned_variables=(),
        parameters=(),
        forms=forms,
        routing=(),
    )


class ProbeMixer:
    model_id = "test.probe_mixer"
    version = "1.0.0"
    rows: Final = ("mole", "energy", "pressure")
    #: ADR 0065 D8 (`units_v2.reactivation` reads it): DECISION F6-W4b3c-3.
    reactivation: Final = {"outlet": {"kind": "copy_inlet", "inlet": "inlet"}}

    def __init__(self, form: bool = True) -> None:
        self.form = form

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        decl = _declaration(
            binding,
            (self.model_id, self.version),
            self.rows,
            ("inlet_dormant",) if self.form else (),
        )
        return dataclasses.replace(decl, owned_variables=(owned(binding.instance, "x", "q"),))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        a, b = (ids(c) for c in wiring.material["inlet"])
        out = ids(wiring.material["outlet"][0])
        q = decl.owned_variables[0]

        def mole(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
            return x[out["n"]] - x[a["n"]] - x[b["n"]]

        def energy(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
            flows = x[out["n"]] * x[out["h"]] - x[a["n"]] * x[a["h"]] - x[b["n"]] * x[b["h"]]
            return M_H2O * flows - x[q]

        def pressure(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
            return x[out["P"]] - x[a["P"]]

        kinds = {"mole": "molar_flow", "energy": "heat_rate", "pressure": "pressure"}
        builders = {"mole": mole, "energy": energy, "pressure": pressure}
        return ContributionV2(
            rows=tuple(
                algebraic_row(r, builders[r], kinds[r], DIMENSIONS[kinds[r]]) for r in self.rows
            ),
            owned_variables=(OwnedVariable(q, "heat_rate", "duty"),),
            parameters=(),
            state_points=(),
            forms=(
                ZeroFlowFormInstance(
                    "inlet_dormant",
                    ("port", "inlet"),
                    ("energy",),
                    (("h_label", "h", "first_inlet"),),
                ),
            )
            if self.form
            else (),
        )


class ProbeSource:
    model_id = "test.probe_source"
    version = "1.0.0"
    rows: Final = ("source_h", "source_p")
    h_spec: Final = 2.8e6
    p_spec: Final = 3.0e6

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        decl = _declaration(binding, (self.model_id, self.version), self.rows, ("outlet_dormant",))
        return dataclasses.replace(
            decl,
            parameters=(
                owned(binding.instance, "p", "h_spec"),
                owned(binding.instance, "p", "p_spec"),
            ),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        out = ids(wiring.material["outlet"][0])
        h_spec, p_spec = decl.parameters

        def source_h(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
            return M_H2O * x[out["n"]] * (x[out["h"]] - p[h_spec])

        def source_p(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
            return x[out["P"]] - p[p_spec]

        return ContributionV2(
            rows=(
                algebraic_row("source_h", source_h, "heat_rate", POWER),
                algebraic_row("source_p", source_p, "pressure", DIMENSIONS["pressure"]),
            ),
            owned_variables=(),
            parameters=((h_spec, self.h_spec), (p_spec, self.p_spec)),
            state_points=(),
            forms=(
                ZeroFlowFormInstance(
                    "outlet_dormant", ("port", "outlet"), ("source_h",), (("h_label", "h", "zero"),)
                ),
            ),
        )


class ProbeSplitter:
    model_id = "test.probe_splitter"
    version = "1.0.0"
    rows: Final = ("n_1", "n_2", "h_1", "h_2", "P_1", "P_2")
    #: ADR 0065 D8 (sheet §4.10's splitter row).
    reactivation: Final = {"outlet": {"kind": "copy_inlet", "inlet": "inlet"}}

    def __init__(self, fraction: float) -> None:
        self.fraction = fraction

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        decl = _declaration(binding, (self.model_id, self.version), self.rows, ())
        return dataclasses.replace(decl, parameters=(owned(binding.instance, "p", "fraction"),))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        i = ids(wiring.material["inlet"][0])
        one, two = (ids(c) for c in wiring.material["outlet"])
        (fraction,) = decl.parameters

        def n_1(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
            return x[one["n"]] - p[fraction] * x[i["n"]]

        def n_2(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
            return x[one["n"]] + x[two["n"]] - x[i["n"]]

        def copy(branch: Mapping[str, str], field: str) -> Any:
            def build(x: X, o: X, p: Mapping[str, float], al: Any) -> Expr:
                return x[branch[field]] - x[i[field]]

            return build

        builders = {
            "n_1": (n_1, "molar_flow"),
            "n_2": (n_2, "molar_flow"),
            "h_1": (copy(one, "h"), "specific_enthalpy"),
            "h_2": (copy(two, "h"), "specific_enthalpy"),
            "P_1": (copy(one, "P"), "pressure"),
            "P_2": (copy(two, "P"), "pressure"),
        }
        return ContributionV2(
            rows=tuple(
                algebraic_row(r, builders[r][0], builders[r][1], DIMENSIONS[builders[r][1]])
                for r in self.rows
            ),
            parameters=((fraction, self.fraction),),
        )


def unit(
    model: Any,
    instance: str,
    ports: Mapping[str, Sequence[ConnectionLayout]],
    inlets: Sequence[str],
    outlets: Sequence[str],
) -> UnitToCompile:
    """One probe instance wired to `ports`; `inlets`, `outlets` in connection order."""
    binding = UnitBinding(
        instance,
        {},
        {
            p: tuple(
                BoundConnection(c.connection, c.definition_sha256, carried_index(c)) for c in found
            )
            for p, found in ports.items()
        },
        {"main": "m" * 64},
        "steady",
    )
    wiring = WiringV2({p: tuple(found) for p, found in ports.items()}, {})
    return UnitToCompile(model, binding, wiring, tuple(inlets), tuple(outlets))


def pin(target: str, kind: str, value: float) -> SpecificationRow:
    """A `fixed` specification on `target`, its id the target's own (`~` and `@` dropped)."""
    name = "".join(ch if ch.isalnum() else "_" for ch in target)
    return SpecificationRow(f"spec_{name}", target, kind, value, DIMENSIONS[kind])


def compiled_of(
    units: Sequence[UnitToCompile],
    connections: Sequence[ConnectionLayout],
    specifications: Sequence[SpecificationRow],
    state: Mapping[str, float] | None = None,
) -> CompiledUnitsV2:
    return compile_units(
        units,
        connections,
        material(),
        {},
        configuration_sha256=CONFIGURATION,
        data_lock_sha256=DATA_LOCK,
        state=state,
        specifications=specifications,
    )


def problem_of(
    units: Sequence[UnitToCompile],
    connections: Sequence[ConnectionLayout],
    specifications: Sequence[SpecificationRow],
) -> V2Problem:
    """The v2 route's problem (`V2Problem`) over the probes, compiled as the route compiles
    (no state: every form `absent` at compile)."""
    compiled = compiled_of(units, connections, specifications)
    kinds = {c.variable_id(s): s.quantity_kind for c in connections for s in c.slots}
    forms = {}
    for found in units:
        contribution = found.model.contribute(
            found.model.declare(found.binding), found.wiring, None, "steady"
        )
        kinds.update((v.vid, v.quantity_kind) for v in contribution.owned_variables)
        forms.update(((found.binding.instance, f.id), f) for f in contribution.forms)
    topology = _Topology(
        {c.connection: c for c in connections},
        tuple(units),
        (),
        forms,
        kinds,
        tuple(specifications),
    )
    return V2Problem(compiled, material(), topology, POLICY)


def run(problem: V2Problem, start: Mapping[str, float]) -> ContractResult:
    x0 = np.array([start.get(v, 0.0) for v in problem.variable_ids], dtype=np.float64)
    problem._x = (
        x0  # the pattern's state; the route's points set it (`point_inputs`), no probe has one
    )
    return solve(problem, x0, POLICY, trace=Trace())


def mixer_flowsheet(
    n_a: float,
    n_b: float,
    pins: Sequence[tuple[str, str, float]] = (("q", "heat_rate", 0.0),),
    form: bool = True,
    h_a: float = 2.9e6,
) -> tuple[list[UnitToCompile], list[ConnectionLayout], list[SpecificationRow]]:
    """`M1` (`ProbeMixer`) fed by boundary connections `A`, `B` (amounts `n_a`, `n_b`, h `h_a`
    and 1.1e6 J/kg, P 2e5 Pa, pinned) into `S`; `pins` adds specifications by (field of `S` or
    `q`, kind, value); `form` false declares no form (E-F6-9's mutation). `h_a` 2.9e6 J/kg lies
    outside IAPWS-95's T box on `ELEMENTAL-ref-v1`: a case that evaluates a point on A passes
    a physical value (F6-W4b3d's C3)."""
    a, b, s = connection("A"), connection("B"), connection("S")
    mixer = unit(ProbeMixer(form), "M1", {"inlet": [a, b], "outlet": [s]}, ["A", "B"], ["S"])
    specs = [
        pin(ids(a)["n"], "molar_flow", n_a),
        pin(ids(a)["h"], "specific_enthalpy", h_a),
        pin(ids(a)["P"], "pressure", 2.0e5),
        pin(ids(b)["n"], "molar_flow", n_b),
        pin(ids(b)["h"], "specific_enthalpy", 1.1e6),
        pin(ids(b)["P"], "pressure", 2.0e5),
    ]
    for field, kind, value in pins:
        target = owned("M1", "x", "q") if field == "q" else ids(s)[field]
        specs.append(pin(target, kind, value))
    return [mixer], [a, b, s], specs


def splitter_flowsheet(
    fraction: float,
) -> tuple[list[UnitToCompile], list[ConnectionLayout], list[SpecificationRow]]:
    """`SP` (`ProbeSplitter`) fed by a boundary connection `I` (1 mol/s, h 2.9e6 J/kg, P 2e5 Pa,
    pinned) into the branches `O1` (the fraction) and `O2`."""
    i, one, two = connection("I"), connection("O1"), connection("O2")
    splitter = unit(
        ProbeSplitter(fraction), "SP", {"inlet": [i], "outlet": [one, two]}, ["I"], ["O1", "O2"]
    )
    inlet = ids(i)
    specs = [
        pin(inlet["n"], "molar_flow", 1.0),
        pin(inlet["h"], "specific_enthalpy", 2.9e6),
        pin(inlet["P"], "pressure", 2.0e5),
    ]
    return [splitter], [i, one, two], specs
