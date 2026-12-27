"""F5-S2b (LINE07-slice SL-13): the generalised attempt contract (`phase/contract.py`) and the C = 1
indicators (`phase/indicators.py`).

The hand-built problem is FB-04's isentropic reference as one EO block: unknowns (P_O, s_O, T_O,
n_V, n_L), rows P_O − P_spec, s_O − s_in and the PS point's T, VAPOR.n and LIQUID.n against their
unknowns; the point is `candidates: "method"` on `composed.iapws95-v1`. From P_O = P_in it opens
{VAPOR}; the Newton step towards P_out crosses saturation, the screen rejects it
`phase_update_required`, the wall closes the attempt and the restart reopens {VAPOR, LIQUID} by
adjacency, which converges to FB-04's 50-digit isentropic state (an independent reference, T 3e-9 K,
β 1e-10). Risk 3 (the signature-dependent Jacobian): the structural pattern is rebuilt per attempt
from the opened set, every Jacobian entry outside it is checked to be exactly zero, and the
iterations per attempt are printed (`pytest -s`). The indicator is held against the closed form
(g_absent − g_active)/RT from h − T s, and a second run whose trial lands inside the legacy band
shows the reopen flagged by the indicator rather than by a refusal.
"""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path
from typing import Final

import numpy as np
import numpy.typing as npt
import pytest
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compose_support import SUBSTREAM, legacy_lock, method  # noqa: E402
from material_support import model_of  # noqa: E402
from test_flash_c1 import P_IN, P_OUT, T_IN, M, N, _ref, _s_in_molar_elemental  # noqa: E402
from test_k03_schemas import errors_for  # noqa: E402

import openflowsheet.phase.contract as contract  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider, compose  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import SolvePolicy, Trace  # noqa: E402
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3  # noqa: E402
from openflowsheet.orchestrator.phase_contract import Candidate  # noqa: E402
from openflowsheet.phase import stability  # noqa: E402
from openflowsheet.phase.contract import (  # noqa: E402
    PHASE_SET,
    ZERO_FLOW_FORM,
    ContractRefusedError,
    ContractResult,
    Slot,
    adjacent,
    core_signature,
    select_restart,
    solve,
)
from openflowsheet.phase.indicators import indicators  # noqa: E402

WATER: Final = "composed.iapws95-v1"
VAPOR: Final = PhaseId("VAPOR", None, 1)
LIQUID: Final = PhaseId("LIQUID", None, 1)
POINT: Final = "isen"
INSTANCE: Final = "turbine:isentropic"
PS: Final = (("s", "specific_entropy"), ("P", "pressure"))
VARIABLES: Final = ("P_O", "s_O", "T_O", "nV_O", "nL_O")
ROWS: Final = ("r_P", "r_s", "r_T", "r_V", "r_L")
#: The point's outputs (mixture, then per phase in candidate order) and the unknown each closes.
OUTPUTS: Final = (("r_T", "T", "T_O"), ("r_V", "VAPOR.n", "nV_O"), ("r_L", "LIQUID.n", "nL_O"))
POLICY: Final = SolvePolicy(
    policy_id="F5-S2b-toy", residual_tolerances={}, scales={}, phase_contract=CONTRACT_V3
)
#: IAPWS-95's gas constant on the molar basis (R_s = 461.51805 J/(kg K) times M).
R_IAPWS: Final = 461.51805 * M


def _s_in() -> float:
    """s₁ on the elemental convention, J/(kg K)."""
    return _s_in_molar_elemental() / M


