"""W3-WO3c (W3 rulings §17.7, finding S1-F1): the certificate's β rows, W3S1.V2 to V4.

At a βP point `phase_check` writes `spec` as β* n − Σ_counted n_p (mol/s) and, at β* ∈ {0, 1},
`saturation`: tm* ≤ τ_tm with the trial of the incipient's character, so that with `stability`
T is fixed at saturation. V2: the C > 1 edges (stream 12 at its bubble point, stream 7's
composition at its dew point), tm* from the stability row's own search; V3: VCM.A6's C = 1 edges
(streams 11, 14, 15), D2's scalar test against the face's other root; each also at T moved
1e-6 K into the one-phase side, where saturation fails (the subcooled liquid or superheated
vapour S1-F1 names), and at C > 1 the other way, where stability fails. V4: the interim reason
is gone from `src/`. V1 (the quality case certified) is `tests/f6/test_std_heater_modes.py`'s.

W3-F1-WO (W3 rulings §19.6): at C = 1 the verifier's witness rule is Q5.R3's, tm* < −τ_tm
(F1-a), and a pass with a negative value is flagged (F1-b). W3F1.A1 joins V3; A2 to A6 walk the
three C = 1 edges' ladder (1e-7 K and 1e-6 K into the two-phase and the one-phase side), tm*
against the Gibbs-Helmholtz prediction ∓ (h_V − h_L)/(R T_ref²) · d, the rule beyond the edge
(a TP point) and the edges at the solver's own T.

The claims are built at the registered reference T (`benchmarks/w3/reference.json`, as
`test_w3s1_beta_point.py`), one FLUID slot on the root the edge flash holds (C > 1) or the
face's liquid (β* = 0) or top (β* = 1) root (C = 1). Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / d) for d in ("w3", "f6", "f4")]

from test_w3s1_beta_point import (  # noqa: E402
    P7,
    P12,
    PURE_EDGES,
    T7,
    T12,
    _box,
    cubic,
    edge,
    feed,
)

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.phase.multiphase import R, flash_face  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE  # noqa: E402
from openflowsheet.verify.phase_check import TAU_TM, PhasePoint, phase_check  # noqa: E402
from openflowsheet.verify.phase_report import PhaseStabilityEntry, PointPhaseReport  # noqa: E402

#: The certificate's spec tolerance of a βP point (`verify/v2_certificate.py`).
TOLERANCE: Final = KIND_TOLERANCE["molar_flow"]
#: The move of T into either side of the saturation curve (K).
DT: Final = 1e-6
#: V3's expectation at the reference T: X09 converges |ln φ^L − ln φ^V| to 1e-12.
PURE: Final = 1e-12
#: W3F1's smaller move (K) and the Gibbs-Helmholtz prediction's relative tolerance (§19.6).
NEAR: Final = 1e-7
PREDICTED: Final = 1e-4


def rows(
    n: tuple[float, ...], t: float, p: float, beta: float | None, root: int, level: str
) -> dict[str, CheckResult]:
    """`phase_check` on a one-slot FLUID claim at (T, P), β* = `beta` (`None`: a TP point, no
    spec), keyed by row name."""
    spec, tolerance = (None, None) if beta is None else (("beta", beta), TOLERANCE)
    point = PhasePoint("xp", n, t, p, (("FLUID", sum(n)),), spec, tolerance, (root,), (n,))
    stable = PhaseStabilityEntry("stable", level, None, "", "stable", False, None)
    entry = PointPhaseReport("xp", "FLUID", ("FLUID",), (), stable)
    checks = phase_check(cubic(), point, entry, EvaluationContext("w3", ""))
    return {c.id.rpartition(".")[2]: c for c in checks}


def _line(label: str, found: dict[str, CheckResult]) -> str:
    return ", ".join(
        f"{label} {k} {found[k].result} {found[k].value!r}"
        for k in ("spec", "stability", "saturation")
    )


@pytest.mark.parametrize(
    ("stream", "t_ref", "p", "beta", "one_phase"),
    [(12, T12, P12, 0.0, -DT), (7, T7, P7, 1.0, +DT)],
)
def test_v2_the_edges_at_several_components(
    stream: int, t_ref: float, p: float, beta: float, one_phase: float
) -> None:
    """W3S1.V2: at the reference T spec and saturation pass (tm* ≤ 1e-8); T moved 1e-6 K into
    the one-phase side: stability passes, saturation fails; the other way: stability fails."""
    n, (slot,) = feed(stream), edge(stream).slots
    at = rows(n, t_ref, p, beta, slot.root, "local")
    inside = rows(n, t_ref + one_phase, p, beta, slot.root, "local")
    across = rows(n, t_ref - one_phase, p, beta, slot.root, "local")
    print(f"\nV2 stream {stream}: {_line('at', at)}")
    print(f"V2 stream {stream}: {_line('one-phase', inside)}")
    print(f"V2 stream {stream}: {_line('two-phase', across)}")
    assert at["spec"].result == "pass" and at["spec"].tolerance == TOLERANCE
    assert at["stability"].result == "pass"
    assert at["saturation"].result == "pass"
    assert at["saturation"].value is not None and at["saturation"].value <= TAU_TM
    assert inside["stability"].result == "pass"
    assert inside["saturation"].result == "fail"
    assert across["stability"].result == "fail"


@pytest.mark.parametrize(("stream", "beta", "p", "t_ref"), PURE_EDGES)
def test_v3_the_edges_at_one_component(stream: int, beta: float, p: float, t_ref: float) -> None:
    """W3S1.V3: VCM.A6's C = 1 edges: saturation passes at the reference T (value ≤ 1e-12 in
    magnitude, quoted); T moved 1e-6 K into the one-phase side (up from a dew point, down from a
    bubble point): saturation fails."""
    n = feed(stream)
    values = cubic().face.evaluate("FLUID", np.array([t_ref]), np.array([p]), np.array([n]))
    present = [root for root, here in enumerate(values.present[:, 0]) if here]
    root = present[-1] if beta == 1.0 else present[0]
    one_phase = DT if beta == 1.0 else -DT
    at = rows(n, t_ref, p, beta, root, "exact")
    inside = rows(n, t_ref + one_phase, p, beta, root, "exact")
    print(f"\nV3 stream {stream}: roots {present}, claimed {root}; {_line('at', at)}")
    print(f"V3 stream {stream}: {_line('one-phase', inside)}")
    assert at["spec"].result == "pass"
    assert at["saturation"].result == "pass"
    assert at["saturation"].value is not None and abs(at["saturation"].value) <= PURE
    # W3F1.A1 (W3 rulings §19.6): stability passes at T_ref, its value bitwise saturation's
    assert at["stability"].result == "pass"
    assert at["stability"].value == at["saturation"].value
    assert inside["saturation"].result == "fail"


def test_v4_the_interim_reason_is_gone() -> None:
    """W3S1.V4: no source file names W3S1.A11's interim reason."""
    interim = "phase_check: beta spec not built (W3-WO3c)"
    hits = [p for p in (ROOT / "src").rglob("*.py") if interim in p.read_text(encoding="utf-8")]
    assert hits == []


