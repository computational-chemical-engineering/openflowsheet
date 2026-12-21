"""The delegated route (F5-WO2b-3a; design note `F5-WO2b-design.md` 5.2, 5.3 last bullet, 5.4).

`phase.flash.flash` on a delegating method at more than one component with z > 0 is
`delegated_flash`: `native_flash` on the method's `DelegatedProvider`, opened by its own TP flash
(`provider_opening`). G5 (section 7): the implicit rows of a delegated PH point (wilson-ig-v2 and
pr-c1, both two-phase) against central differences of re-flashed points; R4 (ruling
LINE07-F5-WO2b1-R4): a wilson PH point with one z_c = 0 flashes with finite rows, its PS twin is
refused typed; and `flash()` on the methods without a delegated face (iapws95, coolprop-heos,
cubic.pr-v1) is unchanged, pinned bitwise at one state each (digests of the result's `repr`,
recorded at base 577b7944).
"""

from __future__ import annotations

import hashlib
import math
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

import numpy as np
import pytest
from numpy.typing import NDArray

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from compose_support import SUBSTREAM, composed, method  # noqa: E402
from m04_schema_fixtures import machine_class  # noqa: E402
from material_support import ELEMENTAL  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402
from x08_platform_support import BITWISE_HERE  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state, extensive  # noqa: E402
from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider  # noqa: E402
from openflowsheet.methods.delegated_face import DelegatedProvider, delegated_face  # noqa: E402
from openflowsheet.methods.native import compose_method  # noqa: E402
from openflowsheet.phase.flash import (  # noqa: E402
    delegated_flash,
    flash,
    native_target,
    provider_opening,
)
from openflowsheet.phase.multiphase import implicit_rows  # noqa: E402
from openflowsheet.phase.types import (  # noqa: E402
    EquilibriumResult,
    FlashBasis,
)
from openflowsheet.thermo import PropertyRequest  # noqa: E402

TP: Final = (("T", "temperature"), ("P", "pressure"))
PH: Final = (("h", "enthalpy_flow"), ("P", "pressure"))
PS: Final = (("s", "entropy_flow"), ("P", "pressure"))
WILSON: Final = "composed.wilson-ig-v2"
PR_C1: Final = "composed.pr-c1-v1"
#: G5's states (design note section 2): (method, z, T, P, molar masses).
STATES: Final = {
    WILSON: ((0.3, 0.3, 0.4), 350.0, 1e5, (0.03204, 0.04607, 0.018015)),
    PR_C1: ((1e-5, 1e-5, 1 - 4e-5, 1e-5, 1e-5), 240.0, 5e5, (0.002, 0.028, 0.017, 0.04, 0.016)),
}
#: G5's gate: 1e-6 relative.
G5_TOL: Final = 1e-6
#: Central-difference steps (test only): 1e-5 of the input, 1e-2 of an amount below 1e-3 of the
#: total. Measured on pr-c1 (beta_V 5e-5): at 1e-4 of NH3's amount or of H the vapour's
#: d n_NH3 misses by 6.9e-6 and 7.5e-6 and falls as the step squared (truncation); its lights at
#: 1e-5 of their own size leave T's difference roundoff-bound (about 2 ulp of 240 K over a
#: 1.2e-7 K change).
REL_STEP: Final = 1e-5
LIGHT_STEP: Final = 1e-2
LIGHT: Final = 1e-3
#: An entry whose re-flashed amounts are bitwise equal on both sides (difference exactly 0.0) is
#: an analytic zero: pr-c1's vapour lights equal their feed, so d n_V,light / d(anything but
#: n_light) is 0, computed as solve roundoff (worst 4.7e-11 of its block's column). Its analytic
#: entry must lie within this fraction of the largest entry of its phase block's column.
ZERO_FLOOR: Final = 1e-9


def _context(provider: ComposedProvider, identifier: str) -> EvaluationContext:
    return EvaluationContext(identifier, provider.describe().data_sha256)


