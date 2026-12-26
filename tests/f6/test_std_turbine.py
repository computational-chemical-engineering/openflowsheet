"""SL-15 (F6-S2; ruling `docs/derivations/F6-S1-rulings.md` §4, §6, §8 G3 (b) to (f)): FB-04 on
`std.feed`, `std.turbine`, `std.sink`, compiled by the v2 compiler and solved through
`phase/contract.py` (D-S2; no certificate yet, SL-17).

The revision is `benchmarks/f5/fb04/revision.json` (instance parameters T, P, P_out, η; one
`fixed` specification on the feed outlet's n[H2O]). Every point is an `equilibrium` point
(candidates the method's, ADR 0064 D4). `Fb04Problem` is the contract's `CompiledProblem` over the
CasADi backend of the compiled spec (a test adapter; SL-17's `v2_compiled_run.py` owns the real
one). Judged against the 50-digit `benchmarks/f5/fb04/reference.json` (an independent code path,
`s05_reference.py --fb04`): outlet β within 1e-10, ĥ_O within 1e-5 J/kg, T within 3e-9 K, W
within 1e-9 relative and W < 0. Run with `-s` for the numbers.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import scipy.sparse as sp
from probe_units import M_H2O, connection, material

from openflowsheet.application.v2_compiled_run import carried_index
from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compile.spec import DomainError
from openflowsheet.compile.structure_v2 import configuration_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.model import MaterialModel
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3
from openflowsheet.phase.contract import PHASE_SET, ZERO_FLOW_FORM, ContractResult, solve
from openflowsheet.revision_v2 import parse
from openflowsheet.std.feed import Feed
from openflowsheet.std.machines import Turbine
from openflowsheet.std.sink import Sink
from openflowsheet.units_v2.binding import specification_rows
from openflowsheet.units_v2.compile import (
    CompiledUnitsV2,
    PointOpening,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.types import BoundConnection, StatePointRequest, UnitBinding, WiringV2

ROOT: Final = Path(__file__).resolve().parents[2]
REVISION: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
)
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8")
)
EQUILIBRIUM: Final = PointOpening(
    ("VAPOR", "LIQUID"), frozenset({"VAPOR", "LIQUID"}), "equilibrium"
)
POINTS: Final = ("feed#feed", "turbine#in", "turbine#isen")
N_S1, H_S1, P_S1 = "S1@mixed~n[H2O]", "S1~h", "S1~P"
N_S2, H_S2, P_S2 = "S2@mixed~n[H2O]", "S2~h", "S2~P"
FEED_T, ISEN_S, WORK = "feed~x[feed_t]", "turbine~x[isen_s]", "turbine~W[work]"
#: Kind nominals (SYN-001 §9's registered ones; ĥ's = c_ref s_T, ADR 0063 D6; Ṡ's =
#: scales["heat_rate"] / scales["temperature"], ruling F6-S1 §6 item 6) and row tolerances.
NOMINAL: Final = {
    "molar_flow": 3.0,
    "specific_enthalpy": 2.0e5,
    "pressure": 1.0e5,
    "temperature": 100.0,
    "entropy_flow": 1.0e3,
    "heat_rate": 1.0e5,
    "power": 1.0e5,
}
TOLERANCE: Final = {
    "molar_flow": 1e-9,
    "pressure": 1e-6,
    "temperature": 1e-9,
    "entropy_flow": 1e-9,
    "heat_rate": 1e-6,
}
POLICY: Final = SolvePolicy(
    policy_id="F6-S2-fb04", residual_tolerances={}, scales={}, phase_contract=CONTRACT_V3
)


def _ref(*path: str) -> Decimal:
    node: Any = REF
    for key in path:
        node = node[key]
    return Decimal(node)


def _parameter(instance: str, name: str) -> float:
    (found,) = [i for i in REVISION["instances"] if i["id"] == instance]
    return float(found["parameters"][name]["value"])  # SI units in the revision


def _binding(instance: str, ports: dict[str, ConnectionLayout]) -> UnitBinding:
    return UnitBinding(
        instance,
        {},
        {
            p: (BoundConnection(c.connection, c.definition_sha256, carried_index(c)),)
            for p, c in ports.items()
        },
        {"main": "m" * 64},
        "steady",
    )


class _Mutated(Turbine):
    """G3 (e): `isen`'s P from the inlet port, the dead turbine FB04.A5 warns about."""

    def contribute(self, decl: Any, wiring: WiringV2, material: Any, mode: str) -> Any:
        found = super().contribute(decl, wiring, material, mode)
        points = tuple(
            StatePointRequest(
                r.id, r.side, r.amounts, r.spec, r.outputs, inputs=(r.inputs[0], ("port", "inlet"))
            )
            if r.id == "isen" and r.inputs is not None
            else r
            for r in found.state_points
        )
        return type(found)(found.rows, found.owned_variables, found.parameters, points, found.forms)


