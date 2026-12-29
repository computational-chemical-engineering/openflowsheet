"""V7 (X13-spec 3.3 and section 4): the outlet of a plug-flow reactor against the verifier's own
marches of the same reactor with 2N and 4N elements.

The march has its own collocation coefficients, computed from the stage positions, its own rate law
(`verify/rate_check.py`) and the fresh method; it reads the inlets, the duty (or T_R) and the volume
from the state and imports no solver code. With ξ_N the claimed outlet extents, the check
`discretisation.<unit>` has the value ε = (4/3) max_r |ξ_N - ξ_4N| and the limit 1e-6 max_r |ξ_4N|,
and fails too where the order log2(max|ξ_N - ξ_2N| / max|ξ_2N - ξ_4N|) is below 1. Its reason names
ε, the order and the number of elements to try.

Grids can agree on an ignition that the reactor does not have, or has elsewhere. So where both pass
and an element of the 4N march jumps (`_misfit`), the check marches on from that element in steps
that do not jump, to an outlet ξ*, and also needs (4/3) max_r |ξ_N - ξ*| <= 1e-6 max_r |ξ*|
(X13-rulings 16). It does not see a cooled reactor that stands on the unstable balance of its heat
on every grid (FINDING X13-V7-BALANCE).

The marches take T_R from the state, so they do not tie it to the outlet. For an isothermal reactor
`isothermal.<unit>` does: |H(ξ_N, T_R) - (H_I + Q)| in W, H from the march's own stage, within the
unit's energy tolerance.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.point_eval import evaluate_state, extensive
from openflowsheet.verify import CheckResult, evaluated, unsupported
from openflowsheet.verify.claimed_phase import served
from openflowsheet.verify.rate_check import RateTerms, activities_of, rate_at, wanted
from openflowsheet.verify.reaction_check import Mixture, standard_gibbs

__all__ = [
    "MarchError",
    "PlugPath",
    "PlugUnit",
    "discretisation_check",
    "estimated",
    "isothermal_check",
    "node_inputs",
    "outlet_extents",
    "outlets",
]

type Array = npt.NDArray[Any]

_LIMIT: Final = 1e-6
_AGREE: Final = 1e-11
_ITERATIONS: Final = 50
#: An element is solved when its last step is below this part of the feed, or at rounding.
_STEP: Final = 1e-13
_ROUNDING: Final = 1e-11
#: An amount from minus this part of the largest feed up to 0 is a 0 with rounding: a component that
#: is not fed has it where Newton's first move of its extent is 0.
_TRACE: Final = 1e-15
#: Stage 3 of an element is hot, at the state where the reactions end, where the extents of stages 2
#: and 3 differ by less than this part of their change over the element. Measured on one reaction
#: (X13-WO13, 120 to 350 kJ/mol): at most 2e-6 where it is hot, and at least 2e-3 elsewhere (0.3
#: from 260 kJ/mol). False outlets in between have an ε of 1e4 times its limit or more.
_HOT: Final = 1e-3
#: An element jumps where its misfit is above this; an ignition within one step has 1/3 or more.
_SMOOTH: Final = 0.01
#: A smaller change of an extent, in parts of the largest feed, does not show its shape.
_FLOOR: Final = _STEP / _SMOOTH
#: The shortest element of the finest grid of any revision (N <= 256): the last step of the added
#: march. A jump there is one that no number of elements resolves.
_SHORTEST: Final = 1.0 / 1024.0


def _collocation() -> tuple[Array, Array]:
    """The stage positions c, zeros of the Radau polynomial (z - 1)(z² - 4z/5 + 1/10), and the
    matrix a, a_ij the integral to c_i of the Lagrange polynomial of stage j."""
    c = np.array([0.4 - math.sqrt(0.06), 0.4 + math.sqrt(0.06), 1.0])
    powers = np.vander(c, increasing=True)
    integrals = np.array([[z ** (m + 1) / (m + 1) for m in range(3)] for z in c])
    return c, integrals @ np.linalg.inv(powers)


#: The weights of the three stages in their parabola's value at the element's beginning.
_AT_BEGINNING: Final = np.linalg.inv(np.vander(_collocation()[0], increasing=True))[0]


def _misfit(y: Array, before: Array, floor: float) -> float:
    """How far the parabola through an element's stages misses the extents at its beginning, over
    their change in the element: the largest of the reactions that change by more than `floor`."""
    x = y[:, :-1]
    change = np.abs(x - before).max(axis=0)
    seen = change > floor
    return float((np.abs(_AT_BEGINNING @ x - before)[seen] / change[seen]).max(initial=0.0))


@dataclass(frozen=True)
class PlugPath:
    """What the revision says of a plug-flow reactor's discretisation: N, each reaction's extent
    variables by node, and the variable T_R of an isothermal one."""

    elements: int
    extents: tuple[tuple[str, ...], ...]
    temperature: str | None = None


@dataclass(frozen=True)
class PlugUnit:
    """The reactor as the state gives it: the feed's amounts and enthalpy flow, the duty, P, and
    T_R where it is isothermal; `outlet` holds ξ_N by reaction."""

    unit: str
    elements: int
    volume: float
    rates: tuple[RateTerms, ...]
    feed: tuple[float, ...]
    enthalpy: float
    duty: float
    pressure: float
    temperature: float | None
    guess: float
    outlet: tuple[float, ...]


@dataclass(frozen=True)
class _Fluid:
    """What a stage reads of the method: Ḣ with the formation data, ln φ_c and v."""

    enthalpy_flow: float
    ln_phi: Mapping[str, float]
    volume: float | None


class MarchError(Exception):
    """The verifier's march has no solution in an element, or a state of it is refused."""