class TurbineToy:
    """FB-04's isentropic reference as one compiled EO block (module docstring)."""

    def __init__(self, p_spec: float, *, zero_flow: str = "absent") -> None:
        self.p_spec = p_spec
        self.zero_flow = zero_flow
        self.model: MaterialModel = model_of(WATER)
        self.model.state_point(
            POINT,
            StateInputs((("isen_n0",),), ("isen_s", "isen_P")),
            PS,
            SUBSTREAM,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(per_phase=("n",), mixture=("T",)),
        )
        self.variable_ids = VARIABLES
        self.row_ids = ROWS
        self.scaling = Scaling(
            column={"P_O": 1e5, "s_O": 1e3, "T_O": 1e2, "nV_O": 1e2, "nL_O": 1e2},
            row={"r_P": 1e5, "r_s": 1e3, "r_T": 1e2, "r_V": 1e2, "r_L": 1e2},
        )
        self.row_tolerance = {"r_P": 1e-6, "r_s": 1e-9, "r_T": 1e-9, "r_V": 1e-9, "r_L": 1e-9}
        self.lower_bounds = {"nV_O": 0.0, "nL_O": 0.0}
        self.coordinates = ((PHASE_SET, POINT), (ZERO_FLOW_FORM, INSTANCE))
        #: (open set, entry) of every Jacobian entry found outside the attempt's pattern.
        self.violations: list[tuple[tuple[str, ...] | None, tuple[str, str], float]] = []
        self.jacobians: list[tuple[tuple[str, ...] | None, int]] = []

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        assert point_id == POINT
        return (N, float(x[1]), float(x[0]))

    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str:
        assert instance == INSTANCE
        return self.zero_flow

    def reopen(
        self, x: npt.NDArray[np.float64], present: frozenset[str]
    ) -> npt.NDArray[np.float64]:
        del present  # no label rows: nothing is ever released (F6-W4b3b ruling R1)
        return x

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        values = self.model.evaluate(POINT, self.point_inputs(POINT, x)).values
        return (
            float(x[0]) - self.p_spec,
            float(x[1]) - _s_in(),
            *(float(x[VARIABLES.index(own)]) - values[i] for i, (_, _, own) in enumerate(OUTPUTS)),
        )

    def pattern(self) -> tuple[tuple[str, str], ...]:
        """The structural pattern at the point's opening: at π = 1 T depends on (P, s) and the
        active phase's amount on n only (a constant here); an inactive phase's rows are +0.0
        (Q5.R7). At π = 2 dT/ds is +0.0 (T = T_σ(P)) and both amounts depend on (P, s)."""
        signature = self.model.signature(POINT)
        entries = [("r_P", "P_O"), ("r_s", "s_O")] + [(row, own) for row, _, own in OUTPUTS]
        if signature is not None and len(signature) == 2:
            entries += [("r_T", "P_O"), ("r_V", "P_O"), ("r_V", "s_O")]
            entries += [("r_L", "P_O"), ("r_L", "s_O")]
        else:
            entries += [("r_T", "P_O"), ("r_T", "s_O")]
        return tuple(entries)

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        evaluation = self.model.evaluate(POINT, self.point_inputs(POINT, x))
        signature = self.model.signature(POINT)
        pattern = set(self.pattern())
        dense = np.zeros((len(ROWS), len(VARIABLES)))
        dense[0, 0] = dense[1, 1] = 1.0
        for i, (row, _, own) in enumerate(OUTPUTS):
            r = ROWS.index(row)
            dense[r, VARIABLES.index(own)] = 1.0
            # the point's inputs are (n, s, P): d(output)/ds and d(output)/dP
            dense[r, 1] = -evaluation.jacobian[i][1]
            dense[r, 0] = -evaluation.jacobian[i][2]
        kept = np.zeros_like(dense)
        for r, row in enumerate(ROWS):
            for c, column in enumerate(VARIABLES):
                if (row, column) in pattern:
                    kept[r, c] = dense[r, c]
                elif dense[r, c] != 0.0:
                    self.violations.append((signature, (row, column), float(dense[r, c])))
        self.jacobians.append((signature, int(np.count_nonzero(kept))))
        return sp.csc_matrix(kept)


def _start() -> tuple[float, ...]:
    return (P_IN, _s_in(), T_IN, N, 0.0)


def _solve(toy: TurbineToy, policy: SolvePolicy = POLICY) -> ContractResult:
    return solve(toy, _start(), policy, trace=Trace())


def _report(result: ContractResult, toy: TurbineToy) -> None:
    print()
    print(result.render())
    for record in result.attempts:
        print(
            f"  attempt {record.attempt}: {record.iterations} Newton iterations, "
            f"pattern {dict(record.jacobian_pattern)}"
        )
    print(f"  flags {dict(result.flags)}; Jacobians (open set, nnz) {toy.jacobians}")


# -- acceptance 1 and 3: open {VAPOR}, reopen {VAPOR, LIQUID} by adjacency, converge ---------------


