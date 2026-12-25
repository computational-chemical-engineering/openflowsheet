"""One-phase evaluation on the convention, shared by `material.model` and `phase/` (D-S3).

These are the functions `MaterialModel` evaluates a state point with, moved here unchanged so the
phase service (`phase/fixed_set.py`) evaluates a phase and solves π = 1 by the same float path:
`evaluate_state` (the provider's result at one phase with T, P and n derivatives), `extensive`
(Ḣ or Ṡ of the amounts on the convention, ADR 0063 D4), `output_partials` (one output and its
partials), `spec_target` (the spec row's target) and `one_phase_temperature`, the π = 1 solve:
`material.point_solve` seeded and bracketed by the phase and the method's declared box only
(the seed is the box's upper end for VAPOR, its lower end for LIQUID, else its midpoint).
`entering_partials`, `chained` and `input_row` take an opened point's slot output to its row over
the inputs, `pooled` a family's members to their mean.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final, Protocol

import numpy as np

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.point_solve import PointSolution, Sample, solve_temperature
from openflowsheet.material.state import EvaluationState
from openflowsheet.methods.convention import shift_derivatives, shift_flow
from openflowsheet.thermo import PropertyRequest

if TYPE_CHECKING:
    from numpy.typing import NDArray

    from openflowsheet.methods.description import MethodDescription
    from openflowsheet.thermo import PropertyCapabilities, PropertyResult

__all__ = [
    "DescribedMethod",
    "EvaluatingMethod",
    "Partials",
    "chained",
    "entering_partials",
    "evaluate_state",
    "extensive",
    "one_phase_sensitivities",
    "one_phase_temperature",
    "component_output",
    "input_row",
    "items_read",
    "output_partials",
    "pooled",
    "spec_target",
]

#: (value, ∂T, ∂P, ∂n_c...) of one function of (T, P, n) at the evaluated state.
type Partials = tuple[float, float, float, tuple[float, ...]]


class DescribedMethod(Protocol):
    """What `extensive`, `output_partials`, `one_phase_sensitivities` and `phase.labels`'s
    `candidates_of` read of a composed method: its two descriptions. `ComposedProvider`,
    `NativeProvider`, `DelegatedProvider` and `phase.flash.FaceProvider` satisfy it (X08-CI2)."""

    def describe(self) -> PropertyCapabilities: ...

    def describe_method(self) -> MethodDescription: ...


class EvaluatingMethod(DescribedMethod, Protocol):
    """A `DescribedMethod` with the frozen protocol's `evaluate_phase`: what `evaluate_state` and
    its callers (`one_phase_temperature`, `phase.fixed_set`, `phase.indicators`,
    `phase.stability`) read. `ComposedProvider` and `NativeProvider` satisfy it (X08-CI2)."""

    def evaluate_phase(
        self, request: PropertyRequest, context: EvaluationContext
    ) -> PropertyResult: ...


def evaluate_state(
    provider: EvaluatingMethod,
    phase: str,
    n: tuple[float, ...],
    temperature: float,
    pressure: float,
    items: tuple[str, ...],
    context: EvaluationContext,
) -> Any:
    """The provider's result with T, P and n derivatives, or its refusal message."""
    components = provider.describe().components
    derivatives = ("T", "P", *(f"n_{c}" for c in components))
    result = provider.evaluate_phase(
        PropertyRequest(EvaluationState(n, temperature, pressure), phase, items, derivatives),  # type: ignore[arg-type]
        context,
    )
    if result.status != "ok":
        return result.message or str(result.status)
    return result


#: J/(mol K).
GAS_CONSTANT: Final = 8.31446261815324
#: The per-phase outputs of one component a rate law reads (ADR 0082 D6): ln φ_c of the phase, and
#: g°_c/(RT) of its ideal gas at T and 1 bar with its formation data, the same in every phase.
LN_PHI: Final = "lnphi_"
G_IDEAL: Final = "g_ig_"


def component_output(output: str) -> bool:
    return output.startswith((LN_PHI, G_IDEAL))


def items_read(outputs: tuple[str, ...], phase: str) -> set[str]:
    """The provider items `outputs` read at `phase` (a phase's amount `n` and the ideal gas's g°
    read none)."""
    items: set[str] = set()
    for output in outputs:
        item = output.removeprefix(f"{phase}.")
        if output == "enthalpy_flow":
            items.add("h")
        elif output == "entropy_flow":
            items.add("s")
        elif item != output and item != "n" and not item.startswith(G_IDEAL):
            items.add(item)
    return items


