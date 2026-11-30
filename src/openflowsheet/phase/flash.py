"""The unrestricted flash at C = 1 (ADR 0064 D1, D4; LINE07-slice D-S3).

`flash(inputs, spec, candidates, method, basis)` answers one state point: its active phase set
(the signature), the equilibrium at that set, and the stability report. It admits exactly one
component with z > 0; more are refused `construct_unavailable(flash:multicomponent, F5-WO2)`,
zero amounts `construct_unavailable(flash:zero_flow, F6-WO4)`.

**TP** is the method's own TP flash (D3, Q5.R5: at C = 1 the TP flash is the provider's phase
rule); its refusal (inside the legacy guard's band the split of a pure fluid at fixed T and P is
undetermined) is the flash's.

**PH, PS: the bracketed search over the TP flash** (D1). The bracket is the method's declared T
box at the point's P, its ends labelled by the TP flash. At C = 1 the spec row F(T) − t is
increasing along the isobar (∂F/∂T > 0 at one phase, a jump up where the set changes), so:
- ends with one label: the set is that phase (π = 1);
- ends with two labels and the method answering `Tsat`(P): the only set change on the isobar is
  at T_σ, where both phases are answered inside the guard. With r_p = F_p(T_σ) − t: r_low ≥ 0
  puts the root in the low end's phase, r_high ≤ 0 in the high end's, and otherwise the residual
  changes sign across the change, so the set is the union of both sides (D1) and the fixed-set
  solve's C = 1 reduction finishes the point;
- ends with two labels and no `Tsat` at P (no coexistence on the isobar, e.g. above p_c): the
  label change is bisected to adjacent doubles over the TP flash and the root's side decided by
  r at the two sides as above; a sign change across a change without coexistence is refused.
Then `phase.fixed_set` solves the set and `phase.stability` tests it.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TYPE_CHECKING, Literal

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.material.point_eval import evaluate_state, extensive, spec_target
from openflowsheet.material.state import EvaluationState
from openflowsheet.phase.fixed_set import solve_fixed_set
from openflowsheet.phase.labels import candidates_of, label
from openflowsheet.phase.order import canonical
from openflowsheet.phase.stability import stability
from openflowsheet.phase.types import (
    EquilibriumResult,
    FlashBasis,
    FlashError,
    FlashRefusedError,
    PhaseOutlet,
    Spec,
    spec_form,
)
from openflowsheet.registry.tokens import Coded
from openflowsheet.thermo import FlashRequest

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider

__all__ = ["discover", "flash"]


def _refusal(construct: str, foundation: str) -> FlashRefusedError:
    return FlashRefusedError(
        Coded("construct_unavailable", {"construct": construct, "foundation": foundation})
    )


def _tp_label(
    method: ComposedProvider,
    n: tuple[float, ...],
    temperature: float,
    pressure: float,
    context: EvaluationContext,
) -> PhaseId | str:
    """The method's TP flash label at (T, P), or its refusal message."""
    state = EvaluationState(n, temperature, pressure)
    result = method.flash(FlashRequest(state), context)  # type: ignore[arg-type]
    if result.status != "ok":
        return result.message or str(result.status)
    if result.phase_signature not in ("VAPOR", "LIQUID"):
        return f"tp_flash_signature: {result.phase_signature}"
    return label(result.phase_signature)


def flash(
    inputs: Sequence[float],
    spec: Spec,
    candidates: Sequence[PhaseId] | Literal["method"],
    method: ComposedProvider,
    basis: FlashBasis,
    context: EvaluationContext | None = None,
) -> EquilibriumResult:
    """The point at `inputs` (amounts in the method's component order, then the spec values in
    spec order). Raises `FlashRefusedError` (typed, not built) or `FlashError` (this state)."""
    form = spec_form(spec)
    names = "/".join(name for name, _ in spec)
    if form is None:
        raise _refusal(f"flash_spec:{names}", "F5-WO1")
    capabilities = method.describe()
    components = capabilities.components
    values = tuple(float(x) for x in inputs)
    n = values[: len(components)]
    if len(n) != len(components) or len(values) != len(components) + 2:
        raise ValueError(f"{len(values)} inputs for {components} and {names}")
    if len(basis.molar_masses) != len(components):
        raise ValueError(f"{len(basis.molar_masses)} molar masses for {components}")
    support = [c for c, amount in zip(components, n, strict=True) if amount > 0.0]
    if any(not (math.isfinite(amount) and amount >= 0.0) for amount in n):
        raise FlashError(f"amounts {n} are not finite and non-negative")
    if len(support) > 1:
        raise _refusal("flash:multicomponent", "F5-WO2")
    if not support:
        raise _refusal("flash:zero_flow", "F6-WO4")
    context = context or EvaluationContext(capabilities.provider_id, capabilities.data_sha256)
    allowed = candidates_of(method)
    chosen = allowed if candidates == "method" else canonical(candidates)
    if not set(chosen) <= set(allowed):
        raise ValueError(f"candidates {chosen} are not the method's {allowed}")
    active, records = discover(method, values, spec, chosen, basis, context)
    solution = solve_fixed_set(method, active, values, spec, basis.molar_masses, context)
    pressure = dict(zip((name for name, _ in spec), values[len(components) :], strict=True))["P"]
    report = stability(method, n, solution.temperature, pressure, active, chosen, context)
    outlets = []
    for phase, amount in zip(active, solution.amounts, strict=True):
        own = tuple(amount if c in support else 0.0 for c in components)
        found = evaluate_state(
            method, phase.family, own, solution.temperature, pressure, ("v",), context
        )
        if isinstance(found, str):
            raise FlashError(f"{phase.render()}: {found}")
        outlets.append(PhaseOutlet(phase, own, solution.temperature, pressure, found.values["v"]))
    route: Literal["tp_flash", "one_phase", "saturation"] = (
        "tp_flash" if form == "TP" else "saturation" if len(active) == 2 else "one_phase"
    )
    return EquilibriumResult(
        tuple(outlets),
        active,
        report,
        records,
        solution.temperature,
        solution.temperature_row,
        solution.amount_rows,
        solution.residual,
        solution.iterations,
        route,
    )


