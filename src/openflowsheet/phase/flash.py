"""The unrestricted flash (ADR 0064 D1, D4; LINE07-slice D-S3; F5-W2a2).

`flash(inputs, spec, candidates, method, basis)` answers one state point: its active phase set
(the signature), the equilibrium at that set, and the stability report. Zero amounts are refused
`construct_unavailable(flash:zero_flow, F6-WO4)`.

**A native method** (`methods.native.NativeProvider`, its phase models on a face) flashes at any
C by `phase.multiphase.flash_face` (`native_flash`; TP, PH, PS, and PBETA with β's phase
`beta_phase(face)`, W3 rulings §17.4; a method off the saturated-β route below refuses PBETA
`flash_spec:beta/P`): the
spec value goes to the face's native datum by the convention constants, Y = target − Σ_c z_c Δ_c
(ADR 0063 D4); the result carries every active slot, the tangent-plane report, the face's
records, and dT/d(inputs) and d n_p/d(inputs) by the implicit-function theorem on the converged
augmented Jacobian (`multiphase.implicit_rows`). It takes the method's candidates whole: a
narrower list is refused `construct_unavailable(flash_candidates:subset, design-lane)`
(DECISION F5-W2a2-2; owner F5-W2c2-3).

**A delegating method** answers TP evaluations through the frozen protocol. At one component
with z > 0 it takes the route below. At more it flashes on its delegated face
(`methods.delegated_face`; F5-WO2b design note Q1, 5.2, 5.3): `delegated_flash` is `native_flash`
on the `DelegatedProvider`, opened by the method's own TP flash (`provider_opening`; D3, Q5.R5);
a method without a delegated face is refused `construct_unavailable(flash:multicomponent,
F5-WO2)`.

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
  solve's C = 1 reduction finishes the point. The union is admitted only if both lever-rule
  amounts (`phase.fixed_set.lever_rule`, as the fixed-set solve computes them) reach τ_β n_tot: a
  slot below it is not a slot (ADR 0064 D1's removal rule; F6-SAT ruling 1, item 1), and the
  point is the other phase alone. A lever amount of exactly 0.0 (the target within rounding of
  one phase's saturated flow; LINE07-X08 round 2, ruling 3) is its limit. At a fixed set a zero
  amount stays refused;
- ends with two labels and no `Tsat` at P (no coexistence on the isobar, e.g. above p_c): the
  label change is bisected to adjacent doubles over the TP flash and the root's side decided by
  r at the two sides as above; a sign change across a change without coexistence is refused.
Then `phase.fixed_set` solves the set and `phase.stability` tests it.

**PBETA on a delegating pure fluid** (`saturated_beta`: not native, one component, answers
`Tsat`; F6GAP rulings §2, ADR 0064 Amendment 9): the set is the saturated pair at every
β ∈ [0, 1], edges included, with no search; `phase.fixed_set`'s C = 1 reduction takes β as
given. β is checked before any provider call (−0.0 is +0.0; not finite or outside [0, 1] is
refused `invalid_spec`, DECISION F6GAP-5) and a family of amount +0.0 is evaluated at the whole
amount (edge rule E1); its outlet keeps the +0.0 amount.

**A point with a conserved basis** (`FlashBasis.reacting`; ADR 0082 D2) is at chemical equilibrium:
`reactive_flash`, TP and PH only (`phase/reactive.py`).

**A claimed state** (ADR 0081 D2, `claimed_flash`) is read on the face without a flash; at a βP
edge of a `single` face the opening completes the claim with the incipient slot, which the rows
need and the claim does not carry (W3 rulings §20).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Literal, Protocol, cast

import numpy as np
from numpy.typing import NDArray

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.material.point_eval import evaluate_state, extensive, spec_target
from openflowsheet.material.state import EvaluationState
from openflowsheet.methods.delegated_face import DelegatedFace, DelegatedProvider, delegated_face
from openflowsheet.methods.description import MethodDescription
from openflowsheet.methods.native import NativeProvider
from openflowsheet.methods.phase_model import PhaseModelEvaluator
from openflowsheet.phase.fixed_set import lever_rule, solve_fixed_set
from openflowsheet.phase.labels import candidates_of, label
from openflowsheet.phase.multiphase import (
    TAU_BETA,
    FaceFlash,
    FaceRows,
    Form,
    Opening,
    Slot,
    claimed_face,
    flash_face,
    implicit_rows,
    next_slot,
)
from openflowsheet.phase.order import TAU_COMP, canonical
from openflowsheet.phase.reactive import (
    ReactiveFace,
    ReactivePoint,
    claimed,
    conserved_basis_refusal,
    implicit_rows_at,
    solve,
)
from openflowsheet.phase.reuse import provider_face
from openflowsheet.phase.stability import TangentPlaneReport, stability
from openflowsheet.phase.trials import (
    ModelPoint,
    TrialUnansweredError,
    _minimise,
    evaluate_point,
    k_values,
)
from openflowsheet.phase.types import (
    EquilibriumResult,
    FlashBasis,
    FlashError,
    FlashRefusedError,
    PhaseOutlet,
    Spec,
    StabilityReport,
    spec_form,
)
from openflowsheet.reaction import FormationDatum
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import CONTROLS
from openflowsheet.registry.tokens import Coded
from openflowsheet.thermo import FlashRequest, PropertyCapabilities

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider

__all__ = [
    "FaceProvider",
    "beta_phase",
    "claimed_flash",
    "delegated_flash",
    "discover",
    "flash",
    "native_flash",
    "native_report",
    "native_target",
    "provider_opening",
    "reactive_flash",
    "reactive_point",
    "saturated_beta",
    "saturated_pair",
]


class FaceProvider(Protocol):
    """What `native_flash` reads of a method flashed on a phase-model face: a native method
    (`methods.native.NativeProvider`) or a delegating one's `DelegatedProvider`."""

    @property
    def face(self) -> PhaseModelEvaluator: ...

    @property
    def keys(self) -> tuple[int, ...]: ...

    def describe(self) -> PropertyCapabilities: ...

    def describe_method(self) -> MethodDescription: ...


