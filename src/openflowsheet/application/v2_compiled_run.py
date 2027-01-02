"""The internal v2-compiled run route (LINE07-slice SL-17, F6-S3; D-S2, D-S6).

`run_v2_compiled(revision, store, policy)` compiles a v2 revision of `std.*` units
(`units_v2.compile`), solves it as one equation-oriented block through `phase/contract.py`
(D-S2) and grades it with `verify/v2_certificate.py` (D-S6's eight checks on the existing
`SolutionCertificate` and `grade()`), returning the certificate, the `solution-state-v2` document
and the R0 artifacts `run/identity.py`'s v2 projection reads. The route is reachable from tests only
until SL-18 opens it publicly (D-S5); the record store and the policy are arguments (F6 ruling
S3-1).

**Inputs from the revision and the lock.** The data lock is built from the revision's component
records and parameter sets and its default property method, bound on every substream of its
connection definitions (ADR 0061 D10); the material model is one fresh composition of that method
on the lock (ADR 0063 D8) under the revision's convention. Units are the slice's `std.feed`,
`std.turbine` and `std.sink`, each built by its descriptor's factory (`registry.factory`, ADR 0060
D7, at the instance's version) from its instance's parameters (in SI by ADR 0016 D5's reader);
a model with no factory is refused `construct_unavailable(v2_unit:<model>, F6-WO5)`.

**Policy.** Column and row nominals are the policy's kind nominals (`scales`), the row tolerance
of a kind is the policy's a + r·s (`residual_tolerances`, K04's rule), and D6's energy constants
are the policy's `energy_check` (F6 ruling S3-3). Code supplies none of them: a kind the problem
needs that the policy does not carry is refused (`PolicyScalesError`), never defaulted. The
registered policy of the route is `F6_COMPILED_V1` (`F6-compiled-v1`; SL-18a): a v2 root of T05b
spec §6.6's register, constructed once in `orchestrator/compiled_policy.py` (F6 decisions S18a-5 to
S18a-7; moved there by SL-18d, DECISION F8-SL18d-1).

**Start.** Upstream propagation (each unit's manifest `initialization`): a feed outlet's amounts
are the fixed specifications on them, its ĥ the feed point's at (t_spec, p_spec); a turbine's
outlet is its inlet at P = p_spec; a unit whose every outlet port is D8 `copy_inlet` (`std.valve`,
`std.splitter`) seeds each connection on that port with its inlet port's first connection's state
(amounts, ĥ, P; DECISION F6-W5b1c-6); a unit whose one outlet is D8 `unit_code` (`std.mixer`,
`std.heater`) seeds it from its own `reseed` at the start (`_unit_code_start`; finding F6-W5b1-F5,
DECISION F6-W5b6b-1), a heater in the T mode at the specification's X* instead (`_heater_start`);
`std.component_separator`'s two outlets from its split rows and its reactivation rule
(`_separator_start`, DECISION W3-WO3b-1); `std.conversion_reactor`'s outlet from its rows at
ξ = X·n_I,key/(−ν_key), P = p_spec and ĥ its T mode's target (`_reactor_start`; W3-cycle-start
W4-F3, DECISION W3-WO6b-2); the units at chemical equilibrium from their own point
(`v2_reactor_start`); any other unit's outlets are unseeded,
so a unit downstream of one never starts (`initializer:cycle`). Owned variables are the units'
`initialize` seeds, any other owned variable (W) 0.0. A feed whose outlet is exactly dormant opens
its point dormant (sheet C4, ADR 0065 D6: not evaluated, outputs labels; DECISION F6-W4b3a-2) and
seeds the outlet's ĥ with the label `+0.0` (D7's `zero`: a feed has no inlet). A material connection
with a non-empty `initialization_hint` is a declared tear (W3-cycle-start W4-D1): its state is set
from the hint before propagation and never overwritten (its source unit still runs its start, and
only that outlet state is discarded). The hint's keys are the connection's rendered variable ids,
each carried amount's (omitted: `+0.0`), `<connection>~T` and `<connection>~P` (required), read in
SI; the seed is (n, ĥ, P), ĥ = Ḣ(T, P, n)/ṁ of a TP point on the material model's `detached()`
sibling (ADR 0065 D8's Q1.R6 (2) mechanism), or the label `+0.0` with no point when every amount is
zero (W4-D2). The tear is a start only: the solve stays one EO block (D-S2). A hint on a reachable
connection overrides propagation there too (finding W4-F8). A cycle with no declared tear is refused
`initializer:cycle`; a revision without a hint starts byte-identically (W4-D4). A first solve
that fails with an outcome of `v2_repropagation.RETRY` is answered: the start is repeated on
a fresh problem with each tear at the outlet state the first pass discarded, and solved again; the
second result is used only when it converged (`repropagated`; D08-SCALE §5.1). In that pass each
`std.cstr` starts at the end of its own start-up, without a tear too (X13-spec 3.2). Where the
second start gave no converged result either, a flowsheet with a tear gets a third, from empty
tears (X13-rulings 12; ADR 0065 Amendment 15): such a pass in which `std.splitter` gives each
branch its part of the inlet's amounts (`parted_states`; X13-rulings 14). A derived
specification's X input `<S>~x[X]` (sheet C3) starts at the specification's value (DECISIONs
W3-WO13-1 and X09-WO3b-2, the same start); its XP point's D2 spec is `CompiledUnitsV2.derived`'s. A
routed drum whose ĥ is pinned by a derived specification starts at that specification's state: ĥ_D
from the XP point at (n_D, X*, P_D) on the detached sibling, Q from the drum's energy balance
(W3-round1-rulings §8, R1-1); any other drum starts as before. A state point the material model
refuses at an opening (`StatePointRefusedError`) is the run's typed refusal (`V2RunRefusedError`),
as one refused at compile. A `DomainError` out of a unit's own start (`_own_start`: `_STARTS`, a
routed drum) ends the run as the contract's first opening does: `EVALUATION_ERROR`, no attempt,
the message `start: <instance>: <error>`, x the start's state so far (0.0 where it did not reach),
certified (DECISION W3-RV3-1).

**The no-read rule per opening** (ADR 0065 D6, Q5.R7; F6-W4b3a). The raw-read sets are the
compiler's; the opening's inactive set is every candidate family an `equilibrium` point's opened
signature does not hold, and every slot of a point its opening found dormant. At the first
`pattern()` or `residual()` after an opening (the points' signatures, their dormancy or the
swapped rows changed), each declared row not swapped by a present form that raw-reads an inactive
slot is refused `inactive_phase_read(<row>, <phase>)`: `V2RunRefusedError`, out of the contract,
as `open_forms`' refusal (DECISION F6-W4b3a-4). A derived probe of a dormant stream is
refused so too (sheet §4.9; `v2_controllers.Loops.dormant_reads`).

**Zero-flow forms** (ADR 0065 D7; F6-W4b1). The spec holds the declared rows only (its
`model_version` never moves); `V2Problem` applies the swap of the forms the contract opens
`present` (`open_forms`): each swapped row's residual and Jacobian row are replaced in place by its
label row's (`units_v2.forms.LabelRow`: `+1` at the outlet's field, `-1` at the first inlet's),
under the label row's id, kind, nominal and tolerance (the policy's, for the target's kind; a kind
it does not carry is refused `PolicyScalesError` when the form opens). `swapped_rows` gives the
closure's ADR 0012 D4 (c) test its values.

**Routed outlets** (ADR 0065 D9; F6-W4b2b). A routed point's coordinate is `phase_routing` per
unit instance (`units_v2.compile.RoutedPoint`). `phase_routing(instance, x)` routes the point's
flash at x (`MaterialModel.discover`; `routing.route` over each phase's id, family, character, q
and mass density 1/v); `open_routing` installs the assignment. Each framework row
`<instance>.route_<port>_<k>` is then replaced in place, as a swapped row is, by
`port_k - sum_{p in port} n_p,k` (summed from +0.0 in the port's routing order, as
`routing.port_amounts`), its Jacobian row `+1` at the port's amount and `-dn_p,k/d(inputs)` at
the point's input variables, both from the point evaluation's per-slot amounts
(`PointEvaluation.phase_amounts`, an internal channel: no output name, DECISION F6-W4b2b-2). The
row keeps its id, kind, nominal and tolerance. A port with no phase is `port_k - 0.0`: dormant,
the unit's zero-flow forms apply. A phase of the assignment the point's opened set does not hold
raises `DomainError`. A unit's routed enthalpy rows (`routed_enthalpy_rows`, port -> its local
row; std.flash's `FLS-h:<port>`, DECISION F6-W5b4a-2) are declared `ṁ_port ĥ_port`; unless a
form swaps them, the opened assignment's `sum_{p in port} n_p h_p` (summed from +0.0 in routing
order, the point's per-phase `n` and `h` outputs) is subtracted from the declared value and its
Jacobian row `-(h_p dn_p + n_p dh_p)` at the point's inputs added to the declared row's.

**The trial path** (W3 rulings §15.3, §15.4; W3-D4-1). A problem whose material connection graph
(units as nodes, each connection an edge from the unit it leaves to the unit it enters) has a
directed cycle gives the Newton core a `trial_map`: each mass-specific enthalpy with a mass
carrier moves along its enthalpy flow, ĥ_t = (ṁ0 ĥ0 + α (ṁ0 δĥ + ĥ0 δṁ)) / ṁ_t, and each
`settle` pair with a source is then copied exactly (`enthalpy_flow_trial`). A connection's `h`
is carried by that connection's amounts, a point's owned `h` input (`D~x[h]`) by that point's
amounts; masses as `_mass`. Every acyclic problem has `trial_map = None`, the trial unchanged.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field, replace
from functools import partial
from types import MappingProxyType
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import scipy.sparse as sp

from openflowsheet.application.confinement import adsorbed_refusals
from openflowsheet.application.plugin_identity import misdeclared
from openflowsheet.application.revision_context import revision_context
from openflowsheet.application.v2_controllers import (
    Loops,
    RegimeRow,
    controller_refusals,
    loop_refusals,
    regime_notices,
    saturated_rows,
    setpoint_target,
    signal_ports,
    sink_start,
)
from openflowsheet.application.v2_dynamic_units import DynamicUnit, inlets_by_side, layout_refusal
from openflowsheet.application.v2_external import (
    ExternalRun,
    convention_refusals,
    distinct,
    external_builder,
    external_sessions,
    external_start,
    for_verifier,
    is_external,
    open_balance,
    opened_units,
    with_balances,
)
from openflowsheet.application.v2_fresh_compile import (
    connection_documents,
    fresh_record,
    pinned_record,
    unsunk,
)
from openflowsheet.application.v2_instances import (
    bound_reactions,
    carried_refusals,
    conserved_terms,
    heat_intervals,
    kinetic_terms,
    node_count,
    parameter_refusals,
    parameter_value,
    plug_path,
    reaction_heat_notices,
    reaction_terms,
    referenced_rates,
    referenced_reactions,
    references_refusals,
    unit_ports,
)
from openflowsheet.application.v2_method_sets import (
    admit_boundaries,
    boundary_jumps,
    boundary_keys,
    distinct_methods,
    lock_rows,
    resolve_overrides,
)
from openflowsheet.application.v2_plug_flow_start import plug_flow_start
from openflowsheet.application.v2_reactor_start import (
    TankInlet,
    equilibrium_start,
    settled_extents,
    start_extents,
)
from openflowsheet.application.v2_repropagation import (
    CSTR,
    SPLITTER,
    Composed,
    StartSource,
    after_refusal,
    merged,
    parted_states,
    repropagated,
    start_source,
)
from openflowsheet.application.v2_row_tolerance import tolerance_refusals
from openflowsheet.application.v2_run_report import (
    _evidence_points,
    _label_scales,
    _nominal,
    _phase_report,
    _tolerance,
    resting_reactions,
    solve_notices,
)
from openflowsheet.application.v2_start_order import next_start
from openflowsheet.application.v2_tear_seeds import TearSeed, hint_seeds
from openflowsheet.application.v2_templates import flattened
from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compile.spec import BlockFailedError, DomainError
from openflowsheet.compile.structure_v2 import configuration_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.boundary import (
    BoundaryRefusedError,
    BoundaryReport,
    method_boundaries,
)
from openflowsheet.material.definitions import definition_sha256
from openflowsheet.material.layout import (
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    MaterialLayout,
    draft_connection,
)
from openflowsheet.material.model import (
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.phase_id import render_phase_set
from openflowsheet.material.scales import EnergyScales, energy_scales
from openflowsheet.material.state import EvaluationState, StreamState
from openflowsheet.methods.compose import ComposedProvider, CompositionRefusedError
from openflowsheet.methods.description import MethodDescription
from openflowsheet.methods.lock_view import DataLock
from openflowsheet.methods.native import NativeProvider, compose_method
from openflowsheet.models.lifted_tolerance import KIND_TOLERANCE
from openflowsheet.numerics.newton import TrialMap
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import Counters, SolvePolicy, Trace
from openflowsheet.phase.contract import (
    CONTROLLER_REGIME,
    PHASE_ROUTING,
    PHASE_SET,
    ZERO_FLOW_FORM,
    ContractResult,
    solve,
)
from openflowsheet.phase.labels import label
from openflowsheet.phase.reuse import EXACT_REUSE
from openflowsheet.phase.types import EquilibriumResult
from openflowsheet.records.lock import (
    build_lock,
    data_lock_sha256,
    implementation_sha256,
)
from openflowsheet.records.stack import StoreStack
from openflowsheet.registry import FactoryRefusedError, Registry, default_registry
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2 import RevisionV2, parse
from openflowsheet.revision_v2.definitions import used_definitions
from openflowsheet.run.solution_state import document_v2
from openflowsheet.thermo import (
    FlashRequest,
    FlashResult,
    PropertyCapabilities,
    PropertyRequest,
    PropertyResult,
)
from openflowsheet.thermo.cache import ExactPropertyCache
from openflowsheet.units import normalize_zero
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.units_v2 import reactivation
from openflowsheet.units_v2.binding import (
    admit,
    energy_connections,
    record_component_facts,
    signal_models,
    signal_rows,
    specification_rows,
    v2_units,
)
from openflowsheet.units_v2.compile import (
    CompiledUnitsV2,
    CompileRefusedError,
    PointOpening,
    RoutedPoint,
    UnitToCompile,
    compile_units,
    material_spec,
    stream_methods,
    unit_methods,
)
from openflowsheet.units_v2.compile import point_id as v2_point
from openflowsheet.units_v2.controller import Reading
from openflowsheet.units_v2.energy import (
    EnergyConnection,
    connected,
    connection_values,
    port_reads,
    port_values,
)
from openflowsheet.units_v2.external_unit import ExternalUnit
from openflowsheet.units_v2.points import opening_refusals
from openflowsheet.units_v2.rates import is_kinetic, single_phase_refusals
from openflowsheet.units_v2.routing import Assignment, Phase, Routed, route
from openflowsheet.units_v2.signals import SignalRow, signal_variable_id
from openflowsheet.units_v2.templates import TemplateRefusedError
from openflowsheet.units_v2.types import (
    BoundConnection,
    ContributionV2,
    Mode,
    OpeningView,
    ParameterValue,
    RawRead,
    SpecificationRow,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
)
from openflowsheet.verify.phase_report import (
    PhaseReport,
)
from openflowsheet.verify.v2_certificate import (
    Certified,
    FreshCompile,
    StreamSlots,
    UnitTerms,
    V2Evidence,
    certify,
)
from openflowsheet.verify.v2_sink import Pin
from openflowsheet.verify.verdict import CheckPolicy

__all__ = [
    "V2Compilation",
    "V2CompiledRun",
    "V2RunRefusedError",
    "bound_reactions",
    "compile_v2",
    "converged_states",
    "evidence_at",
    "parameter_refusals",
    "parameter_value",
    "referenced_reactions",
    "references_refusals",
    "run_v2_compiled",
]

_WORK_ROLES: Final = frozenset({"work"})
_DUTY_ROLES: Final = frozenset({"duty"})


class V2RunRefusedError(ValueError):
    """A revision the route does not run: its typed refusals, sorted."""

    def __init__(self, refusals: Sequence[Coded]) -> None:
        self.refusals = tuple(refusals)
        super().__init__(", ".join(f"{c.code}({c.params})" for c in self.refusals))


class _StartFailedError(DomainError):
    """A `DomainError` out of a unit's own start (`_own_start`; DECISION W3-RV3-1): the unit
    instance, the start's state where it stopped (`_filled`), and the error's text."""

    def __init__(self, instance: str, x: npt.NDArray[np.float64], error: DomainError) -> None:
        self.instance, self.x = instance, x
        super().__init__(f"start: {instance}: {error}")


class _StartBlockedError(BlockFailedError):
    """A `BlockFailedError` out of an external unit's start, with the start's state so far.
    No `DomainError`: a later start must not go on after it."""

    def __init__(self, x: npt.NDArray[np.float64], error: BlockFailedError) -> None:
        self.x = x
        super().__init__(error.coded, str(error))


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


# -- the lock and the material model --

#: PERF-5 (PERF-plan §5 P1-6, codex PERF-5a-RES): the delegating methods whose answers go through
#: the exact property cache. PERF-5b-1 (PERF-R finding 2, codex PERF-R-RES A): IAPWS-95 only, the
#: one method with a measured net saving (FB-04); the key costs about 70 us a call, so
#: `composed.pr-c1-v1` breaks even near 80 % hits and `composed.wilson-ig-v2` loses even on a hit.
#: Not `composed.coolprop-heos-v1` (its `AbstractState` carries state between calls, OQ-6) and no
#: native method.
_CACHED_METHODS: Final[frozenset[str]] = frozenset({"composed.iapws95-v1"})


class _CachedComposition(ComposedProvider):
    """A composed provider whose answers come through its own exact property cache (P1-6).

    A `ComposedProvider` still, so `delegated_face.py`'s type dispatch holds; `describe()` and
    `describe_method()` are the composed provider's, unchanged. `evaluate_phase` and `flash` go
    through one `ExactPropertyCache` per instance, so the solver's composition and each verifier
    fresh composition hold their own (I2). It stores `ok` results only (I5) and keeps them private
    (I6). `ComposedProvider.__init__` is deliberately not called: every public method is
    forwarded, and the composed provider's private fields stay its own.
    """

    def __init__(self, composed: ComposedProvider) -> None:
        self._composed = composed
        self._cache = ExactPropertyCache(composed, ok_only=True, isolate=True)

    def describe(self) -> PropertyCapabilities:
        return self._composed.describe()

    def describe_method(self) -> MethodDescription:
        return self._composed.describe_method()

    # A request with a negative zero among its numbers is answered uncached (PERF-R finding 1,
    # I1): the key encodes -0.0 as +0.0 (ADR 0001 D1.5), so such a request is neither looked up
    # nor stored.

    def evaluate_phase(
        self, request: PropertyRequest, context: EvaluationContext
    ) -> PropertyResult:
        if _negative_zero(request.state):
            return self._composed.evaluate_phase(request, context)
        return self._cache.evaluate_phase(request, context)

    def flash(self, request: FlashRequest, context: EvaluationContext) -> FlashResult:
        if _negative_zero(request.state):
            return self._composed.flash(request, context)
        return self._cache.flash(request, context)


def _negative_zero(state: StreamState | EvaluationState) -> bool:
    """Does any number the P1-6 key encodes (`thermo/cache.py` `_state_document`: n, T, P and
    every attribute value; the rest of the key is strings) carry a negative zero?"""
    values = (
        *state.n,
        state.temperature,
        state.pressure,
        *(value for _, found in getattr(state, "attributes", ()) for value in found),
    )
    return any(value == 0.0 and math.copysign(1.0, value) < 0.0 for value in values)


@dataclass(frozen=True)
class _Material:
    lock: DataLock
    descriptor: Any
    substreams: Mapping[str, tuple[str, ...]]
    convention: str | None
    scales: EnergyScales
    #: F4-BND §4.2: instance id -> its override's method (`v2_method_sets.resolve_overrides`).
    overrides: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def fresh(self) -> tuple[MaterialModel, ComposedProvider | NativeProvider]:
        """Fresh compositions on the lock (ADR 0063 D8) and a material model over them: for the
        one substream, the default's then each distinct override's (`distinct_methods`), each
        keyed by its method set's digest (F4-BND D3), each through `compose_method` (a
        delegating method by `compose`, unchanged; a native one by `compose_native`, F4-WO5c).
        A delegating method of `_CACHED_METHODS` is wrapped in its own `_CachedComposition`
        (PERF-5), unless `exact_reuse_disabled()` holds (PERF-R finding 3): the switch is read
        once per composition, so its store is built or skipped as a whole. The second element is
        the default's provider."""
        (substream,) = self.substreams  # the slice: one substream (F5-WO2 widens it)
        compositions = [
            self._composition(substream, d)
            for d in (self.descriptor, *distinct_methods(self.overrides))
        ]
        return MaterialModel(self.lock, compositions, self.scales), compositions[0].provider

    def _composition(self, substream: str, descriptor: Any) -> Composition:
        provider = compose_method(descriptor, self.lock, substream, convention=self.convention)
        if (
            isinstance(provider, ComposedProvider)
            and descriptor.id in _CACHED_METHODS
            and EXACT_REUSE.get()
        ):
            provider = _CachedComposition(provider)
        digest = implementation_sha256(descriptor)
        return Composition(substream, descriptor.id, descriptor.version, provider, digest)

    def method_of(self, instance: str) -> Any:
        """The registered method `instance` is evaluated by: its override's, else the default."""
        return self.overrides.get(instance, self.descriptor)

    def method_set_sha256_of(self, instance: str) -> str:
        """DECISION S3-5: a side's `method_sets` entry is its method's `implementation_sha256`
        (ADR 0061 D10's lock row; ADR 0063 D5 names no other digest of a one-method set)."""
        return implementation_sha256(self.method_of(instance))


