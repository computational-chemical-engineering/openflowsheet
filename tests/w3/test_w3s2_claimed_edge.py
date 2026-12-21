"""W3-S2-WO (W3 rulings §20): the claimed opening at a β edge, W3S2.A1, A5, A6.

At a PBETA point on a `single` face with β* ∈ {0, 1} the claimed opening (`phase.flash.
claimed_flash`) completes the claim with the incipient slot (S2-a): at C_active = 1 in closed
form, at more the tangent-plane stationary point at the claim's (T, P); a completion that finds
none or lands on the claimed slot, and any claimed opening with singular rows, refuses typed
(S2-b). A1 ties the completed opening to the solver's at the five served edges of §17 (material
layer); A5 perturbs the claims of T-100's and T-101's runs one edge at a time; A6 suppresses the
completion behind a seam. A2 to A4 (the runs VERIFIED) are row 5 item (2)'s tests in
`test_component_separator.py`. Run with `-s` for the numbers.
"""

from __future__ import annotations

import importlib
import re
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "w3"))

import test_w3s1_beta_point as edges  # noqa: E402
from test_component_separator import _run, separator_revision  # noqa: E402

from openflowsheet.material.model import ClaimedSlot, ClaimedState, MaterialModel  # noqa: E402
from openflowsheet.verify.v2_certificate import certify  # noqa: E402

#: The module (`openflowsheet.phase` exports the function `flash` under the same name).
flash_module: Final = importlib.import_module("openflowsheet.phase.flash")
#: §20.7's bounds: W against the solver's, a row column against the solver's column's scale,
#: the closed form's latent term, dT/dβ at one component.
W_BOUND: Final = 1e-12
COLUMN: Final = 1e-10
LATENT: Final = 1e-10
FLAT_T: Final = 1e-12
#: τ_tm (§19's ladder) and the perturbations of A5 (K).
TAU_TM: Final = 1e-8
FAR: Final = 1e-6
NEAR: Final = 1e-7
#: The five served edges (stream: inputs): 12 and 7 at C_active > 1, 11, 14, 15 at one.
SERVED: Final = {
    **edges.EDGES,
    **{s: edges.inputs_of(s, beta, p) for s, beta, p, _ in edges.PURE_EDGES},
}
#: The incipient's root at the C_active > 1 edges (2 at the bubble 12, 0 at the dew 7).
ROOTS: Final = {12: 2, 7: 0}


def _bits(values: Any) -> tuple[str, ...]:
    return tuple(float(v).hex() for v in np.ravel(np.asarray(values, dtype=float)))


def _claim(model: MaterialModel, inputs: tuple[float, ...]) -> ClaimedState:
    """The point's claim as `_Verifier.capture` builds it from the solver model."""
    found = model.evaluate(edges.POINT, inputs)
    return ClaimedState(
        tuple(model.signature(edges.POINT) or ()),
        found.temperature,
        inputs[-1],
        tuple(
            ClaimedSlot(m, r, tuple(n))
            for m, r, n in zip(found.phase_models, found.roots, found.phase_amounts, strict=True)
        ),
    )


# -- A1: the material layer ------------------------------------------------------------------


@pytest.mark.parametrize("stream", sorted(SERVED))
def test_a1_the_completed_opening_is_the_solvers(stream: int) -> None:
    """W3S2.A1: `open_claimed` at a served edge opens without an exception; its values are the
    solver's bitwise; at C_active = 1 the incipient and every row entry bitwise the solver's and
    the β column of FLUID.h the closed form h_V − h_L; at more the incipient's root the solver's,
    W within 1e-12 and each row column within 1e-10 of the solver column's scale."""
    inputs = SERVED[stream]
    solver = edges.material()
    edges.register(solver, ("T",))
    solver.open(edges.POINT, inputs)
    expected = solver.evaluate(edges.POINT, inputs)
    fresh = edges.material()
    edges.register(fresh, ("T",))
    fresh.open_claimed(edges.POINT, inputs, _claim(solver, inputs))
    found = fresh.evaluate(edges.POINT, inputs)
    theirs = solver._faces[edges.POINT][1].incipient
    mine = fresh._faces[edges.POINT][1].incipient
    assert theirs is not None and mine is not None
    a = np.asarray(expected.jacobian, dtype=float)
    b = np.asarray(found.jacobian, dtype=float)
    beta = len(inputs) - 2
    active = sum(1 for v in inputs[:-2] if v > 0.0)
    assert _bits(found.values) == _bits(expected.values)
    if active == 1:
        t, p = expected.temperature, inputs[-1]
        w = tuple(v / sum(inputs[:-2]) for v in inputs[:-2])
        latent = edges.bulk_h(t, p, w, 2) - edges.bulk_h(t, p, w, 0)
        column_h, d_t = float(b[1, beta]), float(b[0, beta])
        rel = abs(column_h - latent) / abs(latent)
        print(f"\nA1 stream {stream} (C 1): incipient root {mine.root} W {mine.n}; rows bitwise "
              f"{_bits(a) == _bits(b)}; FLUID.h beta column {column_h!r} vs h_V - h_L "
              f"{latent!r} rel {rel:.2e}; dT/dbeta {d_t!r}")  # fmt: skip
        slot = (mine.model, mine.root, _bits(mine.n))
        assert slot == (theirs.model, theirs.root, _bits(theirs.n))
        assert _bits(a) == _bits(b)
        assert abs(column_h - latent) <= LATENT * abs(latent)
        assert abs(d_t) <= FLAT_T * t
        return
    d_w = float(np.max(np.abs(np.asarray(mine.n) - np.asarray(theirs.n))))
    scale = np.max(np.abs(a), axis=0)
    worst = np.max(np.abs(a - b), axis=0)
    ratio = float(np.max(np.where(scale > 0.0, worst / np.where(scale > 0.0, scale, 1.0), worst)))
    print(f"\nA1 stream {stream} (C {active}): incipient root {mine.root} (solver {theirs.root}); "
          f"max|W - W_solver| {d_w:.3e}; worst column ratio {ratio:.3e}")  # fmt: skip
    assert mine.root == theirs.root == ROOTS[stream]
    assert d_w <= W_BOUND
    assert bool(np.all(worst <= COLUMN * scale))