def _ideal_potential(provider: DescribedMethod, component: str, temperature: float) -> Partials:
    """g°_c/(RT) and d/dT = -h°_c/(R T²) of the ideal gas `component` at 1 bar, on the formation
    data of the method's records."""
    index = provider.describe().components.index(component)
    description = provider.describe_method()
    h, _, s = provider.face.ideal_gas(np.array([temperature]))  # type: ignore[attr-defined]
    enthalpy = description.shifts[component] + float(h[0, index])
    entropy = description.entropy_shifts[component] + float(s[0, index])
    slope = -enthalpy / (GAS_CONSTANT * temperature * temperature)
    value = (enthalpy - temperature * entropy) / (GAS_CONSTANT * temperature)
    return value, slope, 0.0, tuple(0.0 for _ in provider.describe().components)


def extensive(provider: DescribedMethod, item: str, result: Any, n: tuple[float, ...]) -> Partials:
    """Ḣ (`h`) or Ṡ (`s`) of amounts n on the convention, with its partials (D4)."""
    description = provider.describe_method()
    shifts = description.shifts if item == "h" else description.entropy_shifts
    components = provider.describe().components
    deltas = {c: shifts.get(c, 0.0) for c in components}
    total = 0.0
    for amount in n:
        total += amount
    value = shift_flow(total * result.values[item], n, [deltas[c] for c in components])
    d = result.derivatives[item]
    native = {"T": total * d["T"], "P": total * d["P"]}
    native |= {f"n_{c}": result.values[item] + total * d[f"n_{c}"] for c in components}
    shifted = shift_derivatives(native, deltas)
    return value, shifted["T"], shifted["P"], tuple(shifted[f"n_{c}"] for c in components)


def _per_mole(flow: Partials, n: tuple[float, ...]) -> Partials:
    """An extensive value per mole of the amounts `n`."""
    value, d_t, d_p, d_n = flow
    total = 0.0
    for amount in n:
        total += amount
    return (
        value / total,
        d_t / total,
        d_p / total,
        tuple((d - value / total) / total for d in d_n),
    )


def output_partials(
    provider: DescribedMethod,
    output: str,
    phase: str,
    result: Any,
    n: tuple[float, ...],
    temperature: float,
) -> Partials:
    zeros = tuple(0.0 for _ in n)
    if output == "T":
        return temperature, 1.0, 0.0, zeros
    if output in ("enthalpy_flow", "entropy_flow"):
        return extensive(provider, "h" if output == "enthalpy_flow" else "s", result, n)
    item = output.split(".", 1)[1]
    if item == "n":  # the phase's amount, n_tot, with ∂/∂n_c = 1 (ADR 0064 D1's n_p)
        total = 0.0
        for amount in n:
            total += amount
        return total, 0.0, 0.0, tuple(1.0 for _ in n)
    if item.startswith(G_IDEAL):
        return _ideal_potential(provider, item.removeprefix(G_IDEAL), temperature)
    if item in ("h", "s"):
        return _per_mole(extensive(provider, item, result, n), n)
    d = result.derivatives[item]
    return (
        result.values[item],
        d["T"],
        d["P"],
        tuple(d[f"n_{c}"] for c in provider.describe().components),
    )


def spec_target(
    kind: str, value: float, n: tuple[float, ...], masses: tuple[float, ...], mass: float
) -> tuple[float, tuple[float, ...]]:
    """The spec row's target (ṁĥ, n_tot ĥ_m or the extensive value) and its partials in n."""
    if kind in ("specific_enthalpy", "specific_entropy"):
        return mass * value, tuple(m * value for m in masses)
    if kind in ("molar_enthalpy", "molar_entropy"):
        total = 0.0
        for amount in n:
            total += amount
        return total * value, tuple(value for _ in n)
    return value, tuple(0.0 for _ in n)


def one_phase_temperature(
    provider: EvaluatingMethod,
    phase: str,
    n: tuple[float, ...],
    name: str,
    target: float,
    pressure: float,
    context: EvaluationContext,
) -> PointSolution:
    """The π = 1 solve of the spec row F(T) = target, F = Ḣ (`name` `h`) or Ṡ (`s`) at `phase`.
    Raises `PointSolveError`."""

    def residual_at(t: float) -> Sample | str:
        found = evaluate_state(provider, phase, n, t, pressure, (name,), context)
        if isinstance(found, str):
            return found
        value, d_t, _, _ = extensive(provider, name, found, n)
        return Sample(value - target, d_t)

    box = provider.describe().domain["T"]
    seed = (
        box[1] if phase == "VAPOR" else box[0] if phase == "LIQUID" else (0.5 * (box[0] + box[1]))
    )
    return solve_temperature(residual_at, seed, box)