# -- W3-F1-WO (W3 rulings §19.6): the C = 1 witness rule is Q5.R3's (tm* < −τ_tm) ---------------


def _edge_root(stream: int, beta: float, p: float, t_ref: float) -> tuple[int, int]:
    """The claimed root (the face's top present root at β 1, bottom at β 0) at T_ref and the
    edge's other root, the witness on the two-phase side (root[0] at β 1, root[2] at β 0)."""
    values = cubic().face.evaluate(
        "FLUID", np.array([t_ref]), np.array([p]), np.array([feed(stream)])
    )
    present = [root for root, here in enumerate(values.present[:, 0]) if here]
    return (present[-1], present[0]) if beta == 1.0 else (present[0], present[-1])


def _tm(stream: int, p: float, t: float, claimed: int, other: int) -> float:
    """tm* = ln φ(other) − ln φ(claimed) at (t, P), from `face.evaluate` (computed here)."""
    n = feed(stream)
    face = cubic().face
    values = face.evaluate("FLUID", np.array([t]), np.array([p]), np.array([n]))
    k = int(np.argmax(n))
    return float(values.ln_phi.value[other, 0, k]) - float(values.ln_phi.value[claimed, 0, k])


def _slope(stream: int, p: float, t_ref: float, claimed: int, other: int, beta: float) -> float:
    """Gibbs-Helmholtz: d(ln φ_L − ln φ_V)/dT at fixed P = (h_V − h_L)/(R T²), h the face's at
    (T_ref, P, n) on the top (V) and bottom (L) present roots."""
    values = cubic().face.evaluate(
        "FLUID", np.array([t_ref]), np.array([p]), np.array([feed(stream)])
    )
    top, bottom = (claimed, other) if beta == 1.0 else (other, claimed)
    h_v, h_l = float(values.h.value[top, 0]), float(values.h.value[bottom, 0])
    return (h_v - h_l) / (R * t_ref**2)


def _ladder(
    stream: int, beta: float, p: float, t_ref: float, d: float, two_phase: bool
) -> tuple[float, float, dict[str, CheckResult]]:
    """T_ref moved `d` K into the two-phase (−d at β 1, +d at β 0) or the one-phase side: the
    test's tm*, its prediction ∓ slope · d, and the verifier's rows on the claimed root."""
    claimed, other = _edge_root(stream, beta, p, t_ref)
    sign = -1.0 if two_phase else 1.0
    t = t_ref + (sign * d if beta == 1.0 else -sign * d)
    tm = _tm(stream, p, t, claimed, other)
    predicted = sign * _slope(stream, p, t_ref, claimed, other, beta) * d
    return tm, predicted, rows(feed(stream), t, p, beta, claimed, "exact")


def _relative(tm: float, predicted: float) -> float:
    return abs(tm - predicted) / abs(predicted)


