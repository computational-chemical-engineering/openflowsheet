"""F5-WO2b-1: the delegated face (`methods/delegated_face.py`; design note `F5-WO2b-design.md`
section 5.1, gates G1, G2, G3 of section 7).

- **G1** face = delegate, bitwise: at 20 states (both methods, both phases; section 2's splits
  and the coverage states of `benchmarks/f6/coverage-bases.yaml`) every face value and
  derivative is the `evaluate_phase` float.
- **G2** derivatives: test-only central differences of the delegate's values (T, P steps 1e-6
  relative, n step 1e-7 n_tot) agree with d_t, d_p, d_n within 1e-6 relative + 1e-9 absolute;
  homogeneity |Σ_j n_j d_n[., j]| <= 1e-12 max|d_n| n_tot.
- **G3** pr-c1's support pin and the methods without a face.
- The `derivative_singular` retry (R4) and a refused root.
"""

from __future__ import annotations

import math
import struct
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM, composed, method  # noqa: E402
from material_support import ELEMENTAL  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider  # noqa: E402
from openflowsheet.methods.delegated_face import (  # noqa: E402
    SUPPORTS,
    WILSON_SKIPPED,
    DelegatedFace,
    DelegatedProvider,
    delegated_face,
)
from openflowsheet.methods.native import compose_method  # noqa: E402
from openflowsheet.methods.phase_model import Field, PhaseModelValues  # noqa: E402
from openflowsheet.thermo import (  # noqa: E402
    FlashRequest,
    PropertyRequest,
    PropertyResult,
    StreamState,
)

PR_C1: Final = "composed.pr-c1-v1"
WILSON: Final = "composed.wilson-ig-v2"
#: Section 2's pins (240 K, 5e5 Pa, pure NH3 liquid).
LNPHI_NH3: Final = -1.6100082029076006
DLNPHI_NH3_DT: Final = 0.049704256721791976
#: G2's tolerances and steps (section 7).
RELATIVE: Final = 1e-6
ABSOLUTE: Final = 1e-9
STEP_TP: Final = 1e-6
#: DECISION F5-WO2b-1-4: n step 1e-5 n_tot, not the note's 1e-7. At 1e-7 the difference is
#: roundoff-bound (worst error over tolerance 3.48, wilson h; 2.13, pr-c1 ln φ), falling as the
#: step grows (0.78 at 1e-6, 0.025 at 1e-5): the instrument's noise, not the derivative's.
STEP_N: Final = 1e-5
HOMOGENEITY: Final = 1e-12

type State = tuple[str, float, float, tuple[float, ...]]


def _bits(x: float) -> bytes:
    return struct.pack("<d", x)


def _split(provider: ComposedProvider, t: float, p: float, z: Sequence[float]) -> list[State]:
    """The provider's own TP flash at (z, t, p): one state per phase it returns."""
    found = provider.flash(
        FlashRequest(StreamState(n=tuple(z), temperature=t, pressure=p)), _face(provider).context
    )
    assert found.status == "ok" and found.phase_signature == "TWO_PHASE", found.message
    assert found.liquid is not None and found.vapor is not None
    return [("LIQUID", t, p, tuple(found.liquid.n)), ("VAPOR", t, p, tuple(found.vapor.n))]


def _face(provider: ComposedProvider) -> DelegatedFace:
    face = delegated_face(provider)
    assert face is not None
    return face


def _states() -> dict[str, list[State]]:
    """G1's 20 states: 10 per method, both phases each."""
    pr = composed(PR_C1)
    light = [(1e-5, 1e-5, 1 - 4e-5, 1e-5, 1e-5), (1e-8, 1e-8, 1 - 4e-8, 1e-8, 1e-8)]
    prc1: list[State] = [
        ("VAPOR", 300.0, 1e5, (0.2,) * 5),  # coverage vapour
        ("VAPOR", 450.0, 3e7, (0.2,) * 5),  # coverage supercritical
        ("VAPOR", 260.0, 1e7, (0.3, 0.1, 0.5, 0.05, 0.05)),  # coverage two_phase feed
        *_split(pr, 260.0, 1e7, (0.3, 0.1, 0.5, 0.05, 0.05)),  # coverage two_phase split
        *_split(pr, 240.0, 5e5, light[0]),  # section 2, z_light 1e-5
        *_split(pr, 240.0, 5e5, light[1]),  # section 2, z_light 1e-8
        ("LIQUID", 240.0, 5e5, (0.0, 0.0, 1.0, 0.0, 0.0)),  # pure NH3 (G3)
    ]
    wi = composed(WILSON)
    z = (0.3, 0.3, 0.4)
    wilson: list[State] = [
        ("LIQUID", 320.0, 1e5, z),  # coverage liquid
        ("VAPOR", 320.0, 1e5, z),
        ("VAPOR", 390.0, 1e5, z),  # coverage vapour
        ("LIQUID", 390.0, 1e5, z),
        ("LIQUID", 350.0, 1e5, z),  # coverage two_phase feed
        ("VAPOR", 350.0, 1e5, z),
        *_split(wi, 350.0, 1e5, z),  # coverage two_phase split (section 2)
        ("LIQUID", 305.0, 4e4, (0.1, 0.6, 0.3)),
        ("VAPOR", 395.0, 1.9e5, (0.1, 0.6, 0.3)),
    ]
    return {PR_C1: prc1, WILSON: wilson}