def _material(revision: RevisionV2, store: StoreStack, scales: EnergyScales) -> _Material:
    document = revision.document
    registry = default_registry()
    descriptor = registry.resolve("property_method", document["property_methods"]["default"])
    overrides = resolve_overrides(document, registry, descriptor)
    members: dict[str, tuple[str, ...]] = {}
    for definition in used_definitions(document):
        for substream in definition.get("substreams", ()):
            members.setdefault(substream["id"], tuple(substream["components"]))
    components = [(c["id"], c["record"]) for c in document["component_set"]["components"]]
    rows = lock_rows(members, descriptor, overrides)
    lock = build_lock(components, document["component_set"]["parameter_sets"], rows, {}, store)
    return _Material(
        DataLock.resolved(lock, store.record, members),
        descriptor,
        members,
        document.get("convention"),
        scales,
        MappingProxyType(overrides),
    )


# -- the units and the compile --


@dataclass(frozen=True)
class _Topology:
    layouts: Mapping[str, ConnectionLayout]
    units: tuple[UnitToCompile, ...]
    terms: tuple[UnitTerms, ...]
    forms: Mapping[tuple[str, str], ZeroFlowFormInstance]
    kinds: Mapping[str, str]
    specifications: tuple[SpecificationRow, ...]
    #: Declared tears by connection (W4-D1); empty for a revision without a non-empty hint.
    seeds: Mapping[str, TearSeed] = field(default_factory=dict)
    #: ADR 0065 D10's signal connections from a probe (`units_v2.signals`), in document order.
    signals: tuple[SignalRow, ...] = ()
    #: Its energy connections (`units_v2.energy`), in document order.
    energies: tuple[EnergyConnection, ...] = ()
    #: By connection, its producer side's `state_point` key (F4-BND §4.4, `stream_methods`).
    stream_methods: Mapping[str, str] = field(default_factory=dict)
    #: ADR 0063 D5's method boundaries, first-seen order (F4-BND §4.5, `method_boundaries`).
    boundaries: tuple[str, ...] = ()

    def stream_key(self, layout: ConnectionLayout) -> str:
        """`layout`'s producer key; a connection no unit produces keeps the bare key of its
        first substream (one composition only: `MaterialModel.composition` rule 2)."""
        return self.stream_methods.get(layout.connection, layout.substreams[0].substream)


def _builder(
    registry: Registry, model_id: str, version: str, mode: Mode = "steady"
) -> Callable[[Mapping[str, ParameterValue]], Any] | Coded:
    """The unit's D7 factory, version-exact through the registry (recorded in the run's usage,
    ADR 0060 D8; LINE07 SL-18-R §5.1), or its refusal (DECISION F8-SL18c-2): no factory is
    `construct_unavailable(v2_unit:<model>, F6-WO5)`; any other factory refusal is its own. A
    model or version the registry does not hold is unreachable here: F2 refuses it before a run
    (`admit` skips it, DECISION F8-SL18b-6), so it raises `AssertionError`, kept under `-O`
    (review F6F8-slice ruling 6, SL18c-2). Before the factory (ADR 0065 D14, D18; E-F6-13,
    DECISION F6-W5b6b-3): a `cape_open` unit is `construct_unavailable(cape_open, X15)`, a unit
    whose manifest `modes` lacks the run's `mode` (a `cosimulation` unit's are `[dynamic]`)
    `mode_unsupported(<mode>)`: the route's runs are steady, a dynamic document's binder
    (`v2_dynamic`) asks for each instance's own mode."""
    try:
        entry = registry.resolve("unit_model", model_id, version)
        manifest = entry.document["payload"]
        if manifest["execution"]["class"] == "cape_open":
            return _unavailable("cape_open", "X15")
        if mode not in manifest["modes"]:
            return Coded("mode_unsupported", {"mode": mode})
        if is_external(entry):
            return external_builder(registry, entry)
        found = registry.factory("unit_model", model_id, version)
    except (KeyError, ValueError) as unheld:
        raise AssertionError(
            f"{model_id} {version}: not in the registry; F2 refuses it before a run"
        ) from unheld
    except FactoryRefusedError as refused:
        if refused.reason.code == "factory_unavailable":
            return _unavailable(f"v2_unit:{model_id}", "F6-WO5")
        return refused.reason
    assert callable(found), (model_id, version)
    return found


def _derived_kinds(specifications: Sequence[SpecificationRow]) -> dict[str, str]:
    """Each derived specification's X input `<S>~x[X]` (sheet C3) -> X's kind."""
    return {s.target: s.kind for s in specifications if s.derived is not None}


def _exact_columns(specifications: Sequence[SpecificationRow]) -> frozenset[str]:
    """W3 rulings §22.5 (S4-a′): each derived `vapor_fraction` specification's X input
    `<S>~x[vapor_fraction]`, whose βP edge accepts only its β bitwise (K03 §5.3 (e))."""
    return frozenset(
        s.target
        for s in specifications
        if s.derived is not None and s.derived[0] == "vapor_fraction"
    )


def _derived_values(specifications: Sequence[SpecificationRow]) -> dict[str, float]:
    """Each derived specification's X input `<S>~x[X]` (sheet C3) -> its specified value."""
    return {s.target: s.value for s in specifications if s.derived is not None}


def _layouts(
    revision: RevisionV2, registry: Registry, facts: MaterialFacts
) -> dict[str, ConnectionLayout]:
    """`_topology`'s connection layouts: each material definition's `definition_sha256`
    through its template, then each material connection drafted against the facts (a signal's
    `<c>~s` is the compiler's, `units_v2.signals`)."""
    document = revision.document
    material = {c["id"] for c in document["connections"] if c["kind"] == "material"}
    shas = {}
    for definition in document["materials"]["definitions"]:
        template = registry.resolve("connection_definition", definition["template"])
        instance = {k: v for k, v in definition.items() if k != "id"}
        shas[definition["id"]] = definition_sha256(
            instance, template.version, template.descriptor_sha256
        )
    return {
        given.connection: draft_connection(given, facts)
        for given in revision.connection_inputs(shas)
        if given.connection in material
    }


@dataclass(frozen=True, slots=True)
class _Building:
    """`_topology`'s state over its instance loop (built once per call): the inputs it reads
    and the accumulators `_instance_terms` appends to, in document order."""

    document: Mapping[str, Any]
    registry: Registry
    layouts: Mapping[str, ConnectionLayout]
    carried: Mapping[str, tuple[str, ...]]
    material: _Material
    multicomponent: bool
    multicomponent_refusal: Coded
    refusals: list[Coded]
    units: list[UnitToCompile]
    terms: list[UnitTerms]
    forms: dict[tuple[str, str], ZeroFlowFormInstance]
    kinds: dict[str, str]
    energies: tuple[EnergyConnection, ...] = ()
    #: The instances bound in dynamic mode (`v2_dynamic`); none on the steady route.
    dynamic: frozenset[str] = frozenset()

    def mode(self, instance: str) -> Mode:
        return "dynamic" if instance in self.dynamic else "steady"


def _instance_builder(
    registry: Registry, instance: Mapping[str, Any], mode: Mode
) -> Callable[..., Any] | Coded:
    """`_builder` of an instance: `mode_unsupported` names it (ADR 0066 A-3b)."""
    found = _builder(registry, instance["model"]["id"], instance["model"]["version"], mode)
    if isinstance(found, Coded) and found.code == "mode_unsupported":
        return Coded(found.code, {**found.params, "instance": instance["id"]})
    return found


def _instance_terms(building: _Building, instance: Mapping[str, Any]) -> None:
    """One document instance of `_topology`: its refusals appended to `building.refusals`, or
    its unit, kinds, forms and terms appended to the accumulators."""
    document, registry, layouts = building.document, building.registry, building.layouts
    refusals, units, terms = building.refusals, building.units, building.terms
    forms, kinds = building.forms, building.kinds
    model_id = instance["model"]["id"]
    mode = building.mode(instance["id"])
    builder = _instance_builder(registry, instance, mode)
    if isinstance(builder, Coded):
        refusals.append(builder)
        return
    registered = registry.resolve("unit_model", model_id, instance["model"]["version"])
    payload = registered.document["payload"]
    reactions = referenced_reactions(document, instance)
    ports, inlets, outlets = unit_ports(document, instance["id"], layouts)
    streams = [layouts[c] for c in inlets + outlets]
    invalid, order = _instance_refusals(document, instance, payload, reactions, streams)
    if invalid:
        refusals.extend(r for r in invalid if r not in refusals)
        return
    declared = {p["name"]: p["quantity_kind"] for p in payload.get("parameters") or ()}
    parameters = {
        n: _in_order(parameter_value(n, e, declared.get(n)), order)
        for n, e in instance["parameters"].items()
    }
    unit = builder(parameters)
    if mode == "dynamic":
        unit = DynamicUnit(unit, payload)
    signals = signal_ports(document, instance["id"])
    binding = _unit_binding(building, instance, ports, reactions, order)
    binding = replace(binding, ports={**binding.ports, **signals.bound})
    wiring = WiringV2(
        {p: tuple(found) for p, found in ports.items()}, signals.variables, signals.kinds
    )
    declaration = unit.declare(binding)
    refusals.extend(misdeclared(registered, declaration))
    # a connected energy port owns no variable (L07-SPEC1 S1-R2)
    contribution = connected(
        unit.contribute(declaration, wiring, None, mode),
        port_reads(building.energies, instance["id"]),
    )
    misfit = layout_refusal(instance["id"], contribution, inlets_by_side(payload, ports))
    if misfit is not None:
        refusals.append(misfit)
        return
    if _unserved(building, declaration, contribution):
        return
    units.append(UnitToCompile(unit, binding, wiring, tuple(inlets), tuple(outlets)))
    owned = contribution.owned_variables
    kinds.update((v.vid, v.quantity_kind) for v in owned)
    forms.update(((instance["id"], f.id), f) for f in contribution.forms)
    nodes = node_count(payload, parameters)
    terms.append(
        UnitTerms(
            instance["id"],
            model_id,
            tuple(inlets),
            tuple(outlets),
            tuple(v.vid for v in owned if v.role in _WORK_ROLES),
            tuple(v.vid for v in owned if v.role in _DUTY_ROLES),
            {n: v for n, v in parameters.items() if isinstance(v, float)},
            reaction_terms(instance["id"], reactions, nodes),
            choices={n: v for n, v in parameters.items() if isinstance(v, str)},
            heat_ports=heat_intervals(instance["id"], payload, ports),
            conserved=conserved_terms(payload, reactions),
            rates=kinetic_terms(
                payload,
                instance["id"],
                reactions,
                referenced_rates(document, instance, order),
                nodes,
            ),
            path=plug_path(instance["id"], reactions, nodes, parameters),
        )
    )


