"""Exact reuse inside one provider and one material model (PERF-plan §5 P1-1, P1-2; I1-I8).

**The switch** (`EXACT_REUSE`, default on; `exact_reuse_disabled()` for the A/B tests): a
`ContextVar`, read when a flash starts, so a store is built or skipped as a whole. No environment
variable.

**P1-2** (`reusing_face`): a native flash wraps its face once in `ExactEvaluate` when the face's
class opts in with `pure_evaluate = True` (its `evaluate` reads only its arguments and read-only
constructor arrays, writes nothing outside its locals and calls no BLAS: `CubicPR`). The proxy
keeps `evaluate`'s answer per exact key, `(phase, t.shape, t.tobytes(), p.shape, p.tobytes(),
n.shape, n.tobytes())` after the `np.asarray(..., dtype=float)` conversions `evaluate` applies
first, so float64 bit patterns decide (+0.0 and -0.0 differ, a one-ulp change misses; never
quantized, never toleranced: I1). Every other attribute is the face's own. A face without the
opt-in (the delegated face) is not wrapped.

**Batches** (`ExactEvaluate.prefetch`; `docs/design/D08-scale.md` §5.2): a face whose class also
declares `batch_exact = True` may have several one-point answers computed by one call; each is
stored under its one-point key, so what `evaluate` returns does not depend on whether it ran.

**Store lifetime** (DECISION PERF-VCM-2): the store is the provider's own (`NativeProvider.
exact_store`, handed in by `native_flash` and `claimed_flash`), so it lives as long as the
provider: across the flashes of one run's model and its detached siblings, which share the
provider, never across a fresh composition (the verifier's models compose their own, I2). The
provider's face is one immutable object (read-only arrays, `pure_evaluate`), so a stored answer
is the face's answer at its key for the whole lifetime: no invalidation. A caller without a
provider store (`store=None`) gets one store per call, as P1-2 first shipped.

**Stored values are immutable** (`freeze`, I6): every ndarray reachable from a stored value is set
read-only at insertion, so a consumer that writes in place raises instead of corrupting a later
hit. Exceptions are never stored (I5): a failing `evaluate` raises as before and the next call
recomputes.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import fields, is_dataclass
from typing import Any, Final

import numpy as np

from openflowsheet.methods.phase_model import PhaseModelEvaluator, PhaseModelValues

#: On by default; `exact_reuse_disabled()` turns every store off for its block (PERF A/B tests).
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


def _key(phase: str, t: Any, p: Any, n: Any) -> tuple[Any, ...]:
    """The exact key of one call (module docstring)."""
    return (phase, t.shape, t.tobytes(), p.shape, p.tobytes(), n.shape, n.tobytes())


class ExactEvaluate:
    """P1-2: the exact store of a pure face's `evaluate` (module docstring): `store`, the
    provider's, or a new one for this call."""

    __slots__ = ("_face", "_store")

    def __init__(
        self,
        face: PhaseModelEvaluator,
        store: dict[tuple[Any, ...], PhaseModelValues] | None = None,
    ) -> None:
        self._face = face
        self._store: dict[tuple[Any, ...], PhaseModelValues] = {} if store is None else store

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> PhaseModelValues:
        t = np.asarray(temperature, dtype=float)
        p = np.asarray(pressure, dtype=float)
        a = np.asarray(n, dtype=float)
        key = _key(phase, t, p, a)
        found = self._store.get(key)
        if found is None:
            found = freeze(self._face.evaluate(phase, temperature, pressure, n))
            self._store[key] = found
        return found

    @property
    def batches(self) -> bool:
        """The face's class declares `batch_exact = True`: a call at N points is N one-point calls
        bitwise, so `prefetch` may answer them together."""
        return getattr(type(self._face), "batch_exact", False) is True

    def prefetch(
        self, phase: str, temperature: float, pressure: float, amounts: Sequence[Any]
    ) -> None:
        """Stores the one-point answers of `phase` at (T, P) and each of `amounts` (C,) that the
        store lacks, from one batched call, each under its one-point key: the next `evaluate`
        there is a hit with the same bits. Nothing happens without `batches` or for fewer than two
        missing points; a batched call that raises stores nothing, so the one-point calls raise
        as they would."""
        if not self.batches:
            return
        t, p = np.array([temperature], dtype=float), np.array([pressure], dtype=float)
        missing: dict[tuple[Any, ...], Any] = {}
        for n in amounts:
            a = np.asarray(n, dtype=float)[None]
            key = _key(phase, t, p, a)
            if key not in self._store:
                missing[key] = a
        count = len(missing)
        if count < 2:
            return
        try:
            values = self._face.evaluate(
                phase, np.repeat(t, count), np.repeat(p, count), np.concatenate([*missing.values()])
            )
        except Exception:  # noqa: BLE001 - the one-point calls raise it, each for its own point
            return
        for index, key in enumerate(missing):
            self._store[key] = freeze(values.point(index))

    def __getattr__(self, name: str) -> Any:
        return getattr(self._face, name)


def reusing_face(
    face: PhaseModelEvaluator, store: dict[tuple[Any, ...], PhaseModelValues] | None = None
) -> PhaseModelEvaluator:
    """The face a native flash hands to `flash_face` and `implicit_rows`: `face` in an
    `ExactEvaluate` on `store` (the provider's; `None`: one for this call) when reuse is on and
    the face's class declares `pure_evaluate = True`, else `face` itself."""
    if EXACT_REUSE.get() and getattr(type(face), "pure_evaluate", False) is True:
        return ExactEvaluate(face, store)
    return face


def provider_face(provider: Any) -> PhaseModelEvaluator:
    """`provider.face` through the provider's own store (`exact_store`, `NativeProvider`'s;
    DECISION PERF-VCM-2): what `native_flash`, `claimed_flash` and the model's solved-state reads
    (DECISION PERF-VCM-3) evaluate on. A provider without a store gets one store per call."""
    return reusing_face(provider.face, getattr(provider, "exact_store", None))