# -- A5, A6: the runs ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def evidence() -> dict[str, Any]:
    """T-100's and T-101's evidence (two outlet β specs, Q free)."""
    return {name: _run(separator_revision(name)).evidence for name in ("T-100", "T-101")}


def _checks(certified: Any) -> dict[str, Any]:
    return {c.id: c for c in certified.certificate.checks}


def _moved(point: str, dt: float) -> Any:
    def over(claims: dict[str, Any]) -> dict[str, Any]:
        claim = claims[point]
        return {**claims, point: replace(claim, temperature=claim.temperature + dt)}

    return over


def _flipped(point: str) -> Any:
    def over(claims: dict[str, Any]) -> dict[str, Any]:
        claim = claims[point]
        (slot,) = claim.slots
        return {**claims, point: replace(claim, slots=(replace(slot, root=2 - slot.root),))}

    return over


def _tm(check: Any) -> float:
    """tm* of a phase row: its value, else the witness's in the reason."""
    if check.value is not None:
        return float(check.value)
    found = re.search(r"tm\* = (-?[0-9.]+(?:e[-+]?[0-9]+)?)", check.reason)
    assert found is not None, check.reason
    return float(found.group(1))


#: The edge points (case, point id, the spec, β*).
POINTS: Final = [
    (case, f"{spec}#xp", spec, beta)
    for case in ("T-100", "T-101")
    for spec, beta in (("S_top", 1.0), ("S_bottom", 0.0))
]


@pytest.mark.parametrize(("case", "point", "spec", "beta"), POINTS)
def test_a5_perturbed_claims_fail(
    evidence: dict[str, Any], case: str, point: str, spec: str, beta: float
) -> None:
    """W3S2.A5: a claim 1e-6 K into the two-phase side fails `stability` (tm* < −τ_tm), into the
    one-phase side `saturation` (tm* > τ_tm); 1e-7 K either way fails `residual.<S>#xform` with
    both phase rows passing; the claimed slot on the other root is refused `trivial` and fails
    `spec`. No exception in any."""
    run = evidence[case]
    inward = -1.0 if beta == 1.0 else 1.0  # the two-phase side of a dew (β* 1) or bubble edge
    stability, saturation = (
        f"phase_admissibility.{point}.{r}" for r in ("stability", "saturation")
    )
    xform = f"residual.{spec}#xform"
    two = certify(run, claim_override=_moved(point, inward * FAR))
    one = certify(run, claim_override=_moved(point, -inward * FAR))
    c2, c1 = _checks(two), _checks(one)
    print(f"\nA5 {case} {point}: two-phase side {two.certificate.verification_status}, "
          f"stability {c2[stability].result} tm* {_tm(c2[stability])!r}; one-phase side "
          f"{one.certificate.verification_status}, saturation {c1[saturation].result} "
          f"{c1[saturation].value!r}")  # fmt: skip
    assert two.certificate.verification_status == "FAILED"
    assert c2[stability].result == "fail" and _tm(c2[stability]) < -TAU_TM
    assert one.certificate.verification_status == "FAILED"
    assert c1[saturation].result == "fail" and float(c1[saturation].value) > TAU_TM
    for sign in (1.0, -1.0):
        near = certify(run, claim_override=_moved(point, sign * NEAR))
        c = _checks(near)
        print(f"   T {sign * NEAR:+.0e}: {near.certificate.verification_status}, {xform} "
              f"{c[xform].result} |r| {abs(float(c[xform].value)):.3e} (tolerance "
              f"{c[xform].tolerance!r}); stability {c[stability].result}, saturation "
              f"{c[saturation].result}")  # fmt: skip
        assert near.certificate.verification_status == "FAILED"
        assert c[xform].result == "fail"
        assert c[stability].result == "pass" and c[saturation].result == "pass"
    flipped = certify(run, claim_override=_flipped(point))
    c = _checks(flipped)
    row, spec_row = c[f"state_point.{point}"], c[f"phase_admissibility.{point}.spec"]
    print(f"   other root: {flipped.certificate.verification_status}; {row.id} {row.result} "
          f"{row.reason!r}; spec {spec_row.result} {spec_row.value!r}")  # fmt: skip
    assert flipped.certificate.verification_status == "FAILED"
    assert row.result == "fail" and f"claimed_incipient({point}: trivial)" in row.reason
    assert spec_row.result == "fail"


def test_a6_the_singular_guard(evidence: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """W3S2.A6: with the completion suppressed (no incipient) T-101's `S_top#xp` rows are
    singular: FAILED, `state_point.S_top#xp` refused `claimed_rows(S_top#xp: singular)`, no
    exception."""
    monkeypatch.setattr(flash_module, "_claimed_incipient", lambda *_: None)
    certified = certify(evidence["T-101"])
    row = _checks(certified)["state_point.S_top#xp"]
    status = certified.certificate.verification_status
    print(f"\nA6: {status}; {row.id} {row.result} {row.reason!r}")
    assert certified.certificate.verification_status == "FAILED"
    assert row.result == "fail" and "claimed_rows(S_top#xp: singular)" in row.reason
