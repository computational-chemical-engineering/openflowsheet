"""The reactive equilibrium at (h, P) (X13-spec section 2.5).

    found = equilibrium_at_enthalpy(system, [feed], enthalpy_flow, P, datum, face, domain=(lo, hi))

It is the state of largest entropy with the enthalpy flow Ḣ, not the state of least G among those
with that enthalpy. A state of least G at its own temperature with that enthalpy is that state, so
every solve is one of `equilibrium`'s and only T is searched.

**The search.** Ḣ of the least-G states never falls with T. A bracket in T closes on it by Newton
with ∂T/∂Ḣ of the bordered system. Where phases appear within a bracket that no search in T
resolves (a pure fluid, or one with a trace), Newton leaves the bracket: the slots of both ends,
mixed by the lever rule, then start Newton in (ln n, T) with the energy row. The lever rule is only
the start: a trace is far from its equilibrium there. That state is accepted when every slot is
convex and no trial of the stability test is a witness; otherwise the bracket is halved.

**Three rules of the path** choose the next T or the next start and accept no state. Between two
known ends a step longer than half the step before the last one is replaced by the midpoint: across
a kink of Ḣ(T) Newton can jump from side to side. A T at rest whose Ḣ is not the wanted one starts
the (h, P) system. A T at which the solve ends typed moves the search on, six times at most.

Ḣ outside the range of `domain`, like a bracket closed without an accepted state, is the typed
failure `enthalpy`; the first is its subclass `EnthalpyOutsideDomainError`.

`from_slots` is the (h, P) system alone, from the slots of a state nearby: the solve at a fixed set.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.cubic_pr import R
from openflowsheet.methods.phase_model import Array, PhaseModelEvaluator
from openflowsheet.reaction.conserved import ConservedAmounts, log_total
from openflowsheet.reaction.controls import (
    CONTROLS,
    Controls,
    EnthalpyOutsideDomainError,
    ReactionEquilibriumNotConvergedError,
)
from openflowsheet.reaction.descent import Entry, Landing
from openflowsheet.reaction.equilibrium import EquilibriumState, result, solved
from openflowsheet.reaction.response import (
    Bordered,
    EquilibriumDerivativeSingularError,
    FormationDatum,
    HeatState,
    evaluated,
    heat_state,
    point_at,
    respond,
)
from openflowsheet.reaction.slots import find_witness
from openflowsheet.reaction.state import GibbsPoint, SlotState, branch
from openflowsheet.reaction.steps import stiffness
from openflowsheet.reaction.structure import ReactingSystem


@dataclass(frozen=True, slots=True)
class EnthalpyState:
    """The equilibrium at (h, P). `solves`: equilibria at (T, P) on the way. `joint`: the state is
    the solution of the (h, P) system from the slots of a bracket's two ends."""

    state: EquilibriumState
    solves: int
    joint: bool


def equilibrium_at_enthalpy(
    system: ReactingSystem,
    inlets: Sequence[Sequence[float]],
    enthalpy_flow: float,
    pressure: float,
    datum: FormationDatum,
    evaluator: PhaseModelEvaluator | None = None,
    *,
    domain: tuple[float, float],
    start: float | None = None,
    controls: Controls = CONTROLS,
) -> EnthalpyState:
    """The equilibrium of `inlets` with the enthalpy flow `enthalpy_flow` (W, on `datum`) at
    `pressure`, its temperature inside `domain` (K). `start`: the first temperature, K; it does not
    change the state."""
    amounts = ConservedAmounts(system, inlets, controls)
    return search_enthalpy(
        amounts, enthalpy_flow, pressure, datum, evaluator,
        domain=domain, start=start, controls=controls,
    )  # fmt: skip


def search_enthalpy(
    amounts: ConservedAmounts,
    enthalpy_flow: float,
    pressure: float,
    datum: FormationDatum,
    evaluator: PhaseModelEvaluator | None,
    *,
    domain: tuple[float, float],
    start: float | None = None,
    controls: Controls = CONTROLS,
) -> EnthalpyState:
    """`equilibrium_at_enthalpy` of amounts that are already summed."""
    search = _Search(amounts, enthalpy_flow, pressure, datum, evaluator, controls)
    return search.run(domain, math.sqrt(domain[0] * domain[1]) if start is None else start)