STATES: Final = _states()


def _direct(face: DelegatedFace, state: State, items: Sequence[str]) -> PropertyResult:
    """The delegate's own answer at `state` with T, P, n derivatives (G1's reference)."""
    phase, t, p, n = state
    flows = tuple(f"n_{c}" for c in face.components)
    return face.provider.evaluate_phase(
        PropertyRequest(EvaluationState(n, t, p), phase, tuple(items), ("T", "P", *flows)),  # type: ignore[arg-type]
        face.context,
    )


def _items(face: DelegatedFace, phase: str) -> tuple[str, ...]:
    properties = face.provider.describe().properties
    return (
        *(item for item in ("h", "s", "v") if item in properties),
        *(f"lnphi_{c}" for c in face.support(phase)),
    )


def _evaluate(face: DelegatedFace, phase: str, states: Sequence[State]) -> PhaseModelValues:
    """The face at `states` (all of `phase`) in one vectorised call."""
    return face.evaluate(
        phase,
        np.array([s[1] for s in states]),
        np.array([s[2] for s in states]),
        np.array([s[3] for s in states], dtype=float),
    )


def _slots(face: DelegatedFace, values: PhaseModelValues, item: str, k: int) -> list[float]:
    """(value, d_t, d_p, d_n...) of `item` at point k, from the face's fields."""
    components = face.components
    if item.startswith("lnphi_"):
        i = components.index(item.removeprefix("lnphi_"))
        field, at = values.ln_phi, (0, k, i)
    else:
        field, at = getattr(values, item), (0, k)
    return [
        float(field.value[at]),
        float(field.d_t[at]),
        float(field.d_p[at]),
        *(float(field.d_n[(*at, j)]) for j in range(len(components))),
    ]


@pytest.mark.parametrize("identifier", [PR_C1, WILSON])
def test_g1_face_is_the_delegate_bitwise(identifier: str) -> None:
    face = _face(composed(identifier))
    compared = 0
    for phase in ("LIQUID", "VAPOR"):
        states = [s for s in STATES[identifier] if s[0] == phase]
        assert states, (identifier, phase)
        values = _evaluate(face, phase, states)
        assert values.present.shape == (1, len(states))
        assert np.isnan(values.character).all() and np.isnan(values.rho.value).all()
        items = _items(face, phase)
        for k, state in enumerate(states):
            reference = _direct(face, state, items)
            assert reference.status == "ok", (state, reference.message)
            assert bool(values.present[0, k])
            flows = [f"n_{c}" for c in face.components]
            for item in items:
                row = reference.derivatives[item]
                expected = [reference.values[item], row["T"], row["P"], *(row[f] for f in flows)]
                found = _slots(face, values, item, k)
                assert [_bits(x) for x in found] == [_bits(x) for x in expected], (state, item)
                compared += len(found)
            for c in face.components:
                if c not in face.support(phase):
                    assert all(math.isnan(x) for x in _slots(face, values, f"lnphi_{c}", k))
            for item in ("s", "v"):
                if item not in items:
                    assert all(math.isnan(x) for x in _slots(face, values, item, k))
    assert sum(1 for _ in STATES[identifier]) == 10
    assert compared > 0


def _value(face: DelegatedFace, state: State, item: str) -> float:
    phase, t, p, n = state
    result = face.provider.evaluate_phase(
        PropertyRequest(EvaluationState(n, t, p), phase, (item,)),  # type: ignore[arg-type]
        face.context,
    )
    assert result.status == "ok", (state, item, result.message)
    return result.values[item]


