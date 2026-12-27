"""E-F5-6 (ADR 0064; LINE07-slice SL-10): FB-04's isentropic PS point as a test-only probe.

`composed.iapws95-v1` on `s05`'s water, `ELEMENTAL-ref-v1`, through `MaterialModel`: three state
points with candidates = the method's (`PhasePolicy("method", "equilibrium")`), no phase
declared anywhere (FB04 §1, A6's precondition), each opened by `phase.flash` (ADR 0064 D4):
`feed` (TP at the inlet), `in` (PH at the feed's ĥ and P_in) and `isen` (PS at the feed's Ṡ and
P_out). Judged against `benchmarks/f5/fb04/reference.json` (50 digits) with FB04 §4's tolerances.

Asserted here (FB04 §6, before SL-15/SL-17): A1 (`isen`: β_V, β_L within 1e-10, ĥ within 1e-5 J/kg,
T within 3e-9 K, signature {VAPOR, LIQUID}, claim `exact`), A8's `isen` and `in` parts (∂ĥ/∂P_O at
fixed Ṡ = v̂ and ∂ĥ/∂ŝ at fixed P = T within 1e-6 relative; dT/dĥ = +0.0 at `isen`; dT/dĥ at `in`
within 1e-6 relative), the opening signatures {VAPOR} at the inlet and {VAPOR, LIQUID} at `isen`,
and E-F5-9's O-2 clause at these states (max |tm*| of the active phases ≤ 1e-10).
Not yet claimed: A2 (`not_yet_built(F6-S2)`: the outlet stream point), A3's `feed` signature
through a unit and no `inadmissible_phase` (`not_yet_built(F6-S2)`), A4, A5
(`not_yet_built(F6-S2)`),
A6, A7 (`not_yet_built(F5-S2b)`, the attempt loop), A9 (`not_yet_built(F6-S3)`), A10 (the
generator's own check, not this package's).
"""

from __future__ import annotations

import json
import struct
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM  # noqa: E402
from material_support import PH, TP, model_of  # noqa: E402

from openflowsheet.material.model import (  # noqa: E402
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.phase_id import PhaseId  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8")
)
WATER: Final = "composed.iapws95-v1"
N: Final = float(FB04["inputs"]["n_H2O"]["double"])
T_IN: Final = float(FB04["inputs"]["T_in"]["double"])
P_IN: Final = float(FB04["inputs"]["P_in"]["double"])
P_OUT: Final = float(FB04["inputs"]["P_out"]["double"])
MDOT: Final = Decimal(FB04["mdot"])
PS_FLOW: Final = (("s", "entropy_flow"), ("P", "pressure"))
OUTPUTS: Final = OutputRequest(per_phase=("n",), mixture=("T", "enthalpy_flow", "entropy_flow"))
METHOD: Final = PhasePolicy("method", "equilibrium")
VAPOR: Final = PhaseId("VAPOR", None, 1)
LIQUID: Final = PhaseId("LIQUID", None, 1)
#: Output order: T, Ḣ, Ṡ, VAPOR.n, LIQUID.n; input order: n, the spec values in spec order.
T, H, S, NV, NL = range(5)


def _ref(*path: str) -> Decimal:
    node: Any = FB04
    for key in path:
        node = node[key]
    return Decimal(node)


def _register(model: MaterialModel, point_id: str, spec: Any) -> None:
    model.state_point(
        point_id,
        StateInputs(((f"{point_id}_n",),), (f"{point_id}_a", f"{point_id}_b")),
        spec,
        SUBSTREAM,
        METHOD,
        OUTPUTS,
    )


@pytest.fixture(scope="module")
def probe() -> dict[str, Any]:
    """The three points opened and evaluated in FB-04's order."""
    model = model_of(WATER)  # s05's water on ELEMENTAL-ref-v1
    _register(model, "feed", TP)
    _register(model, "in", PH)
    _register(model, "isen", PS_FLOW)
    found: dict[str, Any] = {"model": model}
    feed_inputs = (N, T_IN, P_IN)
    found["feed_open"] = model.open("feed", feed_inputs)
    feed = model.evaluate("feed", feed_inputs)
    mdot = float(MDOT)
    in_inputs = (N, feed.values[H] / mdot, P_IN)
    found["in_open"] = model.open("in", in_inputs)
    found["in"] = model.evaluate("in", in_inputs)
    isen_inputs = (N, feed.values[S], P_OUT)
    found["isen_open"] = model.open("isen", isen_inputs)
    found["isen"] = model.evaluate("isen", isen_inputs)
    found["feed"] = feed
    return found