@dataclass(frozen=True, slots=True)
class _End:
    """The equilibrium at one temperature: `gap` is its Ḣ less the wanted one, W."""

    temperature: float
    state: EquilibriumState
    heat: HeatState
    gap: float


@dataclass(slots=True)
class _Bracket:
    """The temperatures and the ends known so far on both sides, and Newton's last two steps."""

    lo: float
    hi: float
    above: _End | None = None
    below: _End | None = None
    _last: float = math.inf
    _before_last: float = math.inf

    def close(self, end: _End) -> None:
        if end.gap > 0:
            self.hi, self.above = end.temperature, end
        else:
            self.lo, self.below = end.temperature, end

    def away_from(self, t: float) -> float:
        """Halfway from `t` to the farther end: the midpoint when `t` is an end. It is none where
        its solve was typed."""
        return (t + (self.hi if self.hi - t > t - self.lo else self.lo)) / 2.0

    def jumps(self, step: float) -> bool:
        """Between two known ends, a step longer than half the step before the last one."""
        before_last, self._before_last, self._last = self._before_last, self._last, abs(step)
        both = self.above is not None and self.below is not None
        return both and abs(step) > before_last / 2.0


@dataclass(frozen=True, slots=True)
class _Mixture:
    """The start of the (h, P) system: the slots' ln n, their branches and T."""

    ln: Array
    high: NDArray[np.bool_]
    temperature: float


@dataclass(frozen=True, slots=True)
class _Size:
    """A step of the (h, P) system. `largest`: M = max(|Δ ln n|, |ΔT|/T). `accuracy`: σ, which is M
    with a slot's own scale s_p weighed by its share of all matter: rounding moves a slot of share
    1e-10 by 1e-6 to 1e-3 of itself for ever. Compositions count in full, traces of a small slot
    included. `own`: max |s_p|. `empties`: some s_p ≤ −1."""

    largest: float
    accuracy: float
    own: float
    empties: bool


def _size(state: SlotState, relative: Array, warming: float) -> _Size:
    """`relative`: Δ ln n; `warming`: |ΔT|/T."""
    own = (state.n * relative).sum(axis=1) / state.total
    shares = np.abs(own) * state.total / state.total.sum()
    composition = float(np.abs(relative - own[:, None]).max())
    return _Size(
        largest=max(float(np.abs(relative).max()), warming),
        accuracy=max(warming, float(shares.max()), composition),
        own=float(np.abs(own).max()),
        empties=bool(own.min() <= -1.0),
    )


@dataclass(slots=True)
class _Rest:
    """The stop of the (h, P) system: M is at the stop, or neither M nor σ halves any longer and
    both are small."""

    controls: Controls
    _last: float = math.inf
    _last_accuracy: float = math.inf

    def reached(self, size: _Size) -> bool:
        controls, last, before = self.controls, self._last, self._last_accuracy
        self._last, self._last_accuracy = size.largest, size.accuracy
        if size.largest <= controls.enthalpy_stop:
            return True
        if max(last, size.own) > controls.joint_reach or size.largest <= last / 2.0:
            return False
        at_rest = size.accuracy <= controls.enthalpy_stop or size.accuracy > before / 2.0
        return at_rest and size.accuracy <= controls.joint_floor


type Landed = tuple[GibbsPoint, Landing, list[Entry]]