def _inside(face: DelegatedFace, state: State) -> bool:
    domain = face.provider.describe().domain
    (t_low, t_high), (p_low, p_high) = domain["T"], domain["P"]
    return t_low <= state[1] <= t_high and p_low <= state[2] <= p_high


def g2_errors(identifier: str) -> tuple[dict[str, float], dict[str, float], float]:
    """G2 at every G1 state of `identifier`: per field the worst |fd - analytic| over its
    tolerance (<= 1 passes) and the worst relative error, and the worst homogeneity ratio
    |Σ_j n_j d_n[., j]| / (max|d_n| n_tot) (<= 1e-12 passes). An n-column at a zero amount
    has no two-sided difference and is skipped (the column is never an unknown), as is a T or P
    stencil that leaves the method's domain (pr-c1's supercritical coverage state is at its
    upper P bound)."""
    face = _face(composed(identifier))
    ratio: dict[str, float] = {}
    relative: dict[str, float] = {}
    homogeneity = 0.0
    for state in STATES[identifier]:
        phase, t, p, n = state
        values = _evaluate(face, phase, [state])
        total = sum(n)
        for item in _items(face, phase):
            found = _slots(face, values, item, 0)
            analytic, d_n = found[1:3], found[3:]
            steps: list[tuple[State, State, float]] = [
                ((phase, t * (1 + STEP_TP), p, n), (phase, t * (1 - STEP_TP), p, n), t * STEP_TP),
                ((phase, t, p * (1 + STEP_TP), n), (phase, t, p * (1 - STEP_TP), n), p * STEP_TP),
            ]
            columns = [j for j, amount in enumerate(n) if amount > STEP_N * total]
            for j in columns:
                h = STEP_N * total
                up = tuple(a + h if i == j else a for i, a in enumerate(n))
                down = tuple(a - h if i == j else a for i, a in enumerate(n))
                steps.append(((phase, t, p, up), (phase, t, p, down), h))
                analytic.append(d_n[j])
            for (plus, minus, h), exact in zip(steps, analytic, strict=True):
                if not (_inside(face, plus) and _inside(face, minus)):
                    continue
                fd = (_value(face, plus, item) - _value(face, minus, item)) / (2 * h)
                error = abs(fd - exact)
                family = item if not item.startswith("lnphi_") else "lnphi"
                ratio[family] = max(
                    ratio.get(family, 0.0), error / (RELATIVE * abs(exact) + ABSOLUTE)
                )
                if exact != 0.0:
                    relative[family] = max(relative.get(family, 0.0), error / abs(exact))
            scale = max(abs(x) for x in d_n) * total
            if scale > 0.0:
                euler = abs(math.fsum(a * d for a, d in zip(n, d_n, strict=True)))
                homogeneity = max(homogeneity, euler / scale)
    return ratio, relative, homogeneity


@pytest.mark.parametrize("identifier", [PR_C1, WILSON])
def test_g2_derivatives_against_central_differences(identifier: str) -> None:
    ratio, _, homogeneity = g2_errors(identifier)
    assert set(ratio) >= {"h", "lnphi"}
    assert all(value <= 1.0 for value in ratio.values()), ratio
    assert homogeneity <= HOMOGENEITY, homogeneity


def test_g3_pr_c1_support_pin() -> None:
    assert SUPPORTS == {PR_C1: {"LIQUID": ("NH3",)}}
    face = _face(composed(PR_C1))
    assert face.supports == {"LIQUID": ("NH3",)}
    assert face.support("VAPOR") == face.components
    assert face.phase_models == ("LIQUID", "VAPOR") and face.fluid_model == "split"
    pure: State = ("LIQUID", 240.0, 5e5, (0.0, 0.0, 1.0, 0.0, 0.0))
    refused = _direct(face, pure, ("lnphi_H2",))
    assert refused.status == "unsupported"
    assert refused.message.startswith("light_gas_in_liquid:")
    values = _evaluate(face, "LIQUID", [pure])
    nh3 = face.components.index("NH3")
    assert _bits(float(values.ln_phi.value[0, 0, nh3])) == _bits(LNPHI_NH3)
    assert _bits(float(values.ln_phi.d_t[0, 0, nh3])) == _bits(DLNPHI_NH3_DT)
    assert (values.ln_phi.d_n[0, 0, nh3] == 0.0).all()
    for c in face.components:
        if c != "NH3":
            assert np.isnan(values.ln_phi.value[0, 0, face.components.index(c)])


