"""The phase service at a point with a conserved basis (ADR 0082 D2; X13-spec 2.2 to 2.6).

    point = reactive_point(method, inputs, spec, basis, "R1#rx")
    face = solve(point)                 # the unrestricted answer
    rows = implicit_rows_at(point, face)     # (2.4), in the layout of `multiphase.FaceRows`
    near = solve_at(moved, face)        # the same set of phases at other inputs, or None

`FlashBasis.reacting` gives the conserved rows. The inputs are then the amounts of every inlet, one
inlet after the other in the method's component order, and the two spec values: the inlets are
summed exactly (2.2). T and P, or h and P, only, on a method with one FLUID model and the ideal
gases of its components: anything else is `capability_missing(<unit>, <method>, conserved_basis)`.

**The datum.** The method's native h and s are zero for the ideal gases at (T°, P°), so its
convention constants (ADR 0063 D4) are the formation enthalpies and standard entropies the kernel
needs, whichever phase anchors them, and the enthalpy flow is the one every other row reads.

**The result** is an ordinary `FaceFlash`: slots labelled and ordered by Q4.R3, F5's stability test
at the solution (2.6: over the species μ̄ = Bᵀλ is the same plane). A phase that the kernel left
unopened because it would hold less than τ_β of all matter is no witness (2.4, rule X13-Q8).

**Typed ends.** No convergence is `reaction_equilibrium_not_converged(<instance>, <stage>)` and no
state. A temperature or an enthalpy flow outside the method's domain is a `FlashError` that names
the domain, as is a state without derivatives.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from itertools import permutations
from typing import TYPE_CHECKING, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.material.phase_id import PhaseId
from openflowsheet.material.point_eval import spec_target
from openflowsheet.methods.cubic_pr import R
from openflowsheet.methods.phase_model import PhaseModelEvaluator
from openflowsheet.phase.labels import label
from openflowsheet.phase.multiphase import FaceFlash, FaceRows, Slot, claimed_face, test_set
from openflowsheet.phase.types import (
    FlashBasis,
    FlashError,
    FlashRefusedError,
    ReactionRecord,
    Spec,
    spec_form,
)
from openflowsheet.reaction import (
    EnthalpyOutsideDomainError,
    EquilibriumDerivativeSingularError,
    EquilibriumState,
    FormationDatum,
    PhaseAmounts,
    ReactionEquilibriumNotConvergedError,
    SlotLimitError,
    at_slots,
)
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import CONTROLS
from openflowsheet.reaction.enthalpy import search_enthalpy
from openflowsheet.reaction.equilibrium import solved
from openflowsheet.reaction.response import Held, evaluated, point_at, respond
from openflowsheet.reaction.state import nearest

if TYPE_CHECKING:
    from openflowsheet.phase.flash import FaceProvider

__all__ = [
    "CONSERVED_BASIS",
    "ReactiveFace",
    "ReactivePoint",
    "conserved_basis_refusal",
    "implicit_rows_at",
    "reaction_record",
    "reactive_point",
    "solve",
    "solve_at",
]

type Array = NDArray[np.float64]

#: The capability a method, or a spec, lacks at a point with a conserved basis.
CONSERVED_BASIS: Final = "conserved_basis"
#: The reason of a stability report whose only witness holds less than τ_β of all matter.
UNOPENED: Final = "within_tau_beta"


@dataclass(frozen=True, slots=True)
class ReactiveFace(FaceFlash):
    """The answer with the kernel's state, its phases in the order of `slots`."""

    state: EquilibriumState = field(kw_only=True, repr=False)


@dataclass(frozen=True, slots=True)
class ReactivePoint:
    """One point at its inputs."""

    name: str
    provider: FaceProvider
    masses: tuple[float, ...]
    amounts: ConservedAmounts
    datum: FormationDatum
    pressure: float
    #: T at a TP point, else None; Ḣ (W, on the convention) and its partials in the summed amounts
    #: and in the spec value at a PH point.
    temperature: float | None
    enthalpy_flow: float | None
    d_enthalpy: tuple[Array, float] | None

    @property
    def domain(self) -> tuple[float, float]:
        return self.provider.describe().domain["T"]

    @property
    def evaluator(self) -> PhaseModelEvaluator:
        return self.provider.face