def _refusal(construct: str, foundation: str) -> FlashRefusedError:
    return FlashRefusedError(
        Coded("construct_unavailable", {"construct": construct, "foundation": foundation})
    )


def saturated_beta(method: ComposedProvider | NativeProvider) -> bool:
    """Whether a {β, P} point on `method` is the saturated pair (F6GAP rulings §2.1): a method
    that is not a `NativeProvider`, lists one component and answers `Tsat`. Static, by the
    method, never by the amounts."""
    if isinstance(method, NativeProvider):
        return False
    capabilities = method.describe()
    return len(capabilities.components) == 1 and "Tsat" in capabilities.properties


def saturated_pair() -> PhaseSet:
    """The signature of a {β, P} point on the saturated-β route (`saturated_beta`): VAPOR and
    LIQUID in canonical order at every β, edges included (F6GAP rulings §2.1)."""
    return canonical((label("VAPOR"), label("LIQUID")))


def _checked_beta(values: tuple[float, ...], spec: Spec, count: int) -> tuple[float, ...]:
    """`values` with β normalised (−0.0 to +0.0, ADR 0001 D1.5); a β not finite or outside
    [0, 1] is refused `invalid_spec` (F6GAP rulings §2.3; DECISION F6GAP-5)."""
    index = count + [name for name, _ in spec].index("beta")
    beta = values[index] + 0.0
    if not 0.0 <= beta <= 1.0:
        raise FlashRefusedError(
            Coded("invalid_spec", {"quantity": "beta", "value": repr(values[index])})
        )
    return (*values[:index], beta, *values[index + 1 :])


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
    if basis.reacting is not None:
        return reactive_flash(inputs, spec, candidates, method, basis)[0]
    values = _checked_inputs(inputs, spec, method, basis)
    if isinstance(method, NativeProvider):
        return native_flash(values, spec, candidates, method, basis)[0]
    if sum(1 for amount in values[:-2] if amount > 0.0) > 1:
        face = delegated_face(method)
        if face is None:
            raise _refusal("flash:multicomponent", "F5-WO2")
        if context is not None:
            face = DelegatedFace(method, context)
        return delegated_flash(values, spec, candidates, DelegatedProvider(face), basis)[0]
    if context is None:
        capabilities = method.describe()
        context = EvaluationContext(capabilities.provider_id, capabilities.data_sha256)
    return _one_component(values, spec, candidates, method, basis, context)