def _topology(
    revision: RevisionV2,
    material: _Material,
    registry: Registry | None = None,
    dynamic: frozenset[str] = frozenset(),
) -> _Topology:
    """The units, layouts and rows of `revision`; the instances of `dynamic` are bound in dynamic
    mode (`v2_dynamic`), none on the steady route."""
    document = revision.document
    facts = _facts(revision, material.lock)
    registry = registry or default_registry()
    layouts = _layouts(revision, registry, facts)
    # At C > 1 a routed outlet whose contribution does not route it (no per-phase amounts the
    # point serves) stays refused typed (DECISION F8-SL18e-7); an unrouted unit builds one row
    # per carried amount, named by its binding's carried index (F5-WO2b Q5), and runs (F6-W5b1c,
    # finding F6-W5b1-F5; DECISION F6-W5b1c-5), and so does a routed one whose point serves its
    # ports (`std.flash`, F6-W5b4a).
    carried = {c: carried_index(layout) for c, layout in layouts.items()}
    multicomponent = any(len(_carried(layout)) > 1 for layout in layouts.values())
    multicomponent_refusal = _unavailable("flash:multicomponent", "F5-WO2")
    refusals: list[Coded] = []
    units: list[UnitToCompile] = []
    terms: list[UnitTerms] = []
    forms: dict[tuple[str, str], ZeroFlowFormInstance] = {}
    kinds = {c.variable_id(s): s.quantity_kind for c in layouts.values() for s in c.slots}
    energies = energy_connections(document, registry)
    building = _Building(
        document,
        registry,
        layouts,
        carried,
        material,
        multicomponent,
        multicomponent_refusal,
        refusals,
        units,
        terms,
        forms,
        kinds,
        energies,
        dynamic,
    )
    kinds.update((e.variable, e.kind) for e in energies)
    for instance in document["instances"]:
        _instance_terms(building, instance)
    specifications, refused = specification_rows(revision)
    refusals.extend(refused)
    # a derived specification's X input `<S>~x[X]`: the compiler adds it with X's kind (sheet C3,
    # `units_v2.compile`; an instance owning it is the compiler's refusal)
    kinds.update(_derived_kinds(specifications))
    signals, refused = signal_rows(revision, signal_models(v2_units(registry)))
    refusals.extend(refused)
    kinds.update(_signal_kinds(signals))
    seeds, unread = hint_seeds(document, layouts)
    refusals.extend(unread)
    if refusals:
        raise V2RunRefusedError(refusals)
    sunk = tuple(_sunk(t, document) for t in terms)
    return _Topology(
        layouts,
        tuple(units),
        sunk,
        forms,
        kinds,
        specifications,
        seeds,
        signals,
        energies,
        stream_methods(units),
        # ADR 0063 D5's seam: a connection between two method sets (F4-BND §4.5)
        method_boundaries(unit.binding for unit in units),
    )


def _signal_kinds(signals: Sequence[SignalRow]) -> dict[str, str]:
    """Each signal's `<c>~s` and each derived probe target's X input `<c>~x[X]` -> its kind."""
    found = {s.variable: s.kind for s in signals}
    found.update(
        (s.probe.target, s.kind)
        for s in signals
        if s.probe is not None and s.probe.derived is not None
    )
    return found


def _sunk(terms: UnitTerms, document: Mapping[str, Any]) -> UnitTerms:
    """`terms` with its parameters a signal sinks into (D10: the certificate reads them from x)."""
    sunk = {
        c["to"]["parameter"]: signal_variable_id(c["id"])
        for c in document["connections"]
        if c["kind"] == "signal"
        and "parameter" in c["to"]
        and c["to"]["instance"] == terms.instance
    }
    return replace(terms, sunk=sunk) if sunk else terms


def _unit_binding(
    building: _Building,
    instance: Mapping[str, Any],
    ports: Mapping[str, list[ConnectionLayout]],
    reactions: Sequence[Mapping[str, Any]],
    order: Sequence[str],
) -> UnitBinding:
    """The instance's binding: its ports' connections with their carried indices, the
    material's method set, its mode, its reactions in the unit's carried order."""
    carried, material = building.carried, building.material
    return UnitBinding(
        instance["id"],
        {},
        {
            p: tuple(
                BoundConnection(c.connection, c.definition_sha256, carried[c.connection])
                for c in found
            )
            for p, found in ports.items()
        },
        {"main": material.method_set_sha256_of(instance["id"])},
        building.mode(instance["id"]),
        bound_reactions(reactions, order, referenced_rates(building.document, instance, order)),
    )


def _unserved(
    building: _Building, declaration: UnitDeclaration, contribution: ContributionV2
) -> bool:
    """At C > 1, a routed unit whose contribution does not serve its declared routing: the
    multicomponent refusal appended once (DECISION F8-SL18e-7); the unit is skipped."""
    multicomponent = building.multicomponent
    multicomponent_refusal = building.multicomponent_refusal
    refusals = building.refusals
    if multicomponent and declaration.routing:
        served = tuple((r.point, r.ports) for r in contribution.routing)
        if served != declaration.routing:
            if multicomponent_refusal not in refusals:
                refusals.append(multicomponent_refusal)
            return True
    return False


def _instance_refusals(
    document: Mapping[str, Any],
    instance: Mapping[str, Any],
    payload: Mapping[str, Any],
    reactions: Sequence[Mapping[str, Any]],
    connected: Sequence[ConnectionLayout],
) -> tuple[list[Coded], tuple[str, ...]]:
    """The instance's refusals before its unit is built, in three stages (the first that refuses
    decides), and the unit's carried order: its parameters and its reaction references (ADR 0065
    Amendment 9-1 to 9-3); a carried index that names two amounts alike (two substreams carrying
    one component) cannot name one row per amount (F5-WO2b section 6); a carried-indexed
    parameter against the unit's carried index (Amendment 9-3)."""
    carried = [carried_index(layout) for layout in connected]
    invalid = parameter_refusals(payload, instance, reactions)
    invalid.extend(references_refusals(document, instance, payload, carried))
    invalid.extend(controller_refusals(instance))
    order, single = _unit_carried(connected)
    if not invalid:
        invalid = [
            _unavailable(f"carried_index:{layout.connection}", "design-lane")
            for layout, index in zip(connected, carried, strict=True)
            if len(set(index)) != len(index)
        ]
    if not invalid:
        invalid = carried_refusals(instance, payload, order if single else None)
    return invalid, order


def _in_order(value: ParameterValue, order: Sequence[str]) -> ParameterValue:
    """A carried-indexed parameter's values in the unit's carried order (Amendment 9-3)."""
    return {c: value[c] for c in order} if isinstance(value, Mapping) else value


def _unit_carried(layouts: Sequence[ConnectionLayout]) -> tuple[tuple[str, ...], bool]:
    """A unit's carried order (ADR 0065 Amendment 9-1, 9-3): the union of its material
    connections' carried indices (inlets, then outlets) in first appearance, and whether every
    one is one component per amount (one substream, no classes)."""
    order: dict[str, None] = {}
    single = True
    for layout in layouts:
        order.update(dict.fromkeys(carried_index(layout)))
        single = single and len(layout.substreams) == 1
        single = single and all(len(layout.slots[i].index) == 1 for i in _carried(layout))
    return tuple(order), single


def _compile(
    revision: RevisionV2,
    topology: _Topology,
    fresh: tuple[MaterialModel, ComposedProvider | NativeProvider],
    lock_sha: str,
    templates: Sequence[tuple[str, str]] = (),
) -> CompiledUnitsV2:
    """Every point an `equilibrium` point whose candidates are the method's phase models (ADR
    0064 D4), on the material model of `fresh`."""
    model, provider = fresh
    candidates = tuple(phase.phase for phase in provider.describe_method().phase_models)
    opening = PointOpening(candidates, frozenset(candidates), "equilibrium")
    points = {
        f"{u.binding.instance}#{p[0]}": opening
        for u in topology.units
        for p in u.model.declare(u.binding).state_points
    }
    try:
        return compile_units(
            topology.units,
            list(topology.layouts.values()),
            model,
            points,
            configuration_sha256=configuration_sha256(revision.document),
            data_lock_sha256=lock_sha,
            specifications=topology.specifications,
            signals=topology.signals,
            energies=topology.energies,
            templates=templates,
        )
    except CompileRefusedError as refused:
        # an admitted revision the compiler then refuses reaches the caller typed, the same
        # `Coded` refusals in the same order (W3-R1-8; ruling W3-round1-rulings.md §7 item 8)
        raise V2RunRefusedError(refused.refusals) from refused


# -- the contract's problem --


def _copy_rows(topology: _Topology) -> dict[str, tuple[tuple[str, str], ...]]:
    """`V2Problem._copy_rows`: each D8 `copy_inlet` port's copy rows (target `h`, the inlet's
    first `h`) by instance."""
    return {
        u.binding.instance: tuple(
            (_h_id(copy), _h_id(u.wiring.material[entry["inlet"]][0]))
            for port, entry in sorted(entries.items())
            if entry.get("kind") == "copy_inlet"
            for copy in u.wiring.material.get(port, ())
        )
        for u in topology.units
        if (entries := getattr(u.model, "reactivation", None) or {})
    }


def _lower_bounds(topology: _Topology, compiled: CompiledUnitsV2) -> dict[str, float]:
    """`V2Problem.lower_bounds`: 0 on every carried amount, of a connection or held (`~N`, the
    `amount` pairs of the differential map; ADR 0066 D2)."""
    held = {
        pair.column: 0.0
        for pair in compiled.spec.differential_map or ()
        if pair.holdup_kind == "amount"
    }
    return held | {
        c.variable_id(c.slots[i]): 0.0
        for c in topology.layouts.values()
        for sub in c.substreams
        for i in sub.carried
    }


def _coordinates(compiled: CompiledUnitsV2) -> tuple[tuple[str, str], ...]:
    """`V2Problem.coordinates`: `phase_set` per point, `zero_flow_form` per (instance, form),
    `phase_routing` per routed instance."""
    return (
        tuple((PHASE_SET, p) for p in compiled.points)
        + tuple((ZERO_FLOW_FORM, f"{i}:{f}") for i, f in compiled.forms)
        + tuple((PHASE_ROUTING, i) for i in compiled.routed)
    )


def _route_rows(
    compiled: CompiledUnitsV2, index: Mapping[str, int]
) -> dict[int, tuple[str, str, int, str]]:
    """`V2Problem._route_rows`: each routed row's index -> (instance, port, carried k, port
    amount variable)."""
    return {
        index[row]: (name, port, k, vid)
        for name, found in compiled.routed.items()
        for port, rows in found.ports
        for k, (row, vid) in enumerate(rows)
    }


def _route_energy(
    topology: _Topology, compiled: CompiledUnitsV2, index: Mapping[str, int]
) -> dict[int, tuple[str, str]]:
    """`V2Problem._route_energy`: each routed enthalpy row's index -> (instance, port)."""
    return {
        index[f"{u.binding.instance}.{row}"]: (u.binding.instance, port)
        for u in topology.units
        if u.binding.instance in compiled.routed
        for port, row in (getattr(u.model, "routed_enthalpy_rows", None) or {}).items()
    }


def _ports(topology: _Topology) -> dict[str, dict[str, list[str]]]:
    """`V2Problem._ports`: each instance's material ports' carried amount variables."""
    return {
        u.binding.instance: {
            port: [
                c.variable_id(c.slots[i]) for c in found for s in c.substreams for i in s.carried
            ]
            for port, found in u.wiring.material.items()
        }
        for u in topology.units
    }


def _raw_reads(compiled: CompiledUnitsV2) -> tuple[tuple[str, frozenset[RawRead]], ...]:
    """`V2Problem._raw_reads`: each declared row's raw reads by compiled point id."""
    return tuple(
        (
            row,
            frozenset(
                RawRead(v2_point(row.partition(".")[0], read.point), read.slot, read.output)
                for read in compiled.rows[row].raw_reads
            ),
        )
        for row in compiled.spec.equation_ids
        if compiled.rows[row].raw_reads
    )


#: A flash's tm nearer to 0 has a sign that is rounding (`docs/derivations/X28F-check.md`).
_TM_ROUNDING: Final = 1e-12


def _held_set_stands(opened: Assignment, holds: Sequence[str], flash: EquilibriumResult) -> bool:
    """ADR 0065 Amendment 15 on D9: whether the phases that a routed point `holds` answer for its
    routing, not its `flash`: the `opened` assignment is of that set, the flash has dropped a phase
    of it and added none, and the flash's tm says that the dropped phase belongs there (below 0 by
    more than rounding) within its own tolerance."""
    found, tm = {p.phase.render() for p in flash.phases}, flash.stability.tm_min
    dropped = found < set(holds) == set(opened.order)
    return dropped and flash.stability.near_threshold and (tm or 0.0) < -_TM_ROUNDING