def node_inputs(
    rates: Sequence[RateTerms], components: Sequence[str], values: Sequence[float]
) -> tuple[float, ...]:
    """The amounts at a node and its two spec values, from its variables' `values`: the inlets'
    amounts one inlet after the other, the reactions' extents and the spec values."""
    fed, spec = values[: -2 - len(rates)], values[-2:]
    amounts = [sum(fed[k :: len(components)]) for k in range(len(components))]
    for rate, extent in zip(rates, values[len(fed) : -2], strict=True):
        for c, nu in rate.nu.items():
            amounts[components.index(c)] += nu * extent
    return (*amounts, *spec)


class _March:
    """The reactor's equations: at each stage the unknowns are the extents and T."""

    def __init__(self, one: PlugUnit, provider: Any, records: Any, phase: str, label: str) -> None:
        self.one, self.provider, self.records, self.phase = one, provider, records, phase
        self.context = EvaluationContext(label, provider.describe().data_sha256)
        self.names = [c for c, _ in records]
        self.nu = np.array([[r.nu.get(c, 0.0) for r in one.rates] for c in self.names])
        self.scale = max(one.feed)
        #: The first element of the last march of `outlet` that jumps, and the state before it.
        self.jump: tuple[int, Array] | None = None

    def _fluid(self, temperature: float, amounts: Array) -> _Fluid:
        """The state of `amounts` at T: on the method's face at the root of least Σ n ln φ, else at
        the claimed phase of a method without one."""
        face = getattr(self.provider, "face", None)
        if face is None:
            return self._served(temperature, tuple(map(float, amounts)))
        at = np.array([temperature]), np.array([self.one.pressure])
        values = face.evaluate("FLUID", *at, amounts[None, :])
        ln_phi = np.asarray(values.ln_phi.value)[:, 0]
        energy = np.where(np.asarray(values.present)[:, 0], ln_phi @ amounts, math.inf)
        root = int(np.argmin(energy))
        shifts = self.provider.describe_method().shifts
        formed = math.fsum(shifts[c] * n for c, n in zip(self.names, amounts, strict=True))
        return _Fluid(
            float(amounts.sum()) * float(np.asarray(values.h.value)[root, 0]) + formed,
            dict(zip(self.names, map(float, ln_phi[root]), strict=True)),
            float(np.asarray(values.v.value)[root, 0]),
        )

    def _served(self, temperature: float, amounts: tuple[float, ...]) -> _Fluid:
        at = (amounts, temperature, self.one.pressure)
        found = evaluate_state(self.provider, self.phase, *at, ("h",), self.context)
        if isinstance(found, str):
            raise MarchError(found)
        read = served(self.provider, self.context, self.phase, at, wanted(self.one.rates))
        if read.refused:
            raise MarchError(read.refused)
        ln_phi = dict(zip(self.names, read.ln_phi or (), strict=read.ln_phi is not None))
        flow = extensive(self.provider, "h", found, amounts)[0]
        return _Fluid(flow, ln_phi, read.volume)

    def stage(self, y: Array, raised: float = 0.0) -> tuple[Array, float]:
        """The rates and the enthalpy flow at y = (ξ, T), with every amount `raised`.
        An amount that rounding alone puts below 0 is read as 0."""
        one, temperature = self.one, float(y[-1])
        amounts = np.array(one.feed) + self.nu @ y[:-1] + raised
        low, high = self.provider.describe().domain["T"]
        least = float(amounts.min())
        if least < -_TRACE * self.scale or not low <= temperature <= high:
            raise MarchError("a stage has a negative amount or leaves the method's domain")
        if least < 0.0:
            amounts = np.maximum(amounts, 0.0)
        fluid = self._fluid(temperature, amounts)
        total = math.fsum(amounts)
        fractions = {c: float(n) / total for c, n in zip(self.names, amounts, strict=True)}
        g: dict[str, float | None] = {}
        if any(rate.reversible for rate in one.rates):
            mixture = Mixture(self.provider.face, self.records, temperature, one.pressure, ())
            g = dict(zip(self.names, standard_gibbs(mixture), strict=True))
        rates = []
        for rate in one.rates:
            activity = activities_of(
                rate.driving, fractions, one.pressure, fluid.ln_phi, fluid.volume
            )
            rates.append(rate_at(rate, temperature, activity, g))
        return np.array(rates), fluid.enthalpy_flow

    def _off(self, y: Array, before: Array, z: Array, step: float) -> Array:
        """The residuals of one element's stages: the collocation, and T_R or the enthalpy."""
        a = _collocation()[1] if len(y) == 3 else np.ones((1, 1))
        read = [self.stage(row) for row in y]
        rates = np.array([r for r, _ in read])
        one, found = self.one, np.empty_like(y)
        found[:, :-1] = y[:, :-1] - before - step * a @ rates
        if one.temperature is not None:
            found[:, -1] = y[:, -1] - one.temperature
        else:
            aims = one.enthalpy + z * one.duty
            found[:, -1] = (np.array([h for _, h in read]) - aims) / (100.0 * sum(one.feed))
        return found

    def _shifted(self, row: Array, m: int, rates: Array, h: float) -> tuple[float, Array, float]:
        """By how much the entry `m` of the state `row` is moved, and what that changes of its
        `rates` and its enthalpy flow `h`: upwards, or downwards where that leaves a negative
        amount. Where both do (a reactant and a product of a reaction are absent), upwards with
        every amount raised, in both states; only the slope of Newton's method has that."""
        size = 1e-7 * (self.scale if m < len(row) - 1 else row[-1])
        moved = row.copy()
        for move in (size, -size):
            moved[m] = row[m] + move
            try:
                up, h_up = self.stage(moved)
            except MarchError:
                continue
            return move, up - rates, h_up - h
        raised = 2.0 * size * float(np.abs(self.nu).max())
        moved[m] = row[m] + size
        rates, h = self.stage(row, raised)
        up, h_up = self.stage(moved, raised)
        return size, up - rates, h_up - h

    def _slope(self, y: Array, step: float) -> Array:
        """d(residuals)/dy by differences at each stage, on the side with positive amounts."""
        a = _collocation()[1] if len(y) == 3 else np.ones((1, 1))
        stages, width = y.shape
        found = np.zeros((stages * width, stages * width))
        for j, row in enumerate(y):
            rates, h = self.stage(row)
            for m in range(width):
                size, change, h_change = self._shifted(row, m, rates, h)
                at = j * width + m
                for i in range(stages):
                    found[i * width : (i + 1) * width - 1, at] -= step * a[i, j] * change / size
                if self.one.temperature is None:
                    slope = h_change / size / (100.0 * sum(self.one.feed))
                    found[j * width + width - 1, at] += slope
                elif m == width - 1:
                    found[at, at] += 1.0
                if m < width - 1:
                    found[at, at] += 1.0
        return found

    def element(self, start: Array, z: Array, step: float) -> Array:
        """The stages of one element from the state `start` at its beginning; where Newton steps
        do not converge (an ignition), they start again from the state far downstream."""
        y = np.tile(start, (3, 1))
        try:
            found = self._newton(y, start[:-1], z, step)
        except MarchError:
            found = self._newton(self._spent(start, z, step), start[:-1], z, step)
        return self._all_hot(found, start[:-1], z, step)

    def _all_hot(self, y: Array, before: Array, z: Array, step: float) -> Array:
        """The solution of an element with all its stages hot, where `y` has stage 3 hot and stage 1
        cold. An element that ignites has both, and rounding decides which one Newton's steps reach
        (X13-rulings 13); any other `y` is returned as it is."""
        first, second, third = y[:, :-1]
        moved = float(np.abs(third - before).max())
        near = _HOT * moved
        if moved <= _LIMIT * float(np.abs(third).max()) or np.abs(third - second).max() >= near:
            return y
        if np.abs(third - first).max() < near:
            return y
        found = self._newton(np.tile(y[-1], (3, 1)), before, z, step)
        return found if np.abs(found[0] - y[0])[:-1].max() >= near else y

    def _spent(self, start: Array, z: Array, step: float) -> Array:
        """The state far downstream of `start`, by implicit Euler steps that grow threefold."""
        y, size = start[None, :], 0.01 * step
        for _ in range(400):
            try:
                y = self._newton(y, y[0, :-1], z[-1:], size)
                size *= 3.0
            except MarchError:
                size *= 0.25
            if size > 1e6 * step:
                break
        return np.tile(y, (3, 1))

    def _newton(self, y: Array, before: Array, z: Array, step: float) -> Array:
        """Newton steps; the slope is kept while a step is below a fifth of the last one."""
        weight = np.array([self.scale] * len(before) + [1000.0])
        last, slope = math.inf, self._slope(y, step)
        off = self._off(y, before, z, step)
        for _ in range(_ITERATIONS):
            try:
                move = -np.linalg.solve(slope, off.ravel()).reshape(y.shape)
            except np.linalg.LinAlgError as error:
                raise MarchError("an element's equations are singular") from error
            y, off = self._moved(y, move, before, z, step)
            size = float(np.abs(move / weight).max())
            if size <= _STEP or (size <= _ROUNDING and size >= 0.5 * last):
                return y
            if size > 0.2 * last or size > 1e-2:
                slope = self._slope(y, step)
            last = size
        raise MarchError("an element did not converge")

    def _moved(
        self, y: Array, move: Array, before: Array, z: Array, step: float
    ) -> tuple[Array, Array]:
        for k in range(30):
            trial = y + move / 2.0**k
            try:
                return trial, self._off(trial, before, z, step)
            except MarchError:
                continue
        raise MarchError("an element has no solution with positive amounts")

    def inlet(self) -> float:
        """T of the feed at its enthalpy flow, by Newton steps from the guess."""
        one, t = self.one, self.one.guess
        for _ in range(_ITERATIONS):
            y = np.array([0.0] * len(one.rates) + [t])
            size = 1e-6 * t
            _, h = self.stage(y)
            y[-1] += size
            _, up = self.stage(y)
            move = (one.enthalpy - h) * size / (up - h)
            t += max(-0.2 * t, min(0.2 * t, move))
            if abs(move) <= 1e-9 * t:
                return t
        raise MarchError("the inlet's temperature did not converge")

    def beginning(self) -> Array:
        """The state at the inlet: no extent, and T of the feed or T_R."""
        one = self.one
        first = self.inlet() if one.temperature is None else one.temperature
        return np.array([0.0] * len(one.rates) + [first])

    def outlet(self, elements: int) -> Array:
        """The outlet extents of the march with `elements` elements; it notes the first `jump`."""
        c, _ = _collocation()
        state, self.jump = self.beginning(), None
        for e in range(elements):
            y = self.element(state, (e + c) / elements, self.one.volume / elements)
            if self.jump is None and self._jumps(y, state) > _SMOOTH:
                self.jump = e, state
            state = y[-1]
        return state[:-1]

    def _jumps(self, y: Array, state: Array) -> float:
        return _misfit(y, state[:-1], _FLOOR * self.scale)

    def divided(self, state: Array, first: int, grid: int) -> Array | None:
        """The outlet extents of the march on from `state`, the beginning of the element `first` of
        `grid`, in steps of at most 1/grid of the reactor. A step that jumps is made again, shorter;
        but the last one, of length `_SHORTEST`, is made once: None if it jumps."""
        z, longest, end = first / grid, 1.0 / grid, 1.0 - _SHORTEST
        h = before = longest
        while z < end:
            reaches = z + h >= end - 1e-12
            h = end - z if reaches else h
            y, fit = self._step(state, z, h)
            change = max(0.1, 0.8 * math.sqrt(_SMOOTH / max(fit, 1e-12)))
            if fit > _SMOOTH:
                h *= min(change, 0.5)
            else:
                z, state = end if reaches else z + h, y[-1]
                # Towards an ignition the steps shrink, each as the one before.
                shrinks, before = max(0.1, min(1.0, h / before)), h
                h = min(longest, h * min(change, 4.0) * shrinks)
            if h < 2.0**-100:
                raise MarchError(
                    "a march in shorter steps found no solution from element "
                    f"{int(z * grid + 1e-9) + 1} of the {grid} of the finest grid on"
                )
        y, fit = self._step(state, z, 1.0 - z)
        return None if fit > _SMOOTH else y[-1, :-1]

    def _step(self, state: Array, z: float, h: float) -> tuple[Array, float]:
        """The stages of a step from `state`, by Newton steps from there alone, and its misfit; an
        infinite one where they do not converge."""
        y = np.tile(state, (3, 1))
        try:
            y = self._newton(y, state[:-1], z + _collocation()[0] * h, self.one.volume * h)
        except MarchError:
            return y, math.inf
        return y, self._jumps(y, state)


