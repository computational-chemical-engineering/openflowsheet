"""F6GAP GAP-2: a component at exactly zero amount in a delegated PS point
(`docs/derivations/F6GAP-rulings.md` §3; assertions F6GAP.G2.3-G2.6, G2.8; G2.1-2 are in
`tests/test_s11_wilson_v2.py`'s A78 test, G2.7 the unchanged suites, G2.9 the end measurement).

Method `composed.wilson-ig-v2`, z (0.4, +0.0, 0.6). S_target of a round trip is the TP flash's
Σ_p n_p s_p + Σ_c n_c Δs_c on the method's convention (as `_wilson_zero` forms it).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from compose_support import composed  # noqa: E402
from test_delegated_route import PS, TP, WILSON, _context  # noqa: E402
from test_delegated_verifier import _failed, _judge, _point, _slot, _with  # noqa: E402

from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider  # noqa: E402
from openflowsheet.methods.delegated_face import DelegatedProvider, delegated_face  # noqa: E402
from openflowsheet.phase.flash import delegated_flash, flash  # noqa: E402
from openflowsheet.phase.types import EquilibriumResult, FlashBasis, FlashRefusedError  # noqa: E402
from openflowsheet.thermo import PropertyRequest, PropertyResult  # noqa: E402

Z: Final = (0.4, 0.0, 0.6)
BASIS: Final = FlashBasis((0.03204, 0.04607, 0.018015))
#: (id, T0, P, signature of the TP flash) of the ruling's round trips.
STATES: Final = (("Z1", 380.0, 5e4, ["VAPOR"]), ("Z2", 357.0, 9e4, ["VAPOR", "LIQUID"]))
REL: Final = 1e-12
FD_STEP: Final = 1e-5
FD_TOL: Final = 1e-6
#: G2.4's traces (a, b) and its trace identity's tolerance (rulings A1 §9.1).
TRACES: Final = (1e-300, 1e-12)
IDENTITY_REL: Final = 1e-10
#: The exact SI value N_A k, the provider's own constant (`thermo/wilson_ig.py`).
R_GAS: Final = 8.31446261815324


def _entropy(provider: ComposedProvider, z: tuple[float, ...], t: float, p: float) -> float:
    """S_target at (z, T, P): the TP flash's phases' Σ n_p s_p plus the convention's shifts."""
    face = delegated_face(provider)
    assert face is not None
    _, found = delegated_flash((*z, t, p), TP, "method", DelegatedProvider(face), BASIS)
    shifts = provider.describe_method().entropy_shifts
    total = 0.0
    for slot in found.slots:
        request = PropertyRequest(EvaluationState(slot.n, t, p), slot.model, ("s",), ())  # type: ignore[arg-type]
        result = provider.evaluate_phase(request, _context(provider, WILSON))
        assert result.status == "ok", result.message
        total += sum(slot.n) * result.values["s"]
        for amount, c in zip(slot.n, provider.describe().components, strict=True):
            total += amount * shifts.get(c, 0.0)
    return total


def _ps(provider: Any, z: tuple[float, ...], s: float, p: float) -> EquilibriumResult:
    return flash((*z, s, p), PS, "method", provider, BASIS)


@pytest.fixture(scope="module")
def wilson() -> ComposedProvider:
    return composed(WILSON)


@pytest.mark.parametrize(("name", "t0", "p", "families"), STATES)
def test_g2_3_ps_round_trip(
    wilson: ComposedProvider, name: str, t0: float, p: float, families: list[str]
) -> None:
    """G2.3: served; T within 1e-12 rel of T0; the TP flash's signature and amounts; every
    phase's C2H5OH amount +0.0."""
    tp = flash((*Z, t0, p), TP, "method", wilson, BASIS)
    result = _ps(wilson, Z, _entropy(wilson, Z, t0, p), p)
    assert [phase.family for phase in result.signature] == families
    assert result.signature == tp.signature
    rel = abs(result.temperature - t0) / t0
    worst = max(
        abs(a - b)
        for ps, at_tp in zip(result.phases, tp.phases, strict=True)
        for a, b in zip(ps.n, at_tp.n, strict=True)
    )
    print(f"G2.3 {name}: T rel {rel:.2e}, amounts worst {worst:.2e} mol/s")
    assert rel <= REL and worst <= REL
    for outlet in result.phases:
        assert outlet.n[1] == 0.0 and math.copysign(1.0, outlet.n[1]) == 1.0