def test_the_toy_opens_vapor_reopens_two_phase_by_adjacency_and_converges() -> None:
    toy = TurbineToy(P_OUT)
    result = _solve(toy)
    _report(result, toy)
    assert result.outcome == "CONVERGED", result.message
    first, second = result.attempts
    assert first.signature == ((PHASE_SET, POINT, "VAPOR"), (ZERO_FLOW_FORM, INSTANCE, "absent"))
    assert first.opening_source == "initializer"
    assert first.decision == "restart"
    assert first.core_outcome == "PHASE_UPDATE_REQUIRED"
    assert first.message == (
        f"phase_update(phase_wall(patience, {PHASE_SET}:{POINT}:VAPOR->VAPOR+LIQUID))"
    )
    assert second.signature == (
        (PHASE_SET, POINT, "VAPOR+LIQUID"),
        (ZERO_FLOW_FORM, INSTANCE, "absent"),
    )
    assert second.opening_source == "phase_rejected_trial"
    assert second.opening_trial is not None and second.opening_trial[2] == 1.0
    assert second.decision == "converged"
    assert adjacent(
        (Slot(PHASE_SET, POINT, (VAPOR,)), Slot(ZERO_FLOW_FORM, INSTANCE, "absent")),
        (Slot(PHASE_SET, POINT, (VAPOR, LIQUID)), Slot(ZERO_FLOW_FORM, INSTANCE, "absent")),
    )
    # the converged state against FB-04's 50-digit isentropic reference (not produced here)
    t_out = float(result.x[2])
    assert abs(float(Decimal(t_out) - _ref("isen", "T"))) <= 3e-9
    beta = float(result.x[3]) / N
    assert abs(float(Decimal(beta) - _ref("isen", "beta_VAPOR"))) <= 1e-10
    assert float(result.x[3]) + float(result.x[4]) == pytest.approx(N, rel=1e-15)
    # closure by stability at the converged state
    ((point, report),) = result.closure
    assert point == POINT
    assert report.witness is None
    assert report.active_tm_max <= 1e-10
    assert result.flags.get("refused", 0) >= 2


def test_risk_3_the_pattern_follows_the_signature_and_holds_within_an_attempt() -> None:
    toy = TurbineToy(P_OUT)
    result = _solve(toy)
    assert result.converged
    assert toy.violations == [], "a Jacobian entry outside its attempt's structural pattern"
    first, second = result.attempts
    assert first.jacobian_pattern["nnz"] == 7
    assert second.jacobian_pattern["nnz"] == 10
    assert first.jacobian_pattern["sha256"] != second.jacobian_pattern["sha256"]
    # each attempt's Jacobians were evaluated at its own opening only
    assert [s for s, _ in toy.jacobians] == sorted(
        (s for s, _ in toy.jacobians), key=lambda s: len(s or ())
    )
    assert {s for s, _ in toy.jacobians} == {("VAPOR",), ("VAPOR", "LIQUID")}
    # Newton on the reopened problem converges from the restart state in one step: its rows
    # are linear in (T, n_V, n_L) at the fixed (P, s) of the chosen trial
    assert second.iterations == 1


# -- acceptance 1's mutation -----------------------------------------------------------------------


