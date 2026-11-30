"""`MaterialModel`, the thermo face (ADR 0063 D7; note §2.3.9), F4-WO4a.

`state_point(point_id, inputs, spec, methods, phases, outputs, formulation)` is the only path from
a unit to properties. A point is the amounts of one substream plus two specifications, each with
its quantity kind: TP (`T`, `P`), PH (`h` as `specific_enthalpy`, `molar_enthalpy` or
`enthalpy_flow`, with `P`), PS (`s` likewise, with `P`). The point is evaluated by the
substream's composed method at the one phase `phases` names (LINE07-slice SL-08: discovery is
F5's; a policy with another mode or more than one candidate is refused). PH and PS solve T with
`material.point_solve` (D-S3), seeded and bracketed by the phase and the method's declared box.

**One property block per composed method** (D7's "one CasADi callback per method", realised as a
backend-free `compile.spec.PropertyBlock` that `compile/casadi_backend.py`, the only module that
imports CasADi, wraps as one callback; DECISION F4-WO4a-1). Its inputs are the stacked inputs of
its N points and its Jacobian pattern is block-diagonal, one dense block per point.

**Values on the convention** (ADR 0063 D4): at the extensive level in component order,
`Ḣ = n_tot·h_native; for c: Ḣ = Ḣ + n_c·Δ_c` (likewise Ṡ with the S shifts); ∂/∂T and ∂/∂P are
the native ones times n_tot, ∂/∂n_c = h + n_tot·∂h/∂n_c + Δ_c. The one implementation is
`methods.convention`'s `shift_flow` and `shift_derivatives` (Q2.A1, Q2.A7's +0.0).
**Derivatives** of a solved point are the implicit-function theorem's on the converged residual
r = F(T, P, n) − target: with F_T = ∂F/∂T, dT/dĥ = ṁ/F_T, dT/dP = −F_P/F_T,
dT/dn_c = (∂target/∂n_c − F_{n_c})/F_T.

**Exact cache per point** (D7): the last evaluation of each point, keyed on the composed
identity (method id, version, `implementation_sha256`, `data_sha256`, convention), the spec, the
inputs' IEEE-754 bit patterns and the phase set. Values and Jacobian at one state share it; any
other input is a fresh evaluation, so the result is a pure function of the key.

**Record entries read** (D7; ADR 0067 D6's F4 hook): `entries_read(point_id)` lists, for every
component in the supports of the point's active phases, every entry of its record the delegate
reads; a `file`- or `record`-admitted delegate reads its records whole (D2's admission), an
`identity` one reads none at a state (identity and formation are composition-time reads;
DECISION F4-WO4a-4).
"""

from __future__ import annotations

import math
import struct
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

from openflowsheet.compile.spec import DomainError
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.point_solve import PointSolveError, Sample, solve_temperature
from openflowsheet.material.scales import EnergyScales
from openflowsheet.material.state import EvaluationState
from openflowsheet.methods.convention import shift_derivatives, shift_flow
from openflowsheet.registry.tokens import Coded
from openflowsheet.thermo import PropertyRequest

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider, Delegate
    from openflowsheet.methods.lock_view import DataLock

__all__ = [
    "Composition",
    "EntryRead",
    "MaterialModel",
    "OutputRequest",
    "PhasePolicy",
    "PointEvaluation",
    "PointScales",
    "StateInputs",
    "StatePointRefusedError",
    "StatePointSymbols",
]

#: The spec quantities and the kinds each may carry (note §2.2.1, F6 sheet B-6).
SPEC_KINDS: Final[Mapping[str, frozenset[str]]] = {
    "T": frozenset({"temperature"}),
    "P": frozenset({"pressure"}),
    "h": frozenset({"specific_enthalpy", "molar_enthalpy", "enthalpy_flow"}),
    "s": frozenset({"specific_entropy", "molar_entropy", "entropy_flow"}),
}
#: The pairs this work order solves: TP (no solve), PH and PS (T solved, π = 1).
SPECS: Final[Mapping[frozenset[str], str]] = {
    frozenset({"T", "P"}): "TP",
    frozenset({"h", "P"}): "PH",
    frozenset({"s", "P"}): "PS",
}
#: Mixture outputs and per-phase outputs (per-phase `h`, `s` are Ḣ/n, Ṡ/n on the convention).
MIXTURE_OUTPUTS: Final = ("T", "enthalpy_flow", "entropy_flow")
PHASE_OUTPUTS: Final = ("h", "s", "v", "Z", "cp")
#: The work order that builds what this one refuses.
DISCOVERY_FOUNDATION: Final = "F5-WO1"
FACE_FOUNDATION: Final = "F4-WO4"


