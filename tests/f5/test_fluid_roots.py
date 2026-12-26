"""F5-W2a4: Q5.A10 (a) at the attempt level (`docs/roadmap/foundation-rulings.md` Q5.A10, Q4.R6).

`cubic.pr-v1` on X08's W (record W, a `single` method) at 101 325 Pa and PR-WSAT's T_sat + 5 K
(registration X08 §3: T_sat = 374.52605110843489 K). A TP point is opened at T_sat − 5 K, where
the flash takes the liquid-like root, and the attempt moves it to T_sat + 5 K: the root is held
(Q4.R6), so the closure tests the liquid-like root there.

- *The closure's witness* (passes): `MaterialModel.stability` at the held root finds W = x = (1.0)
  on the vapour-like root, tm* equal to (g_V − g_L)/(RT) from the method's own roots (g = h − T s)
  within 1e-12, claim `fail`; the composition-only triviality rule (`root_rule=False`, the
  mutation control) discards the witness and passes.
- *The flash's `root_switch`* (passes): the flash warm-started from the held slot records
  `root_switch(pt, FLUID)` and closes on the vapour-like root, count 1; a cold opening at the same
  state opens there directly and records none.
- *The attempt* (strict xfail, finding F5-W2a4-1 in `docs/F5_DECISIONS.md`): the assertion's
  sequence (the attempt fails with the witness, the next opening records `root_switch`, converges
  on the vapour-like root, count 1) does not happen in `phase.contract.solve`. The closure's settle
  (F5-W2a3 R2) re-flashes cold at x*, the rendering {FLUID} is unchanged, so the point's face
  becomes the vapour-like root before the test: one attempt, `CONVERGED`, no witness, no
  `root_switch`. Without the settle the witness fails the attempt, but the kernel's signature is
  the frozen one, and the restart ends `active_set_cycling`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Final

import numpy as np
import numpy.typing as npt
import pytest
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL, POLICY, TP  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import SolvePolicy, Trace  # noqa: E402
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3  # noqa: E402
from openflowsheet.phase.contract import PHASE_SET, ContractResult, solve  # noqa: E402
from openflowsheet.phase.multiphase import R, flash_face  # noqa: E402
from openflowsheet.phase.multiphase import test_set as closure_test  # noqa: E402
from openflowsheet.phase.stability import ActivePhase, tangent_plane  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
REFERENCE: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
#: PR-WSAT (registration X08 §3), the double nearest the registered value.
T_SAT: Final = float(REFERENCE["values"]["PR_WATER_SAT"]["T_sat"])
P: Final = 101325.0
T_OPEN: Final = T_SAT - 5.0
T_HELD: Final = T_SAT + 5.0
N: Final = 1.0
POINT: Final = "pt"
M_W: Final = float(REFERENCE["inputs"]["PR"]["M"]["W"])
#: The roots of `cubic.pr-v1` at the state: 0 the liquid-like, 2 the vapour-like.
LIQUID_ROOT, VAPOUR_ROOT = 0, 2
CONTRACT_POLICY: Final = SolvePolicy(
    policy_id="F5-W2a4-roots", residual_tolerances={}, scales={}, phase_contract=CONTRACT_V3
)


def _model() -> tuple[MaterialModel, NativeProvider]:
    """A TP point on `cubic.pr-v1` over X08's W, `candidates: "method"`."""
    lock = x08_lock(("W",))
    descriptor = method("cubic.pr-v1")
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(POLICY))
    model.state_point(
        POINT,
        StateInputs(((f"{POINT}_n",),), (f"{POINT}_T", f"{POINT}_P")),
        TP,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("T",)),
    )
    return model, provider


def _own_tm(provider: NativeProvider, t: float) -> tuple[float, float]:
    """(g_V − g_L)/(RT) at (t, P) from the method's two roots, g = h − T s, and the same as
    ln φ_V − ln φ_L."""
    values = provider.face.evaluate("FLUID", np.array([t]), np.array([P]), np.array([[N]]))
    assert values.present[LIQUID_ROOT, 0] and values.present[VAPOUR_ROOT, 0]
    g = values.h.value[:, 0] - t * values.s.value[:, 0]
    by_g = float(g[VAPOUR_ROOT] - g[LIQUID_ROOT]) / (R * t)
    ln_phi = values.ln_phi.value[:, 0, 0]
    return by_g, float(ln_phi[VAPOUR_ROOT] - ln_phi[LIQUID_ROOT])