@pytest.mark.parametrize(("name", "t0", "p", "families"), STATES)
def test_g2_4_exactness(
    wilson: ComposedProvider, name: str, t0: float, p: float, families: list[str]
) -> None:
    """G2.4: absent iff exactly 0.0: the C2H5OH column of T's row is 0.0 at +0.0; T(+0.0)
    within 1e-12 rel of T(1e-300); -0.0 gives +0.0's result bitwise."""
    s = _entropy(wilson, Z, t0, p)
    zero = _ps(wilson, Z, s, p)
    assert zero.temperature_row[1] == 0.0
    trace = _ps(wilson, (0.4, 1e-300, 0.6), s, p)
    assert abs(zero.temperature - trace.temperature) <= REL * trace.temperature
    assert repr(_ps(wilson, (0.4, -0.0, 0.6), s, p)) == repr(zero)


def _trace_columns(
    provider: ComposedProvider, t0: float, p: float, trace: float
) -> tuple[EquilibriumResult, float, float]:
    """The PS point at the trace with the +0.0 point's S_target; T's C2H5OH and S columns."""
    found = _ps(provider, (0.4, trace, 0.6), _entropy(provider, Z, t0, p), p)
    return found, found.temperature_row[1], found.temperature_row[3]


@pytest.mark.parametrize("trace", TRACES)
@pytest.mark.parametrize(("name", "t0", "p", "families"), STATES)
def test_g2_4_a_trace_takes_part(
    wilson: ComposedProvider, name: str, t0: float, p: float, families: list[str], trace: float
) -> None:
    """G2.4 (amended A1, rulings §9.1): a trace amount is a three-component point with the +0.0
    point's signature; T's C2H5OH column c and S column s finite and nonzero."""
    found, c, s = _trace_columns(wilson, t0, p, trace)
    print(f"G2.4 {name}: trace {trace:.0e}: c {c!r}, s {s!r}")
    assert [phase.family for phase in found.signature] == families
    assert math.isfinite(c) and c != 0.0
    assert math.isfinite(s) and s != 0.0


@pytest.mark.parametrize(("name", "t0", "p", "families"), STATES)
def test_g2_4_the_trace_identity(
    wilson: ComposedProvider, name: str, t0: float, p: float, families: list[str]
) -> None:
    """G2.4 (amended A1, rulings §9.1): c/s = -(dS/dn_c)_{T,P,eq} carries -R ln t, so
    c/s at 1e-300 minus c/s at 1e-12 is R ln(1e-300/1e-12) within 1e-10 rel."""
    a, b = TRACES
    _, c_a, s_a = _trace_columns(wilson, t0, p, a)
    _, c_b, s_b = _trace_columns(wilson, t0, p, b)
    difference = c_a / s_a - c_b / s_b
    expected = R_GAS * (math.log(a) - math.log(b))
    rel = abs(difference - expected) / abs(expected)
    print(f"G2.4 {name}: difference {difference!r}, expected {expected!r}, rel {rel:.1e}")
    assert rel <= IDENTITY_REL