def test_no_phase_is_declared(probe: dict[str, Any]) -> None:
    assert METHOD.candidates == "method"
    assert probe["model"].signature("feed") == ("VAPOR",)


def test_opening_signatures(probe: dict[str, Any]) -> None:
    assert probe["feed_open"].signature == (VAPOR,)
    assert probe["in_open"].signature == (VAPOR,)
    assert probe["isen_open"].signature == (VAPOR, LIQUID)
    print(
        "\nE-F5-6 openings: feed "
        + "+".join(p.render() for p in probe["feed_open"].signature)
        + ", in "
        + "+".join(p.render() for p in probe["in_open"].signature)
        + ", isen "
        + "+".join(p.render() for p in probe["isen_open"].signature)
    )


def test_a1_the_isentropic_point(probe: dict[str, Any]) -> None:
    isen = probe["isen"]
    beta_v = Decimal(isen.values[NV]) / Decimal(N)
    beta_l = Decimal(isen.values[NL]) / Decimal(N)
    h = Decimal(isen.values[H]) / MDOT
    errors = {
        "beta_V": float(beta_v - _ref("isen", "beta_VAPOR")),
        "beta_L": float(beta_l - _ref("isen", "beta_LIQUID")),
        "h [J/kg]": float(h - _ref("isen", "h_mass_elemental")),
        "T [K]": float(Decimal(isen.values[T]) - _ref("isen", "T")),
    }
    print(f"\nE-F5-6 isen errors against the 50-digit reference: {errors}")
    assert abs(errors["beta_V"]) <= 1e-10
    assert abs(errors["beta_L"]) <= 1e-10
    assert abs(errors["h [J/kg]"]) <= 1e-5
    assert abs(errors["T [K]"]) <= 3e-9
    assert probe["isen_open"].stability.claim == "exact"
    assert probe["isen_open"].stability.witness is None


def test_a3_the_inlet_ph_point(probe: dict[str, Any]) -> None:
    inlet = probe["in"]
    error = float(Decimal(inlet.values[T]) - _ref("inlet", "T"))
    h_error = float(Decimal(probe["feed"].values[H]) / MDOT - _ref("inlet", "h_mass_elemental"))
    print(f"\nE-F5-6 in: T error {error:.3e} K; feed h error {h_error:.3e} J/kg")
    assert abs(error) <= 3e-9
    assert abs(h_error) <= 1e-5
    assert inlet.values[NL] == 0.0


def test_a8_derivatives(probe: dict[str, Any]) -> None:
    isen, inlet = probe["isen"], probe["in"]
    mdot = float(MDOT)
    # isen's inputs: n, Ṡ (entropy_flow), P_O.
    dh_dp = Decimal(isen.jacobian[H][2]) / MDOT
    dh_ds = Decimal(isen.jacobian[H][1])  # dḢ/dṠ = dĥ/dŝ at fixed P
    dt_dh_in = Decimal(inlet.jacobian[T][1])
    relative = {
        "dh/dP at S": float(dh_dp / _ref("isen", "dh_mass_dP_at_S") - 1),
        "dh/ds at P": float(dh_ds / _ref("isen", "dh_mass_ds_mass_at_P") - 1),
        "in dT/dh": float(dt_dh_in / _ref("inlet", "dT_dh_mass") - 1),
    }
    print(f"\nE-F5-6 A8 relative errors (derivative floor): {relative}")
    assert all(abs(value) <= 1e-6 for value in relative.values())
    # dT/dĥ at isen: a PH point at isen's ĥ, opened at two phases: exactly +0.0.
    model = probe["model"]
    _register(model, "isen_h", PH)
    inputs = (N, isen.values[H] / mdot, P_OUT)
    assert model.open("isen_h", inputs).signature == (VAPOR, LIQUID)
    row = model.evaluate("isen_h", inputs).jacobian[T]
    assert struct.pack("<d", row[1]) == struct.pack("<d", 0.0)
    assert struct.pack("<d", isen.jacobian[T][1]) == struct.pack("<d", 0.0)


def test_o2_at_the_probe_states(probe: dict[str, Any]) -> None:
    """E-F5-9's O-2 clause: max |tm*| of the active phases as trials ≤ 1e-10."""
    worst = max(probe[f"{p}_open"].stability.active_tm_max for p in ("feed", "in", "isen"))
    print(f"\nE-F5-9 O-2 at E-F5-6's states: max |tm*| = {worst:.3e}")
    assert worst <= 1e-10
