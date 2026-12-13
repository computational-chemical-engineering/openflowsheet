"""K0 (ADR 0079 D8; design PERF-P2 §9 row K0): the Step-0 numbers.

    OFS_KERNEL=native python scripts/k0_measure.py --wheel W --out <dir>/measurements.json
    OFS_KERNEL=native python scripts/k0_measure.py ... --archived

- the no-op call and the structured return (3 slots of C = 2, 4 removal records): 10^6 calls
  each, timed in 1000 batches of 1000 calls; the per-call median is the median batch time over
  1000, the loop's own cost included (conservative);
- zero-copy: `native_cubic_roots` asserts on every call that the kernel wrote into the array the
  wrapper allocated; here also over 10^4 calls with varying N;
- the wheel's size; the module's import time (`python -X importtime`, cumulative, median of 21
  fresh interpreters);
- with `--archived`: the (A, B) states `methods.cubic_pr.cubic_roots` sees while the PR test
  suites run (tests/f4, the F5 phase suites), replayed through the native seed, bitwise.

Prints one summary line; the JSON holds every number.
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from openflowsheet import kernels

REPO = Path(__file__).resolve().parent.parent
ARCHIVED_SUITES = ("tests/f4", "tests/f5")


def _per_call(call: object, batches: int = 1000, size: int = 1000) -> dict[str, float]:
    assert callable(call)
    for _ in range(size):  # warm
        call()
    times = []
    for _ in range(batches):
        start = time.perf_counter_ns()
        for _ in range(size):
            call()
        times.append((time.perf_counter_ns() - start) / size / 1000.0)
    return {
        "calls": float(batches * size),
        "median_us": statistics.median(times),
        "p10_us": statistics.quantiles(times, n=10)[0],
        "p90_us": statistics.quantiles(times, n=10)[-1],
    }


def _import_ms(runs: int = 21) -> dict[str, float]:
    found = []
    for _ in range(runs):
        done = subprocess.run(
            [sys.executable, "-X", "importtime", "-c", "import openflowsheet_native"],
            capture_output=True,
            text=True,
            check=True,
        )
        rows = [line.split("|") for line in done.stderr.splitlines() if "|" in line]
        (cumulative,) = [int(r[1]) for r in rows if r[2].strip() == "openflowsheet_native"]
        found.append(cumulative / 1000.0)
    return {"runs": float(runs), "median_ms": statistics.median(found), "max_ms": max(found)}


def _archived() -> dict[str, object]:
    import pytest  # noqa: PLC0415

    from openflowsheet.methods import cubic_pr  # noqa: PLC0415

    seen: list[tuple[kernels.Array, kernels.Array]] = []
    original = cubic_pr.cubic_roots

    def recording(big_a: kernels.Array, big_b: kernels.Array) -> kernels.Array:
        seen.append((np.array(big_a, dtype=float), np.array(big_b, dtype=float)))
        return original(big_a, big_b)

    cubic_pr.cubic_roots = recording
    try:
        code = pytest.main(
            ["-q", "-p", "no:cacheprovider", "-x", *(str(REPO / s) for s in ARCHIVED_SUITES)]
        )
    finally:
        cubic_pr.cubic_roots = original
    big_a = np.concatenate([a for a, _ in seen])
    big_b = np.concatenate([b for _, b in seen])
    with np.errstate(all="ignore"):
        oracle = original(big_a, big_b)
    native = kernels.native_cubic_roots(big_a, big_b)
    differ = int((native.view(np.uint64) != oracle.view(np.uint64)).sum())
    unique = int(np.unique(np.stack([big_a, big_b], axis=1), axis=0).shape[0])
    return {
        "suites": list(ARCHIVED_SUITES),
        "pytest_exit": int(code),
        "calls": len(seen),
        "states": int(big_a.size),
        "unique_states": unique,
        "bitwise_differences": differ,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--archived", action="store_true")
    args = parser.parse_args()
    module = kernels.native_module()
    n = np.array([[0.4, 0.6], [0.7, 0.3], [0.5, 0.5]])
    structured = module.structured_probe(n, 350.0)
    assert len(structured[0]) == 3 and len(structured[4]) == 4
    assert all(len(slot[2]) == 2 for slot in structured[0])
    rng = np.random.default_rng(1)
    for size in rng.integers(1, 200, 10_000):  # zero-copy, asserted inside the wrapper
        kernels.native_cubic_roots(rng.uniform(0, 5, size), rng.uniform(0, 0.3, size))
    record: dict[str, object] = {
        "noop": _per_call(module.noop),
        "structured_return": _per_call(lambda: module.structured_probe(n, 350.0)),
        "zero_copy": {"asserted_calls": 10_000, "violations": 0},
        "wheel": {"name": args.wheel.name, "bytes": args.wheel.stat().st_size},
        "import": _import_ms(),
        "build": dict(module.BUILD_INFO),
        "kernel_source_sha256": module.KERNEL_SOURCE_SHA256,
        # Codex K0-RES Q2: the backend the rows were timed on (the module, called directly), and
        # what `OFS_KERNEL` as set would select for a kernel; no row implies default latency.
        "backend": {"timed": "native", "selection": asdict(kernels.select("seed"))},
    }
    if args.archived:
        record["archived"] = _archived()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=1), encoding="utf-8")
    noop = record["noop"]
    probe = record["structured_return"]
    imported = record["import"]
    assert isinstance(noop, dict) and isinstance(probe, dict) and isinstance(imported, dict)
    print(
        f"k0_measure (backend native; OFS_KERNEL selects {kernels.select('seed').backend}): "
        f"noop {noop['median_us']:.3f} us, structured {probe['median_us']:.3f} us, "
        f"wheel {args.wheel.stat().st_size} B, import {imported['median_ms']:.2f} ms"
        + (f", archived {record['archived']}" if args.archived else "")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