def compiled_fb04(turbine: type[Turbine] = Turbine) -> tuple[CompiledUnitsV2, MaterialModel]:
    rows, refusals = specification_rows(parse(REVISION))
    assert refusals == ()
    s1, s2 = connection("S1"), connection("S2")
    model = material()
    units = [
        UnitToCompile(
            Feed(_parameter("feed", "t_spec"), _parameter("feed", "p_spec")),
            _binding("feed", {"outlet": s1}),
            WiringV2({"outlet": (s1,)}, {}),
        ),
        UnitToCompile(
            turbine(_parameter("turbine", "p_spec"), _parameter("turbine", "eta")),
            _binding("turbine", {"inlet": s1, "outlet": s2}),
            WiringV2({"inlet": (s1,), "outlet": (s2,)}, {}),
        ),
        UnitToCompile(Sink(), _binding("sink", {"inlet": s2}), WiringV2({"inlet": (s2,)}, {})),
    ]
    compiled = compile_units(
        units,
        [s1, s2],
        model,
        dict.fromkeys(POINTS, EQUILIBRIUM),
        configuration_sha256=configuration_sha256(REVISION),
        data_lock_sha256="a" * 64,
        specifications=rows,
    )
    return compiled, model


class Fb04Problem:
    """`phase.contract.CompiledProblem` over the compiled spec's CasADi backend (module
    docstring). `pattern` is the backend-declared structural pattern (each point's block dense,
    so it is the same at every opening)."""

    def __init__(self, compiled: CompiledUnitsV2, model: MaterialModel) -> None:
        self.compiled = compiled
        self.model = model
        self.backend = compile_problem(compiled.spec)
        meta = self.backend.metadata
        self.context = EvaluationContext(meta.model_version, meta.constants_sha256)
        self.variable_ids = compiled.spec.variable_ids
        self.row_ids = compiled.spec.equation_ids
        kinds = {
            N_S1: "molar_flow", H_S1: "specific_enthalpy", P_S1: "pressure",
            N_S2: "molar_flow", H_S2: "specific_enthalpy", P_S2: "pressure",
            FEED_T: "temperature", ISEN_S: "entropy_flow", WORK: "power",
        }  # fmt: skip
        row_kinds = {rid: compiled.rows[rid].quantity_kind for rid in self.row_ids}
        self.scaling = Scaling(
            column={v: NOMINAL[kinds[v]] for v in self.variable_ids},
            row={r: NOMINAL[k] for r, k in row_kinds.items()},
        )
        self.row_tolerance = {r: TOLERANCE[k] for r, k in row_kinds.items()}
        self.lower_bounds = {N_S1: 0.0, N_S2: 0.0}
        self.coordinates = tuple((PHASE_SET, p) for p in compiled.points) + tuple(
            (ZERO_FLOW_FORM, f"{i}:{f}") for i, f in compiled.forms
        )
        self._triggers = {
            "feed:feed_dormant": (N_S1,),
            "turbine:machine_dormant": (N_S1,),
        }
        self._x: npt.NDArray[np.float64] | None = None

    def _at(self, vid: str, x: npt.NDArray[np.float64]) -> float:
        return float(x[self.variable_ids.index(vid)])

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        self._x = np.array(x, dtype=np.float64)
        bound = self.compiled.points[point_id]
        return tuple(self._at(v, x) for v in (*bound.amounts, *bound.spec_inputs))

    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str:
        dormant = all(self._at(v, x) == 0.0 for v in self._triggers[instance])
        return "present" if dormant else "absent"

    def reopen(
        self, x: npt.NDArray[np.float64], present: frozenset[str]
    ) -> npt.NDArray[np.float64]:
        del present  # no label rows: nothing is ever released (F6-W4b3b ruling R1)
        return x

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        found = self.backend.residual(np.asarray(x, dtype=np.float64), self.context)
        if found.status != "ok":
            raise DomainError(found.message or found.status)
        assert found.values is not None
        return tuple(float(v) for v in found.values)

    def _csc(self, x: npt.NDArray[np.float64]) -> Any:
        found = self.backend.jacobian(np.asarray(x, dtype=np.float64), self.context)
        if found.status != "ok":
            raise DomainError(found.message or found.status)
        return found

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        found = self._csc(x)
        shape = (len(found.row_ids), len(found.col_ids))
        return sp.csc_matrix((found.data, found.indices, found.indptr), shape=shape)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        assert self._x is not None
        found = self._csc(self._x)
        return tuple(
            (found.row_ids[found.indices[at]], found.col_ids[col])
            for col in range(len(found.col_ids))
            for at in range(found.indptr[col], found.indptr[col + 1])
        )