def _enthalpy(
    provider: ComposedProvider, identifier: str, z: Sequence[float], t: float, p: float
) -> float:
    """H on the convention of the TP point (z, t, p): Σ over its phases of their extensive h."""
    basis = FlashBasis((1.0,) * len(z))
    face = delegated_face(provider)
    assert face is not None
    _, found = delegated_flash((*z, t, p), TP, "method", DelegatedProvider(face), basis)
    total = 0.0
    context = _context(provider, identifier)
    for slot in found.slots:
        result = evaluate_state(provider, slot.model, slot.n, t, p, ("h",), context)
        assert not isinstance(result, str), result
        total += extensive(provider, "h", result, slot.n)[0]
    return total


def _rows(
    provider: DelegatedProvider, inputs: tuple[float, ...], basis: FlashBasis
) -> tuple[EquilibriumResult, NDArray[np.float64], NDArray[np.float64]]:
    """The PH point at `inputs`: the result, dT/d(inputs) and d n_{p,c}/d(inputs) (p, c, j)."""
    count = len(basis.molar_masses)
    result, found = delegated_flash(inputs, PH, "method", provider, basis)
    n = inputs[:count]
    target, d_target = native_target(provider, "h", "enthalpy_flow", inputs[count], n, basis)
    rows = implicit_rows(
        provider.face, found.slots, np.asarray(n), inputs[count + 1], found.temperature, "PH",
        target, d_target,
    )  # fmt: skip
    return result, rows.temperature, rows.amounts


@pytest.mark.parametrize("identifier", [WILSON, PR_C1])
def test_g5_implicit_rows_are_the_re_flashed_differences(identifier: str) -> None:
    """G5: dT/d(inputs) and d n_p/d(inputs) of a delegated two-phase PH point agree with central
    differences of points re-flashed through `flash()` within 1e-6 relative."""
    z, t, p, masses = STATES[identifier]
    provider = composed(identifier)
    basis = FlashBasis(masses)
    face = delegated_face(provider)
    assert face is not None
    delegated = DelegatedProvider(face)
    x0 = (*z, _enthalpy(provider, identifier, z, t, p), p)
    result, d_t, d_n = _rows(delegated, x0, basis)
    assert [phase.family for phase in result.signature] == ["VAPOR", "LIQUID"]
    # the rows the result reports are these (the implicit rows `native_flash` reads)
    assert result.temperature_row == tuple(float(x) for x in d_t)
    for k, row in enumerate(result.amount_rows):
        assert row == tuple(float(x) for x in d_n[k].sum(axis=0))
    count = len(z)
    worst_t, worst_zero, worst_n = 0.0, 0.0, [0.0] * len(result.phases)
    for j, x in enumerate(x0):
        small = j < count and x < LIGHT * sum(z)
        step = (LIGHT_STEP if small else REL_STEP) * abs(x)
        up, down = list(x0), list(x0)
        up[j] += step
        down[j] -= step
        hi = flash(tuple(up), PH, "method", provider, basis)
        lo = flash(tuple(down), PH, "method", provider, basis)
        assert hi.signature == lo.signature == result.signature
        fd = (hi.temperature - lo.temperature) / (2 * step)
        worst_t = max(worst_t, abs(fd - d_t[j]) / abs(d_t[j]))
        for k in range(len(result.phases)):
            scale = float(np.max(np.abs(d_n[k, :, j])))
            for c in range(count):
                fd = (hi.phases[k].n[c] - lo.phases[k].n[c]) / (2 * step)
                analytic = float(d_n[k, c, j])
                if fd == 0.0:
                    zero = abs(analytic) / scale if scale > 0.0 else 0.0
                    worst_zero = max(worst_zero, zero)
                    continue
                worst_n[k] = max(worst_n[k], abs(fd - analytic) / abs(analytic))
    print(
        f"G5 {identifier}: worst dT {worst_t:.3e}, worst dn_p {[f'{e:.3e}' for e in worst_n]}, "
        f"worst analytic zero {worst_zero:.3e} of its column"
    )
    assert worst_t <= G5_TOL
    assert max(worst_n) <= G5_TOL
    assert worst_zero <= ZERO_FLOOR