def _checked_inputs(
    inputs: Sequence[float],
    spec: Spec,
    method: ComposedProvider | NativeProvider,
    basis: FlashBasis,
) -> tuple[float, ...]:
    """`flash`'s inputs as floats, their number, amounts and spec checked."""
    form = spec_form(spec)
    names = "/".join(name for name, _ in spec)
    native = isinstance(method, NativeProvider)
    if form is None or (form == "PBETA" and not (native or saturated_beta(method))):
        raise _refusal(f"flash_spec:{names}", "F5-WO1")
    components = method.describe().components
    values = tuple(float(x) for x in inputs)
    count = len(components)
    if len(values) != count + 2:
        raise ValueError(f"{len(values)} inputs for {components} and {names}")
    if len(basis.molar_masses) != count:
        raise ValueError(f"{len(basis.molar_masses)} molar masses for {components}")
    _check_amounts(values[:count])
    return _checked_beta(values, spec, count) if form == "PBETA" and not native else values


def _check_amounts(n: Sequence[float]) -> None:
    """The amounts of a point: finite, non-negative and not all zero."""
    if any(not (math.isfinite(amount) and amount >= 0.0) for amount in n):
        raise FlashError(f"amounts {n} are not finite and non-negative")
    if not any(amount > 0.0 for amount in n):
        raise _refusal("flash:zero_flow", "F6-WO4")


def _one_component(
    values: tuple[float, ...],
    spec: Spec,
    candidates: Sequence[PhaseId] | Literal["method"],
    method: ComposedProvider,
    basis: FlashBasis,
    context: EvaluationContext,
) -> EquilibriumResult:
    """`flash` of a delegating method at one present component: the active set (`discover`), its
    fixed-set solve, the scalar stability test and the outlets."""
    form, n = spec_form(spec), values[:-2]
    allowed = candidates_of(method)
    chosen = allowed if candidates == "method" else canonical(candidates)
    if not set(chosen) <= set(allowed):
        raise ValueError(f"candidates {chosen} are not the method's {allowed}")
    active, records = discover(method, values, spec, chosen, basis, context)
    solution = solve_fixed_set(method, active, values, spec, basis.molar_masses, context)
    pressure = dict(zip((name for name, _ in spec), values[-2:], strict=True))["P"]
    temperature = solution.temperature
    report = stability(method, n, temperature, pressure, active, chosen, context)
    outlets = []
    for phase, amount in zip(active, solution.amounts, strict=True):
        own = tuple(amount if a > 0.0 else 0.0 for a in n)
        at = n if form == "PBETA" and amount == 0.0 else own  # E1 (F6GAP rulings §2.2)
        found = evaluate_state(method, phase.family, at, temperature, pressure, ("v",), context)
        if isinstance(found, str):
            raise FlashError(f"{phase.render()}: {found}")
        outlets.append(PhaseOutlet(phase, own, temperature, pressure, found.values["v"]))
    route: Literal["tp_flash", "one_phase", "saturation"] = (
        "tp_flash" if form == "TP" else "saturation" if len(active) == 2 else "one_phase"
    )
    return EquilibriumResult(
        tuple(outlets),
        active,
        report,
        records,
        temperature,
        solution.temperature_row,
        solution.amount_rows,
        solution.residual,
        solution.iterations,
        route,
    )