def _start(problem: Fb04Problem, p_out: float) -> npt.NDArray[np.float64]:
    """Upstream propagation from the units' `initialize`: S1 the feed's state (n from the
    specification, ĥ from the feed point at (t_spec, p_spec)); S2 = S1 except P = `p_out`; W = 0;
    x[feed_t] = t_spec and x[isen_s] = Ṡ(in) from `initialize`."""
    model = problem.model
    n, t, p = 100.0, _parameter("feed", "t_spec"), _parameter("feed", "p_spec")
    model.open("feed#feed", (n, t, p))
    assert model.signature("feed#feed") == ("VAPOR",)
    h = float(model.evaluate("feed#feed", (n, t, p)).values[0]) / M_H2O  # VAPOR.h, J/mol
    feed_decl = problem.compiled.declarations[0]
    turbine_decl = problem.compiled.declarations[1]
    seeds = dict(Feed(t, p).initialize(feed_decl, {}, model))
    seeds.update(Turbine(0.0, 0.0).initialize(turbine_decl, {"inlet": [(n, h, p)]}, model))
    values = {N_S1: n, H_S1: h, P_S1: p, N_S2: n, H_S2: h, P_S2: p_out, WORK: 0.0, **seeds}
    return np.array([values[v] for v in problem.variable_ids], dtype=np.float64)


def _solve(problem: Fb04Problem, p_out: float) -> ContractResult:
    return solve(problem, _start(problem, p_out), POLICY, trace=Trace())


def _state(x: npt.NDArray[np.float64], problem: Fb04Problem) -> dict[str, float]:
    return {v: float(x[i]) for i, v in enumerate(problem.variable_ids)}


def _report(result: ContractResult) -> None:
    print()
    print(result.render())
    for record in result.attempts:
        print(f"  {record.render()}")


# -- G3 (b): the compile ---------------------------------------------------------------------------


def test_g3_b_fb04_compiles_to_nine_variables_and_nine_rows() -> None:
    compiled, model = compiled_fb04()
    spec = compiled.spec
    print(f"\nFB-04 variables {spec.variable_ids}\n rows {spec.equation_ids}")
    assert spec.variable_ids == (N_S1, H_S1, P_S1, N_S2, H_S2, P_S2, FEED_T, ISEN_S, WORK)
    assert spec.equation_ids == (
        "feed.feed_p",
        "feed.feed_h",
        "feed.tie_feed_t",
        "turbine.mole[H2O]",  # F5-WO2a: named by the carried index (was `mole`)
        "turbine.mch_p",
        "turbine.mch_energy",
        "turbine.mch_work",
        "turbine.tie_isen_s",
        "n_feed#spec",
    )
    assert spec.parameter_ids == (
        "feed~p[t_spec]",
        "feed~p[p_spec]",
        "turbine~p[p_spec]",
        "turbine~p[eta]",
        "n_feed~p",
    )
    assert [spec.parameters[p] for p in spec.parameter_ids] == [623.15, 3.0e6, 7.5e4, 0.85, 100.0]
    assert tuple(compiled.points) == POINTS
    isen = compiled.points["turbine#isen"]
    assert (*isen.amounts, *isen.spec_inputs) == (N_S1, ISEN_S, P_S2)
    inputs = model.block_inputs()
    (block,) = inputs.values()
    assert block == (N_S1, FEED_T, P_S1, N_S1, H_S1, P_S1, N_S1, ISEN_S, P_S2)
    print(f" signature {compiled.signature}")


