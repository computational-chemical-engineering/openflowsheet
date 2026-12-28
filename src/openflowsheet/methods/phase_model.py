"""The phase-model face (F4-WO5, DECISION F4-WO5-1): what a composed method gives F5 at C > 1.

ADR 0063 and ADR 0064 leave this face open: D2's `ComposedProvider` speaks the frozen provider
protocol (one phase, one state, legacy names), which carries no root set, no character and no
n-derivative of ln φ. This module fixes the face **method-agnostically**: `cubic.pr-v1`
(`methods/cubic_pr.py`) and F5-W1's test-only Margules method implement the same protocol, and
nothing here names a family, a record field or an equation of state.

**Evaluation.** `PhaseModelEvaluator.evaluate(phase, temperature, pressure, n)` takes N points
at once (D7's vectorised evaluation): `temperature`, `pressure` of shape (N,), the amounts `n`
of shape (N, C) in the evaluator's component order (a phase's own amounts, any positive
scale). Every value is per mole of the phase and **native** (the method's own datum); the
convention's constants (D4) are applied by the consumer at the extensive level, as for every
composed method.

**Roots.** Every field has a leading root axis of length R: R = 1 for a phase model of a
`split` method (its phase is its family), and for a FLUID model the method's maximum number of
real roots (3 for a cubic), in ascending molar volume, with `present` marking the roots that
exist at each point (absent slots hold NaN). `character` is Venkatarathnam and Oellrich's Π
(q* = 1: Π > 1 liquid-like, registration X08 F1, F8), so F5 can hold a root or switch it by its
character (Q5.A10); a split model's character is NaN (its family decides).

A held root names a **density branch**, not a storage index (rulings §12, DECISION W3-R1-3b-1).
`branch` (R, N) declares the branch of each present root, −1 where absent; `None` (the default)
means branch = index. For a cubic, at three roots the branches are the indices (0 bottom,
1 middle, 2 top); a lone root continues the top branch (2) when Z > (1 − B)/3, the cubic's
inflection, otherwise the bottom branch (0); the middle branch never survives alone. A slot
holding root `r` reads `held_root(values, r)`: `r` when it is present, otherwise the one present
root whose declared branch is `r`, otherwise none (`root_absent`). Since `present[0]` holds
whenever any root does, a held 0 reads index 0 on either branch (rule 5, Q-6): a slot opened at a
one-root state (`_opening`) holds 0 on either branch; a witness's slot holds its declared branch
(W3 rulings §13.1).

**Fields** (`Field`: value and its derivatives at fixed T, P and the other amounts):
ln φ_i (R, N, C), molar h, s, v and the mass density ρ (R, N); `d_t`, `d_p` of the value's
shape, `d_n` with one more trailing axis C (∂/∂n_j). ln φ, h, v and ρ are homogeneous of degree 0
in n, so `d_n` is the n_tot-scaled derivative in the mole fractions projected onto the simplex.

**ADR 0064 D1's residuals** come out of the face without a method-specific term:
- ln f_{p,i} − ln f_{1,i}: `ln_fugacity` gives ln f_i = ln n_i − ln n_tot + ln φ_i + ln P;
- the β = 0 form ln W_i + ln φ_i(W) − d_i: evaluate at amounts W (ln φ is degree 0 in n, so
  Σ W_i = 1 is the caller's constraint, not the face's), d_i = ln z_i + ln φ_i(z);
- the spec rows: n_p·h, n_p·s, n_p·v from the fields, and their T, P, n derivatives.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal, Protocol

import numpy as np
from numpy.typing import NDArray

__all__ = [
    "LIQUID_LIKE_ABOVE",
    "Field",
    "PhaseModelEvaluator",
    "PhaseModelValues",
    "PhPoints",
    "held_root",
    "ln_fugacity",
    "one_phase_ph",
    "select_roots",
]

type Array = NDArray[np.float64]

#: Venkatarathnam and Oellrich's q*: a root with Π above it is liquid-like (X08 F1).
LIQUID_LIKE_ABOVE: Final = 1.0


def _column[T: np.generic](part: NDArray[T], index: int) -> NDArray[T]:
    return part[:, index : index + 1].copy()


@dataclass(frozen=True, slots=True)
class Field:
    """One property at N points and R roots: its value and its derivatives in T, P and n."""

    value: Array
    d_t: Array
    d_p: Array
    #: ∂/∂n_j at fixed T, P and the other amounts: the value's shape plus a trailing axis C.
    d_n: Array

    def take(self, index: Array) -> Field:
        """The field at one root per point (`index` of shape (N,)), root axis kept at length 1."""
        return Field(*(_take(part, index) for part in (self.value, self.d_t, self.d_p, self.d_n)))

    def point(self, index: int) -> Field:
        """`PhaseModelValues.point` for one field."""
        return Field(*(_column(part, index) for part in (self.value, self.d_t, self.d_p, self.d_n)))


@dataclass(frozen=True, slots=True)
class PhaseModelValues:
    """A phase model at N points (module docstring for shapes and meaning)."""

    phase: str
    #: (R, N): the root exists at the point.
    present: NDArray[np.bool_]
    #: (R, N): Π, NaN for a split model's phase or an absent root.
    character: Array
    ln_phi: Field
    h: Field
    s: Field
    v: Field
    rho: Field
    #: (R, N): the density branch of each present root, −1 where absent; None: branch = index.
    branch: NDArray[np.int8] | None = None

    def point(self, index: int) -> PhaseModelValues:
        """The answer at point `index` alone, in the shapes of a one-point call: C-contiguous
        copies, so nothing of the batch is kept alive. For a face whose class declares
        `batch_exact = True` it is that call's answer bitwise (`docs/design/D08-scale.md` §5.2)."""
        return PhaseModelValues(
            phase=self.phase,
            present=_column(self.present, index),
            character=_column(self.character, index),
            ln_phi=self.ln_phi.point(index),
            h=self.h.point(index),
            s=self.s.point(index),
            v=self.v.point(index),
            rho=self.rho.point(index),
            branch=None if self.branch is None else _column(self.branch, index),
        )