def native_flash(
    inputs: Sequence[float],
    spec: Spec,
    candidates: Sequence[PhaseId] | Literal["method"],
    method: FaceProvider,
    basis: FlashBasis,
    *,
    point: str = "point",
    opening: Opening | None = None,
    screen: Callable[[FaceFlash, float], None] | None = None,
) -> tuple[EquilibriumResult, FaceFlash]:
    """A native method's flash (module docstring) and the face's answer it was read from;
    `opening` a delegating method's (`delegated_flash`), `screen` its check of the converged
    point at its pressure before the rows are formed. Raises `FlashRefusedError` or
    `FlashError` as `flash`."""
    form = spec_form(spec)
    names = "/".join(name for name, _ in spec)
    if form is None:
        raise _refusal(f"flash_spec:{names}", "F5-WO1")
    components = method.describe().components
    count = len(components)
    values = tuple(float(x) for x in inputs)
    if len(values) != count + 2 or len(basis.molar_masses) != count:
        raise ValueError(f"{len(values)} inputs for {components} and {names}")
    n = values[:count]
    _check_amounts(n)
    allowed = candidates_of(method)
    if candidates != "method" and canonical(candidates) != allowed:
        raise _refusal("flash_candidates:subset", "design-lane")
    by_name = dict(zip((name for name, _ in spec), values[count:], strict=True))
    pressure = by_name["P"]
    z = np.asarray(n, dtype=float)
    value, target, d_target = _spec_value(method, form, spec, by_name, n, basis)
    face = provider_face(method)  # P1-2 on the provider's store (`phase.reuse`)
    found = flash_face(
        face, n, form, pressure, value if form == "TP" else target, basis.molar_masses,
        t_box=method.describe().domain["T"], keys=method.keys, point=point,
        phase=beta_phase(face) if form == "PBETA" else None, opening=opening,
    )  # fmt: skip
    if screen is not None:
        screen(found, pressure)
    return _equilibrium(face, found, z, pressure, form, target, d_target, spec, basis), found


def reactive_flash(
    inputs: Sequence[float],
    spec: Spec,
    candidates: Sequence[PhaseId] | Literal["method"],
    method: ComposedProvider | NativeProvider,
    basis: FlashBasis,
    *,
    point: str = "point",
) -> tuple[EquilibriumResult, ReactiveFace]:
    """The point at chemical equilibrium (`basis.reacting`; ADR 0082 D2, `phase/reactive.py`) and
    the face's answer it was read from. Raises as `native_flash`."""
    at = reactive_point(cast(FaceProvider, method), inputs, spec, basis, point)
    if candidates != "method" and canonical(candidates) != candidates_of(method):
        raise _refusal("flash_candidates:subset", "design-lane")
    found = solve(at)
    return _reactive_result(at, found, len(inputs), spec, basis), found


def _reactive_result(
    at: ReactivePoint, found: ReactiveFace, width: int, spec: Spec, basis: FlashBasis
) -> EquilibriumResult:
    """The service's answer at a point with a conserved basis of `width` inputs, from `found`."""
    rows, record = implicit_rows_at(at, found)
    count = len(basis.molar_masses)
    order = [
        *(j % count for j in range(width - 2)),
        *(count if name != "P" else count + 1 for name, _ in spec),
    ]
    route: Literal["tp_flash", "one_phase", "fixed_set"] = (
        "tp_flash"
        if at.temperature is not None
        else "one_phase"
        if len(found.slots) == 1
        else "fixed_set"
    )
    return replace(_result(found, rows, order, basis, route), reaction=record)


def reactive_point(
    provider: FaceProvider,
    inputs: Sequence[float],
    spec: Spec,
    basis: FlashBasis,
    name: str = "point",
) -> ReactivePoint:
    """The point with a conserved basis at `inputs` (`phase/reactive.py`: the amounts of every
    inlet, then the two spec values). Raises `FlashRefusedError` or `FlashError`."""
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
    _check_amounts(flows)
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
        flow, d_flow = _enthalpy_flow(amounts, dict(spec)["h"], by_name["h"], basis.molar_masses)
    description = provider.describe_method()
    datum = FormationDatum(
        provider.face,  # type: ignore[arg-type]  # `_missing` asked for its ideal gases
        tuple(description.shifts[c] for c in components),
        tuple(description.entropy_shifts[c] for c in components),
    )
    return ReactivePoint(
        name, provider, basis.molar_masses, amounts, datum, pressure, temperature, flow, d_flow
    )