def test_g3_no_face_outside_c_gt_1_delegating_split() -> None:
    for identifier in ("composed.iapws95-v1", "composed.coolprop-heos-v1"):
        provider = composed(identifier)
        assert len(provider.describe().components) == 1
        assert delegated_face(provider) is None
    native = compose_method(
        method("cubic.pr-v1"), x08_lock(("W", "H")), SUBSTREAM, convention=ELEMENTAL
    )
    assert delegated_face(native) is None


def test_no_wilson_k_source() -> None:
    """The face offers none of D2's Wilson K sources (`phase.trials.k_values` reads them)."""
    for identifier in (PR_C1, WILSON):
        face = _face(composed(identifier))
        assert all(getattr(face, name, None) is None for name in WILSON_SKIPPED)


def test_refused_root() -> None:
    """pr-c1's LIQUID at amounts with a light > 0 is refused: absent, NaN, message kept; the
    other point of the same call is answered."""
    face = _face(composed(PR_C1))
    feed: State = ("LIQUID", 240.0, 5e5, (1e-5, 1e-5, 1 - 4e-5, 1e-5, 1e-5))
    pure: State = ("LIQUID", 240.0, 5e5, (0.0, 0.0, 1.0, 0.0, 0.0))
    values = _evaluate(face, "LIQUID", [feed, pure])
    assert values.present.tolist() == [[False, True]]
    for field in (values.h, values.v, values.ln_phi):
        assert np.isnan(field.value[0, 0]).all() and np.isnan(field.d_n[0, 0]).all()
    message = face.refusals[("LIQUID", 0)]
    assert message.startswith("light_gas_in_liquid:")
    assert ("LIQUID", 1) not in face.refusals
    provider = DelegatedProvider(face)
    assert provider.evaluate_root("LIQUID", 240.0, 5e5, feed[3], ("h",)) == message
    assert provider.evaluate_root("LIQUID", 240.0, 5e5, pure[3], ("h",), root=1).startswith(
        "root_absent:"
    )


class _Singular(ComposedProvider):
    """A delegate stub: pr-c1, but refused `derivative_singular` (wilson's message form) while
    an n-derivative of a zero amount is asked (the retry rule's mechanics)."""

    def __init__(self, inner: ComposedProvider) -> None:
        self.inner = inner
        self.calls: list[tuple[str, ...]] = []

    def describe(self):  # type: ignore[no-untyped-def]
        return self.inner.describe()

    def describe_method(self):  # type: ignore[no-untyped-def]
        return self.inner.describe_method()

    def evaluate_phase(self, request, context):  # type: ignore[no-untyped-def]
        self.calls.append(request.derivatives)
        components = self.describe().components
        zero = [c for c, a in zip(components, request.state.n, strict=True) if a == 0.0]
        if any(f"n_{c}" in request.derivatives for c in zero):
            return PropertyResult(
                status="unsupported",
                phase_signature=None,
                values={},
                message=f"derivative_singular: ds/dn_{zero[0]} at n_{zero[0]} = 0",
            )
        return self.inner.evaluate_phase(request, context)


def test_retry_mechanics_fill_the_zero_column() -> None:
    """The retry rule (5.1, R4) on a stub delegate: one retry without the zero amount's
    n-derivative; its column +0.0, every other float the retried call's, bitwise."""
    stub = _Singular(composed(PR_C1))
    face = DelegatedFace(stub)
    state: State = ("VAPOR", 300.0, 1e5, (0.25, 0.25, 0.0, 0.25, 0.25))
    values = _evaluate(face, "VAPOR", [state])
    assert values.present.tolist() == [[True]]
    flows = tuple(f"n_{c}" for c in face.components)
    kept = tuple(f for f in flows if f != "n_NH3")
    assert stub.calls == [("T", "P", *flows), ("T", "P", *kept)]
    items = _items(face, "VAPOR")
    reference = stub.inner.evaluate_phase(
        PropertyRequest(EvaluationState(state[3], 300.0, 1e5), "VAPOR", items, ("T", "P", *kept)),  # type: ignore[arg-type]
        face.context,
    )
    assert reference.status == "ok"
    for item in items:
        found = _slots(face, values, item, 0)
        row = reference.derivatives[item]
        expected = [
            reference.values[item],
            row["T"],
            row["P"],
            *(0.0 if f == "n_NH3" else row[f] for f in flows),
        ]
        assert [_bits(x) for x in found] == [_bits(x) for x in expected], item
    provider = DelegatedProvider(face)
    root = provider.evaluate_root("VAPOR", 300.0, 1e5, state[3], ("h",))
    assert isinstance(root, PropertyResult)
    assert _bits(root.derivatives["h"]["n_NH3"]) == _bits(0.0)
    assert list(root.derivatives["h"]) == ["T", "P", *flows]