def discover(
    method: ComposedProvider,
    inputs: tuple[float, ...],
    spec: Spec,
    candidates: PhaseSet,
    basis: FlashBasis,
    context: EvaluationContext,
) -> tuple[PhaseSet, tuple[str, ...]]:
    """The active set at `inputs` and the search's records (module docstring)."""
    count = len(basis.molar_masses)
    n = inputs[:count]
    values = dict(zip((name for name, _ in spec), inputs[count:], strict=True))
    pressure = values["P"]
    form = spec_form(spec)
    if form == "TP":
        found = _tp_label(method, n, values["T"], pressure, context)
        if isinstance(found, str):
            raise FlashError(found)
        if found not in candidates:
            raise FlashError(f"inadmissible_phase: the TP flash answers {found.render()}")
        return (found,), (f"tp_flash: {found.render()}",)
    name = "h" if form == "PH" else "s"
    kinds = dict(spec)
    mass = 0.0
    for amount, molar_mass in zip(n, basis.molar_masses, strict=True):
        mass += molar_mass * amount
    target, _ = spec_target(kinds[name], values[name], n, basis.molar_masses, mass)

    def residual(phase: PhaseId, temperature: float) -> float:
        found = evaluate_state(method, phase.family, n, temperature, pressure, (name,), context)
        if isinstance(found, str):
            raise FlashError(f"{phase.render()} at {temperature!r} K: {found}")
        return extensive(method, name, found, n)[0] - target

    low, high = method.describe().domain["T"]
    ends = [_tp_label(method, n, t, pressure, context) for t in (low, high)]
    for t, end in zip((low, high), ends, strict=True):
        if isinstance(end, str):
            raise FlashError(f"the TP flash refuses the bracket end {t!r} K: {end}")
    below, above = ends
    assert isinstance(below, PhaseId) and isinstance(above, PhaseId)
    records = [f"bracket: {below.render()} at {low!r} K, {above.render()} at {high!r} K"]
    if below == above:
        return _admitted((below,), candidates), (*records, "one label on the bracket")
    saturation = evaluate_state(method, below.family, n, low, pressure, ("Tsat",), context)
    if not isinstance(saturation, str):
        t_low = t_high = float(saturation.values["Tsat"])
        records.append(f"set change at Tsat = {t_low!r} K")
    else:
        t_low, t_high = _bisect_label(method, n, low, high, below, pressure, context)
        records.append(f"label change in [{t_low!r}, {t_high!r}] K (no Tsat: {saturation})")
    r_below, r_above = residual(below, t_low), residual(above, t_high)
    records.append(f"r_{below.render()} = {r_below!r}, r_{above.render()} = {r_above!r}")
    if r_below >= 0.0:
        return _admitted((below,), candidates), tuple(records)
    if r_above <= 0.0:
        return _admitted((above,), candidates), tuple(records)
    if t_low != t_high:
        raise FlashError("the spec row changes sign across a label change without coexistence")
    return _admitted(canonical((below, above)), candidates), tuple(records)


def _admitted(active: PhaseSet, candidates: PhaseSet) -> PhaseSet:
    missing = [phase.render() for phase in active if phase not in candidates]
    if missing:
        raise FlashError(f"inadmissible_phase: the search needs {missing}, not a candidate")
    return active


def _bisect_label(
    method: ComposedProvider,
    n: tuple[float, ...],
    low: float,
    high: float,
    below: PhaseId,
    pressure: float,
    context: EvaluationContext,
) -> tuple[float, float]:
    """Adjacent doubles (a, b) with the TP flash's label `below` at a and another at b."""
    while True:
        middle = 0.5 * (low + high)
        if middle in (low, high):
            return low, high
        found = _tp_label(method, n, middle, pressure, context)
        if isinstance(found, str):
            raise FlashError(f"the TP flash refuses {middle!r} K inside the bracket: {found}")
        if found == below:
            low = middle
        else:
            high = middle