@dataclass(slots=True)
class _Search:
    amounts: ConservedAmounts
    wanted: float
    pressure: float
    datum: FormationDatum
    evaluator: PhaseModelEvaluator | None
    controls: Controls
    #: Solves at (T, P), and those of them that ended typed.
    _solves: int = 0
    _typed: int = 0

    def run(self, domain: tuple[float, float], t: float) -> EnthalpyState:
        """The bracketed search in T."""
        bracket, stop = _Bracket(*domain), self.controls.enthalpy_stop
        for _ in range(self.controls.enthalpy_solves):
            found, step = self._newton(bracket, t)
            jumps, inside = bracket.jumps(step), bracket.lo < t + step < bracket.hi
            if found is None and not inside:
                found = self._between(bracket.above, bracket.below)
            if found is not None:
                return found
            if inside and not jumps:
                t += step
            elif bracket.hi - bracket.lo <= stop * t:
                break
            else:
                t = bracket.away_from(t)
        if bracket.above is None and bracket.below is not None:
            raise EnthalpyOutsideDomainError("above", domain)
        if bracket.below is None and bracket.above is not None:
            raise EnthalpyOutsideDomainError("below", domain)
        raise ReactionEquilibriumNotConvergedError("enthalpy")

    def _newton(self, bracket: _Bracket, t: float) -> tuple[EnthalpyState | None, float]:
        """The solve at `t`, which closes the bracket: the result, or Newton's step; ∞ where there
        is none."""
        end = self._tried(t)
        if end is None:
            return None, math.inf
        bracket.close(end)
        step = self._step(end)
        if abs(step) <= self.controls.enthalpy_stop * t:
            return self._at_rest(end), math.inf
        return None, step

    def _tried(self, t: float) -> _End | None:
        """The equilibrium at `t`; None where that solve is typed, `typed_solves` times at most."""
        self._solves += 1
        try:
            return self._solve(t)
        except ReactionEquilibriumNotConvergedError:
            self._typed += 1
            if self._typed > self.controls.typed_solves:
                raise
            return None

    def _point(self, t: float) -> GibbsPoint:
        return point_at(self.amounts, self.datum, self.evaluator, t, self.pressure, self.controls)

    def _solve(self, t: float) -> _End:
        point = self._point(t)
        state = solved(point, self.amounts, self.controls, self.amounts.start())
        heat = evaluated(point, self.datum, state)
        return _End(t, state, heat, R * t * heat.flow - self.wanted)

    def _at_rest(self, end: _End) -> EnthalpyState | None:
        """The result at a T that Newton no longer moves: `end` when its Ḣ is the wanted one, else
        the (h, P) system from its slots. Where Ḣ rises so steeply that T does not fix the split,
        |ΔT| ≤ 1e-12 T leaves up to 1e-6 RT per mole open."""
        t, matter = end.temperature, float(end.heat.state.total.sum())
        if abs(end.gap) <= self.controls.enthalpy_closure * R * t * matter:
            return EnthalpyState(end.state, self._solves, joint=False)
        return self._accepted(_Mixture(end.heat.state.ln, end.heat.high, t), t, t)

    def _step(self, end: _End) -> float:
        """Newton's step in T; ∞, which leaves every bracket, where the state has no derivative."""
        if end.gap == 0.0:
            return 0.0
        try:
            slope = respond(self.amounts, self._point(end.temperature), end.heat, "enthalpy")
        except EquilibriumDerivativeSingularError:
            return math.inf
        return -end.gap * slope.temperature_level

    def from_slots(self, near: EquilibriumState, domain: tuple[float, float]) -> Landed | None:
        """The (h, P) system from the slots of `near`; None when it gives up or ends at a slot
        that is not convex. No stability test: the set is given."""
        point = self._point(near.temperature)
        high = evaluated(point, self.datum, near).high
        ln = np.array([phase.ln_amounts for phase in near.phases])
        found = self._joint(_Mixture(ln, high, near.temperature), *domain)
        if found is None or stiffness(found[1].state) is None:
            return None
        return found

    # -- between two ends --------------------------------------------------------------------

    def _between(self, above: _End | None, below: _End | None) -> EnthalpyState | None:
        """The equilibrium from the slots of both ends."""
        if above is None or below is None or not above.gap > 0.0 > below.gap:
            return None
        lo, hi = below.temperature, above.temperature
        added, apart = (_mixture(above, below, self.controls, add) for add in (True, False))
        found = self._accepted(added, lo, hi)
        if found is None and len(added.ln) < len(apart.ln):
            return self._accepted(apart, lo, hi)
        return found

    def _accepted(self, start: _Mixture, lo: float, hi: float) -> EnthalpyState | None:
        """The state of the (h, P) system from `start`, T within [lo, hi], if it is the
        equilibrium: every slot convex and no trial a witness (2.5, step 3)."""
        if len(start.ln) > self.amounts.rank + 1:
            return None
        found = self._joint(start, lo, hi)
        if found is None:
            return None
        point, landing, log = found
        if stiffness(landing.state) is None or find_witness(point, landing.state) is not None:
            return None
        state = result(point, self.amounts, landing, log)
        return EnthalpyState(state, self._solves, joint=True)

    def _joint(self, start: _Mixture, lo: float, hi: float) -> Landed | None:
        """Newton in (ln n, T) on system (2.5), every slot on its branch; None when it gives up."""
        controls, t, ln = self.controls, start.temperature, start.ln
        log: list[Entry] = []
        rest, emptying = _Rest(controls), 0
        lo, hi = lo * (1.0 - controls.bracket_slack), hi * (1.0 + controls.bracket_slack)
        for _ in range(controls.joint_iterations):
            point = self._point(t)
            heat = heat_state(point, self.datum, self.amounts.project(ln), branch(start.high))
            state = heat.state
            if state.total.min() <= controls.tau_beta * state.total.sum():
                return None
            step = self._joint_step(heat, t)
            if step is None:
                return None
            relative, warming = step
            size = _size(state, relative, abs(warming) / t)
            emptying = emptying + 1 if size.empties else 0
            if emptying >= controls.joint_emptying or not lo <= t <= hi:
                return None
            log.append(Entry("joint", state.gibbs, state.floor, size.largest, 1.0))
            if rest.reached(size):
                return point, Landing(state, accuracy=size.accuracy), log
            ln = state.ln + np.clip(relative, -1.0, 1.0)
            t += float(np.clip(warming, -controls.joint_warming * t, controls.joint_warming * t))
        return None

    def _joint_step(self, heat: HeatState, t: float) -> tuple[Array, float] | None:
        """(Δ ln n, ΔT) of (2.5); None where the system is singular."""
        system, state = Bordered(self.amounts, heat, "enthalpy"), heat.state
        b, basis = system.basis.matrix, system.basis
        balance = basis.amounts - (state.n @ b.T).sum(axis=0)
        gap = state.mu - state.mu[state.largest, basis.pivots] @ b
        missing = self.wanted / (R * t) - heat.flow
        try:
            relative, theta = system.solve(balance[:, None], gap[:, :, None], np.array([missing]))
        except np.linalg.LinAlgError:
            return None
        if not (np.isfinite(relative).all() and np.isfinite(theta).all()):
            return None
        return relative[:, :, 0], -t * float(theta[0])


