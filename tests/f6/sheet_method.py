"""The sheet method of `docs/derivations/F6-std-seed.md` §2 (`test.syn001-elemental`), test-only
(F6-W5b1, DECISION F6-W5b1-1), and its closed forms.

ADR 0063 composes no SYN-001 method (finding A4-a of the rulings), so the method is built as
`routed_support.mg_ll` builds MG-LL: X08's SYN-001 face (`tests/f5/x08_methods.syn001()`: MG's
form with A = 0, SYN-001's constants, ideal-gas datum h = s = 0 at (T°, P°), T° the double
nearest 298.15 K) as a `NativeProvider` over X08's three-component lock, its records' molar
masses replaced by M = 0.1 kg/mol (records A, B, C; no formation data, anchor `ig`). The lock's
component ids W, H, HO stand for SYN-001's A, B, C (in that order), and the face names them so
(`syn001()`'s constants on the lock's ids; the verifier's phase check at C > 1 matches the face's
components with the method's by name, DECISION F6-W5b1c-1). No registry entry, no served
digest. The face states §2's potentials with §2's shifts already applied (h_c^V = c_p (T − T°),
h_c^L = c_p (T − T°) − L_c + v (P − P_r)), which in exact arithmetic is SYN-001's native potential
plus the shift Δ_c = −(c_p (T° − T_r) + L_c); the rounding is the face's, within class (R).

Closed forms (exact arithmetic, `decimal` at 50 digits), per mole; ĥ = Ḣ / ṁ with ṁ = M Σ n:

    h_c^V = c_p (T − T°)                          s_c^V = c_p ln(T/T°) − R ln(P/P°) − R ln y_c
    h_c^L = c_p (T − T°) − L_c + v (P − P_r)      s_c^L = c_p ln(T/T°) − L_c/T_b,c − R ln x_c
    K_c   = (P_r/P) exp[(L_c/R)(1/T_b,c − 1/T) + v (P − P_r)/(R T)]

and a two-phase state's split by Rachford-Rice on those K (bisection in `decimal`).
"""

from __future__ import annotations

import dataclasses
import math
import sys
from collections.abc import Mapping, Sequence
from decimal import Decimal, getcontext
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / "f4"), str(ROOT / "tests"), str(ROOT / "tests" / "f5")]

from compose_support import SUBSTREAM, method  # type: ignore[import-not-found]  # noqa: E402
from material_support import ELEMENTAL, POLICY  # type: ignore[import-not-found]  # noqa: E402
from test_x08_lock import x08_lock  # type: ignore[import-not-found]  # noqa: E402
from x08_methods import ActivityMethod, syn001  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2Problem,
    _claimed,
    _label_scales,
    _phase_report,
    _signal_kinds,
    _Topology,
    carried_index,
)
from openflowsheet.application.v2_controllers import saturated_rows, signal_ports  # noqa: E402
from openflowsheet.application.v2_fresh_compile import routed_enthalpy  # noqa: E402
from openflowsheet.application.v2_run_report import _declared_spec  # noqa: E402
from openflowsheet.compile.casadi_backend import compile_problem  # noqa: E402
from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.model import Composition, MaterialModel  # noqa: E402
from openflowsheet.material.scales import (  # noqa: E402
    EnergyScales,
    energy_scales,
    energy_tolerance,
)
from openflowsheet.methods.description import PhaseModel  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.numerics.solve_record import Trace  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.contract import ContractResult, solve  # noqa: E402
from openflowsheet.std import dimension  # noqa: E402
from openflowsheet.std.pid import Pid  # noqa: E402
from openflowsheet.units import KIND_SI_UNITS, KINDS  # noqa: E402
from openflowsheet.units_v2 import reactivation  # noqa: E402
from openflowsheet.units_v2.compile import (  # noqa: E402
    CompiledUnitsV2,
    PointOpening,
    UnitToCompile,
    compile_units,
    material_spec,
)
from openflowsheet.units_v2.signals import SignalRow  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    BoundConnection,
    SpecificationRow,
    UnitBinding,
    WiringV2,
)
from openflowsheet.verify.v2_certificate import (  # noqa: E402
    Certified,
    FreshCompile,
    StreamSlots,
    UnitTerms,
    V2Evidence,
    certify,
)