def one_phase_sensitivities(
    form: str,
    provider: DescribedMethod,
    result: Any,
    n: tuple[float, ...],
    spec: Mapping[str, float],
    kinds: Mapping[str, str],
    masses: tuple[float, ...],
) -> tuple[tuple[float, ...], float, float]:
    """dT/dn_c, dT/d(spec value), dT/dP at the converged π = 1 point (IFT); TP: 0, 1 (for T),
    0."""
    if form == "TP":
        return tuple(0.0 for _ in n), 1.0, 0.0
    name = "h" if form == "PH" else "s"
    mass = 0.0
    for amount, molar_mass in zip(n, masses, strict=True):
        mass += molar_mass * amount
    _, f_t, f_p, f_n = extensive(provider, name, result, n)
    _, target_n = spec_target(kinds[name], spec[name], n, masses, mass)
    kind = kinds[name]
    d_value = mass if kind.startswith("specific") else sum(n) if kind.startswith("molar") else 1.0
    return (
        tuple((t - f) / f_t for t, f in zip(target_n, f_n, strict=True)),
        d_value / f_t,
        -f_p / f_t,
    )


def chained(
    partials: Partials,
    held: Sequence[bool] | NDArray[np.bool_],
    d_n: Sequence[Sequence[float]],
    d_t: Sequence[float],
    is_p: int,
) -> list[float]:
    """An opened point's output row over its inputs: the slot output's (T, P, n) partials chained
    through the slot's amount rows `d_n` and the temperature row `d_t` (P enters at `is_p`)."""
    _, y_t, y_p, y_n = partials
    terms = _held_terms(held, y_n)
    return [
        sum(y_n[c] * d_n[c][j] for c in terms) + y_t * d_t[j] + (y_p if j == is_p else 0.0)
        for j in range(len(d_t))
    ]


def _held_terms(held: Sequence[bool] | NDArray[np.bool_], y_n: Sequence[float]) -> list[int]:
    """The components whose partial enters a slot's output row: every one except a component
    outside the slot's support whose partial is NaN (an adsorbed method's fluid fields over its
    sorbent, `isotherm._widen`); the slot holds none of it, so its amount row is zero and the term
    is absent, as `multiphase.carries` drops it in the flash (DECISION PRISMA-FIX2-2)."""
    return [c for c, d in enumerate(y_n) if held[c] or not math.isnan(d)]


def entering_partials(
    partials: Partials, output: str, absent: Sequence[int], d_n: Sequence[Sequence[float]]
) -> Partials:
    """A slot output's partials with +0.0 for each component of `absent` whose term does not enter
    the row: every one of an entropy (its partial is not finite), else one the slot takes nothing
    of (its partial may be NaN). `partials` itself with none absent."""
    if not absent:
        return partials
    entropy = output == "entropy_flow" or output.endswith(".s")
    dropped = {c for c in absent if entropy or d_n[c][c] == 0.0}
    y, y_t, y_p, y_n = partials
    return y, y_t, y_p, tuple(0.0 if c in dropped else d for c, d in enumerate(y_n))


def pooled(
    amount: str, found: Mapping[str, list[tuple[float, tuple[float, ...]]]], width: int
) -> dict[str, tuple[float, tuple[float, ...]]]:
    """A family's pooled outputs over its k >= 2 members (`material.model`'s docstring; LINE07-X08
    round 2, ruling 1): from `found`, each output's member values and rows in signature order,
    `amount` (`<family>.n`) among them. Every sum starts from +0.0 and runs in signature order."""
    amounts = found[amount]
    n_f = 0.0
    r_n = [0.0] * width
    for n_k, row in amounts:
        n_f += n_k
        for j in range(width):
            r_n[j] += row[j]
    mean = {amount: (n_f, tuple(r_n))}
    for output, members in found.items():
        if output == amount:
            continue
        a = 0.0
        r_a = [0.0] * width
        for (o_k, r_o), (n_k, r_k) in zip(members, amounts, strict=True):
            a += n_k * o_k
            for j in range(width):
                r_a[j] += o_k * r_k[j] + n_k * r_o[j]
        o_f = a / n_f
        mean[output] = (o_f, tuple((r_a[j] - o_f * r_n[j]) / n_f for j in range(width)))
    return mean


def input_row(
    partials: Partials,
    sensitivities: tuple[tuple[float, ...], float, float],
    spec: tuple[tuple[str, str], tuple[str, str]],
) -> tuple[float, ...]:
    """One output's row over the point's inputs (amounts, then the spec values in spec order)."""
    _, y_t, y_p, y_n = partials
    t_n, t_value, t_p = sensitivities
    row = [a + y_t * b for a, b in zip(y_n, t_n, strict=True)]
    for name, _ in spec:
        row.append(y_p + y_t * t_p if name == "P" else y_t * t_value)
    return tuple(row)