# -- the derived outlet state (the stream point, sheet C7; SL-17's verifier owns the real one) ----


def _stream_point(n: float, h: float, p: float) -> tuple[float, float, tuple[str, ...]]:
    """(T, β_V, signature) of a PH point at (n, ĥ, P) on a fresh composition."""
    from compose_support import SUBSTREAM  # type: ignore[import-not-found]

    from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs

    model = material()
    model.state_point(
        "out",
        StateInputs((("n",),), ("h", "P")),
        (("h", "specific_enthalpy"), ("P", "pressure")),
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("T",)),
    )
    model.open("out", (n, h, p))
    found = model.evaluate("out", (n, h, p))
    signature = model.signature("out") or ()
    return float(found.values[0]), float(found.values[1]) / n, signature


def _judge(result: ContractResult, problem: Fb04Problem) -> dict[str, float]:
    """The solved outlet against FB-04's reference; the deviations, printed."""
    at = _state(result.x, problem)
    t, beta, signature = _stream_point(at[N_S2], at[H_S2], at[P_S2])
    w = at[WORK]
    found = {
        "beta": abs(float(Decimal(beta) - _ref("outlet", "beta_VAPOR"))),
        "h": abs(float(Decimal(at[H_S2]) - _ref("outlet", "h_mass_elemental"))),
        "T": abs(float(Decimal(t) - _ref("outlet", "T"))),
        "W_rel": abs(float((Decimal(w) - _ref("W")) / _ref("W"))),
    }
    print(
        f"  outlet: beta {beta!r} h {at[H_S2]!r} J/kg T {t!r} K W {w!r} W, signature "
        f"{signature}; |d| beta {found['beta']:.3e} h {found['h']:.3e} T {found['T']:.3e} "
        f"W_rel {found['W_rel']:.3e}"
    )
    assert signature == ("VAPOR", "LIQUID")
    return found


# -- acceptance 1 (G3 (d)): solved against the reference ------------------------------------------


def test_g3_d_fb04_solves_to_the_reference() -> None:
    problem = Fb04Problem(*compiled_fb04())
    result = _solve(problem, _parameter("turbine", "p_spec"))
    _report(result)
    assert result.outcome == "CONVERGED", result.message
    found = _judge(result, problem)
    assert found["beta"] <= 1e-10
    assert found["h"] <= 1e-5
    assert found["T"] <= 3e-9
    assert found["W_rel"] <= 1e-9
    assert result.x[problem.variable_ids.index(WORK)] < 0.0
    assert result.attempts[-1].signature[2] == (PHASE_SET, "turbine#isen", "VAPOR+LIQUID")
    n = result.x[problem.variable_ids.index(N_S1)]
    assert abs(n - 100.0) <= 1e-12 * 100.0  # G4: the specification row


# -- acceptance 3 (G3 (f), S-3): the perturbed start P_O = P_I -------------------------------------


