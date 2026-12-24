"""The reactive equilibrium kernel at (T, P): the phases and amounts of least Gibbs energy that a
feed can reach (X13-spec sections 2.2 to 2.4, 2.6, 2.7; package X13, work order WO2).

    system = ReactingSystem.of_elements(rows)          # or .of_reactions(reactions, rows)
    g0 = standard_potentials(face, T, h_formation, s_standard)
    state = equilibrium(system, [feed], T, P, g0, face)

`face` is a registered method's phase-model face (its FLUID model, analytic derivatives); None is
the ideal gas. Amounts are in mol/s in component order. The result satisfies the conserved amounts,
has equal μ̄_i = (B'λ)_i in every slot, and no trial of the stability test lies below its tangent
plane (tm* < −1e-9), except of a phase that would hold less than τ_β = 1e-12 of all matter. Every
exit without convergence is `ReactionEquilibriumNotConvergedError` with its stage and returns no
state.

**Near a phase boundary.** Where a slot was removed on the way and G/RT of the returned state equals
that of the state with the slot within ε_G, the result says so (`near_threshold`): G does not
resolve the number of phases there, the stability test decided it. A descent with several slots
whose steps no longer contract gets the same trial: its least slot is removed, and the state with
fewer phases is the result if G is no higher than that and no trial is a witness. With a witness,
once per solve, that slot is opened again at its own size; otherwise the exit is `newton`.

A slot that is below τ_β after two steps is no phase. It leaves, its witness is **left unopened**
while G stays what it was, and the state without it is the result, marked `near_threshold`.

Nothing imports this package yet: units, services and schemas follow in later work orders.
"""

from __future__ import annotations

from collections.abc import Sequence
from copy import copy
from dataclasses import dataclass
from typing import Final, Protocol

import numpy as np

from openflowsheet.methods.cubic_pr import R
from openflowsheet.methods.phase_model import Array, PhaseModelEvaluator
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import (
    CONTROLS,
    Controls,
    ReactionEquilibriumNotConvergedError,
)
from openflowsheet.reaction.descent import Course, Descent, Entry, Kind, Landing, Newcomer
from openflowsheet.reaction.slots import find_witness, opened, replaced
from openflowsheet.reaction.state import GibbsPoint, SlotState
from openflowsheet.reaction.structure import ReactingSystem

__all__ = [
    "EquilibriumState",
    "IdealGasFace",
    "PhaseAmounts",
    "equilibrium",
    "standard_potentials",
]

#: Section 2.7: a result below the least normal double is returned as +0.0.
_LEAST_NORMAL: Final = 2.2250738585072014e-308


class IdealGasFace(Protocol):
    """A face that answers its components' ideal gases (datum 0 at (T°, P°))."""

    def ideal_gas(self, temperature: Array) -> tuple[Array, Array, Array]: ...


def standard_potentials(
    face: IdealGasFace,
    temperature: float,
    formation_enthalpy: Sequence[float],
    standard_entropy: Sequence[float],
) -> tuple[float, ...]:
    """g_i(T, P°)/RT of the ideal gases on a reaction-consistent datum: `formation_enthalpy`
    (J/mol) and `standard_entropy` (J/(mol K)) at T°, P°."""
    h, _, s = face.ideal_gas(np.array([temperature]))
    enthalpy = np.asarray(formation_enthalpy) + h[0]
    entropy = np.asarray(standard_entropy) + s[0]
    g = (enthalpy - temperature * entropy) / (R * temperature)
    return tuple(float(x) for x in g)


@dataclass(frozen=True, slots=True)
class PhaseAmounts:
    """One phase: amounts in component order (+0.0 outside S+ and below the least normal double),
    ln n over S+ and the molar volume, m³/mol."""

    amounts: tuple[float, ...]
    ln_amounts: tuple[float, ...]
    molar_volume: float