class V2Problem:
    """`phase.contract.CompiledProblem` over the CasADi backend of a compiled v2 spec (D-S2):
    nominals and row tolerances from the policy (module docstring) or a row's own
    (`_own_tolerances`), lower bounds 0 on every carried amount, the signature's coordinates
    `phase_set` per point, `zero_flow_form` per (instance, form) in plan order and
    `phase_routing` per routed instance (module docstring)."""

    def __init__(
        self,
        compiled: CompiledUnitsV2,
        model: MaterialModel,
        topology: _Topology,
        policy: SolvePolicy,
    ) -> None:
        self.compiled = compiled
        self.model = model
        self.topology = topology
        self.backend = compile_problem(compiled.spec)
        meta = self.backend.metadata
        self.context = EvaluationContext(meta.model_version, meta.constants_sha256)
        self.policy = policy
        self.variable_ids = compiled.spec.variable_ids
        self._position = {v: at for at, v in enumerate(self.variable_ids)}
        #: Each D8 `copy_inlet` port's copy rows (target `h`, the inlet's first `h`) by instance
        #: (`settle`).
        self._copy_rows = _copy_rows(topology)
        self.row_ids = compiled.spec.equation_ids
        row_kinds = {r: compiled.rows[r].quantity_kind for r in self.row_ids}
        self.row_nominal = {r: _nominal(policy, k) for r, k in row_kinds.items()}
        self.column_nominal = {v: _nominal(policy, topology.kinds[v]) for v in self.variable_ids}
        #: The policy's tolerance of each declared row's kind, whatever the row's own is.
        self.kind_tolerance = {r: _tolerance(policy, k) for r, k in row_kinds.items()}
        refused = tolerance_refusals(compiled, topology.units, self.kind_tolerance)
        if refused:
            raise V2RunRefusedError(refused)
        self.row_tolerance = dict(self.kind_tolerance)
        row_scale = self._own_tolerances(compiled)
        self.scaling = Scaling(column=self.column_nominal, row=row_scale)
        self._declared = (self.row_ids, self.row_nominal, self.scaling, self.row_tolerance)
        #: The opened forms' label rows by the index of the row each replaces (module docstring).
        self._swap: dict[int, zero_flow.LabelRow] = {}
        #: The opened saturated regimes' rows (`open_regime`) and every row in place of a
        #: declared one (`_apply_rows`), by the index of the row each replaces.
        self._regime_rows: dict[int, RegimeRow] = {}
        self._replaced: dict[int, zero_flow.LabelRow | RegimeRow] = {}
        self.lower_bounds = _lower_bounds(topology, compiled)
        index = {row: at for at, row in enumerate(self.row_ids)}
        #: ADR 0065 D10: the `std.pid` loops (`controller_reading`, `open_regime`).
        self._loops = Loops(
            topology.units, topology.signals, index, lambda kind: _tolerance(policy, kind)
        )
        self.coordinates = _coordinates(compiled) + tuple(
            (CONTROLLER_REGIME, i) for i in self._loops.instances
        )
        #: Each routed row's index -> (instance, port, carried k, port amount variable).
        self._route_rows = _route_rows(compiled, index)
        #: Each routed enthalpy row's index -> (instance, port) (module docstring).
        self._route_energy = _route_energy(topology, compiled, index)
        #: The opened assignment per routed instance (`open_routing`).
        self._assignments: dict[str, Assignment] = {}
        self._ports = _ports(topology)
        #: Each declared row's raw reads by compiled point id (`_check_opening`), and the
        #: opening key last checked.
        self._raw_reads = _raw_reads(compiled)
        self._checked: tuple[object, ...] | None = None
        #: D8: the `h` targets a label row wrote that no re-seed has replaced (`reactivate`).
        self.labelled: frozenset[str] = frozenset()
        #: The outlet state `_start` computed for each declared tear and discarded (W4-D1): the
        #: tears' states of a second start (`v2_repropagation`).
        self.discarded: dict[str, tuple[float, ...]] = {}
        #: In a second start only: how the start-up of each `std.cstr` ended, by instance
        #: (`v2_reactor_start.settled_extents`).
        self.settling: dict[str, str] | None = None
        #: Whether `_start` is the third start's propagation, from empty tears (`_refilled`).
        self.refilling = False
        #: Whether this is the problem of the last start (`v2_repropagation`): `hold_blocked` is on.
        self.last_start = False
        #: In the last start only: each routed point whose held set stands against its flash
        #: (`_held_set_stands`), with that flash's tm at the last `phase_routing`.
        self.within: dict[str, float] = {}
        #: W3 rulings §15.4: the enthalpy-flow trial path, for a problem with a cycle only (the
        #: gate: every acyclic problem keeps K03 §5.4's trial, bit for bit).
        cyclic = _cyclic(topology.terms)
        self._carriers = _carriers(self) if cyclic else ()
        self.trial_map: TrialMap | None = self._trial if cyclic else None
        #: W3 rulings §22.5 (S4-a′): the columns K03 §5.3 (e) may pin.
        self.exact_columns = _exact_columns(topology.specifications)

    def _own_tolerances(self, compiled: CompiledUnitsV2) -> dict[str, float]:
        """Each row's own tolerance (`RowSpecV2.tolerance`) written over its kind's, and the
        solver's row scales: the kind's nominal, times own over kind's tolerance for such a row, so
        that noise the tolerance allows does not decide the line search (X27 design section 5.3).
        The verifier's nominal stays the kind's (`declared_nominal`)."""
        scale = dict(self.row_nominal)
        for row in self.row_ids:
            own = compiled.rows[row].tolerance
            if own is not None:
                scale[row] *= own / self.row_tolerance[row]
                self.row_tolerance[row] = own
        return scale

    @property
    def hold_blocked(self) -> Mapping[str, float] | None:
        """K03 §5.3 (f) and (g), in the last start only: the tolerance of every variable whose kind
        has one in `KIND_TOLERANCE`."""
        if not self.last_start:
            return None
        kinds = self.topology.kinds
        return {
            v: KIND_TOLERANCE[kinds[v]] for v in self.variable_ids if kinds[v] in KIND_TOLERANCE
        }

    @property
    def declared_tolerance(self) -> Mapping[str, float]:
        """The declared rows' residual tolerances (no label row swapped in)."""
        return self._declared[3]

    @property
    def declared_nominal(self) -> Mapping[str, float]:
        """The declared rows' nominal scales (no label row swapped in)."""
        return self._declared[1]

    @property
    def units(self) -> tuple[UnitToCompile, ...]:
        return self.topology.units

    @property
    def layouts(self) -> Mapping[str, ConnectionLayout]:
        return self.topology.layouts

    def mark_labelled(self, labelled: frozenset[str]) -> None:
        """D8: `labelled` holds a label; the material model counts every evaluation of a point
        that reads one, or a unit variable a `unit_code` seed writes with it (`riders`)
        (`LabelInputCounter`, DECISIONs F6-W4b3b-3, F6-W4b3c-2)."""
        self.labelled = frozenset(labelled)
        riders = reactivation.riders(self)  # DECISION F6-W4b3c-2: stale with their target
        held = self.labelled.union(*(riders.get(v, frozenset()) for v in self.labelled))
        self.model.mark_label_inputs(
            {
                pid: frozenset(
                    k for k, v in enumerate((*bound.amounts, *bound.spec_inputs)) if v in held
                )
                for pid, bound in self.compiled.points.items()
            }
        )

    def reactivate(
        self,
        x: npt.NDArray[np.float64],
        labelled: frozenset[str] | None = None,
        seeded: list[reactivation.Seeded] | None = None,
    ) -> npt.NDArray[np.float64]:
        """D8 at the opening `x` (`units_v2.reactivation`): the start vector with every flowing
        labelled `h` re-seeded; `labelled` defaults to the problem's own (the forms present at
        its last opening). Raises `V2RunRefusedError` (`reactivation_seed_unavailable`)."""
        try:
            found, remaining = reactivation.reactivate(
                self, x, self.labelled if labelled is None else labelled, seeded=seeded
            )
        except reactivation.ReactivationRefusedError as error:
            raise V2RunRefusedError(error.refusals) from error
        self.mark_labelled(remaining)
        return found

    def reopen(
        self, x: npt.NDArray[np.float64], present: frozenset[str]
    ) -> npt.NDArray[np.float64]:
        """D8 inside the contract (F6-W4b3b ruling R1, `CompiledProblem.reopen`): every labelled
        target that no form in `present` labels is re-seeded at the contract's openings, each
        unmarked as it is seeded; `x` itself when none is released. Raises `V2RunRefusedError`
        (`reactivation_seed_unavailable`), which the contract does not catch."""
        held = {
            row_label.target
            for (name, form), found in self.compiled.labels.items()
            if f"{name}:{form}" in present
            for row_label in found
        }
        released = self.labelled - held
        if not released:
            return x
        try:
            found_x, remaining = reactivation.reactivate(
                self,
                x,
                self.labelled,
                released=frozenset(released),
                unmark=lambda vid: self.mark_labelled(self.labelled - {vid}),
            )
        except reactivation.ReactivationRefusedError as error:
            raise V2RunRefusedError(error.refusals) from error
        self.mark_labelled(remaining)
        return found_x

    def settle(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """ADR 0065 D7 at a converged attempt (LINE07-X08 ruling 11, `CompiledProblem.settle`):
        each present label row's target takes its source's value (`+0.0` for `zero`) and each
        `copy_inlet` unit's outlet `h` its inlet's, exactly, unit by unit in plan order (the
        units' compile order); `x` itself when no bit changes."""
        position = self._position
        settled = x
        for target, source in self._settles():
            value = 0.0 if source is None else float(settled[position[source]])
            at = position[target]
            if np.float64(settled[at]).tobytes() != np.float64(value).tobytes():
                if settled is x:
                    settled = np.array(x, dtype=np.float64)
                settled[at] = value
        return settled

    def _trial(
        self,
        x: npt.NDArray[np.float64],
        direction: npt.NDArray[np.float64],
        alpha: float,
        trial: npt.NDArray[np.float64],
        landed: tuple[int, ...],
    ) -> npt.NDArray[np.float64]:
        """`trial_map` of a problem with a cycle (W3 rulings §15.4): `enthalpy_flow_trial` with
        the pairs of `_settles()` that have a source, at the forms present now, in their order."""
        position = self._position
        pairs = tuple((position[t], position[s]) for t, s in self._settles() if s is not None)
        return enthalpy_flow_trial(self._carriers, pairs, x, direction, alpha, trial, landed)

    def _settles(self) -> list[tuple[str, str | None]]:
        """`settle`'s (target, source) pairs: per unit in plan order, its present label rows in
        row order, then its copy rows (a `copy_inlet` unit has no form)."""
        present: dict[str, list[zero_flow.LabelRow]] = {}
        for _, row_label in sorted(self._swap.items()):
            present.setdefault(row_label.form[0], []).append(row_label)
        return [
            pair
            for name in (u.binding.instance for u in self.topology.units)
            for pair in (
                *((r.target, r.source) for r in present.get(name, ())),
                *self._copy_rows.get(name, ()),
            )
        ]

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        bound = self.compiled.points[point_id]
        return tuple(self.at(v, x) for v in (*bound.amounts, *bound.spec_inputs))

    def at(self, vid: str, x: npt.NDArray[np.float64]) -> float:
        return float(x[self.variable_ids.index(vid)])

    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str:
        name, form_id = instance.split(":")
        form = self.topology.forms[(name, form_id)]
        amounts = {p: [self.at(v, x) for v in vids] for p, vids in self._ports[name].items()}
        inactive = frozenset(
            (point.point, slot)
            for pid, point in self.compiled.points.items()
            if pid.startswith(f"{name}#")
            for slot in point.slots
            if slot not in (self.model.signature(pid) or point.slots)
        )
        chosen = zero_flow.selected(form, amounts, inactive)
        return zero_flow.PRESENT if chosen else zero_flow.ABSENT

    def open_forms(self, present: frozenset[str]) -> None:
        """ADR 0065 D7: the swap of the forms `present` (`<instance>:<form>`; module
        docstring)."""
        labels = self.compiled.labels
        for subject in sorted(present):
            name, form = subject.split(":")
            if (name, form) not in labels:
                raise V2RunRefusedError([_unavailable(f"zero_flow_label:{name}:{form}", "F6-WO5")])
        index = {row: at for at, row in enumerate(self._declared[0])}
        self._swap = {
            index[row_label.swapped]: row_label
            for (name, form), found in labels.items()
            if f"{name}:{form}" in present
            for row_label in found
        }
        # D8: a present form's label rows write their targets until a re-seed replaces them
        self.mark_labelled(self.labelled | {row_label.target for row_label in self._swap.values()})
        self._apply_rows()

    def controller_reading(self, instance: str, x: npt.NDArray[np.float64]) -> Reading:
        """ADR 0065 D10 (`CompiledProblem.controller_reading`, `v2_controllers.Loops`)."""
        return self._loops.reading(instance, x, self._position, self._declared_residual(x))

    def open_regime(self, instance: str, regime: str) -> None:
        """ADR 0065 D10 (`CompiledProblem.open_regime`): a saturated regime's row in place of
        `<instance>.pid`, `tracking` the declared row."""
        self._regime_rows = self._loops.open(instance, regime)
        self._apply_rows()

    def _apply_rows(self) -> None:
        """The opened label rows (`open_forms`) and saturated rows (`open_regime`) in place of
        the rows they replace; the ids, nominals, tolerances and scaling follow."""
        self._replaced = {**self._swap, **self._regime_rows}
        rows, nominal, scaling, tolerance = self._declared
        if not self._replaced:
            self.row_ids, self.row_nominal, self.scaling, self.row_tolerance = self._declared
            return
        swapped = {row_label.swapped for row_label in self._replaced.values()}
        self.row_ids = tuple(
            self._replaced[at].row if at in self._replaced else row for at, row in enumerate(rows)
        )
        added = {row_label.row: row_label.kind for row_label in self._replaced.values()}
        self.row_nominal = {
            **{r: v for r, v in nominal.items() if r not in swapped},
            **{r: _nominal(self.policy, k) for r, k in added.items()},
        }
        self.row_tolerance = {
            **{r: v for r, v in tolerance.items() if r not in swapped},
            **{r: _tolerance(self.policy, k) for r, k in added.items()},
        }
        kept = {r: v for r, v in scaling.row.items() if r not in swapped}
        self.scaling = Scaling(
            column=scaling.column, row={**kept, **{r: self.row_nominal[r] for r in added}}
        )

    def phase_routing(self, instance: str, x: npt.NDArray[np.float64]) -> Routed:
        """D9: Q4.R13's routing of `instance`'s point's flash at `x` (module docstring). In the
        last start the open assignment instead, where `_held_set_stands`; `within` says so."""
        routed = self.compiled.routed[instance]
        result = self.model.discover(routed.point, self.point_inputs(routed.point, x))
        phases = [
            Phase(p.phase.render(), p.phase.family, p.character, p.q, 1.0 / p.v)
            for p in result.phases
        ]
        found = route(routed.routing, phases)
        self.within.pop(routed.point, None)
        opened = self._assignments.get(instance) if self.last_start else None
        if opened is None or not _held_set_stands(
            opened, self.model.signature(routed.point) or (), result
        ):
            return found
        self.within[routed.point] = float(result.stability.tm_min or 0.0)
        return replace(found, assignment=opened)

    def open_routing(self, instance: str, assignment: Assignment) -> None:
        """D9: the assignment the routed rows of `instance` follow until the next opening."""
        self._assignments[instance] = assignment

    def phase_amounts(
        self, vid: str, x: npt.NDArray[np.float64]
    ) -> tuple[tuple[str, str, float], ...]:
        """X08 review ruling 1 (Q1), DECISION LINE07-X08-WO4-Q4 (`ContractResult`'s
        `amount:<point>:<label>`): for a routed port amount variable `vid`, each phase the open
        assignment sends to its port, as (point, phase, the phase's amount of `vid`'s component
        at `x`): the value the routed row reads (`_routed`). Empty for any other variable, or
        where the point refuses at `x`."""
        found: list[tuple[str, str, float]] = []
        for name, port, k, routed in self._route_rows.values():
            if routed != vid or name not in self._assignments:
                continue
            point = self.compiled.routed[name].point
            try:
                evaluation = self.model.evaluate(point, self.point_inputs(point, x))
            except DomainError:
                return ()
            slots = {rendering: s for s, rendering in enumerate(self.model.signature(point) or ())}
            found.extend(
                (point, phase, evaluation.phase_amounts[slots[phase]][k])
                for phase in self._assignments[name].port(port)
                if phase in slots
            )
        return tuple(found)

    def _routed(
        self, x: npt.NDArray[np.float64]
    ) -> dict[int, tuple[float, list[tuple[str, float]]]]:
        """Each routed row's value at `x` and its Jacobian entries `(variable, value)` (module
        docstring)."""
        found: dict[int, tuple[float, list[tuple[str, float]]]] = {}
        evaluated: dict[str, tuple[Any, dict[str, int], tuple[str, ...]]] = {}
        for at, (name, port, k, vid) in sorted(self._route_rows.items()):
            if name not in evaluated:
                evaluated[name] = self._routed_point(name, x)
            total, entries = self._routed_amount(name, port, k, vid, evaluated[name])
            found[at] = (self.at(vid, x) - total, entries)
        for at, (name, port) in sorted(self._route_energy.items()):
            if at in self._swap:
                continue
            flow, entries = self._routed_flow(name, port, evaluated[name])
            found[at] = (-flow, entries)
        return found

    def _routed_point(
        self, name: str, x: npt.NDArray[np.float64]
    ) -> tuple[Any, dict[str, int], tuple[str, ...]]:
        """`_routed`'s reading of a routed instance's point at `x`: its evaluation, its slots
        by rendering and its inputs (amounts, then spec inputs)."""
        if name not in self._assignments:
            raise DomainError(f"{name}: phase_routing not opened")
        point = self.compiled.routed[name].point
        bound = self.compiled.points[point]
        evaluation = self.model.evaluate(point, self.point_inputs(point, x))
        signature = self.model.signature(point) or ()
        slots = {rendering: s for s, rendering in enumerate(signature)}
        return (evaluation, slots, (*bound.amounts, *bound.spec_inputs))

    def _routed_amount(
        self,
        name: str,
        port: str,
        k: int,
        vid: str,
        read: tuple[Any, dict[str, int], tuple[str, ...]],
    ) -> tuple[float, list[tuple[str, float]]]:
        """One routed amount row's phase sum of component `k` over the port's phases and its
        Jacobian entries (the port variable's `1.0` first)."""
        evaluation, slots, inputs = read
        total = 0.0
        entries = [(vid, 1.0)]
        for phase in self._assignments[name].port(port):
            if phase not in slots:
                raise DomainError(f"{name}: {phase} is not in the opened set")
            slot = slots[phase]
            total += evaluation.phase_amounts[slot][k]
            row = evaluation.phase_amount_rows[slot][k]
            entries.extend((v, -d) for v, d in zip(inputs, row, strict=True))
        return total, entries

    def _routed_flow(
        self, name: str, port: str, read: tuple[Any, dict[str, int], tuple[str, ...]]
    ) -> tuple[float, list[tuple[str, float]]]:
        """One routed enthalpy row's flow Σ n_p h_p over the port's phases and its Jacobian
        entries."""
        evaluation, slots, inputs = read
        flow = 0.0
        entries: list[tuple[str, float]] = []
        for phase in self._assignments[name].port(port):
            # n_p, h_p and their rows by slot from the channels (LINE07-X08 ruling 5)
            slot = slots[phase]
            amounts, amount_rows = (
                evaluation.phase_amounts[slot],
                evaluation.phase_amount_rows[slot],
            )
            n = 0.0
            for amount in amounts:
                n += amount
            h = evaluation.phase_enthalpies[slot]
            d_n = [sum(row[j] for row in amount_rows) for j in range(len(inputs))]
            flow += n * h
            rows = zip(d_n, evaluation.phase_enthalpy_rows[slot], strict=True)
            entries.extend(
                (v, -(h * dn + n * dh)) for v, (dn, dh) in zip(inputs, rows, strict=True)
            )
        return flow, entries

    def swapped_rows(self, x: npt.NDArray[np.float64]) -> tuple[tuple[str, float, float], ...]:
        """ADR 0012 D4 (c): each opened label's tested swapped row `(row, value, tolerance)` at
        `x`, in row order (sheet C5: a specification's row is `not_applicable`, never tested)."""
        values = self._declared_residual(x)
        tolerance = self._declared[3]
        return tuple(
            (row_label.swapped, values[at], tolerance[row_label.swapped])
            for at, row_label in sorted(self._swap.items())
            if row_label.tested
        )

    def _declared_residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        found = self.backend.residual(np.asarray(x, dtype=np.float64), self.context)
        if found.status != "ok":
            raise DomainError(found.message or found.status)
        assert found.values is not None
        return tuple(float(v) for v in found.values)

    def _check_opening(self) -> None:
        """D6's no-read rule at the current opening (module docstring); raises
        `V2RunRefusedError`."""
        points = self.compiled.points
        key = (
            tuple((self.model.signature(p), self.model.opened_dormant(p)) for p in points),
            tuple(sorted(self._swap)),
        )
        if key == self._checked:
            return
        inactive = frozenset(
            (pid, slot)
            for pid, bound in points.items()
            if bound.discovered
            for slot in bound.slots
            if self.model.opened_dormant(pid)
            or slot not in _families(self.model.signature(pid), bound.slots)
        )
        swapped = frozenset(row_label.swapped for row_label in self._swap.values())
        refusals = opening_refusals(self._raw_reads, inactive, swapped)
        refusals += self._loops.dormant_reads(self.model.opened_dormant)
        kinetic = [u.binding.instance for u in self.units if is_kinetic(u.binding)]
        signatures = {p: self.model.signature(p) for p in points if p.partition("#")[0] in kinetic}
        refusals += tuple(Coded(*found) for found in single_phase_refusals(signatures))
        if refusals:
            raise V2RunRefusedError(refusals)
        self._checked = key

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        self._check_opening()
        values = self._declared_residual(x)
        routed = self._routed(x) if self._route_rows else {}
        if not self._replaced and not routed:
            return values
        at = {v: float(x[i]) for i, v in enumerate(self.variable_ids)}
        energy = self._route_energy
        return tuple(
            self._replaced[i].value(at)
            if i in self._replaced
            else value + routed[i][0]
            if i in energy
            else routed[i][0]
            if i in routed
            else value
            for i, value in enumerate(values)
        )

    def _label_entries(self) -> list[tuple[int, str, float]]:
        """The opened label and saturated rows' Jacobian entries `(row index, variable,
        value)`."""
        entries = []
        for at, row_label in sorted(self._replaced.items()):
            entries.append((at, row_label.target, 1.0))
            if row_label.source is not None:
                entries.append((at, row_label.source, -1.0))
        return entries

    def _csc(self, x: npt.NDArray[np.float64]) -> Any:
        found = self.backend.jacobian(np.asarray(x, dtype=np.float64), self.context)
        if found.status != "ok":
            raise DomainError(found.message or found.status)
        return found

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        found = self._csc(x)
        shape = (len(found.row_ids), len(found.col_ids))
        matrix = sp.csc_matrix((found.data, found.indices, found.indptr), shape=shape)
        if not self._replaced and not self._route_rows:
            return matrix
        coo = matrix.tocoo()
        replaced = self._replaced.keys() | self._route_rows.keys()
        kept = np.array([row not in replaced for row in coo.row], dtype=bool)
        column = {v: i for i, v in enumerate(self.variable_ids)}
        labels = self._label_entries() + [
            (at, v, d) for at, (_, entries) in self._routed(x).items() for v, d in entries
        ]
        rows = np.concatenate([coo.row[kept], [r for r, _, _ in labels]]).astype(np.int64)
        cols = np.concatenate([coo.col[kept], [column[v] for _, v, _ in labels]]).astype(np.int64)
        data = np.concatenate([coo.data[kept], [d for _, _, d in labels]])
        return sp.csc_matrix((data, (rows, cols)), shape=shape)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        """The opening's structural pattern (T03 §5.2, ADR 0005 D5): the backend's declared
        sparsity, no Jacobian evaluated (W3-R1-2: an evaluation at the opening state applied a
        set test the residual had not; its sparsity is this one)."""
        self._check_opening()
        entries = self.backend.structural_pattern()
        if not self._replaced and not self._route_rows:
            return entries
        replaced = {row_label.swapped for row_label in self._replaced.values()} | {
            self.row_ids[at] for at in self._route_rows
        }
        cells = [(at, v) for at, v, _ in self._label_entries()]
        for at, (name, port, _, vid) in sorted(self._route_rows.items()):
            bound = self.compiled.points[self.compiled.routed[name].point]
            phases = self._assignments[name].port(port) if name in self._assignments else ()
            inputs = (*bound.amounts, *bound.spec_inputs) if phases else ()
            cells.extend((at, v) for v in dict.fromkeys((vid, *inputs)))
        for at, (name, port) in sorted(self._route_energy.items()):
            bound = self.compiled.points[self.compiled.routed[name].point]
            phases = self._assignments[name].port(port) if name in self._assignments else ()
            if at not in self._swap and phases:
                cells.extend((at, v) for v in dict.fromkeys((*bound.amounts, *bound.spec_inputs)))
        return tuple(entry for entry in entries if entry[0] not in replaced) + tuple(
            (self.row_ids[at], v) for at, v in cells
        )


def _claimed(result: ContractResult) -> tuple[tuple[str, str, str], ...]:
    """The run's claim to the certificate (ruling LINE07-F6-cert R7): its last attempt's
    `zero_flow_form`, `phase_routing` and `controller_regime` entries."""
    claimed = (ZERO_FLOW_FORM, PHASE_ROUTING, CONTROLLER_REGIME)
    return tuple(e for e in result.signature if e[0] in claimed)


# -- the start --


def _families(signature: tuple[str, ...] | None, slots: tuple[str, ...]) -> frozenset[str]:
    """The candidate families an opened signature holds (a chain's `<family>.<k>` is its
    family's); every slot before an opening (`None`)."""
    if signature is None:
        return frozenset(slots)
    return frozenset(phase.partition(".")[0] for phase in signature)


def _start(
    problem: V2Problem,
    given: Mapping[str, tuple[float, ...]] | None = None,
) -> npt.NDArray[np.float64]:
    """Upstream propagation (module docstring). A tear in `given` starts at its state there, as
    it stands (no point), any other at its hint; where the problem is `refilling` a splitter
    parts its inlet (`parted_states`) and each tear ends at the state that its source gave in this
    propagation."""
    topology, compiled = problem.topology, problem.compiled
    fixed = {s.target: s.value for s in topology.specifications}
    # D10: a `{signal: c}` specification fixes the target c probes as well
    probed = {s.variable: s.probed.target for s in topology.signals if s.probe is not None}
    fixed.update([(probed[t], v) for t, v in fixed.items() if t in probed])
    # a derived specification's X input `<S>~x[X]` starts at its value (sheet C3; DECISIONs
    # W3-WO13-1 and X09-WO3b-2, as `tests/f6`'s hand-assembled C3 cases start it)
    values = _derived_values(topology.specifications)
    states = dict(given or {})  # connection -> (n..., h, P)
    tears = frozenset(topology.seeds)  # W4-D4: empty without a hint, so nothing below moves
    seeding = _TearSeeding(problem)
    for connection in sorted(tears - states.keys()):
        states[connection] = seeding.state(connection, topology.seeds[connection])
    pending = list(zip(topology.units, topology.terms, compiled.contributed, strict=True))
    declared = (topology.energies, topology.specifications)
    at = 0
    while pending:
        waiting = [terms for _, terms, _ in pending]
        found = next_start(waiting, at, states, values.keys() | fixed.keys(), *declared)
        if found is None:
            raise V2RunRefusedError([_unavailable("initializer:cycle", "F6-WO5")])
        at = found
        _start_unit(problem, pending.pop(at), states, fixed, values, tears)
    if problem.refilling:
        states.update(problem.discarded)
    return _signal_start(problem, seeding, _filled(problem, states, values))


def _refilled(
    problem: V2Problem, tears: Mapping[str, tuple[float, ...]]
) -> npt.NDArray[np.float64]:
    """The third start's propagation, `tears` being empty (`v2_repropagation`)."""
    problem.refilling = True
    return _start(problem, tears)


#: A PH point's D2 spec (`_signal_start`'s derived probe target).
_PH: Final = (("h", "specific_enthalpy"), ("P", "pressure"))


def _signal_start(
    problem: V2Problem, seeding: _TearSeeding, x: npt.NDArray[np.float64]
) -> npt.NDArray[np.float64]:
    """D10: each signal's `<c>~s` at its probe target's start value, in document order; a
    derived `T` target's X input `<c>~x[T]` first (`_probe_t`); any other X input starts at
    0.0. A unit port's `<c>~s` (that unit's owned variable) starts at its sink's start value
    (`v2_controllers.sink_start`)."""
    at, topology = problem._position, problem.topology
    for signal in topology.signals:
        if signal.probe is None:
            assert signal.sink is not None
            x[at[signal.variable]] = sink_start(
                signal.sink, topology.specifications, topology.terms, lambda v: float(x[at[v]])
            )
            continue
        probe = signal.probed
        if probe.derived is not None and probe.derived[0] == "T":
            _probe_t(problem, seeding, signal, x)
        x[at[signal.variable]] = x[at[probe.target]]
    return x


def _probe_t(
    problem: V2Problem, seeding: _TearSeeding, signal: SignalRow, x: npt.NDArray[np.float64]
) -> None:
    """A derived `T` probe target's `<c>~x[T]` in `x`: the T of its flowing stream's start (n,
    ĥ, P), a PH point `probe_start:<c>` on the detached sibling (`_TearSeeding.mixture`)."""
    at, probe = problem._position, signal.probed
    assert probe.derived is not None
    layout = problem.topology.layouts[probe.derived[1]]
    amounts = [float(x[at[layout.variable_id(layout.slots[i])]]) for i in _carried(layout)]
    h, p = (float(x[at[layout.variable_id(slot)]]) for slot in layout.slots[-2:])
    if zero_flow.port_dormant(tuple(amounts)):
        return
    try:
        pid, methods = f"probe_start:{signal.id}", problem.topology.stream_key(layout)
        seeding.register(pid, layout, methods, _PH, output="T")
        x[at[probe.target]] = seeding.mixture(pid, (*amounts, h, p))
    except DomainError as error:
        raise _StartFailedError(signal.id, x.copy(), error) from error


def _start_unit(
    problem: V2Problem,
    item: tuple[UnitToCompile, UnitTerms, UnitDeclaration],
    states: dict[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
    tears: frozenset[str],
) -> None:
    """One ready unit of `_start`: its outlet states into `states` (a declared tear keeps its
    seed), then the unit's own `initialize` values into `values`. Its code reads and writes its
    connected energy ports' variables: a connection whose value is known (the partner's start of
    it before its specification's) is a fixed duty there,
    and `values` keeps the connection's variable alone (`units_v2.energy`)."""
    unit, terms, decl = item
    reads = port_reads(problem.topology.energies, terms.instance)
    if reads:
        fixed = {**fixed, **port_values(reads, {**fixed, **values})}
    inlets = {
        port: [states[c.connection] for c in found]
        for port, found in unit.wiring.material.items()
        if all(c.connection in terms.inlets for c in found)
    }
    new = _outlet_states(problem, item, states, fixed, values)
    # a declared tear keeps its seed: its source unit's outlet state is discarded (W4-D1), kept
    # aside for a second start
    problem.discarded.update((c, state) for c, state in new.items() if c in tears)
    # in a second start a tank's outlet is its start-up's end, a tear or not
    settles = problem.settling is not None and terms.model_id == CSTR
    states.update((c, state) for c, state in new.items() if settles or c not in tears)
    initialize = getattr(unit.model, "initialize", None)  # a sink owns nothing to seed
    if initialize is not None:
        values.update(initialize(decl, inlets, problem.model))
    if reads:
        found = connection_values(reads, values)
        values.clear()
        values.update(found)


def _outlet_states(
    problem: V2Problem,
    item: tuple[UnitToCompile, UnitTerms, UnitDeclaration],
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """One ready unit's outlet states in `_start` (module docstring), by the first branch that
    holds: a feed, a pressure changer, a routed drum, a `_STARTS` unit, a splitter in the third
    start, a copy port, else the unit's own code."""
    unit, terms, decl = item
    new: dict[str, tuple[float, ...]] = {}  # this unit's outlet states
    if terms.model_id == "std.feed":
        new = _feed_start(problem, terms, fixed)
    elif terms.model_id in ("std.pump", "std.compressor", "std.turbine"):
        # the outlet at the inlet's (n, ĥ) and p_spec (sheet §4.8; F6-W5b3)
        (inlet,), (outlet,) = terms.inlets, terms.outlets
        state = states[inlet]
        new[outlet] = (*state[:-1], terms.parameters["p_spec"])  # type: ignore[index]
    elif isinstance(unit.model, ExternalUnit):
        new = _own_start(_external_rule, problem, item, states, fixed, values)
    elif terms.model_id in _STARTS:  # W4-F3's own start rules
        new = _own_start(_STARTS[terms.model_id], problem, item, states, fixed, values)
    elif terms.instance in problem.compiled.routed:  # a routed drum (std.flash, std.decanter)
        new = _own_start(_flash_start, problem, item, states, fixed, values)
    elif problem.refilling and terms.model_id == SPLITTER:
        new = parted_states(unit, states)
    elif copies := _copies(unit, terms):
        new = _copied_states(unit, copies, states)
    else:
        new = _unit_code_start(problem, unit, terms, decl, states, fixed, values)
    return new


def _feed_start(
    problem: V2Problem, terms: UnitTerms, fixed: Mapping[str, float]
) -> dict[str, tuple[float, ...]]:
    """A `std.feed`'s outlet state: its specified amounts, ĥ from its point opened at
    (n, T, P) (the label `zero` when dormant, sheet C4), and P."""
    model, compiled = problem.model, problem.compiled
    new: dict[str, tuple[float, ...]] = {}
    (outlet,) = terms.outlets
    layout = problem.topology.layouts[outlet]
    amounts = tuple(fixed[layout.variable_id(layout.slots[i])] for i in _carried(layout))
    point = f"{terms.instance}#feed"
    t, p = terms.parameters["t_spec"], terms.parameters["p_spec"]  # type: ignore[index]
    model.open(point, (*amounts, t, p))
    found = model.evaluate(point, (*amounts, t, p))
    bound = compiled.points[point]
    out = dict(zip(tuple(bound.symbols), found.values, strict=True))
    enthalpy = reactivation.point_enthalpy_flow(bound.discovered, bound.slots, out, found)
    dormant = zero_flow.port_dormant(amounts)  # sheet C4: ĥ the label `zero`
    h = 0.0 if dormant else enthalpy / _mass(layout, amounts)
    new[outlet] = (*amounts, h, p)
    return new


def _copied_states(
    unit: UnitToCompile, copies: Mapping[str, str], states: Mapping[str, tuple[float, ...]]
) -> dict[str, tuple[float, ...]]:
    """A copy port's outlet states: each copy connection at its source port's first inlet
    state (`_copies`)."""
    new: dict[str, tuple[float, ...]] = {}
    for port, source in copies.items():
        state = states[unit.wiring.material[source][0].connection]
        for copied in unit.wiring.material[port]:
            new[copied.connection] = state
    return new


def _filled(
    problem: V2Problem, states: Mapping[str, tuple[float, ...]], values: dict[str, float]
) -> npt.NDArray[np.float64]:
    """The start's x: each connection's state in `states` written into `values` by slot, then
    `values` in the problem's variable order, 0.0 where the start set nothing."""
    for connection, state in states.items():
        layout = problem.topology.layouts[connection]
        for slot, value in zip(layout.slots, state, strict=True):
            values[layout.variable_id(slot)] = value
    return np.array([values.get(v, 0.0) for v in problem.variable_ids], dtype=np.float64)


def _external_rule(
    problem: V2Problem,
    unit: UnitToCompile,
    terms: UnitTerms,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """An external unit's start, `external_start`, as a rule of `_own_start`."""
    return external_start(problem, unit, states, fixed, values)


def _own_start(
    rule: Callable[..., dict[str, tuple[float, ...]]],
    problem: V2Problem,
    item: tuple[UnitToCompile, UnitTerms, UnitDeclaration],
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """The unit's start by `rule`, its `_STARTS` entry or `_flash_start`. A `DomainError` out of it
    (a property or state evaluation the material model refuses at the start's state, e.g.
    `_target_flow`'s XP point at a negative amount, or a drum whose duty puts it outside the
    method's T box) is `_StartFailedError`, with the start's state so far (`_filled` on a copy of
    `values`), which `run_v2_compiled` ends as the contract's first opening ends (DECISION
    W3-RV3-1, X28F-F5)."""
    unit, terms, decl = item
    try:
        return rule(problem, unit, terms, decl, states, fixed, values)
    except BlockFailedError as error:
        raise _StartBlockedError(_filled(problem, states, dict(values)), error) from error
    except DomainError as error:
        raise _StartFailedError(
            terms.instance, _filled(problem, states, dict(values)), error
        ) from error


class _TearSeeding:
    """The declared tears' start states (W3-cycle-start §4.3): a dormant seed is `(n, +0.0, P)`
    (D7's label, no point); any other is `(n, Ḣ/ṁ, P)`, Ḣ the mixture `enthalpy_flow` of a TP
    point at the hint's (n, T, P) under the connection's substream method with the method's
    equilibrium candidates, registered and opened on the problem model's `detached()` sibling
    (made once per run, at the first non-dormant seed; ADR 0065 D8's Q1.R6 (2) mechanism, as
    `reactivation._Opening.detached`): never compiled, never touching the problem's openings."""

    def __init__(self, problem: V2Problem) -> None:
        self.problem = problem
        self.detached: MaterialModel | None = None
        self.registered: set[str] = set()

    def state(self, connection: str, seed: TearSeed) -> tuple[float, ...]:
        layout = self.problem.topology.layouts[connection]
        if zero_flow.port_dormant(seed.amounts):
            return (*seed.amounts, 0.0, seed.p)
        pid = f"tear_seed:{connection}"
        spec = (("T", "temperature"), ("P", "pressure"))
        self.register(pid, layout, self.problem.topology.stream_key(layout), spec)
        flow = self.mixture(pid, (*seed.amounts, seed.t, seed.p))
        return (*seed.amounts, flow / _mass(layout, seed.amounts), seed.p)

    def register(
        self,
        pid: str,
        layout: ConnectionLayout,
        methods: str,
        spec: tuple[tuple[str, str], tuple[str, str]],
        degenerate: Coded | None = None,
        output: str = "enthalpy_flow",
    ) -> None:
        """The point `pid` (`spec`, on `layout`'s carried amounts, the `state_point` key
        `methods` of the side it is made for, F4-BND §4.4, the method's equilibrium candidates,
        the mixture `output`), registered once on the detached sibling (`degenerate` where the
        spec does not fix the state)."""
        if self.detached is None:
            self.detached = self.problem.model.detached()
        if pid not in self.registered:
            self.registered.add(pid)
            self.detached.state_point(
                pid,
                StateInputs(
                    (tuple(layout.variable_id(layout.slots[i]) for i in _carried(layout)),),
                    (f"{pid}:{spec[0][0]}", f"{pid}:{spec[1][0]}"),
                ),
                spec,
                methods,
                PhasePolicy("method", "equilibrium"),
                OutputRequest(mixture=(output,)),
                degenerate=degenerate,
            )

    def mixture(self, pid: str, inputs: tuple[float, ...]) -> float:
        """The mixture output of the registered point `pid` at `inputs` = (n..., X, P), opened on
        the detached sibling. A refusal at the opening raises `StatePointRefusedError`."""
        assert self.detached is not None
        self.detached.open(pid, inputs)
        return float(self.detached.evaluate(pid, inputs).values[0])


def _flash_start(
    problem: V2Problem,
    unit: UnitToCompile,
    terms: UnitTerms,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """A routed drum's start (sheet §4.7 reactivation; DECISION F6-W5b4a-4): Q its specification's
    value (else 0.0), ĥ_D = (ṁ_1 ĥ_1 + Q)/ṁ_D, bitwise ĥ_1 when Q = 0 or the inlet is dormant
    (the form's label), P_D = P_1 - ΔP; each routed port's amounts and ĥ the opening's drum
    point's routed phases (`phase_outlet`: fsum(n h)/ṁ), a port with none dormant with the label
    ĥ_1. A drum whose ĥ is pinned by a derived specification (`_derived_target`; Q not fixed, the
    inlet not dormant) starts at that target instead (W3-round1-rulings §8, R1-1): Ḣ* the mixture
    `enthalpy_flow` of an XP point at (n_D, X*, P_D) under the derived point's spec on the
    detached sibling (`_TearSeeding.mixture`), ĥ_D = Ḣ*/ṁ_D, then Q = Ḣ* - ṁ_D ĥ_1, so the
    X-form row holds at x0 to rounding. Writes ĥ_D and Q into `values`; returns the outlets'
    states."""
    amounts, h_in, p, dormant, h = _drum_inlet(problem, unit, terms, decl, states, fixed, values)
    routed = problem.compiled.routed[terms.instance]
    found: dict[str, tuple[float, ...]] = {}
    chosen: Mapping[str, tuple[str, ...]] = {}
    if not dormant:
        evaluation, signature, chosen = _drum_opened(problem, routed, (*amounts, h, p))
    for port, _ in routed.ports:
        (connection,) = (c.connection for c in unit.wiring.material[port])
        layout = problem.topology.layouts[connection]
        port_phases = chosen.get(port, ())
        port_amounts = [0.0] * len(amounts)
        for phase in port_phases:
            slot = signature.index(phase)
            for k in range(len(amounts)):
                port_amounts[k] += evaluation.phase_amounts[slot][k]
        if zero_flow.port_dormant(tuple(port_amounts)):
            enthalpy = h_in
        else:
            # h_p by slot from the channel (LINE07-X08 ruling 5)
            flow = reactivation.slot_enthalpy_flow(
                evaluation, (signature.index(phase) for phase in port_phases)
            )
            enthalpy = flow / _mass(layout, port_amounts)
        found[connection] = (*port_amounts, enthalpy, p)
    return found


def _drum_opened(
    problem: V2Problem, routed: RoutedPoint, inputs: tuple[float, ...]
) -> tuple[Any, tuple[str, ...], dict[str, tuple[str, ...]]]:
    """`_flash_start`'s opening of a live drum's point at `inputs`: its evaluation, its
    signature, and each routed port's phases under the routing of the opened phases."""
    opened = problem.model.open(routed.point, inputs)
    evaluation = problem.model.evaluate(routed.point, inputs)
    signature = problem.model.signature(routed.point) or ()
    phases = [
        Phase(f.phase.render(), f.phase.family, f.character, f.q, 1.0 / f.v) for f in opened.phases
    ]
    assignment = route(routed.routing, phases).assignment
    chosen = {port: assignment.port(port) for port, _ in routed.ports}
    return evaluation, signature, chosen


def _drum_inlet(
    problem: V2Problem,
    unit: UnitToCompile,
    terms: UnitTerms,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> tuple[list[float], float, float, bool, float]:
    """`_flash_start`'s inlet side: the inlet's amounts and ĥ_1, P_D, whether the inlet is
    dormant, and ĥ_D (Q's value, or the derived target's); writes ĥ_D and Q into `values`."""
    (inlet,) = terms.inlets
    *amounts, h_in, p_in = states[inlet]
    h_drum, duty = decl.owned_variables
    q = fixed.get(duty, 0.0)
    dormant = zero_flow.port_dormant(tuple(amounts))
    layout = problem.topology.layouts[inlet]
    mass = _mass(layout, amounts)
    p = p_in - terms.parameters["pressure_drop"]  # type: ignore[index]
    target = None if dormant or duty in fixed else _derived_target(problem, unit, terms)
    if target is None:
        h = h_in if dormant or q == 0.0 else (mass * h_in + q) / mass
    else:
        specification, spec = target
        seeding, pid = _TearSeeding(problem), f"drum_start:{terms.instance}"
        seeding.register(
            pid,
            layout,
            unit_methods(unit, layout.substreams[0].substream),
            material_spec(spec),
            Coded("specification_degenerate", {"specification": specification.id}),
        )
        flow = seeding.mixture(pid, (*amounts, specification.value, p))
        h = flow / mass
        q = flow - mass * h_in
    values.update({h_drum: h, duty: q})
    return amounts, h_in, p, dormant, h


def _derived_target(
    problem: V2Problem, unit: UnitToCompile, terms: UnitTerms
) -> tuple[SpecificationRow, tuple[tuple[str, str], tuple[str, str]]] | None:
    """The one derived specification (sheet C3) whose stream is on a routed port of this drum,
    with its XP point's D2 spec (`CompiledUnitsV2.derived`): its X-form row pins the drum's ĥ
    (the C5 pin). `None` when no specification or more than one does."""
    routed = problem.compiled.routed[terms.instance]
    connections = {c.connection for port, _ in routed.ports for c in unit.wiring.material[port]}
    found = [
        (s, problem.compiled.derived[v2_point(s.id, "xp")])
        for s in problem.topology.specifications
        if s.derived is not None
        and s.derived[1] in connections
        and v2_point(s.id, "xp") in problem.compiled.derived
    ]
    return found[0] if len(found) == 1 else None


#: The unit with two D8 `unit_code` outlets whose start its split rows give (`_separator_start`).
SEPARATOR: Final = "std.component_separator"


def _separator_start(
    problem: V2Problem,
    unit: UnitToCompile,
    terms: UnitTerms,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """`std.component_separator`'s start (W3 registration §2.2; DECISION W3-WO3b-1): each outlet's
    amounts its split rows' products at the inlet (ξ_c·n_I,c to the top, (1 − ξ_c)·n_I,c to the
    bottom, so those rows hold exactly at x0), its P its pressure parameter, its ĥ the
    reactivation rule's: with a derived specification on it Ḣ^XP(n, X*, P)/ṁ (the XP point on the
    detached sibling, as `_flash_start`'s target), a dormant outlet the label ĥ_I, an outlet
    without one (duty mode) from `sep_energy`. Q is its specification's value, else
    `sep_energy`'s. Writes Q into `values`; returns the outlets' states."""
    (inlet,), outlets = terms.inlets, terms.outlets
    layouts = problem.topology.layouts
    *n_in, h_in, _ = states[inlet]
    split: Mapping[str, float] = unit.model.split_top  # type: ignore[attr-defined]
    fractions = [split[c] for c in carried_index(layouts[inlet])]
    top = tuple(f * n for f, n in zip(fractions, n_in, strict=True))
    bottom = tuple((1.0 - f) * n for f, n in zip(fractions, n_in, strict=True))
    pressures = (terms.parameters["p_top"], terms.parameters["p_bottom"])  # type: ignore[index]
    (duty,) = decl.owned_variables
    seeding = _TearSeeding(problem)
    found: dict[str, tuple[float, float, float]] = {}  # connection -> (ṁ, ĥ or nan, P)
    for connection, amounts, p in zip(outlets, (top, bottom), pressures, strict=True):
        layout = layouts[connection]
        mass, h = _mass(layout, amounts), math.nan
        if zero_flow.port_dormant(amounts):
            h = h_in
        elif (
            flow := _target_flow(problem, seeding, "separator_start", connection, amounts, p)
        ) is not None:
            h = flow / mass
        found[connection] = (mass, h, p)
    enthalpy_in = _mass(layouts[inlet], n_in) * h_in
    known = math.fsum(m * h for m, h, _ in found.values() if not math.isnan(h))
    q = fixed.get(duty, known - enthalpy_in)
    for connection, (mass, h, p) in found.items():
        if math.isnan(h):  # the outlet without a specification: from `sep_energy`
            found[connection] = (mass, (q + enthalpy_in - known) / mass, p)
    values[duty] = q
    return {
        c: (*amounts, found[c][1], found[c][2])
        for c, amounts in zip(outlets, (top, bottom), strict=True)
    }


def _outlet_target(
    problem: V2Problem, connection: str
) -> tuple[SpecificationRow, tuple[tuple[str, str], tuple[str, str]]] | None:
    """The derived specification (sheet C3) on `connection` with its XP point's D2 spec, if any."""
    for s in problem.topology.specifications:
        if s.derived is not None and s.derived[1] == connection:
            spec = problem.compiled.derived.get(v2_point(s.id, "xp"))
            if spec is not None:
                return s, spec
    return None


def _target_flow(
    problem: V2Problem,
    seeding: _TearSeeding,
    prefix: str,
    connection: str,
    amounts: Sequence[float],
    p: float,
) -> float | None:
    """The mixture Ḣ^XP(n, X*, P) of the derived specification on `connection`
    (`_outlet_target`) at the given amounts and P: its XP point `<prefix>:<connection>` on the
    detached sibling (`_TearSeeding.mixture`, as `_flash_start`'s R1-1 target); `None`
    when the connection carries no derived specification."""
    target = _outlet_target(problem, connection)
    if target is None:
        return None
    layout = problem.topology.layouts[connection]
    return _xp_flow(seeding, f"{prefix}:{connection}", layout, target, (*amounts, p))


def _xp_flow(
    seeding: _TearSeeding,
    pid: str,
    layout: ConnectionLayout,
    target: tuple[SpecificationRow, tuple[tuple[str, str], tuple[str, str]]],
    amounts_p: Sequence[float],
) -> float:
    """`_target_flow` at the derived `target` (its row and XP spec) and (n..., P), at the point
    `pid`."""
    specification, spec = target
    seeding.register(
        pid,
        layout,
        # the stream is the calling unit's outlet: its producer key is that unit's side key
        seeding.problem.topology.stream_key(layout),
        material_spec(spec),
        # the TP point's opening check (`MaterialModel.state_point`); a βP point has none
        Coded("specification_degenerate", {"specification": specification.id})
        if spec[0][0] == "T"
        else None,
    )
    return seeding.mixture(pid, (*amounts_p[:-1], specification.value, amounts_p[-1]))


def _reactor_start(
    problem: V2Problem,
    unit: UnitToCompile,
    terms: UnitTerms,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """`std.conversion_reactor`'s start, and `std.cstr`'s with its own extents (`start_extents`)
    (W3-cycle-start W4-F3; DECISION W3-WO6b-2): n_I,c and
    ṁ_I ĥ_I the inlet sums as the rows take them (the port's connections in connection order,
    from +0.0), ξ = X·n_I,key/(−ν_key), n_O,c = n_I,c + ν_c·ξ in the outlet's carried order
    (n_I,c where ν_c = 0), P = p_spec. ĥ_O: with a derived specification on the outlet and Q not
    fixed (T mode) Ḣ^XP(n_O, X*, P)/ṁ_O (`_target_flow`) and Q = Ḣ^XP − ṁ_I ĥ_I, so `rx_energy`
    and the X-form row hold at x0 to rounding; else the unit's `reseed`, (ṁ_I ĥ_I + Q)/ṁ_O; a
    dormant outlet the form's label ĥ_1. Writes ξ and Q into `values`; returns the outlet's
    state."""
    layouts = problem.topology.layouts
    connections = [c.connection for c in unit.wiring.material["inlet"]]
    (outlet,) = terms.outlets
    *owned, duty = decl.owned_variables
    totals: dict[str, float] = {}
    enthalpy_in = 0.0
    for connection in connections:
        *amounts, h, _ = states[connection]
        for c, n in zip(carried_index(layouts[connection]), amounts, strict=True):
            totals[c] = totals.get(c, 0.0) + n
        enthalpy_in = enthalpy_in + _mass(layouts[connection], amounts) * h
    carried = carried_index(layouts[outlet])
    settles = problem.settling is not None and terms.model_id == CSTR
    hinted = states.get(outlet)
    if settles and hinted is not None and zero_flow.port_dormant(hinted[:-2]):
        hinted = None  # a third start's empty tear says nothing of the extents
    extents = start_extents(unit, terms, totals, hinted)
    p, q = terms.parameters["p_spec"], fixed.get(duty, values.get(duty, 0.0))  # type: ignore[index]
    if settles:
        inlet = TankInlet(totals, p, enthalpy_in + q, duty in fixed)
        extents = settled_extents(problem, unit, inlet, extents)
    left = dict(totals)
    for (_, nu), extent in zip(terms.reactions, extents, strict=True):
        left.update((c, left.get(c, 0.0) + a * extent) for c, a in nu.items())
    out = tuple(left.get(c, 0.0) for c in carried)
    mass = _mass(layouts[outlet], out)
    if zero_flow.port_dormant(out):
        h_out = states[connections[0]][-2]
    elif (
        duty not in fixed
        and (flow := _target_flow(problem, _TearSeeding(problem), "reactor_start", outlet, out, p))
        is not None
    ):
        h_out, q = flow / mass, flow - enthalpy_in
    else:
        h_out = (enthalpy_in + q) / mass
    values.update({**dict(zip(owned, extents, strict=True)), duty: q})
    return {outlet: (*out, h_out, p)}


def _duty_target(
    problem: V2Problem, duty: str, outlet: str
) -> tuple[SpecificationRow, tuple[tuple[str, str], tuple[str, str]]] | None:
    """The setpoint a controller holds `outlet`'s derived T at through the fixed `duty`, as
    `_outlet_target` gives a derived specification: the probe's row at sp, its XP point's D2
    spec; `None` for a duty no such controller sets."""
    topology = problem.topology
    # a connected port's duty is set on its connection
    duty = {end.variable: e.variable for e in topology.energies for end in e.ends}.get(duty, duty)
    found = setpoint_target(duty, outlet, topology.specifications, topology.signals, topology.units)
    return None if found is None else (found, problem.compiled.derived[v2_point(found.id, "xp")])


def _heater_start(
    problem: V2Problem,
    unit: UnitToCompile,
    terms: UnitTerms,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """`std.heater`'s start: `_unit_code_start`'s (amounts and P the inlet's, ĥ the duty-mode
    `reseed`), and in the T mode (a derived specification on the outlet, Q not fixed, the
    outlet flowing; W3-cycle-start W4-F3, DECISION W3-WO6b-2) the reseed at the specification's
    X*: ĥ_O = Ḣ^XP(n, X*, P)/ṁ (`_target_flow`), Q = Ḣ^XP − ṁ_I ĥ_I, so `htr_energy` and the
    X-form row hold at x0 to rounding. A duty set by a controller on this outlet's T
    (`v2_controllers.setpoint_target`) starts so at X* = sp, in place of its declared value
    (FINDING F6-WO7s-F1, DECISION F6-WO7b-12). Writes Q into `values`."""
    found = _unit_code_start(problem, unit, terms, decl, states, fixed, values)
    (duty,) = decl.owned_variables
    if len(found) != 1:
        return found
    ((outlet, (*amounts, _, p)),) = found.items()
    target = (
        _duty_target(problem, duty, outlet) if duty in fixed else _outlet_target(problem, outlet)
    )
    if target is None or zero_flow.port_dormant(tuple(amounts)):
        return found
    point = f"heater_start:{outlet}"
    layouts = problem.topology.layouts
    flow = _xp_flow(_TearSeeding(problem), point, layouts[outlet], target, (*amounts, p))
    (inlet,) = terms.inlets
    *n_in, h_in, _ = states[inlet]
    values[duty] = flow - _mass(layouts[inlet], n_in) * h_in
    return {outlet: (*amounts, flow / _mass(layouts[outlet], amounts), p)}


def _unit_code_start(
    problem: V2Problem,
    unit: UnitToCompile,
    terms: UnitTerms,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """The start of a unit whose one outlet connection is on a D8 `unit_code` port (finding
    F6-W5b1-F5; DECISION F6-W5b6b-1): its amounts the inlets' (bitwise for one inlet connection,
    `math.fsum` per component over several, connection order), its P the first inlet's, its ĥ the
    unit's own `reseed` there (D8, as at an opening; a dormant inlet gives the form's label). An
    owned variable reads its specification's value, else its seed so far, else 0.0; the fixed
    ones and those the seed re-seeds are written into `values`. Any other unit: empty (its
    outlets stay unseeded, `initializer:cycle`)."""
    port = _unit_code_port(unit, terms)
    if port is None:
        return {}
    (outlet,) = terms.outlets
    layouts = problem.topology.layouts
    inlets = [states[c] for c in terms.inlets]
    if any(len(state) != len(layouts[outlet].slots) for state in inlets):
        return {}
    if len(inlets) == 1:
        amounts = inlets[0][:-2]
    else:
        amounts = tuple(math.fsum(s[k] for s in inlets) for k in range(len(inlets[0]) - 2))
    p = inlets[0][-1]
    seen = _unit_code_seen(layouts, terms, states, outlet, (*amounts, 0.0, p))
    owned = {v: fixed.get(v, values.get(v, 0.0)) for v in decl.owned_variables}
    seen.update(owned)
    compiled, model = problem.compiled, problem.model

    def point(local: str, overrides: Mapping[str, float]) -> Mapping[str, float]:
        pid = v2_point(terms.instance, local)
        bound = compiled.points[pid]
        inputs = tuple(overrides.get(v, seen[v]) for v in (*bound.amounts, *bound.spec_inputs))
        if bound.discovered:
            model.open(pid, inputs)
        found = model.evaluate(pid, inputs)
        return dict(zip(tuple(bound.symbols), found.values, strict=True))

    view = OpeningView(terms.instance, seen, point, unit.wiring.material)
    seed = unit.model.reseed(decl, port, view)  # type: ignore[attr-defined]
    values.update({v: owned[v] for v in decl.owned_variables if v in fixed})
    values.update(seed.owned)
    return {outlet: (*amounts, seed.h, p)}


#: The units whose start is their own branch (W3-cycle-start W4-F3): model id -> start.
def _unit_code_port(unit: UnitToCompile, terms: UnitTerms) -> str | None:
    """`_unit_code_start`'s port: the one port of the unit's one outlet connection, when it is a
    D8 `unit_code` port and the unit has an inlet; else `None`."""
    entries: Mapping[str, Mapping[str, Any]] = getattr(unit.model, "reactivation", None) or {}
    ports = [
        port
        for port, found in unit.wiring.material.items()
        if any(c.connection in terms.outlets for c in found)
    ]
    if len(terms.outlets) != 1 or len(ports) != 1 or not terms.inlets:
        return None
    (port,) = ports
    if entries.get(port, {}).get("kind") != "unit_code":
        return None
    return port


def _unit_code_seen(
    layouts: Mapping[str, ConnectionLayout],
    terms: UnitTerms,
    states: Mapping[str, tuple[float, ...]],
    outlet: str,
    outlet_state: tuple[float, ...],
) -> dict[str, float]:
    """`_unit_code_start`'s values by variable: each inlet connection's state, then the
    outlet's (its amounts, ĥ 0.0, P)."""
    seen: dict[str, float] = {}
    for connection, state in (
        *((c, states[c]) for c in terms.inlets),
        (outlet, outlet_state),
    ):
        layout = layouts[connection]
        seen.update(zip((layout.variable_id(s) for s in layout.slots), state, strict=True))
    return seen


_STARTS: Final[Mapping[str, Callable[..., dict[str, tuple[float, ...]]]]] = {
    SEPARATOR: _separator_start,
    "std.conversion_reactor": _reactor_start,
    CSTR: _reactor_start,
    "std.heater": _heater_start,
    "std.pfr": plug_flow_start,
    "std.gibbs_reactor": equilibrium_start,
    "std.equilibrium_reactor": equilibrium_start,
}


def _copies(unit: UnitToCompile, terms: UnitTerms) -> Mapping[str, str]:
    """Outlet port -> the inlet port it copies, when every outlet port of `unit` is D8
    `copy_inlet`; empty otherwise (the outlets stay unseeded)."""
    entries: Mapping[str, Mapping[str, Any]] = getattr(unit.model, "reactivation", None) or {}
    outlets = {
        port
        for port, found in unit.wiring.material.items()
        if any(c.connection in terms.outlets for c in found)
    }
    if not outlets or any(entries.get(p, {}).get("kind") != "copy_inlet" for p in outlets):
        return {}
    return {port: entries[port]["inlet"] for port in sorted(outlets)}


def _h_id(layout: ConnectionLayout) -> str:
    """The connection's `h` variable id (a `copy_inlet` port's copied field)."""
    (found,) = (layout.variable_id(slot) for slot in layout.slots if slot.field == "h")
    return found


def _carried(layout: ConnectionLayout) -> tuple[int, ...]:
    return tuple(i for sub in layout.substreams for i in sub.carried)


def carried_index(layout: ConnectionLayout) -> tuple[str, ...]:
    """`BoundConnection.carried` (F5-WO2b Q5 (a)): each carried amount slot's index as
    `VariableId` renders it inside the brackets, in `_carried`'s order."""
    return tuple("][".join(str(part) for part in layout.slots[i].index) for i in _carried(layout))


def _masses(layout: ConnectionLayout) -> tuple[float, ...]:
    return tuple(m for sub in layout.substreams for m in sub.molar_masses)


def _mass(layout: ConnectionLayout, amounts: Sequence[float]) -> float:
    return math.fsum(m * n for m, n in zip(_masses(layout), amounts, strict=True))


# -- the trial path (W3 rulings §15.4) --

#: A carrier entry: the index of a mass-specific enthalpy, its carrier's amount indices and their
#: molar masses (in the carrier's order).
Carrier = tuple[int, tuple[int, ...], tuple[float, ...]]


def _cyclic(terms: Sequence[UnitTerms]) -> bool:
    """§15.4's gate: the material connection graph (units as nodes, each connection an edge from
    the unit it leaves to the unit it enters) has a directed cycle (Kahn: some unit is never
    freed of entering edges)."""
    leaves = {c: t.instance for t in terms for c in t.outlets}
    after: dict[str, list[str]] = {t.instance: [] for t in terms}
    entering = dict.fromkeys(after, 0)
    for t in terms:
        for c in t.inlets:
            if c in leaves:
                after[leaves[c]].append(t.instance)
                entering[t.instance] += 1
    free = [u for u, k in entering.items() if k == 0]
    freed = 0
    while free:
        freed += 1
        for unit in after[free.pop()]:
            entering[unit] -= 1
            if entering[unit] == 0:
                free.append(unit)
    return freed < len(after)


def _carriers(problem: V2Problem) -> tuple[Carrier, ...]:
    """§15.4's carriers, in variable order: a `specific_enthalpy` variable that is a connection's
    `h` slot has that connection's carried amounts (`_carried`, `_masses`); one that is a point's
    spec input (an owned ĥ, `D~x[h]`) has that point's amounts, when each is a carried amount of
    some connection (its molar mass); any other has none. A variable that is the spec input of
    two points with different amounts has none (DECISION W3-D4-1-2)."""
    position, kinds = problem._position, problem.topology.kinds
    molar: dict[str, float] = {}
    found: dict[str, tuple[tuple[int, ...], tuple[float, ...]]] = {}
    for layout in problem.topology.layouts.values():
        _layout_carriers(layout, position, kinds, molar, found)
    inputs = _spec_input_amounts(problem, kinds, found)
    for vid, alike in inputs.items():
        (amounts,) = alike if len(alike) == 1 else ((),)
        if amounts and all(v in molar for v in amounts):
            found[vid] = (tuple(position[v] for v in amounts), tuple(molar[v] for v in amounts))
    return tuple((at, *found[vid]) for at, vid in enumerate(problem.variable_ids) if vid in found)


def _layout_carriers(
    layout: ConnectionLayout,
    position: Mapping[str, int],
    kinds: Mapping[str, str],
    molar: dict[str, float],
    found: dict[str, tuple[tuple[int, ...], tuple[float, ...]]],
) -> None:
    """`_carriers` over one connection: its carried amounts' molar masses into `molar`, and its
    `h` slot's carriers into `found` when it is a `specific_enthalpy` variable."""
    amounts = tuple(layout.variable_id(layout.slots[i]) for i in _carried(layout))
    molar.update(zip(amounts, _masses(layout), strict=True))
    for slot in layout.slots:
        vid = layout.variable_id(slot)
        if slot.field == "h" and kinds.get(vid) == "specific_enthalpy":
            found[vid] = (tuple(position[v] for v in amounts), _masses(layout))


def _spec_input_amounts(
    problem: V2Problem,
    kinds: Mapping[str, str],
    found: Mapping[str, tuple[tuple[int, ...], tuple[float, ...]]],
) -> dict[str, set[tuple[str, ...]]]:
    """`_carriers`' points: each `specific_enthalpy` spec input not yet a carrier -> the amounts
    of every point it is a spec input of."""
    inputs: dict[str, set[tuple[str, ...]]] = {}
    for bound in problem.compiled.points.values():
        for vid in bound.spec_inputs:
            if kinds.get(vid) == "specific_enthalpy" and vid not in found:
                inputs.setdefault(vid, set()).add(bound.amounts)
    return inputs


def _carried_mass(
    masses: tuple[float, ...], amounts: tuple[int, ...], values: npt.NDArray[np.float64]
) -> float:
    """`_mass` of a carrier's amounts read from `values` (fsum of M_k v_k)."""
    return math.fsum(m * float(values[j]) for m, j in zip(masses, amounts, strict=True))


def enthalpy_flow_trial(
    carriers: Sequence[Carrier],
    pairs: Sequence[tuple[int, int]],
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    alpha: float,
    trial: npt.NDArray[np.float64],
    landed: tuple[int, ...],
) -> npt.NDArray[np.float64]:
    """W3 rulings §15.4's map of `trial` (`_trial_point`'s landed `x + α d`), as a new array.
    Per carrier entry i not in `landed`, with m0, dm, mt its carrier's mass at `x`, along
    `direction` and at `trial`'s amounts: when m0 > 0.0, mt > 0.0 and dm != 0.0, trial[i] =
    (m0·x[i] + α·(m0·d[i] + x[i]·dm)) / mt in that order, `normalize_zero`d; else trial[i] as
    given. Then each (target, source) of `pairs`, in order: trial[target] = trial[source]. No
    amount, no landed index and no other variable moves."""
    mapped = np.array(trial, dtype=np.float64)
    skip = frozenset(landed)
    for at, amounts, masses in carriers:
        if at in skip:
            continue
        m0 = _carried_mass(masses, amounts, x)
        dm = _carried_mass(masses, amounts, direction)
        mt = _carried_mass(masses, amounts, trial)
        if m0 > 0.0 and mt > 0.0 and dm != 0.0:
            h0, dh = float(x[at]), float(direction[at])
            mapped[at] = normalize_zero((m0 * h0 + alpha * (m0 * dh + h0 * dm)) / mt)
    for target, source in pairs:
        mapped[target] = mapped[source]
    return mapped


# -- the run --


@dataclass(frozen=True)
class V2CompiledRun:
    """A v2-compiled run: the contract's result, the problem it solved, the certificate (with the
    verifier's side numbers), the `solution-state-v2` document, the data lock's SHA, the R0
    artifacts by file name, the evidence the verifier was handed (a test re-certifies a
    mutation of it), and the data lock."""

    result: ContractResult
    problem: V2Problem
    certified: Certified
    solution_state: Mapping[str, Any]
    data_lock_sha256: str
    artifacts: Mapping[str, Any]
    evidence: V2Evidence
    #: The data lock document, whose SHA is `data_lock_sha256` (the bundle v2 writes it).
    data_lock: Mapping[str, Any]
    #: ADR 0065 Amendment 9-6: the evidence notices of the revision's reactions on the locked
    #: records (`reaction_heat_notices`) and Q5.R9's of a converged run's saturated controllers
    #: (`v2_controllers.regime_notices`), for `run.evidence.run_evidence`; never certified.
    notices: tuple[Coded, ...] = ()
    #: F4-BND D6: the run's method boundaries, each with its jump or why it is absent; their
    #: notices (`BoundaryReport.as_notice`) follow the reaction notices in `notices`.
    boundaries: tuple[BoundaryReport, ...] = ()

    @property
    def certificate(self) -> Any:
        return self.certified.certificate

    @property
    def start_source(self) -> StartSource:
        """The start behind `result`: the hints', or the re-propagated one (`v2_repropagation`)."""
        return start_source(self.result)

    def state(self) -> dict[str, float]:
        return {v: float(self.result.x[i]) for i, v in enumerate(self.problem.variable_ids)}


def converged_states(run: V2CompiledRun) -> dict[str, dict[str, float]]:
    """Each state point's converged {T, P} (F8 decision WO4-7), for the evidence report: a spec
    value where the point's spec names it, else the solved T of the point evaluated at the
    converged state on the run's model. Empty when the run did not converge."""
    if not run.result.converged:
        return {}
    at = run.state()
    found: dict[str, dict[str, float]] = {}
    for point, (spec, variables) in sorted(run.evidence.points.items()):
        values = tuple(at[v] for v in variables)
        given = {quantity: value for (quantity, _), value in zip(spec, values[-2:], strict=True)}
        temperature = given.get("T")
        if temperature is None:
            temperature = run.problem.model.evaluate(point, values).temperature
        found[point] = {"T": temperature, "P": given["P"]}
    return found


#: A fresh composition: the material model and its provider.
type _Fresh = tuple[MaterialModel, ComposedProvider | NativeProvider]


def _admitted_revision(
    revision: RevisionV2 | Mapping[str, Any], store: StoreStack
) -> tuple[RevisionV2, tuple[tuple[str, str], ...]]:
    """`revision` parsed, flattened and admitted, and its `template` sources; its refusals raise
    `V2RunRefusedError`."""
    authored = revision if isinstance(revision, RevisionV2) else parse(revision)
    try:
        parsed, templates = flattened(authored, store)
    except TemplateRefusedError as refused:
        raise V2RunRefusedError(refused.refusals) from refused
    # `store` is `None`, as `flattened` allows, where no record is read (a caller that brings
    # its own method): there is then no record to refuse by.
    adsorbed = () if store is None else adsorbed_refusals(parsed, store)
    refusals = (*admit(parsed), *adsorbed, *loop_refusals(parsed.document))
    if refusals:
        raise V2RunRefusedError(refusals)
    return parsed, templates


@dataclass(frozen=True)
class V2Compilation:
    """A v2 revision compiled on its records, before any solve (`compile_v2`): what the solve and
    the verifier's evidence are both built from (DECISION ST-V2-3)."""

    parsed: RevisionV2
    templates: tuple[tuple[str, str], ...]
    material: _Material
    data_lock_sha256: str
    topology: _Topology
    provider: ComposedProvider | NativeProvider
    problem: V2Problem
    policy: SolvePolicy
    #: The method boundaries' side keys and their reports before any solve (F4-BND §4.5).
    boundary_keys: Mapping[str, tuple[str, str]]
    boundaries: tuple[BoundaryReport, ...]

    def again(
        self, settling: dict[str, str], *, last: bool = False
    ) -> tuple[V2Compilation, V2Problem]:
        """This compilation on another fresh composition with its problem: a later start's
        (`repropagated`), which tells `settling` how each tank's start-up ends. `last`: the last
        start's, which makes no start-up."""
        made = self.material.fresh()
        lock_sha = self.data_lock_sha256
        compiled = _compile(self.parsed, self.topology, made, lock_sha, self.templates)
        problem = V2Problem(compiled, made[0], self.topology, self.policy)
        problem.settling, problem.last_start = settling, last
        return replace(self, provider=made[1], problem=problem), problem


def compile_v2(
    revision: RevisionV2 | Mapping[str, Any], store: StoreStack, policy: SolvePolicy
) -> V2Compilation:
    """`revision` compiled on the records of `store` under `policy`; its refusals are
    `run_v2_compiled`'s, in the same order."""
    parsed, templates = _admitted_revision(revision, store)
    material = _material(parsed, store, energy_scales(policy.as_document()))
    lock_sha = data_lock_sha256(material.lock.document)
    topology = _topology(parsed, material)
    _refuse_unconventional(topology, material)
    try:
        solver = material.fresh()
    except CompositionRefusedError as refused:
        # A substream the method does not compose (`records_not_delegable`, ...) is the run's
        # typed refusal (DECISION F5-WO2a-2: at C > 1 `_topology` no longer refuses first).
        raise V2RunRefusedError((refused.coded,)) from refused
    keys, reports = _boundaries(parsed, topology, material, solver[0])
    compiled = _compile(parsed, topology, solver, lock_sha, templates)
    problem = V2Problem(compiled, solver[0], topology, policy)
    return V2Compilation(
        parsed,
        templates,
        material,
        lock_sha,
        topology,
        solver[1],
        problem,
        policy,
        keys,
        reports,
    )


def _locked_records(material: _Material) -> dict[str, Mapping[str, Any]]:
    """Each component's locked record."""
    lock = material.lock
    return {c: lock.record(sha) for s in material.substreams for c, sha in lock.components(s)}


def _refuse_unconventional(topology: _Topology, material: _Material) -> None:
    """The refusal of an external unit whose reacting components have no formation enthalpy."""
    refused = convention_refusals(topology.units, _locked_records(material))
    if refused:
        raise V2RunRefusedError(refused)


def evidence_at(
    compilation: V2Compilation,
    x: tuple[float, ...],
    phase_report: PhaseReport | None,
    outcome: str,
    claimed: tuple[tuple[str, str, str], ...],
) -> V2Evidence:
    """What the verifier is handed at the state `x` of `compilation`'s problem, whose model's
    points the caller has opened there: by the solve (`run_v2_compiled`) or from a bundle's
    recorded state (`stream_table_v2`)."""
    parsed, templates = compilation.parsed, compilation.templates
    material, lock_sha = compilation.material, compilation.data_lock_sha256
    topology, problem, policy = compilation.topology, compilation.problem, compilation.policy
    compiled = problem.compiled
    parts = (topology.units, topology.forms)

    checking = _for_verifier(topology)

    def fresh_compile(fresh: _Fresh) -> FreshCompile:
        return fresh_record(_compile(parsed, checking, fresh, lock_sha, templates), *parts)

    def pinned_compile(fresh: _Fresh, pinned: Mapping[str, Pin]) -> FreshCompile:
        free = replace(checking, signals=unsunk(topology.signals, pinned))
        return pinned_record(_compile(parsed, free, fresh, lock_sha, templates), *parts, pinned)

    label_tolerance, label_nominal = _label_scales(compiled, policy, saturated_rows(topology.units))
    return V2Evidence(
        variable_ids=problem.variable_ids,
        x=x,
        # the declared rows' (the fresh compile's), not an opened form's label rows: the same
        # dicts when no form is open (DECISION F6-W5b1c-4)
        row_tolerance=problem.declared_tolerance,
        kind_tolerance=problem.kind_tolerance,
        row_nominal=problem.declared_nominal,
        column_nominal=problem.column_nominal,
        solver_model=problem.model,
        points=_evidence_points(compiled),
        units=with_balances(topology.units, topology.terms),
        streams=_stream_slots(topology),
        energy=material.scales,
        phase_report=phase_report,
        resting=resting_reactions(problem, x),
        fresh_material=material.fresh,
        fresh_compile=fresh_compile,
        model_version=problem.backend.metadata.model_version,
        constants_sha256=problem.backend.metadata.constants_sha256,
        policy_id=policy.policy_id,
        outcome=outcome,
        claimed=claimed,
        label_tolerance=label_tolerance,
        label_nominal=label_nominal,
        specifications=tuple(copy.deepcopy(parsed.document["specifications"])),
        property_methods=copy.deepcopy(parsed.document["property_methods"]),
        connections=tuple(copy.deepcopy(parsed.document["connections"])),
        signals=connection_documents(parsed, "signal"),
        energies=connection_documents(parsed, "energy"),
        pinned_compile=pinned_compile,
    )


def _for_verifier(topology: _Topology) -> _Topology:
    """`topology` with its external units asking the verifier's own sessions."""
    units = for_verifier(topology.units)
    return topology if units is topology.units else replace(topology, units=units)


def _solved_from(problem: V2Problem, start: npt.NDArray[np.float64]) -> ContractResult:
    """The contract's solve of `problem` from `_start`'s state, its labelled ĥ re-seeded; last, the
    opening rule of its external units (`v2_external.opened_units`). What that rule wrote is a label
    no more."""
    start = problem.reactivate(start, reactivation.labelled_at(problem, start))
    opened = opened_units(problem, start)
    if opened is not start:
        start = opened
        problem.mark_labelled(problem.labelled & reactivation.labelled_at(problem, start))
    return solve(problem, start, problem.policy, trace=Trace())


def _first_solve(
    compilation: V2Compilation,
    start: npt.NDArray[np.float64],
    composed: Composed[V2Compilation, V2Problem],
) -> tuple[V2Compilation, V2Problem, ContractResult]:
    """`compilation`'s problem solved from `start`; where D8 refuses a re-seed of it, the converged
    result of the last start (`after_refusal`), else that refusal (ADR 0065 Amendment 15)."""
    try:
        return compilation, compilation.problem, _solved_from(compilation.problem, start)
    except V2RunRefusedError as refused:
        if any(coded.code != reactivation.CODE for coded in refused.refusals):
            raise
        held = after_refusal(start, composed, _solved_from)
        if held is None:
            raise
        return held


#: A solve with what it was made of.
type _Solved = tuple[V2Compilation, V2Problem, ContractResult]


def _improved(
    solved: _Solved, start: npt.NDArray[np.float64], composed: Composed[V2Compilation, V2Problem]
) -> tuple[_Solved, tuple[Coded, ...]]:
    """The first solve, from `start`, after the later starts (`repropagated`) and the closing rule.
    Where a block's model fails in one of them the result so far stands, but for its outcome, and
    the reason is given."""
    _, problem, result = solved
    settles = any(terms.model_id == CSTR for terms in problem.topology.terms)
    try:
        again = repropagated(
            (start, result, problem.discarded),
            composed,
            _start,
            _solved_from,
            _refilled if problem.discarded or settles else None,
        )
        solved = again or solved
        return _closed(solved, composed), ()
    except BlockFailedError as failed:
        compilation, problem, result = solved
        result = replace(result, outcome="EVALUATION_ERROR", message=str(failed))
        return (compilation, problem, result), (failed.coded,)


def _closed(solved: _Solved, composed: Composed[V2Compilation, V2Problem]) -> _Solved:
    """The closing rule (X27 design note, section 5.3). Where a converged state leaves a balance of
    an external unit open by more than the certificate takes, one more solve on a fresh problem,
    from that state after the opening rule; its attempts follow the others. Without a converged
    result the first one stands, and a balance that is open then is the certificate's to refuse."""
    _, problem, result = solved
    if not result.converged or open_balance(problem, result.x) <= KIND_TOLERANCE["molar_flow"]:
        return solved
    compilation, fresh = composed(last=problem.last_start)
    fresh.refilling = problem.refilling  # which start the run reports (`start_notices`)
    try:
        found = _solved_from(fresh, np.array(result.x, dtype=np.float64))
    except (StatePointRefusedError, ValueError, ArithmeticError):  # as `repropagated`
        return solved
    return (compilation, fresh, merged(result, found, None)) if found.converged else solved


def run_v2_compiled(
    revision: RevisionV2 | Mapping[str, Any],
    store: StoreStack,
    policy: SolvePolicy,
    check_policy: CheckPolicy | None = None,
) -> V2CompiledRun:
    """Compile, solve (D-S2) and certify (D-S6) `revision` on the records of `store` under
    `policy` (module docstring), the certificate graded under `check_policy` (the admitted one on
    the public route, LINE07 SL-18-R §5.4 G-1; `CheckPolicy()` when `None`). Raises
    `V2RunRefusedError` for a revision the compiler does not admit, refuses after admission
    (the `CompileRefusedError`'s refusals, same order) or the slice does not build,
    `PolicyScalesError` for a policy without a constant the run needs. Template instances are
    flattened first, from `store`'s revisions (`v2_templates.flattened`, ADR 0065 D13). The models
    of its external units run from here to the end of the certificate (`v2_external`)."""
    compilation = compile_v2(revision, store, policy)
    with _sessions(compilation.topology.units) as external:
        return _run_compiled(compilation, check_policy, external)


@contextmanager
def _sessions(units: Sequence[UnitToCompile]) -> Iterator[ExternalRun]:
    """`external_sessions`, with a fault of the opening as the run's refusal (review 2 of X27,
    ruling (a)); a fault within the run is not one."""
    with ExitStack() as stack:
        try:
            external = stack.enter_context(external_sessions(units))
        except BlockFailedError as failed:
            raise V2RunRefusedError((failed.coded,)) from failed
        yield external


def _blocked(failed: BlockFailedError, x: npt.NDArray[np.float64]) -> ContractResult:
    """The result of a run whose external model has failed before any solve ended, at the state
    `x`, or at the start's state so far."""
    at = failed.x if isinstance(failed, _StartBlockedError) else x
    return ContractResult("EVALUATION_ERROR", at, (), (), (), str(failed), Counters())


def _run_compiled(
    compilation: V2Compilation, check_policy: CheckPolicy | None, external: ExternalRun
) -> V2CompiledRun:
    """The solve, the later starts and the certificate of `run_v2_compiled`."""
    settling: dict[str, str] = {}  # the last later start's, by tank (`V2Problem.settling`)
    parsed, material = compilation.parsed, compilation.material
    problem, topology = compilation.problem, compilation.topology
    start: npt.NDArray[np.float64] = np.zeros(len(problem.variable_ids))
    faults: list[Coded] = []  # of a block whose model has failed
    composed = partial(compilation.again, settling)
    try:
        start = _start(problem)
        compilation, problem, result = _first_solve(compilation, start, composed)
    except BlockFailedError as failed:
        result = _blocked(failed, start)
        faults.append(failed.coded)
    except StatePointRefusedError as refused:
        # a point the material model refuses at an opening (`specification_degenerate`,
        # `root_absent`, ...) is the run's typed refusal, as at compile (W3-WO13; F6-W5b2b-F2)
        raise V2RunRefusedError((refused.coded,)) from refused
    except _StartFailedError as failed:
        # a unit's own start the material model refuses ends as the contract's first opening
        # (`contract.solve`: `EVALUATION_ERROR`, no attempt), at the start's state so far
        # (FINDING W3-RV2-F1 (b), DECISION W3-RV3-1)
        result = ContractResult("EVALUATION_ERROR", failed.x, (), (), (), str(failed), Counters())
    else:
        solved, fault = _improved((compilation, problem, result), start, composed)
        compilation, problem, result = solved
        faults.extend(fault)
    compiled, model = problem.compiled, problem.model
    x = tuple(float(v) for v in result.x)
    evidence = evidence_at(
        compilation, x, _phase_report(problem, result), result.outcome, _claimed(result)
    )
    certified = certify(evidence, check_policy)
    layout = MaterialLayout.build(
        _material_inputs(parsed, topology),
        _facts(parsed, material.lock),
        problem.variable_ids,
    )
    # A point whose opening failed has no phase set: it is absent from `state_points`, and the
    # run's outcome says why (review F6F8-slice F-4 (b), DECISION F8-FR1-3).
    state_points = [
        (pid, render_phase_set(tuple(label(f) for f in signature)))
        for pid in compiled.points
        if (signature := model.signature(pid))
    ]
    state = document_v2(problem.variable_ids, x, layout, state_points)
    artifacts = {
        "solution-certificate.json": certified.certificate.as_document(),
        "solution-state.json": state,
    }
    lock_sha, lock = compilation.data_lock_sha256, material.lock.document
    boundaries = boundary_jumps(
        compilation.boundaries, compilation.boundary_keys, evidence, result.converged
    )
    notices = _notices(parsed, material, compilation.provider, boundaries)
    notices += regime_notices(result.outcome, evidence.claimed)
    notices += solve_notices(problem, result, evidence.resting, settling)
    notices += distinct((*faults, *external.faults))
    return V2CompiledRun(
        result, problem, certified, state, lock_sha, artifacts, evidence, lock, notices, boundaries
    )


def _material_inputs(revision: RevisionV2, topology: _Topology) -> tuple[ConnectionInput, ...]:
    """The material connections' inputs with their definition SHAs (DECISION F6-WO7s-1)."""
    shas = {c.definition: c.definition_sha256 for c in topology.layouts.values()}
    found = revision.connection_inputs(shas)
    return tuple(c for c in found if c.connection in topology.layouts)


def _boundaries(
    revision: RevisionV2, topology: _Topology, material: _Material, model: MaterialModel
) -> tuple[dict[str, tuple[str, str]], tuple[BoundaryReport, ...]]:
    """F4-BND §4.5: the boundaries' side keys and reports; a refused boundary is the run's typed
    refusal."""
    keys = boundary_keys(revision.document, topology)
    try:
        return keys, admit_boundaries(
            revision.document, keys, model, _facts(revision, material.lock)
        )
    except BoundaryRefusedError as refused:
        raise V2RunRefusedError((refused.coded,)) from refused


def _notices(
    revision: RevisionV2,
    material: _Material,
    provider: ComposedProvider | NativeProvider,
    boundaries: Sequence[BoundaryReport],
) -> tuple[Coded, ...]:
    """ADR 0065 Amendment 9-6's notices on the locked records and the composition's convention,
    then each method boundary's (F4-BND D6, `BoundaryReport.as_notice`) with its consumer's
    bridges (Q2.R8, `anchor_bridged`; each distinct one once: a bridge is its method's)."""
    records = _locked_records(material)
    convention = provider.describe_method().convention
    reactions = reaction_heat_notices(revision.document, records, convention)
    found = [*reactions]
    for report in boundaries:
        found.append(report.as_notice())
        found += [bridge for bridge in report.bridges if bridge not in found]
    return tuple(found)


def _stream_slots(topology: _Topology) -> tuple[StreamSlots, ...]:
    """Each connection's slots for the certificate's stream checks (`V2Evidence.streams`)."""
    return tuple(
        StreamSlots(
            c.connection,
            tuple(_components(c)),
            tuple(c.variable_id(c.slots[i]) for i in _carried(c)),
            c.variable_id(c.slots[-2]),
            c.variable_id(c.slots[-1]),
            _masses(c),
            topology.stream_key(c),
        )
        for c in topology.layouts.values()
    )


def _components(layout: ConnectionLayout) -> list[str]:
    return [layout.slots[i].index[0] for i in _carried(layout)]  # type: ignore[misc]


def _facts(revision: RevisionV2, lock: DataLock) -> MaterialFacts:
    """The layout's facts of each component, read from its locked record (DECISION S3-6: the
    data lock, ADR 0063 D8, not the legacy index the validator's context reads), and the
    registry's attribute kinds."""
    components = {}
    for entry in revision.document["component_set"]["components"]:
        components[entry["id"]] = record_component_facts(entry["id"], lock.record(entry["record"]))
    return MaterialFacts(tuple(components), components, revision_context(revision).attribute_kinds)