def from_slots(
    amounts: ConservedAmounts,
    near: EquilibriumState,
    enthalpy_flow: float,
    pressure: float,
    datum: FormationDatum,
    evaluator: PhaseModelEvaluator | None,
    domain: tuple[float, float],
    controls: Controls = CONTROLS,
) -> EquilibriumState | None:
    """The state with the enthalpy flow `enthalpy_flow` at the slots of `near`, a state over the
    same S+; None where the (h, P) system gives none at that number of slots."""
    search = _Search(amounts, enthalpy_flow, pressure, datum, evaluator, controls)
    found = search.from_slots(near, domain)
    if found is None:
        return None
    point, landing, log = found
    return result(point, amounts, landing, log)


def _mixture(above: _End, below: _End, controls: Controls, add: bool) -> _Mixture:
    """The slots of w `above` + (1 − w) `below`, w the lever rule's share. With `add` a slot of
    each that is the same phase at slightly different temperatures is added into one; close to a
    critical point two phases are as near as that."""
    w = -below.gap / (above.gap - below.gap)
    a, b = above.heat.state, below.heat.state
    ln_a, ln_b = a.ln + math.log(w), b.ln + math.log1p(-w)
    x_a, x_b = a.n / a.total[:, None], b.n / b.total[:, None]
    left, ln, high = list(range(b.slots)), [], []
    for i in range(a.slots):
        one = ln_a[i]
        for j in left:
            near = add and abs(math.log(a.volume[i] / b.volume[j])) < controls.union_volume
            if near and np.abs(x_a[i] - x_b[j]).max() < controls.union_fraction:
                left.remove(j)
                one = log_total(np.array([ln_a[i], ln_b[j]]))
                break
        ln.append(one)
        high.append(above.heat.high[i])
    ln += [ln_b[j] for j in left]
    high += [below.heat.high[j] for j in left]
    t = w * above.temperature + (1.0 - w) * below.temperature
    return _Mixture(np.array(ln), np.array(high, dtype=np.bool_), t)