@dataclass(frozen=True, slots=True)
class EquilibriumState:
    """The equilibrium at (T, P), phases in the order of decreasing molar volume."""

    temperature: float
    pressure: float
    #: Σ_p n_p per component; a component no reaction touches is the feed's double.
    amounts: tuple[float, ...]
    phases: tuple[PhaseAmounts, ...]
    #: S+ (section 2.3), component indices.
    reachable: tuple[int, ...]
    #: The components of S+ whose amount underflowed (the notice `trace_underflow`).
    underflowed: tuple[int, ...]
    #: G/RT, mol/s, and the resolution ε_G it is known to.
    gibbs: float
    resolution: float
    #: σ of section 2.4: the compositions, and each phase as a share of all matter, are within it.
    accuracy: float
    near_threshold: bool
    log: tuple[Entry, ...]

    @property
    def steps(self) -> int:
        """Steps of all descents: substitution, Newton, refused Newton and damped."""
        return sum(entry.is_step for entry in self.log)


def equilibrium(
    system: ReactingSystem,
    inlets: Sequence[Sequence[float]],
    temperature: float,
    pressure: float,
    standard: Sequence[float],
    evaluator: PhaseModelEvaluator | None = None,
    *,
    starts: Sequence[Sequence[float]] | None = None,
    controls: Controls = CONTROLS,
) -> EquilibriumState:
    """The state of least Gibbs energy at (T, P) that `inlets` (one row of amounts per inlet) can
    reach by the reactions of `system`. `standard`: `standard_potentials`. `starts`: ln n over S+
    per slot, any finite values; several slots skip the ideal stage. No matter is a `ValueError`:
    zero flow is the unit's rule, not a state."""
    amounts = ConservedAmounts(system, inlets, controls)
    point = GibbsPoint(
        evaluator, temperature, pressure, standard, amounts.species, controls.resolution
    )
    ln = amounts.start() if starts is None else np.array(starts, dtype=float)
    return solved(point, amounts, controls, ln)


def solved(
    point: GibbsPoint, amounts: ConservedAmounts, controls: Controls, ln: Array
) -> EquilibriumState:
    """`equilibrium` at `point` from ln n."""
    search = _Search(point, amounts, controls)
    landing = search.ideal(ln) if point.evaluator is None else search.run(ln)
    return result(point, amounts, landing, search.course.log, search.near_threshold)


@dataclass(slots=True)
class _Kept:
    """The state before the first of several removals in a row, the slot opened last and those left
    unopened there, and whether it had stalled."""

    state: SlotState
    newcomer: Newcomer | None
    faded: tuple[Newcomer, ...]
    stalled: bool


