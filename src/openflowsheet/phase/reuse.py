"""Exact reuse inside one flash and one material model (PERF-plan §5 P1-1, P1-2; I1-I8).

**The switch** (`EXACT_REUSE`, default on; `exact_reuse_disabled()` for the A/B tests): a
`ContextVar` that governs three stores: P1-1 (a material model's native flashes, read when a flash
starts), P1-2 (this module's `reusing_face`, read when a flash starts) and P1-6 (the v2-compiled
route's `_CachedComposition`, read when a composition is made). Each store is built or skipped as
a whole. P1-3 (the certificate's lookups) and P1-4 (the record stack's loader store) are not under
it. No environment variable. A `ContextVar` set in this process does not reach a solve in a spawned
job process (`application/jobs/executor.py`).

**P1-2** (`reusing_face`): a native flash wraps its face once in `ExactEvaluate` when the face's
class opts in with `pure_evaluate = True` (its `evaluate` reads only its arguments and read-only
constructor arrays, writes nothing outside its locals and calls no BLAS: `CubicPR`). The proxy
keeps `evaluate`'s answer per exact key, `(phase, t.shape, t.tobytes(), p.shape, p.tobytes(),
n.shape, n.tobytes())` after the `np.asarray(..., dtype=float)` conversions `evaluate` applies
first, so float64 bit patterns decide (+0.0 and -0.0 differ, a one-ulp change misses; never
quantized, never toleranced: I1). Every other attribute is the face's own. The store dies with
the flash call: no invalidation. A face without the opt-in (the delegated face) is not wrapped.

**Stored values are immutable** (`freeze`, I6): every ndarray reachable from a stored value is set
read-only at insertion, so a consumer that writes in place raises instead of corrupting a later
hit. Exceptions are never stored (I5): a failing `evaluate` raises as before and the next call
recomputes.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import fields, is_dataclass
from typing import Any, Final

import numpy as np

from openflowsheet.methods.phase_model import PhaseModelEvaluator, PhaseModelValues

#: On by default; `exact_reuse_disabled()` turns P1-1, P1-2 and P1-6 off for its block (PERF A/B
#: tests), in this thread or task.
EXACT_REUSE: Final[ContextVar[bool]] = ContextVar("openflowsheet_exact_reuse", default=True)


@contextmanager
def exact_reuse_disabled() -> Iterator[None]:
    """No exact reuse inside the block (this thread or task): every flash and every face call
    computes, as before PERF P1."""
    token = EXACT_REUSE.set(False)
    try:
        yield
    finally:
        EXACT_REUSE.reset(token)


def freeze[T](value: T) -> T:
    """`value` with every ndarray it reaches (through dataclass fields, tuples, lists and dict
    values) set read-only (I6); returns `value` itself."""
    if isinstance(value, np.ndarray):
        value.setflags(write=False)
    elif isinstance(value, tuple | list):
        for item in value:
            freeze(item)
    elif isinstance(value, dict):
        for item in value.values():
            freeze(item)
    elif is_dataclass(value) and not isinstance(value, type):
        for field in fields(value):
            freeze(getattr(value, field.name))
    return value


class ExactEvaluate:
    """P1-2: one native flash call's exact store of a pure face's `evaluate` (module docstring)."""

    __slots__ = ("_face", "_store")

    def __init__(self, face: PhaseModelEvaluator) -> None:
        self._face = face
        self._store: dict[tuple[Any, ...], PhaseModelValues] = {}

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> PhaseModelValues:
        t = np.asarray(temperature, dtype=float)
        p = np.asarray(pressure, dtype=float)
        a = np.asarray(n, dtype=float)
        key = (phase, t.shape, t.tobytes(), p.shape, p.tobytes(), a.shape, a.tobytes())
        found = self._store.get(key)
        if found is None:
            found = freeze(self._face.evaluate(phase, temperature, pressure, n))
            self._store[key] = found
        return found

    def __getattr__(self, name: str) -> Any:
        return getattr(self._face, name)


def reusing_face(face: PhaseModelEvaluator) -> PhaseModelEvaluator:
    """The face a native flash hands to `flash_face` and `implicit_rows`: `face` in an
    `ExactEvaluate` when reuse is on and the face's class declares `pure_evaluate = True`, else
    `face` itself."""
    if EXACT_REUSE.get() and getattr(type(face), "pure_evaluate", False) is True:
        return ExactEvaluate(face)
    return face