@pytest.mark.parametrize(("stream", "beta", "p", "t_ref"), PURE_EDGES)
def test_w3f1_a2_two_phase_band_passes_flagged(
    stream: int, beta: float, p: float, t_ref: float
) -> None:
    """W3F1.A2: 1e-7 K into the two-phase side tm* (0.20 to 0.27 τ_tm) is predicted within 1e-4
    relative; `stability` passes with value tm* bitwise, flagged (F1-b), `saturation` passes."""
    tm, predicted, found = _ladder(stream, beta, p, t_ref, NEAR, two_phase=True)
    print(
        f"\nA2 stream {stream}: tm* {tm!r} rel {_relative(tm, predicted):.2e}; {_line('', found)}"
    )
    assert _relative(tm, predicted) <= PREDICTED and tm < -1e-9
    stability = found["stability"]
    assert stability.result == "pass" and stability.value == tm
    assert stability.near_threshold and stability.margin == (tm, TAU_TM)
    assert found["saturation"].result == "pass"


@pytest.mark.parametrize(("stream", "beta", "p", "t_ref"), PURE_EDGES)
def test_w3f1_a3_two_phase_beyond_tau_fails(
    stream: int, beta: float, p: float, t_ref: float
) -> None:
    """W3F1.A3: 1e-6 K into the two-phase side tm* < −τ_tm (1.99 to 2.72 τ_tm): `stability`
    fails with the edge's other root as witness; `saturation` passes."""
    tm, predicted, found = _ladder(stream, beta, p, t_ref, DT, two_phase=True)
    witness = "root[0]" if beta == 1.0 else "root[2]"
    print(
        f"\nA3 stream {stream}: tm* {tm!r} rel {_relative(tm, predicted):.2e}; {_line('', found)}"
    )
    assert _relative(tm, predicted) <= PREDICTED and tm < -TAU_TM
    assert found["stability"].result == "fail"
    assert f"witness {witness}" in found["stability"].reason
    assert f"tm* = {tm!r}" in found["stability"].reason
    assert found["saturation"].result == "pass"


@pytest.mark.parametrize(("stream", "beta", "p", "t_ref"), PURE_EDGES)
def test_w3f1_a4_one_phase_side(stream: int, beta: float, p: float, t_ref: float) -> None:
    """W3F1.A4: into the one-phase side `stability` passes unflagged; `saturation` passes at
    1e-7 K and fails at 1e-6 K."""
    for d, saturated in ((NEAR, "pass"), (DT, "fail")):
        tm, predicted, found = _ladder(stream, beta, p, t_ref, d, two_phase=False)
        print(f"\nA4 stream {stream} d {d}: tm* {tm!r} rel {_relative(tm, predicted):.2e}")
        assert _relative(tm, predicted) <= PREDICTED
        assert found["stability"].result == "pass" and not found["stability"].near_threshold
        assert found["saturation"].result == saturated


def test_w3f1_a5_the_rule_holds_beyond_the_edge() -> None:
    """W3F1.A5: A2's stream 14 claim as a TP point (no spec): `stability` passes, value bitwise
    A2's, flagged; no `saturation` row (a rule keyed on the β edge fails here)."""
    stream, beta, p, t_ref = next(edge for edge in PURE_EDGES if edge[0] == 14)
    tm, _, edge_rows = _ladder(stream, beta, p, t_ref, NEAR, two_phase=True)
    claimed, _ = _edge_root(stream, beta, p, t_ref)
    found = rows(feed(stream), t_ref - NEAR, p, None, claimed, "exact")
    assert found["stability"].result == "pass"
    assert found["stability"].value == edge_rows["stability"].value == tm
    assert found["stability"].near_threshold
    assert "saturation" not in found


@pytest.mark.parametrize(("stream", "beta", "p", "t_ref"), PURE_EDGES)
def test_w3f1_a6_at_the_solvers_temperature(
    stream: int, beta: float, p: float, t_ref: float
) -> None:
    """W3F1.A6: at the solver's own T (X09's PBETA route) the solver's report passes `exact`
    with |tm_min| ≤ 1e-12 and the verifier's `spec`, `stability` and `saturation` pass with
    |value| ≤ 1e-12 (stream 14 failed here under the 0.0 rule)."""
    face = cubic().face
    found_flash = flash_face(face, feed(stream), "PBETA", p, beta, face.molar_masses,
                             t_box=_box(), phase="vapour_like")  # fmt: skip
    report = found_flash.stability
    (slot,) = found_flash.slots
    found = rows(feed(stream), found_flash.temperature, p, beta, slot.root, "exact")
    print(
        f"\nA6 stream {stream}: T {found_flash.temperature!r} rel "
        f"{abs(found_flash.temperature - t_ref) / t_ref:.2e}; solver {report.result} "
        f"{report.claim_level} tm_min {report.tm_min!r}; {_line('', found)}"
    )
    assert report.result == "pass" and report.claim_level == "exact" and report.witness is None
    assert report.tm_min is not None and abs(report.tm_min) <= PURE
    assert {found[k].result for k in ("spec", "stability", "saturation")} == {"pass"}
    value = found["stability"].value
    assert value is not None and value == found["saturation"].value and abs(value) <= PURE