@pytest.mark.parametrize(("name", "t0", "p", "families"), STATES)
def test_g2_5_rows_against_central_differences(
    wilson: ComposedProvider, name: str, t0: float, p: float, families: list[str]
) -> None:
    """G2.5: T's columns n_CH3OH, n_H2O, S, P and the phase-amount rows against second-order
    central differences of re-flashed PS points (C2H5OH held at +0.0, relative step 1e-5):
    worst <= 1e-6 (T elementwise; amounts against the column's scale); every row finite;
    Σ_p ∂n_p/∂n_c = 1 within 1e-12 for a present c."""
    s = _entropy(wilson, Z, t0, p)
    base = (*Z, s, p)
    result = _ps(wilson, Z, s, p)
    rows = (result.temperature_row, *result.amount_rows)
    assert all(math.isfinite(x) for row in rows for x in row)
    worst_t = worst_n = 0.0
    for j in (0, 2, 3, 4):
        step = FD_STEP * abs(base[j])
        hi = list(base)
        lo = list(base)
        hi[j] += step
        lo[j] -= step
        up = _ps(wilson, tuple(hi[:3]), hi[3], hi[4])
        down = _ps(wilson, tuple(lo[:3]), lo[3], lo[4])
        fd_t = (up.temperature - down.temperature) / (2 * step)
        worst_t = max(worst_t, abs(fd_t - result.temperature_row[j]) / abs(fd_t))
        # an analytically zero entry (one phase: ∂n_V/∂S, ∂n_V/∂P) is judged against the
        # input's own scale n/|x_j| (DECISION F6GAP-2)
        scale = max(max(abs(row[j]) for row in result.amount_rows), sum(Z) / abs(base[j]))
        for k, row in enumerate(result.amount_rows):
            fd_n = (sum(up.phases[k].n) - sum(down.phases[k].n)) / (2 * step)
            worst_n = max(worst_n, abs(fd_n - row[j]) / scale)
    for c in (0, 2):
        assert abs(sum(row[c] for row in result.amount_rows) - 1.0) <= REL
    print(f"G2.5 {name}: worst dT {worst_t:.2e}, worst dn_p {worst_n:.2e} (column scale)")
    assert worst_t <= FD_TOL and worst_n <= FD_TOL


class _Refusing(ComposedProvider):
    """A delegate stub (`tests/f5/test_delegated_face.py`'s retry stub, with the pre-F6GAP
    rule): wilson-ig-v2, but `s` with any n-derivative refused `derivative_singular` while any
    amount is zero, so the face's R4 split gives s's n-columns NaN."""

    def __init__(self, inner: ComposedProvider) -> None:
        self.inner = inner

    def describe(self):  # type: ignore[no-untyped-def]
        return self.inner.describe()

    def describe_method(self):  # type: ignore[no-untyped-def]
        return self.inner.describe_method()

    def flash(self, request, context):  # type: ignore[no-untyped-def]
        return self.inner.flash(request, context)

    def evaluate_phase(self, request, context):  # type: ignore[no-untyped-def]
        components = self.describe().components
        zero = [c for c, a in zip(components, request.state.n, strict=True) if a == 0.0]
        if (
            "s" in request.properties
            and zero
            and any(d.startswith("n_") for d in request.derivatives)
        ):
            return PropertyResult(
                status="unsupported",
                phase_signature=None,
                values={},
                message=f"derivative_singular: ds/dn_{zero[0]} at n_{zero[0]} = 0",
            )
        return self.inner.evaluate_phase(request, context)


@pytest.mark.parametrize(("name", "t0", "p", "families"), STATES)
def test_g2_6_a_delegate_that_cannot_answer_is_refused(
    wilson: ComposedProvider, name: str, t0: float, p: float, families: list[str]
) -> None:
    """G2.6: with a delegate that refuses ds/dn at a zero amount the PS point is refused exactly
    `construct_unavailable(flash:PS:zero_amount, design-lane)`; no NaN row is returned."""
    with pytest.raises(FlashRefusedError) as raised:
        _ps(_Refusing(wilson), Z, _entropy(wilson, Z, t0, p), p)
    assert raised.value.coded.code == "construct_unavailable"
    assert dict(raised.value.coded.params) == {
        "construct": "flash:PS:zero_amount",
        "foundation": "design-lane",
    }


def test_g2_8_certificate(wilson: ComposedProvider) -> None:
    """G2.8: the Z1 PS point's own claim passes the rows of a full-support point; 1e-6 mol/s
    C2H5OH added to the vapour fails `balance`."""
    _, t0, p, _ = STATES[0]
    s = _entropy(wilson, Z, t0, p)
    face = delegated_face(wilson)
    assert face is not None
    _, found = delegated_flash((*Z, s, p), PS, "method", DelegatedProvider(face), BASIS)
    point, entry = _point("z1-ps", found, Z, ("s", s))
    rows = _judge(wilson, WILSON, point, entry)
    assert _failed(rows) == set()
    assert rows["spec"].result == "pass"
    vapour = _slot(point, "VAPOR")
    compositions = [list(x) for x in point.compositions]
    compositions[vapour][1] += 1e-6
    assert "balance" in _failed(_judge(wilson, WILSON, _with(point, compositions), entry))
