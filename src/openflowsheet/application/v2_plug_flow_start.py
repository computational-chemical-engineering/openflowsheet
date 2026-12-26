"""The start of `std.pfr`: a march of its own collocation equations, element by element (X13-spec
3.3), so that a wrong guess of the profile never enters the flowsheet solve.

`plug_flow_start` gives each node its extents and its enthalpy flow. With T specified on the outlet
and the duty free, the duty is repeated `_SWEEPS` times from the enthalpy flow of the last march's
outlet at that T; the flowsheet solve ends the iteration. Where Newton's steps fail in an element,
as when a reaction ignites inside it, they start once more from the state far downstream (X13-spec
3.3). An element without a solution with positive amounts at each stage, from both starts, is
`discretisation_unresolved(<instance>, <N>)`.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import chain
from typing import TYPE_CHECKING, Any, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.application.v2_start_march import (
    STEADY,
    ExhaustedError,
    PointRates,
    coefficients,
    settled,
)
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import (
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.registry.tokens import Coded
from openflowsheet.std.pfr import RADAU_A, RADAU_C, STAGES
from openflowsheet.units_v2.compile import point_id, unit_methods
from openflowsheet.units_v2.nodes import point_node

if TYPE_CHECKING:
    from openflowsheet.units_v2.compile import UnitToCompile
    from openflowsheet.units_v2.types import UnitDeclaration

__all__ = ["plug_flow_start"]

type Array = npt.NDArray[Any]

_A: Final = np.array(RADAU_A)
_ITERATIONS: Final = 60
_HALVINGS: Final = 30
#: Convergence of an element: its last step below this part of the total feed.
_STEP: Final = 1e-13
_SWEEPS: Final = 4
_PH: Final = (("h", "enthalpy_flow"), ("P", "pressure"))
_TP: Final = (("T", "temperature"), ("P", "pressure"))


@dataclass(frozen=True)
class _Feed:
    """The inlets of the unit: every connection's amounts in turn, their sum by component in the
    outlet's order, the enthalpy flow and the outlet's pressure."""

    amounts: tuple[float, ...]
    total: tuple[float, ...]
    enthalpy: float
    pressure: float


class _March:
    """The rates of the unit at its nodes and the march over its elements."""

    def __init__(self, problem: Any, unit: UnitToCompile, feed: _Feed, volume: float) -> None:
        self.model, self.feed = problem.model, feed
        self.unit: Any = unit.model
        self.instance = unit.binding.instance
        reactions, names = unit.binding.reactions, unit.binding.ports["outlet"][0].carried
        self.point = point_id(self.instance, point_node(self.unit.point, 1))
        first = problem.compiled.points[self.point]
        self.read = PointRates(
            reactions,
            names,
            coefficients(reactions, names),
            tuple(first.symbols),
            first.slots,
            feed.pressure,
        )
        self.step = volume / self.unit.elements
        self.opened = False

    def evaluation(self, extents: Array, heat: float) -> Any:
        """The state at these extents and H or T. Every node is evaluated through the first node's
        point at one phase set, which is discovered anew only where that set has no answer."""
        inputs = (*self.feed.amounts, *map(float, extents), heat, self.feed.pressure)
        if self.opened:
            try:
                return self.model.evaluate(self.point, inputs)
            except DomainError:
                pass
        self.model.open(self.point, inputs)
        self.opened = True
        return self.model.evaluate(self.point, inputs)

    def rates(self, extents: Array, heat: float) -> tuple[Array, Array]:
        """The rates and their derivatives to the extents, by the point's own Jacobian."""
        found = self.evaluation(extents, heat)
        fed = len(self.feed.amounts)
        along = np.array(found.jacobian)[:, fed : fed + len(self.read.reactions)]
        return self.read.with_slope(np.array(found.values), along, self._amounts(extents))

    def _amounts(self, extents: Array) -> Array:
        amounts: Array = np.array(self.feed.total) + self.read.nu @ extents
        return amounts

    def _spent(self, before: Array, heat: float) -> Array | None:
        """The state far downstream of `before`: the end of dξ/ds = V r(ξ), the equilibrium or the
        spent feed (`v2_start_march.settled`)."""

        def rates(extents: Array) -> tuple[Array, Array]:
            if np.any(self._amounts(extents) < 0.0):
                raise ExhaustedError("the extents use more of a component than there is")
            r, slope = self.rates(extents, heat)
            volume = self.step * self.unit.elements
            return volume * r, volume * slope

        end = settled(rates, list(before), sum(self.feed.total))
        return end.extents if end.reason == STEADY else None

    def _residual(
        self, element: int, before: Array, x: Array, heats: Sequence[float]
    ) -> tuple[Array, Array]:
        """F = X - X_0 - (V/N) A r(X) of one element, stage by stage, and dF/dX."""
        first, count = STAGES * element, len(self.read.reactions)
        read = [self.rates(x[i], heats[first + i]) for i in range(STAGES)]
        rates = np.array([r for r, _ in read])
        value = x - before - self.step * _A @ rates
        slope = np.eye(STAGES * count)
        for i in range(STAGES):
            for j in range(STAGES):
                block = slice(i * count, (i + 1) * count), slice(j * count, (j + 1) * count)
                slope[block] -= self.step * _A[i, j] * read[j][1]
        return value.ravel(), slope

    def _stepped(
        self, element: int, before: Array, x: Array, heats: Sequence[float], move: Array, off: float
    ) -> tuple[Array, tuple[Array, Array]] | None:
        """The first of x + move/2^k that can be evaluated and does not raise |F|."""
        scale = 1.0
        for _ in range(_HALVINGS):
            trial = x + scale * move
            try:
                found = self._residual(element, before, trial, heats)
            except DomainError:
                pass
            else:
                if np.abs(found[0]).max() <= max(off, _STEP * sum(self.feed.total)):
                    return trial, found
            scale *= 0.5
        return None

    def element(self, element: int, before: Array, heats: Sequence[float]) -> Array:
        """The extents at the stages of `element`, from `before` at its start, by Newton steps: from
        the state there and, where they fail, from the state far downstream."""
        found = self._newton(element, before, before, heats)
        if found is None:
            spent = self._spent(before, heats[STAGES * element + STAGES - 1])
            if spent is not None:
                found = self._newton(element, before, spent, heats)
        if found is None:
            params = {"instance": self.instance, "elements": self.unit.elements}
            raise StatePointRefusedError(Coded("discretisation_unresolved", params))
        return found

    def _newton(
        self, element: int, before: Array, guess: Array, heats: Sequence[float]
    ) -> Array | None:
        """The solution from `guess` at every stage, or `None` where the steps do not reach one."""
        x = np.tile(guess, (STAGES, 1))
        found = self._residual(element, before, x, heats)
        for _ in range(_ITERATIONS):
            try:
                move = -np.linalg.solve(found[1], found[0]).reshape(x.shape)
            except np.linalg.LinAlgError:
                break
            off = float(np.abs(found[0]).max())
            stepped = self._stepped(element, before, x, heats, move, off)
            if stepped is None:
                break
            x, found = stepped
            if np.abs(move).max() <= _STEP * sum(self.feed.total):
                return x
        return None

    def profile(self, heats: Sequence[float]) -> Array:
        """The extents by node and reaction."""
        before, found = np.zeros(len(self.read.reactions)), []
        for element in range(self.unit.elements):
            found.append(self.element(element, before, heats))
            before = found[-1][-1]
        return np.concatenate(found)

    def leaving(self, extents: Array) -> tuple[float, ...]:
        return tuple(map(float, self._amounts(extents)))