class StatePointRefusedError(Exception):
    """A typed refusal of a state point at registration (`construct_unavailable`,
    `anchor_unavailable`)."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(coded.code)
        self.coded = coded


@dataclass(frozen=True, slots=True)
class StateInputs:
    """The variable ids feeding a point: the amounts in substream order, then the two
    specification values in `spec` order."""

    n: tuple[str, ...]
    spec: tuple[str, str]


@dataclass(frozen=True, slots=True)
class PhasePolicy:
    """Candidate phases and the mode (note §2.3.9); SL-08 takes one candidate, `fixed`."""

    candidates: tuple[str, ...]
    mode: Literal["equilibrium", "fixed", "frozen_from_inlet"] = "fixed"


@dataclass(frozen=True, slots=True)
class OutputRequest:
    per_phase: tuple[str, ...] = ()
    mixture: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class StatePointSymbols:
    """A point's outputs: name (`T`, `enthalpy_flow`, `<phase>.<item>`) -> the compiled output
    id (`<block_id>.<point_id>.<name>`), as `compile/casadi_backend.py` names block outputs."""

    block_id: str
    outputs: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class EntryRead:
    """ADR 0067 D6: one record entry a point reads."""

    component: str
    #: The entry's `property`, with `:<phase>` when the entry names one.
    entry: str
    record_sha256: str
    validity: Mapping[str, tuple[float, float]]


@dataclass(frozen=True, slots=True)
class Composition:
    """One substream's composed method (the method set's key is the substream id)."""

    substream: str
    method: str
    version: str
    provider: ComposedProvider


@dataclass(frozen=True, slots=True)
class PointScales:
    """A point's D6 scales: its spec row's scale and the ĥ step bound per K of T step bound."""

    row: float
    enthalpy_step_per_kelvin: float


@dataclass(frozen=True, slots=True)
class PointEvaluation:
    """One evaluation of a point: outputs in request order, d(outputs)/d(inputs) rows, the
    solved T, the iterations, and r(T) (W or W/K) and r over the row scale."""

    values: tuple[float, ...]
    jacobian: tuple[tuple[float, ...], ...]
    temperature: float
    iterations: int
    residual: float
    scaled_residual: float


@dataclass(frozen=True, slots=True)
class _Point:
    point_id: str
    composition: Composition
    inputs: StateInputs
    spec: tuple[tuple[str, str], tuple[str, str]]
    form: str
    phase: str
    outputs: tuple[str, ...]
    masses: tuple[float, ...]
    key_prefix: tuple[Any, ...]


#: (value, ∂T, ∂P, ∂n_c...) of one function of (T, P, n) at the evaluated state.
type _Partials = tuple[float, float, float, tuple[float, ...]]


def _bits(values: Sequence[float]) -> bytes:
    return struct.pack(f"<{len(values)}d", *values)


class MaterialModel:
    """The thermo face of one compiled problem: its points, blocks and caches."""

    def __init__(
        self, lock: DataLock, compositions: Sequence[Composition], scales: EnergyScales
    ) -> None:
        self._lock = lock
        self._compositions = {c.substream: c for c in compositions}
        self._scales = scales
        self._points: dict[str, _Point] = {}
        self._cache: dict[str, tuple[tuple[Any, ...], PointEvaluation]] = {}

    # -- registration ---------------------------------------------------------------------------

    def state_point(
        self,
        point_id: str,
        inputs: StateInputs,
        spec: tuple[tuple[str, str], tuple[str, str]],
        methods: str,
        phases: PhasePolicy,
        outputs: OutputRequest,
        formulation: Literal["procedural", "smooth"] = "procedural",
    ) -> StatePointSymbols:
        """Register a point; its outputs' compiled ids. Raises `StatePointRefusedError`
        (`construct_unavailable`) for what SL-08 does not build, `ValueError` for a malformed
        request."""
        if point_id in self._points:
            raise ValueError(f"state point {point_id!r} is registered twice")
        composition = self._compositions[methods]
        provider = composition.provider
        components = provider.describe().components
        if len(inputs.n) != len(components):
            raise ValueError(f"{point_id}: {len(inputs.n)} amounts for {components}")
        names = [name for name, _ in spec]
        for name, kind in spec:
            if kind not in SPEC_KINDS.get(name, frozenset()):
                raise ValueError(f"{point_id}: {name} cannot carry the kind {kind!r}")
        form = SPECS.get(frozenset(names))
        if form is None or len(set(names)) != 2:
            raise _refusal(f"state_point_spec:{'/'.join(names)}", FACE_FOUNDATION)
        if formulation != "procedural":
            raise _refusal(f"state_point_formulation:{formulation}", FACE_FOUNDATION)
        description = provider.describe_method()
        phase_models = {model.phase for model in description.phase_models}
        if phases.mode != "fixed" or len(phases.candidates) != 1:
            raise _refusal("state_point_phases:discovery", DISCOVERY_FOUNDATION)
        (phase,) = phases.candidates
        if phase not in phase_models:
            raise ValueError(f"{point_id}: {composition.method} has no {phase} phase model")
        requested = tuple(outputs.mixture) + tuple(f"{phase}.{i}" for i in outputs.per_phase)
        unknown = [o for o in outputs.mixture if o not in MIXTURE_OUTPUTS] + [
            i for i in outputs.per_phase if i not in PHASE_OUTPUTS
        ]
        if unknown:
            raise ValueError(f"{point_id}: unknown outputs {unknown}")
        provided = provider.describe().properties
        for item in sorted(_items(requested, phase) | ({"s"} if form == "PS" else set())):
            if item not in provided:
                raise _refusal(f"property:{item}:{composition.method}", FACE_FOUNDATION)
        if form == "PS" or "s" in _items(requested, phase):
            self._entropy_admitted(composition, components)
        capabilities = provider.describe()
        identity = (
            composition.method,
            composition.version,
            capabilities.implementation_sha256,
            capabilities.data_sha256,
            capabilities.reference_convention,
        )
        point = _Point(
            point_id,
            composition,
            inputs,
            spec,
            form,
            phase,
            requested,
            self._masses(composition),
            (identity, spec, (phase,)),
        )
        self._points[point_id] = point
        block = self._block_id(composition)
        return StatePointSymbols(block, {name: f"{block}.{point_id}.{name}" for name in requested})

    def _entropy_admitted(self, composition: Composition, components: tuple[str, ...]) -> None:
        provider = composition.provider
        refused = provider.describe_method().entropy_refused
        for component in components:
            if component in refused:
                raise StatePointRefusedError(refused[component])

    def _masses(self, composition: Composition) -> tuple[float, ...]:
        """Each component record's `molar_mass` (kg/mol): ṁ and ĥ follow the record. An
        `identity` delegate's record carries the kernel's own M exactly (D2, ADR 0063 Amendment
        SL-09), so ĥ is the kernel's mass-specific value."""
        masses = []
        for _, sha in self._lock.components(composition.substream):
            constant = self._lock.record(sha).get("molar_mass")
            masses.append(float(constant["value"]) if isinstance(constant, Mapping) else math.nan)
        return tuple(masses)

    def _block_id(self, composition: Composition) -> str:
        return f"statepoints{list(self._compositions).index(composition.substream)}"

    # -- blocks ---------------------------------------------------------------------------------

    def blocks(self) -> tuple[MethodBlock, ...]:
        """One block per composed method with at least one point, in composition order."""
        found = []
        for composition in self._compositions.values():
            points = tuple(
                p for p in self._points.values() if p.composition.substream == composition.substream
            )
            if points:
                found.append(MethodBlock(self, self._block_id(composition), points))
        return tuple(found)

    def block_inputs(self) -> dict[str, tuple[str, ...]]:
        """`ProblemSpec.block_inputs` of `blocks()`: each block's feeding variable ids."""
        return {
            block.block_id: tuple(
                name for p in block.points for name in (*p.inputs.n, *p.inputs.spec)
            )
            for block in self.blocks()
        }

    # -- evaluation -----------------------------------------------------------------------------

    def point_scales(self, point_id: str) -> PointScales:
        """D6: the point's spec-row scale (ṁ s_ĥ for PH, ṁ c_ref for PS, s_T for TP, with ṁ the
        point's mass flow unit, 1 kg/s) and the ĥ step bound per K. Reads no ĥ, Ḣ or shift."""
        form = self._points[point_id].form
        row = {
            "PH": self._scales.enthalpy,
            "PS": self._scales.capacity_ref,
            "TP": self._scales.temperature,
        }[form]
        return PointScales(row, self._scales.capacity_ref)

    def evaluate(self, point_id: str, inputs: Sequence[float]) -> PointEvaluation:
        """The point at `inputs` (its amounts, then its two spec values), through the exact
        cache. Raises `DomainError` when the method or the solve refuses."""
        point = self._points[point_id]
        key = (*point.key_prefix, _bits(inputs))
        cached = self._cache.get(point_id)
        if cached is not None and cached[0] == key:
            return cached[1]
        evaluation = self._evaluate(point, tuple(inputs))
        self._cache[point_id] = (key, evaluation)
        return evaluation

    def _evaluate(self, point: _Point, inputs: tuple[float, ...]) -> PointEvaluation:
        provider = point.composition.provider
        components = provider.describe().components
        count = len(components)
        n = inputs[:count]
        spec = dict(zip((name for name, _ in point.spec), inputs[count:], strict=True))
        kinds = dict(point.spec)
        pressure = spec["P"]
        context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
        mass = 0.0
        for amount, molar_mass in zip(n, point.masses, strict=True):
            mass += molar_mass * amount
        if point.form == "TP":
            temperature, iterations, residual, scaled = spec["T"], 0, 0.0, 0.0
        else:
            name = "h" if point.form == "PH" else "s"
            target, _ = _target(kinds[name], spec[name], n, point.masses, mass)
            row_scale = mass * self.point_scales(point.point_id).row

            def residual_at(t: float) -> Sample | str:
                found = _state(provider, point.phase, n, t, pressure, (name,), context)
                if isinstance(found, str):
                    return found
                value, d_t, _, _ = _extensive(provider, name, found, n)
                return Sample(value - target, d_t)

            box = provider.describe().domain["T"]
            seed = (
                box[1]
                if point.phase == "VAPOR"
                else box[0]
                if point.phase == "LIQUID"
                else (0.5 * (box[0] + box[1]))
            )
            try:
                solved = solve_temperature(residual_at, seed, box)
            except PointSolveError as error:
                raise DomainError(f"{point.point_id}: {error}") from error
            temperature, iterations = solved.temperature, solved.iterations
            residual = solved.sample.residual
            scaled = residual / row_scale if row_scale > 0.0 else math.inf
        items = sorted(
            {"h"} | ({"s"} if point.form == "PS" else set()) | _items(point.outputs, point.phase)
        )
        found = _state(provider, point.phase, n, temperature, pressure, tuple(items), context)
        if isinstance(found, str):
            raise DomainError(f"{point.point_id}: {found}")
        partials = [
            _output(provider, output, point.phase, found, n, temperature)
            for output in point.outputs
        ]
        d_t = _sensitivities(point, provider, found, n, spec, kinds, mass)
        values = tuple(p[0] for p in partials)
        rows = tuple(_total(p, d_t, point.spec) for p in partials)
        return PointEvaluation(values, rows, temperature, iterations, residual, scaled)

    def entries_read(self, point_id: str) -> tuple[EntryRead, ...]:
        """D7 / ADR 0067 D6: the record entries the point reads (module docstring)."""
        point = self._points[point_id]
        composition = point.composition
        delegate = _delegate(composition)
        if delegate.rule == "identity":
            return ()
        support: set[str] = set()
        for model in composition.provider.describe_method().phase_models:
            if model.phase == point.phase:
                support.update(model.support)
        found: list[EntryRead] = []
        for component, sha in self._lock.components(composition.substream):
            if component not in support:
                continue
            for entry in self._lock.record(sha).get("entries", ()):
                phase = entry.get("phase")
                validity = {
                    variable: (float(bounds[0]), float(bounds[1]))
                    for variable, bounds in sorted(entry.get("validity", {}).items())
                }
                name = entry["property"] if phase is None else f"{entry['property']}:{phase}"
                found.append(EntryRead(component, name, sha, validity))
        return tuple(found)