def _instance(name: str) -> str:
    """The instance of a compiled point `<instance>#<point>`."""
    return name.partition("#")[0]


def conserved_basis_refusal(
    provider: object, spec: Spec, method: str, name: str
) -> FlashRefusedError | None:
    """The refusal of a point with a conserved basis on this method and spec; static."""
    missing = CONSERVED_BASIS
    if spec_form(spec) in ("TP", "PH"):
        found = _missing(provider)
        if found is None:
            return None
        missing = found
    return FlashRefusedError.of(
        "capability_missing", unit=_instance(name), method=method, capability=missing
    )


def _missing(provider: object) -> str | None:
    """What `provider` lacks: the clause of its vocabulary, or the conserved basis itself."""
    face = getattr(provider, "face", None)
    if face is None or tuple(face.phase_models) != ("FLUID",) or not hasattr(face, "ideal_gas"):
        return CONSERVED_BASIS
    description = provider.describe_method()  # type: ignore[attr-defined]
    components = provider.describe().components  # type: ignore[attr-defined]
    if any(c not in description.shifts for c in components):
        return CONSERVED_BASIS
    if any(c not in description.entropy_shifts for c in components):
        return "vocab:s_ig:1"
    return None


def reactive_point(
    provider: FaceProvider,
    inputs: Sequence[float],
    spec: Spec,
    basis: FlashBasis,
    name: str = "point",
) -> ReactivePoint:
    """The point at `inputs` (module docstring). Raises `FlashRefusedError` or `FlashError`."""
    capabilities = provider.describe()
    refusal = conserved_basis_refusal(provider, spec, capabilities.provider_id, name)
    if refusal is not None:
        raise refusal
    if basis.reacting is None:
        raise ValueError(f"{name}: no conserved basis")
    values, components = tuple(float(x) for x in inputs), capabilities.components
    count = len(components)
    if len(values) < count + 2 or (len(values) - 2) % count or len(basis.molar_masses) != count:
        raise ValueError(f"{len(values)} inputs for inlets of {components} and two spec values")
    flows, by_name = values[:-2], dict(zip((q for q, _ in spec), values[-2:], strict=True))
    if not all(np.isfinite(flows)) or min(flows) < 0.0:
        raise FlashError(f"amounts {flows} are not finite and non-negative")
    if not any(flows):
        raise FlashRefusedError.of(
            "construct_unavailable", construct="flash:zero_flow", foundation="F6-WO4"
        )
    pressure, temperature = by_name["P"], by_name.get("T")
    if not (np.isfinite(pressure) and pressure > 0.0):
        raise FlashError(f"P = {pressure!r} Pa is not positive")
    (low, high) = capabilities.domain["T"]
    if temperature is not None and not low <= temperature <= high:
        raise FlashError(f"T = {temperature!r} K outside the method's domain [{low!r}, {high!r}] K")
    inlets = [flows[k : k + count] for k in range(0, len(flows), count)]
    amounts = ConservedAmounts(basis.reacting, inlets, CONTROLS)
    flow = d_flow = None
    if temperature is None:
        flow, d_flow = _enthalpy(amounts, dict(spec)["h"], by_name["h"], basis.molar_masses)
    description = provider.describe_method()
    datum = FormationDatum(
        provider.face,  # type: ignore[arg-type]  # `_missing` asked for its ideal gases
        tuple(description.shifts[c] for c in components),
        tuple(description.entropy_shifts[c] for c in components),
    )
    return ReactivePoint(
        name, provider, basis.molar_masses, amounts, datum, pressure, temperature, flow, d_flow
    )