class RootToy:
    """One TP point as a compiled block: unknowns (T, n_F), rows T − T_spec and n_F − FLUID.n."""

    variable_ids = ("T", "n_F")
    row_ids = ("r_T", "r_F")
    scaling = Scaling(column={"T": 1e2, "n_F": 1.0}, row={"r_T": 1e2, "r_F": 1.0})
    row_tolerance: Final = {"r_T": 1e-9, "r_F": 1e-9}
    lower_bounds: Final = {"n_F": 0.0}
    coordinates = ((PHASE_SET, POINT),)

    def __init__(self, model: MaterialModel, t_spec: float) -> None:
        self.model = model
        self.t_spec = t_spec

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        assert point_id == POINT
        return (N, float(x[0]), P)

    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str:
        raise AssertionError(f"no zero_flow_form coordinate here: {instance}")

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        values = self.model.evaluate(POINT, self.point_inputs(POINT, x)).values
        return (float(x[0]) - self.t_spec, float(x[1]) - values[1])

    def pattern(self) -> tuple[tuple[str, str], ...]:
        return (("r_T", "T"), ("r_F", "T"), ("r_F", "n_F"))

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        evaluation = self.model.evaluate(POINT, self.point_inputs(POINT, x))
        d_n_dt = evaluation.jacobian[1][1]  # inputs (n, T, P)
        return sp.csc_matrix(np.array([[1.0, 0.0], [-d_n_dt, 1.0]]))


def _held() -> tuple[MaterialModel, NativeProvider]:
    """The point opened at T_sat − 5 K (liquid-like root) and evaluated at T_sat + 5 K."""
    model, provider = _model()
    opened = model.open(POINT, (N, T_OPEN, P))
    assert model.signature(POINT) == ("FLUID",)
    assert opened.phases[0].character == "liquid_like"
    (slot,) = model._faces[POINT][1].slots
    assert slot.root == LIQUID_ROOT
    model.evaluate(POINT, (N, T_HELD, P))
    return model, provider


def test_q5_a10_a_the_closure_s_witness_at_the_held_root() -> None:
    model, provider = _held()
    _, (slot,), t, _ = model._solved[POINT]
    assert t == T_HELD and slot.root == LIQUID_ROOT  # Q4.R6: never re-selected at an iterate
    by_g, by_phi = _own_tm(provider, T_HELD)
    report = closure_test(provider.face, (slot,), T_HELD, P)
    witness = report.witness
    assert report.result == "fail" and witness is not None
    assert witness.model == "FLUID" and witness.root == VAPOUR_ROOT and witness.w == (1.0,)
    error = abs(witness.tm - by_g)
    print(f"\nQ5.A10 (a): tm* = {witness.tm!r}, (g_V - g_L)/(RT) = {by_g!r}, |d| = {error:.3e}")
    print(f"  ln phi_V - ln phi_L = {by_phi!r}, |d| = {abs(witness.tm - by_phi):.3e}")
    assert error <= 1e-12
    assert 0.1 < abs(witness.tm) < 0.3  # ≈ Δs_vap · 5 K/(RT), Q5.A10 (a)
    closure = model.stability(POINT, (N, T_HELD, P))
    assert closure.witness == PhaseId("FLUID", None, 2) and closure.claim == "fail"
    assert closure.tm_min == witness.tm
    held = [ActivePhase("FLUID", (1.0,), LIQUID_ROOT)]
    mutated = tangent_plane(provider.face, T_HELD, P, held, ("FLUID",), root_rule=False)
    assert mutated.result == "pass" and mutated.witness is None


def test_q5_a10_a_the_warm_flash_records_root_switch_the_cold_opening_none() -> None:
    model, provider = _held()
    _, held, _, _ = model._solved[POINT]
    keys, masses = provider.keys, (M_W,)
    warm = flash_face(provider.face, (N,), "TP", P, T_HELD, masses, warm=held, keys=keys,
                      point=POINT)  # fmt: skip
    assert f"root_switch({POINT}, FLUID)" in warm.records
    assert [s.root for s in warm.slots] == [VAPOUR_ROOT]
    assert warm.characters == ("vapour_like",) and warm.signature == (PhaseId("FLUID", None, 1),)
    assert warm.stability.witness is None
    cold = model.open(POINT, (N, T_HELD, P))
    assert not any(r.startswith("root_switch") for r in cold.records)
    assert [s.root for s in model._faces[POINT][1].slots] == [VAPOUR_ROOT]


def _trace(result: ContractResult, model: MaterialModel) -> str:
    lines = [result.render(), *(record.render() for record in result.attempts)]
    face = model._faces[POINT][1]
    lines.append(f"face: roots {[s.root for s in face.slots]}, records {face.records}")
    lines.append(f"closure: {result.closure}")
    return "\n".join(lines)


@pytest.mark.xfail(
    strict=True,
    reason="finding F5-W2a4-1: the closure's settle re-flashes onto the vapour-like root under "
    "the unchanged rendering {FLUID}; no attempt fails, no root_switch is recorded",
)
def test_q5_a10_a_the_attempt_fails_and_the_next_opening_switches_the_root() -> None:
    model, _ = _model()
    result = solve(RootToy(model, T_HELD), (T_OPEN, N), CONTRACT_POLICY, trace=Trace())
    print("\n" + _trace(result, model))
    first, second = result.attempts
    assert first.decision == "restart" and first.cause == f"inadmissible({POINT}, FLUID)"
    assert second.opening_source == "closure_projection"
    assert result.outcome == "CONVERGED"
    face = model._faces[POINT][1]
    assert f"root_switch({POINT}, FLUID)" in face.records
    assert [s.root for s in face.slots] == [VAPOUR_ROOT] and len(face.slots) == 1
