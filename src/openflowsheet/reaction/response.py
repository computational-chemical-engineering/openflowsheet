"""The derivatives of an equilibrium state (X13-spec section 2.5, system (2.4)).

    d = derivatives(system, [feed], state, datum, face, held="enthalpy")

`held` names what stays fixed beside the inlets and P: the temperature, or the total enthalpy flow
Ḣ (W, on the datum of `FormationDatum`). At (h, P) the bordered system carries the energy row
itself, so it also serves one more phase than conserved rows (a pure fluid that boils), where the
system at (T, P) has no solution.

The state and its derivative are one function: the values come from one call of the method at the
state's own ln n, each slot on the root the state is on.

**Scaling.** The system is solved with h̄/(RT) less its part Bᵀη (η: the values of the basis species
in the largest slot) and θ̂ = −dT/T; the energy row then subtracts η·(B dn_I). It is the same system
in exact arithmetic, without the rounding of formation enthalpies that cancel over the balances.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.cubic_pr import R
from openflowsheet.methods.phase_model import Array, PhaseModelEvaluator
from openflowsheet.reaction.conserved import ConservedAmounts, log_total
from openflowsheet.reaction.controls import CONTROLS, Controls
from openflowsheet.reaction.equilibrium import (
    EquilibriumState,
    IdealGasFace,
    standard_potentials,
)
from openflowsheet.reaction.state import GibbsPoint, Pick, SlotState, nearest
from openflowsheet.reaction.steps import curvature, stiffness, weighted
from openflowsheet.reaction.structure import ReactingSystem

type Held = Literal["temperature", "enthalpy"]


class EquilibriumDerivativeSingularError(ArithmeticError):
    """The state has no derivative: a slot at its spinodal, or (2.4) without full rank (at (T, P)
    a reactive azeotrope or more phases than conserved rows)."""


@dataclass(frozen=True, slots=True)
class FormationDatum:
    """The reaction-consistent datum: the ideal gases of `face` with their formation enthalpies
    (J/mol) and standard entropies (J/(mol K)) at (T°, P°). The method's h must have the datum of
    `face.ideal_gas` (0 at T°)."""

    face: IdealGasFace
    enthalpy: tuple[float, ...]
    entropy: tuple[float, ...]

    def potentials(self, temperature: float) -> tuple[float, ...]:
        """g°/RT at T and P°."""
        return standard_potentials(self.face, temperature, self.enthalpy, self.entropy)


@dataclass(frozen=True, slots=True)
class HeatState:
    """The slots with their partial molar enthalpies and volumes, from one call of the method."""

    state: SlotState
    #: Each slot is above the smallest root of its composition.
    high: NDArray[np.bool_]
    #: h̄_i/(RT) with formation, and v̄_i/(RT), 1/Pa: (slots, species of S+).
    enthalpy: Array
    volume: Array
    #: C_p/R, mol/s, and (∂Ḣ/∂P)/(RT), mol/(s Pa): all slots together, at fixed amounts.
    capacity: float
    push: float

    @property
    def flow(self) -> float:
        """Ḣ/(RT), mol/s."""
        return float((self.state.n * self.enthalpy).sum())


@dataclass(frozen=True, slots=True)
class Conditions:
    """What a solve holds beside the amounts and T or Ḣ: P, the datum, the phase model (None: ideal
    gas) and the method's domain in T."""

    pressure: float
    datum: FormationDatum
    evaluator: PhaseModelEvaluator | None
    domain: tuple[float, float]