getcontext().prec = 50

#: The lock's ids standing for SYN-001's A, B, C; M = 0.1 kg/mol each (sheet §2).
COMPONENTS: Final = ("W", "H", "HO")
M: Final = 0.1
DEFINITION_SHA: Final = "e" * 64
FACTS: Final = MaterialFacts(COMPONENTS, {c: ComponentFacts("mol", M) for c in COMPONENTS}, {})

#: SYN-001's constants (sheet §2) as exact decimals; T° the double nearest 298.15 K.
CP: Final = Decimal(100)
LATENT: Final = (Decimal(25000), Decimal(30000), Decimal(35000))
BOILING: Final = (Decimal(320), Decimal(360), Decimal(400))
V: Final = Decimal("1e-4")
R: Final = Decimal("8.31446261815324")  # the decimal string, as the generator
T_STD: Final = Decimal(298.15)
P_STD: Final = Decimal(100000)
P_R: Final = Decimal(100000)
M_D: Final = Decimal(M)  # the double, as the sheet's generator divides


class _SheetModel(MaterialModel):
    """The material model with M = 0.1 kg/mol for every component (sheet §2's records)."""

    def _masses(self, composition: Composition) -> tuple[float, ...]:
        return (M,) * len(COMPONENTS)


def _syn001(ids: tuple[str, ...]) -> ActivityMethod:
    """`x08_methods.syn001()` on the lock's component ids (the face reads no name)."""
    face = syn001()
    return ActivityMethod(
        ids, tuple(face._m), tuple(face._cp), tuple(face._l), tuple(face._tb), tuple(face._vl),
        face._a, face._pr, declares="composition_free_k",
    )  # fmt: skip


def fresh() -> tuple[MaterialModel, NativeProvider]:
    """A fresh composition of the sheet method and a material model over it (the verifier's
    `fresh_material`)."""
    lock = x08_lock(COMPONENTS)
    descriptor = method("cubic.pr-v1")
    pr = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(pr, NativeProvider)
    ids = pr.describe().components
    assert ids == COMPONENTS, ids
    face = _syn001(ids)
    description = dataclasses.replace(
        pr.describe_method(),
        fluid_model=face.fluid_model,
        phase_models=tuple(PhaseModel(phase, ids) for phase in face.phase_models),
    )
    provider = NativeProvider(face, pr.describe(), description)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return _SheetModel(lock, [composition], energy_scales(POLICY)), provider


def material() -> MaterialModel:
    return fresh()[0]


def connection(name: str) -> ConnectionLayout:
    """A `mat-v1` `h_mass` connection of one fluid substream `mixed` holding A, B, C."""
    instance = {
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": [
            {
                "id": SUBSTREAM,
                "kind": "fluid",
                "components": list(COMPONENTS),
                "conserved_basis": {"preset": "true"},
                "grids": [],
                "attributes": [],
            }
        ],
    }
    return draft_connection(ConnectionInput(name, "sheet", instance, DEFINITION_SHA), FACTS)


# -- closed forms -------------------------------------------------------------------------------


def _d(value: float) -> Decimal:
    return Decimal(value)


def h_component(phase: str, c: int, t: Decimal, p: Decimal) -> Decimal:
    """h_c^phase (J/mol)."""
    h = CP * (t - T_STD)
    if phase == "LIQUID":
        h = h - LATENT[c] + V * (p - P_R)
    return h


def s_component(phase: str, c: int, t: Decimal, p: Decimal, fraction: Decimal) -> Decimal:
    """s_c^phase at mole fraction `fraction` (J/(mol K))."""
    s = CP * (t / T_STD).ln() - R * fraction.ln()
    if phase == "VAPOR":
        return s - R * (p / P_STD).ln()
    return s - LATENT[c] / BOILING[c]


def k_value(c: int, t: Decimal, p: Decimal) -> Decimal:
    exponent = (LATENT[c] / R) * (1 / BOILING[c] - 1 / t) + V * (p - P_R) / (R * t)
    return (P_R / p) * exponent.exp()