class MethodBlock:
    """One composed method's `PropertyBlock`: the stacked inputs of its points, block-diagonal."""

    def __init__(self, model: MaterialModel, block_id: str, points: tuple[_Point, ...]) -> None:
        self._model = model
        self._block_id = block_id
        self.points = points
        self._input_ids = tuple(
            f"{p.point_id}.{name}"
            for p in points
            for name in (*(f"n[{i}]" for i in range(len(p.inputs.n))), *(s for s, _ in p.spec))
        )
        self._output_ids = tuple(f"{p.point_id}.{o}" for p in points for o in p.outputs)
        pattern: list[tuple[int, int]] = []
        row = column = 0
        self._offsets: list[tuple[int, int]] = []
        for p in points:
            width = len(p.inputs.n) + 2
            self._offsets.append((row, column))
            pattern.extend(
                (row + i, column + j) for i in range(len(p.outputs)) for j in range(width)
            )
            row += len(p.outputs)
            column += width
        self._pattern = tuple(pattern)

    @property
    def block_id(self) -> str:
        return self._block_id

    @property
    def input_ids(self) -> tuple[str, ...]:
        return self._input_ids

    @property
    def output_ids(self) -> tuple[str, ...]:
        return self._output_ids

    def jacobian_pattern(self) -> tuple[tuple[int, int], ...]:
        return self._pattern

    def _each(self, inputs: Sequence[float]) -> list[tuple[int, int, PointEvaluation]]:
        found = []
        for p, (row, column) in zip(self.points, self._offsets, strict=True):
            width = len(p.inputs.n) + 2
            found.append(
                (row, column, self._model.evaluate(p.point_id, inputs[column : column + width]))
            )
        return found

    def values(self, inputs: Sequence[float]) -> Sequence[float]:
        return [value for _, _, e in self._each(inputs) for value in e.values]

    def jacobian(self, inputs: Sequence[float]) -> Sequence[tuple[int, int, float]]:
        return [
            (row + i, column + j, value)
            for row, column, e in self._each(inputs)
            for i, line in enumerate(e.jacobian)
            for j, value in enumerate(line)
        ]