def test_g3_f_s3_the_perturbed_start_reopens_and_solves() -> None:
    problem = Fb04Problem(*compiled_fb04())
    result = _solve(problem, _parameter("feed", "p_spec"))
    _report(result)
    print(f"  attempts {len(result.attempts)}")
    assert result.outcome == "CONVERGED", result.message
    first, last = result.attempts[0], result.attempts[-1]
    assert first.signature[2] == (PHASE_SET, "turbine#isen", "VAPOR")
    assert last.signature[2] == (PHASE_SET, "turbine#isen", "VAPOR+LIQUID")
    assert len(result.attempts) >= 2
    found = _judge(result, problem)
    # S-3: final ĥ within τ_E/ṁ and β within 1e-10 of S-2's (here: of the reference S-2 meets)
    tau_e = float(_ref("tau_E_turbine"))
    assert found["h"] <= tau_e / float(_ref("mdot"))
    assert found["beta"] <= 1e-10
    reference = _solve(Fb04Problem(*compiled_fb04()), _parameter("turbine", "p_spec"))
    at, base = _state(result.x, problem), _state(reference.x, problem)
    print(
        f"  vs the unperturbed solve: |d h| {abs(at[H_S2] - base[H_S2]):.3e} J/kg, "
        f"|d W| {abs(at[WORK] - base[WORK]):.3e} W"
    )
    assert abs(at[H_S2] - base[H_S2]) <= tau_e / float(_ref("mdot"))


# -- G3 (c): every row at the registered closed-form state ----------------------------------------


def _closed_form() -> tuple[dict[str, float], dict[str, Decimal]]:
    n, mdot = Decimal(100), _ref("mdot")
    s_in = n * (_ref("inlet", "s_native_molar") + _ref("shift", "Delta_s_molar"))
    h_i, h_o, w = _ref("inlet", "h_mass_elemental"), _ref("outlet", "h_mass_elemental"), _ref("W")
    h_isen = mdot * _ref("isen", "h_mass_elemental")
    eta = Decimal("0.85")
    state = {
        N_S1: 100.0, H_S1: float(h_i), P_S1: 3.0e6, N_S2: 100.0, H_S2: float(h_o),
        P_S2: 7.5e4, FEED_T: 623.15, ISEN_S: float(s_in), WORK: float(w),
    }  # fmt: skip
    terms = {
        "feed.feed_p": Decimal("3.0e6"),
        "feed.feed_h": mdot * abs(h_i),
        "feed.tie_feed_t": Decimal("623.15"),
        "turbine.mole[H2O]": n,
        "turbine.mch_p": Decimal("7.5e4"),
        "turbine.mch_energy": max(abs(w), mdot * abs(h_i), mdot * abs(h_o)),
        "turbine.mch_work": max(abs(w), eta * abs(h_isen), eta * mdot * abs(h_i)),
        "turbine.tie_isen_s": abs(s_in),
        "n_feed#spec": n,
    }
    return state, terms


def test_g3_c_every_row_at_the_closed_form_state() -> None:
    problem = Fb04Problem(*compiled_fb04())
    state, terms = _closed_form()
    x = np.array([state[v] for v in problem.variable_ids], dtype=np.float64)
    for point in POINTS:
        problem.model.open(point, problem.point_inputs(point, x))
    assert problem.model.signature("turbine#isen") == ("VAPOR", "LIQUID")
    residual = problem.residual(x)
    print()
    worst = 0.0
    for row, r in zip(problem.row_ids, residual, strict=True):
        ratio = abs(r) / float(terms[row])
        worst = max(worst, ratio)
        print(f"  {row}: r {r!r}, |r|/max|term| {ratio:.3e}")
    print(f"  worst {worst:.3e} (class R: 1e-12)")
    assert worst <= 1e-12


# -- G3 (e): the mutation, isen at the inlet pressure ----------------------------------------------


def test_g3_e_the_isentrope_through_the_inlet_gives_no_work_and_fails_a4() -> None:
    problem = Fb04Problem(*compiled_fb04(_Mutated))
    isen = problem.compiled.points["turbine#isen"]
    assert isen.spec_inputs == (ISEN_S, P_S1)
    result = _solve(problem, _parameter("turbine", "p_spec"))
    _report(result)
    assert result.outcome == "CONVERGED", result.message
    at = _state(result.x, problem)
    tau_e = float(_ref("tau_E_turbine"))
    print(f"  mutated W {at[WORK]!r} W (tau_E {tau_e:.3e} W)")
    assert abs(at[WORK]) <= tau_e  # W = 0 within (S)
    assert abs(float((Decimal(at[WORK]) - _ref("W")) / _ref("W"))) > 1e-9  # A4 fails
