"""K0 (ADR 0079 D7, D8; design PERF-P2 §7.6a, §9 row K0): the seed's bitwise differential.

`openflowsheet_native.cubic_roots` and `.dot` against the interpreted `methods.cubic_pr`
`cubic_roots` and `_dot`, compared as raw float64 bits (NaN payloads included; `_dot`'s matched
NaN positions are the one counted exception, `tests/k0_differential_support.py`). The battery is
the design's K1 battery scaled to the seed: 10^6 random (A, B) states (log-uniform over the
float range, traces down to 1e-300, zeros, subnormals, negatives, inf and NaN), 50
near-coalescing families x 2001 ulp offsets (one-ulp steps across the double root), batch-64
against single calls, and `_dot` over every shape `cubic_pr` calls it with. Archived states from
the suites are `scripts/k0_measure.py --archived`'s job (evidence, not a test).

The runtime floating-point self-test (D5) is asserted first. The test skips only when the
module is absent and `OFS_KERNEL` does not ask for it; CI's differential job sets
`OFS_KERNEL=native`, so there an absent or mismatched module is a failure.
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
from k0_differential_support import JUDGE, bits, compare, nan_patterns
from numpy.typing import NDArray

from openflowsheet import kernels
from openflowsheet.methods.cubic_pr import _dot, cubic_roots

if os.environ.get(kernels.VARIABLE) != "native":
    pytest.importorskip("openflowsheet_native")

RANDOM_STATES = 1_000_000
FAMILIES = 50
Array = NDArray[np.float64]
OFFSETS = 1000  # each side, so 2001 states per family
ROOT = Path(__file__).resolve().parent.parent


#: The leg's class, fixed before the run from its environment (`scripts/k0_leg_class.py`):
#: `reference` is judged bitwise against the oracle; `non-reference` and `unqualified` by §7.6b
#: (NaN pattern and infinities equal, finite values within |k - o| <= 2^-40 max(|k|, |o|, 1)).
#: Native-against-native comparisons stay bitwise on every leg.
LEG = os.environ.get("OFS_K0_LEG", "reference")
if LEG not in JUDGE:
    raise ValueError(f"OFS_K0_LEG={LEG!r}: expected one of {', '.join(JUDGE)}")
REPORT: dict[str, object] = {}


def _leg_class() -> ModuleType:
    spec = importlib.util.spec_from_file_location("k0_leg_class", ROOT / "scripts/k0_leg_class.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module", autouse=True)
def _report() -> Iterator[None]:
    """With `OFS_K0_REPORT=<path>`, the leg's fingerprint and per-comparison counts as JSON: raw
    and allowed differences separately (codex K0-RES Q1), the failures under the leg's judge."""
    yield
    where = os.environ.get("OFS_K0_REPORT")
    if not where:
        return
    fingerprint = _leg_class().fingerprint()
    fingerprint["NPY_DISABLE_CPU_FEATURES"] = os.environ.get("NPY_DISABLE_CPU_FEATURES")
    document = {"leg": LEG, "fingerprint": fingerprint, "comparisons": REPORT}
    Path(where).write_text(json.dumps(document, indent=1), encoding="utf-8")


def _assert_bitwise(
    native: Array,
    oracle: Array,
    what: str,
    *,
    nan_payload: bool = True,
    against_oracle: bool = True,
    patterns: bool = False,
) -> None:
    """Raw bits equal (`k0_differential_support.compare`). `nan_payload=False` is `_dot`'s
    exception alone: a NaN meeting a NaN is allowed whatever its sign or payload, every other
    value keeps its raw bits (DECISION K0-6, codex K0-RES Q1). Against the oracle the leg's judge
    applies (`LEG`); native against native is bitwise on every leg. `patterns` adds each side's
    NaN bit patterns to the report (codex K0-CI1's diagnosis, no judge reads them)."""
    judge = JUDGE[LEG] if against_oracle else "bitwise"
    counts, failing = compare(native, oracle, nan_payload=nan_payload, judge=judge)
    entry: dict[str, object] = counts | {"judge": judge}
    if patterns:
        entry |= {
            "native_nan_patterns": nan_patterns(native),
            "oracle_nan_patterns": nan_patterns(oracle),
        }
    REPORT[what] = entry
    if failing.any():
        first = tuple(np.argwhere(failing)[0])
        raise AssertionError(
            f"{what}: {counts['failures']} of {counts['values']} values differ ({LEG} leg, "
            f"{judge}), first at {first}: native {native[first]!r}, oracle {oracle[first]!r}"
        )


