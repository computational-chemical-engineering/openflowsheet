"""F4-WO5, E-F4-7 (ADR 0063 D7, exit test E-F4-7): batched against unbatched evaluation of
`cubic.pr-v1`, N = 300 PH points, values plus Jacobian.

Each point is a one-phase PH point of the m01 records (H2, N2, NH3, Ar, CH4; a gas mixture,
the largest root) at a T, P and composition from a fixed seed; ĥ is the method's own h at the
point's T. One evaluation = `methods.phase_model.one_phase_ph` (Newton on T from the same seed),
then the outputs (T, v, ln φ_i) and their Jacobian in (ĥ, P, n) by the implicit function
theorem. **Batched**: one call over all N points. **Unbatched**: N calls of one point each.
The measure is the median of 5 runs of each; the bar is batched per point ≤ 0.1 × unbatched
(equal N, so the ratio of the two totals). Both paths must give the same T to 1e-12 relative.

Scope (stated, not hidden): this measures the method's vectorised evaluation and point solve,
the part D7 assigns to `cubic.pr-v1`. The CasADi callback around a `MethodBlock` (risk 4) is
not in the loop: `MaterialModel` composes only delegating methods today (F4_DECISIONS,
F4-WO5 "left").

Usage: `python scripts/bench_batching.py` (one summary line; exit 1 when the bar fails).
"""

from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path
from typing import Final

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from f4_cubic_difference import m01_records  # noqa: E402

from openflowsheet.methods.cubic_pr import CubicPR, parameters_from_records  # noqa: E402
from openflowsheet.methods.phase_model import one_phase_ph  # noqa: E402

POINTS: Final = 300
RUNS: Final = 5
BAR: Final = 0.1
SEED: Final = 20261204


def points() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(T, P, n, seed T) of the N points."""
    rng = np.random.default_rng(SEED)
    temperature = rng.uniform(400.0, 800.0, POINTS)
    pressure = rng.uniform(1.0e5, 2.0e7, POINTS)
    n = rng.uniform(0.05, 1.0, (POINTS, 5)) * np.array([3.0, 1.0, 0.3, 0.05, 0.05])
    return temperature, pressure, n, np.full(POINTS, 600.0)


def evaluate(
    model: CubicPR, h: np.ndarray, p: np.ndarray, n: np.ndarray, seed: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, tuple[np.ndarray, ...]]]:
    """Values (T, v, ln φ) and their Jacobian rows in (ĥ, P, n) at N points."""
    solved = one_phase_ph(model, "FLUID", h, p, n, seed)
    d_h, d_p, d_n = solved.d_temperature
    jac: dict[str, tuple[np.ndarray, ...]] = {}
    for name in ("v", "ln_phi"):
        field = getattr(solved.values, name)
        t_part = field.d_t[0]
        if t_part.ndim == 1:
            jac[name] = (
                t_part * d_h,
                field.d_p[0] + t_part * d_p,
                field.d_n[0] + t_part[:, None] * d_n,
            )
        else:
            jac[name] = (
                t_part * d_h[:, None],
                field.d_p[0] + t_part * d_p[:, None],
                field.d_n[0] + t_part[:, :, None] * d_n[:, None, :],
            )
    return solved.temperature, solved.values.v.value[0], solved.values.ln_phi.value[0], jac


def main() -> int:
    model = CubicPR(parameters_from_records(m01_records()))
    temperature, pressure, n, seed = points()
    tp = model.evaluate("FLUID", temperature, pressure, n)
    largest = tp.present.sum(axis=0) - 1
    h = tp.h.value[largest, np.arange(POINTS)]
    batched_t: list[float] = []
    unbatched_t: list[float] = []
    for _ in range(RUNS):
        start = time.perf_counter()
        batched = evaluate(model, h, pressure, n, seed)
        batched_t.append(time.perf_counter() - start)
        start = time.perf_counter()
        single = [
            evaluate(model, h[k : k + 1], pressure[k : k + 1], n[k : k + 1], seed[k : k + 1])
            for k in range(POINTS)
        ]
        unbatched_t.append(time.perf_counter() - start)
    t_single = np.array([row[0][0] for row in single])
    agree = float(np.max(np.abs(t_single - batched[0]) / batched[0]))
    recovered = float(np.max(np.abs(batched[0] - temperature) / temperature))
    b, u = statistics.median(batched_t), statistics.median(unbatched_t)
    ratio = b / u
    ok = ratio <= BAR and agree <= 1e-12 and recovered <= 1e-12
    print(
        f"bench_batching {'PASS' if ok else 'FAIL'}: N {POINTS}, median of {RUNS}: batched "
        f"{1e6 * b / POINTS:.2f} us/point, unbatched {1e6 * u / POINTS:.2f} us/point, ratio "
        f"{ratio:.4f} (bar {BAR}); T batched vs unbatched {agree:.1e}, vs TP {recovered:.1e}"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