@dataclasses.dataclass(frozen=True)
class ClosedState:
    """A closed-form state: per-phase amounts (mol/s) and the mixture's ĥ (J/kg), ŝ (J/(kg K)),
    β (the vapour's share of the amount)."""

    amounts: dict[str, tuple[Decimal, ...]]
    h: Decimal
    s: Decimal
    beta: Decimal


def split(n: Sequence[float], t: float, p: float) -> dict[str, tuple[Decimal, ...]]:
    """The phase amounts at (n, T, P): Rachford-Rice on the closed-form K (a one-phase state
    when the root lies outside [0, 1])."""
    td, pd = _d(t), _d(p)
    z = [_d(v) for v in n]
    total = sum(z)
    k = [k_value(c, td, pd) for c in range(len(z))]

    def rr(beta: Decimal) -> Decimal:
        terms = zip(z, k, strict=True)
        return sum((zc / total) * (kc - 1) / (1 + beta * (kc - 1)) for zc, kc in terms)

    if rr(Decimal(0)) <= 0:
        return {"LIQUID": tuple(z)}
    if rr(Decimal(1)) >= 0:
        return {"VAPOR": tuple(z)}
    lo, hi = Decimal(0), Decimal(1)
    for _ in range(200):
        mid = (lo + hi) / 2
        if rr(mid) > 0:
            lo = mid
        else:
            hi = mid
    beta = (lo + hi) / 2
    liquid = tuple(zc / (1 + beta * (kc - 1)) * (1 - beta) for zc, kc in zip(z, k, strict=True))
    vapour = tuple(zc - lc for zc, lc in zip(z, liquid, strict=True))
    return {"VAPOR": vapour, "LIQUID": liquid}


def closed_state(n: Sequence[float], t: float, p: float) -> ClosedState:
    """ĥ, ŝ and β of (n, T, P) by the closed forms."""
    td, pd = _d(t), _d(p)
    phases = split(n, t, p)
    enthalpy, entropy = Decimal(0), Decimal(0)
    for phase, amounts in phases.items():
        held = sum(amounts)
        for c, amount in enumerate(amounts):
            if amount == 0:
                continue
            enthalpy += amount * h_component(phase, c, td, pd)
            entropy += amount * s_component(phase, c, td, pd, amount / held)
    total = sum(_d(v) for v in n)
    mass = M_D * total
    beta = sum(phases.get("VAPOR", (Decimal(0),))) / total
    return ClosedState(phases, enthalpy / mass, entropy / mass, beta)


# -- flowsheets on the sheet method (the v2 route's problem and certificate, by hand) -----------
#
# The route (`application/v2_compiled_run.run_v2_compiled`) refuses C > 1
# (`flash:multicomponent`, F5-WO2) and composes its method from a revision; here the problem,
# the solve and the certificate are the route's own objects (`V2Problem`, `contract.solve`,
# `v2_certificate.certify`), assembled as the route assembles them, on the sheet method.

#: F6-compiled-v1 with a residual tolerance for `specific_enthalpy` (the copy and label rows'
#: kind on `mat-v1`; finding F6-W4b1-F2), as `probe_forms.POLICY`.
RUN_POLICY: Final = dataclasses.replace(
    F6_COMPILED_V1,
    policy_id="F6-W5b1-sheet",
    residual_tolerances={
        **F6_COMPILED_V1.residual_tolerances,
        "specific_enthalpy": {"absolute": 1e-9, "relative": 1e-12, "scale": 1e6},
    },
)
CONFIGURATION: Final = "c" * 64
DATA_LOCK: Final = "a" * 64


def pin(target: str, kind: str, value: float) -> SpecificationRow:
    """A `fixed` specification on `target`, its id the target's own (`~` and `@` dropped)."""
    name = "".join(ch if ch.isalnum() else "_" for ch in target)
    return SpecificationRow(f"spec_{name}", target, kind, value, dimension(kind))