def _enthalpy_flow(
    amounts: ConservedAmounts, kind: str, value: float, masses: tuple[float, ...]
) -> tuple[float, tuple[NDArray[np.float64], float]]:
    """Ḣ of the spec value and its partials in the summed amounts and in the value."""
    n = tuple(float(a) for a in amounts.feed)
    mass = sum(m * a for m, a in zip(masses, n, strict=True))
    flow, d_n = spec_target(kind, value, n, masses, mass)
    d_value = mass if kind == "specific_enthalpy" else sum(n) if kind == "molar_enthalpy" else 1.0
    return flow, (np.array(d_n, dtype=float), d_value)


def beta_phase(face: PhaseModelEvaluator) -> str | None:
    """The phase β names on `face` (W3 rulings §17.4 item 1): `VAPOR` on a face with a VAPOR
    model, `vapour_like` on a `single` face of the one model FLUID (DECISION X09-WO2-1), else
    None (no βP point)."""
    if "VAPOR" in face.phase_models:
        return "VAPOR"
    if face.fluid_model == "single" and tuple(face.phase_models) == ("FLUID",):
        return "vapour_like"
    return None


def _spec_value(
    method: FaceProvider,
    form: Form,
    spec: Spec,
    by_name: Mapping[str, float],
    n: tuple[float, ...],
    basis: FlashBasis,
) -> tuple[float, float, tuple[NDArray[np.float64], float] | None]:
    """The spec value, the face's target and its partials: T for TP (target 0.0), β for PBETA
    (the target itself, no partials), Y on the native datum for PH, PS (`native_target`)."""
    if form == "TP":
        return by_name["T"], 0.0, None
    if form == "PBETA":
        return by_name["beta"], by_name["beta"], None
    name = "h" if form == "PH" else "s"
    value = by_name[name]
    target, d_target = native_target(method, name, dict(spec)[name], value, n, basis)
    return value, target, d_target


def _equilibrium(
    face: PhaseModelEvaluator,
    found: FaceFlash,
    z: NDArray[np.float64],
    pressure: float,
    form: Form,
    target: float,
    d_target: tuple[NDArray[np.float64], float] | None,
    spec: Spec,
    basis: FlashBasis,
) -> EquilibriumResult:
    """The service's `EquilibriumResult` of the face's answer `found` (`native_flash`,
    `claimed_flash`): the outlets, the implicit-function rows at `found`, the route."""
    count = len(z)
    phase = beta_phase(face) if form == "PBETA" else None
    rows = implicit_rows(face, found.slots, z, pressure, found.temperature, form, target, d_target,
                         phase=phase, incipient=found.incipient)  # fmt: skip
    order = [*range(count), *(count if name != "P" else count + 1 for name, _ in spec)]
    route: Literal["tp_flash", "one_phase", "saturation", "fixed_set"] = (
        "tp_flash"
        if form == "TP"
        else "saturation"
        if len(found.slots) == int(np.count_nonzero(z > 0.0)) + 1
        else "one_phase"
        if len(found.slots) == 1
        else "fixed_set"
    )
    return _result(found, rows, order, basis, route)


def _result(
    found: FaceFlash,
    rows: FaceRows,
    order: Sequence[int],
    basis: FlashBasis,
    route: Literal["tp_flash", "one_phase", "saturation", "fixed_set"],
) -> EquilibriumResult:
    """The service's answer from the face's: `order` is the column of `rows` for each input."""
    masses = np.asarray(basis.molar_masses, dtype=float)
    outlets = []
    for slot, v, character, q in zip(found.slots, found.v, found.characters, found.pi, strict=True):
        x = np.asarray(slot.n) / sum(slot.n)
        outlets.append(
            PhaseOutlet(
                slot.phase,
                slot.n,
                found.temperature,
                found.pressure,
                v / float(x @ masses),
                character,
                q if character is not None else None,
            )
        )
    return EquilibriumResult(
        tuple(outlets),
        found.signature,
        native_report(found.stability, found.slots, found.residual),
        found.records,
        found.temperature,
        tuple(float(rows.temperature[j]) for j in order),
        tuple(
            tuple(float(rows.amounts[p, :, j].sum()) for j in order)
            for p in range(len(found.slots))
        ),
        rows.residual,
        found.iterations,
        route,
    )