class _Search:
    """Section 2.4's algorithm over the number of slots."""

    def __init__(self, point: GibbsPoint, amounts: ConservedAmounts, controls: Controls) -> None:
        self.course = Course(controls.refused_reach)
        self.near_threshold = False
        self._point, self._amounts, self._controls = point, amounts, controls
        self._kept: _Kept | None = None
        self._openings = self._reopened = 0

    def ideal(self, ln: Array) -> Landing:
        """The whole solve of the ideal gas method."""
        return self._descend(self._point.ideal(), ln, self._controls.newton_stop, None)

    def run(self, ln: Array) -> Landing:
        """Steps 1 to 6 on the real method."""
        if len(ln) == 1:
            ln = self._first(ln)
        hold = 0
        while True:
            landing = self._descend(self._point, ln, self._controls.newton_stop, hold)
            if landing.ask in ("leave", "stalled"):
                ln, hold = self._remove(landing), 0
                continue
            found = self._judge(landing)
            if found is None:
                return landing
            ln, hold = found

    def _descend(self, point: GibbsPoint, ln: Array, stop: float, hold: int | None) -> Landing:
        return Descent(point, self._amounts, self._controls, self.course, stop, hold).run(ln)

    def _note(self, kind: Kind, state: SlotState) -> None:
        self.course.log.append(Entry(kind, state.gibbs, state.floor))

    def _first(self, ln: Array) -> Array:
        """Steps 1 and 2: the ideal stage, and the stability of its composition."""
        stop = self._controls.ideal_stage_stop
        ln = self._descend(self._point.ideal(), ln, stop, None).state.ln
        state = self._point.look(ln)
        self._note("stage", state)
        if self._amounts.rank == 1:
            return ln
        witness = find_witness(self._point, state)
        return ln if witness is None else self._open(state, witness.composition)

    def _open(self, state: SlotState, w: Array) -> Array:
        """Step 6."""
        self._openings += 1
        if self._openings > self._controls.openings:
            raise ReactionEquilibriumNotConvergedError("phases")
        self._kept, self.course.reach = None, self._controls.refused_reach
        full = state.slots >= self._amounts.rank
        self.course.newcomer = Newcomer(w, state.gibbs, place=0 if full else 1)
        if full:
            self._note("slot replaced", state)
            return replaced(self._amounts, state, w)
        self._note("slot opened", state)
        return opened(self._point, state, w, self._controls)

    def _remove(self, landing: Landing) -> Array:
        """Step 4 (b), and the same trial for a slot whose steps no longer contract."""
        stalled = landing.ask == "stalled"
        if self._kept is None:
            course = self.course
            self._kept = _Kept(landing.state, copy(course.newcomer), course.faded, stalled)
        self._kept.stalled |= stalled
        self._note("slot removed", landing.state)
        stay = [k for k in range(landing.state.slots) if k != landing.slot]
        self.course.moved([*stay], small=False)
        self.course.reach = self._controls.refused_reach
        kept: Array = landing.state.ln[stay]
        return kept

    def _judge(self, landing: Landing) -> tuple[Array, int] | None:
        """Step 5: None when the landing is the result, else (ln n, hold) of the next descent."""
        state, patience = landing.state, self._controls.patience
        unopened = self.course.unopened(state)
        witness = find_witness(self._point, state, unopened)
        if landing.ask == "test" and (witness is None or state.slots >= self._amounts.rank):
            return state.ln, patience
        kept = self._kept
        margin = state.floor if witness is None else -state.floor
        if kept is not None and state.gibbs > kept.state.gibbs + margin:
            if not kept.stalled:
                return self._restore(kept), patience
            if witness is None or self._reopened >= self._controls.reopenings:
                raise ReactionEquilibriumNotConvergedError("newton")
            self._reopened += 1  # no state to go back to: W is opened at its own size
        if witness is not None:
            return self._open(state, witness.composition), 0
        if not landing.stable:
            raise ReactionEquilibriumNotConvergedError("stability")
        unresolved = kept is not None and state.gibbs >= kept.state.gibbs - state.floor
        self.near_threshold = unresolved or bool(unopened)
        return None

    def _restore(self, kept: _Kept) -> Array:
        """The removal was wrong: back to the kept state."""
        self._note("slot restored", kept.state)
        self._kept = None
        self.course.newcomer, self.course.faded = kept.newcomer, kept.faded
        self.course.reach = self._controls.restored_reach
        return kept.state.ln


def result(
    point: GibbsPoint,
    amounts: ConservedAmounts,
    landing: Landing,
    log: Sequence[Entry],
    near_threshold: bool = False,
) -> EquilibriumState:
    """The public state of a landing."""
    state = landing.state
    n = state.n
    fed = np.array([float(a) for a in amounts.feed])[point.species]
    untouched = amounts.untouched()
    if state.slots == 1:
        n = n.copy()
        n[0, untouched] = fed[untouched]
    n = np.where(n < _LEAST_NORMAL, 0.0, n)
    total = n.sum(axis=0)
    total[untouched] = fed[untouched]
    phases = [
        PhaseAmounts(
            tuple(point.widened(n[k][None])[0].tolist()),
            tuple(state.ln[k].tolist()),
            float(state.volume[k]),
        )
        for k in np.argsort(-state.volume, kind="stable")
    ]
    return EquilibriumState(
        temperature=point.temperature,
        pressure=point.pressure,
        amounts=tuple(point.widened(total[None])[0].tolist()),
        phases=tuple(phases),
        reachable=amounts.species,
        underflowed=tuple(int(i) for i in point.species[total == 0.0]),
        gibbs=state.gibbs,
        resolution=state.floor,
        accuracy=landing.accuracy,
        near_threshold=near_threshold,
        log=tuple(log),
    )