def _enthalpy(
    amounts: ConservedAmounts, kind: str, value: float, masses: tuple[float, ...]
) -> tuple[float, tuple[Array, float]]:
    """Ḣ of the spec value and its partials in the summed amounts and in the value."""
    n = tuple(float(a) for a in amounts.feed)
    mass = sum(m * a for m, a in zip(masses, n, strict=True))
    flow, d_n = spec_target(kind, value, n, masses, mass)
    d_value = mass if kind == "specific_enthalpy" else sum(n) if kind == "molar_enthalpy" else 1.0
    return flow, (np.array(d_n, dtype=float), d_value)


# -- the two solves -------------------------------------------------------------------------------


def solve(point: ReactivePoint) -> ReactiveFace:
    """The unrestricted equilibrium, tested, with its phases labelled."""
    state, solves = _unrestricted(point, None)
    evaluator = point.evaluator
    slots = [
        Slot(phase, "FLUID", root, part.amounts) for phase, root, part in _rooted(point, state)[0]
    ]
    found = claimed_face(
        evaluator, slots, state.temperature, point.pressure, point.provider.keys, point.masses,
        point.name,
    )  # fmt: skip
    order = found.order.permutation
    report = test_set(evaluator, found.slots, state.temperature, point.pressure)
    if report.witness is not None and state.near_threshold:
        report = replace(report, witness=None, reason=UNOPENED)
    return ReactiveFace(
        found.slots, found.signature, found.temperature, found.pressure, report, found.order,
        found.characters, found.pi, found.v, found.rho, found.records, found.residual, solves,
        state=replace(state, phases=tuple(state.phases[i] for i in order)),
    )  # fmt: skip


def solve_at(point: ReactivePoint, opened: ReactiveFace) -> ReactiveFace | None:
    """The equilibrium with the phases of `opened`, from its state: untested, each slot under the
    id of the opened slot it continues. Where that solve gives no state, or a zero amount came or
    went (S+ is another one), the unrestricted solve answers if it has as many phases. None: the
    set changed. A set that is larger than the slot limit is a `FlashError`."""
    near, state, solves = opened.state, None, 0
    if point.amounts.species == near.reachable:
        try:
            state = at_slots(
                point.amounts, near, point.temperature, point.enthalpy_flow, point.pressure,
                point.datum, point.evaluator, domain=point.domain,
            )  # fmt: skip
        except SlotLimitError as error:
            raise FlashError(f"{error}: a fixed set above the rank of the basis") from None
    if state is None:
        state, solves = _unrestricted(point, near.temperature)
    if len(state.phases) != len(opened.slots):
        return None
    state = replace(state, phases=_continued(near.phases, state.phases))
    rooted, residual = _rooted(point, state)
    slots = tuple(
        replace(old, root=root, n=part.amounts)
        for old, (_, root, part) in zip(opened.slots, rooted, strict=True)
    )
    return replace(
        opened,
        slots=slots,
        temperature=state.temperature,
        pressure=point.pressure,
        residual=residual,
        iterations=state.steps + solves,
        state=state,
    )


def _unrestricted(point: ReactivePoint, start: float | None) -> tuple[EquilibriumState, int]:
    """The kernel's answer and its steps at (T, P), or its solves at (h, P)."""
    try:
        if point.temperature is not None:
            at = point_at(
                point.amounts, point.datum, point.evaluator, point.temperature, point.pressure,
                CONTROLS,
            )  # fmt: skip
            state = solved(at, point.amounts, CONTROLS, point.amounts.start())
            return state, state.steps
        assert point.enthalpy_flow is not None
        found = search_enthalpy(
            point.amounts, point.enthalpy_flow, point.pressure, point.datum, point.evaluator,
            domain=point.domain, start=start,
        )  # fmt: skip
        return found.state, found.solves
    except EnthalpyOutsideDomainError as error:
        low, high = error.domain
        raise FlashError(
            f"the enthalpy flow {point.enthalpy_flow!r} W is {error.side} that of every state in "
            f"the method's domain [{low!r}, {high!r}] K"
        ) from None
    except ReactionEquilibriumNotConvergedError as error:
        raise FlashRefusedError.of(
            "reaction_equilibrium_not_converged", instance=_instance(point.name), stage=error.stage
        ) from None