def test_mutation_without_the_adjacent_reopen_the_toy_does_not_converge(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The restart by adjacency removed: the phase wall closes the only attempt."""
    monkeypatch.setattr(contract, "select_restart", lambda *_: None)
    toy = TurbineToy(P_OUT)
    result = _solve(toy)
    _report(result, toy)
    assert result.outcome != "CONVERGED"
    assert result.outcome == "PHASE_UPDATE_REQUIRED"
    assert len(result.attempts) == 1
    assert result.closure == ()


def test_adjacency_turned_off_is_inert_here_every_candidate_is_one_step_away(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`adjacent` always False leaves T03 §4.5's fallback (the largest-α candidate), which is the
    adjacent one: along one isentrope of a pure fluid the reachable sets are {V}, {V, L}, {L} in
    that order, so a rejected trial of a {VAPOR} attempt never reports {LIQUID}."""
    reference = _solve(TurbineToy(P_OUT))
    monkeypatch.setattr(contract, "adjacent", lambda *_: False)
    mutated = _solve(TurbineToy(P_OUT))
    assert [r.render() for r in mutated.attempts] == [r.render() for r in reference.attempts]


def test_adjacency_of_the_coordinates() -> None:
    v = Slot(PHASE_SET, POINT, (VAPOR,))
    vl = Slot(PHASE_SET, POINT, (VAPOR, LIQUID))
    lq = Slot(PHASE_SET, POINT, (LIQUID,))
    absent = Slot(ZERO_FLOW_FORM, INSTANCE, "absent")
    present = Slot(ZERO_FLOW_FORM, INSTANCE, "present")
    assert adjacent((v,), (vl,)) and adjacent((vl,), (lq,))
    assert not adjacent((v,), (lq,))  # ADR 0005 D2: VAPOR and LIQUID are two steps apart
    assert not adjacent((v,), (v,))
    assert adjacent((v, absent), (v, present))
    assert adjacent((v, absent), (vl, present))  # every coordinate at most one step
    assert not adjacent((v, absent), (lq, present))
    assert not adjacent((v,), (Slot(PHASE_SET, "other", (VAPOR, LIQUID)),))


def test_restart_selection_by_adjacency_decides_the_candidate() -> None:
    """F5 slice review F-4: the largest-α candidate is {LIQUID}, two steps from the frozen
    {VAPOR}; the adjacent {VAPOR, LIQUID} at α = 0.5 is chosen. With `adjacent` always False the
    fallback picks the largest-α one, {LIQUID}, so this test fails that mutation."""
    frozen = (Slot(PHASE_SET, POINT, (VAPOR,)),)
    liquid = (Slot(PHASE_SET, POINT, (LIQUID,)),)
    two_phase = (Slot(PHASE_SET, POINT, (VAPOR, LIQUID)),)
    signatures = {core_signature(s): s for s in (liquid, two_phase)}
    x = np.zeros(1)
    candidates = (
        Candidate(iteration=3, halving=0, alpha=1.0, x=x, signature=core_signature(liquid)),
        Candidate(iteration=3, halving=1, alpha=0.5, x=x, signature=core_signature(two_phase)),
    )
    chosen = select_restart(candidates, frozen, signatures)
    assert chosen is candidates[1]
    # no adjacent candidate: T03 §4.5's fallback, the largest-α one
    assert select_restart(candidates[:1], frozen, signatures) is candidates[0]
    assert select_restart((), frozen, signatures) is None


# -- solve events against the published schema (F-3, ADR 0064 D3 Amendment 1) --------------------


def test_the_toys_solve_events_validate_against_the_schema() -> None:
    trace = Trace()
    result = solve(TurbineToy(P_OUT), _start(), POLICY, trace=trace)
    assert result.converged
    documents = [event.as_document() for event in trace.events]
    assert len(documents) == 13
    signatures = {tuple(map(tuple, d["signature"])) for d in documents if "signature" in d}
    assert signatures, "no event carries a signature"
    assert any(
        len(s) == 2 and s[1] == ("zero_flow_form:turbine:isentropic", "absent") for s in signatures
    )
    for index, document in enumerate(documents):
        assert errors_for("solve_event", document) == [], index
    # the v3 form is (coordinate:subject, rendering); a key without a coordinate is refused
    # unless its value is a legacy regime
    carrying = documents[0]
    for bad, good in (
        ([["isen", "VAPOR+LIQUID"]], [["phase_set:isen", "VAPOR+LIQUID"]]),
        ([["phase_set:isen", ""]], [["unit", "TWO_PHASE"]]),
    ):
        assert errors_for("solve_event", {**carrying, "signature": bad}) != []
        assert errors_for("solve_event", {**carrying, "signature": good}) == []


# -- refusals --------------------------------------------------------------------------------------


def test_a_policy_other_than_v3_is_refused() -> None:
    policy = SolvePolicy(
        policy_id="F5-S2b-toy",
        residual_tolerances={},
        scales={},
        phase_contract="T05b-phase-contract-v2",
    )
    with pytest.raises(ContractRefusedError) as raised:
        _solve(TurbineToy(P_OUT), policy)
    assert raised.value.coded.code == "construct_unavailable"
    assert raised.value.coded.params["construct"] == "phase_contract:T05b-phase-contract-v2"


class _FormedToy(TurbineToy):
    """F6-W4b1: the toy records what the contract tells it of its forms (it swaps no row)."""

    def __init__(self) -> None:
        super().__init__(P_OUT, zero_flow="present")
        self.opened: list[frozenset[str]] = []
        self.tested = 0

    def open_forms(self, present: frozenset[str]) -> None:
        self.opened.append(present)

    def swapped_rows(self, x: npt.NDArray[np.float64]) -> tuple[tuple[str, float, float], ...]:
        self.tested += 1
        return ()


def test_a_present_zero_flow_form_is_opened_and_closed() -> None:
    """F6-W4b1 (DECISION F6-W4b1-7; was `construct_unavailable(zero_flow_form:present, F6-WO4)`):
    a `present` form is no longer refused; the problem is told the present set once, the closure
    agrees (still `present`) and runs the swapped-row test."""
    toy = _FormedToy()
    result = _solve(toy)
    assert result.outcome == "CONVERGED", result.message
    assert ("zero_flow_form", INSTANCE, "present") in result.signature
    assert toy.opened == [frozenset({INSTANCE})]
    assert toy.tested == 1


# -- acceptance 2: the indicators at C = 1 against the closed form; the reopen uses them -----------


@pytest.fixture(scope="module")
def water() -> ComposedProvider:
    return compose(method(WATER), legacy_lock(WATER), SUBSTREAM, convention="ELEMENTAL-ref-v1")


def _context(provider: ComposedProvider) -> EvaluationContext:
    return EvaluationContext(WATER, provider.describe().data_sha256)


def _t_sat(provider: ComposedProvider, pressure: float) -> float:
    found = evaluate_state(
        provider, "VAPOR", (1.0,), 300.0, pressure, ("Tsat",), _context(provider)
    )
    return float(found.values["Tsat"])


@pytest.mark.parametrize("pressure", [2.0e4, 1.0e5, 1.0e6, 5.0e6])
@pytest.mark.parametrize("offset", [-1e-6, -1e-8, 1e-8, 1e-6])
def test_the_indicator_is_the_closed_form_gibbs_difference(
    water: ComposedProvider, pressure: float, offset: float
) -> None:
    """ι_L = (g_L − g_V)/RT with g = h − T s (molar, one convention for both phases), inside the
    legacy band where the method answers both phases; and ι equals the closure's tm* bitwise."""
    context = _context(water)
    temperature = _t_sat(water, pressure) + offset
    found = indicators(water, (N,), temperature, pressure, (VAPOR,), (VAPOR, LIQUID), context)
    ((phase, iota),) = found.iota
    assert phase == LIQUID and found.unanswered == ()
    g = {}
    for family in ("VAPOR", "LIQUID"):
        state = evaluate_state(water, family, (1.0,), temperature, pressure, ("h", "s"), context)
        g[family] = Decimal(state.values["h"]) - Decimal(temperature) * Decimal(state.values["s"])
    closed = float((g["LIQUID"] - g["VAPOR"]) / (Decimal(R_IAPWS) * Decimal(temperature)))
    print(f"P {pressure:.0e} dT {offset:+.0e}: iota {iota!r} closed form {closed!r}")
    assert (iota < 0.0) == (offset < 0.0)  # below T_σ the liquid is the stable phase
    # h − T s cancels to ~1e-11 J/mol (a few ulp of h), ~1e-14 over RT
    assert abs(iota - closed) <= 1e-13
    report = stability(water, (N,), temperature, pressure, (VAPOR,), (VAPOR, LIQUID), context)
    assert report.tm_min == iota


def test_outside_the_band_the_metastable_candidate_is_unanswered(water: ComposedProvider) -> None:
    context = _context(water)
    temperature = _t_sat(water, 1.0e5) + 0.1
    found = indicators(water, (N,), temperature, 1.0e5, (VAPOR,), (VAPOR, LIQUID), context)
    assert found.iota == () and not found.flagged
    assert found.unanswered[0][0] == LIQUID


def _p_star(water: ComposedProvider) -> float:
    """Where the inlet's isentrope meets the saturated vapour: s_V(T_σ(P), P) = s_in."""
    context = _context(water)
    target = float(_ref("inlet", "s_native_molar"))  # `evaluate_state` answers natively
    low, high = P_OUT, P_IN  # wet at P_OUT, superheated at P_IN
    for _ in range(200):
        middle = 0.5 * (low + high)
        if middle in (low, high):
            break
        t = _t_sat(water, middle)
        s = float(evaluate_state(water, "VAPOR", (1.0,), t, middle, ("s",), context).values["s"])
        if s > target:
            low = middle  # s_V,sat(P) > s_in: the isentrope is wet at P, so P* is above it
        else:
            high = middle
    return high


def test_the_reopen_inside_the_band_is_flagged_by_the_indicator(water: ComposedProvider) -> None:
    """P_spec just below P*: the Newton step lands on a metastable vapour the method still answers
    (inside the legacy band), so only ι_L < 0 can flag it; the reopen follows from it."""
    p_star = _p_star(water)
    p_spec = p_star - 0.004  # about 1e-6 K below T_σ on the vapour branch
    toy = TurbineToy(p_spec)
    toy.model.open(POINT, (N, _s_in(), P_IN))
    landed = toy.model.indicators(POINT, (N, _s_in(), p_spec))
    assert landed.flagged, landed  # the precondition: the landing is answered and flagged
    result = _solve(toy)
    _report(result, toy)
    assert result.converged, result.message
    assert [r.signature[0][2] for r in result.attempts] == ["VAPOR", "VAPOR+LIQUID"]
    assert result.flags.get("indicator", 0) >= 1
    assert "refused" not in result.flags
    beta = float(result.x[3]) / N
    assert 0.999 < beta < 1.0
