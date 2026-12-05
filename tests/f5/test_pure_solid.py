"""F5-W2d: the pure-solid chain `SOLID(<k>)` (ADR 0064 D1, D2; Q8.R1; registration X08 §2,
§3 SL).

A pure solid is a phase model of the family `SOLID` holding one component k (`labels.pure_solid`):
its slot's amounts are +0.0 outside k and never unknowns there, its fugacity is the face's, and its
trial is the scalar test tm_S = ln φ_k^S − d_k (`stability.tangent_plane`, claim `exact`). The
flash carries it by the confined-chain arithmetic (Q4.R8; `multiphase._carries`), so the checks
here are the registered numbers:

- SL at 300 K, 1e5 Pa, n_S = 1 mol/s (X08 §3 `SL_DILUTION`): at n_SW = 1.5 the set {LIQUID,
  SOLID(S)}, the solid amount and x_S within 1e-8 relative of the reference; at n_SW = 3.0 one
  liquid, tm_S within 1e-8 relative of `tm_S_at_to`; `implicit_rows` with the solid slot against
  Richardson central differences of `flash_face` in z, T and P (`test_implicit_rows_w2c2.py`).
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Final

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_implicit_rows_w2c2 import DERIVATIVE_TOL, _differences, _worst  # noqa: E402

from openflowsheet.material.phase_id import PhaseId, render_phase_set  # noqa: E402
from openflowsheet.methods.description import PhaseModel  # noqa: E402
from openflowsheet.phase.labels import candidates_of, label, pure_solid  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face, implicit_rows  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
SL: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))[
    "values"
]["SL_DILUTION"]
#: X08 §3 SL's state.
T_SL: Final = 300.0
P_SL: Final = 1e5
N_S: Final = 1.0
#: The registered numbers' tolerance (X08 §6, relative).
REL: Final = 1e-8


def _sl(n_sw: float, t: float = T_SL, p: float = P_SL, n_s: float = N_S) -> FaceFlash:
    return flash_face(xm.sl(), (n_sw, n_s), "TP", p, t, (0.1, 0.1))


def _relative(value: float, reference: float) -> float:
    return abs(value - reference) / abs(reference)


# -- the chain's head ----------------------------------------------------------------------------


def _described(*models: PhaseModel) -> SimpleNamespace:
    description = SimpleNamespace(fluid_model="split", phase_models=models)
    return SimpleNamespace(describe_method=lambda: description)


def test_pure_solid_head() -> None:
    """`SOLID` with one component heads `SOLID(<k>)`, after the fluid chains (family order)."""
    method = _described(PhaseModel("SOLID", ("S",)), PhaseModel("LIQUID", xm.SL_COMPONENTS))
    heads = candidates_of(method)  # type: ignore[arg-type]
    assert render_phase_set(heads) == "LIQUID+SOLID(S)"
    assert label("SOLID(S)") == PhaseId("SOLID", "S", 1)
    assert pure_solid("SOLID(S)") == "S"
    assert pure_solid("SOLID(S,calcite)") is None
    assert pure_solid("SOLID(model=langmuir-co2)") is None
    assert pure_solid("LIQUID(S)") is None


# -- SL (X08 §3) ----------------------------------------------------------------------------------


def test_sl_saturated() -> None:
    """n_SW = 1.5: {LIQUID, SOLID(S)}, the solid holding S alone (+0.0 SW), claim `exact`."""
    found = _sl(1.5)
    assert render_phase_set(found.signature) == "LIQUID+SOLID(S)"
    liquid, solid = found.slots
    assert solid.model == "SOLID(S)"
    assert struct.pack("<d", solid.n[0]) == struct.pack("<d", 0.0)
    amount = solid.n[1]
    x_s = liquid.n[1] / sum(liquid.n)
    error_n = _relative(amount, float(SL["at_from"]["n_solid"]))
    error_x = _relative(x_s, float(SL["x_sat"]))
    assert error_n <= REL
    assert error_x <= REL
    assert found.stability.result == "pass"
    assert found.stability.claim_level == "exact"
    print(f"\nSL n_SW = 1.5: solid {amount!r} (rel {error_n:.1e}), x_S {x_s!r} (rel {error_x:.1e})")


def test_sl_one_liquid() -> None:
    """n_SW = 3.0: one liquid, tm_S = +0.2408... (`tm_S_at_to`), claim `exact`."""
    found = _sl(3.0)
    assert render_phase_set(found.signature) == "LIQUID"
    ((model, tm),) = found.stability.solids
    assert model == "SOLID(S)"
    assert _relative(tm, float(SL["tm_S_at_to"])) <= REL
    assert found.stability.result == "pass"
    assert found.stability.claim_level == "exact"
    print(f"\nSL n_SW = 3.0: tm_S {tm!r} (rel {_relative(tm, float(SL['tm_S_at_to'])):.1e})")


def test_sl_rows_against_central_differences() -> None:
    """The rows with the solid slot match the flash's differences in z, T and P; the solid's SW
    row is +0.0."""
    theta = np.array([1.5, N_S, T_SL, P_SL])

    def solve(th: np.ndarray) -> FaceFlash:
        return _sl(float(th[0]), float(th[2]), float(th[3]), float(th[1]))

    found = solve(theta)
    rows = implicit_rows(xm.sl(), found.slots, theta[:2].copy(), P_SL, found.temperature, "TP")
    assert all(struct.pack("<d", v) == struct.pack("<d", 0.0) for v in rows.amounts[1, 0])
    differences = _differences(solve, theta, (0, 1, 2, 3), 1e-6)
    worst, vanishing = _worst(found, rows, differences)
    print(f"\nSL rows (n_SW = 1.5): max relative error {worst:.2e}, step 1e-6 relative, "
          f"{vanishing} vanishing")  # fmt: skip
    assert worst <= DERIVATIVE_TOL