def ids(layout: ConnectionLayout) -> dict[str, Any]:
    """A connection's variable ids: `n` (the carried amounts, component order), `h`, `P`."""
    found: dict[str, Any] = {"n": []}
    for slot in layout.slots:
        if slot.field == "n":
            found["n"].append(layout.variable_id(slot))
        else:
            found[slot.field] = layout.variable_id(slot)
    found["n"] = tuple(found["n"])
    return found


def pins(layout: ConnectionLayout, n: Sequence[float]) -> list[SpecificationRow]:
    """FEED-n's `fixed` specifications on `layout`'s amounts."""
    return [pin(v, "molar_flow", a) for v, a in zip(ids(layout)["n"], n, strict=True)]


def _signal(name: str, source: Any, sink: Any, kind: str) -> dict[str, Any]:
    """A signal connection as a revision writes it."""
    ends = {"from": source, "to": sink}
    return {
        "id": name, "kind": "signal", **ends, "definition": "signal-v1", "quantity_kind": kind,
    }  # fmt: skip


@dataclasses.dataclass
class Sheet:
    """A flowsheet: its units (with their `UnitTerms`), connections and specifications."""

    units: list[tuple[UnitToCompile, UnitTerms]] = dataclasses.field(default_factory=list)
    connections: dict[str, ConnectionLayout] = dataclasses.field(default_factory=dict)
    specifications: list[SpecificationRow] = dataclasses.field(default_factory=list)
    #: ADR 0065 D10's signal connections (`loop`): as a revision writes them, and lowered.
    signal_documents: list[dict[str, Any]] = dataclasses.field(default_factory=list)
    signals: list[SignalRow] = dataclasses.field(default_factory=list)

    def connection(self, name: str) -> ConnectionLayout:
        return self.connections.setdefault(name, connection(name))

    def add(
        self,
        model: Any,
        instance: str,
        ports: Mapping[str, Sequence[str]],
        parameters: Mapping[str, float] | None = None,
    ) -> None:
        """`model` as `instance`, `ports` naming connections (created on first use); a port
        named `inlet*` holds inlets, any other material port outlets."""
        layouts = {p: [self.connection(c) for c in found] for p, found in ports.items()}
        inlets = tuple(c for p, found in ports.items() if p.startswith("inlet") for c in found)
        outlets = tuple(c for p, found in ports.items() if not p.startswith("inlet") for c in found)
        binding = UnitBinding(
            instance,
            {},
            {
                p: tuple(
                    BoundConnection(c.connection, c.definition_sha256, carried_index(c))
                    for c in found
                )
                for p, found in layouts.items()
            },
            {"main": "m" * 64},
            "steady",
        )
        wiring = WiringV2({p: tuple(found) for p, found in layouts.items()}, {})
        owned = model.contribute(model.declare(binding), wiring, None, "steady").owned_variables
        terms = UnitTerms(
            instance,
            model.model_id,
            inlets,
            outlets,
            tuple(v.vid for v in owned if v.role == "work"),
            tuple(v.vid for v in owned if v.role == "duty"),
            dict(parameters or {}),
        )
        self.units.append((UnitToCompile(model, binding, wiring, inlets, outlets), terms))

    def loop(self, instance: str, stream: str, sink: SpecificationRow, **limits: Any) -> None:
        """A `std.pid` `instance` (gain 1, law `pi`; `limits` its `sp`, `out_min`, `out_max` and
        `action`): `pv` the signal `<instance>_pv` from a probe of `stream`'s derived T, `out` the
        signal `<instance>_out` into the specification `sink`, added here. The bindings are the
        route's (`signal_ports`); the lowered rows are `units_v2.binding.signal_rows`'."""
        pv, out = f"{instance}_pv", f"{instance}_out"
        probe = {"derived": "T", "version": "1.0.0", "stream": stream}
        documents = [
            _signal(pv, {"probe": probe}, {"instance": instance, "port": "pv"}, "temperature"),
            _signal(
                out, {"instance": instance, "port": "out"}, {"specification": sink.id}, sink.kind
            ),
        ]
        k = tuple(KINDS["temperature"])
        probed = SpecificationRow(pv, f"{pv}~x[T]", "temperature", 0.0, k, ("T", stream))
        self.signals += [
            SignalRow(pv, "temperature", k, probed, None),
            SignalRow(out, sink.kind, tuple(KINDS[sink.kind]), None, f"{sink.id}~p"),
        ]
        self.specifications.append(sink)
        self.signal_documents += documents
        ports = signal_ports({"connections": documents}, instance)
        model = Pid(law="pi", gain=1.0, **limits)
        binding = UnitBinding(instance, {}, ports.bound, {"main": "m" * 64}, "steady")
        terms = UnitTerms(
            instance,
            model.model_id,
            (),
            (),
            parameters={"gain": 1.0, **{n: v for n, v in limits.items() if n != "action"}},
            choices={"action": limits["action"], "law": "pi"},
        )
        wiring = WiringV2({}, ports.variables, ports.kinds)
        self.units.append((UnitToCompile(model, binding, wiring, (), ()), terms))

    def compile(self, fresh_pair: tuple[MaterialModel, NativeProvider]) -> CompiledUnitsV2:
        """Every point an `equilibrium` point on the method's phase models (the route's)."""
        model, provider = fresh_pair
        candidates = tuple(phase.phase for phase in provider.describe_method().phase_models)
        opening = PointOpening(candidates, frozenset(candidates), "equilibrium")
        points = {
            f"{u.binding.instance}#{p[0]}": opening
            for u, _ in self.units
            for p in u.model.declare(u.binding).state_points
        }
        return compile_units(
            [u for u, _ in self.units],
            list(self.connections.values()),
            model,
            points,
            configuration_sha256=CONFIGURATION,
            data_lock_sha256=DATA_LOCK,
            specifications=self.specifications,
            signals=self.signals,
        )

    def problem(self) -> V2Problem:
        pair = fresh()
        kinds = {
            c.variable_id(s): s.quantity_kind for c in self.connections.values() for s in c.slots
        }
        forms = {}
        for found, _ in self.units:
            contribution = found.model.contribute(
                found.model.declare(found.binding), found.wiring, None, "steady"
            )
            kinds.update((v.vid, v.quantity_kind) for v in contribution.owned_variables)
            forms.update(((found.binding.instance, f.id), f) for f in contribution.forms)
        # a derived specification's X input `<S>~x[X]` (sheet C3, `units_v2.compile`)
        kinds.update((s.target, s.kind) for s in self.specifications if s.derived is not None)
        kinds.update(_signal_kinds(self.signals))
        topology = _Topology(
            dict(self.connections),
            tuple(u for u, _ in self.units),
            tuple(t for _, t in self.units),
            forms,
            kinds,
            tuple(self.specifications),
            signals=tuple(self.signals),
        )
        return V2Problem(self.compile(pair), pair[0], topology, RUN_POLICY)