def _random_states(rng: np.random.Generator, count: int) -> tuple[Array, Array]:
    """(A, B): a quarter each log-uniform over 1e-300..1e3 (A) and 1e-300..1 (B), uniform over
    the physical ranges, mixed-sign and specials-salted, and both log-uniform over the whole
    float range."""
    q = count // 4
    log_a = 10.0 ** rng.uniform(-300.0, 3.0, q)
    log_b = 10.0 ** rng.uniform(-300.0, 0.0, q)
    uni_a = rng.uniform(0.0, 30.0, q)
    uni_b = rng.uniform(0.0, 1.2, q)
    mix_a = rng.normal(0.0, 5.0, q)
    mix_b = rng.normal(0.0, 0.5, q)
    specials = np.array(
        [0.0, -0.0, 5e-324, 2.0**-1022, 2.0**-1023, 1e-300, 1.0, 1e300, np.inf, -np.inf, np.nan]
    )
    for column in (mix_a, mix_b):
        salt = rng.random(q) < 0.05
        column[salt] = rng.choice(specials, int(salt.sum()))
    rest = count - 3 * q
    wide_a = rng.choice([-1.0, 1.0], rest) * 10.0 ** rng.uniform(-320.0, 300.0, rest)
    wide_b = rng.choice([-1.0, 1.0], rest) * 10.0 ** rng.uniform(-320.0, 300.0, rest)
    return np.concatenate([log_a, uni_a, mix_a, wide_a]), np.concatenate(
        [log_b, uni_b, mix_b, wide_b]
    )


def _discriminant(big_a: float, big_b: float) -> float:
    c2 = -(1.0 - big_b)
    c1 = big_a - 3.0 * big_b * big_b - 2.0 * big_b
    c0 = -(big_a * big_b - big_b * big_b - big_b * big_b * big_b)
    return 18.0 * c2 * c1 * c0 - 4.0 * c2**3 * c0 + c2 * c2 * c1 * c1 - 4.0 * c1**3 - 27.0 * c0 * c0


def _coalescing_families() -> tuple[Array, Array]:
    """For 50 values of B, the A at which the discriminant changes sign (two roots coalesce;
    found by bisection to adjacent doubles), then 2001 states one ulp apart across it."""
    rows_a: list[Array] = []
    rows_b: list[Array] = []
    for big_b in np.geomspace(1e-4, 0.25, FAMILIES):
        lo, hi = 1e-12, 50.0
        # disc(A) is negative at large A (one real root) and changes sign at the upper
        # coalescence; bisect on the sign until lo and hi are adjacent doubles.
        assert _discriminant(hi, big_b) <= 0.0
        if _discriminant(lo, big_b) <= 0.0:
            lo = 3.0 * big_b * big_b + 2.0 * big_b
        while math.nextafter(lo, math.inf) < hi:
            mid = 0.5 * (lo + hi)
            if mid in (lo, hi):
                break
            if _discriminant(mid, big_b) > 0.0:
                lo = mid
            else:
                hi = mid
        steps = [hi]
        for direction, store in ((-math.inf, []), (math.inf, [])):
            value = hi
            for _ in range(OFFSETS):
                value = math.nextafter(value, direction)
                store.append(value)
            steps.extend(store)
        rows_a.append(np.array(sorted(steps)))
        rows_b.append(np.full(len(steps), big_b))
    return np.concatenate(rows_a), np.concatenate(rows_b)


def test_runtime_floating_point_contract() -> None:
    module = kernels.native_module()
    a, b, c = 1.0 + 2.0**-27, 1.0 - 2.0**-27, -1.0
    assert math.fma(a, b, c) == -(2.0**-54)
    assert module.fp_selftest(a, b, c) == 0.0
    assert module.fp_divide(2.0**-1022, 2.0) == 2.0**-1023


def test_cubic_roots_random_states_bitwise() -> None:
    big_a, big_b = _random_states(np.random.default_rng(20261213), RANDOM_STATES)
    with np.errstate(all="ignore"):
        oracle = cubic_roots(big_a, big_b)
    native = kernels.native_cubic_roots(big_a, big_b)
    _assert_bitwise(native, oracle, "random states", patterns=True)


def test_cubic_roots_near_coalescence_bitwise() -> None:
    big_a, big_b = _coalescing_families()
    assert big_a.size == FAMILIES * (2 * OFFSETS + 1)
    with np.errstate(all="ignore"):
        oracle = cubic_roots(big_a, big_b)
    # The families straddle the change from one to three roots.
    assert np.isnan(oracle[:, 1]).any() and (~np.isnan(oracle[:, 1])).any()
    native = kernels.native_cubic_roots(big_a, big_b)
    _assert_bitwise(native, oracle, "near coalescence", patterns=True)


def test_cubic_roots_batch_equals_single() -> None:
    big_a, big_b = _random_states(np.random.default_rng(7), 64 * 64)
    chunks = range(0, 4096, 64)
    batch = np.concatenate(
        [kernels.native_cubic_roots(big_a[i : i + 64], big_b[i : i + 64]) for i in chunks]
    )
    single = np.concatenate(
        [kernels.native_cubic_roots(big_a[i : i + 1], big_b[i : i + 1]) for i in range(4096)]
    )
    with np.errstate(all="ignore"):
        oracle_single = np.concatenate(
            [cubic_roots(big_a[i : i + 1], big_b[i : i + 1]) for i in range(4096)]
        )
    _assert_bitwise(batch, single, "native batch-64 vs single", against_oracle=False)
    _assert_bitwise(single, oracle_single, "native single vs oracle single")