def plug_flow_start(
    problem: Any,
    unit: UnitToCompile,
    terms: Any,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """The outlet's state (module docstring); the nodes' variables and Q into `values`."""
    model: Any = unit.model
    extents, heat, duty = model.unpacked(decl.owned_variables)
    (outlet,) = unit.wiring.material["outlet"]
    feed, first_h = _fed(unit, states, terms.parameters["p_spec"])
    q = fixed.get(duty, values.get(duty, 0.0))
    if not any(n > 0.0 for n in feed.total):
        values.update(dict.fromkeys((*chain.from_iterable(extents), *heat), 0.0))
        values.update({v: fixed[v] for v in heat if v in fixed})
        values[duty] = q
        return {outlet.connection: (*feed.total, first_h, feed.pressure)}
    march = _March(problem, unit, feed, terms.parameters["volume"])
    aim = _specified(problem, outlet.connection)
    if model.isothermal:
        t = fixed.get(heat[0], aim)
        if t is None:
            t = _detached(problem, unit, _PH, feed.total, feed.enthalpy, feed.pressure)[0]
        found = march.profile([t] * model.nodes)
        flow = float(march.evaluation(found[-1], t).values[-1])
        values[heat[0]] = t
        q = q if duty in fixed else flow - feed.enthalpy
    else:
        found, heats, q = _heated(problem, unit, march, q, None if duty in fixed else aim)
        flow = feed.enthalpy + q
        values.update(zip(heat, heats, strict=True))
    for r, ids in enumerate(extents):
        values.update(zip(ids, map(float, found[:, r]), strict=True))
    values[duty] = q
    amounts = march.leaving(found[-1])
    return {outlet.connection: (*amounts, flow / _mass(outlet, amounts), feed.pressure)}


def _heated(
    problem: Any, unit: UnitToCompile, march: _March, q: float, aim: float | None
) -> tuple[Array, list[float], float]:
    """The extents and enthalpy flows along the reactor at the duty `q`, or at the duty that gives
    the outlet the temperature `aim`; and that duty."""
    feed, model = march.feed, march.unit
    for left in reversed(range(1 if aim is None else _SWEEPS)):
        heats = [feed.enthalpy + z * q for z in _positions(model.elements)]
        found = march.profile(heats)
        if left:
            out = march.leaving(found[-1])
            q = _detached(problem, unit, _TP, out, aim, feed.pressure)[1] - feed.enthalpy
    return found, heats, q


def _positions(elements: int) -> list[float]:
    return [(e + c) / elements for e in range(elements) for c in RADAU_C]


def _mass(layout: Any, amounts: Sequence[float]) -> float:
    masses = [m for sub in layout.substreams for m in sub.molar_masses]
    return math.fsum(m * n for m, n in zip(masses, amounts, strict=True))


def _fed(
    unit: UnitToCompile, states: Mapping[str, tuple[float, ...]], pressure: float
) -> tuple[_Feed, float]:
    """The inlets as `_Feed`, and ĥ of the first."""
    inlets = unit.wiring.material["inlet"]
    fed = [states[c.connection] for c in inlets]
    total = tuple(math.fsum(column) for column in zip(*(s[:-2] for s in fed), strict=True))
    enthalpy = math.fsum(_mass(c, s[:-2]) * s[-2] for c, s in zip(inlets, fed, strict=True))
    return _Feed(tuple(n for s in fed for n in s[:-2]), total, enthalpy, pressure), fed[0][-2]


def _specified(problem: Any, outlet: str) -> float | None:
    """The T that a derived specification sets on `outlet`, if one does."""
    found = [s.value for s in problem.topology.specifications if s.derived == ("T", outlet)]
    return found[0] if found else None


def _detached(
    problem: Any,
    unit: UnitToCompile,
    spec: Any,
    amounts: Sequence[float],
    value: float | None,
    pressure: float,
) -> tuple[float, ...]:
    """T and Ḣ of `amounts` at the point `spec` on a detached model (never compiled)."""
    model, name = problem.model.detached(), f"{unit.binding.instance}#start"
    methods = unit_methods(unit, unit.wiring.material["inlet"][0].substreams[0].substream)
    ids = tuple(f"{name}:{k}" for k in range(len(amounts)))
    model.state_point(
        name,
        StateInputs((ids,), (f"{name}:first", f"{name}:P")),
        spec,
        methods,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(mixture=("T", "enthalpy_flow")),
    )
    model.open(name, (*amounts, value, pressure))
    return tuple(model.evaluate(name, (*amounts, value, pressure)).values)