class PhaseModelEvaluator(Protocol):
    """What a composed method's phase models answer (module docstring)."""

    @property
    def components(self) -> tuple[str, ...]:
        """The component order of `n` and of every component axis."""
        ...

    @property
    def fluid_model(self) -> Literal["split", "single"]: ...

    @property
    def phase_models(self) -> tuple[str, ...]:
        """The phase families the method evaluates (`FLUID` for a single model)."""
        ...

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        """The phase model `phase` at N points (T, P of shape (N,), n of shape (N, C))."""
        ...


def ln_fugacity(values: PhaseModelValues, pressure: Array, n: Array) -> Array:
    """ln f_i = ln n_i − ln n_tot + ln φ_i + ln P at every root, shape (R, N, C); −inf for a
    component with n_i = 0 (ADR 0064 D1's unknowns cover only components with z_i > 0)."""
    total = n.sum(axis=1, keepdims=True)
    with np.errstate(divide="ignore"):
        ln_x = np.log(n) - np.log(total)
    out: Array = values.ln_phi.value + (ln_x + np.log(pressure)[:, None])[None, :, :]
    return out


def select_roots(values: PhaseModelValues, index: Array) -> PhaseModelValues:
    """The values at one root per point (`index` of shape (N,)), R = 1 (F5 holds or switches a
    root by its index and character)."""
    return PhaseModelValues(
        phase=values.phase,
        present=_take(values.present, index),
        character=_take(values.character, index),
        ln_phi=values.ln_phi.take(index),
        h=values.h.take(index),
        s=values.s.take(index),
        v=values.v.take(index),
        rho=values.rho.take(index),
        branch=None if values.branch is None else _take(values.branch, index),
    )


def held_root(values: PhaseModelValues, root: int, k: int = 0) -> int | None:
    """The root index a slot holding `root` reads at point `k` (module docstring, **Roots**):
    `root` when present; else the one present root whose declared branch is `root`; else None."""
    present = values.present
    if 0 <= root < present.shape[0] and present[root, k]:
        return root
    if values.branch is None:
        return None
    (indices,) = np.nonzero(present[:, k])
    if indices.size == 1 and int(values.branch[indices[0], k]) == root:
        return int(indices[0])
    return None


def _take[A: np.generic](part: NDArray[A], index: Array) -> NDArray[A]:
    points = np.arange(part.shape[1])
    picked: NDArray[A] = part[np.asarray(index, dtype=np.intp), points][None, ...]
    return picked


@dataclass(frozen=True, slots=True)
class PhPoints:
    """One-phase PH points solved at once: T and the outputs' total derivatives in (h, P, n)."""

    temperature: Array
    #: (N,) Newton iterations until every point met the rule.
    iterations: int
    #: The values at the solved T, R = 1 (the chosen root).
    values: PhaseModelValues
    #: dT/dh (N,), dT/dP (N,), dT/dn (N, C) by the implicit function theorem on h(T, P, n) = ĥ.
    d_temperature: tuple[Array, Array, Array]


def one_phase_ph(
    evaluator: PhaseModelEvaluator,
    phase: str,
    molar_enthalpy: Array,
    pressure: Array,
    n: Array,
    seed: Array,
    root: Literal["smallest", "largest"] = "largest",
) -> PhPoints:
    """N one-phase PH points at once (D7's vectorised point solve, E-F4-7): Newton on T with the
    face's ∂h/∂T, all points stepped together, stopped when every |ΔT| ≤ 1e-13·T (at most 50
    steps); the root is the smallest or largest present one at each step."""
    temperature = np.asarray(seed, dtype=float).copy()
    iterations = 0
    for iterations in range(1, 51):  # noqa: B007 - the count is reported
        picked = _pick(evaluator.evaluate(phase, temperature, pressure, n), root)
        step = (picked.h.value[0] - molar_enthalpy) / picked.h.d_t[0]
        temperature = temperature - step
        if np.all(np.abs(step) <= 1e-13 * temperature):
            break
    picked = _pick(evaluator.evaluate(phase, temperature, pressure, n), root)
    h_t = picked.h.d_t[0]
    return PhPoints(
        temperature=temperature,
        iterations=iterations,
        values=picked,
        d_temperature=(1.0 / h_t, -picked.h.d_p[0] / h_t, -picked.h.d_n[0] / h_t[:, None]),
    )


def _pick(values: PhaseModelValues, root: Literal["smallest", "largest"]) -> PhaseModelValues:
    count = values.present.sum(axis=0)
    index = np.zeros_like(count) if root == "smallest" else count - 1
    return select_roots(values, index)