def heat_state(point: GibbsPoint, datum: FormationDatum, ln: Array, pick: Pick) -> HeatState:
    """The slots at exp(ln), each on the root that `pick` chooses."""
    state, values, high = point.held(ln, pick)
    rt, on = R * point.temperature, point.species
    formation = np.asarray(datum.enthalpy)[on]
    if values is None:
        h, cp, _ = datum.face.ideal_gas(np.array([point.temperature]))
        partial = np.broadcast_to((h[0, on] + formation) / rt, state.n.shape)
        volume = np.full(state.n.shape, 1.0 / point.pressure)
        return HeatState(state, high, partial, volume, float((state.n @ cp[0, on]).sum()) / R, 0.0)
    molar, v, total = values.h, values.v, state.total[:, None]
    return HeatState(
        state,
        high,
        (molar.value[0][:, None] + total * molar.d_n[0][:, on] + formation) / rt,
        (v.value[0][:, None] + total * v.d_n[0][:, on]) / rt,
        float(state.total @ molar.d_t[0]) / R,
        float(state.total @ molar.d_p[0]) / rt,
    )


class Bordered:
    """System (2.4) at a state. `held` "temperature" drops the energy row and θ̂."""

    def __init__(self, amounts: ConservedAmounts, heat: HeatState, held: Held) -> None:
        state = self._state = heat.state
        self.basis = amounts.at(log_total(state.ln))
        b = self.basis.matrix
        self._level = heat.enthalpy[state.largest, self.basis.pivots]
        #: h̄/(RT) less Bᵀη: the same reaction enthalpies.
        self.enthalpy: Array = heat.enthalpy - self._level @ b
        self._k = curvature(state)
        known = [np.broadcast_to(b.T, (state.slots, *b.T.shape))]
        spread = [state.n.sum(axis=0)[self.basis.pivots], state.total]
        self._held = held
        if held == "enthalpy":
            known.append(-self.enthalpy[:, :, None])
            spread.insert(1, state.total.sum()[None])
        self._known: Array = np.concatenate(known, axis=2)
        self._columns = weighted(state, self._k, 1.0, self._known)
        rank = self._rank = self._known.shape[2]
        matrix = np.zeros((rank + state.slots, rank + state.slots))
        matrix[:rank, :rank] = self._gathered(self._columns)
        if held == "enthalpy":
            matrix[rank - 1, rank - 1] += heat.capacity
        border = (state.n[:, :, None] * self._known).sum(axis=1)
        matrix[:rank, rank:], matrix[rank:, :rank] = border.T, border
        self._scale: Array = 1.0 / np.sqrt(np.concatenate(spread))
        self._matrix: Array = self._scale[:, None] * matrix * self._scale

    def _gathered(self, relative: Array) -> Array:
        """Σ_p (known)ᵀ (n_p · relative_p)."""
        parts = self._known.transpose(0, 2, 1) @ (self._state.n[:, :, None] * relative)
        out: Array = parts.sum(axis=0)
        return out

    @property
    def regular(self) -> bool:
        """The scaled matrix is finite and has full rank in binary64."""
        finite = bool(np.isfinite(self._matrix).all())
        return finite and int(np.linalg.matrix_rank(self._matrix)) == len(self._matrix)

    def solve(self, balance: Array, drive: Array, energy: Array) -> tuple[Array, Array]:
        """(Δn/n per slot, species and column; θ̂ = −ΔT/T per column) of
        Δn_p = s_p n_p + M̂_p⁻¹(Bᵀλ − θ̂ h̄/(RT) − `drive`) with Σ_p B Δn_p = `balance` and, where the
        enthalpy is held, Σ_p Δn_pᵀh̄_p/(RT) − θ̂ C_p/R = `energy`. One column per case."""
        state, rank = self._state, self._rank
        driven = weighted(state, self._k, 1.0, drive)
        first = balance
        if self._held == "enthalpy":
            first = np.concatenate([balance, (self._level @ balance - energy)[None]])
        slots = (state.n[:, :, None] * drive).sum(axis=1)
        right = np.concatenate([first + self._gathered(driven), slots])
        found = self._scale[:, None] * np.linalg.solve(self._matrix, self._scale[:, None] * right)
        relative = found[rank:][:, None, :] + self._columns @ found[:rank] - driven
        theta = found[rank - 1] if self._held == "enthalpy" else np.zeros(right.shape[1])
        return relative, theta


