"""W3-WO3c (W3 rulings §17.7, finding S1-F1): the certificate's β rows, W3S1.V2 to V4.

At a βP point `phase_check` writes `spec` as β* n − Σ_counted n_p (mol/s) and, at β* ∈ {0, 1},
`saturation`: tm* ≤ τ_tm with the trial of the incipient's character, so that with `stability`
T is fixed at saturation. V2: the C > 1 edges (stream 12 at its bubble point, stream 7's
composition at its dew point), tm* from the stability row's own search; V3: VCM.A6's C = 1 edges
(streams 11, 14, 15), D2's scalar test against the face's other root; each also at T moved
1e-6 K into the one-phase side, where saturation fails (the subcooled liquid or superheated
vapour S1-F1 names), and at C > 1 the other way, where stability fails. V4: the interim reason
is gone from `src/`. V1 (the quality case certified) is `tests/f6/test_std_heater_modes.py`'s.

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

from test_w3s1_beta_point import P7, P12, PURE_EDGES, T7, T12, cubic, edge, feed  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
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


def rows(
    n: tuple[float, ...], t: float, p: float, beta: float, root: int, level: str
) -> dict[str, CheckResult]:
    """`phase_check` on a one-slot FLUID claim at (T, P), β* = `beta`, keyed by row name."""
    point = PhasePoint(
        "xp", n, t, p, (("FLUID", sum(n)),), ("beta", beta), TOLERANCE, (root,), (n,)
    )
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
    assert inside["saturation"].result == "fail"


def test_v4_the_interim_reason_is_gone() -> None:
    """W3S1.V4: no source file names W3S1.A11's interim reason."""
    interim = "phase_check: beta spec not built (W3-WO3c)"
    hits = [p for p in (ROOT / "src").rglob("*.py") if interim in p.read_text(encoding="utf-8")]
    assert hits == []
