"""F4-WO5b, E-F4-7 in full (ADR 0063 D7, exit test E-F4-7; risk 4): batching **through the CasADi
callback**, N = 300 PH points, values plus Jacobian.

A material model holds the N points; `compile/casadi_backend.py`'s `_BlockCallback` wraps each
`MethodBlock` as the compiled problem does. One evaluation = the callback's values, then its
Jacobian function at the same inputs (the exact cache serves the second from the first, as in a
solve). **Batched**: one model, one block of N points, one callback. **Unbatched**: N models of
one point each, N callbacks. Each run starts with empty caches (cleared outside the timing); the
measure is the median of 5 runs; per point = total / N.

- `cubic.pr-v1` (`methods/native.py`): m01 records (no k_ij), `ELEMENTAL-ref-v1`, FLUID, the
  gas points of `bench_batching.py` (ĥ of the composition at its T). Bar: batched ≤ 0.1 ×
  unbatched. Batched and unbatched values and Jacobians must be bitwise equal.
- `composed.pr-c1-v1` (delegating, m01, VAPOR, its native convention): the same amounts and
  P, ĥ at its own h. Bar: batched ≤ 1.05 × unbatched (D7: delegating methods loop per point).

A miss is a STOP and an architect question (risk 4), never a tuned bar.
Usage: `python scripts/bench_batching_callback.py` (one summary line; exit 1 when a bar fails).
"""

from __future__ import annotations

import statistics
import struct
import sys
import time
from pathlib import Path
from typing import Any, Final

import casadi as ca
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests" / "f4"))

from bench_batching import points  # noqa: E402
from compose_support import SUBSTREAM, legacy_lock, method  # noqa: E402
from material_support import PH, POLICY, TP, point  # noqa: E402
from test_native_compose import m01_lock  # noqa: E402

from openflowsheet.compile.casadi_backend import _BlockCallback, _Counters  # noqa: E402
from openflowsheet.material.model import Composition, MaterialModel, OutputRequest  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import compose_method  # noqa: E402

POINTS: Final = 300
RUNS: Final = 5
OUT: Final = OutputRequest(per_phase=("h", "v"), mixture=("T", "enthalpy_flow"))


def model(identifier: str, convention: str | None) -> MaterialModel:
    descriptor = method(identifier)
    lock = m01_lock() if identifier == "cubic.pr-v1" else legacy_lock(identifier)
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=convention)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return MaterialModel(lock, [composition], energy_scales(POLICY))


def inputs(identifier: str, convention: str | None, phase: str) -> list[tuple[float, ...]]:
    temperature, pressure, n, _ = points()
    tp = model(identifier, convention)
    found = []
    for k in range(POINTS):
        point(tp, f"t{k}", TP, phase, 5, OutputRequest(mixture=("enthalpy_flow",)))
        amounts = tuple(float(a) for a in n[k])
        (flow,) = tp.evaluate(f"t{k}", (*amounts, temperature[k], pressure[k])).values
        mass = sum(m * a for m, a in zip(tp._points[f"t{k}"].masses, amounts, strict=True))
        found.append((*amounts, flow / mass, float(pressure[k])))
    return found


def callbacks(
    identifier: str, convention: str | None, phase: str, groups: list[list[int]]
) -> list[tuple[MaterialModel, Any, Any]]:
    found = []
    for group in groups:
        m = model(identifier, convention)
        for k in group:
            point(m, f"p{k}", PH, phase, 5, OUT)
        (block,) = m.blocks()
        callback = _BlockCallback(block, _Counters([block.block_id]))
        found.append((m, callback, callback.jacobian()))
    return found


def run(
    built: list[tuple[MaterialModel, Any, Any]],
    rows: list[tuple[float, ...]],
    groups: list[list[int]],
) -> tuple[float, list[float], list[float]]:
    for m, _, _ in built:
        m._cache.clear()
    values: list[float] = []
    jac: list[float] = []
    start = time.perf_counter()
    for (_, callback, jacobian), group in zip(built, groups, strict=True):
        x = ca.DM([v for k in group for v in rows[k]])
        y = callback(x)
        j = jacobian(x, y)
        values.extend(np.asarray(y).ravel().tolist())
        jac.extend(np.asarray(ca.DM(j).nonzeros()).ravel().tolist())
    return time.perf_counter() - start, values, jac


def measure(identifier: str, convention: str | None, phase: str) -> tuple[float, float, bool]:
    rows = inputs(identifier, convention, phase)
    one = [list(range(POINTS))]
    each = [[k] for k in range(POINTS)]
    batched, unbatched = (
        callbacks(identifier, convention, phase, one),
        callbacks(identifier, convention, phase, each),
    )
    b_t: list[float] = []
    u_t: list[float] = []
    for _ in range(RUNS):
        b, bv, bj = run(batched, rows, one)
        u, uv, uj = run(unbatched, rows, each)
        b_t.append(b)
        u_t.append(u)
    equal = _bits(bv) == _bits(uv) and _bits(sorted(bj)) == _bits(sorted(uj))
    return statistics.median(b_t) / POINTS, statistics.median(u_t) / POINTS, equal


def _bits(values: list[float]) -> bytes:
    return struct.pack(f"<{len(values)}d", *values)


def main() -> int:
    cb, cu, c_equal = measure("cubic.pr-v1", "ELEMENTAL-ref-v1", "FLUID")
    db, du, d_equal = measure("composed.pr-c1-v1", None, "VAPOR")
    ok = cb / cu <= 0.1 and db / du <= 1.05 and c_equal and d_equal
    print(
        f"bench_batching_callback {'PASS' if ok else 'FAIL'}: N {POINTS}, median of {RUNS}, "
        f"through the callback; cubic.pr-v1 batched {1e6 * cb:.2f} us/point, unbatched "
        f"{1e6 * cu:.2f}, ratio {cb / cu:.4f} (bar 0.1), bitwise {c_equal}; composed.pr-c1-v1 "
        f"batched {1e6 * db:.2f}, unbatched {1e6 * du:.2f}, ratio {db / du:.4f} (bar 1.05), "
        f"bitwise {d_equal}"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