def claimed_flash(
    inputs: Sequence[float],
    spec: Spec,
    method: FaceProvider,
    basis: FlashBasis,
    slots: Sequence[Slot],
    temperature: float,
    *,
    point: str = "point",
) -> tuple[EquilibriumResult, FaceFlash]:
    """ADR 0081 D2: `native_flash`'s answer at a claimed state instead of a flash: the claimed
    `slots` at `temperature` and the inputs' P (`multiphase.claimed_face`: no flash, no
    bracketed search, no Newton step), read as `native_flash` reads its face's answer. The
    inputs' amounts and spec values form the rows' target as `native_flash` forms them. At a
    PBETA point with β exactly 0.0 or 1.0 on a `vapour_like` face the opening completes the
    claim with the incipient slot (`_claimed_incipient`, W3 rulings §20.2); no claimed float
    moves. Raises `FlashError` where a claimed root is absent, the completion refuses
    (`claimed_incipient(<point>: unsolved | trivial)`) or the rows are singular
    (`claimed_rows(<point>: singular)`, at any form; §20.3). At a point with a conserved basis the
    claimed slots are the state (`reactive.claimed`), with the rows of (2.4) there."""
    form = spec_form(spec)
    if form is None:
        raise _refusal(f"flash_spec:{'/'.join(name for name, _ in spec)}", "F5-WO1")
    if basis.reacting is not None:
        at = reactive_point(method, inputs, spec, basis, point)
        state = claimed(at, slots, temperature)
        return _reactive_result(at, state, len(inputs), spec, basis), state
    count = len(method.describe().components)
    values = tuple(float(x) for x in inputs)
    n = values[:count]
    by_name = dict(zip((name for name, _ in spec), values[count:], strict=True))
    pressure = by_name["P"]
    _, target, d_target = _spec_value(method, form, spec, by_name, n, basis)
    face = provider_face(method)
    found = claimed_face(
        face, slots, temperature, pressure, method.keys, basis.molar_masses, point=point
    )
    z = np.asarray(n, dtype=float)
    if form == "PBETA" and target in (0.0, 1.0) and beta_phase(face) == "vapour_like":
        incipient = _claimed_incipient(face, found, z, target, point)
        found = replace(found, incipient=incipient)
    try:
        result = _equilibrium(face, found, z, pressure, form, target, d_target, spec, basis)
    except np.linalg.LinAlgError:
        raise FlashError(f"claimed_rows({point}: singular)") from None
    return result, found