@pytest.mark.parametrize("width", [1, 2, 3, 5, 8, 13, 20])
def test_dot_bitwise(width: int) -> None:
    rng = np.random.default_rng(width)
    points = 20_000
    a = rng.normal(0.0, 1.0, (points, width)) * 10.0 ** rng.uniform(-300, 300, (points, width))
    b = rng.normal(0.0, 1.0, (points, width)) * 10.0 ** rng.uniform(-300, 300, (points, width))
    salt = rng.random(a.shape) < 0.01
    a[salt] = rng.choice([0.0, -0.0, 5e-324, np.inf, -np.inf, np.nan], int(salt.sum()))
    with np.errstate(all="ignore"):
        cases: list[tuple[Array, Array | float]] = [
            (a, b),  # _dot(x, self._b) shape
            (a, 1.0),  # _dot(n, 1.0)
            (a.reshape(-1, 1, width)[:400] * np.ones((1, width, 1)), b[:400, None, :]),  # (N, C, C)
        ]
        for case, (left, right) in enumerate(cases):
            native = kernels.native_dot(left, right)
            oracle = np.asarray(_dot(left, right))
            _assert_bitwise(native, oracle, f"dot c={width} case {case}", nan_payload=False)


def test_oracle_nan_payload_is_not_defined() -> None:
    """DECISION K0-6's observation, recorded and not required: on TR09 the interpreted `_dot`
    gives NaN + NaN the payload 0x7ff8... in a batch of 40 and 0xfff8... alone. Whether it differs
    is numpy's and the platform's business, so this test asserts NaN only and writes the bits
    into the leg's report; the comparator's own tests (`tests/test_k0_kernels.py`) pin what the
    exception admits and what it rejects."""
    a = np.tile([-np.inf, 1.0, np.inf, np.nan, 1.0], (40, 1))
    with np.errstate(all="ignore"):
        batch = _dot(a, np.ones_like(a))[:1]
        single = _dot(a[:1], np.ones_like(a[:1]))
    assert np.isnan(batch).all() and np.isnan(single).all()
    REPORT["oracle NaN payload, batch vs single"] = {
        "batch": f"{int(bits(batch)[0]):#018x}",
        "single": f"{int(bits(single)[0]):#018x}",
        "differ": bool((bits(batch) != bits(single)).all()),
    }


def test_missing_root_sentinel_bits() -> None:
    """Codex K0-CI1, recorded and not judged: the bits a missing root carries on this leg. The
    native seed writes `quiet_NaN()` (`native/src/seed.cpp`, `kNaN`); the oracle writes `np.nan`
    and then `np.sort`s (`methods/cubic_pr.py`, `cubic_roots`). One state with three roots, one
    with one (A = 2, B = 0.05: Z = 0.0528 and two missing slots)."""
    big_a, big_b = np.array([0.1, 2.0]), np.array([0.01, 0.05])
    with np.errstate(all="ignore"):
        oracle = cubic_roots(big_a, big_b)
    native = kernels.native_cubic_roots(big_a, big_b)
    missing = np.isnan(oracle)
    assert missing.any() and (np.isnan(native) == missing).all()
    z = np.array([[0.5, np.nan, np.nan]] * 64).T  # the oracle's (3, N) layout before its sort
    REPORT["missing-root sentinel bits"] = {
        "np.nan": f"{int(bits(np.array([np.nan]))[0]):#018x}",
        "np.sort, NaN slots": nan_patterns(np.sort(z, axis=0).T),
        "oracle cubic_roots": nan_patterns(oracle),
        "native cubic_roots": nan_patterns(native),
    }


def test_outputs_are_written_in_place_and_read_only() -> None:
    out = kernels.native_cubic_roots(np.array([0.1, 2.0]), np.array([0.01, 0.05]))
    assert not out.flags.writeable and out.flags.c_contiguous and out.shape == (2, 3)
    module = kernels.native_module()
    target = np.empty((2, 3))
    pointer = module.cubic_roots(np.array([0.1, 2.0]), np.array([0.01, 0.05]), target)
    assert pointer == target.__array_interface__["data"][0]
    with pytest.raises(TypeError):  # noconvert: a float32 output would be a silent copy
        module.cubic_roots(np.array([0.1]), np.array([0.01]), np.empty((1, 3), np.float32))
    with pytest.raises(TypeError):  # noconvert: a strided input is converted by the caller
        module.dot(np.ones((4, 4))[:, ::2], np.ones((4, 2)), np.empty(4))