def _wilson_zero() -> tuple[ComposedProvider, FlashBasis, tuple[float, ...], float, float]:
    """R4's state: wilson at 355 K, 1e5 Pa, z (0.5, 0, 0.5) (two-phase), and its H and S."""
    provider = composed(WILSON)
    z, t, p = (0.5, 0.0, 0.5), 355.0, 1e5
    basis = FlashBasis(STATES[WILSON][3])
    face = delegated_face(provider)
    assert face is not None
    _, found = delegated_flash((*z, t, p), TP, "method", DelegatedProvider(face), basis)
    assert len(found.slots) == 2
    description = provider.describe_method()
    components = provider.describe().components
    h_total = s_total = 0.0
    for slot in found.slots:
        state = EvaluationState(slot.n, t, p)
        request = PropertyRequest(state, slot.model, ("h", "s"), ("T", "P"))  # type: ignore[arg-type]
        result = provider.evaluate_phase(request, _context(provider, WILSON))
        assert result.status == "ok", result.message
        amount = sum(slot.n)
        h_total += amount * result.values["h"]
        s_total += amount * result.values["s"]
        for a, c in zip(slot.n, components, strict=True):
            h_total += a * description.shifts.get(c, 0.0)
            s_total += a * description.entropy_shifts.get(c, 0.0)
    return provider, basis, z, h_total, s_total


def test_r4_wilson_ph_with_a_zero_amount_flashes_with_finite_rows() -> None:
    """R4 (ruling LINE07-F5-WO2b1-R4): one z_c = 0, PH: the face's split call answers h and ln φ,
    the point flashes two-phase, the zero component stays +0.0 and every row is finite."""
    provider, basis, z, h_total, _ = _wilson_zero()
    result = flash((*z, h_total, 1e5), PH, "method", provider, basis)
    assert [phase.family for phase in result.signature] == ["VAPOR", "LIQUID"]
    for phase in result.phases:
        assert math.copysign(1.0, phase.n[1]) == 1.0 and phase.n[1] == 0.0
    assert all(math.isfinite(x) for x in result.temperature_row)
    assert all(math.isfinite(x) for row in result.amount_rows for x in row)


def test_r4_wilson_ps_with_a_zero_amount_flashes_with_finite_rows() -> None:
    """R4's PS twin (F6GAP GAP-2, `docs/derivations/F6GAP-rulings.md` §3; it was refused
    `flash:PS:zero_amount` under DECISION F5-WO2b-3a-2): the zero component takes no part, the
    point flashes two-phase at the TP state's T, it stays +0.0 and every row is finite."""
    provider, basis, z, _, s_total = _wilson_zero()
    result = flash((*z, s_total, 1e5), PS, "method", provider, basis)
    assert [phase.family for phase in result.signature] == ["VAPOR", "LIQUID"]
    assert abs(result.temperature - 355.0) <= 1e-12 * 355.0
    for phase in result.phases:
        assert math.copysign(1.0, phase.n[1]) == 1.0 and phase.n[1] == 0.0
    assert all(math.isfinite(x) for x in result.temperature_row)
    assert all(math.isfinite(x) for row in result.amount_rows for x in row)


def test_provider_opening_is_the_methods_tp_flash() -> None:
    """5.2: one slot holding z bitwise at one phase; the provider's two phases at TWO_PHASE."""
    provider = composed(WILSON)
    face = delegated_face(provider)
    assert face is not None
    opening = provider_opening(provider, face.context)
    one = opening(np.array([0.5, 0.0, 0.5]), 345.0, 1e5)
    assert [(s.model, s.root, s.n) for s in one] == [("LIQUID", 0, (0.5, 0.0, 0.5))]
    two = opening(np.array(STATES[WILSON][0]), 350.0, 1e5)
    assert [s.model for s in two] == ["LIQUID", "VAPOR"]
    assert np.allclose(np.sum([s.n for s in two], axis=0), STATES[WILSON][0], rtol=0, atol=1e-15)