def _claimed_incipient(
    face: PhaseModelEvaluator, found: FaceFlash, z: NDArray[np.float64], beta: float, point: str
) -> Slot:
    """W3 rulings §20.2: the incipient slot of a claimed βP edge (β* = `beta`, 0.0 or 1.0) on a
    `single` face, a function of the claim: root 2 at β* = 0, 0 at β* = 1 (keyed on β*, never
    on the claim), the phase the next of the closure's chain. At C_active = 1 W is z/Σz
    (`_pure_beta`'s incipient); at more, the tangent-plane stationary point at the claim's
    (T, P) against the one claimed slot b, from the Wilson start x_b K (β* = 0) or x_b/K
    (β* = 1), every iterate held on the root (`trials._minimise`), W normalised. Raises
    `FlashError` `claimed_incipient(<point>: unsolved)` (no K, an unanswered iterate, not
    converged) or `claimed_incipient(<point>: trivial)` (on the claimed slot's root and, at
    C_active > 1, W within τ_comp of x_b) (§20.3)."""
    model = face.phase_models[0]
    root = 2 if beta == 0.0 else 0
    if len(found.slots) != 1:  # an edge has one bulk slot (§20.2 item 3)
        raise FlashError(f"claimed_incipient({point}: unsolved)")
    (bulk,) = found.slots
    on = z > 0.0
    t, p = found.temperature, found.pressure
    if int(np.count_nonzero(on)) == 1:
        w = z / z.sum()
        trivial = bulk.root == root
    else:
        x_b = np.asarray(bulk.n, dtype=float) / sum(bulk.n)
        ln_phi = evaluate_point(face, model, t, p, x_b, bulk.root).ln_phi
        d = np.where(on, np.log(np.where(on, x_b, 1.0)) + ln_phi, 0.0)  # the claimed plane
        k, _ = k_values(face, t, p, z)
        if k is None:
            raise FlashError(f"claimed_incipient({point}: unsolved)")
        start = np.where(on, x_b * k if beta == 0.0 else x_b / k, 0.0)

        def at(v: NDArray[np.float64]) -> ModelPoint:
            return evaluate_point(face, model, t, p, v, root, answered=True)

        try:
            w, _, converged, _, _ = _minimise(face, model, t, p, d, on, start, at=at)
        except TrialUnansweredError:
            raise FlashError(f"claimed_incipient({point}: unsolved)") from None
        if not converged:
            raise FlashError(f"claimed_incipient({point}: unsolved)")
        w = w / w.sum()
        trivial = bulk.root == root and float(np.max(np.abs(w - x_b))) <= TAU_COMP
    if trivial:
        raise FlashError(f"claimed_incipient({point}: trivial)")
    return Slot(next_slot(found.slots, model), model, root, tuple(float(v) for v in w))


def delegated_flash(
    inputs: Sequence[float],
    spec: Spec,
    candidates: Sequence[PhaseId] | Literal["method"],
    provider: DelegatedProvider,
    basis: FlashBasis,
    *,
    point: str = "point",
) -> tuple[EquilibriumResult, FaceFlash]:
    """A delegating method's flash at several components (module docstring): `native_flash` on
    its delegated face, opened by its own TP flash. Raises as `native_flash`. A component at
    exactly zero amount takes no part in a PS point (`docs/derivations/F6GAP-rulings.md` §3.2
    item 3): its columns are the face's +0.0. Such a point is refused
    `construct_unavailable(flash:PS:zero_amount, design-lane)` iff the face's `s` answer carries a
    non-finite column of a present component (a delegate that refuses ds/dn there: the face's R4
    split) or an implicit row is non-finite: no NaN row leaves the flash."""
    count = len(provider.describe().components)
    face = provider.face
    opening = provider_opening(face.provider, face.context)
    if spec_form(spec) != "PS" or all(float(a) != 0.0 for a in inputs[:count]):
        return native_flash(inputs, spec, candidates, provider, basis, point=point, opening=opening)

    def screen(found: FaceFlash, pressure: float) -> None:
        for slot in found.slots:
            present = [f"n_{c}" for c, a in zip(face.components, slot.n, strict=True) if a != 0.0]
            answer = face.call(slot.model, found.temperature, pressure, slot.n, ("s",))
            row = answer.derivatives.get("s", {}) if answer.status == "ok" else {}
            if not all(math.isfinite(row.get(f, math.nan)) for f in present):
                raise _refusal("flash:PS:zero_amount", "design-lane")

    result, found = native_flash(
        inputs, spec, candidates, provider, basis, point=point, opening=opening, screen=screen
    )
    rows = (result.temperature_row, *result.amount_rows)
    if not all(math.isfinite(x) for row in rows for x in row):
        raise _refusal("flash:PS:zero_amount", "design-lane")
    return result, found