def _rooted(
    point: ReactivePoint, state: EquilibriumState
) -> tuple[list[tuple[PhaseId, int, PhaseAmounts]], float]:
    """Each phase of `state` with the root it is on, the one of its molar volume; and the largest
    difference of ln f between two phases over the components."""
    n = np.array([part.amounts for part in state.phases])
    at = np.ones(len(n))
    values = point.evaluator.evaluate("FLUID", at * state.temperature, at * state.pressure, n)
    roots = nearest(np.array([part.molar_volume for part in state.phases]))(values)
    on = (n > 0.0).all(axis=0)
    ln_x = np.log(n[:, on] / n.sum(axis=1)[:, None])
    ln_f = ln_x + values.ln_phi.value[roots, np.arange(len(n))][:, on]
    apart = float(np.ptp(ln_f, axis=0).max(initial=0.0))
    parts = [(label("FLUID"), int(r), p) for r, p in zip(roots, state.phases, strict=True)]
    return parts, apart


def _continued(
    near: tuple[PhaseAmounts, ...], phases: tuple[PhaseAmounts, ...]
) -> tuple[PhaseAmounts, ...]:
    """`phases` in the order of `near`: each beside the phase most like it in composition and
    volume (the kernel orders by volume, which two liquids can exchange)."""

    def distance(old: PhaseAmounts, new: PhaseAmounts) -> float:
        a, b = np.array(old.amounts), np.array(new.amounts)
        apart = float(np.abs(a / a.sum() - b / b.sum()).sum())
        return apart + abs(float(np.log(old.molar_volume / new.molar_volume)))

    return min(
        permutations(phases),
        key=lambda order: sum(map(distance, near, order)),
    )


# -- the derivatives and the record --------------------------------------------------------------


def implicit_rows_at(point: ReactivePoint, face: ReactiveFace) -> tuple[FaceRows, ReactionRecord]:
    """(2.4) at `face` over (the summed amounts, the spec value, P), its energy row's residual (W)
    and the record of the state. The amounts of every inlet have the same column.

    A component that no reaction can form from the inlets (outside S+) has no column of the
    equilibrium's: S+ is held. The rows name it in `no_derivative`; every other column is the
    derivative, that of a component absent from the inlets included."""
    held: Held = "temperature" if point.temperature is not None else "enthalpy"
    at = point_at(
        point.amounts, point.datum, point.evaluator, face.temperature, point.pressure, CONTROLS
    )
    heat = evaluated(at, point.datum, face.state)
    try:
        found = respond(point.amounts, at, heat, held)
    except EquilibriumDerivativeSingularError as error:
        raise FlashError(f"reaction_rows({point.name}: {error})") from None
    d_n: Array = np.zeros(len(point.masses))
    d_value, residual = 1.0, 0.0
    if point.enthalpy_flow is not None and point.d_enthalpy is not None:
        d_n, d_value = point.d_enthalpy
        residual = heat.flow * R * face.temperature - point.enthalpy_flow
    slope = found.temperature_level
    temperature = np.concatenate(
        [found.temperature_inlets + slope * d_n, [slope * d_value, found.temperature_pressure]]
    )
    level = found.level[:, :, None]
    rows = np.concatenate(
        [found.inlets + level * d_n, level * d_value, found.pressure[:, :, None]], axis=2
    )
    unformed = tuple(c for c in range(len(point.masses)) if c not in point.amounts.species)
    found_rows = FaceRows(temperature, rows, residual, no_derivative=unformed)
    return found_rows, reaction_record(point, face.state)


def reaction_record(point: ReactivePoint, state: EquilibriumState) -> ReactionRecord:
    """The evidence of `state`, by component name; the basis is that of the last linear solve."""
    names = point.provider.describe().components
    species = point.amounts.species
    return ReactionRecord(
        tuple(names[species[e]] for e in sorted(int(e) for e in point.amounts.basis.pivots)),
        state.accuracy,
        state.near_threshold,
        tuple(names[i] for i in state.underflowed),
    )