class _NoEntropyColumns(ComposedProvider):
    """A delegate stub: wilson-ig-v2 with its pre-F6GAP rule (ruling LINE07-F5-WO2b1-R4): `s`
    with any n-derivative refused `derivative_singular` while any amount is zero."""

    def __init__(self, inner: ComposedProvider) -> None:
        self.inner = inner

    def describe(self):  # type: ignore[no-untyped-def]
        return self.inner.describe()

    def describe_method(self):  # type: ignore[no-untyped-def]
        return self.inner.describe_method()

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


def test_wilson_s_takes_the_retry() -> None:
    """F6GAP GAP-2 (S11.A78 restated): wilson-ig-v2 answers `s` with the present components'
    n-derivatives, so the face's retry succeeds: the zero column +0.0, the others finite."""
    face = _face(composed(WILSON))
    values = _evaluate(face, "LIQUID", [("LIQUID", 350.0, 1e5, (0.5, 0.0, 0.5))])
    assert values.present.tolist() == [[True]]
    found = _slots(face, values, "s", 0)
    assert all(math.isfinite(x) for x in found)
    assert _bits(found[3 + 1]) == _bits(0.0)


def test_wilson_retry_refused_splits_the_call() -> None:
    """Ruling LINE07-F5-WO2b1-R4: a delegate that refuses `s` with any n-derivative while any
    amount is zero (the retry too; wilson-ig-v2 before F6GAP, here a stub) makes the face split
    the call: h and ln φ with the retry's derivatives (the zero column +0.0), `s` with T, P only
    and its n-columns NaN."""
    face = DelegatedFace(_NoEntropyColumns(composed(WILSON)))
    t, p, n = 350.0, 1e5, (0.5, 0.0, 0.5)
    values = _evaluate(face, "LIQUID", [("LIQUID", t, p, n)])
    assert values.present.tolist() == [[True]]
    assert ("LIQUID", 0) not in face.refusals
    flows = tuple(f"n_{c}" for c in face.components)
    zero = flows[1]
    kept = tuple(f for f in flows if f != zero)
    items = _items(face, "LIQUID")
    assert items[:1] == ("h",) and "s" in items
    rest = tuple(item for item in items if item != "s")
    state = EvaluationState(n, t, p)
    first = face.provider.evaluate_phase(
        PropertyRequest(state, "LIQUID", rest, ("T", "P", *kept)),  # type: ignore[arg-type]
        face.context,
    )
    entropy = face.provider.evaluate_phase(
        PropertyRequest(state, "LIQUID", ("s",), ("T", "P")),  # type: ignore[arg-type]
        face.context,
    )
    assert first.status == "ok" and entropy.status == "ok"
    for item in rest:
        row = first.derivatives[item]
        expected = [
            first.values[item],
            row["T"],
            row["P"],
            *(0.0 if f == zero else row[f] for f in flows),
        ]
        found = _slots(face, values, item, 0)
        assert [_bits(x) for x in found] == [_bits(x) for x in expected], item
    found = _slots(face, values, "s", 0)
    row = entropy.derivatives["s"]
    assert [_bits(x) for x in found[:3]] == [
        _bits(x) for x in (entropy.values["s"], row["T"], row["P"])
    ]
    assert all(math.isnan(x) for x in found[3:]) and len(found[3:]) == len(flows)


def test_field_shapes() -> None:
    face = _face(composed(PR_C1))
    states = [s for s in STATES[PR_C1] if s[0] == "VAPOR"]
    values = _evaluate(face, "VAPOR", states)
    count, size = len(states), len(face.components)
    assert values.ln_phi.value.shape == (1, count, size)
    assert values.ln_phi.d_n.shape == (1, count, size, size)
    for field in (values.h, values.s, values.v, values.rho):
        assert isinstance(field, Field)
        assert field.value.shape == field.d_t.shape == field.d_p.shape == (1, count)
        assert field.d_n.shape == (1, count, size)