#: LINE07-X08 ruling 11's measured starts of a copy or label target's ĥ (J/kg): the bitwise
#: copy (sheet §5.2) and label (Q1.R4) hold from each, by the settle pass.
STARTS: Final = ("0.0", "-1e5", "1e6", "2.9e6", "1.5 h_I")


def start_h(at: str, h_in: float) -> float:
    """`STARTS`' ĥ `at` for an inlet at ĥ `h_in`."""
    return 1.5 * h_in if at == "1.5 h_I" else float(at)


def start(problem: V2Problem, values: Mapping[str, float]) -> npt.NDArray[np.float64]:
    """`values` by variable id (0 elsewhere), re-seeded as the route re-seeds its start."""
    x0 = np.array([values.get(v, 0.0) for v in problem.variable_ids], dtype=np.float64)
    problem._x = x0
    return problem.reactivate(x0, reactivation.labelled_at(problem, x0))


def solve_from(problem: V2Problem, x0: npt.NDArray[np.float64]) -> ContractResult:
    return solve(problem, x0, RUN_POLICY, trace=Trace())


def declarations(sheet: Sheet) -> list[dict[str, Any]]:
    """`sheet`'s specifications as a revision declares them (VR-3): each `SpecificationRow` in the
    kind's SI unit at its value, with the run policy's by-kind tolerance, so a hand case's
    `specification.<S>` row judges what its `residual.<S>#spec` row judges."""
    found = []
    for spec in sheet.specifications:
        target: dict[str, Any] = {"variable": spec.target}
        if spec.derived is not None:
            target = {"derived": spec.derived[0], "version": "1.0.0", "stream": spec.derived[1]}
        found.append(
            {
                "id": spec.id,
                "target": target,
                "kind": spec.kind,
                "unit": KIND_SI_UNITS[spec.kind],
                "value": spec.value,
                "tolerance": dict(RUN_POLICY.residual_tolerances[spec.kind]),
                "role": "fixed",
                "provenance": "tests/f6/sheet_method.py",
            }
        )
    return found