@dataclass(frozen=True, slots=True)
class EquilibriumDerivatives:
    """∂n_ip and ∂T, phases in the order of the state, components in component order. A component
    outside S+ has zero rows and a zero column: S+ is held."""

    held: Held
    #: ∂n_ip/∂n_I,j (phases, i, j): all inlets enter as their sum.
    inlets: Array
    #: ∂n_ip/∂T, mol/(s K), or ∂n_ip/∂Ḣ, mol/J: (phases, i).
    level: Array
    #: ∂n_ip/∂P, mol/(s Pa).
    pressure: Array
    #: ∂T/∂n_I,j; ∂T/∂T or ∂T/∂Ḣ; ∂T/∂P: 0, 1 and 0 where the temperature is held.
    temperature_inlets: Array
    temperature_level: float
    temperature_pressure: float


def respond(
    amounts: ConservedAmounts, point: GibbsPoint, heat: HeatState, held: Held
) -> EquilibriumDerivatives:
    """`derivatives` at slots that are already evaluated."""
    if stiffness(heat.state) is None:
        raise EquilibriumDerivativeSingularError("a slot is at or beyond its spinodal")
    system = Bordered(amounts, heat, held)
    if not system.regular:
        raise EquilibriumDerivativeSingularError("the bordered system is singular")
    slots, m = heat.state.n.shape
    b, t = system.basis.matrix, point.temperature
    # columns: the species of S+ in the inlet, then T or Ḣ, then P
    balance = np.concatenate([b, np.zeros((len(b), 2))], axis=1)
    drive, energy = np.zeros((slots, m, m + 2)), np.zeros(m + 2)
    drive[:, :, m + 1] = heat.volume
    if held == "enthalpy":
        energy[m] = 1.0 / (R * t)
        energy[m + 1] = -heat.push
    else:
        drive[:, :, m] = -system.enthalpy / t
    relative, theta = system.solve(balance, drive, energy)
    change = heat.state.n[:, :, None] * relative
    on, width = point.species, point.width
    inlets = np.zeros((slots, width, width))
    inlets[np.ix_(np.arange(slots), on, on)] = change[:, :, :m]
    warming = -t * theta
    by_inlet = np.zeros(width)
    by_inlet[on] = warming[:m]
    return EquilibriumDerivatives(
        held,
        inlets,
        point.widened(change[:, :, m]),
        point.widened(change[:, :, m + 1]),
        by_inlet,
        float(warming[m]) if held == "enthalpy" else 1.0,
        float(warming[m + 1]),
    )


def derivatives(
    system: ReactingSystem,
    inlets: Sequence[Sequence[float]],
    state: EquilibriumState,
    datum: FormationDatum,
    evaluator: PhaseModelEvaluator | None = None,
    *,
    held: Held = "temperature",
    controls: Controls = CONTROLS,
) -> EquilibriumDerivatives:
    """The derivatives of `state`, the equilibrium of `inlets`, in the inlet amounts, in T or Ḣ and
    in P. The enthalpy flow is held as a number: matter that enters with its own enthalpy h_j adds
    h_j times the column of Ḣ. `EquilibriumDerivativeSingularError` where there are none."""
    amounts = ConservedAmounts(system, inlets, controls)
    point = point_at(amounts, datum, evaluator, state.temperature, state.pressure, controls)
    return respond(amounts, point, evaluated(point, datum, state), held)


def point_at(
    amounts: ConservedAmounts,
    datum: FormationDatum,
    evaluator: PhaseModelEvaluator | None,
    temperature: float,
    pressure: float,
    controls: Controls,
) -> GibbsPoint:
    """The phase model at (T, P) with the potentials of `datum`."""
    standard = datum.potentials(temperature)
    species, floor = amounts.species, controls.resolution
    return GibbsPoint(evaluator, temperature, pressure, standard, species, floor)


def evaluated(point: GibbsPoint, datum: FormationDatum, state: EquilibriumState) -> HeatState:
    """The slots of a returned state, on their own roots."""
    ln = np.array([phase.ln_amounts for phase in state.phases])
    volume = np.array([phase.molar_volume for phase in state.phases])
    return heat_state(point, datum, ln, nearest(volume))