def outlets(
    one: PlugUnit, provider: Any, records: Any, phase: str, label: str, grids: Sequence[int]
) -> list[Array]:
    """The outlet extents of the marches with `grids` elements."""
    march = _March(one, provider, records, phase, label)
    return [march.outlet(elements) for elements in grids]


def discretisation_check(
    one: PlugUnit, provider: Any, records: Any, phase: str, label: str
) -> CheckResult:
    """`discretisation.<unit>` (module docstring)."""
    march = _March(one, provider, records, phase, label)
    try:
        twice, fourth = (march.outlet(m * one.elements) for m in (2, 4))
        found = estimated(one, twice, fourth)
        if found.result == "pass" and march.jump is not None:
            return _followed(march, *march.jump, found)
    except MarchError as error:
        reason = f"the check's own march failed: {error}"
        name = f"discretisation.{one.unit}"
        return unsupported(id=name, category="residual", subject=one.unit, reason=reason)
    return found


def _followed(march: _March, first: int, state: Array, found: CheckResult) -> CheckResult:
    """`found`, a pass, or its failure where the march on from the jump of the element `first` of
    the finest grid, with `state` before it, ends elsewhere or jumps at the outlet."""
    one, grid = march.one, 4 * march.one.elements
    code = f"discretisation_unresolved({one.unit}, {one.elements})"
    end = march.divided(state, first, grid)
    if end is None:
        reason = (
            f"{code}: the reactor ignites, or nearly does, in the last 1/1024 of its volume: "
            "no number of elements resolves its outlet"
        )
        return replace(found, result="fail", reason=reason)
    distance = float(np.abs(np.array(one.outlet) - end).max())
    limit = _LIMIT * float(np.abs(end).max())
    if 4.0 / 3.0 * distance <= limit:
        return found
    reason = (
        f"{code}: the profile jumps in element {first + 1} of the {grid} of the finest grid, and a "
        f"march in shorter steps gives an extent that differs by {distance:.2g} mol/s (limit "
        f"{0.75 * limit:.2g}): the elements do not resolve this jump, or make one that the reactor "
        "does not have"
    )
    return replace(found, result="fail", reason=reason)


