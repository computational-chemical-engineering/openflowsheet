"""The Gibbs energy of slots at (T, P): the property calls of the reactive kernel (X13-spec 2.4).

`GibbsPoint` evaluates G/RT, the reduced potentials μ̄ and Φ = ∂ ln φ/∂n of every slot on its root of
least Gibbs energy. A registered method answers N points in about the time of one (it always forms
its analytic derivatives), so every evaluation here is one batched call.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from openflowsheet.methods.convention import P_STD
from openflowsheet.methods.cubic_pr import R
from openflowsheet.methods.phase_model import Array, PhaseModelEvaluator


@dataclass(frozen=True, slots=True)
class FluidValues:
    """ln φ, ∂ ln φ/∂n and v at N compositions over S+, each on its least-Gibbs root."""

    ln_phi: Array  # (N, m)
    slope: Array  # (N, m, m), symmetrised
    volume: Array  # (N,)


@dataclass(frozen=True, slots=True)
class SlotState:
    """The slots of an iterate, shape (slots, species of S+), and G/RT with its resolution ε_G."""

    ln: Array
    n: Array
    total: Array
    mu: Array
    slope: Array
    volume: Array
    gibbs: float
    floor: float

    @property
    def slots(self) -> int:
        return len(self.ln)

    @property
    def largest(self) -> int:
        return int(np.argmax(self.total))


class GibbsPoint:
    """The phase model at (T, P) over the species S+; `evaluator` None is the ideal gas."""

    def __init__(
        self,
        evaluator: PhaseModelEvaluator | None,
        temperature: float,
        pressure: float,
        standard: Sequence[float],
        species: Sequence[int],
        resolution: float,
    ) -> None:
        self.evaluator = evaluator
        self.temperature = temperature
        self.pressure = pressure
        self.width = len(standard)
        self.species = np.array(species, dtype=np.intp)
        self._resolution = resolution
        #: g°_i/RT + ln(P/P°) over S+; μ̄_i adds ln x_i + ln φ_i.
        self.pure: Array = np.asarray(standard, dtype=float)[self.species] + math.log(
            pressure / P_STD
        )

    def ideal(self) -> GibbsPoint:
        """The same point with φ = 1 (the ideal stage)."""
        point = object.__new__(GibbsPoint)
        point.__dict__.update(self.__dict__)
        point.evaluator = None
        return point

    def widened(self, part: Array) -> Array:
        """`part` (N, m) over S+ as amounts over every component, +0.0 outside S+."""
        full: Array = np.zeros((len(part), self.width))
        full[:, self.species] = part
        return full

    def fluid(self, n: Array) -> FluidValues:
        """The least-Gibbs root at N compositions `n` over S+."""
        count, m = n.shape
        if self.evaluator is None:
            volume = np.full(count, R * self.temperature / self.pressure)
            return FluidValues(np.zeros((count, m)), np.zeros((count, m, m)), volume)
        model = self.evaluator.phase_models[0]
        at_t, at_p = np.full(count, self.temperature), np.full(count, self.pressure)
        values = self.evaluator.evaluate(model, at_t, at_p, self.widened(n))
        ln_phi = values.ln_phi.value[:, :, self.species]
        gibbs = np.where(values.present, (ln_phi * n).sum(axis=2), np.inf)
        root, point = gibbs.argmin(axis=0), np.arange(count)
        slope = values.ln_phi.d_n[root, point][:, self.species][:, :, self.species]
        return FluidValues(
            ln_phi[root, point],
            (slope + slope.transpose(0, 2, 1)) / 2.0,
            values.v.value[root, point],
        )

    def look(self, ln: Array) -> SlotState:
        """The state at the amounts exp(ln)."""
        return self.looks([ln])[0]

    def looks(self, each: Sequence[Array]) -> list[SlotState]:
        """`look` at several iterates, in one call of the method."""
        ln = np.concatenate(each)
        n = np.exp(ln)
        fluid = self.fluid(n)
        mu = self.pure + (ln - np.log(n.sum(axis=1))[:, None]) + fluid.ln_phi
        parts = n * mu
        out, first = [], 0
        for one in each:
            at = slice(first, first + len(one))
            first = at.stop
            out.append(
                SlotState(
                    ln[at],
                    n[at],
                    n[at].sum(axis=1),
                    mu[at],
                    fluid.slope[at],
                    fluid.volume[at],
                    float(parts[at].sum()),
                    self._resolution * float(np.abs(parts[at]).sum()),
                )  # fmt: skip
            )
        return out