def provider_opening(method: ComposedProvider, context: EvaluationContext) -> Opening:
    """A delegating method's opening (design note 5.2; D3, Q5.R5): its own TP flash at
    (z, T, P). VAPOR or LIQUID is one slot of that family holding z bitwise, TWO_PHASE the slots
    (LIQUID, its liquid's amounts) and (VAPOR, its vapour's), root 0; any other answer raises
    `FlashError` with its message (this state, as `_tp_label` at C = 1)."""

    def opening(z: NDArray[np.float64], temperature: float, pressure: float) -> list[Slot]:
        n = tuple(float(x) for x in z)
        state = EvaluationState(n, temperature, pressure)
        result = method.flash(FlashRequest(state), context)  # type: ignore[arg-type]
        if result.status != "ok":
            raise FlashError(result.message or str(result.status))
        found = result.phase_signature
        if found in ("VAPOR", "LIQUID"):
            return [Slot(label(found), found, 0, n)]
        if found == "TWO_PHASE" and result.liquid is not None and result.vapor is not None:
            return [
                Slot(label("LIQUID"), "LIQUID", 0, tuple(float(x) for x in result.liquid.n)),
                Slot(label("VAPOR"), "VAPOR", 0, tuple(float(x) for x in result.vapor.n)),
            ]
        raise FlashError(f"tp_flash_signature: {found}")

    return opening


def native_report(
    report: TangentPlaneReport, slots: Sequence[Slot], residual: float
) -> StabilityReport:
    """The tangent-plane report as the service's `StabilityReport` (the closure's and the
    phase report's reader): the witness as the id of the slot it would add (the next ordinal of
    its model), `active_tm_max` the set's ln-fugacity residual, the claim its level."""
    witness = None
    if report.witness is not None:
        witness = next_slot(slots, report.witness.model)
    return StabilityReport(
        report.tm_min,
        witness,
        residual,
        report.trial_set,
        report.claim_level or report.result,
        report.near_threshold,
        report.reason,
    )


def native_target(
    method: FaceProvider,
    name: str,
    kind: str,
    value: float,
    n: tuple[float, ...],
    basis: FlashBasis,
) -> tuple[float, tuple[NDArray[np.float64], float]]:
    """Y = target − Σ_c n_c Δ_c on the face's native datum and (∂Y/∂n, ∂Y/∂value)."""
    mass = 0.0
    for amount, molar_mass in zip(n, basis.molar_masses, strict=True):
        mass += molar_mass * amount
    target, d_n = spec_target(kind, value, n, basis.molar_masses, mass)
    if kind in ("specific_enthalpy", "specific_entropy"):
        d_value = mass
    elif kind in ("molar_enthalpy", "molar_entropy"):
        d_value = 0.0
        for amount in n:
            d_value += amount
    else:
        d_value = 1.0
    description = method.describe_method()
    deltas: Mapping[str, float] = description.shifts if name == "h" else description.entropy_shifts
    components = method.describe().components
    shift = 0.0
    for amount, component in zip(n, components, strict=True):
        shift += amount * deltas.get(component, 0.0)
    partials = np.array(
        [d - deltas.get(c, 0.0) for d, c in zip(d_n, components, strict=True)], dtype=float
    )
    return target - shift, (partials, d_value)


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
    if form == "PBETA":  # the saturated pair, no search (`saturated_beta`)
        return _admitted(saturated_pair(), candidates), ("saturation: beta/P at Tsat(P)",)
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
    active = canonical((below, above))
    lever = lever_rule(method, active, n, name, target, pressure, context)
    active, vanished = _held(active, lever.amounts, sum(n))
    return _admitted(active, candidates), (*records, *vanished)


def _held(
    active: PhaseSet, amounts: Sequence[float], total: float
) -> tuple[PhaseSet, tuple[str, ...]]:
    """The pair less a slot below τ_β n_tot, with its record (F6-SAT ruling 1, item 1)."""
    for phase, other, amount in zip(active, reversed(active), amounts, strict=True):
        if amount < TAU_BETA * total:
            size = "0.0" if amount == 0.0 else "below tau_beta"
            return (other,), (
                f"lever amount of {phase.render()} is {size}: {other.render()} alone",
            )
    return active, ()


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