def estimated(one: PlugUnit, twice: Array, fourth: Array) -> CheckResult:
    """The row by ε and the order alone, from the outlets of the marches with 2N and 4N elements."""
    name = f"discretisation.{one.unit}"
    n = one.elements
    size = float(np.abs(fourth).max())
    epsilon = 4.0 / 3.0 * float(np.abs(np.array(one.outlet) - fourth).max())
    found = evaluated(
        id=name, category="residual", subject=one.unit, value=epsilon, tolerance=_LIMIT * size
    )
    order = _order(np.array(one.outlet), twice, fourth, size)
    if found.result == "pass" and (order is None or order >= 1.0):
        return found
    ratio = epsilon / (_LIMIT * size) if size > 0.0 else math.inf
    again = 4 * n
    if order is not None and order >= 1.0 and math.isfinite(ratio):
        again = math.ceil(n * ratio ** (1.0 / min(order, 5.0)))
    told = "none" if order is None else f"{order:.3f}"
    reason = (
        f"discretisation_unresolved({one.unit}, {n}): "
        f"estimate {epsilon:.3g} mol/s, observed order {told}, try {again} elements"
    )
    return replace(found, result="fail", reason=reason)


def isothermal_check(
    one: PlugUnit, provider: Any, records: Any, phase: str, label: str, tolerance: float | None
) -> CheckResult:
    """`isothermal.<unit>` (module docstring) of a reactor with T_R, `tolerance` its τ_E in W."""
    given: dict[str, Any] = {
        "id": f"isothermal.{one.unit}",
        "category": "residual",
        "subject": one.unit,
    }
    if tolerance is None:
        return unsupported(**given, reason="the unit has no energy tolerance")
    march = _March(one, provider, records, phase, label)
    try:
        _, flow = march.stage(np.array([*one.outlet, one.temperature]))
    except MarchError as error:
        return unsupported(**given, reason=f"no enthalpy at the outlet and T_R: {error}")
    return evaluated(**given, value=abs(flow - one.enthalpy - one.duty), tolerance=tolerance)


def _order(own: Array, twice: Array, fourth: Array, size: float) -> float | None:
    """The observed order, unclipped; None where the two marches agree to rounding."""
    first = float(np.abs(own - twice).max())
    second = float(np.abs(twice - fourth).max())
    if second <= _AGREE * size:
        return None
    return math.log2(first / second) if first > 0.0 else -math.inf


def outlet_extents(path: PlugPath, x: Mapping[str, float]) -> tuple[float, ...]:
    """ξ_N of each reaction at the outlet, from the state."""
    return tuple(x[nodes[-1]] for nodes in path.extents)
