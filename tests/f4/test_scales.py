"""F4-WO4a: D6's scales (ADR 0063 D6, S7) and E-F4-5's scale and step-bound clauses: Δf h° of a
non-reacting component + 1e6 J/mol leaves every scale and step bound bitwise unchanged (the
verdict clause is SL-17's)."""

from __future__ import annotations

import copy
import struct

import pytest
from compose_support import SUBSTREAM, legacy_lock, lock_of, method, stack
from material_support import ELEMENTAL, PH, POLICY, PS, TP, model_of, point

from openflowsheet.material.scales import (
    PolicyScalesError,
    energy_scales,
    energy_tolerance,
    enthalpy_step_bound,
)
from openflowsheet.records import identify

WATER = "composed.iapws95-v1"


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def test_d6_constants_come_from_the_policy_only() -> None:
    scales = energy_scales(POLICY)
    assert (scales.enthalpy, scales.capacity_ref, scales.delta_t_ref) == (2.0e5, 2.0e3, 100.0)
    assert enthalpy_step_bound(scales, 50.0) == 1.0e5
    for broken in (
        {"scales": {"temperature": 100.0}, "energy_check": POLICY["energy_check"]},
        {"scales": POLICY["scales"]},
        {
            "scales": {"specific_enthalpy": 2.1e5, "temperature": 100.0},
            "energy_check": POLICY["energy_check"],
        },
    ):
        with pytest.raises(PolicyScalesError):
            energy_scales(broken)


def test_energy_tolerance() -> None:
    """τ_E = 1e-5 W + 1e-8 E, E = Σ|Q| + Σ|W| + Σ ṁ c_ref ΔT_ref + Σ|ξ Δr h|."""
    scales = energy_scales(POLICY)
    e = 1.0e6 + 2.0e5 + 2.0 * 2.0e3 * 100.0 + 3.0e4
    assert energy_tolerance(scales, (-1.0e6,), (2.0e5,), (2.0,), (-3.0e4,)) == 1e-5 + 1e-8 * e
    assert energy_tolerance(scales) == 1e-5


def _shifted_lock():  # type: ignore[no-untyped-def]
    """l01's H2O with Δf h°(ig) + 1e6 J/mol (non-reacting: no reaction is declared)."""
    store = stack()
    ((ident, sha),) = legacy_lock(WATER, store).components(SUBSTREAM)
    edited = copy.deepcopy(dict(store.record(sha)))
    edited["formation"][0]["h"]["value"] = float(edited["formation"][0]["h"]["value"]) + 1.0e6
    outcome = identify(edited)
    assert outcome.errors == ()
    shifted = store.register(outcome, principal="tester").record_sha256
    assert shifted != sha
    return lock_of([(ident, shifted)], (), [method(WATER)], store)


def test_e_f4_5_scales_and_step_bounds_ignore_the_formation_enthalpy() -> None:
    """E-F4-5 (S7): every point scale and step bound is bitwise equal with Δf h° + 1e6 J/mol,
    while the shift itself moved by 1e6 J/mol (the control)."""
    base, shifted = model_of(WATER), model_of(WATER, ELEMENTAL, _shifted_lock())
    for model in (base, shifted):
        for pid, spec in (("tp", TP), ("ph", PH), ("ps", PS)):
            point(model, pid, spec, "VAPOR", 1)
    shift = {
        m: m._compositions[SUBSTREAM].provider.describe_method().shifts["H2O"]  # noqa: SLF001
        for m in (base, shifted)
    }
    assert shift[shifted] - shift[base] == 1.0e6
    for pid in ("tp", "ph", "ps"):
        a, b = base.point_scales(pid), shifted.point_scales(pid)
        assert _bits(a.row) == _bits(b.row) and _bits(a.enthalpy_step_per_kelvin) == _bits(
            b.enthalpy_step_per_kelvin
        )
    scales = energy_scales(POLICY)
    for step in (1.0, 25.0, 100.0):
        assert _bits(enthalpy_step_bound(scales, step)) == _bits(scales.capacity_ref * step)
    # The same physical state on both: the PH solve lands on the same T within the solve floor,
    # and the scaled residual (row scale from the policy) is reported on the same scale.
    t, p = 650.0, 1.0e6
    mass = 0.01801528
    h_a = base.evaluate("tp", (1.0, t, p)).values[1] / mass
    h_b = shifted.evaluate("tp", (1.0, t, p)).values[1] / mass
    ta = base.evaluate("ph", (1.0, h_a, p)).temperature
    tb = shifted.evaluate("ph", (1.0, h_b, p)).temperature
    assert abs(ta - t) <= 1e-9 and abs(tb - t) <= 1e-9