def _refusal(construct: str, foundation: str) -> StatePointRefusedError:
    return StatePointRefusedError(
        Coded("construct_unavailable", {"construct": construct, "foundation": foundation})
    )


def _delegate(composition: Composition) -> Delegate:
    from openflowsheet.methods.compose import _factory  # noqa: PLC0415 - import cycle
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    return _factory(default_registry().resolve("property_method", composition.method))


def _items(outputs: tuple[str, ...], phase: str) -> set[str]:
    items: set[str] = set()
    for output in outputs:
        if output == "enthalpy_flow":
            items.add("h")
        elif output == "entropy_flow":
            items.add("s")
        elif output.startswith(f"{phase}."):
            items.add(output.split(".", 1)[1])
    return items


def _state(
    provider: ComposedProvider,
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


def _extensive(
    provider: ComposedProvider, item: str, result: Any, n: tuple[float, ...]
) -> _Partials:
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


def _output(
    provider: ComposedProvider,
    output: str,
    phase: str,
    result: Any,
    n: tuple[float, ...],
    temperature: float,
) -> _Partials:
    zeros = tuple(0.0 for _ in n)
    if output == "T":
        return temperature, 1.0, 0.0, zeros
    if output in ("enthalpy_flow", "entropy_flow"):
        return _extensive(provider, "h" if output == "enthalpy_flow" else "s", result, n)
    item = output.split(".", 1)[1]
    if item in ("h", "s"):
        value, d_t, d_p, d_n = _extensive(provider, item, result, n)
        total = 0.0
        for amount in n:
            total += amount
        return (
            value / total,
            d_t / total,
            d_p / total,
            tuple((d - value / total) / total for d in d_n),
        )
    d = result.derivatives[item]
    return (
        result.values[item],
        d["T"],
        d["P"],
        tuple(d[f"n_{c}"] for c in provider.describe().components),
    )


def _target(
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


def _sensitivities(
    point: _Point,
    provider: ComposedProvider,
    result: Any,
    n: tuple[float, ...],
    spec: Mapping[str, float],
    kinds: Mapping[str, str],
    mass: float,
) -> tuple[tuple[float, ...], float, float]:
    """dT/dn_c, dT/d(spec value), dT/dP at the converged point (IFT); TP: 0, 1 (for T), 0."""
    if point.form == "TP":
        return tuple(0.0 for _ in n), 1.0, 0.0
    name = "h" if point.form == "PH" else "s"
    _, f_t, f_p, f_n = _extensive(provider, name, result, n)
    _, target_n = _target(kinds[name], spec[name], n, point.masses, mass)
    kind = kinds[name]
    d_value = mass if kind.startswith("specific") else sum(n) if kind.startswith("molar") else 1.0
    return (
        tuple((t - f) / f_t for t, f in zip(target_n, f_n, strict=True)),
        d_value / f_t,
        -f_p / f_t,
    )


def _total(
    partials: _Partials,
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