#: `flash()` at one state per method without a delegated face: sha256 of `repr(result)`,
#: recorded at base 577b7944 (x86_64 Linux) and at this order's head (equal).
PINS: Final = {
    ("composed.iapws95-v1", "TP"):
        "2b1640687c3b9574bc0b68aa892c24d1b9e76fcdb7cb5d5b082e5b168226fdc6",
    ("composed.iapws95-v1", "PH"):
        "5f229016c942fb9feb6f515c88808585a5ba87eb13a34b18baf5f5949bcb78ff",
    ("composed.coolprop-heos-v1", "TP"):
        "0c0c413b9f184b654f09c94f4026939fab4de2a14bdab4317b4d5c91a9703460",
    ("composed.coolprop-heos-v1", "PH"):
        "5065f3a2e4fa05f35884b385fd5d9604056ca3efa3e21b826bcae0f2fcbac2fe",
    # STAB1 (re-taken on wp/STAB1, ADR 0080 D4): 6960479b... -> 8337c97f..., the phase report's
    # `trial_set` word (F5-trials-v2, migration impact "Moved"); v1 forced reproduces 6960479b
    ("cubic.pr-v1", "TP"):
        "8337c97f39b8c738b19c5c278a25795ea0b29ea34054111e9d7278b31578b722",
}  # fmt: skip
#: The machine class the PR digest is judged on (`m04_schema_fixtures.machine_class()`): the flash
#: runs LAPACK (`lstsq`, `solve`, `eigh`), whose last bits depend on the OpenBLAS kernel chosen at
#: load time (DECISION PERF-pins-1, RR-pins-1).
PINNED_ON: Final = "x86_64/Haswell"


def _digest(result: EquilibriumResult) -> str:
    return hashlib.sha256(repr(result).encode()).hexdigest()


@pytest.mark.parametrize(
    ("identifier", "phase", "dh"),
    [("composed.iapws95-v1", "LIQUID", 20000.0), ("composed.coolprop-heos-v1", "VAPOR", -10000.0)],
)
def test_one_component_methods_flash_bitwise_as_before(
    identifier: str, phase: str, dh: float
) -> None:
    """iapws95 and coolprop-heos (C = 1, no delegated face): TP at 300 K, 1e5 Pa and PH two-phase
    (the saturation route) are bitwise the base's. The digests are of floats recorded on Linux
    x86-64 and are compared there only (aarch64: coolprop-heos PH differs; ADR 0007 D2, X08-CI1);
    the route is asserted everywhere."""
    if identifier == "composed.coolprop-heos-v1":
        require_coolprop()  # the coolprop extra (S07 spec §17.4); CI installs it on Linux only
    provider = composed(identifier)
    assert delegated_face(provider) is None
    basis = FlashBasis((0.018,))
    tp = flash((1.0, 300.0, 1e5), TP, "method", provider, basis)
    assert not BITWISE_HERE or _digest(tp) == PINS[(identifier, "TP")]
    context = _context(provider, identifier)
    found = evaluate_state(provider, phase, (1.0,), 300.0, 1e5, ("h",), context)
    assert not isinstance(found, str), found
    h_total = extensive(provider, "h", found, (1.0,))[0] + dh
    ph = flash((1.0, h_total, 1e5), PH, "method", provider, basis)
    assert ph.route == "saturation"
    assert not BITWISE_HERE or _digest(ph) == PINS[(identifier, "PH")]


def test_native_method_flashes_bitwise_as_before() -> None:
    """cubic.pr-v1 (native): TP at 300 K, 5e5 Pa, z (0.5, 0.5) is bitwise the base's."""
    provider = compose_method(
        method("cubic.pr-v1"), x08_lock(("W", "H")), SUBSTREAM, convention=ELEMENTAL
    )
    assert delegated_face(provider) is None
    result = flash((0.5, 0.5, 300.0, 5e5), TP, "method", provider, FlashBasis((0.018, 0.018)))
    if machine_class() == PINNED_ON:
        assert _digest(result) == PINS[("cubic.pr-v1", "TP")]