def evidence(sheet: Sheet, problem: V2Problem, result: ContractResult) -> V2Evidence:
    """The verifier's evidence of `result` (the route's, `run_v2_compiled`)."""
    compiled, model = problem.compiled, problem.model
    triggers = {key: f.trigger for key, f in problem.topology.forms.items()}
    enthalpy = routed_enthalpy(problem.topology.units)

    def fresh_compile(pair: tuple[MaterialModel, NativeProvider]) -> FreshCompile:
        again = sheet.compile(pair)
        return FreshCompile(again, compile_problem(again.spec), triggers, enthalpy)

    streams = tuple(
        StreamSlots(
            c.connection,
            COMPONENTS,
            ids(c)["n"],
            ids(c)["h"],
            ids(c)["P"],
            (M,) * len(COMPONENTS),
            SUBSTREAM,
        )
        for c in sheet.connections.values()
    )
    points = {
        pid: (
            material_spec(compiled.derived.get(pid) or _declared_spec(compiled, pid)),
            (*bound.amounts, *bound.spec_inputs),
        )
        for pid, bound in compiled.points.items()
    }
    label_tolerance, label_nominal = _label_scales(
        compiled, RUN_POLICY, saturated_rows([u for u, _ in sheet.units])
    )
    producers = {c: terms.instance for _, terms in sheet.units for c in terms.outlets}
    return V2Evidence(
        variable_ids=problem.variable_ids,
        x=tuple(float(v) for v in result.x),
        row_tolerance=problem.declared_tolerance,
        kind_tolerance=problem.kind_tolerance,
        row_nominal=problem.declared_nominal,
        column_nominal=problem.column_nominal,
        solver_model=model,
        points=points,
        units=tuple(t for _, t in sheet.units),
        streams=streams,
        energy=model_scales(),
        phase_report=_phase_report(problem, result),
        fresh_material=fresh,  # type: ignore[arg-type]
        fresh_compile=fresh_compile,  # type: ignore[arg-type]
        model_version=problem.backend.metadata.model_version,
        constants_sha256=problem.backend.metadata.constants_sha256,
        policy_id=RUN_POLICY.policy_id,
        outcome=result.outcome,
        claimed=_claimed(result),
        label_tolerance=label_tolerance,
        label_nominal=label_nominal,
        specifications=declarations(sheet),
        signals=tuple(sheet.signal_documents),
        # a sheet is no revision: its one method is the one its model is composed under
        property_methods={"default": model.composition(SUBSTREAM).method, "overrides": []},
        connections=[
            {
                "id": c,
                "kind": "material",
                "from": {"instance": producers.get(c, "a feed outside the sheet")},
            }
            for c in sheet.connections
        ],
    )


def certified(sheet: Sheet, problem: V2Problem, result: ContractResult) -> Certified:
    """D-S6's certificate of `result` (the route's evidence, `run_v2_compiled`)."""
    return certify(evidence(sheet, problem, result))


def model_scales() -> EnergyScales:
    return energy_scales(RUN_POLICY.as_document())


def tau_e(*streams: Sequence[float]) -> float:
    """τ_E (W) of a unit's balance over its streams' amounts (ADR 0065 D6, ṁ c_ref ΔT_ref per
    stream; `material.scales.energy_tolerance`)."""
    return energy_tolerance(model_scales(), mass_flows=[M * math.fsum(n) for n in streams])
