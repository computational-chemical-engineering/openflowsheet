"""K0 (design PERF-P2 §7.6a/b; DECISION K0-6 as narrowed by codex K0-RES Q1): the comparator of
the seed's differential, importable without the native module so that its own tests run anywhere.

`compare` counts three things separately:

- `raw`: positions whose float64 bits differ, every value, NaN payloads and signs included;
- `allowed`: of those, the positions where native and oracle are both NaN, excused **only** when
  the caller passes `nan_payload=False` (`_dot` alone: numpy's own NaN + NaN payload depends on
  its loop, batch or single, so the oracle defines none there). Every other value keeps its raw
  bits: signed zeros, infinities, finite values, and a NaN against a non-NaN. `cubic_roots`
  never passes it. No mask, decision or digest is compared under this exception;
- `failures`: what the leg's judge rejects. `bitwise` (a reference leg, and native against
  native everywhere): `raw - allowed`. `6b` (a non-reference or unqualified leg against the
  oracle): the NaN pattern, every non-finite value's bits (NaN payloads aside, §7.6b judges the
  pattern), and finite values within |k - o| <= 2^-40 max(|k|, |o|, 1).

`raw` is also split into five disjoint classes (codex K0-CI1; diagnostics only, no judge reads
them), asserted to sum to `raw`: both NaN differing in the sign bit alone (`raw_nan_sign_only`),
both NaN differing in the payload (`raw_nan_payload`, sign or not), +0 against -0
(`raw_opposite_zeros`), other finite values (`raw_finite_other`), and a NaN or an infinity against
anything else (`raw_nonfinite_mismatch`). `nan_patterns` lists the NaN bit patterns of an array.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from numpy.typing import NDArray

Array = NDArray[np.float64]
Judge = Literal["bitwise", "6b"]
#: The leg classes (`scripts/k0_leg_class.py`) and the judge each applies against the oracle.
JUDGE: dict[str, Judge] = {"reference": "bitwise", "non-reference": "6b", "unqualified": "6b"}


def bits(values: Array) -> NDArray[np.uint64]:
    return np.ascontiguousarray(values, dtype=np.float64).view(np.uint64)


SIGN = np.uint64(1 << 63)


def nan_patterns(values: Array) -> dict[str, int]:
    """Each NaN bit pattern of `values` (as `0x…` hex) and how many positions carry it."""
    patterns, counts = np.unique(bits(values)[np.isnan(values)], return_counts=True)
    return {f"{int(p):#018x}": int(c) for p, c in zip(patterns, counts, strict=True)}


def partition(native: Array, oracle: Array) -> dict[str, int]:
    """The raw differences in the five classes of the module docstring; they sum to `raw`."""
    k, o = bits(native), bits(oracle)
    raw = k != o
    both_nan = np.isnan(native) & np.isnan(oracle)
    finite = np.isfinite(native) & np.isfinite(oracle)
    zeros = raw & finite & (native == 0.0) & (oracle == 0.0)
    classes = {
        "raw_nan_sign_only": raw & both_nan & ((k ^ o) == SIGN),
        "raw_nan_payload": raw & both_nan & ((k ^ o) != SIGN),
        "raw_opposite_zeros": zeros,
        "raw_finite_other": raw & finite & ~zeros,
        "raw_nonfinite_mismatch": raw & ~both_nan & ~finite,
    }
    counts = {name: int(mask.sum()) for name, mask in classes.items()}
    assert sum(counts.values()) == int(raw.sum()), counts
    return counts


def compare(
    native: Array, oracle: Array, *, nan_payload: bool = True, judge: Judge = "bitwise"
) -> tuple[dict[str, int | float], NDArray[np.bool_]]:
    """The counts (module docstring) and the mask of failing positions."""
    assert native.shape == oracle.shape
    raw = bits(native) != bits(oracle)
    both_nan = np.isnan(native) & np.isnan(oracle)
    allowed = raw & both_nan if not nan_payload else np.zeros_like(raw)
    failing = raw & ~allowed
    finite = np.isfinite(native) & np.isfinite(oracle)
    with np.errstate(all="ignore"):
        scale = np.maximum(np.maximum(np.abs(native), np.abs(oracle)), 1.0)
        scaled = np.where(finite, np.abs(native - oracle) / scale, 0.0)
    if judge == "6b":
        pattern = np.isnan(native) != np.isnan(oracle)
        failing = pattern | (~finite & ~both_nan & failing) | (scaled > 2.0**-40)
    counts: dict[str, int | float] = {
        "values": int(raw.size),
        "raw_differences": int(raw.sum()),
        "allowed_differences": int(allowed.sum()),
        "failures": int(failing.sum()),
        "max_scaled_difference": float(scaled.max(initial=0.0)),
    } | partition(native, oracle)
    return counts, failing
